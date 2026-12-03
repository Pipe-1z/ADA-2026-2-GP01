# Recocido simulado explicado para la sustentación

Versión formal: `docs/derivaciones/recocido_simulado.md`. Resultados: `resultados/fase7_variantes_sinteticas.json` (sintético) y `resultados/fase7_variantes.json` (tabla real del subespacio).

## La idea

- Es el Algoritmo 3 con dos cambios: en vez de barrer una ranura, propongo **un** cambio al azar; y si el cambio empeora, a veces lo acepto igual.
- La probabilidad de aceptar un empeoramiento Δ < 0 es exp(Δ/τ). Al principio τ es alta y acepta bastante; τ se multiplica por α < 1 en cada paso («se enfría») y al final casi solo acepta mejoras.
- Para qué sirve: para **cruzar valles** como el del contraejemplo del Algoritmo 3, donde hay que empeorar un paso para llegar al óptimo.
- Devuelvo la mejor configuración que **vi**, no la última.
- Cuidado con el nombre: esta τ es de la búsqueda, no la temperatura del modelo.

## Cuánto cuesta

- 1 evaluación inicial + 1 por propuesta: con P propuestas, **n·(1 + P) consultas solicitadas**, exacto.
- Las cobradas son n por cada configuración **distinta**: ≤ n·min(1 + P, |C|). Al enfriarse vuelve a configuraciones ya vistas que el caché no cobra; por eso en las gráficas el costo crece más lento que la cota.
- CPU: Θ(P·(m + k + n)), sin GPU.

## ¿Qué garantiza? Nada con P finito, y esto se puede demostrar

El argumento de la aguja:
- Imagino un paisaje plano, en que todo vale 0, y el algoritmo visita a lo sumo E configuraciones.
- Escondo el óptimo (la «aguja») en una que no visitaría: como todo vale 0 hasta tocar la aguja, hace exactamente el mismo recorrido y no la encuentra.
- Si el algoritmo es aleatorio, hay una configuración que visita con probabilidad ≤ E/|C|, y escondo ahí la aguja.

Esto vale para **cualquier** heurística que mire menos que todo el espacio. No depende de P ≠ NP: es falta de información.

## Preguntas de práctica

1. *¿Por qué se sortea u aunque Δ ≥ 0?* Para que el azar no dependa de los resultados: con la misma semilla, dos corridas son idénticas y el argumento de la aguja funciona.
2. *¿Qué pasa con τ → 0?* Se vuelve un ascenso aleatorio que solo acepta mejoras o empates.
3. *¿Por qué recocido y no algoritmo genético?* El recocido usa el mismo vecindario del Algoritmo 3 y ataca exactamente su debilidad (no poder empeorar). El cruce del genético necesita una población, que multiplica las evaluaciones.
4. *¿Le ganó al Algoritmo 3?* En la tabla real del subespacio, sí, con el mismo B. En el sintético, no de forma sistemática. Depende del caso: no hay un ganador general.
