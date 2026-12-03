# 3. NP-Dureza de la Parte 1

Este capítulo demuestra que la versión de decisión de la Parte 1, CONFIG-EXACTA (Sección 2.3), es NP-completa mediante una reducción polinomial desde 3-SAT, que es la que la guía de la primera entrega indica para el grupo ADAG1. Después deduce dos consecuencias para la versión de optimización: es NP-difícil, y ningún algoritmo polinomial puede garantizar una razón de aproximación mejor que 7/8, salvo que P = NP. Por último, analiza la reducción desde Cobertura Máxima que propone el enunciado, muestra qué le falta, la repara y compara las dos. El resultado se refiere solo a la Parte 1; la Parte 2 se analiza por complejidad de muestreo (Sección 2.4).

## 3.1 Problema Generalizado y Pertenencia a NP

Con m = {{datos.m}} y k = {{datos.k}} fijos, el espacio tiene {{datos.C}} configuraciones y la búsqueda exhaustiva cuesta |C|·n = O(n) consultas: es polinomial porque |C| es una constante. La dificultad aparece cuando el número de ranuras m forma parte de la entrada, porque entonces |C| = k^m crece exponencialmente con ella (Sección 2.2). En este capítulo m, los k_p y n son parte de la entrada, y el oráculo es cualquier función e(c, i) que se pueda calcular en tiempo polinomial a partir de una descripción dada.

Para la reducción basta con una subfamilia de casos, porque si un caso particular del problema es NP-difícil, el problema general también lo es. Se usa el **modelo disyuntivo**: cada instancia i trae un conjunto L_i de pares (p, a), que significan «poner la opción a en la ranura p», y pasa si la configuración contiene al menos uno de ellos:

e(c, i) = 1  ⟺  ∃ (p, a) ∈ L_i : c_p = a.  ({{ec:disyuntivo}})

Que la evaluación del benchmark sea todo o nada sobre las restricciones no impide usar este modelo. El problema general admite cualquier oráculo calculable en tiempo polinomial, y la Ecuación {{ec:disyuntivo}} es uno de ellos. Si el problema es difícil en esta subfamilia, lo es en general.

**Lema 3.1 (CONFIG-EXACTA está en NP).** El certificado es una configuración c, es decir, m índices, de tamaño O(m·log k). Para verificarlo se calcula Acc(c) recorriendo cada par de cada L_i, en O(Σ_i |L_i|) pasos, y se compara con t. La verificación es polinomial en el tamaño de la entrada. Con un oráculo general que se calcula en tiempo T_e por instancia, la verificación cuesta O(n·T_e), que también es polinomial. ∎

## 3.2 El Problema de Partida y la Transformación

**3-SAT.** Dada una fórmula φ en forma normal conjuntiva con variables x_1, …, x_v y cláusulas C_1, …, C_N, cada una con exactamente tres literales (una variable o su negación) sobre variables distintas, 3-SAT pregunta si existe una asignación de verdadero o falso a las variables que haga verdaderas todas las cláusulas. 3-SAT es NP-completo (Cook, 1971; Karp, 1972).

**Transformación.** Dada φ, se construye un caso de CONFIG-EXACTA:

1. una ranura por variable (m = v), con las opciones O_p = {0, 1}, donde 0 significa falso y 1 verdadero;
2. una instancia por cláusula (n = N);
3. para la cláusula C_j, el conjunto L_j contiene el par (p, 1) por cada literal x_p y el par (p, 0) por cada literal ¬x_p;
4. el umbral es t = 1, es decir, 100 % de precisión.

La construcción recorre cada variable y cada literal una vez: escribe 2v opciones y 3N pares, en Θ(v + N) pasos, que es polinomial en el tamaño de φ. Si se quiere respetar el formato del proyecto, con {{datos.k}} opciones por ranura, se agregan a cada ranura {{datos.k_relleno}} opciones de relleno que no aparecen en ningún L_j; ninguna instancia cambia de resultado y la prueba sigue igual.

La Tabla {{tabla:ejemplo_3sat}} muestra la transformación para φ = (x_1 ∨ ¬x_2 ∨ x_3) ∧ (¬x_1 ∨ x_2 ∨ x_3). La asignación x_3 = verdadero satisface φ, y cualquier configuración con c_3 = 1 hace pasar las dos instancias, con Acc = 1.

**Tabla {{tabla:ejemplo_3sat}}**
*Ejemplo de la Transformación desde 3-SAT*

| Instancia | Cláusula | Pares L_j que la hacen pasar |
|---|---|---|
| i_1 | x_1 ∨ ¬x_2 ∨ x_3 | (1, 1), (2, 0), (3, 1) |
| i_2 | ¬x_1 ∨ x_2 ∨ x_3 | (1, 0), (2, 1), (3, 1) |

*Nota.* La prueba `test_reduccion_formula_satisfacible_del_informe` (`pruebas/test_sintetico.py`) construye este caso con `desde_3sat` y comprueba que las configuraciones con Acc = 1 son exactamente las asignaciones que satisfacen φ.

## 3.3 Correctitud de la Reducción

**Lema 3.2 (cada instancia es su cláusula).** Para toda configuración c ∈ {0, 1}^v, sea σ_c la asignación σ_c(x_p) = verdadero si c_p = 1 y falso si c_p = 0. Entonces e(c, i_j) = 1 si y solo si σ_c satisface la cláusula C_j.

*Demostración.* e(c, i_j) = 1 si y solo si existe (p, a) ∈ L_j con c_p = a (Ecuación {{ec:disyuntivo}}). Por la construcción, (p, 1) ∈ L_j exactamente cuando x_p es un literal de C_j, y (p, 0) ∈ L_j exactamente cuando ¬x_p lo es. Si a = 1, c_p = 1 significa que σ_c hace verdadero a x_p; si a = 0, c_p = 0 significa que σ_c hace verdadero a ¬x_p. Luego la instancia pasa si y solo si algún literal de C_j es verdadero bajo σ_c, que es la definición de que σ_c satisface C_j. ∎

**Teorema 3.3 (correctitud).** φ es satisfacible si y solo si el caso construido tiene una configuración c con Acc(c) ≥ 1.

(⇒) Sea σ una asignación que satisface φ. Se define c_p = 1 si σ(x_p) es verdadero y c_p = 0 si es falso, de modo que σ_c = σ. Por el Lema 3.2, cada instancia pasa, porque σ satisface su cláusula; las N instancias pasan y Acc(c) = 1.

(⇐) Sea c con Acc(c) ≥ 1. Como Acc(c) ≤ 1, todas las instancias pasan. Por el Lema 3.2, σ_c satisface todas las cláusulas, así que φ es satisfacible. ∎

**Corolario 3.4.** CONFIG-EXACTA está en NP (Lema 3.1) y 3-SAT se reduce a ella en tiempo polinomial (Sección 3.2 y Teorema 3.3). Por lo tanto, CONFIG-EXACTA es **NP-completa**.

## 3.4 Optimización e Inaproximabilidad

**Corolario 3.5 (la optimización es NP-difícil).** Si existiera un algoritmo polinomial que encontrara c* = arg max Acc(c), bastaría calcular Acc(c*) y compararla con 1 para decidir 3-SAT en tiempo polinomial. Luego encontrar la configuración óptima con oráculo exacto es NP-difícil.

**Corolario 3.6 (la precisión es la fracción de cláusulas satisfechas).** Por el Lema 3.2, en esta familia Acc(c) es la fracción de cláusulas de φ que satisface σ_c, y max_c Acc(c) es el valor óptimo de MAX-E3-SAT (la versión de optimización de 3-SAT con exactamente tres literales por cláusula) dividido entre N.

**Inaproximabilidad.** Håstad (2001) demostró que, para todo ε > 0, ningún algoritmo de tiempo polinomial garantiza satisfacer al menos una fracción (7/8 + ε) del máximo de cláusulas satisfacibles de MAX-E3-SAT, salvo que P = NP. Por el Corolario 3.6, un algoritmo polinomial que garantizara Acc(c) ≥ (7/8 + ε)·max Acc en el problema de las configuraciones daría, con la asignación σ_c, esa misma garantía para MAX-E3-SAT. Por lo tanto, **ningún algoritmo polinomial garantiza una razón mejor que 7/8 en el problema de las configuraciones, salvo que P = NP**.

**Proposición 3.7 (7/8 en esperanza con una configuración aleatoria).** Si cada ranura toma la opción 0 o la 1 al azar, con probabilidad 1/2 y de forma independiente, la precisión **esperada** es exactamente 7/8.

*Demostración.* Una instancia i_j falla solo si la configuración no contiene ninguno de sus tres pares. Los tres pares están en ranuras distintas, porque la cláusula tiene tres variables distintas, y cada uno aparece con probabilidad 1/2, de forma independiente. Luego la instancia falla con probabilidad (1/2)³ = 1/8 y pasa con probabilidad 7/8. Por linealidad de la esperanza, E[Acc(c)] = (1/N)·Σ_j P(i_j pasa) = 7/8 ≥ 7/8·max Acc. ∎

La Proposición 3.7 es una afirmación **en esperanza** sobre una configuración aleatoria: una configuración concreta elegida así puede quedar por debajo de 7/8, y el resultado no da un algoritmo determinista que garantice 7/8 en cada ejecución. En particular, no se afirma que exista uno con el oráculo tratado como caja negra. Lo que sí muestra es que, en esta familia, la razón 7/8 se alcanza en esperanza, mientras que ninguna garantía polinomial mayor que 7/8 + ε es posible salvo P = NP; en ese sentido la cota de Håstad no se puede mejorar para esta familia. Hay casos donde el óptimo mismo es 7/8: con todas las cláusulas posibles sobre x_1, x_2, x_3 (una por cada combinación de signos), cada asignación falsifica exactamente una, y toda configuración tiene Acc = 7/8. Las pruebas `test_proposicion_configuracion_al_azar_da_siete_octavos_en_promedio` y `test_reduccion_formula_insatisfacible_da_siete_octavos` (`pruebas/test_sintetico.py`) comprueban las dos afirmaciones recorriendo todas las configuraciones.

**Alcance.** Estos resultados hablan de la familia general, en la que m crece. No dicen que el caso del curso sea difícil: con m = {{datos.m}} y k = {{datos.k}} fijos, la búsqueda exhaustiva es O(n), aunque en la práctica cueste unos {{tiempo.exhaustiva_dias}} días de GPU (Sección 2.2). Tampoco dicen que el oráculo real sea disyuntivo. Lo que establecen es que no existe un método eficiente con garantía de optimalidad, ni con una garantía de aproximación mejor que 7/8, para el problema en general. Eso justifica usar heurísticas sin garantía de optimalidad, reportar la **mejor configuración encontrada** y evaluarlas experimentalmente (Capítulos 5 a 7).

## 3.5 La Reducción desde Cobertura Máxima del Enunciado

El enunciado del proyecto (`docs/referencia/Proyecto_ADAG1.docx`, §4.4) pide demostrar la dificultad «mediante una reducción en tiempo polinomial desde Cobertura Máxima (Maximum Coverage)». Dado un universo U, una colección de subconjuntos y un entero, Cobertura Máxima pide elegir esa cantidad de subconjuntos de modo que su unión cubra el mayor número de elementos. El enunciado esboza así la reducción: «Mapeemos las reglas de formato de las n instancias como el universo de elementos a cubrir. Cada elección de instrucción dentro de las categorías del prompt actúa como un subconjunto de reglas que logra satisfacer. La selección óptima […] bajo un presupuesto restringido B es isomórfica a Cobertura Máxima».

### Qué Tiene de Correcto

El problema de partida es NP-difícil: con el umbral igual al tamaño del universo, su versión de decisión es Cobertura por Conjuntos, uno de los problemas NP-completos de Karp (1972), y Feige (1998) lo señala para Cobertura Máxima. La intuición también es buena: cada opción «resuelve» algo, y elegir bien es elegir opciones que juntas resuelvan mucho.

### Qué le Falta

1. **La dirección está invertida.** Para demostrar que el problema de las configuraciones es difícil hay que transformar cualquier caso de Cobertura Máxima en un caso de configuraciones. El texto hace lo contrario: describe el problema de las configuraciones como una cobertura, lo que, aun siendo correcto, solo diría que el problema de las configuraciones no es más difícil que Cobertura Máxima.
2. **No construye la transformación ni prueba las dos direcciones.** «Isomórfica» se afirma, no se demuestra.
3. **Cubrir reglas no es acertar instancias.** En Cobertura Máxima un elemento cuenta si algún conjunto elegido lo contiene; en el proyecto, una instancia cuenta solo si se cumplen todas sus reglas. Por ejemplo, con una sola ranura, si la instancia i_1 tiene las reglas {a, b, c}, i_2 la regla {d} e i_3 la regla {e}, la opción que cumple {a, b} cubre dos reglas y no hace pasar a ninguna instancia, mientras que la que cumple {d} cubre una regla y hace pasar a i_2. Maximizar las reglas cubiertas y maximizar la precisión eligen opciones distintas.
4. **Una opción por ranura.** Cobertura Máxima elige subconjuntos cualesquiera de la colección; una configuración elige exactamente una opción en cada ranura.
5. **Mezcla las dos partes.** El presupuesto B es un número de consultas (Parte 2); la cantidad de subconjuntos de Cobertura Máxima termina siendo, en la construcción correcta, el número de ranuras.
6. **No da la versión de decisión ni el umbral, ni prueba la pertenencia a NP.**

### La Construcción Reparada

Sea MAX-COBERTURA la versión de decisión: dados U = {1, …, u}, una colección (S_1, …, S_r) de subconjuntos de U y enteros q y t, ¿existen q subconjuntos distintos cuya unión tenga al menos t elementos? Sin pérdida de generalidad q ≤ r: si q ≥ r, basta tomar todos los conjuntos y la respuesta se decide en tiempo polinomial. La transformación es:

1. q ranuras (m = q), cada una con las r opciones «elegir S_1», …, «elegir S_r»;
2. una instancia por elemento (n = u), con L_e = {(p, j) : 1 ≤ p ≤ q, e ∈ S_j}, de modo que el elemento e pasa si alguna ranura elige un conjunto que lo contiene (modelo disyuntivo);
3. el umbral t′ = t/u.

Construirla toma Θ(q·(r + Σ_j |S_j|) + u) pasos, que es polinomial porque q ≤ r.

**Lema 3.8.** Para toda configuración c, Acc(c)·u = |S_{c_1} ∪ ⋯ ∪ S_{c_q}|.

*Demostración.* El elemento e pasa si y solo si existe p con (p, c_p) ∈ L_e, es decir, con e ∈ S_{c_p}, lo que equivale a que e esté en la unión. Sumando sobre los u elementos se obtiene el resultado. ∎

**Teorema 3.9.** Existen q conjuntos distintos que cubren al menos t elementos si y solo si existe una configuración con Acc(c) ≥ t/u.

(⇒) Se pone cada uno de los q conjuntos en una ranura; por el Lema 3.8, Acc(c)·u es el tamaño de su unión, que es al menos t.

(⇐) Sea J el conjunto de los índices distintos que aparecen en c; por el Lema 3.8, su unión tiene al menos t elementos. J puede tener menos de q índices, si c repite un conjunto; como q ≤ r, se completa J con índices cualesquiera hasta tener q distintos, y la unión solo puede crecer. ∎

**Corolario 3.10 (inaproximabilidad 1 − 1/e).** Por el Lema 3.8 y el Teorema 3.9, el óptimo de la construcción, multiplicado por u, es el óptimo de Cobertura Máxima, y de cualquier configuración se obtienen q conjuntos distintos con al menos la misma cobertura. Luego un algoritmo polinomial que garantizara Acc(c) ≥ (1 − 1/e + ε)·max Acc en el problema de las configuraciones aproximaría Cobertura Máxima dentro de esa razón. Feige (1998, Teorema 5.3) demostró que eso es imposible salvo que P = NP. En Cobertura Máxima el algoritmo voraz sí garantiza la razón 1 − 1/e (Feige, 1998, Proposición 5.1); esa garantía no se traslada al problema de las configuraciones, donde cada ranura elige un solo conjunto, y no se afirma aquí.

Las pruebas de `pruebas/test_reduccion_cobertura.py` comprueban el Lema 3.8 en todas las configuraciones de casos al azar, el Teorema 3.9 para todos los umbrales y la igualdad de los óptimos con la fuerza bruta y el Algoritmo 1. La derivación completa, con un ejemplo, está en `docs/derivaciones/reduccion_cobertura_maxima.md`.

### Comparación y Elección

La Tabla {{tabla:comparacion_reducciones}} compara las dos reducciones.

**Tabla {{tabla:comparacion_reducciones}}**
*Reducciones desde 3-SAT y desde Cobertura Máxima*

| | Desde 3-SAT | Desde Cobertura Máxima (reparada) |
|---|---|---|
| Ranuras m | v (una por variable) | q (una por conjunto elegido) |
| Opciones por ranura | 2 | r, crece con la entrada |
| Instancias n | N (una por cláusula) | u (una por elemento) |
| Ninguna garantía polinomial mayor que (salvo P = NP) | 7/8 + ε (Håstad, 2001) | 1 − 1/e + ε (Feige, 1998) |
| Razón que sí se alcanza | 7/8 en esperanza, con una configuración aleatoria (Proposición 3.7) | 1 − 1/e, con el voraz, en Cobertura Máxima (no se traslada a las configuraciones) |

Las dos cotas no se contradicen: valen para familias distintas. La de Feige es más fuerte, porque 1 − 1/e < 7/8 y descarta también las garantías entre esos dos valores, pero necesita que el número de opciones por ranura crezca con la entrada. La de 3-SAT vale ya con dos opciones por ranura, lo que la acerca más al catálogo del proyecto, que tiene pocas opciones por ranura.

El informe usa 3-SAT como reducción principal por tres razones. La primera es que la guía de la primera entrega la fija para el grupo: en `docs/referencia/Guia_Primera_Entrega_ADAG_2026B_Actualizada_Grupo1.pdf`, página 1, sección «4. En el mismo informe: demostración de NP-dureza», la fila de ADAG1 dice «Desde 3-SAT. La parte de consultas ruidosas se analiza por complejidad de muestreo.» La segunda es que funciona con dos opciones por ranura y su prueba es corta. La tercera es que su cota de 7/8 vale para la familia más cercana al proyecto. Se reporta una inconsistencia entre los dos documentos del curso: la columna de la guía se titula «Reducción indicada en el enunciado», pero el enunciado pide Cobertura Máxima y no menciona 3-SAT. La reducción desde Cobertura Máxima, reparada, queda como una segunda demostración válida, que muestra que la idea del enunciado era correcta y qué le faltaba.
