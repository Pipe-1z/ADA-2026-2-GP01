"""Oráculo restringido a un subespacio: solo algunas opciones por ranura (Fase 7).

Delega cada evaluación en el oráculo base (con su caché, su libro de consultas y su
contador), pero solo admite configuraciones cuyas opciones están en ``opciones`` y cuya
temperatura es la del subespacio (fija). Así los algoritmos (fuerza bruta, coordenadas, SH,
reparto) recorren el subespacio sin cambios. Cualquier otra configuración se rechaza con
``ConfiguracionFueraDelSubespacio`` antes de calcular su costo, mirar el presupuesto o consultar.
"""

import random

from .base import OraculoBase


def sortear_subespacio(oraculo, opciones_por_ranura, semilla):
    """Para cada ranura, ``opciones_por_ranura`` opciones elegidas al azar (sin otro criterio)."""
    rng = random.Random(semilla)
    return {r: sorted(rng.sample(list(oraculo.opciones[r]), opciones_por_ranura)) for r in oraculo.ranuras}


class ConfiguracionFueraDelSubespacio(ValueError):
    """Se pidió una configuración que no pertenece al subespacio (error del llamador, no de presupuesto)."""


class OraculoSubespacio(OraculoBase):
    def __init__(self, base, opciones, temperatura=None):
        temperatura = float(base.temperaturas[0] if temperatura is None else temperatura)
        if temperatura not in base.temperaturas:
            raise ValueError(f"temperatura {temperatura} fuera de {base.temperaturas}")
        for r in base.ranuras:
            if not set(opciones[r]) <= set(base.opciones[r]):
                raise ValueError(f"opciones fuera del espacio en la ranura {r}")
        super().__init__(base.ranuras, opciones, base.instancias, (temperatura,))
        self.base = base
        if hasattr(base, "cota_superior"):
            # Una cota admisible sobre el espacio del oráculo base lo es también en el subespacio,
            # que es un subconjunto: el máximo sobre menos configuraciones no puede ser mayor.
            self.cota_superior = base.cota_superior

    def validar_config(self, config):
        try:
            super().validar_config(config)
        except ValueError as error:
            raise ConfiguracionFueraDelSubespacio(
                f"configuración fuera del subespacio: {error}; opciones {self.opciones}, "
                f"temperatura fija {self.temperaturas[0]}") from None

    def costo_evaluacion(self, config, instancias=None, semilla=1):
        self.validar_config(config)
        return self.base.costo_evaluacion(config, self.instancias if instancias is None else instancias, semilla)

    def _evaluar(self, config, instancias, semilla):
        r = self.base.evaluar(config, instancias, semilla=semilla)
        return r.aciertos, r.trazas, r.consultas_nuevas
