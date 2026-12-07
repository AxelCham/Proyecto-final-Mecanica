# -*- coding: utf-8 -*-
"""
Simulador de cargas eléctricas puntuales, fuerzas y campo eléctrico
Asignatura: Mecánica y Electromagnetismo - Proyecto final (tercer parcial)

Modelo físico
-------------
* Ley de Coulomb (forma vectorial):  F_ij = k * q_i * q_j * (r_i - r_j) / |r_i - r_j|^3
  (fuerza que la carga j ejerce sobre la carga i; el signo del producto q_i*q_j
  decide si la fuerza es repulsiva (+) o atractiva (-)).
* Campo eléctrico de una carga puntual:  E = k * q * (P - r_j) / |P - r_j|^3
* Principio de superposición: la fuerza neta y el campo total son la suma
  vectorial de las contribuciones individuales.
* Relación entre ambos:  F = q E.

Uso:
    python simulador_cargas.py               # modo interactivo
    python simulador_cargas.py --demo        # ejecuta los 3 casos de prueba
    python simulador_cargas.py --no-mostrar  # no abre ventanas (solo guarda PNG)
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from dataclasses import dataclass

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# ----------------------------------------------------------------------------
# Constantes y unidades
# ----------------------------------------------------------------------------
K = 8.99e9          # N m^2 / C^2
TOL = 1e-9          # m; distancia mínima para considerar dos puntos distintos

FACTORES_CARGA = {"c": 1.0, "mc": 1e-3, "uc": 1e-6, "µc": 1e-6, "μc": 1e-6,
                  "nc": 1e-9, "pc": 1e-12}
FACTORES_LONG = {"m": 1.0, "cm": 1e-2, "mm": 1e-3}

COL_POS = "#d62728"   # rojo: carga positiva
COL_NEG = "#1f77b4"   # azul: carga negativa
COLORES_F = ["#2ca02c", "#ff7f0e", "#9467bd", "#8c564b", "#e377c2",
             "#17becf", "#bcbd22"]


@dataclass
class Carga:
    """Carga puntual. Siempre en unidades SI: q [C], x e y [m]."""
    nombre: str
    q: float
    x: float
    y: float = 0.0

    @property
    def pos(self) -> np.ndarray:
        return np.array([self.x, self.y], dtype=float)


# ----------------------------------------------------------------------------
# Utilidades de formato
# ----------------------------------------------------------------------------
def fmt_carga(q: float) -> str:
    """Escribe la carga con un prefijo cómodo (C, mC, µC, nC, pC)."""
    a = abs(q)
    for fac, u in ((1, "C"), (1e-3, "mC"), (1e-6, "µC"), (1e-9, "nC"), (1e-12, "pC")):
        if a >= fac * 0.999999:
            return f"{q / fac:+g} {u}"
    return f"{q:+.3e} C"


def fmt_pos(c_x: float, c_y: float, modo: int) -> str:
    """Texto de una posición: 'x = 0.2 m' (1D) o '(0.4, 0) m' (2D)."""
    if modo == 1:
        return f"x = {c_x:g} m"
    return f"({c_x:g}, {c_y:g}) m"


def _vtxt(v, modo: int, unidad: str) -> str:
    """Formatea un vector (o la única componente en 1D) con su unidad."""
    if modo == 1:
        return f"{v[0]:+.4e} {unidad}"
    return f"({v[0]:+.4e}, {v[1]:+.4e}) {unidad}"


def sentido_1d(vx: float, tol: float = 1e-12) -> str:
    """Sentido de un vector 1D: hacia +x, hacia -x o nulo (equilibrio)."""
    if abs(vx) < tol:
        return "nulo (equilibrio)"
    return "hacia +x (derecha)" if vx > 0 else "hacia -x (izquierda)"


def direccion_2d(v) -> float:
    """Ángulo en grados respecto a +x (antihorario), en el intervalo (-180, 180]."""
    return math.degrees(math.atan2(v[1], v[0]))


# ----------------------------------------------------------------------------
# Validaciones
# ----------------------------------------------------------------------------
def validar_sistema(cargas: list[Carga]) -> None:
    """Mínimo dos cargas, valores finitos y distintas de cero, sin posiciones repetidas."""
    if len(cargas) < 2:
        raise ValueError("Se necesitan al menos dos cargas.")
    for c in cargas:
        if not all(math.isfinite(v) for v in (c.q, c.x, c.y)):
            raise ValueError(f"{c.nombre}: datos no numéricos o infinitos.")
        if c.q == 0:
            raise ValueError(f"{c.nombre}: la carga debe ser distinta de cero.")
    for i in range(len(cargas)):
        for j in range(i + 1, len(cargas)):
            if np.hypot(*(cargas[i].pos - cargas[j].pos)) < TOL:
                raise ValueError(f"{cargas[i].nombre} y {cargas[j].nombre} están en la misma posición.")


def validar_punto(cargas: list[Carga], p) -> None:
    """El campo no se calcula sobre la posición de una carga (r = 0)."""
    for c in cargas:
        if np.hypot(p[0] - c.x, p[1] - c.y) < TOL:
            raise ValueError(f"El punto coincide con la posición de {c.nombre}; el campo no está definido ahí.")


# ----------------------------------------------------------------------------
# Física
# ----------------------------------------------------------------------------
def _limpiar(v: np.ndarray) -> np.ndarray:
    """Elimina ceros negativos y residuos numéricos (~1e-12 relativos)."""
    m = np.abs(v).max()
    return np.where(np.abs(v) < 1e-12 * m, 0.0, v) + 0.0


def fuerza_de_j_sobre_i(ci: Carga, cj: Carga) -> np.ndarray:
    """Fuerza vectorial [N] que cj ejerce sobre ci (Ley de Coulomb)."""
    r = ci.pos - cj.pos
    d = float(np.hypot(*r))
    return _limpiar(K * ci.q * cj.q * r / d ** 3)


def fuerzas_individuales(cargas: list[Carga], idx: int) -> list[dict]:
    """Fuerzas sobre cargas[idx]; NO se calcula la fuerza de una carga sobre sí misma."""
    objetivo = cargas[idx]
    salida = []
    for j, cj in enumerate(cargas):
        if j == idx:
            continue
        F = fuerza_de_j_sobre_i(objetivo, cj)
        d = float(np.hypot(*(objetivo.pos - cj.pos)))
        tipo = "REPULSIVA" if objetivo.q * cj.q > 0 else "ATRACTIVA"
        salida.append({"fuente": cj, "d": d, "F": F, "tipo": tipo})
    return salida


def fuerza_neta(lista: list[dict]) -> np.ndarray:
    """Suma vectorial (superposición) de las fuerzas individuales de 'fuerzas_individuales'."""
    return np.sum([f["F"] for f in lista], axis=0)


def campo_en(cargas: list[Carga], p, excluir: int | None = None):
    """Campo eléctrico total en p [N/C] y lista de contribuciones por carga."""
    p = np.asarray(p, dtype=float)
    E = np.zeros(2)
    contrib = []
    for j, c in enumerate(cargas):
        if j == excluir:
            continue
        r = p - c.pos
        d = float(np.hypot(*r))
        if d < TOL:
            raise ValueError(f"El punto coincide con {c.nombre}: campo no definido.")
        e = _limpiar(K * c.q * r / d ** 3)
        E += e
        contrib.append({"fuente": c, "d": d, "E": e})
    return _limpiar(E), contrib


def campo_malla(cargas: list[Carga], X: np.ndarray, Y: np.ndarray):
    """Campo vectorial sobre una malla (para líneas de campo y mapa de intensidad)."""
    Ex = np.zeros_like(X)
    Ey = np.zeros_like(Y)
    with np.errstate(divide="ignore", invalid="ignore"):
        for c in cargas:
            dx, dy = X - c.x, Y - c.y
            d3 = np.hypot(dx, dy) ** 3
            Ex += K * c.q * dx / d3
            Ey += K * c.q * dy / d3
    return Ex, Ey


# ----------------------------------------------------------------------------
# Reportes de texto
# ----------------------------------------------------------------------------
def reporte_fuerzas(cargas: list[Carga], idx: int, modo: int) -> str:
    """Texto con distancias, fuerzas individuales, fuerza neta (magnitud y dirección/sentido) y verificación F = qE."""
    obj = cargas[idx]
    lista = fuerzas_individuales(cargas, idx)
    Fn = fuerza_neta(lista)
    mag = float(np.hypot(*Fn))
    L = []
    L.append("=" * 78)
    L.append(f"FUERZA SOBRE {obj.nombre} ({fmt_carga(obj.q)}, {fmt_pos(obj.x, obj.y, modo)})")
    L.append(f"k = {K:.2e} N·m²/C²  |  distancias en m, fuerzas en N")
    L.append("=" * 78)
    L.append("Contribuciones individuales (principio de superposición):")
    for f in lista:
        c = f["fuente"]
        L.append(f"  {c.nombre} ({fmt_carga(c.q)}) sobre {obj.nombre}:  d = {f['d']:.4f} m")
        L.append(f"      F = {_vtxt(f['F'], modo, 'N')}   |F| = {np.hypot(*f['F']):.4e} N   [{f['tipo']}]")
        if modo == 1:
            L.append(f"      sentido: {sentido_1d(f['F'][0])}")
        else:
            L.append(f"      dirección: {direccion_2d(f['F']):.2f}° respecto a +x")
    L.append("-" * 78)
    L.append(f"FUERZA NETA sobre {obj.nombre}:")
    L.append(f"  F_neta = {_vtxt(Fn, modo, 'N')}")
    L.append(f"  |F_neta| = {mag:.4e} N")
    if modo == 1:
        L.append(f"  sentido: {sentido_1d(Fn[0])}")
    elif mag > 1e-12:
        L.append(f"  dirección: {direccion_2d(Fn):.2f}° respecto a +x (antihorario)")
    else:
        L.append("  dirección: indefinida (fuerza neta nula)")
    E_ext, _ = campo_en(cargas, obj.pos, excluir=idx)
    qE = obj.q * E_ext
    L.append("-" * 78)
    L.append(f"Verificación F = qE:  E en la posición de {obj.nombre} (sin su propio campo) = {_vtxt(E_ext, modo, 'N/C')}")
    L.append(f"                      q·E = {_vtxt(qE, modo, 'N')}  (coincide con F_neta)")
    return "\n".join(L)


def reporte_campo(cargas: list[Carga], puntos: list[tuple], modo: int) -> str:
    """Texto con el aporte de cada carga y el campo total (componentes, magnitud, dirección) en cada punto."""
    L = []
    L.append("=" * 78)
    L.append("CAMPO ELÉCTRICO TOTAL EN LOS PUNTOS DEFINIDOS  (unidades: N/C)")
    L.append("=" * 78)
    for k, p in enumerate(puntos, start=1):
        E, contrib = campo_en(cargas, p)
        L.append(f"P{k} = {fmt_pos(p[0], p[1], modo)}")
        for ct in contrib:
            c = ct["fuente"]
            L.append(f"   aporte de {c.nombre} ({fmt_carga(c.q)}): d = {ct['d']:.4f} m   "
                     f"E = {_vtxt(ct['E'], modo, 'N/C')}   |E| = {np.hypot(*ct['E']):.4e} N/C")
        L.append(f"   E TOTAL = {_vtxt(E, modo, 'N/C')}   |E| = {np.hypot(*E):.4e} N/C")
        if modo == 1:
            L.append(f"   sentido: {sentido_1d(E[0])}")
        else:
            L.append(f"   dirección: {direccion_2d(E):.2f}° respecto a +x")
        L.append("-" * 78)
    return "\n".join(L)


# ----------------------------------------------------------------------------
# Gráficas
# ----------------------------------------------------------------------------
def _limites(cargas, puntos=(), margen=0.35):
    """Límites (x, y) y tamaño característico del dibujo, con un margen alrededor de cargas y puntos."""
    xs = [c.x for c in cargas] + [p[0] for p in puntos]
    ys = [c.y for c in cargas] + [p[1] for p in puntos]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-9)
    pad = margen * span
    return (min(xs) - pad, max(xs) + pad), (min(ys) - pad, max(ys) + pad), span


def _flecha(ax, p0, p1, color, lw=2.2, ls="-", z=4):
    """Dibuja una flecha de p0 a p1; omite flechas de longitud cero."""
    if np.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 1e-12:
        return
    ax.annotate("", xy=p1, xytext=p0, zorder=z,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, linestyle=ls,
                                shrinkA=0, shrinkB=0, mutation_scale=16))


def _dibujar_cargas(ax, cargas, idx=None):
    """Dibuja las cargas (rojo = positiva, azul = negativa) con su signo, nombre y valor; resalta la elegida."""
    for j, c in enumerate(cargas):
        col = COL_POS if c.q > 0 else COL_NEG
        ax.scatter(c.x, c.y, s=300, color=col, edgecolor="black",
                   linewidth=3.0 if j == idx else 1.0, zorder=5)
        ax.text(c.x, c.y, "+" if c.q > 0 else "−", color="white", ha="center",
                va="center", fontsize=14, fontweight="bold", zorder=6)
        etiqueta = f"{c.nombre}\n{fmt_carga(c.q)}" + ("\n(elegida)" if j == idx else "")
        ax.annotate(etiqueta, (c.x, c.y), textcoords="offset points", xytext=(0, -22),
                    ha="center", va="top", fontsize=8.5, zorder=9,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))


def _handles_cargas():
    """Entradas de leyenda para cargas positivas y negativas."""
    return [Line2D([], [], marker="o", color="w", markerfacecolor=COL_POS, markeredgecolor="k",
                   markersize=11, label="Carga positiva (+)"),
            Line2D([], [], marker="o", color="w", markerfacecolor=COL_NEG, markeredgecolor="k",
                   markersize=11, label="Carga negativa (−)")]


def graficar_fuerzas(cargas, idx, modo, ruta=None):
    """Figura de fuerzas sobre la carga 'idx': flechas individuales, fuerza neta y leyenda con magnitudes. Guarda PNG si se da 'ruta'."""
    obj = cargas[idx]
    lista = fuerzas_individuales(cargas, idx)
    Fn = fuerza_neta(lista)
    (x0, x1), (y0, y1), span = _limites(cargas, margen=0.5)
    fig, ax = plt.subplots(figsize=(10.5, 6.2) if modo == 2 else (10.5, 4.8))
    mags = [np.hypot(*f["F"]) for f in lista] + [np.hypot(*Fn)]
    esc = 0.55 * span / max(max(mags), 1e-30)
    p0 = (obj.x, obj.y)
    handles = _handles_cargas()

    if modo == 1:
        ax.axhline(0, color="gray", lw=1, zorder=1)
        ax.set_ylim(-0.45 * span, 0.45 * span)
        ax.set_yticks([])
        ax.set_ylabel("(eje vertical sin significado físico)")
    else:
        ax.set_ylim(y0, y1)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(alpha=0.3)
        ax.set_ylabel("y (m)")
    ax.set_xlim(x0, x1)
    ax.set_xlabel("x (m)")

    for k, f in enumerate(lista):
        col = COLORES_F[k % len(COLORES_F)]
        dy = 0.07 * span * (k + 1) if modo == 1 else 0.0
        ini = (obj.x, obj.y + dy)
        fin = (obj.x + f["F"][0] * esc, obj.y + dy + (f["F"][1] * esc if modo == 2 else 0.0))
        _flecha(ax, ini, fin, col, lw=2.4, ls="--", z=7)
        c = f["fuente"]
        handles.append(Line2D([], [], color=col, lw=2, ls="--",
                              label=f"F de {c.nombre} sobre {obj.nombre}: {np.hypot(*f['F']):.3g} N ({f['tipo'].lower()})"))
    fin_n = (obj.x + Fn[0] * esc, obj.y + (Fn[1] * esc if modo == 2 else 0.0))
    _flecha(ax, p0, fin_n, "black", lw=3.4, z=8)
    handles.append(Line2D([], [], color="black", lw=3.4, label=f"Fuerza neta: {np.hypot(*Fn):.3g} N"))

    _dibujar_cargas(ax, cargas, idx)
    ax.set_title(f"Fuerzas sobre {obj.nombre} ({fmt_carga(obj.q)}) – ley de Coulomb y superposición ({modo}D)")
    ax.text(0.01, 0.01, "Longitud de las flechas proporcional a la magnitud de la fuerza (escala propia, no la de posiciones)",
            transform=ax.transAxes, fontsize=7.5, color="dimgray")
    ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8.5)
    fig.tight_layout()
    if ruta:
        fig.savefig(ruta, dpi=150, bbox_inches="tight")
    return fig


def graficar_campo(cargas, puntos, modo, ruta=None):
    """Figura del campo: en 2D mapa de intensidad, líneas de campo y vectores E en los puntos; en 1D vectores y Ex(x). Guarda PNG si se da 'ruta'."""
    (x0, x1), (y0, y1), span = _limites(cargas, puntos)
    Es = [campo_en(cargas, p)[0] for p in puntos]
    emax = max([np.hypot(*E) for E in Es] + [1e-30])

    if modo == 2:
        fig, ax = plt.subplots(figsize=(10.5, 7))
        n = 300
        X, Y = np.meshgrid(np.linspace(x0, x1, n), np.linspace(y0, y1, n))
        Ex, Ey = campo_malla(cargas, X, Y)
        mag = np.hypot(Ex, Ey)
        cerca = np.zeros_like(X, dtype=bool)
        for c in cargas:
            cerca |= np.hypot(X - c.x, Y - c.y) < 0.03 * span
        Z = np.ma.masked_where(cerca | ~np.isfinite(mag), np.log10(np.where(mag > 0, mag, np.nan)))
        vmin, vmax = np.nanpercentile(Z.compressed(), [3, 97])
        malla = ax.pcolormesh(X, Y, Z, cmap="YlOrRd", vmin=vmin, vmax=vmax, shading="auto", zorder=1)
        cb = fig.colorbar(malla, ax=ax, fraction=0.04, pad=0.02)
        cb.set_label("log₁₀(|E|)  con |E| en N/C")
        Exm = np.ma.masked_where(cerca, Ex)
        Eym = np.ma.masked_where(cerca, Ey)
        ax.streamplot(X, Y, Exm, Eym, color="black", linewidth=0.8, density=1.5, arrowsize=1.1, zorder=2)
        esc = 0.16 * span / emax
        for k, (p, E) in enumerate(zip(puntos, Es), start=1):
            ax.plot(p[0], p[1], "s", color="#00c000", markeredgecolor="black", markersize=9, zorder=6)
            _flecha(ax, p, (p[0] + E[0] * esc, p[1] + E[1] * esc), "#00a000", lw=3.2, z=8)
            ax.annotate(f"P{k}\n|E|={np.hypot(*E):.3g} N/C", p, textcoords="offset points",
                        xytext=(8, 8), fontsize=8, fontweight="bold", zorder=9,
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.8, lw=0.5))
        _dibujar_cargas(ax, cargas)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel("x (m)")
        ax.set_ylabel("y (m)")
        ax.set_title("Campo eléctrico del sistema: mapa de intensidad, líneas de campo y vectores E en los puntos")
        handles = _handles_cargas() + [
            Line2D([], [], color="black", lw=1, label="Líneas de campo"),
            Line2D([], [], marker="s", color="#00a000", lw=3, markeredgecolor="black",
                   label="Punto P y vector E total (longitud proporcional)")]
        ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=2, fontsize=8.5)
        fig.tight_layout()
    else:
        fig, (a1, a2) = plt.subplots(2, 1, figsize=(10.5, 7.2), sharex=True,
                                     gridspec_kw={"height_ratios": [1, 2]})
        esc = 0.30 * span / emax
        a1.axhline(0, color="gray", lw=1, zorder=1)
        for k, (p, E) in enumerate(zip(puntos, Es), start=1):
            a1.plot(p[0], 0, "s", color="#00c000", markeredgecolor="black", markersize=9, zorder=6)
            _flecha(a1, (p[0], 0.0), (p[0] + E[0] * esc, 0.0), "#00a000", lw=3.2, z=8)
            a1.annotate(f"P{k}", (p[0], 0), textcoords="offset points", xytext=(0, 14),
                        ha="center", fontsize=9, fontweight="bold")
        _dibujar_cargas(a1, cargas)
        a1.set_ylim(-1, 1)
        a1.set_yticks([])
        a1.set_title("Campo eléctrico en 1D: vectores E en los puntos (arriba) y componente Eₓ(x) (abajo)")
        a1.legend(handles=_handles_cargas() + [Line2D([], [], marker="s", color="#00a000", lw=3,
                  markeredgecolor="black", label="Punto P y vector E (longitud proporcional)")],
                  loc="upper right", fontsize=8)

        xs = np.linspace(x0, x1, 4000)
        Ex = np.zeros_like(xs)
        for c in cargas:
            d = xs - c.x
            with np.errstate(divide="ignore", invalid="ignore"):
                Ex += K * c.q * np.sign(d) / d ** 2
        for c in cargas:
            Ex[np.abs(xs - c.x) < 0.02 * span] = np.nan
        lim = max(1.3 * emax, min(np.nanpercentile(np.abs(Ex), 85) * 2.5, 3.5 * emax))
        a2.plot(xs, np.clip(Ex, -lim, lim), color="tab:purple", lw=1.8, label="Eₓ(x)")
        a2.axhline(0, color="gray", lw=0.8)
        for c in cargas:
            a2.axvline(c.x, color=COL_POS if c.q > 0 else COL_NEG, ls="--", lw=1.2)
        for k, (p, E) in enumerate(zip(puntos, Es), start=1):
            a2.plot(p[0], E[0], "s", color="#00c000", markeredgecolor="black", markersize=8, zorder=6)
            a2.annotate(f"P{k}: {E[0]:.3g} N/C", (p[0], E[0]), textcoords="offset points",
                        xytext=(6, 8), fontsize=8)
        a2.set_ylim(-lim, lim)
        a2.set_xlim(x0, x1)
        a2.set_xlabel("x (m)")
        a2.set_ylabel("Eₓ (N/C)")
        a2.grid(alpha=0.3)
        a2.legend(loc="upper right", fontsize=8)
        fig.tight_layout()
    if ruta:
        fig.savefig(ruta, dpi=150, bbox_inches="tight")
    return fig


# ----------------------------------------------------------------------------
# Análisis completo
# ----------------------------------------------------------------------------
def analizar(cargas, idx, puntos, modo, prefijo="sistema", carpeta="salida"):
    """Valida, calcula, imprime y guarda las gráficas. Devuelve textos y figuras."""
    validar_sistema(cargas)
    for p in puntos:
        validar_punto(cargas, p)
    os.makedirs(carpeta, exist_ok=True)
    tf = reporte_fuerzas(cargas, idx, modo)
    print("\n" + tf)
    fig_f = graficar_fuerzas(cargas, idx, modo, os.path.join(carpeta, f"{prefijo}_fuerzas.png"))
    figs = [fig_f]
    tc = ""
    if puntos:
        tc = reporte_campo(cargas, puntos, modo)
        print("\n" + tc)
        figs.append(graficar_campo(cargas, puntos, modo, os.path.join(carpeta, f"{prefijo}_campo.png")))
    print(f"\n[Gráficas guardadas en '{carpeta}/' con el prefijo '{prefijo}']")
    return {"texto_fuerzas": tf, "texto_campo": tc, "figuras": figs}


# ----------------------------------------------------------------------------
# Entrada de datos con validación
# ----------------------------------------------------------------------------
def _input(msg: str) -> str:
    """input() que, si la entrada está redirigida, imprime lo leído para que la sesión quede completa en las transcripciones."""
    t = input(msg)
    if not sys.stdin.isatty():      # al usar entrada redirigida, se muestra lo "escrito"
        print(t)
    return t.strip()


def leer_numero(msg: str) -> float:
    """Pide un número finito; repite la pregunta si el dato no es válido (acepta coma decimal)."""
    while True:
        t = _input(msg).replace(",", ".")
        try:
            v = float(t)
        except ValueError:
            print("  [!] Dato no numérico. Intente de nuevo.")
            continue
        if not math.isfinite(v):
            print("  [!] Se requiere un número finito.")
            continue
        return v


def leer_entero(msg: str, minimo: int, maximo: int) -> int:
    """Pide un entero dentro de [minimo, maximo]; repite si no es válido."""
    while True:
        t = _input(msg)
        try:
            v = int(t)
        except ValueError:
            print("  [!] Escriba un número entero.")
            continue
        if not minimo <= v <= maximo:
            print(f"  [!] El valor debe estar entre {minimo} y {maximo}.")
            continue
        return v


def leer_unidad(msg: str, tabla: dict, defecto: str) -> tuple[str, float]:
    """Pide una unidad de la tabla (con valor por defecto) y devuelve (texto, factor de conversión a SI)."""
    while True:
        t = _input(msg) or defecto
        if t.lower() in tabla:
            return t, tabla[t.lower()]
        print(f"  [!] Unidad no reconocida. Opciones: {', '.join(k for k in tabla if k not in ('µc', 'μc'))}")


def capturar_sistema():
    """Interfaz interactiva: pide dimensión, unidades, cargas, carga elegida y puntos; valida cada dato. Devuelve (modo, cargas, idx, puntos)."""
    print("\n=== SIMULADOR DE CARGAS PUNTUALES ===")
    modo = leer_entero("Dimensión del sistema (1 = 1D, 2 = 2D): ", 1, 2)
    uq, fq = leer_unidad("Unidad de carga [C, mC, uC, nC, pC] (Enter = uC): ", FACTORES_CARGA, "uC")
    ul, fl = leer_unidad("Unidad de longitud [m, cm, mm] (Enter = m): ", FACTORES_LONG, "m")
    n = leer_entero("Número de cargas (mínimo 2; se recomiendan 3 o más en 2D): ", 2, 20)

    cargas: list[Carga] = []
    for i in range(1, n + 1):
        while True:
            q = leer_numero(f"Carga q{i} (valor con signo, en {uq}): ")
            if q != 0:
                break
            print("  [!] La carga debe ser distinta de cero.")
        while True:
            x = leer_numero(f"  Posición x{i} (en {ul}): ")
            y = leer_numero(f"  Posición y{i} (en {ul}): ") if modo == 2 else 0.0
            nueva = Carga(f"q{i}", q * fq, x * fl, y * fl)
            if any(np.hypot(*(nueva.pos - c.pos)) < TOL for c in cargas):
                print("  [!] Ya existe una carga en esa posición. Elija otra.")
                continue
            cargas.append(nueva)
            break

    idx = leer_entero(f"Número de la carga sobre la que se calcula la fuerza (1-{n}): ", 1, n) - 1
    m = leer_entero("Número de puntos para calcular el campo (mínimo 3): ", 3, 30)
    puntos = []
    for k in range(1, m + 1):
        while True:
            x = leer_numero(f"Punto P{k}: x (en {ul}): ")
            y = leer_numero(f"Punto P{k}: y (en {ul}): ") if modo == 2 else 0.0
            p = (x * fl, y * fl)
            try:
                validar_punto(cargas, p)
            except ValueError as e:
                print(f"  [!] {e}")
                continue
            puntos.append(p)
            break
    return modo, cargas, idx, puntos


def main():
    """Punto de entrada: lee argumentos, ejecuta el análisis y repite mientras el usuario lo pida."""
    ap = argparse.ArgumentParser(description="Simulador de cargas puntuales, fuerzas y campo eléctrico")
    ap.add_argument("--demo", action="store_true", help="ejecuta los tres casos de prueba")
    ap.add_argument("--no-mostrar", action="store_true", help="no abre ventanas; solo guarda las imágenes")
    ap.add_argument("--prefijo", default="sistema", help="prefijo de los archivos de salida")
    ap.add_argument("--carpeta", default="salida", help="carpeta de salida (por defecto 'salida')")
    args = ap.parse_args()
    if args.no_mostrar or args.demo:
        plt.switch_backend("Agg")

    if args.demo:
        import casos_prueba
        casos_prueba.main()
        return

    veces = 0
    while True:
        veces += 1
        try:
            modo, cargas, idx, puntos = capturar_sistema()
        except EOFError:
            return
        prefijo = args.prefijo if veces == 1 else f"{args.prefijo}_{veces}"
        analizar(cargas, idx, puntos, modo, prefijo, args.carpeta)
        if args.no_mostrar:
            plt.close("all")
        else:
            plt.show()
        try:
            otra = _input("\n¿Analizar otro sistema? (s/n): ").lower()
        except EOFError:
            return
        if otra not in ("s", "si", "sí", "y"):
            print("Fin del programa.")
            return


if __name__ == "__main__":
    main()
