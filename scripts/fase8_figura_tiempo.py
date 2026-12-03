"""Figura del tiempo real en la T4 frente a n (informe, Sección 6.3), desde resultados/fase7_tiempo.json.

Panel izquierdo: segundos por evaluación de cada configuración medida y su media, con la recta ajustada
T(n) = a + b·n (mínimos cuadrados, calculada en la Fase 7). Panel derecho: segundos por consulta, T(n)/n,
con la curva a/n + b del mismo ajuste y la asíntota b. No usa GPU: solo lee el archivo de resultados.

Uso: python scripts/fase8_figura_tiempo.py  →  figuras/fase7_tiempo_t4.png
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from oraculo_ada import rutas
from oraculo_ada.registro import cargar_resultado

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fase6_figuras import OBSERVADO, SUPERFICIE, TEORICO, TEXTO, TEXTO2, estilo  # noqa: E402

SALIDA = rutas.RAIZ / "figuras" / "fase7_tiempo_t4.png"


def main():
    r = cargar_resultado("fase7_tiempo")
    d = r["datos"]
    a, b = d["ajuste_a_mas_b_n"]["a"], d["ajuste_a_mas_b_n"]["b"]
    ns, medias = d["n"], d["segundos_medios"]
    malla = list(range(1, max(ns) + 1))
    fig, (izq, der) = plt.subplots(1, 2, figsize=(10.5, 4.2), facecolor=SUPERFICIE)
    for ax in (izq, der):
        estilo(ax)
    xs = [m["n"] for m in d["mediciones"]]
    izq.scatter(xs, [m["segundos"] for m in d["mediciones"]], color=OBSERVADO, alpha=0.35, s=22,
                label="cada configuración")
    izq.plot(ns, medias, "o", color=OBSERVADO, markersize=6, label="media")
    izq.plot(malla, [a + b * n for n in malla], "--", color=TEORICO, linewidth=2,
             label=f"T(n) = a + b·n  (a = {a:.1f} s, b = {b:.2f} s)".replace(".", ","))
    izq.set_xlabel("n (instancias por evaluación)", color=TEXTO)
    izq.set_ylabel("Segundos por evaluación", color=TEXTO)
    izq.set_xlim(0, max(ns) * 1.05)
    izq.set_ylim(0, max(m["segundos"] for m in d["mediciones"]) * 1.1)
    der.plot(ns, [s / n for s, n in zip(medias, ns)], "o", color=OBSERVADO, markersize=6, label="media medida")
    der.plot(malla[4:], [a / n + b for n in malla[4:]], "--", color=TEORICO, linewidth=2, label="a/n + b")
    der.axhline(b, color=TEXTO2, linewidth=1, linestyle=":", label="b (costo marginal)")
    der.set_xlabel("n (instancias por evaluación)", color=TEXTO)
    der.set_ylabel("Segundos por consulta", color=TEXTO)
    der.set_xlim(0, max(ns) * 1.05)
    der.set_ylim(0, max(s / n for s, n in zip(medias, ns)) * 1.25)
    for ax in (izq, der):
        ax.legend(frameon=False, fontsize=8, labelcolor=TEXTO2)
    fig.suptitle(f"Tiempo real en la {r['metadatos']['hardware']['gpu']} frente a n "
                 f"({len(d['mediciones'])} mediciones sin caché)", color=TEXTO)
    fig.tight_layout()
    SALIDA.parent.mkdir(exist_ok=True)
    fig.savefig(SALIDA, dpi=160, facecolor=SUPERFICIE)
    print("figura:", SALIDA)


if __name__ == "__main__":
    main()
