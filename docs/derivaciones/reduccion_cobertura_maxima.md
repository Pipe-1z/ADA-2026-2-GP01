# Reducción desde Cobertura Máxima: análisis de la del enunciado y construcción reparada

Derivación para el informe final (Fase 8, §3.5). Código: `desde_cobertura_maxima` en `src/oraculo_ada/oraculos/sintetico.py`. Pruebas: `pruebas/test_reduccion_cobertura.py`. La reducción principal del informe sigue siendo la de 3-SAT (§§3.1–3.4), por la razón que se da en la Sección 6.

**Notación.** Para no confundir las letras:
- en el proyecto, m es el número de ranuras, k_p el número de opciones de la ranura p y n el número de instancias;
- en Cobertura Máxima, el número de conjuntos que se eligen (la «k» del enunciado) se llama **q**, el universo U tiene u = |U| elementos y la colección tiene r conjuntos.

## 1. Lo que dice el enunciado

`docs/referencia/Proyecto_ADAG1.docx`, §4.4 «Reducción Formal», texto literal:

> Se pide demostrar la dificultad computacional del problema mediante una reducción en tiempo polinomial desde Cobertura Máxima (Maximum Coverage):
>
> Definición de Cobertura Máxima: Dado un universo de elementos U, una colección de subconjuntos S y un entero k, seleccionar k subconjuntos que maximicen el número de elementos cubiertos en su unión.
>
> Reducción: Mapeemos las reglas de formato de las n instancias como el universo de elementos a cubrir. Cada elección de instrucción dentro de las categorías del prompt actúa como un subconjunto de reglas que logra satisfacer. La selección óptima de decisiones instruccionales que maximice la precisión conjunta (instancias con 100% de reglas cumplidas) bajo un presupuesto restringido B es isomórfica a Cobertura Máxima. Dado que Cobertura Máxima es NP-difícil, la optimización de configuraciones de prompt bajo presupuesto de consultas es NP-difícil.

## 2. Qué tiene de correcto

- **El problema de partida es NP-difícil.** La versión de decisión de Cobertura Máxima con t = u es Cobertura por Conjuntos (*Set Covering*), uno de los problemas NP-completos de Karp (1972). Feige (1998, p. 634) lo dice explícitamente: «Both these problems are NP-hard».
- **La intuición es buena.** Cada opción de una ranura «resuelve» un conjunto de cosas, y elegir bien es elegir conjuntos que juntos resuelvan mucho. La construcción de la Sección 4 conserva esa idea; lo que cambia es qué se cubre (instancias, no reglas) y cómo se eligen los conjuntos (una opción por ranura).

## 3. Qué le falta o lo confunde

1. **La dirección está invertida.** Para demostrar que el problema de las configuraciones es difícil hay que transformar **cualquier** caso de Cobertura Máxima en un caso del problema de las configuraciones (Cobertura Máxima ≤_p CONFIG-EXACTA). El texto hace lo contrario: toma el problema de las configuraciones («las reglas de formato de las n instancias») y lo describe como una cobertura. Eso, aunque fuera correcto, solo diría que el problema de las configuraciones **no es más difícil** que Cobertura Máxima, que no es lo que se quiere demostrar.
2. **No construye la transformación ni prueba las dos direcciones.** «Isomórfica» se afirma, no se demuestra. Una reducción necesita la función que construye el caso, la prueba de que es polinomial y la prueba de que las respuestas coinciden en los dos sentidos (si y solo si).
3. **Conjunción frente a disyunción.** En Cobertura Máxima un elemento cuenta si **algún** conjunto elegido lo contiene. En el proyecto una instancia cuenta solo si se cumplen **todas** sus reglas. Si el universo son las reglas, la precisión no es el número de elementos cubiertos, y los dos objetivos pueden tener óptimos distintos.
   - Ejemplo, con una ranura: i₁ tiene las reglas {a, b, c}, i₂ la regla {d} e i₃ la regla {e}. La opción A cumple {a, b} y la opción B cumple {d}.
   - A cubre 2 reglas y ninguna instancia pasa (precisión 0). B cubre 1 regla y pasa i₂ (precisión 1/3).
   - Maximizar las reglas cubiertas elige A; maximizar la precisión elige B.
4. **Una opción por ranura.** Cobertura Máxima elige q conjuntos cualesquiera de la colección. Una configuración elige **exactamente una** opción en cada ranura. Falta el mecanismo que traduce lo uno en lo otro (Sección 4: q ranuras, todas con la colección completa como opciones).
5. **Mezcla la Parte 1 con la Parte 2.** El «presupuesto restringido B» del proyecto es un número de consultas al modelo (Parte 2). La k de Cobertura Máxima es un número de conjuntos elegidos. Son cosas distintas: en la construcción de la Sección 4 la q de Cobertura Máxima se convierte en el **número de ranuras** m, no en B. La dificultad que se demuestra es la de la Parte 1 (oráculo exacto, sin presupuesto).
6. **No da la versión de decisión ni el umbral, ni prueba la pertenencia a NP.** NP-completitud es una propiedad de problemas de decisión. Hace falta la pregunta «¿existe c con Acc(c) ≥ t?» y su umbral t.

## 4. Construcción reparada

### 4.1 Los dos problemas

**MAX-COBERTURA (decisión).** Entrada: un universo U = {1, …, u}, una colección 𝒮 = (S₁, …, S_r) de subconjuntos de U y enteros q ≥ 1 y t ≥ 0. Pregunta: ¿existen q conjuntos distintos de 𝒮 cuya unión tenga al menos t elementos? Tamaño de la entrada: Θ(u + r + Σ_j |S_j|).

Es NP-completa: está en NP (el certificado son los q índices y la unión se cuenta en tiempo polinomial) y, con t = u, es Cobertura por Conjuntos (Karp, 1972).

**Sin pérdida de generalidad, q ≤ r.** Si q ≥ r, la mejor elección es tomar todos los conjuntos y la respuesta es «sí» si y solo si |S₁ ∪ … ∪ S_r| ≥ t, que se decide en tiempo polinomial; la reducción devuelve entonces un caso fijo de CONFIG-EXACTA con esa misma respuesta (por ejemplo, una ranura, una opción y una instancia que pasa, con umbral 1 para «sí» y 2 para «no»).

**CONFIG-EXACTA.** La misma versión de decisión del informe (§2.3): dadas las ranuras con sus opciones, las instancias, el oráculo e y un umbral t′, ¿existe una configuración c con Acc(c) ≥ t′? Como en la reducción desde 3-SAT, basta con la subfamilia de oráculos **disyuntivos**: cada instancia i trae un conjunto L_i de pares (p, a) y pasa si la configuración contiene al menos uno:

  e(c, i) = 1  ⟺  ∃ (p, a) ∈ L_i : c_p = a.

Si un caso particular del problema es NP-difícil, el problema general también lo es.

### 4.2 La transformación

Dado (U, 𝒮, q, t) con q ≤ r:

1. **Ranuras:** m = q, una por cada conjunto que se elige.
2. **Opciones:** cada ranura tiene las r opciones {1, …, r}; la opción j significa «elegir S_j». Por eso k_p = r.
3. **Instancias:** una por elemento, n = u. La instancia i_e del elemento e tiene

  L_e = {(p, j) : 1 ≤ p ≤ q, e ∈ S_j},

  es decir, pasa si alguna ranura elige un conjunto que contiene a e. Si e no está en ningún conjunto, L_e = ∅ y la instancia no pasa nunca.
4. **Umbral:** t′ = t/u.

### 4.3 Ejemplo

U = {1, 2, 3, 4, 5}, S₁ = {1, 2, 3}, S₂ = {3, 4}, S₃ = {4, 5}, q = 2. Se crean 2 ranuras con 3 opciones y 5 instancias:

| Instancia | Elemento | L_e |
|---|---|---|
| i₁ | 1 | (1, 1), (2, 1) |
| i₂ | 2 | (1, 1), (2, 1) |
| i₃ | 3 | (1, 1), (1, 2), (2, 1), (2, 2) |
| i₄ | 4 | (1, 2), (1, 3), (2, 2), (2, 3) |
| i₅ | 5 | (1, 3), (2, 3) |

- c = (1, 3) elige S₁ y S₃, que cubren los 5 elementos: Acc = 1.
- c = (1, 1) repite S₁ y cubre {1, 2, 3}: Acc = 3/5.
- La prueba `test_ejemplo_del_documento` comprueba los dos valores y que el óptimo es 1.

### 4.4 Lema 1 (la precisión cuenta la cobertura)

**Enunciado.** Para toda configuración c = (c₁, …, c_q),

  Acc(c) · u = |S_{c₁} ∪ … ∪ S_{c_q}|.

**Demostración.** Para cada elemento e:

  e(c, i_e) = 1  ⟺  ∃ (p, j) ∈ L_e con c_p = j  ⟺  ∃ p con e ∈ S_{c_p}  ⟺  e ∈ S_{c₁} ∪ … ∪ S_{c_q}.

- La primera equivalencia es la definición del oráculo disyuntivo.
- La segunda es la definición de L_e: (p, c_p) ∈ L_e exactamente cuando e ∈ S_{c_p}.

Sumando sobre los u elementos, el número de instancias que pasan es el tamaño de la unión, y Acc(c) es ese número dividido entre n = u. ∎

Vale también cuando c repite un conjunto (c_p = c_q con p ≠ q): la unión simplemente tiene menos conjuntos distintos. Lo comprueba `test_lema1_precision_por_u_es_la_cobertura` para todas las configuraciones de 5 casos al azar.

### 4.5 Lema 2 (la transformación es polinomial)

Se cuentan las operaciones de la construcción:

1. Catálogo: q ranuras con r opciones, q·r entradas.
2. Instancias: para cada ranura p y cada conjunto S_j, se agrega (p, j) a L_e por cada e ∈ S_j. Son q·Σ_j |S_j| pares en total (`test_elemento_sin_conjunto_nunca_pasa_y_tamano_de_la_construccion`).
3. Listas vacías para los u elementos y el umbral t′: u + 1 operaciones.

Total: Θ(q·(r + Σ_j |S_j|) + u). Como q ≤ r, es O(r·(r + Σ_j |S_j|) + u), un polinomio de grado 2 en el tamaño de la entrada Θ(u + r + Σ_j |S_j|). ∎

### 4.6 Teorema 1 (correctitud: las dos direcciones)

**Enunciado.** (U, 𝒮, q, t) es un caso «sí» de MAX-COBERTURA si y solo si existe una configuración c con Acc(c) ≥ t′ = t/u.

**(⇒)** Sean S_{j₁}, …, S_{j_q} distintos con |S_{j₁} ∪ … ∪ S_{j_q}| ≥ t. Se define c_p = j_p para p = 1, …, q. Por el Lema 1, Acc(c)·u es el tamaño de esa unión, que es al menos t; luego Acc(c) ≥ t/u.

**(⇐)** Sea c con Acc(c) ≥ t/u, y sea J = {c₁, …, c_q} el conjunto de índices **distintos** que aparecen en c.
- Por el Lema 1, |∪_{j∈J} S_j| = Acc(c)·u ≥ t.
- J tiene a lo sumo q elementos (tiene menos si c repite opciones). Como q ≤ r, se puede completar J con q − |J| índices más, distintos y elegidos de cualquier forma, hasta tener un conjunto J′ ⊇ J de exactamente q índices distintos.
- La unión solo puede crecer al agregar conjuntos: |∪_{j∈J′} S_j| ≥ |∪_{j∈J} S_j| ≥ t.

Luego J′ es una elección de q conjuntos distintos que cubre al menos t elementos. ∎

`test_si_y_solo_si_para_todo_umbral` comprueba la equivalencia para todo t de 0 a u en 5 casos; `test_direccion_inversa_con_repeticiones_se_completa`, el paso de completar J.

### 4.7 Consecuencias

**Corolario 1 (NP-completitud por un segundo camino).** CONFIG-EXACTA está en NP (informe, §3.1) y, por los Lemas 1 y 2 y el Teorema 1, MAX-COBERTURA ≤_p CONFIG-EXACTA. Luego CONFIG-EXACTA es NP-completa, el mismo resultado que con 3-SAT.

**Corolario 2 (los óptimos coinciden).** max_c Acc(c) · u = OPT_MC, donde OPT_MC es la mayor cobertura con q conjuntos distintos.
- (≥) Toda elección de q conjuntos distintos es una configuración, y por el Lema 1 tiene la misma cobertura.
- (≤) Toda configuración se completa, como en (⇐), a q conjuntos distintos con al menos la misma cobertura.

Lo comprueban la fuerza bruta y el Algoritmo 1 (backtracking) en `test_teorema_optimos_iguales`.

**Corolario 3 (inaproximabilidad 1 − 1/e).** Si q forma parte de la entrada (y con ella el número de ranuras m y el número de opciones k_p = r), ningún algoritmo de tiempo polinomial garantiza Acc(c) ≥ (1 − 1/e + ε)·max Acc para algún ε > 0, salvo que P = NP.

*Demostración.* Supóngase que A es un algoritmo polinomial con esa garantía. Dado un caso de Cobertura Máxima:
1. se construye el caso de la Sección 4.2 (polinomial, Lema 2);
2. se corre A y se obtiene c con Acc(c) ≥ (1 − 1/e + ε)·max Acc;
3. se completa c a q conjuntos distintos J′, como en (⇐).

Por el Lema 1 y el Corolario 2, la cobertura de J′ es al menos Acc(c)·u ≥ (1 − 1/e + ε)·OPT_MC. Eso aproximaría Cobertura Máxima en tiempo polinomial dentro de la razón 1 − 1/e + ε, y por el Teorema 5.3 de Feige (1998, p. 648) eso implica P = NP: «For any ε > 0, max k-cover cannot be approximated in polynomial time within a ratio of (1 − 1/e + ε), unless P = NP.» ∎

## 5. Las dos cotas de inaproximabilidad, comparadas

| | Desde 3-SAT (informe, §3.4) | Desde Cobertura Máxima (este documento) |
|---|---|---|
| Ranuras m | v (una por variable) | q (una por conjunto elegido) |
| Opciones por ranura | k_p = 2 | k_p = r, crece con la entrada |
| Instancias n | N (una por cláusula) | u (una por elemento) |
| Tamaño de L_i | 3 | q × (conjuntos que contienen a e) |
| Ninguna garantía polinomial mayor que (salvo P = NP) | 7/8 + ε (Håstad, 2001) | 1 − 1/e + ε ≈ 0,632 + ε (Feige, 1998) |

- **Las dos cotas no se contradicen:** valen para familias de casos distintas.
- **Qué dice cada cota.** Una razón de aproximación α significa que el algoritmo siempre devuelve una configuración con Acc(c) ≥ α·max Acc. La de 3-SAT dice que ningún algoritmo polinomial garantiza α = 7/8 + ε; la de Feige, que ninguno garantiza α = 1 − 1/e + ε (salvo P = NP, en los dos casos). Ninguna dice que la razón 1 − 1/e se pueda alcanzar en el problema de las configuraciones.
- **La de Feige es más fuerte** porque 1 − 1/e < 7/8: descarta también las garantías α con 1 − 1/e < α ≤ 7/8, que la de 3-SAT deja abiertas. Pero necesita que el número de opciones por ranura crezca con la entrada.
- **La de 3-SAT vale ya con dos opciones por ranura.** Es la más cercana al proyecto, donde el catálogo tiene pocas opciones por ranura (k_p = 8).
- **Alcance de las dos:** el caso del curso (m = 5, k_p = 8 fijos) tiene tamaño constante y se resuelve por fuerza bruta en tiempo O(n). Ninguna de las dos cotas dice que ese caso concreto sea difícil. Dicen que no existe un método eficiente con garantía para la familia general, que es la razón para usar heurísticas sin garantía de optimalidad.
- Feige (1998, Proposición 5.1, p. 647) recuerda que, en Cobertura Máxima, el algoritmo voraz **sí garantiza** la razón 1 − 1/e ≈ 0,632; por eso el Teorema 5.3 es un umbral exacto para ese problema. Eso **no** se traslada al problema de las configuraciones: el voraz de Feige elige conjuntos libremente, y aquí cada ranura elige uno. No se afirma ninguna garantía para el voraz en este proyecto.

## 6. Por qué el informe usa 3-SAT como reducción principal

1. **La guía de la primera entrega la fija para ADAG1.** `docs/referencia/Guia_Primera_Entrega_ADAG_2026B_Actualizada_Grupo1.pdf`, página 1, sección «4. En el mismo informe: demostración de NP-dureza», fila ADAG1: «Desde 3-SAT. La parte de consultas ruidosas se analiza por complejidad de muestreo.» La columna se titula «Reducción indicada en el enunciado», aunque el enunciado (§4.4) pide Cobertura Máxima: es una inconsistencia entre los dos documentos del curso, que se reporta (informe, §3.5).
2. **Funciona con dos opciones por ranura** y su prueba es corta.
3. **Da la cota 7/8,** que vale para esa familia más cercana al proyecto.

La reducción desde Cobertura Máxima, reparada, se presenta como una segunda demostración válida. Muestra que la idea del enunciado era correcta y qué le faltaba.

## Referencias

- Feige, U. (1998). A threshold of ln *n* for approximating set cover. *Journal of the ACM, 45*(4), 634–652. https://doi.org/10.1145/285055.285059. Teorema 5.3 (p. 648) y Proposición 5.1 (p. 647), verificados en el texto completo el 3-dic-2026.
- Håstad, J. (2001). Some optimal inapproximability results. *Journal of the ACM, 48*(4), 798–859. https://doi.org/10.1145/502090.502098
- Karp, R. M. (1972). Reducibility among combinatorial problems. En R. E. Miller y J. W. Thatcher (Eds.), *Complexity of computer computations* (pp. 85–103). Plenum Press.
