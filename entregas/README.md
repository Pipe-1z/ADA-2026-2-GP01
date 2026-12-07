# Entregas por pieza (segunda entrega)

Archivo generado por `python scripts/controles_g1.py entregas`; no se edita a mano.

Un archivo por algoritmo con su variante, con el mismo formato de `entrega.json` (grupo, configuración y semana, sin campos extra). **El `entrega.json` principal no cambia**: es la mejor configuración encontrada en el espacio completo y coincide con la de Successive Halving + temperatura.

| Archivo | Algoritmo | Variante | Configuración (rol, estrategia, formato, estilo, cierre; temperatura) | Precisión en búsqueda | Fuente | Alcance | Comando para reproducirla |
|---|---|---|---|---|---|---|---|
| `entrega_sh_temperatura.json` | Successive Halving (eliminación sucesiva) | Temperatura | (5, 7, 0, 5, 1; 0,0) | 17 % | `resultados/fase7_estrategia.json` (Fase 7: filtro por SH y paso de temperatura con 0,3 y 0,7, medidos con el modelo real en la T4) | Espacio completo | `python scripts/controles_g1.py entregas` (copia la configuración de la Fase 7; no consulta el modelo) |
| `entrega_coordenadas_recocido.json` | Búsqueda local por coordenadas | Recocido simulado | (7, 3, 3, 6, 3; 0,0) | 14 % | `resultados/entregas_piezas.json`, sobre la tabla real `resultados/fase7_tabla_subespacio.json` | Subespacio de 32 | `python scripts/controles_g1.py entregas` |
| `entrega_uniforme_ucb1.json` | Reparto uniforme | UCB1 | (7, 7, 3, 6, 3; 0,0) | 14 % | `resultados/entregas_piezas.json`, sobre la misma tabla | Subespacio de 32 | `python scripts/controles_g1.py entregas` |

Parámetros fijados antes de correr en `resultados/controles_g1_plan.json` (sección `entregas`): recocido con τ₀ = 0,05, α = 0,95, 500 propuestas, inicio por defecto, semilla 1 y B = 1600; UCB1 con B = 1600 y semilla 1 para el orden de las instancias. Las precisiones del subespacio se calculan con la tabla de veredictos medidos con el modelo real en la T4 y no se comparan con la del espacio completo, porque el subespacio no contiene esa configuración. Las trazas están en `logs/entrega_coordenadas_recocido.log`, `logs/entrega_uniforme_ucb1.log` y `logs/fase7_estrategia.log`.

`pruebas/test_entregas_piezas.py` comprueba que cada archivo tiene el formato de `entrega.json` y coincide con su resultado.
