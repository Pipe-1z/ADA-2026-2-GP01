# 5. Uso

## 5.1 Evaluar la Configuración Entregada

El notebook de evaluación (`notebooks/notebook_evaluacion.ipynb`) no requiere editar código, rutas ni parámetros, y está guardado con las salidas reales de su ejecución en Colab. Para ejecutarlo:

1. Abrir el notebook en Colab y seleccionar Entorno de ejecución → Cambiar tipo de entorno de ejecución → T4 GPU.
2. Ejecutar la celda 1 y, cuando termine, Entorno de ejecución → Reiniciar sesión.
3. De forma opcional, subir al panel de archivos de Colab un archivo de instancias de prueba con el formato de `datos_visibles.json`.
4. Ejecutar el resto con Entorno de ejecución → Ejecutar todas.

La entrada principal es `entrega.json`, que el notebook toma de `/content` o, si no está, descarga del fork en GitHub. Su formato es el del curso (Figura {{figura:entrega}}); el notebook comprueba que cada ranura tenga un índice válido y que la temperatura sea una de las del catálogo, y toma la configuración del espacio oficial (`espacio`), así que nunca evalúa una configuración inválida.

**Figura {{figura:entrega}}**
*Archivo `entrega.json` de la Entrega Final*

```
{{man.entrega_json}}
```

Los datos de prueba se buscan en este orden: la ruta de la variable de entorno `DATOS_PRIVADOS`; cualquier `.json` de `/content` con formato de instancias (una lista de objetos con, al menos, `prompt` e `ids`) distinto de los archivos del curso y del proyecto; un archivo que se sube cuando el notebook lo pide; y, si no hay ninguno, la partición de validación pública como demostración. Las instancias marcadas con `"split": "descartada"` se ignoran. El notebook usa un caché propio (`cache_evaluacion.json`), para no mezclar sus respuestas con las de la búsqueda.

La Figura {{figura:salida}} reproduce la salida guardada de la ejecución en Colab con la validación pública. La precisión es la fracción de instancias en que la respuesta cumplió todas sus restricciones (evaluación todo o nada). El notebook muestra además los fallos por familia de restricción y escribe todo, con las versiones de los paquetes, en `resultado_evaluacion.json`.

**Figura {{figura:salida}}**
*Salida Guardada del Notebook de Evaluación*

```
{{man.eval_salida}}
```

**Tiempo.** En la T4, una evaluación con respuestas nuevas tarda T(n) = a + b·n segundos, con a = {{tiempo.a}} s de costo fijo y b = {{tiempo.b}} s por consulta, medidos en la Fase 7 (`resultados/fase7_tiempo.json`; Sección 6.3 del informe). Con {{datos.n_busqueda}} instancias son unos {{man.eval_n100_s}} s ({{man.eval_n100_min}} min); con las {{datos.n_validacion}} de validación, unos {{man.eval_val_s}} s, sin contar la instalación ni la carga del modelo.

## 5.2 Reproducir sin GPU

Con el entorno local de la Sección 2.2:

1. `python -m pytest` corre todas las pruebas (Capítulo 6).
2. `python scripts/fase0_verificacion.py --parte cache` comprueba el caché contra el registro de la primera entrega.
3. Los scripts de las fases que no usan el modelo regeneran los resultados sintéticos con sus semillas, y los de figuras regeneran `figuras/` desde `resultados/`. La Tabla {{tabla:scripts}} describe cada script.

**Tabla {{tabla:scripts}}**
*Scripts del Repositorio*

| Script (en `scripts/`) | Qué hace |
|---|---|
{{tabla.man_scripts}}

*Nota.* La descripción es la primera línea de la documentación de cada script; ahí mismo están sus opciones.

## 5.3 Reproducir con el Modelo Real

Los experimentos de la Fase 7 corren en Colab con una GPU T4 desde `notebooks/lanzador_fase7.ipynb`. El lanzador clona el fork, instala las versiones fijadas y open-instruct en `a4cd966`, monta Google Drive y apunta `ORACULO_DIR_CACHE` y `ORACULO_DIR_RESULTADOS` a la carpeta del proyecto en Drive. Después ejecuta `scripts/fase7.py` paso por paso: cada paso muestra primero las consultas y el tiempo estimados, y solo gasta GPU con `--confirmar` (Sección 4.4). Con el caché de la Fase 7 en Drive, todos los pasos se reproducen sin consultas nuevas, salvo la medición de tiempo, que por diseño genera sus respuestas sin caché.

El lanzador se guarda sin salidas, porque se ejecuta en varias sesiones; las copias de cada ejecución, con sus salidas reales, están en `notebooks/ejecuciones/`, y el registro de las sesiones en `resultados/fase7_sesiones.json` y `resultados/fase7_sesiones_transcritas.json` (Apéndice C del informe).

## 5.4 Notebook de Búsqueda de la Primera Entrega

`notebooks/notebook_busqueda.ipynb` es la plantilla del curso con el Algoritmo 3 implementado, y conserva las salidas de la primera entrega. Esas salidas se calificaron con los verificadores anteriores a `a4cd966`, así que muestran las precisiones de entonces; las recalificadas están en `resultados/registro_busqueda_recalificado_a4cd966.csv`. Su celda 1 ya fija `a4cd966`, por lo que una nueva ejecución da las precisiones recalificadas. El registro original (`resultados/registro_busqueda.csv`, {{man.reg_filas}} filas) no trae tiempos: su columna `segundos` vale cero en todas las filas, porque las salidas se reprodujeron desde el caché; los tiempos medidos están en `resultados/fase7_tiempo.json`. La configuración entregada no sale de este notebook, sino de la estrategia de la Fase 7 (Sección 7.3 del informe).

## 5.5 Armar el Informe y este Manual

Los documentos se arman desde plantillas que no contienen resultados escritos a mano: cada número es una clave que `scripts/informe/valores.py` calcula desde `resultados/`, desde la salida guardada de un notebook o desde el repositorio, y que `scripts/informe/armar.py` reemplaza.

- `python scripts/informe/armar.py --final` arma el informe; `--documento manual` arma este manual.
- `python scripts/informe/pdf.py` (o con `--documento manual`) produce el PDF en formato APA con Edge o Chrome sin interfaz.

El armado falla si una plantilla tiene una cifra fuera de las claves, si una referencia cruzada apunta a algo que no existe, si una cita no tiene entrada en las referencias o si no se cumple alguna de las comprobaciones de `valores.py`, que respaldan las afirmaciones que dependen de los datos.

## 5.6 Demostración para la Sustentación

`python scripts/demo.py` muestra en vivo y sin GPU los resultados centrales del proyecto: la reducción desde 3-SAT, la exactitud y el peor caso del backtracking, el costo exacto de Successive Halving, el contraejemplo del Algoritmo 3 y la estrategia que lo resuelve, las consultas medidas frente a T(n) al crecer n y m, el control del presupuesto B, los algoritmos sobre la tabla real del subespacio frente a su óptimo exacto y la verificación de `entrega.json`. Cada sección comprueba con `assert` lo que afirma el informe y se puede pedir por separado (por ejemplo, `python scripts/demo.py coordenadas`). Los tamaños se cambian con `--m`, `--k`, `--n` y `--B`, y `--pytest` corre todas las pruebas. El guion de lo que se explica en cada sección está en `docs/sustentacion/guion_demostracion.md`.
