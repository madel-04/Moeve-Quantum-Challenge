"""Construye la presentación de 5 minutos (presentacion_moeve_classiq.pptx) con gráficos nativos y los circuitos.

Ejecutar desde la carpeta Presentacion:  py dibujar_circuitos.py && py construir_presentacion.py
Todas las cifras salen de los cuadernos de Level_2 y Level_3.
"""

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
FIG = HERE / "figuras"
OUT = HERE / "presentacion_moeve_classiq.pptx"

NAVY, AMBER, TEAL, CORAL = RGBColor(0x12, 0x26, 0x3A), RGBColor(0xE8, 0xA3, 0x17), RGBColor(0x1A, 0x9E, 0x8F), RGBColor(0xD9, 0x64, 0x3A)
INK, MUTED, LIGHT, WHITE = RGBColor(0x1E, 0x2A, 0x33), RGBColor(0x5B, 0x66, 0x70), RGBColor(0xEE, 0xF2, 0xF5), RGBColor(0xFF, 0xFF, 0xFF)
GRAYBAR = RGBColor(0xA9, 0xB4, 0xBD)
HEAD, BODY = "Cambria", "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=18, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         italic=False, name=None, spacing=None):
    """runs: str, o lista de párrafos; cada párrafo es str o lista de (texto, {opciones})."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", 0)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        parts = para if isinstance(para, list) else [(para, {})]
        for t, o in parts:
            r = p.add_run()
            r.text = t
            r.font.name = o.get("font", font)
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.italic = o.get("italic", italic)
            r.font.color.rgb = o.get("color", color)
    return tb


def rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=None, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.12
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def card(slide, x, y, w, h, title, sub, fill, tcolor=WHITE, scolor=None, tsize=20, ssize=13, name=None):
    rect(slide, x, y, w, h, fill, name=name)
    text(slide, x + 0.2, y + 0.12, w - 0.4, h - 0.24,
         [[(title, {"size": tsize, "bold": True, "color": tcolor, "font": HEAD})], [(sub, {"size": ssize, "color": scolor or tcolor})]],
         anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER, spacing=2)


def arrow(slide, x1, y1, x2, y2, color=MUTED):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(2)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd", {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return c


def header(slide, title, n):
    bg(slide, WHITE)
    text(slide, 0.6, 0.42, 12.1, 0.8, title, size=32, color=NAVY, font=HEAD, bold=True)
    text(slide, 0.6, 7.0, 9, 0.3, "Moeve × Classiq · Quantum Madrid Hackathon 2026", size=10, color=MUTED)
    text(slide, 12.2, 7.0, 0.55, 0.3, str(n), size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def stat(slide, x, y, w, big, small, color=AMBER, bigsize=40, name=None):
    text(slide, x, y, w, 0.75, big, size=bigsize, color=color, font=HEAD, bold=True, name=name)
    text(slide, x, y + 0.78, w, 0.7, small, size=14, color=INK)


def bar_chart(slide, x, y, w, h, cats, series, colors_by_point=None, horizontal=True, legend=False, number_format='0.0"%"',
              gap=60, font_size=12, series_colors=None, axis_max=None):
    cd = CategoryChartData()
    cd.categories = cats
    for name, vals in series:
        cd.add_series(name, vals)
    ctype = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = slide.shapes.add_chart(ctype, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.font.name, ch.font.size, ch.font.color.rgb = BODY, Pt(font_size), INK
    ch.has_legend = legend
    ch.has_title = False
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(font_size)
    plot = ch.plots[0]
    plot.gap_width = gap
    plot.overlap = -10 if len(series) > 1 else 0
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format, dl.number_format_is_linked = number_format, False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size, dl.font.bold, dl.font.color.rgb = Pt(font_size), True, INK
    va, ca = ch.value_axis, ch.category_axis
    va.visible = False
    va.has_major_gridlines = False
    if axis_max:
        va.maximum_scale = axis_max
    va.minimum_scale = 0
    ca.format.line.color.rgb = GRAYBAR
    ca.tick_labels.font.size, ca.tick_labels.font.color.rgb = Pt(font_size), INK
    if horizontal:
        ca.reverse_order = True
    for i, s in enumerate(plot.series):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = (series_colors or [GRAYBAR])[i % len(series_colors or [GRAYBAR])]
    if colors_by_point:
        for j, c in enumerate(colors_by_point):
            pt = plot.series[0].points[j]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = c
    return gf


# =================================================================== 1 · gancho
s = prs.slides.add_slide(BLANK)
bg(s, NAVY)
text(s, 0.8, 0.7, 11, 0.4, "REFINERÍA DEL RETO MOEVE × CLASSIQ · NIVEL 2", size=14, color=GRAYBAR, bold=True)
text(s, 0.8, 1.55, 11.8, 1.6, "+1,6 M€ al mes", size=88, color=AMBER, font=HEAD, bold=True, name="gancho")
text(s, 0.8, 3.15, 11.8, 0.9, "con un 18 % menos de qubits", size=44, color=WHITE, font=HEAD)
text(s, 0.8, 4.45, 11.5, 1.0, "Mismo problema, mismo simulador cuántico: el plan que encontramos gana un 7,8 % más que el mejor "
     "plan posible con la codificación propuesta, usando 9 qubits en lugar de 11.", size=20, color=LIGHT)
text(s, 0.8, 6.05, 11.5, 0.6, "La pregunta no es cuántos qubits. Es cuáles.", size=24, color=AMBER, italic=True, font=HEAD)
s.notes_slide.notes_text_frame.text = "Ver guion.md · diapositiva 1"

# =================================================================== 2 · problema
s = prs.slides.add_slide(BLANK)
header(s, "Una cadena de decisiones con un cuello de botella", 2)
steps = [("Crudos", "qué comprar", NAVY), ("Destilación", "temperatura de corte", NAVY), ("Tanque", "todo se mezcla", CORAL),
         ("Hidrotratador", "quita azufre · no lineal", CORAL), ("Productos", "Premium · Standard", NAVY)]
for i, (t, sub, col) in enumerate(steps):
    x = 0.6 + i * 2.5
    card(s, x, 1.55, 2.1, 1.15, t, sub, col, tsize=18, ssize=12)
    if i < 4:
        arrow(s, x + 2.12, 2.12, x + 2.48, 2.12)
stat(s, 0.6, 3.3, 3.8, "131.072", "planes posibles con 17 qubits (codificación del reto)", color=NAVY)
stat(s, 4.75, 3.3, 3.8, "1 tanque", "compartido: un crudo sucio ensucia todo el diésel", color=CORAL)
stat(s, 8.9, 3.3, 3.9, "−8,7 %", "de margen se pierde solo por pasar las decisiones a bits, antes de ejecutar ningún algoritmo", color=CORAL)
rect(s, 0.6, 5.35, 12.15, 1.25, LIGHT)
text(s, 0.85, 5.48, 11.7, 1.0, [[("El reto: ", {"bold": True, "color": NAVY}),
     ("decidir qué crudos comprar, cómo destilarlos, cuánto limpiar y cómo repartir, cumpliendo azufre y cetano, y "
      "averiguar qué parte de esa decisión tiene sentido darle a un ordenador cuántico.", {})]], size=18)

# =================================================================== 3 · nivel 1
s = prs.slides.add_slide(BLANK)
header(s, "Nivel 1: el algoritmo acierta, la codificación pierde", 3)
cats = ["Óptimo real (todo continuo)", "Techo: modo + LP · 8 q", "Techo: todo en bits · 14 q", "QAOA en Classiq (encontrado)"]
bar_chart(s, 0.5, 1.4, 7.2, 4.9, cats, [("% del óptimo real", [100.0, 90.9, 88.0, 88.0])],
          colors_by_point=[NAVY, GRAYBAR, GRAYBAR, TEAL], number_format='0.0"%"', axis_max=112, font_size=13)
text(s, 0.6, 6.3, 7.1, 0.5, "Margen de cada plan en % del óptimo real (refinería pequeña, sin hidrotratador)", size=11, color=MUTED)
stat(s, 8.2, 1.5, 4.6, "0 %", "de error del algoritmo: el QAOA real en Classiq encuentra el mejor plan que permite la codificación", color=TEAL)
stat(s, 8.2, 3.05, 4.6, "−12 %", "de margen se pierde solo por codificar las decisiones con 2 bits", color=CORAL)
stat(s, 8.2, 4.6, 4.6, "26×", "más probable que el azar medir el mejor reparto del diésel (40 % frente a 1,6 %)", color=NAVY)

# =================================================================== 4 · la idea
s = prs.slides.add_slide(BLANK)
header(s, "La idea: partir la refinería por el estado del tanque", 4)
card(s, 0.6, 1.6, 3.6, 1.9, "Etapa 1 · operación", "crudos, temperaturas, destiladora\n→ qubits", NAVY, tsize=20, ssize=14)
arrow(s, 4.25, 2.55, 4.85, 2.55)
card(s, 4.9, 1.6, 3.5, 1.9, "3 números", "masa · azufre · cetano\ndel tanque", AMBER, tcolor=INK, tsize=24, ssize=14)
arrow(s, 8.45, 2.55, 9.05, 2.55)
card(s, 9.1, 1.6, 3.65, 1.9, "Etapa 2 · fórmula", "hidrotratador + reparto + importación\n→ exacta, sin solver", TEAL, tsize=20, ssize=14)
text(s, 0.6, 3.85, 12.1, 0.9, "Dos planes que llenan el tanque igual valen lo mismo después del tanque. Así, todo lo que viene "
     "después cabe en una fórmula cerrada de tres números, haya 2 crudos o 50.", size=18, color=INK)
stat(s, 0.6, 4.95, 3.8, "0 errores", "frente al optimizador oficial (LP) en los 2.048 modos", color=TEAL)
stat(s, 4.75, 4.95, 3.8, "67×", "más rápida que el optimizador: −98,5 % de tiempo por plan", color=TEAL)
stat(s, 8.9, 4.95, 3.9, "3 números", "conectan las dos etapas con 2 o con 3 crudos", color=TEAL)

# =================================================================== 5 · cada variable a su sitio
s = prs.slides.add_slide(BLANK)
header(s, "Cada variable, donde le corresponde", 5)
rows = [("Importación", "regla fija (siempre al tope)", MUTED), ("Reparto del tanque", "fórmula exacta", TEAL),
        ("Severidad del hidrotratador", "búsqueda clásica, 1 dimensión", TEAL), ("Crudos · temperaturas · destiladora", "9 qubits", AMBER)]
for i, (a, b, col) in enumerate(rows):
    y = 1.55 + i * 0.95
    rect(s, 0.6, y, 5.6, 0.8, LIGHT)
    text(s, 0.8, y, 3.0, 0.8, a, size=15, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, 3.85, y + 0.14, 2.2, 0.52, col)
    text(s, 3.9, y + 0.14, 2.1, 0.52, b, size=12, bold=True, color=WHITE if col != AMBER else INK, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
text(s, 0.6, 5.45, 5.6, 1.2, [[("El hallazgo: ", {"bold": True, "color": NAVY}),
     ("el hidrotratador rinde mejor a una intensidad intermedia (0,68) que la codificación del reto no podía representar. "
      "De ahí venía el 82 % de la pérdida.", {})]], size=16)
cats = ["Reto: todo con 2 bits · 11 q", "Crudos con 3 bits · 13 q", "Temperaturas con 3 bits · 13 q", "Todo con 3 bits · 16 q", "Nuestra · 9 q"]
vals = [8.73, 8.40, 9.17, 0.87, 1.59]
bar_chart(s, 6.6, 1.4, 6.2, 5.0, cats, [("Pérdida frente al óptimo (%)", vals)],
          colors_by_point=[GRAYBAR, GRAYBAR, GRAYBAR, GRAYBAR, AMBER], axis_max=11.5, font_size=12)
text(s, 6.6, 6.35, 6.2, 0.4, "Pérdida de margen frente al óptimo continuo, según cómo se pasan las decisiones a qubits", size=11, color=MUTED)

# =================================================================== 6 · los circuitos
s = prs.slides.add_slide(BLANK)
header(s, "Dos algoritmos, ejecutados en Classiq", 6)
s.shapes.add_picture(str(FIG / "circuito_grover.png"), Inches(0.5), Inches(1.45), width=Inches(6.0))
s.shapes.add_picture(str(FIG / "circuito_qaoa.png"), Inches(6.85), Inches(1.45), width=Inches(6.0))
text(s, 0.6, 4.35, 5.9, 0.5, "A · Grover / Dürr-Høyer, todo discreto", size=18, bold=True, color=CORAL, font=HEAD)
stat(s, 0.6, 4.85, 2.8, "−98,8 %", "consultas frente a la búsqueda aleatoria (611 frente a 49.698)", color=CORAL, bigsize=32)
stat(s, 3.55, 4.85, 2.9, "≈ 40.000", "puertas de 2 qubits por consulta (15 qubits)", color=CORAL, bigsize=32)
text(s, 6.95, 4.35, 5.9, 0.5, "B · QAOA sobre la etapa 1 (nuestra)", size=18, bold=True, color=TEAL, font=HEAD)
stat(s, 6.95, 4.85, 2.8, "✓ óptimo", "encontrado en Classiq y comprobado con el evaluador oficial", color=TEAL, bigsize=32)
stat(s, 9.9, 4.85, 2.9, "4,9× el azar", "probabilidad de medir el mejor plan · 9 qubits · 3.842 puertas", color=TEAL, bigsize=32)

# =================================================================== 7 · resultados
s = prs.slides.add_slide(BLANK)
header(s, "Menos qubits, y casi sin pérdida, también al crecer", 7)
cats = ["Reto: todo discreto (17 → 22 q)", "Reto: modo + LP (11 → 16 q)", "Nuestra: fórmula (9 → 14 q)"]
bar_chart(s, 0.5, 1.35, 7.9, 5.3, cats, [("2 crudos (Nivel 2)", [9.78, 8.73, 1.59]), ("3 crudos (Nivel 3)", [13.93, 5.47, 1.09])],
          legend=True, series_colors=[GRAYBAR, NAVY], axis_max=16, font_size=13, gap=80)
text(s, 0.6, 6.55, 7.8, 0.4, "Pérdida de margen frente al óptimo continuo (%) · en paréntesis, qubits con 2 → 3 crudos", size=11, color=MUTED)
stat(s, 8.9, 1.5, 3.9, "+7,8 %", "de margen frente a la mejor codificación del reto con 2 crudos (+1,6 M€ / mes)")
stat(s, 8.9, 3.1, 3.9, "−80 %", "de pérdida con 3 crudos: 1,1 % frente a 5,5 %, y 2 qubits menos (−12,5 %)")
stat(s, 8.9, 4.7, 3.9, "−36 %", "de qubits frente a la codificación discreta de 3 crudos (14 frente a 22), que pierde un 13,9 %")

# =================================================================== 8 · clásico frente a cuántico
s = prs.slides.add_slide(BLANK)
header(s, "Clásico frente a cuántico: dónde estamos de verdad", 8)
filas = [
    ("", "Clásico\nfórmula + búsqueda", "Cuántico hoy\nQAOA en Classiq", "Cuántico futuro\nGrover"),
    ("Mejor plan", "22.226 kEUR", "22.226 kEUR (el mismo)", "el mismo"),
    ("Consultas al óptimo", "854", "11.242 (13× más)", "−98,8 % frente al azar"),
    ("Tiempo", "0,3 s", "~75 min (síntesis en simulador)", "≈ 40.000 puertas por consulta"),
    ("Escalado", "empeora con el hidrotratador", "sin ley demostrada", "√N demostrado (0,6 medido)"),
    ("Cuándo compensa", "hoy", "todavía no", "con hardware tolerante a fallos"),
]
col_w = [2.6, 3.0, 3.25, 3.3]
tbl = s.shapes.add_table(len(filas), 4, Inches(0.6), Inches(1.45), Inches(sum(col_w)), Inches(4.3)).table
for j, w in enumerate(col_w):
    tbl.columns[j].width = Inches(w)
head_fill = [WHITE, NAVY, TEAL, CORAL]
for i, fila in enumerate(filas):
    for j, val in enumerate(fila):
        cell = tbl.cell(i, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = head_fill[j] if i == 0 else (LIGHT if i % 2 else WHITE)
        tf = cell.text_frame
        tf.word_wrap = True
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(0.12)
        lines = val.split("\n")
        for k, line in enumerate(lines):
            p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = line
            r.font.name = HEAD if (i == 0 and k == 0) else BODY
            r.font.size = Pt(16 if i == 0 and k == 0 else 12 if i == 0 else 14)
            r.font.bold = (i == 0 and k == 0) or j == 0
            r.font.color.rgb = WHITE if (i == 0 and j > 0) else INK
text(s, 0.6, 5.95, 12.1, 0.9, [[("Conclusión honesta: ", {"bold": True, "color": NAVY}),
     ("a este tamaño, lo clásico es más rápido y barato, y los dos encuentran el mismo plan. Nuestra aportación es la formulación: "
      "menos qubits, mucha menos pérdida y una parte que ya escala dentro del circuito (el estado del tanque: ~23 qubits y 0 errores con 3 crudos).", {})]],
     size=14)

# =================================================================== 9 · cierre
s = prs.slides.add_slide(BLANK)
bg(s, NAVY)
text(s, 0.8, 0.9, 11.8, 1.8, "No necesitamos más qubits.\nNecesitamos ponerlos donde importan.", size=44, color=WHITE, font=HEAD, bold=True)
items = [("+7,8 %", "de margen con un 18 % menos de qubits"), ("0 errores", "fórmula exacta, 67× más rápida"),
         ("−80 %", "de pérdida al crecer a 3 crudos")]
for i, (a, b) in enumerate(items):
    x = 0.8 + i * 4.0
    text(s, x, 3.35, 3.7, 0.8, a, size=40, color=AMBER, font=HEAD, bold=True)
    text(s, x, 4.15, 3.6, 0.8, b, size=16, color=LIGHT)
text(s, 0.8, 5.45, 11.8, 0.6, "Dentro de la refinería, solo lo combinatorio va a qubits. Lo continuo lo resuelve una fórmula exacta. "
     "Y la conexión entre ambos son 3 números, haya 2 crudos o 50.", size=18, color=LIGHT)
text(s, 0.8, 6.55, 6, 0.5, "Gracias · ¿Preguntas?", size=20, color=AMBER, font=HEAD)

prs.save(OUT)
print("Guardado", OUT)


# =================================================================== notas del orador (desde guion.md)
import re  # noqa: E402

guion = (HERE / "guion.md").read_text(encoding="utf-8").split("\n# Preguntas")[0]   # las preguntas no van a las notas
secciones = re.split(r"^## Diapositiva (\d+)[^\n]*\n", guion, flags=re.M)
notas = {int(secciones[i]): secciones[i + 1].strip() for i in range(1, len(secciones), 2)}
prs = Presentation(OUT)
for i, slide in enumerate(prs.slides, 1):
    slide.notes_slide.notes_text_frame.text = notas.get(i, "")
prs.save(OUT)
print("Notas del orador añadidas:", sorted(notas))
