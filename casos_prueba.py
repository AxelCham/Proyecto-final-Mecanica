# -*- coding: utf-8 -*-
"""
Casos de prueba del proyecto (Caso 1: 1D, Caso 2: 2D, Caso 3: campo eléctrico)
y prueba de validaciones.

Ejecuta el programa REAL (simulador_cargas.py) con entradas redirigidas, guarda la
transcripción de la sesión en salida/transcripcion_*.txt y las imágenes en salida/.
Uso:  python casos_prueba.py      (o  python simulador_cargas.py --demo)
"""
import os
import subprocess
import sys

import simulador_cargas as sc

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "salida")

# ----------------------------------------------------------------------------
# Datos de cada caso (unidades: uC y m)
# ----------------------------------------------------------------------------
CASO1 = dict(modo=1, cargas=[("q1", 2, 0.0), ("q2", -3, 0.2), ("q3", 1, 0.5)], idx=1,
             puntos=[(-0.1, 0), (0.35, 0), (0.7, 0)])
CASO2 = dict(modo=2, cargas=[("q1", 4, 0.0, 0.0), ("q2", -3, 0.4, 0.0), ("q3", 2, 0.0, 0.3)], idx=1,
             puntos=[(0.2, 0.2), (0.6, 0.1), (-0.2, -0.2)])
CASO3 = dict(modo=2, cargas=[("q1", 4, 0.0, 0.0), ("q2", -3, 0.4, 0.0), ("q3", 2, 0.0, 0.3)], idx=0,
             puntos=[(0.2, 0.2), (0.6, 0.1), (-0.2, -0.2), (0.2, -0.2)])
CASOS = {"caso1": CASO1, "caso2": CASO2, "caso3": CASO3}


def a_sistema(caso):
    """Convierte los datos del caso (uC, m) a objetos SI."""
    cargas = []
    for c in caso["cargas"]:
        y = c[3] if caso["modo"] == 2 else 0.0
        cargas.append(sc.Carga(c[0], c[1] * 1e-6, c[2], y))
    puntos = [(p[0], p[1] if caso["modo"] == 2 else 0.0) for p in caso["puntos"]]
    return caso["modo"], cargas, caso["idx"], puntos


def guion(caso):
    """Lista de respuestas que se teclearían en el programa interactivo."""
    r = [str(caso["modo"]), "uC", "m", str(len(caso["cargas"]))]
    for c in caso["cargas"]:
        r += [str(c[1])] + [str(v) for v in c[2:]]
    r += [str(caso["idx"] + 1), str(len(caso["puntos"]))]
    for p in caso["puntos"]:
        r += [str(p[0])] if caso["modo"] == 1 else [str(p[0]), str(p[1])]
    r.append("n")
    return r


# Sesión con errores a propósito para evidenciar las validaciones
VALIDACIONES = ["x", "2", "", "", "3",
                "abc", "4", "0", "0",              # q1 no numérica; q1 = +4 uC en (0, 0)
                "-3", "0", "0", "0.4", "0",        # q2 en la misma posición que q1 -> error; luego (0.4, 0)
                "0", "2", "0", "0.3",              # q3 = 0 -> error; luego +2 uC en (0, 0.3)
                "5", "1",                          # carga elegida 5 (fuera de rango) y luego 1
                "3",
                "0", "0", "0.2", "0.2",            # P1 sobre q1 -> error; luego (0.2, 0.2)
                "0.6", "0.1", "-0.2", "-0.2", "n"]


def ejecutar(nombre, respuestas):
    os.makedirs(SALIDA, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")
    p = subprocess.run([sys.executable, os.path.join(AQUI, "simulador_cargas.py"), "--no-mostrar",
                        "--prefijo", nombre, "--carpeta", "salida"],
                       input="\n".join(respuestas) + "\n", capture_output=True, text=True,
                       encoding="utf-8", env=env, cwd=AQUI)
    texto = p.stdout + (("\n[stderr]\n" + p.stderr) if p.stderr.strip() else "")
    with open(os.path.join(SALIDA, f"transcripcion_{nombre}.txt"), "w", encoding="utf-8") as f:
        f.write(texto)
    return texto


def main():
    for nombre, caso in CASOS.items():
        print(f"--- Ejecutando {nombre} ---")
        ejecutar(nombre, guion(caso))
    print("--- Ejecutando prueba de validaciones ---")
    ejecutar("validaciones", VALIDACIONES)
    print(f"Listo. Resultados en: {SALIDA}")


if __name__ == "__main__":
    main()
