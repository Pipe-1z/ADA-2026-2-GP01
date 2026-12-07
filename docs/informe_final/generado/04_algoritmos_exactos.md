# 4. Algoritmos Exactos y Deducción de T(n)

Este capítulo analiza los dos algoritmos exactos de la Parte 1: la fuerza bruta, que sirve de referencia, y el Algoritmo 1, backtracking con poda por cota superior. Para cada uno deduce paso a paso su función de eficiencia, primero por conteo y después por recurrencia, y la expresa en notación asintótica en términos de m, k y n, porque el tamaño de la entrada es Θ(m·k + n) y |C| = k^m es el espacio derivado (Sección 2.2). Después demuestra que la cota del backtracking es admisible y que el algoritmo es correcto, mide cuánto poda frente al peor caso y extiende el análisis a la variante con la temperatura como sexta ranura. La comprobación experimental de las funciones de eficiencia, con tamaños crecientes, está en el Capítulo 6.

Se cuentan dos recursos por separado, porque su costo es muy distinto:

- **Q, consultas al oráculo.** Una consulta es evaluar una configuración sobre una instancia; con el modelo real cuesta segundos de GPU (Sección 2.3). Es la operación básica de todos los análisis.
- **K, cotas calculadas.** Es cómputo en CPU que no consulta al modelo; cada cota cuesta a lo sumo c·n operaciones elementales, con c constante cuando el número de restricciones y de interacciones por instancia está acotado.

## 4.1 Fuerza Bruta

La fuerza bruta recorre las configuraciones en orden lexicográfico de índices, evalúa cada una sobre las n instancias y conserva la de mayor precisión; ante un empate conserva la primera. Es correcta por definición: compara todas las configuraciones de C.

**Conteo.** El ciclo externo da una vuelta por configuración, |C| = k_1·k_2·…·k_m = k^m vueltas (principio multiplicativo). En cada vuelta se hacen n consultas y una comparación con la mejor. Luego

Q_FB(m, k, n) = Σ_{c ∈ C} n = n·k^m.  (10)

El número de consultas no depende de las respuestas del oráculo: el mejor y el peor caso coinciden, y por lo tanto Q_FB = Θ(n·k^m), que se abrevia Θ(n·|C|). Es lineal en n, pero exponencial en el número de ranuras m. Con el catálogo del curso son 3.276.800 consultas, y con el modelo de tiempo de la T4 cerca de 59 días de GPU (Sección 2.2). La fuerza bruta no calcula cotas (K = 0).

En el código (`src/oraculo_ada/algoritmos/fuerza_bruta.py`) recibe además el presupuesto B: antes de cada evaluación comprueba que su costo quepa en lo que queda y, si no cabe, se detiene y devuelve la mejor configuración evaluada hasta ese momento, que ya no es necesariamente la óptima (Capítulo 5).

## 4.2 Algoritmo 1: Backtracking con Poda por Cota Superior

### Árbol de Decisiones

Un nodo de nivel d, con 0 ≤ d ≤ m, es una asignación parcial σ = (σ_1, …, σ_d) de las primeras d ranuras. La raíz es la asignación vacía y las hojas, de nivel m, son las configuraciones completas. Cada nodo de nivel d < m tiene k hijos, uno por opción de la ranura d + 1. Por el principio multiplicativo, el nivel d tiene N_d = k^d nodos, y el árbol completo tiene

N = Σ_{d=0}^{m} k^d = (k^{m+1} − 1)/(k − 1)  (11)

nodos (serie geométrica, k ≥ 2), de los cuales k^m = |C| son hojas y (k^m − 1)/(k − 1) son internos. Se escribe c ⊒ σ cuando la configuración completa c extiende a σ, y P_σ = {1, …, d} es el conjunto de ranuras fijadas.

### Cota Superior

La cota se define sobre los dos modelos del oráculo sintético, el conjuntivo y el disyuntivo, con sus interacciones (Sección 2.3, Ecuaciones 5 y 6). Para una asignación parcial σ, una instancia está **viva** si todavía puede pasar con alguna configuración que extienda a σ:

- **Modelo conjuntivo.** Sea rotas(σ) la unión de las familias siempre rotas, las familias R(p, σ_p) que rompe cada opción fijada y las familias que rompen las interacciones cuyas dos opciones ya están fijadas en σ. La instancia i, con familias F_i, está viva si F_i ∩ rotas(σ) = ∅.
- **Modelo disyuntivo.** Sea anuladas(σ) el conjunto de instancias que anulan las interacciones cuyas dos opciones ya están fijadas en σ. La instancia i, con pares L_i, está viva si no está anulada y tiene algún par (p, a) ∈ L_i con la ranura p sin fijar o con σ_p = a.

La cota es UB(σ) = |vivas(σ)|/n.

**Lema 4.1 (monotonía).** Si τ extiende a σ, entonces vivas(τ) ⊆ vivas(σ).

*Demostración.* En el modelo conjuntivo, cada término de la unión que define rotas(σ) aparece también en rotas(τ): las opciones fijadas en σ siguen fijadas igual en τ, y una interacción con sus dos ranuras fijadas en σ también las tiene fijadas en τ. Luego rotas(σ) ⊆ rotas(τ), y si F_i no corta a rotas(τ), tampoco corta a rotas(σ). En el modelo disyuntivo, por el mismo argumento, anuladas(σ) ⊆ anuladas(τ). Sea (p, a) el par que hace viva a i en τ. Si p no está fijada en τ, tampoco lo está en σ, porque P_σ ⊆ P_τ. Si está fijada en τ con τ_p = a, o bien está fijada en σ, y entonces σ_p = τ_p = a, o bien no lo está. En todos los casos el mismo par hace viva a i en σ. ∎

**Lema 4.2 (la cota es admisible y exacta en las hojas).** Para toda asignación parcial σ y toda configuración c ⊒ σ, Acc(c) ≤ UB(σ). Además, si c es completa, UB(c) = Acc(c).

*Demostración.* Si c es completa, todas las ranuras están fijadas. En el modelo conjuntivo, rotas(c) es el conjunto de familias que c rompe, y una instancia está viva si y solo si pasa. En el disyuntivo no queda ninguna ranura sin fijar, así que una instancia está viva si y solo si no está anulada y alguno de sus pares se cumple, es decir, si y solo si pasa. Luego UB(c) = Acc(c). Si c ⊒ σ, por el Lema 4.1 las instancias que pasan con c, que son vivas(c), están contenidas en vivas(σ); al dividir entre n, Acc(c) ≤ UB(σ). ∎

La admisibilidad se apoya solo en la monotonía: fijar más ranuras nunca hace pasar una instancia que ya no podía pasar, porque las interacciones del generador solo rompen. En la familia de la reducción desde 3-SAT, UB(σ) es la fracción de cláusulas que la asignación parcial todavía no ha falsificado.

### Algoritmo

```
BACKTRACKING(oráculo):
  mejor ← −1; mejor_c ← nulo
  pila ← [(raíz, 1)]                       # (asignación parcial, cota del padre)
  mientras la pila no esté vacía:
    (σ, u) ← sacar(pila)
    si σ es una hoja:
      si u ≤ mejor: descartar σ; continuar
      p ← Acc(σ) consultando las n instancias        # n consultas
      si p > mejor: mejor ← p; mejor_c ← σ
      continuar
    b ← UB(σ)                                         # una cota, sin consultas
    si b ≤ mejor: descartar el subárbol de σ; continuar
    para cada opción a de la ranura d + 1, del índice mayor al menor:
      meter(pila, (σ·a, b))                           # sale primero el índice menor
  devolver mejor_c, mejor
```

Con este orden, las hojas que no se descartan se visitan en orden lexicográfico y la mejor solo cambia con una mejora estricta, así que el algoritmo devuelve la misma configuración que la fuerza bruta. La variante «por cota» (`orden_hijos = "cota"`) saca primero el hijo de mayor cota: encuentra antes una solución buena y poda más, pero devuelve alguna configuración óptima, no necesariamente la primera. Como la fuerza bruta, el código recibe el presupuesto B y lo comprueba antes de evaluar cada hoja.

### Correctitud por Invariante de Ciclo

Sea V el conjunto de configuraciones ya **resueltas**: las hojas evaluadas, las descartadas y las de los subárboles descartados. Al comienzo de cada iteración del ciclo se cumplen cuatro propiedades:

- **(I1) Partición.** C es la unión disjunta de V y de las hojas de cada σ que está en la pila.
- **(I2) Mejor.** mejor es la mayor precisión entre las hojas evaluadas (−1 si no hay ninguna), y `mejor_c` es una hoja evaluada que la alcanza.
- **(I3) Nada resuelto supera a la mejor.** Para toda c ∈ V, Acc(c) ≤ mejor.
- **(I4) La cota guardada es válida.** Para cada (σ, u) de la pila y toda c ⊒ σ, Acc(c) ≤ u.

**Inicialización.** La pila solo tiene (raíz, 1) y V = ∅. Las hojas de la raíz son todo C, no hay hojas resueltas y Acc(c) ≤ 1 para toda c.

**Mantenimiento.** Se saca (σ, u) y hay cuatro casos.

1. *Hoja descartada* (u ≤ mejor). Por (I4), Acc(σ) ≤ u ≤ mejor; σ pasa a V y (I3) se conserva.
2. *Hoja evaluada.* Si p = Acc(σ) supera a mejor, se actualiza. Las configuraciones que ya estaban en V cumplían Acc ≤ mejor anterior ≤ mejor nuevo, y σ cumple Acc(σ) = p ≤ mejor nuevo; σ pasa a V y se conservan (I2) y (I3).
3. *Nodo interno descartado* (UB(σ) ≤ mejor). Por el Lema 4.2, toda c ⊒ σ cumple Acc(c) ≤ UB(σ) ≤ mejor; todas sus hojas pasan a V y se conserva (I3).
4. *Nodo interno expandido.* Sus hijos entran a la pila con u = UB(σ). Las hojas de σ son la unión disjunta de las hojas de sus hijos, y toda c que extiende a un hijo también extiende a σ, así que Acc(c) ≤ UB(σ) por el Lema 4.2: se conservan (I1) y (I4).

**Terminación.** Cada nodo entra a la pila a lo sumo una vez, porque solo lo mete su padre, y en cada iteración sale uno. El árbol tiene N nodos, así que el ciclo termina tras a lo sumo N iteraciones. Al terminar la pila está vacía; por (I1), V = C; por (I3), Acc(c) ≤ mejor para toda c ∈ C; y por (I2), mejor = Acc(`mejor_c`).

**Teorema 4.3 (correctitud).** El Algoritmo 1 devuelve una configuración de precisión máxima: la poda nunca descarta el óptimo. ∎

### Función de Eficiencia por Conteo

**Peor caso, ninguna poda.** Se visitan todos los nodos. Solo las hojas consultan, n consultas cada una, y cada nodo interno calcula una cota:

Q_peor(m, k, n) = n·k^m,  K_peor(m, k, n) = (k^m − 1)/(k − 1) cotas, de costo c·n cada una.  (12)

Sumar los dos recursos mezcla segundos de GPU con nanosegundos de CPU, así que la suma solo sirve como cota de orden:

T(m, k, n) = n·k^m + c·n·(k^m − 1)/(k − 1).  (13)

### Función de Eficiencia por Recurrencia

Sea T_d el costo de recorrer completo un subárbol cuya raíz está en el nivel d. Una hoja cuesta sus n consultas; un nodo interno cuesta su cota más el recorrido de sus k hijos:

T_m = n,  T_d = c·n + k·T_{d+1}  (0 ≤ d < m).  (14)

Desplegando la recurrencia desde la raíz:

T_0 = c·n + k·(c·n + k·T_2) = c·n·(1 + k) + k²·T_2 = … = c·n·(1 + k + … + k^{m−1}) + k^m·n = n·k^m + c·n·(k^m − 1)/(k − 1),

que es la misma expresión de la Ecuación 13.

### Notación Asintótica

Con la definición de Θ para dos variables de las diapositivas del curso (existen constantes c_1, c_2 > 0 y umbrales a partir de los cuales c_1·g ≤ T ≤ c_2·g) y g(m, k, n) = n·k^m:

- **Cota inferior.** T ≥ n·k^m, con c_1 = 1.
- **Cota superior.** (k^m − 1)/(k − 1) ≤ k^m cuando k ≥ 2, así que T ≤ n·k^m + c·n·k^m = (1 + c)·n·k^m, con c_2 = 1 + c.
- Las dos desigualdades valen para todo m ≥ 1 y n ≥ 1.

**Teorema 4.4 (peor caso).** En el peor caso, T(m, k, n) = Θ(n·k^m) = Θ(n·|C|). Por recurso, Q_peor = n·|C|, exactamente igual que la fuerza bruta, y K_peor = Θ(n·|C|/k).

**El peor caso ocurre.** El generador `generar_peor_caso_backtracking(m, k, n)` pone un solo par por instancia, siempre en la última ranura: la instancia i pasa si la última ranura vale i mod k. En cualquier nodo interno la última ranura está sin fijar, así que todas las instancias están vivas y UB = 1; pero ninguna configuración resuelve más de ⌈n/k⌉ instancias, y con k ≥ 2 y n ≥ 2 la mejor precisión es menor que 1. Ningún nodo se poda. Con el tamaño del proyecto, el algoritmo exploró los 37.449 nodos del árbol: 32.768 hojas con 3.276.800 consultas y 4.681 cotas, el valor exacto de las Ecuaciones 11 y 12.

**Mejor caso.** Si la primera hoja visitada alcanza la cota de la raíz, por ejemplo Acc = 1 cuando UB(raíz) = 1, el resto del árbol se descarta al sacarlo de la pila. Se exploran 1 + m·k nodos, se calculan 1 + (m − 1)·k cotas y se evalúa una sola hoja: Q_mejor = n y T_mejor = Θ(n·m·k).

Como el mejor caso, Θ(n·m·k), y el peor, Θ(n·k^m), no son del mismo orden, el tiempo del Algoritmo 1 es **O(n·|C|)** y **Ω(n·m·k)**, y no existe una sola función f con T = Θ(f) para todas las entradas. Las pruebas `test_peor_caso_construido_no_poda_nada` y `test_mejor_caso_la_primera_hoja_es_optima` (`pruebas/test_backtracking.py`) comprueban los dos casos extremos.

**Relación con la NP-dureza.** El peor caso exponencial no es un defecto de este algoritmo en particular. CONFIG-EXACTA es NP-completa (Corolario 3.4), así que, salvo que P = NP, ningún algoritmo exacto resuelve todos los casos en tiempo polinomial en m. La poda ayuda en casos concretos, pero no cambia la cota del peor caso.

### Modelo de Información

La cota usa la estructura del caso: qué familias rompe cada opción en el modelo conjuntivo, o qué pares satisfacen cada instancia en el disyuntivo. Es la información que da la reducción desde 3-SAT, y por eso el Algoritmo 1 es el algoritmo exacto de la Parte 1. En las hojas consulta al oráculo aunque, por el Lema 4.2, la cota ya coincide con la precisión: así su costo en consultas es el del problema que cuenta el enunciado, O(|C|·n), y se puede comparar con el de los demás algoritmos.

Con el modelo real esa estructura no se conoce. El oráculo del curso solo informa, para cada instancia fallida, la primera restricción violada. Un modelo de rupturas estimado desde las trazas costaría consultas, podría ocultar familias rotas detrás de la primera y no tendría en cuenta las interacciones entre ranuras, que sí existen (Sección 5.3). Una cota construida así no sería admisible y el algoritmo dejaría de ser exacto. Por eso el óptimo exacto con el modelo real se calcula por fuerza bruta en un subespacio pequeño (Sección 7.4).

### Medición de la Poda

El script `scripts/fase3_backtracking.py` corrió el Algoritmo 1 con los dos órdenes de hijos en 356 casos sintéticos (712 corridas) y comparó cada resultado con la fuerza bruta: el óptimo coincidió en todas, porque el script se detiene si alguna difiere. La Tabla 6 resume la fracción de hojas evaluadas frente al peor caso, que es también la fracción de consultas, porque cada hoja cuesta n consultas.

**Tabla 6**
*Fracción de Hojas Evaluadas por el Algoritmo 1 Frente al Peor Caso*

| Familia de casos | Casos | Hojas del peor caso | Orden por índice | Orden por cota |
|---|---|---|---|---|
| Peor caso construido | 1 | 32.768 | 100,00 % [100,00 %; 100,00 %] | 100,00 % [100,00 %; 100,00 %] |
| Calibrado 24 % | 30 | 32.768 | 0,11 % [0,018 %; 0,20 %] | 0,017 % [0,0031 %; 0,024 %] |
| Calibrado 28 % | 25 | 32.768 | 0,26 % [0,012 %; 0,73 %] | 0,0092 % [0,0061 %; 0,024 %] |
| Conjuntivo, toda opción rompe alguna familia | 30 | 32.768 | 0,55 % [0,024 %; 1,90 %] | 0,24 % [0,0031 %; 0,75 %] |
| Disyuntivo aleatorio | 30 | 32.768 | 99,99 % [99,90 %; 100,00 %] | 99,99 % [99,90 %; 100,00 %] |
| 3-SAT, v = 10, razón 4,26 | 10 | 1.024 | 2,60 % [0,20 %; 7,42 %] | 1,53 % [0,098 %; 4,10 %] |
| 3-SAT, v = 12, razón 4,26 | 10 | 4.096 | 0,64 % [0,20 %; 1,98 %] | 0,48 % [0,073 %; 1,83 %] |
| 3-SAT, v = 14, razón 4,26 | 10 | 16.384 | 0,18 % [0,061 %; 0,59 %] | 0,13 % [0,031 %; 0,48 %] |
| 3-SAT, v = 16, razón 4,26 | 10 | 65.536 | 0,095 % [0,020 %; 0,33 %] | 0,073 % [0,012 %; 0,24 %] |

*Nota.* Media de la fracción de hojas evaluadas y, entre corchetes, mínimo y máximo sobre los casos. La fracción de consultas es la misma, porque cada hoja cuesta n consultas. Las familias calibradas reproducen la precisión inicial y la mejor encontrada en el benchmark (Sección 5.8), con óptimos de 24 % y 28 %. Fuente: `resultados/fase3_backtracking.json`.

La tabla muestra tres situaciones:

- **El peor caso construido** no poda nada, como predice el análisis.
- **Los casos conjuntivos**, incluidos los calibrados, podan casi todo el árbol. En el calibrado de 24 %, el orden por índice evalúa el 0,11 % de las hojas y el orden por cota el 0,017 %. Una sola opción que rompe una familia frecuente deja muertas muchas instancias desde los primeros niveles, y la cota cae por debajo de la mejor ya encontrada.
- **El disyuntivo aleatorio** casi no poda (99,99 % de las hojas). Su óptimo ronda el 50 %, pero mientras quede alguna ranura sin fijar casi todas las instancias tienen un par disponible, así que la cota de los nodos internos sigue cerca de 1 y no baja de la mejor hasta el último nivel. Es la misma familia de la reducción, en la que el problema es NP-difícil.

En las fórmulas de 3-SAT con razón cláusulas/variables 4,26, la fracción de hojas evaluadas baja de 2,60 % con 10 variables a 0,095 % con 16, porque al haber más cláusulas una asignación parcial falsifica antes alguna. La fracción baja, pero el número de hojas evaluadas sigue creciendo con el tamaño del espacio, y en el peor caso el crecimiento es el de la Ecuación 12. El Capítulo 6 mide Q y K para tamaños crecientes y los compara con estas funciones.

## 4.3 La Temperatura como Sexta Ranura

Esta sección es una referencia adicional, separada de las tres piezas de la Sección 5.1: en ellas la temperatura es la variante de Successive Halving (Sección 5.9). Aquí se analiza qué le pasa al algoritmo exacto con la temperatura de generación, con |T| = 3 niveles {0,0; 0,3; 0,7}. El espacio pasa a ser C′ = C × T, con |C′| = |T|·k^m = 98.304 configuraciones (Sección 2.5). Para los algoritmos exactos, la temperatura se trata como una ranura más, con |T| opciones.

**Supuesto.** La temperatura ocupa el **último** nivel del árbol del backtracking: se decide después de las m ranuras del catálogo. Así está implementada la variante y así se midió. El número de hojas no depende de esa posición, pero el de cotas sí, como se muestra al final de esta sección.

**Fuerza bruta.** Por el mismo conteo de la Sección 4.1, Q = n·|T|·k^m = Θ(n·|C′|).

**Backtracking.** Con el supuesto anterior, el árbol tiene m + 1 niveles de decisión: los m primeros con k hijos por nodo y el último con |T|. Sus hojas son |T|·k^m y sus nodos internos, los de niveles 0 a m, son Σ_{d=0}^{m} k^d. En el peor caso:

Q′_peor = n·|T|·k^m,  K′_peor = Σ_{d=0}^{m} k^d = (k^{m+1} − 1)/(k − 1) cotas.  (15)

Con la temperatura en el último nivel, el número de cotas no depende de |T|, porque esa capa la forman las hojas, que no calculan cota. La cota del sintético sobre el espacio con k opciones en la última ranura sigue siendo admisible en el espacio restringido a |T| opciones, porque es una cota sobre un conjunto mayor; por eso el Lema 4.1, el Lema 4.2 y el Teorema 4.3 valen sin cambios.

**Medición.** El experimento `scripts/fase7_variantes_sinteticas.py`, con su plan escrito antes de correr (`resultados/fase7_variantes_sinteticas_plan_2.json`), verificó las dos fórmulas de dos maneras:

- **Peor caso construido**, en 16 corridas que varían k, n y |T| por separado: Q y K coincidieron exactamente con la Ecuación 15 en todas. Con k de 3 a 7, la pendiente de log Q frente a log k es 5,00, igual a m, como corresponde a Q ∝ k^m (Figura 1).
- **Casos disyuntivos aleatorios con interacciones**, en 90 corridas (30 semillas por cada |T|): el óptimo del backtracking coincidió con el de la fuerza bruta en todas. La Tabla 7 muestra cuánto del espacio evaluó.

**Tabla 7**
*Backtracking con la Temperatura como Sexta Ranura en Casos Disyuntivos Aleatorios*

| \|T\| | Hojas del peor caso | Corridas | Fracción de hojas evaluadas | Óptimo igual a la fuerza bruta |
|---|---|---|---|---|
| 1 | 1.024 | 30 | 62,1 % [30,6 %; 94,1 %] | 30 de 30 |
| 2 | 2.048 | 30 | 53,3 % [10,2 %; 89,1 %] | 30 de 30 |
| 3 | 3.072 | 30 | 46,2 % [10,2 %; 86,7 %] | 30 de 30 |

*Nota.* Media de la fracción de hojas evaluadas y, entre corchetes, mínimo y máximo sobre las semillas. Fuente: `resultados/fase7_variantes_sinteticas.json`.

**Figura 1**
*Consultas y Tiempo de CPU del Backtracking con la Temperatura como Sexta Ranura, Frente a la Teoría*

![Consultas y tiempo de CPU del backtracking con temperatura](../../../figuras/fase7_backtracking_temperatura.png)

*Nota.* Peor caso construido, variando k, n y |T| por separado. Fila superior: consultas Q, con la curva teórica n·|T|·k^m de la Ecuación 15 sin escalar. Fila inferior: tiempo de CPU del oráculo sintético, que no es tiempo de GPU, con la misma función multiplicada por una constante ajustada; con los tamaños más pequeños pesa el costo fijo de cada corrida. Fuente: `resultados/fase7_variantes_sinteticas.json`.

Con más niveles de temperatura la fracción evaluada baja, porque el espacio crece en un factor |T| mientras que la poda de los primeros niveles es la misma. El número absoluto de hojas evaluadas, en cambio, puede crecer, y en el peor caso crece en proporción a |T|: agregar la temperatura multiplica por 3 el costo exhaustivo en consultas.

**Si la temperatura estuviera en otro nivel.** Sea q, con 1 ≤ q ≤ m + 1, la posición de la temperatura entre las m + 1 decisiones. El nivel d tiene k^d nodos si d < q y |T|·k^{d−1} si d ≥ q, así que las hojas siguen siendo |T|·k^m (y Q′_peor no cambia), pero las cotas son

K′_peor(q) = Σ_{d=0}^{q−1} k^d + |T|·Σ_{d=q}^{m} k^{d−1} = (k^q − 1)/(k − 1) + |T|·(k^m − k^{q−1})/(k − 1).  (16)

Con q = m + 1 el segundo término se anula y se recupera la Ecuación 15. Para cualquier otra posición, K′_peor(q) − K′_peor(m + 1) = (|T| − k)·(k^m − k^{q−1})/(k − 1): el número de cotas pasa a depender de |T|, y es menor al poner la temperatura al final siempre que |T| < k, como en el proyecto. El orden asintótico no cambia, porque las dos expresiones son Θ(n·|C′|) en el peor caso, y la correctitud tampoco: el Lema 4.1 y el Lema 4.2 valen con cualquier orden de las ranuras. Lo que sí puede cambiar es la poda en los casos concretos, porque el orden decide qué ranuras están fijadas cuando se calcula cada cota; las fracciones medidas en la Tabla 7 valen solo para la temperatura al final. La prueba `test_cotas_con_la_temperatura_en_cualquier_nivel` (`pruebas/test_backtracking.py`) comprueba la Ecuación 16 contra el conteo de nodos por nivel del código para todas las posiciones.
