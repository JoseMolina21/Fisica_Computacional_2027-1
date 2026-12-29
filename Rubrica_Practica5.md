# Rúbrica — Práctica 5 (Ceros de polinomios en física)

- **Alumno:** José María Molina López
- **Repositorio:** Fisica_Computacional_2027-1
- **Fecha de revisión:** 28 de diciembre de 2026

Revisión de la Práctica 5

## Resultado de las pruebas automáticas

Corrí `pruebas_practica_05.py` con tu `polinomios_fisica.py` y tu `fiscomp`, acomodados en la estructura del repositorio del curso. La tabla resume cuántas pruebas pasaron en cada grupo; en "Detalle" anoto qué falló.

| Grupo de pruebas | Ejercicio | Pasaron | Detalle |
| --- | --- | --- | --- |
| `TestHermite` | 1 | 5/5 |  |
| `TestVanDerWaals` | 2 | 4/4 |  |
| `TestLagrange` | 3 | 2/2 |  |
| `TestCadena` | 4 | 4/4 |  |
| `TestScript` | Todos | 1/1 |  |

## Ejercicio 1 — Los nodos del oscilador armónico cuántico — 30 pts

| Criterio | Máx | Obt. |
| --- | ---: | ---: |
| 1a: `hermite(n, x)` con la recurrencia, regresando `H_n` y `H_n'` | 4 | 4 |
| 1b: `cotas_hermite(n)` con las cotas de la ec. 5.147 | 3 | 3 |
| 1d: `raices_hermite(n)` con `ridders`, en orden creciente, y el `ValueError` sin atrapar | 7 | 7 |
| 1e: `coeficientes_hermite(n)` | 3 | 3 |
| Bloque principal: el intento con Newton (1c), la tabla con la mayor raíz y `sqrt(2n + 1)` hasta encontrar dónde falla (1d) y la comparación con la matriz compañera (1e) | 6 | 6 |
| Respuestas a las tres preguntas | 7 | 7 |
| **Subtotal Ejercicio 1** | **30** | **30** |

**Observaciones**
- Tu Ejercicio 1 funciona completo y tus respuestas sobre el desplazamiento de la matriz compañera (por qué falla con n = 5 y n = 6) son correctas.

## Ejercicio 2 — Van der Waals: líquido y gas del metano — 25 pts

| Criterio | Máx | Obt. |
| --- | ---: | ---: |
| 2a: `coeficientes_van_der_waals(P, T)` | 3 | 3 |
| 2a: `volumenes_van_der_waals(P, T)` regresa solo las raíces reales, en orden | 7 | 7 |
| 2c: `punto_critico()` | 2 | 2 |
| Bloque principal: los dos casos con `raices_por_deflacion` y con la matriz compañera (2b), y la tabla cerca del punto crítico (2c) | 5 | 5 |
| Respuestas a las tres preguntas | 8 | 8 |
| **Subtotal Ejercicio 2** | **25** | **25** |

**Observaciones**
- Tu Ejercicio 2 funciona completo y tu explicación del error de orden `eps_m^(1/3)` en la raíz triple es correcta.

## Ejercicio 3 — El punto de Lagrange L1 — 15 pts

| Criterio | Máx | Obt. |
| --- | ---: | ---: |
| 3a: `coeficientes_l1(mu)` | 3 | 3 |
| 3a: `distancia_l1(mu)` | 4 | 4 |
| Bloque principal: las cinco raíces, la distancia en km y la comparación con la aproximación de Hill (3b) | 3 | 3 |
| Respuestas a las tres preguntas | 5 | 5 |
| **Subtotal Ejercicio 3** | **15** | **15** |

**Observaciones**
- Todo tu Ejercicio 3 está bien: tu código, tu tabla y tus respuestas.

## Ejercicio 4 — Modos normales de una cadena de masas y resortes — 25 pts

| Criterio | Máx | Obt. |
| --- | ---: | ---: |
| 4a: `polinomio_cadena(N, lam)` con la recurrencia | 3 | 3 |
| 4a: `matriz_cadena(N)` | 2 | 2 |
| 4b: `eigenvalores_cadena(N)` con malla y `ridders`, también con `N` impar | 5 | 5 |
| 4c: `coeficientes_cadena(N)` | 2 | 2 |
| Bloque principal: la comparación con la fórmula exacta y con `metodo_qr` (4b) y la tabla de coeficientes con `horner` (4c) | 5 | 5 |
| Respuestas a las tres preguntas | 8 | 8 |
| **Subtotal Ejercicio 4** | **25** | **25** |

**Observaciones**
- Todo tu Ejercicio 4 está bien: tu código, tus tablas y tus respuestas.

## Calidad — 5 pts

| Criterio | Máx | Obt. |
| --- | ---: | ---: |
| El script corre completo tal como está en tu repositorio | 2 | 2 |
| Código claro, con docstrings en las funciones | 2 | 2 |
| Reutilizas lo que ya está en `fiscomp` (sin NumPy ni `math`) | 1 | 0.5 |
| **Subtotal Calidad** | **5** | **4.5** |

**Observaciones**
- Usaste `math.cos` y `math.pi`, cuando el enunciado pedía usar `coseno` y `PI` de `fiscomp`.

## Opcional — crédito adicional (hasta 5 pts)

| Criterio | Máx | Obt. |
| --- | ---: | ---: |
| 3c: deducción de la quíntica de Euler | 5 | 0 |
| **Subtotal Opcional** | **5** | **0** |

**Observaciones**
- Esta parte era opcional y no la hiciste.

## Penalizaciones (criterios transversales)

| Concepto | Rango | Aplicado |
| --- | --- | ---: |
| Entrega difícil de seguir: varias versiones del archivo y no se distingue cuál es la final | −1 a −2 | 0 |

No descuento por los nombres de tus archivos o carpetas, mientras se entienda dónde está cada cosa y funcione.

**Observaciones**
- No te apliqué penalizaciones.

## Calificación final

| Concepto | Máx | Obtenido |
| --- | ---: | ---: |
| Ejercicio 1 — Oscilador armónico | 30 | 30 |
| Ejercicio 2 — Van der Waals | 25 | 25 |
| Ejercicio 3 — Punto L1 | 15 | 15 |
| Ejercicio 4 — Cadena de masas | 25 | 25 |
| Calidad | 5 | 4.5 |
| Penalizaciones | | 0 |
| Crédito adicional (opcional) | (+5) | 0 |
| **Total** | **100** | **99.5** |

## Comentarios generales y sugerencias

- Hiciste muy buen trabajo; todo tu código funciona.
- Lo único que te costó fue usar `math` en lugar de las funciones de `fiscomp`.

## Nota

La suma base es 100 pts; el opcional suma crédito adicional hasta 5 pts. Si algo de esta revisión no te queda claro, coméntamelo.
