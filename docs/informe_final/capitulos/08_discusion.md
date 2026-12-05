# 8. Discusión

## 8.1 Por Qué se Estancaba la Búsqueda

La primera entrega terminó en {{coord.config}}, con {{a4.mejor_despues}} en búsqueda con los verificadores fijados, y el Algoritmo 3 convergió sin encontrar nada mejor (Sección 7.2). La teoría del Capítulo 5 permite separar dos explicaciones, y los experimentos reales apoyan las dos.

**Las ranuras no son independientes.** Si la precisión fuera aditiva, una sola pasada del Algoritmo 3 llevaría al óptimo global, con cualquier poda, orden y desempate (Teorema 5.8). El estancamiento, por lo tanto, solo puede ocurrir si las ranuras interactúan. En el subespacio real se midieron esas interacciones de forma exacta: el efecto del formato depende del cierre ({{sub.fxc_2}} puntos con una opción del cierre y {{sub.fxc_3}} con la otra), y varias ranuras cambian el signo de su efecto según el contexto (Sección 7.4). El contraejemplo del Teorema 5.10 lleva esto al extremo, con un paisaje en que ningún cambio de una ranura mejora y el óptimo exige cambiar dos a la vez.

**La poda permanente.** El Algoritmo 3 descarta una opción comparándola con la base del momento, y no la vuelve a probar aunque la base cambie. Con ranuras acopladas, eso puede dejarlo en una configuración que ni siquiera es un óptimo local de una ranura. Es lo que ocurrió en el subespacio real: la opción {{sub.vec}} se podó con un cierre y habría sido una mejora con el otro (Sección 7.4).

**Lo que el contraejemplo predice y lo que se observó.** El Teorema 5.10 predice que, con interacciones fuertes, un método que cambia una ranura a la vez puede quedar atrapado sin importar el orden ni la poda. Con datos reales el atrapamiento es más débil. Sin poda, desde el mismo inicio, {{sub.sp.frac}} de los órdenes de ranuras llegan a una configuración óptima del subespacio; pero el orden de la primera entrega es uno de los que no lo logran, y termina en el único óptimo local no global (Sección 7.5). La predicción teórica describe el peor caso; lo observado es un caso intermedio, en que el resultado depende del orden y del punto de partida.

**Escapar del óptimo local.** La estrategia elegida en el sintético calibrado ataca las dos causas: evalúa movimientos de dos ranuras, que el Algoritmo 3 no hace, y usa Successive Halving para pagar ese vecindario de {{vec.tam}} configuraciones con pocas consultas. En el sintético mejoró en promedio {{estr5.elegida_promedio}} puntos al Algoritmo 3 (Sección 5.8). Con el modelo real, el primer filtro encontró un movimiento doble que subió la precisión en búsqueda de {{est.inicio_p}} a {{est.mejor_p}}, una mejora de {{ent.dif}} puntos (Sección 7.3). Es del mismo orden que lo previsto, pero es **una** corrida, y la mejora no es estadísticamente significativa (Sección 7.6).

## 8.2 La Distancia al Techo Indicado por el Monitor

Según el monitor, la precisión máxima alcanzable en búsqueda está entre {{techo.entre}} {{monitor.techo}}. No es un resultado de este proyecto, que no calculó el óptimo del espacio completo: hacerlo por fuerza bruta costaría {{datos.exhaustiva_consultas}} consultas (Sección 2.2). Si el techo es correcto, la mejor configuración encontrada, con {{est.mejor_p}}, queda entre {{techo.brecha_min}} y {{techo.brecha_max}} puntos por debajo. Hay tres explicaciones posibles, que no se comprobaron:

1. **El vecindario es local.** La estrategia solo mira configuraciones a dos cambios de la actual. Si el óptimo está más lejos, o el camino hacia él pasa por configuraciones peores, no lo alcanza.
2. **El filtro es ruidoso.** Con n₀ = {{est.n0}} instancias en la primera ronda, una o dos instancias no separan a configuraciones de precisión baja. En el sintético calibrado, Successive Halving con ese n₀ sobre el vecindario doble no eligió una configuración óptima en el {{sh.prob.c24_vd_n2}} de las permutaciones (Sección 5.2). El ganador del segundo filtro, con {{est.g2_p}}, pudo no ser el mejor vecino.
3. **El presupuesto se usó solo en parte.** La estrategia terminó porque el segundo filtro no mejoró, con el {{est.usadas_frac}} de su tope de consultas. Otras estrategias de la Sección 5.8, como los reinicios, gastan más presupuesto en explorar.

El Teorema 5.12 pone un límite a cualquier expectativa: ningún algoritmo que evalúe una fracción pequeña del espacio tiene, en el peor caso, una garantía de acercarse al óptimo. Por eso la configuración entregada se presenta como la mejor configuración encontrada, no como óptima.

## 8.3 Qué Está Demostrado y Qué Solo Observado

La Tabla {{tabla:demostrado}} separa los resultados del informe según su respaldo. Un resultado **demostrado** vale para todos los casos que cumplen sus hipótesis; uno **citado** se toma de la literatura, con sus supuestos; uno **observado** vale para los casos medidos, y se reporta como tal.

**Tabla {{tabla:demostrado}}**
*Respaldo de los Resultados Principales*

| Resultado | Respaldo | Alcance y dónde está |
|---|---|---|
| CONFIG-EXACTA es NP-completa y la optimización es NP-difícil | Demostrado | Reducción desde 3-SAT, para la familia con m variable (Teorema 3.3, Corolario 3.4 y Corolario 3.5) |
| No hay aproximación polinomial mejor que 7/8 salvo P = NP | Citado | Håstad (2001), aplicado por el Corolario 3.6 a la familia de la reducción |
| Una configuración al azar logra 7/8 en esperanza en esa familia | Demostrado | Proposición 3.7; es una garantía en esperanza, no un algoritmo determinista |
| El Algoritmo 1 es exacto y su cota es admisible | Demostrado | Lema 4.2 y Teorema 4.3, solo en los modelos sintéticos, donde la cota se conoce; con el modelo real no hay cota admisible (Sección 4.2) |
| Costo de peor caso del Algoritmo 1, Θ(n·\|C\|) | Demostrado y medido | Teorema 4.4; las consultas medidas coinciden exactamente con la fórmula (Capítulo 6) |
| Cuánto poda el Algoritmo 1 en casos típicos | Observado | Casos sintéticos medidos (Sección 4.2); depende del caso |
| Costo exacto de Successive Halving, con el tope de n | Demostrado y medido | Teorema 5.2 y Proposición 5.4; coincide exactamente con el conteo del código (Capítulo 6) |
| Probabilidad de que Successive Halving elimine a la mejor | Demostrado, pero no informativo; observado | La cota de la Proposición 5.5 supera 1 en los tamaños medidos; la frecuencia se midió (Sección 5.2) |
| Costo del Algoritmo 3 y óptimo local sin poda | Demostrado | Lema 5.6 y Lema 5.7 |
| Con ranuras independientes, una pasada basta | Demostrado | Teorema 5.8; las ranuras reales no lo cumplen |
| El Algoritmo 3 puede quedar arbitrariamente lejos del óptimo | Demostrado | Contraejemplo del Teorema 5.10 |
| El Algoritmo 3 se estanca con el modelo real | Observado | Un subespacio de {{sub.C}} configuraciones y una corrida (Sección 7.4) |
| Costo del recocido simulado | Demostrado | Proposición 5.11 |
| Calidad del recocido frente al Algoritmo 3 | Observado | Depende del caso: lo mejora en el subespacio real y no de forma sistemática en el sintético (Secciones 5.4 y 7.5) |
| Sin garantía con pocas evaluaciones | Demostrado | Teorema 5.12, para cualquier algoritmo |
| Garantía de UCB1 | Citado, con supuestos | Auer et al. (2002): regret acumulado, con recompensas independientes; aquí se mide el simple regret (Sección 5.6) |
| Comparación entre el reparto uniforme, Successive Halving y UCB1 | Observado | Casos sintéticos y subespacio real (Secciones 5.5 y 7.5) |
| Todos los algoritmos respetan el presupuesto B | Comprobado por pruebas | `pruebas/test_presupuesto.py` (Sección 5.7) y un caso real (Sección 7.1); no es una demostración |
| El tiempo real en la T4 crece de forma lineal con n | Observado | {{t4.tamanos}} tamaños de n (Sección 6.3) |
| La nueva configuración es mejor que la anterior | Observado, no significativo | Mejora en las dos particiones; McNemar no significativa (Sección 7.6) |

*Nota.* «Medido» indica que, además de demostrarse, la fórmula se comparó con el conteo del código en los tamaños del Capítulo 6.
