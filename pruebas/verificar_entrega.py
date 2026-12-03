"""Verifica que entrega.json sea válido y coherente con los resultados de la búsqueda (sin GPU).

Comprueba:
  1. entrega.json es JSON válido con las claves grupo, config y semana.
  2. Cada ranura tiene un índice entero entre 0 y 7, y la temperatura es 0.0, 0.3 o 0.7.
  3. La configuración entregada es la mejor encontrada por la estrategia de la Fase 7
     (resultados/fase7_estrategia.json) y la que propuso el paso de entrega
     (resultados/fase7_entrega.json), con el mismo grupo. La semana es la confirmada por el monitor
     (SEMANA_CONFIRMADA); la propuesta del paso de entrega llevaba la semana provisional 11, y ese
     resultado no se reescribe.
  4. Supera a la configuración de la primera entrega (la mejor de
     resultados/registro_busqueda_recalificado_a4cd966.csv, con los mismos verificadores y las
     mismas 100 instancias) por al menos 3 puntos en búsqueda (CLAUDE.md, regla 16).

Uso, desde la raíz del repositorio:  python pruebas/verificar_entrega.py
Requiere solo Python 3.9+.
"""

import csv
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "resultados"
RANURAS = ["rol", "estrategia", "formato", "estilo", "cierre"]
TEMPERATURAS = {0.0, 0.3, 0.7}
MARGEN = 0.03
# Semana confirmada por el monitor el 3-dic-2026 (docs/notas_informe_final.md, sección 15). La propuesta del
# paso de entrega de la Fase 7 (30-nov) usó 11, provisional; es el registro de ese paso y no se modifica.
SEMANA_CONFIRMADA = 16
SEMANA_PROVISIONAL_DE_LA_PROPUESTA = 11

errores = []


def normal(config):
    c = {r: config.get(r) for r in RANURAS}
    c["temperatura"] = float(config.get("temperatura", -1))
    return c


def datos(nombre):
    return json.loads((RESULTADOS / nombre).read_text(encoding="utf-8"))["datos"]


# 1. Estructura
entrega = json.loads((RAIZ / "entrega.json").read_text(encoding="utf-8"))
for clave in ("grupo", "config", "semana"):
    if clave not in entrega:
        errores.append(f"falta la clave '{clave}'")
config = entrega.get("config", {})

# 2. Valores permitidos
for r in RANURAS:
    v = config.get(r)
    if not isinstance(v, int) or not 0 <= v <= 7:
        errores.append(f"{r} = {v!r} no es un índice entero entre 0 y 7")
if float(config.get("temperatura", -1)) not in TEMPERATURAS:
    errores.append(f"temperatura = {config.get('temperatura')!r} no está en {sorted(TEMPERATURAS)}")
if entrega.get("semana") != SEMANA_CONFIRMADA:
    errores.append(f"semana = {entrega.get('semana')!r}; la confirmada por el monitor es {SEMANA_CONFIRMADA}")

# 3. Coherencia con la búsqueda de la Fase 7
estrategia, paso_entrega = datos("fase7_estrategia.json"), datos("fase7_entrega.json")
if not estrategia["completo"]:
    errores.append("la estrategia de la Fase 7 no terminó")
if normal(config) != normal(estrategia["mejor_config"]):
    errores.append(f"entrega.json {normal(config)} no es la mejor de la Fase 7 {normal(estrategia['mejor_config'])}")
propuesta = paso_entrega.get("propuesta", {})
if not paso_entrega["cambia"] or normal(propuesta.get("config", {})) != normal(config) \
        or propuesta.get("semana") not in (SEMANA_CONFIRMADA, SEMANA_PROVISIONAL_DE_LA_PROPUESTA)         or propuesta.get("grupo") != entrega.get("grupo"):
    errores.append(f"entrega.json no coincide con la propuesta del paso de entrega: {propuesta}")

# 4. Margen frente a la primera entrega
with open(RESULTADOS / "registro_busqueda_recalificado_a4cd966.csv", encoding="utf-8") as f:
    filas = list(csv.DictReader(f))
anterior = max(filas, key=lambda x: float(x["precision_a4cd966"]))
p_anterior, p_nueva = float(anterior["precision_a4cd966"]), estrategia["mejor_precision"]
if p_nueva < p_anterior + MARGEN - 1e-12:
    errores.append(f"la nueva ({p_nueva:.0%}) no supera a la anterior ({p_anterior:.0%}) por {MARGEN:.0%}")
val = paso_entrega.get("validacion", {})

print(f"Primera entrega (a4cd966): {normal({r: int(anterior[r]) for r in RANURAS} | {'temperatura': anterior['temperatura']})}"
      f"  búsqueda {p_anterior:.0%}")
print(f"Configuración entregada:   {normal(config)}  búsqueda {p_nueva:.0%}"
      f"  validación {val.get('aciertos')}/{val.get('instancias')} ({val.get('precision', 0):.1%}, no decide)")
print(f"Semana: {entrega.get('semana')} (confirmada por el monitor; la propuesta de la Fase 7 decía "
      f"{propuesta.get('semana')}, provisional)")
if errores:
    print("\nERRORES:")
    for e in errores:
        print("  -", e)
    sys.exit(1)
print("OK: entrega.json es válido, es la mejor configuración de la Fase 7 y supera a la anterior por el margen.")
