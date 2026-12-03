"""Diagnóstico de la diferencia de validación de la configuración entregada (5, 7, 0, 5, 1, 0,0).

- Fase 7, paso entrega (30-nov, Colab T4): 13/87.
- notebooks/notebook_evaluacion.ipynb (2-dic, Colab T4): 14/87.

Mismo oraculo.py, ayudas.py y datos_visibles.json (idénticos byte a byte), mismos verificadores (open-instruct
a4cd966), misma semilla, mismo lote (16) y la misma GPU. La única dependencia instalada que cambió entre las dos
fechas es transformers (sin versión fijada; 5.24.1 vigente el 30-nov, 5.25.0 desde el 1-dic 18:03 UTC). Este script
regenera las 87 respuestas con una versión fijada, en un caché APARTE (nunca el caché principal de la T4, regla 14),
y las compara instancia por instancia con las del paso entrega (caché principal, solo lectura): si cambió el texto
generado o solo el veredicto sobre el mismo texto.

Uso (notebooks/diagnostico_validacion.ipynb, en Colab):

    python scripts/diagnostico_validacion.py --plan                      # (local) escribe el plan
    python scripts/diagnostico_validacion.py --etiqueta transformers-5.24.1          # estimación, sin GPU
    python scripts/diagnostico_validacion.py --etiqueta transformers-5.24.1 --confirmar   # ≤ 87 consultas
    python scripts/diagnostico_validacion.py --etiqueta transformers-5.24.1 --solo-comparar   # sin GPU
    python scripts/diagnostico_validacion.py --comparar RUTA --etiqueta NOMBRE       # sin GPU: otro caché
"""

import argparse
import hashlib
import importlib.metadata
import json
import subprocess
import sys

from oraculo_ada import rutas
from oraculo_ada.oraculos.integridad import leer_cache
from oraculo_ada.registro import cargar_resultado, guardar_resultado

CONFIG = {"rol": 5, "estrategia": 7, "formato": 0, "estilo": 5, "cierre": 1, "temperatura": 0.0}
PAQUETES = ["torch", "transformers", "accelerate", "bitsandbytes", "tokenizers", "huggingface_hub", "safetensors",
            "nltk", "spacy", "en_core_web_sm", "langdetect", "emoji", "immutabledict"]
ARCHIVOS_DEL_CURSO = ["oraculo.py", "ayudas.py", "datos_visibles.json"]
PLAN = {
    "descripcion": "Diagnóstico de la diferencia de validación de la configuración entregada: 13/87 en el paso "
                   "entrega de la Fase 7 (30-nov) frente a 14/87 en notebook_evaluacion.ipynb (2-dic)",
    "hipotesis": "la versión de transformers: ninguno de los dos notebooks la fijaba (pip install -U). Según las "
                 "fechas de PyPI, el paso entrega corrió con 5.24.1 y el notebook de evaluación con 5.25.0 o 5.25.1. "
                 "Las demás dependencias instaladas no publicaron versiones entre el 24-nov y el 2-dic, salvo "
                 "huggingface_hub 2.5.0 (26-nov), que ya estaba vigente el 30-nov",
    "corridas": {
        "transformers-5.24.1": "la versión del paso entrega (y de los pasos tiempo, pendiente y estrategia)",
        "transformers-5.25.0": "la versión vigente en la sesión 7 (subespacio, 1-dic 19:46 UTC) y quizá en el "
                               "notebook de evaluación",
    },
    "versiones_fijadas_en_las_dos": {"accelerate": "1.16.0", "bitsandbytes": "0.50.2", "nltk": "3.10.4",
                                     "spacy": "3.8.20", "emoji": "2.16.0", "langdetect": "1.0.9",
                                     "immutabledict": "4.3.1"},
    "evaluacion": "Oraculo.validar(config, n=None, semilla=1) con lote=16 y presupuesto=32_000_000, como el paso "
                  "entrega y el notebook de evaluación, en Colab T4",
    "consultas": "a lo sumo 87 por corrida (caché aparte y vacío al empezar): 174 en total",
    "cache": "cache_validacion_<etiqueta>.json en la carpeta de cachés de Drive; el caché principal de la T4 solo "
             "se lee",
    "comparacion": "por clave del caché (contiene el modelo, la configuración, la instancia y la semilla): misma "
                   "respuesta o no, mismo veredicto o no, contra el caché principal (paso entrega). Opcional, sin "
                   "GPU: el caché del notebook de evaluación del 2-dic, si todavía existe",
    "criterio": "si con 5.24.1 las 87 respuestas son idénticas a las del paso entrega y con 5.25.x cambian, la causa "
                "es la versión de transformers. Si con 5.24.1 también cambian, la causa no es (solo) transformers "
                "y se informa al autor antes de decidir nada",
    "decision_previa": "la validación oficial es la del paso entrega (13/87): se midió con el mismo entorno que todos "
                       "los números de búsqueda de la Fase 7 y es la que fijaba el plan. El resultado del notebook "
                       "de evaluación se reporta como comprobación de reproducibilidad, con su causa. Este "
                       "diagnóstico no cambia entrega.json",
}


def sha256_lf(ruta):
    """SHA-256 con fines de línea LF (en Windows el checkout usa CRLF; el contenido es el mismo)."""
    return hashlib.sha256(ruta.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def versiones():
    paquetes = {}
    for p in PAQUETES:
        try:
            paquetes[p] = importlib.metadata.version(p)
        except importlib.metadata.PackageNotFoundError:
            paquetes[p] = None
    oi = rutas.ruta_open_instruct()
    hash_oi = None
    if oi:
        hash_oi = subprocess.run(["git", "-C", str(oi), "rev-parse", "HEAD"], capture_output=True,
                                 text=True).stdout.strip() or None
    return {"python": sys.version.split()[0], "paquetes": paquetes, "open_instruct": hash_oi,
            "archivos_del_curso_sha256": {f: sha256_lf(rutas.RAIZ / f) for f in ARCHIVOS_DEL_CURSO}}


def ids_de(instancias):
    """Ids como texto: en los datos son enteros (315) y en la clave del caché son texto ("315")."""
    return {str(x["id"]) for x in instancias}


def id_de(clave, ids):
    """Id de la instancia de una clave del caché.

    Formato observado en los datos (las 6.087 claves del caché de la primera entrega y las de los cachés aparte):
    cuatro campos ``modelo|configuración|id|semilla``, p. ej. ``Qwen/Qwen3-1.7B|b28b4bcb|315|1``; el tercero es
    siempre el id de una instancia. ``ids`` debe ser un conjunto de textos (``ids_de``): con enteros no coincidiría
    nunca, que fue el fallo de las corridas del 3-dic.
    """
    campos = clave.split("|")
    if len(campos) != 4 or campos[2] not in ids:
        raise ValueError(f"no se pudo identificar la instancia de la clave {clave!r}")
    return campos[2]


def comparar(nuevo, referencia, ids):
    """Compara un caché (dict clave → [aprobada, violo, salida]) con la referencia, por clave."""
    filas, sin_par = [], []
    for clave, (aprobada, violo, salida) in sorted(nuevo.items()):
        i = id_de(clave, ids)
        if clave not in referencia:
            sin_par.append(i)
            continue
        r_aprobada, r_violo, r_salida = referencia[clave]
        fila = {"id": i, "mismo_texto": salida == r_salida, "mismo_veredicto": (aprobada, violo) == (r_aprobada, r_violo),
                "aprobada": {"referencia": r_aprobada, "nuevo": aprobada},
                "violo": {"referencia": r_violo, "nuevo": violo}}
        if not fila["mismo_texto"]:
            comun = next((j for j, (a, b) in enumerate(zip(salida, r_salida)) if a != b), min(len(salida), len(r_salida)))
            fila.update(primer_caracter_distinto=comun, salida_referencia=r_salida, salida_nueva=salida)
        filas.append(fila)
    return {
        "instancias": len(nuevo), "sin_par_en_la_referencia": sin_par,
        "aciertos": {"referencia": sum(f["aprobada"]["referencia"] for f in filas),
                     "nuevo": sum(f["aprobada"]["nuevo"] for f in filas)},
        "mismo_texto": sum(f["mismo_texto"] for f in filas),
        "texto_distinto": sum(not f["mismo_texto"] for f in filas),
        "mismo_texto_veredicto_distinto": sum(f["mismo_texto"] and not f["mismo_veredicto"] for f in filas),
        "texto_distinto_veredicto_distinto": sum(not f["mismo_texto"] and not f["mismo_veredicto"] for f in filas),
        "cambian_de_veredicto": [f["id"] for f in filas if f["aprobada"]["referencia"] != f["aprobada"]["nuevo"]],
        "diferencias": [f for f in filas if not (f["mismo_texto"] and f["mismo_veredicto"])],
    }


def validacion_y_config():
    rutas.preparar_modulos_del_curso()
    from ayudas import cargar_datos, dividir
    from oraculo import TEMPERATURAS, espacio

    busqueda, validacion = dividir(cargar_datos(str(rutas.RAIZ / "datos_visibles.json")))
    ranuras = [r for r in CONFIG if r != "temperatura"]
    indice = {tuple(c[r] for r in ranuras) + (float(c.get("temperatura", 0.0)),): c for c in espacio(TEMPERATURAS)}
    return busqueda, validacion, indice[tuple(CONFIG[r] for r in ranuras) + (CONFIG["temperatura"],)]


def guardar(etiqueta, ruta_cache, comparacion, extra):
    nombre = f"fase7_diagnostico_validacion_{etiqueta}".replace(".", "_")
    ruta = guardar_resultado(nombre, descripcion=PLAN["descripcion"], parametros={"etiqueta": etiqueta, "config": CONFIG},
                             semilla=1, datos={"versiones": versiones(), "cache": ruta_cache.name,
                                               "comparacion_con_el_paso_entrega": comparacion, **extra})
    resumen = {k: v for k, v in comparacion.items() if k != "diferencias"}
    print(json.dumps(resumen, indent=1, ensure_ascii=False))
    for f in comparacion["diferencias"]:
        print(f"  instancia {f['id']}: aprobada {f['aprobada']['referencia']} → {f['aprobada']['nuevo']}, "
              f"violó {f['violo']['referencia']} → {f['violo']['nuevo']}, mismo texto: {f['mismo_texto']}")
    print("→", ruta)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--etiqueta")
    ap.add_argument("--confirmar", action="store_true")
    ap.add_argument("--solo-comparar", action="store_true",
                    help="sin GPU ni comprobación de versiones: compara un caché aparte ya completo")
    ap.add_argument("--comparar", help="caché ajeno (p. ej. el del notebook de evaluación) para comparar sin GPU")
    ap.add_argument("--transformers-del-origen", help="(con --comparar) versión de transformers con que se generó")
    args = ap.parse_args()
    ruta_plan = rutas.RAIZ / "resultados" / "fase7_diagnostico_validacion_plan.json"
    if args.plan:
        from oraculo_ada.experimentos.plan import escribir_plan

        print("plan escrito en", escribir_plan("fase7_diagnostico_validacion_plan", PLAN))
        return
    guardado = json.loads(ruta_plan.read_text(encoding="utf-8"))
    if {k: guardado.get(k) for k in PLAN} != PLAN:
        raise SystemExit("el plan del repositorio no coincide con el del código (regla 16)")
    if not args.etiqueta:
        raise SystemExit("indique --etiqueta")
    v = versiones()
    print(json.dumps(v, indent=1))
    principal = leer_cache(rutas.dir_cache() / "cache_oraculo.json")
    busqueda, validacion, config = validacion_y_config()
    ids = ids_de(validacion)
    print("validación del paso entrega según resultados:", cargar_resultado("fase7_entrega")["datos"]["validacion"])

    if args.comparar:
        from pathlib import Path

        ruta = Path(args.comparar)
        comparacion = comparar(leer_cache(ruta), principal, ids)    # un caché nuevo: solo esta configuración
        guardar(args.etiqueta, ruta, comparacion, {"origen": "caché ajeno, comparado sin GPU",
                                                   "transformers_del_origen": args.transformers_del_origen})
        return

    if args.etiqueta not in PLAN["corridas"]:
        raise SystemExit(f"etiqueta fuera del plan: {list(PLAN['corridas'])}")
    if args.solo_comparar:
        ruta_cache = rutas.dir_cache() / f"cache_validacion_{args.etiqueta}.json"
        nuevo = leer_cache(ruta_cache)
        if len(nuevo) != len(validacion):
            raise SystemExit(f"el caché aparte tiene {len(nuevo)} respuestas, se esperaban {len(validacion)}")
        guardar(args.etiqueta, ruta_cache, comparar(nuevo, principal, ids), {
            "consultas_generadas": 0,
            "generado_con": "este script, que antes de generar comprueba que las versiones instaladas son las del "
                            "plan con esta etiqueta y se detiene si no lo son; las versiones de 'versiones' son las "
                            "del entorno de esta comparación, no necesariamente las de la generación"})
        return
    esperadas = dict(PLAN["versiones_fijadas_en_las_dos"], transformers=args.etiqueta.split("-", 1)[1])
    distintas = {p: (v["paquetes"].get(p), e) for p, e in esperadas.items() if v["paquetes"].get(p) != e}
    if distintas:
        raise SystemExit(f"versiones instaladas distintas de las del plan (instalada, plan): {distintas}. "
                         "Corra la celda 1 del notebook de diagnóstico y reinicie la sesión")
    if v["open_instruct"] != "a4cd966a9e202843baba653115045e6fd6f473db":
        raise SystemExit("open-instruct no está en a4cd966 (regla 13)")
    ruta_cache = rutas.dir_cache() / f"cache_validacion_{args.etiqueta}.json"
    previas = leer_cache(ruta_cache) if ruta_cache.exists() else {}
    faltan = len(validacion) - len(previas)
    ajuste = cargar_resultado("fase7_tiempo")["datos"]["ajuste_a_mas_b_n"]
    segundos = ajuste["a"] + ajuste["b"] * faltan if faltan else 0
    print(f"[{args.etiqueta}] consultas nuevas: {faltan} (tope 87) · tiempo de GPU estimado: {segundos / 60:.1f} min "
          "más la carga del modelo")
    if not args.confirmar:
        return
    if faltan:
        from ayudas import cargar_modelo
        from oraculo import Oraculo

        from oraculo_ada.hardware import verificar_hardware

        verificar_hardware("t4")
        oraculo = Oraculo(cargar_modelo("qwen17b"), busqueda, validacion, cache=str(ruta_cache), lote=16,
                          presupuesto=32_000_000)
        r = oraculo.validar(config, n=None, semilla=1)
        print(f"validación con {args.etiqueta}: {r.precision:.1%}")
    nuevo = leer_cache(ruta_cache)
    if len(nuevo) != len(validacion):
        raise SystemExit(f"el caché aparte tiene {len(nuevo)} respuestas, se esperaban {len(validacion)}")
    guardar(args.etiqueta, ruta_cache, comparar(nuevo, principal, ids), {"consultas_generadas": faltan})


if __name__ == "__main__":
    main()
