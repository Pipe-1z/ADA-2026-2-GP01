# Archivos de ejemplo para `scripts/correr_con_datos.py`

Generado por `python scripts/verificar_modo_instancias.py`; no se edita a mano. Fuente: `resultados/verificacion_modo_instancias.json`.

Los dos archivos tienen el formato de `datos_visibles.json` (copia literal de instancias de validación).

## `instancias_ejemplo.json` (ids 327, 328, 329, 340)

Regla de elección: en orden de id, las dos primeras instancias de validación en que entrega.json acierta según el caché y las dos primeras en que falla, sin las de la prueba del 7-dic. Precisión esperada según las respuestas de la T4 guardadas en el caché de la Fase 7 (no se ha corrido con la GPU):

| Entrega | Precisión esperada |
|---|---|
| `entrega.json` | 50 % |
| `entregas/entrega_coordenadas_recocido.json` | sin dato en el caché |
| `entregas/entrega_sh_temperatura.json` | 50 % |
| `entregas/entrega_uniforme_ucb1.json` | sin dato en el caché |

Las respuestas del caché se generaron en lotes con las 87 instancias de validación; con cuatro instancias los lotes cambian y en fp16 alguna respuesta podría cambiar, así que es lo esperado, no una garantía.

## `instancias_prueba_t4_2026-12-07.json` (ids 315, 321, 324, 325)

Es el archivo con que se hizo la prueba del modo `instancias` en la T4 el 7-dic (entonces se llamaba `instancias_ejemplo.json`; logs en `logs/prueba_t4_instancias_2026-12-07/`). Las cuatro entregas acertaron 0 de 4. En el caché, `entrega.json` también acierta 0 de 4, y la restricción violada coincide en 4 de las 4 instancias:

| Id | Restricción violada en la T4 (7-dic) | En el caché de la Fase 7 |
|---|---|---|
| 315 | `copy:copying_multiple` | `copy:copying_multiple` |
| 321 | `punctuation:no_comma` | `punctuation:no_comma` |
| 324 | `last_word:last_word_sent` | `last_word:last_word_sent` |
| 325 | `detectable_format:multiple_sections` | `detectable_format:multiple_sections` |
