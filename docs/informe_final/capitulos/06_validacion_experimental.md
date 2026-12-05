# 6. Validación Experimental

Este capítulo comprueba con mediciones las funciones de eficiencia deducidas en los Capítulos 4 y 5, como pide el enunciado: tiempo y número de consultas para valores crecientes de n y del tamaño del espacio, con al menos cinco tamaños y repeticiones, graficados contra la función teórica. Separa tres recursos que no se pueden sumar: las consultas al oráculo, el cómputo en CPU y el tiempo real de GPU en la T4. Al final muestra una consecuencia práctica del costo fijo de cada evaluación que la métrica de consultas no ve.

## 6.1 Metodología

**Qué se mide.**

- **Q, consultas al oráculo.** Es la métrica principal, porque con el modelo real cada consulta cuesta tiempo de GPU (Sección 2.3). Se cuenta exactamente con el contador del oráculo.
- **K, cotas calculadas** por el Algoritmo 1. Es cómputo en CPU sin consultas (Sección 4.2).
- **Tiempo de CPU.** Tiempo de pared de cada corrida con el oráculo sintético, medido con `time.perf_counter`. No es tiempo de GPU: el sintético responde en microsegundos, así que este tiempo mide el trabajo del algoritmo, no el del modelo.
- **Tiempo real en la T4.** Segundos de pared de evaluaciones con el modelo real, sin caché (Sección 6.3).

**Diseño.** Los experimentos sintéticos (`scripts/fase6_validacion.py`) variaron una dimensión a la vez, con las demás fijas: n, el tamaño del espacio |C| (a través de m), el tamaño de la lista |S|, el número de ranuras m, las instancias por configuración n_u del reparto uniforme o el presupuesto B, según el algoritmo. Fueron {{f6.experimentos}} experimentos, cada uno con entre {{f6.tam_min}} y {{f6.tam_max}} tamaños y {{f6.reps}} repeticiones con semillas fijas, más una corrida de calentamiento descartada: {{f6.corridas}} corridas en total, en el computador local, con el código del commit `{{f6.git}}`. Los parámetros fijos de cada experimento están en `resultados/fase6_validacion.json`.

**Cómo se compara con la teoría.** Se sigue la forma de las diapositivas del curso: si T = Θ(g), el cociente T/g queda entre dos constantes c₁ y c₂.

1. **Consultas y cotas.** La función teórica se usa sin escalar, porque las fórmulas de los Capítulos 4 y 5 son exactas, salvo en el Algoritmo 3, cuya fórmula es una cota y se multiplica por una constante ajustada.
2. **Tiempo de CPU.** Se ajusta T ≈ a·(evaluaciones) + b·Q por mínimos cuadrados con coeficientes no negativos (`src/oraculo_ada/analisis/ajuste.py`): a es el costo fijo de cada evaluación y b el de cada consulta.
3. **Pendiente log-log.** La pendiente de la recta de mínimos cuadrados de log T contra log x se compara con la de la función teórica en los mismos puntos. Si g es un polinomio de grado d en x, las dos tienden a d.
4. **Cocientes.** Para cada tamaño se calcula observado/teórico, y se reportan el menor (c₁) y el mayor (c₂).

## 6.2 Resultados por Algoritmo

La Tabla {{tabla:fase6}} resume los {{f6.filas}} pares de experimento y medida. Las tablas completas de cocientes, tamaño por tamaño, están en `resultados/fase6_cocientes.md`.

**Tabla {{tabla:fase6}}**
*Mediciones Frente a las Funciones de Eficiencia Teóricas*

| Algoritmo | Tamaño variado (cantidad de tamaños) | Medida | Función teórica | Pendiente log-log observada | Pendiente log-log teórica | Cociente observado/teórico, c₁ a c₂ |
|---|---|---|---|---|---|---|
{{tabla.fase6}}

*Nota.* En las filas de |C|, el tamaño es el número de configuraciones. En la función de CPU, a y b son coeficientes ajustados; en la del Algoritmo 3, c es una constante ajustada, porque la fórmula es una cota. «1 (exacto)»: el valor observado coincide con el teórico en todos los tamaños. En 3-SAT se compara con el peor caso sin escalar. Fuente: `resultados/fase6_validacion.json`.

**Consultas y cotas.** En {{f6.exactas}} de las filas, el número observado coincide exactamente con la fórmula en todos los tamaños probados: la fuerza bruta y el peor caso construido del Algoritmo 1 (Q = |C|·n y K = (|C| − 1)/(k − 1)), Successive Halving sin y con reutilización (Teorema 5.2 y Proposición 5.4), el reparto uniforme y UCB1 (Proposición 5.13). Las pendientes también coinciden con las teóricas. Hay tres casos que merecen comentario:

- **Successive Halving frente a n.** La pendiente es {{f6.sh_n.pend}}, muy lejos de 1, y aun así coincide con la fórmula exacta: n solo cambia el costo de las rondas que tocan el tope, como predice el Teorema 5.2. Es la medición que refuta la afirmación del enunciado de que el costo no depende de n, y a la vez muestra que depende poco.
- **Algoritmo 3.** La fórmula es una cota superior, que supone las I pasadas completas. Con la constante ajustada ({{f6.coord.c}} frente a n), los cocientes quedan cerca de 1: las consultas crecen en proporción a la cota, pero el algoritmo hace menos de I pasadas completas, porque converge antes o porque la poda quita evaluaciones.
- **Algoritmo 1 en 3-SAT.** Con fórmulas aleatorias de {{f6.sat.v_min}} a {{f6.sat.v_max}} variables y razón {{fase3.sat.razon}}, las consultas crecen con pendiente {{f6.sat.pend}}, frente a {{f6.sat.pend_peor}} del peor caso, y el cociente frente al peor caso baja de {{f6.sat.c_max}} a {{f6.sat.c_min}}. La poda gana cada vez más con el tamaño en estos casos, pero el peor caso sigue siendo Θ(n·|C|) (Teorema 4.4), y ocurre en el caso construido.

**Tiempo de CPU.** En las filas ajustadas, los cocientes entre el tiempo observado y el modelo a·(evaluaciones) + b·Q quedan entre {{f6.cpu.c1}} y {{f6.cpu.c2}}. En {{f6.cpu.primero}} de las {{f6.cpu.filas}} filas ajustadas, la desviación mayor está en el tamaño más pequeño, donde las corridas duran milisegundos y pesan las variaciones del sistema operativo. En las otras {{f6.cpu.otras}}, Successive Halving frente a n y el Algoritmo 3 frente a n y frente a m, está en un tamaño intermedio; en el Algoritmo 3 las consultas también se apartan de la cota, porque el número de pasadas cambia de un tamaño a otro. Cuando la dimensión variada solo cambia el número de consultas por evaluación, como n en el reparto uniforme, la pendiente queda por debajo de 1: el costo fijo de cada evaluación no crece con n. Es el mismo fenómeno que se mide con el modelo real en la Sección 6.3.

La Figura {{figura:fase6_bt}} muestra un caso típico: el peor caso construido del Algoritmo 1, frente a n y frente a |C|, con las tres medidas.

**Figura {{figura:fase6_bt}}**
*Algoritmo 1 en el Peor Caso Construido: Consultas, Cotas y Tiempo de CPU Frente a la Teoría*

![Backtracking en el peor caso construido frente a la teoría](../../../figuras/fase6_backtracking_peor_caso.png)

*Nota.* Escala log-log. Puntos: media de las repeticiones, con barras del mínimo al máximo. Línea discontinua: función teórica (ajustada en el tiempo de CPU). Las figuras de los demás algoritmos tienen la misma forma y están en `figuras/` (`fase6_fuerza_bruta.png`, `fase6_backtracking_3sat.png`, `fase6_successive_halving.png`, `fase6_coordenadas.png`, `fase6_uniforme.png` y `fase6_ucb1.png`). Fuente: `resultados/fase6_validacion.json`.

## 6.3 Tiempo Real en la T4 Frente a n

El tiempo real de GPU se midió una sola vez, porque cuesta horas de la T4, y con un diseño fijado antes de correr (`resultados/fase7_tiempo.json`): {{t4.configs}} configuraciones al azar, cada una evaluada sin caché sobre las primeras n instancias de una permutación al azar de las de búsqueda, con n ∈ {{{t4.ns}}}. Cada medición usó un caché vacío propio, para que ninguna reutilizara respuestas de otra, y se descartó una evaluación de calentamiento. En total fueron {{t4.mediciones}} mediciones y {{t4.consultas}} consultas en una {{t4.gpu}} de Google Colab, con el código del commit `{{t4.git}}`.

El modelo es lineal con un costo fijo por evaluación, T(n) = a + b·n, ajustado por mínimos cuadrados: a = {{tiempo.a}} s y b = {{tiempo.b}} s por consulta (Tabla {{tabla:tiempo_t4}} y Figura {{figura:tiempo_t4}}).

**Tabla {{tabla:tiempo_t4}}**
*Tiempo Real por Evaluación en la {{t4.gpu}}*

| n | Mediciones | Segundos por evaluación, media [mín.; máx.] | Modelo a + b·n | Observado/modelo | Segundos por consulta |
|---|---|---|---|---|---|
{{tabla.tiempo_t4}}

*Nota.* Cada medición evalúa una configuración sobre n instancias sin caché. Fuente: `resultados/fase7_tiempo.json`.

**Figura {{figura:tiempo_t4}}**
*Tiempo Real en la {{t4.gpu}} Frente a n, con el Modelo T(n) = a + b·n*

![Tiempo real en la T4 frente a n](../../../figuras/fase7_tiempo_t4.png)

*Nota.* Izquierda: segundos por evaluación de cada configuración, su media y la recta ajustada. Derecha: segundos por consulta, T(n)/n, con la curva a/n + b y la asíntota b. Generada por `scripts/fase8_figura_tiempo.py`. Fuente: `resultados/fase7_tiempo.json`.

Los cocientes entre lo observado y el modelo quedan entre {{t4.coc_min}} y {{t4.coc_max}}, y las mediciones de las distintas configuraciones con el mismo n casi no se separan: el tiempo crece linealmente con n, como supone el análisis por consultas, pero con un término fijo. Por ese término, la pendiente log-log es {{t4.pend}}, menor que 1, y el tiempo por consulta baja de {{t4.spc_n_min}} s con n = {{t4.n_min}} a {{tiempo.spc_n100}} s con n = {{t4.n_max}}. Con n = {{t4.n_max}}, el costo fijo es todavía el {{t4.a_frac_n100}} del tiempo de una evaluación. El término fijo agrupa todo el trabajo de una evaluación que no depende de n; el experimento no separa sus componentes.

Esta medición tiene dos límites que conviene decir. Usa {{t4.tamanos}} tamaños de n, uno menos que los cinco que pide el enunciado para la validación; el requisito de cinco tamaños o más se cumple en las mediciones de consultas y de CPU de la Sección 6.2, y el tiempo de GPU se midió con menos tamaños porque cada uno cuesta varias horas acumuladas de la T4. Y el modelo se ajustó con n entre {{t4.n_min}} y {{t4.n_max}}: usarlo con n más pequeño, como en la Sección 6.4, es una extrapolación, y se marca así.

## 6.4 Consecuencia del Costo Fijo por Evaluación

Por el término fijo, una evaluación de n₀ instancias cuesta a + b·n₀ segundos, y el tiempo por consulta es a/n₀ + b: mucho mayor con n₀ pequeño que con n = {{datos.n_busqueda}}. Las estrategias que hacen muchas evaluaciones pequeñas, como Successive Halving con n₀ pequeño, ahorran consultas, pero no tiempo de GPU en la misma proporción.

La Tabla {{tabla:costo_fijo}} lo cuantifica para Successive Halving con reutilización sobre el vecindario doble de {{cf.vecinos}} configuraciones con n = {{datos.n_busqueda}}, frente a evaluar todo el vecindario sobre las n instancias ({{cf.completo_q}} consultas, unas {{cf.completo_h}} horas según el modelo).

**Tabla {{tabla:costo_fijo}}**
*Successive Halving sobre el Vecindario Doble: Consultas Frente a Tiempo Predicho en la {{t4.gpu}}*

| n₀ | Evaluaciones | Consultas | Horas predichas | Segundos por consulta | Consultas frente a evaluar todo | Tiempo frente a evaluar todo | Parte del tiempo en costo fijo |
|---|---|---|---|---|---|---|---|
{{tabla.costo_fijo}}

*Nota.* Tiempo predicho con T(n) = a + b·n por evaluación, contando solo las consultas nuevas. *: la primera ronda usa menos instancias que el menor n medido, así que su tiempo es una extrapolación del modelo. «(plan)»: el n₀ de la estrategia elegida en la Sección 5.8. Generada por `scripts/fase8_costo_fijo.py`. Fuente: `resultados/fase8_costo_fijo.json`.

Con el n₀ = {{cf.plan_n0}} de la estrategia elegida, Successive Halving usa el {{cf.plan_q}} de las consultas de evaluar todo el vecindario, pero el {{cf.plan_t}} del tiempo, y el {{cf.plan_fijo}} de ese tiempo es costo fijo de sus {{cf.plan_evals}} evaluaciones. Cada consulta cuesta en promedio {{cf.plan_spc}} s, frente a {{tiempo.spc_n100}} s con n = {{datos.n_busqueda}}. La métrica de consultas, que usan los Capítulos 4 y 5 y la elección de la Sección 5.8, subestima el costo real de estas estrategias.

Las sesiones reales de la Fase 7 en Colab lo confirman (Tabla {{tabla:sesiones}}). Sus tiempos incluyen además la carga del modelo y del caché, que el modelo no cuenta. En la sesión {{cf.s6.sesion}}, el código midió {{cf.s6.segundos}} s para {{cf.s6.consultas}} consultas nuevas de la estrategia, {{cf.s6.spc}} s por consulta; en las {{cf.est.num}} sesiones de la estrategia, el tiempo por consulta fue de {{cf.est.spc_min}} a {{cf.est.spc_max}} s, por encima de los {{tiempo.spc_n100}} s de una evaluación completa en todas ellas. En la sesión {{cf.s7.sesion}}, que evaluó el subespacio con evaluaciones completas, el tiempo observado fue {{cf.s7.coc}} veces el predicho por el modelo.

**Tabla {{tabla:sesiones}}**
*Sesiones de la Fase 7 en Colab*

| Sesión | Paso | Consultas nuevas | Horas | Segundos por consulta | Predicho por el modelo |
|---|---|---|---|---|---|
{{tabla.sesiones}}

*Nota.* Tiempos de la bitácora de cada sesión, que incluyen la carga del modelo y del caché. La numeración de las sesiones se explica en el Apéndice C. Las consultas nuevas son las que anota la bitácora, porque son las que corresponden a esos tiempos, y no coinciden con las del libro de consultas del Apéndice C: en las sesiones {{apc.sin_fin}}, cortadas sin registrar su fin, la bitácora anota menos consultas que el libro, y en la sesión {{cf.s6.sesion}} solo cuenta las de la estrategia, mientras que el libro suma {{ses.libro6}}, con las {{ses.dif6}} de la validación del paso de entrega. Fuente: `resultados/fase8_costo_fijo.json`, a partir de `resultados/fase7_sesiones.json` y `resultados/fase7_estrategia.json`.

La conclusión no cambia la elección de la Sección 5.8, que se hizo con el criterio fijado antes de correr, pero sí su lectura: comparar estrategias por consultas favorece a las que hacen muchas evaluaciones pequeñas. Una comparación por tiempo de GPU usaría el costo a + b·n₀ por evaluación. Con un n₀ mayor, la fracción de consultas y la de tiempo se acercan, aunque el tiempo total aumenta (Tabla {{tabla:costo_fijo}}).
