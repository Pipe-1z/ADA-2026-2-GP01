"""Subespacio de la Fase 7 (d): temperatura fija, rechazo explícito y análisis solo desde el caché.

Reproduce el incidente del 1 de diciembre de 2026: con las 3.200 consultas hechas y el tope en 0,
el Algoritmo 3 quiso probar otra temperatura, que no es parte del subespacio.
"""

import json
from types import SimpleNamespace

import pytest
from test_integridad import modelo_diminuto

from oraculo_ada import rutas
from oraculo_ada.algoritmos import ascenso_coordenadas, dos_ranuras_sh, fuerza_bruta, successive_halving
from oraculo_ada.algoritmos.coordenadas import HIPOTESIS_PRIMERA_ENTREGA
from oraculo_ada.algoritmos.reparto import reparto_ucb1, reparto_uniforme
from oraculo_ada.oraculos.base import OraculoBase, PresupuestoAgotado
from oraculo_ada.oraculos.real import ConsultaFueraDeCache, OraculoReal, oraculo_curso_desde_cache
from oraculo_ada.oraculos.subespacio import ConfiguracionFueraDelSubespacio, OraculoSubespacio, sortear_subespacio

RANURAS = ["rol", "estrategia", "formato", "estilo", "cierre"]


class OraculoFalso(OraculoBase):
    """Cinco ranuras de 8 opciones, 3 temperaturas, y caché; anota todo lo que se le pide."""

    def __init__(self):
        super().__init__(RANURAS, {r: range(8) for r in RANURAS}, [{"id": i} for i in range(20)], (0.0, 0.3, 0.7))
        self.vistas, self.pedidas = set(), set()

    def costo_evaluacion(self, config, instancias=None, semilla=1):
        instancias = self.instancias if instancias is None else instancias
        return sum((self.clave(config), x["id"]) not in self.vistas for x in instancias)

    def _evaluar(self, config, instancias, semilla):
        nuevas = self.costo_evaluacion(config, instancias)
        self.pedidas.add(self.clave(config))
        self.vistas |= {(self.clave(config), x["id"]) for x in instancias}
        trazas = [{"id": x["id"], "violo": "letters:x", "salida": None} for x in instancias
                  if (sum(config[r] for r in RANURAS) + x["id"]) % 4]
        return len(instancias) - len(trazas), trazas, nuevas


@pytest.fixture
def lleno():
    """Subespacio con sus 32 configuraciones ya evaluadas y el tope de consultas nuevas agotado."""
    base = OraculoFalso()
    sub = OraculoSubespacio(base, sortear_subespacio(base, 2, 7400))
    assert fuerza_bruta(sub).configuraciones_evaluadas == 32 and base.consultas == 32 * 20
    base.fijar_tope_absoluto(base.consultas)
    return SimpleNamespace(base=base, sub=sub, claves={sub.clave(c) for c in sub.espacio()})


def test_el_incidente_sin_subespacio_el_presupuesto_corta_antes_de_consultar(lleno):
    base, c = lleno.base, next(lleno.sub.espacio())
    antes = (base.consultas, base.evaluaciones, set(base.pedidas))
    with pytest.raises(PresupuestoAgotado, match="cuesta 20 consultas .nuevas. y quedan 0"):
        base.evaluar(dict(c, temperatura=0.3))
    assert (base.consultas, base.evaluaciones, set(base.pedidas)) == antes


@pytest.mark.parametrize("cambio", [{"temperatura": 0.3}, {"temperatura": 0.7}, {"rol": "fuera"}])
def test_fuera_del_subespacio_es_un_error_propio_y_no_de_presupuesto(lleno, cambio):
    base, sub = lleno.base, lleno.sub
    if cambio.get("rol") == "fuera":
        cambio = {"rol": next(a for a in range(8) if a not in sub.opciones["rol"])}
    config = dict(next(sub.espacio()), **cambio)
    antes = (base.consultas, base.evaluaciones)
    for tope in (0, None):                                 # con y sin presupuesto agotado
        base.fijar_tope_absoluto(None if tope is None else base.consultas)
        for pedir in (sub.evaluar, sub.costo_evaluacion, sub.validar_config):
            with pytest.raises(ConfiguracionFueraDelSubespacio, match="fuera del subespacio"):
                pedir(config)
    assert (base.consultas, base.evaluaciones) == antes


def test_la_temperatura_del_subespacio_debe_existir():
    base = OraculoFalso()
    opciones = sortear_subespacio(base, 2, 7400)
    with pytest.raises(ValueError):
        OraculoSubespacio(base, opciones, temperatura=0.5)
    sub = OraculoSubespacio(base, opciones, temperatura=0.7)
    assert {c["temperatura"] for c in sub.espacio(con_temperatura=True)} == {0.7}


ALGORITMOS = {
    "fuerza_bruta": lambda s: fuerza_bruta(s, con_temperatura=True),
    "coordenadas": lambda s: ascenso_coordenadas(s, hipotesis=HIPOTESIS_PRIMERA_ENTREGA),
    "coordenadas_variante": lambda s: ascenso_coordenadas(s, poda="ninguna", desempate="trazas", movimientos_dobles={
        "pares_muestra": 10, "n_preliminar": 5, "top": 3, "rondas": 2, "semilla": 1}),
    "dos_ranuras_sh": lambda s: dos_ranuras_sh(s, n0=2, rondas=2, semilla_instancias=1,
                                               hipotesis=HIPOTESIS_PRIMERA_ENTREGA),
    "successive_halving": lambda s: successive_halving(s, list(s.espacio()), n0=2, semilla_instancias=1),
    "uniforme": lambda s: reparto_uniforme(s, list(s.espacio()), 128, semilla_instancias=1, modo_presupuesto="propias"),
    "ucb1": lambda s: reparto_ucb1(s, list(s.espacio()), 128, semilla_instancias=1, modo_presupuesto="propias"),
}


@pytest.mark.parametrize("nombre", ALGORITMOS)
def test_todo_algoritmo_se_queda_en_el_subespacio_con_cero_consultas_nuevas(lleno, nombre):
    antes = lleno.base.consultas
    ALGORITMOS[nombre](lleno.sub)                          # antes fallaba "coordenadas": pedía temperatura 0,3
    assert lleno.base.consultas == antes
    assert lleno.base.pedidas <= lleno.claves


# ---------------------------------------------------------------- paso (d) completo, desde el caché

@pytest.fixture
def paso(tmp_path, monkeypatch):
    """Paso (d) de fase7.py sobre el oráculo del curso de verdad, con un modelo diminuto y 4 instancias."""
    rutas.preparar_modulos_del_curso()
    try:
        from ayudas import cargar_datos, dividir
        from oraculo import Oraculo
    except ImportError as error:
        pytest.skip(f"el oráculo del curso no se puede importar aquí: {error}")
    monkeypatch.setenv("ORACULO_DIR_CACHE", str(tmp_path))
    monkeypatch.setenv("ORACULO_DIR_RESULTADOS", str(tmp_path))
    monkeypatch.syspath_prepend(str(rutas.RAIZ / "scripts"))
    import fase7

    busqueda, validacion = dividir(cargar_datos(str(rutas.RAIZ / "datos_visibles.json")))
    busqueda = busqueda[:4]
    cache, libro = tmp_path / "cache_oraculo.json", tmp_path / "libro_consultas_t4.json"
    modelo = modelo_diminuto(busqueda)
    real = OraculoReal(Oraculo(modelo, busqueda, validacion, cache=str(cache)), busqueda, hardware="t4",
                       ruta_libro=libro)
    opciones = sortear_subespacio(real, 2, fase7.SEMILLA_SUBESPACIO)
    fase7.limite_restante("subespacio", real, 128)
    fuerza_bruta(OraculoSubespacio(real, opciones))
    assert real.consultas == 32 * 4

    def solo_cache(*_):
        curso = oraculo_curso_desde_cache(cache, busqueda, validacion, nombre_modelo="diminuto")
        return OraculoReal(curso, busqueda, hardware="t4", ruta_libro=libro)

    def sin_modelo(*_):
        raise AssertionError("se intentó cargar el modelo")

    monkeypatch.setattr(fase7, "datos", lambda: (busqueda, validacion))
    monkeypatch.setattr(fase7, "oraculo_solo_cache", solo_cache)
    monkeypatch.setattr(fase7, "oraculo_t4", sin_modelo)
    monkeypatch.setattr(fase7, "REPETICIONES_SUBESPACIO", 2)

    def correr(confirmar=False, solo=True):
        fase7.paso_subespacio(SimpleNamespace(confirmar=confirmar, solo_cache=solo))

    return SimpleNamespace(correr=correr, cache=cache, libro=libro, resultado=tmp_path / "fase7_subespacio.json",
                           opciones=opciones, fase7=fase7, solo_cache=solo_cache)


@pytest.mark.parametrize("modo", [dict(solo=True), dict(confirmar=True, solo=False)])
def test_paso_d_se_repite_desde_el_cache_sin_modelo_y_sin_consultas(paso, modo):
    antes = paso.cache.read_bytes(), paso.libro.read_bytes()
    paso.correr(**modo)
    datos = [json.loads(paso.resultado.read_text(encoding="utf-8"))["datos"]]
    paso.correr(**modo)
    datos.append(json.loads(paso.resultado.read_text(encoding="utf-8"))["datos"])
    assert datos[0] == datos[1]                            # repetible
    assert (paso.cache.read_bytes(), paso.libro.read_bytes()) == antes
    d = datos[0]
    assert d["completo"] and d["consultas_nuevas_del_analisis"] == 0
    assert d["consultas_generadas_en_todo_el_paso"] == 128
    assert len(d["precision_por_configuracion"]) == 32
    assert all(k.endswith(",0.0") for k in d["precision_por_configuracion"])
    assert d["comparacion"]["coordenadas"]["config"]["temperatura"] == 0.0


def test_exportar_la_tabla_reproduce_las_precisiones_del_paso(paso):
    paso.correr()
    antes = paso.cache.read_bytes(), paso.libro.read_bytes()
    paso.fase7.paso_exportar(None)
    assert (paso.cache.read_bytes(), paso.libro.read_bytes()) == antes
    from oraculo_ada.oraculos.tabla import OraculoTabla

    o = OraculoTabla.desde_archivo(paso.resultado.with_name("fase7_tabla_subespacio.json"))
    d = json.loads(paso.resultado.read_text(encoding="utf-8"))["datos"]
    assert {",".join(map(str, o.clave(c))): o.evaluar(c).precision for c in o.espacio()} == \
        pytest.approx(d["precision_por_configuracion"])
    tabla = ascenso_coordenadas(OraculoTabla.desde_archivo(paso.resultado.with_name("fase7_tabla_subespacio.json")),
                                hipotesis=HIPOTESIS_PRIMERA_ENTREGA)
    assert tabla.mejor_config == d["comparacion"]["coordenadas"]["config"]       # mismo camino que con el caché
    assert tabla.configuraciones_distintas() * o.n == d["comparacion"]["coordenadas"]["consultas_si_fuera_nuevo"]


def test_paso_d_falla_si_falta_una_consulta_en_el_libro(paso):
    libro = json.loads(paso.libro.read_text(encoding="utf-8"))
    libro["consultas"][next(iter(libro["consultas"]))].pop()
    paso.libro.write_text(json.dumps(libro), encoding="utf-8")
    antes = paso.cache.read_bytes(), paso.libro.read_bytes()
    with pytest.raises(SystemExit, match="faltan 1 consultas"):
        paso.correr()
    with pytest.raises(PresupuestoAgotado):                # y aunque se saltara ese control
        paso.fase7.analizar_subespacio(paso.solo_cache(), paso.opciones)
    assert not paso.resultado.exists() and (paso.cache.read_bytes(), paso.libro.read_bytes()) == antes


def test_paso_d_falla_si_falta_una_respuesta_en_el_cache(paso):
    cache = json.loads(paso.cache.read_text(encoding="utf-8"))
    cache.pop(list(cache)[5])
    paso.cache.write_text(json.dumps(cache), encoding="utf-8")
    antes = paso.cache.read_bytes(), paso.libro.read_bytes()
    with pytest.raises(ConsultaFueraDeCache):
        paso.correr()
    assert not paso.resultado.exists() and (paso.cache.read_bytes(), paso.libro.read_bytes()) == antes
