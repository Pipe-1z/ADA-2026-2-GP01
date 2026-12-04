"""Demostración para la sustentación: los resultados centrales del proyecto en vivo, sin GPU.

Cada sección construye un caso pequeño con el oráculo sintético, corre el código del proyecto,
imprime lo que hay que mirar y comprueba con ``assert`` lo que afirma el informe. Tarda unos segundos
y no usa el modelo ni el caché. El guion de qué decir en cada sección está en
``docs/sustentacion/guion_demostracion.md``.

Secciones (en el orden del guion):

  reduccion     3-SAT → CONFIG-EXACTA: Acc = 1 si y solo si la fórmula es satisfacible (Capítulo 3).
  backtracking  Algoritmo 1: mismo óptimo que la fuerza bruta, con menos consultas; peor caso (Capítulo 4).
  sh            Algoritmo 2: el código cobra exactamente lo que dice la fórmula con tope (Sección 5.2).
  coordenadas   Algoritmo 3: el contraejemplo lo atrapa; dos ranuras con filtro por SH escapa (Sección 5.3).
  presupuesto   Control de B: se detiene antes de superarlo y devuelve la mejor encontrada (Sección 5.7).
  entrega       entrega.json coherente con resultados/ (pruebas/verificar_entrega.py).

Uso, desde la raíz del repositorio (con PYTHONUTF8=1 en Windows):

    python scripts/demo.py                 # todas las secciones
    python scripts/demo.py coordenadas     # una o varias secciones
"""

import argparse
import itertools
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from oraculo_ada.algoritmos.backtracking import backtracking  # noqa: E402
from oraculo_ada.algoritmos.coordenadas import ascenso_coordenadas  # noqa: E402
from oraculo_ada.algoritmos.estrategias import dos_ranuras_sh  # noqa: E402
from oraculo_ada.algoritmos.fuerza_bruta import fuerza_bruta  # noqa: E402
from oraculo_ada.algoritmos.successive_halving import costo_sh, successive_halving  # noqa: E402
from oraculo_ada.oraculos.sintetico import (  # noqa: E402
    desde_3sat, generar_conjuntivo, generar_contraejemplo_coordenadas, generar_peor_caso_backtracking)


def titulo(texto):
    print("\n" + "=" * 78 + f"\n{texto}\n" + "=" * 78)


def indices(o, c):
    return tuple(c[r] for r in o.ranuras)


def pct(p):
    return f"{p * 100:.1f} %".replace(".", ",")


def fraccion(p, n):
    return f"{Fraction(round(p * n), n)} ({pct(p)})"


# ---------------------------------------------------------------- 1. reducción desde 3-SAT

def reduccion():
    titulo("1. Reducción 3-SAT → CONFIG-EXACTA")
    print("Una ranura por variable (opción 0 = falso, 1 = verdadero) y una instancia por cláusula;\n"
          "la instancia pasa si la configuración hace verdadero alguno de sus literales.\n")
    formulas = {
        "φ₁ (satisfacible)": [[1, 2, 3], [-1, -2, 3], [1, -2, -3], [-1, 2, -3]],
        # las 8 cláusulas posibles sobre x1, x2, x3: toda asignación falsifica exactamente una
        "φ₂ (insatisfacible)": [[s1 * 1, s2 * 2, s3 * 3] for s1, s2, s3 in itertools.product((1, -1), repeat=3)],
    }
    for nombre, clausulas in formulas.items():
        o = desde_3sat(clausulas, 3)
        r = fuerza_bruta(o)
        satisfacible = any(all(any((l > 0) == bool(x[abs(l) - 1]) for l in c) for c in clausulas)
                           for x in itertools.product((0, 1), repeat=3))
        print(f"{nombre}: {len(clausulas)} cláusulas")
        print(f"   mejor configuración (x1, x2, x3) = {indices(o, r.mejor_config)},"
              f" Acc = {fraccion(r.mejor_precision, o.n)}")
        assert (r.mejor_precision == 1.0) == satisfacible        # Teorema 3.3: Acc = 1 ⇔ satisfacible
    print("\nCon φ₂ ninguna asignación pasa todas: el máximo es 7/8 de las cláusulas, que es justo lo que")
    print("logra una configuración al azar en esperanza (Proposición 3.7); mejorar 7/8 es NP-difícil (Håstad).")
    print("OK: Acc = 1 exactamente cuando la fórmula es satisfacible.")


# ---------------------------------------------------------------- 2. backtracking

def backtracking_demo():
    titulo("2. Algoritmo 1: backtracking con poda por cota superior")
    o_fb, o_bt = (generar_conjuntivo(5, 4, 60, 3, limpias_por_ranura=0, interacciones=6) for _ in range(2))
    fb, bt = fuerza_bruta(o_fb), backtracking(o_bt)
    print(f"Caso conjuntivo: m = {o_bt.m} ranuras, k = {o_bt.k} opciones, n = {o_bt.n} instancias,"
          f" |C| = {o_bt.k ** o_bt.m}")
    print(f"   fuerza bruta:  Acc = {pct(fb.mejor_precision)}   consultas = {o_fb.consultas}")
    print(f"   backtracking:  Acc = {pct(bt.mejor_precision)}   consultas = {o_bt.consultas}"
          f"   nodos = {bt.nodos_explorados} de {bt.nodos_peor_caso} en el peor caso")
    assert bt.mejor_precision == fb.mejor_precision and o_bt.consultas <= o_fb.consultas
    p = generar_peor_caso_backtracking(3, 3, 9)
    rp = backtracking(p)
    print(f"Peor caso construido (m = 3, k = 3, n = 9): consultas = {p.consultas} = k^m · n = {3 ** 3 * 9}")
    assert p.consultas == 3 ** 3 * 9
    print("OK: el mismo óptimo que la fuerza bruta (Teorema 4.3); en el peor caso no poda nada")
    print("y cuesta Θ(k^m · n) (Teorema 4.4).")


# ---------------------------------------------------------------- 3. Successive Halving

def sh():
    titulo("3. Algoritmo 2: Successive Halving, costo exacto con el tope de n")
    o = generar_conjuntivo(4, 4, 40, 5)                    # |C| = 256 candidatos, n = 40
    candidatos = list(o.espacio())
    for n0 in (1, 2, 5):
        o2 = generar_conjuntivo(4, 4, 40, 5)
        r = successive_halving(o2, candidatos, n0=n0, semilla_instancias=7)
        esperado = costo_sh(len(candidatos), n0, o2.n)
        rondas = " ".join(f"{s}×{nr}" for s, nr in esperado["por_ronda"])
        print(f"n₀ = {n0}: rondas (candidatos × instancias) = {rondas}")
        print(f"   fórmula: {esperado['sin_reutilizar']} + {o2.n} para completar al ganador"
              f" = {esperado['sin_reutilizar'] + o2.n};  código: {r.consultas_solicitadas}")
        assert r.consultas_solicitadas == esperado["sin_reutilizar"] + o2.n
    print("Desde que n₀ · 2^r supera n, cada ronda usa n instancias: por eso la fórmula del enunciado,")
    print("|C| · n₀ · log₂|C|, no sirve con el tope (Apéndice D).")
    print("OK: el conteo del código coincide con la fórmula (Teorema 5.2) en todos los n₀ probados.")


# ---------------------------------------------------------------- 4. coordenadas y su contraejemplo

def coordenadas():
    titulo("4. Algoritmo 3: el contraejemplo y cómo se escapa")
    m, k, n = 3, 3, 5
    o = generar_contraejemplo_coordenadas(m, k, n)
    print("Paisaje: Acc = 1/n si (x0, x1) = (0, 0); Acc = 1 si es (1, 1); Acc = 0 en otro caso.")
    a3 = ascenso_coordenadas(o, orden=list(o.ranuras))
    print(f"   Algoritmo 3 desde (0, 0, 0): termina en {indices(o, a3.mejor_config)},"
          f" Acc = {fraccion(a3.mejor_precision, n)}, tras {a3.evaluaciones} evaluaciones")
    fb = fuerza_bruta(generar_contraejemplo_coordenadas(m, k, n))
    print(f"   óptimo (fuerza bruta): {indices(o, fb.mejor_config)}, Acc = {fraccion(fb.mejor_precision, n)}")
    assert abs(a3.mejor_precision - 1 / n) < 1e-12 and fb.mejor_precision == 1.0
    print("   Cambiar una sola ranura desde (0, 0, ·) da 0: ningún movimiento de una ranura mejora.")
    o2 = generar_contraejemplo_coordenadas(m, k, n)
    d = dos_ranuras_sh(o2, n0=1, rondas=1, semilla_instancias=1, orden=list(o2.ranuras))
    print(f"   Dos ranuras con filtro por SH: {indices(o2, d['mejor_config'])},"
          f" Acc = {fraccion(d['mejor_precision'], n)}")
    assert d["mejor_precision"] == 1.0
    print("OK: el Algoritmo 3 queda en 1/n (la razón no está acotada: Teorema 5.10); el movimiento doble llega a 1.")


# ---------------------------------------------------------------- 5. presupuesto B

def presupuesto():
    titulo("5. Control del presupuesto B")
    caso = lambda: generar_conjuntivo(5, 8, 100, 1)          # noqa: E731
    o = caso()
    libre = ascenso_coordenadas(o, orden=list(o.ranuras))
    print(f"Algoritmo 3 sin presupuesto: {o.consultas} consultas, Acc = {pct(libre.mejor_precision)}")
    for B in (o.consultas // 2, o.n - 1):
        ob = caso()
        r = ascenso_coordenadas(ob, orden=list(ob.ranuras), presupuesto=B)
        mejor = "ninguna" if r.mejor_config is None else f"{indices(ob, r.mejor_config)}, Acc = {pct(r.mejor_precision)}"
        print(f"   B = {B}: usó {ob.consultas} consultas (≤ B), agotado = {r.presupuesto_agotado}, mejor: {mejor}")
        assert ob.consultas <= B and r.presupuesto_agotado
    print("Con B < n no alcanza ni para una evaluación: no consulta nada y no devuelve configuración.")
    print("OK: nunca se supera B; se comprueba antes de cada evaluación (costo_evaluacion).")


# ---------------------------------------------------------------- 6. entrega

def entrega():
    titulo("6. entrega.json contra resultados/")
    sys.stdout.flush()
    r = subprocess.run([sys.executable, str(RAIZ / "pruebas" / "verificar_entrega.py")], cwd=RAIZ)
    assert r.returncode == 0


SECCIONES = {"reduccion": reduccion, "backtracking": backtracking_demo, "sh": sh, "coordenadas": coordenadas,
             "presupuesto": presupuesto, "entrega": entrega}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("secciones", nargs="*", choices=[[]] + list(SECCIONES), metavar="sección",
                    help=", ".join(SECCIONES))
    args = ap.parse_args(argv)
    for nombre in args.secciones or SECCIONES:
        SECCIONES[nombre]()
    print("\nDemostración terminada: todas las comprobaciones pasaron.")


if __name__ == "__main__":
    main()
