"""Integridad de la Fase 7: OOM, caché dañado, libro y presupuesto entre sesiones (sin GPU ni modelo real)."""

import json
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest
from test_real import CATALOGO, TEMPERATURAS, OraculoCursoFalso, crear, espacio_falso

from oraculo_ada import rutas
from oraculo_ada.oraculos import integridad
from oraculo_ada.oraculos import real as modulo_real
from oraculo_ada.oraculos.real import OraculoReal, oraculo_curso_desde_cache, ruta_libro_consultas

ENTRADAS = {f"k{i}": [i % 2, None, f"respuesta {i}"] for i in range(4)}


def escribir(ruta, datos):
    ruta.write_text(json.dumps(datos), encoding="utf-8")


# ---------------------------------------------------------------- generación fallida

@pytest.mark.parametrize("error", [RuntimeError("CUDA out of memory"), KeyboardInterrupt()])
def test_generacion_fallida_no_se_cuenta_ni_se_anota(tmp_path, error):
    o = crear(tmp_path)
    c = o.config([0, 0])
    o.evaluar(c, o.instancias[:4])
    antes = o.ruta_libro.read_text(encoding="utf-8")
    sano = o.oraculo.evaluar

    def falla(*a, **k):
        raise error

    o.oraculo.evaluar = falla
    for config in (c, o.config([1, 1])):                  # una ya empezada y una nueva
        with pytest.raises(type(error)):
            o.evaluar(config)
    assert (o.consultas, o.evaluaciones, len(o.historial)) == (4, 1, 1)
    assert o.ruta_libro.read_text(encoding="utf-8") == antes
    assert o.consultas_hechas(o.config([1, 1])) == set() and o.total_registrado() == 4
    o.oraculo.evaluar = sano
    assert o.evaluar(c).consultas_nuevas == 8             # se reintenta y se cobra solo lo que faltaba


def test_respuesta_incompleta_se_rechaza(tmp_path):
    o = crear(tmp_path)
    o.oraculo.evaluar = lambda c, xs, semilla=1: SimpleNamespace(precision=1.0, trazas=[], n=len(xs) - 1)
    with pytest.raises(RuntimeError, match="se pidieron"):
        o.evaluar(o.config([0, 0]))
    assert o.total_registrado() == 0 and o.consultas == 0


def modelo_diminuto(instancias):
    """Modelo y tokenizador de Hugging Face reales, de juguete y con pesos al azar, en CPU."""
    torch = pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    tokenizers = pytest.importorskip("tokenizers")
    tk = tokenizers.Tokenizer(tokenizers.models.BPE(unk_token="<unk>"))
    tk.pre_tokenizer = tokenizers.pre_tokenizers.ByteLevel()
    tk.decoder = tokenizers.decoders.ByteLevel()
    tk.train_from_iterator([json.dumps(x, default=str) for x in instancias], tokenizers.trainers.BpeTrainer(
        vocab_size=400, special_tokens=["<unk>", "<pad>", "<eos>"],
        initial_alphabet=tokenizers.pre_tokenizers.ByteLevel.alphabet()))
    tok = transformers.PreTrainedTokenizerFast(tokenizer_object=tk, unk_token="<unk>", pad_token="<pad>",
                                               eos_token="<eos>", padding_side="left")
    tok.chat_template = "{% for m in messages %}{{ m['content'] }}\n{% endfor %}"
    torch.manual_seed(0)
    red = transformers.LlamaForCausalLM(transformers.LlamaConfig(
        vocab_size=len(tok), hidden_size=8, intermediate_size=8, num_hidden_layers=1, num_attention_heads=2,
        max_position_embeddings=8192, pad_token_id=1, eos_token_id=2)).eval()
    # generación de juguete (seis tokens fijos): así la prueba es inmediata
    red.generate = lambda *a, input_ids, **k: torch.cat(
        [input_ids, torch.full((input_ids.shape[0], 6), 40, dtype=input_ids.dtype)], dim=1)
    return SimpleNamespace(red=red, tok=tok, nombre="diminuto")


@pytest.fixture
def curso(tmp_path):
    """Oráculo del curso de verdad (interfaz pública) con el modelo diminuto."""
    rutas.preparar_modulos_del_curso()
    try:
        from ayudas import cargar_datos, dividir
        from oraculo import Oraculo
    except ImportError as error:                          # sin open-instruct o sin dependencias
        pytest.skip(f"el oráculo del curso no se puede importar aquí: {error}")
    busqueda, validacion = dividir(cargar_datos(str(rutas.RAIZ / "datos_visibles.json")))
    modelo = modelo_diminuto(busqueda[:20])
    ruta = tmp_path / "cache_oraculo.json"
    oraculo = Oraculo(modelo, busqueda, validacion, cache=str(ruta), lote=4)
    real = OraculoReal(oraculo, busqueda[:8], hardware="t4", ruta_libro=ruta_libro_consultas("t4", tmp_path),
                       ruta_cache=ruta)
    return SimpleNamespace(real=real, red=modelo.red, ruta=ruta)


def test_oom_definitivo_no_deja_la_respuesta_en_el_cache_ni_en_el_libro(curso):
    import torch

    o, sano, vistos = curso.real, curso.red.generate, []

    def falla_desde_la_segunda(*a, input_ids, **k):
        vistos.append(input_ids.shape[0])
        if len(vistos) > 1:
            raise torch.cuda.OutOfMemoryError("CUDA out of memory (simulado)")
        return sano(*a, input_ids=input_ids, **k)

    curso.red.generate = falla_desde_la_segunda
    c = o.config([0, 0, 0, 0, 0])
    with pytest.raises(torch.cuda.OutOfMemoryError):
        o.evaluar(c)
    assert o.total_registrado() == 0 and o.consultas == 0
    en_disco = integridad.leer_cache(curso.ruta) if curso.ruta.exists() else {}
    assert len(en_disco) <= vistos[0]                     # a lo sumo, el lote que sí terminó
    assert all("memory" not in v[2] for v in en_disco.values())
    curso.red.generate = sano
    assert o.evaluar(c).consultas_nuevas == 8             # se reanuda y queda completo
    assert o.total_registrado() == len(integridad.leer_cache(curso.ruta)) == 8


def test_oom_recuperado_de_a_uno_queda_completo_y_contado_una_vez(curso):
    import torch

    o, sano, fallos = curso.real, curso.red.generate, []

    def falla_con_lotes(*a, input_ids, **k):
        if input_ids.shape[0] > 1:
            fallos.append(input_ids.shape[0])
            raise torch.cuda.OutOfMemoryError("CUDA out of memory (simulado)")
        return sano(*a, input_ids=input_ids, **k)

    curso.red.generate = falla_con_lotes
    r = o.evaluar(o.config([0, 0, 0, 0, 0]))
    assert fallos and r.n == 8 and o.consultas == o.total_registrado() == 8
    assert len(integridad.leer_cache(curso.ruta)) == 8


# ---------------------------------------------------------------- caché dañado y libro adelantado

def test_cache_se_respalda_y_se_restaura_si_queda_truncado(tmp_path):
    ruta = tmp_path / "cache_oraculo.json"
    assert integridad.asegurar_cache(ruta) == {"respuestas": 0, "restaurado": False}
    escribir(ruta, ENTRADAS)
    assert integridad.asegurar_cache(ruta) == {"respuestas": 4, "restaurado": False}
    ruta.write_text(json.dumps(ENTRADAS)[:30], encoding="utf-8")                     # corte a media escritura
    assert integridad.asegurar_cache(ruta) == {"respuestas": 4, "restaurado": True}
    assert integridad.leer_cache(ruta) == ENTRADAS
    assert len(list(tmp_path.glob("cache_oraculo.json.danado-*"))) == 1
    escribir(ruta, dict(list(ENTRADAS.items())[:2]))                                 # versión vieja de Drive
    assert integridad.asegurar_cache(ruta) == {"respuestas": 4, "restaurado": True}
    integridad.ruta_respaldo(ruta).write_text("{", encoding="utf-8")                 # respaldo dañado, caché sano
    assert integridad.asegurar_cache(ruta) == {"respuestas": 4, "restaurado": False}


def test_cache_danado_sin_respaldo_no_se_pisa(tmp_path):
    ruta = tmp_path / "cache_oraculo.json"
    ruta.write_text('{"k": [1, nul', encoding="utf-8")
    with pytest.raises(integridad.CacheDanado):
        integridad.asegurar_cache(ruta)
    assert ruta.read_text(encoding="utf-8") == '{"k": [1, nul'


def test_revisar_cache_cuenta_vacias_y_errores(tmp_path):
    ruta = tmp_path / "c.json"
    escribir(ruta, {**ENTRADAS, "v": [0, "x", " "], "e": [0, "x", "CUDA out of memory. Tried to allocate"]})
    assert integridad.revisar_cache(ruta) == {"respuestas": 6, "vacias_o_menos_de_5_caracteres": 1,
                                              "con_texto_de_error": 1}


def test_reconciliar_quita_del_libro_lo_que_no_esta_en_el_cache(curso, monkeypatch):
    # mismo mecanismo que en producción, con el nombre del modelo diminuto
    monkeypatch.setattr(modulo_real, "oraculo_curso_desde_cache",
                        lambda ruta, xs: oraculo_curso_desde_cache(ruta, xs, nombre_modelo="diminuto"))
    o, c = curso.real, curso.real.config([0, 0, 0, 0, 0])
    o.evaluar(c)
    datos = integridad.leer_cache(curso.ruta)
    assert o.reconciliar_con_cache(curso.ruta, o.instancias) == 0
    escribir(curso.ruta, dict(list(datos.items())[1:]))
    contenido = curso.ruta.read_bytes()
    assert o.reconciliar_con_cache(curso.ruta, o.instancias) == 1
    assert curso.ruta.read_bytes() == contenido           # el caché no se toca
    assert o.costo_evaluacion(c) == 1                     # se volverá a generar...
    assert o.total_registrado() == 8 and o.perdidas == 1  # ...y la perdida sigue contando como gastada
    escribir(curso.ruta, {})
    with pytest.raises(RuntimeError, match="correcto"):   # caché equivocado: no se cambia nada
        o.reconciliar_con_cache(curso.ruta, o.instancias)
    assert o.total_registrado() == 8 and len(o.consultas_hechas(c)) == 7


# ---------------------------------------------------------------- tope del paso entre sesiones

@pytest.fixture
def fase7(tmp_path, monkeypatch):
    monkeypatch.setenv("ORACULO_DIR_CACHE", str(tmp_path))
    monkeypatch.setenv("ORACULO_DIR_RESULTADOS", str(tmp_path))
    monkeypatch.syspath_prepend(str(rutas.RAIZ / "scripts"))
    import fase7 as modulo

    return modulo


def test_el_tope_del_paso_se_cuenta_entre_sesiones(tmp_path, fase7):
    def sesion():
        return OraculoReal(OraculoCursoFalso(), [{"id": i} for i in range(12)], hardware="t4",
                           ruta_libro=ruta_libro_consultas("t4", tmp_path), catalogo=CATALOGO,
                           temperaturas=TEMPERATURAS, espacio_fn=espacio_falso)

    o = sesion()
    o.evaluar(o.config([0, 0]))                                       # antes del paso: no cuenta
    assert fase7.limite_restante("estrategia", o, 30) == (30, 0)
    o.evaluar(o.config([0, 1]))
    o = sesion()                                                      # sesión nueva, mismos archivos
    assert fase7.limite_restante("estrategia", o, 30) == (18, 12)
    escribir(tmp_path / "cache_oraculo.json", {f"k{i}": [1, None, "texto largo"] for i in range(27)})
    assert fase7.limite_restante("estrategia", o, 30) == (15, 15)     # 3 de una evaluación cortada
    o.evaluar(o.config([1, 1]))
    o.evaluar(o.config([1, 2]))
    assert fase7.limite_restante("estrategia", sesion(), 30) == (0, 36)


def test_bitacora_de_sesion_queda_aunque_se_corte(tmp_path, fase7):
    o = crear(tmp_path)
    fase7.Sesion("estrategia", o, 0, 100)
    o.evaluar(o.config([0, 0]))                           # y aquí se corta
    cortada = json.loads((tmp_path / "fase7_sesiones.json").read_text(encoding="utf-8"))[0]
    assert cortada["fin"] is None and cortada["ultimo_avance"]
    fase7.Sesion("estrategia", o, 12, 88).terminar(o, "completo")
    todas = json.loads((tmp_path / "fase7_sesiones.json").read_text(encoding="utf-8"))
    assert [s["fin"] for s in todas] == [None, "completo"]


# ---------------------------------------------------------------- importación sin PYTHONPATH

def test_los_modulos_del_curso_se_importan_desde_cualquier_carpeta(tmp_path):
    entorno = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    entorno["PYTHONUTF8"] = "1"
    codigo = ("import oraculo_ada.oraculos.real as r\n"
              "def parar(*a): raise SystemExit(7)\n"
              "r.verificar_hardware = parar\n"              # se llama justo después de importar ayudas y oraculo
              "r.crear_oraculo_real('t4', directorio_cache='.')\n")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=tmp_path, env=entorno, capture_output=True, text=True)
    assert "No module named 'ayudas'" not in r.stderr and "No module named 'oraculo'" not in r.stderr, r.stderr
    if r.returncode != 7 and "ModuleNotFoundError" in r.stderr:
        pytest.skip("faltan los verificadores o las dependencias del curso en este entorno")
    assert r.returncode == 7, r.stderr
