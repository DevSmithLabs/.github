#!/usr/bin/env python3
"""Draws banner.svg, the animated banner at the top of our organization page.

Its colours come from the DevSmithLabs logo: green and silver on black.
Run it again after changing anything here:

    python3 profile/make-banner.py path/to/SpaceGrotesk[wght].ttf

The font is Space Grotesk (SIL Open Font License), from Google Fonts.
It needs fontTools and Pillow. The letters are saved as shapes, because
GitHub does not load fonts inside README images.
"""

import math
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import ImageFont

HERE = Path(__file__).parent
FONT = sys.argv[1]

BLACK = "#0B0C0B"
GREEN, GREEN_MID, GREEN_DEEP = "#3BDF1A", "#13B318", "#0A8C0D"
SILVER, STEEL, DIM = "#CECED3", "#9FA2A9", "#4A4E55"

W, H = 1280, 440
LOOP = 10  # seconds for one full round of the animation


def text(words, size, weight, x, baseline, fill):
    """The words as one SVG path, spaced with the font's own kerning."""
    font = TTFont(FONT)
    instantiateVariableFont(font, {"wght": weight}, inplace=True)
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    layout = ImageFont.truetype(FONT, 1000)
    layout.set_variation_by_axes([weight])
    pen = SVGPathPen(glyphs)
    for i, letter in enumerate(words):
        if letter == " ":
            continue
        # Where this letter starts, after kerning with the ones before it.
        at = x + layout.getlength(words[:i]) * size / 1000
        glyphs[cmap[ord(letter)]].draw(TransformPen(pen, (scale, 0, 0, -scale, at, baseline)))
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


def width(words, size, weight):
    layout = ImageFont.truetype(FONT, 1000)
    layout.set_variation_by_axes([weight])
    return layout.getlength(words) * size / 1000


css = []


def keyframes(name, body):
    css.append(f"@keyframes {name}{{{body}}}")


# ---- The tiles. Each draws into a T x T square at (0, 0). ----
T, GAP = 82, 16


def hatched_circle(colour, angle, name):
    r = T / 2
    lines = "".join(f'<rect x="-60" y="{y}" width="200" height="3"/>' for y in range(-60, 150, 9))
    keyframes(name, "to{transform:translateY(9px)}")
    return (
        f'<clipPath id="c{name}"><circle cx="{r}" cy="{r}" r="{r}"/></clipPath>'
        f'<g clip-path="url(#c{name})"><g transform="rotate({angle} {r} {r})">'
        f'<g fill="{colour}" style="animation:{name} 2.4s linear infinite">{lines}</g></g></g>'
    )


def dots(colour, n, radius, wave=None):
    step = T / n
    out = []
    for row in range(n):
        for column in range(n):
            style = ""
            if wave:
                style = f' style="animation:{wave} {LOOP / 2}s ease-in-out {(row + column) * 0.12:.2f}s infinite"'
            out.append(
                f'<circle cx="{(column + 0.5) * step:.1f}" cy="{(row + 0.5) * step:.1f}" r="{radius}" fill="{colour}"{style}/>'
            )
    return "".join(out)


def ring(colour, draw=False):
    r = T / 2 - 1.5
    if not draw:
        return f'<circle cx="{T / 2}" cy="{T / 2}" r="{r}" fill="none" stroke="{colour}" stroke-width="2"/>'
    c = 2 * math.pi * r
    keyframes(
        "draw",
        f"0%{{stroke-dashoffset:{c:.1f}}}30%,85%{{stroke-dashoffset:0;opacity:1}}100%{{stroke-dashoffset:0;opacity:0}}",
    )
    return (
        f'<circle cx="{T / 2}" cy="{T / 2}" r="{r}" fill="none" stroke="{colour}" stroke-width="2" '
        f'stroke-dasharray="{c:.1f}" transform="rotate(-90 {T / 2} {T / 2})" '
        f'style="animation:draw {LOOP}s ease-in-out infinite"/>'
    )


def box(colour):
    return f'<rect x="1" y="1" width="{T - 2}" height="{T - 2}" fill="none" stroke="{colour}" stroke-width="2"/>'


def disc(colour):
    return f'<circle cx="{T / 2}" cy="{T / 2}" r="{T / 2}" fill="{colour}"/>'


def code_lines():
    """Lines of code being typed, then cleared."""
    widths = [70, 48, 58, 30, 64, 40]
    out = []
    for i, w in enumerate(widths):
        name = f"type{i}"
        start = 4 + i * 6
        keyframes(
            name,
            f"0%,{start}%{{transform:scaleX(0)}}{start + 5}%,88%{{transform:scaleX(1)}}96%,100%{{transform:scaleX(0)}}",
        )
        out.append(
            f'<rect x="{6 if i % 3 else 0}" y="{4 + i * 13}" width="{w}" height="5" fill="{GREEN_MID}" '
            f'style="transform-box:fill-box;transform-origin:left;animation:{name} {LOOP}s ease-out infinite"/>'
        )
    return "".join(out)


def breaks_and_returns():
    """A block that splits and comes back together, like putback."""
    h = T / 2
    # One whole block covers the seams between the pieces while they are joined.
    keyframes("whole", "0%,40%{opacity:1}40.1%,71.9%{opacity:0}72%,100%{opacity:1}")
    out = []
    for i, (dx, dy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        name = f"split{i}"
        keyframes(
            name,
            f"0%,40%{{transform:none}}48%,62%{{transform:translate({dx * 9}px,{dy * 9}px)}}72%,100%{{transform:none}}",
        )
        out.append(
            f'<rect x="{(dx + 1) / 2 * h}" y="{(dy + 1) / 2 * h}" width="{h + 0.4}" height="{h + 0.4}" fill="{SILVER}" '
            f'style="animation:{name} {LOOP}s cubic-bezier(.6,0,.2,1) infinite"/>'
        )
    out.append(f'<rect width="{T}" height="{T}" fill="{SILVER}" style="animation:whole {LOOP}s step-end infinite"/>')
    return "".join(out)


def lens(colour):
    """A circle drawn from stacked lines."""
    r = T / 2
    out = []
    for i in range(9):
        y = 6 + i * 8.6
        half = math.sqrt(max(r * r - (y - r) ** 2, 0))
        out.append(f'<rect x="{r - half:.1f}" y="{y - 1.5:.1f}" width="{2 * half:.1f}" height="3" fill="{colour}"/>')
    return "".join(out)


def prompt():
    """A terminal prompt with a blinking cursor."""
    keyframes("blink", "0%,49%{opacity:1}50%,100%{opacity:0}")
    return (
        box(DIM)
        + f'<path d="M18 30L32 41L18 52" fill="none" stroke="{GREEN}" stroke-width="5"/>'
        + f'<rect x="40" y="47" width="22" height="6" fill="{GREEN}" style="animation:blink 1.1s step-end infinite"/>'
    )


keyframes("wave", "0%,100%{opacity:.25}50%{opacity:1}")

tiles = [
    [hatched_circle(GREEN_MID, -45, "slideA"), dots(STEEL, 6, 2.2, "wave"), dots(GREEN_DEEP, 9, 1.8), ring(SILVER, draw=True)],
    [box(STEEL), disc(GREEN_MID), code_lines(), breaks_and_returns()],
    [dots(GREEN_MID, 5, 2.2), ring(STEEL), hatched_circle(DIM, 45, "slideB"), hatched_circle(GREEN, 45, "slideC")],
    [lens(GREEN_DEEP), disc(GREEN), prompt(), dots(STEEL, 7, 1.6, "wave")],
]

grid_size = 4 * T + 3 * GAP
grid_x, grid_y = W - 72 - grid_size, (H - grid_size) / 2
grid = "".join(
    f'<g transform="translate({grid_x + c * (T + GAP)} {grid_y + r * (T + GAP)})">{tile}</g>'
    for r, row in enumerate(tiles)
    for c, tile in enumerate(row)
)

# ---- The words ----
left = 72
headline = ""
size, line = 96, 98
for i, word in enumerate(["Forged", "Tested", "Open"]):
    baseline = 122 + i * line
    headline += text(word, size, 700, left, baseline, GREEN)
    headline += text(".", size, 700, left + width(word, size, 700), baseline, SILVER)
sub = text("DevSmithLabs makes small, careful tools for developers.", 19, 400, left, 382, SILVER)
sub += text("Open source, and built in public.", 19, 400, left, 408, STEEL)

style = (
    "".join(css)
    + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)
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
