"""Logs de ejecución legibles (texto plano) en ``logs/``.

Cada log empieza con un encabezado: qué se corrió, fecha, semilla, comando, versión del código (hash de git),
versión de Python y de los paquetes usados. Después, una línea por evento (una ronda, una evaluación, una
propuesta, una jugada…). Los escriben los propios algoritmos a partir de sus resultados, así que un log siempre
corresponde a una corrida real del código.

Las funciones ``log_*`` reciben el resultado de cada algoritmo y escriben su traza; ``Log`` es el escritor común.
"""

import importlib.metadata
import platform
import sys
import time

from . import rutas
from .registro import _git

PAQUETES = ("numpy", "matplotlib", "transformers", "torch")


def _version(paquete):
    try:
        return importlib.metadata.version(paquete)
    except importlib.metadata.PackageNotFoundError:
        return None


def _cfg(c, ranuras=None):
    if c is None:
        return "ninguna"
    ranuras = ranuras or [r for r in c if r != "temperatura"]
    idx = ", ".join(str(c[r]) for r in ranuras)
    return f"({idx}; temperatura {c.get('temperatura', 0.0)})"


def _pct(x):
    return "—" if x is None else f"{100 * x:.2f} %"


class Log:
    """Escritor de un log. Uso: ``with Log("nombre", titulo=..., semilla=..., parametros={...}) as log: log(...)``."""

    def __init__(self, nombre, *, titulo, semilla, parametros=None, directorio=None):
        self.ruta = (directorio or rutas.dir_logs()) / f"{nombre}.log"
        self.lineas = []
        versiones = {"python": platform.python_version(), **{p: _version(p) for p in PAQUETES}}
        encabezado = [
            f"# {titulo}",
            f"# fecha: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"# semilla: {semilla}",
            f"# comando: {' '.join(['python'] + [a.replace(chr(92), '/') for a in sys.argv])}",
            f"# git: {_git(['rev-parse', '--short', 'HEAD'], rutas.RAIZ)}",
            "# versiones: " + ", ".join(f"{k} {v}" for k, v in versiones.items() if v),
        ]
        for k, v in (parametros or {}).items():
            encabezado.append(f"# {k}: {v}")
        self.lineas += encabezado + ["#"]

    def __call__(self, texto=""):
        self.lineas.append(texto)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if exc[0] is None:
            self.ruta.write_text("\n".join(self.lineas) + "\n", encoding="utf-8")
        return False


# ---------------------------------------------------------------- trazas de cada algoritmo

def log_sh(log, res, *, regla, n0, n):
    """Successive Halving: sobrevivientes y consultas por ronda."""
    log(f"Successive Halving, n0 = {n0}, n = {n}, regla de sobrevivientes = {regla}")
    log(f"{'ronda':>5} {'candidatos':>11} {'n_r':>5} {'consultas':>11} {'nuevas':>9} {'mejor':>9} {'corte':>9}")
    total = 0
    for r in res.rondas:
        total += r["candidatos"] * r["n_r"]
        log(f"{r['ronda']:>5} {r['candidatos']:>11} {r['n_r']:>5} {r['candidatos'] * r['n_r']:>11} "
            f"{r['consultas_nuevas']:>9} {_pct(r['mejor_puntaje']):>9} {_pct(r['corte']):>9}")
    log(f"total de consultas solicitadas en las rondas (sin reutilizar): {total}")
    log(f"consultas nuevas (con caché): {res.consultas_cobradas}")
    log(f"ganador: {_cfg(res.ganador)}; precisión con las n instancias: {_pct(res.precision_ganador)}")
    return total


def log_coordenadas(log, res, ranuras):
    """Búsqueda local por coordenadas: camino, evaluaciones y opciones podadas con su motivo."""
    log("Evaluaciones (paso, fase, ranura probada, configuración, precisión, nota):")
    for f in res.registro:
        log(f"  {f['paso']:>4}  {f['fase']:<11} {f['ranura_probada']:<11} {_cfg(f['config'], ranuras):<34} "
            f"{_pct(f['precision']):>9}  {f['nota']}")
    log("Camino (movimientos aceptados):")
    if not res.movimientos:
        log("  ninguno: ningún cambio mejoró la configuración inicial")
    for m in res.movimientos:
        log(f"  {m['fase']}: {m['ranura']} {m['de']} → {m['a']} "
            f"({_pct(m['precision_antes'])} → {_pct(m['precision_despues'])}, {m['motivo']})")
    log("Opciones podadas al final (ranura: opción → motivo):")
    hay = False
    for r, d in res.descartadas.items():
        for op, motivo in sorted(d.items()):
            hay = True
            log(f"  {r}: {op} → {motivo}")
    if not hay:
        log("  ninguna")
    log(f"evaluaciones = {res.evaluaciones}; consultas solicitadas = {res.consultas_solicitadas}; "
        f"nuevas = {res.consultas_cobradas}")
    log(f"resultado: {_cfg(res.mejor_config, ranuras)}, precisión {_pct(res.mejor_precision)}")


def log_recocido(log, res, ranuras, *, tau0, alfa, max_propuestas):
    """Recocido simulado: cada propuesta, con Δ, τ, probabilidad de aceptar y decisión."""
    log(f"Recocido simulado, tau0 = {tau0}, alfa = {alfa}, propuestas máximas = {max_propuestas}")
    log(f"{'prop':>5} {'ranura':<11} {'de':>3} {'a':>3} {'actual':>9} {'vecino':>9} {'delta':>9} {'tau':>10} "
        f"{'P(acept.)':>10}  decisión")
    for f in res.traza:
        log(f"{f['propuesta']:>5} {f['ranura']:<11} {f['de']:>3} {f['a']:>3} {_pct(f['precision_actual']):>9} "
            f"{_pct(f['precision_vecino']):>9} {100 * f['delta']:>+8.2f}p {f['tau']:>10.6f} {f['prob_aceptar']:>10.4f}  "
            f"{'aceptada' if f['aceptada'] else 'rechazada'}")
    log(f"propuestas = {res.propuestas}; aceptadas = {res.aceptadas} (peores = {res.aceptadas_peores}); "
        f"rechazadas = {res.propuestas - res.aceptadas}; consultas nuevas = {res.consultas_cobradas}")
    log(f"mejor configuración evaluada: {_cfg(res.mejor_config, ranuras)}, precisión {_pct(res.mejor_precision)}")


def log_reparto(log, res, candidatos, ranuras, B, precision_real=None):
    """Uniforme o UCB1: jugadas y aciertos por brazo, B y elegida."""
    log(f"Esquema: {res.esquema}; presupuesto B = {B}; parámetro: {res.parametro}")
    log(f"{'brazo':>5} {'configuración':<34} {'jugadas':>8} {'aciertos':>9} {'media':>9}"
        + ("" if precision_real is None else f" {'real':>9}"))
    for j, (c, b) in enumerate(zip(candidatos, res.por_brazo or [])):
        media = b["aciertos"] / b["jugadas"] if b["jugadas"] else None
        extra = "" if precision_real is None else f" {_pct(precision_real[j]):>9}"
        log(f"{j:>5} {_cfg(c, ranuras):<34} {b['jugadas']:>8} {b['aciertos']:>9} {_pct(media):>9}{extra}")
    log(f"consultas usadas = {res.consultas_cobradas} de B = {B}; elegida: {_cfg(res.elegido, ranuras)}")


def log_backtracking(log, res, ranuras):
    """Backtracking: nodos visitados y podados por nivel, frente al peor caso."""
    log(f"{'nivel':>5} {'visitados':>10} {'podados':>8} {'peor caso':>10}")
    for d, (v, p, w) in enumerate(zip(res.nodos_por_nivel, res.podados_por_nivel, res.nodos_por_nivel_peor_caso)):
        log(f"{d:>5} {v:>10} {p:>8} {w:>10}")
    log(f"hojas evaluadas = {res.hojas_evaluadas}; cotas calculadas = {res.cotas_calculadas}; "
        f"consultas = {res.consultas_solicitadas}")
    log(f"óptimo: {_cfg(res.mejor_config, ranuras)}, precisión {_pct(res.mejor_precision)}")
