# Informe técnico final: esqueleto e índice (Fase 8)

Índice aprobado por el autor el 3 de diciembre de 2026, con sus ajustes. Este archivo **no es el informe**: es la estructura con la fuente de cada sección.

**Formato.** El mismo de la primera entrega: APA 7, HTML exportado a PDF con Chromium (así se produjo `docs/referencia/Informe_primera_entrega_APA.pdf`).
- Las tablas y figuras se generan con scripts desde `resultados/`. **Ningún número se escribe a mano** (CLAUDE.md, regla 4).
- Toda afirmación teórica se demuestra o se cita (regla 9).
- Las comunicaciones del monitor van **solo en el texto**, en formato APA 7 de comunicación personal «(J. Manoel, comunicación personal, noviembre de 2026)», **sin entrada** en la lista de referencias y sin día (el autor no tiene la fecha exacta). Son dos y se citan por separado, con la misma forma: el techo de 24 a 28 % y el pedido de una variante por algoritmo. Se generan con `cita_monitor` en `scripts/informe/valores.py`.

**Pesos de la rúbrica** (enunciado, §7): formalización 10 %, NP-dureza 10 %, T(n) del exacto 10 %, heurísticas con T(n) y cota 15 %, validación experimental 10 % y sustentación 45 %.

Estado de cada sección: ✅ material listo, ◐ parcial, ☐ por hacer.

---

## Portada, Resumen y palabras clave ◐ (borrador: `docs/informe_final/capitulos/00_resumen.md`; portada en `scripts/informe/pdf.py`)
- Resumen de 250 palabras como máximo.
- Contenido: problema, método, configuración entregada como **mejor configuración encontrada** (regla 5), búsqueda y validación con su n.
- Fuentes: `resultados/fase7_estrategia.json`, `fase7_entrega.json`.

## 1. Introducción ◐ (borrador: `docs/informe_final/capitulos/01_introduccion.md`)
- **Contenido:** problema, objetivo y qué cambió desde la primera entrega:
  - verificadores a4cd966, que cambian la precisión de la configuración anterior;
  - la nueva configuración;
  - el control del presupuesto B.
- **Fuentes:** `fase0_verificacion_cache.json`, `registro_busqueda_recalificado_a4cd966.csv`, `fase7_estrategia.json`.
- **Correcciones que se atienden:** I11 y la sección 0 de `docs/correcciones_primera_entrega.md`.

## 2. Formalización (10 %) ◐ (borrador: `docs/informe_final/capitulos/02_formalizacion.md`; datos: `scripts/fase8_datos.py`)
- **2.1 Ranuras, catálogo, instancias y oráculo.**
  - Fuente del número de tipos de restricción por partición, generado por script: `datos_visibles.json`.
  - Corrección I10.
- **2.2 Tamaño de la entrada Θ(m·k + n) frente al espacio de búsqueda |C| = Πk_p.**
  - Fuente: `docs/derivaciones/algoritmo1_backtracking.md`, §1.
  - Atiende el ítem 1 de la retroalimentación y la corrección I13.
- **2.3 Parte 1:** oráculo exacto; entrada, salida, objetivo y versión de decisión CONFIG-EXACTA.
- **2.4 Parte 2:** consultas limitadas y ruidosas; presupuesto B; Hoeffding (1963).
- **2.5 Variante: temperatura.** Espacio C′ = C × T; temperatura como sexta ranura.

## 3. NP-dureza por reducción (10 %) ◐ (borrador: `docs/informe_final/capitulos/03_np_dureza.md`; sustentación: `docs/sustentacion/reduccion_3sat.md`)
- **3.1 Pertenencia a NP.**
- **3.2 3-SAT y la transformación:**
  - una ranura por variable, k = 2;
  - una instancia por cláusula;
  - umbral t = 1;
  - tamaño de la construcción Θ(v + N).
- **3.3 Correctitud:** las dos direcciones, por separado, y el ejemplo como ilustración (`pruebas/test_sintetico.py`).
- **3.4 Optimización e inaproximabilidad:** 7/8 por MAX-3-SAT (Håstad, 2001). Alcance: familia general con m variable frente al proyecto con m = 5 fijo y la Parte 2.
- **3.5 La reducción desde Cobertura Máxima del enunciado (§4.4): qué tiene de correcto, qué le falta y por qué se usa 3-SAT.** ✅
  - Fuente: `docs/derivaciones/reduccion_cobertura_maxima.md`; pruebas: `pruebas/test_reduccion_cobertura.py`.
  - **Correcto:**
    - el problema de partida es NP-difícil (Karp, 1972);
    - la idea de que cada elección de una ranura «cubre» un conjunto de reglas.
  - **Le falta o lo confunde:**
    0. La dirección está invertida: describe el problema de las configuraciones como una cobertura (configuraciones ≤ Cobertura Máxima), en lugar de transformar cualquier caso de Cobertura Máxima en uno de configuraciones.
    1. No construye la transformación ni prueba las dos direcciones. «Isomórfica» se afirma, no se demuestra.
    2. Cobertura Máxima es una disyunción: un elemento queda cubierto si **algún** conjunto lo cubre. La evaluación es todo o nada sobre **todas** las reglas de una instancia, una conjunción. Si el universo son las reglas, la precisión no cuenta elementos cubiertos.
    3. Cobertura Máxima elige k conjuntos libremente. La configuración elige **exactamente una** opción por ranura. Falta el artilugio que lo resuelve: k ranuras, cada una con todos los conjuntos como opciones, y una instancia por elemento que pasa si alguna ranura elige un conjunto que la contiene. Es el modelo disyuntivo del proyecto.
    4. Mezcla la Parte 1 con la Parte 2: el «presupuesto B» de consultas no es la cardinalidad k de Cobertura Máxima.
    5. No da la versión de decisión ni el umbral, ni prueba la pertenencia a NP.
  - **Por qué 3-SAT:**
    - lo fija la guía de la primera entrega para ADAG1. Cita exacta: `docs/referencia/Guia_Primera_Entrega_ADAG_2026B_Actualizada_Grupo1.pdf`, página 1, sección «4. En el mismo informe: demostración de NP-dureza», tabla con las columnas «Grupo | Qué componente justificar | Reducción indicada en el enunciado». La fila de ADAG1 dice: «Configuración óptima con oráculo exacto (parte 1).» | «Desde 3-SAT. La parte de consultas ruidosas se analiza por complejidad de muestreo.»
    - **Inconsistencia que se reporta:** la columna dice «indicada en el enunciado», pero el enunciado (`docs/referencia/Proyecto_ADAG1.docx`, §4.4) no menciona 3-SAT. Pide la reducción «desde Cobertura Máxima (Maximum Coverage)». El informe sigue la guía, que fija la reducción por grupo, y explica la diferencia en este apartado;
    - se mapea directamente al modelo disyuntivo con k = 2, y la prueba de las dos direcciones es corta;
    - da la cota de inaproximabilidad 7/8 (Håstad, 2001).
  - **Comparación:** la construcción reparada (q ranuras con la colección completa como opciones, una instancia por elemento) cumple Acc·u = cobertura. Da una segunda prueba de NP-completitud y la cota de inaproximabilidad de Feige (1998, Teorema 5.3, p. 648): ninguna garantía polinomial mayor que 1 − 1/e + ε, salvo P = NP (en Cobertura Máxima el voraz sí garantiza 1 − 1/e). Es **más fuerte** que la de 7/8 porque 1 − 1/e < 7/8, pero para una familia con k_p = r opciones por ranura, que crece con la entrada; la de 3-SAT vale ya con k_p = 2.

## 4. Algoritmos exactos y deducción de T(n) (10 %) ◐ (borrador: `docs/informe_final/capitulos/04_algoritmos_exactos.md`; sustentación: `docs/sustentacion/algoritmo1_backtracking.md`)
- **4.1 Fuerza bruta:** T = n·k^m.
- **4.2 Algoritmo 1, backtracking con poda por cota:** árbol, cota, Lemas 1 y 2 (admisibilidad), peor caso por conteo paso a paso y medición de la poda.
  - Fuente: `docs/derivaciones/algoritmo1_backtracking.md`.
  - Resultados: `fase3_backtracking.json`, `fase6_validacion.json`.
- **4.3 Backtracking con la temperatura como sexta ranura:** T = n·|T|·k^m; nodos Σ_{d=0}^{m} k^d.
  - Resultados: `fase7_variantes_sinteticas.json`, `figuras/fase7_backtracking_temperatura.png`.

## 5. Heurísticas: diseño, T(n) y garantías (15 %) ◐ (borrador: `docs/informe_final/capitulos/05_heuristicas.md`; sustentación: `docs/sustentacion/algoritmo2_successive_halving.md`, `algoritmo3_coordenadas.md`, `recocido_simulado.md`, `algoritmo4_reparto.md`)
- **5.1 Algoritmos y variantes elegidos.** Tabla con algoritmo, variante y justificación de cada elección; tres variantes que cubren los cuatro algoritmos; el monitor aclaró que los grupos de tres hacen una variante más sobre el primer algoritmo, y el trabajo es individual.

  | Algoritmo | Variante | Justificación |
  |---|---|---|
  | 1. Backtracking | Temperatura como ranura | Es la variante del enunciado que cambia el espacio: obliga a recalcular la T(n) del exacto (|T|·k^m hojas) y se valida en el sintético sin gastar las 6.400 consultas reales. |
  | 2 y 4. Successive Halving y reparto | UCB1 | Es el reparto adaptativo secuencial del enunciado (§4.5), con garantía publicada (Auer et al., 2002). Compite con SH con el mismo B. |
  | 3. Coordenadas | Recocido simulado | Usa el mismo vecindario de una ranura y ataca la debilidad demostrada del Algoritmo 3: acepta empeorar para cruzar valles (Kirkpatrick et al., 1983). |

- **5.2 Algoritmo 2, Successive Halving:**
  - fórmula exacta con el tope de n;
  - corrección de 3840, 144 y 91.444, y de la complejidad sin tope (I8, I9, I12);
  - probabilidad de eliminar la mejor.
  - Fuentes: `docs/derivaciones/algoritmo2_successive_halving.md`; `fase4_formula_sh.json`, `fase4_probabilidad_sh.json`.
- **5.3 Algoritmo 3, coordenadas:**
  - T = Θ(m·k·n) paso a paso (Lema 1);
  - Lema 2 y Teorema 1, con ranuras independientes;
  - contraejemplo construido y Teorema 2: razón 1/n;
  - poda permanente frente a óptimo local.
  - Fuentes: `docs/derivaciones/algoritmo3_coordenadas.md`; `fase2_coordenadas_reproduccion.json`, `fase2b_estrategias.json`.
- **5.4 Recocido simulado:**
  - T_sol = n(1 + P) y T_cob ≤ n·min(1 + P, |C|) paso a paso;
  - Teorema 3 (la aguja: sin garantía con P finito).
  - Fuentes: `docs/derivaciones/recocido_simulado.md`; `fase7_variantes_sinteticas.json`, `figuras/fase7_recocido_*.png`.
- **5.5 Algoritmo 4, reparto uniforme frente a adaptativo.**
  - Fuentes: `docs/derivaciones/algoritmo4_reparto.md`, §§1–3; `fase5_reparto.json`, `figuras/fase5_reparto_*.png`.
- **5.6 UCB1:**
  - Q = min(B, K·n) y CPU Θ(K·Q) paso a paso;
  - garantía de regret acumulado y su alcance.
  - Fuente: `docs/derivaciones/algoritmo4_reparto.md`, §4 y §4.1.
- **5.7 Control del presupuesto B en todos los algoritmos:** comprobación antes de cada evaluación; modos «nuevas» y «propias».
  - Fuente: `pruebas/test_presupuesto.py`.
  - Atiende el ítem 7 y la corrección I14.
- **5.8 Estrategias de mejora en el sintético calibrado** y elección de la estrategia para la Fase 7.
  - Fuentes: `fase2b_*`, `fase4_estrategias.json`, `fase5_estrategias.json`, `figuras/fase5_estrategias.png`.

## 6. Validación experimental (10 %) ◐ (borrador: `docs/informe_final/capitulos/06_validacion_experimental.md`; figura nueva: `scripts/fase8_figura_tiempo.py` → `figuras/fase7_tiempo_t4.png`)
- **6.1 Metodología:**
  - consultas (métrica principal) y cómputo en CPU por separado;
  - 5 tamaños o más, con repeticiones;
  - pendientes log-log y cocientes entre lo observado y lo teórico.
- **6.2 Resultados por algoritmo.**
  - Fuentes: `fase6_validacion.json`, `figuras/fase6_*.png`, `fase7_variantes_sinteticas.json`.
- **6.3 Tiempo real en la T4 frente a n:** T ≈ a + b·n por evaluación, con pendiente log-log menor que 1 por el costo fijo.
  - Fuente: `fase7_tiempo.json`.
- **6.4 Consecuencia del costo fijo por evaluación:** Successive Halving con n₀ pequeño ahorra consultas, pero no tiempo de GPU en la misma proporción. ✅
  - Tabla generada: `scripts/fase8_costo_fijo.py` → `resultados/fase8_costo_fijo.json` y `.md` (A medido, B modelo, C SH sobre 490 vecinos, D sesiones); notas, §16.
  - Una evaluación de n₀ instancias cuesta a + b·n₀ segundos, así que el tiempo por consulta es a/n₀ + b, mucho mayor con n₀ pequeño que con n = 100.
  - Se calcula por script con el ajuste de `fase7_tiempo.json` y se contrasta con las sesiones reales de la Fase 7:
    - consultas y duración por sesión: `fase7_sesiones.json`, `fase7_sesiones_transcritas.json`;
    - segundos de la sesión de la estrategia: `fase7_estrategia.json`.
  - Conclusión que hay que demostrar con esos datos: la métrica «consultas» subestima el costo real de las estrategias con muchas evaluaciones pequeñas.

## 7. Experimentos con el modelo real (Colab T4) ◐ (borrador: `docs/informe_final/capitulos/07_experimentos_reales.md`; sustentación: `docs/sustentacion/fase7_subespacio.md`)
- **7.1 Entorno y reproducibilidad:**
  - T4 (regla 14), open-instruct a4cd966 y versiones fijadas;
  - diagnóstico 13/87 frente a 14/87;
  - caché, libro y bitácora de sesiones;
  - el incidente del paso (d) como evidencia del control de B.
  - Fuentes: notas del informe, §§9, 10 y 14; `fase7_diagnostico_validacion_*.json`, `fase7_sesiones*.json`.
- **7.2 Paso pendiente (0,0,0,6,1):** completa el camino del Algoritmo 3. Fuente: `fase7_pendiente.json`.
- **7.3 Estrategia (c):** Algoritmo 3 más movimientos de dos ranuras filtrados con SH; **mejor configuración encontrada**. Fuente: `fase7_estrategia.json`.
- **7.4 Subespacio con óptimo exacto (d):**
  - el Algoritmo 3 frente al óptimo;
  - la causa es la poda permanente;
  - el azar supera al Algoritmo 3, con la salvedad de que es un solo subespacio;
  - ranuras acopladas.
  - Fuentes: `fase7_subespacio*.json`; notas, §11.
- **7.5 Variantes en la tabla real (nivel b) y experimento de temperatura (nivel c).**
  - Fuentes: `fase7_variantes.json`, `fase7_temperatura.json`; notas, §12.
- **7.6 Regla de entrega y validación:**
  - margen de 3 puntos, decidido antes;
  - validación 13/87, oficial;
  - discrepancia con el 14/87, explicada a nivel de instancia;
  - **McNemar, tal cual** (pedido del autor, 3-dic-2026): la nueva configuración mejora en las dos particiones y en la misma dirección, pero la diferencia no es significativa (p = 0,388 en búsqueda y 0,219 en validación, con las claves `mcnemar.*`); el cambio de la entrega se basó en la regla práctica del margen, fijada antes de correr, no en una prueba de significancia.
  - Fuentes: `fase7_entrega.json`, `fase7_diagnostico_validacion_*.json`; notas, §14.

## 8. Discusión ◐ (borrador: `docs/informe_final/capitulos/08_discusion.md`)
- Por qué se estancaba la búsqueda: poda permanente y dependencia entre ranuras; lo que el contraejemplo predice y lo que se observó.
- El techo que indicó el monitor (comunicación personal, solo en el texto).
- Qué está demostrado y qué solo observado (ítem 12).

## 9. Supuestos y limitaciones ◐ (borrador: `docs/informe_final/capitulos/09_limitaciones.md`; incluye que el plan de las variantes se escribió conociendo las precisiones agregadas del subespacio, pedido del autor el 4-dic-2026)
- Un solo subespacio real.
- Una muestra por temperatura.
- n = 100.
- Límites del sintético calibrado.
- Versiones de software (§14 de las notas).
- Familias del test privado: la configuración se eligió con las familias de `datos_visibles.json`; su rendimiento en familias nuevas no está garantizado, y calificarlas depende de los verificadores del curso (`registros`; §15 de las notas).

## 10. Conclusiones ◐ (borrador: `docs/informe_final/capitulos/10_conclusiones.md`)
- Repetir lo de McNemar de la Sección 7.6 con la misma redacción: mejora en las dos particiones y en la misma dirección, no significativa (p de `mcnemar.*`); el cambio se basó en la regla práctica fijada antes de correr.

## Referencias (APA 7) ◐ (borrador: `docs/informe_final/capitulos/12_referencias.md`; `armar.py` comprueba que cada cita tenga entrada y cada entrada se cite)
**Ya usadas:**
- Agrawal et al. (2025)
- Chang y Chen (2026)
- Cook (1971)
- Karp (1972)
- Håstad (2001)
- Hoeffding (1963)
- Qwen Team (2025)
- Wright (2015)
- DanielMelo404 (2026)
- JuManoel (2026)

**Verificadas el 3-dic-2026 para la entrega final:**
- Kirkpatrick, S., Gelatt, C. D., Jr., & Vecchi, M. P. (1983). Optimization by simulated annealing. *Science, 220*(4598), 671–680. https://doi.org/10.1126/science.220.4598.671
- Auer, P., Cesa-Bianchi, N., & Fischer, P. (2002). Finite-time analysis of the multiarmed bandit problem. *Machine Learning, 47*(2–3), 235–256. https://doi.org/10.1023/A:1013689704352
- Håstad, J. (2001). Some optimal inapproximability results. *Journal of the ACM, 48*(4), 798–859. https://doi.org/10.1145/502090.502098
- Karnin, Z., Koren, T., & Somekh, O. (2013). Almost optimal exploration in multi-armed bandits. *Proceedings of the 30th International Conference on Machine Learning*, PMLR 28(3), 1238–1246. https://proceedings.mlr.press/v28/karnin13.html
- Jamieson, K., & Talwalkar, A. (2016). Non-stochastic best arm identification and hyperparameter optimization. *Proceedings of the 19th International Conference on Artificial Intelligence and Statistics*, PMLR 51, 240–248. https://proceedings.mlr.press/v51/jamieson16.html
- Allen Institute for AI. (2026). *open-instruct* (commit a4cd966) [Software]. GitHub. https://github.com/allenai/open-instruct (verificadores de las restricciones; commit del 21-nov-2026 comprobado en el clon local).
- Feige, U. (1998). A threshold of ln *n* for approximating set cover. *Journal of the ACM, 45*(4), 634–652. https://doi.org/10.1145/285055.285059

**Notas:**
- Successive Halving se atribuye a Karnin et al. (2013), que lo proponen para identificar el mejor brazo con presupuesto fijo; Jamieson y Talwalkar (2016) lo aplican a la optimización de hiperparámetros, que es el uso de este proyecto. Se citan los dos.
- DOI de Auer et al. (2002) y de Feige (1998) resueltos el 3-dic-2026 en doi.org (metadatos de Crossref): Auer, número 2–3, pp. 235–256, mayo de 2002; Feige, 45(4), pp. 634–652, julio de 1998. Coinciden con las entradas.

## Apéndices ◐ (borrador: `docs/informe_final/capitulos/11_apendices.md`)
- **A.** Repositorio y reproducibilidad: archivos, notebooks con salidas (regla 18) y pasos.
- **B.** Correcciones a la primera entrega (I1 a I14 de `docs/correcciones_primera_entrega.md`).
- **C.** Sesiones de la Fase 7 (bitácora y numeración).
- **D.** Errores numéricos del enunciado y su corrección: 3840, 144, 432, n = 150, 91.444, k_max = 4, el factor m que falta en el Algoritmo 3, Σk_i frente a Σ(k_i − 1), y Cobertura Máxima frente a 3-SAT.
- **E.** Trazabilidad de los 19 ítems de la retroalimentación de la primera entrega. Tabla con el ítem, la sección del informe o del manual donde se atiende y qué cambió.
  - Se genera desde `docs/correcciones_primera_entrega.md`, §4, completando la columna «sección» cuando el informe esté escrito.
  - No copia el contenido del archivo local de retroalimentación, que contiene la calificación (regla 18).

## Orden de trabajo
1. ✅ Derivaciones que faltaban (3 de diciembre):
   - `docs/derivaciones/algoritmo3_coordenadas.md`;
   - `docs/derivaciones/recocido_simulado.md`;
   - UCB1, en `algoritmo4_reparto.md`, §4.1;
   - explicaciones en `docs/sustentacion/`;
   - pruebas en `pruebas/test_derivaciones.py`.
2. ✅ `docs/derivaciones/reduccion_cobertura_maxima.md` (§3.5), con `desde_cobertura_maxima`, sus pruebas y la explicación en `docs/sustentacion/`.
3. ✅ Script de la tabla del costo fijo (§6.4): `scripts/fase8_costo_fijo.py`.
4. ✅ Scripts del informe (HTML y PDF: `scripts/informe/pdf.py` → `docs/Informe_tecnico_final_APA.pdf`): `scripts/informe/valores.py` (cada número desde `resultados/`) y `armar.py` (plantillas con `{{clave}}`, numeración de tablas y ecuaciones, revisión de cifras escritas a mano). Falta el HTML y el PDF.
5. ☐ Redacción, capítulo por capítulo.
6. ☐ Apéndice E y auditoría de números (Fase 10).
