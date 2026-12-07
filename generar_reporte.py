# -*- coding: utf-8 -*-
"""
Genera el reporte PDF del proyecto (reporte_proyecto.pdf).

1) Ejecuta antes:  python casos_prueba.py   (crea imágenes y transcripciones en salida/)
2) Edita los datos de la portada (INTEGRANTES, GRUPO, ESCUELA) y ejecuta:
       python generar_reporte.py

El cálculo manual de cada caso se hace aquí con aritmética escalar simple (distancia, magnitud
k|q1 q2|/r², vector unitario y signo) SIN usar las funciones del simulador, y luego se compara
con el resultado del programa.
"""
import math
import os

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

import casos_prueba as cp
import simulador_cargas as sc

# ----------------------------------------------------------------------------
# DATOS DE PORTADA  (EDITAR)
# ----------------------------------------------------------------------------
ESCUELA = "Instituto Politécnico Nacional – ESCOM"
INTEGRANTES = ["Alvarado Centeno Axel", "Solis Lopez Gilberto"]
PROFESOR = "Correa Coyac David"
GRUPO = "2CV2"
FECHA = "Lunes 7 de diciembre de 2026"

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(AQUI, "salida")
K = sc.K

# ----------------------------------------------------------------------------
# Fuentes y estilos
# ----------------------------------------------------------------------------
fd = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
pdfmetrics.registerFont(TTFont("DV", os.path.join(fd, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DV-B", os.path.join(fd, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DV-I", os.path.join(fd, "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("DV-BI", os.path.join(fd, "DejaVuSans-BoldOblique.ttf")))
pdfmetrics.registerFont(TTFont("DVM", os.path.join(fd, "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

AZUL = colors.HexColor("#1f3b73")
S_BODY = ParagraphStyle("body", fontName="DV", fontSize=9.5, leading=14, alignment=TA_JUSTIFY, spaceAfter=6)
S_H1 = ParagraphStyle("h1", fontName="DV-B", fontSize=14, leading=18, textColor=AZUL, spaceBefore=10, spaceAfter=6)
S_H2 = ParagraphStyle("h2", fontName="DV-B", fontSize=11, leading=15, textColor=AZUL, spaceBefore=8, spaceAfter=4)
S_TIT = ParagraphStyle("tit", fontName="DV-B", fontSize=22, leading=28, alignment=TA_CENTER, textColor=AZUL, spaceAfter=10)
S_SUB = ParagraphStyle("sub", fontName="DV", fontSize=13, leading=18, alignment=TA_CENTER, spaceAfter=6)
S_CEN = ParagraphStyle("cen", parent=S_BODY, alignment=TA_CENTER)
S_CAP = ParagraphStyle("cap", fontName="DV-I", fontSize=8, leading=11, alignment=TA_CENTER, textColor=colors.HexColor("#444444"), spaceAfter=8)
S_MONO = ParagraphStyle("mono", fontName="DVM", fontSize=5.9, leading=7.1)
S_CELL = ParagraphStyle("cell", fontName="DV", fontSize=8, leading=10)
S_LINE = ParagraphStyle("line", parent=S_BODY, alignment=0, spaceAfter=2, leftIndent=10)


def P(t, st=S_BODY):
    return Paragraph(t, st)


def tabla(datos, anchos=None, cab=True):
    filas = [[Paragraph(str(c), S_CELL) for c in fila] for fila in datos]
    t = Table(filas, colWidths=anchos, repeatRows=1 if cab else 0)
    est = [("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if cab:
        est += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe7f5"))]
    t.setStyle(TableStyle(est))
    return t


def imagen(nombre, ancho=16.5 * cm, pie=""):
    ruta = os.path.join(SAL, nombre)
    from PIL import Image as PI
    w, h = PI.open(ruta).size
    elems = [Image(ruta, width=ancho, height=ancho * h / w)]
    if pie:
        elems.append(P(pie, S_CAP))
    return KeepTogether(elems)


def transcripcion(nombre):
    ruta = os.path.join(SAL, f"transcripcion_{nombre}.txt")
    with open(ruta, encoding="utf-8") as f:
        txt = f.read().strip("\n")
    return Preformatted(txt, S_MONO)


# ----------------------------------------------------------------------------
# Formato numérico
# ----------------------------------------------------------------------------
def sci(v, d=4):
    m, e = f"{v:.{d}e}".split("e")
    return f"{m}×10<super>{int(e)}</super>"


def g(v, d=5):
    return f"{v:.{d}g}"


def sgn(v):
    return "+" if v >= 0 else "−"


# ----------------------------------------------------------------------------
# Cálculo manual independiente
# ----------------------------------------------------------------------------
def manual_fuerza_1d(cargas, idx):
    """Devuelve (líneas de texto, Fneta [N])."""
    ci = cargas[idx]
    L, tot = [], 0.0
    for j, cj in enumerate(cargas):
        if j == idx:
            continue
        r = abs(ci.x - cj.x)
        F = K * abs(ci.q * cj.q) / r ** 2
        atractiva = ci.q * cj.q < 0
        # atractiva: hacia la otra carga; repulsiva: alejándose de ella
        hacia_j = 1 if cj.x > ci.x else -1
        signo = hacia_j if atractiva else -hacia_j
        tot += signo * F
        L.append(f"<b>{cj.nombre} sobre {ci.nombre}:</b> r = |{g(ci.x)} − {g(cj.x)}| = {g(r)} m; "
                 f"F = k|q<sub>{ci.nombre[1:]}</sub>q<sub>{cj.nombre[1:]}</sub>|/r<super>2</super> = "
                 f"(8.99×10<super>9</super>)({sci(abs(ci.q), 0)})({sci(abs(cj.q), 0)})/({g(r)})<super>2</super> = "
                 f"<b>{g(F)} N</b>. Cargas de signo {'opuesto → atracción' if atractiva else 'igual → repulsión'}; "
                 f"sentido {'+x' if signo > 0 else '−x'}, es decir F<sub>x</sub> = {sgn(signo)}{g(F)} N.")
    L.append(f"<b>Suma vectorial (1D):</b> F<sub>neta</sub> = {g(tot)} N → magnitud {g(abs(tot))} N, "
             f"sentido {'+x' if tot > 0 else '−x'}.")
    return L, tot


def manual_fuerza_2d(cargas, idx):
    ci = cargas[idx]
    L, sx, sy = [], 0.0, 0.0
    for j, cj in enumerate(cargas):
        if j == idx:
            continue
        dx, dy = cj.x - ci.x, cj.y - ci.y          # de ci hacia cj
        r = math.sqrt(dx ** 2 + dy ** 2)
        F = K * abs(ci.q * cj.q) / r ** 2
        ux, uy = dx / r, dy / r                      # vector unitario hacia cj
        atractiva = ci.q * cj.q < 0
        if not atractiva:
            ux, uy = -ux, -uy
        Fx, Fy = F * ux, F * uy
        sx += Fx
        sy += Fy
        L.append(f"<b>{cj.nombre} sobre {ci.nombre}:</b> Δx = {g(dx)} m, Δy = {g(dy)} m → r = √(({g(dx)})<super>2</super> + ({g(dy)})<super>2</super>) = {g(r)} m. "
                 f"F = (8.99×10<super>9</super>)({sci(abs(ci.q), 0)})({sci(abs(cj.q), 0)})/({g(r)})<super>2</super> = <b>{g(F)} N</b> "
                 f"({'atractiva: hacia' if atractiva else 'repulsiva: alejándose de'} {cj.nombre}). "
                 f"Vector unitario u = ({g(ux)}, {g(uy)}) → F<sub>x</sub> = {g(Fx)} N, F<sub>y</sub> = {g(Fy)} N.")
    mag = math.hypot(sx, sy)
    ang = math.degrees(math.atan2(sy, sx))
    L.append(f"<b>Suma vectorial:</b> F<sub>x</sub> = {g(sx)} N, F<sub>y</sub> = {g(sy)} N → "
             f"|F<sub>neta</sub>| = √(F<sub>x</sub><super>2</super> + F<sub>y</sub><super>2</super>) = {g(mag)} N; "
             f"ángulo = atan2(F<sub>y</sub>, F<sub>x</sub>) = {g(ang, 5)}° respecto a +x.")
    return L, (sx, sy)


def manual_campo_2d(cargas, p):
    L, sx, sy = [], 0.0, 0.0
    for c in cargas:
        dx, dy = p[0] - c.x, p[1] - c.y              # de la carga hacia P
        r = math.sqrt(dx ** 2 + dy ** 2)
        E = K * abs(c.q) / r ** 2
        ux, uy = dx / r, dy / r
        if c.q < 0:                                  # carga negativa: el campo apunta hacia ella
            ux, uy = -ux, -uy
        Ex, Ey = E * ux, E * uy
        sx += Ex
        sy += Ey
        L.append(f"<b>{c.nombre}</b> ({sc.fmt_carga(c.q)}): P − r<sub>{c.nombre[1:]}</sub> = ({g(dx)}, {g(dy)}) m, r = {g(r)} m; "
                 f"E = k|q|/r<super>2</super> = {sci(E)} N/C ({'sale de' if c.q > 0 else 'entra a'} la carga); "
                 f"E<sub>x</sub> = {sci(Ex)}, E<sub>y</sub> = {sci(Ey)} N/C.")
    mag = math.hypot(sx, sy)
    ang = math.degrees(math.atan2(sy, sx))
    L.append(f"<b>Superposición:</b> E<sub>x</sub> = {sci(sx)} N/C, E<sub>y</sub> = {sci(sy)} N/C → "
             f"|E| = {sci(mag)} N/C, ángulo = {g(ang, 5)}° respecto a +x.")
    return L, (sx, sy)


def cerca(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


# ----------------------------------------------------------------------------
# Construcción del documento
# ----------------------------------------------------------------------------
def tabla_cargas(cargas, modo):
    if modo == 1:
        datos = [["Carga", "Valor", "Posición x (m)"]]
        datos += [[c.nombre, sc.fmt_carga(c.q), g(c.x)] for c in cargas]
    else:
        datos = [["Carga", "Valor", "x (m)", "y (m)"]]
        datos += [[c.nombre, sc.fmt_carga(c.q), g(c.x), g(c.y)] for c in cargas]
    return tabla(datos)


def tabla_fuerzas(cargas, idx, modo):
    lista = sc.fuerzas_individuales(cargas, idx)
    Fn = sc.fuerza_neta(lista)
    if modo == 1:
        datos = [["Origen", "d (m)", "F<sub>x</sub> (N)", "|F| (N)", "Tipo / sentido"]]
        for f in lista:
            datos.append([f"{f['fuente'].nombre} sobre {cargas[idx].nombre}", g(f["d"]), g(f["F"][0]),
                          g(abs(f["F"][0])), f"{f['tipo'].lower()}, {sc.sentido_1d(f['F'][0])}"])
        datos.append(["<b>Fuerza neta</b>", "—", f"<b>{g(Fn[0])}</b>", f"<b>{g(abs(Fn[0]))}</b>", sc.sentido_1d(Fn[0])])
    else:
        datos = [["Origen", "d (m)", "F<sub>x</sub> (N)", "F<sub>y</sub> (N)", "|F| (N)", "Tipo"]]
        for f in lista:
            datos.append([f"{f['fuente'].nombre} sobre {cargas[idx].nombre}", g(f["d"]), g(f["F"][0]), g(f["F"][1]),
                          g(math.hypot(*f["F"])), f["tipo"].lower()])
        datos.append(["<b>Fuerza neta</b>", "—", f"<b>{g(Fn[0])}</b>", f"<b>{g(Fn[1])}</b>",
                      f"<b>{g(math.hypot(*Fn))}</b>", f"ángulo {g(sc.direccion_2d(Fn), 5)}°"])
    return tabla(datos), lista, Fn


def tabla_campo(cargas, puntos, modo):
    if modo == 1:
        datos = [["Punto", "x (m)", "E<sub>x</sub> (N/C)", "|E| (N/C)", "Sentido"]]
    else:
        datos = [["Punto", "(x, y) (m)", "E<sub>x</sub> (N/C)", "E<sub>y</sub> (N/C)", "|E| (N/C)", "Ángulo"]]
    res = []
    for k, p in enumerate(puntos, 1):
        E, _ = sc.campo_en(cargas, p)
        res.append(E)
        if modo == 1:
            datos.append([f"P{k}", g(p[0]), f"{E[0]:.4e}", f"{abs(E[0]):.4e}", sc.sentido_1d(E[0])])
        else:
            datos.append([f"P{k}", f"({g(p[0])}, {g(p[1])})", f"{E[0]:.4e}", f"{E[1]:.4e}",
                          f"{math.hypot(*E):.4e}", f"{sc.direccion_2d(E):.2f}°"])
    return tabla(datos), res



def dibujar_flujo():
    """Diagrama de flujo del programa -> salida/diagrama_flujo.png"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    pasos = [("1. Captura", "dimensión y unidades\ncargas (valor y posición)\ncarga elegida\npuntos de campo"),
             ("2. Validación", "números finitos\ncarga distinta de cero\nsin posiciones repetidas\npuntos fuera de cargas"),
             ("3. Cálculo", "Coulomb vectorial\nsuperposición\nfuerza neta\ncampo E total"),
             ("4. Reportes", "distancias y componentes\nmagnitud y dirección\nsentido en 1D\nverificación F = qE"),
             ("5. Gráficas", "fuerzas y fuerza neta\nlíneas de campo\nmapa de intensidad\nvectores E")]
    fig, ax = plt.subplots(figsize=(11.3, 2.6))
    ax.set_xlim(0, 11.3); ax.set_ylim(0, 2.6); ax.axis("off")
    w, h, gap = 1.9, 1.9, 0.38
    for i, (t, d) in enumerate(pasos):
        x = 0.1 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, 0.35), w, h, boxstyle="round,pad=0.03", fc="#dfe7f5", ec="#1f3b73", lw=1.5))
        ax.text(x + w / 2, 0.35 + h - 0.28, t, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1f3b73")
        ax.text(x + w / 2, 0.35 + h / 2 - 0.18, d, ha="center", va="center", fontsize=7, linespacing=1.5)
        if i < len(pasos) - 1:
            ax.annotate("", xy=(x + w + gap - 0.03, 1.3), xytext=(x + w + 0.03, 1.3),
                        arrowprops=dict(arrowstyle="-|>", color="#1f3b73", lw=1.8))
    fig.savefig(os.path.join(SAL, "diagrama_flujo.png"), dpi=170, bbox_inches="tight")
    plt.close(fig)


def construir():
    s = []
    c1m, c1, i1, p1 = cp.a_sistema(cp.CASO1)
    c2m, c2, i2, p2 = cp.a_sistema(cp.CASO2)
    c3m, c3, i3, p3 = cp.a_sistema(cp.CASO3)

    # ---------------- Portada ----------------
    s += [Spacer(1, 2.2 * cm), P(ESCUELA, S_SUB), Spacer(1, 0.6 * cm),
          P("Proyecto final – Tercer parcial", S_SUB), Spacer(1, 0.5 * cm),
          P("Simulador de cargas eléctricas, fuerzas y campo eléctrico", S_TIT),
          P("Asignatura: Mecánica y Electromagnetismo", S_SUB), P(f"Profesor: {PROFESOR}", S_SUB), Spacer(1, 0.8 * cm),
          P("<b>Integrantes</b>", S_SUB)]
    s += [P(n, S_SUB) for n in INTEGRANTES]
    s += [Spacer(1, 0.4 * cm), P(f"<b>Grupo:</b> {GRUPO}", S_SUB), P(f"<b>Fecha:</b> {FECHA}", S_SUB),
          Spacer(1, 1.0 * cm), P("<b>Objetivo</b>", S_SUB),
          P("Desarrollar un programa que represente cargas eléctricas puntuales en una y dos dimensiones, calcule con la "
            "ley de Coulomb y el principio de superposición las fuerzas sobre una carga elegida y el campo eléctrico total "
            "en puntos definidos por el usuario, y visualice los resultados para interpretarlos físicamente.", S_BODY),
          PageBreak()]

    # ---------------- 1. Fundamento ----------------
    s += [P("1. Fundamento físico", S_H1),
          P("<b>Ley de Coulomb.</b> Dos cargas puntuales q<sub>1</sub> y q<sub>2</sub> separadas una distancia r ejercen entre sí "
            "fuerzas de igual magnitud y sentido opuesto (tercera ley de Newton). Su magnitud es "
            "F = k|q<sub>1</sub>q<sub>2</sub>|/r<super>2</super>, con k = 8.99×10<super>9</super> N·m<super>2</super>/C<super>2</super>. "
            "La fuerza es <i>repulsiva</i> si las cargas tienen el mismo signo y <i>atractiva</i> si tienen signos opuestos. "
            "En forma vectorial, la fuerza que la carga j ejerce sobre la carga i es"),
          P("F<sub>ij</sub> = k q<sub>i</sub> q<sub>j</sub> (r<sub>i</sub> − r<sub>j</sub>) / |r<sub>i</sub> − r<sub>j</sub>|<super>3</super>", S_CEN),
          P("de modo que el signo del producto q<sub>i</sub>q<sub>j</sub> determina automáticamente si la fuerza apunta alejándose "
            "de la carga j (repulsión) o hacia ella (atracción)."),
          P("<b>Principio de superposición.</b> La fuerza neta sobre una carga es la suma <i>vectorial</i> de las fuerzas que "
            "ejercen sobre ella cada una de las demás cargas, tomadas por separado: F<sub>neta</sub> = Σ F<sub>ij</sub>. Una carga "
            "nunca ejerce fuerza sobre sí misma, por lo que no se incluye en la suma."),
          P("<b>Campo eléctrico.</b> El campo de una carga puntual q en un punto P es E = k q (P − r<sub>q</sub>) / |P − r<sub>q</sub>|<super>3</super>, "
            "cuya magnitud es E = k|q|/r<super>2</super>; apunta alejándose de las cargas positivas y hacia las negativas. "
            "El campo total en P es la suma vectorial de los campos de todas las cargas: E = Σ E<sub>j</sub>. Se mide en N/C."),
          P("<b>Relación fuerza–campo.</b> Una carga q situada en un punto donde el campo (producido por las demás cargas) vale E "
            "experimenta la fuerza F = qE. Si q &gt; 0, F tiene el sentido de E; si q &lt; 0, el sentido contrario. El programa verifica "
            "esta relación en cada análisis."),
          P("<b>Unidades.</b> Internamente todo se calcula en el SI: carga en C, longitud en m, fuerza en N y campo en N/C. El usuario puede "
            "introducir cargas en C, mC, µC, nC o pC y longitudes en m, cm o mm; el programa las convierte antes de calcular.")]

    # ---------------- 2. Uso ----------------
    s += [P("2. Uso del programa y unidades", S_H1),
          P("El programa está escrito en <b>Python 3</b> (archivo <font name='DVM'>simulador_cargas.py</font>) y usa las librerías "
            "<b>NumPy</b> (cálculo vectorial) y <b>Matplotlib</b> (gráficas). Para ejecutarlo: "
            "<font name='DVM'>pip install -r requirements.txt</font> y luego <font name='DVM'>python simulador_cargas.py</font>."),
          P("<b>Flujo de uso.</b> (1) Elegir 1D o 2D. (2) Elegir unidades de carga y longitud. (3) Indicar el número de cargas (mínimo 2; el programa "
            "admite hasta 20, por lo que cubre las 2 cargas en 1D y 3 en 2D solicitadas) y, para cada una, su valor con signo y su posición. "
            "(4) Elegir la carga sobre la que se calcula la fuerza. (5) Definir al menos tres puntos donde calcular el campo. "
            "(6) El programa imprime distancias, fuerzas individuales, fuerza neta (magnitud y dirección o sentido), el campo total en cada "
            "punto y guarda/abre dos figuras: fuerzas y campo."),
          tabla([["Validación", "Comportamiento del programa"],
                 ["Datos no numéricos / infinitos", "Se rechazan y se vuelve a pedir el dato."],
                 ["Dos cargas en la misma posición", "Se rechaza la posición y se pide otra."],
                 ["Carga igual a cero", "Se rechaza (no es una carga puntual útil para el análisis)."],
                 ["Punto de campo sobre una carga", "Se rechaza: en r = 0 el campo no está definido."],
                 ["Fuerza de una carga sobre sí misma", "No se calcula: se omite en la superposición."],
                 ["Opciones fuera de rango", "Se vuelve a pedir (por ejemplo, número de carga inexistente)."]],
                [6 * cm, 11 * cm]),
          Spacer(1, 6),
          P("<b>Representación gráfica.</b> Figura de fuerzas: cargas positivas en rojo con signo “+” y negativas en azul con signo “−”; flechas "
            "discontinuas de colores para las fuerzas individuales y flecha negra gruesa para la fuerza neta (longitud proporcional a la magnitud, "
            "con escala propia). Figura de campo en 2D: mapa de intensidad (log<sub>10</sub>|E|), líneas de campo y vectores E en los puntos elegidos; "
            "en 1D: vectores en los puntos y gráfica de E<sub>x</sub>(x). Todos los ejes están rotulados con sus unidades y las figuras tienen título y leyenda.")]


    # ---------------- 3. Documentación del código ----------------
    dibujar_flujo()
    s.append(P("3. Documentación del código", S_H1))
    s.append(P("<b>Estructura del proyecto.</b>"))
    s.append(tabla([["Archivo", "Función dentro del proyecto"],
                    ["<font name='DVM'>simulador_cargas.py</font>", "Programa principal: física (Coulomb, superposición, campo), validaciones, reportes de texto, gráficas y entrada interactiva."],
                    ["<font name='DVM'>casos_prueba.py</font>", "Ejecuta el programa real con los tres casos y una sesión de validaciones; guarda transcripciones e imágenes en <font name='DVM'>salida/</font>."],
                    ["<font name='DVM'>generar_reporte.py</font>", "Construye este reporte, incluido el cálculo manual de verificación."],
                    ["<font name='DVM'>README.md</font>, <font name='DVM'>requirements.txt</font>", "Instalación, ejecución, ejemplo de uso y dependencias."],
                    ["<font name='DVM'>salida/</font>", "Figuras (.png) y transcripciones (.txt) de las sesiones; son la evidencia de funcionamiento."]],
                   [5.2 * cm, 11.8 * cm]))
    s.append(Spacer(1, 6))
    s.append(P("<b>Flujo del programa.</b> Cada ejecución sigue cinco etapas; si una validación falla, el programa vuelve a pedir el dato en lugar de continuar."))
    s.append(imagen("diagrama_flujo.png", 17 * cm, "Diagrama 1. Flujo general del programa."))
    s.append(P("<b>Funciones principales.</b> Las posiciones se manejan como vectores de NumPy [x, y] (en 1D, y = 0)."))
    s.append(tabla([["Función", "Recibe", "Devuelve / hace"],
                    ["<font name='DVM'>fuerza_de_j_sobre_i</font>", "dos cargas (i objetivo, j fuente)", "Vector fuerza [N] de j sobre i: k q<sub>i</sub> q<sub>j</sub> (r<sub>i</sub> − r<sub>j</sub>)/d<super>3</super>. El signo del producto da repulsión o atracción."],
                    ["<font name='DVM'>fuerzas_individuales</font>", "lista de cargas, índice de la elegida", "Lista con fuente, distancia, vector fuerza y tipo; omite la carga sobre sí misma."],
                    ["<font name='DVM'>fuerza_neta</font>", "lista de fuerzas individuales", "Suma vectorial (superposición)."],
                    ["<font name='DVM'>campo_en</font>", "cargas, punto P, carga a excluir (opcional)", "Campo total E [N/C] y aporte de cada carga; error si P coincide con una carga."],
                    ["<font name='DVM'>campo_malla</font>", "cargas, mallas X e Y", "Campo en toda la malla (vectorizado) para líneas de campo y mapa de intensidad."],
                    ["<font name='DVM'>validar_sistema</font>, <font name='DVM'>validar_punto</font>", "cargas / punto", "Lanzan <i>ValueError</i> si hay cargas repetidas, q = 0, datos no finitos o un punto sobre una carga."],
                    ["<font name='DVM'>reporte_fuerzas</font>, <font name='DVM'>reporte_campo</font>", "cargas, índice o puntos, modo", "Texto con distancias, componentes, magnitud, dirección o sentido y verificación F = qE."],
                    ["<font name='DVM'>graficar_fuerzas</font>, <font name='DVM'>graficar_campo</font>", "cargas, datos, modo, ruta", "Figuras de Matplotlib; guardan PNG si se indica ruta."],
                    ["<font name='DVM'>analizar</font>", "sistema completo y prefijo", "Valida, calcula, imprime y guarda las figuras; es lo que usan la interfaz y los casos de prueba."],
                    ["<font name='DVM'>capturar_sistema</font>", "—", "Interfaz interactiva con <font name='DVM'>leer_numero</font>, <font name='DVM'>leer_entero</font> y <font name='DVM'>leer_unidad</font>."]],
                   [4.6 * cm, 4.4 * cm, 8 * cm]))
    s.append(Spacer(1, 6))
    s.append(P("<b>Decisiones de diseño.</b> (i) <i>Todo se calcula en unidades SI</i>: la conversión de unidades se hace una sola vez al capturar los datos. "
               "(ii) <i>Forma vectorial de Coulomb</i>: en vez de decidir a mano el sentido de cada fuerza, el signo de q<sub>i</sub>q<sub>j</sub> y el vector (r<sub>i</sub> − r<sub>j</sub>) lo determinan automáticamente. "
               "(iii) <i>Tolerancia de 10<super>−9</super> m</i> para decidir si dos posiciones coinciden, evitando comparar números de punto flotante con igualdad exacta. "
               "(iv) <i>Un único motor para 1D y 2D</i>: en 1D la coordenada y vale 0, y solo cambian el formato de salida y la gráfica. "
               "(v) <i>Ceros residuales</i>: los resultados numéricos del orden de 10<super>−12</super> relativos se redondean a 0 para no mostrar valores como −0.00."))
    s.append(P("<b>Cómo extender el programa.</b> Para añadir una unidad de carga o de longitud basta agregar una entrada a los diccionarios "
               "<font name='DVM'>FACTORES_CARGA</font> o <font name='DVM'>FACTORES_LONG</font>. Para otro tipo de gráfica se escribe una función similar a "
               "<font name='DVM'>graficar_campo</font> y se llama desde <font name='DVM'>analizar</font>. Para un nuevo caso de prueba se agrega un diccionario en "
               "<font name='DVM'>casos_prueba.py</font> con el mismo formato que <font name='DVM'>CASO2</font>. Todas las funciones del código incluyen "
               "<i>docstrings</i> que describen su propósito."))
    s.append(PageBreak())
    s.append(P("4. Casos de prueba", S_H1))
    s.append(P("Los tres casos se ejecutaron con el programa real mediante <font name='DVM'>casos_prueba.py</font>, que redirige las "
               "entradas al programa y guarda la sesión completa (entradas y resultados) y las figuras. En todos los casos las cargas se "
               "dan en µC y las longitudes en m; las fuerzas se obtienen en N y los campos en N/C."))

    # ---------------- Caso 1 ----------------
    s.append(P("4.1 Caso 1 – Una dimensión", S_H2))
    s.append(P(f"<b>Datos de entrada.</b> Tres cargas sobre el eje x; se calcula la fuerza sobre <b>{c1[i1].nombre}</b> "
               f"(se piden además tres puntos para el campo: x = −0.1, 0.35 y 0.7 m)."))
    s.append(tabla_cargas(c1, 1))
    t, lista1, Fn1 = tabla_fuerzas(c1, i1, 1)
    s += [Spacer(1, 6), P("<b>Resultados del programa.</b>"), t, Spacer(1, 6), imagen("caso1_fuerzas.png", 16 * cm,
          "Figura 1. Caso 1: fuerzas individuales (discontinuas) y fuerza neta (negra) sobre q2.")]
    s.append(P("<b>Sesión del programa (evidencia).</b>"))
    s.append(transcripcion("caso1"))
    s.append(P("<b>Verificación mediante cálculo manual.</b>"))
    L1, tot1 = manual_fuerza_1d(c1, i1)
    s += [P(x, S_LINE) for x in L1]
    assert cerca(tot1, Fn1[0], 1e-9), "El cálculo manual del caso 1 no coincide con el programa"
    s.append(P(f"El resultado manual ({g(tot1)} N) coincide con el del programa ({g(Fn1[0])} N)."))
    f1a, f1b = lista1[0], lista1[1]
    s.append(P("<b>Interpretación física.</b> "
               f"q2 es negativa y q1 y q3 son positivas, por lo que ambas interacciones son <b>atractivas</b>: q1 jala a q2 hacia −x y q3 la jala hacia +x. "
               f"La fuerza de q1 ({g(abs(f1a['F'][0]), 4)} N) es mucho mayor que la de q3 ({g(abs(f1b['F'][0]), 4)} N) porque q1 está más cerca "
               f"({g(f1a['d'], 3)} m frente a {g(f1b['d'], 3)} m) y tiene mayor carga (2 µC frente a 1 µC); como F ∝ 1/r<super>2</super>, la distancia pesa "
               f"mucho. La fuerza neta ({g(abs(Fn1[0]), 4)} N, hacia −x) es la resta de ambas porque van en sentidos opuestos: representa la única fuerza "
               f"equivalente que gobernaría el movimiento de q2 si pudiera moverse."))
    tc1, E1 = tabla_campo(c1, p1, 1)
    s += [P("<b>Campo en los puntos del caso 1.</b>"), tc1, Spacer(1, 6),
          imagen("caso1_campo.png", 15.5 * cm, "Figura 2. Caso 1: vectores E en los puntos y componente E<sub>x</sub>(x)."),
          P("La suma de las tres cargas es cero (2 − 3 + 1 = 0 µC), así que a distancias grandes el campo decae más rápido que 1/r<super>2</super>; "
            "por eso en P3 (el más lejano) el campo es un orden de magnitud menor que en P1 y P2. El signo de E<sub>x</sub> indica hacia dónde se movería una carga de prueba positiva.")]
    s.append(PageBreak())

    # ---------------- Caso 2 ----------------
    s.append(P("4.2 Caso 2 – Dos dimensiones", S_H2))
    s.append(P(f"<b>Datos de entrada.</b> Tres cargas en el plano; se calcula la fuerza sobre <b>{c2[i2].nombre}</b> "
               f"(puntos de campo requeridos por el programa: (0.2, 0.2), (0.6, 0.1) y (−0.2, −0.2) m)."))
    s.append(tabla_cargas(c2, 2))
    t, lista2, Fn2 = tabla_fuerzas(c2, i2, 2)
    s += [Spacer(1, 6), P("<b>Resultados del programa.</b>"), t, Spacer(1, 6),
          imagen("caso2_fuerzas.png", 16 * cm, "Figura 3. Caso 2: fuerzas sobre q2 (componentes y fuerza neta).")]
    s.append(P("<b>Sesión del programa (evidencia).</b>"))
    s.append(transcripcion("caso2"))
    s.append(P("<b>Verificación mediante cálculo manual.</b>"))
    L2, tot2 = manual_fuerza_2d(c2, i2)
    s += [P(x, S_LINE) for x in L2]
    assert cerca(tot2[0], Fn2[0]) and cerca(tot2[1], Fn2[1]), "El cálculo manual del caso 2 no coincide"
    s.append(P(f"El resultado manual ({g(tot2[0])}, {g(tot2[1])}) N coincide con el del programa ({g(Fn2[0])}, {g(Fn2[1])}) N."))
    s.append(P("<b>Interpretación física.</b> "
               f"q2 (negativa) es atraída por q1 y por q3 (ambas positivas). La fuerza de q1 es horizontal hacia −x y la de q3 apunta hacia arriba y a la izquierda, "
               f"a lo largo de la recta que une q2 con q3 (distancia {g(lista2[1]['d'], 3)} m); sus componentes se suman por separado. La fuerza neta tiene "
               f"F<sub>x</sub> = {g(Fn2[0], 4)} N y F<sub>y</sub> = {g(Fn2[1], 4)} N, con magnitud {g(math.hypot(*Fn2), 4)} N y dirección "
               f"{g(sc.direccion_2d(Fn2), 4)}° respecto a +x: apunta hacia el lado donde se encuentran las dos cargas positivas, "
               f"pero más cerca de q1 porque ésta es mayor y está más próxima. La fuerza neta <i>no</i> apunta hacia ninguna de las cargas en particular: "
               f"es el resultado vectorial de ambas."))
    s.append(PageBreak())

    # ---------------- Caso 3 ----------------
    s.append(P("4.3 Caso 3 – Campo eléctrico", S_H2))
    s.append(P("<b>Datos de entrada.</b> Mismas tres cargas que el caso 2; se calcula el campo total en cuatro puntos definidos por el usuario "
               "(la fuerza se pide sobre q1, como exige el programa)."))
    s.append(tabla_cargas(c3, 2))
    t3, E3 = tabla_campo(c3, p3, 2)
    s += [Spacer(1, 6), P("<b>Resultados del programa.</b>"), t3, Spacer(1, 6),
          imagen("caso3_campo.png", 16.5 * cm, "Figura 4. Caso 3: mapa de intensidad, líneas de campo y vectores E (verdes) en los puntos P1–P4.")]
    s.append(P("<b>Sesión del programa (evidencia).</b>"))
    s.append(transcripcion("caso3"))
    s.append(P("<b>Verificación mediante cálculo manual (punto P1 = (0.2, 0.2) m).</b>"))
    L3, tot3 = manual_campo_2d(c3, p3[0])
    s += [P(x, S_LINE) for x in L3]
    assert cerca(tot3[0], E3[0][0]) and cerca(tot3[1], E3[0][1]), "El cálculo manual del caso 3 no coincide"
    s.append(P(f"El resultado manual coincide con el del programa: E = ({E3[0][0]:.4e}, {E3[0][1]:.4e}) N/C."))
    mags = [math.hypot(*E) for E in E3]
    kmax, kmin = mags.index(max(mags)), mags.index(min(mags))
    s.append(P("<b>Interpretación física.</b> "
               "El campo en cada punto es la suma vectorial de los campos de q1 y q3 (que salen de las cargas positivas) y de q2 (que entra a la carga negativa); "
               "las líneas de campo nacen en q1 y q3 y terminan en q2, y la densidad de líneas y el color del mapa indican dónde el campo es más intenso, "
               "cerca de las cargas. "
               f"Entre los puntos elegidos, el campo es más intenso en P{kmax + 1} ({mags[kmax]:.3e} N/C), que está más cerca de las cargas, y más débil en "
               f"P{kmin + 1} ({mags[kmin]:.3e} N/C). El campo es una propiedad del espacio creada por las cargas: existe aunque no haya ahí ninguna carga de prueba. "
               "Si se colocara en P una carga q, sentiría F = qE: en el sentido de E si q es positiva y opuesto si es negativa."))
    s.append(PageBreak())

    # ---------------- 4. Validaciones ----------------
    s.append(P("5. Prueba de validación de entradas", S_H1))
    s.append(P("Sesión con errores intencionales: dimensión no numérica, carga no numérica, dos cargas en la misma posición, carga igual a cero, "
               "número de carga fuera de rango y un punto de campo sobre una carga. El programa rechaza cada dato y lo vuelve a pedir; "
               "después calcula normalmente."))
    s.append(transcripcion("validaciones"))

    # ---------------- 5. Análisis general ----------------
    s += [P("6. Análisis general", S_H1),
          P("<b>Atracción y repulsión.</b> Cargas del mismo signo se repelen y de signos opuestos se atraen. En el caso 1 y el caso 2 la carga q2 (negativa) "
            "es atraída por las positivas; en el caso 2, q1 (positiva) sería atraída por q2 y repelida por q3, lo que se observa en la prueba de validación, donde "
            "las fuerzas individuales sobre q1 tienen sentidos distintos."),
          P("<b>Influencia del signo y de la distancia.</b> El signo del producto q<sub>i</sub>q<sub>j</sub> decide el sentido de cada fuerza individual; la magnitud depende del "
            "producto de las cargas y decrece como 1/r<super>2</super>: al duplicar la distancia la fuerza se reduce a la cuarta parte. Por eso una carga más "
            "cercana domina la fuerza neta aunque sea más pequeña que otra más lejana."),
          P("<b>Qué representan la fuerza neta y el campo.</b> La fuerza neta es la fuerza total que actúa sobre una carga concreta (determina su aceleración según la "
            "segunda ley de Newton). El campo eléctrico describe la influencia de las demás cargas en cada punto del espacio, independientemente de que haya o no "
            "una carga ahí; es la fuerza por unidad de carga de prueba positiva y se relaciona con la fuerza mediante F = qE, relación que el programa comprueba en cada análisis."),
          P("<b>Limitaciones del modelo de cargas puntuales.</b> (i) Una carga puntual es una idealización: las cargas reales tienen tamaño, y cuando r → 0 la fuerza y el "
            "campo crecen sin límite, por eso el programa no calcula en la posición de una carga. (ii) El modelo es electrostático: las cargas están fijas, no hay movimiento, "
            "campos magnéticos ni radiación. (iii) Se supone vacío (o aire); en otro medio cambia la constante de Coulomb. (iv) No se incluyen conductores ni cargas inducidas. "
            "(v) La versión en 2D representa cargas coplanares en el espacio real, por lo que mantiene la ley 1/r<super>2</super> tridimensional; en ese caso el campo en puntos del mismo plano "
            "es exacto. (vi) Los cálculos usan aritmética de punto flotante de doble precisión, suficiente para estas escalas.")]

    # ---------------- 6. Conclusiones ----------------
    s += [P("7. Conclusiones", S_H1),
          P("Se desarrolló un simulador que aplica correctamente la ley de Coulomb y el principio de superposición en una y dos dimensiones, valida las entradas, "
            "calcula fuerzas individuales, fuerza neta y campo eléctrico, y los representa gráficamente. Los tres casos de prueba se verificaron con cálculo manual independiente "
            "y los resultados coinciden con los del programa. El trabajo permitió ver que la fuerza y el campo son magnitudes vectoriales cuyo sentido depende del signo de las cargas, "
            "que la distancia tiene un efecto cuadrático inverso y que la superposición permite analizar sistemas complejos sumando contribuciones simples.")]

    # ---------------- 7. Referencias y herramientas ----------------
    s += [P("8. Referencias, librerías y herramientas de IA", S_H1),
          P("<b>Referencias bibliográficas</b>"),
          P("• Serway, R. A. y Jewett, J. W. <i>Física para ciencias e ingeniería</i> (Vol. 2), capítulos de campo eléctrico y ley de Coulomb. Cengage.", S_LINE),
          P("• Young, H. D. y Freedman, R. A. <i>Física universitaria con física moderna</i> (Vol. 2), carga eléctrica y campo eléctrico. Pearson.", S_LINE),
          P("• Halliday, D., Resnick, R. y Walker, J. <i>Fundamentos de física</i>, ley de Coulomb y campo eléctrico. Wiley.", S_LINE),
          P("• Material y apuntes de la asignatura Mecánica y Electromagnetismo.", S_LINE),
          Spacer(1, 4),
          tabla([["Herramienta", "Propósito"],
                 ["Python 3", "Lenguaje de programación del simulador."],
                 ["NumPy", "Operaciones vectoriales y mallas para el cálculo del campo."],
                 ["Matplotlib", "Gráficas de fuerzas, líneas de campo, mapas de intensidad y vectores."],
                 ["ReportLab y Pillow", "Generación de este reporte en PDF a partir de los resultados del programa."],
                 ["Claude (Anthropic) – herramienta de IA", "Apoyo en el diseño y escritura del código del simulador, en la preparación de los casos de prueba, "
                  "en el cálculo manual de verificación y en la redacción del borrador de este reporte."]],
                [5.5 * cm, 11.5 * cm])]
    return s


def pie(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm, "Mecánica y Electromagnetismo – Proyecto final")
    canvas.drawRightString(letter[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


def main():
    salida = os.path.join(AQUI, "reporte_proyecto.pdf")
    doc = SimpleDocTemplate(salida, pagesize=letter, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=2 * cm,
                            title="Simulador de cargas eléctricas, fuerzas y campo eléctrico",
                            author=", ".join(INTEGRANTES))
    doc.build(construir(), onFirstPage=pie, onLaterPages=pie)
    print("Reporte generado:", salida)


if __name__ == "__main__":
    main()
