"""Registra las sesiones 1 y 2 de la Fase 7, anteriores a la bitácora automática (CLAUDE.md, regla 4).

Los números de las salidas se extraen de las copias de los notebooks; lo que no está en ellas se
marca como reportado por el autor. Desde la sesión 3 la bitácora la escribe scripts/fase7.py.

Uso: python scripts/registrar_sesiones_fase7.py
"""

import json
import re

from oraculo_ada import rutas
from oraculo_ada.registro import guardar_resultado

EJECUCIONES = rutas.RAIZ / "notebooks" / "ejecuciones"

REPORTADO_POR_EL_AUTOR = {
    "fecha_del_reporte": "2026-11-28",
    "fin_de_cada_sesion": {
        "sesion_1": "detenida manualmente por el autor con el botón de detener (25 de noviembre de 2026, cerca de las "
                    "00:25, hora de Colombia), para continuar otro día, después de confirmar que el caché se guardaba "
                    "en Drive; coincide con el KeyboardInterrupt de la copia guardada",
        "sesion_2": "cortada por Colab por límite de uso de GPU (28 de noviembre de 2026)",
    },
    "respuestas_en_cache_al_empezar_cada_sesion_y_al_final": [6411, 9767, 13415],
    "aviso_memoria": "a unos 30 minutos de empezar la sesión 2; la corrida siguió unas 2 horas más",
    "revision_del_cache": {"respuestas_vacias_o_menos_de_5_caracteres": 0, "respuestas_con_texto_de_error": 0},
    "importacion": "ModuleNotFoundError 'ayudas' en real.py; resuelto en la sesión con %env PYTHONPATH y corregido "
                   "después en el código",
}


def texto_de(celda):
    partes = []
    for salida in celda.get("outputs", []):
        partes += salida.get("text", []) if isinstance(salida.get("text", []), list) else [salida["text"]]
    return "".join(partes)


def extraer(archivo):
    nb = json.loads((EJECUCIONES / archivo).read_text(encoding="utf-8"))
    celdas = {"".join(c["source"]): texto_de(c) for c in nb["cells"] if c["cell_type"] == "code"}
    todo = "\n".join(celdas.values())
    c = next(t for f, t in celdas.items() if "estrategia --confirmar" in f)
    aviso = re.search(r"memory allocation failed with OOM.*?\(free: \d+, total: \d+\)", c)
    return {
        "notebook": f"notebooks/ejecuciones/{archivo}",
        "codigo": re.findall(r"código del proyecto: ([0-9a-f]{40})", todo),
        "consultas_en_libro_preparar": [int(x) for x in re.findall(r"(\d+) consultas en el libro", todo)],
        "precision_final_paso_pendiente": re.findall(r"^completo ([\d.]+)", todo, re.M),
        "estrategia": {
            "respuestas_en_cache_al_empezar": [int(x) for x in re.findall(r"caché: (\d+) respuestas", c)],
            "termina_en_interrupcion_de_teclado": "KeyboardInterrupt" in c,
            "aviso_memoria": aviso.group(0) if aviso else None,
            "mensaje_de_reintento_de_a_uno": "reintentando de a uno" in c,
            "salidas_despues_del_aviso": c[aviso.end():].strip(". \r\n") if aviso else None,
        },
    }


if __name__ == "__main__":
    sesiones = [extraer(f"lanzador_fase7_sesion{i}.ipynb") for i in (1, 2)]
    inicio = sesiones[0]["consultas_en_libro_preparar"][0] + 100        # preparar + paso (b): 1 evaluación de 100
    final = REPORTADO_POR_EL_AUTOR["respuestas_en_cache_al_empezar_cada_sesion_y_al_final"][-1]
    ruta = guardar_resultado(
        "fase7_sesiones_transcritas",
        descripcion="Fase 7 (c), sesiones 1 y 2: salidas guardadas de los notebooks y reporte del autor",
        parametros={}, semilla=None,
        datos={"extraido_de_los_notebooks": sesiones, "reportado_por_el_autor": REPORTADO_POR_EL_AUTOR,
               "inferido": {"consultas_antes_de_c": inicio, "consultas_de_c_segun_el_cache": final - inicio,
                            "quedan_del_tope": 15000 - (final - inicio),
                            "nota": "inferido del tamaño del caché (6.087 de preparar + 100 del paso b); el valor "
                                    "definitivo según el libro lo da 'fase7.py verificar' en Drive. Los 6.411 con que "
                                    "cargó la ejecución guardada de la sesión 1 ya incluían consultas de (c) de una "
                                    "ejecución anterior interrumpida"}})
    print("→", ruta)
