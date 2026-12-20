#!/usr/bin/env python3
"""Draws banner.svg, the animated banner at the top of our organization page.

Its colours come from the DevSmithLabs logo: green and silver on black.
Run it again after changing anything here:

    python3 profile/make-banner.py path/to/GeistMono[wght].ttf path/to/Geist[wght].ttf

The fonts are Geist and Geist Mono (SIL Open Font License), from Google Fonts.
It needs fontTools and Pillow. The letters are saved as shapes, because GitHub
does not load fonts inside README images.
"""

import math
import sys
from functools import cache
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import ImageFont

HERE = Path(__file__).parent
MONO, SANS = sys.argv[1], sys.argv[2]

BLACK = "#0B0C0B"
GREEN, GREEN_MID, GREEN_DEEP = "#3BDF1A", "#13B318", "#0A8C0D"
SILVER, STEEL, DIM = "#CECED3", "#9FA2A9", "#4A4E55"

W, H = 1280, 440
LOOP = 10  # seconds for one full round of the animation


@cache
def face(weight, path=MONO):
    font = TTFont(path)
    instantiateVariableFont(font, {"wght": weight}, inplace=True)
    return font


def advance(size, weight):
    """Every letter in a monospaced font is this wide."""
    font = face(weight)
    return font["hmtx"]["M"][0] * size / font["head"].unitsPerEm


def shape(words, size, weight, x, baseline):
    """The words as SVG path data."""
    font = face(weight)
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs)
    for i, letter in enumerate(words):
        if letter != " ":
            at = x + i * advance(size, weight)
            glyphs[cmap[ord(letter)]].draw(TransformPen(pen, (scale, 0, 0, -scale, at, baseline)))
    return pen.getCommands()


def text(words, size, weight, x, baseline, fill, extra=""):
    return f'<path fill="{fill}" d="{shape(words, size, weight, x, baseline)}"{extra}/>'


def sans(words, size, weight, x, baseline, fill, tracking=0.0):
    """Words in Geist, spaced with its own kerning. Returns the path and where it ends."""
    font = face(weight, SANS)
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    layout = ImageFont.truetype(SANS, 1000)
    layout.set_variation_by_axes([weight])
    pen = SVGPathPen(glyphs)
    step = tracking * size
    for i, letter in enumerate(words):
        at = x + layout.getlength(words[:i]) * size / 1000 + i * step
        glyphs[cmap[ord(letter)]].draw(TransformPen(pen, (scale, 0, 0, -scale, at, baseline)))
    end = x + layout.getlength(words) * size / 1000 + len(words) * step
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>', end


css = []


def keyframes(name, body):
    css.append(f"@keyframes {name}{{{body}}}")


def anim(name, duration=LOOP, timing="ease-in-out", delay=0.0, more=""):
    return f' style="{more}animation:{name} {duration}s {timing} {delay:.2f}s infinite"'


keyframes("blink", "0%,49%{opacity:1}50%,100%{opacity:0}")
keyframes("wave", "0%,100%{opacity:.25}50%{opacity:1}")


# ---- The tiles. Each draws into a T x T square at (0, 0). ----
T, GAP = 82, 16
MID = T / 2


def outline(colour=DIM):
    return f'<rect x="1" y="1" width="{T - 2}" height="{T - 2}" fill="none" stroke="{colour}" stroke-width="2"/>'


def braces():
    """{ } with a cursor waiting between them."""
    return (
        text("{", 58, 300, 2, 60, SILVER)
        + text("}", 58, 300, 46, 60, SILVER)
        + f'<rect x="36" y="30" width="10" height="24" fill="{GREEN}"{anim("blink", 1.1, "step-end")}/>'
    )


def binary():
    """Ones and zeros, rippling."""
    bits = "1011001110100101101011001"
    out = []
    for i, bit in enumerate(bits):
        row, column = divmod(i, 5)
        colour = GREEN_MID if bit == "1" and (row + column) % 3 == 0 else STEEL
        out.append(
            text(bit, 14, 500, 3 + column * 16, 15 + row * 16, colour, anim("wave", LOOP / 2, delay=(row + column) * 0.12))
        )
    return "".join(out)


def git_graph():
    """A branch that splits off and merges back."""
    out = [
        f'<path d="M22 0V82" stroke="{STEEL}" stroke-width="3"/>',
        f'<path d="M22 18C22 32 58 26 58 41C58 56 22 50 22 64" fill="none" stroke="{GREEN_MID}" stroke-width="3"/>',
    ]
    for i, (x, y, colour) in enumerate([(22, 10, STEEL), (58, 41, GREEN), (22, 41, STEEL), (22, 72, GREEN)]):
        keyframes(f"commit{i}", f"0%,{i * 20}%{{r:6}}{i * 20 + 5}%{{r:9}}{i * 20 + 12}%,100%{{r:6}}")
        out.append(
            f'<circle cx="{x}" cy="{y}" r="6" fill="{BLACK}" stroke="{colour}" stroke-width="3"'
            f'{anim(f"commit{i}", LOOP / 2)}/>'
        )
    return "".join(out)


def spinner():
    keyframes("spin", "to{transform:rotate(360deg)}")
    r = MID - 4
    c = 2 * math.pi * r
    return (
        f'<circle cx="{MID}" cy="{MID}" r="{r}" fill="none" stroke="{DIM}" stroke-width="3"/>'
        f'<circle cx="{MID}" cy="{MID}" r="{r}" fill="none" stroke="{SILVER}" stroke-width="3" '
        f'stroke-dasharray="{c * 0.3:.1f} {c:.1f}"'
        f'{anim("spin", 1.6, "linear", more=f"transform-origin:{MID}px {MID}px;")}/>'
    )


def tag():
    w = advance(30, 700) * 3
    return outline() + text("</>", 30, 700, MID - w / 2, 52, SILVER)


def passed():
    """A test passing: the tick draws itself."""
    keyframes("tick", "0%,15%{stroke-dashoffset:60}30%,90%{stroke-dashoffset:0}100%{stroke-dashoffset:60}")
    return (
        f'<circle cx="{MID}" cy="{MID}" r="{MID}" fill="{GREEN_MID}"/>'
        f'<path d="M24 43L36 55L59 30" fill="none" stroke="{BLACK}" stroke-width="8" '
        f'stroke-dasharray="60"{anim("tick")}/>'
    )


def code_lines():
    """Lines of code being typed, then cleared."""
    lines = [(0, 44), (10, 52), (20, 30), (10, 40), (0, 18), (0, 56)]
    out = []
    for i, (indent, w) in enumerate(lines):
        name = f"type{i}"
        start = 4 + i * 6
        keyframes(
            name,
            f"0%,{start}%{{transform:scaleX(0)}}{start + 5}%,88%{{transform:scaleX(1)}}96%,100%{{transform:scaleX(0)}}",
        )
        y = 6 + i * 13
        out.append(f'<rect x="0" y="{y}" width="4" height="5" fill="{DIM}"/>')
        out.append(
            f'<rect x="{12 + indent}" y="{y}" width="{w}" height="5" fill="{GREEN_MID}"'
            f'{anim(name, timing="ease-out", more="transform-box:fill-box;transform-origin:left;")}/>'
        )
    return "".join(out)


def breaks_and_returns():
    """A block that splits and comes back together, like putback."""
    h = MID
    keyframes("whole", "0%,40%{opacity:1}40.1%,71.9%{opacity:0}72%,100%{opacity:1}")
    out = []
    for i, (dx, dy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        name = f"split{i}"
        keyframes(
            name,
            f"0%,40%{{transform:none}}48%,62%{{transform:translate({dx * 9}px,{dy * 9}px)}}72%,100%{{transform:none}}",
        )
        out.append(
            f'<rect x="{(dx + 1) / 2 * h}" y="{(dy + 1) / 2 * h}" width="{h + 0.4}" height="{h + 0.4}" fill="{SILVER}"'
            f'{anim(name, timing="cubic-bezier(.6,0,.2,1)")}/>'
        )
    # One whole block covers the seams between the pieces while they are joined.
    out.append(f'<rect width="{T}" height="{T}" fill="{SILVER}"{anim("whole", timing="step-end")}/>')
    return "".join(out)


def diff():
    """Lines added and removed."""
    rows = [("+", GREEN, 50), ("+", GREEN, 34), ("-", STEEL, 44), ("+", GREEN, 56), ("-", STEEL, 26)]
    out = []
    for i, (sign, colour, w) in enumerate(rows):
        y = 12 + i * 15
        out.append(text(sign, 16, 700, 0, y + 6, colour))
        out.append(f'<rect x="18" y="{y - 3}" width="{w}" height="5" fill="{colour}" opacity=".85"/>')
    return "".join(out)


def build():
    """A progress bar filling up, like a build."""
    keyframes("fill", "0%{transform:scaleX(0)}70%,90%{transform:scaleX(1)}100%{transform:scaleX(0)}")
    stripes = "".join(f'<path d="M{x} 50L{x + 10} 32" stroke="{GREEN_MID}" stroke-width="3"/>' for x in range(-6, 84, 7))
    return (
        text("[", 30, 400, -2, 52, STEEL)
        + text("]", 30, 400, 66, 52, STEEL)
        + f'<clipPath id="bar"><rect x="16" y="32" width="50" height="18"/></clipPath>'
        f'<g clip-path="url(#bar)"><g{anim("fill", timing="ease-out", more="transform-box:fill-box;transform-origin:left;")}>'
        f'<rect x="16" y="32" width="50" height="18" fill="none"/>{stripes}</g></g>'
    )


def hash_sign():
    return f'<path d="{shape("#", 84, 700, -1, 70)}" fill="none" stroke="{SILVER}" stroke-width="1.6"/>'


def hatched_circle(colour, angle, name):
    lines = "".join(f'<rect x="-60" y="{y}" width="200" height="3"/>' for y in range(-60, 150, 9))
    keyframes(name, "to{transform:translateY(9px)}")
    return (
        f'<clipPath id="c{name}"><circle cx="{MID}" cy="{MID}" r="{MID}"/></clipPath>'
        f'<g clip-path="url(#c{name})"><g transform="rotate({angle} {MID} {MID})">'
        f'<g fill="{colour}"{anim(name, 2.4, "linear")}>{lines}</g></g></g>'
    )


def window():
    """A terminal window."""
    dots = "".join(f'<circle cx="{10 + i * 9}" cy="10" r="2.6" fill="{STEEL}"/>' for i in range(3))
    keyframes("line1", "0%,10%{transform:scaleX(0)}20%,90%{transform:scaleX(1)}100%{transform:scaleX(0)}")
    keyframes("line2", "0%,25%{transform:scaleX(0)}35%,90%{transform:scaleX(1)}100%{transform:scaleX(0)}")
    grow = "transform-box:fill-box;transform-origin:left;"
    return (
        outline(STEEL)
        + f'<path d="M1 20H81" stroke="{STEEL}" stroke-width="2"/>{dots}'
        + f'<rect x="10" y="34" width="46" height="5" fill="{GREEN_MID}"{anim("line1", more=grow)}/>'
        + f'<rect x="10" y="48" width="30" height="5" fill="{GREEN_MID}"{anim("line2", more=grow)}/>'
        + f'<rect x="10" y="62" width="9" height="6" fill="{GREEN}"{anim("blink", 1.1, "step-end")}/>'
    )


def disc(colour):
    return f'<circle cx="{MID}" cy="{MID}" r="{MID}" fill="{colour}"/>'


def prompt():
    return (
        outline()
        + f'<path d="M18 30L32 41L18 52" fill="none" stroke="{GREEN}" stroke-width="5"/>'
        + f'<rect x="40" y="47" width="22" height="6" fill="{GREEN}"{anim("blink", 1.1, "step-end")}/>'
    )


def dots(colour, n, radius):
    step = T / n
    return "".join(
        f'<circle cx="{(c + 0.5) * step:.1f}" cy="{(r + 0.5) * step:.1f}" r="{radius}" fill="{colour}"'
        f'{anim("wave", LOOP / 2, delay=(r + c) * 0.12)}/>'
        for r in range(n)
        for c in range(n)
    )


tiles = [
    [braces(), binary(), git_graph(), spinner()],
    [tag(), passed(), code_lines(), breaks_and_returns()],
    [diff(), build(), hash_sign(), hatched_circle(GREEN, 45, "slide")],
    [window(), disc(GREEN), prompt(), dots(STEEL, 7, 1.6)],
]

grid_size = 4 * T + 3 * GAP
grid_x, grid_y = W - 72 - grid_size, (H - grid_size) / 2
grid = "".join(
    f'<g transform="translate({grid_x + c * (T + GAP)} {grid_y + r * (T + GAP)})">{tile}</g>'
    for r, row in enumerate(tiles)
    for c, tile in enumerate(row)
)

# ---- The words ----
left, size, line = 70, 96, 102
headline = ""
for i, word in enumerate(["Forged", "Tested", "Open"]):
    baseline = 118 + i * line
    path, end = sans(word, size, 700, left, baseline, GREEN, tracking=-0.02)
    dot, end = sans(".", size, 700, end, baseline, SILVER, tracking=-0.02)
    headline += path + dot
# A cursor after the last word, as if it was just typed.
headline += (
    f'<rect x="{end + 14:.1f}" y="{baseline - 70}" width="34" height="70" '
    f'fill="{GREEN}"{anim("blink", 1.1, "step-end")}/>'
)
sub = text("// DevSmithLabs makes small, careful tools for developers.", 17, 400, left, 376, SILVER)
sub += text("// Open source, and built in public.", 17, 400, left, 402, STEEL)

style = "".join(css) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">'
    '<title id="t">DevSmithLabs</title>'
    '<desc id="d">Forged. Tested. Open. DevSmithLabs makes small, careful tools for developers. '
    "Open source, and built in public.</desc>"
    f"<style>{style}</style>"
    f'<rect width="{W}" height="{H}" fill="{BLACK}"/>'
    f"{headline}{sub}{grid}</svg>\n"
)
(HERE / "banner.svg").write_text(svg)
print(f"banner.svg: {len(svg) // 1024} KiB")
