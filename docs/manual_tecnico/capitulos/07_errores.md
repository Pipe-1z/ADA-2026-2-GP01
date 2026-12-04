# 7. Errores Conocidos y Soluciones

La Tabla {{tabla:errores}} reúne los errores observados durante el desarrollo y la forma de resolverlos.

**Tabla {{tabla:errores}}**
*Errores Conocidos y Soluciones*

| Síntoma | Causa | Solución |
|---|---|---|
| `UnicodeDecodeError` al cargar `datos_visibles.json` en Windows | `ayudas.py` abre el archivo sin indicar la codificación y Python usa cp1252 | Activar `PYTHONUTF8=1` antes de ejecutar (Sección 2.2) |
| `ModuleNotFoundError` de `open_instruct` | El clon de open-instruct no está en `../open-instruct` | Clonarlo allí o indicar su ruta en `ORACULO_OPEN_INSTRUCT` |
| `cargar_modelo` falla con un error poco claro | No se reinició la sesión de Colab después de la celda 1 | Reiniciar la sesión y seguir desde la celda 2 |
| Mensaje de que no hay GPU | El entorno de Colab no tiene GPU asignada | Seleccionar T4 GPU y empezar desde la celda 1 |
| `MessageError: credential propagation was unsuccessful` | No se concedieron todos los permisos de Google Drive | Repetir marcando todas las casillas o montar Drive desde el panel de archivos |
| La sesión de Colab se corta a mitad de un paso | Límite de uso de Colab | Volver a ejecutar el mismo paso: el caché en Drive conserva lo evaluado y el libro de consultas mantiene el tope |
| `PresupuestoAgotado` fuera de un algoritmo | Se llamó a `evaluar` dentro de un presupuesto abierto que no alcanza | Es el comportamiento esperado: los algoritmos la atrapan y devuelven la mejor configuración encontrada (Sección 4.2) |
| El paso de la Fase 7 se niega a correr | El caché está dañado o incompleto, o la GPU no es la T4 | Revisar el mensaje: cada comprobación indica qué archivo o condición falla |
| Aviso de versión de transformers en el notebook de evaluación | Colab instaló otra versión | Volver a ejecutar la celda 1 y reiniciar; con otra versión las respuestas pueden cambiar (Sección 9.3 del informe) |
| Aviso de memoria del asignador de CUDA | Fragmentación de la memoria de la GPU en una sesión larga | La corrida sigue; si se detiene por falta de memoria, reiniciar la sesión y repetir el paso |
| El PDF no se genera | Edge o Chrome ya están abiertos con el perfil del usuario o no están instalados | `pdf.py` usa un perfil temporal; si no encuentra el navegador, lo indica |
