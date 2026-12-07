# Simulador de cargas eléctricas, fuerzas y campo eléctrico

**Proyecto final – Tercer parcial · Mecánica y Electromagnetismo**
**Integrantes:** Alvarado Centeno Axel, Solis Lopez Gilberto · **Grupo:** 2CV2 · **Profesor:** Correa Coyac David

## Descripción
Programa en Python que representa cargas eléctricas puntuales en **1D o 2D** y calcula:

- distancias y **fuerzas individuales** (ley de Coulomb) sobre una carga elegida;
- la **fuerza neta** por superposición vectorial (componentes, magnitud y dirección/sentido);
- el **campo eléctrico total** en puntos definidos por el usuario;
- visualizaciones: cargas (rojo = positiva, azul = negativa), flechas de fuerza, líneas de campo,
  mapa de intensidad y vectores de campo.

Modelo: `F = k|q1 q2|/r²`, `E = k|q|/r²`, `k = 8.99×10⁹ N·m²/C²`, superposición vectorial y `F = qE`.

## Lenguaje y librerías
- Python 3.9 o superior
- `numpy` (cálculo vectorial) y `matplotlib` (gráficas)
- `reportlab` y `pillow` solo para regenerar el reporte PDF (opcional)

## Instalación
```bash
pip install -r requirements.txt
```

## Ejecución
```bash
python simulador_cargas.py               # modo interactivo (abre las gráficas)
python simulador_cargas.py --no-mostrar  # solo guarda las imágenes en la carpeta salida/
python simulador_cargas.py --demo        # ejecuta los 3 casos de prueba y guarda la evidencia
python generar_reporte.py                # regenera reporte_proyecto.pdf (tras --demo)
```

## Ejemplo de uso (Caso 2, 2D)
```
Dimensión del sistema (1 = 1D, 2 = 2D): 2
Unidad de carga [C, mC, uC, nC, pC] (Enter = uC): uC
Unidad de longitud [m, cm, mm] (Enter = m): m
Número de cargas: 3
Carga q1: 4      x1: 0     y1: 0
Carga q2: -3     x2: 0.4   y2: 0
Carga q3: 2      x3: 0     y3: 0.3
Carga sobre la que se calcula la fuerza (1-3): 2
Número de puntos para el campo (mínimo 3): 3
P1: (0.2, 0.2)   P2: (0.6, 0.1)   P3: (-0.2, -0.2)
```
Resultado esperado para la fuerza sobre q2: `F_neta = (-0.84686, +0.12946) N`, `|F| = 0.857 N`, ángulo `171.3°`.
Las imágenes se guardan en `salida/` (`sistema_fuerzas.png` y `sistema_campo.png`).

## Documentación del código
Cada función tiene un *docstring*. El reporte (sección 3) describe la estructura, el flujo, las funciones principales,
las decisiones de diseño y cómo extender el programa.

## Validaciones
Datos no numéricos, cargas en la misma posición, carga igual a cero, puntos de campo sobre una carga y opciones
fuera de rango son rechazados y se vuelven a pedir. Una carga no ejerce fuerza sobre sí misma.

## Archivos
| Archivo | Contenido |
|---|---|
| `simulador_cargas.py` | Programa principal (física, validaciones, gráficas, entrada interactiva) |
| `casos_prueba.py` | Ejecuta los 3 casos y una prueba de validaciones; guarda evidencia en `salida/` |
| `generar_reporte.py` | Genera `reporte_proyecto.pdf` con cálculo manual de verificación |
| `salida/` | Figuras (`.png`) y transcripciones de las sesiones (`.txt`) |
| `reporte_proyecto.pdf` | Reporte final |

## Herramientas de IA
Se utilizó Claude (Anthropic) como apoyo para el código, los casos de prueba y el borrador del reporte
(ver sección 8 del reporte).
