# Reducción desde 3-SAT explicada para la sustentación

Versión formal: informe, Capítulo 3 (`docs/informe_final/capitulos/03_np_dureza.md`). Pruebas: `pruebas/test_sintetico.py` (las de `desde_3sat` y `generar_3sat`).

## Lo que tengo que poder decir sin notas, en orden

1. **Qué demuestro:** que CONFIG-EXACTA («¿existe una configuración con Acc ≥ t?») es NP-completa. Solo habla de la Parte 1 (oráculo exacto).
2. **Por qué hace falta generalizar:** con m = 5 y k = 8 fijos, |C| es una constante y la fuerza bruta es O(n). La dificultad aparece cuando m es parte de la entrada.
3. **Está en NP:** el certificado es la configuración; calculo Acc(c) recorriendo los pares de cada instancia y comparo con t. Es polinomial.
4. **La construcción (la dibujo):**
   - una ranura por variable, con opciones 0 = falso y 1 = verdadero;
   - una instancia por cláusula;
   - la instancia pasa si la configuración contiene alguno de sus pares: (p, 1) por x_p y (p, 0) por ¬x_p;
   - umbral t = 1.
   - Cuesta Θ(v + N): es polinomial.
5. **La idea clave (Lema 3.2):** una instancia pasa si y solo si la asignación que codifica la configuración satisface su cláusula. Con eso las dos direcciones salen solas:
   - (⇒) asignación que satisface todo → configuración con todas las instancias aprobadas → Acc = 1;
   - (⇐) Acc = 1 → todas pasan → la asignación satisface todas las cláusulas.
6. **Conclusión:** en NP + reducción polinomial desde un NP-completo = NP-completa. La optimización es NP-difícil: si encontrara el óptimo rápido, comparo su Acc con 1 y decido 3-SAT.

## Ejemplo de la pizarra

φ = (x₁ ∨ ¬x₂ ∨ x₃) ∧ (¬x₁ ∨ x₂ ∨ x₃)

| Instancia | Pares que la hacen pasar |
|---|---|
| i₁ | (1, 1), (2, 0), (3, 1) |
| i₂ | (1, 0), (2, 1), (3, 1) |

Cualquier configuración con c₃ = 1 aprueba las dos: Acc = 1, igual que x₃ = verdadero satisface φ.

## El 7/8: dos caras de la misma moneda

- **Lo imposible (Håstad, 2001):** ningún algoritmo polinomial garantiza más de 7/8 + ε del óptimo en MAX-E3-SAT, salvo P = NP. Como en mi familia Acc es la fracción de cláusulas satisfechas, lo mismo vale para mis configuraciones.
- **Lo posible en esperanza (lo demuestro yo, Proposición 3.7):** si elijo cada ranura al azar, una instancia falla solo si no aparece ninguno de sus 3 pares. Cada uno aparece con probabilidad 1/2 y de forma independiente, porque están en ranuras distintas. Falla con probabilidad 1/8, así que la precisión esperada es 7/8.
- Juntas: en esta familia 7/8 se alcanza **en esperanza** y nada mayor se puede garantizar (salvo P = NP).
- **Cuidado al decirlo:** es un promedio sobre configuraciones aleatorias. Una configuración concreta puede dar menos, y no afirmo que exista un algoritmo determinista que garantice 7/8 con el oráculo como caja negra.
- Ejemplo donde el óptimo es 7/8: las 8 cláusulas posibles sobre x₁, x₂, x₃; cada asignación falsifica exactamente una.

## Preguntas de práctica

1. *¿Por qué el modelo disyuntivo si el benchmark es todo o nada?* El problema general admite cualquier oráculo calculable en tiempo polinomial; basta con que una subfamilia sea difícil.
2. *¿Qué pasa con las 8 opciones del curso?* Agrego 6 opciones de relleno que no aparecen en ningún par; nada cambia.
3. *¿Esto dice que el caso del curso es difícil?* No: con tamaño fijo, la fuerza bruta es O(n), aunque en la práctica cueste semanas de GPU. Dice que no hay un método eficiente con garantía para el problema general.
4. *¿Por qué no Cobertura Máxima, como pide el enunciado?* La guía de la primera entrega fija 3-SAT para ADAG1. La del enunciado tenía la dirección invertida y otros huecos; la reparé (`reduccion_cobertura_maxima.md`) y da una cota más fuerte, pero con muchas opciones por ranura.
5. *¿Qué es la Parte 2, entonces?* Consultas limitadas y ruidosas: se analiza con Hoeffding (complejidad de muestreo), no con NP-dureza.
