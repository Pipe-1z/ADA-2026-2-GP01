# 9. Supuestos y Limitaciones

Este capítulo reúne los supuestos de los que dependen los resultados y los límites de lo que permiten concluir. Cada uno ya se mencionó donde aparece; aquí se presentan juntos.

## 9.1 Tamaño de las Muestras

- **Instancias de búsqueda.** Con n = {{datos.n_busqueda}}, la precisión de una configuración tiene una desviación estándar de unos {{hoeff.de_entregada_pts}} puntos cerca de {{hoeff.p_entregada}}, y la cota de Hoeffding con confianza {{hoeff.confianza}} es de ±{{hoeff.eps_1_pts}} puntos para una configuración y de ±{{hoeff.eps_C_pts}} puntos si se exige para todo el espacio a la vez (Sección 2.4). El margen de entrega de {{hoeff.margen_pts}} puntos es menor que una desviación estándar: es una regla práctica, y la comparación pareada no encontró una diferencia significativa (Sección 7.6).
- **Validación de {{datos.n_validacion}} instancias.** La precisión de validación tiene un margen parecido (±{{hoeff.eps_val_pts}} puntos con la misma confianza). Se midió después de decidir y no intervino en ninguna elección.
- **Las particiones son fijas.** Las cotas suponen que las instancias son una muestra independiente; las particiones del curso son fijas y curadas, así que las cotas son un modelo de la generalización, no una garantía sobre el conjunto de prueba.

## 9.2 Alcance de los Experimentos Reales

- **Un solo subespacio.** El óptimo exacto con el modelo real se calculó en **un** subespacio de {{sub.C}} configuraciones, con dos opciones por ranura elegidas al azar, y el Algoritmo 3 se corrió **una** vez, de forma determinista (Sección 7.4). Sus conclusiones, incluido que el azar supere al Algoritmo 3, no se generalizan al espacio completo.
- **El plan de las variantes sobre la tabla real se escribió conociendo las precisiones agregadas del subespacio.** El propio plan lo declara (`resultados/fase7_variantes_plan.json`). Los métodos y sus parámetros se fijaron antes de correr y no se cambiaron, pero quien los eligió ya sabía cuál era el óptimo y qué precisión había logrado el Algoritmo 3, así que esa comparación no es ciega (Sección 7.5).
- **Una muestra por temperatura.** Con temperatura mayor que cero la respuesta es aleatoria, y las precisiones con {{temp7.t3}} y {{temp7.t7}} son una sola muestra con la semilla fija (Sección 7.5). Otra semilla podría dar otro resultado.
- **Una corrida de la estrategia.** La mejora de {{est.inicio_p}} a {{est.mejor_p}} viene de una corrida, con una semilla para las muestras de instancias de Successive Halving (Sección 7.3). Otra semilla podría elegir otro ganador en los filtros.
- **Tiempo en la T4 con {{t4.tamanos}} tamaños de n.** El crecimiento lineal del tiempo real se observó con {{t4.ns}} instancias; los cinco tamaños o más se cumplen en las mediciones sintéticas (Sección 6.3).
- **Una sola GPU de referencia.** Todo se midió en la {{f7.gpu}} de Colab. En fp16 otra GPU genera textos distintos (Sección 7.1), así que los números no se trasladan a otro hardware sin volver a medir.

## 9.3 Versiones de Software

- **Verificadores.** Las restricciones se califican con open-instruct fijado en `a4cd966`. Con otra versión de los verificadores, la precisión de la misma respuesta puede cambiar (Sección 7.1).
- **Paquetes de Python.** Hasta la Fase 7 los notebooks instalaban la última versión publicada de transformers y de las demás dependencias, sin registrarla. Las sesiones de las Secciones 7.2 y 7.3 corrieron con transformers {{diag.v1}}. Para la validación de la entrega, que corrió en la misma sesión que el final de la estrategia, lo confirma la regeneración con esa versión, idéntica texto por texto. Para el paso pendiente, las trazas indican lo mismo, aunque la versión no quedó registrada: corrió en la sesión {{kern.s_pend}}, cuya salida guardada solo muestra la descarga del modelo, {{kern.base}}, en el paso (a), que generó respuestas con la misma instalación; la celda del paso (b) no muestra descargas porque el modelo ya estaba en la caché del Hub de esa sesión. Lo mismo indican las salidas guardadas de las sesiones {{kern.sesiones}} de la estrategia; las que no tienen copia del notebook se asignan por las fechas. Las trazas indican, en cambio, que la sesión del subespacio corrió con {{diag.v2}}, aunque la versión tampoco quedó registrada (Sección 7.4). Esas versiones cambian el texto de {{diag.textos}} de las {{datos.n_validacion}} respuestas de validación de la configuración entregada (Sección 7.6). Por eso las precisiones del subespacio no se comparan con las de la estrategia como si vinieran del mismo entorno.
- **El notebook de evaluación corre en el Colab del día.** Fija ahora las versiones que reproducen la validación oficial, pero si Colab cambia de PyTorch o de Python y alguna versión fijada deja de instalarse, el número podría volver a diferir.
- **Lotes en fp16.** El texto generado puede depender de qué otras peticiones van en el mismo lote. Las evaluaciones que se reanudaron a mitad de una sesión podrían no ser idénticas a las de una corrida sin cortes (Sección 7.1).

## 9.4 Límites del Oráculo Sintético

- **La calibración usa solo estadísticas públicas.** Los casos calibrados reproducen la precisión inicial, el resultado del Algoritmo 3 y el promedio al azar, y su óptimo se fijó en el techo que indicó el monitor (Sección 5.8). La estructura interna del problema real (qué familias rompe cada opción y cómo interactúan las ranuras) no se conoce; la del sintético es un supuesto, y el modelo real puede ser más fácil o más difícil.
- **La elección de la estrategia depende de ese supuesto.** La estrategia se eligió por su mejora media en los casos calibrados. Que con el modelo real la mejora fuera del mismo orden (Sección 8.1) es un solo caso y no valida la calibración.
- **La cota del Algoritmo 1 solo existe en el sintético.** Con el modelo real no se conoce qué familias rompe cada opción, así que no hay una cota admisible, y el algoritmo exacto con el modelo real es la fuerza bruta (Sección 4.2).
- **El techo no está verificado.** El rango de {{techo.rango}} es una comunicación del monitor {{monitor.techo}}, no un resultado de este proyecto (Sección 8.2).

## 9.5 Garantías con Supuestos que No se Cumplen del Todo

- **UCB1.** Su garantía publicada es de regret acumulado y supone recompensas independientes; aquí las instancias se recorren sin reemplazo y se mide el simple regret. Se usa como referencia, y su comportamiento se midió (Sección 5.6).
- **Successive Halving.** La cota de la probabilidad de eliminar a la mejor supera 1 en todos los tamaños medidos; lo que informa es la frecuencia observada (Sección 5.2).

## 9.6 Familias del Conjunto de Prueba Privado

La configuración se eligió con las familias de restricciones de `datos_visibles.json`. Si el conjunto de prueba privado trae familias nuevas, su rendimiento con ellas no está garantizado. El código del proyecto no tiene listas fijas de familias, y una prueba con familias desconocidas comprueba que el notebook de evaluación las cuenta sin fallar (`pruebas/test_notebook_evaluacion_familias.py`). Pero calificar una restricción nueva exige que los verificadores la conozcan: eso depende de los verificadores del curso, a través del parámetro `registros` del oráculo, cuyo formato no está documentado públicamente y no se averiguó leyendo el código interno del oráculo.
