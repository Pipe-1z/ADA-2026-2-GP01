# 7. Experimentos con el Modelo Real

Este capítulo reúne los experimentos con el modelo real ({{f7.modelo}} en fp16) en Google Colab con una GPU {{f7.gpu}}. Tienen tres objetivos: completar el camino del Algoritmo 3 con los verificadores fijados, aplicar la estrategia de mejora elegida en el sintético (Sección 5.8) y medir, en un subespacio pequeño, qué tan lejos queda cada algoritmo del óptimo exacto. Todo el plan, con sus topes de consultas, semillas y criterio de entrega, se escribió y se subió al repositorio el {{f7.plan_fecha}}, antes de la primera corrida (`resultados/fase7_plan.json`), y no se cambió a la vista de los resultados.

## 7.1 Entorno y Reproducibilidad

**Hardware y versiones.** Todas las respuestas del modelo que usa este capítulo, y la medición de tiempo de la Sección 6.3, se generaron en la {{f7.gpu}} de Colab, con PyTorch {{f7.torch}} y lotes de {{f7.lote}} instancias. La GPU local ({{hw.local}}) solo se usó para pruebas rápidas, con un caché aparte, porque en fp16 otra GPU puede generar textos distintos: en la verificación inicial, de {{hw.respuestas}} respuestas de {{hw.configs}} configuraciones generadas sin caché en las dos GPU, solo {{hw.identicas}} tuvieron el mismo texto, y en cada configuración cambió el veredicto de a lo sumo {{hw.max_veredictos}} instancia (`resultados/fase0_resumen.json`).

**Por qué los verificadores quedan fijados en `a4cd966`.** Las restricciones se califican con los verificadores de open-instruct (Allen Institute for AI, 2026). Los notebooks de la primera entrega clonaban la versión más reciente de ese repositorio, y sus verificadores cambiaron después. Al recalificar con el commit `a4cd966` las {{a4.salidas}} respuestas guardadas en el caché de la primera entrega, sin generar ninguna, cambian {{a4.distintos}} veredictos ({{a4.por_restriccion}}), en {{a4.instancias}} instancias; {{a4.filas}} de las {{a4.filas_total}} filas del registro de búsqueda bajan un punto (`resultados/fase0_verificacion_cache.json`). La configuración de la primera entrega sigue siendo la mejor de su registro, pero su precisión en búsqueda pasa de {{a4.mejor_antes}} a {{a4.mejor_despues}}; la validación no cambia ({{a4.val}}). Desde entonces el proyecto usa `a4cd966` en todos los entornos, aunque la docente no lo exige: sin esa versión fija, volver a correr el mismo código daría otros números. Todas las comparaciones de este capítulo usan esos verificadores.

**Caché y libro de consultas.** El caché de la T4 de la primera entrega se recalificó en una carpeta nueva de Drive; el original no se modificó. El paso `preparar` comprobó que la recalificación cambia los mismos {{a4.distintos}} veredictos y abrió un **libro** con las {{a4.libro}} consultas ya pagadas (`resultados/fase7_preparar.json`). Cada paso con GPU anota en el libro las consultas nuevas y comprueba su tope antes de cada evaluación (Sección 5.7). La Tabla {{tabla:f7_pasos}} resume los pasos.

**Tabla {{tabla:f7_pasos}}**
*Pasos de la Fase 7, con su Tope y las Consultas Nuevas que Usaron*

| Paso | Objetivo | Tope del plan | Consultas nuevas | Caché |
|---|---|---|---|---|
{{tabla.f7_pasos}}

*Nota.* Las consultas del caché principal salen del libro y del caché, que coinciden: {{f7.libro_final}} respuestas al final, {{f7.nuevas_principal}} de ellas nuevas en esta fase, ninguna vacía ni con texto de error (`resultados/fase7_verificacion.json`). El paso (a) usa un caché vacío por medición para no reutilizar respuestas.

**Sesiones.** Los pasos con GPU ocuparon {{f7.sesiones}} sesiones de Colab; la estrategia (c) necesitó {{est.sesiones}}, porque las sesiones se cortan por límite de uso. Una búsqueda cortada se reanuda sin volver a pagar lo ya evaluado: con las semillas fijas, el código recorre el mismo camino y toma del caché lo ya evaluado. Una generación que falla no se guarda en el caché ni se cuenta en el libro (`pruebas/test_integridad.py`). La bitácora de sesiones está en `resultados/fase7_sesiones.json` y `resultados/fase7_sesiones_transcritas.json`.

**Límite.** En fp16 el texto generado puede depender de qué otras peticiones van en el mismo lote. Si una evaluación se reanuda a la mitad, sus respuestas podrían no ser idénticas a las de una corrida sin cortes. Por eso el resultado se reporta como la mejor configuración encontrada en esta corrida.

**El control del presupuesto, en producción.** En el paso (d), la fuerza bruta evaluó las {{sub.C}} configuraciones del subespacio con las {{datos.n_busqueda}} instancias, y el libro llegó a su tope: {{f7.libro_sub}} + {{f7.c_sub}} = {{f7.libro_final}} consultas. Después, el Algoritmo 3 intentó evaluar una temperatura distinta de la del subespacio. Era un error del código: el oráculo del subespacio heredaba las temperaturas del oráculo completo. La comprobación del presupuesto, previa a la evaluación, lanzó `PresupuestoAgotado` sin generar nada, y el libro quedó exactamente en el tope. Es un caso real, no construido, del control de la Sección 5.7. Se corrigió (el subespacio rechaza toda configuración externa, `pruebas/test_subespacio.py`) y todo el paso se recalculó desde el caché, sin GPU y con un tope de cero consultas nuevas, sin cambiar el plan.

## 7.2 Paso Pendiente del Algoritmo 3

Con los verificadores `a4cd966`, el camino del Algoritmo 3 de la primera entrega se reproduce desde el caché hasta la evaluación {{pend.paso}}, la única que no estaba en él (Sección 5.3). Es la configuración {{pend.config}}, en la {{pend.fase}}. Se evaluó con {{pend.precision}}, por debajo de la base del momento ({{pend.base}}), así que el camino no cambia: el Algoritmo 3 converge en {{pend.pasadas}} pasadas y {{pend.evaluaciones}} evaluaciones, en la configuración {{pend.final}} con {{pend.final_precision}} en búsqueda (`resultados/fase7_pendiente.json`). Los movimientos aceptados fueron {{pend.camino}}. Este {{pend.final_precision}} es el punto de partida de la Sección 7.3 y el valor contra el que se aplica la regla de entrega (Sección 7.6).

## 7.3 Estrategia de Mejora: Dos Ranuras con Filtro por Successive Halving

La estrategia elegida en la Sección 5.8 parte del resultado del Algoritmo 3. En cada ronda de filtro toma los {{est.vecinos}} vecinos a dos cambios de la configuración actual y los filtra con Successive Halving (n₀ = {{est.n0}}); solo el ganador llega a las {{datos.n_busqueda}} instancias. Si mejora a la actual, se adopta y el Algoritmo 3 continúa desde él. El plan permitía hasta {{est.max_filtros}} rondas de filtro y un tope de {{f7.tope_est}} consultas nuevas, con un costo estimado en el sintético de {{est.estimadas}} (`resultados/fase7_estrategia.json`).

1. **Inicio:** {{est.inicio}}, con {{est.inicio_p}}.
2. **Primer filtro:** Successive Halving hizo {{est.rondas}} rondas y su ganador, {{est.g1}}, obtuvo {{est.g1_p}} con las {{datos.n_busqueda}} instancias. Cambia {{est.ranuras_cambiadas}}: un movimiento doble, que el Algoritmo 3 no había encontrado porque cambia una ranura a la vez y solo acepta mejoras. Se adoptó.
3. **Algoritmo 3 desde el ganador:** no encontró ninguna mejora de una ranura.
4. **Segundo filtro:** su ganador, {{est.g2}}, obtuvo {{est.g2_p}}, menos que la actual. No se adoptó y la estrategia terminó.

La **mejor configuración encontrada** es {{est.mejor}}, con {{est.mejor_p}} en búsqueda, usando {{f7.c_est}} consultas nuevas. No se afirma que sea óptima: la estrategia es una heurística y el espacio completo tiene {{datos.C_temp}} configuraciones.

## 7.4 Subespacio con Óptimo Exacto

**Diseño.** Para comparar los algoritmos contra un óptimo exacto con datos reales, se eligieron al azar dos opciones por ranura (semilla {{sub.semilla}}, sin ningún otro criterio): {{sub.opciones}}. Son {{sub.C}} configuraciones con temperatura {{ent.temp}}, y la fuerza bruta las evaluó todas con las {{datos.n_busqueda}} instancias ({{f7.c_sub}} consultas). Con el modelo real no hay una cota admisible para el Algoritmo 1 (Sección 4.2), por eso el exacto es la fuerza bruta. Los demás algoritmos se corrieron después sobre esas mismas respuestas, sin consultas nuevas (`resultados/fase7_subespacio.json` y `resultados/fase7_subespacio_analisis.json`).

**Óptimo.** La precisión máxima es {{sub.optimo}}, y la alcanzan dos configuraciones, {{sub.optimas}}, que solo difieren en {{sub.optimas_difieren}}. La precisión media del subespacio es {{sub.media}}. Hay además un óptimo local que no es global, {{sub.local}} con {{sub.local_p}}: ningún cambio de una ranura lo mejora. Es el óptimo de este subespacio, no del espacio completo.

**El Algoritmo 3 terminó en una configuración que no es un óptimo local.** Desde la primera opción de cada ranura, {{sub.a3.inicio}} con {{sub.a3.inicio_p}}, y con el orden de ranuras {{sub.a3.orden}}, evaluó {{sub.a3.evaluadas}} de las {{sub.C}} configuraciones ({{sub.a3.consultas}} consultas) y terminó en {{sub.a3.final}} con {{sub.a3.final_p}}, a {{sub.a3.regret}} puntos del óptimo. Su vecino con {{sub.vec}} tiene {{sub.vec_p}} y nunca se volvió a evaluar. La causa es la **poda permanente** (Sección 5.3):

- con la base {{sub.poda_base}} ({{sub.poda_base_p}}), el cambio a {{sub.vec}} dio {{sub.poda_en}} con {{sub.poda_en_p}}, no mejoró y la traza registró «{{sub.poda_motivo}}», es decir, al menos el umbral de poda ({{coord.umbral}}) de fallos nuevos en esa familia, así que la opción quedó descartada;
- después el cierre cambió y, con el nuevo cierre, esa misma opción sí era una mejora, pero ya no se probaba.

Las trazas del registro muestran esa poda (`resultados/fase7_variantes.json`, `camino_algoritmo3`). Además, el análisis enumera todos los órdenes de ranuras y todas las podas posibles: en los {{sub.escenarios}} escenarios compatibles con el resultado observado, esa opción fue podada. Sin poda y desde el mismo inicio, {{sub.sp.frac}} de los {{sub.sp.ordenes}} órdenes de ranuras llegan a una configuración óptima, con {{sub.sp.evaluadas}} evaluaciones en promedio.

**Las ranuras están acopladas.** El cierre es la ranura con mayor efecto principal ({{sub.ef.mayor_pts}} puntos en promedio). Las dos mayores interacciones son {{sub.int1}} ({{sub.int1_pts}} puntos) y {{sub.int2}} ({{sub.int2_pts}} puntos), y esta segunda es la que explica el estancamiento: en promedio, pasar el formato a su segunda opción suma {{sub.fxc_2}} puntos con la primera opción del cierre y {{sub.fxc_3}} con la segunda, y en el contexto concreto de la poda restaba. Es la versión real del contraejemplo de la Sección 5.3. Son diferencias exactas sobre estas {{datos.n_busqueda}} instancias, donde un punto es una instancia, así que no se presentan como efectos generales del modelo.

**Comparación con las heurísticas.** La Tabla {{tabla:subespacio}} compara la corrida del Algoritmo 3 con lo que habrían logrado los otros métodos sobre las mismas respuestas. Para el azar se da la esperanza exacta; Successive Halving, el reparto uniforme y UCB1 se repitieron con {{sub.perms}} permutaciones de las instancias.

**Tabla {{tabla:subespacio}}**
*Algoritmos en el Subespacio Real de {{sub.C}} Configuraciones*

| Método | Consultas | Precisión esperada | Regret medio (puntos) | Probabilidad de elegir una óptima |
|---|---|---|---|---|
{{tabla.subespacio}}

*Nota.* El regret es la diferencia entre el óptimo del subespacio ({{sub.optimo}}) y la precisión real de la configuración elegida.

Con las mismas {{sub.a3.consultas}} consultas que usó el Algoritmo 3, elegir {{sub.azar_k}} configuraciones al azar da en esperanza un regret de {{sub.azar_regret}} puntos, frente a {{sub.a3.regret}}, y elige una óptima con probabilidad {{sub.azar_prob}}. Successive Halving usa menos consultas que el Algoritmo 3 con los tres valores de n₀; con los dos mayores tiene además menor regret medio, y con el menor, mayor. Estas conclusiones valen para **un** subespacio de {{sub.C}} configuraciones y **una** corrida determinista del Algoritmo 3, así que no se generalizan al espacio completo. Muestran, sin embargo, que el estancamiento del Algoritmo 3 con el modelo real no es solo teórico.

**Versión de transformers.** La versión de los paquetes no quedó registrada en esta sesión, pero dos indicios apuntan a transformers {{diag.v2}}, y no a la {{diag.v1}} de las Secciones 7.2 y 7.3. El primero son las fechas: la sesión empezó después de que se publicara {{diag.v2}}. El segundo son las trazas. Al cargar el modelo, la salida guardada del paso (d) (`notebooks/ejecuciones/lanzador_fase7_2026-12-01_subespacio.ipynb`) muestra descargas adicionales del Hub, {{kern.extra}}. Las mismas descargas aparecen en la corrida del diagnóstico con {{diag.v2}}, donde un aviso de la biblioteca `kernels` las identifica como `kernels-community/activation`, y en la ejecución del notebook de evaluación que dio {{diag.val2}}. En cambio, con {{diag.v1}} solo aparece la descarga del modelo, {{kern.base}}: así ocurre en el notebook de evaluación con las versiones fijadas, que imprime la versión, y en las sesiones {{kern.sesiones}} del lanzador, que según las fechas corrieron con {{diag.v1}}. Las trazas indican, entonces, que esta sesión corrió con {{diag.v2}}, aunque la versión no quedó registrada. La Sección 7.6 muestra que esas dos versiones generan algunos textos distintos. El análisis del subespacio es consistente, porque todas sus respuestas son de la misma sesión, pero sus precisiones no se comparan con las de las Secciones 7.2 y 7.3 como si vinieran del mismo entorno.

## 7.5 Variantes con Datos Reales y Temperatura

El monitor pidió una variante por algoritmo {{monitor.variantes}}. La Sección 5.1 las presenta y las Secciones 4.3 y 5.4 las analizan en el sintético. Aquí se prueban con datos reales en dos niveles más: sobre la tabla de respuestas del subespacio, sin GPU, y con un experimento pequeño con el modelo.

**Sobre la tabla del subespacio.** `OraculoTabla` responde con los veredictos ya medidos en la Sección 7.4, así que cada método puede repetirse muchas veces sin consultas nuevas. El plan se subió antes de correr (`resultados/fase7_variantes_plan.json`) y declara que se escribió conociendo las precisiones agregadas del subespacio. La Tabla {{tabla:variantes_real}} da el regret medio y la probabilidad de elegir una configuración óptima con tres presupuestos.

**Tabla {{tabla:variantes_real}}**
*Variantes con el Mismo Presupuesto sobre la Tabla Real del Subespacio*

| Método | Repeticiones | B = {{vr.B0}} | B = {{vr.B1}} | B = {{vr.B2}} |
|---|---|---|---|---|
{{tabla.variantes_real}}

*Nota.* Cada celda da el regret medio en puntos y, entre paréntesis, la probabilidad de elegir una configuración óptima. Los métodos con una repetición son deterministas. Fuente: `resultados/fase7_variantes.json`.

- **El estancamiento no se debe solo a la poda.** Sin poda, el Algoritmo 3 con el orden de ranuras de la hipótesis de la primera entrega ({{sub.a3.orden}}) termina con {{vr.sin_poda_p}}: llega al único óptimo local no global del subespacio. Con otros órdenes le va mejor: desde el mismo inicio y sin poda, {{sub.sp.frac}} de los {{sub.sp.ordenes}} órdenes llegan a una configuración óptima (Sección 7.4). Quitar la poda ayuda, pero un punto de partida y un orden fijos pueden bastar para estancarse.
- **El recocido simulado tiene menor regret que el Algoritmo 3 con los tres presupuestos probados.** En el sintético no lo mejoraba de forma sistemática (Sección 5.4): el resultado depende del caso, y no permite elegir un ganador general.
- **Successive Halving tiene el menor regret medio con B = {{vr.B0}} y B = {{vr.B1}}.** Con B = {{vr.B2}}, varios métodos alcanzan regret cero porque ese presupuesto alcanza para evaluar todo el subespacio.
- **El azar es un control difícil de superar en un espacio tan pequeño:** con B = {{vr.B0}}, solo Successive Halving tiene menor regret medio que él. No se extrapola a las {{datos.C}} configuraciones del espacio completo.
- **Backtracking sobre la tabla.** Con la cota calculada desde la tabla completa, el Algoritmo 1 encuentra el óptimo evaluando {{vr.bt.indice.hojas}} de las {{vr.bt.hojas_peor}} hojas ({{vr.bt.indice.hojas_frac}}) si recorre los hijos por índice, y {{vr.bt.cota.hojas}} ({{vr.bt.cota.hojas_frac}}) si los ordena por cota. No es un método aplicable con el modelo real, porque esa cota exige haber medido antes todo el subespacio (Sección 4.2); sirve para comprobar el algoritmo con datos reales.

**Temperatura con el modelo real.** La variante del Algoritmo 1 agrega la temperatura como una ranura más (Sección 4.3). Con el modelo real se midió la mejor configuración encontrada con las otras dos temperaturas. No costó consultas nuevas: esas respuestas ya estaban en el caché, porque el último paso del Algoritmo 3 de la estrategia prueba las temperaturas (`resultados/fase7_temperatura.json`, plan en `resultados/fase7_temperatura_plan.json`). La precisión fue {{temp7.p0}} con temperatura {{ent.temp}}, {{temp7.p3}} con {{temp7.t3}} y {{temp7.p7}} con {{temp7.t7}}. Frente a la temperatura {{ent.temp}}, con {{temp7.t3}} pasan {{temp7.solot_3}} instancias que antes fallaban y fallan {{temp7.solo0_3}} que antes pasaban (McNemar exacta, p = {{temp7.p_3}}); con {{temp7.t7}}, {{temp7.solot_7}} y {{temp7.solo0_7}} (p = {{temp7.p_7}}). Ninguna temperatura llega al umbral de entrega ({{temp7.umbral}}), así que la configuración entregada conserva la temperatura {{ent.temp}}. Con temperatura mayor que cero la respuesta es una muestra aleatoria, y estas precisiones son de una sola muestra con la semilla fija.

## 7.6 Regla de Entrega y Validación

**Regla de entrega.** Decidida antes de ver resultados (Sección 2.4): `entrega.json` cambia solo si la nueva configuración supera a la actual por al menos {{hoeff.margen_pts}} puntos en búsqueda, con los mismos verificadores y las mismas instancias. La actual tenía {{ent.actual}} y la nueva {{ent.nueva}}, una diferencia de {{ent.dif}} puntos, así que `entrega.json` pasó a {{ent.config}} con temperatura {{ent.temp}} (`resultados/fase7_entrega.json`). La semana de entrega es la {{ent.semana}}; la propuesta automática de la Fase 7 escribió {{ent.semana_prop}}, un valor provisional; la semana {{ent.semana}} la confirmó después el monitor, sin cambiar la configuración. La validación se midió después de decidir y no intervino en la decisión.

**Validación.** La validación oficial de la configuración entregada es **{{ent.val}} ({{ent.val_p}})**, frente a {{ent.val_ant}} ({{ent.val_ant_p}}) de la configuración anterior. Es la que fijaba el plan, y se midió en el mismo entorno que todos los números de búsqueda de las Secciones 7.2 y 7.3.

**Una ejecución del notebook de evaluación dio {{diag.val2}}.** La diferencia se investigó con un plan escrito antes de correr (`resultados/fase7_diagnostico_validacion_plan.json`). Los archivos del curso, los verificadores, la configuración, la semilla, el lote y la GPU eran los mismos en las dos ejecuciones; lo que no estaba fijado eran las versiones de los paquetes de Python, que se instalaban con la última versión publicada. Se regeneraron las {{datos.n_validacion}} respuestas con transformers {{diag.v1}} y con {{diag.v2}} ({{diag.consultas}} consultas en cachés aparte) y se compararon, instancia por instancia, con las del paso de entrega:

- con {{diag.v1}}, las {{datos.n_validacion}} respuestas son idénticas, texto por texto, y la precisión es {{ent.val}};
- con {{diag.v2}}, cambia el texto de {{diag.textos}} respuestas, y en ningún caso un mismo texto recibe otro veredicto: los verificadores se comportan igual y lo que cambia es lo que genera el modelo;
- de esos textos, {{diag.veredictos}} cambian de veredicto: la instancia {{diag.cambia_id}} pasa de fallar a aprobar ({{ent.val}} → {{diag.val2}}), y la {{diag.otra_id}} sigue fallando, pero por otra restricción ({{diag.otra_de}} → {{diag.otra_a}}).

La causa de la diferencia es entonces el cambio de versión de transformers: en fp16 y con decodificación voraz, un cambio numérico pequeño puede cambiar un token y, desde ahí, el resto del texto (`resultados/fase7_diagnostico_validacion_transformers-5_24_1.json` y `..._5_25_0.json`). El notebook de evaluación fija ahora esas versiones y, guardado con sus salidas, reproduce {{ent.val_p}} (`notebooks/notebook_evaluacion.ipynb`). No se ajustó nada para hacer coincidir los números; el {{diag.val2}} se reporta como comprobación de reproducibilidad. El límite que queda: la docente corre el notebook en el Colab del día, y si la versión fijada dejara de instalarse, el número podría volver a diferir.

**Comparación pareada (McNemar).** La regla del margen es práctica, no una prueba de significancia (Sección 2.4). Por eso las dos configuraciones se compararon instancia por instancia con la prueba exacta de McNemar (`resultados/fase8_mcnemar.json`, sin consultas nuevas):

- **búsqueda:** {{mcnemar.busqueda.entregada}} frente a {{mcnemar.busqueda.anterior}} aciertos de {{mcnemar.busqueda.n}}; {{mcnemar.busqueda.solo_entregada}} instancias pasan solo con la nueva y {{mcnemar.busqueda.solo_anterior}} solo con la anterior; p = {{mcnemar.busqueda.p}};
- **validación:** {{mcnemar.validacion.entregada}} frente a {{mcnemar.validacion.anterior}} de {{mcnemar.validacion.n}}; {{mcnemar.validacion.solo_entregada}} y {{mcnemar.validacion.solo_anterior}}; p = {{mcnemar.validacion.p}}.

La nueva configuración mejora en las dos particiones y en la misma dirección, pero la diferencia no es estadísticamente significativa (p = {{mcnemar.busqueda.p}} y {{mcnemar.validacion.p}}). El cambio de la entrega se basó en la regla práctica del margen, fijada antes de correr, no en una prueba de significancia.

**Límite.** La configuración se eligió con las familias de restricciones de los datos visibles. Su rendimiento con familias que solo aparezcan en el conjunto de prueba privado no está garantizado.
