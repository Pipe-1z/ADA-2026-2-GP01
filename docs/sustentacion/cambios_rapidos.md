# Cambios rápidos durante la sustentación

Dónde se cambia cada parámetro, cómo volver a correr los controles y las pruebas, y qué cuidar. Las líneas son las del commit en que se escribió este archivo. Si alguien edita los archivos, se pueden desplazar: búsquelas por el nombre del parámetro.

## Regla de oro

- **Para probar en vivo**, use opciones de línea de comandos. No edite el código:
  - `scripts/correr_con_datos.py` (`--B`, `--semilla`, `--n0`, `--regla`, `--c-ucb1`, `--modelo`, `--m`, `--k`, `--n`);
  - `scripts/demo.py` (`--m`, `--k`, `--n`, `--B`, `--semilla`).
  - Estas corridas escriben en `logs/datos_<fecha>/` y no tocan `resultados/`.
- **Los controles a–e y las entregas por pieza** reproducen cifras fijadas en un plan (`resultados/controles_g1_plan.json`, regla 16 del proyecto). Si se cambian sus parámetros, ya no son el control de la guía, sino un experimento nuevo.
- `scripts/controles_g1.py` se niega a correr si el plan no está en un commit o tiene cambios. Para cambiarlo:
  1. edite `PLAN`;
  2. corra `python scripts/controles_g1.py --plan`;
  3. haga el commit;
  4. corra el control.

  Dígalo así en la sustentación: es un plan nuevo y se reportan los dos.

## Dónde está cada parámetro

| Parámetro | Dónde se usa | Archivo y línea | Cambio en vivo sin editar |
|---|---|---|---|
| n₀ (muestra inicial de SH) | Argumento de `successive_halving` | [successive_halving.py:152](../../src/oraculo_ada/algoritmos/successive_halving.py#L152) | `correr_con_datos.py … --n0 2` |
| n₀ en los controles a y b | Fijo en el plan y en la llamada | [controles_g1.py:62](../../scripts/controles_g1.py#L62), [:66](../../scripts/controles_g1.py#L66), [:126](../../scripts/controles_g1.py#L126) | Costo con otro n₀: `python -c "from oraculo_ada.algoritmos.successive_halving import costo_sh; print(costo_sh(98304, 2, 100, 'piso'))"` |
| Regla de sobrevivientes (techo ⌈s/2⌉ o piso max(1, ⌊s/2⌋)) | Función `sobrevivientes`. Por defecto `techo`, la de la Fase 7 | [successive_halving.py:52](../../src/oraculo_ada/algoritmos/successive_halving.py#L52); valor por defecto en [:153](../../src/oraculo_ada/algoritmos/successive_halving.py#L153) | `correr_con_datos.py … --regla techo` (allí el valor por defecto es `piso`, el de la guía) |
| Tope de instancias n | n_r = min(n₀·2^r, n); `n=None` usa todas las instancias del oráculo | [successive_halving.py:177](../../src/oraculo_ada/algoritmos/successive_halving.py#L177) | `correr_con_datos.py sintetico --n 200` |
| Presupuesto B | Todos los algoritmos (`presupuesto=` o `B`) | Datos nuevos: [correr_con_datos.py:228](../../scripts/correr_con_datos.py#L228). Control d: [controles_g1.py:78](../../scripts/controles_g1.py#L78). Entregas: [controles_g1.py:96](../../scripts/controles_g1.py#L96) y [:98](../../scripts/controles_g1.py#L98). Logs: [logs_ejecucion.py:80](../../scripts/logs_ejecucion.py#L80) y [:89](../../scripts/logs_ejecucion.py#L89) | `--B 800` |
| Temperaturas | Espacio C′ = C × T | [controles_g1.py:40](../../scripts/controles_g1.py#L40), [correr_con_datos.py:44](../../scripts/correr_con_datos.py#L44). Con el modelo real salen de `TEMPERATURAS` de `oraculo.py`, que no se modifica | En el modo `tabla` salen del archivo (`"temperaturas"`) |
| τ₀, α y P del recocido | Diccionario `RECOCIDO` | [controles_g1.py:42](../../scripts/controles_g1.py#L42), [correr_con_datos.py:45](../../scripts/correr_con_datos.py#L45), [logs_ejecucion.py:79](../../scripts/logs_ejecucion.py#L79). Criterio de Metropolis en [recocido.py:73](../../src/oraculo_ada/algoritmos/recocido.py#L73); enfriamiento τ ← α·τ en [:82](../../src/oraculo_ada/algoritmos/recocido.py#L82) | Edite `RECOCIDO` en `correr_con_datos.py` (no afecta `resultados/`) |
| Constante de exploración de UCB1 (c) | Índice x̄_j + √(c·ln t / n_j). Por defecto c = 2, la de Auer et al. (2002) y la de todos los resultados guardados | Parámetro `c` de `reparto_ucb1` en [reparto.py:94](../../src/oraculo_ada/algoritmos/reparto.py#L94); se usa en [:122](../../src/oraculo_ada/algoritmos/reparto.py#L122). Plan de los controles: `C_UCB1_PLAN` en [controles_g1.py:45](../../scripts/controles_g1.py#L45) | `correr_con_datos.py … --c-ucb1 1` ([:230](../../scripts/correr_con_datos.py#L230)); `controles_g1.py d e --c-ucb1 1` ([:415](../../scripts/controles_g1.py#L415)): con c ≠ 2, d y e se guardan con sufijo (`resultados/control_d_c1.json`, `logs/control_d_*_c1.log`) y no reemplazan los del plan; `entregas` se niega a correr con otra c |
| Repeticiones | Control c: semillas 1 a 100. Control d: 1 a 200. Control e: 3 repeticiones de tiempo | [controles_g1.py:176](../../scripts/controles_g1.py#L176), [:212](../../scripts/controles_g1.py#L212) (y el 200 de [:224](../../scripts/controles_g1.py#L224)), [:81](../../scripts/controles_g1.py#L81) | No: es parte del plan |
| Semillas | Orden de las instancias (`semilla_instancias`), búsqueda del recocido (`semilla_busqueda`) y caso sintético | [correr_con_datos.py:227](../../scripts/correr_con_datos.py#L227); en los controles, dentro de `PLAN` | `--semilla 7` |
| Orden de ranuras del Algoritmo 3 | `orden=None`: por fallos en las trazas, como en la primera entrega | Parámetro en [coordenadas.py:122](../../src/oraculo_ada/algoritmos/coordenadas.py#L122); se calcula en [:271](../../src/oraculo_ada/algoritmos/coordenadas.py#L271); hipótesis ranura → familias en [:68](../../src/oraculo_ada/algoritmos/coordenadas.py#L68) | `ascenso_coordenadas(o, orden=["cierre", "estilo", …])` |
| Poda del Algoritmo 3 | `poda="permanente"`, `umbral_traza=3`, `criterio_poda="familias"` | Parámetros en [coordenadas.py:123-124](../../src/oraculo_ada/algoritmos/coordenadas.py#L123-L124); se aplica en [:203-204](../../src/oraculo_ada/algoritmos/coordenadas.py#L203-L204) | `ascenso_coordenadas(o, poda="ninguna")` (valores: `permanente`, `por_pasada`, `ninguna`) |

## Volver a correr después de un cambio

```bash
export PYTHONUTF8=1                         # PowerShell: $env:PYTHONUTF8 = "1"
python -m pytest -q                         # todas las pruebas, sin GPU (menos de 1 minuto)
python -m pytest pruebas/test_successive_halving.py pruebas/test_entregas_piezas.py -q   # solo SH y entregas
python scripts/controles_g1.py a b c d e    # los cinco controles (escriben resultados/ y logs/)
python scripts/controles_g1.py entregas     # entregas por pieza y entregas/README.md
python scripts/logs_ejecucion.py            # logs de los algoritmos y de la Fase 7
python scripts/correr_con_datos.py tabla resultados/fase7_tabla_subespacio.json --B 1600
```

Qué debe salir sin cambios:

| Control | Resultado esperado |
|---|---|
| a | 280.376 consultas con las dos reglas |
| b | piso 841.428 y techo 841.628 |
| c | coordenadas, 1 acierto; recocido, óptimo en 100 de 100 semillas |
| d | UCB1 con regret menor o igual que el uniforme en todos los B |
| e | consultas iguales a T, o bajo la cota en el Algoritmo 3 |

Los controles reescriben `resultados/control_*.json` y `logs/control_*.log` con la fecha y el hash nuevos. Si los números no cambiaron y no quiere perder el vínculo con el commit original, restaure los archivos con `git checkout -- resultados/ logs/`.

## Qué no se toca

- `oraculo.py`, `ayudas.py`, `datos_visibles.json`, `proyecto_oraculo.ipynb`: archivos del curso.
- `entrega.json`: solo cambia con la regla de entrega, +3 puntos en búsqueda.
- `notebooks/notebook_evaluacion.ipynb`: es la copia exacta de la corrida del 5 de diciembre, y una prueba lo comprueba.
