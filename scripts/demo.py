"""Demostración para la sustentación: los resultados centrales del proyecto en vivo, sin GPU.

Cada sección construye un caso (sintético, o la tabla real del subespacio de la Fase 7), corre el código del
proyecto, imprime lo que hay que mirar y comprueba con ``assert`` lo que afirma el informe. No usa el modelo
ni el caché. El guion de qué decir en cada sección está en ``docs/sustentacion/guion_demostracion.md``.

Secciones (en el orden del guion):

  reduccion     3-SAT → CONFIG-EXACTA: Acc = 1 si y solo si la fórmula es satisfacible (Capítulo 3).
  backtracking  Algoritmo 1: mismo óptimo que la fuerza bruta, con menos consultas; peor caso (Capítulo 4).
  sh            Algoritmo 2: el código cobra exactamente lo que dice la fórmula con tope (Sección 5.2).
  coordenadas   Algoritmo 3: el contraejemplo lo atrapa; dos ranuras con filtro por SH escapa (Sección 5.3).
  tn            Consultas medidas frente a T(n) al crecer n y m (Capítulo 6).
  presupuesto   Control de B: se detiene antes de superarlo y devuelve la mejor encontrada (Sección 5.7).
  subespacio    Los algoritmos sobre la tabla real del subespacio, frente a su óptimo exacto (Sección 7.4).
  entrega       entrega.json coherente con resultados/ (pruebas/verificar_entrega.py).

Parámetros para cambiar en vivo: ``--m`` ranuras, ``--k`` opciones por ranura, ``--n`` instancias y ``--B``
presupuesto (en ``presupuesto``; en ``subespacio``, el B de los esquemas de reparto). ``--pytest`` corre
además todas las pruebas del repositorio.

Uso, desde la raíz del repositorio (con PYTHONUTF8=1 en Windows):

    python scripts/demo.py                         # todas las secciones con los valores por defecto
    python scripts/demo.py tn --m 4 --k 3 --n 50   # una sección con otros tamaños
    python scripts/demo.py subespacio --B 700
    python scripts/demo.py --pytest                # solo las pruebas
"""

import argparse
import itertools
import statistics
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from oraculo_ada.algoritmos.backtracking import backtracking  # noqa: E402
from oraculo_ada.algoritmos.coordenadas import (  # noqa: E402
    HIPOTESIS_PRIMERA_ENTREGA, ascenso_coordenadas, cota_consultas_coordenadas)
from oraculo_ada.algoritmos.estrategias import dos_ranuras_sh  # noqa: E402
from oraculo_ada.algoritmos.fuerza_bruta import fuerza_bruta  # noqa: E402
from oraculo_ada.algoritmos.recocido import recocido_simulado  # noqa: E402
from oraculo_ada.algoritmos.reparto import reparto_sh, reparto_ucb1, reparto_uniforme  # noqa: E402
from oraculo_ada.algoritmos.successive_halving import costo_sh, successive_halving  # noqa: E402
from oraculo_ada.oraculos.sintetico import (  # noqa: E402
    desde_3sat, generar_conjuntivo, generar_contraejemplo_coordenadas, generar_peor_caso_backtracking)
from oraculo_ada.oraculos.tabla import OraculoTabla  # noqa: E402

# Valores por defecto: casos que corren en menos de un segundo. Se cambian con --m, --k, --n y --B.
P = argparse.Namespace(m=5, k=4, n=60, B=None, semilla=3)
MAX_ESPACIO = 50_000          # más configuraciones haría lenta la fuerza bruta en vivo
TABLA_REAL = RAIZ / "resultados" / "fase7_tabla_subespacio.json"


def titulo(texto):
    print("\n" + "=" * 78 + f"\n{texto}\n" + "=" * 78)


def indices(o, c):
    return tuple(c[r] for r in o.ranuras)


def pct(p):
    return f"{p * 100:.1f} %".replace(".", ",")


def fraccion(p, n):
    return f"{Fraction(round(p * n), n)} ({pct(p)})"


def caso(m=None, k=None, n=None, semilla=None):
    """Caso conjuntivo exigente (toda opción rompe alguna familia), con interacciones (el óptimo no es trivial)."""
    return generar_conjuntivo(m or P.m, k or P.k, n or P.n, P.semilla if semilla is None else semilla,
                              limpias_por_ranura=0, interacciones=6)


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
    m, k, n = P.m, P.k, P.n
    C = k ** m
    print(f"Caso conjuntivo: m = {m} ranuras, k = {k} opciones, n = {n} instancias, |C| = k^m = {C}")
    o_bt = caso()
    bt = backtracking(o_bt)
    if C <= MAX_ESPACIO:
        o_fb = caso()
        fb = fuerza_bruta(o_fb)
        print(f"   fuerza bruta:  Acc = {pct(fb.mejor_precision)}   consultas = {o_fb.consultas}"
              f"   (fórmula k^m · n = {C * n})")
        assert o_fb.consultas == C * n and bt.mejor_precision == fb.mejor_precision
    else:
        print(f"   (fuerza bruta omitida: |C| = {C} es demasiado para correrla en vivo)")
    print(f"   backtracking:  Acc = {pct(bt.mejor_precision)}   consultas = {o_bt.consultas}"
          f"   nodos = {bt.nodos_explorados} de {bt.nodos_peor_caso} en el peor caso")
    assert o_bt.consultas <= C * n
    p = generar_peor_caso_backtracking(m, k, n)
    backtracking(p)
    print(f"Peor caso construido (los mismos m, k y n): consultas = {p.consultas} = k^m · n = {C * n}")
    assert p.consultas == C * n
    print("OK: el mismo óptimo que la fuerza bruta (Teorema 4.3); en el peor caso no poda nada")
    print("y cuesta Θ(k^m · n) (Teorema 4.4).")


# ---------------------------------------------------------------- 3. Successive Halving

def sh():
    titulo("3. Algoritmo 2: Successive Halving, costo exacto con el tope de n")
    o = caso()
    candidatos = list(o.espacio())
    print(f"|C| = {len(candidatos)} candidatos (k^m), n = {o.n} instancias")
    for n0 in sorted({1, 2, min(5, o.n)}):
        o2 = caso()
        r = successive_halving(o2, candidatos, n0=n0, semilla_instancias=7, regla1=False)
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
    m, k, n = max(P.m, 2), max(P.k, 2), max(P.n, 2)
    o = generar_contraejemplo_coordenadas(m, k, n)
    print(f"m = {m}, k = {k}, n = {n}. Paisaje: Acc = 1/n si (x0, x1) = (0, 0); Acc = 1 si es (1, 1);"
          " Acc = 0 en otro caso.")
    a3 = ascenso_coordenadas(o, orden=list(o.ranuras))
    cero = (0,) * m
    print(f"   Algoritmo 3 desde {cero}: termina en {indices(o, a3.mejor_config)},"
          f" Acc = {fraccion(a3.mejor_precision, n)}")
    print(f"   evaluaciones = {a3.evaluaciones}; fórmula de una pasada sin mejora, 1 + m(k − 1) = {1 + m * (k - 1)}")
    assert abs(a3.mejor_precision - 1 / n) < 1e-12 and a3.evaluaciones == 1 + m * (k - 1)
    if k ** m <= MAX_ESPACIO:
        fb = fuerza_bruta(generar_contraejemplo_coordenadas(m, k, n))
        print(f"   óptimo (fuerza bruta): {indices(o, fb.mejor_config)}, Acc = {fraccion(fb.mejor_precision, n)}")
        assert fb.mejor_precision == 1.0
    print("   Cambiar una sola ranura desde (0, 0, ·) da 0: ningún movimiento de una ranura mejora.")
    o2 = generar_contraejemplo_coordenadas(m, k, n)
    d = dos_ranuras_sh(o2, n0=1, rondas=1, semilla_instancias=1, orden=list(o2.ranuras))
    print(f"   Dos ranuras con filtro por SH: {indices(o2, d['mejor_config'])},"
          f" Acc = {fraccion(d['mejor_precision'], n)}")
    assert d["mejor_precision"] == 1.0
    print(f"OK: el Algoritmo 3 queda en 1/n, a una razón n = {n} del óptimo, que no está acotada (Teorema 5.10);")
    print("el movimiento doble llega a 1.")


# ---------------------------------------------------------------- 5. crecimiento de T(n)

def tn():
    titulo("5. Consultas medidas frente a la función de eficiencia T")
    m, k, n = P.m, P.k, P.n
    I = 3                                               # pasadas máximas del Algoritmo 3 (las del notebook)
    print(f"m = {m}, k = {k}; n crece al doble. Fuerza bruta: T = k^m · n. Successive Halving con n₀ = 2:")
    print("fórmula exacta con tope. Algoritmo 3: cota n · [1 + I · m(k − 1)] con I = 3 (Lema 5.6).\n")
    print(f"{'n':>6} | {'FB medida':>10} {'k^m·n':>10} | {'SH medida':>10} {'fórmula':>10} |"
          f" {'A3 medida':>10} {'cota A3':>10} | {'seg. CPU':>8}")
    for nn in (max(n // 4, 2), max(n // 2, 2), n, 2 * n):
        t0 = time.perf_counter()
        if k ** m <= MAX_ESPACIO:
            ofb = caso(n=nn)
            fuerza_bruta(ofb)
            fb = ofb.consultas
            assert fb == k ** m * nn
        else:
            fb = "—"
        osh = caso(n=nn)
        r = successive_halving(osh, list(osh.espacio()), n0=2, semilla_instancias=7, regla1=False)
        f_sh = costo_sh(k ** m, 2, nn)["sin_reutilizar"] + nn
        assert r.consultas_solicitadas == f_sh
        oa = caso(n=nn)
        a3 = ascenso_coordenadas(oa, orden=list(oa.ranuras), max_pasadas=I)
        cota = cota_consultas_coordenadas([k] * m, nn, I)
        assert a3.consultas_solicitadas <= cota
        seg = time.perf_counter() - t0
        print(f"{nn:>6} | {fb!s:>10} {k ** m * nn:>10} | {r.consultas_solicitadas:>10} {f_sh:>10} |"
              f" {a3.consultas_solicitadas:>10} {cota:>10} | {seg:>8.2f}")
    print(f"\nAhora crece m (n = {n}): el espacio k^m es exponencial en m, la entrada solo crece como m·k + n.")
    print(f"{'m':>3} | {'|C| = k^m':>10} | {'FB = k^m·n':>11} | {'cota A3':>9}")
    for mm in range(2, m + 2):
        print(f"{mm:>3} | {k ** mm:>10} | {k ** mm * n:>11} | {cota_consultas_coordenadas([k] * mm, n, I):>9}")
    print("OK: la fuerza bruta y Successive Halving cobran exactamente su fórmula; el Algoritmo 3 queda bajo")
    print("su cota, lineal en n y en m (Capítulo 6).")


# ---------------------------------------------------------------- 6. presupuesto B

def presupuesto():
    titulo("6. Control del presupuesto B")
    o = caso(n=max(P.n, 2))
    libre = ascenso_coordenadas(o, orden=list(o.ranuras))
    print(f"m = {o.m}, k = {o.k}, n = {o.n}. Algoritmo 3 sin presupuesto: {o.consultas} consultas,"
          f" Acc = {pct(libre.mejor_precision)}")
    presupuestos = [P.B] if P.B is not None else [o.consultas // 2]
    presupuestos.append(o.n - 1)
    for B in presupuestos:
        ob = caso(n=max(P.n, 2))
        r = ascenso_coordenadas(ob, orden=list(ob.ranuras), presupuesto=B)
        mejor = ("ninguna" if r.mejor_config is None
                 else f"{indices(ob, r.mejor_config)}, Acc = {pct(r.mejor_precision)}")
        print(f"   B = {B}: usó {ob.consultas} consultas (≤ B), agotado = {r.presupuesto_agotado}, mejor: {mejor}")
        assert ob.consultas <= B
        assert r.presupuesto_agotado == (B < o.consultas)
    print("Con B < n no alcanza ni para una evaluación: no consulta nada y no devuelve configuración.")
    print("OK: nunca se supera B; se comprueba antes de cada evaluación (costo_evaluacion).")


# ---------------------------------------------------------------- 7. subespacio real

def subespacio():
    titulo("7. Subespacio real de la Fase 7: los algoritmos frente al óptimo exacto")
    nuevo = lambda: OraculoTabla.desde_archivo(TABLA_REAL)        # noqa: E731  caché propio vacío
    o = nuevo()
    print("Tabla con los veredictos ya medidos en la T4 (resultados/fase7_tabla_subespacio.json):")
    print("   " + ", ".join(f"{r} ∈ {o.opciones[r]}" for r in o.ranuras) + f"; n = {o.n} instancias de búsqueda.")
    print(f"   {o.tamano_espacio()} configuraciones con temperatura 0,0. Ninguna consulta al modelo: las consultas")
    print("   que se cuentan son las que habría costado cada corrida.\n")
    precisiones = {indices(o, c): o.evaluar(c).precision for c in o.espacio()}
    opt = max(precisiones.values())
    optimas = [c for c, p in precisiones.items() if p == opt]
    print(f"Óptimo exacto: {pct(opt)}, en {len(optimas)} configuraciones: {', '.join(map(str, optimas))}")

    def fila(nombre, config, consultas, nota=""):
        acc = precisiones[indices(o, config)] if config is not None else None
        texto = "—" if acc is None else f"{pct(acc)}  regret {(opt - acc) * 100:.0f} pts".replace(".", ",")
        print(f"   {nombre:<34} {str(indices(o, config)) if config else 'ninguna':<18} {texto:<22}"
              f" consultas {consultas:>5} {nota}")
        return acc

    print(f"\n   {'Método':<34} {'Configuración':<18} {'Acc':<22}")
    t = nuevo()
    assert fila("Fuerza bruta", fuerza_bruta(t).mejor_config, t.consultas) == opt
    t = nuevo()
    bt = backtracking(t)
    assert fila("Algoritmo 1 (backtracking)", bt.mejor_config, t.consultas, f"nodos {bt.nodos_explorados}") == opt
    t = nuevo()
    a3 = ascenso_coordenadas(t, hipotesis=HIPOTESIS_PRIMERA_ENTREGA)
    fila("Algoritmo 3 (primera entrega)", a3.mejor_config, t.consultas)
    t = nuevo()
    a3s = ascenso_coordenadas(t, hipotesis=HIPOTESIS_PRIMERA_ENTREGA, poda="ninguna")
    fila("Algoritmo 3 sin poda", a3s.mejor_config, t.consultas)
    t = nuevo()
    d = dos_ranuras_sh(t, n0=2, rondas=2, semilla_instancias=1, hipotesis=HIPOTESIS_PRIMERA_ENTREGA)
    fila("Dos ranuras con filtro por SH", d["mejor_config"], t.consultas)
    t = nuevo()
    rs = recocido_simulado(t, semilla_busqueda=1, tau0=0.05, alfa=0.95, max_propuestas=500)
    fila("Recocido simulado (semilla 1)", rs.mejor_config, t.consultas)

    B = P.B if P.B is not None else 1600
    reps = 50
    print(f"\nReparto del presupuesto B = {B} entre las {o.tamano_espacio()} configuraciones,"
          f" {reps} semillas de instancias:")
    for nombre, f in (("uniforme", reparto_uniforme), ("Successive Halving", reparto_sh), ("UCB1", reparto_ucb1)):
        aciertos, regrets, factible = 0, [], True
        for s in range(1, reps + 1):
            t = nuevo()
            r = f(t, list(t.espacio()), B, semilla_instancias=s)
            if r.elegido is None:
                factible = False
                break
            assert t.consultas <= B
            acc = precisiones[indices(t, r.elegido)]
            aciertos += acc == opt
            regrets.append(opt - acc)
        if not factible:
            print(f"   {nombre:<20} no es factible con B = {B}")
            continue
        print(f"   {nombre:<20} elige una óptima en {aciertos}/{reps}; regret medio"
              f" {statistics.mean(regrets) * 100:.2f} pts".replace(".", ","))
    print("OK: los exactos encuentran el óptimo; las heurísticas se miden contra él (Secciones 7.4 y 7.5).")


# ---------------------------------------------------------------- 8. entrega

def entrega():
    titulo("8. entrega.json contra resultados/")
    sys.stdout.flush()
    r = subprocess.run([sys.executable, str(RAIZ / "pruebas" / "verificar_entrega.py")], cwd=RAIZ)
    assert r.returncode == 0


def pruebas():
    titulo("Pruebas del repositorio (pytest)")
    sys.stdout.flush()
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=RAIZ)
    assert r.returncode == 0, "alguna prueba falló"


SECCIONES = {"reduccion": reduccion, "backtracking": backtracking_demo, "sh": sh, "coordenadas": coordenadas,
             "tn": tn, "presupuesto": presupuesto, "subespacio": subespacio, "entrega": entrega}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("secciones", nargs="*", metavar="sección", help=", ".join(SECCIONES))
    ap.add_argument("--m", type=int, default=5, help="ranuras (por defecto 5)")
    ap.add_argument("--k", type=int, default=4, help="opciones por ranura (por defecto 4)")
    ap.add_argument("--n", type=int, default=60, help="instancias (por defecto 60)")
    ap.add_argument("--B", type=int, default=None, help="presupuesto (presupuesto y subespacio)")
    ap.add_argument("--semilla", type=int, default=3, help="semilla del caso sintético (por defecto 3)")
    ap.add_argument("--pytest", action="store_true", help="correr todas las pruebas del repositorio")
    args = ap.parse_args(argv)
    desconocidas = [s for s in args.secciones if s not in SECCIONES]
    if desconocidas:
        ap.error(f"secciones desconocidas: {desconocidas}; las válidas son {', '.join(SECCIONES)}")
    if args.m < 2 or args.k < 2 or args.n < 2 or (args.B is not None and args.B < 0):
        ap.error("se necesita m ≥ 2, k ≥ 2, n ≥ 2 y B ≥ 0")
    if args.k ** args.m > MAX_ESPACIO:
        ap.error(f"k^m = {args.k ** args.m} configuraciones es demasiado para una demostración en vivo"
                 f" (máximo {MAX_ESPACIO})")
    for clave in ("m", "k", "n", "B", "semilla"):
        setattr(P, clave, getattr(args, clave))
    secciones = args.secciones or ([] if args.pytest else list(SECCIONES))
    for nombre in secciones:
        SECCIONES[nombre]()
    if args.pytest:
        pruebas()
    print("\nDemostración terminada: todas las comprobaciones pasaron.")


if __name__ == "__main__":
    main()
