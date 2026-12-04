# 1. Introducción

Los modelos de lenguaje responden de forma distinta según cómo se les pida algo, y la optimización automática de prompts busca la formulación que mejor funciona para una tarea (Agrawal et al., 2025; Chang y Chen, 2026). Este proyecto estudia una versión acotada y verificable de ese problema, propuesta por el curso: un prompt se arma eligiendo una opción en cada una de 5 ranuras, más una temperatura de generación, y se mide con qué fracción de instancias el modelo cumple todas sus restricciones (DanielMelo404, 2026; JuManoel, 2026). El modelo es `Qwen/Qwen3-1.7B` (Qwen Team, 2025). Cada consulta al modelo cuesta tiempo de GPU, así que el objetivo no es solo encontrar una buena configuración, sino hacerlo con pocas consultas.

**Objetivo.** Formalizar el problema, demostrar su dificultad computacional, diseñar y analizar algoritmos exactos y heurísticos con su función de eficiencia, validarlos experimentalmente y aplicar el mejor al modelo real para mejorar la configuración de la primera entrega.

**Qué cambió desde la primera entrega.**

- **Los verificadores quedan fijados.** Las restricciones se califican con los verificadores de open-instruct en el commit `a4cd966`. Con esa versión, la precisión en búsqueda de la configuración anterior pasa de 14 % a 13 %, sin que cambie ninguna respuesta del modelo (Sección 7.1).
- **El tamaño de la entrada.** La entrada es el catálogo de opciones y las instancias, de tamaño Θ(m·k + n); el número de configuraciones sin contar la temperatura, 32.768, es el espacio de búsqueda que se deriva de ella y crece de forma exponencial en m (Sección 2.2).
- **El presupuesto B.** Todos los algoritmos reciben un presupuesto de consultas y lo comprueban antes de cada evaluación (Sección 5.7).
- **Los cuatro algoritmos del enunciado**, cada uno con una variante, en lugar del ascenso por coordenadas solo, que se basa en el descenso por coordenadas de la optimización continua (Wright, 2015).
- **Una nueva configuración.** La estrategia elegida en el sintético llevó la precisión en búsqueda de 13 % a 17 %, y `entrega.json` cambió a (5, 7, 0, 5, 1) (Sección 7.3).

**Organización.** El Capítulo 2 formaliza el problema en dos partes: con un oráculo exacto y con consultas limitadas y ruidosas. El Capítulo 3 demuestra que la versión exacta es NP-completa. El Capítulo 4 analiza los algoritmos exactos y el Capítulo 5 las heurísticas, con sus funciones de eficiencia y sus garantías. El Capítulo 6 compara esas funciones con mediciones, y el Capítulo 7 presenta los experimentos con el modelo real. Los Capítulos 8, 9 y 10 discuten los resultados, sus límites y las conclusiones. Los apéndices documentan la reproducibilidad, las correcciones a la primera entrega, las sesiones de la Fase 7, los errores del enunciado y la retroalimentación.

**Convenciones.** Todos los números del informe salen de archivos de `resultados/` o de las salidas guardadas de los notebooks (Apéndice A). Las precisiones se dan con su partición: búsqueda (100 instancias) o validación (87). Una configuración encontrada por una heurística se llama «mejor configuración encontrada»: no se afirma que sea óptima.
