"""Correr el proyecto con datos nuevos (sustentación, etapa grupal): resultados y logs en logs/datos_<fecha>/.

Tres modos:

1. ``instancias ARCHIVO`` — **modelo real (GPU, Colab T4)**. ARCHIVO tiene el formato de ``datos_visibles.json``
   (lista de instancias con ``prompt``, ``ids``, …; las marcadas ``"split": "descartada"`` se omiten). Evalúa
   ``entrega.json`` y las tres entregas por pieza de ``entregas/`` sobre esas instancias con el oráculo del curso y
   guarda la precisión, los fallos por familia y la traza (id, restricción violada) de cada una.
2. ``tabla ARCHIVO`` — **sin GPU**. ARCHIVO es una tabla de veredictos con el formato de
   ``resultados/fase7_tabla_subespacio.json`` (``opciones``, ``temperaturas``, ``ids`` y ``fallos``). Corre las tres
   piezas (Successive Halving + temperatura, coordenadas + recocido, uniforme + UCB1) y el backtracking como
   referencia exacta.
3. ``sintetico`` — **sin GPU**. Genera un caso sintético (``--modelo conjuntivo`` o ``disyuntivo``, ``--m``, ``--k``,
   ``--n``, ``--semilla``, con las temperaturas 0,0, 0,3 y 0,7) y corre lo mismo que en el modo 2.

Cada corrida escribe ``resumen.json`` y un log legible por algoritmo, con fecha, semilla y versiones.

Ejemplos:
    python scripts/correr_con_datos.py tabla resultados/fase7_tabla_subespacio.json --B 1600
    python scripts/correr_con_datos.py sintetico --modelo disyuntivo --m 5 --k 4 --n 60 --semilla 3
    python scripts/correr_con_datos.py instancias datos_ejemplo/instancias_ejemplo.json   # en Colab, con GPU
"""

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from oraculo_ada import rutas  # noqa: E402
from oraculo_ada.algoritmos.backtracking import backtracking  # noqa: E402
from oraculo_ada.algoritmos.coordenadas import ascenso_coordenadas  # noqa: E402
from oraculo_ada.algoritmos.recocido import recocido_simulado  # noqa: E402
from oraculo_ada.algoritmos.reparto import reparto_ucb1, reparto_uniforme  # noqa: E402
from oraculo_ada.algoritmos.successive_halving import costo_sh, successive_halving  # noqa: E402
from oraculo_ada.logs import (Log, _cfg, log_backtracking, log_coordenadas, log_recocido,  # noqa: E402
                              log_reparto, log_sh)
from oraculo_ada.oraculos import generar_conjuntivo, generar_disyuntivo  # noqa: E402
from oraculo_ada.oraculos.tabla import OraculoTabla  # noqa: E402

RANURAS = ["rol", "estrategia", "formato", "estilo", "cierre"]
TEMPERATURAS = (0.0, 0.3, 0.7)
RECOCIDO = {"tau0": 0.05, "alfa": 0.95, "max_propuestas": 500}
MAX_ESPACIO_EXACTO = 200_000


def carpeta_de_salida(base=None):
    base = base or rutas.dir_logs()
    nombre = f"datos_{time.strftime('%Y%m%d-%H%M%S')}"
    carpeta, i = base / nombre, 1
    while carpeta.exists():                                   # dos corridas en el mismo segundo
        i += 1
        carpeta = base / f"{nombre}_{i}"
    carpeta.mkdir(parents=True)
    return carpeta


def _guardar(carpeta, resumen):
    (carpeta / "resumen.json").write_text(json.dumps(resumen, indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- modos 2 y 3: las tres piezas sin GPU

def correr_piezas(fabricar, carpeta, *, B, semilla, n0=1, regla="piso", c_ucb1=2, descripcion=""):
    """Corre las tres piezas y el backtracking sobre oráculos nuevos de ``fabricar()`` (caché vacío en cada uno)."""
    base = fabricar()
    ranuras, n = base.ranuras, base.n
    comun = {"semilla": semilla, "directorio": carpeta}
    resumen = {"descripcion": descripcion, "semilla": semilla, "B": B, "c_ucb1": c_ucb1, "n": n, "ranuras": ranuras,
               "temperaturas": list(base.temperaturas), "piezas": {}}
    exacto = None
    tam = base.tamano_espacio(con_temperatura=True)
    if tam <= MAX_ESPACIO_EXACTO:
        o = fabricar()
        bt = backtracking(o, orden_hijos="cota")
        exacto = bt.mejor_precision
        with Log("backtracking", titulo="Referencia exacta: backtracking (temperatura 0,0)", parametros={"n": n},
                 **comun) as log:
            log_backtracking(log, bt, ranuras)
        resumen["referencia_exacta"] = {"config": bt.mejor_config, "precision": bt.mejor_precision,
                                        "nodos_explorados": bt.nodos_explorados, "nodos_peor_caso": bt.nodos_peor_caso}

    # Pieza 1: Successive Halving + temperatura (C′ = C × T)
    o = fabricar()
    cands = list(o.espacio(con_temperatura=True))
    t0 = time.perf_counter()
    sh = successive_halving(o, cands, n0=n0, semilla_instancias=semilla, regla=regla)
    seg = time.perf_counter() - t0
    with Log("sh_temperatura", titulo="Pieza 1: Successive Halving + temperatura", parametros={
            "espacio": len(cands), "temperaturas": list(o.temperaturas), "n0": n0, "regla": regla}, **comun) as log:
        q = log_sh(log, sh, regla=regla, n0=n0, n=n)
        log(f"fórmula exacta (sin reutilizar): {costo_sh(len(cands), n0, n, regla)['sin_reutilizar']}; tiempo {seg:.3f} s")
    resumen["piezas"]["sh_temperatura"] = {"config": sh.ganador, "precision": sh.precision_ganador,
                                           "consultas_rondas": q, "formula": costo_sh(len(cands), n0, n, regla)["sin_reutilizar"],
                                           "segundos": seg}

    # Pieza 2: coordenadas + recocido simulado
    o = fabricar()
    t0 = time.perf_counter()
    a3 = ascenso_coordenadas(o, presupuesto=B)
    seg = time.perf_counter() - t0
    with Log("coordenadas", titulo="Pieza 2a: búsqueda local por coordenadas (Algoritmo 3)", parametros={"B": B},
             **comun) as log:
        log_coordenadas(log, a3, ranuras)
        log(f"tiempo {seg:.3f} s")
    o = fabricar()
    t0 = time.perf_counter()
    rc = recocido_simulado(o, semilla_busqueda=semilla, presupuesto=B, **RECOCIDO)
    seg2 = time.perf_counter() - t0
    with Log("recocido", titulo="Pieza 2b: recocido simulado", parametros={"B": B, **RECOCIDO}, **comun) as log:
        log_recocido(log, rc, ranuras, **RECOCIDO)
        log(f"tiempo {seg2:.3f} s")
    resumen["piezas"]["coordenadas"] = {"config": a3.mejor_config, "precision": a3.mejor_precision,
                                        "consultas_nuevas": a3.consultas_cobradas, "segundos": seg}
    resumen["piezas"]["recocido"] = {"config": rc.mejor_config, "precision": rc.mejor_precision,
                                     "consultas_nuevas": rc.consultas_cobradas, "segundos": seg2}

    # Pieza 3: reparto uniforme + UCB1 (sobre las configuraciones a temperatura 0,0, o una muestra si son muchas)
    o = fabricar()
    cands = list(o.espacio())
    if len(cands) > 256:
        import random
        cands = random.Random(semilla).sample(cands, 256)
    real = [fabricar().evaluar(c, o.instancias).precision for c in cands]
    for nombre, f in (("uniforme", reparto_uniforme), ("ucb1", reparto_ucb1)):
        o = fabricar()
        t0 = time.perf_counter()
        r = f(o, cands, B, semilla_instancias=semilla, **({"c": c_ucb1} if nombre == "ucb1" else {}))
        seg = time.perf_counter() - t0
        with Log(nombre, titulo=f"Pieza 3: reparto {nombre}",
                 parametros={"B": B, "configuraciones": len(cands)} | ({"c": c_ucb1} if nombre == "ucb1" else {}),
                 **comun) as log:
            if not r.factible:
                log(f"no factible: B = {B} no alcanza para una consulta por configuración")
            else:
                log_reparto(log, r, cands, ranuras, B, precision_real=real)
            log(f"tiempo {seg:.3f} s")
        elegido = r.elegido if r.factible else None
        resumen["piezas"][nombre] = {"config": elegido, "factible": r.factible,
                                     "precision": None if elegido is None else real[cands.index(elegido)],
                                     "consultas_nuevas": r.consultas_cobradas, "segundos": seg}
    _guardar(carpeta, resumen)
    return resumen


def modo_tabla(ruta, args, carpeta):
    fabricar = lambda: OraculoTabla.desde_archivo(ruta)       # noqa: E731
    return correr_piezas(fabricar, carpeta, B=args.B, semilla=args.semilla, n0=args.n0, regla=args.regla, c_ucb1=args.c_ucb1,
                         descripcion=f"tabla de veredictos {ruta}")


def modo_sintetico(args, carpeta):
    def fabricar():
        if args.modelo == "disyuntivo":
            return generar_disyuntivo(args.m, args.k, args.n, args.semilla, interacciones=10, temperaturas=TEMPERATURAS)
        return generar_conjuntivo(args.m, args.k, args.n, args.semilla, interacciones=10, temperaturas=TEMPERATURAS)
    return correr_piezas(fabricar, carpeta, B=args.B, semilla=args.semilla, n0=args.n0, regla=args.regla, c_ucb1=args.c_ucb1,
                         descripcion=f"sintético {args.modelo}, m = {args.m}, k = {args.k}, n = {args.n}")


# ---------------------------------------------------------------- modo 1: modelo real

def cargar_instancias(ruta):
    d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if not (isinstance(d, list) and d and isinstance(d[0], dict) and "prompt" in d[0] and "ids" in d[0]):
        raise SystemExit(f"{ruta} no tiene el formato de datos_visibles.json (lista con 'prompt' e 'ids')")
    utiles = [x for x in d if x.get("split") != "descartada"]
    return utiles or d


def entregas_a_evaluar():
    salida = {"entrega.json": json.loads((rutas.RAIZ / "entrega.json").read_text(encoding="utf-8"))["config"]}
    for p in sorted((rutas.RAIZ / "entregas").glob("entrega_*.json")):
        salida[f"entregas/{p.name}"] = json.loads(p.read_text(encoding="utf-8"))["config"]
    return salida


def oraculo_del_curso():
    """El oráculo del curso, como en el notebook de evaluación (necesita GPU)."""
    rutas.preparar_modulos_del_curso()
    from ayudas import cargar_datos, cargar_modelo, dividir
    from oraculo import Oraculo, espacio
    try:
        from oraculo import TEMPERATURAS as temps
    except ImportError:
        temps = list(TEMPERATURAS)
    busqueda, validacion = dividir(cargar_datos(str(rutas.RAIZ / "datos_visibles.json")))
    o = Oraculo(cargar_modelo("qwen17b"), busqueda, validacion, cache=str(rutas.dir_cache() / "cache_datos_nuevos.json"),
                lote=16, presupuesto=32_000_000)
    indice = {tuple(c[r] for r in RANURAS) + (float(c.get("temperatura", 0.0)),): c for c in espacio(temps)}
    return o, indice, rutas.dir_cache() / "cache_datos_nuevos.json"


TEXTO = 150          # caracteres del texto generado que se anotan por instancia


def _corto(texto):
    t = " ".join((texto or "").split())                  # saltos de línea y espacios repetidos → un espacio
    return t[:TEXTO] + ("…" if len(t) > TEXTO else "")


def textos_de_aciertos(ruta_cache, trazas, ids_aciertos, semilla):
    """Texto generado de las instancias que acertaron, leído del caché como archivo de datos (regla 12).

    El oráculo del curso devuelve el texto solo en las trazas de los fallos. El caché guarda
    ``[aprobada, restricción violada, salida]`` con claves ``modelo|configuración|id|semilla``: una traza de esta
    misma evaluación identifica el campo de la configuración (la clave con su id y exactamente su texto), y con él
    se buscan las instancias que acertaron. Si no hubo ningún fallo, el caché no está en disco o la identificación
    es ambigua, devuelve {} y el log lo dice.
    """
    if not ids_aciertos or not trazas or not ruta_cache or not Path(ruta_cache).exists():
        return {}
    try:
        cache = json.loads(Path(ruta_cache).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    campos = {}
    for clave, valor in cache.items():
        partes = clave.split("|")
        if len(partes) == 4 and isinstance(valor, list) and len(valor) == 3:
            campos[clave] = partes
    marcas = set()
    for t in trazas:
        for clave, (_, cfg, i, sem) in campos.items():
            if i == str(t["id"]) and sem == str(semilla) and cache[clave][2] == t.get("salida"):
                marcas.add(cfg)
    if len(marcas) != 1:
        return {}
    cfg = marcas.pop()
    return {i: cache[clave][2] for clave, (_, c, i, sem) in campos.items()
            if c == cfg and sem == str(semilla) and i in ids_aciertos and cache[clave][0]}


def modo_instancias(ruta, args, carpeta, fabricar_oraculo=oraculo_del_curso):
    instancias = cargar_instancias(ruta)
    fabricado = fabricar_oraculo()
    oraculo, indice = fabricado[:2]
    ruta_cache = fabricado[2] if len(fabricado) > 2 else None
    resumen = {"archivo": str(ruta), "instancias": len(instancias), "semilla": args.semilla, "evaluaciones": {}}
    for nombre, c in entregas_a_evaluar().items():
        config = indice[tuple(c[r] for r in RANURAS) + (float(c["temperatura"]),)]
        t0 = time.perf_counter()
        r = oraculo.evaluar(config, instancias, semilla=args.semilla)
        seg = time.perf_counter() - t0
        fallos = Counter(str(t["violo"]) for t in r.trazas if t.get("violo"))
        familias = Counter(k.split(":")[0] for k in fallos.elements())
        etiqueta = Path(nombre).stem
        with Log(f"modelo_{etiqueta}", titulo=f"Modelo real: {nombre} sobre {ruta}", semilla=args.semilla,
                 parametros={"instancias": len(instancias), "config": _cfg(config, RANURAS)}, directorio=carpeta) as log:
            log(f"precisión: {100 * r.precision:.2f} % ({round(r.precision * len(instancias))} de {len(instancias)}); "
                f"tiempo {seg:.1f} s")
            log("fallos por familia: " + ", ".join(f"{f} {k}" for f, k in familias.most_common()))
            # El oráculo devuelve trazas solo de los fallos; las instancias sin traza acertaron.
            por_id = {str(t["id"]): t for t in r.trazas}
            aciertos = {str(x["id"]) for x in instancias} - set(por_id)
            textos = textos_de_aciertos(ruta_cache, r.trazas, aciertos, args.semilla)
            log(f"traza por instancia (id → resultado | primeros {TEXTO} caracteres del texto generado):")
            filas = []
            for x in instancias:
                i = str(x["id"])
                if i in por_id:
                    texto, estado = por_id[i].get("salida"), f"falla: {por_id[i].get('violo')}"
                else:
                    texto, estado = textos.get(i), "acierta"
                muestra = (f'"{_corto(texto)}"' if texto is not None else
                           "(no disponible: el oráculo solo devuelve el texto de los fallos y no se pudo leer del caché)")
                log(f"  {i} → {estado} | {muestra}")
                filas.append({"id": x["id"], "aprobada": i not in por_id, "violo": por_id.get(i, {}).get("violo"),
                              "texto_150": None if texto is None else _corto(texto)})
        resumen["evaluaciones"][nombre] = {"config": c, "precision": r.precision, "segundos": seg,
                                           "fallos_por_familia": dict(familias), "por_instancia": filas}
        print(f"{nombre:45s} {_cfg(config, RANURAS)}  PRECISIÓN {100 * r.precision:.1f} %")
    _guardar(carpeta, resumen)
    return resumen


def main(argv=None, fabricar_oraculo=oraculo_del_curso):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("modo", choices=["instancias", "tabla", "sintetico"])
    ap.add_argument("archivo", nargs="?", help="archivo de instancias (modo 1) o tabla de veredictos (modo 2)")
    ap.add_argument("--semilla", type=int, default=1)
    ap.add_argument("--B", type=int, default=1600, help="presupuesto de consultas (piezas 2 y 3)")
    ap.add_argument("--n0", type=int, default=1, help="muestra inicial de Successive Halving")
    ap.add_argument("--c-ucb1", type=float, default=2, help="constante de exploración de UCB1 (por defecto 2)")
    ap.add_argument("--regla", choices=["piso", "techo"], default="piso", help="sobrevivientes de SH (guía: piso)")
    ap.add_argument("--modelo", choices=["conjuntivo", "disyuntivo"], default="conjuntivo")
    ap.add_argument("--m", type=int, default=5)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--salida", type=Path, default=None, help="carpeta base de salida (por defecto logs/)")
    args = ap.parse_args(argv)
    if args.modo in ("instancias", "tabla") and not args.archivo:
        ap.error(f"el modo {args.modo} necesita un archivo")
    carpeta = carpeta_de_salida(args.salida)
    if args.modo == "instancias":
        resumen = modo_instancias(args.archivo, args, carpeta, fabricar_oraculo)
    elif args.modo == "tabla":
        resumen = modo_tabla(args.archivo, args, carpeta)
    else:
        resumen = modo_sintetico(args, carpeta)
    if args.modo != "instancias":
        if "referencia_exacta" in resumen:
            print(f"referencia exacta (backtracking): {_cfg(resumen['referencia_exacta']['config'], resumen['ranuras'])}"
                  f" {100 * resumen['referencia_exacta']['precision']:.1f} %")
        for nombre, p in resumen["piezas"].items():
            prec = "—" if p.get("precision") is None else f"{100 * p['precision']:.1f} %"
            print(f"{nombre:15s} {_cfg(p.get('config'), resumen['ranuras'])}  precisión {prec}")
    print("resultados y logs en", carpeta)
    return carpeta


if __name__ == "__main__":
    main()
