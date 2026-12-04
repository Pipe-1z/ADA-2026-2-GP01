# 1. Propósito y Alcance

Este manual describe cómo está construida la solución del Proyecto Oráculo en su entrega final y cómo reproducirla sin ayuda de su autor. El problema, propuesto por el curso (DanielMelo404, 2026; JuManoel, 2026), es elegir una opción en cada una de {{datos.m}} ranuras de un prompt ({{datos.ranuras}}), con {{datos.k}} opciones cada una, más una temperatura de generación, de modo que el modelo {{f7.modelo}} (Qwen Team, 2025) cumpla todas las restricciones verificables del mayor número posible de instancias, gastando pocas consultas al modelo.

La configuración entregada en `entrega.json` es {{ent.config}} con temperatura {{ent.temp}}. Es la mejor configuración encontrada, no una configuración óptima: logra {{est.mejor_p}} en las {{datos.n_busqueda}} instancias de búsqueda y {{ent.val_p}} ({{ent.val}}) en las de validación. El análisis, las demostraciones y los experimentos están en el informe técnico final (`docs/Informe_tecnico_final_APA.pdf`); este manual se limita a lo necesario para instalar, ejecutar, probar y mantener el código.

El código está en el fork `Pipe-1z/ADA-2026-2-GP01`, rama `main` (Henao, 2026). Como en el informe, ningún número de este manual está escrito a mano: cada uno sale de un archivo de `resultados/`, de la salida guardada de un notebook o del propio repositorio, y lo inserta `scripts/informe/armar.py` (Sección 5.5).
