# 4. Funcionamiento

## 4.1 Algoritmos Implementados

La Tabla {{tabla:algoritmos}} resume los algoritmos: dónde está cada uno, cuántas consultas hace como máximo y qué devuelve. La operación básica es una **consulta**, es decir, una respuesta del modelo a una instancia, porque es lo que cuesta tiempo de GPU. m es el número de ranuras, k el de opciones por ranura, n el de instancias e I el de pasadas. Las deducciones paso a paso están en el informe (Capítulos 4 y 5 del informe) y en `docs/derivaciones/`.

**Tabla {{tabla:algoritmos}}**
*Algoritmos, Costo en Consultas y Resultado*

| Algoritmo | Archivo y función | Consultas, peor caso | Devuelve |
|---|---|---|---|
| Fuerza bruta | `fuerza_bruta.py`, `fuerza_bruta` | Θ(k^m·n) | Una configuración óptima del espacio recorrido |
| Algoritmo 1: backtracking con poda por cota superior | `backtracking.py`, `backtracking` | Θ(k^m·n); en los casos medidos, mucho menos | Una configuración óptima, solo con un oráculo con cota conocida (sintético o tabla); además, nodos explorados y podados por nivel |
| Algoritmo 2: Successive Halving | `successive_halving.py`, `successive_halving` | Costo exacto con el tope de n instancias, `costo_sh` (Teorema 5.2 del informe y Teorema 5.15 del informe), con cualquiera de las dos reglas de sobrevivientes | El ganador del torneo, sin garantía de que sea el mejor |
| Algoritmo 3: ascenso por coordenadas guiado por trazas | `coordenadas.py`, `ascenso_coordenadas` | O(I·m·k·n) (Lema 5.6 del informe) | La mejor configuración encontrada y el registro de cada evaluación |
| Variante del Algoritmo 3: recocido simulado | `recocido.py`, `recocido_simulado` | Una evaluación de n instancias por propuesta | La mejor configuración evaluada |
| Algoritmo 4: reparto uniforme, Successive Halving y UCB1 | `reparto.py`, `reparto_uniforme`, `reparto_sh`, `reparto_ucb1` | A lo sumo B | La configuración elegida de un conjunto dado de candidatas |
| Estrategia de mejora: dos ranuras con filtro por Successive Halving | `estrategias.py`, `dos_ranuras_sh` | Acotado por B | La mejor configuración encontrada tras los movimientos de una y de dos ranuras |

*Nota.* «Óptima» se refiere al oráculo con que se corre el algoritmo. Con el oráculo real no hay una cota admisible conocida, así que el Algoritmo 1 solo se usa allí sobre el subespacio cuyas respuestas ya están medidas (Sección 4.2 del informe).

Para la segunda entrega, que en el trabajo individual pide tres algoritmos con una variante cada uno, las piezas son Successive Halving con temperatura (la lista de candidatos es C × T), el Algoritmo 3 con recocido simulado y el reparto uniforme con UCB1; el backtracking queda como referencia exacta (Secciones 5.9, 5.10 y 5.11 del informe). No hay módulos aparte para las piezas: cada una combina las funciones de la tabla, y `scripts/controles_g1.py` y `scripts/correr_con_datos.py` las corren juntas.

El Algoritmo 3 es el de la primera entrega: `ascenso_coordenadas` reproduce exactamente las decisiones del notebook de búsqueda a partir del caché (`scripts/fase2_reproducir_coordenadas.py`). Sus parámetros por defecto son los del notebook (`max_pasadas`, `umbral_traza`, la hipótesis ranura → familias, poda permanente y empate a favor de la opción actual), y las variantes se eligen con `poda`, `criterio_poda`, `desempate`, `orden` y `movimientos_dobles`.

## 4.2 Control del Presupuesto B

Todos los algoritmos de búsqueda reciben el presupuesto B en el parámetro `presupuesto` (o `B` en los esquemas de reparto) y su modo de conteo en `modo_presupuesto`. El mecanismo es común y está en `OraculoBase`:

1. El algoritmo abre el presupuesto con `with oraculo.presupuesto(B, modo) as tope:`. Con `B = None` no hay límite propio.
2. Antes de cada evaluación, el oráculo calcula con `costo_evaluacion` cuántas consultas cobraría y comprueba que quepan en lo que queda de B. Si no caben, lanza `PresupuestoAgotado` **antes** de consultar al modelo.
3. El algoritmo atrapa esa excepción, se detiene y devuelve la mejor configuración que alcanzó a evaluar, con `presupuesto_agotado = True`, o ninguna si B no alcanzó ni para una evaluación.

B se cuenta de dos formas:

- **`"nuevas"`** (por defecto): las consultas que no están en el caché, que son las que cuestan GPU. Es el modo de la Fase 7.
- **`"propias"`**: las consultas de la corrida como si el caché empezara vacío. Sirve para comparar algoritmos sobre configuraciones que ya están evaluadas, como en el subespacio real, donde todas las respuestas están en el caché y el modo `"nuevas"` no cobraría nada.

Los presupuestos se pueden anidar: una estrategia con su B llama a Successive Halving con el suyo, y cada uno atrapa solo su propia excepción (`tope_id`). Además, en la Fase 7 el libro de consultas impone un tope absoluto acumulado entre sesiones (`fijar_tope_absoluto`).

La Tabla {{tabla:agotado}} indica qué devuelve cada algoritmo cuando B se agota.

**Tabla {{tabla:agotado}}**
*Qué Devuelve Cada Algoritmo cuando B No Alcanza*

| Algoritmo | Resultado al agotarse B |
|---|---|
| Fuerza bruta y Algoritmo 1 | La mejor hoja evaluada (`None` si ninguna); ya no garantiza el óptimo |
| Algoritmo 2 | El líder de la última ronda terminada; si la primera no terminó, la de mejor puntaje entre las evaluadas |
| Algoritmo 3, sus variantes y los reinicios | La mejor configuración evaluada sobre todas las instancias; en los reinicios, B vale para todas las corridas juntas |
| Recocido simulado | La mejor configuración evaluada |
| Reparto uniforme | Usa min(⌊B / \|S\|⌋, n) instancias por candidata, así que no supera B |
| Reparto con Successive Halving | Usa el mayor n₀ cuyo costo cabe en B; si ni con n₀ = 1 cabe, informa que no es factible |
| UCB1 | Juega hasta agotar B y recomienda el brazo más jugado; necesita B ≥ \|S\| |

`pruebas/test_presupuesto.py` comprueba, para cada algoritmo y en todos los valores de B probados, que no se supera B; que con un B holgado el resultado es el mismo que sin presupuesto; que con un B que no alcanza para una evaluación no se consulta nada; que la precisión devuelta es la de la configuración devuelta, y que los presupuestos anidados se respetan cada uno (Sección 5.7 del informe).

## 4.3 Flujo de un Experimento

Cada experimento sigue los mismos pasos, para que los resultados sean reproducibles y los parámetros no se ajusten a la vista de los datos:

1. **Plan.** El script escribe en `resultados/` un plan con las estrategias, los parámetros, las semillas, el presupuesto y el criterio de elección (`experimentos/plan.py`). El plan se sube a git antes de correr; `exigir_plan_en_git` se niega a continuar si no está en un commit o tiene cambios, y el resultado guarda el commit y la huella `SHA-256` del plan.
2. **Ejecución.** Todo lo aleatorio (puntos de partida, muestras de instancias, permutaciones) sale de `random.Random(semilla)` con una semilla fija.
3. **Resultado.** `registro.py` guarda el resultado con sus parámetros, su semilla, el hash de git del código, la versión de open-instruct y el hardware.
4. **Figuras y documentos.** Los scripts de figuras leen solo `resultados/`, y el informe y este manual toman sus números de `scripts/informe/valores.py` (Sección 5.5).

## 4.4 Experimentos con el Modelo Real (Fase 7)

`scripts/fase7.py` divide los experimentos con el modelo en pasos que se pueden retomar: `preparar` (sin GPU), `tiempo`, `pendiente`, `estrategia`, `subespacio`, `temperatura` y `entrega`, más `estado`, `exportar` y `verificar`, que no usan GPU. Sin `--confirmar`, cada paso solo muestra cuántas consultas nuevas y cuánto tiempo gastaría; con `--confirmar` corre con un tope de consultas nuevas. Las respuestas quedan en el caché de Drive, así que si Colab corta la sesión basta con volver a ejecutar el mismo paso: lo ya evaluado no se vuelve a cobrar y el libro de consultas cuenta el tope sobre todas las sesiones. El paso `preparar` crea el caché recalificado con `a4cd966` en una carpeta nueva de Drive, sin modificar el original.
