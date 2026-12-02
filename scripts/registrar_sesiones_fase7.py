"""Registra las sesiones de la Fase 7 y su numeración (CLAUDE.md, regla 4).

- Sesiones 1 y 2 (anteriores a la bitácora automática): lo que muestran las copias de los notebooks,
  separado de lo que reportó el autor.
- Desde la sesión 3: la bitácora que escribe scripts/fase7.py (resultados/fase7_sesiones.json, en hora
  UTC de Colab), con la hora de Colombia (UTC − 5), las consultas según el libro y la evidencia disponible.
- Ejecuciones sin GPU (CPU) con copia del notebook.

Uso: python scripts/registrar_sesiones_fase7.py
"""

import datetime as dt
import json
import re

from oraculo_ada import rutas
from oraculo_ada.registro import cargar_resultado, guardar_resultado

EJECUCIONES = rutas.RAIZ / "notebooks" / "ejecuciones"
COLOMBIA = dt.timedelta(hours=-5)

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
    "copias_faltantes": "el autor no tiene copias de los notebooks de las ejecuciones del 29 y del 30 de noviembre "
                        "(reporte del 1 de diciembre de 2026); quedan respaldadas por la bitácora de Drive y por "
                        "Verificar",
}

# Copias de notebooks por sesión con GPU (las de la bitácora) y ejecuciones sin GPU.
COPIAS = {3: "lanzador_fase7_sesion3.ipynb", 7: "lanzador_fase7_2026-12-01_subespacio.ipynb"}
SIN_GPU = [
    {"fecha_colombia": "2026-12-01", "que": "(d) solo desde el caché (subespacio --solo-cache)",
     "notebook": "lanzador_fase7_2026-12-01_subespacio_cpu.ipynb", "resultado": "resultados/fase7_subespacio.json"},
    {"fecha_colombia": "2026-12-01", "que": "Verificar y exportar la tabla del subespacio",
     "notebook": "lanzador_fase7_2026-12-01_exportar_cpu.ipynb",
     "resultado": "resultados/fase7_verificacion.json, resultados/fase7_tabla_subespacio.json"},
]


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


def colombia(texto):
    return None if texto is None else (dt.datetime.fromisoformat(texto) + COLOMBIA).strftime("%Y-%m-%d %H:%M")


def numeracion(bitacora, final_libro):
    filas = []
    for j, s in enumerate(bitacora):
        siguiente = bitacora[j + 1]["libro_al_empezar"] if j + 1 < len(bitacora) else final_libro
        numero = j + 3
        filas.append({"sesion": numero, "paso": s["paso"], "inicio_colombia": colombia(s["inicio"]),
                      "ultimo_avance_colombia": colombia(s["ultimo_avance"]), "fin_registrado": s["fin"],
                      "libro_al_empezar": s["libro_al_empezar"], "libro_al_empezar_la_siguiente": siguiente,
                      "consultas_nuevas_segun_libro": siguiente - s["libro_al_empezar"],
                      "evidencia": f"notebooks/ejecuciones/{COPIAS[numero]}" if numero in COPIAS
                      else "bitácora de Drive (resultados/fase7_sesiones.json) y Verificar; sin copia del notebook"})
    return filas


if __name__ == "__main__":
    sesiones = [extraer(f"lanzador_fase7_sesion{i}.ipynb") for i in (1, 2)]
    inicio = sesiones[0]["consultas_en_libro_preparar"][0] + 100        # preparar + paso (b): 1 evaluación de 100
    final = REPORTADO_POR_EL_AUTOR["respuestas_en_cache_al_empezar_cada_sesion_y_al_final"][-1]
    bitacora = json.loads((rutas.RAIZ / "resultados" / "fase7_sesiones.json").read_text(encoding="utf-8"))
    libro_final = cargar_resultado("fase7_verificacion")["datos"]["consultas_en_libro"]
    ruta = guardar_resultado(
        "fase7_sesiones_transcritas",
        descripcion="Fase 7: sesiones con GPU (numeración de la bitácora), ejecuciones sin GPU y reporte del autor",
        parametros={}, semilla=None,
        datos={"extraido_de_los_notebooks": sesiones, "reportado_por_el_autor": REPORTADO_POR_EL_AUTOR,
               "inferido": {"consultas_antes_de_c": inicio, "consultas_de_c_segun_el_cache": final - inicio,
                            "quedan_del_tope": 15000 - (final - inicio),
                            "nota": "inferido del tamaño del caché al final de la sesión 2 (6.087 de preparar + 100 del "
                                    "paso b). Los 6.411 con que cargó la ejecución guardada de la sesión 1 ya incluían "
                                    "consultas de (c) de una ejecución anterior interrumpida"},
               "numeracion": {
                   "criterio": "una sesión = una ejecución con GPU; 1 y 2 por las copias de los notebooks, desde la 3 "
                               "por la bitácora de Drive (una entrada por ejecución de un paso con GPU)",
                   "sesiones_con_bitacora": numeracion(bitacora, libro_final),
                   "nota_sesion_6": "el paso de entrega (validación, 87 consultas) corrió en la sesión 6 sin entrada "
                                    "propia en la bitácora (ese paso no la escribe); lo respaldan "
                                    "resultados/fase7_entrega.json y el libro",
                   "ejecuciones_sin_gpu": SIN_GPU}})
    print("→", ruta)
