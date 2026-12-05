# Guion de la demostración en vivo

Script: `scripts/demo.py`. Prueba: `pruebas/test_demo.py`. No usa GPU, ni el modelo, ni el caché, y con los valores por defecto tarda unos dos segundos. Las cifras que imprime salen de casos sintéticos construidos en el momento y, en la sección del subespacio, de la tabla de veredictos ya medidos en la T4; las del proyecto real están en el informe y en el README.

## Antes de empezar

- Abrir una terminal en la raíz del repositorio, con el entorno virtual activo y `PYTHONUTF8=1` (en PowerShell: `$env:PYTHONUTF8 = "1"`).
- Ensayar una vez: `python scripts/demo.py`. Debe terminar con «Demostración terminada: todas las comprobaciones pasaron».
- Para mostrar una sola parte: `python scripts/demo.py reduccion` (o `backtracking`, `sh`, `coordenadas`, `tn`, `presupuesto`, `subespacio`, `entrega`). Se pueden pedir varias en el mismo comando.
- **Parámetros para cambiar en vivo:** `--m` (ranuras), `--k` (opciones por ranura), `--n` (instancias) y `--B` (presupuesto). Por defecto m = 5, k = 4, n = 60. Ejemplos: `python scripts/demo.py tn --n 200`, `python scripts/demo.py backtracking --m 6 --k 3`, `python scripts/demo.py presupuesto --B 300`, `python scripts/demo.py subespacio --B 700`. Se rechazan valores menores que 2 y espacios de más de 50.000 configuraciones, para que todo corra en segundos.
- **Pruebas:** `python scripts/demo.py --pytest` corre todas las pruebas del repositorio (alrededor de un minuto). Sirve si preguntan «¿cómo sé que el código hace lo que dice el informe?».
- Tener a mano el PDF del informe para abrir la sección de cada paso si piden la demostración formal.

Idea general para decir al empezar: «Cada sección construye un caso pequeño, corre el mismo código con que se hicieron los experimentos y comprueba con un `assert` lo que afirma el informe. Si una afirmación fuera falsa, el script se detendría ahí».

## 1. Reducción desde 3-SAT (`reduccion`)

**Qué se ve.** Dos fórmulas con tres variables. La primera es satisfacible y su mejor configuración tiene Acc = 1. La segunda tiene las ocho cláusulas posibles sobre x1, x2 y x3, así que toda asignación falsifica exactamente una, y la mejor configuración llega a 7/8.

**Qué decir.**

- La construcción: una ranura por variable, con las opciones 0 = falso y 1 = verdadero; una instancia por cláusula, que pasa si la configuración hace verdadero alguno de sus literales.
- Acc = 1 si y solo si la fórmula es satisfacible (Teorema 3.3). Por eso decidir si existe una configuración con Acc ≥ t es NP-completo, y encontrar la óptima es NP-difícil.
- El 7/8 de la segunda fórmula no es casualidad: Acc es la fracción de cláusulas satisfechas, una configuración al azar logra 7/8 en esperanza (Proposición 3.7), y superar 7/8 en tiempo polinomial es NP-difícil (Håstad, 2001).

**Si preguntan** «¿por qué no es trivial si el espacio del curso es fijo?»: con m y k fijos, |C| es constante; la dificultad aparece cuando m crece con la entrada, que es lo que mide la reducción. Detalle en `reduccion_3sat.md`.

## 2. Algoritmo 1: backtracking (`backtracking`)

**Qué se ve.** El mismo caso resuelto por fuerza bruta y por backtracking: la misma precisión, con muchas menos consultas y menos nodos que el peor caso. La fuerza bruta cobra exactamente k^m · n. Después, el caso construido en que la cota no poda nada: también exactamente k^m · n.

**Para jugar en vivo.** Subir `--m` o `--k` y ver que la fuerza bruta se multiplica por k con cada ranura más, mientras el backtracking poda una fracción que depende del caso.

**Qué decir.**

- La cota de un nodo es la fracción de instancias que todavía pueden pasar. Es admisible porque fijar más ranuras solo puede hacer fallar más instancias (Lema 4.2); por eso podar no descarta el óptimo (Teorema 4.3, por invariante de ciclo).
- En el peor caso recorre todo el árbol: T(n) = Θ(k^m · n) (Teorema 4.4). La deducción por conteo y por recurrencia está en el Capítulo 4 del informe.
- Con el modelo real no se conoce qué familias rompe cada opción, así que no hay cota admisible: el backtracking exacto solo se usa en el sintético y en el subespacio real ya medido.

Detalle en `algoritmo1_backtracking.md`.

## 3. Algoritmo 2: Successive Halving (`sh`)

**Qué se ve.** Para tres valores de n₀, las rondas (candidatos × instancias), la fórmula y el conteo del código: coinciden exactamente. Con `--n` más pequeño el tope se alcanza antes y se ve en las rondas (las últimas usan n instancias).

**Qué decir.**

- En la ronda r cada sobreviviente se evalúa con n_r = min(n₀ · 2^r, n) instancias y se conserva la mitad mejor.
- Mientras n₀ · 2^r < n, cada ronda cuesta |C| · n₀; desde que se alcanza el tope, cada ronda cuesta |S_r| · n. La fórmula cerrada con el tope es el Teorema 5.2.
- La fórmula del enunciado, |C| · n₀ · log₂|C|, solo vale sin tope; además, sus cifras tienen errores, que se corrigen en el Apéndice D.

Detalle en `algoritmo2_successive_halving.md`.

## 4. Algoritmo 3 y su contraejemplo (`coordenadas`)

**Qué se ve.** Un paisaje con Acc = 1/n en (0, 0, ·), Acc = 1 en (1, 1, ·) y Acc = 0 en todo lo demás. El Algoritmo 3 empieza en todo cero y se queda ahí tras 1 + m(k − 1) evaluaciones (una pasada sin mejora); la fuerza bruta encuentra Acc = 1, y la estrategia de dos ranuras con filtro por Successive Halving también. Con `--n` más grande, la razón entre el óptimo y lo encontrado crece igual: n.

**Qué decir.**

- Desde (0, 0, ·), cambiar una sola ranura lleva a Acc = 0: ningún movimiento de una ranura mejora, así que el Algoritmo 3 converge en la primera pasada a 1/n, con cualquier poda, orden y desempate (Teorema 5.10). La razón entre el óptimo y lo encontrado es n: no está acotada.
- Esto pasa porque las ranuras interactúan. Si fueran independientes, una pasada bastaría (Teorema 5.8).
- Es la explicación del estancamiento real: con el modelo, la estrategia de dos ranuras subió la precisión en búsqueda de la configuración anterior (Sección 7.3), aunque la mejora no es estadísticamente significativa (Sección 7.6).

Detalle en `algoritmo3_coordenadas.md` y `fase7_subespacio.md`.

## 5. Consultas medidas frente a T(n) (`tn`)

**Qué se ve.** Una tabla con n = n/4, n/2, n y 2n: la fuerza bruta medida frente a k^m · n, Successive Halving medido frente a su fórmula exacta y el Algoritmo 3 medido frente a su cota n · [1 + I · m(k − 1)], con el tiempo de CPU. Después, otra tabla en que crece m con n fijo: k^m explota y la cota del Algoritmo 3 crece de forma lineal.

**Qué decir.**

- La operación básica es una consulta. La fuerza bruta y Successive Halving cobran **exactamente** su fórmula; el Algoritmo 3 queda **por debajo** de su cota, porque converge antes y poda.
- Al duplicar n, las consultas de la fuerza bruta se duplican: T es lineal en n con m y k fijos. Al sumar una ranura, se multiplican por k: T es exponencial en m. Por eso el tamaño de la entrada es Θ(m·k + n) y |C| = k^m es el espacio derivado, no la entrada (Sección 2.2).
- Es la misma comparación del Capítulo 6, en vivo y con los tamaños que pida el jurado (`--m`, `--k`, `--n`).

## 6. Presupuesto B (`presupuesto`)

**Qué se ve.** El Algoritmo 3 sin presupuesto y con dos presupuestos: la mitad de lo que gastó (o el que se dé con `--B`) y uno menor que n. En los dos casos no se supera B; con el segundo no se consulta nada y no devuelve configuración. Si el B dado alcanza para toda la corrida, el resultado es el mismo que sin presupuesto.

**Qué decir.**

- Antes de cada evaluación el oráculo calcula su costo (`costo_evaluacion`) y, si no cabe en lo que queda de B, se detiene sin consultar.
- El algoritmo devuelve la mejor configuración que alcanzó a evaluar, o ninguna si B no alcanzó para una evaluación.
- Todos los algoritmos tienen este control (Sección 5.7), y `pruebas/test_presupuesto.py` lo comprueba para cada uno.

## 7. Subespacio real con óptimo exacto (`subespacio`)

**Qué se ve.** La tabla de veredictos medidos en la T4 para el subespacio de la Fase 7: dos opciones por ranura, elegidas al azar con semilla fija, 32 configuraciones y las 100 instancias de búsqueda. Primero el óptimo exacto (14 %, en dos configuraciones). Luego cada método con su configuración, su precisión, su regret (distancia al óptimo) y las consultas que habría costado: fuerza bruta, backtracking, el Algoritmo 3 de la primera entrega, el Algoritmo 3 sin poda, dos ranuras con filtro por Successive Halving y el recocido. Al final, los tres esquemas de reparto con el mismo B en 50 semillas.

**Qué decir.**

- Aquí sí hay cota exacta, porque la tabla dice qué instancias falla cada configuración: el backtracking encuentra el óptimo con menos consultas que la fuerza bruta.
- El Algoritmo 3 de la primera entrega termina lejos del óptimo: la poda permanente descartó una opción que con otro cierre habría mejorado. Sin poda llega a un óptimo local que no es global. Son los dos mecanismos del estancamiento (Sección 8.1).
- La estrategia elegida en el sintético, dos ranuras con filtro por SH, llega al óptimo en este subespacio.
- En el reparto, con el mismo B, Successive Halving acierta más que el uniforme y que UCB1 cuando B es escaso (`--B 700` o el valor por defecto, 1600). Con `--B 3200` aciertan los tres, porque alcanza para evaluar las 32 configuraciones con las 100 instancias: la diferencia entre esquemas solo importa cuando el presupuesto no alcanza. Las cifras de esta pantalla son de 50 semillas en vivo; las del informe usan más repeticiones (Sección 7.5) y pueden diferir un poco.
- Advertencia honesta: es **un** subespacio de 32 configuraciones, y el plan de las variantes se escribió conociendo sus precisiones agregadas (Sección 9.2).

## 8. La entrega (`entrega`)

**Qué se ve.** `pruebas/verificar_entrega.py`: `entrega.json` es válido, es la mejor configuración de la Fase 7 y supera a la anterior por el margen fijado antes de correr.

**Qué decir.**

- La regla de cambio se decidió antes de ver resultados: la nueva configuración debía superar a la anterior por al menos 3 puntos en búsqueda, con los mismos verificadores y las mismas instancias.
- La validación se midió después y no decidió nada.
- Es la mejor configuración encontrada, no una óptima.

## Cierre

«Lo exacto está demostrado y comprobado en el código: la reducción, la correctitud y el costo del backtracking, y el costo de Successive Halving. Lo heurístico tiene sus límites demostrados con un contraejemplo, y su efecto con el modelo real está medido, sin afirmar más de lo que los datos permiten».
