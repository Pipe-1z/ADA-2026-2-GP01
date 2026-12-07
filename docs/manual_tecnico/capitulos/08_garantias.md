# 8. Garantías, Supuestos y Límites

Este capítulo separa, para cada componente, lo que está demostrado de lo que solo se observó, como el informe (Sección 8.3 del informe). Un resultado demostrado vale para todos los casos que cumplen sus hipótesis; uno observado vale para los casos medidos.

## 8.1 Garantías y Límites de Cada Algoritmo

- **Fuerza bruta.** Devuelve una configuración óptima del espacio que recorre, con Θ(k^m·n) consultas. Con el modelo real y el espacio completo son {{datos.exhaustiva_consultas}} consultas, inviables en la T4.
- **Algoritmo 1 (backtracking).** Es exacto y su cota es admisible solo en los oráculos sintéticos y de tabla, donde se sabe qué instancias rompe cada opción. Con el modelo real no hay una cota admisible conocida. Su peor caso es el de la fuerza bruta; cuánto poda depende del caso, y se midió en los casos sintéticos.
- **Algoritmo 2 (Successive Halving).** Su costo exacto, con el tope de n instancias, está demostrado para |S| potencia de 2 (las dos reglas de sobrevivientes coinciden) y para |S| = {{g1.b.q}}·2^K, el caso con temperatura, con cada regla; coincide con el conteo del código en todos los casos probados. No garantiza elegir la mejor configuración: la cota demostrada de la probabilidad de eliminarla supera 1 en los tamaños medidos, así que no informa nada, y lo que se reporta es la frecuencia observada.
- **Algoritmo 3 (coordenadas).** Su costo O(I·m·k·n) está demostrado. Sin poda termina en un óptimo local respecto a cambiar una ranura; con ranuras independientes, una pasada basta para el óptimo global. Con ranuras que interactúan puede quedar arbitrariamente lejos del óptimo (contraejemplo del informe), y con poda permanente puede terminar en una configuración que ni siquiera es un óptimo local.
- **Recocido simulado.** Solicita exactamente n·(1 + P) consultas y cobra solo las configuraciones nuevas. No tiene garantía de optimalidad con P finito; en el contraejemplo 2×2 de la guía sale del óptimo local en todas las semillas probadas, y en los demás casos su calidad frente al Algoritmo 3 depende del caso.
- **Algoritmo 4 y UCB1.** Los tres esquemas respetan B por construcción. La garantía publicada de UCB1 (Auer et al., 2002) es de regret acumulado con recompensas independientes; aquí las instancias se recorren sin reemplazo y se mide el simple regret, así que se usa como referencia y su comportamiento se midió.
- **Estrategia de dos ranuras con filtro por Successive Halving.** No tiene garantía de optimalidad. Se eligió por su mejora media en el sintético calibrado, y con el modelo real dio una corrida, de {{est.inicio_p}} a {{est.mejor_p}} en búsqueda.
- **Presupuesto B.** Que ningún algoritmo lo supere está comprobado por pruebas en todos los valores de B probados, no demostrado.

## 8.2 Supuestos

- **Costo uniforme y resultado binario.** Cada consulta cuesta lo mismo y la evaluación de una instancia es todo o nada. El tiempo medido en la T4 añade un costo fijo por evaluación (Sección 5.1).
- **Las mismas instancias para todas las configuraciones.** Todas se comparan sobre las mismas {{datos.n_busqueda}} instancias de búsqueda; la validación se mide después y no decide nada.
- **Oráculo sintético calibrado.** Se construyó solo con estadísticas públicas y del registro de la primera entrega, con su óptimo fijado en el techo indicado por el monitor. La estructura interna del problema real no se conoce, y la elección de la estrategia depende de ese supuesto.
- **Hardware y versiones.** Los números valen para la T4, transformers {{man.transformers}} y los verificadores `a4cd966` (Capítulo 2).

## 8.3 Límites

- **Muestras pequeñas.** Con {{datos.n_busqueda}} instancias, una diferencia de pocos puntos está dentro del error de muestreo. La mejora de la configuración entregada sobre la anterior va en la misma dirección en búsqueda y en validación, pero la prueba de McNemar no la encuentra significativa (p = {{mcnemar.busqueda.p}} en búsqueda y {{mcnemar.validacion.p}} en validación).
- **Una corrida por experimento real.** La estrategia, el subespacio y las temperaturas se corrieron una vez, con semillas fijas.
- **La configuración entregada no es óptima.** Es la mejor configuración encontrada en búsqueda con el presupuesto usado.
- **Familias nuevas en el conjunto privado.** El notebook de evaluación las cuenta sin fallar, pero calificarlas depende de que los verificadores del curso las conozcan.
- **Versión de `huggingface_hub` sin registrar (mejora futura).** La celda de versiones del notebook de evaluación no incluye `huggingface_hub`, el paquete que descarga el modelo, así que la salida guardada no dice qué versión se usó. En una ejecución futura conviene agregarlo a esa lista. No se cambió en esta entrega porque el notebook conserva exactamente el código que produjo sus salidas guardadas, y `pruebas/test_notebook_evaluacion_codigo.py` lo comprueba contra la huella registrada en `resultados/fase9_notebook_evaluacion_codigo.json`.

El detalle de cada punto está en los Capítulos 8 y 9 del informe.
