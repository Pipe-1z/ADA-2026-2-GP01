# Proyecto Oráculo — ADAG1

**Análisis y Diseño de Algoritmos · 2026-B**
**Autor:** Juan Felipe Henao (trabajo individual) · **Subproyecto:** Proyecto Oráculo (Grupo 1)
**Versión:** entrega final en preparación (el README completo se rehace en la Fase 9), rama `main`

> Este repositorio es un fork de [JuManoel/ADA-2026-2-GP01](https://github.com/JuManoel/ADA-2026-2-GP01). Los archivos del curso (`oraculo.py`, `ayudas.py`, `datos_visibles.json`, `proyecto_oraculo.ipynb`) se conservan sin cambios, y el README original está en [`README_curso.md`](README_curso.md).

Búsqueda de una configuración de prompt (un índice por ranura `rol`, `estrategia`, `formato`, `estilo`, `cierre`, más la temperatura) que maximiza la precisión de un modelo de lenguaje sobre instancias con restricciones verificables, consultando el oráculo del curso.

## Resultado

| | |
|---|---|
| Configuración entregada | `{"rol": 5, "estrategia": 7, "formato": 0, "estilo": 5, "cierre": 1, "temperatura": 0.0}` (semana 16, confirmada por el monitor) |
| Precisión en búsqueda (100 instancias, verificadores a4cd966) | 17 % (`resultados/fase7_estrategia.json`) |
| Precisión en validación (87 instancias, `oraculo.validar`) | 14,9 %, 13 de 87 (`resultados/fase7_entrega.json`); se mide después y no decide |
| Configuración de la primera entrega | `(0, 0, 0, 5, 1)` con temperatura 0,0: 13 % en búsqueda con a4cd966 (14 % con los verificadores de entonces) |
| Método | Algoritmo 3 (ascenso por coordenadas) seguido de movimientos de dos ranuras filtrados con Successive Halving (Fase 7, paso c), en Colab T4 |
| Regla de cambio | Solo se cambia si la nueva supera a la anterior por al menos 3 puntos en búsqueda, con los mismos verificadores y las mismas instancias |

Es la **mejor configuración encontrada**, no un óptimo global demostrado. `python pruebas/verificar_entrega.py` comprueba estos datos contra `resultados/`.

## Contenido del repositorio

```
ADA-2026-2-GP01/  (fork)
├── README.md                      este archivo
├── README_curso.md                README original del curso
├── oraculo.py, ayudas.py          archivos del curso (sin modificar)
├── datos_visibles.json            instancias del curso (sin modificar)
├── proyecto_oraculo.ipynb         notebook plantilla del curso (sin modificar)
├── entrega.json                   configuración ganadora (grupo, semana, índices y temperatura)
├── notebooks/
│   ├── notebook_busqueda.ipynb    proyecto_oraculo.ipynb con el punto 4 implementado (con todas las salidas)
│   └── notebook_evaluacion.ipynb  carga entrega.json y la evalúa sobre datos de prueba
├── resultados/
│   ├── registro_busqueda.csv      las 68 evaluaciones de la primera entrega
│   └── fase7_*.json               experimentos en la T4 de la entrega final (incluida la nueva configuración)
├── pruebas/
│   ├── verificar_entrega.py       valida entrega.json contra resultados/ (sin GPU)
│   └── prueba_sintetica.py        prueba del algoritmo con un oráculo sintético (sin GPU)
└── docs/
    └── Manual_tecnico.pdf         manual técnico en formato APA (entorno, arquitectura, funcionamiento, uso y límites)
```

## Relación con el notebook del curso

`notebooks/notebook_busqueda.ipynb` es el notebook del curso (`proyecto_oraculo.ipynb`) con el **punto 4** implementado: la búsqueda aleatoria de ejemplo se reemplazó por el ascenso por coordenadas guiado por trazas. Las celdas de instalación, modelo, oráculo y entrega son las del curso. Los datos son los del benchmark del curso, `datos_visibles.json` (100 instancias de búsqueda y 87 de validación).

## Requisitos

- **Notebooks:** Google Colab con GPU **T4** (Python 3.12 o superior en Colab). La primera celda de cada notebook instala las dependencias (`transformers`, `accelerate`, `bitsandbytes`, `nltk`, `spacy`, `emoji`, `langdetect`, `immutabledict`) y descarga `oraculo.py`, `ayudas.py` y `datos_visibles.json` del [repositorio del curso](https://github.com/DanielMelo404/Proyecto-Oraculo-AyD).
- **Pruebas:** Python 3.9 o superior, sin librerías externas.

## Cómo ejecutar

### Evaluar la configuración entregada
1. Abrir `notebooks/notebook_evaluacion.ipynb` en Colab y elegir GPU T4.
2. Ejecutar la celda 1 y reiniciar la sesión cuando lo pida.
3. Ejecutar todas las celdas. Si hay un archivo `.json` de instancias en `/content`, se evalúa sobre él; si no, se evalúa sobre la validación pública.

No hay que editar código, rutas ni parámetros.

### Reproducir la búsqueda
Abrir `notebooks/notebook_busqueda.ipynb` en Colab con GPU T4 y ejecutar en orden. El caché y el registro se guardan en Google Drive, así que una desconexión no hace perder lo ya evaluado. La corrida completa tomó unas 3,4 h de GPU.

### Ejemplo pequeño sin GPU
Desde la raíz del repositorio:

```bash
python pruebas/verificar_entrega.py
python pruebas/prueba_sintetica.py
```

Salida esperada:

```
OK: entrega.json es válido, es la mejor configuración de la Fase 7 y supera a la anterior por el margen.
...
Pasadas: 2   Evaluaciones: 64   Cota teórica: 106
OK: las 3 verificaciones pasaron.
```

## Reproducibilidad

- Semilla fija (1) y temperatura 0,0 (generación determinista).
- Parámetros de la búsqueda en una sola celda del notebook de búsqueda.
- La prueba sintética usa la semilla 7 y su resultado esperado está arriba.
- `entrega.json` y el notebook de evaluación (que lo lee del repositorio) usan la misma configuración; `pruebas/verificar_entrega.py` la comprueba contra `resultados/`. El notebook de búsqueda documenta la primera entrega; la configuración final sale de la Fase 7 (`notebooks/lanzador_fase7.ipynb`).

Más detalle en el manual técnico: [`docs/Manual_tecnico.pdf`](docs/Manual_tecnico.pdf).
