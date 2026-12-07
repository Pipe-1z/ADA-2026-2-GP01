# 5. Heurísticas: Diseño, T(n) y Garantías

Los algoritmos exactos del Capítulo 4 cuestan Θ(n·k^m) consultas en el peor caso, demasiado para el modelo real (Sección 2.2). Este capítulo analiza los algoritmos que consultan solo una parte del espacio: Successive Halving (Algoritmo 2), el ascenso por coordenadas guiado por trazas (Algoritmo 3), el recocido simulado como variante del Algoritmo 3, el reparto del presupuesto entre configuraciones (Algoritmo 4) y UCB1 como su variante adaptativa. Para cada uno deduce paso a paso su función de eficiencia en consultas y dice qué garantía tiene, demostrada o citada, o demuestra que no la tiene. Al final describe cómo todos respetan el presupuesto B y compara, con el mismo presupuesto, las estrategias de mejora que se consideraron para el modelo real.

Los experimentos de este capítulo usan los oráculos sintéticos de la Sección 2.3 con m = {{datos.m}}, k = {{datos.k}} y n = {{datos.n_busqueda}}, en cuatro variantes:

- **{{var.c24}} y {{var.c28_min}}.** Casos conjuntivos cuyos parámetros se eligieron para reproducir las cifras públicas del problema real: precisión inicial {{cal.ini}}, resultado del Algoritmo 3 {{cal.coord}} y promedio al azar menor que {{cal.azar}}, con un óptimo {{cal24.opt}} o {{cal28.opt}}. Los dos óptimos corresponden al techo que el monitor indicó para el problema real {{monitor.techo}}, que no es un resultado de este proyecto. La calibración usa solo esas estadísticas y el registro de la primera entrega (`resultados/calibracion_sintetico.json` y `resultados/calibracion_sintetico_28.json`).
- **Disyuntivo.** El modelo de la reducción (Ecuación {{ec:disyuntivo}}), con interacciones.
- **Conjuntivo, toda opción rompe alguna familia** (en las tablas, «conjuntivo exigente»). Un caso conjuntivo en el que cada opción de cada ranura rompe al menos una familia, con interacciones.

En todos, la precisión es la exacta del sintético y las consultas se cuentan como con el modelo real.

## 5.1 Algoritmos y Variantes Elegidos

La guía de la segunda entrega fija para este proyecto tres algoritmos, eliminación sucesiva (Successive Halving), búsqueda local por coordenadas y reparto uniforme, y tres variantes, temperatura, una metaheurística y UCB1; cada algoritmo recibe exactamente una y el emparejamiento lo elige el equipo (Universidad de Caldas, 2026). El backtracking de la primera entrega queda como referencia exacta. Los grupos de tres integrantes aplican además una variante sobre el backtracking {{monitor.variantes}}; este trabajo es individual, así que esa pieza no le corresponde. La Tabla {{tabla:variantes}} declara el emparejamiento, y las Secciones 5.9, 5.10 y 5.11 reúnen las tres piezas con sus casos de control.

**Tabla {{tabla:variantes}}**
*Algoritmos, Variantes y Justificación*

| Algoritmo | Variante | Justificación |
|---|---|---|
| Algoritmo 2. Successive Halving (eliminación sucesiva) | Temperatura | Cambia el espacio de entrada del torneo, de C a C′ = C × T, y obliga a recalcular su costo exacto con el tope de n instancias; la guía fija el control de esta combinación (Sección 5.9). |
| Algoritmo 3. Búsqueda local por coordenadas | Recocido simulado | Usa el mismo vecindario de una ranura y ataca la debilidad demostrada del Algoritmo 3: acepta movimientos que empeoran para cruzar valles (Kirkpatrick et al., 1983). |
| Algoritmo 4. Reparto uniforme | UCB1 | Es el reparto adaptativo secuencial que propone el enunciado, con una garantía publicada (Auer et al., 2002), y la guía pide compararlo con el uniforme con varios B. |

*Nota.* Referencia exacta, fuera de las tres piezas: el backtracking (Algoritmo 1), también con la temperatura como sexta ranura (Sección 4.3), que se conserva como análisis adicional. Successive Halving aparece además como esquema adaptativo en la comparación del Algoritmo 4 (Sección 5.5), pero la variante del reparto es UCB1.

## 5.2 Algoritmo 2: Successive Halving

### Mecánica

Successive Halving (Karnin et al., 2013; Jamieson y Talwalkar, 2016) recibe una lista S de configuraciones candidatas, el número n de instancias, que actúa como tope, y el tamaño n₀ de la primera muestra. Las instancias se permutan al azar con una semilla fija, y la ronda r usa las primeras

n_r = min(n₀·2^r, n)  ({{ec:sh_nr}})

instancias de esa permutación, de modo que las muestras están anidadas. En cada ronda se evalúan los sobrevivientes, se ordenan por precisión (en empate, por su posición anterior) y pasa la mitad superior, ⌈|S_r|/2⌉. Se repite hasta que queda una configuración. Con |S| = 2^R hay exactamente R rondas y |S_r| = 2^{R−r}; en general, ⌈log₂|S|⌉. Si S es una muestra o un vecindario, |S| forma parte de la entrada del algoritmo, porque la lista se escribe; si S = C, |S| = k^m.

**Proposición 5.1 (correctitud sin error de muestreo).** Si cada ronda mide la precisión sobre las n instancias, el sobreviviente final tiene la precisión máxima en S.

*Demostración.* Invariante: al comenzar cada ronda, S_r contiene una configuración de precisión máxima en S. Al inicio S_0 = S. Si una óptima está en S_r, tiene el puntaje máximo de la ronda y queda entre las ⌈|S_r|/2⌉ primeras, o empata con otra óptima que queda. Como ⌈s/2⌉ < s para s ≥ 2, |S_r| decrece estrictamente y el ciclo termina con un sobreviviente, que por el invariante es óptimo. ∎

Con muestras, n_r < n, la precisión medida tiene error y la mejor puede eliminarse; ese riesgo se analiza al final de la sección.

### Costo Exacto con el Tope de Instancias

Si cada ronda evalúa a sus sobrevivientes desde cero, como supone el enunciado, la ronda r cuesta |S_r|·n_r consultas. Sea ρ = min(R, ⌈log₂(n/n₀)⌉) el número de rondas que no tocan el tope.

**Teorema 5.2 (costo sin reutilizar).** Con |S| = 2^R,

Q_sin = Σ_{r=0}^{R−1} 2^{R−r}·min(n₀·2^r, n) = |S|·n₀·ρ + n·(2^{R−ρ+1} − 2).  ({{ec:sh_qsin}})

*Demostración.* Se parte la suma en ρ. Cada ronda r < ρ no toca el tope y cuesta 2^{R−r}·n₀·2^r = |S|·n₀; las ρ rondas suman |S|·n₀·ρ. Cada ronda r ≥ ρ cuesta 2^{R−r}·n; con j = R − r, suman n·Σ_{j=1}^{R−ρ} 2^j = n·(2^{R−ρ+1} − 2) por la serie geométrica. ∎

Sin tope (ρ = R), el segundo término se anula y Q_sin = |S|·n₀·log₂|S|, que es la fórmula del enunciado.

**Corolario 5.3 (orden).** Si ρ ≥ 1, Q_sin = Θ(|S|·n₀·ρ) = Θ(|S|·n₀·min(log₂|S|, log₂(n/n₀))).

*Demostración.* Si ρ < R, por la definición de ρ, n ≤ n₀·2^ρ, así que 2^{R−ρ} = |S|/2^ρ ≤ |S|·n₀/n y el segundo término es a lo sumo 2·|S|·n₀. Luego |S|·n₀·ρ ≤ Q_sin ≤ |S|·n₀·(ρ + 2) ≤ 3·|S|·n₀·ρ, con c₁ = 1 y c₂ = 3. Si ρ = R el segundo término es cero. ∎

El costo es O(|S|·log|S|) «independiente de n» solo mientras no se alcanza el tope; con el tope, el número de rondas caras depende de n/n₀. Si n₀ ≥ n, todas las rondas usan las n instancias y Q_sin = n·(2|S| − 2) = Θ(|S|·n).

**Proposición 5.4 (costo con reutilización).** Como las muestras están anidadas y el oráculo no cobra dos veces la misma consulta, cada configuración paga solo hasta el n_r de la última ronda en que se evaluó. En la ronda r se eliminan 2^{R−r−1} configuraciones, y el ganador llega a la última ronda:

Q_con = Σ_{r=0}^{R−1} 2^{R−r−1}·n_r + n_{R−1} = (|S|/2)·n₀·ρ + n·(2^{R−ρ} − 1) + min(n₀·2^{R−1}, n).  ({{ec:sh_qcon}})

*Demostración.* Igual que la del Teorema 5.2, con 2^{R−r−1} en lugar de 2^{R−r}, más el ganador. ∎

Q_con es aproximadamente la mitad de Q_sin. La fórmula cerrada coincide con el conteo ronda por ronda en los {{sh.casos_formula}} casos de una rejilla de R, n₀ y n, y el código cobra exactamente Q_sin y Q_con en {{sh.casos_codigo}} corridas (`resultados/fase4_formula_sh.json`).

**Cifras del proyecto.** Con |C| = 2^{{sh.proy.rondas}}, n₀ = 1 y n = {{datos.n_busqueda}}, las muestras se duplican desde una instancia, y la primera que llega al tope es la de la ronda {{sh.proy.rho}}: ρ = {{sh.proy.rho}}. Por la Ecuación {{ec:sh_qsin}}, Q_sin = {{sh.proy.parte1}} + {{datos.n_busqueda}}·{{sh.proy.factor2}} = {{sh.proy.sin}} consultas; por la Ecuación {{ec:sh_qcon}}, Q_con = {{sh.proy.con1}} + {{sh.proy.con2}} + {{datos.n_busqueda}} = {{sh.proy.con}}. La fórmula del enunciado, sin tope, daría {{sh.proy.sin_tope}}.

### Corrección de las Cifras del Enunciado

El enunciado dice «Para |C| = 144 y n₀ = 2» y calcula «T(3840, 2) = 3840 · 2 · log₂ 3840 = 91444». La cuenta tiene cuatro problemas:

1. **Valores mezclados.** El texto anuncia un tamaño y calcula con otro, {{sh.e.C}}. Ninguno es el tamaño del espacio del curso, {{datos.C}}.
2. **Redondeo.** La expresión vale {{sh.e.formula}}; la cifra está truncada.
3. **Mitades no exactas.** {{sh.e.C}} no es potencia de 2 (log₂ = {{sh.e.log2}}), así que el algoritmo hace {{sh.e.rondas}} rondas con ⌈|S_r|/2⌉ sobrevivientes, y el conteo exacto sin tope es {{sh.e.exacto}}.
4. **Tope ignorado.** Con n₀ = 2, la ronda {{sh.e.ronda_tope}} pediría {{sh.e.nr_tope}} instancias, más de las que hay. Con el tope del enunciado el costo exacto es {{sh.e.t150_sin}} sin reutilizar y {{sh.e.t150_con}} con reutilización; con las {{datos.n_busqueda}} instancias del repositorio, {{sh.e.t100_sin}} y {{sh.e.t100_con}}. El costo sí depende de n, contra lo que afirma el enunciado.

La Tabla {{tabla:sh_cifras}} da las mismas cuentas para los otros tamaños del enunciado y para los del proyecto. El Apéndice D reúne todas las correcciones numéricas del enunciado.

**Tabla {{tabla:sh_cifras}}**
*Consultas de Successive Halving: Fórmula del Enunciado y Conteo Exacto*

| Origen | \|S\| | n₀ | Rondas | Fórmula del enunciado | Exacto sin tope | Tope de {{sh.tope_e}}: sin / con reutilizar | Tope de {{datos.n_busqueda}}: sin / con reutilizar | Tope de {{datos.n_busqueda}}, regla de la guía: sin reutilizar |
|---|---|---|---|---|---|---|---|---|
{{tabla.sh_cifras}}

*Nota.* «Fórmula del enunciado» es |S|·n₀·log₂|S| sin redondear. «Exacto» cuenta ⌈|S_r|/2⌉ sobrevivientes por ronda, la regla del proyecto. La última columna cuenta max(1, ⌊|S_r|/2⌋), la regla de la guía de la segunda entrega (Sección 5.9); las dos coinciden cuando |S| es potencia de 2. El tope de {{sh.tope_e}} instancias es el del enunciado. Fuente: `resultados/fase4_formula_sh.json` y, para la última columna, `costo_sh(…, regla="piso")`, verificado contra `resultados/control_b.json`.

### Probabilidad de Eliminar a la Mejor

**Proposición 5.5 (cota de la probabilidad de error).** Sea μ_j la precisión de la configuración j sobre las n instancias, μ* la máxima y Δ_j = μ* − μ_j. La probabilidad de que el ganador no sea óptimo es a lo sumo Σ_r P_r, con P_r = 0 si n_r = n y, en otro caso,

P_r ≤ min(1, Σ_{j=1}^{|S_r|−1} exp(−n_r·Δ_(j)²/2) / ⌈|S_r|/2⌉),  ({{ec:sh_prob}})

donde Δ_(1) ≤ Δ_(2) ≤ … son las brechas de los competidores más cercanos.

*Demostración.* Para un competidor j, la diferencia por instancia entre j y la mejor está en [−1, 1] y tiene media −Δ_j; por la desigualdad de Hoeffding (1963), que vale también para muestras sin reemplazo de una población finita, P(j iguala o supera a la mejor en n_r instancias) ≤ exp(−n_r·Δ_j²/2). La mejor sale en la ronda r solo si al menos ⌈|S_r|/2⌉ competidores la igualan o superan; por la desigualdad de Markov, esa probabilidad es a lo sumo el número esperado de tales competidores dividido entre ⌈|S_r|/2⌉, y en el peor caso los sobrevivientes son los de menor brecha. Si n_r = n la medición es exacta y vale la Proposición 5.1. La cota de la unión suma las rondas. ∎

Es el argumento de Karnin et al. (2013) adaptado a este caso. Con las brechas del proyecto, de pocos puntos, y muestras pequeñas, cada término exp(−n_r·Δ²/2) es cercano a 1, y la cota supera 1 en todos los casos medidos: no informa nada. Lo que sí informa es la frecuencia observada con {{sh.prob.reps}} permutaciones distintas de las instancias (Tabla {{tabla:sh_prob}}).

**Tabla {{tabla:sh_prob}}**
*Frecuencia con que Successive Halving No Elige una Configuración Óptima del Conjunto*

| Variante | Conjunto | \|S\| | n₀ | No elige una óptima | Pérdida media (puntos) | Cota de la Ecuación {{ec:sh_prob}} |
|---|---|---|---|---|---|---|
{{tabla.sh_prob}}

*Nota.* Entre paréntesis, el error estándar en puntos. «Vecindario doble» son los movimientos de dos ranuras desde el resultado del Algoritmo 3 (Sección 5.8). La pérdida es la diferencia de precisión entre la mejor del conjunto y la elegida. Fuente: `resultados/fase4_probabilidad_sh.json`.

El riesgo se concentra en las primeras rondas. Con evaluación todo o nada y precisiones bajas, una o dos instancias no separan a las configuraciones: en el vecindario doble de la variante {{var.c24_min}}, con n₀ = 2, Successive Halving no eligió una óptima en el {{sh.prob.c24_vd_n2}} de las permutaciones. Aumentar n₀ reduce ese riesgo en todas las variantes, a cambio de más consultas.

## 5.3 Algoritmo 3: Ascenso por Coordenadas Guiado por Trazas

### Algoritmo

Es el método de la primera entrega, extraído del notebook a `src/oraculo_ada/algoritmos/coordenadas.py` sin cambiar su comportamiento:

```
COORDENADAS(oráculo, x ← (0, …, 0), I, umbral):
  E(x) ← evaluar(x)                                    # 1 evaluación
  orden ← ranuras de mayor a menor número de fallos en sus familias, según las trazas de x
  para pasada = 1, …, I:
    para cada ranura p en orden:
      base ← E(x)
      para cada opción a ≠ x_p no descartada:            # a lo sumo k_p − 1 evaluaciones
        E(y) ← evaluar(x con x_p = a)
        si alguna familia suma ≥ umbral fallos más que en la base y Acc(y) ≤ Acc(base):
          descartar a para siempre                      # poda permanente
      si la mejor y cumple Acc(y) > Acc(x): x ← y        # en empate se queda x
    si la pasada no mejoró: terminar
  para cada temperatura t distinta de la actual:         # |T| − 1 evaluaciones
    si Acc(x con temperatura t) > Acc(x): x ← (x con t)
  devolver x
```

En el proyecto, I = {{coord.I}} y el umbral es {{coord.umbral}}. Desde el caché de la primera entrega, el código reproduce las {{coord.evaluaciones}} evaluaciones del registro en el mismo orden y con los mismos resultados, y llega a la misma configuración, {{coord.config}}, con {{coord.precision}} en búsqueda; descartó {{coord.descartadas}} opciones en {{coord.pasadas}} pasadas (`resultados/fase2_coordenadas_reproduccion.json`). Con los verificadores fijados en `a4cd966` (Sección 7.1), el camino coincide hasta la evaluación {{coord.a4.paso}}, que no está en el caché; la Sección 7.2 la completa.

### Función de Eficiencia

**Lema 5.6 (conteo de evaluaciones).** Sea E el número de evaluaciones, cada una de n consultas. Entonces

1 + Σ_p (k_p − 1) + (|T| − 1) ≤ E ≤ 1 + I·Σ_p (k_p − 1) + (|T| − 1).  ({{ec:coord_E}})

*Demostración.* Paso a paso: la configuración inicial cuesta 1 evaluación. En una pasada, la ranura p evalúa las opciones distintas de la actual que no están descartadas, a lo sumo k_p − 1, así que una pasada cuesta a lo sumo Σ_p (k_p − 1). La primera pasada cuesta exactamente eso, porque una opción solo se descarta después de evaluarla y al principio no hay ninguna descartada. Se hacen entre 1 e I pasadas. Las temperaturas cuestan |T| − 1. La cota inferior toma solo la primera pasada; la superior, I pasadas completas. ∎

Con k_p = k y multiplicando por n, las consultas solicitadas cumplen n·[1 + m(k − 1) + |T| − 1] ≤ T_sol ≤ n·[1 + I·m(k − 1) + |T| − 1]. Con I fijo, las dos cotas son del mismo orden:

T_sol(m, k, n) = Θ(m·k·n), y en general T_sol = O(I·m·k·n).  ({{ec:coord_T}})

Con los valores del proyecto, cada pasada cuesta a lo sumo {{coord.evals_pasada}} evaluaciones, y la cota superior es de {{coord.evals_cota}} evaluaciones, {{coord.cota}} consultas; la inferior, {{coord.evals_min}} evaluaciones, {{coord.cons_min}} consultas. La corrida real hizo {{coord.evaluaciones}} evaluaciones, {{coord.solicitadas}} consultas solicitadas, de las que el caché cobró {{coord.cobradas}} porque solo {{coord.distintas}} configuraciones eran distintas. Contar los fallos por familia en las trazas cuesta O(n) por evaluación en CPU, del mismo orden que las consultas, pero sin GPU.

El enunciado escribe Σ k_i evaluaciones por pasada, pero son Σ (k_i − 1), porque la opción actual no se vuelve a evaluar. Además, su T(n₀) = O(I·k_max·n₀) omite el factor m, que no es constante cuando m es parte de la entrada (Capítulo 3), y supone un k_max distinto del del catálogo (Apéndice D).

### Qué Garantiza

**Lema 5.7 (sin poda converge a un óptimo local de una ranura).** Sin poda, si el algoritmo termina porque una pasada no mejoró, ninguna configuración que difiera de x en una sola ranura tiene mayor precisión.

*Demostración.* En la última pasada x no cambió, así que cada ranura se barrió con la misma base x y, sin poda, se evaluaron todas sus opciones; ninguna mejoró estrictamente, porque si no x habría cambiado. ∎

**Teorema 5.8 (con ranuras independientes basta una pasada).** Si la precisión es aditiva, Acc(x) = Σ_p g_p(x_p) para algunas funciones g_p, al terminar la primera pasada x es un óptimo global, con cualquier poda, umbral, desempate y orden de ranuras.

*Demostración.* Durante el barrido de la ranura p las demás están fijas, así que Acc(x con x_p = a) − Acc(x) = g_p(a) − g_p(x_p) no depende de ellas. En la primera pasada se evalúan todas las opciones de p y se adopta la de mayor g_p, o una empatada; los barridos siguientes no cambian x_p ni el valor de g_p(x_p). Al terminar la pasada cada ranura está en un máximo de su g_p, y el máximo de una suma de términos independientes es la suma de los máximos. Una opción descartada tenía precisión menor o igual que la base, así que no era necesaria. ∎

Sin independencia, las dos propiedades se pierden. La poda compara una opción con la base del momento; si la base cambia en una pasada posterior, la opción descartada no se vuelve a evaluar, y el resultado puede no ser ni siquiera un óptimo local de una ranura. Con el modelo real esto ocurrió en el subespacio de la Sección 7.4. Y las ranuras reales no son independientes: en el registro de la primera entrega, una misma opción de estilo dio precisiones distintas según la opción de cierre (`resultados/registro_busqueda_recalificado_a4cd966.csv`), lo que no puede pasar con precisión aditiva.

### Contraejemplo: la Razón de Aproximación No Está Acotada

**Construcción** (`generar_contraejemplo_coordenadas(m, k, n)`, con m, k, n ≥ 2). Modelo conjuntivo con dos familias: h, que tienen las instancias 1 a n − 1, y z, que tiene la instancia n. Solo las ranuras 1 y 2 influyen:

- sus opciones 0 y 1 no rompen nada solas, y sus opciones a ≥ 2 rompen {h, z};
- las interacciones (1, 0) + (2, 0) rompen {h}, y (1, 1) + (2, 0) y (1, 0) + (2, 1) rompen {h, z}.

**Proposición 5.9 (el paisaje).** Acc(x) = 1/n si (x_1, x_2) = (0, 0); Acc(x) = 1 si (x_1, x_2) = (1, 1); y Acc(x) = 0 en cualquier otro caso.

*Demostración.* Con (0, 0) solo se activa la interacción que rompe h: fallan las n − 1 instancias con h y pasa la de z. Con (1, 1) nada se rompe. Con (1, 0) o (0, 1) se activa una interacción que rompe {h, z}. Si x_1 ≥ 2 o x_2 ≥ 2, esa opción rompe {h, z}. Las demás ranuras no rompen nada. ∎

**Teorema 5.10 (el Algoritmo 3 queda atrapado).** Desde x⁰ = (0, …, 0), el Algoritmo 3 devuelve una configuración con Acc = 1/n, mientras que el óptimo vale 1, con cualquier orden de ranuras, número de pasadas, poda, umbral y desempate. Converge en la primera pasada, con exactamente n·[1 + m(k − 1)] consultas solicitadas, más n·(|T| − 1) con temperaturas. Como n es arbitrario, para todo γ > 0 hay un caso con Acc(devuelta)/Acc* = 1/n < γ: el Algoritmo 3 no tiene una razón de aproximación constante.

*Demostración.* Por la Proposición 5.9, cambiar la ranura 1 o la 2 desde x⁰ da Acc = 0 < 1/n, y cambiar otra ranura da 1/n, un empate. Ningún cambio mejora estrictamente, así que la primera pasada no mueve x y el algoritmo converge. En las ranuras 1 y 2 ningún cambio empata, y en las demás todas las opciones producen las mismas trazas, así que tampoco el desempate por trazas mueve x. La poda solo quita evaluaciones. El conteo es el del Lema 5.6 con una pasada. ∎

Para llegar al óptimo hay que cambiar dos ranuras a la vez, de (0, 0) a (1, 1): cada cambio individual cruza un valle de precisión 0. Es la forma más simple de dependencia entre ranuras, y motivó los movimientos de dos ranuras de la Sección 5.8. El caso cumple la monotonía del Capítulo 4, así que el Algoritmo 1 sigue siendo exacto en él. El teorema no depende de ninguna hipótesis de complejidad; la NP-dureza (Capítulo 3) dice además que ninguna heurística polinomial puede garantizar más de 7/8 en general, salvo P = NP.

## 5.4 Variante del Algoritmo 3: Recocido Simulado

El recocido simulado comparte el vecindario del Algoritmo 3, el cambio de una ranura, pero acepta a veces movimientos que empeoran, con el criterio de Metropolis que Kirkpatrick et al. (1983) usaron para la optimización combinatoria. No usa poda, y su único operador es la mutación; el cruce es propio del algoritmo genético, que no se implementó.

```
RECOCIDO(oráculo, x, τ₀, α, P, semilla):
  τ ← τ₀;  A ← Acc(x);  mejor ← (x, A)                   # 1 evaluación
  repetir P veces:
    y ← x con una ranura al azar cambiada a otra opción al azar
    A_y ← Acc(y);  actualizar mejor                       # 1 evaluación
    si A_y ≥ A o u < exp((A_y − A)/τ), con u al azar en [0, 1):  x ← y;  A ← A_y
    τ ← α·τ                                               # enfriamiento geométrico
  devolver mejor
```

La τ del recocido es un parámetro de la búsqueda, no la temperatura de generación del modelo. En los experimentos, τ₀ = {{rec.tau0}}, α = {{rec.alfa}} y P = {{rec.P}}, fijados en el plan antes de correr.

**Proposición 5.11 (función de eficiencia).** El recocido hace exactamente E = 1 + P evaluaciones, así que solicita T_sol = n·(1 + P) consultas. Si D es el número de configuraciones distintas que evalúa, el caché cobra T_cob = n·D ≤ n·min(1 + P, |C|), y con presupuesto, T_cob ≤ B. En CPU, cada propuesta cuesta O(m + k + n) operaciones (elegir la ranura y la opción, copiar la configuración y leer los veredictos), en total Θ(P·(m + k + n)).

*Demostración.* La configuración inicial es una evaluación, y cada una de las P propuestas evalúa exactamente un vecino, se acepte o no. Una configuración ya evaluada no se vuelve a cobrar, y hay a lo sumo |C| distintas. ∎

Al enfriarse, el recocido vuelve a menudo a configuraciones ya evaluadas, así que D crece más despacio que 1 + P. Con P entre {{rec.costo.P_min}} y {{rec.costo.P_max}}, el cociente entre las consultas cobradas y la cota n·(1 + P) baja de {{rec.costo.coc_P_min}} a {{rec.costo.coc_P_max}}, con pendiente log-log de {{rec.costo.pend_P}} frente a P; frente a n la pendiente es {{rec.costo.pend_n}}, lineal como predice la proposición (Capítulo 6).

**Teorema 5.12 (sin garantía con pocas evaluaciones).** Sea un algoritmo, determinista o aleatorio, que evalúa a lo sumo E < |C| configuraciones distintas. Existe un caso del modelo sintético con óptimo 1 en el que la probabilidad de que el algoritmo lo encuentre es a lo sumo E/|C|. Si el algoritmo es determinista, existe un caso en que no lo encuentra nunca.

*Demostración.* Para una configuración c se arma un caso disyuntivo «aguja» en que todas las instancias pasan con c y solo con c: el par (1, c_1) hace pasar a cada instancia, e interacciones que solo rompen las anulan cuando la ranura 1 vale c_1 y alguna otra ranura difiere de c. En el caso «plano», sin aguja, Acc = 0 en todo C. Sea V el conjunto aleatorio de configuraciones que el algoritmo evalúa en el caso plano. Como Σ_{c ∈ C} Pr[c ∈ V] = E[|V|] ≤ E, existe c con Pr[c ∈ V] ≤ E/|C|. En el caso con la aguja en c, todas las respuestas coinciden con las del plano mientras no se evalúe c, así que con las mismas decisiones aleatorias el algoritmo sigue la misma trayectoria y encuentra el óptimo si y solo si c ∈ V. Si es determinista, V es fijo y basta tomar c ∉ V. ∎

El teorema vale para toda heurística que consulte menos que el espacio completo: el Algoritmo 3, el recocido, Successive Halving sobre una muestra y los reinicios. Es un límite de información, que no depende de P ≠ NP, y extiende a los algoritmos aleatorios el argumento de la Sección 2.4. Existen resultados de convergencia del recocido con enfriamiento logarítmico y tiempo ilimitado, pero no se aplican aquí: el enfriamiento implementado es geométrico y P es finito. La prueba `test_recocido_sin_garantia_aguja_fuera_de_lo_visitado` construye la aguja fuera de lo visitado y comprueba que el recocido devuelve 0.

**Medición.** La Tabla {{tabla:recocido}} compara el recocido con el Algoritmo 3 y con los reinicios con el mayor presupuesto medido. Ninguno domina: los reinicios son mejores en los dos calibrados, los dos recocidos en el conjuntivo exigente, y en el disyuntivo quedan cerca.

**Tabla {{tabla:recocido}}**
*Recocido Simulado Frente al Algoritmo 3 con B = {{rec.B_max}} Consultas*

| Variante | Algoritmo 3 | Reinicios | Recocido | Recocido desde un inicio al azar |
|---|---|---|---|---|
{{tabla.recocido}}

*Nota.* Simple regret medio en puntos (precisión óptima menos precisión de la elegida) y, entre paréntesis, porcentaje de corridas que eligen una óptima. Se midió también con B = {{rec.Bs}}. Fuente: `resultados/fase7_variantes_sinteticas.json`.

## 5.5 Algoritmo 4: Reparto Uniforme Frente a Adaptativo

Es la Parte 2 de la formalización (Ecuación {{ec:parte2}}) sobre una lista explícita S de configuraciones: con B consultas, elegir cuántas instancias n_j asignar a cada una y cuál recomendar. Se comparan tres esquemas que reciben el mismo B, usan la misma permutación de las instancias y cuentan B en consultas nuevas:

- **Uniforme.** Cada configuración recibe n_u = min(⌊B/|S|⌋, n) instancias y se elige la de mayor precisión observada. Cuesta |S|·n_u ≤ B consultas, Θ(|S|·n_u).
- **Successive Halving.** Usa el mayor n₀ entero con Q_con(|S|, n₀, n) ≤ B (Ecuación {{ec:sh_qcon}}); si ni n₀ = 1 cabe, no es factible con ese B.
- **UCB1** (Sección 5.6).

**Limitación del reparto uniforme.** Con evaluación todo o nada, una configuración con precisión real μ no acierta ninguna de sus n_u instancias con probabilidad (1 − μ)^{n_u}. Con presupuestos pequeños, muchas configuraciones quedan empatadas en 0 o en 1/n_u, y la elección entre ellas es casi al azar. Los esquemas adaptativos concentran las consultas en las configuraciones que van ganando.

**Medición.** Para cada variante se tomaron los {{rep.casos}} primeros casos y dos conjuntos: una muestra de configuraciones al azar y el vecindario doble del resultado del Algoritmo 3, con B = b·|S| para b ∈ {{{rep.mults}}} y {{rep.reps}} permutaciones de las instancias por combinación. Las métricas son la probabilidad de elegir una configuración óptima del conjunto y el simple regret, la precisión que se pierde frente a la mejor (Tabla {{tabla:reparto}} y Figura {{figura:reparto}}).

**Tabla {{tabla:reparto}}**
*Probabilidad de Elegir la Mejor y Simple Regret con el Mismo Presupuesto*

| B/\|S\| | Uniforme | Successive Halving | UCB1 |
|---|---|---|---|
| *Muestra al azar* | | | |
{{tabla.reparto_muestra}}
| *Vecindario doble* | | | |
{{tabla.reparto_vecindario}}

*Nota.* Cada celda da la probabilidad media de elegir una óptima y el simple regret medio en puntos, promediados sobre las cuatro variantes. «No factible»: con ese B no cabe ni una ronda de Successive Halving con n₀ = 1. Fuente: `resultados/fase5_reparto.json`.

**Figura {{figura:reparto}}**
*Reparto del Presupuesto sobre el Vecindario Doble, por Variante*

![Probabilidad de elegir la mejor y simple regret frente a B en el vecindario doble](../../../figuras/fase5_reparto_vecindario_doble.png)

*Nota.* Fila superior: probabilidad de elegir la mejor; fila inferior: simple regret medio, frente a B/|S| en escala logarítmica. La figura de la muestra al azar está en `figuras/fase5_reparto_muestra_128.png`. Fuente: `resultados/fase5_reparto.json`.

Los casos probados son las cuatro variantes, los dos conjuntos y los presupuestos B = b·|S| con b ∈ {{{rep.mults}}}: {{rep.combinaciones}} combinaciones, con {{rep.casos}} casos por variante y {{rep.reps}} permutaciones por caso. En todos los casos probados en que fue factible, Successive Halving tuvo mayor probabilidad de acierto y menor regret que los otros dos esquemas, también variante por variante. UCB1 igualó o superó al reparto uniforme en el promedio de las variantes en todos los presupuestos probados, pero no en cada variante: hubo {{rep.ucb1_num_excepciones}} excepciones, {{rep.ucb1_excepciones}}. Son diferencias pequeñas, de menos de un punto. Con los B más pequeños, Successive Halving no es factible y los otros dos eligen casi al azar. El costo en consultas no explica la diferencia, porque los tres gastan B: la diferencia está en dónde se gastan.

## 5.6 Variante del Algoritmo 4: UCB1

**Definición** (Auer et al., 2002, Figura 1, p. 237). Cada configuración es un brazo, y jugarlo es evaluarla en su siguiente instancia, con recompensa 1 si la respuesta cumple todas las restricciones y 0 si no. Primero se juega cada brazo una vez; después, el brazo j que maximiza

x̄_j + √(2·ln t / n_j),  ({{ec:ucb1}})

donde x̄_j es su recompensa media, n_j el número de veces que se ha jugado y t el total de jugadas. En este proyecto, un brazo que ya usó las n instancias se conoce con exactitud y no se vuelve a jugar, y al agotar B se recomienda el brazo más jugado (en empate, el de mayor media).

**Proposición 5.13 (función de eficiencia).** Con K = |S| brazos, n instancias y B ≥ K, UCB1 hace exactamente Q = min(B, K·n) consultas (y ninguna si B < K). En CPU cuesta Θ(K·(Q − K) + n + K) operaciones.

*Demostración.* Paso a paso: la inicialización juega los K brazos, t = K. Cada iteración del ciclo hace exactamente una jugada. El ciclo sigue mientras t < B y queden brazos sin agotar, es decir, mientras Σ_j n_j < K·n, porque cada brazo tiene a lo sumo n instancias. Termina cuando una de las dos condiciones se vuelve igualdad, así que el total de jugadas es min(B, K·n). Cada jugada es un par (brazo, instancia) distinto, así que todas son consultas nuevas. En CPU, cada jugada del ciclo calcula el índice de la Ecuación {{ec:ucb1}} para los K brazos y su máximo, O(K); la permutación de las instancias cuesta O(n), y la recomendación final, O(K). ∎

**Garantía publicada.** Para K brazos con recompensas en [0, 1], independientes y con la misma distribución para cada brazo, el regret esperado de UCB1 después de N jugadas es a lo sumo 8 · Σ_{i : μ_i < μ*} (ln N / Δ_i) + (1 + π²/3) · Σ_j Δ_j (Auer et al., 2002, Teorema 1, p. 237). Su alcance aquí es limitado por dos razones:

1. Es una garantía de **regret acumulado**, que acota cuántas veces se juegan los brazos malos, no de que la recomendación final sea la mejor. El objetivo del Algoritmo 4 es el simple regret, que se midió (Sección 5.5).
2. El teorema supone recompensas independientes. Aquí cada brazo recorre una permutación sin reemplazo de una población finita, así que no lo son en sentido estricto. La desigualdad en que se apoya la demostración sigue valiendo sin reemplazo (Hoeffding, 1963), pero el teorema se usa como referencia del comportamiento esperado, no como una garantía demostrada para este caso.

En consultas, UCB1 gasta lo mismo que el reparto uniforme; su diferencia está en que concentra las jugadas en los brazos con mayor índice. Su costo extra es Θ(K) operaciones de CPU por consulta, sin GPU.

## 5.7 Control del Presupuesto B en Todos los Algoritmos

Todos los algoritmos de búsqueda del proyecto reciben el presupuesto B, atendiendo la retroalimentación de la primera entrega (Apéndice E): fuerza bruta, backtracking, Successive Halving y sus usos como estrategia, el Algoritmo 3 y sus variantes, los reinicios, el recocido y los tres esquemas de reparto. El mecanismo es común (`OraculoBase.presupuesto` y `costo_evaluacion`, en `src/oraculo_ada/oraculos/base.py`):

1. Antes de cada evaluación, el algoritmo calcula cuántas consultas cobraría y comprueba que quepan en lo que queda de B.
2. Si no caben, se detiene **sin consultar** y devuelve la mejor configuración evaluada hasta ese momento, o ninguna si B no alcanzó ni para una evaluación.
3. B se cuenta de una de dos formas: en consultas **nuevas**, las que no están en el caché y cuestan GPU, o en consultas **propias** de la corrida, como si el caché empezara vacío, para comparar algoritmos sobre configuraciones que ya están evaluadas.

`pruebas/test_presupuesto.py` comprueba, para cada algoritmo y en todos los valores de B probados (desde cero hasta más que el costo sin presupuesto, incluidos los bordes n − 1, n y n + 1), que no se supera; que con un B holgado el resultado es el mismo que sin presupuesto; que con un B que no alcanza para una evaluación no se consulta nada; que la precisión devuelta es la real de la configuración devuelta; y que los presupuestos anidados se respetan cada uno.

## 5.8 Estrategias de Mejora en el Sintético Calibrado

La configuración de la primera entrega se estancó en {{coord.precision}}, y el Teorema 5.10 muestra un mecanismo posible: un óptimo local del vecindario de una ranura. Antes de gastar GPU, se compararon en el sintético estrategias para escapar de él, en tres fases, cada una con su plan escrito y subido antes de correr (`resultados/fase2b_plan.json`, `resultados/fase4_plan.json` y `resultados/fase5_plan.json`). Todas parten de la primera opción de cada ranura, como en el problema real.

### Fase 2b: Variantes del Algoritmo 3

La Tabla {{tabla:estr_2b}} muestra la precisión final de las variantes del Algoritmo 3 ({{estr2b.casos}} casos por variante, en el orden de las columnas). Las que solo cambian la poda o el desempate dejan intacto el vecindario de una ranura, y en todos los casos probados de los dos calibrados no mejoran a la original ni encuentran el óptimo. Las que salen de ese vecindario, los movimientos de dos ranuras y los reinicios desde otros puntos, sí mejoran.

**Tabla {{tabla:estr_2b}}**
*Variantes del Algoritmo 3 en el Sintético*

| Estrategia | {{var.c24}} | {{var.c28}} | Disyuntivo | Conjuntivo exigente | Consultas medias |
|---|---|---|---|---|---|
{{tabla.estr_2b}}

*Nota.* Precisión media y, entre paréntesis, porcentaje de casos en que se alcanzó el óptimo exacto. «Movimientos de dos ranuras (muestra)» evalúa una muestra de pares de ranuras con una submuestra de instancias y lleva las mejores a las n. Consultas cobradas, promedio de las cuatro variantes. Fuente: `resultados/fase2b_estrategias.json`.

### Fase 4: Successive Halving como Estrategia

La Fase 4 agregó dos usos de Successive Halving: sobre una muestra al azar del espacio, y como filtro del **vecindario doble** de la configuración a la que llega el Algoritmo 3, que tiene C(m, 2)·(k − 1)² = {{vec.pares}}·{{vec.k1}}² = {{vec.tam}} configuraciones. En este último, si el ganador del filtro mejora a la configuración actual sobre las n instancias, se adopta y se corre de nuevo el Algoritmo 3 desde él (Tabla {{tabla:estr_4}}).

**Tabla {{tabla:estr_4}}**
*Successive Halving como Estrategia de Búsqueda, sin Límite de Presupuesto*

| Estrategia | {{var.c24}} | {{var.c28}} | Disyuntivo | Conjuntivo exigente | Consultas medias |
|---|---|---|---|---|---|
{{tabla.estr_4}}

*Nota.* Como en la Tabla {{tabla:estr_2b}}. Successive Halving sobre todo C cobra exactamente las {{estr4.sh_todo}} consultas de la Ecuación {{ec:sh_qcon}}. Fuente: `resultados/fase4_estrategias.json`.

Successive Halving sobre todo el espacio llega cerca del óptimo en los calibrados, pero con más de diez veces las consultas del Algoritmo 3. El filtro del vecindario doble logra más con muchas menos consultas, porque concentra la búsqueda donde el Teorema 5.10 dice que puede estar la salida.

### Fase 5: Comparación con el Mismo Presupuesto y Elección

La Fase 5 corrió cada estrategia completa, registró su trayectoria (consultas acumuladas y mejor precisión sobre las n instancias) y la cortó en cada presupuesto B ∈ {{{estr5.Bs}}}. El criterio de elección se fijó en el plan antes de correr: con B* = {{estr5.B}} consultas, (1) son elegibles las estrategias cuya mejora media frente a la original no es negativa en ninguna de las cuatro variantes; (2) entre ellas gana la de mayor mejora media, promediada con igual peso sobre las cuatro variantes; y (3) si dos quedan a menos de una décima de punto, gana la que usa menos consultas (Tabla {{tabla:estr_5}} y Figura {{figura:estrategias}}).

**Tabla {{tabla:estr_5}}**
*Mejora Frente al Algoritmo 3 Original con B = {{estr5.B}} Consultas*

| Estrategia | {{var.c24}} | {{var.c28}} | Disyuntivo | Conjuntivo exigente | Promedio | Consultas medias sin corte | Elegible |
|---|---|---|---|---|---|---|---|
{{tabla.estr_5}}

*Nota.* Mejora media pareada en puntos de precisión frente al Algoritmo 3 original en los mismos casos. «Consultas medias sin corte»: lo que gasta la estrategia completa. Fuente: `resultados/fase5_estrategias.json`.

**Figura {{figura:estrategias}}**
*Precisión Alcanzada por Cada Estrategia Frente al Presupuesto*

![Precisión media alcanzada frente al presupuesto, por estrategia y variante](../../../figuras/fase5_estrategias.png)

*Nota.* Precisión media de la mejor configuración evaluada sobre las n instancias, con la trayectoria cortada en cada presupuesto. Fuente: `resultados/fase5_estrategias.json`.

Ganó **{{estr5.elegida}}**, con una mejora media de {{estr5.elegida_promedio}} puntos, seguida de «{{estr5.segunda}}» con {{estr5.segunda_promedio}}. Cada ronda de filtro cuesta exactamente {{estr5.ronda_filtro}} consultas; el resto es el Algoritmo 3 desde el ganador cuando se adopta. Es la estrategia que se aplicó con el modelo real (Sección 7.3).

Dos advertencias para leer estos resultados. Primero, los sintéticos calibrados reproducen las estadísticas públicas del problema, no su estructura, que no se conoce; la mejora esperada es una guía para elegir, no una predicción. Segundo, por el Teorema 5.12, ninguna de estas estrategias garantiza encontrar el óptimo: el resultado con el modelo real se reporta como la **mejor configuración encontrada**.

## 5.9 Pieza 1: Successive Halving con Temperatura

**Entrada.** El catálogo (m ranuras con k opciones), el conjunto T de temperaturas, las n instancias, n₀ y el oráculo. El tamaño de la entrada es Θ(m·k + |T| + n); la lista de candidatos es el espacio derivado C′ = C × T, con |C′| = k^m·|T| = {{g1.b.C}} configuraciones. A diferencia de |C| = {{g1.a.C}}, {{g1.b.C}} = {{g1.b.q}}·2^{{g1.b.K}} no es potencia de 2, así que las mitades no siempre son exactas y la regla de sobrevivientes cambia el costo.

**Dos reglas de sobrevivientes.** El proyecto deja pasar ⌈s/2⌉ de s candidatos (regla del techo, la de la Sección 5.2 y la usada con el modelo real en el Capítulo 7). La guía de la segunda entrega cuenta max(1, ⌊s/2⌋) (regla del piso) y fija con ella la cifra de control de este caso (Universidad de Caldas, 2026). Las dos están implementadas como parámetro explícito, `successive_halving(…, regla="techo" | "piso")`, con el techo por defecto; no se cambió ningún desempate.

**Proposición 5.14 (las dos reglas coinciden con |S| = 2^R).** Si |S| = 2^R, las dos reglas producen la misma sucesión de tamaños, 2^R, 2^{R−1}, …, 2, 1, y por tanto el mismo costo.

*Demostración.* Por inducción sobre la ronda: si |S_r| = 2^{R−r} con r < R, el tamaño es par, así que ⌈|S_r|/2⌉ = ⌊|S_r|/2⌋ = 2^{R−r−1} ≥ 1. ∎

Por eso el control (a), con {{g1.a.C}} configuraciones, n₀ = 1 y n = {{datos.n_busqueda}}, da {{g1.a.Q}} consultas con las dos reglas, la cifra Q_sin de la Ecuación {{ec:sh_qsin}}.

**Teorema 5.15 (costo exacto con |S| = 3·2^K y la regla del piso).** Sea |S| = 3·2^K, n₀ ≤ n y ρ = #{r ≤ K : n₀·2^r < n} ≤ K. Con la regla del piso hay K + 1 rondas, la ronda r tiene 3·2^{K−r} candidatos, y

Q_piso = |S|·n₀·ρ + 3·n·(2^{K−ρ+1} − 1).  ({{ec:sh_piso}})

Con la regla del techo hay una ronda más, de 2 candidatos con n instancias: Q_techo = Q_piso + 2·n.

*Demostración.* Los tamaños 3·2^{K−r} son pares para r < K, así que las dos reglas los dividen exactamente; en la ronda K quedan 3 candidatos. El piso deja ⌊3/2⌋ = 1 y termina; el techo deja ⌈3/2⌉ = 2 y necesita otra ronda. Con ρ ≤ K, esa ronda extra ya usa el tope, y cuesta 2·n. Para el piso, se parte la suma Σ_{r=0}^{K} 3·2^{K−r}·min(n₀·2^r, n) en ρ: cada ronda r < ρ cuesta 3·2^{K−r}·n₀·2^r = |S|·n₀, en total |S|·n₀·ρ; cada ronda r ≥ ρ cuesta 3·2^{K−r}·n, y con j = K − r suman 3·n·Σ_{j=0}^{K−ρ} 2^j = 3·n·(2^{K−ρ+1} − 1) por la serie geométrica. ∎

**Cifras del control (b).** Con K = {{g1.b.K}}, n₀ = 1 y n = {{datos.n_busqueda}}, ρ = {{g1.b.rho}}, y la Ecuación {{ec:sh_piso}} da Q_piso = {{g1.b.parte1}} + {{g1.b.parte2}} = {{g1.b.Q_piso}} consultas en {{g1.b.rondas_piso}} rondas, la cifra de la guía. Con la regla del techo, Q_techo = {{g1.b.Q_techo}} en {{g1.b.rondas_techo}} rondas, {{g1.b.dif}} consultas más: la ronda final de {{g1.b.ultimos_piso}} candidatos deja 1 con el piso, y 2 con el techo, que necesitan una ronda más con las {{datos.n_busqueda}} instancias (tamaños finales {{g1.b.ultimos_techo}}). El código cobra exactamente esas cifras sobre el sintético calibrado, en {{g1.b.s}} s de CPU (`resultados/control_b.json`, `logs/control_b.log`); la Tabla {{tabla:sh_cifras}} da la misma comparación para los demás tamaños. Para cualquier |S| = q·2^K con q impar, `costo_sh_impar` cuenta las rondas de la misma forma y coincide con el conteo del código en todos los tamaños probados.

**Orden y garantía.** El orden es el del Corolario 5.3, Θ(|S|·n₀·ρ), con |S| = k^m·|T|: la temperatura multiplica el costo por |T|, no lo cambia de clase. La Proposición 5.1 vale con las dos reglas, porque max(1, ⌊s/2⌋) < s para s ≥ 2 y la mitad superior siempre contiene a la primera del orden. Con muestras, la probabilidad de eliminar a la mejor se analiza en la Sección 5.2 (Karnin et al., 2013).

**Medición y resultado.** En el control (e), sobre muestras del espacio con temperatura de {{g1.e.tam.sh_temperatura}} configuraciones, las consultas medidas fueron iguales a la Ecuación {{ec:sh_piso}} en los cinco tamaños, y el tiempo de CPU creció con pendiente log-log {{g1.e.pend.sh_temperatura}} frente a |S| (Tabla {{tabla:g1_e}}). Con el modelo real, Successive Halving filtró el vecindario doble en la estrategia de la Fase 7, y la temperatura se probó al final con las respuestas ya guardadas (Sección 7.5); la mejor configuración encontrada fue {{g1.ent.sh_temperatura.config}} con temperatura {{g1.ent.sh_temperatura.temp}}, {{g1.ent.sh_temperatura.p}} en búsqueda (`entregas/entrega_sh_temperatura.json`, igual a `entrega.json`).

**Tabla {{tabla:g1_e}}**
*Consultas y Tiempo de Cada Pieza en Cinco Tamaños (Control e)*

| Pieza | Tamaños | Consultas medidas frente a T | Pendiente log-log del tiempo | µs de CPU por consulta |
|---|---|---|---|---|
{{tabla.g1_e}}

*Nota.* Mediana de {{g1.e.reps}} repeticiones por tamaño, en CPU y sin GPU. «Igual»: las consultas medidas coinciden con la T exacta en los cinco tamaños; «menor o igual»: con la cota. Fuente: `resultados/control_e.json` y `logs/control_e.log`.

## 5.10 Pieza 2: Búsqueda Local por Coordenadas con Recocido Simulado

**Entrada y T(n).** La misma del problema, Θ(m·k + n). El Algoritmo 3 solicita a lo sumo n·[1 + I·m·(k − 1) + (|T| − 1)] consultas, O(I·m·k·n) (Ecuación {{ec:coord_T}}); el recocido, exactamente n·(1 + P) (Proposición 5.11). Los dos cobran solo las configuraciones nuevas y respetan B (Sección 5.7).

**Garantía y contraejemplo.** El Algoritmo 3 garantiza solo un óptimo local de una ranura, y únicamente sin poda (Lema 5.7); con ranuras independientes basta una pasada (Teorema 5.8), y sin independencia su razón de aproximación no está acotada (Teorema 5.10). El recocido no tiene garantía con un número finito de propuestas (Teorema 5.12). Lo que sí cambia es su comportamiento en el contraejemplo, y eso mide el control (c).

**Control (c).** En el caso 2×2 del Teorema 5.10 (dos ranuras, A y B, con dos opciones cada una y n = {{datos.n_busqueda}}), desde (A1, B1) = (0, 0) la búsqueda local se queda con {{g1.c.aciertos}} acierto: cada cambio de una ranura baja a 0, así que no se mueve ({{g1.c.evaluaciones}} evaluaciones, {{g1.c.consultas}} consultas). El recocido, con τ₀ = {{g1.tau0}}, α = {{g1.alfa}} y P = {{g1.P}}, los mismos parámetros de la Sección 5.4 y sin ajustarlos al caso, acepta el paso a un vecino peor con probabilidad exp(Δ/τ) > 0 y desde ahí llega a (A2, B2) = (1, 1). Llegó al óptimo en {{g1.c.llegan}} de {{g1.c.semillas}} semillas, con una mediana de {{g1.c.mediana_prop}} propuestas y {{g1.c.consultas_rc}} consultas nuevas, porque el espacio solo tiene cuatro configuraciones (`resultados/control_c.json`, `logs/control_c.log`). El control ilustra el mecanismo y no es una garantía: en espacios grandes, con P finito, el Teorema 5.12 sigue valiendo.

**Medición y resultado.** En el control (e), con n de {{g1.e.tam.coordenadas}} en el conjuntivo exigente, el Algoritmo 3 quedó siempre bajo su cota y el recocido cobró exactamente n·(1 + P); los tiempos crecieron con pendientes log-log {{g1.e.pend.coordenadas}} y {{g1.e.pend.recocido}} frente a n (Tabla {{tabla:g1_e}}). Sobre la tabla real del subespacio de la Sección 7.4, con B = {{g1.ent.B}} y semilla {{g1.ent.semilla}} fijados antes de correr (`resultados/controles_g1_plan.json`), el recocido eligió {{g1.ent.coordenadas_recocido.config}}, {{g1.ent.coordenadas_recocido.p}}, una de las óptimas exactas del subespacio, donde el Algoritmo 3 de la primera entrega terminó en {{sub.a3.final}} con {{sub.a3.final_p}}, que ni siquiera es un óptimo local (Sección 7.4; `entregas/entrega_coordenadas_recocido.json`).

## 5.11 Pieza 3: Reparto Uniforme con UCB1

**Entrada y T(n).** Una lista S de K configuraciones, las n instancias y B. El uniforme hace K·min(⌊B/K⌋, n) consultas; UCB1, min(B, K·n) (Proposición 5.13), y en CPU Θ(K) operaciones por consulta.

**Garantía.** Para el uniforme, la desigualdad de Hoeffding (1963) da cuántas instancias por configuración bastan para que, con probabilidad 1 − δ, ninguna de las K estimaciones se aleje más de ε (Sección 2.4). Para UCB1, el regret acumulado esperado es O(Σ_i ln N/Δ_i) (Auer et al., 2002, Teorema 1), con los límites de alcance de la Sección 5.6.

**Control (d).** Sobre la tabla real del subespacio ({{sub.C}} configuraciones, óptimo {{g1.d.optimo}}), con {{g1.d.num_B}} presupuestos de {{g1.d.B_min}} a {{g1.d.B_max}} y {{g1.d.reps}} permutaciones de las instancias por presupuesto (Tabla {{tabla:g1_d}}). En todos los presupuestos probados, UCB1 tuvo un regret medio menor o igual que el uniforme. Con B = {{g1.d.B_max}}, los dos evalúan todo el subespacio y eligen una óptima. El control complementa la Tabla {{tabla:reparto}}, que usa los casos sintéticos con {{rep.reps}} permutaciones por caso.

**Tabla {{tabla:g1_d}}**
*Uniforme Frente a UCB1 en la Tabla Real del Subespacio*

| B | P(óptima), uniforme | P(óptima), UCB1 | Regret medio (puntos), uniforme | Regret medio (puntos), UCB1 |
|---|---|---|---|---|
{{tabla.g1_d}}

*Nota.* {{g1.d.reps}} permutaciones de las instancias por presupuesto (semillas 1 a {{g1.d.reps}}). Fuente: `resultados/control_d.json`; traza de B = {{g1.d.B_log}} con semilla 1 en `logs/control_d.log`.

**Medición y resultado.** En el control (e), con K = {{g1.e.K}} configuraciones del calibrado y B de {{g1.e.tam.uniforme}}, los dos esquemas gastaron exactamente su T; el tiempo de UCB1 creció con pendiente {{g1.e.pend.ucb1}} frente a B, lineal como predice Θ(K·B), y el del uniforme con {{g1.e.pend.uniforme}}, porque a esos tamaños domina su costo fijo (Tabla {{tabla:g1_e}}). Sobre la misma tabla real, con B = {{g1.ent.B}} y semilla {{g1.ent.semilla}} fijados en el plan, UCB1 recomendó {{g1.ent.uniforme_ucb1.config}}, {{g1.ent.uniforme_ucb1.p}}, la otra óptima exacta del subespacio (`entregas/entrega_uniforme_ucb1.json`).

## 5.12 Correspondencia con la Guía de la Segunda Entrega

La Tabla {{tabla:g1_guia}} relaciona cada requisito de la guía para el trabajo individual con la sección y el archivo que lo cumplen (Universidad de Caldas, 2026). El plan de los controles y de las entregas por pieza se escribió y se subió al repositorio antes de correrlos (`resultados/controles_g1_plan.json`).

**Tabla {{tabla:g1_guia}}**
*Requisitos de la Guía y Evidencia*

| Requisito de la guía | Dónde | Evidencia |
|---|---|---|
| Tres algoritmos, una variante cada uno | Sección 5.1, Tabla {{tabla:variantes}} | `resultados/controles_g1_plan.json` (emparejamiento) |
| Control (a): SH sobre {{g1.a.C}} configuraciones | Sección 5.9 | `resultados/control_a.json`, `logs/control_a.log` |
| Control (b): SH con temperatura, {{g1.b.Q_piso}} consultas | Sección 5.9, Tabla {{tabla:sh_cifras}} | `resultados/control_b.json`, `logs/control_b.log` |
| Control (c): contraejemplo 2×2, búsqueda local frente a recocido | Sección 5.10 | `resultados/control_c.json`, `logs/control_c.log` |
| Control (d): UCB1 frente a uniforme con varios B | Sección 5.11, Tablas {{tabla:reparto}} y {{tabla:g1_d}} | `resultados/control_d.json`, `logs/control_d.log` |
| Control (e): tiempo de cada pieza en cinco tamaños frente a T(n) | Secciones 5.9, 5.10 y 5.11, Tabla {{tabla:g1_e}} | `resultados/control_e.json`, `logs/control_e.log` |
| Un `entrega.json` por algoritmo con su variante | Secciones 5.9, 5.10 y 5.11 | `entregas/`, `pruebas/test_entregas_piezas.py` |
| Logs de ejecución (podas, caminos) | Manual técnico | `logs/`, `scripts/logs_ejecucion.py` |
| Código ejecutable con datos nuevos | Manual técnico, README | `scripts/correr_con_datos.py` |
| Retroalimentación de la primera entrega corregida | Apéndice E | `docs/correcciones_primera_entrega.md` |
