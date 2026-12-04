# 6. Pruebas

Las pruebas corren con pytest desde la raíz del repositorio (`python -m pytest`, con `PYTHONUTF8=1`) y ninguna necesita GPU ni el modelo: usan el oráculo sintético, el oráculo de tabla, un oráculo falso que imita la interfaz del curso o los archivos de `resultados/`. `pyproject.toml` declara las carpetas de pruebas y activa además las pruebas de la documentación de los módulos (`--doctest-modules`). La Tabla {{tabla:pruebas}} describe cada archivo.

**Tabla {{tabla:pruebas}}**
*Archivos de Prueba y Qué Verifican*

| Archivo (en `pruebas/`) | Qué verifica |
|---|---|
{{tabla.man_pruebas}}

*Nota.* La descripción es la primera línea de la documentación de cada archivo. `prueba_sintetica.py` y `verificar_entrega.py` también se pueden ejecutar solos, con `python`.

Entre ellas, cuatro grupos respaldan afirmaciones del informe:

- **Correctitud de los algoritmos exactos.** `test_backtracking.py` comprueba que el backtracking devuelve el mismo óptimo que la fuerza bruta en todos los casos pequeños probados, de los dos modelos sintéticos, y que sin poda su conteo coincide con el del peor caso.
- **Fórmulas de costo.** `test_successive_halving.py` compara el conteo de consultas del código con la fórmula exacta con tope, y `test_derivaciones.py` comprueba las afirmaciones de las derivaciones del Algoritmo 3, del recocido y de UCB1.
- **Presupuesto B.** `test_presupuesto.py` cubre todos los algoritmos (Sección 4.2).
- **Reproducción de la primera entrega.** `test_algoritmos.py` comprueba que `ascenso_coordenadas` toma, desde el caché, las mismas decisiones que el registro del notebook de búsqueda.

Las pruebas que necesitan archivos locales que no están en el repositorio, como el caché de la T4 o el clon de open-instruct, se omiten si esos archivos no están, y pytest lo indica.
