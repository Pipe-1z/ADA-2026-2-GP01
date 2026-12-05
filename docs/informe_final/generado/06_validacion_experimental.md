# 6. Validación Experimental

Este capítulo comprueba con mediciones las funciones de eficiencia deducidas en los Capítulos 4 y 5, como pide el enunciado: tiempo y número de consultas para valores crecientes de n y del tamaño del espacio, con al menos cinco tamaños y repeticiones, graficados contra la función teórica. Separa tres recursos que no se pueden sumar: las consultas al oráculo, el cómputo en CPU y el tiempo real de GPU en la T4. Al final muestra una consecuencia práctica del costo fijo de cada evaluación que la métrica de consultas no ve.

## 6.1 Metodología

**Qué se mide.**

- **Q, consultas al oráculo.** Es la métrica principal, porque con el modelo real cada consulta cuesta tiempo de GPU (Sección 2.3). Se cuenta exactamente con el contador del oráculo.
- **K, cotas calculadas** por el Algoritmo 1. Es cómputo en CPU sin consultas (Sección 4.2).
- **Tiempo de CPU.** Tiempo de pared de cada corrida con el oráculo sintético, medido con `time.perf_counter`. No es tiempo de GPU: el sintético responde en microsegundos, así que este tiempo mide el trabajo del algoritmo, no el del modelo.
- **Tiempo real en la T4.** Segundos de pared de evaluaciones con el modelo real, sin caché (Sección 6.3).

**Diseño.** Los experimentos sintéticos (`scripts/fase6_validacion.py`) variaron una dimensión a la vez, con las demás fijas: n, el tamaño del espacio |C| (a través de m), el tamaño de la lista |S|, el número de ranuras m, las instancias por configuración n_u del reparto uniforme o el presupuesto B, según el algoritmo. Fueron 13 experimentos, cada uno con entre 5 y 7 tamaños y 5 repeticiones con semillas fijas, más una corrida de calentamiento descartada: 385 corridas en total, en el computador local, con el código del commit `de82d33`. Los parámetros fijos de cada experimento están en `resultados/fase6_validacion.json`.

**Cómo se compara con la teoría.** Se sigue la forma de las diapositivas del curso: si T = Θ(g), el cociente T/g queda entre dos constantes c₁ y c₂.

1. **Consultas y cotas.** La función teórica se usa sin escalar, porque las fórmulas de los Capítulos 4 y 5 son exactas, salvo en el Algoritmo 3, cuya fórmula es una cota y se multiplica por una constante ajustada.
2. **Tiempo de CPU.** Se ajusta T ≈ a·(evaluaciones) + b·Q por mínimos cuadrados con coeficientes no negativos (`src/oraculo_ada/analisis/ajuste.py`): a es el costo fijo de cada evaluación y b el de cada consulta.
3. **Pendiente log-log.** La pendiente de la recta de mínimos cuadrados de log T contra log x se compara con la de la función teórica en los mismos puntos. Si g es un polinomio de grado d en x, las dos tienden a d.
4. **Cocientes.** Para cada tamaño se calcula observado/teórico, y se reportan el menor (c₁) y el mayor (c₂).

## 6.2 Resultados por Algoritmo

La Tabla 16 resume los 31 pares de experimento y medida. Las tablas completas de cocientes, tamaño por tamaño, están en `resultados/fase6_cocientes.md`.

**Tabla 16**
*Mediciones Frente a las Funciones de Eficiencia Teóricas*

| Algoritmo | Tamaño variado (cantidad de tamaños) | Medida | Función teórica | Pendiente log-log observada | Pendiente log-log teórica | Cociente observado/teórico, c₁ a c₂ |
|---|---|---|---|---|---|---|
| Fuerza bruta | n: 25 a 800 (6) | Q | \|C\|·n | 1,00 | 1,00 | 1 (exacto) |
| Fuerza bruta | n: 25 a 800 (6) | CPU (s) | a·\|C\| + b·\|C\|·n | 0,94 | 1,00 | 0,94 a 1,23 |
| Fuerza bruta | \|C\|: 16 a 4.096 (5) | Q | \|C\|·n | 1,00 | 1,00 | 1 (exacto) |
| Fuerza bruta | \|C\|: 16 a 4.096 (5) | CPU (s) | a·\|C\| + b·\|C\|·n | 1,05 | 1,00 | 0,78 a 1,02 |
| Algoritmo 1, peor caso construido | n: 25 a 800 (6) | Q | \|C\|·n | 1,00 | 1,00 | 1 (exacto) |
| Algoritmo 1, peor caso construido | n: 25 a 800 (6) | K | (\|C\| − 1)/(k − 1) | 0,00 | 0,00 | 1 (exacto) |
| Algoritmo 1, peor caso construido | n: 25 a 800 (6) | CPU (s) | a·N + b·N·n, N = hojas + cotas | 0,96 | 0,98 | 0,96 a 1,12 |
| Algoritmo 1, peor caso construido | \|C\|: 16 a 16.384 (6) | Q | \|C\|·n | 1,00 | 1,00 | 1 (exacto) |
| Algoritmo 1, peor caso construido | \|C\|: 16 a 16.384 (6) | K | (\|C\| − 1)/(k − 1) | 1,01 | 1,01 | 1 (exacto) |
| Algoritmo 1, peor caso construido | \|C\|: 16 a 16.384 (6) | CPU (s) | a·N + b·N·n, N = hojas + cotas | 1,06 | 1,00 | 0,65 a 1,01 |
| Algoritmo 1, 3-SAT aleatorio | \|C\|: 1.024 a 1.048.576 (6) | Q | peor caso \|C\|·n | 0,36 | 1,10 | frente al peor caso: 0,000079 a 0,017 |
| Algoritmo 1, 3-SAT aleatorio | \|C\|: 1.024 a 1.048.576 (6) | K | peor caso (\|C\| − 1)/(k − 1) | 0,48 | 1,00 | frente al peor caso: 0,0023 a 0,14 |
| Algoritmo 1, 3-SAT aleatorio | \|C\|: 1.024 a 1.048.576 (6) | CPU (s) | peor caso, ∝ \|C\|·n | 0,55 | 1,10 | frente al peor caso: 0,00090 a 0,065 |
| Algoritmo 2, Successive Halving | \|S\|: 64 a 4.096 (7) | Q sin reutilizar | exacta, Teorema 5.2 | 1,08 | 1,08 | 1 (exacto) |
| Algoritmo 2, Successive Halving | \|S\|: 64 a 4.096 (7) | Q con reutilización | exacta, Proposición 5.4 | 1,04 | 1,04 | 1 (exacto) |
| Algoritmo 2, Successive Halving | \|S\|: 64 a 4.096 (7) | CPU (s) | a·Σ\|S_r\| + b·Q_sin | 1,02 | 1,08 | 0,94 a 1,30 |
| Algoritmo 2, Successive Halving | n: 25 a 800 (6) | Q sin reutilizar | exacta, Teorema 5.2 | 0,13 | 0,13 | 1 (exacto) |
| Algoritmo 2, Successive Halving | n: 25 a 800 (6) | Q con reutilización | exacta, Proposición 5.4 | 0,15 | 0,15 | 1 (exacto) |
| Algoritmo 2, Successive Halving | n: 25 a 800 (6) | CPU (s) | a·Σ\|S_r\| + b·Q_sin | 0,05 | 0,05 | 0,98 a 1,02 |
| Algoritmo 3, coordenadas | n: 25 a 800 (6) | Q | c·n·[1 + I·m(k − 1)] | 0,99 | 1,00 | 0,99 a 1,04 |
| Algoritmo 3, coordenadas | n: 25 a 800 (6) | CPU (s) | a·E + b·Q | 0,84 | 0,83 | 0,94 a 1,07 |
| Algoritmo 3, coordenadas | m: 3 a 8 (6) | Q | c·n·[1 + I·m(k − 1)] | 1,18 | 0,99 | 0,87 a 1,14 |
| Algoritmo 3, coordenadas | m: 3 a 8 (6) | CPU (s) | a·E + b·Q | 1,21 | 0,99 | 0,82 a 1,17 |
| Algoritmo 4, uniforme | \|S\|: 32 a 1.024 (6) | Q | \|S\|·n_u | 1,00 | 1,00 | 1 (exacto) |
| Algoritmo 4, uniforme | \|S\|: 32 a 1.024 (6) | CPU (s) | a·\|S\| + b·\|S\|·n_u | 0,98 | 1,00 | 0,94 a 1,13 |
| Algoritmo 4, uniforme | n_u: 5 a 80 (5) | Q | \|S\|·n_u | 1,00 | 1,00 | 1 (exacto) |
| Algoritmo 4, uniforme | n_u: 5 a 80 (5) | CPU (s) | a·\|S\| + b·\|S\|·n_u | 0,70 | 0,75 | 0,94 a 1,13 |
| Algoritmo 4, UCB1 | B: 256 a 8.192 (6) | Q | B | 1,00 | 1,00 | 1 (exacto) |
| Algoritmo 4, UCB1 | B: 256 a 8.192 (6) | CPU (s) | a + b·B (y b·B·\|S\| con \|S\| variable) | 1,07 | 1,00 | 0,80 a 1,01 |
| Algoritmo 4, UCB1 | \|S\|: 32 a 1.024 (6) | Q | B | 1,00 | 1,00 | 1 (exacto) |
| Algoritmo 4, UCB1 | \|S\|: 32 a 1.024 (6) | CPU (s) | a + b·B (y b·B·\|S\| con \|S\| variable) | 1,08 | 1,06 | 0,94 a 1,01 |

*Nota.* En las filas de |C|, el tamaño es el número de configuraciones. En la función de CPU, a y b son coeficientes ajustados; en la del Algoritmo 3, c es una constante ajustada, porque la fórmula es una cota. «1 (exacto)»: el valor observado coincide con el teórico en todos los tamaños. En 3-SAT se compara con el peor caso sin escalar. Fuente: `resultados/fase6_validacion.json`.

**Consultas y cotas.** En 14 de las filas, el número observado coincide exactamente con la fórmula en todos los tamaños probados: la fuerza bruta y el peor caso construido del Algoritmo 1 (Q = |C|·n y K = (|C| − 1)/(k − 1)), Successive Halving sin y con reutilización (Teorema 5.2 y Proposición 5.4), el reparto uniforme y UCB1 (Proposición 5.13). Las pendientes también coinciden con las teóricas. Hay tres casos que merecen comentario:

- **Successive Halving frente a n.** La pendiente es 0,13, muy lejos de 1, y aun así coincide con la fórmula exacta: n solo cambia el costo de las rondas que tocan el tope, como predice el Teorema 5.2. Es la medición que refuta la afirmación del enunciado de que el costo no depende de n, y a la vez muestra que depende poco.
- **Algoritmo 3.** La fórmula es una cota superior, que supone las I pasadas completas. Con la constante ajustada (0,45 frente a n), los cocientes quedan cerca de 1: las consultas crecen en proporción a la cota, pero el algoritmo hace menos de I pasadas completas, porque converge antes o porque la poda quita evaluaciones.
- **Algoritmo 1 en 3-SAT.** Con fórmulas aleatorias de 10 a 20 variables y razón 4,26, las consultas crecen con pendiente 0,36, frente a 1,10 del peor caso, y el cociente frente al peor caso baja de 0,017 a 0,000079. La poda gana cada vez más con el tamaño en estos casos, pero el peor caso sigue siendo Θ(n·|C|) (Teorema 4.4), y ocurre en el caso construido.

**Tiempo de CPU.** En las filas ajustadas, los cocientes entre el tiempo observado y el modelo a·(evaluaciones) + b·Q quedan entre 0,65 y 1,30. En 9 de las 12 filas ajustadas, la desviación mayor está en el tamaño más pequeño, donde las corridas duran milisegundos y pesan las variaciones del sistema operativo. En las otras 3, Successive Halving frente a n y el Algoritmo 3 frente a n y frente a m, está en un tamaño intermedio; en el Algoritmo 3 las consultas también se apartan de la cota, porque el número de pasadas cambia de un tamaño a otro. Cuando la dimensión variada solo cambia el número de consultas por evaluación, como n en el reparto uniforme, la pendiente queda por debajo de 1: el costo fijo de cada evaluación no crece con n. Es el mismo fenómeno que se mide con el modelo real en la Sección 6.3.

La Figura 4 muestra un caso típico: el peor caso construido del Algoritmo 1, frente a n y frente a |C|, con las tres medidas.

**Figura 4**
*Algoritmo 1 en el Peor Caso Construido: Consultas, Cotas y Tiempo de CPU Frente a la Teoría*

![Backtracking en el peor caso construido frente a la teoría](../../../figuras/fase6_backtracking_peor_caso.png)

*Nota.* Escala log-log. Puntos: media de las repeticiones, con barras del mínimo al máximo. Línea discontinua: función teórica (ajustada en el tiempo de CPU). Las figuras de los demás algoritmos tienen la misma forma y están en `figuras/` (`fase6_fuerza_bruta.png`, `fase6_backtracking_3sat.png`, `fase6_successive_halving.png`, `fase6_coordenadas.png`, `fase6_uniforme.png` y `fase6_ucb1.png`). Fuente: `resultados/fase6_validacion.json`.

## 6.3 Tiempo Real en la T4 Frente a n

El tiempo real de GPU se midió una sola vez, porque cuesta horas de la T4, y con un diseño fijado antes de correr (`resultados/fase7_tiempo.json`): 4 configuraciones al azar, cada una evaluada sin caché sobre las primeras n instancias de una permutación al azar de las de búsqueda, con n ∈ {10, 25, 50, 100}. Cada medición usó un caché vacío propio, para que ninguna reutilizara respuestas de otra, y se descartó una evaluación de calentamiento. En total fueron 16 mediciones y 742 consultas en una Tesla T4 de Google Colab, con el código del commit `a6fa1c9`.

El modelo es lineal con un costo fijo por evaluación, T(n) = a + b·n, ajustado por mínimos cuadrados: a = 22,26 s y b = 1,33 s por consulta (Tabla 17 y Figura 5).

**Tabla 17**
*Tiempo Real por Evaluación en la Tesla T4*

| n | Mediciones | Segundos por evaluación, media [mín.; máx.] | Modelo a + b·n | Observado/modelo | Segundos por consulta |
|---|---|---|---|---|---|
| 10 | 4 | 37,6 [36,7; 38,0] | 35,5 | 1,057 | 3,76 |
| 25 | 4 | 57,9 [56,9; 58,3] | 55,5 | 1,044 | 2,32 |
| 50 | 4 | 81,4 [80,2; 82,4] | 88,7 | 0,918 | 1,63 |
| 100 | 4 | 157,9 [156,1; 160,1] | 155,1 | 1,018 | 1,58 |

*Nota.* Cada medición evalúa una configuración sobre n instancias sin caché. Fuente: `resultados/fase7_tiempo.json`.

**Figura 5**
*Tiempo Real en la Tesla T4 Frente a n, con el Modelo T(n) = a + b·n*

![Tiempo real en la T4 frente a n](../../../figuras/fase7_tiempo_t4.png)

*Nota.* Izquierda: segundos por evaluación de cada configuración, su media y la recta ajustada. Derecha: segundos por consulta, T(n)/n, con la curva a/n + b y la asíntota b. Generada por `scripts/fase8_figura_tiempo.py`. Fuente: `resultados/fase7_tiempo.json`.

Los cocientes entre lo observado y el modelo quedan entre 0,918 y 1,057, y las mediciones de las distintas configuraciones con el mismo n casi no se separan: el tiempo crece linealmente con n, como supone el análisis por consultas, pero con un término fijo. Por ese término, la pendiente log-log es 0,61, menor que 1, y el tiempo por consulta baja de 3,76 s con n = 10 a 1,58 s con n = 100. Con n = 100, el costo fijo es todavía el 14 % del tiempo de una evaluación. El término fijo agrupa todo el trabajo de una evaluación que no depende de n; el experimento no separa sus componentes.

Esta medición tiene dos límites que conviene decir. Usa 4 tamaños de n, uno menos que los cinco que pide el enunciado para la validación; el requisito de cinco tamaños o más se cumple en las mediciones de consultas y de CPU de la Sección 6.2, y el tiempo de GPU se midió con menos tamaños porque cada uno cuesta varias horas acumuladas de la T4. Y el modelo se ajustó con n entre 10 y 100: usarlo con n más pequeño, como en la Sección 6.4, es una extrapolación, y se marca así.

## 6.4 Consecuencia del Costo Fijo por Evaluación

Por el término fijo, una evaluación de n₀ instancias cuesta a + b·n₀ segundos, y el tiempo por consulta es a/n₀ + b: mucho mayor con n₀ pequeño que con n = 100. Las estrategias que hacen muchas evaluaciones pequeñas, como Successive Halving con n₀ pequeño, ahorran consultas, pero no tiempo de GPU en la misma proporción.

La Tabla 18 lo cuantifica para Successive Halving con reutilización sobre el vecindario doble de 490 configuraciones con n = 100, frente a evaluar todo el vecindario sobre las n instancias (49.000 consultas, unas 21,1 horas según el modelo).

**Tabla 18**
*Successive Halving sobre el Vecindario Doble: Consultas Frente a Tiempo Predicho en la Tesla T4*

| n₀ | Evaluaciones | Consultas | Horas predichas | Segundos por consulta | Consultas frente a evaluar todo | Tiempo frente a evaluar todo | Parte del tiempo en costo fijo |
|---|---|---|---|---|---|---|---|
| 1* | 979 | 2.133 | 6,8 | 11,55 | 4,4 % | 32,4 % | 88 % |
| 2* (plan) | 975 | 3.754 | 7,4 | 7,11 | 7,7 % | 35,1 % | 81 % |
| 4* | 967 | 6.484 | 8,4 | 4,65 | 13,2 % | 39,7 % | 71 % |
| 8* | 951 | 10.948 | 9,9 | 3,26 | 22,3 % | 47,0 % | 59 % |
| 16 | 920 | 17.928 | 12,3 | 2,47 | 36,6 % | 58,3 % | 46 % |
| 32 | 858 | 27.948 | 15,6 | 2,01 | 57,0 % | 74,0 % | 34 % |

*Nota.* Tiempo predicho con T(n) = a + b·n por evaluación, contando solo las consultas nuevas. *: la primera ronda usa menos instancias que el menor n medido, así que su tiempo es una extrapolación del modelo. «(plan)»: el n₀ de la estrategia elegida en la Sección 5.8. Generada por `scripts/fase8_costo_fijo.py`. Fuente: `resultados/fase8_costo_fijo.json`.

Con el n₀ = 2 de la estrategia elegida, Successive Halving usa el 7,7 % de las consultas de evaluar todo el vecindario, pero el 35,1 % del tiempo, y el 81 % de ese tiempo es costo fijo de sus 975 evaluaciones. Cada consulta cuesta en promedio 7,11 s, frente a 1,58 s con n = 100. La métrica de consultas, que usan los Capítulos 4 y 5 y la elección de la Sección 5.8, subestima el costo real de estas estrategias.

Las sesiones reales de la Fase 7 en Colab lo confirman (Tabla 19). Sus tiempos incluyen además la carga del modelo y del caché, que el modelo no cuenta. En la sesión 6, el código midió 3.213 s para 1.432 consultas nuevas de la estrategia, 2,24 s por consulta; en las 4 sesiones de la estrategia, el tiempo por consulta fue de 2,24 a 10,21 s, por encima de los 1,58 s de una evaluación completa en todas ellas. En la sesión 7, que evaluó el subespacio con evaluaciones completas, el tiempo observado fue 1,29 veces el predicho por el modelo.

**Tabla 19**
*Sesiones de la Fase 7 en Colab*

| Sesión | Paso | Consultas nuevas | Horas | Segundos por consulta | Predicho por el modelo |
|---|---|---|---|---|---|
| 3 | estrategia | 744 | 1,88 | 9,12 | — |
| 4 | estrategia | 48 | 0,14 | 10,21 | — |
| 5 | estrategia | 890 | 1,56 | 6,31 | — |
| 6 | estrategia | 1.432 | 0,89 | 2,24 | — |
| 7 | subespacio | 3.200 | 1,77 | 1,99 | 1,38 h (observado/predicho 1,29) |

*Nota.* Tiempos de la bitácora de cada sesión, que incluyen la carga del modelo y del caché. La numeración de las sesiones se explica en el Apéndice C. Las consultas nuevas son las que anota la bitácora, porque son las que corresponden a esos tiempos, y no coinciden con las del libro de consultas del Apéndice C: en las sesiones 3, 4 y 5, cortadas sin registrar su fin, la bitácora anota menos consultas que el libro, y en la sesión 6 solo cuenta las de la estrategia, mientras que el libro suma 1.519, con las 87 de la validación del paso de entrega. Fuente: `resultados/fase8_costo_fijo.json`, a partir de `resultados/fase7_sesiones.json` y `resultados/fase7_estrategia.json`.

La conclusión no cambia la elección de la Sección 5.8, que se hizo con el criterio fijado antes de correr, pero sí su lectura: comparar estrategias por consultas favorece a las que hacen muchas evaluaciones pequeñas. Una comparación por tiempo de GPU usaría el costo a + b·n₀ por evaluación. Con un n₀ mayor, la fracción de consultas y la de tiempo se acercan, aunque el tiempo total aumenta (Tabla 18).
