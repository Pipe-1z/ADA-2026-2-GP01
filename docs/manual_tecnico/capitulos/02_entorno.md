# 2. Entorno

La solución tiene dos entornos. Los experimentos con el modelo real que entran al informe, y la evaluación que corre la docente, se ejecutan en Google Colab con una GPU T4. El equipo local sirve para el desarrollo, las pruebas y todos los experimentos que no usan el modelo, que son la mayoría. La Tabla {{tabla:entorno}} resume los dos.

**Tabla {{tabla:entorno}}**
*Componentes de los Entornos de Ejecución*

| Elemento | Colab (referencia) | Equipo local |
|---|---|---|
| Uso | Modelo real: Fase 7 y notebook de evaluación | Desarrollo, pruebas y experimentos sin modelo |
| GPU | {{f7.gpu}} | {{hw.local}}, solo para pruebas rápidas |
| Python | {{man.py_colab}}, registrada en la salida guardada del notebook de evaluación | {{man.py_local}}, registrada en los metadatos de los resultados |
| Modelo | {{f7.modelo}} en fp16, alias `qwen17b` | El mismo, solo para la verificación de la Fase 0 |
| Paquetes | Versiones fijadas en la primera celda de los notebooks: {{man.fijadas}} | Los mismos paquetes, más `pytest`, `pandas`, `matplotlib` y `markdown` |
| Verificadores | open-instruct (Allen Institute for AI, 2026) en el commit `a4cd966` | El mismo commit, en `../open-instruct` |
| Archivos del curso | `oraculo.py`, `ayudas.py` y `datos_visibles.json`, sin modificar | Los mismos, en la raíz del fork |
| Caché | Google Drive, a través de `ORACULO_DIR_CACHE` | `cache/`, ignorado por git |

*Nota.* Las versiones de Python son las de los entornos en que se probó la solución. El paquete `oraculo_ada` usa solo la biblioteca estándar; el oráculo real necesita además PyTorch, transformers (Wolf et al., 2020) y los verificadores.

## 2.1 Colab con GPU T4

Los notebooks de la entrega (evaluación y lanzador de la Fase 7) instalan todo en su primera celda: los paquetes con versión fija, open-instruct en el commit `a4cd966` y los datos de nltk. Después de esa celda hay que reiniciar la sesión (Entorno de ejecución → Reiniciar sesión), porque transformers puede quedar cargado de forma incompleta. El notebook de evaluación comprueba además que la versión instalada de transformers sea {{man.transformers}} y avisa si no lo es, porque con otra versión las respuestas pueden cambiar (Sección 9.3 del informe).

## 2.2 Equipo Local

El código del curso solo exige una GPU NVIDIA con CUDA para el modelo; todo lo demás corre en cualquier equipo. En Windows con PowerShell (o Git Bash), desde la raíz del repositorio:

1. Crear y activar un entorno virtual con Python {{man.py_local}}. En Windows, con el lanzador `py`: `py -3.12 -m venv .venv` y luego `.venv\Scripts\Activate.ps1` en PowerShell o `source .venv/Scripts/activate` en Git Bash (en Windows, `python` puede ser solo el acceso directo a la Microsoft Store). Con el entorno activo, `python` ya es el del entorno.
2. Instalar PyTorch con CUDA según la GPU (en el equipo de desarrollo, `torch` {{man.torch_local}}); para las pruebas no hace falta.
3. Instalar el paquete en modo editable con sus extras: `pip install -e ".[pruebas,informe]"`, y además `transformers accelerate bitsandbytes nltk spacy emoji langdetect immutabledict absl-py pandas matplotlib`. `absl-py` la necesitan los verificadores de open-instruct; sin ella, las pruebas que usan el oráculo del curso se omiten.
4. `python -m spacy download en_core_web_sm` y los datos de nltk `punkt`, `punkt_tab`, `averaged_perceptron_tagger` y `averaged_perceptron_tagger_eng`.
5. Clonar los verificadores fuera del repositorio y fijar su versión: `git clone https://github.com/allenai/open-instruct ../open-instruct` y `git -C ../open-instruct checkout a4cd966a9e202843baba653115045e6fd6f473db`. El código los encuentra en `../open-instruct` o en la ruta de `ORACULO_OPEN_INSTRUCT`.
6. Activar el modo `UTF-8` de Python: `$env:PYTHONUTF8 = "1"` en PowerShell o `export PYTHONUTF8=1` en Git Bash. `ayudas.py` abre `datos_visibles.json` sin indicar la codificación y, en Windows, Python usaría cp1252; como ese archivo del curso no se modifica, se activa el modo `UTF-8`.
7. Opcional, para reutilizar respuestas del modelo: copiar el caché de la T4 desde Google Drive a `cache/cache_oraculo.json`.

Antes de cualquier experimento con el modelo, `python scripts/fase0_verificacion.py --parte cache` (sin GPU) comprueba el caché contra el registro de la primera entrega, y `--parte gpu` reevalúa dos configuraciones sin caché.

## 2.3 Por Qué los Verificadores Quedan Fijados en `a4cd966`

La docente no exige fijar versiones, pero la solución lo hace por reproducibilidad. Los verificadores de open-instruct cambiaron después de la primera entrega, y al recalificar con `a4cd966` las {{a4.salidas}} respuestas guardadas en el caché, sin generar ninguna de nuevo, cambiaron {{a4.distintos}} veredictos. La configuración de la primera entrega pasó de {{a4.mejor_antes}} a {{a4.mejor_despues}} en búsqueda (Sección 7.1 del informe; `resultados/fase0_verificacion_cache.json`). Sin una versión fija, la misma respuesta del modelo podría aprobar o fallar según el día en que se clone el repositorio. Por la misma razón, los notebooks fijan las versiones de transformers y de los demás paquetes.

## 2.4 Hardware de Referencia y Cachés Separados

fp16 en otra GPU puede dar textos distintos. Con las mismas consultas, la GPU local y la T4 produjeron {{hw.identicas}} textos idénticos de {{hw.respuestas}} (`resultados/fase0_resumen.json`), así que la T4 es el hardware de referencia. La clave del caché del oráculo no incluye el hardware; por eso `cache/cache_oraculo.json` (y su copia en Drive) guarda solo salidas de la T4, y las de otro hardware van en `cache/cache_oraculo_<etiqueta>.json`, con la etiqueta que da `src/oraculo_ada/hardware.py`.
