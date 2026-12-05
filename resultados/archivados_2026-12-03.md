# Archivos archivados del 3 de diciembre de 2026

Copias que se descargaron de Colab y Google Drive el 3 de diciembre de 2026, durante el diagnóstico de la validación (Sección 7.6 del informe). Se conservan como evidencia. **Ni el informe ni el manual las usan**: sus números salen de los archivos sin sufijo de fecha.

| Archivo | Qué es | En qué difiere del archivo que usa el informe |
|---|---|---|
| `fase7_preparar_2026-12-03.json` | Nueva ejecución del paso `preparar` de la Fase 7 en la T4, hecha el 3-dic sobre el caché de Drive | El libro tenía 19.832 consultas porque ya incluía las de la Fase 7, frente a las 6.087 de `fase7_preparar.json`, la ejecución original del 25-nov que abrió el libro. Además registra las versiones de los paquetes. |
| `fase7_verificacion_2026-12-02.json` | Verificación del caché principal ejecutada en la T4 el 2-dic a las 19:40, según sus metadatos; se descargó el 3-dic con las demás copias | Tiene los mismos datos que `fase7_verificacion.json`; solo cambian los metadatos (fecha, hash de git y hardware). La copia del repositorio se ejecutó en CPU. |
| `entrega_propuesta_2026-12-03.json` | Configuración propuesta por la Fase 7 en el formato de `entrega.json` | Tiene la misma configuración que `entrega.json`, pero con `"semana": 11`; la entrega final usa la semana 16. |

El notebook del mismo día está en `notebooks/ejecuciones/diagnostico_validacion_2026-12-03_cpu_claves.ipynb`. Es la sesión de comparación en CPU de `diagnostico_validacion_2026-12-03_comparacion_cpu.ipynb` con una celda más, que lista las claves de los cachés de validación con transformers 5.24.1 y 5.25.0: en los dos hay 87 entradas con los mismos ids de instancia.

El zip original (`resultados_fase7 (1).zip`) contenía además doce archivos idénticos a los de `resultados/`, que no se duplicaron.
