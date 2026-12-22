"""Rebuild the US Letter stud gauge with Python 3 and ReportLab."""
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


OUTPUT = Path(__file__).resolve().parents[1] / "Revisions/v01-venturi/Stud_Setback_Guide.pdf"
INK = "#172B36"
GRAY = "#485F69"
GREEN = "#306641"
LIME = "#BBE575"
RULE = "#ADC0BC"
PALE = "#EFF5F1"
WHITE = "#FFFFFF"
BOLD = "Helvetica-Bold"
REG = "Helvetica"
FONTS = Path("/System/Library/Fonts/Supplemental")
if all((FONTS / name).exists() for name in ("Arial.ttf", "Arial Bold.ttf")):
    REG, BOLD = "GuideRegular", "GuideBold"
    pdfmetrics.registerFont(TTFont(REG, str(FONTS / "Arial.ttf")))
    pdfmetrics.registerFont(TTFont(BOLD, str(FONTS / "Arial Bold.ttf")))


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    page = canvas.Canvas(str(OUTPUT), pagesize=letter, invariant=1)
    page.setTitle("EGO LBX1000 | Stud setback guide")
    page.setSubject("Paper ruler for measuring the nozzle attachment on the blower tube")
    page.setCreator("LBX1000 paper guide")
    page.setAuthor("3D Prints")
    page.setViewerPreference("PrintScaling", "None")

    def text(x, y, s, size=11, face=REG, color=INK, align="left"):
        page.setFont(face, size)
        page.setFillColor(HexColor(color))
        draw = {"left": page.drawString, "center": page.drawCentredString,
                "right": page.drawRightString}[align]
        draw(x, y, s)

    def line(x, y, u, v, color=INK, width=1, dashed=False):
        page.setStrokeColor(HexColor(color))
        page.setLineWidth(width)
        if dashed:
            page.setDash(3, 2.5)
        page.line(x, y, u, v)
        page.setDash()

    def box(x, y, w, h, color, radius=0):
        page.setFillColor(HexColor(color))
        page.roundRect(x, y, w, h, radius, stroke=0, fill=1)

    def circle(x, y, r, color):
        page.setFillColor(HexColor(color))
        page.circle(x, y, r, fill=1, stroke=0)

    def section(y, n, title):
        circle(56, y + 5, 11, INK)
        text(56, y + 1, str(n), 11, BOLD, WHITE, "center")
        text(78, y, title, 15, BOLD)

    box(45, 743, 15, 9, LIME)
    text(69, 744, "EGO   /   LBX1000     +     NOZZLE FIT", 9, BOLD, GREEN)
    text(567, 744, "US LETTER     /     ACTUAL SIZE", 9, BOLD, GRAY, "right")
    line(45, 732, 567, 732, RULE, 0.7)
    text(44, 689, "Measure the locking stud", 31, BOLD)
    text(46, 666, "Two marks tell us where the nozzle needs to lock onto your blower tube.", 12, REG, GRAY)

    section(620, 1, "Check the print scale")
    text(78, 598, "Print at 100% with Fit to Page turned off.")
    text(78, 581, "Check the line at right with a ruler. If it is off,")
    text(78, 564, "reprint at Actual Size before cutting.")
    x = 392
    text(x + inch, 607, "2 inches", 12, BOLD, INK, "center")
    line(x, 590, x + 2*inch, 590, INK, 1.2)
    for at in (x, x + 2*inch):
        line(at, 582, at, 598, INK, 1.2)
    text(x + inch, 568, "50.8 mm between end marks", 9, REG, GRAY, "center")
    line(45, 542, 567, 542, RULE, 0.7)

    section(510, 2, "Line up the strip")
    text(78, 486, "Remove the battery.", 11, BOLD)
    text(190, 486, "Cut out the strip below. Place the zero end flush with the open lip.")
    text(78, 469, "Lay it lengthwise on top of the tube, right beside the raised bump. Keep it straight.")
    box(45, 301, 522, 149, PALE, 8)
    text(61, 429, "TOP VIEW", 8, BOLD, GRAY)
    text(551, 429, "Illustration only", 8.5, REG, GRAY, "right")
    # Top view. The schematic is deliberately unnumbered to avoid implying dimensions.
    x0, a, b, x1 = 154, 272, 311, 454
    box(x0, 328, 314, 83, "#DCE7E3")
    for y in (328, 411):
        line(x0, y, 468, y, GRAY, 0.9)
    line(x0, 328, x0, 411, INK, 2.2)
    text(139, 377, "Open lip", 10, BOLD, INK, "right")
    line(109, 368, x0, 368, GRAY, 0.8)
    circle(x0, 368, 2.5, INK)
    box(a, 367, b-a, 21, GREEN, 4)
    text((a+b)/2, 374, "Stud", 9, BOLD, WHITE, "center")
    box(x0, 338, x1-x0, 23, WHITE)
    for i in range(101):
        xp = x0 + i * 2.91
        line(xp, 361, xp, 361-(9 if i%10 == 0 else 5 if i%5 == 0 else 3), GRAY, 0.45)
    text(x0+4, 342, "0", 8, BOLD)
    for pos, label, delta in ((a, "A", -7), (b, "B", 7)):
        line(pos, 348, pos, 393, INK, 0.8, True)
        line(pos, 345, pos, 362, INK, 1.8)
        text(pos+delta, 394, label, 10, BOLD, INK, "center")
    line(480, 369, 540, 369, GRAY, 1)
    for offset in (-4, 4):
        line(534, 369+offset, 540, 369, GRAY, 1)
    text(509, 378, "To blower", 9, BOLD, GRAY, "center")
    text(154, 311, "Zero at the lip", 9, BOLD, GREEN, "center")
    text(292, 311, "Mark both edges", 9, BOLD, GREEN, "center")

    section(266, 3, "Read both marks from zero")
    text(78, 242, "Mark where the bump starts (A) and ends (B) on the paper. Each tick is 1 mm.")
    text(78, 225, "Write down both distances from the lip, or send a photo of the marked strip.")
    for xx, name in [(78, "A   Near edge"), (333, "B   Far edge")]:
        text(xx, 190, name, 11, BOLD)
        line(xx+82, 188, xx+166, 188, INK, 0.8)
        text(xx+173, 190, "mm", 10, REG, GRAY)
    line(45, 161, 567, 161, RULE, 0.7)

    # The left cut and the 0 tick coincide. The right margin protects the 100 label.
    start, top, depth = 156, 113, 16*mm
    end = start + 105*mm
    text(45, 137, "CUT OUT THE STRIP", 9, BOLD, GREEN)
    text(567, 137, "Trim the left end precisely at zero.", 10, REG, GRAY, "right")
    for y in (top, top-depth):
        line(start, y, end, y, INK, 0.6, True)
    line(end, top-depth, end, top, INK, 0.6, True)
    line(start, top-depth-6, start, top+6, INK, 0.75)
    for i in range(101):
        at = start + i * mm
        tick = 14 if i%10 == 0 else 10 if i%5 == 0 else 6
        line(at, top, at, top-tick, INK, 0.75 if i%5 == 0 else 0.45)
        if i%10 == 0:
            text(at if i else at+4, top-24, str(i), 8.5, BOLD, INK, "center")
    text(start+4, top-39, "LIP", 7.5, BOLD, GREEN)
    text(end-6, top-39, "LBX1000     /     MILLIMETERS", 7.5, BOLD, GRAY, "right")
    text(137, 94, "Zero cut", 10, BOLD, INK, "right")
    line(105, 86, 151, 86, GRAY, 0.8)
    for offset in (-3, 3):
        line(146, 86+offset, 151, 86, GRAY, 0.8)
    page.showPage()
    page.save()


if __name__ == "__main__":
    build()
