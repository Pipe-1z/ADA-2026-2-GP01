<!-- Archivo generado por scripts/informe/readme.py desde docs/readme/README.plantilla.md: no editar a mano. -->

# Proyecto Oráculo (ADAG1)

**Análisis y Diseño de Algoritmos, Universidad de Caldas** · **Autor:** Juan Felipe Henao (trabajo individual) · **Versión:** entrega final, rama `main`

> Este repositorio es un fork de [JuManoel/ADA-2026-2-GP01](https://github.com/JuManoel/ADA-2026-2-GP01). Los archivos del curso (`oraculo.py`, `ayudas.py`, `datos_visibles.json` y `proyecto_oraculo.ipynb`) se conservan sin cambios, y el README original está en [`README_curso.md`](README_curso.md).

El proyecto busca una configuración de prompt (un índice por cada ranura: `rol`, `estrategia`, `formato`, `estilo`, `cierre`, más la temperatura) que maximice la precisión del modelo `Qwen/Qwen3-1.7B` sobre instancias con restricciones verificables, gastando pocas consultas al modelo. Se demuestra que la versión exacta del problema es NP-completa (reducción desde 3-SAT), y se implementan, analizan y comparan cuatro algoritmos con presupuesto de consultas: backtracking con poda por cota superior, Successive Halving, ascenso por coordenadas guiado por trazas y reparto uniforme frente a adaptativo (con UCB1).

## Resultado

| | |
|---|---|
| Configuración entregada | (5, 7, 0, 5, 1) con temperatura 0,0, semana 16 (`entrega.json`) |
| Precisión en búsqueda (100 instancias, verificadores `a4cd966`) | 17 % (`resultados/fase7_estrategia.json`) |
| Precisión en validación (87 instancias) | 14,9 %, 13/87 (`resultados/fase7_entrega.json`); se mide después y no decide |
| Configuración de la primera entrega | (0, 0, 0, 5, 1): 13 % en búsqueda con los mismos verificadores y 10,3 % en validación |
| Cómo se encontró | Movimientos de dos ranuras filtrados con Successive Halving desde la configuración anterior, una estrategia elegida antes en un oráculo sintético calibrado, en Colab con GPU T4 |
| Comparación pareada (McNemar) | La mejora va en la misma dirección en las dos particiones, pero no es significativa (p = 0,388 en búsqueda y 0,219 en validación) |

Es la **mejor configuración encontrada**, no una configuración óptima. `python pruebas/verificar_entrega.py` comprueba estos datos contra `resultados/`.

## Documentos

- [Informe técnico final](docs/Informe_tecnico_final_APA.pdf), en formato APA: formalización, NP-completitud, deducción de T(n) de cada algoritmo, validación experimental y experimentos con el modelo real.
- [Manual técnico](docs/Manual_tecnico.pdf), en formato APA: entorno, arquitectura, control del presupuesto B, uso, pruebas, errores conocidos, garantías y límites.
- [`docs/derivaciones/`](docs/derivaciones/): deducciones y demostraciones por algoritmo.
- [`docs/sustentacion/`](docs/sustentacion/): explicaciones intuitivas para la sustentación.
- [`docs/correcciones_primera_entrega.md`](docs/correcciones_primera_entrega.md): correcciones a la primera entrega y cómo se atiende cada ítem de la retroalimentación.

## Contenido del repositorio

```
README.md                          descripción de la solución y guía rápida
README_curso.md                    README original del curso
CLAUDE.md                          contexto y reglas de trabajo del proyecto
oraculo.py                         del curso, sin modificar (caja negra)
ayudas.py                          del curso, sin modificar
datos_visibles.json                benchmark del curso, sin modificar
proyecto_oraculo.ipynb             plantilla del curso, sin modificar
entrega.json                       configuración entregada
pyproject.toml                     paquete oraculo_ada y dependencias opcionales
.gitignore                         excluye .venv/, cache/ y archivos locales
src/oraculo_ada/                   paquete de la solución
  oraculos/                        interfaz común; oráculos real, sintético, subespacio y tabla
  algoritmos/                      fuerza bruta, Algoritmos 1 a 4, recocido y estrategias
  analisis/                        ajustes de la Fase 6 y análisis del subespacio
  experimentos/                    casos sintéticos y planes de experimento
  registro.py                      resultados con parámetros, semilla, hash de git y hardware
  rutas.py                         carpetas de caché y resultados (o variables de entorno)
  hardware.py                      hardware y versiones de los paquetes
  medicion.py                      cronómetro
scripts/                           un script por experimento: plan y resultados
  informe/                         valores, armado y PDF del informe y del manual
pruebas/                           pruebas con pytest, sin GPU
resultados/                        74 archivos JSON, CSV y MD: la fuente de todos los números
figuras/                           14 figuras generadas por scripts
notebooks/                         búsqueda, evaluación, lanzador de la Fase 7 y diagnóstico
  ejecuciones/                     12 copias de notebooks con las salidas reales de Colab
docs/                              informe, manual, derivaciones y material de referencia
  informe_final/                   plantillas, capítulos generados e índice del informe
  manual_tecnico/                  plantillas y capítulos generados del manual técnico
  readme/                          plantilla del README
  derivaciones/                    deducciones de T(n) y demostraciones por algoritmo
  sustentacion/                    explicaciones intuitivas para la sustentación
  referencia/                      enunciado, guía, entrega anterior y diapositivas del curso
  Informe_tecnico_final_APA.pdf    informe técnico final
  Manual_tecnico.pdf               manual técnico
  correcciones_primera_entrega.md  correcciones y trazabilidad de la retroalimentación
  notas_informe_final.md           notas de trabajo del informe
```

Ningún número de los documentos está escrito a mano: todos salen de `resultados/`, de las salidas guardadas de los notebooks o del propio repositorio, a través de `scripts/informe/valores.py`. Este README se genera de la misma forma.

## Evaluar la configuración entregada

1. Abrir [`notebooks/notebook_evaluacion.ipynb`](notebooks/notebook_evaluacion.ipynb) en Google Colab y elegir la GPU T4.
2. Ejecutar la celda 1 y, cuando termine, reiniciar la sesión (Entorno de ejecución → Reiniciar sesión).
3. Ejecutar todas las celdas. Si hay un archivo `.json` de instancias en `/content`, se evalúa sobre él; si no, el notebook ofrece subirlo y, si no se sube nada, evalúa sobre la validación pública.

No hay que editar código, rutas ni parámetros. La primera celda instala versiones fijas de los paquetes y los verificadores de open-instruct en el commit `a4cd966`, las mismas con que se midieron los resultados. El notebook está guardado con las salidas reales de su ejecución en Colab.

## Reproducir sin GPU

Con Python 3.12.10 (el probado en el equipo local), desde la raíz del repositorio:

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

## Reproducir con el modelo real

Los experimentos con el modelo corren en Colab con una GPU T4 desde [`notebooks/lanzador_fase7.ipynb`](notebooks/lanzador_fase7.ipynb), que clona este fork, instala las versiones fijadas, usa el caché en Google Drive y ejecuta `scripts/fase7.py` paso por paso. Cada paso muestra primero cuántas consultas y cuánto tiempo gastaría, y solo usa la GPU con `--confirmar`. Las copias de cada ejecución, con sus salidas, están en [`notebooks/ejecuciones/`](notebooks/ejecuciones/).

`notebooks/notebook_busqueda.ipynb` es el notebook de la primera entrega (el del curso con el Algoritmo 3 implementado) y conserva sus salidas de entonces, calificadas con los verificadores anteriores a `a4cd966`.
