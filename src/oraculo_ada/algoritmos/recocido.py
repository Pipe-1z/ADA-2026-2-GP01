"""Recocido simulado (variante del enunciado, Sección 4.5).

Cada configuración es una tupla de opciones. Operador de mutación (vecindario): elegir al azar una
ranura con más de una opción y cambiarla por otra de sus opciones. Desde la configuración actual x,
con un vecino y y Δ = Acc(y) − Acc(x):

- si Δ ≥ 0 se acepta;
- si Δ < 0 se acepta con probabilidad exp(Δ / τ) (criterio de Metropolis).

Después de cada propuesta τ ← alfa · τ (enfriamiento geométrico). Se guarda la mejor configuración
evaluada, que es la que se devuelve. Se detiene tras ``max_propuestas`` propuestas o cuando la
siguiente evaluación superaría el presupuesto B. Es una heurística: no garantiza el óptimo.

Costo con caché (consultas nuevas): Q ≤ n · min(1 + max_propuestas, |C|), y Q ≤ B con presupuesto.

La "temperatura" τ del recocido es un parámetro de la búsqueda; no tiene relación con la
temperatura de generación del modelo, que queda fija en la de la configuración inicial.
"""

import math
import random
from dataclasses import dataclass, field

from ..oraculos.base import PresupuestoAgotado


@dataclass
class ResultadoRecocido:
    mejor_config: dict = None
    mejor_precision: float = None
    propuestas: int = 0
    aceptadas: int = 0
    aceptadas_peores: int = 0
    configuraciones_distintas: int = 0
    consultas_cobradas: int = 0
    presupuesto: int = None
    presupuesto_agotado: bool = False
    trayectoria: list = field(default_factory=list)   # precisión de la actual tras cada propuesta
    traza: list = field(default_factory=list)         # una fila por propuesta (para los logs); no cambia nada


def recocido_simulado(oraculo, inicial=None, *, semilla_busqueda, tau0, alfa, max_propuestas, instancias=None,
                      semilla=1, presupuesto=None, modo_presupuesto="nuevas"):
    if not (tau0 > 0 and 0 < alfa <= 1 and max_propuestas >= 0):
        raise ValueError("se requiere tau0 > 0, 0 < alfa <= 1 y max_propuestas >= 0")
    rng = random.Random(semilla_busqueda)
    instancias = oraculo.instancias if instancias is None else list(instancias)
    if inicial is None:
        inicial = oraculo.config([oraculo.opciones[r][0] for r in oraculo.ranuras], temperatura=oraculo.temperaturas[0])
    mutables = [r for r in oraculo.ranuras if len(oraculo.opciones[r]) > 1]
    r = ResultadoRecocido(presupuesto=presupuesto)
    antes, distintas = oraculo.consultas, set()

    def evaluar(c):
        p = oraculo.evaluar(c, instancias, semilla=semilla).precision
        distintas.add(oraculo.clave(c))
        if r.mejor_precision is None or p > r.mejor_precision:
            r.mejor_config, r.mejor_precision = dict(c), p
        return p

    with oraculo.presupuesto(presupuesto, modo_presupuesto) as tope:
        try:
            actual = dict(inicial)
            p_actual, tau = evaluar(actual), tau0
            for _ in range(max_propuestas if mutables else 0):
                ranura = rng.choice(mutables)
                otra = rng.choice([a for a in oraculo.opciones[ranura] if a != actual[ranura]])
                vecino = dict(actual, **{ranura: otra})
                u = rng.random()                          # se sortea siempre: el azar no depende de Δ
                p = evaluar(vecino)
                r.propuestas += 1
                delta = p - p_actual
                acepta = delta >= 0 or u < math.exp(delta / tau)
                r.traza.append({"propuesta": r.propuestas, "ranura": ranura, "de": actual[ranura], "a": otra,
                                "precision_actual": p_actual, "precision_vecino": p, "delta": delta, "tau": tau,
                                "prob_aceptar": 1.0 if delta >= 0 else math.exp(delta / tau), "aceptada": acepta})
                if acepta:
                    r.aceptadas += 1
                    r.aceptadas_peores += delta < 0
                    actual, p_actual = vecino, p
                r.trayectoria.append(p_actual)
                tau = max(tau * alfa, 1e-12)
        except PresupuestoAgotado as e:
            if tope is None or e.tope_id != tope:
                raise
            r.presupuesto_agotado = True
    r.configuraciones_distintas = len(distintas)
    r.consultas_cobradas = oraculo.consultas - antes
    return r
