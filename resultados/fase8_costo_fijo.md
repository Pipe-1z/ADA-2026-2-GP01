# Costo fijo por evaluación (generado por `scripts/fase8_costo_fijo.py`; no editar a mano)

Ajuste de `fase7_tiempo.json`: T(n) = a + b·n con a = 22,26 s y b = 1,328 s.

## A. Medido en la T4 (sin modelo)

| n | s por evaluación | s por consulta | frente a n = 100 |
|---|---|---|---|
| 10 | 37,6 | 3,76 | 2,38× |
| 25 | 57,9 | 2,32 | 1,47× |
| 50 | 81,4 | 1,63 | 1,03× |
| 100 | 157,9 | 1,58 | 1,00× |

## B. Modelo a/n₀ + b (* = extrapolación: n₀ menor que el menor n medido)

| n₀ | s por evaluación | s por consulta | frente a n = 100 |
|---|---|---|---|
| 1* | 23,6 | 23,59 | 15,2× |
| 2* | 24,9 | 12,46 | 8,0× |
| 4* | 27,6 | 6,89 | 4,4× |
| 5* | 28,9 | 5,78 | 3,7× |
| 10 | 35,5 | 3,55 | 2,3× |
| 25 | 55,5 | 2,22 | 1,4× |
| 50 | 88,7 | 1,77 | 1,1× |
| 100 | 155,1 | 1,55 | 1,0× |

## C. Successive Halving sobre 490 configuraciones, n = 100, con reutilización

Referencia: evaluar las 490 completas = 49.000 consultas y 21,1 h.

| n₀ | rondas | evaluaciones E | consultas Q | horas predichas | s por consulta | Q / completo | tiempo / completo | tiempo en costo fijo |
|---|---|---|---|---|---|---|---|---|
| 1* | 9 | 979 | 2.133 | 6,8 | 11,55 | 4,4 % | 32,4 % | 88 % |
| 2* (plan) | 9 | 975 | 3.754 | 7,4 | 7,11 | 7,7 % | 35,1 % | 81 % |
| 4* | 9 | 967 | 6.484 | 8,4 | 4,65 | 13,2 % | 39,7 % | 71 % |
| 8* | 9 | 951 | 10.948 | 9,9 | 3,26 | 22,3 % | 47,0 % | 59 % |
| 16 | 9 | 920 | 17.928 | 12,3 | 2,47 | 36,6 % | 58,3 % | 46 % |
| 32 | 9 | 858 | 27.948 | 15,6 | 2,01 | 57,0 % | 74,0 % | 34 % |

## D. Sesiones reales (bitácora; incluyen carga del modelo y del caché)

| sesión | paso | consultas nuevas | horas | s por consulta | predicho (solo subespacio) |
|---|---|---|---|---|---|
| 3 | estrategia | 744 | 1,88 | 9,12 | — |
| 4 | estrategia | 48 | 0,14 | 10,21 | — |
| 5 | estrategia | 890 | 1,56 | 6,31 | — |
| 6 | estrategia | 1.432 | 0,89 | 2,24 | — |
| 7 | subespacio | 3.200 | 1,77 | 1,99 | 1,38 h (observado/predicho 1,29) |

Sesión 6, medido por el código (`fase7_estrategia.json`): 3.213 s para 1.432 consultas nuevas.
