#!/usr/bin/env python3
"""Draws electronics/wiring_proposed.svg.   python3 electronics/wiring_diagram.py"""
import pathlib

P, N, Y, T, NEW = "#c0392b", "#222", "#1f6fb2", "#7d3c98", "#fff3c4"
W, H = 1300, 960
o = []
a = o.append


def line(pts, c, w=3, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    a(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round"{d}/>')


def dot(x, y, c):
    a(f'<circle cx="{x}" cy="{y}" r="5" fill="{c}"/>')


def box(x, y, w, h, fill="#f4f4f4", dash=None, stroke="#222", sw=1.5):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def text(x, y, s, anchor="start", bold=False, fill="#111", size=13):
    b = ' font-weight="bold"' if bold else ""
    a(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{fill}" font-size="{size}"{b}>{s}</text>')


a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif" font-size="13">')
a(f'<rect width="{W}" height="{H}" fill="#fff"/>')
text(30, 40, "Pan/tilt mount wiring, proposed", bold=True, size=22)
text(30, 62, "Yellow parts are new compared with the board as built (electronics/WIRING.md).", fill="#555")

# enclosure and board outlines (behind everything)
box(200, 130, 1075, 670, "#fbfbfb", "10 6", "#888", 2)
text(214, 152, "3D-printed enclosure, screwed lid, vents over the buck", bold=True, fill="#555")
box(620, 180, 630, 600, "#eef6ee", None, "#4a8a4a")
text(650, 200, "Solderable breadboard PCB on 4 standoffs", bold=True, fill="#2f6b2f")
for x, y in ((632, 192), (1238, 192), (632, 768), (1238, 768)):
    a(f'<circle cx="{x}" cy="{y}" r="6" fill="#fff" stroke="#4a8a4a" stroke-width="1.5"/>')
for x in (930, 1100):
    box(x - 35, 340, 90, 245, NEW, "6 4", "#999")

# supply
box(30, 290, 140, 120)
text(100, 340, "Lynxmotion", "middle", True); text(100, 358, "BX-1206000", "middle"); text(100, 376, "12 V 6 A adapter", "middle")
line([(170, 320), (240, 320)], P); line([(290, 320), (320, 320)], P); line([(170, 380), (320, 380)], N)
box(191, 308, 18, 84, "#f7d774"); text(214, 412, "XT60"); text(214, 428, "panel socket", fill="#555")
box(240, 310, 50, 20, NEW); text(265, 302, "switch", "middle")
box(320, 290, 150, 120)
text(395, 344, "Buck-boost, 5 A", "middle", True); text(395, 362, "set to 6.0 V", "middle"); text(395, 398, "on standoffs", "middle", fill="#555", size=11)
text(328, 324, "IN+", size=11); text(328, 384, "IN−", size=11); text(462, 324, "OUT+", "end", size=11); text(462, 384, "OUT−", "end", size=11)
line([(470, 320), (500, 320), (500, 240), (520, 240)], P); line([(590, 240), (632, 240)], P)
box(520, 230, 70, 20, NEW); text(555, 222, "inline blade fuse, 3 A", "middle")
line([(470, 380), (500, 380), (500, 460), (632, 460)], N)

# screw terminal and rails
for y in (240, 460):
    box(632, y - 9, 18, 18, NEW)
    a(f'<circle cx="641" cy="{y}" r="5" fill="#fff" stroke="#222"/>')
text(656, 222, "screw terminal")
line([(650, 240), (1100, 240)], P); line([(650, 460), (1180, 460)], N)
text(850, 230, "+6.0 V rail", fill=P, bold=True); text(754, 480, "GND rail", bold=True)

# capacitors
for x in (730, 820):
    line([(x, 240), (x, 340)], N, 2); line([(x, 360), (x, 460)], N, 2)
    a(f'<rect x="{x - 22}" y="336" width="44" height="28" fill="{NEW}"/>')
    line([(x - 20, 340), (x + 20, 340)], N, 4); line([(x - 20, 360), (x + 20, 360)], N, 4)
    dot(x, 240, P); dot(x, 460, N)
text(700, 348, "1000 µF", "end"); text(700, 364, "16 V", "end", fill="#555", size=11); text(704, 332, "+", fill=P)
text(848, 348, "10 µF"); text(848, 364, "ceramic", fill="#555", size=11)

# servo headers
for x, name, c in ((930, "Yaw header", Y), (1100, "Pitch header", T)):
    line([(x, 240), (x, 361)], P); dot(x, 240, P)
    for y, l, cc in ((370, "V+", P), (460, "GND", N), (550, "SIG", c)):
        a(f'<circle cx="{x}" cy="{y}" r="9" fill="#fff" stroke="{cc}" stroke-width="3"/>')
        text(x + 14, y - 12, l, size=11, fill=cc)
    text(x + 10, 308, name, bold=True); text(x + 10, 324, "1×3 male pins", fill="#555")

# XIAO on sockets
box(654, 574, 182, 172, NEW, None, "#999")
box(660, 580, 170, 160)
text(672, 668, "XIAO", bold=True); text(672, 686, "ESP32C3", bold=True)
text(745, 762, "on two 1×7 female sockets", "middle", fill="#555")
line([(745, 580), (745, 460)], N); dot(745, 460, N); text(745, 598, "GND", "middle", size=11)
box(638, 695, 22, 30, "#ccc"); text(610, 706, "USB-C, reached through", "end"); text(610, 722, "an opening in the wall", "end", fill="#555")
text(822, 644, "D5 / GPIO 7", "end", size=11); text(822, 704, "D3 / GPIO 5", "end", size=11)


def sig(y, xs, xp, c, ry):
    line([(830, y), (855, y)], c); line([(915, y), (xp, y), (xp, ry + 60)], c); line([(xp, ry), (xp, 460)], c)
    box(855, y - 9, 60, 18, NEW); text(885, y - 14, "220 Ω", "middle")
    line([(xs, y), (xs, 559)], c); dot(xs, y, c)
    box(xp - 9, ry, 18, 60, NEW); text(xp + 14, ry + 34, "10 kΩ"); dot(xp, 460, N)


sig(640, 930, 1010, Y, 520); sig(700, 1100, 1180, T, 550)
text(942, 632, "Yaw signal", fill=Y)
text(930, 722, "Pitch on D3, moved from D6 / GPIO 21", fill=T)

# hardware list
box(215, 470, 385, 200, "#fff", None, "#bbb")
for i, n in enumerate(["Hardware",
                       "• Board: generic solderable breadboard PCB",
                       "• XIAO plugs into two 1×7 female sockets",
                       "• Servos plug onto 1×3 male pin headers",
                       "• Power in: 2-pin 5.08 mm screw terminal",
                       "• Fuse: inline mini blade holder, 3 A",
                       "• Board and buck on M3 standoffs",
                       "• Servo plug order is signal / V+ / GND (rail order here)",
                       "• XIAO runs from USB-C; never join +6 V to its 5V pin"]):
    text(229, 494 + i * 20, n, bold=(i == 0))

# outside the enclosure: how a servo connects
text(214, 842, "Each servo, outside the enclosure:", bold=True)
box(470, 825, 110, 26, NEW); text(525, 843, "header in a wall slot", "middle", size=11)
line([(580, 838), (760, 838)], "#666", 4); text(670, 828, "30 cm servo extension lead", "middle", fill="#555")
box(760, 825, 90, 26, "#f7d774"); text(805, 843, "unplug here", "middle", size=11)
line([(850, 838), (980, 838)], "#666", 4); text(915, 828, "servo's own lead", "middle", fill="#555")
box(980, 820, 100, 36); text(1030, 843, "servo", "middle", True)

# legend
box(30, 900, 18, 18, NEW); text(56, 914, "new part")
for x, c, l in ((140, P, "+6 V"), (240, N, "ground"), (360, Y, "yaw signal"), (500, T, "pitch signal")):
    line([(x, 909), (x + 40, 909)], c); text(x + 48, 914, l)
a("</svg>")
pathlib.Path(__file__).with_name("wiring_proposed.svg").write_text("\n".join(o))
