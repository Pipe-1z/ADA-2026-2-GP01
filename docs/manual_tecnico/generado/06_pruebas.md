# 6. Pruebas

Las pruebas corren con pytest desde la raíz del repositorio (`python -m pytest`, con `PYTHONUTF8=1`) y ninguna necesita GPU ni el modelo: usan el oráculo sintético, el oráculo de tabla, un oráculo falso que imita la interfaz del curso o los archivos de `resultados/`. `pyproject.toml` declara las carpetas de pruebas y activa además las pruebas de la documentación de los módulos (`--doctest-modules`). La Tabla 6 describe cada archivo.

**Tabla 6**
*Archivos de Prueba y Qué Verifican*

| Archivo (en `pruebas/`) | Qué verifica |
|---|---|
| `prueba_sintetica.py` | Prueba sintética del ascenso por coordenadas guiado por trazas (sin GPU). |
| `test_ajuste.py` | Pruebas de las utilidades de ajuste de la Fase 6. |
| `test_algoritmos.py` | Pruebas de la fuerza bruta y del Algoritmo 3 (Fase 2). |
| `test_backtracking.py` | Pruebas del Algoritmo 1: backtracking con poda por cota superior (Fase 3). |
| `test_coordenadas.py` | Regla 1 de la búsqueda local por coordenadas (rama sustentacion-regla1). |
| `test_correr_con_datos.py` | Pruebas de `scripts/correr_con_datos.py` con los archivos de ejemplo (sin GPU). |
| `test_costo_fijo.py` | Pruebas de `scripts/fase8_costo_fijo.py` (informe §6.4). |
| `test_demo.py` | La demostración de la sustentación (`scripts/demo.py`) corre completa y sus comprobaciones pasan, sin GPU. |
| `test_derivaciones.py` | Pruebas de las afirmaciones de `docs/derivaciones/algoritmo3_coordenadas.md`, `recocido_simulado.md` y la sección de UCB1 de `algoritmo4_reparto.md`. Cada prueba cita el resultado que comprueba. |
| `test_diagnostico_validacion.py` | Diagnóstico de la validación (`scripts/diagnostico_validacion.py`) y versiones fijadas en los notebooks. |
| `test_entrega.py` | `entrega.json` coherente con `resultados/` (ejecuta `pruebas/verificar_entrega.py`). |
| `test_entregas_piezas.py` | Cada entrega por pieza (`entregas/`*`.json`) tiene el formato de `entrega.json` y coincide con su resultado. |
| `test_informe.py` | El informe se arma desde `resultados/` sin claves desconocidas ni cifras escritas a mano (`CLAUDE.md`, regla 4). |
| `test_integridad.py` | Integridad de la Fase 7: OOM, caché dañado, libro y presupuesto entre sesiones (sin GPU ni modelo real). |
| `test_lanzador.py` | El lanzador de la Fase 7 en un entorno de CPU, sin nvidia-smi: ejecuta de verdad la celda 2 y los comandos sin GPU del notebook, con las rutas de Colab cambiadas por carpetas temporales. |
| `test_mcnemar.py` | Pruebas de `scripts/fase8_mcnemar.py` (sin caché real ni GPU). |
| `test_notebook_evaluacion_codigo.py` | El código de `notebook_evaluacion.ipynb` es exactamente el que produjo sus salidas guardadas (regla 18). |
| `test_notebook_evaluacion_familias.py` | El código del notebook de evaluación funciona con familias de restricciones que no están en `datos_visibles.json` (test privado), sin GPU. |
| `test_presupuesto.py` | Pruebas del control del presupuesto B (retroalimentación de la primera entrega, ítem 7). |
| `test_real.py` | Pruebas de la envoltura del oráculo real, con un oráculo falso (sin GPU ni modelo). |
| `test_reduccion_cobertura.py` | Pruebas de `docs/derivaciones/reduccion_cobertura_maxima.md` (reducción reparada desde Cobertura Máxima). Cada prueba cita el resultado que comprueba. |
| `test_registro.py` | Pruebas del registro de experimentos y del cronómetro. |
| `test_reparto.py` | Pruebas del Algoritmo 4: reparto uniforme, Successive Halving con presupuesto y UCB1. |
| `test_sintetico.py` | Pruebas del oráculo sintético (Fase 1). |
| `test_subespacio.py` | Subespacio de la Fase 7 (d): temperatura fija, rechazo explícito y análisis solo desde el caché. |
| `test_successive_halving.py` | Pruebas del Algoritmo 2 (Successive Halving) y de las estrategias de la Fase 4. |
| `test_tabla.py` | Oráculo de tabla, recocido simulado, backtracking con temperatura como ranura y análisis de (d). |
| `test_terminologia.py` | Los documentos, el README y las figuras rotulan la variante exigente del sintético como «Conjuntivo exigente». |
| `test_variantes.py` | Pruebas de las variantes del Algoritmo 3 (Fase 2b). |
| `verificar_entrega.py` | Verifica que `entrega.json` sea válido y coherente con los resultados de la búsqueda (sin GPU). |

*Nota.* La descripción es la primera línea de la documentación de cada archivo. `prueba_sintetica.py` y `verificar_entrega.py` también se pueden ejecutar solos, con `python`.

Entre ellas, cuatro grupos respaldan afirmaciones del informe:

- **Correctitud de los algoritmos exactos.** `test_backtracking.py` comprueba que el backtracking devuelve el mismo óptimo que la fuerza bruta en todos los casos pequeños probados, de los dos modelos sintéticos, y que sin poda su conteo coincide con el del peor caso.
- **Fórmulas de costo.** `test_successive_halving.py` compara el conteo de consultas del código con la fórmula exacta con tope, y `test_derivaciones.py` comprueba las afirmaciones de las derivaciones del Algoritmo 3, del recocido y de UCB1.
- **Presupuesto B.** `test_presupuesto.py` cubre todos los algoritmos (Sección 4.2).
- **Reproducción de la primera entrega.** `test_algoritmos.py` comprueba que `ascenso_coordenadas` toma, desde el caché, las mismas decisiones que el registro del notebook de búsqueda.

Las pruebas que necesitan archivos locales que no están en el repositorio, como el caché de la T4 o el clon de open-instruct, se omiten si esos archivos no están, y pytest lo indica.
