# Algoritmo 3: ascenso por coordenadas guiado por trazas

Derivación formal para el informe final (Fase 8). Código: `src/oraculo_ada/algoritmos/coordenadas.py` (`ascenso_coordenadas`, `cota_consultas_coordenadas`); contraejemplo: `generar_contraejemplo_coordenadas` en `src/oraculo_ada/oraculos/sintetico.py`; pruebas de cada resultado de este documento: `pruebas/test_derivaciones.py`; reproducción del registro de la primera entrega: `pruebas/test_algoritmos.py` y `resultados/fase2_coordenadas_reproduccion.json`. Este documento no contiene resultados medidos: las tablas y figuras del informe se generan desde `resultados/`.

## 1. Entrada y operación básica

La entrada es la misma del Algoritmo 1 (`algoritmo1_backtracking.md`, Sección 1): el catálogo de m ranuras (la ranura p con k_p opciones), las n instancias y el acceso al oráculo; su tamaño es Θ(m·k + n) con k_p = k. A eso se suma el conjunto T de temperaturas de la variante (|T| = 3 en el proyecto) y dos parámetros del algoritmo: el máximo de pasadas I y el umbral de la poda.

- **Operación básica:** la consulta (una configuración sobre una instancia). Una evaluación cuesta n consultas **solicitadas**; las **cobradas** (nuevas) pueden ser menos, porque el caché no vuelve a cobrar lo ya evaluado.
- **Operación secundaria:** contar los fallos por familia en las trazas y compararlos con los de la base, O(n) por evaluación. No consulta al modelo.

## 2. Algoritmo (comportamiento original)

```
COORDENADAS(oráculo, x ← (0, …, 0), I, umbral):
  E(x) ← evaluar(x)                                   # 1 evaluación
  orden ← ranuras de mayor a menor fallos en sus familias (hipótesis de la primera entrega)
  descartadas[p] ← ∅ para toda ranura p
  para pasada = 1, …, I:
    mejoró ← falso
    para p en orden:
      base ← E(x)
      para a en opciones(p), a ≠ x_p, a ∉ descartadas[p]:     # a lo sumo k_p − 1 evaluaciones
        E(y) ← evaluar(x con x_p = a)
        si alguna familia suma ≥ umbral fallos más que en base y Acc(y) ≤ Acc(base):
          descartadas[p] ← descartadas[p] ∪ {a}                # poda permanente
      si la mejor y evaluada tiene Acc(y) > Acc(x):            # comparación estricta: en empate se queda x
        x ← y; mejoró ← verdadero
    si no mejoró: terminar las pasadas                         # convergió
  para cada temperatura t ≠ x_t:                              # |T| − 1 evaluaciones
    si Acc(x con temperatura t) > Acc(x): x ← (x con temperatura t)
  devolver x
```

## 3. Función de eficiencia (conteo de evaluaciones, paso a paso)

Sea E el número de evaluaciones. Cada una solicita exactamente n consultas, así que T_sol = n·E.

**Paso 1: configuración inicial.** 1 evaluación.

**Paso 2: una pasada.** En la ranura p se evalúan las opciones distintas de la actual que no están descartadas: a lo sumo k_p − 1. La pasada j hace E_j ≤ Σ_{p=1}^{m} (k_p − 1) evaluaciones.

**Paso 3: la primera pasada es completa.** Una opción solo se descarta **después** de haber sido evaluada, y al empezar no hay ninguna descartada. Por eso en la primera pasada se evalúan todas: E_1 = Σ_p (k_p − 1), exactamente.

**Paso 4: número de pasadas.** Se hacen I′ pasadas, con 1 ≤ I′ ≤ I: se termina antes si una pasada no mejora.

**Paso 5: temperaturas.** Exactamente |T| − 1 evaluaciones.

**Lema 1 (cotas del conteo).**

  1 + Σ_p (k_p − 1) + (|T| − 1)  ≤  E  ≤  1 + I · Σ_p (k_p − 1) + (|T| − 1).

*Demostración.* Se suman los pasos 1 a 5. Cota inferior: E_1 es exacta (paso 3) y E_j ≥ 0 para j ≥ 2. Cota superior: E_j ≤ Σ_p (k_p − 1) para cada una de las I′ ≤ I pasadas. ∎

Con k_p = k y multiplicando por n:

  n·[1 + m(k − 1) + |T| − 1]  ≤  T_sol(m, k, n)  ≤  n·[1 + I·m(k − 1) + |T| − 1].

Si I es un parámetro fijo (I = 3 en el proyecto), las dos cotas son del mismo orden:

  **T_sol(m, k, n) = Θ(m·k·n)**, y en general T_sol = O(I·m·k·n).

Las consultas cobradas cumplen T_cob ≤ T_sol (caché). La cota superior es la de `cota_consultas_coordenadas`. Con los valores del proyecto (m = 5, k = 8, n = 100, |T| = 3, I = 3), esa función da la cota que se cita en el informe.

**Cómputo en CPU.** Cada evaluación agrega O(n) operaciones para contar fallos por familia y compararlos con la base. El cómputo en CPU es Θ(E·n), del mismo orden que las consultas. En el modelo real lo domina el tiempo de GPU de las consultas (Fase 7, paso a).

**Comparación con el exacto.** El exacto evalúa |C| = k^m configuraciones (Θ(k^m·n)); el Algoritmo 3, Θ(m·k) configuraciones. El precio de pasar de exponencial a lineal en m es que no hay garantía de calidad (Sección 5).

**Correcciones a la fórmula del enunciado (§4.3):**
- El enunciado escribe Σ_{i=1}^{5} k_i evaluaciones por pasada. Son Σ (k_i − 1), porque la opción actual no se vuelve a evaluar.
- Escribe T(n₀) = O(I·k_max·n₀): falta el factor m. Con m = 5 fijo es una constante, pero cuando m es parte de la entrada (como en la reducción) debe aparecer.
- Supone k_max = 4. En el proyecto k = 8.
- Usa n₀ (una muestra) donde el método implementado evalúa sobre las n instancias de búsqueda.

## 4. Correctitud: qué garantiza el algoritmo

**Invariante (la precisión de x nunca baja).** x solo cambia cuando una evaluación da precisión **estrictamente** mayor (en las pasadas y en la temperatura). En la variante de desempate por trazas, cambia también con precisión **igual**. En los dos casos Acc(x) no disminuye. *Terminación:* hay a lo sumo I pasadas, cada una con un número finito de evaluaciones.

**Lema 2 (sin poda, lo que converge es un óptimo local de una ranura).** Con `poda = "ninguna"`, si el algoritmo termina porque una pasada no mejoró, ninguna configuración que difiera de x en una sola ranura tiene mayor precisión.

*Demostración.* En la última pasada x no cambió, así que cada barrido se hizo con la misma base x. Sin poda, en la ranura p se evaluaron todas las opciones a ≠ x_p, y ninguna dio Acc(x con x_p = a) > Acc(x), porque si no x habría cambiado. Esto vale para toda p. ∎

**Teorema 1 (con ranuras independientes basta una pasada, aun con poda).** Se dice que las ranuras son **independientes** si la precisión es aditiva: Acc(x) = Σ_p g_p(x_p) para algunas funciones g_p. Si es así, al terminar la primera pasada x es un óptimo global, con cualquier poda, umbral, criterio de poda, desempate y orden de ranuras. Con el desempate original, el algoritmo converge a más tardar en la segunda pasada.

*Demostración.* Durante el barrido de la ranura p, las demás ranuras están fijas, así que Acc(x con x_p = a) − Acc(x) = g_p(a) − g_p(x_p) no depende de las otras ranuras.
- En la primera pasada se evalúan todas las opciones de p (paso 3) y se adopta la de mayor precisión, o una empatada. Por lo tanto, después del barrido g_p(x_p) = max_a g_p(a).
- Los barridos posteriores no cambian x_p, y cambiar otras ranuras no altera g_p(x_p).
- Al terminar la pasada, cada ranura está en un máximo de su g_p, y el máximo de una suma de términos independientes es la suma de los máximos: x es óptima.
- La poda no estorba: una opción descartada tiene precisión ≤ la de la base, así que no era necesaria para alcanzar el máximo.
- En la segunda pasada ningún cambio puede mejorar estrictamente. Con el desempate original x no cambia y el algoritmo converge. ∎

**Lo que falla sin independencia.**
- *Poda.* La poda compara una opción con la base **del momento**. Cuando la base cambia en una pasada posterior, la opción descartada no se vuelve a evaluar, así que el Lema 2 deja de valer con poda: el resultado puede no ser ni siquiera un óptimo local de una ranura.
  - Es lo que ocurrió con el modelo real en el subespacio de la Fase 7. Formato = 3 se descartó en (2, 3, 1, 7, 2) por "detectable_format +5", y desde la configuración final era una mejora (`resultados/fase7_subespacio_analisis.json`, `resultados/fase7_variantes.json`; notas del informe, secciones 11 y 12).
- *Ranuras dependientes.* Sin aditividad, ni siquiera un óptimo local de una ranura (Lema 2) tiene por qué ser bueno. Lo muestra la Sección 5.

## 5. Contraejemplo construido: riesgo de óptimos locales con ranuras dependientes

**Construcción** (`generar_contraejemplo_coordenadas(m, k, n)`, con m ≥ 2, k ≥ 2 y n ≥ 2). Modelo conjuntivo con dos familias:
- h: la tienen las instancias 1, …, n − 1;
- z: la tiene la instancia n.

Las ranuras 1 y 2 están acopladas y las demás no influyen (sus opciones no rompen nada).
- Opciones 0 y 1 de las ranuras 1 y 2: solas no rompen nada.
- Opciones a ≥ 2 de las ranuras 1 y 2: rompen {h, z}.
- Interacciones (solo rompen, como exige el modelo sintético, CLAUDE.md §7.1):
  - (1, 0) + (2, 0) → {h};
  - (1, 1) + (2, 0) → {h, z};
  - (1, 0) + (2, 1) → {h, z}.

**Proposición (el paisaje).** Para toda configuración x:

  Acc(x) = 1/n si (x_1, x_2) = (0, 0);  Acc(x) = 1 si (x_1, x_2) = (1, 1);  Acc(x) = 0 en otro caso.

*Demostración.* Se revisan los casos de (x_1, x_2):
- (0, 0): solo se activa la primera interacción, que rompe h. Fallan las n − 1 instancias con h y pasa la de z: Acc = 1/n.
- (1, 1): ninguna opción ni interacción rompe nada: Acc = 1.
- (1, 0) y (0, 1): se activa una interacción que rompe {h, z}: Acc = 0.
- Si x_1 ≥ 2 o x_2 ≥ 2, esa opción rompe {h, z}: Acc = 0.
- Las ranuras 3, …, m no rompen nada, así que no cambian ningún caso. ∎

**Teorema 2 (el Algoritmo 3 queda atrapado y su razón de aproximación no está acotada).** Desde la configuración inicial por defecto x⁰ = (0, …, 0), el Algoritmo 3 devuelve una configuración con Acc = 1/n, mientras que el óptimo es 1. Esto vale con cualquier orden de ranuras, número de pasadas I, tipo de poda, umbral, criterio de poda y desempate. Converge en la primera pasada con exactamente n·[1 + m(k − 1)] consultas solicitadas (más n·(|T| − 1) si se prueban temperaturas). Como n es arbitrario, para todo γ > 0 hay un caso en que Acc(devuelta)/Acc* = 1/n < γ: el Algoritmo 3 no tiene una razón de aproximación constante.

*Demostración.* Se revisan los vecinos de x⁰ a una ranura, según la Proposición:
- Cambiar la ranura 1 o la 2 a cualquier otra opción da Acc = 0 < 1/n.
- Cambiar una ranura p ≥ 3 da 1/n, un empate.

Por lo tanto, en el barrido de cualquier ranura ninguna opción mejora estrictamente y x no cambia. En las ranuras 1 y 2 ninguna opción empata, así que el desempate por trazas no aplica. En las ranuras p ≥ 3, todas las opciones producen las mismas trazas que x⁰, así que ninguna tiene estrictamente menos fallos y el desempate tampoco mueve x.

La primera pasada no mejora y el algoritmo converge. El conteo de consultas es el del Lema 1 con I′ = 1. La poda solo puede quitar evaluaciones, así que no cambia el resultado. Con temperaturas, en el modelo sintético la temperatura no cambia el veredicto: no hay mejora estricta. ∎

**Lectura.**
- Para llegar al óptimo hay que cambiar **dos ranuras a la vez**: (0, 0) → (1, 1). Cada cambio individual pasa por un valle de precisión 0.
- Es la forma más simple de dependencia entre ranuras, y es la que motivó en la Fase 2b los movimientos de dos ranuras: desde x⁰, el par (ranura 1, ranura 2) está en el vecindario doble.
- El caso cumple la monotonía (las interacciones solo rompen), así que el Algoritmo 1 sigue siendo exacto en él (`test_contraejemplo_respeta_la_monotonia_y_el_backtracking_es_exacto`).
- Sin hipótesis P = NP no se puede esperar una garantía de una heurística polinomial: el problema es NP-difícil y, por la reducción desde 3-SAT, no se aproxima mejor que 7/8 salvo P = NP (Håstad, 2001). El Teorema 2 es más fuerte para este algoritmo concreto y no depende de ninguna hipótesis: su razón puede ser tan mala como 1/n.

## 6. Evidencia empírica (sin números en este documento)

- **Reproducción del registro real de la primera entrega desde el caché:** `resultados/fase2_coordenadas_reproduccion.json`.
- **Diagnóstico del estancamiento en el sintético calibrado** (empates y poda) y variantes: `resultados/fase2b_estrategias.json` (plan: `resultados/fase2b_plan.json`).
- **Consultas frente a la cota con tamaños crecientes:** `resultados/fase6_validacion.json`, `figuras/fase6_coordenadas.png`.
- **Modelo real**, subespacio con óptimo exacto (Fase 7, paso d):
  - el Algoritmo 3 queda por debajo del óptimo;
  - la causa fue la poda permanente;
  - sin poda, con el orden de la hipótesis, termina en el único óptimo local no global del subespacio.
  - Fuentes: `resultados/fase7_subespacio_analisis.json` y `resultados/fase7_variantes.json`.

## Referencias usadas en este documento

Håstad, J. (2001). Some optimal inapproximability results. *Journal of the ACM, 48*(4), 798–859. https://doi.org/10.1145/502090.502098
