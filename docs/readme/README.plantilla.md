<!-- Archivo generado por scripts/informe/readme.py desde docs/readme/README.plantilla.md: no editar a mano. -->

# Proyecto Oráculo (ADAG1)

**Análisis y Diseño de Algoritmos, Universidad de Caldas** · **Autor:** Juan Felipe Henao (trabajo individual) · **Versión:** entrega final, rama `main`

> Este repositorio es un fork de [JuManoel/ADA-2026-2-GP01](https://github.com/JuManoel/ADA-2026-2-GP01). Los archivos del curso (`oraculo.py`, `ayudas.py`, `datos_visibles.json` y `proyecto_oraculo.ipynb`) se conservan sin cambios, y el README original está en [`README_curso.md`](README_curso.md).

El proyecto busca una configuración de prompt (un índice por cada ranura: {{datos.ranuras}}, más la temperatura) que maximice la precisión del modelo {{f7.modelo}} sobre instancias con restricciones verificables, gastando pocas consultas al modelo. Se demuestra que la versión exacta del problema es NP-completa (reducción desde 3-SAT), y, con un presupuesto de consultas, se implementan, analizan y comparan tres algoritmos con una variante cada uno, como fija la guía de la segunda entrega: **Successive Halving con temperatura**, **ascenso por coordenadas con recocido simulado** y **reparto uniforme con UCB1**. El backtracking con poda por cota superior queda como referencia exacta.

## Resultado

| | |
|---|---|
| Configuración entregada | {{ent.config}} con temperatura {{ent.temp}}, semana {{ent.semana}} (`entrega.json`) |
| Precisión en búsqueda ({{datos.n_busqueda}} instancias, verificadores `a4cd966`) | {{est.mejor_p}} (`resultados/fase7_estrategia.json`) |
| Precisión en validación ({{datos.n_validacion}} instancias) | {{ent.val_p}}, {{ent.val}} (`resultados/fase7_entrega.json`); se mide después y no decide |
| Configuración de la primera entrega | {{est.inicio}}: {{est.inicio_p}} en búsqueda con los mismos verificadores y {{ent.val_ant_p}} en validación |
| Cómo se encontró | Movimientos de dos ranuras filtrados con Successive Halving desde la configuración anterior, una estrategia elegida antes en un oráculo sintético calibrado, en Colab con GPU T4 |
| Comparación pareada (McNemar) | La mejora va en la misma dirección en las dos particiones, pero no es significativa (p = {{mcnemar.busqueda.p}} en búsqueda y {{mcnemar.validacion.p}} en validación) |

Es la **mejor configuración encontrada**, no una configuración óptima. `python pruebas/verificar_entrega.py` comprueba estos datos contra `resultados/`.

## Documentos

- [Informe técnico final](docs/Informe_tecnico_final_APA.pdf), en formato APA: formalización, NP-completitud, deducción de T(n) de cada algoritmo, validación experimental y experimentos con el modelo real.
- [Manual técnico](docs/Manual_tecnico.pdf), en formato APA: entorno, arquitectura, control del presupuesto B, uso, pruebas, errores conocidos, garantías y límites.
- [`docs/derivaciones/`](docs/derivaciones/): deducciones y demostraciones por algoritmo.
- [`docs/sustentacion/`](docs/sustentacion/): explicaciones intuitivas para la sustentación.
- [`docs/correcciones_primera_entrega.md`](docs/correcciones_primera_entrega.md): correcciones a la primera entrega y cómo se atiende cada ítem de la retroalimentación.

## Contenido del repositorio

```
{{man.arbol}}
```

Ningún número de los documentos está escrito a mano: todos salen de `resultados/`, de las salidas guardadas de los notebooks o del propio repositorio, a través de `scripts/informe/valores.py`. Este README se genera de la misma forma.

## Evaluar la configuración entregada

1. Abrir [`notebooks/notebook_evaluacion.ipynb`](notebooks/notebook_evaluacion.ipynb) en Google Colab y elegir la GPU T4.
2. Ejecutar la celda 1 y, cuando termine, reiniciar la sesión (Entorno de ejecución → Reiniciar sesión).
3. Ejecutar todas las celdas. Si hay un archivo `.json` de instancias en `/content`, se evalúa sobre él; si no, el notebook ofrece subirlo y, si no se sube nada, evalúa sobre la validación pública.

No hay que editar código, rutas ni parámetros. La primera celda instala versiones fijas de los paquetes y los verificadores de open-instruct en el commit `a4cd966`, las mismas con que se midieron los resultados. El notebook está guardado con las salidas reales de su ejecución en Colab.

## Reproducir sin GPU

Con Python {{man.py_local}} (el probado en el equipo local), desde la raíz del repositorio:

```bash
python -m venv .venv                     # en Windows: py -3.12 -m venv .venv; y activarlo
pip install -e ".[pruebas,informe]"
pip install transformers accelerate bitsandbytes nltk spacy emoji langdetect immutabledict absl-py pandas matplotlib
git clone https://github.com/allenai/open-instruct ../open-instruct
git -C ../open-instruct checkout a4cd966a9e202843baba653115045e6fd6f473db
export PYTHONUTF8=1                      # en PowerShell: $env:PYTHONUTF8 = "1"
python -m pytest                         # todas las pruebas, sin GPU
python pruebas/verificar_entrega.py      # entrega.json contra resultados/
python scripts/demo.py                   # demostración de la sustentación (docs/sustentacion/guion_demostracion.md)
```

Los experimentos con el modelo necesitan además PyTorch, transformers y los demás paquetes del oráculo (manual técnico, Sección 2.2). Los scripts de `scripts/` regeneran los resultados sintéticos con sus semillas fijas, y `scripts/informe/` arma el informe, el manual y este README.

## Segunda entrega: tres piezas, controles, entregas y logs

Trabajo individual: tres algoritmos con una variante cada uno (informe, Sección 5.9 y siguientes).

| Pieza | Algoritmo | Variante | Entrega | Precisión en búsqueda |
|---|---|---|---|---|
| 1 | Successive Halving | temperatura (espacio de {{g1.b.C}} configuraciones) | [`entregas/entrega_sh_temperatura.json`](entregas/entrega_sh_temperatura.json): {{g1.ent.sh_temperatura.config}}, temperatura {{g1.ent.sh_temperatura.temp}} | {{g1.ent.sh_temperatura.p}} (espacio completo, modelo real) |
| 2 | Ascenso por coordenadas | recocido simulado | [`entregas/entrega_coordenadas_recocido.json`](entregas/entrega_coordenadas_recocido.json): {{g1.ent.coordenadas_recocido.config}} | {{g1.ent.coordenadas_recocido.p}} (subespacio real de {{sub.C}}) |
| 3 | Reparto uniforme | UCB1 | [`entregas/entrega_uniforme_ucb1.json`](entregas/entrega_uniforme_ucb1.json): {{g1.ent.uniforme_ucb1.config}} | {{g1.ent.uniforme_ucb1.p}} (subespacio real de {{sub.C}}) |

La solución base de la primera entrega (ascenso por coordenadas del notebook de búsqueda) sigue funcionando: `python scripts/fase2_reproducir_coordenadas.py` la repite paso a paso desde el caché de la T4 (si el caché no está, se detiene sin usar la GPU), `pruebas/test_algoritmos.py` la corre en el sintético y `logs/coordenadas_subespacio.log` muestra su camino sobre la tabla real del subespacio.

El backtracking con poda por cota es la referencia exacta. `entrega.json` (la configuración principal) no cambia; [`entregas/README.md`](entregas/README.md) explica de dónde sale cada archivo y `pruebas/test_entregas_piezas.py` comprueba que cada uno coincide con su resultado.

Casos de control de la guía, sin GPU, con semillas fijas (cada uno escribe `resultados/control_<x>.json` y `logs/control_<x>.log`; el plan está en `resultados/controles_g1_plan.json`):

| Comando | Qué hace | Qué debe imprimir |
|---|---|---|
| `python scripts/controles_g1.py a` | SH sobre {{g1.a.C}} configuraciones, n₀ = 1, n = {{datos.n_busqueda}} | {{g1.a.Q}} consultas con las dos reglas de sobrevivientes |
| `python scripts/controles_g1.py b` | SH con temperatura ({{g1.b.C}} configuraciones) | {{g1.b.Q_piso}} con la regla de la guía (piso) y {{g1.b.Q_techo}} con la del proyecto (techo) |
| `python scripts/controles_g1.py c` | contraejemplo 2×2 desde (A1, B1) | coordenadas se queda en {{g1.c.aciertos}} acierto; el recocido llega al óptimo en {{g1.c.llegan}} de {{g1.c.semillas}} semillas |
| `python scripts/controles_g1.py d` | UCB1 frente a uniforme, B de {{g1.d.B_min}} a {{g1.d.B_max}}, {{g1.d.reps}} repeticiones | probabilidad de elegir la óptima y regret por B |
| `python scripts/controles_g1.py e` | tiempo de cada pieza en cinco tamaños | consultas medidas iguales a T (o bajo la cota) y segundos |
| `python scripts/controles_g1.py entregas` | regenera `entregas/` y su README | las tres configuraciones de la tabla anterior |

`python scripts/logs_ejecucion.py` regenera los logs legibles de [`logs/`](logs/): nodos visitados y podados por nivel del backtracking, camino y opciones podadas de la búsqueda local, sobrevivientes y consultas por ronda de SH, propuestas aceptadas y rechazadas del recocido con τ, jugadas por brazo de uniforme y UCB1, y las corridas reales de la Fase 7. Cada log empieza con fecha, semilla, comando, hash de git y versiones.

## Correr con datos nuevos

`scripts/correr_con_datos.py` corre el proyecto con datos que no son los del curso y guarda logs y `resumen.json` en `logs/datos_<fecha>/`:

```bash
# Sin GPU: las tres piezas y el backtracking sobre una tabla de veredictos (formato de resultados/fase7_tabla_subespacio.json)
python scripts/correr_con_datos.py tabla resultados/fase7_tabla_subespacio.json --B 1600 --semilla 1
# Sin GPU: lo mismo sobre un caso sintético (conjuntivo o disyuntivo)
python scripts/correr_con_datos.py sintetico --modelo disyuntivo --m 5 --k 4 --n 60 --semilla 3
# Con GPU (Colab T4): entrega.json y las tres entregas sobre un archivo con el formato de datos_visibles.json
python scripts/correr_con_datos.py instancias datos_ejemplo/instancias_ejemplo.json
```

Los modos sin GPU imprimen la configuración y la precisión de cada pieza y de la referencia exacta. El modo con GPU imprime la precisión de cada entrega y guarda los fallos por familia y la traza de cada instancia. Opciones: `--B` (presupuesto), `--semilla`, `--n0` y `--regla piso|techo` (SH) y `--c-ucb1` (constante de exploración de UCB1; por defecto 2, la de todos los resultados). Los controles d y e también aceptan `--c-ucb1`; con otra constante se guardan con sufijo y no reemplazan los del plan. El modo con GPU ya se probó en Colab con la T4: con las instancias de validación {{vm.ids}}, las cuatro entregas acertaron {{vm.aciertos}} de {{vm.n}}, y el caché de la Fase 7 da el mismo veredicto y la misma restricción violada en las {{vm.n}} instancias (`python scripts/verificar_modo_instancias.py`, sin GPU; logs en `logs/prueba_t4_instancias_2026-12-07/`). Ese archivo se conserva como `datos_ejemplo/instancias_prueba_t4_2026-12-07.json`. El ejemplo actual (`datos_ejemplo/instancias_ejemplo.json`, ids {{vm.ej.ids}}) se eligió para que `entrega.json` acierte en algunas: su precisión esperada según el caché es {{vm.ej.esperada}} ([`datos_ejemplo/README.md`](datos_ejemplo/README.md)). Cada log anota, por instancia, si acierta o qué restricción viola y los primeros {{vm.texto}} caracteres del texto generado. [`logs/ejemplos_correr_con_datos/`](logs/ejemplos_correr_con_datos/) tiene una corrida de ejemplo de cada modo sin GPU.

En Colab, con un archivo de instancias nuevo: abrir [`notebooks/lanzador_fase7.ipynb`](notebooks/lanzador_fase7.ipynb) con GPU T4 y ejecutar solo sus secciones 1 (instalación; después, reiniciar la sesión) y 2 (Drive, variables y comprobación de la GPU), que clonan el fork, instalan las versiones fijadas y open-instruct en `a4cd966`, y dejan el directorio de trabajo en el repositorio. Después, subir el archivo a `/content` y ejecutar en una celda nueva `!python scripts/correr_con_datos.py instancias /content/ARCHIVO.json`. Las salidas del modelo van a un caché aparte (`cache_datos_nuevos.json`) y los logs a `logs/datos_<fecha>/` dentro del clon, que hay que descargar antes de cerrar la sesión. Para evaluar solo `entrega.json`, basta el notebook de evaluación (sección anterior).

## Reproducir con el modelo real

Los experimentos con el modelo corren en Colab con una GPU T4 desde [`notebooks/lanzador_fase7.ipynb`](notebooks/lanzador_fase7.ipynb), que clona este fork, instala las versiones fijadas, usa el caché en Google Drive y ejecuta `scripts/fase7.py` paso por paso. Cada paso muestra primero cuántas consultas y cuánto tiempo gastaría, y solo usa la GPU con `--confirmar`. Las copias de cada ejecución, con sus salidas, están en [`notebooks/ejecuciones/`](notebooks/ejecuciones/).

`notebooks/notebook_busqueda.ipynb` es el notebook de la primera entrega (el del curso con el Algoritmo 3 implementado) y conserva sus salidas de entonces, calificadas con los verificadores anteriores a `a4cd966`.
