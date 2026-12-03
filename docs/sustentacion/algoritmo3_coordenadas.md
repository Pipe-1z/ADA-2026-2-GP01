# Algoritmo 3 (coordenadas) explicado para la sustentación

Versión formal: `docs/derivaciones/algoritmo3_coordenadas.md`. Pruebas: `pruebas/test_derivaciones.py`.

## La idea en una frase

Muevo una perilla a la vez: con cuatro ranuras fijas, pruebo todas las opciones de la quinta y me quedo con la mejor; luego paso a la siguiente ranura. Repito por pasadas hasta que una pasada entera no mejora nada.

## Cuánto cuesta: el conteo que debo saber hacer en el tablero

- 1 evaluación para la configuración inicial.
- En cada ranura pruebo las opciones **distintas de la actual**: k − 1 (no k, como dice el enunciado). En una pasada son m·(k − 1).
- La primera pasada siempre es completa, porque solo se poda lo que ya se evaluó. Las siguientes pueden tener menos evaluaciones (poda) o no existir (convergió).
- Al final, |T| − 1 evaluaciones de temperatura.
- Cada evaluación son n consultas.

Por eso: n·[1 + m(k − 1) + |T| − 1] ≤ T ≤ n·[1 + I·m(k − 1) + |T| − 1], y con I fijo, **T = Θ(m·k·n)**. Es lineal en m, mientras que el exacto es k^m.

**Corrección al enunciado:** su fórmula O(I·k_max·n₀) no tiene la m. Con 5 ranuras fijas da igual, pero en la reducción m crece con la fórmula, así que tiene que estar.

## Cuándo funciona: ranuras independientes

Si la precisión es una suma de aportes de cada ranura, Acc = g_1(x_1) + … + g_m(x_m), elegir la mejor opción de cada ranura por separado da el óptimo. En la primera pasada cada ranura queda en su mejor opción y la segunda pasada solo lo confirma. Ni siquiera la poda estorba, porque solo poda opciones que no mejoraban.

## Cuándo falla: el contraejemplo (lo debo poder dibujar)

Dos ranuras acopladas, cada una con opciones 0 y 1. El cuadro 2 × 2 de precisiones:

| | ranura 2 = 0 | ranura 2 = 1 |
|---|---|---|
| **ranura 1 = 0** | 1/n (aquí empiezo) | 0 |
| **ranura 1 = 1** | 0 | **1 (óptimo)** |

- Desde (0, 0), cualquier cambio de **una** ranura cae a 0: el algoritmo nunca se mueve y devuelve 1/n.
- Para llegar a (1, 1) hay que cambiar **las dos a la vez**. Es un valle que hay que cruzar.
- Como n puede ser tan grande como quiera, 1/n puede ser tan pequeño como quiera: **el Algoritmo 3 no tiene razón de aproximación constante**.
- Pasa con cualquier orden, poda o número de pasadas: el problema no es la poda, es la dependencia.

## Dos causas distintas de quedarse corto (no confundirlas)

1. **Óptimo local por dependencia entre ranuras** (el contraejemplo): ningún vecino a un cambio es mejor.
2. **Poda permanente** (lo que pasó con el modelo real en el subespacio de la Fase 7): había un vecino mejor (formato = 3), pero se había podado con otra base y no se volvió a probar. Ahí el resultado ni siquiera es óptimo local.

## Preguntas de práctica

1. *¿Por qué k − 1 y no k?* Porque la opción actual ya está evaluada: es la base.
2. *¿Por qué la primera pasada es completa aunque haya poda?* Porque una opción solo se descarta después de evaluarla.
3. *¿Qué garantiza el algoritmo?* Que la precisión nunca baja, que termina en a lo sumo I pasadas y, sin poda, que lo que devuelve es un óptimo local de una ranura. Calidad: ninguna en general (contraejemplo); óptimo si las ranuras son independientes.
4. *¿Cómo escapar del valle?* Con movimientos de dos ranuras (la estrategia de la Fase 7), reinicios desde otros puntos o recocido simulado, que acepta a veces empeorar.
