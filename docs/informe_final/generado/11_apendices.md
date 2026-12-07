# Apéndice A. Repositorio y Reproducibilidad

El repositorio es el fork `Pipe-1z/ADA-2026-2-GP01`, rama `main`. Los archivos del curso (`oraculo.py`, `ayudas.py`, `datos_visibles.json` y `proyecto_oraculo.ipynb`) no se modificaron, y `oraculo.py` solo se usó a través de su interfaz pública (`Oraculo.evaluar`, `Oraculo.validar`, `espacio` y `CATALOGO`).

**Organización.**

- `src/oraculo_ada/oraculos/`: la interfaz común de los oráculos (`base.py`, con el contador de consultas y el control del presupuesto B), la envoltura del oráculo del curso (`real.py`), el oráculo sintético (`sintetico.py`), el subespacio (`subespacio.py`) y la tabla de respuestas medidas (`tabla.py`).
- `src/oraculo_ada/algoritmos/`: fuerza bruta, backtracking (Algoritmo 1), Successive Halving (Algoritmo 2), ascenso por coordenadas (Algoritmo 3, extraído del notebook de la primera entrega sin cambiar su comportamiento), recocido simulado, reparto uniforme y UCB1 (Algoritmo 4) y las estrategias de mejora.
- `scripts/`: un script por experimento; cada uno escribe primero su plan y después sus resultados.
- `resultados/`: archivos JSON y CSV, la única fuente de los números del informe. Cada resultado guarda sus parámetros, su semilla, el hash de git del código y el hardware.
- `figuras/`: generadas por scripts desde `resultados/`; ninguna se edita a mano.
- `pruebas/`: pruebas automáticas con pytest, que corren sin GPU.
- `notebooks/`: el notebook de búsqueda, el de evaluación, el lanzador de la Fase 7 y el del diagnóstico de validación; en `notebooks/ejecuciones/` están las copias con las salidas reales de cada ejecución en Colab.
- `docs/`: este informe (`docs/informe_final/`), las derivaciones (`docs/derivaciones/`) y las explicaciones para la sustentación (`docs/sustentacion/`).

**Cómo se arma este informe.** Las plantillas de los capítulos (`docs/informe_final/capitulos/`) no contienen resultados escritos a mano: cada número es una clave que `scripts/informe/valores.py` calcula desde `resultados/` o desde la salida guardada de un notebook, y que `scripts/informe/armar.py` reemplaza. El armado falla si una plantilla tiene una cifra fuera de las claves (salvo constantes de las definiciones, como 7/8), si una referencia cruzada apunta a algo que no existe o si alguna de las comprobaciones de `valores.py` no se cumple; esas comprobaciones respaldan las afirmaciones del texto que dependen de los datos.

**Reproducir sin GPU.** Con el entorno descrito en el manual técnico (Python, open-instruct en `a4cd966` y `PYTHONUTF8=1`):

1. `python -m pytest pruebas` corre todas las pruebas, incluidas las de los algoritmos con el oráculo sintético, el control del presupuesto y el armado del informe.
2. Los scripts de la Fase 1 a la Fase 6 regeneran los resultados sintéticos con sus semillas.
3. `python scripts/informe/armar.py --estricto` regenera los capítulos.

**Reproducir con el modelo real.** Los experimentos de la Fase 7 corren en Colab con una GPU T4 desde `notebooks/lanzador_fase7.ipynb`, que clona el fork, instala las versiones fijadas, monta el caché en Google Drive y ejecuta `scripts/fase7.py` paso por paso. Cada paso muestra antes las consultas y el tiempo estimados y pide confirmación. Con el caché de la Fase 7, todos los pasos se reproducen sin consultas nuevas, salvo la medición de tiempo, que por diseño genera sus respuestas sin caché. El notebook de evaluación (`notebooks/notebook_evaluacion.ipynb`) corre en Colab sin editar nada y está guardado con sus salidas reales.

# Apéndice B. Correcciones a la Primera Entrega

La revisión de la primera entrega encontró inconsistencias propias, además de las que señaló la retroalimentación (Apéndice E). La lista completa está en `docs/correcciones_primera_entrega.md`. Los números de la primera entrega que cambian se recalcularon con los verificadores `a4cd966` (Sección 7.1).

| Código | Problema en la primera entrega | Corrección en la entrega final |
|---|---|---|
| I1 | Mezclaba configuraciones distintas con consultas | Se distinguen las consultas solicitadas (6.800, de 68 evaluaciones) de las cobradas por el caché (6.000, de 60 configuraciones distintas) (Sección 5.3) |
| I2 | La fracción explorada usaba numerador y denominador de espacios distintos | La búsqueda varió la temperatura, así que la fracción es 60 configuraciones distintas de 98.304: 0,061 % |
| I3 | Sumaba opciones omitidas en pasadas distintas | Se reportan las opciones distintas descartadas: 29 (Sección 5.3) |
| I4 | Usaba todas las opciones como denominador de las descartadas | En cada pasada se prueban 35 alternativas, m·(k − 1) (Lema 5.6) |
| I5 | Los tiempos de GPU no salían de ningún archivo | Se midieron en la T4: T(n) = a + b·n, con a = 22,26 s y b = 1,33 s por consulta (Sección 6.3) |
| I6 | Precisiones calificadas con verificadores sin fijar | Recalificadas con `a4cd966`: la configuración anterior pasa de 14 % a 13 % (Sección 7.1) |
| I7 | Atribuía al oráculo el tamaño de lote | El lote de 16 lo fija el código que llama al oráculo (Sección 7.1) |
| I8 | El costo de Successive Halving sobre todo el espacio no declaraba sus supuestos | Con n₀ = 1 y el tope de 100 instancias: 280.376 consultas sin reutilizar y 140.288 con reutilización (Sección 5.2) |
| I9 | El orden de Successive Halving no incluía el tope de n | Costo exacto con el tope (Teorema 5.2 y Proposición 5.4) |
| I10 | El número de tipos de restricción no decía de qué partición | 49 en búsqueda y 50 en búsqueda y validación juntas (Sección 2.1) |
| I11 | Afirmaba que repetir el notebook da las mismas decisiones | Los verificadores cambiaron; quedan fijados en `a4cd966` (Sección 7.1) |
| I12 | Los errores del enunciado se mencionaban solo en parte | Todos se corrigen en el Apéndice D |
| I13 | Presentaba \|C\| como tamaño de la entrada | La entrada es el catálogo y las instancias; \|C\| es el espacio de búsqueda derivado (Sección 2.2) |
| I14 | El presupuesto B no se controlaba | Todos los algoritmos lo comprueban antes de cada evaluación (Sección 5.7) |

# Apéndice C. Sesiones de la Fase 7

Una **sesión** es una ejecución con GPU en Colab. Las sesiones 1 y 2 se documentan con las copias de sus notebooks; desde la sesión 3, el código escribe además una entrada por sesión en una bitácora en Google Drive (`resultados/fase7_sesiones.json`). La numeración y la reconstrucción de las dos primeras están en `resultados/fase7_sesiones_transcritas.json`.

| Sesión | Fecha (hora de Colombia) | Pasos | Consultas nuevas | Cómo terminó | Evidencia |
|---|---|---|---|---|---|
| 1 | 25 de noviembre de 2026 (fin) | preparar, (a), (b) y (c) | 3.680 | detenida por el autor | `notebooks/ejecuciones/lanzador_fase7_sesion1.ipynb` |
| 2 | 28 de noviembre de 2026 (fin) | (c) | 3.648 | cortada por Colab (límite de uso de GPU) | `notebooks/ejecuciones/lanzador_fase7_sesion2.ipynb` |
| 3 | 29 de noviembre de 2026, 00:57 (inicio) | (c) | 748 | sin fin registrado (corte) | `notebooks/ejecuciones/lanzador_fase7_sesion3.ipynb` |
| 4 | 29 de noviembre de 2026, 16:09 (inicio) | (c) | 52 | sin fin registrado (corte) | bitácora de Drive; sin copia del notebook |
| 5 | 29 de noviembre de 2026, 22:50 (inicio) | (c) | 898 | sin fin registrado (corte) | bitácora de Drive; sin copia del notebook |
| 6 | 30 de noviembre de 2026, 14:33 (inicio) | (c) y entrega | 1.519 | completa | bitácora de Drive; sin copia del notebook |
| 7 | 1 de diciembre de 2026, 14:46 (inicio) | (d) | 3.200 | completa | `notebooks/ejecuciones/lanzador_fase7_2026-12-01_subespacio.ipynb` |

*Nota.* Las consultas nuevas son las del caché principal según el libro: la diferencia entre su valor al empezar la sesión y al empezar la siguiente. Suman 13.745, las mismas que cuenta la verificación del caché (Sección 7.1). No incluyen las del paso (a), que usó un caché propio (Sección 6.3). En las sesiones 3, 4 y 5, cortadas sin registrar su fin, la bitácora anota menos consultas que el libro; se toma el libro, que es el que controla el tope. Para las sesiones 1 y 2 se da la fecha en que terminaron, que es la que consta.

La estrategia (c) ocupó varias sesiones porque Colab las corta por límite de uso. Como la búsqueda es determinista y el caché se guarda en Drive, cada sesión retoma el camino desde el caché, y el tope de consultas se cuenta sobre todo el paso, no por sesión. En la sesión 2 hubo un aviso de memoria del asignador de CUDA, y la corrida siguió. Desde la sesión 3 se registran los contadores de memoria de PyTorch por evaluación.

# Apéndice D. Errores Numéricos del Enunciado

El enunciado del proyecto (`docs/referencia/Proyecto_ADAG1.docx`) tiene cifras que no coinciden con el catálogo y los datos del curso. Se corrigen aquí; ninguna cambia el planteamiento del problema.

| En el enunciado | Problema | Corrección |
|---|---|---|
| Tamaño del espacio, «\|C\| = 3840» | No es el tamaño del catálogo del curso | Con 5 ranuras de 8 opciones, \|C\| = 32.768 (Sección 2.2) |
| Instancias de búsqueda, «n = 150» | El repositorio trae otra partición | 100 de búsqueda, 87 de validación y 263 descartadas, de 450 (Sección 2.1) |
| Ejemplo de Successive Halving: «Para \|C\| = 144 y n₀ = 2» y «T(3840, 2) = 3840 · 2 · log₂ 3840 = 91444» | Anuncia un tamaño y calcula con otro, trunca el resultado, supone mitades exactas e ignora el tope de n | Conteo exacto con el tope, que sí depende de n (Sección 5.2, Tabla 9) |
| Espacio con temperatura, «\|C\| = 432» | Parte del tamaño equivocado del ejemplo | Con 3 temperaturas, \|C′\| = 32.768 · 3 = 98.304 (Sección 2.5) |
| «k_max = 4» opciones por ranura | El catálogo del curso tiene más opciones por ranura que las cuatro que supone el enunciado | k = 8 en todas las ranuras (Sección 2.1) |
| Evaluaciones por pasada del Algoritmo 3, «Σ k_i» | La opción actual no se vuelve a evaluar | Σ (k_i − 1) = 35, no Σ k_i = 40 (Lema 5.6) |
| Costo del Algoritmo 3, «O(I · k_max · n₀)» | Falta el factor m, que no es constante cuando m es parte de la entrada | O(I·m·k·n) (Lema 5.6) |
| Reducción desde «Cobertura Máxima» | La guía de la primera entrega fija 3-SAT, y la construcción del enunciado está incompleta | La reducción principal es desde 3-SAT (Capítulo 3); la de Cobertura Máxima se repara y se demuestra en la Sección 3.5 |

La cifra de control de la guía de la segunda entrega para Successive Halving con temperatura, 841.428 consultas, no es un error: cuenta max(1, ⌊s/2⌋) sobrevivientes por ronda, mientras que el proyecto usa ⌈s/2⌉ y obtiene 841.628. Las dos cifras son exactas para su regla, el código reproduce ambas, y con 32.768 configuraciones coinciden (Sección 5.9 y Tabla 9).

# Apéndice E. Trazabilidad de la Retroalimentación de la Primera Entrega

La tabla indica, para cada uno de los 19 ítems de la retroalimentación, dónde lo atiende la entrega final. Los ítems marcados «Cambio» pedían modificar la entrega; los demás confirmaban lo que estaba bien y piden mantenerlo con el material nuevo. El tema de cada ítem se toma de `docs/correcciones_primera_entrega.md`, §4, que resume qué implica cada uno; el texto de la retroalimentación no se reproduce.

| Ítem | Tema | Tipo | Dónde se atiende |
|---|---|---|---|
| 1 | Formalización: entrada frente a espacio de búsqueda | Cambio | Sección 2.2; Apéndice B (I13) |
| 2 | Parte 2 separada de la Parte 1 | Mantener | Secciones 2.4, 5.2, 5.5 y 5.6; Capítulo 7 |
| 3 | Versión de decisión y transformación | Mantener | Secciones 3.1 y 3.2 |
| 4 | Las dos direcciones de la equivalencia | Mantener | Sección 3.3 |
| 5 | Tamaño de la construcción y componente NP-difícil | Mantener | Secciones 3.1 y 3.2 |
| 6 | Código de búsqueda conectado al oráculo | Mantener | Secciones 5.3, 7.2 y 7.3; Apéndice A |
| 7 | Control del presupuesto B | Cambio | Secciones 5.7 y 7.1; Apéndice B (I14); manual técnico |
| 8 | README | Mantener | Apéndice A; README |
| 9 | Entorno y dependencias | Mantener | Secciones 7.1 y 9.3; manual técnico |
| 10 | Manual: módulos y flujo real de ambas partes | Mantener | Manual técnico |
| 11 | Manual: entradas, salidas y pasos | Mantener | Manual técnico; Apéndice A |
| 12 | Supuestos, límites y garantías | Mantener | Sección 8.3 y Capítulo 9; manual técnico |
| 13 | Coherencia entre informe y artefactos | Mantener | Apéndice A (armado del informe desde `resultados/`) |
| 14 | `entrega.json` | Mantener | Sección 7.6 |
| 15 | Notebook de evaluación | Mantener | Sección 7.6; Apéndice A |
| 16 | Notebook de búsqueda | Mantener | Sección 7.3; Apéndice A |
| 17 | Precisiones con tamaños de muestra; búsqueda frente a validación | Mantener | Capítulo 7 y Sección 9.1 |
| 18 | Fallos interpretados; celdas ejecutadas de verdad | Mantener | Apéndice A |
| 19 | `oraculo.validar` documentado | Mantener | Sección 7.6 |
