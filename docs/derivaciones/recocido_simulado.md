# Variante del Algoritmo 3: recocido simulado

Derivación formal para el informe final (Fase 8). Código: `src/oraculo_ada/algoritmos/recocido.py` (`recocido_simulado`). Pruebas de cada resultado de este documento: `pruebas/test_derivaciones.py`. Las pruebas del control de B están en `pruebas/test_presupuesto.py` y las de reproducibilidad en `pruebas/test_tabla.py`.

Experimentos:
- Nivel (a), sintético: `scripts/fase7_variantes_sinteticas.py` → `resultados/fase7_variantes_sinteticas.json`, con los planes `..._plan.json` y `..._plan_2.json`.
- Nivel (b), tabla real: `scripts/fase7_variantes.py` → `resultados/fase7_variantes.json`.

Este documento no contiene resultados medidos.

## 1. Por qué es la variante del Algoritmo 3

El enunciado (§4.5) propone una metaheurística, recocido simulado o algoritmo genético, «con operadores de mutación y cruce sobre la tupla de 5 instrucciones». Se eligió el recocido como variante del Algoritmo 3 por cuatro razones:
- Comparte su vecindario: el cambio de una ranura.
- Ataca directamente su debilidad: acepta a veces movimientos que empeoran, que es lo necesario para atravesar un valle como el del contraejemplo (`algoritmo3_coordenadas.md`, Sección 5).
- No usa poda.
- Su único operador es la mutación. El cruce es propio del algoritmo genético, que no se implementa.

El criterio de aceptación es el de Metropolis, tal como lo usaron Kirkpatrick, Gelatt y Vecchi (1983) para la optimización combinatoria.

## 2. Algoritmo

Parámetros:
- τ₀ > 0: temperatura inicial;
- 0 < α ≤ 1: factor de enfriamiento;
- P ≥ 0: número de propuestas;
- semilla de la búsqueda;
- presupuesto B.

La τ del recocido es un parámetro de la búsqueda, no la temperatura de generación del modelo, que queda fija en la de la configuración inicial.

```
RECOCIDO(oráculo, x, τ₀, α, P, semilla):
  rng ← Random(semilla); τ ← τ₀
  A ← evaluar(x); mejor ← (x, A)                    # 1 evaluación
  repetir P veces:
    p ← ranura al azar (entre las que tienen más de una opción)
    a ← opción al azar de p distinta de x_p
    y ← x con x_p = a
    u ← rng.random()                                 # se sortea siempre (el azar no depende de Δ)
    A_y ← evaluar(y); actualizar mejor               # 1 evaluación
    Δ ← A_y − A
    si Δ ≥ 0 o u < exp(Δ / τ): x ← y; A ← A_y        # Metropolis
    τ ← max(α·τ, 10⁻¹²)                              # enfriamiento geométrico
  devolver mejor
```

Con presupuesto B, antes de cada evaluación se comprueba que su costo no supere lo que queda de B; si no alcanza, se detiene y devuelve la mejor configuración evaluada (regla 17).

## 3. Función de eficiencia, paso a paso

Sea E el número de evaluaciones y D el número de configuraciones **distintas** evaluadas.

1. Configuración inicial: 1 evaluación.
2. Cada propuesta: exactamente 1 evaluación, la del vecino y. Haya o no aceptación, el ciclo hace P propuestas (si B no lo detiene antes).
3. E = 1 + P, y las consultas solicitadas son **T_sol = n·(1 + P)**, exactamente.
4. Las consultas cobradas (nuevas) son n·D: una configuración ya evaluada no se vuelve a cobrar, y cada configuración distinta se evalúa sobre las n instancias. Como D ≤ E y D ≤ |C|:

  **T_cob = n·D ≤ n·min(1 + P, |C|)**, y con presupuesto, T_cob ≤ B.

5. **Cómputo en CPU por propuesta:**
   - elegir la ranura: O(1), con la lista de ranuras mutables precalculada en O(m);
   - armar la lista de opciones distintas de la actual: O(k);
   - copiar la configuración: O(m);
   - evaluar: O(n) operaciones fuera de la GPU, para leer los veredictos;
   - aceptación: O(1).

   Total: **Θ(P·(m + k + n))** operaciones en CPU, que no son consultas.

En términos de la entrada y del parámetro P: **T(m, k, n; P) = Θ(n·P)** consultas solicitadas. P no depende de |C|. Para comparar con el Algoritmo 3 con el mismo costo, basta tomar P del orden de I·m·(k − 1).

**Por qué la cota de las cobradas no se alcanza en la práctica.** Al enfriarse, el recocido acepta casi solo movimientos que no empeoran y vuelve a menudo a configuraciones ya evaluadas, que el caché no cobra. Por eso D crece más despacio que 1 + P. La pendiente medida está en `resultados/fase7_variantes_sinteticas.json` y en `figuras/fase7_recocido_costo.png`.

## 4. Garantía: no hay una garantía de calidad con P finito

**Teorema 3 (cota inferior para cualquier búsqueda con pocas evaluaciones).**
- Sea un algoritmo (determinista o aleatorio) que evalúa a lo sumo E configuraciones distintas, con E < |C|. Entonces existe un caso del modelo sintético en que el óptimo vale 1 y la probabilidad de que el algoritmo lo encuentre es a lo sumo E/|C|.
- Si el algoritmo es determinista (por ejemplo, el recocido con una semilla fija), existe un caso en que no lo encuentra nunca.

*Construcción («aguja»).* Para una configuración c se arma un caso disyuntivo en que todas las instancias pasan con c y solo con c: el par (1, c_1) hace pasar a cada instancia, e interacciones que solo rompen anulan todas las instancias cuando la ranura 1 vale c_1 y alguna otra ranura difiere de c. En el caso «plano», sin aguja, Acc = 0 en todo C.

*Demostración.* Se corre el algoritmo en el caso plano y se llama V al conjunto aleatorio de configuraciones que evalúa, con |V| ≤ E.
- Se cumple Σ_{c ∈ C} Pr[c ∈ V] = E[|V|] ≤ E. Entonces existe c con Pr[c ∈ V] ≤ E/|C|.
- En el caso con la aguja en c, todas las respuestas coinciden con las del caso plano mientras no se evalúe c, así que con las mismas decisiones aleatorias el algoritmo recorre la misma trayectoria.
- Encuentra el óptimo si y solo si c ∈ V, lo que ocurre con probabilidad ≤ E/|C|.
- Si el algoritmo es determinista, V es fijo, y basta tomar c ∉ V. ∎

Para el recocido, E = 1 + P. La prueba `test_recocido_sin_garantia_aguja_fuera_de_lo_visitado` construye la aguja fuera de lo visitado y comprueba que el recocido devuelve 0.

**Lectura.**
- El Teorema 3 vale para toda heurística que consulte menos que todo el espacio: Algoritmo 3, recocido, Successive Halving con muestras, reinicios.
- Es un límite de información, que no depende de P ≠ NP: con pocas evaluaciones no se puede saber dónde está la aguja.
- Existen resultados de convergencia asintótica del recocido con enfriamientos logarítmicos y tiempo ilimitado. No se usan aquí: el enfriamiento implementado es geométrico y P es finito, así que el recocido de este proyecto es una heurística sin garantía de calidad, igual que el Algoritmo 3.
- Lo que se mide es su comportamiento con el mismo B que las demás estrategias: nivel (a) sintético, nivel (b) con la tabla real del subespacio.

**Límite frío.** Con τ → 0 la regla de Metropolis acepta solo Δ ≥ 0. El recocido se vuelve un ascenso por coordenadas aleatorio que, a diferencia del Algoritmo 3, propone una sola opción al azar (no barre la ranura) y **sí** se mueve en los empates (`test_recocido_frio_es_ascenso_y_caliente_acepta_peores`).

## Referencias usadas en este documento

Kirkpatrick, S., Gelatt, C. D., Jr., & Vecchi, M. P. (1983). Optimization by simulated annealing. *Science, 220*(4598), 671–680. https://doi.org/10.1126/science.220.4598.671
