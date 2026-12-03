"""Oráculo sintético con estructura conocida (CLAUDE.md §7.1).

Sirve para medir los algoritmos con n y |C| crecientes sin gastar GPU y para
tener casos con óptimo conocido. Tiene dos modelos:

**Conjuntivo** (descripción del curso). Hay un conjunto de familias de
restricciones. Cada opción ``a`` de la ranura ``p`` rompe un subconjunto
``R(p, a)`` de familias (vacío si la opción es "limpia"). Cada instancia trae
2 o 3 familias y pasa si **ninguna** de sus familias está rota.

**Disyuntivo** (el de la reducción desde 3-SAT). Cada instancia ``i`` trae un
conjunto ``L_i`` de pares ``(p, a)`` y pasa si la configuración contiene **al
menos uno**. Con ``k = 2`` y tres pares sobre ranuras distintas, cada instancia
es una cláusula de 3-SAT (opción 1 = verdadero, 0 = falso).

**Interacciones que solo rompen** (los dos modelos). Una interacción es un par de
opciones de ranuras distintas ``((p, a), (q, b))`` que, cuando aparecen juntas
en la configuración, hacen fallar instancias: en el conjuntivo rompen familias
adicionales; en el disyuntivo hacen fallar un conjunto fijo de instancias.
Nunca hacen pasar una instancia. Por eso, en los dos modelos, que una instancia
pase es una propiedad **monótona**: si falla con las ranuras ya fijadas, sigue
fallando al fijar las demás (la cota del Algoritmo 1 se apoya en esto).

**Ruido** (Parte 2). Con probabilidad ``ruido`` una consulta devuelve el
resultado contrario. El volteo depende de (configuración, instancia, semilla de
la consulta) de forma determinista, igual que el caché del oráculo real: la misma
consulta siempre da lo mismo, y repetir la medición exige otra semilla.

Todo se genera con un ``random.Random(semilla)`` propio, así que la misma semilla
da exactamente el mismo oráculo.
"""

import itertools
import math
import random

from .base import OraculoBase

MODELOS = ("conjuntivo", "disyuntivo")
LIMITE_FUERZA_BRUTA = 2 ** 20   # configuraciones; más allá, optimo_exacto se niega


class OraculoSintetico(OraculoBase):
    """Oráculo sintético. Se construye con ``generar_conjuntivo``, ``generar_disyuntivo``,
    ``generar_3sat`` o ``desde_3sat``; el constructor recibe la estructura ya armada.

    Parámetros
    ----------
    modelo : "conjuntivo" o "disyuntivo".
    m, k : ranuras y opciones por ranura (opciones 0..k-1).
    rompe : (conjuntivo) dict ``(p, a) → frozenset`` de familias que rompe la opción.
    familias_instancia : (conjuntivo) lista, por instancia, de la tupla ordenada de sus familias.
    literales : (disyuntivo) lista, por instancia, de la tupla de pares ``(p, a)`` que la hacen pasar.
    interacciones : lista de ``((p, a), (q, b), conjunto)``; el conjunto son familias
        (conjuntivo) o ids de instancia (disyuntivo).
    ruido : probabilidad de que una consulta devuelva el resultado contrario.
    semilla_ruido : semilla del ruido.
    cache : si es ``True``, una consulta repetida no se vuelve a cobrar.
    ranuras : nombres de las ranuras (por defecto ``r0``, ``r1``, ...).
    temperaturas : niveles de temperatura admitidos (no afectan el resultado).
    parametros : diccionario con los parámetros de generación (para el registro).
    """

    def __init__(self, modelo, m, k, *, rompe=None, familias_instancia=None, literales=None,
                 interacciones=(), familias_siempre_rotas=(), ruido=0.0, semilla_ruido=0, cache=True,
                 ranuras=None, temperaturas=(0.0,), parametros=None):
        if modelo not in MODELOS:
            raise ValueError(f"modelo debe ser uno de {MODELOS}")
        if m < 1 or k < 1:
            raise ValueError("m y k deben ser positivos")
        if not 0.0 <= ruido <= 1.0:
            raise ValueError("ruido debe estar en [0, 1]")
        self.modelo = modelo
        self.k = k
        self.ruido = float(ruido)
        self.semilla_ruido = semilla_ruido
        self.usa_cache = cache
        self.parametros = dict(parametros or {})
        self._vistas = set()

        if modelo == "conjuntivo":
            if rompe is None or familias_instancia is None:
                raise ValueError("el modelo conjuntivo necesita rompe y familias_instancia")
            faltan = [(p, a) for p in range(m) for a in range(k) if (p, a) not in rompe]
            if faltan:
                raise ValueError(f"faltan opciones en rompe: {faltan[:5]}")
            self.rompe = {pa: frozenset(f) for pa, f in rompe.items()}
            self.familias_instancia = [tuple(f) for f in familias_instancia]
            # Familias que ninguna configuración satisface: modelan instancias insolubles.
            self.familias_siempre_rotas = frozenset(familias_siempre_rotas)
            n = len(self.familias_instancia)
        else:
            if literales is None:
                raise ValueError("el modelo disyuntivo necesita literales")
            self.literales = [tuple((int(p), int(a)) for p, a in L) for L in literales]
            for L in self.literales:
                for p, a in L:
                    if not (0 <= p < m and 0 <= a < k):
                        raise ValueError(f"par fuera de rango: {(p, a)}")
            n = len(self.literales)
        if n == 0:
            raise ValueError("no hay instancias")

        self.interacciones = []
        for (p, a), (q, b), conjunto in interacciones:
            if p == q:
                raise ValueError("una interacción une opciones de ranuras distintas")
            if not (0 <= p < m and 0 <= q < m and 0 <= a < k and 0 <= b < k):
                raise ValueError(f"interacción fuera de rango: {((p, a), (q, b))}")
            self.interacciones.append(((p, a), (q, b), frozenset(conjunto)))

        nombres = list(ranuras) if ranuras else [f"r{p}" for p in range(m)]
        if len(nombres) != m:
            raise ValueError("ranuras debe tener m nombres")
        instancias = [{"id": i} for i in range(n)]
        super().__init__(nombres, {r: range(k) for r in nombres}, instancias, temperaturas)

    # ---- veredicto exacto ----------------------------------------------

    def _indices(self, config):
        return tuple(config[r] for r in self.ranuras)

    def _interacciones_activas(self, idx):
        return [conj for (p, a), (q, b), conj in self.interacciones if idx[p] == a and idx[q] == b]

    def _estado(self, idx):
        """Lo que depende solo de la configuración: familias rotas o instancias anuladas."""
        activas = self._interacciones_activas(idx)
        if self.modelo == "conjuntivo":
            rotas = set(self.familias_siempre_rotas)
            for p, a in enumerate(idx):
                rotas |= self.rompe[(p, a)]
            for conj in activas:
                rotas |= conj
            return rotas
        anuladas = set()
        for conj in activas:
            anuladas |= conj
        return anuladas

    def _veredicto(self, idx, i, estado):
        """(1, None) si la instancia i pasa; (0, restricción violada) si no. Sin ruido."""
        if self.modelo == "conjuntivo":
            for f in self.familias_instancia[i]:
                if f in estado:
                    return 0, f
            return 1, None
        if not any(idx[p] == a for p, a in self.literales[i]):
            return 0, "clausula:insatisfecha"
        if i in estado:
            return 0, "interaccion:rota"
        return 1, None

    def _volteo(self, idx, temperatura, i, semilla):
        if self.ruido == 0.0:
            return False
        if self.ruido == 1.0:
            return True
        rng = random.Random(f"{self.semilla_ruido}|{idx}|{temperatura}|{i}|{semilla}")
        return rng.random() < self.ruido

    def costo_evaluacion(self, config, instancias=None, semilla=1):
        """Consultas nuevas que cobraría la evaluación (las que no están en el caché)."""
        instancias = self.instancias if instancias is None else instancias
        if not self.usa_cache:
            return len(instancias)
        idx, t = self._indices(config), float(config.get("temperatura", 0.0))
        return sum(1 for x in instancias if (idx, t, x["id"], semilla) not in self._vistas)

    def _evaluar(self, config, instancias, semilla):
        idx = self._indices(config)
        temperatura = float(config.get("temperatura", 0.0))
        estado = self._estado(idx)
        aciertos, trazas, nuevas = 0, [], 0
        for x in instancias:
            i = x["id"]
            clave = (idx, temperatura, i, semilla)
            if not self.usa_cache or clave not in self._vistas:
                nuevas += 1
                self._vistas.add(clave)
            ok, violo = self._veredicto(idx, i, estado)
            if self._volteo(idx, temperatura, i, semilla):
                ok, violo = (0, "ruido:volteo") if ok else (1, None)
            if ok:
                aciertos += 1
            else:
                trazas.append({"id": i, "violo": violo, "salida": None})
        return aciertos, trazas, nuevas

    # ---- verdad conocida (no cuenta consultas) --------------------------

    def precision_exacta(self, config, instancias=None):
        """Acc(c) sin ruido y sin cobrar consultas: la verdad del oráculo."""
        self.validar_config(config)
        instancias = self.instancias if instancias is None else instancias
        idx = self._indices(config)
        estado = self._estado(idx)
        return sum(self._veredicto(idx, x["id"], estado)[0] for x in instancias) / len(instancias)

    # ---- cota superior para asignaciones parciales (Algoritmo 1) ---------

    def instancias_vivas(self, parcial):
        """Ids de las instancias que todavía pueden pasar con las ranuras ya fijadas.

        ``parcial`` es una tupla con las opciones de las primeras ``d`` ranuras
        (``0 <= d <= m``). Sea P = {0, ..., d-1} el conjunto de ranuras fijadas.

        - Conjuntivo: la instancia está viva si ninguna de sus familias está rota por
          las familias siempre rotas, por las opciones fijadas o por una interacción
          cuyas dos opciones están fijadas.
        - Disyuntivo: la instancia está viva si no la anula una interacción cuyas dos
          opciones están fijadas y, además, ya está satisfecha por una ranura fijada
          o tiene algún par (p, a) en una ranura p sin fijar.

        Con d = m (asignación completa) coincide con el conjunto de instancias que pasan.
        """
        d = len(parcial)
        if d > self.m or any(not 0 <= a < self.k for a in parcial):
            raise ValueError(f"asignación parcial inválida: {parcial}")
        activas = [conj for (p, a), (q, b), conj in self.interacciones
                   if p < d and q < d and parcial[p] == a and parcial[q] == b]
        if self.modelo == "conjuntivo":
            rotas = set(self.familias_siempre_rotas)
            for p in range(d):
                rotas |= self.rompe[(p, parcial[p])]
            for conj in activas:
                rotas |= conj
            return [i for i, fams in enumerate(self.familias_instancia) if not rotas.intersection(fams)]
        anuladas = set().union(*activas) if activas else set()
        return [i for i, L in enumerate(self.literales)
                if i not in anuladas and any(p >= d or parcial[p] == a for p, a in L)]

    def cota_superior(self, parcial):
        """Cota superior admisible de Acc(c) para toda configuración c que extiende ``parcial``:
        la fracción de instancias vivas (ver ``instancias_vivas``). No cobra consultas."""
        return len(self.instancias_vivas(parcial)) / self.n

    def veredictos_exactos(self, config):
        """Lista, por instancia, de ``(aprobada, restricción violada)`` sin ruido y sin cobrar consultas."""
        self.validar_config(config)
        idx = self._indices(config)
        estado = self._estado(idx)
        return [self._veredicto(idx, i, estado) for i in range(self.n)]

    def opciones_limpias(self):
        """(Solo conjuntivo) dict ranura → opciones que no rompen ninguna familia. Es la verdad del
        sintético; se usa para diagnosticar los algoritmos, nunca dentro de ellos."""
        if self.modelo != "conjuntivo":
            return {}
        return {r: [a for a in range(self.k) if not self.rompe[(p, a)]] for p, r in enumerate(self.ranuras)}

    def optimo_exacto(self):
        """(Acc*, lista de configuraciones óptimas) por fuerza bruta sobre C, sin cobrar consultas."""
        tamano = self.tamano_espacio()
        if tamano > LIMITE_FUERZA_BRUTA:
            raise ValueError(f"|C| = {tamano} supera el límite de fuerza bruta ({LIMITE_FUERZA_BRUTA})")
        mejor, optimas = -1, []
        t0 = self.temperaturas[0]
        for idx in itertools.product(range(self.k), repeat=self.m):
            estado = self._estado(idx)
            aciertos = sum(self._veredicto(idx, i, estado)[0] for i in range(self.n))
            if aciertos > mejor:
                mejor, optimas = aciertos, [idx]
            elif aciertos == mejor:
                optimas.append(idx)
        return mejor / self.n, [self.config(idx, temperatura=t0) for idx in optimas]

    def descripcion(self):
        """Parámetros del oráculo, para guardarlos junto a cada resultado."""
        return {"modelo": self.modelo, "m": self.m, "k": self.k, "n": self.n,
                "interacciones": len(self.interacciones), "ruido": self.ruido,
                "semilla_ruido": self.semilla_ruido, **self.parametros}


# ---------------------------------------------------------------- generadores

def _interacciones_aleatorias(rng, m, k, cantidad, universo, tamano):
    if cantidad and m < 2:
        raise ValueError("las interacciones necesitan al menos 2 ranuras")
    universo = list(universo)
    tamano = min(tamano, len(universo))
    salida = []
    for _ in range(cantidad):
        p, q = sorted(rng.sample(range(m), 2))
        salida.append(((p, rng.randrange(k)), (q, rng.randrange(k)), frozenset(rng.sample(universo, tamano))))
    return salida


def _acoplar(rng, m, k, cantidad, opcion_de, universo):
    """Interacciones dirigidas: ``cantidad`` pares de ranuras disjuntos cuyas opciones elegidas
    **solo funcionan juntas**.

    Para el par de ranuras (p, q) con opciones elegidas g_p y g_q, cada combinación
    "mixta" ((p, a ≠ g_p), (q, g_q)) y ((p, g_p), (q, b ≠ g_q)) hace fallar todo
    ``universo``. Una configuración que tiene g_p sin g_q (o g_q sin g_p) no
    resuelve ninguna instancia, mientras que (g_p, g_q) juntas no se penalizan.
    Así, el ascenso por coordenadas que parte de una configuración sin g_p ni g_q
    nunca las adopta: cambiar una sola de las dos ranuras lleva a precisión 0.
    """
    if 2 * cantidad > m:
        raise ValueError("no caben tantos pares de ranuras disjuntos")
    ranuras = list(range(m))
    rng.shuffle(ranuras)
    pares, inter = [], []
    for j in range(cantidad):
        p, q = sorted(ranuras[2 * j: 2 * j + 2])
        gp, gq = opcion_de(p), opcion_de(q)
        pares.append({"ranuras": [p, q], "opciones": [gp, gq]})
        todo = frozenset(universo)
        inter += [((p, a), (q, gq), todo) for a in range(k) if a != gp]
        inter += [((p, gp), (q, b), todo) for b in range(k) if b != gq]
    return pares, inter


def generar_conjuntivo(m, k, n, semilla, *, familias=10, limpias_por_ranura=1, prob_rompe=0.2,
                       prob_rompe_opcion0=None, familias_por_instancia=(2, 3), interacciones=0,
                       familias_por_interaccion=1, pares_acoplados=0, fraccion_insoluble=0.0,
                       ruido=0.0, cache=True, ranuras=None, temperaturas=(0.0,)):
    """Oráculo conjuntivo aleatorio.

    Cada ranura tiene ``limpias_por_ranura`` opciones que no rompen nada; cada
    opción no limpia rompe cada familia con probabilidad ``prob_rompe`` (al
    menos una). Si se da ``prob_rompe_opcion0``, la opción 0 de cada ranura (si
    no es limpia) usa esa probabilidad en vez de ``prob_rompe``. Cada instancia
    trae entre 2 y 3 familias distintas.

    Opciones adicionales, que se generan al final y en este orden (con la misma
    semilla, la estructura base es la misma con o sin ellas):

    - ``interacciones``: pares de opciones al azar que rompen familias adicionales.
    - ``pares_acoplados``: interacciones dirigidas (ver ``_acoplar``) sobre las
      opciones limpias; crean óptimos locales controlados para el Algoritmo 3.
    - ``fraccion_insoluble``: fracción de instancias que reciben la familia
      ``imposible``, que ninguna configuración satisface.
    """
    if not 0 <= limpias_por_ranura <= k:
        raise ValueError("limpias_por_ranura debe estar entre 0 y k")
    if max(familias_por_instancia) > familias:
        raise ValueError("una instancia no puede traer más familias de las que existen")
    if pares_acoplados and limpias_por_ranura < 1:
        raise ValueError("los pares acoplados se construyen sobre las opciones limpias")
    if not 0.0 <= fraccion_insoluble <= 1.0:
        raise ValueError("fraccion_insoluble debe estar en [0, 1]")
    rng = random.Random(semilla)
    nombres = [f"f{j}" for j in range(familias)]
    rompe, limpia_de = {}, {}
    for p in range(m):
        limpias = set(rng.sample(range(k), limpias_por_ranura))
        limpia_de[p] = min(limpias) if limpias else None
        for a in range(k):
            if a in limpias:
                rompe[(p, a)] = frozenset()
            else:
                q = prob_rompe_opcion0 if (a == 0 and prob_rompe_opcion0 is not None) else prob_rompe
                rotas = {f for f in nombres if rng.random() < q} or {rng.choice(nombres)}
                rompe[(p, a)] = frozenset(rotas)
    familias_instancia = [list(rng.sample(nombres, rng.choice(familias_por_instancia))) for _ in range(n)]
    inter = _interacciones_aleatorias(rng, m, k, interacciones, nombres, familias_por_interaccion)

    pares = []
    if pares_acoplados:
        pares, dirigidas = _acoplar(rng, m, k, pares_acoplados, limpia_de.get, nombres)
        inter += dirigidas
    siempre_rotas, insolubles = (), []
    if fraccion_insoluble:
        insolubles = sorted(rng.sample(range(n), math.floor(fraccion_insoluble * n + 0.5)))
        for i in insolubles:
            familias_instancia[i].insert(rng.randrange(len(familias_instancia[i]) + 1), "imposible")
        siempre_rotas = ("imposible",)

    parametros = {"generador": "generar_conjuntivo", "semilla": semilla, "familias": familias,
                  "limpias_por_ranura": limpias_por_ranura, "prob_rompe": prob_rompe,
                  "prob_rompe_opcion0": prob_rompe_opcion0,
                  "familias_por_instancia": list(familias_por_instancia),
                  "familias_por_interaccion": familias_por_interaccion,
                  "pares_acoplados": pares, "fraccion_insoluble": fraccion_insoluble,
                  "instancias_insolubles": len(insolubles)}
    return OraculoSintetico("conjuntivo", m, k, rompe=rompe, familias_instancia=familias_instancia,
                            interacciones=inter, familias_siempre_rotas=siempre_rotas, ruido=ruido,
                            semilla_ruido=semilla, cache=cache, ranuras=ranuras, temperaturas=temperaturas,
                            parametros=parametros)


def generar_disyuntivo(m, k, n, semilla, *, literales_por_instancia=3, interacciones=0,
                       instancias_por_interaccion=None, pares_acoplados=0, ruido=0.0, cache=True,
                       ranuras=None, temperaturas=(0.0,)):
    """Oráculo disyuntivo aleatorio: cada instancia trae pares (p, a) sobre ranuras distintas.

    ``pares_acoplados`` agrega interacciones dirigidas (ver ``_acoplar``) sobre
    opciones elegidas al azar: esas dos opciones solo funcionan juntas.
    """
    if not 1 <= literales_por_instancia <= m:
        raise ValueError("literales_por_instancia debe estar entre 1 y m")
    rng = random.Random(semilla)
    literales = [tuple((p, rng.randrange(k)) for p in sorted(rng.sample(range(m), literales_por_instancia)))
                 for _ in range(n)]
    tamano = instancias_por_interaccion or max(1, n // 10)
    inter = _interacciones_aleatorias(rng, m, k, interacciones, range(n), tamano)
    pares = []
    if pares_acoplados:
        elegidas = {p: rng.randrange(k) for p in range(m)}
        pares, dirigidas = _acoplar(rng, m, k, pares_acoplados, elegidas.get, range(n))
        inter += dirigidas
    parametros = {"generador": "generar_disyuntivo", "semilla": semilla,
                  "literales_por_instancia": literales_por_instancia, "instancias_por_interaccion": tamano,
                  "pares_acoplados": pares}
    return OraculoSintetico("disyuntivo", m, k, literales=literales, interacciones=inter, ruido=ruido,
                            semilla_ruido=semilla, cache=cache, ranuras=ranuras, temperaturas=temperaturas,
                            parametros=parametros)


# Caso calibrado con las estadísticas del problema real. Los valores salen de
# scripts/fase2_calibracion_sintetico.py y están documentados, con sus objetivos y
# fuentes, en resultados/calibracion_sintetico.json. No se editan a mano: si se
# recalibra, se copian desde ese archivo (una prueba verifica que coincidan).
_FIJOS_CALIBRADO = {"m": 5, "k": 8, "n": 100, "familias": 14, "familias_por_instancia": (2, 3),
                    "limpias_por_ranura": 1}
CALIBRADOS = {
    # techo 24 %: resultados/calibracion_sintetico.json
    24: {**_FIJOS_CALIBRADO, "fraccion_insoluble": 0.76, "prob_rompe_opcion0": 0.06, "prob_rompe": 0.25,
         "pares_acoplados": 1, "semilla": 7},
    # techo 28 %: resultados/calibracion_sintetico_28.json
    28: {**_FIJOS_CALIBRADO, "fraccion_insoluble": 0.72, "prob_rompe_opcion0": 0.03, "prob_rompe": 0.15,
         "pares_acoplados": 2, "semilla": 3},
}
CALIBRADO = CALIBRADOS[24]


def generar_calibrado(techo=24, *, candidato=None, ruido=0.0, cache=True, temperaturas=(0.0,)):
    """Caso sintético calibrado con el problema real (ver ``resultados/calibracion_sintetico*.json``).

    ``techo`` = 24 (precisión inicial 9 %, óptimo 24 %, 76 instancias insolubles) o 28
    (óptimo 28 %, 72 insolubles). ``candidato`` (dict con ``prob_rompe_opcion0``,
    ``prob_rompe``, ``pares_acoplados`` y ``semilla``) elige otro de los candidatos
    válidos de la calibración en vez del elegido. Usa los nombres de ranura del proyecto.
    """
    c = {**CALIBRADOS[techo], **(candidato or {})}
    o = generar_conjuntivo(c["m"], c["k"], c["n"], c["semilla"], familias=c["familias"],
                           familias_por_instancia=c["familias_por_instancia"],
                           limpias_por_ranura=c["limpias_por_ranura"], fraccion_insoluble=c["fraccion_insoluble"],
                           prob_rompe=c["prob_rompe"], prob_rompe_opcion0=c["prob_rompe_opcion0"],
                           pares_acoplados=c["pares_acoplados"], ruido=ruido, cache=cache,
                           ranuras=["rol", "estrategia", "formato", "estilo", "cierre"], temperaturas=temperaturas)
    o.parametros.update({"generador": "generar_calibrado", "techo": techo})
    return o


def generar_peor_caso_backtracking(m, k, n, *, ranuras=None):
    """Caso en que la cota no poda nada: el Algoritmo 1 recorre el árbol completo.

    Modelo disyuntivo con un solo par por instancia, siempre en la **última** ranura:
    la instancia i pasa si la última ranura vale ``i mod k``. En todo nodo interno la
    última ranura está sin fijar, así que todas las instancias están vivas y la cota
    vale 1; pero ninguna configuración resuelve más de ⌈n/k⌉ instancias, así que con
    k ≥ 2 la mejor precisión es menor que 1 y la cota nunca es ≤ que la mejor.
    """
    if k < 2:
        raise ValueError("el peor caso necesita k >= 2")
    literales = [((m - 1, i % k),) for i in range(n)]
    return OraculoSintetico("disyuntivo", m, k, literales=literales, ranuras=ranuras,
                            parametros={"generador": "generar_peor_caso_backtracking"})


def generar_contraejemplo_coordenadas(m, k, n, *, ranuras=None):
    """Contraejemplo construido del Algoritmo 3 (docs/derivaciones/algoritmo3_coordenadas.md, §5).

    Modelo conjuntivo; las ranuras 0 y 1 están acopladas y las demás no influyen. Familias: "h" (las
    instancias 0..n−2) y "z" (la instancia n−1). Opciones 0 y 1 de las ranuras 0 y 1: no rompen nada
    solas; opciones ≥ 2 de esas ranuras: rompen h y z. Interacciones (solo rompen):
    (0,0)+(1,0) → {h}; (0,1)+(1,0) → {h, z}; (0,0)+(1,1) → {h, z}. Resultado:
    Acc = 1/n si (x_0, x_1) = (0, 0), Acc = 1 si es (1, 1) y Acc = 0 en cualquier otro caso.
    Desde la configuración inicial por defecto (todo 0) ningún cambio de una ranura mejora.
    """
    if m < 2 or k < 2 or n < 2:
        raise ValueError("el contraejemplo necesita m >= 2, k >= 2 y n >= 2")
    rompe = {(p, a): (frozenset({"h", "z"}) if p < 2 and a >= 2 else frozenset())
             for p in range(m) for a in range(k)}
    familias = [("h",)] * (n - 1) + [("z",)]
    interacciones = [((0, 0), (1, 0), {"h"}), ((0, 1), (1, 0), {"h", "z"}), ((0, 0), (1, 1), {"h", "z"})]
    return OraculoSintetico("conjuntivo", m, k, rompe=rompe, familias_instancia=familias,
                            interacciones=interacciones, ranuras=ranuras,
                            parametros={"generador": "generar_contraejemplo_coordenadas", "m": m, "k": k, "n": n})


def desde_3sat(clausulas, num_variables, *, interacciones=(), ruido=0.0, semilla_ruido=0, cache=True):
    """Construye el caso de CONFIG-EXACTA de la reducción desde 3-SAT.

    ``clausulas`` usa la notación DIMACS: el literal ``v`` es x_v y ``-v`` es ¬x_v,
    con variables numeradas desde 1. Una ranura por variable (opciones 0 = falso,
    1 = verdadero), una instancia por cláusula, y L_j contiene (v-1, 1) por cada
    literal x_v y (v-1, 0) por cada ¬x_v.
    """
    literales = []
    for c in clausulas:
        if not c or any(l == 0 or abs(l) > num_variables for l in c):
            raise ValueError(f"cláusula inválida: {c}")
        literales.append(tuple((abs(l) - 1, 1 if l > 0 else 0) for l in c))
    parametros = {"generador": "desde_3sat", "num_variables": num_variables, "clausulas": len(clausulas)}
    oraculo = OraculoSintetico("disyuntivo", num_variables, 2, literales=literales, interacciones=interacciones,
                               ruido=ruido, semilla_ruido=semilla_ruido, cache=cache, parametros=parametros)
    oraculo.clausulas = [list(c) for c in clausulas]
    return oraculo


def desde_cobertura_maxima(conjuntos, num_elementos, q, *, cache=True):
    """Construye el caso de CONFIG-EXACTA de la reducción reparada desde Cobertura Máxima.

    Ver ``docs/derivaciones/reduccion_cobertura_maxima.md``. ``conjuntos`` es la colección
    S_1, …, S_r de subconjuntos de U = {0, …, num_elementos − 1} y ``q`` (1 ≤ q ≤ r) el número de
    conjuntos que se eligen. Se crean q ranuras, cada una con las r opciones «elegir S_j», y una
    instancia por elemento e con L_e = {(p, j) : 0 ≤ p < q, e ∈ S_j}: la instancia pasa si alguna
    ranura elige un conjunto que contiene a e, de modo que Acc(c)·|U| = |S_{c_0} ∪ … ∪ S_{c_{q−1}}|.
    """
    conjuntos = [frozenset(int(e) for e in s) for s in conjuntos]
    r = len(conjuntos)
    if num_elementos < 1 or not 1 <= q <= r:
        raise ValueError("se necesita al menos un elemento y 1 ≤ q ≤ r (con q ≥ r el caso es trivial)")
    if any(not 0 <= e < num_elementos for s in conjuntos for e in s):
        raise ValueError("hay elementos fuera del universo")
    literales = [tuple((p, j) for p in range(q) for j, s in enumerate(conjuntos) if e in s)
                 for e in range(num_elementos)]
    parametros = {"generador": "desde_cobertura_maxima", "elementos": num_elementos, "conjuntos": r, "q": q}
    oraculo = OraculoSintetico("disyuntivo", q, r, literales=literales, cache=cache, parametros=parametros)
    oraculo.conjuntos = [sorted(s) for s in conjuntos]
    return oraculo


def generar_3sat(num_variables, razon, semilla, *, ruido=0.0, cache=True):
    """Fórmula 3-SAT aleatoria con round(razon · num_variables) cláusulas sobre variables distintas."""
    if num_variables < 3:
        raise ValueError("3-SAT necesita al menos 3 variables")
    rng = random.Random(semilla)
    num_clausulas = max(1, math.floor(razon * num_variables + 0.5))
    clausulas = [[v if rng.random() < 0.5 else -v for v in sorted(rng.sample(range(1, num_variables + 1), 3))]
                 for _ in range(num_clausulas)]
    oraculo = desde_3sat(clausulas, num_variables, ruido=ruido, semilla_ruido=semilla, cache=cache)
    oraculo.parametros.update({"generador": "generar_3sat", "semilla": semilla, "razon": razon})
    return oraculo
