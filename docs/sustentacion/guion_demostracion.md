# Guion de la demostración en vivo

Script: `scripts/demo.py`. Prueba: `pruebas/test_demo.py`. No usa GPU, ni el modelo, ni el caché, y tarda menos de un segundo. Las cifras que imprime salen de casos sintéticos pequeños, construidos en el momento; las del proyecto real están en el informe y en el README.

## Antes de empezar

- Abrir una terminal en la raíz del repositorio, con el entorno virtual activo y `PYTHONUTF8=1` (en PowerShell: `$env:PYTHONUTF8 = "1"`).
- Ensayar una vez: `python scripts/demo.py`. Debe terminar con «Demostración terminada: todas las comprobaciones pasaron».
- Para mostrar una sola parte: `python scripts/demo.py reduccion` (o `backtracking`, `sh`, `coordenadas`, `presupuesto`, `entrega`). Se pueden pedir varias en el mismo comando.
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

**Qué se ve.** El mismo caso resuelto por fuerza bruta y por backtracking: la misma precisión, con muchas menos consultas y menos nodos que el peor caso. Después, el caso construido en que la cota no poda nada: las consultas son exactamente k^m · n.

**Qué decir.**

- La cota de un nodo es la fracción de instancias que todavía pueden pasar. Es admisible porque fijar más ranuras solo puede hacer fallar más instancias (Lema 4.2); por eso podar no descarta el óptimo (Teorema 4.3, por invariante de ciclo).
- En el peor caso recorre todo el árbol: T(n) = Θ(k^m · n) (Teorema 4.4). La deducción por conteo y por recurrencia está en el Capítulo 4 del informe.
- Con el modelo real no se conoce qué familias rompe cada opción, así que no hay cota admisible: el backtracking exacto solo se usa en el sintético y en el subespacio real ya medido.

Detalle en `algoritmo1_backtracking.md`.

## 3. Algoritmo 2: Successive Halving (`sh`)

**Qué se ve.** Para tres valores de n₀, las rondas (candidatos × instancias), la fórmula y el conteo del código: coinciden exactamente.

**Qué decir.**

- En la ronda r cada sobreviviente se evalúa con n_r = min(n₀ · 2^r, n) instancias y se conserva la mitad mejor.
- Mientras n₀ · 2^r < n, cada ronda cuesta |C| · n₀; desde que se alcanza el tope, cada ronda cuesta |S_r| · n. La fórmula cerrada con el tope es el Teorema 5.2.
- La fórmula del enunciado, |C| · n₀ · log₂|C|, solo vale sin tope; además, sus cifras tienen errores, que se corrigen en el Apéndice D.

Detalle en `algoritmo2_successive_halving.md`.

## 4. Algoritmo 3 y su contraejemplo (`coordenadas`)

**Qué se ve.** Un paisaje con Acc = 1/n en (0, 0, ·), Acc = 1 en (1, 1, ·) y Acc = 0 en todo lo demás. El Algoritmo 3 empieza en (0, 0, 0) y se queda ahí; la fuerza bruta encuentra Acc = 1, y la estrategia de dos ranuras con filtro por Successive Halving también.

**Qué decir.**

- Desde (0, 0, ·), cambiar una sola ranura lleva a Acc = 0: ningún movimiento de una ranura mejora, así que el Algoritmo 3 converge en la primera pasada a 1/n, con cualquier poda, orden y desempate (Teorema 5.10). La razón entre el óptimo y lo encontrado es n: no está acotada.
- Esto pasa porque las ranuras interactúan. Si fueran independientes, una pasada bastaría (Teorema 5.8).
- Es la explicación del estancamiento real: con el modelo, la estrategia de dos ranuras subió la precisión en búsqueda de la configuración anterior (Sección 7.3), aunque la mejora no es estadísticamente significativa (Sección 7.6).

Detalle en `algoritmo3_coordenadas.md` y `fase7_subespacio.md`.

## 5. Presupuesto B (`presupuesto`)

**Qué se ve.** El Algoritmo 3 sin presupuesto y con dos presupuestos: la mitad de lo que gastó y uno menor que n. En los dos casos no se supera B; con el segundo no se consulta nada y no devuelve configuración.

**Qué decir.**

- Antes de cada evaluación el oráculo calcula su costo (`costo_evaluacion`) y, si no cabe en lo que queda de B, se detiene sin consultar.
- El algoritmo devuelve la mejor configuración que alcanzó a evaluar, o ninguna si B no alcanzó para una evaluación.
- Todos los algoritmos tienen este control (Sección 5.7), y `pruebas/test_presupuesto.py` lo comprueba para cada uno.

## 6. La entrega (`entrega`)

**Qué se ve.** `pruebas/verificar_entrega.py`: `entrega.json` es válido, es la mejor configuración de la Fase 7 y supera a la anterior por el margen fijado antes de correr.

**Qué decir.**

- La regla de cambio se decidió antes de ver resultados: la nueva configuración debía superar a la anterior por al menos 3 puntos en búsqueda, con los mismos verificadores y las mismas instancias.
- La validación se midió después y no decidió nada.
- Es la mejor configuración encontrada, no una óptima.

## Cierre

«Lo exacto está demostrado y comprobado en el código: la reducción, la correctitud y el costo del backtracking, y el costo de Successive Halving. Lo heurístico tiene sus límites demostrados con un contraejemplo, y su efecto con el modelo real está medido, sin afirmar más de lo que los datos permiten».
