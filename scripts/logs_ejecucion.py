"""Logs de ejecución legibles (P7): backtracking, búsqueda local, SH, recocido y reparto, y las corridas reales.

Escribe en ``logs/``, sin GPU:

- ``backtracking_calibrado.log``: el Algoritmo 1 sobre el sintético calibrado (24 %), nodos visitados y podados por
  nivel frente al peor caso, con los dos órdenes de hijos.
- ``backtracking_subespacio.log``, ``coordenadas_subespacio.log``, ``sh_subespacio.log``,
  ``recocido_subespacio.log``, ``uniforme_subespacio.log`` y ``ucb1_subespacio.log``: los algoritmos sobre la tabla
  real del subespacio (veredictos medidos en la T4), con su traza completa.
- ``fase7_*.log``: las corridas reales de la Fase 7, reconstruidas de ``resultados/`` y de la bitácora de sesiones
  (camino de la estrategia, evaluación pendiente, subespacio, temperatura, tiempo contra n y sesiones).

Los casos de control de la guía tienen sus propios logs (``scripts/controles_g1.py``).

Uso: ``python scripts/logs_ejecucion.py``
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from oraculo_ada import rutas  # noqa: E402
from oraculo_ada.algoritmos.backtracking import backtracking  # noqa: E402
from oraculo_ada.algoritmos.coordenadas import HIPOTESIS_PRIMERA_ENTREGA, ascenso_coordenadas  # noqa: E402
from oraculo_ada.algoritmos.recocido import recocido_simulado  # noqa: E402
from oraculo_ada.algoritmos.reparto import reparto_ucb1, reparto_uniforme  # noqa: E402
from oraculo_ada.algoritmos.successive_halving import successive_halving  # noqa: E402
from oraculo_ada.logs import (Log, _cfg, _pct, log_backtracking, log_coordenadas, log_recocido,  # noqa: E402
                              log_reparto, log_sh)
from oraculo_ada.oraculos import generar_calibrado  # noqa: E402
from oraculo_ada.oraculos.tabla import OraculoTabla  # noqa: E402
from oraculo_ada.registro import cargar_resultado  # noqa: E402

TABLA = rutas.RAIZ / "resultados" / "fase7_tabla_subespacio.json"
RANURAS = ["rol", "estrategia", "formato", "estilo", "cierre"]


def medir(f):
    t = time.perf_counter()
    r = f()
    return r, time.perf_counter() - t


def sinteticos_y_tabla():
    c = cargar_resultado("calibracion_sintetico")["datos"]["lista_validos"][0]
    with Log("backtracking_calibrado", titulo="Algoritmo 1 (backtracking) sobre el sintético calibrado (24 %)",
             semilla=1, parametros={"caso": "primer candidato válido de calibracion_sintetico", "m": 5, "k": 8,
                                    "n": 100}) as log:
        for orden in ("indice", "cota"):
            o = generar_calibrado(24, candidato=c)
            r, seg = medir(lambda: backtracking(o, orden_hijos=orden))
            log(f"Orden de los hijos: {orden}")
            log_backtracking(log, r, RANURAS)
            log(f"tiempo de CPU: {seg:.3f} s")
            log()
    t = OraculoTabla.desde_archivo(TABLA)
    with Log("backtracking_subespacio", titulo="Algoritmo 1 sobre la tabla real del subespacio (32 configuraciones)",
             semilla=1, parametros={"tabla": "resultados/fase7_tabla_subespacio.json"}) as log:
        r, seg = medir(lambda: backtracking(t))
        log_backtracking(log, r, RANURAS)
        log(f"tiempo de CPU: {seg:.4f} s")
    t = OraculoTabla.desde_archivo(TABLA)
    with Log("coordenadas_subespacio", titulo="Algoritmo 3 de la primera entrega sobre la tabla real del subespacio",
             semilla=1, parametros={"hipotesis": "la de la primera entrega", "poda": "permanente"}) as log:
        r, seg = medir(lambda: ascenso_coordenadas(t, hipotesis=HIPOTESIS_PRIMERA_ENTREGA))
        log_coordenadas(log, r, RANURAS)
        log(f"tiempo de CPU: {seg:.4f} s")
    t = OraculoTabla.desde_archivo(TABLA)
    cands = list(t.espacio())
    with Log("sh_subespacio", titulo="Successive Halving sobre la tabla real del subespacio", semilla=1,
             parametros={"n0": 2, "regla": "techo"}) as log:
        r, seg = medir(lambda: successive_halving(t, cands, n0=2, semilla_instancias=1))
        log_sh(log, r, regla="techo", n0=2, n=len(t.instancias))
        log(f"tiempo de CPU: {seg:.4f} s")
    t = OraculoTabla.desde_archivo(TABLA)
    with Log("recocido_subespacio", titulo="Recocido simulado sobre la tabla real del subespacio", semilla=1,
             parametros={"tau0": 0.05, "alfa": 0.95, "max_propuestas": 500, "B": 700}) as log:
        r, seg = medir(lambda: recocido_simulado(t, semilla_busqueda=1, tau0=0.05, alfa=0.95, max_propuestas=500,
                                                 presupuesto=700))
        log_recocido(log, r, RANURAS, tau0=0.05, alfa=0.95, max_propuestas=500)
        log(f"tiempo de CPU: {seg:.4f} s; presupuesto agotado: {r.presupuesto_agotado}")
    base = OraculoTabla.desde_archivo(TABLA)
    real = [base.evaluar(c, base.instancias).precision for c in cands]
    for nombre, f in (("uniforme", reparto_uniforme), ("ucb1", reparto_ucb1)):
        t = OraculoTabla.desde_archivo(TABLA)
        with Log(f"{nombre}_subespacio", titulo=f"Reparto {nombre} sobre la tabla real del subespacio", semilla=1,
                 parametros={"B": 700}) as log:
            r, seg = medir(lambda: f(t, cands, 700, semilla_instancias=1))
            log_reparto(log, r, cands, RANURAS, 700, precision_real=real)
            log(f"tiempo de CPU: {seg:.4f} s")


def fase7():
    e = cargar_resultado("fase7_estrategia")
    with Log("fase7_estrategia", titulo="Fase 7, estrategia elegida con el modelo real (T4): dos ranuras con filtro SH",
             semilla=e["semilla"], parametros={"fuente": "resultados/fase7_estrategia.json",
                                               "parametros": e["parametros"]}) as log:
        for h in e["datos"]["historia"]:
            if "vecinos" in h:
                log(f"{h['etapa']}: {h['vecinos']} vecinos dobles, {h['rondas_sh']} rondas de SH; ganador "
                    f"{_cfg(h['ganador'], RANURAS)} con {_pct(h['precision_ganador'])} → "
                    f"{'adoptado' if h['adoptado'] else 'no adoptado'} (consultas nuevas acumuladas "
                    f"{h['consultas_acumuladas']})")
            else:
                log(f"{h['etapa']}: {_cfg(h['config'], RANURAS)} con {_pct(h['precision'])}")
        d = e["datos"]
        log(f"mejor configuración encontrada: {_cfg(d['mejor_config'], RANURAS)}, {_pct(d['mejor_precision'])} en "
            "búsqueda")
        log(f"consultas nuevas: {d['consultas_nuevas_sesion']} en la última sesión, "
            f"{d['consultas_nuevas_sesiones_previas']} en las anteriores")
    p = cargar_resultado("fase7_pendiente")
    with Log("fase7_pendiente", titulo="Fase 7, paso (b): camino del Algoritmo 3 con los verificadores a4cd966",
             semilla=p["semilla"], parametros={"fuente": "resultados/fase7_pendiente.json"}) as log:
        for m in p["datos"]["movimientos"]:
            log(f"{m['fase']}: {m['ranura']} {m['de']} → {m['a']} ({_pct(m['precision_antes'])} → "
                f"{_pct(m['precision_despues'])}, {m['motivo']})")
        log(f"resultado: {_cfg(p['datos']['mejor_config'], RANURAS)}, {_pct(p['datos']['mejor_precision'])}")
    s = cargar_resultado("fase7_subespacio")["datos"]
    with Log("fase7_subespacio", titulo="Fase 7, paso (d): subespacio de 32 configuraciones con el modelo real",
             semilla=cargar_resultado("fase7_subespacio")["semilla"],
             parametros={"opciones": s["opciones"], "fuente": "resultados/fase7_subespacio.json"}) as log:
        for clave, p in sorted(s["precision_por_configuracion"].items(), key=lambda x: (-x[1], x[0])):
            log(f"  ({clave.rsplit(',', 1)[0].replace(',', ', ')}; temperatura {clave.rsplit(',', 1)[1]}) {_pct(p)}")
        log(f"óptimo exacto del subespacio: {_pct(s['optimo'])} en "
            + "; ".join(_cfg(c, RANURAS) for c in s["optimas"]))
    tp = cargar_resultado("fase7_temperatura")["datos"]
    with Log("fase7_temperatura", titulo="Fase 7: variante de temperatura con el modelo real (sin consultas nuevas)",
             semilla=cargar_resultado("fase7_temperatura")["semilla"],
             parametros={"fuente": "resultados/fase7_temperatura.json"}) as log:
        for t, p in tp["precision"].items():
            extra = tp["comparacion_con_0"].get(t)
            log(f"temperatura {t}: {_pct(p)}" + ("" if not extra else
                f"; pasan solo con {t}: {extra['pasan_solo_con_t']}, solo con 0.0: {extra['pasan_solo_con_0']}, "
                f"McNemar exacta p = {extra['p_mcnemar_exacta']}"))
        log(f"supera el margen de entrega: {tp['supera_margen_de_entrega']}")
    ti = cargar_resultado("fase7_tiempo")["datos"]
    with Log("fase7_tiempo", titulo="Fase 7, paso (a): tiempo real contra n en la T4 (un caché vacío por medición)",
             semilla=cargar_resultado("fase7_tiempo")["semilla"], parametros={"fuente": "resultados/fase7_tiempo.json"}) as log:
        log(f"{'conf':>4} {'n':>4} {'segundos':>9} {'s/consulta':>11} {'precisión':>10}")
        for m in ti["mediciones"]:
            log(f"{m['config_indice']:>4} {m['n']:>4} {m['segundos']:>9.1f} {m['segundos_por_consulta']:>11.2f} "
                f"{_pct(m['precision']):>10}")
        a = ti["ajuste_a_mas_b_n"]
        log(f"ajuste T(n) = a + b·n: a = {a['a']:.2f} s, b = {a['b']:.3f} s por consulta")
    ses = cargar_resultado("fase7_sesiones")
    with Log("fase7_sesiones", titulo="Fase 7: bitácora de sesiones en Colab (desde la sesión 3)", semilla="—",
             parametros={"fuente": "resultados/fase7_sesiones.json y resultados/fase7_sesiones_transcritas.json"}) as log:
        for i, b in enumerate(ses, 3):
            log(f"sesión {i}: paso {b['paso']}, inicio {b['inicio']} (UTC), fin {b['fin'] or 'sin registrar (corte)'}, "
                f"consultas nuevas según la bitácora {b['consultas_nuevas']}, libro al empezar {b['libro_al_empezar']}, "
                f"GPU {b['metadatos']['hardware'].get('gpu')}")


def main():
    sinteticos_y_tabla()
    fase7()
    print("logs escritos en", rutas.dir_logs())


if __name__ == "__main__":
    main()
