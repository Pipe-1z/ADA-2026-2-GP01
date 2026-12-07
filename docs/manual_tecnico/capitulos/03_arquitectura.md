# 3. Arquitectura

El repositorio es un fork de `JuManoel/ADA-2026-2-GP01` (JuManoel, 2026). Los archivos del curso se conservan sin cambios en la raíz, y la solución se agrega en carpetas propias. La Figura {{figura:arbol}} muestra la estructura, generada desde los archivos que git rastrea: si se agrega un archivo en un lugar que la figura no describe, el armado del manual falla.

**Figura {{figura:arbol}}**
*Estructura del Repositorio*

```
{{man.arbol}}
```

*Nota.* Las cantidades de archivos son las del repositorio al armar este manual. `cache/` y `.venv/` no se suben.

## 3.1 Archivos del Curso

`oraculo.py`, `ayudas.py`, `datos_visibles.json` y `proyecto_oraculo.ipynb` no se modifican. `oraculo.py` se usa solo a través de su interfaz pública: `Oraculo.evaluar(config, instancias, semilla)` devuelve la precisión y las trazas (una por instancia fallida, con `id`, `violo`, la primera restricción violada, y `salida`); `Oraculo.validar(config, n)` mide sobre la partición de validación; `espacio(temps)` lista las configuraciones válidas, y `CATALOGO` y `TEMPERATURAS` describen las opciones. El caché que escribe el oráculo se trata como un archivo de datos.

## 3.2 Paquete `oraculo_ada`

La Tabla {{tabla:componentes}} describe la responsabilidad de cada módulo del paquete.

**Tabla {{tabla:componentes}}**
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
