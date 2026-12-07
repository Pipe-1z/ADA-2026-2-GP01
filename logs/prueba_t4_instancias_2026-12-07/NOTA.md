# Prueba del modo `instancias` con el modelo real (Colab T4, 7-dic-2026)

Logs y `resumen.json` tal como los generó `python scripts/correr_con_datos.py instancias datos_ejemplo/instancias_ejemplo.json`
en Colab con GPU T4 (commit `f4304a9`, transformers 5.24.1). Se copian sin cambios desde la carpeta
`logs/datos_20261207-041947` de esa sesión; el notebook con sus salidas está en
`notebooks/ejecuciones/lanzador_prueba_instancias_2026-12-07.ipynb` (secciones 1 y 2 del lanzador más dos celdas nuevas).

El archivo de instancias que usó esta corrida (ids 315, 321, 324 y 325 de validación) se conserva como
`datos_ejemplo/instancias_prueba_t4_2026-12-07.json`; `datos_ejemplo/instancias_ejemplo.json` se cambió después.

Resultado: las cuatro configuraciones (`entrega.json` y las tres entregas por pieza) acertaron 0 de 4. La
comprobación contra el caché de la Fase 7 está en `resultados/verificacion_modo_instancias.json`.
