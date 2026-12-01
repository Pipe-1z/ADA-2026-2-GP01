# Subespacio real: explicación para la sustentación

**¿Qué se hizo?** Se tomaron 2 opciones por ranura al azar (32 configuraciones) y se midieron todas con el modelo. Así se conoce el óptimo exacto de ese pedacito y se puede ver qué tan lejos queda cada método.

**¿Por qué el Algoritmo 3 no llegó al óptimo?** No fue un óptimo local. Es como descartar una llave porque no abrió la puerta cuando la cerradura estaba trabada: después se arregló la cerradura, pero la llave ya estaba en la basura. Con el cierre 2, la opción formato 3 no ayudaba y se podó **para siempre**. Luego el algoritmo cambió a cierre 3, donde formato 3 sí ayuda, pero ya no la volvió a probar.

**¿Qué diferencia hay con un óptimo local?** En un óptimo local todos los vecinos a un cambio son peores o iguales. Aquí había un vecino mejor: el problema es la poda permanente sumada a que las ranuras dependen unas de otras (formato y cierre).

**¿Un método más simple le ganó?** En este subespacio, elegir 7 configuraciones al azar da en promedio mejor resultado que las 7 que evaluó el Algoritmo 3. Es un solo caso; no prueba que sea peor en general.

**¿Se puede usar backtracking con el modelo real?** No de forma útil: la cota que usamos en la tabla se calcula sabiendo ya todos los resultados. Sirve para comprobar que el algoritmo es correcto, no para ahorrar consultas.

Cifras: `resultados/fase7_subespacio_analisis.json`.
