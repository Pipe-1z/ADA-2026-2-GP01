"""Oráculo de tabla con datos reales: responde desde los veredictos ya medidos en la T4.

La tabla guarda, para cada configuración de un subespacio, qué instancias fallan y la primera
restricción violada (sin los textos). No hay modelo, GPU ni caché del curso: cada instancia de
``OraculoTabla`` empieza con su propio caché vacío, así que ``consultas`` cuenta lo que la corrida
habría costado con el modelo real.

**Cota para el Algoritmo 1.** ``cota_superior(parcial)`` es la fracción de instancias que pasan con
al menos una extensión completa de ``parcial``. Es admisible: para toda extensión c, las instancias
que pasan con c están contenidas en esa unión, luego Acc(c) ≤ cota. Pero exige conocer la tabla
completa: sirve para comprobar el algoritmo con datos reales y medir cuánto podaría con la mejor
información de ese tipo, **no** es un método utilizable con el modelo (calcularla ya costó
evaluar todo el subespacio).

Con ``temperatura_como_ranura=True`` la temperatura pasa a ser una ranura más (``nivel_temperatura``,
índice en ``temperaturas``): es la variante de espacio extendido C′ = C × T.
"""

import json
import math
from pathlib import Path

from .base import OraculoBase

RANURA_TEMPERATURA = "nivel_temperatura"


class OraculoTabla(OraculoBase):
    def __init__(self, tabla, *, temperatura_como_ranura=False):
        """``tabla``: dict con ``opciones``, ``temperaturas``, ``ids`` y ``fallos``
        (``"i1,...,im,t"`` → {id de instancia: restricción violada})."""
        opciones = {r: list(v) for r, v in tabla["opciones"].items()}
        self._temps = tuple(float(t) for t in tabla["temperaturas"])
        self._ranuras_base = list(opciones)
        self.temperatura_como_ranura = temperatura_como_ranura
        ids = [str(i) for i in tabla["ids"]]
        if len(set(ids)) != len(ids):
            raise ValueError("ids repetidos en la tabla")
        if temperatura_como_ranura:
            opciones = {**opciones, RANURA_TEMPERATURA: range(len(self._temps))}
        super().__init__(list(opciones), opciones, [{"id": i} for i in ids],
                         (0.0,) if temperatura_como_ranura else self._temps)
        self._fallos = {self._leer_clave(k): {str(i): v for i, v in f.items()} for k, f in tabla["fallos"].items()}
        esperadas = {self._clave_tabla(c) for c in self.espacio(con_temperatura=True)}
        if esperadas != set(self._fallos):
            raise ValueError(f"la tabla tiene {len(self._fallos)} configuraciones y el subespacio {len(esperadas)}")
        if any(set(f) - set(ids) for f in self._fallos.values()):
            raise ValueError("la tabla tiene fallos de instancias desconocidas")
        self._cache = set()
        self._cotas = {}

    @classmethod
    def desde_archivo(cls, ruta, **opciones):
        contenido = json.loads(Path(ruta).read_text(encoding="utf-8"))
        return cls(contenido.get("datos", contenido), **opciones)

    @staticmethod
    def _leer_clave(texto):
        *idx, t = texto.split(",")
        return tuple(int(i) for i in idx) + (float(t),)

    def _clave_tabla(self, config):
        t = self._temps[config[RANURA_TEMPERATURA]] if self.temperatura_como_ranura else float(config["temperatura"])
        return tuple(config[r] for r in self._ranuras_base) + (t,)

    def costo_evaluacion(self, config, instancias=None, semilla=1):
        clave = self._clave_tabla(config)
        return sum((clave, x["id"], semilla) not in self._cache
                   for x in (self.instancias if instancias is None else instancias))

    def _evaluar(self, config, instancias, semilla):
        clave = self._clave_tabla(config)
        fallos = self._fallos[clave]
        nuevas = self.costo_evaluacion(config, instancias, semilla)
        self._cache.update((clave, x["id"], semilla) for x in instancias)
        trazas = [{"id": x["id"], "violo": fallos[x["id"]], "salida": None} for x in instancias if x["id"] in fallos]
        return len(instancias) - len(trazas), trazas, nuevas

    def precision_exacta(self, config):
        return 1 - len(self._fallos[self._clave_tabla(config)]) / self.n

    def cota_superior(self, parcial):
        """Fracción de instancias que pasan con alguna extensión de ``parcial`` (a la temperatura
        ``temperaturas[0]``, salvo que la temperatura sea una ranura). No cobra consultas."""
        parcial = tuple(parcial)
        if parcial not in self._cotas:
            if len(parcial) == self.m:
                config = self.config(parcial, temperatura=self.temperaturas[0])
                fallos = self._fallos[self._clave_tabla(config)]
                vivas = {x["id"] for x in self.instancias if x["id"] not in fallos}
            else:
                vivas = set()
                for a in self.opciones[self.ranuras[len(parcial)]]:
                    self.cota_superior(parcial + (a,))
                    vivas |= self._cotas[parcial + (a,)]
            self._cotas[parcial] = vivas
        return len(self._cotas[parcial]) / self.n

    def optimo_exacto(self):
        """(Acc*, óptimas) sobre todo el espacio de la tabla a la temperatura base, sin cobrar consultas."""
        valores = [(self.precision_exacta(c), c) for c in self.espacio()]
        mejor = max(p for p, _ in valores)
        return mejor, [c for p, c in valores if math.isclose(p, mejor)]
