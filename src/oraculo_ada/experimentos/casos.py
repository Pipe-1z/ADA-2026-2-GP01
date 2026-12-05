"""Casos sintéticos comunes a las comparaciones de estrategias (Fases 2b, 4 y 5).

Las cuatro variantes son las de la Fase 2b (``resultados/fase2b_plan.json``):

- ``calibrado_24``: los primeros 30 candidatos válidos de ``resultados/calibracion_sintetico.json``.
- ``calibrado_28``: los 25 candidatos válidos de ``resultados/calibracion_sintetico_28.json``.
- ``disyuntivo``: ``generar_disyuntivo(5, 8, 100, s, interacciones=10)``, s = 1..30.
- ``sin_limpias``: ``generar_conjuntivo(5, 8, 100, s, familias=14, limpias_por_ranura=0, interacciones=10)``, s = 1..30.
"""

from ..oraculos import generar_calibrado, generar_conjuntivo, generar_disyuntivo
from ..registro import cargar_resultado

RANURAS = ["rol", "estrategia", "formato", "estilo", "cierre"]

VARIANTES = {
    "calibrado_24": {"generador": "generar_calibrado", "techo": 24, "num_casos": 30,
                     "casos": "los primeros 30 candidatos válidos de resultados/calibracion_sintetico.json"},
    "calibrado_28": {"generador": "generar_calibrado", "techo": 28, "num_casos": 25,
                     "casos": "los 25 candidatos válidos de resultados/calibracion_sintetico_28.json"},
    "disyuntivo": {"generador": "generar_disyuntivo", "m": 5, "k": 8, "n": 100, "interacciones": 10,
                   "num_casos": 30, "casos": "semillas 1 a 30"},
    "sin_limpias": {"generador": "generar_conjuntivo", "m": 5, "k": 8, "n": 100, "familias": 14,
                    "limpias_por_ranura": 0, "interacciones": 10, "num_casos": 30, "casos": "semillas 1 a 30"},
}


# Nombres para mostrar en figuras y tablas. La clave interna "sin_limpias" (fijada en los planes y resultados ya
# guardados) se muestra como "Conjuntivo exigente": toda opción de cada ranura rompe al menos una familia.
ROTULOS = {"calibrado_24": "Calibrado (techo 24 %)", "calibrado_28": "Calibrado (techo 28 %)",
           "disyuntivo": "Disyuntivo (3-SAT generalizado)", "sin_limpias": "Conjuntivo exigente"}

# Nombres de las estrategias de la Fase 5, los mismos en la tabla del informe y en la leyenda de su figura.
ESTRATEGIAS_FASE5 = [("original", "Algoritmo 3 original"),
                     ("dos_ranuras", "Movimientos de dos ranuras (muestra)"), ("reinicios", "Hasta 20 inicios"),
                     ("dos_ranuras_sh_n2_r1", "Dos ranuras con filtro SH, n₀ = 2, 1 ronda"),
                     ("dos_ranuras_sh_n4_r1", "Dos ranuras con filtro SH, n₀ = 4, 1 ronda"),
                     ("dos_ranuras_sh_n8_r1", "Dos ranuras con filtro SH, n₀ = 8, 1 ronda"),
                     ("dos_ranuras_sh_n2_r2", "Dos ranuras con filtro SH, n₀ = 2, 2 rondas"),
                     ("dos_ranuras_sh_n4_r2", "Dos ranuras con filtro SH, n₀ = 4, 2 rondas"),
                     ("dos_ranuras_sh_n8_r2", "Dos ranuras con filtro SH, n₀ = 8, 2 rondas")]


def casos_de(var):
    """Lista de (número de caso, función que genera el oráculo, parámetros del caso)."""
    if var["generador"] == "generar_calibrado":
        archivo = "calibracion_sintetico" if var["techo"] == 24 else f"calibracion_sintetico_{var['techo']}"
        validos = cargar_resultado(archivo)["datos"]["lista_validos"][:var["num_casos"]]
        return [(i, (lambda c=c: generar_calibrado(var["techo"], candidato=c)), c) for i, c in enumerate(validos, 1)]
    if var["generador"] == "generar_disyuntivo":
        return [(s, (lambda s=s: generar_disyuntivo(var["m"], var["k"], var["n"], s,
                                                    interacciones=var["interacciones"], ranuras=RANURAS)),
                 {"semilla": s}) for s in range(1, var["num_casos"] + 1)]
    return [(s, (lambda s=s: generar_conjuntivo(var["m"], var["k"], var["n"], s, familias=var["familias"],
                                                limpias_por_ranura=var["limpias_por_ranura"],
                                                interacciones=var["interacciones"], ranuras=RANURAS)),
             {"semilla": s}) for s in range(1, var["num_casos"] + 1)]
