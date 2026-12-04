# 7. Experimentos con el Modelo Real

Este capítulo reúne los experimentos con el modelo real (`Qwen/Qwen3-1.7B` en fp16) en Google Colab con una GPU Tesla T4. Tienen tres objetivos: completar el camino del Algoritmo 3 con los verificadores fijados, aplicar la estrategia de mejora elegida en el sintético (Sección 5.8) y medir, en un subespacio pequeño, qué tan lejos queda cada algoritmo del óptimo exacto. Todo el plan, con sus topes de consultas, semillas y criterio de entrega, se escribió y se subió al repositorio el 22 de noviembre de 2026, antes de la primera corrida (`resultados/fase7_plan.json`), y no se cambió a la vista de los resultados.

## 7.1 Entorno y Reproducibilidad

**Hardware y versiones.** Todas las respuestas del modelo que usa este capítulo, y la medición de tiempo de la Sección 6.3, se generaron en la Tesla T4 de Colab, con PyTorch 2.14.1+cu130 y lotes de 16 instancias. La GPU local (RTX 5050 Laptop GPU) solo se usó para pruebas rápidas, con un caché aparte, porque en fp16 otra GPU puede generar textos distintos: en la verificación inicial, de 200 respuestas de 2 configuraciones generadas sin caché en las dos GPU, solo 163 tuvieron el mismo texto, y en cada configuración cambió el veredicto de a lo sumo 1 instancia (`resultados/fase0_resumen.json`).

**Por qué los verificadores quedan fijados en `a4cd966`.** Las restricciones se califican con los verificadores de open-instruct (Allen Institute for AI, 2026). Los notebooks de la primera entrega clonaban la versión más reciente de ese repositorio, y sus verificadores cambiaron después. Al recalificar con el commit `a4cd966` las 6.087 respuestas guardadas en el caché de la primera entrega, sin generar ninguna, cambian 31 veredictos (28 de `keywords:exclude_word_harder` y 3 de `change_case:english_capital`), en 3 instancias; 29 de las 68 filas del registro de búsqueda bajan un punto (`resultados/fase0_verificacion_cache.json`). La configuración de la primera entrega sigue siendo la mejor de su registro, pero su precisión en búsqueda pasa de 14 % a 13 %; la validación no cambia (9 de 87). Desde entonces el proyecto usa `a4cd966` en todos los entornos, aunque la docente no lo exige: sin esa versión fija, volver a correr el mismo código daría otros números. Todas las comparaciones de este capítulo usan esos verificadores.

**Caché y libro de consultas.** El caché de la T4 de la primera entrega se recalificó en una carpeta nueva de Drive; el original no se modificó. El paso `preparar` comprobó que la recalificación cambia los mismos 31 veredictos y abrió un **libro** con las 6.087 consultas ya pagadas (`resultados/fase7_preparar.json`). Cada paso con GPU anota en el libro las consultas nuevas y comprueba su tope antes de cada evaluación (Sección 5.7). La Tabla 20 resume los pasos.

**Tabla 20**
*Pasos de la Fase 7, con su Tope y las Consultas Nuevas que Usaron*

| Paso | Objetivo | Tope del plan | Consultas nuevas | Caché |
|---|---|---|---|---|
| (a) Tiempo frente a n | costo por consulta y crecimiento con n (Sección 6.3) | 742 | 742 | caché propio, vacío en cada medición |
| (b) Paso pendiente | completar el camino del Algoritmo 3 (Sección 7.2) | 100 | 100 | caché principal |
| (c) Estrategia | dos ranuras con filtro por Successive Halving (Sección 7.3) | 15.000 | 10.358 | caché principal |
| Entrega | validación de la nueva configuración (Sección 7.6) | 87 | 87 | caché principal |
| (d) Subespacio | óptimo exacto y comparación de algoritmos (Sección 7.4) | 3.200 | 3.200 | caché principal |

*Nota.* Las consultas del caché principal salen del libro y del caché, que coinciden: 19.832 respuestas al final, 13.745 de ellas nuevas en esta fase, ninguna vacía ni con texto de error (`resultados/fase7_verificacion.json`). El paso (a) usa un caché vacío por medición para no reutilizar respuestas.

**Sesiones.** Los pasos con GPU ocuparon 7 sesiones de Colab; la estrategia (c) necesitó 6, porque las sesiones se cortan por límite de uso. Una búsqueda cortada se reanuda sin volver a pagar lo ya evaluado: con las semillas fijas, el código recorre el mismo camino y toma del caché lo ya evaluado. Una generación que falla no se guarda en el caché ni se cuenta en el libro (`pruebas/test_integridad.py`). La bitácora de sesiones está en `resultados/fase7_sesiones.json` y `resultados/fase7_sesiones_transcritas.json`.

**Límite.** En fp16 el texto generado puede depender de qué otras peticiones van en el mismo lote. Si una evaluación se reanuda a la mitad, sus respuestas podrían no ser idénticas a las de una corrida sin cortes. Por eso el resultado se reporta como la mejor configuración encontrada en esta corrida.

**El control del presupuesto, en producción.** En el paso (d), la fuerza bruta evaluó las 32 configuraciones del subespacio con las 100 instancias, y el libro llegó a su tope: 16.632 + 3.200 = 19.832 consultas. Después, el Algoritmo 3 intentó evaluar una temperatura distinta de la del subespacio. Era un error del código: el oráculo del subespacio heredaba las temperaturas del oráculo completo. La comprobación del presupuesto, previa a la evaluación, lanzó `PresupuestoAgotado` sin generar nada, y el libro quedó exactamente en el tope. Es un caso real, no construido, del control de la Sección 5.7. Se corrigió (el subespacio rechaza toda configuración externa, `pruebas/test_subespacio.py`) y todo el paso se recalculó desde el caché, sin GPU y con un tope de cero consultas nuevas, sin cambiar el plan.

## 7.2 Paso Pendiente del Algoritmo 3

Con los verificadores `a4cd966`, el camino del Algoritmo 3 de la primera entrega se reproduce desde el caché hasta la evaluación 41, la única que no estaba en él (Sección 5.3). Es la configuración (0, 0, 0, 6, 1), en la pasada 2. Se evaluó con 9 %, por debajo de la base del momento (11 %), así que el camino no cambia: el Algoritmo 3 converge en 3 pasadas y 70 evaluaciones, en la configuración (0, 0, 0, 5, 1) con 13 % en búsqueda (`resultados/fase7_pendiente.json`). Los movimientos aceptados fueron 8 % → estilo = 1: 10 % → cierre = 1: 11 % → estilo = 5: 13 %. Este 13 % es el punto de partida de la Sección 7.3 y el valor contra el que se aplica la regla de entrega (Sección 7.6).

## 7.3 Estrategia de Mejora: Dos Ranuras con Filtro por Successive Halving

La estrategia elegida en la Sección 5.8 parte del resultado del Algoritmo 3. En cada ronda de filtro toma los 490 vecinos a dos cambios de la configuración actual y los filtra con Successive Halving (n₀ = 2); solo el ganador llega a las 100 instancias. Si mejora a la actual, se adopta y el Algoritmo 3 continúa desde él. El plan permitía hasta 2 rondas de filtro y un tope de 15.000 consultas nuevas, con un costo estimado en el sintético de una media de unas 7.600 y un percentil 90 de unas 11.200 (`resultados/fase7_estrategia.json`).

1. **Inicio:** (0, 0, 0, 5, 1), con 13 %.
2. **Primer filtro:** Successive Halving hizo 9 rondas y su ganador, (5, 7, 0, 5, 1), obtuvo 17 % con las 100 instancias. Cambia `rol` (0 → 5) y `estrategia` (0 → 7): un movimiento doble, que el Algoritmo 3 no había encontrado porque cambia una ranura a la vez y solo acepta mejoras. Se adoptó.
3. **Algoritmo 3 desde el ganador:** no encontró ninguna mejora de una ranura.
4. **Segundo filtro:** su ganador, (5, 6, 0, 3, 1), obtuvo 15 %, menos que la actual. No se adoptó y la estrategia terminó.

La **mejor configuración encontrada** es (5, 7, 0, 5, 1), con 17 % en búsqueda, usando 10.358 consultas nuevas. No se afirma que sea óptima: la estrategia es una heurística y el espacio completo tiene 98.304 configuraciones.

## 7.4 Subespacio con Óptimo Exacto

**Diseño.** Para comparar los algoritmos contra un óptimo exacto con datos reales, se eligieron al azar dos opciones por ranura (semilla 7.400, sin ningún otro criterio): `rol` ∈ {2, 7}; `estrategia` ∈ {3, 7}; `formato` ∈ {1, 3}; `estilo` ∈ {6, 7}; `cierre` ∈ {2, 3}. Son 32 configuraciones con temperatura 0,0, y la fuerza bruta las evaluó todas con las 100 instancias (3.200 consultas). Con el modelo real no hay una cota admisible para el Algoritmo 1 (Sección 4.2), por eso el exacto es la fuerza bruta. Los demás algoritmos se corrieron después sobre esas mismas respuestas, sin consultas nuevas (`resultados/fase7_subespacio.json` y `resultados/fase7_subespacio_analisis.json`).

**Óptimo.** La precisión máxima es 14 %, y la alcanzan dos configuraciones, (7, 3, 3, 6, 3) y (7, 7, 3, 6, 3), que solo difieren en `estrategia`. La precisión media del subespacio es 7,3 %. Hay además un óptimo local que no es global, (2, 7, 3, 7, 3) con 12 %: ningún cambio de una ranura lo mejora. Es el óptimo de este subespacio, no del espacio completo.

**El Algoritmo 3 terminó en una configuración que no es un óptimo local.** Desde la primera opción de cada ranura, (2, 3, 1, 6, 2) con 4 %, y con el orden de ranuras `estilo`, `rol`, `formato`, `cierre`, `estrategia`, evaluó 7 de las 32 configuraciones (700 consultas) y terminó en (2, 3, 1, 7, 3) con 9 %, a 5 puntos del óptimo. Su vecino con `formato` = 3 tiene 11 % y nunca se volvió a evaluar. La causa es la **poda permanente** (Sección 5.3):

- con la base (2, 3, 1, 7, 2) (6 %), el cambio a `formato` = 3 dio (2, 3, 3, 7, 2) con 4 %, no mejoró y la traza registró «detectable_format +5», es decir, al menos el umbral de poda (3) de fallos nuevos en esa familia, así que la opción quedó descartada;
- después el cierre cambió y, con el nuevo cierre, esa misma opción sí era una mejora, pero ya no se probaba.

Las trazas del registro muestran esa poda (`resultados/fase7_variantes.json`, `camino_algoritmo3`). Además, el análisis enumera todos los órdenes de ranuras y todas las podas posibles: en los 128 escenarios compatibles con el resultado observado, esa opción fue podada. Sin poda y desde el mismo inicio, 80,8 % de los 120 órdenes de ranuras llegan a una configuración óptima, con 11,3 evaluaciones en promedio.

**Las ranuras están acopladas.** El cierre es la ranura con mayor efecto principal (5,5 puntos en promedio). Las dos mayores interacciones son rol × cierre (2,75 puntos) y formato × cierre (2,50 puntos), y esta segunda es la que explica el estancamiento: en promedio, pasar el formato a su segunda opción suma 1,375 puntos con la primera opción del cierre y 3,875 con la segunda, y en el contexto concreto de la poda restaba. Es la versión real del contraejemplo de la Sección 5.3. Son diferencias exactas sobre estas 100 instancias, donde un punto es una instancia, así que no se presentan como efectos generales del modelo.

**Comparación con las heurísticas.** La Tabla 21 compara la corrida del Algoritmo 3 con lo que habrían logrado los otros métodos sobre las mismas respuestas. Para el azar se da la esperanza exacta; Successive Halving, el reparto uniforme y UCB1 se repitieron con 100 permutaciones de las instancias.

**Tabla 21**
*Algoritmos en el Subespacio Real de 32 Configuraciones*

| Método | Consultas | Precisión esperada | Regret medio (puntos) | Probabilidad de elegir una óptima |
|---|---|---|---|---|
| Fuerza bruta | 3.200 | 14,00 % | 0,00 | 100 % |
| Algoritmo 3 (una corrida) | 700 | 9,00 % | 5,00 | 0 % |
| Azar, 1 configuración (esperanza exacta) | 100 | 7,31 % | 6,69 | 6 % |
| Azar, 7 configuraciones (esperanza exacta) | 700 | 12,48 % | 1,52 | 40 % |
| Azar, 16 configuraciones (esperanza exacta) | 1.600 | 13,63 % | 0,37 | 76 % |
| Successive Halving, n₀ = 1 | 96 | 7,92 % | 6,08 | 6 % |
| Successive Halving, n₀ = 2 | 192 | 10,33 % | 3,67 | 9 % |
| Successive Halving, n₀ = 4 | 384 | 11,81 % | 2,19 | 18 % |
| Reparto uniforme, B = 64 | 64 | 6,26 % | 7,74 | 5 % |
| Reparto uniforme, B = 128 | 128 | 7,67 % | 6,33 | 8 % |
| Reparto uniforme, B = 256 | 256 | 9,44 % | 4,56 | 12 % |
| Reparto uniforme, B = 512 | 512 | 11,25 % | 2,75 | 20 % |
| Reparto uniforme, B = 1.024 | 1.024 | 12,59 % | 1,41 | 37 % |
| UCB1, B = 64 | 64 | 6,26 % | 7,74 | 5 % |
| UCB1, B = 128 | 128 | 8,00 % | 6,00 | 11 % |
| UCB1, B = 256 | 256 | 9,73 % | 4,27 | 10 % |
| UCB1, B = 512 | 512 | 11,69 % | 2,31 | 25 % |
| UCB1, B = 1.024 | 1.024 | 12,71 % | 1,29 | 43 % |

*Nota.* El regret es la diferencia entre el óptimo del subespacio (14 %) y la precisión real de la configuración elegida.

Con las mismas 700 consultas que usó el Algoritmo 3, elegir 7 configuraciones al azar da en esperanza un regret de 1,52 puntos, frente a 5, y elige una óptima con probabilidad 40 %. Successive Halving usa menos consultas que el Algoritmo 3 con los tres valores de n₀; con los dos mayores tiene además menor regret medio, y con el menor, mayor. Estas conclusiones valen para **un** subespacio de 32 configuraciones y **una** corrida determinista del Algoritmo 3, así que no se generalizan al espacio completo. Muestran, sin embargo, que el estancamiento del Algoritmo 3 con el modelo real no es solo teórico.

**Versión de transformers.** La versión de los paquetes no quedó registrada en esta sesión, pero dos indicios apuntan a transformers 5.25.0, y no a la 5.24.1 de las Secciones 7.2 y 7.3. El primero son las fechas: la sesión empezó después de que se publicara 5.25.0. El segundo son las trazas. Al cargar el modelo, la salida guardada del paso (d) (`notebooks/ejecuciones/lanzador_fase7_2026-12-01_subespacio.ipynb`) muestra descargas adicionales del Hub, «Fetching 7 files» y «Fetching 21 files». Las mismas descargas aparecen en la corrida del diagnóstico con 5.25.0, donde un aviso de la biblioteca `kernels` las identifica como `kernels-community/activation`, y en la ejecución del notebook de evaluación que dio 14/87. En cambio, con 5.24.1 solo aparece la descarga del modelo, «Fetching 2 files»: así ocurre en el notebook de evaluación con las versiones fijadas, que imprime la versión, y en las sesiones 1 a 3 del lanzador, que según las fechas corrieron con 5.24.1. Las trazas indican, entonces, que esta sesión corrió con 5.25.0, aunque la versión no quedó registrada. La Sección 7.6 muestra que esas dos versiones generan algunos textos distintos. El análisis del subespacio es consistente, porque todas sus respuestas son de la misma sesión, pero sus precisiones no se comparan con las de las Secciones 7.2 y 7.3 como si vinieran del mismo entorno.

## 7.5 Variantes con Datos Reales y Temperatura

El monitor pidió una variante por algoritmo (J. Manoel, comunicación personal, noviembre de 2026). La Sección 5.1 las presenta y las Secciones 4.3 y 5.4 las analizan en el sintético. Aquí se prueban con datos reales en dos niveles más: sobre la tabla de respuestas del subespacio, sin GPU, y con un experimento pequeño con el modelo.

**Sobre la tabla del subespacio.** `OraculoTabla` responde con los veredictos ya medidos en la Sección 7.4, así que cada método puede repetirse muchas veces sin consultas nuevas. El plan se subió antes de correr (`resultados/fase7_variantes_plan.json`) y declara que se escribió conociendo las precisiones agregadas del subespacio. La Tabla 22 da el regret medio y la probabilidad de elegir una configuración óptima con tres presupuestos.

**Tabla 22**
*Variantes con el Mismo Presupuesto sobre la Tabla Real del Subespacio*

| Método | Repeticiones | B = 700 | B = 1.600 | B = 3.200 |
|---|---|---|---|---|
| Algoritmo 3 (original) | 1 | 5,00 (0 %) | 5,00 (0 %) | 5,00 (0 %) |
| Algoritmo 3 sin poda | 1 | 5,00 (0 %) | 2,00 (0 %) | 2,00 (0 %) |
| Algoritmo 3, poda por instancias | 1 | 5,00 (0 %) | 2,00 (0 %) | 2,00 (0 %) |
| Reinicios del Algoritmo 3 | 200 | 5,00 (0 %) | 0,42 (78 %) | 0,00 (100 %) |
| Reinicios sin poda | 200 | 5,00 (0 %) | 1,10 (45 %) | 0,00 (100 %) |
| Recocido simulado | 200 | 3,19 (24 %) | 0,23 (86 %) | 0,06 (97 %) |
| Recocido, inicio al azar | 200 | 2,01 (44 %) | 0,21 (88 %) | 0,05 (98 %) |
| Configuraciones al azar (control) | 200 | 1,48 (37 %) | 0,37 (77 %) | 0,00 (100 %) |
| Reparto uniforme | 200 | 2,10 (25 %) | 1,19 (40 %) | 0,00 (100 %) |
| Successive Halving | 200 | 1,10 (46 %) | 0,03 (98 %) | 0,00 (100 %) |
| UCB1 | 200 | 1,56 (34 %) | 0,85 (56 %) | 0,00 (100 %) |

*Nota.* Cada celda da el regret medio en puntos y, entre paréntesis, la probabilidad de elegir una configuración óptima. Los métodos con una repetición son deterministas. Fuente: `resultados/fase7_variantes.json`.

- **El estancamiento no se debe solo a la poda.** Sin poda, el Algoritmo 3 con el orden de ranuras de la hipótesis de la primera entrega (`estilo`, `rol`, `formato`, `cierre`, `estrategia`) termina con 12 %: llega al único óptimo local no global del subespacio. Con otros órdenes le va mejor: desde el mismo inicio y sin poda, 80,8 % de los 120 órdenes llegan a una configuración óptima (Sección 7.4). Quitar la poda ayuda, pero un punto de partida y un orden fijos pueden bastar para estancarse.
- **El recocido simulado tiene menor regret que el Algoritmo 3 con los tres presupuestos probados.** En el sintético no lo mejoraba de forma sistemática (Sección 5.4): el resultado depende del caso, y no permite elegir un ganador general.
- **Successive Halving tiene el menor regret medio con B = 700 y B = 1.600.** Con B = 3.200, varios métodos alcanzan regret cero porque ese presupuesto alcanza para evaluar todo el subespacio.
- **El azar es un control difícil de superar en un espacio tan pequeño:** con B = 700, solo Successive Halving tiene menor regret medio que él. No se extrapola a las 32.768 configuraciones del espacio completo.
- **Backtracking sobre la tabla.** Con la cota calculada desde la tabla completa, el Algoritmo 1 encuentra el óptimo evaluando 10 de las 32 hojas (31,25 %) si recorre los hijos por índice, y 4 (12,50 %) si los ordena por cota. No es un método aplicable con el modelo real, porque esa cota exige haber medido antes todo el subespacio (Sección 4.2); sirve para comprobar el algoritmo con datos reales.

**Temperatura con el modelo real.** La variante del Algoritmo 1 agrega la temperatura como una ranura más (Sección 4.3). Con el modelo real se midió la mejor configuración encontrada con las otras dos temperaturas. No costó consultas nuevas: esas respuestas ya estaban en el caché, porque el último paso del Algoritmo 3 de la estrategia prueba las temperaturas (`resultados/fase7_temperatura.json`, plan en `resultados/fase7_temperatura_plan.json`). La precisión fue 17 % con temperatura 0,0, 13 % con 0,3 y 14 % con 0,7. Frente a la temperatura 0,0, con 0,3 pasan 0 instancias que antes fallaban y fallan 4 que antes pasaban (McNemar exacta, p = 0,125); con 0,7, 1 y 4 (p = 0,375). Ninguna temperatura llega al umbral de entrega (20 %), así que la configuración entregada conserva la temperatura 0,0. Con temperatura mayor que cero la respuesta es una muestra aleatoria, y estas precisiones son de una sola muestra con la semilla fija.

## 7.6 Regla de Entrega y Validación

**Regla de entrega.** Decidida antes de ver resultados (Sección 2.4): `entrega.json` cambia solo si la nueva configuración supera a la actual por al menos 3 puntos en búsqueda, con los mismos verificadores y las mismas instancias. La actual tenía 13 % y la nueva 17 %, una diferencia de 4 puntos, así que `entrega.json` pasó a (5, 7, 0, 5, 1) con temperatura 0,0 (`resultados/fase7_entrega.json`). La semana de entrega es la 16; la propuesta automática de la Fase 7 escribió 11, un valor provisional; la semana 16 la confirmó después el monitor, sin cambiar la configuración. La validación se midió después de decidir y no intervino en la decisión.

**Validación.** La validación oficial de la configuración entregada es **13/87 (14,9 %)**, frente a 9/87 (10,3 %) de la configuración anterior. Es la que fijaba el plan, y se midió en el mismo entorno que todos los números de búsqueda de las Secciones 7.2 y 7.3.

**Una ejecución del notebook de evaluación dio 14/87.** La diferencia se investigó con un plan escrito antes de correr (`resultados/fase7_diagnostico_validacion_plan.json`). Los archivos del curso, los verificadores, la configuración, la semilla, el lote y la GPU eran los mismos en las dos ejecuciones; lo que no estaba fijado eran las versiones de los paquetes de Python, que se instalaban con la última versión publicada. Se regeneraron las 87 respuestas con transformers 5.24.1 y con 5.25.0 (174 consultas en cachés aparte) y se compararon, instancia por instancia, con las del paso de entrega:

- con 5.24.1, las 87 respuestas son idénticas, texto por texto, y la precisión es 13/87;
- con 5.25.0, cambia el texto de 12 respuestas, y en ningún caso un mismo texto recibe otro veredicto: los verificadores se comportan igual y lo que cambia es lo que genera el modelo;
- de esos textos, 2 cambian de veredicto: la instancia 354 pasa de fallar a aprobar (13/87 → 14/87), y la 438 sigue fallando, pero por otra restricción (`letters:letter_counting2` → `paragraphs:paragraphs2`).

La causa de la diferencia es entonces el cambio de versión de transformers: en fp16 y con decodificación voraz, un cambio numérico pequeño puede cambiar un token y, desde ahí, el resto del texto (`resultados/fase7_diagnostico_validacion_transformers-5_24_1.json` y `..._5_25_0.json`). El notebook de evaluación fija ahora esas versiones y, guardado con sus salidas, reproduce 14,9 % (`notebooks/notebook_evaluacion.ipynb`). No se ajustó nada para hacer coincidir los números; el 14/87 se reporta como comprobación de reproducibilidad. El límite que queda: la docente corre el notebook en el Colab del día, y si la versión fijada dejara de instalarse, el número podría volver a diferir.

**Comparación pareada (McNemar).** La regla del margen es práctica, no una prueba de significancia (Sección 2.4). Por eso las dos configuraciones se compararon instancia por instancia con la prueba exacta de McNemar (`resultados/fase8_mcnemar.json`, sin consultas nuevas):

- **búsqueda:** 17 frente a 13 aciertos de 100; 8 instancias pasan solo con la nueva y 4 solo con la anterior; p = 0,388;
- **validación:** 13 frente a 9 de 87; 5 y 1; p = 0,219.

La nueva configuración mejora en las dos particiones y en la misma dirección, pero la diferencia no es estadísticamente significativa (p = 0,388 y 0,219). El cambio de la entrega se basó en la regla práctica del margen, fijada antes de correr, no en una prueba de significancia.

**Límite.** La configuración se eligió con las familias de restricciones de los datos visibles. Su rendimiento con familias que solo aparezcan en el conjunto de prueba privado no está garantizado.
