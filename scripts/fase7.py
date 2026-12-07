"""Fase 7: experimentos con el modelo real en Colab T4, por pasos que se pueden retomar.

Uso (desde notebooks/lanzador_fase7.ipynb, con ORACULO_DIR_CACHE y ORACULO_DIR_RESULTADOS
apuntando a Google Drive):

    python scripts/fase7.py plan                       # (local) escribe resultados/fase7_plan.json
    python scripts/fase7.py preparar --cache-original RUTA   # sin GPU
    python scripts/fase7.py tiempo      [--confirmar]  # (a) costo por consulta y tiempo contra n
    python scripts/fase7.py pendiente   [--confirmar]  # (b) evaluación pendiente (0,0,0,6,1)
    python scripts/fase7.py estrategia  [--confirmar]  # (c) dos ranuras + SH, n0 = 2, 2 rondas
    python scripts/fase7.py subespacio  [--confirmar]  # (d) subespacio con óptimo exacto
    python scripts/fase7.py entrega     [--confirmar] [--semana N]   # regla de entrega.json
    python scripts/fase7.py estado                     # qué pasos están hechos
    python scripts/fase7.py subespacio --solo-cache    # (d) sin GPU: 0 consultas nuevas o falla
    python scripts/fase7.py temperatura [--confirmar]  # ganadora con temperatura 0,3 y 0,7 (≤ 200 consultas)
    python scripts/fase7.py exportar                   # sin GPU: tabla de veredictos del subespacio
    python scripts/fase7.py verificar                  # sin GPU: caché, libro y consultas por paso

Sin ``--confirmar`` cada paso solo muestra cuántas consultas y cuánto tiempo gastaría. Con
``--confirmar`` corre con un **tope de consultas nuevas** (CLAUDE.md, regla 6): si una evaluación
lo superaría, se detiene antes de consultar al modelo. Lo ya evaluado está en el caché de Drive y
no se vuelve a cobrar, así que si la sesión se cae basta con volver a ejecutar el mismo paso; el
tope cuenta las consultas acumuladas entre sesiones (libro de consultas).

Caché: ``<ORACULO_DIR_CACHE>/cache_oraculo.json`` es el caché de la T4 **recalificado con
open-instruct a4cd966** (lo crea ``preparar`` a partir del caché original de Drive, que no se
modifica), de modo que las respuestas viejas y las nuevas tienen veredictos de la misma versión.
"""

import argparse
import hashlib
import json
import math
import os
import random
import statistics
import time
from pathlib import Path

from oraculo_ada import rutas
from oraculo_ada.algoritmos import (
    ascenso_coordenadas,
    costo_sh,
    dos_ranuras_sh,
    fuerza_bruta,
    muestra_configuraciones,
    successive_halving,
)
from oraculo_ada.algoritmos.coordenadas import HIPOTESIS_PRIMERA_ENTREGA
from oraculo_ada.algoritmos.reparto import reparto_ucb1, reparto_uniforme
from oraculo_ada.analisis.ajuste import ajustar_combinacion, pendiente_loglog
from oraculo_ada.hardware import verificar_hardware
from oraculo_ada.oraculos.base import OraculoBase
from oraculo_ada.oraculos.integridad import asegurar_cache, escribir_atomico, leer_cache, revisar_cache
from oraculo_ada.oraculos.subespacio import OraculoSubespacio, sortear_subespacio
from oraculo_ada.registro import cargar_resultado, guardar_resultado, metadatos

PLAN = {
    "descripcion": "Plan de la Fase 7 (experimentos con el modelo real en Colab T4), escrito antes de correr",
    "hardware": "Google Colab, NVIDIA T4 (regla 14); se verifica el nombre de la GPU antes de cada paso con GPU",
    "verificadores": "open-instruct a4cd966 (regla 13)",
    "modelo": {"alias": "qwen17b", "lote": 16, "presupuesto": 32_000_000, "semilla_consulta": 1},
    "cache": "caché de la T4 de la primera entrega recalificado con a4cd966 en una carpeta nueva de Drive; el "
             "original no se modifica. preparar comprueba que la recalificación cambie los 31 veredictos de la Fase 0",
    "orden": ["preparar (sin GPU)", "a) tiempo", "b) pendiente", "c) estrategia", "d) subespacio",
              "entrega (solo si c mejora al menos 3 puntos)"],
    "prioridad": "si el tiempo de Colab no alcanza, (c) va antes que (d)",
    "pasos": {
        "tiempo": {
            "objetivo": "costo por consulta en la T4 (regla 15) y comprobación de que el tiempo real crece "
                        "linealmente con n",
            "configuraciones": "4 configuraciones al azar del espacio (temperatura 0,0), semilla 7101",
            "instancias": "las primeras n de una permutación al azar de las 100 de búsqueda, semilla 7102",
            "n": [10, 25, 50, 100],
            "sin_reutilizar": "cada medición usa un caché vacío propio (carpeta fase7_tiempo/), así que genera "
                              "todas sus respuestas; no se mezcla con el caché principal",
            "calentamiento": "una evaluación de 2 instancias antes de medir (se descarta)",
            "consultas": 4 * (10 + 25 + 50 + 100) + 2,
            "tope": 4 * (10 + 25 + 50 + 100) + 2,
            "analisis": "ajuste tiempo = a + b·n por mínimos cuadrados (b = segundos por consulta marginal); "
                        "pendiente log-log; efecto del lote de 16 (el tiempo sube por escalones: ⌈n/16⌉ lotes "
                        "nominales)",
        },
        "pendiente": {
            "objetivo": "completar el camino del Algoritmo 3 con a4cd966: la única configuración que falta es "
                        "(0,0,0,6,1) (resultados/fase2_coordenadas_reproduccion.json)",
            "consultas": 100, "tope": 100,
            "si_supera": "si (0,0,0,6,1) supera a la mejor (13 %), el camino cambia y puede necesitar hasta "
                         "4.400 consultas; el paso se detiene en el tope y se pide autorización",
        },
        "estrategia": {
            "objetivo": "aplicar la estrategia elegida en la Fase 5 (resultados/fase5_estrategias.json)",
            "estrategia": "dos ranuras + Successive Halving, n0 = 2, hasta 2 rondas, desde el resultado del "
                          "Algoritmo 3 (orden de ranuras por la hipótesis de la primera entrega)",
            "semilla_instancias": "7300 (en cada ronda, '7300|ronda')",
            "consultas_por_ronda_de_filtro": costo_sh(490, 2, 100)["con_reutilizar"] + costo_sh(490, 2, 100)["completar_ganador"],
            "consultas_estimadas": "media ≈ 7.600, percentil 90 ≈ 11.200 (Fase 5, casos calibrados)",
            "tope": 15000,
            "si_se_agota": "se reporta la mejor configuración evaluada sobre las 100 instancias hasta ese momento",
        },
        "subespacio": {
            "objetivo": "óptimo exacto en un subespacio real y comparación de los algoritmos con datos reales",
            "opciones": "2 opciones por ranura elegidas al azar con semilla 7400, sin ningún otro criterio "
                        "(2^5 = 32 configuraciones, temperatura 0,0)",
            "consultas": 3200, "tope": 3200,
            "algoritmos": {
                "exacto": "fuerza bruta (el backtracking no aplica: con el modelo real no hay cota admisible)",
                "coordenadas": "Algoritmo 3 dentro del subespacio (desde la primera opción de cada ranura)",
                "successive_halving": "n0 ∈ {1, 2, 4}, permutaciones 1 a 100",
                "reparto": "uniforme y UCB1 con B = b·32, b ∈ {2, 4, 8, 16, 32}, permutaciones 1 a 100",
            },
            "costo_extra": "0: después de la fuerza bruta todo sale del caché",
        },
        "entrega": {
            "regla": "entrega.json cambia solo si la mejor configuración nueva supera a la actual por al menos "
                     "3 puntos en búsqueda (regla 16), con los verificadores a4cd966 y las mismas 100 instancias",
            "si_cambia": "validar(n=None) sobre las 87 de validación (87 consultas), escribir entrega_propuesta.json "
                         "en los resultados de Drive, copiarlo al repositorio y comprobar el notebook de evaluación "
                         "en Colab",
            "consultas": 87, "tope": 87,
        },
    },
    "estimacion": {
        "segundos_por_consulta": "2,1 (primera entrega, sin respaldo) hasta que (a) lo mida",
        "horas_efectivas_por_sesion": 3,
    },
}

SEMILLA_CONFIGS_TIEMPO, SEMILLA_PERMUTACION_TIEMPO = 7101, 7102
SEMILLA_SH, SEMILLA_SUBESPACIO = 7300, 7400
REPETICIONES_SUBESPACIO = 100                # permutaciones 1 a 100 (plan)
GANADORA = {"rol": 5, "estrategia": 7, "formato": 0, "estilo": 5, "cierre": 1}
PLAN_TEMPERATURA = {
    "descripcion": "Fase 7, experimento real (c) de las variantes: la configuración ganadora con temperatura 0,3 y 0,7",
    "configuraciones": "(5, 7, 0, 5, 1) con temperatura 0,3 y con 0,7, en ese orden",
    "instancias": "las 100 de búsqueda, todas a la vez (una evaluación por temperatura)",
    "semilla": "1: el parámetro semilla de Oraculo.evaluar (interfaz pública), el mismo de toda la búsqueda",
    "consultas": "a lo sumo 200 nuevas (tope); las que ya estén en el libro no se generan. La estrategia (c) termina "
                 "con el Algoritmo 3, cuyo último paso prueba las temperaturas, así que pueden estar ya hechas",
    "muestreo_no_determinista": "con temperatura > 0 la respuesta es una muestra aleatoria. Con la semilla fija la "
                                "evaluación se puede repetir solo si corre completa y con los mismos lotes: si se corta "
                                "a la mitad, las respuestas que falten se generan con otro estado del generador. No se "
                                "repite con otras semillas (costo); el resultado es UNA muestra por temperatura y se "
                                "reporta así, con la bitácora de la sesión",
    "comparacion": "pareada con la temperatura 0,0 de la misma configuración (en el caché, 0 consultas): instancias "
                   "que pasan con una y no con la otra, y prueba exacta de McNemar (binomial sobre los pares "
                   "discordantes, dos colas)",
    "que_permite_concluir": "con n = 100, el error estándar de una precisión cercana a 17 % es de unos 3,8 puntos; "
                            "solo diferencias grandes (del orden de 8 a 10 puntos) se distinguen del azar del muestreo "
                            "de instancias, y además está el azar de la generación. Permite: (1) completar para la "
                            "configuración nueva el paso de temperatura del Algoritmo 3; (2) decir si alguna temperatura "
                            "es claramente peor o mejor en estas 100 instancias. No permite afirmar que una temperatura "
                            "sea mejor en general ni generalizar al test privado",
    "entrega": "regla 16: entrega.json cambiaría solo si una temperatura llega a 17 % + 3 puntos = 20 % o más; como sería "
               "una sola muestra de un proceso aleatorio, en ese caso se informa al autor y no se cambia nada sin su "
               "confirmación",
    "validacion": "no se mide en este experimento",
    "tiempo_estimado": "costo fijo por evaluación más costo por consulta, de resultados/fase7_tiempo.json: "
                       "T ≈ a + b·n por evaluación",
}
NS_TIEMPO = [10, 25, 50, 100]
MARGEN_ENTREGA = 0.03
CONFIG_ACTUAL = {"rol": 0, "estrategia": 0, "formato": 0, "estilo": 5, "cierre": 1, "temperatura": 0.0}


# ---------------------------------------------------------------- apoyo

def segundos_por_consulta():
    try:
        return cargar_resultado("fase7_tiempo")["datos"]["segundos_por_consulta_marginal"], "medido en (a)"
    except FileNotFoundError:
        return 2.1, "referencia sin respaldo (2,1 s)"


def mostrar_estimacion(paso, consultas):
    spc, fuente = segundos_por_consulta()
    horas = consultas * spc / 3600
    sesiones = math.ceil(horas / PLAN["estimacion"]["horas_efectivas_por_sesion"])
    print(f"[{paso}] consultas nuevas (a lo sumo): {consultas}  ·  tiempo estimado: {horas:.2f} h "
          f"({spc:.3g} s/consulta, {fuente})  ·  sesiones de 3 h: {sesiones}")


def datos():
    rutas.preparar_modulos_del_curso()
    from ayudas import cargar_datos, dividir

    return dividir(cargar_datos(str(rutas.RAIZ / "datos_visibles.json")))


def oraculo_solo_cache(busqueda, validacion):
    from oraculo_ada.oraculos.real import OraculoReal, oraculo_curso_desde_cache, ruta_libro_consultas

    curso = oraculo_curso_desde_cache(rutas.dir_cache() / "cache_oraculo.json", busqueda, validacion)
    return OraculoReal(curso, busqueda, hardware="t4", ruta_libro=ruta_libro_consultas("t4"))


def oraculo_t4(limite):
    from oraculo_ada.oraculos.real import crear_oraculo_real

    return crear_oraculo_real("t4", directorio_cache=rutas.dir_cache(), limite_consultas_nuevas=limite)


def limite_restante(nombre_paso, oraculo, tope):
    """Tope para esta sesión = tope del paso − consultas que el paso ya gastó en sesiones anteriores."""
    inicio, gastadas = consultas_del_paso(nombre_paso, oraculo)
    if inicio is None:
        escribir_atomico(ruta_contador(nombre_paso), json.dumps({"libro_al_empezar": oraculo.total_registrado()}))
    return max(0, tope - gastadas), gastadas


def ruta_contador(nombre_paso):
    return rutas.dir_resultados() / f"fase7_{nombre_paso}_contador.json"


def respuestas_en_cache():
    ruta = rutas.dir_cache() / "cache_oraculo.json"
    return len(leer_cache(ruta)) if ruta.exists() else 0


def consultas_del_paso(nombre_paso, oraculo):
    """(libro al empezar el paso, consultas nuevas gastadas en TODO el paso, en todas las sesiones).

    Se cuenta con el mayor entre el libro y el caché: una evaluación cortada a la mitad deja en el
    caché respuestas que ya costaron GPU y que el libro todavía no anota.
    """
    ruta = ruta_contador(nombre_paso)
    if not ruta.exists():
        return None, 0
    inicio = json.loads(ruta.read_text(encoding="utf-8"))["libro_al_empezar"]
    return inicio, max(oraculo.total_registrado(), respuestas_en_cache()) - inicio


class Sesion:
    """Bitácora en resultados/fase7_sesiones.json: una entrada por ejecución con GPU.

    Si Colab corta la sesión, la entrada queda con ``fin = null`` y el último avance registrado.
    """

    def __init__(self, paso, oraculo, gastadas, restante):
        self.ruta = rutas.dir_resultados() / "fase7_sesiones.json"
        self.todas = json.loads(self.ruta.read_text(encoding="utf-8")) if self.ruta.exists() else []
        self.datos = {"paso": paso, "inicio": time.strftime("%Y-%m-%d %H:%M:%S"), "ultimo_avance": None, "fin": None,
                      "libro_al_empezar": oraculo.total_registrado(), "cache_al_empezar": respuestas_en_cache(),
                      "consultas_previas_del_paso": gastadas, "consultas_permitidas": restante,
                      "consultas_nuevas": 0, "eventos_gpu": [], "metadatos": metadatos(),
                      "asignador": os.environ.get("PYTORCH_CUDA_ALLOC_CONF")}
        self.todas.append(self.datos)
        self._ultimo = 0.0
        oraculo.al_avanzar = self.avanzar
        self._escribir()

    def _escribir(self):
        escribir_atomico(self.ruta, json.dumps(self.todas, indent=1, ensure_ascii=False))

    def avanzar(self, oraculo, forzar=False):
        if not forzar and time.monotonic() - self._ultimo < 60:
            return
        self._ultimo = time.monotonic()
        self.datos.update(ultimo_avance=time.strftime("%Y-%m-%d %H:%M:%S"), consultas_nuevas=oraculo.consultas,
                          eventos_gpu=oraculo.eventos_gpu)
        self._escribir()

    def terminar(self, oraculo, como):
        self.datos["fin"] = como
        self.avanzar(oraculo, forzar=True)


def mejor_evaluada(oraculo):
    """Mejor configuración evaluada sobre todas las instancias (de la historia del oráculo)."""
    completas = [h for h in oraculo.historial if h["instancias"] == oraculo.n and not h.get("validacion")]
    if not completas:
        return None, None
    h = max(completas, key=lambda x: x["aciertos"])
    return h["config"], h["aciertos"] / oraculo.n


# ---------------------------------------------------------------- pasos

def paso_plan(_):
    from oraculo_ada.experimentos.plan import escribir_plan

    print("plan escrito en", escribir_plan("fase7_plan", PLAN))


def paso_preparar(args):
    from oraculo_ada.oraculos.real import registrar_primera_entrega
    from oraculo_ada.oraculos.verificacion import recalificar_cache

    busqueda, validacion = datos()
    destino = rutas.dir_cache() / "cache_oraculo.json"
    esperados = json.loads((rutas.RAIZ / "resultados" / "fase0_verificacion_cache.json").read_text(encoding="utf-8"))
    esperados = esperados["B_recalificacion"]["veredictos_distintos"]
    if destino.exists():
        print("el caché recalificado ya existe:", destino)
        try:                                    # conserva lo que midió la primera vez
            previos = cargar_resultado("fase7_preparar")["datos"]["veredictos_distintos"]
            cambios = None if previos is None else [None] * previos
        except FileNotFoundError:
            cambios = None
    else:
        if not args.cache_original or not Path(args.cache_original).exists():
            raise SystemExit("falta --cache-original con el caché de la T4 de la primera entrega")
        cambios = recalificar_cache(args.cache_original, destino, busqueda + validacion)
        if len(cambios) != esperados:
            destino.unlink()
            raise SystemExit(f"la recalificación cambió {len(cambios)} veredictos y en la Fase 0 fueron {esperados}: "
                             "los verificadores no son a4cd966")
    o = oraculo_solo_cache(busqueda, validacion)
    if o.total_registrado() == 0:
        registrar_primera_entrega(o, rutas.RAIZ / "resultados" / "registro_busqueda.csv", busqueda,
                                  config_validada=o.config([0, 0, 0, 5, 1]), n_validacion=len(validacion))
    actual = o.evaluar(o.config([0, 0, 0, 5, 1])).precision
    if (rutas.dir_resultados() / "fase7_preparar.json").exists():
        # Volver a correr preparar no reescribe su resultado: es el registro de la primera preparación (el 3-dic
        # una nueva ejecución lo reescribió con el libro de ese día; el repositorio conserva el original).
        print(f"preparar ya estaba hecho; resultado sin cambios. Hoy: {o.total_registrado()} consultas en el libro; "
              f"(0,0,0,5,1) = {actual:.0%} en búsqueda (a4cd966)")
        return
    guardar_resultado("fase7_preparar", descripcion="Fase 7: caché de la T4 recalificado con a4cd966 y libro de "
                      "consultas de la primera entrega", parametros={"cache_original": args.cache_original},
                      semilla=None, datos={"veredictos_distintos": None if cambios is None else len(cambios),
                                           "esperados_fase0": esperados, "consultas_en_libro": o.total_registrado(),
                                           "precision_configuracion_actual": actual})
    print(f"listo: {o.total_registrado()} consultas en el libro; (0,0,0,5,1) = {actual:.0%} en búsqueda (a4cd966)")


def paso_tiempo(args):
    busqueda, validacion = datos()
    import oraculo as curso

    plan = PLAN["pasos"]["tiempo"]
    espacio_base = OraculoBase(list(curso.CATALOGO), {r: range(len(curso.CATALOGO[r])) for r in curso.CATALOGO}, [])
    configs = muestra_configuraciones(espacio_base, 4, SEMILLA_CONFIGS_TIEMPO)
    orden = random.Random(SEMILLA_PERMUTACION_TIEMPO).sample(busqueda, len(busqueda))
    ruta_progreso = rutas.dir_resultados() / "fase7_tiempo_progreso.json"
    progreso = json.loads(ruta_progreso.read_text(encoding="utf-8")) if ruta_progreso.exists() else []
    hechas = {(p["config_indice"], p["n"]) for p in progreso}
    faltan = sum(n for j in range(4) for n in NS_TIEMPO if (j, n) not in hechas)
    mostrar_estimacion("tiempo", faltan + (2 if faltan else 0))
    if not args.confirmar or not faltan:
        if not faltan:
            print("todas las mediciones están hechas")
        return
    import torch
    from ayudas import cargar_modelo

    verificar_hardware("t4")
    modelo = cargar_modelo("qwen17b")
    oficial = {tuple(c[r] for r in curso.RANURAS) + (c["temperatura"],): c for c in curso.espacio()}
    def config_oficial(c):
        return oficial[tuple(c[r] for r in curso.RANURAS) + (c["temperatura"],)]
    curso.Oraculo(modelo, busqueda, cache=None, lote=16, presupuesto=32_000_000).evaluar(
        config_oficial(configs[0]), orden[:2])                     # calentamiento (se descarta)
    carpeta = rutas.dir_cache() / "fase7_tiempo"
    carpeta.mkdir(exist_ok=True)
    for j, c in enumerate(configs):
        for n in NS_TIEMPO:
            if (j, n) in hechas:
                continue
            ruta = carpeta / f"c{j}_n{n}.json"
            ruta.unlink(missing_ok=True)                            # caché vacío: genera todas las respuestas
            o = curso.Oraculo(modelo, busqueda, validacion, cache=str(ruta), lote=16, presupuesto=32_000_000)
            torch.cuda.synchronize()
            t0 = time.perf_counter()
            r = o.evaluar(config_oficial(c), orden[:n], semilla=1)
            torch.cuda.synchronize()
            seg = time.perf_counter() - t0
            progreso.append({"config_indice": j, "config": c, "n": n, "segundos": seg, "segundos_por_consulta": seg / n,
                             "precision": r.precision, "lotes_nominales": math.ceil(n / 16)})
            ruta_progreso.write_text(json.dumps(progreso, indent=1), encoding="utf-8")
            print(f"config {j} n={n}: {seg:.1f} s ({seg / n:.2f} s/consulta)", flush=True)
    # análisis
    por_n = {n: [p["segundos"] for p in progreso if p["n"] == n] for n in NS_TIEMPO}
    medias = [statistics.fmean(por_n[n]) for n in NS_TIEMPO]
    a, b = ajustar_combinacion(medias, [[1] * len(NS_TIEMPO), NS_TIEMPO])
    guardar_resultado("fase7_tiempo", descripcion="Fase 7 (a): tiempo real en la T4 contra n, sin caché, y costo "
                      "por consulta", parametros=plan,
                      semilla={"configuraciones": SEMILLA_CONFIGS_TIEMPO, "instancias": SEMILLA_PERMUTACION_TIEMPO},
                      datos={"mediciones": progreso, "n": NS_TIEMPO, "segundos_medios": medias,
                             "ajuste_a_mas_b_n": {"a": a, "b": b}, "segundos_por_consulta_marginal": b,
                             "segundos_por_consulta_n100": statistics.fmean(p["segundos_por_consulta"]
                                                                           for p in progreso if p["n"] == 100),
                             "pendiente_loglog": pendiente_loglog(NS_TIEMPO, medias)})
    print(f"costo por consulta (marginal): {b:.3f} s; pendiente log-log {pendiente_loglog(NS_TIEMPO, medias):.3f}")


def ya_completo(nombre_paso):
    """Un paso terminado no se repite: su conteo de consultas ya incluiría lo gastado por los siguientes."""
    try:
        hecho = cargar_resultado(f"fase7_{nombre_paso}")["datos"].get("completo", False)
    except FileNotFoundError:
        return False
    if hecho:
        print(f"[{nombre_paso}] ya está completo (resultados/fase7_{nombre_paso}.json); no se repite")
    return hecho


def paso_pendiente(args):
    """Rama ``sustentacion-regla1``: la búsqueda local de la grupal (Algoritmo 3 desde (0, 0, 0, 0, 0), misma
    hipótesis, 100 instancias de búsqueda) con la Regla 1 de coordenadas activada (``regla1=True``).

    Corre solo desde el caché de la T4 (``cache_oraculo.json`` y el libro de consultas, sin cargar el modelo) con
    B = 0 consultas nuevas: si alguna evaluación no está en el caché, se detiene antes de consultarla y lo dice.
    Guarda ``resultados/fase7_pendiente_regla1.json``; el ``fase7_pendiente.json`` de la grupal no se toca.
    """
    if getattr(args, "gpu", False):
        return pendiente_regla1_gpu(args)
    print("[pendiente + Regla 1] consultas nuevas: 0 (solo caché de la T4; B = 0)")
    if not args.confirmar:
        return
    busqueda, validacion = datos()
    o = oraculo_solo_cache(busqueda, validacion)
    o.limite_consultas_nuevas = 0                              # protección adicional del oráculo
    r = ascenso_coordenadas(o, hipotesis=HIPOTESIS_PRIMERA_ENTREGA, presupuesto=0, regla1=True)
    completo = not r.presupuesto_agotado
    for d in r.decisiones:
        print("  " + d)
    reglas = [f for f in r.registro if "(regla 1)" in f["fase"]]
    print(f"  evaluaciones: {r.evaluaciones} ({len(reglas)} de la Regla 1) · pasadas: {r.pasadas} · "
          f"convergió: {r.convergio}")
    if not completo:
        print("DETENIDA: la siguiente evaluación no está en el caché (B = 0); no se consultó al modelo")
    datos_r = {"mejor_config": r.mejor_config, "mejor_precision": r.mejor_precision,
               "movimientos": r.movimientos, "evaluaciones": r.evaluaciones, "pasadas": r.pasadas,
               "convergio": r.convergio, "registro": r.registro, "presupuesto": 0,
               "completo": completo, "consultas_nuevas_sesion": o.consultas}
    guardar_resultado("fase7_pendiente_regla1",
                      descripcion="Sustentación, Regla 1 de coordenadas: Algoritmo 3 de la grupal con prueba de "
                                  "cualquier ranura al terminar cada pasada, desde el caché de la T4 (B = 0)",
                      parametros={**PLAN["pasos"]["pendiente"], "regla1": True, "presupuesto": 0,
                                  "cache": "cache_oraculo.json (T4)"},
                      semilla=1, datos=datos_r)
    print(("completa" if completo else "DETENIDA (B = 0)"), "· consultas nuevas:", o.consultas, "· mejor:",
          r.mejor_config, r.mejor_precision)


ARCHIVOS_COPIA = ("cache_oraculo.json", "libro_consultas_t4.json")


def pendiente_regla1_gpu(args):
    """``pendiente --gpu --B N``: la búsqueda local con la Regla 1 con el modelo real (T4) y B consultas nuevas.

    - Trabaja sobre una COPIA del caché y del libro de consultas (``--cache-copia``; por defecto
      ``<carpeta del caché>/../cache_regla1``). La copia se hace una sola vez, la primera vez; el caché y el libro
      oficiales de la Fase 7 (``ORACULO_DIR_CACHE``) solo se leen al copiarlos y nunca se escriben.
    - B cuenta las consultas nuevas de TODAS las sesiones de esta corrida: el contador
      ``contador_regla1.json`` de la copia guarda el libro al empezar; quedan B − (libro ahora − libro al empezar).
    - Retomable: si Colab corta, se vuelve a correr el mismo comando. El algoritmo es determinista y lo ya
      generado está en el caché de la copia (cuesta 0), así que repite el camino y sigue donde quedó.
    - Resultado, bitácora de sesiones y log de eventos de GPU van a la copia (no a los resultados oficiales).
    """
    import shutil

    if args.B is None or args.B < 0:
        raise SystemExit("falta --B (consultas nuevas permitidas en total para esta corrida)")
    oficial = rutas.dir_cache()
    copia = Path(args.cache_copia) if args.cache_copia else oficial.parent / "cache_regla1"
    if copia.resolve() == oficial.resolve():
        raise SystemExit("la copia no puede ser la carpeta del caché oficial")
    contador = copia / "contador_regla1.json"
    previo = json.loads(contador.read_text(encoding="utf-8")) if contador.exists() else None
    spc, fuente = segundos_por_consulta()
    print(f"[pendiente + Regla 1, GPU] copia del caché: {copia}")
    print(f"[pendiente + Regla 1, GPU] B = {args.B} consultas nuevas en total"
          + (f"; ya gastadas en sesiones anteriores: se calcula al cargar" if previo else "")
          + f"  ·  a lo sumo {args.B * spc / 3600:.2f} h ({spc:.3g} s/consulta, {fuente})")
    if not args.confirmar:
        print("(sin --confirmar no se carga el modelo ni se consulta)")
        return
    if not (copia / "cache_oraculo.json").exists():
        copia.mkdir(parents=True, exist_ok=True)
        for nombre in ARCHIVOS_COPIA:
            if not (oficial / nombre).exists():
                raise SystemExit(f"falta {oficial / nombre}")
            shutil.copyfile(oficial / nombre, copia / f"{nombre}.tmp")
            (copia / f"{nombre}.tmp").replace(copia / nombre)
        print(f"copiados {', '.join(ARCHIVOS_COPIA)} de {oficial} a {copia}")
    o, busqueda, _ = oraculo_t4_en(copia)
    if previo is None:
        previo = {"libro_al_empezar": o.total_registrado(), "inicio": time.strftime("%Y-%m-%d %H:%M:%S")}
        escribir_atomico(contador, json.dumps(previo))
    gastadas = o.total_registrado() - previo["libro_al_empezar"]
    restante = max(0, args.B - gastadas)
    o.limite_consultas_nuevas = restante                       # protección adicional del oráculo
    print(f"consultas nuevas en sesiones anteriores: {gastadas}; B = {args.B}; quedan {restante}", flush=True)
    bitacora = copia / "sesiones_regla1.json"
    sesiones = json.loads(bitacora.read_text(encoding="utf-8")) if bitacora.exists() else []
    sesion = {"inicio": time.strftime("%Y-%m-%d %H:%M:%S"), "B": args.B, "gastadas_antes": gastadas,
              "permitidas": restante, "fin": None, "consultas_nuevas": 0, "metadatos": metadatos()}
    sesiones.append(sesion)
    escribir_atomico(bitacora, json.dumps(sesiones, indent=1, ensure_ascii=False))

    def avanzar(oraculo):
        sesion.update(consultas_nuevas=oraculo.consultas, ultimo_avance=time.strftime("%Y-%m-%d %H:%M:%S"))
        escribir_atomico(bitacora, json.dumps(sesiones, indent=1, ensure_ascii=False))
    o.al_avanzar = avanzar

    def al_evaluar(f):
        print(f"  {f['paso']:>3} {f['fase']:<22} {f['ranura_probada']:<11} "
              f"{tuple(f['config'][r] for r in o.ranuras)} T={f['config'].get('temperatura', 0.0)} "
              f"→ {100 * f['precision']:.0f} %  (nuevas: {f['consultas_nuevas']})", flush=True)

    t0 = time.perf_counter()
    r = ascenso_coordenadas(o, hipotesis=HIPOTESIS_PRIMERA_ENTREGA, presupuesto=restante, regla1=True,
                            al_evaluar=al_evaluar)
    completo = not r.presupuesto_agotado
    sesion["fin"] = "completo" if completo else "B agotado"
    avanzar(o)
    for d in r.decisiones:
        print("  " + d)
    datos_r = {"mejor_config": r.mejor_config, "mejor_precision": r.mejor_precision, "completo": completo,
               "movimientos": r.movimientos, "evaluaciones": r.evaluaciones, "pasadas": r.pasadas,
               "convergio": r.convergio, "registro": r.registro, "B": args.B,
               "consultas_nuevas_sesion": o.consultas, "consultas_nuevas_sesiones_previas": gastadas,
               "consultas_nuevas_total": gastadas + o.consultas, "segundos_sesion": time.perf_counter() - t0,
               "cache": str(copia)}
    guardar_resultado("fase7_pendiente_regla1_gpu",
                      descripcion="Sustentación, Regla 1 de coordenadas con el modelo real (T4), sobre una copia "
                                  "del caché de la Fase 7, con B consultas nuevas en total",
                      parametros={**PLAN["pasos"]["pendiente"], "regla1": True, "B": args.B},
                      semilla=1, datos=datos_r, directorio=copia)
    print("=" * 78)
    print("Juan Felipe Henao · INDIVIDUAL · búsqueda local con Regla 1 (T4, modelo real)")
    print(("COMPLETA" if completo else f"DETENIDA: B = {args.B} no alcanza para la siguiente evaluación; "
           "se retoma con un B mayor"))
    if r.mejor_config:
        print(f"Configuración elegida: {tuple(r.mejor_config[x] for x in o.ranuras)} "
              f"T={r.mejor_config.get('temperatura', 0.0)}")
        print(f"Precisión sobre las {o.n} instancias de búsqueda: {100 * r.mejor_precision:.0f} %")
    print(f"Consultas nuevas: {o.consultas} en esta sesión, {gastadas + o.consultas} en total de B = {args.B}")
    print(f"Resultado: {copia / 'fase7_pendiente_regla1_gpu.json'}")
    print("=" * 78)


def oraculo_t4_en(directorio):
    from oraculo_ada.oraculos.real import crear_oraculo_real

    return crear_oraculo_real("t4", directorio_cache=directorio)


def paso_estrategia(args):
    """Rama ``sustentacion-regla1``: la misma estrategia de la grupal (dos ranuras + SH, n0 = 2, 2 rondas, mismas
    semillas, 100 instancias de búsqueda) con la Regla 1 activada en ``successive_halving``.

    Corre solo desde el caché de la T4 (``cache_oraculo.json`` y el libro de consultas en Drive, sin cargar el
    modelo) con presupuesto B = 0 consultas nuevas: si alguna evaluación no estuviera en el caché, se detiene
    antes de consultarla (``PresupuestoAgotado``) y lo informa. El resultado va a
    ``resultados/fase7_estrategia_regla1.json``; el de la grupal (``fase7_estrategia.json``) no se toca.
    """
    print("[estrategia + Regla 1] consultas nuevas: 0 (solo caché de la T4; B = 0)")
    if not args.confirmar:
        return
    busqueda, validacion = datos()
    o = oraculo_solo_cache(busqueda, validacion)
    o.limite_consultas_nuevas = 0                              # protección adicional del oráculo
    t0 = time.perf_counter()
    r = dos_ranuras_sh(o, n0=2, rondas=2, semilla_instancias=SEMILLA_SH, hipotesis=HIPOTESIS_PRIMERA_ENTREGA,
                       presupuesto=0)
    completo, historia = not r["presupuesto_agotado"], r["historia"]
    config, p = mejor_evaluada(o)
    for h in historia:
        if "regla1" in h:
            print(f"{h['etapa']}: {len(h['vecinos']) if isinstance(h['vecinos'], list) else h['vecinos']} vecinos; "
                  f"ganador tras la Regla 1 {h['ganador']} con {h['precision_ganador']}; adoptado: {h['adoptado']}")
            for x in h["regla1"]:
                print(f"   Regla 1: {x['vecino']} → {x['precision']}" + ("  ACEPTADO" if x["aceptado"] else ""))
        else:
            print(f"{h['etapa']}: {h['config']} con {h['precision']}")
    guardar_resultado("fase7_estrategia_regla1",
                      descripcion="Sustentación, Regla 1: dos ranuras + SH (n0 = 2, 2 rondas) con mejora de una "
                                  "ranura al final de SH, desde el caché de la T4 (B = 0 consultas nuevas)",
                      parametros={**PLAN["pasos"]["estrategia"], "regla1": True, "presupuesto": 0,
                                  "cache": "cache_oraculo.json (T4)"},
                      semilla={"instancias": SEMILLA_SH},
                      datos={"completo": completo, "mejor_config": config, "mejor_precision": p, "historia": historia,
                             "consultas_nuevas_sesion": o.consultas, "consultas_solicitadas": r["consultas_solicitadas"],
                             "segundos_sesion": time.perf_counter() - t0})
    print(("completa" if completo else "DETENIDA: falta algo en el caché (B = 0)"), "· consultas nuevas:",
          o.consultas, "· mejor:", config, p)


def faltan_en_subespacio(oraculo, opciones):
    """Consultas del subespacio que el libro no tiene."""
    sub = OraculoSubespacio(oraculo, opciones, temperatura=0.0)
    return sum(oraculo.costo_evaluacion(c) for c in sub.espacio())


def paso_subespacio(args):
    tope = PLAN["pasos"]["subespacio"]["tope"]
    busqueda, validacion = datos()
    previo = oraculo_solo_cache(busqueda, validacion)            # sin modelo: solo para contar lo ya evaluado
    opciones = sortear_subespacio(previo, 2, SEMILLA_SUBESPACIO)
    faltan = faltan_en_subespacio(previo, opciones)
    print("opciones del subespacio (semilla 7400):", opciones)
    mostrar_estimacion("subespacio", faltan)
    if args.solo_cache and faltan:
        raise SystemExit(f"--solo-cache: faltan {faltan} consultas del subespacio en el libro; no se generó nada")
    if not args.confirmar and not args.solo_cache:
        return
    if faltan:                                                   # única parte que usa la GPU
        o, _, _ = oraculo_t4(None)
        restante, gastadas = limite_restante("subespacio", o, tope)
        o.limite_consultas_nuevas = restante                     # protección adicional del oráculo
        sesion = Sesion("subespacio", o, gastadas, restante)
        fb = fuerza_bruta(OraculoSubespacio(o, opciones, temperatura=0.0), presupuesto=restante)
        sesion.terminar(o, "tope (fuerza bruta)" if fb.presupuesto_agotado else "fuerza bruta completa")
        if fb.presupuesto_agotado:
            guardar_resultado("fase7_subespacio", descripcion="Fase 7 (d): detenido en el tope", parametros={},
                              semilla=SEMILLA_SUBESPACIO,
                              datos={"completo": False, "configuraciones_evaluadas": fb.configuraciones_evaluadas})
            print("DETENIDO EN EL TOPE")
            return
    analizar_subespacio(oraculo_solo_cache(busqueda, validacion), opciones)


def analizar_subespacio(o, opciones):
    """Óptimo exacto y comparación de algoritmos, solo desde el caché (sin modelo ni GPU).

    Si alguna respuesta falta, falla sin escribir resultado: por el libro (tope de 0 consultas
    nuevas, ``PresupuestoAgotado``) o por el caché (``ConsultaFueraDeCache``: no hay modelo).
    """
    cache = rutas.dir_cache() / "cache_oraculo.json"
    huella = hashlib.sha256(cache.read_bytes()).hexdigest()
    libro = o.total_registrado()
    o.limite_consultas_nuevas = 0
    sub = OraculoSubespacio(o, opciones, temperatura=0.0)
    fb = fuerza_bruta(sub)
    assert not fb.presupuesto_agotado and fb.consultas_cobradas == 0
    verdad = {sub.clave(c): sub.evaluar(c).precision for c in sub.espacio()}
    mejor = max(verdad.values())
    # Comparaciones sobre configuraciones ya evaluadas: el presupuesto de cada algoritmo cuenta
    # sus consultas propias (como si empezara con el caché vacío), no las nuevas para el caché.
    reps = REPETICIONES_SUBESPACIO
    coord = ascenso_coordenadas(sub, hipotesis=HIPOTESIS_PRIMERA_ENTREGA, presupuesto=len(verdad) * sub.n,
                                modo_presupuesto="propias")
    comparacion = {"coordenadas": {"config": coord.mejor_config, "precision": coord.mejor_precision,
                                   "regret": mejor - coord.mejor_precision,
                                   "consultas_si_fuera_nuevo": coord.configuraciones_distintas() * sub.n}}
    candidatos = list(sub.espacio())
    for n0 in (1, 2, 4):
        B_sh = costo_sh(32, n0, sub.n)["con_reutilizar"]
        regrets = [mejor - verdad[sub.clave(successive_halving(sub, candidatos, n0=n0, semilla_instancias=s,
                                                                evaluar_ganador=False, presupuesto=B_sh,
                                                                modo_presupuesto="propias").ganador)]
                   for s in range(1, reps + 1)]
        comparacion[f"successive_halving_n0_{n0}"] = {"prob_elegir_mejor": sum(r <= 1e-12 for r in regrets) / reps,
                                                      "regret_medio": statistics.fmean(regrets),
                                                      "consultas": costo_sh(32, n0, sub.n)["con_reutilizar"]}
    for nombre, funcion in (("uniforme", reparto_uniforme), ("ucb1", reparto_ucb1)):
        for b in (2, 4, 8, 16, 32):
            regrets = [mejor - verdad[sub.clave(funcion(sub, candidatos, 32 * b, semilla_instancias=s,
                                                        modo_presupuesto="propias").elegido)]
                       for s in range(1, reps + 1)]
            comparacion[f"{nombre}_B{32 * b}"] = {"prob_elegir_mejor": sum(r <= 1e-12 for r in regrets) / reps,
                                                  "regret_medio": statistics.fmean(regrets), "presupuesto": 32 * b}
    if o.consultas or o.total_registrado() != libro or hashlib.sha256(cache.read_bytes()).hexdigest() != huella:
        raise RuntimeError("el análisis desde el caché gastó consultas o cambió el caché: no se escribe el resultado")
    guardar_resultado("fase7_subespacio", descripcion="Fase 7 (d): subespacio real con óptimo exacto y comparación "
                      "de algoritmos", parametros=PLAN["pasos"]["subespacio"],
                      semilla={"subespacio": SEMILLA_SUBESPACIO, "permutaciones": f"1 a {reps}"},
                      datos={"completo": True, "opciones": opciones, "temperatura": 0.0, "optimo": mejor, "optimas": fb.optimas,
                             "precision_por_configuracion": {",".join(map(str, k)): v for k, v in verdad.items()},
                             "comparacion": comparacion, "consultas_nuevas_del_analisis": o.consultas,
                             "cache_sin_cambios_sha256": huella, "consultas_en_libro": libro,
                             "consultas_generadas_en_todo_el_paso": consultas_del_paso("subespacio", o)[1]})
    print(f"óptimo exacto del subespacio: {mejor:.0%}; Algoritmo 3: {coord.mejor_precision:.0%}; consultas nuevas del "
          f"análisis: {o.consultas}; caché sin cambios ({respuestas_en_cache()} respuestas)")


def paso_exportar(_):
    """Sin GPU: tabla de veredictos (configuración × instancia) del subespacio, para OraculoTabla."""
    busqueda, validacion = datos()
    o = oraculo_solo_cache(busqueda, validacion)
    opciones = sortear_subespacio(o, 2, SEMILLA_SUBESPACIO)
    faltan = faltan_en_subespacio(o, opciones)
    if faltan:
        raise SystemExit(f"exportar: faltan {faltan} consultas del subespacio en el libro; no se generó nada")
    o.limite_consultas_nuevas = 0
    sub = OraculoSubespacio(o, opciones, temperatura=0.0)
    fallos = {",".join(map(str, sub.clave(c))): {str(t["id"]): t["violo"] for t in sub.evaluar(c).trazas}
              for c in sub.espacio()}
    precisiones = {k: 1 - len(f) / sub.n for k, f in fallos.items()}
    medidas = cargar_resultado("fase7_subespacio")["datos"]["precision_por_configuracion"]
    if o.consultas or any(abs(medidas[k] - v) > 1e-9 for k, v in precisiones.items()) or len(medidas) != len(fallos):
        raise RuntimeError("la tabla no coincide con fase7_subespacio.json o gastó consultas: no se escribe")
    guardar_resultado("fase7_tabla_subespacio", descripcion="Fase 7 (d): veredictos por instancia del subespacio real "
                      "(T4, temperatura 0,0), leídos del caché", parametros={"opciones": "2 por ranura, semilla 7400"},
                      semilla=SEMILLA_SUBESPACIO,
                      datos={"opciones": opciones, "temperaturas": [0.0], "ids": [str(x["id"]) for x in busqueda],
                             "fallos": fallos, "consultas_nuevas": o.consultas})
    print(f"tabla escrita: {len(fallos)} configuraciones × {sub.n} instancias; consultas nuevas: {o.consultas}")


def paso_entrega(args):
    est = cargar_resultado("fase7_estrategia")["datos"]
    o_actual = cargar_resultado("fase7_preparar")["datos"]["precision_configuracion_actual"]
    nueva, p = est["mejor_config"], est["mejor_precision"]
    cambia = p is not None and p >= o_actual + MARGEN_ENTREGA - 1e-12
    print(f"actual {o_actual:.0%} · nueva {p:.0%} {nueva} · ¿cambia? {cambia} (margen {MARGEN_ENTREGA:.0%})")
    if not cambia:
        guardar_resultado("fase7_entrega", descripcion="Fase 7: regla de entrega.json", parametros=PLAN["pasos"]["entrega"],
                          semilla=None, datos={"cambia": False, "actual": o_actual, "nueva": nueva, "precision_nueva": p})
        return
    mostrar_estimacion("entrega", PLAN["pasos"]["entrega"]["tope"])
    if not args.confirmar:
        return
    if args.semana is None:
        raise SystemExit("indique --semana para entrega.json")
    o, _, validacion = oraculo_t4(PLAN["pasos"]["entrega"]["tope"])    # tope de 87 consultas nuevas
    val = o.validar(o.config([nueva[r] for r in o.ranuras], temperatura=nueva["temperatura"]), n=None)
    propuesta = {"grupo": "G01", "config": {r: nueva[r] for r in o.ranuras} | {"temperatura": nueva["temperatura"]},
                 "semana": args.semana}
    (rutas.dir_resultados() / "entrega_propuesta.json").write_text(json.dumps(propuesta, indent=1), encoding="utf-8")
    guardar_resultado("fase7_entrega", descripcion="Fase 7: regla de entrega.json", parametros=PLAN["pasos"]["entrega"],
                      semilla=1, datos={"cambia": True, "actual": o_actual, "nueva": nueva, "precision_nueva": p,
                                        "validacion": {"aciertos": val.aciertos, "instancias": val.n,
                                                       "precision": val.precision}, "propuesta": propuesta})
    print("entrega_propuesta.json escrito; validación:", f"{val.precision:.1%}")


def paso_temperatura(args):
    """Experimento real pequeño: la ganadora con temperatura 0,3 y 0,7 (plan en resultados/fase7_temperatura_plan.json)."""
    ruta_plan = rutas.RAIZ / "resultados" / "fase7_temperatura_plan.json"
    if args.plan:
        from oraculo_ada.experimentos.plan import escribir_plan

        print("plan escrito en", escribir_plan("fase7_temperatura_plan", PLAN_TEMPERATURA))
        return
    guardado = json.loads(ruta_plan.read_text(encoding="utf-8"))
    if {k: guardado.get(k) for k in PLAN_TEMPERATURA} != PLAN_TEMPERATURA:
        raise SystemExit("el plan del repositorio no coincide con el del código (regla 16)")
    huella = hashlib.sha256(ruta_plan.read_bytes()).hexdigest()
    busqueda, validacion = datos()
    previo = oraculo_solo_cache(busqueda, validacion)
    configs = {t: previo.config([GANADORA[r] for r in previo.ranuras], temperatura=t) for t in (0.0, 0.3, 0.7)}
    faltan = {t: previo.costo_evaluacion(c) for t, c in configs.items()}
    if faltan[0.0]:
        raise SystemExit("la ganadora con temperatura 0,0 no está completa en el libro")
    ajuste = cargar_resultado("fase7_tiempo")["datos"]["ajuste_a_mas_b_n"]
    segundos = sum(ajuste["a"] + ajuste["b"] * f for t, f in faltan.items() if f)
    print(f"[temperatura] consultas nuevas: 0,3 → {faltan[0.3]}, 0,7 → {faltan[0.7]} (tope 200) · tiempo de GPU "
          f"estimado: {segundos / 60:.1f} min (T ≈ {ajuste['a']:.1f} s + {ajuste['b']:.3f} s·n por evaluación, "
          "más la carga del modelo)")
    if not args.confirmar:
        return
    if any(faltan.values()):
        o, _, _ = oraculo_t4(None)
        o.limite_consultas_nuevas = 200
        sesion = Sesion("temperatura", o, 0, 200)
        for t in (0.3, 0.7):
            o.evaluar(configs[t])
        sesion.terminar(o, "completo")
    o = oraculo_solo_cache(busqueda, validacion)
    o.limite_consultas_nuevas = 0
    pasa = {}
    for t, c in configs.items():
        r = o.evaluar(c)
        pasa[t] = {x["id"] for x in busqueda} - {x["id"] for x in r.trazas}
    resultado = {"precision": {str(t): len(p) / len(busqueda) for t, p in pasa.items()}, "consultas_nuevas_analisis": o.consultas,
                 "generadas": {str(t): f for t, f in faltan.items()}, "plan_sha256": huella, "comparacion_con_0": {}}
    for t in (0.3, 0.7):
        solo_t, solo_0 = len(pasa[t] - pasa[0.0]), len(pasa[0.0] - pasa[t])
        d = solo_t + solo_0
        cola = sum(math.comb(d, i) for i in range(min(solo_t, solo_0) + 1)) / 2 ** d if d else 1.0
        resultado["comparacion_con_0"][str(t)] = {"pasan_solo_con_t": solo_t, "pasan_solo_con_0": solo_0,
                                                  "p_mcnemar_exacta": min(1.0, 2 * cola)}
    mejor = max((0.3, 0.7), key=lambda t: len(pasa[t]))
    resultado["supera_margen_de_entrega"] = len(pasa[mejor]) / len(busqueda) >= resultado["precision"]["0.0"] + MARGEN_ENTREGA - 1e-12
    guardar_resultado("fase7_temperatura", descripcion=PLAN_TEMPERATURA["descripcion"], parametros=PLAN_TEMPERATURA,
                      semilla=1, datos=resultado)
    print(json.dumps(resultado, indent=1))


def paso_verificar(_):
    """Sin GPU: integridad del caché, coherencia con el libro y consultas gastadas por paso."""
    busqueda, validacion = datos()
    ruta = rutas.dir_cache() / "cache_oraculo.json"
    asegurar_cache(ruta)
    revision = revisar_cache(ruta)
    o = oraculo_solo_cache(busqueda, validacion)
    fuera = o.reconciliar_con_cache(ruta, busqueda + validacion)
    pasos = {}
    for nombre in ("pendiente", "estrategia", "subespacio"):
        inicio, gastadas = consultas_del_paso(nombre, o)
        if inicio is not None:
            pasos[nombre] = {"libro_al_empezar": inicio, "consultas_gastadas": gastadas,
                             "segun_libro": o.total_registrado() - inicio,
                             "segun_cache": revision["respuestas"] - inicio, "tope": PLAN["pasos"][nombre]["tope"]}
    datos_v = {"cache": revision, "consultas_en_libro": o.total_registrado(),
               "consultas_del_libro_que_no_estaban_en_el_cache": fuera, "consultas_por_paso": pasos}
    guardar_resultado("fase7_verificacion", descripcion="Fase 7: integridad del caché y consultas por paso (sin GPU)",
                      parametros={}, semilla=None, datos=datos_v)
    print(json.dumps(datos_v, indent=1, ensure_ascii=False))
    print("(con varios pasos empezados, el conteo del primero incluye lo gastado después por los otros)")


def paso_estado(_):
    for nombre in ("preparar", "tiempo", "pendiente", "estrategia", "subespacio", "entrega"):
        try:
            d = cargar_resultado(f"fase7_{nombre}")["datos"]
            print(f"{nombre:11s} hecho" + ("" if d.get("completo", True) else " (INCOMPLETO)"))
        except FileNotFoundError:
            print(f"{nombre:11s} pendiente")


PASOS = {"plan": paso_plan, "preparar": paso_preparar, "tiempo": paso_tiempo, "pendiente": paso_pendiente,
         "estrategia": paso_estrategia, "subespacio": paso_subespacio, "entrega": paso_entrega, "estado": paso_estado,
         "verificar": paso_verificar, "exportar": paso_exportar,
         "temperatura": paso_temperatura}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("paso", choices=list(PASOS))
    ap.add_argument("--confirmar", action="store_true", help="autoriza el gasto de GPU del paso")
    ap.add_argument("--plan", action="store_true", help="(temperatura) escribe el plan del experimento")
    ap.add_argument("--solo-cache", action="store_true", help="(d) sin modelo: todo del caché o falla")
    ap.add_argument("--cache-original", help="(preparar) caché de la T4 de la primera entrega")
    ap.add_argument("--semana", type=int, help="(entrega) semana para entrega.json")
    ap.add_argument("--gpu", action="store_true", help="(pendiente) Regla 1 con el modelo real sobre una copia del caché")
    ap.add_argument("--B", type=int, help="(pendiente --gpu) consultas nuevas permitidas en total")
    ap.add_argument("--cache-copia", help="(pendiente --gpu) carpeta de la copia del caché (por defecto ../cache_regla1)")
    PASOS[ap.parse_args().paso](ap.parse_args())
