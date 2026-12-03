# Reducción desde Cobertura Máxima explicada para la sustentación

Versión formal: `docs/derivaciones/reduccion_cobertura_maxima.md`. Pruebas: `pruebas/test_reduccion_cobertura.py`.

## Por qué existe este documento

El enunciado (§4.4) pide reducir desde Cobertura Máxima; la guía de la primera entrega pide 3-SAT para ADAG1. Yo uso 3-SAT como reducción principal, pero tengo que poder decir qué le falta a la del enunciado y cómo se arregla.

## Qué le falla a la del enunciado (en orden de gravedad)

1. **Va en la dirección contraria.** Para decir «mi problema es difícil» tengo que convertir **cualquier** caso de un problema difícil en un caso de **mi** problema. El enunciado describe mi problema como una cobertura: eso solo diría que mi problema no es más difícil que Cobertura Máxima.
2. **No hay construcción ni prueba de las dos direcciones.** «Isomórfica» no es una demostración.
3. **Cubrir reglas no es lo mismo que acertar instancias.** Una instancia solo cuenta si cumple **todas** sus reglas. Ejemplo de una ranura: la opción A cumple 2 de las 3 reglas de i₁ y no hace pasar a nadie; la opción B cumple la única regla de i₂ y da 1/3. Más reglas cubiertas no significa más precisión.
4. **Una opción por ranura** frente a «elegir k conjuntos cualesquiera».
5. **El presupuesto B no es la k de Cobertura Máxima.** B son consultas (Parte 2); k termina siendo el número de ranuras.
6. Falta la versión de decisión con su umbral.

## La construcción reparada (la debo poder dibujar)

Elegir q conjuntos de r = tener q ranuras, cada una con las r opciones «elijo S_j».

- **Una instancia por elemento** e: pasa si **alguna** ranura eligió un conjunto que contiene a e.
- Entonces (Lema 1): **precisión × u = elementos cubiertos.** Es la idea clave: la precisión cuenta exactamente lo que cuenta Cobertura Máxima.
- Umbral: t/u.

Ejemplo de la pizarra: S₁ = {1, 2, 3}, S₂ = {3, 4}, S₃ = {4, 5}, q = 2. La configuración (1, 3) cubre todo y da Acc = 1; (1, 1) repite S₁ y da 3/5.

## Las dos direcciones

- (⇒) Si q conjuntos cubren ≥ t, pongo cada uno en una ranura: por el Lema 1, Acc ≥ t/u.
- (⇐) Si Acc(c) ≥ t/u, los conjuntos de c cubren ≥ t. **Detalle que me pueden preguntar:** c puede repetir un conjunto, y Cobertura Máxima pide q distintos. Lo arreglo agregando conjuntos cualesquiera hasta tener q distintos; agregar conjuntos nunca reduce lo cubierto. Para eso necesito q ≤ r, y si q ≥ r el caso es trivial (tomo todos).

## Lo que gano: una cota más fuerte

- En Cobertura Máxima, el voraz **garantiza** 1 − 1/e ≈ 63,2 % del óptimo (Feige, 1998, Proposición 5.1).
- Feige (1998, Teorema 5.3): ningún algoritmo polinomial garantiza **más** de 1 − 1/e + ε, salvo P = NP. Es un umbral exacto, porque 1 − 1/e sí se puede garantizar.
- Como la precisión es exactamente la cobertura dividida entre u, un algoritmo que garantizara más de 1 − 1/e + ε del óptimo en mi problema lo haría también en Cobertura Máxima. No afirmo que en mi problema se pueda alcanzar 1 − 1/e.
- Es más fuerte que el 7/8 de 3-SAT porque 1 − 1/e < 7/8: prohíbe también garantías entre 63,2 % y 87,5 %, que 3-SAT deja abiertas. **Pero** necesita muchas opciones por ranura (k_p = r). 3-SAT lo logra con solo 2 opciones por ranura. No se contradicen: son familias distintas.

## Preguntas de práctica

1. *¿Por qué no usaste Cobertura Máxima si el enunciado la pide?* La guía de la primera entrega fija 3-SAT para ADAG1 (página 1, sección 4). Además, la del enunciado tenía errores; la reparé aquí y también funciona.
2. *¿Qué papel cumple q?* Es el número de ranuras m. No es el presupuesto B.
3. *¿Qué pasa con un elemento que no está en ningún conjunto?* Su instancia tiene L = ∅ y nunca pasa, igual que en Cobertura Máxima nunca se cubre.
4. *¿Esto dice que el caso del curso (m = 5, k = 8) es difícil?* No. Con tamaño fijo, la fuerza bruta es O(n). La dificultad es de la familia general, cuando m crece.
5. *¿El voraz da 1 − 1/e en tu problema?* No lo afirmo. El voraz de Feige elige conjuntos libremente; aquí cada ranura elige uno, y esa garantía no se traslada sin otra demostración.
