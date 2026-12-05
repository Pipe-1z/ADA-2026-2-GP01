# Notas para el informe final (Fase 8)

Puntos que deben entrar en el informe final, anotados durante el desarrollo. Ningún número se copia de aquí al informe: cada uno se toma del archivo de `resultados/` indicado, mediante el script que genere la tabla o el texto.

## 1. Evidencia de que las ranuras reales interactúan (apoya los casos con pares acoplados)

- En el registro de la primera entrega, la opción `estilo = 5` dio una precisión con `cierre = 0` (paso 6, configuración (0,0,0,5,0)) y otra mayor con `cierre = 1` (paso 40, configuración (0,0,0,5,1)). El efecto de una opción depende de las demás: las ranuras no son independientes.
- Fuente: `resultados/registro_busqueda.csv` (veredictos originales) y `resultados/registro_busqueda_recalificado_a4cd966.csv` (verificadores de referencia). La diferencia se mantiene con los dos verificadores.
- Uso en el informe: justificar que el oráculo sintético incluya interacciones y pares acoplados (CLAUDE.md §7.1) y que el riesgo de óptimos locales del Algoritmo 3 no es solo teórico. Aclarar que esto prueba **dependencia** entre ranuras, no que el mecanismo real sea exactamente un par acoplado.

## 2. Etiqueta del diagnóstico de la Fase 2b: "descartada solo por cambio de familia"

- En `resultados/fase2b_estrategias.json` (`diagnostico_original`), la cuenta `acoplada_descartada_solo_por_cambio_de_familia` es alta. Es técnicamente correcta: los aumentos de 3 o más fallos en una familia que dispararon el descarte vienen de instancias que ya fallaban y cambiaron de primera restricción violada; las instancias que fallan por primera vez se reparten entre familias y ninguna llega al umbral.
- Pero esas opciones **sí empeoran la precisión** (una opción acoplada sola deja la configuración en 0), así que el descarte no causó el estancamiento: la opción se habría rechazado igual por precisión. El informe debe explicarlo para que la etiqueta no se lea como "la poda descartó opciones buenas".
- Dato que sí importa: la poda **nunca** descartó la opción que no rompe ninguna familia en una ranura libre (sin acoplar) en las variantes calibradas (`libre_descartada` no aparece en el diagnóstico).

## 3. Techo según el monitor

- Citar en el texto, en formato APA 7 de comunicación personal: "(JuManoel, comunicación personal, noviembre de 2026)", sin entrada en la lista de referencias (CLAUDE.md §1).

## 4. Algoritmo 1: dónde poda poco la cota, y la NP-dureza

- Destacar que en los casos **disyuntivos** (el modelo de la reducción desde 3-SAT) la cota casi no poda: en el disyuntivo genérico con k = 8 y tres pares por instancia, el backtracking evalúa prácticamente todas las hojas (`resultados/fase3_backtracking.json`, familia `disyuntivo`), mientras que en los casos conjuntivos (los del curso) evalúa una fracción mínima.
- Relacionarlo con la NP-dureza demostrada: en el modelo que contiene a 3-SAT ninguna cota sencilla puede garantizar poda (si siempre podara a un número polinomial de nodos, se resolvería 3-SAT en tiempo polinomial).
- **Matiz obligatorio para no exagerar:** en las fórmulas 3-SAT aleatorias medidas (k = 2) la cota sí poda una fracción grande del árbol, aunque los nodos explorados crecen de forma exponencial con el número de variables (familias `3sat_v*` del mismo archivo). La NP-dureza es una afirmación de peor caso.
- Presentar Q (consultas) y K (cómputo de cotas) por separado (`docs/derivaciones/algoritmo1_backtracking.md`, Sección 6), y la respuesta sobre el modelo de información de la cota (Sección 7).

## 5. Algoritmo 4: el ruido con muestras pequeñas (SH con n₀ = 2 y la limitación del reparto uniforme)

- Conectar dos hallazgos: (a) Successive Halving con n₀ = 2 eliminó a la mejor configuración del vecindario doble en cerca de la mitad de las repeticiones en el caso calibrado de 24 % (`resultados/fase4_probabilidad_sh.json`); (b) la limitación del reparto uniforme que menciona el enunciado ("muchas configuraciones buenas parecen tener 0 % por puro ruido").
- Causa común: con evaluación todo o nada y precisiones bajas, la probabilidad de que una configuración con precisión real μ no acierte ninguna de m instancias es (1 − μ)^m; con pocas instancias, las diferencias reales quedan tapadas por el ruido de muestreo. Ver `docs/derivaciones/algoritmo4_reparto.md`, Sección 2, y los resultados del Algoritmo 4 en `resultados/fase5_reparto.json`.
- UCB1: citar el Teorema 1 de Auer, Cesa-Bianchi y Fischer (2002, p. 237) y aclarar que es una garantía de regret acumulado bajo recompensas independientes (Sección 4 de la misma derivación).

## 6. Validación experimental (Fase 6): cómo leer las figuras

- Fuentes: `resultados/fase6_validacion.json` (resumen), `resultados/fase6_cocientes.md` (tablas de cocientes generadas), `figuras/fase6_*.png`.
- **Q** coincide con la fórmula teórica en todos los algoritmos con conteo exacto (cociente 1 en todos los tamaños); en el Algoritmo 3, Q queda por debajo de su cota superior.
- **Tiempo de CPU** (con el oráculo sintético, no de GPU): se modela con dos términos, un costo fijo por evaluación más un costo por consulta, porque en tamaños pequeños el costo fijo domina y baja la pendiente observada. Explicar que por eso la pendiente observada puede quedar por debajo de la del término dominante y que se acerca a ella al crecer el tamaño.
- **UCB1 frente a |S|:** el término asintótico B·|S| del cálculo del índice tiene un coeficiente tan pequeño (cálculo vectorizado) que en el rango medido (|S| ≤ 1024) domina el costo por jugada; la pendiente observada queda cerca de 1, no de 2. Decirlo así, sin afirmar que se observó el término cuadrático.
- **Backtracking en 3-SAT:** se compara con el peor caso, no se ajusta: Q y K contra el peor caso sin escalar, y el tiempo contra el peor caso con la constante de CPU medida en el peor caso construido. Lo observado queda varios órdenes por debajo y su pendiente log-log es menor que 1, aunque crece con |C| (coherente con la Sección 4 de estas notas).

## 7. Tiempo real en la T4 contra n (Fase 7, paso a)

- Fuente: `resultados/fase7_tiempo.json` (se genera en Colab). Cada medición genera todas sus respuestas (caché vacío propio), para que el tiempo no salga artificialmente bajo.
- **Efecto del lote de 16:** el oráculo genera las respuestas por lotes de hasta 16 prompts (`lote=16`, parámetro público del constructor, el mismo del notebook de búsqueda). Generar un lote de 1 o de 16 prompts cuesta parecido (la GPU los procesa en paralelo y el tiempo lo fija sobre todo el prompt y la respuesta más largos del lote), así que el tiempo crece por **escalones** de ⌈n/16⌉ lotes y no de forma perfectamente proporcional a n: n = 10 usa 1 lote nominal, n = 25 usa 2, n = 50 usa 4 y n = 100 usa 7. Explicar que el ajuste lineal T = a + b·n describe la tendencia y que las desviaciones respecto a la recta vienen de esos escalones (y de que el oráculo también parte lotes por largo de prompt).
- Relacionarlo con la validación sintética (Fase 6): allí el costo por consulta es constante por construcción; en la T4 el costo marginal por consulta se mide con la pendiente b.

## 8. Retroalimentación de la docente a la primera entrega (24 de noviembre de 2026)

El archivo completo de la retroalimentación todavía no está en `docs/referencia/`; estos puntos son los que el autor transmitió.

**Ítem 1: tamaño de la entrada frente a espacio de búsqueda.**
- Redefinir en el informe: la entrada es el catálogo (m ranuras con k_p opciones), las n instancias y el oráculo; su tamaño es Θ(Σ_p k_p + n), es decir Θ(m·k + n) con k_p = k. |C| = Π_p k_p (= k^m) es el **espacio de búsqueda derivado**, exponencial en m.
- Todas las funciones de eficiencia en esos términos: fuerza bruta y backtracking en el peor caso Q = Θ(k^m · n) (abreviado Θ(|C|·n)); Successive Halving sobre todo C, Θ(k^m · n₀ · min(m·log₂k, log₂(n/n₀))); Algoritmo 3, O(I·m·k·n), **polinomial** en el tamaño de la entrada; Algoritmo 4 recibe S como lista explícita, así que ahí |S| sí es parte de su entrada.
- Explicar por qué el enunciado usa |C| (la Parte 2 reparte consultas entre configuraciones enumeradas, y con m = 5, k = 8 fijos |C| es constante) y por qué eso no es el tamaño de la entrada (si lo fuera, con m fijo la fuerza bruta sería O(n) y el problema no podría ser NP-difícil).
- Coherencia con la NP-dureza: en la reducción desde 3-SAT, m = v (una ranura por variable), k = 2 y n = N (una instancia por cláusula): la entrada construida tiene tamaño Θ(v + N), polinomial, y el espacio de búsqueda 2^v. Redacción base en `docs/derivaciones/algoritmo1_backtracking.md`, Sección 1.

**Ítem 7: control del presupuesto B.**
- Todos los algoritmos de búsqueda (coordenadas y sus variantes, reinicios, Successive Halving, SH sobre muestra, dos ranuras + SH, uniforme, UCB1, fuerza bruta y backtracking) reciben B y comprueban, **antes de cada evaluación**, que su costo no supere el presupuesto restante; si no alcanza, se detienen y devuelven la mejor configuración encontrada (ninguna si B no alcanzó ni para una evaluación). Implementación: `OraculoBase.presupuesto`, `costo_evaluacion` y `PresupuestoAgotado` (`src/oraculo_ada/oraculos/base.py`).
- Dos formas de contar B: consultas **nuevas** (las que no están en el caché; costo real en GPU, la de la Fase 7) y consultas **propias** de la corrida (como si el caché estuviera vacío; la de las comparaciones sobre configuraciones ya evaluadas).
- Evidencia: `pruebas/test_presupuesto.py` (ningún algoritmo supera B para una serie de valores de B, incluido B menor que una evaluación; con B holgado el resultado es idéntico al de la corrida sin presupuesto; presupuestos anidados). Documentarlo en el informe y en el manual.

**Test privado.** La configuración de la primera entrega obtuvo 0,1259 frente a un máximo teórico de 0,2007 en el test privado (`resultados/datos_externos.json`, dato externo). Usarlo como motivación de la estrategia de mejora de la Fase 7, aclarando que el test privado no se usa para elegir nada.

## 9. Bitácora de la Fase 7 (sesiones de Colab, cortes y aviso de memoria)

- Fuentes: `resultados/fase7_sesiones_transcritas.json` (sesiones 1 y 2: lo que muestran las salidas guardadas y lo que reportó el autor, separados), las copias de los notebooks en `notebooks/ejecuciones/` y, desde la sesión 3, `resultados/fase7_sesiones.json` y `resultados/fase7_verificacion.json`, que escribe el propio código en Drive.
- **Cortes:** el paso (c) necesitó varias sesiones. La sesión 1 la detuvo el autor manualmente (25 de noviembre, cerca de las 00:25, hora de Colombia; la copia guardada termina en `KeyboardInterrupt`) después de confirmar que el caché se guardaba en Drive; la sesión 2 (28 de noviembre) la cortó Colab por límite de uso de GPU. Se reanuda porque la búsqueda es determinista (semillas fijas) y reproduce desde el caché el camino ya recorrido. El tope de 15.000 consultas nuevas se cuenta sobre todo el paso (libro al empezar el paso, guardado en Drive), no por sesión.
- **Aviso de memoria de la sesión 2:** la copia guardada muestra el aviso del asignador de CUDA y después otra evaluación en curso. No aparece el mensaje de reintento de a uno, lo que es un indicio (no una prueba, porque la salida guardada puede estar incompleta) de que el asignador liberó memoria reservada y completó la misma reserva sin excepción. Desde la sesión 3 se registran los contadores de PyTorch (`num_alloc_retries`, `num_ooms`) por evaluación, que sí distinguen los dos casos.
- **Garantía:** una generación fallida no queda en el caché ni en el libro, y no se cuenta (`pruebas/test_integridad.py`, con errores de memoria simulados en el oráculo del curso con un modelo diminuto). Lo único que puede quedar de una evaluación cortada son los lotes que sí terminaron; costaron GPU y cuentan en el tope (se toma el mayor entre el libro y el caché).
- **Límites que hay que declarar:** en fp16 el texto puede depender de con qué otras peticiones se genera. Por eso (a) no se reduce el lote, y (b) las respuestas de una evaluación reanudada a la mitad, o de un lote reintentado de a uno, podrían no ser idénticas a las de una corrida sin cortes. El resultado se reporta como la mejor configuración encontrada en esa corrida.
- **Protecciones agregadas antes de la sesión 3** (no cambian la estrategia, las semillas, los parámetros ni el tope del plan): respaldo del caché al empezar y cada 20 minutos, restauración si está dañado o incompleto, conciliación del libro con el caché y `expandable_segments` en el asignador de memoria.

## 10. Incidente del paso (d): el presupuesto B se comprueba antes de cada evaluación (sesión 7, 1 de diciembre de 2026)

- Fuentes: `notebooks/ejecuciones/lanzador_fase7_2026-12-01_subespacio.ipynb` (salida con el error), `resultados/fase7_sesiones.json` (última entrada), `resultados/fase7_subespacio_contador.json` y `resultados/fase7_verificacion.json` (posterior al error). La numeración de sesiones es la de la bitácora (`resultados/fase7_sesiones_transcritas.json`, sección "numeracion"): esta es la sesión 7, la quinta entrada de `fase7_sesiones.json`, que empieza en la sesión 3.
- **Qué pasó:** la fuerza bruta evaluó las 32 configuraciones sobre las 100 instancias (3.200 consultas nuevas, el tope del paso). Después, el Algoritmo 3 terminó sus pasadas e intentó probar otra temperatura, que no es parte del subespacio (temperatura fija en 0,0). Esa evaluación costaba 100 consultas nuevas y quedaban 0: se lanzó `PresupuestoAgotado` y el paso se detuvo.
- **Causa:** un error nuestro. El oráculo del subespacio restringía las opciones de las ranuras pero heredaba las tres temperaturas del oráculo base.
- **Por qué es evidencia del control de B:** la excepción salió de la comprobación previa a la evaluación, sin generar nada. El libro y el caché terminaron en 19.832 = 16.632 + 3.200 consultas: exactamente el tope, ni una más. Es un caso real, no una prueba construida.
- **Qué no se afectó:** no se escribió ningún resultado parcial de (d) (el archivo de resultados se escribe al final; no está en la copia de los resultados de Drive hecha después del error). El `fin = "completo"` de esa entrada de la bitácora se refiere solo a la fuerza bruta; el código corregido lo escribe como "fuerza bruta completa". Los pasos (a), (b) y (c) no usan el subespacio.
- **Corrección:** el subespacio tiene una sola temperatura y rechaza cualquier configuración externa con `ConfiguracionFueraDelSubespacio` antes de mirar el presupuesto. Se revisaron los demás algoritmos: fuerza bruta, Successive Halving, uniforme y UCB1, tal como los llama el paso, reciben solo las 32 configuraciones y no tenían el problema; el backtracking no se usa en (d). La variante "dos ranuras + SH" y la fuerza bruta con temperatura sí lo habrían tenido sobre un subespacio, y quedan cubiertas (`pruebas/test_subespacio.py`).
- **Análisis repetible sin GPU:** `fase7.py subespacio --solo-cache` recalcula todo el paso desde el caché con tope de 0 consultas nuevas y sin modelo; si falta una respuesta, falla sin escribir resultado. Al final comprueba que el caché (SHA-256) y el libro no cambiaron. La corrección no cambia el plan (subespacio, semillas, algoritmos ni parámetros); el plan ya decía temperatura 0,0.
- **Para el informe:** declarar el incidente en la sección de validación experimental, junto con la Sección 8 (ítem 7), y distinguir la prueba del control (`pruebas/test_presupuesto.py`) de su comportamiento en producción.

## 11. Subespacio real (Fase 7 d): qué muestra

- Fuentes: `resultados/fase7_subespacio.json` (precisiones, medidas en la T4 y analizadas sin consultas nuevas), `resultados/fase7_subespacio_analisis.json` y `.md` (generados por `python -m oraculo_ada.analisis.subespacio_real`). Todas las cifras del informe se toman de ahí.
- **Óptimo exacto:** hay **dos** configuraciones óptimas empatadas, que solo difieren en la ranura estrategia. No escribir "la" configuración óptima. El óptimo es del subespacio, no del espacio C.
- **El Algoritmo 3 no se quedó en un óptimo local.** Su configuración final tiene un vecino a un solo cambio (formato = 3) con mayor precisión. Nunca lo volvió a probar porque la **poda permanente** lo había descartado. Argumento: la precisión del camino nunca baja; desde el inicio, con las precisiones medidas, la única forma de terminar donde terminó es inicio → estilo 7 → cierre 3, y el único punto de ese camino en que formato = 3 no mejora es con estilo 7 y **cierre 2**. Ahí se podó; después cambió el cierre, formato = 3 pasó a ser mejora y ya no se reconsideró. El análisis lo comprueba enumerando todas las ordenaciones de ranuras y todas las podas posibles: en todos los escenarios compatibles con el resultado (configuración final y número de configuraciones evaluadas) esa opción fue podada. La causa exacta (familia y número de fallos) se confirma con las trazas (`resultados/fase7_tabla_subespacio.json`).
- **Ranuras acopladas:** la mayor interacción es rol×cierre, y la segunda formato×cierre, que es la que explica el estancamiento: el efecto de formato depende del cierre. El cierre domina (mayor efecto principal) y conviene siempre; varias otras ranuras cambian de signo según él. Son diferencias exactas sobre estas 100 instancias, pero de pocas instancias (1 punto = 1 instancia): no presentarlas como efectos generales del modelo.
- **Sin poda:** desde el mismo inicio, la mayoría de las ordenaciones de ranuras llega a una óptima, con más configuraciones evaluadas. Sí existe **un** óptimo local no global en el subespacio (en el sentido de vecinos a un cambio).
- **Heurísticas:** el Algoritmo 3 usó 7 de las 32 configuraciones. Con esas mismas consultas, elegir 7 configuraciones al azar da en promedio un regret menor que el del Algoritmo 3, y uniforme y UCB1 con B = 512 también. Es **un** subespacio y **una** corrida determinista del Algoritmo 3, así que no generaliza; pero hay que decirlo. SH usa menos consultas que el Algoritmo 3 y con n₀ = 2 y 4 tiene menor regret medio; con n₀ = 1, mayor. UCB1 y uniforme quedan parecidos con poco B y UCB1 algo por encima con B grande.
- **Relación con lo demás:** es la versión real del contraejemplo de ranuras dependientes del Algoritmo 3 y respalda las variantes de poda de la Fase 2b. **No** es un motivo para cambiar la configuración de (c).

## 12. Oráculo de tabla con datos reales y variantes

- `OraculoTabla` (`src/oraculo_ada/oraculos/tabla.py`) responde con los veredictos por instancia ya medidos; `fase7.py exportar` escribe la tabla desde el caché, sin GPU, y comprueba que coincide con `fase7_subespacio.json`.
- Plan: `resultados/fase7_variantes_plan.json` (en un commit antes de correr; declara que se escribió conociendo las precisiones agregadas de (d)). Variantes: recocido simulado, reinicios, azar (control), uniforme, SH y UCB1 con el mismo B, y backtracking.
- **Backtracking en la tabla:** el plan de (d) dice que con el modelo real no hay cota admisible. Sigue siendo cierto: la cota de la tabla (instancias que pasan con alguna extensión) es admisible, pero exige haber medido todo el subespacio. Sirve para comprobar el algoritmo con datos reales y medir cuánto podaría; no es un método aplicable.
- **Espacio extendido con temperatura:** `OraculoTabla(..., temperatura_como_ranura=True)` la trata como una ranura más (hojas: |T|·Π k_p). El subespacio medido solo tiene temperatura 0,0, así que con datos reales hoy |T| = 1.
- Referencia por verificar antes de citarla: Kirkpatrick, Gelatt y Vecchi (1983), para el recocido simulado.

**Metodología de las variantes (acordada por el autor con el monitor: una variante por algoritmo).** Backtracking + temperatura, reparto/SH + UCB1 y coordenadas + recocido simulado, en tres niveles: (a) oráculo sintético sin GPU, con T(n) deducida, repeticiones y gráficas de teoría frente a práctica (`resultados/fase7_variantes_sinteticas*.json`, `figuras/fase7_*.png`); (b) oráculo de tabla con los datos reales del subespacio, sin GPU, contra el óptimo exacto; (c) un único experimento real pequeño, la configuración ganadora con temperatura 0,3 y 0,7 (`resultados/fase7_temperatura_plan.json`). UCB1 no tiene corridas nuevas en (a): ya está en las Fases 5 y 6.

**Nivel (b): resultados** (`resultados/fase7_variantes.json` y `.md`):
- La causa del estancamiento del Algoritmo 3 queda confirmada con las trazas: formato = 3 se descartó en (2,3,1,7,2) por "detectable_format +5" (camino completo en `camino_algoritmo3`).
- Sin poda, el Algoritmo 3 con el orden de la hipótesis no llega al óptimo: termina en el único óptimo local no global del subespacio. La poda permanente no es la única causa posible de estancamiento.
- Con el mismo B, el recocido mejora al Algoritmo 3, y Successive Halving es el que mejor aprovecha un B intermedio. El azar es un control difícil de superar en un espacio de solo 32 configuraciones: decirlo así y no extrapolar a C.
- Backtracking: exacto en la tabla con una fracción de las hojas; recordar que su cota usa la tabla completa.
- Todo esto es **un** subespacio de 32 configuraciones a temperatura 0,0.

**Nivel (a): resultados** (`resultados/fase7_variantes_sinteticas.json` y `.md`, `figuras/fase7_backtracking_temperatura.png`, `figuras/fase7_recocido_costo.png`, `figuras/fase7_recocido_calidad.png`). Hay **dos planes**: el primero (`fase7_variantes_sinteticas_plan.json`) falló antes de producir resultados, porque con k = 2 no caben 3 niveles de temperatura; el segundo (`_plan_2.json`) solo cambia k = 2..6 por k = 3..7. Reportar los dos (regla 16).
- **Backtracking con la temperatura como sexta ranura:** en el peor caso construido, Q y K coinciden **exactamente** con n·|T|·k^m y con Σ_{d=0}^{m} k^d para todos los tamaños. Las pendientes log-log de Q son las de la teoría (5 en k; 1 en n y en |T|). El tiempo de CPU sigue la misma forma, con desviaciones en los tamaños más pequeños (costo fijo). En el caso típico, el óptimo coincide con la fuerza bruta en las 90 corridas, y la fracción de hojas evaluadas baja al crecer |T|.
- **Recocido: costo.** Q queda bajo su cota n·min(1 + P, |C|). En n la pendiente es la de la cota. En P la pendiente observada es menor, porque al enfriarse el recocido vuelve a configuraciones ya evaluadas, que el caché no cobra. Explicarlo así: la cota es de peor caso y no se alcanza.
- **Recocido: calidad.** En el sintético **no** mejora de forma sistemática al Algoritmo 3. En los calibrados (24 y 28 %) los reinicios son los mejores con B grande y el recocido queda cerca del Algoritmo 3 o por detrás; en el conjuntivo exigente, con B = 10.000, el recocido es el mejor; en el disyuntivo, todos quedan cerca del óptimo. Empezar al azar le va peor que empezar en la inicial por defecto. Contrastarlo con el nivel (b), donde sí mejoró al Algoritmo 3: el resultado depende del caso y no permite elegir un ganador general.
- Tiempos de CPU: oráculo sintético en la máquina local; no son tiempos de GPU.

## 13. Correcciones de la primera entrega

- Ver `docs/correcciones_primera_entrega.md` (Fases 8 y 9).

## 14. Validación de la configuración entregada: 13/87 en la Fase 7 frente a 14/87 en el notebook de evaluación (2 y 3 de diciembre de 2026)

**Hechos.**
- **Paso entrega de la Fase 7** (30-nov, Colab T4): 13/87 = 14,9 % (`resultados/fase7_entrega.json`).
- **`notebook_evaluacion.ipynb`** (2-dic, Colab T4, cancelando la subida de archivos): 14/87 = 16,1 %. Copia con salidas en `notebooks/ejecuciones/notebook_evaluacion_2026-12-02_sin_versiones_fijadas.ipynb`. En su lista de restricciones violadas aparece `paragraphs:paragraphs2` (4).
- Las dos usan `Oraculo.validar(config, n=None, semilla=1)` con `lote=16`.

**Lo que es igual en los dos entornos (comprobado).**
- `oraculo.py`, `ayudas.py` y `datos_visibles.json`: el notebook de evaluación los baja del repositorio original del curso y la Fase 7 usa los del fork. Son idénticos byte a byte (SHA-256 con fines de línea LF).
- open-instruct en a4cd966: la celda 1 del notebook imprime ese commit, y `fase7_entrega.json` registra el mismo.
- La configuración (`entrega.json`, leído del fork), la semilla, el lote y la GPU (Tesla T4).

**Lo que no estaba fijado.** Los dos notebooks instalaban `transformers`, `accelerate`, `bitsandbytes`, `nltk`, `spacy`, `emoji`, `langdetect` e `immutabledict` con `pip install -U`, es decir, la última versión publicada ese día, y los metadatos no registraban sus versiones. Según las fechas de publicación en PyPI:
- **transformers** es el único que publicó versiones nuevas entre el 24-nov y el 2-dic:
  - 5.24.1: 24-nov, 16:11 UTC;
  - 5.25.0: 1-dic, 18:03 UTC;
  - 5.25.1: 2-dic, 17:29 UTC.
- Por eso, todas las sesiones con GPU del 25 al 30 de noviembre corrieron con 5.24.1: preparar, tiempo, pendiente, estrategia y entrega.
- La sesión 7 (subespacio) empezó el 1-dic a las 19:46 UTC y por eso habría corrido con 5.25.0.
- El notebook de evaluación del 2-dic corrió con 5.25.0 o 5.25.1.
- `huggingface_hub` no se instala de forma explícita. Con transformers 5.24.1 queda la versión de Colab (1.33.0, registrada el 3-dic en `fase7_preparar.json` de Drive). Con 5.25.0, pip la sube a 2.5.0 (aviso de conflicto con `datasets` en las copias del 2 y del 3-dic). Las dos cosas cambian juntas y no se pueden separar con estas corridas; `huggingface_hub` solo maneja descargas.
- torch es 2.14.1+cu130 en todas las corridas T4 que lo registran.

**Hipótesis y diagnóstico (plan en `resultados/fase7_diagnostico_validacion_plan.json`, escrito antes de correr).** La causa sería la versión de `transformers`: en fp16, un cambio en la implementación puede cambiar algunas respuestas.
- `notebooks/diagnostico_validacion.ipynb` regenera las 87 respuestas con transformers 5.24.1 y con 5.25.0. Usa un caché aparte; el caché principal de la T4 solo se lee.
- `scripts/diagnostico_validacion.py` compara las respuestas instancia por instancia con las del paso entrega, separando dos casos: cambió el texto generado, o el texto es el mismo y solo cambió el veredicto.
- Costo: 2 × 87 consultas.

**Resultados del 3 de diciembre (Colab T4).**
- **Corrida con 5.24.1** (diagnóstico): generó sus 87 respuestas en `cache_validacion_transformers-5.24.1.json`. Su salida no quedó guardada, porque la segunda corrida se hizo en el mismo notebook.
- **Corrida con 5.25.0** (diagnóstico, copia en `notebooks/ejecuciones/diagnostico_validacion_2026-12-03_transformers-5.25.0.ipynb`): **14/87 (16,1 %)**, lo mismo que el notebook de evaluación del 2-dic.
- **Notebook de evaluación con las versiones fijadas** (transformers 5.24.1; versiones impresas y guardadas en su salida): **13/87 (14,9 %)**, lo mismo que el paso entrega. Queda guardado con sus salidas en `notebooks/notebook_evaluacion.ipynb` (regla 18).
- **Familias de la primera restricción violada:** entre 5.24.1 y 5.25.0 solo cambia `letters` (6 frente a 5). El reparto dentro de las familias también cambia: `paragraphs:paragraphs2` (4) entra en la lista de las 8 restricciones más violadas solo con 5.25.0, aunque la familia `paragraphs` suma 4 en los dos casos. Por eso puede haber más de una instancia con texto distinto.
- **Conclusión agregada:** con las mismas versiones se reproduce 13/87, y con 5.25.0 se reproduce 14/87 en dos sesiones distintas. La comparación instancia por instancia, más abajo, lo confirma.
- **Comparación instancia por instancia:** falló dos veces por un error del script, no del experimento.
  - **Causa real:** en los datos los ids son enteros (`315`, partición de validación), y en la clave del caché (`Qwen/Qwen3-1.7B|b28b4bcb|315|1`: modelo, configuración, instancia, semilla) son texto. El script comparaba texto con enteros y nunca encontraba la instancia.
  - **Diagnóstico equivocado:** la primera corrección suponía que el problema era la semilla «1» de la clave, y no resolvía nada. La prueba usaba ids de texto y por eso no reproducía el fallo.
  - **Corrección:** ahora los ids se pasan a texto y la clave se lee con el formato observado: cuatro campos, el tercero es el id. Hay una prueba de punta a punta (`--solo-comparar`, con los ids reales de `dividir` y claves con ese formato) que falla con el script anterior con el mismo error de Colab y pasa con el corregido. Corrida localmente sobre las 87 claves reales de validación del caché de la primera entrega, identifica las 87 instancias.
  - Corrida en Colab sin GPU el 3-dic (commit `4356317`; copia en `notebooks/ejecuciones/diagnostico_validacion_2026-12-03_comparacion_cpu.ipynb`; resultados abajo).

**Comparación instancia por instancia (cerrada).** Resultados en `resultados/fase7_diagnostico_validacion_transformers-5_24_1.json` y `..._5_25_0.json`. La referencia son las respuestas del paso entrega del 30-nov, en el caché principal de la T4.
- **transformers 5.24.1:** las **87 respuestas son idénticas, texto por texto**, a las del paso entrega: 13/87 en los dos casos y 0 diferencias. Esto confirma de forma directa lo que solo estaba inferido por fechas: el paso entrega se generó con un entorno que produce exactamente las mismas respuestas que 5.24.1.
- **transformers 5.25.0:** **12 de 87 textos cambian** (ids 341, 354, 396, 438, 486, 510, 514, 617, 641, 715, 728 y 751).
- **Texto o veredicto:**
  - **0 instancias** tienen el mismo texto con otro veredicto. Los verificadores (a4cd966) se comportan igual; lo que cambia es el texto que genera el modelo.
  - **10 de los 12** textos distintos tienen el mismo veredicto.
  - **2 cambian de veredicto:**
    - **354** pasa de fallar (`paragraphs:paragraphs`) a aprobar. El texto diverge desde el carácter 15: con 5.24.1 el modelo copia la instrucción («your entire response should be in english…») y con 5.25.0 la cumple. Es la única instancia que cambia el resultado: **13 → 14**.
    - **438** sigue fallando, pero por otra restricción: `letters:letter_counting2` con 5.24.1 y `paragraphs:paragraphs2` con 5.25.0. Por eso `paragraphs:paragraphs2` aparecía en la lista del notebook del 2-dic, y `letters` bajaba de 6 a 5: es una reasignación de la primera restricción violada, no un fallo nuevo.
- **Dónde empiezan a divergir:** en la mayoría, a mitad del texto o más adelante (del 21 % al 100 % de la respuesta de referencia). En 396, el texto de 5.24.1 termina donde el de 5.25.0 continúa, con el mismo prefijo de 797 caracteres. En 354 y 728 la divergencia es casi inmediata (carácter 15 y 73). Es lo esperable de un cambio numérico pequeño en fp16 que, con decodificación voraz, cambia un token y desde ahí todo lo que sigue.
- **Conclusión:** la diferencia 13/87 frente a 14/87 la causa **el cambio de transformers 5.24.1 → 5.25.0** (con `huggingface_hub`, que se actualiza con él), que cambia el texto generado en 12 de 87 instancias y el veredicto en 1. No la causan los verificadores, ni los archivos del curso, ni el azar de una corrida.
  - **Consecuencia para la sesión 7 (subespacio, 1-dic, transformers inferida 5.25.0):** se confirma que las versiones generan respuestas distintas. Las 3.200 respuestas del subespacio pertenecen a otra versión que las de la estrategia (c). Esto se dice al comparar números de los dos pasos; el análisis interno del subespacio no cambia.
- **Aviso de instalación (3-dic):** pip avisa que spacy 3.8.20 fue retirada de PyPI («yanked», «incomplete due to size limit»). Con la versión fijada exacta se sigue instalando y los verificadores dan lo mismo: 0 veredictos distintos con el mismo texto. Si algún día dejara de instalarse, el notebook de evaluación fallaría en la celda 1, de forma visible.
- **Fuera de la bitácora:** estas corridas no entran en la bitácora ni en el libro de la Fase 7, porque usan cachés aparte. Son 2 × 87 consultas del diagnóstico y 87 del notebook de evaluación, con su propio caché.
- **Ejecución accidental de preparar:** la sesión del 3-dic volvió a ejecutar `preparar`. No cambió el caché (ya existía) ni generó consultas, pero reescribió `fase7_preparar.json` en Drive con el libro de ese día (19.832). El repositorio conserva el original del 25-nov (6.087), y `preparar` ya no reescribe su resultado si existe.

**Decisión (fijada en el plan antes del diagnóstico).** La validación oficial es **13/87 (14,9 %)**, la del paso entrega:
- se midió con el mismo entorno que todos los números de búsqueda de la Fase 7 (17 % y 13 %);
- era la que fijaba el plan de la Fase 7.

El 14/87 se reporta como comprobación de reproducibilidad, con su causa ya confirmada: el texto de la instancia 354 cambia con transformers 5.25.0. El notebook de evaluación con versiones fijadas reproduce 13/87. **No se ajusta nada para hacer coincidir los números.** La diferencia es de 1 de 87 instancias y no cambia ninguna conclusión. La validación no decide nada (regla 16), así que `entrega.json` no cambia.

**Corrección para que sea reproducible.** El notebook de evaluación y el lanzador fijan ahora las versiones vigentes el 30-nov (transformers 5.24.1, accelerate 1.16.0, bitsandbytes 0.50.2, nltk 3.10.4, spacy 3.8.20, emoji 2.16.0, langdetect 1.0.9 e immutabledict 4.3.1). El notebook de evaluación imprime y guarda las versiones instaladas, y los metadatos de todo resultado nuevo registran las versiones de estos paquetes (`hardware.versiones_de_paquetes`).
- **Límite:** la docente corre el notebook en el Colab de ese día. Si Colab cambia de torch o de Python y la versión fijada deja de instalarse, el número puede volver a diferir. El notebook lo deja visible con su aviso de versiones.

**Consecuencia para la sesión 7 (subespacio); confirmado el 3-dic que 5.24.1 y 5.25.0 generan respuestas distintas.** Las 3.200 respuestas del subespacio se habrían generado con otra versión que las de la estrategia (c).
- El análisis del subespacio (óptimo, óptimos locales, poda, variantes del nivel b) es internamente consistente, porque todas sus respuestas son de la misma versión.
- Las comparaciones entre números del subespacio y de (c) mezclan versiones y deben decirlo.

**Paso de temperatura (variante c, 2-dic, 0 consultas nuevas).** Las respuestas con temperatura 0,3 y 0,7 de la ganadora ya estaban en el caché: las generó el último paso del Algoritmo 3 en la estrategia (c), con 5.24.1.
- Resultado: 17 % (0,0), 13 % (0,3) y 14 % (0,7).
- McNemar exacto frente a 0,0: p = 0,125 y p = 0,375.
- No supera el margen de entrega.
- Copia en `notebooks/ejecuciones/lanzador_fase7_2026-12-02_temperatura.ipynb`; resultado en `resultados/fase7_temperatura.json` (traído de Drive el 3-dic; la huella del plan coincide con la del commit).

## 15. Semana de entrega y familias del test privado (3 de diciembre de 2026)

**Semana 16, confirmada por el monitor.** `entrega.json` pasa de la semana 11 (provisional, la que escribió la propuesta de la Fase 7 en `resultados/fase7_entrega.json`) a la **16**. La configuración no cambia. `pruebas/verificar_entrega.py` exige la semana 16 y acepta que la propuesta de la Fase 7 diga 11.
- El notebook de evaluación lee `entrega.json` del fork en GitHub cada vez que se ejecuta, y la semana no interviene en la evaluación: solo se imprime y se copia a `resultado_evaluacion.json`.
- La copia con salidas del 3-dic (`notebooks/notebook_evaluacion.ipynb`, 13/87) muestra la semana 11 porque se ejecutó antes del cambio. Su precisión sigue siendo válida y **no se vuelve a correr** (no se gasta GPU por un dato que no cambia la evaluación).

**Familias que no están en `datos_visibles.json`.** Se supone que el test privado puede traerlas.
- *Nuestro código es genérico:* el conteo de fallos del notebook de evaluación usa `Counter` sobre el prefijo de `violo`, y el resto (`src/`, `scripts/`) no tiene listas fijas de familias. `pruebas/test_notebook_evaluacion_familias.py` ejecuta el código real de las celdas de localización, evaluación y guardado con instancias sintéticas de familias desconocidas (incluidos ids sin prefijo y con varios «:») y un oráculo de reemplazo, sin GPU: no hay excepciones y `resultado_evaluacion.json` cuenta las familias nuevas.
- *Lo que no depende de nosotros:* calificar una restricción nueva exige que los verificadores la conozcan. El registro de IFEvalG de open-instruct en `a4cd966` tiene 54 ids y cubre los 50 de los datos visibles. Para otras, el constructor del `Oraculo` tiene el parámetro `registros` («Verificadores extra (el de IFBench al calificar)», según su documentación pública), cuyo formato no está documentado en ninguna fuente pública; no se averigua leyendo los internos (regla 12).
- *Pregunta para el monitor:* si la calificación con el test privado la hace la docente con su propio programa (con IFBench) o con nuestro notebook; en este último caso, qué valor de `registros` hay que pasar.
- *Si hay que cambiar el notebook:* invalida la copia con salidas del 3-dic (regla 18) y hay que volver a correrlo una vez en la T4: 87 consultas, ≈ 22,3 + 1,328 × 87 ≈ 138 s de generación según `resultados/fase7_tiempo.json`, unos 10 min de sesión con la instalación. Esa nueva corrida también mostraría la semana 16.
- *Limitación para el informe (§9):* la configuración se eligió con las familias visibles. Su rendimiento en familias nuevas no está garantizado.

## 16. Costo fijo por evaluación (informe §6.4; 3 de diciembre de 2026)

Script: `scripts/fase8_costo_fijo.py` → `resultados/fase8_costo_fijo.json` y `.md`. Pruebas: `pruebas/test_costo_fijo.py`. Sin GPU.

- **Medido (tabla A, sin modelo):** en la T4 el tiempo por consulta baja al crecer n; con n = 10 es más del doble que con n = 100. Es la evidencia directa del costo fijo por evaluación.
- **Modelo (tablas B y C):** con T(n) = a + b·n, Successive Halving con el n₀ = 2 del plan sobre los 490 vecinos pide el 7,7 % de las consultas de evaluarlos completos, pero el modelo predice el 35,1 % del tiempo. La mayor parte de ese tiempo es costo fijo. **Límite:** el menor n medido es 10, así que todo n₀ < 10 es una extrapolación (marcada con * en la tabla). En n = 10 el modelo queda por debajo de lo medido, es decir, no exagera el costo fijo en ese extremo.
- **Sesiones (tabla D):**
  - Las cuatro sesiones de la estrategia (c) tienen más segundos por consulta que la del subespacio, que hizo solo evaluaciones completas. Es consistente con el modelo.
  - Las cifras de las sesiones incluyen la carga del modelo y del caché, la sesión 4 es muy corta y en la sesión 2 hubo un aviso de memoria. Se reportan como contraste, no como medición controlada.
  - En la sesión del subespacio, lo observado supera a lo predicho en el factor que da la tabla, atribuible a la carga y a la escritura del caché.
- **Inconsistencia que se reporta:** `scripts/fase7.py` (`mostrar_estimacion`) estimaba el tiempo con `segundos_por_consulta_marginal` (la pendiente b), sin el costo fijo a. Por eso la estimación de la estrategia (5,53 h para 15.000 consultas, impresa en la copia de la sesión 3) subestimaba el tiempo de las estrategias con muchas evaluaciones pequeñas. No cambia ningún resultado (la estimación solo servía para planear sesiones) y no se corrige ahora: los notebooks guardados la muestran así. Se menciona en el informe, §6.4.

## 17. McNemar entre la configuración entregada y la anterior (3 de diciembre de 2026)

Script `scripts/fase8_mcnemar.py`, plan `resultados/fase8_mcnemar_plan.json` (corregido antes de correr: la primera versión daba como fuente `MyDrive/proyecto_oraculo/`, que es el caché original de la primera entrega; la correcta es `MyDrive/proyecto_oraculo/fase7_a4cd966/cache/cache_oraculo.json`, copiada a `cache/cache_oraculo_fase7.json`, ignorado por git). Resultado: `resultados/fase8_mcnemar.json`, sin GPU y con el control contra `fase7_entrega.json` superado. Ninguna de las dos diferencias es significativa con la prueba exacta de McNemar; se reportan los p tal cual en el informe (§7.6). Coincide con lo que dice el capítulo 2: el margen de 3 puntos es una regla práctica, no una prueba de significancia.
