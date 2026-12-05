# 2. Formalización del Problema

Este capítulo define los objetos del problema, separa el tamaño de la entrada del espacio de búsqueda y plantea el problema en dos partes, como pide la guía de la primera entrega: la Parte 1 supone un oráculo exacto y pregunta qué tan difícil es encontrar la mejor configuración; la Parte 2 es la situación real, con consultas costosas y precisión estimada. Respecto de la primera entrega, corrige la definición del tamaño de la entrada (retroalimentación de la docente, ítem 1), precisa sobre qué partición se cuentan los tipos de restricción y reemplaza el costo por consulta sin respaldo por el medido en la GPU T4.

## 2.1 Ranuras, Catálogo, Instancias y Oráculo

### Catálogo y Configuraciones

El texto instruccional que se antepone a cada solicitud se compone de m = {{datos.m}} ranuras: {{datos.ranuras}}. Cada ranura actúa sobre una parte distinta de la respuesta: el inicio, el largo, la estructura, los caracteres y el final (DanielMelo404, 2026). Sea O_p el conjunto de opciones de la ranura p y k_p = |O_p| su número; en el catálogo del curso, k_p = {{datos.k}} para todas las ranuras (índices del 0 al 7). Al conjunto de las m ranuras con sus opciones se le llama **catálogo**.

Una **configuración** es una tupla c = (c_1, …, c_m) con c_p ∈ O_p, es decir, una opción por ranura. El conjunto de configuraciones es el producto cartesiano

C = O_1 × O_2 × ⋯ × O_m,  |C| = k_1 · k_2 · ⋯ · k_m = k^m.  ({{ec:espacio}})

Con el catálogo del curso, |C| = {{datos.k}}^{{datos.m}} = {{datos.C}} = 2^{{datos.log2C}} configuraciones con temperatura 0,0.

### Instancias

El archivo `datos_visibles.json` del curso contiene {{datos.n_total}} instancias, ya repartidas por el curso en tres particiones disjuntas (Tabla {{tabla:particiones}}). Cada instancia es una solicitud con una lista de restricciones verificables (por ejemplo, «termina con esta frase exacta» o «la letra o aparece menos de 9 veces»), identificadas por un tipo de la forma `familia:regla` y sus parámetros. Las instancias **descartadas** no se usan: el curso las retiró porque no medían la calidad de la configuración (piden más texto del que cabe en la respuesta, ninguna opción puede romperlas, o tienen una sola restricción o más de tres) (DanielMelo404, 2026).

**Tabla {{tabla:particiones}}**
*Particiones de las Instancias Visibles*

| Partición | Instancias | Restricciones por instancia (promedio) | Tipos de restricción distintos | Uso |
|---|---|---|---|---|
| Búsqueda | {{datos.n_busqueda}} | {{datos.restr_busqueda}} | {{datos.tipos_busqueda}} | Elegir la configuración |
| Validación | {{datos.n_validacion}} | {{datos.restr_validacion}} | {{datos.tipos_validacion}} | Medir la generalización; no decide |
| Búsqueda y validación | — | — | {{datos.tipos_juntas}} | — |
| Descartadas | {{datos.n_descartadas}} | — | — | Ninguno |

*Nota.* Generada por `scripts/fase8_datos.py` (`resultados/fase8_datos.json`) con las funciones públicas `cargar_datos` y `dividir` de `ayudas.py`. Las instancias de búsqueda y validación tienen entre {{datos.restr_min}} y {{datos.restr_max}} restricciones; sus tipos pertenecen a {{datos.familias}} familias. El único tipo de validación que no aparece en búsqueda es {{datos.tipos_solo_validacion}}.

La primera entrega decía «{{datos.tipos_busqueda}} tipos distintos» sin indicar la partición; esa cifra es la de búsqueda, y con validación son {{datos.tipos_juntas}}. El conjunto de prueba privado con que se califica la entrega puede traer tipos que no aparecen en estas particiones; la configuración se eligió con los tipos visibles (Capítulo 9).

### Oráculo

La evaluación de una configuración c sobre una instancia i es de tipo **todo o nada**:

e(c, i) = 1 si la respuesta del modelo con la configuración c a la instancia i cumple todas las restricciones de i, y e(c, i) = 0 en otro caso.  ({{ec:oraculo}})

El oráculo del curso (`Oraculo.evaluar`) devuelve, además de la precisión, una traza por instancia con la primera restricción incumplida y el texto generado, y guarda cada respuesta en un caché para no volver a pagarla. Las restricciones se califican con los verificadores de open-instruct (Allen Institute for AI, 2026), fijados en el commit `a4cd966` para todo el proyecto; el Capítulo 7 explica por qué y qué cambia respecto de la primera entrega.

Cada **consulta** (una configuración evaluada sobre una instancia) exige que el modelo genere una respuesta y es la operación básica de todos los análisis. En la GPU T4 de Google Colab, una evaluación de n instancias tarda en promedio T(n) ≈ a + b·n segundos, con a = {{tiempo.a}} s y b = {{tiempo.b}} s, y con n = {{datos.n_busqueda}} el costo es de {{tiempo.spc_n100}} s por consulta (Sección 6.3). Esta medición reemplaza a la cifra por consulta de la primera entrega, que no tenía una medición guardada que la respaldara.

## 2.2 Tamaño de la Entrada y Espacio de Búsqueda

La primera entrega presentó |C| como una de las dimensiones del tamaño de la entrada. No lo es (retroalimentación de la docente, ítem 1). La **entrada** del problema es el catálogo (m ranuras, la ranura p con k_p opciones), las n instancias, cada una con a lo sumo L restricciones (L = {{datos.restr_max}} en el benchmark), y el acceso al oráculo. Escribirla ocupa Θ(Σ_p k_p + n·L) símbolos; con k_p = k y L constante, el **tamaño de la entrada** es

Θ(m·k + n).  ({{ec:entrada}})

El conjunto C no se recibe como una lista: se **deriva** del catálogo, y su tamaño k^m es exponencial en m. Por eso todas las funciones de eficiencia de este informe se expresan en m, k y n; cuando se escribe Θ(|C|·n), es una abreviatura de Θ(k^m·n). La Tabla {{tabla:entrada}} resume los símbolos.

**Tabla {{tabla:entrada}}**
*Entrada, Espacio de Búsqueda y Parámetros*

| Símbolo | Significado | Valor en el proyecto | Papel |
|---|---|---|---|
| m | Número de ranuras | {{datos.m}} | Entrada |
| k_p (= k) | Opciones de la ranura p | {{datos.k}} | Entrada (Σ_p k_p = {{datos.suma_k}}) |
| n | Instancias de búsqueda | {{datos.n_busqueda}} | Entrada |
| \|C\| = k^m | Configuraciones | {{datos.C}} ({{datos.C_temp}} con temperatura) | Espacio de búsqueda derivado, exponencial en m |
| B | Presupuesto de consultas | Lo fija cada experimento | Restricción (Parte 2) |
| n₀ | Instancias de la primera ronda o muestra inicial | Lo fija cada algoritmo | Decisión de diseño |

*Nota.* Valores de `resultados/fase8_datos.json`.

**Por qué el enunciado usa |C|.** El enunciado formula la Parte 2 como un reparto de consultas entre configuraciones ya enumeradas, y con m y k fijos |C| es una constante. Si |C| fuera el tamaño de la entrada, la fuerza bruta costaría |C|·n = O(n) y el problema sería polinomial, de modo que no podría ser NP-difícil. La dificultad aparece al tomar m como parte de la entrada, que es la generalización que usa la prueba del Capítulo 3: allí m crece con la fórmula, la entrada construida es polinomial y el espacio de búsqueda es exponencial.

**Costo de la búsqueda exhaustiva.** Evaluar todas las configuraciones sobre todas las instancias de búsqueda cuesta |C|·n = {{datos.exhaustiva_consultas}} consultas ({{datos.exhaustiva_temp_consultas}} con temperatura). Con el modelo de tiempo medido en la T4, aplicado a {{datos.C}} evaluaciones de n instancias, son unos {{tiempo.exhaustiva_dias}} días de GPU.

## 2.3 Parte 1: Configuración Óptima con Oráculo Exacto

**Entrada.** El catálogo (m ranuras con sus opciones), el conjunto de instancias I = {i_1, …, i_n} y el oráculo e: C × I → {0, 1} de la Ecuación {{ec:oraculo}}. No hay presupuesto: cada configuración puede evaluarse sobre todas las instancias. Para el análisis de complejidad, m y los k_p forman parte de la entrada, y el oráculo se da mediante una descripción que permite calcular e(c, i) en tiempo polinomial (en la prueba del Capítulo 3, una lista de pares por instancia).

**Salida.** Una configuración c* ∈ C que maximiza la precisión

Acc(c) = (1/n) · Σ_{i ∈ I} e(c, i),  c* = arg max_{c ∈ C} Acc(c).  ({{ec:precision}})

**Restricciones.** c* tiene un índice válido por ranura (0 ≤ c_p ≤ k_p − 1); la precisión se mide todo o nada; y todas las configuraciones se comparan sobre el mismo conjunto I.

**Versión de decisión (CONFIG-EXACTA).** Dados el catálogo, las instancias I, el oráculo e y un umbral t ∈ [0, 1], ¿existe una configuración c ∈ C tal que Acc(c) ≥ t? El Capítulo 3 demuestra que es NP-completa.


### Oráculos Sintéticos

Para analizar y medir los algoritmos con m, k y n crecientes sin gastar GPU, y para tener casos cuyo óptimo exacto se conoce, el proyecto usa oráculos sintéticos que cumplen la definición de esta sección: cada uno es una descripción explícita de e(c, i) que se calcula en tiempo polinomial (`src/oraculo_ada/oraculos/sintetico.py`). Todos sus parámetros salen de un generador con semilla fija. Hay dos modelos.

- **Modelo conjuntivo.** Sigue la descripción del benchmark del curso. Hay un conjunto de familias de restricciones; cada opción (p, a) rompe un subconjunto R(p, a) de familias, y puede haber familias S que están siempre rotas. Cada instancia i trae un conjunto F_i de familias y pasa si ninguna está rota:

  e(c, i) = 1  ⟺  F_i ∩ (S ∪ R(1, c_1) ∪ ⋯ ∪ R(m, c_m)) = ∅.  ({{ec:conjuntivo}})

- **Modelo disyuntivo.** Es el de la reducción del Capítulo 3. Cada instancia i trae un conjunto L_i de pares (p, a), que significan «poner la opción a en la ranura p», y pasa si la configuración contiene al menos uno:

  e(c, i) = 1  ⟺  ∃ (p, a) ∈ L_i : c_p = a.  ({{ec:disyuntivo}})

En los dos modelos puede haber además **interacciones**: pares de opciones de ranuras distintas que, cuando aparecen juntas en la configuración, hacen fallar un conjunto adicional de instancias (en el conjuntivo, rompen familias adicionales). Las interacciones solo rompen, nunca hacen pasar una instancia; crean dependencias entre ranuras como la observada en el benchmark (Sección 5.3) y conservan la propiedad de la que depende la cota del Algoritmo 1: fijar más ranuras solo puede hacer fallar más instancias (Sección 4.2). Para la Parte 2, un parámetro de ruido invierte el resultado de cada consulta con una probabilidad dada. Los oráculos sintéticos devuelven la precisión y las trazas con la misma forma que el oráculo del curso, y cuentan las consultas igual.

## 2.4 Parte 2: Búsqueda con Consultas Limitadas y Ruidosas

En la situación real cada consulta cuesta tiempo de GPU, y la precisión observada sobre una muestra de instancias es solo una estimación. Esta parte se analiza por número de consultas y por complejidad de muestreo, no por NP-dureza.

**Entrada.** El catálogo, las instancias de búsqueda I (n = {{datos.n_busqueda}}), el oráculo e como caja negra y un presupuesto B ∈ ℤ⁺ de consultas.

**Salida.** Una asignación de consultas (n_1, …, n_{|C|}), donde n_j ∈ {0, …, n} es el número de instancias con que se evalúa la configuración c_j, y una configuración ganadora c* ∈ C. El enunciado llama m_j a estas cantidades; en este informe se escriben n_j porque m se reserva para el número de ranuras.

**Objetivo.** El algoritmo solo observa la estimación Âcc(c_j) = (1/n_j) Σ_{i ∈ I_j} e(c_j, i) sobre el subconjunto I_j ⊆ I de tamaño n_j que asignó a c_j, y debe elegir la asignación y el ganador que maximicen la precisión real del ganador sin exceder el presupuesto:

max Acc(c*)  sujeto a  Σ_{j=1}^{|C|} n_j ≤ B,  0 ≤ n_j ≤ n.  ({{ec:parte2}})

Todos los algoritmos de búsqueda del proyecto reciben B y comprueban, antes de cada evaluación, que su costo no supere el presupuesto restante; si no alcanza, se detienen sin consultar y devuelven la mejor configuración encontrada (Sección 5.7).

**Sin estructura no hay garantía.** Si el oráculo se trata como una caja negra sin estructura, ningún algoritmo puede garantizar el óptimo sin evaluar todas las configuraciones: si omite una, un adversario puede asignarle la precisión más alta sin contradecir nada de lo observado. La Sección 5.4 extiende este argumento a algoritmos aleatorios. Por eso los métodos del proyecto explotan la estructura del problema a través de las trazas, y su resultado se reporta como la **mejor configuración encontrada**, no como un óptimo garantizado.

**Complejidad de muestreo.** Con temperatura 0,0 la evaluación sobre las instancias de búsqueda es determinista; el error aparece al usar la precisión sobre n instancias como estimación de la precisión sobre instancias nuevas, como las de validación o las del conjunto privado. Si las n instancias con que se evalúa cada configuración se consideran una muestra independiente de una misma distribución, la desigualdad de Hoeffding (1963) para variables en [0, 1], aplicada a las dos colas y, con la cota de la unión, a K configuraciones evaluadas sobre las mismas n instancias, da

P(max_j |Âcc(c_j) − Acc(c_j)| ≥ ε) ≤ 2K·e^{−2nε²},  de donde  n ≥ ln(2K/δ) / (2ε²)  ({{ec:hoeffding}})

basta para que, con probabilidad al menos 1 − δ, ninguna de las K estimaciones se aleje más de ε de su valor real. La Tabla {{tabla:hoeffding}} aplica la cota a los tamaños del proyecto.

**Tabla {{tabla:hoeffding}}**
*Error de Estimación con las Instancias Disponibles (δ = {{hoeff.delta}})*

| Escenario | Resultado |
|---|---|
| Una configuración, n = {{datos.n_busqueda}} (búsqueda) | ε ≈ {{hoeff.eps_1}} (±{{hoeff.eps_1_pts}} puntos) |
| Una configuración, n = {{datos.n_validacion}} (validación) | ε ≈ {{hoeff.eps_val}} (±{{hoeff.eps_val_pts}} puntos) |
| Las {{datos.C}} configuraciones a la vez, n = {{datos.n_busqueda}} | ε ≈ {{hoeff.eps_C}} (±{{hoeff.eps_C_pts}} puntos) |
| Garantizar ε = {{hoeff.margen}} ({{hoeff.margen_pts}} puntos) para una configuración | n ≥ {{hoeff.m_margen}} instancias |
| Desviación estándar con p = {{hoeff.p_entregada}} y n = {{datos.n_busqueda}} | √(p(1 − p)/n) ≈ {{hoeff.de_entregada}} (±{{hoeff.de_entregada_pts}} puntos) |

*Nota.* Calculada por `scripts/informe/valores.py` con la Ecuación {{ec:hoeffding}}. La p de la última fila es la precisión en búsqueda de la configuración entregada (`resultados/fase7_entrega.json`).

Con {{datos.n_busqueda}} instancias solo se pueden separar con garantía diferencias grandes. Por eso las configuraciones se comparan siempre sobre las mismas instancias (comparación pareada, que reduce la varianza de la diferencia) y el resultado se reporta como la mejor configuración encontrada.

**Margen de entrega.** La configuración entregada solo se cambia si la nueva la supera en búsqueda por al menos {{hoeff.margen_pts}} puntos, con los mismos verificadores y las mismas instancias. Es una **regla práctica**, fijada antes de correr los experimentos de la Fase 7, para no cambiar la entrega por diferencias de una o dos instancias; **no es un criterio de significancia estadística**. {{hoeff.margen_pts}} puntos es menos que una desviación estándar de la precisión estimada (±{{hoeff.de_entregada_pts}} puntos en la Tabla {{tabla:hoeffding}}), así que superar el margen no demuestra que la nueva configuración sea mejor. La Sección 7.6 compara las dos configuraciones con la prueba pareada de McNemar. La cota supone que las instancias son una muestra independiente; las particiones del curso son fijas y curadas, así que es un modelo de la generalización, no una garantía sobre el conjunto privado.

## 2.5 Variante: Temperatura

El enunciado propone agregar la temperatura de generación como una decisión adicional, con el conjunto T = {{datos.temperaturas}} ({{datos.num_temperaturas}} niveles). El espacio pasa a ser

C′ = C × T,  |C′| = |T| · k^m = {{datos.C_temp}},  ({{ec:espacio_temp}})

lo que equivale a tratar la temperatura como una sexta ranura con |T| opciones. El tamaño de la entrada sigue siendo Θ(m·k + |T| + n). Con temperatura mayor que 0 la generación es aleatoria y e(c, i) depende de la semilla; la interfaz del oráculo del curso recibe una semilla y el proyecto usa siempre la misma, así que cada terna (configuración, temperatura, semilla) tiene un resultado determinista y queda en el caché. El enunciado da para este espacio un tamaño que no coincide con el catálogo del curso; la corrección está en el Apéndice D. Las Secciones 4.3 y 7.5 analizan esta variante en el algoritmo exacto y con el modelo real.
