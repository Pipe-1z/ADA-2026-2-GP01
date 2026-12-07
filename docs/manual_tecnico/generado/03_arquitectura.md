# 3. Arquitectura

El repositorio es un fork de `JuManoel/ADA-2026-2-GP01` (JuManoel, 2026). Los archivos del curso se conservan sin cambios en la raíz, y la solución se agrega en carpetas propias. La Figura 1 muestra la estructura, generada desde los archivos que git rastrea: si se agrega un archivo en un lugar que la figura no describe, el armado del manual falla.

**Figura 1**
*Estructura del Repositorio*

```
README.md                          descripción de la solución y guía rápida
README_curso.md                    README original del curso
CLAUDE.md                          contexto y reglas de trabajo del proyecto
oraculo.py                         del curso, sin modificar (caja negra)
ayudas.py                          del curso, sin modificar
datos_visibles.json                benchmark del curso, sin modificar
proyecto_oraculo.ipynb             plantilla del curso, sin modificar
entrega.json                       configuración entregada
entregas/                          una entrega por pieza de la segunda entrega, con su README
datos_ejemplo/                     instancias de ejemplo para scripts/correr_con_datos.py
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
  logs.py                          logs de ejecución legibles (encabezado con fecha, semilla y versiones)
scripts/                           un script por experimento: plan y resultados
  informe/                         valores, armado y PDF del informe y del manual
pruebas/                           pruebas con pytest, sin GPU
resultados/                        82 archivos JSON, CSV y MD: la fuente de todos los números
figuras/                           14 figuras generadas por scripts
logs/                              25 logs de ejecución generados por el código
notebooks/                         búsqueda, evaluación, lanzador de la Fase 7 y diagnóstico
  ejecuciones/                     13 copias de notebooks con las salidas reales de Colab
docs/                              informe, manual, derivaciones y material de referencia
  informe_final/                   plantillas, capítulos generados e índice del informe
  manual_tecnico/                  plantillas y capítulos generados del manual técnico
  readme/                          plantilla del README
  derivaciones/                    deducciones de T(n) y demostraciones por algoritmo
  sustentacion/                    explicaciones intuitivas para la sustentación
  referencia/                      enunciado, guía, entrega anterior y diapositivas del curso
  Informe_tecnico_final.pdf        informe técnico final
  Manual_tecnico.pdf               manual técnico
  correcciones_primera_entrega.md  correcciones y trazabilidad de la retroalimentación
  notas_informe_final.md           notas de trabajo del informe
```

*Nota.* Las cantidades de archivos son las del repositorio al armar este manual. `cache/` y `.venv/` no se suben.

## 3.1 Archivos del Curso

`oraculo.py`, `ayudas.py`, `datos_visibles.json` y `proyecto_oraculo.ipynb` no se modifican. `oraculo.py` se usa solo a través de su interfaz pública: `Oraculo.evaluar(config, instancias, semilla)` devuelve la precisión y las trazas (una por instancia fallida, con `id`, `violo`, la primera restricción violada, y `salida`); `Oraculo.validar(config, n)` mide sobre la partición de validación; `espacio(temps)` lista las configuraciones válidas, y `CATALOGO` y `TEMPERATURAS` describen las opciones. El caché que escribe el oráculo se trata como un archivo de datos.

## 3.2 Paquete `oraculo_ada`

La Tabla 2 describe la responsabilidad de cada módulo del paquete.

**Tabla 2**
*Responsabilidad de Cada Componente del Paquete*

| Módulo | Responsabilidad |
|---|---|
| `oraculos/base.py` | Interfaz común `OraculoBase`: valida configuraciones, cuenta consultas (nuevas y desde el caché), mide tiempo, guarda el historial y controla el presupuesto B (`presupuesto`, `costo_evaluacion`) |
| `oraculos/real.py` | Envoltura del `Oraculo` del curso: lo llama por su interfaz pública, usa el caché de la carpeta configurada, separa los cachés por hardware y lleva el libro de consultas, que acumula las consultas nuevas entre sesiones |
| `oraculos/sintetico.py` | Oráculo sintético con estructura conocida, en dos modelos (conjuntivo y disyuntivo), con interacciones que solo rompen, ruido opcional y óptimo exacto por fuerza bruta en tamaños pequeños |
| `oraculos/subespacio.py` y `oraculos/tabla.py` | Subespacio real de la Fase 7 y oráculo de tabla, que responde con los veredictos ya medidos sin consultar al modelo |
| `oraculos/integridad.py` y `oraculos/verificacion.py` | Comprobación del caché antes de usarlo (archivo truncado por un corte o subido a medias a Drive) y recalificación de salidas guardadas con `a4cd966` |
| `algoritmos/fuerza_bruta.py` | Evalúa todas las configuraciones |
| `algoritmos/backtracking.py` | Algoritmo 1: backtracking con poda por cota superior |
| `algoritmos/successive_halving.py` | Algoritmo 2: Successive Halving, con la regla de sobrevivientes como parámetro (`regla="techo"`, ⌈s/2⌉, por defecto; `regla="piso"`, max(1, ⌊s/2⌋), la de la guía de la segunda entrega) y su costo exacto (`costo_sh`, `costo_sh_cerrado`, `costo_sh_impar`) |
| `algoritmos/coordenadas.py` | Algoritmo 3: ascenso por coordenadas guiado por trazas, extraído del notebook de búsqueda sin cambiar su comportamiento, con sus variantes y los reinicios |
| `algoritmos/recocido.py` | Variante del Algoritmo 3: recocido simulado |
| `algoritmos/reparto.py` | Algoritmo 4: reparto uniforme, Successive Halving con presupuesto y UCB1 |
| `algoritmos/estrategias.py` | Estrategias de mejora: muestra del espacio con Successive Halving y dos ranuras con filtro por Successive Halving |
| `analisis/` | Ajustes de la validación experimental (pendiente log-log, cocientes) y análisis del subespacio real |
| `experimentos/` | Casos sintéticos con nombre y escritura de los planes |
| `registro.py` | Guarda cada resultado con sus parámetros, su semilla, el hash de git, el hardware y la versión de open-instruct |
| `rutas.py` | Carpetas de caché, resultados y figuras: la raíz del repositorio o variables de entorno |
| `hardware.py` | Nombre de la GPU, etiqueta del caché y versiones de los paquetes que pueden cambiar respuestas o veredictos |
| `medicion.py` | Cronómetro |
| `logs.py` | Logs de ejecución legibles en `logs/`: encabezado con fecha, semilla, comando, hash de git y versiones, y la traza de cada algoritmo (rondas de SH, camino y podas de la búsqueda local, propuestas del recocido, jugadas de UCB1 y del uniforme, nodos del backtracking) |

## 3.3 Interfaz Común de los Oráculos

Todos los algoritmos reciben un objeto de `OraculoBase` y, por eso, corren igual con el oráculo real, con el sintético y con el de tabla. Lo que usan es:

- `evaluar(config, instancias, semilla)` → `Resultado`, con `aciertos`, `n`, `precision`, `trazas`, `consultas_nuevas` y `segundos`.
- `consultas`: el contador de consultas nuevas, que es la medida de costo de todo el proyecto; `historial`, una entrada por evaluación.
- `costo_evaluacion(config, instancias)`: cuántas consultas cobraría una evaluación, sin hacerla.
- `presupuesto(B, modo)`: abre un presupuesto (Sección 4.2).

Las configuraciones son diccionarios con un índice por ranura y la temperatura, como en `entrega.json`; `config(...)` las arma y `validar_config` rechaza las que no están en el catálogo.
