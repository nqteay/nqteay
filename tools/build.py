#!/usr/bin/env python3
"""Draws the pictures in Nate's GitHub profile README.

    python3 tools/build.py        writes assets/board.svg and assets/card.svg
    python3 -m unittest discover -s tools -v

Everything is drawn with the 5x7 pixel font and the colors of Nate's reaching-panels mod
(hooks/pixel.ts and hooks/palette.ts). Python 3.9 standard library only.

GitHub shows README images with <img>, so an SVG here may use CSS animation but no scripts, links
or web fonts. Nothing may blink: the only motion is the ticker tape, one LED column per step.
"""
from __future__ import annotations

import os
from typing import Dict, List, Tuple, Union
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# reaching-panels palette (hooks/palette.ts)
VOID = "#000000"
PANEL_HIGH = "#0e0e0e"
EDGE_DIM = "#1a1a1a"
EDGE = "#2a2a2a"
INK = "#f4f4f4"
DIM = "#9a9a9a"
FAINT = "#4a4a4a"
GREEN = "#7fbf8e"
RED = "#e0675e"

UNLIT = "#111111"  # an LED that's off: just above black

# Rows top to bottom, "1" = lit. Letters, digits and marks from reaching-panels hooks/pixel.ts; space and
# the two arrows are added here.
GLYPHS: Dict[str, str] = {
    "A": "01110/10001/10001/11111/10001/10001/10001",
    "B": "11110/10001/10001/11110/10001/10001/11110",
    "C": "01110/10001/10000/10000/10000/10001/01110",
    "D": "11110/10001/10001/10001/10001/10001/11110",
    "E": "11111/10000/10000/11110/10000/10000/11111",
    "F": "11111/10000/10000/11110/10000/10000/10000",
    "G": "01110/10001/10000/10111/10001/10001/01111",
    "H": "10001/10001/10001/11111/10001/10001/10001",
    "I": "01110/00100/00100/00100/00100/00100/01110",
    "J": "00111/00010/00010/00010/00010/10010/01100",
    "K": "10001/10010/10100/11000/10100/10010/10001",
    "L": "10000/10000/10000/10000/10000/10000/11111",
    "M": "10001/11011/10101/10101/10001/10001/10001",
    "N": "10001/11001/10101/10011/10001/10001/10001",
    "O": "01110/10001/10001/10001/10001/10001/01110",
    "P": "11110/10001/10001/11110/10000/10000/10000",
    "Q": "01110/10001/10001/10001/10101/10010/01101",
    "R": "11110/10001/10001/11110/10100/10010/10001",
    "S": "01111/10000/10000/01110/00001/00001/11110",
    "T": "11111/00100/00100/00100/00100/00100/00100",
    "U": "10001/10001/10001/10001/10001/10001/01110",
    "V": "10001/10001/10001/10001/10001/01010/00100",
    "W": "10001/10001/10001/10101/10101/10101/01010",
    "X": "10001/10001/01010/00100/01010/10001/10001",
    "Y": "10001/10001/01010/00100/00100/00100/00100",
    "Z": "11111/00001/00010/00100/01000/10000/11111",
    "0": "01110/10001/10011/10101/11001/10001/01110",
    "1": "00100/01100/00100/00100/00100/00100/01110",
    "2": "01110/10001/00001/00010/00100/01000/11111",
    "3": "11110/00001/00001/01110/00001/00001/11110",
    "4": "00010/00110/01010/10010/11111/00010/00010",
    "5": "11111/10000/11110/00001/00001/10001/01110",
    "6": "00110/01000/10000/11110/10001/10001/01110",
    "7": "11111/00001/00010/00100/01000/01000/01000",
    "8": "01110/10001/10001/01110/10001/10001/01110",
    "9": "01110/10001/10001/01111/00001/00010/01100",
    ":": "00000/00100/00100/00000/00100/00100/00000",
    "%": "11001/11010/00010/00100/01000/01011/10011",
    "$": "00100/01111/10100/01110/00101/11110/00100",
    ".": "00000/00000/00000/00000/00000/01100/01100",
    "-": "00000/00000/00000/11111/00000/00000/00000",
    "/": "00001/00010/00010/00100/01000/01000/10000",
    ">": "01000/00100/00010/00001/00010/00100/01000",
    "+": "00000/00100/00100/11111/00100/00100/00000",
    "_": "00000/00000/00000/00000/00000/00000/11111",
    "~": "00000/00000/01000/10101/00010/00000/00000",
    "#": "01010/01010/11111/01010/11111/01010/01010",
    "!": "00100/00100/00100/00100/00100/00000/00100",
    "@": "01110/10001/10111/10101/10111/10000/01111",
    "·": "00000/00000/00000/00100/00000/00000/00000",
    " ": "000/000/000/000/000/000/000",
    "▲": "000000000/000010000/000111000/001111100/011111110/111111111/000000000",
    "▼": "000000000/111111111/011111110/001111100/000111000/000010000/000000000",
}

DOT_R = 0.36  # an LED's radius, as a share of the dot pitch

Fills = Union[str, Dict[int, str]]
Runs = List[Tuple[str, str]]


def fmt(value: float) -> str:
    """A number for an SVG attribute: at most 3 decimals, no trailing zeros."""
    text = ("%.3f" % value).rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def glyph_rows(ch: str) -> List[str]:
    return GLYPHS[ch].split("/")


def glyph_width(ch: str) -> int:
    return len(glyph_rows(ch)[0])


def text_cols(text: str) -> int:
    """Columns a text takes: its glyphs, plus one blank column between neighbours (none after the last)."""
    if not text:
        return 0
    return sum(glyph_width(ch) for ch in text) + len(text) - 1


def gid(ch: str) -> str:
    return "g%x" % ord(ch)


def glyph_defs(chars: str, shape: str) -> str:
    """One element per lit glyph in `chars`, drawn in a 1-unit grid: round LEDs ("dot") or pixels ("square").
    Glyphs carry no fill, so each <use> colours its own."""
    out = []
    for ch in sorted(set(chars)):
        rows = glyph_rows(ch)
        cells = [(c, r) for r, row in enumerate(rows) for c, bit in enumerate(row) if bit == "1"]
        if not cells:
            continue
        if shape == "dot":
            dots = "".join('<circle cx="%s" cy="%s" r="%s"/>' % (fmt(c + 0.5), fmt(r + 0.5), fmt(DOT_R)) for c, r in cells)
            out.append('<g id="%s">%s</g>' % (gid(ch), dots))
        elif shape == "square":
            out.append('<path id="%s" d="%s"/>' % (gid(ch), square_path(rows)))
        else:
            raise ValueError("shape must be 'dot' or 'square', not %r" % shape)
    return "".join(out)


def square_path(rows: List[str]) -> str:
    """A glyph's lit squares as one path, each row's runs merged into one rectangle (as in pixel.ts)."""
    path = ""
    for line, row in enumerate(rows):
        column = 0
        while column < len(row):
            if row[column] != "1":
                column += 1
                continue
            end = column
            while end < len(row) and row[end] == "1":
                end += 1
            path += "M%d %dh%dv1h-%dz" % (column, line, end - column, end - column)
            column = end
    return path


def led_text(text: str, x: float, y: float, pitch: float, fills: Fills) -> str:
    """`text` as <use> elements, top-left at (x, y), one glyph cell = `pitch` units.
    `fills` is one colour for all, or {character index: colour} (anything missing is INK)."""
    out = []
    column = 0
    for index, ch in enumerate(text):
        if "1" in GLYPHS[ch]:
            colour = fills if isinstance(fills, str) else fills.get(index, INK)
            out.append('<use href="#%s" transform="translate(%s %s) scale(%s)" fill="%s"/>'
                       % (gid(ch), fmt(x + column * pitch), fmt(y), fmt(pitch), colour))
        column += glyph_width(ch) + 1
    return "".join(out)


def runs_text(runs: Runs) -> Tuple[str, Dict[int, str]]:
    """Joins (text, colour) runs into one text and the {index: colour} map led_text takes."""
    text, fills = "", {}
    for part, colour in runs:
        for offset in range(len(part)):
            fills[len(text) + offset] = colour
        text += part
    return text, fills


# ---------------------------------------------------------------------------------------------------------
# The board: $NATEAY ▲ on an LED ticker board, with a tape crawling under it.

BOARD_W, BOARD_H = 1200, 400
NAME_TEXT = "$NATEAY"
NAME_MARK = "▲"
NAME_PITCH = 16
TAPE_PITCH = 6
TAPE_SPEED = 9  # LED columns per second

_SEP = ("  ·  ", FAINT)
TAPE_RUNS: Runs = []
for _item in (
    [("NQ ", INK), ("▲", GREEN)],
    [("PINE V6", DIM)],
    [("ES ", INK), ("▼", RED)],
    [("GIT PUSH", DIM)],
    [("$ANT ", INK), ("▲", GREEN)],
    [("CLAUDE CODE", DIM)],
    [("QQQ ", INK), ("▲", GREEN)],
    [("TRADINGVIEW", DIM)],
    [("SPY ", INK), ("▼", RED)],
):
    TAPE_RUNS += _item + [_SEP]
TAPE_TEXT, TAPE_FILLS = runs_text(TAPE_RUNS)


def tape_words() -> str:
    """The tape as plain words for labels and alt text: "NQ ▲ · PINE V6 · …", with no trailing separator."""
    return " ".join(TAPE_TEXT.split()).rstrip(" ·")


def board_svg() -> str:
    W, H = BOARD_W, BOARD_H

    # Main display: a grid of unlit LEDs with the name lit in the middle.
    p = NAME_PITCH
    grid_cols, grid_rows = 73, 15
    gx, gy = (W - grid_cols * p) / 2, 16
    mark_gap = 3  # blank columns between the name and its arrow
    name_cols = text_cols(NAME_TEXT) + mark_gap + text_cols(NAME_MARK)
    name_x = gx + (grid_cols - name_cols) // 2 * p
    name_y = gy + (grid_rows - 7) // 2 * p
    name_uses = (led_text(NAME_TEXT, name_x, name_y, p, {0: GREEN})
                 + led_text(NAME_MARK, name_x + (text_cols(NAME_TEXT) + mark_gap) * p, name_y, p, GREEN))

    # Tape: its own finer grid; two copies of the text crawl left one LED column per step.
    t = TAPE_PITCH
    tape_cols, tape_rows = (W - 32) // t, 9
    tx = (W - tape_cols * t) / 2
    ty = gy + grid_rows * p + (H - 16 - gy - grid_rows * p - tape_rows * t) / 2
    loop_cols = text_cols(TAPE_TEXT) + 1  # + the letter gap after the last glyph, as at every other join
    period = loop_cols * t
    seconds = loop_cols / TAPE_SPEED
    tape_uses = led_text(TAPE_TEXT, tx, ty + t, t, TAPE_FILLS)

    lit = NAME_TEXT + NAME_MARK + TAPE_TEXT
    label = "$NATEAY ▲ on a black LED ticker board, over a tape: " + tape_words()
    return "".join([
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">'
        % (W, H, W, H, escape(label, {'"': "&quot;"})),
        "<title>%s</title>" % escape(label),
        "<style>",
        ".crawl{animation:crawl %ss steps(%d) infinite}" % (fmt(seconds), loop_cols),
        "@keyframes crawl{to{transform:translateX(-%spx)}}" % fmt(period),
        "@media (prefers-reduced-motion:reduce){.crawl{animation:none}}",
        "</style>",
        "<defs>",
        glyph_defs(lit, "dot"),
        '<pattern id="name-grid" x="%s" y="%s" width="%s" height="%s" patternUnits="userSpaceOnUse">'
        '<circle cx="%s" cy="%s" r="%s" fill="%s"/></pattern>'
        % (fmt(gx), fmt(gy), p, p, fmt(p / 2), fmt(p / 2), fmt(DOT_R * p), UNLIT),
        '<pattern id="tape-grid" x="%s" y="%s" width="%s" height="%s" patternUnits="userSpaceOnUse">'
        '<circle cx="%s" cy="%s" r="%s" fill="%s"/></pattern>'
        % (fmt(tx), fmt(ty), t, t, fmt(t / 2), fmt(t / 2), fmt(DOT_R * t), UNLIT),
        '<filter id="glow" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur stdDeviation="7"/></filter>',
        '<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="%s" y1="0" x2="%s" y2="0">'
        % (fmt(tx), fmt(tx + tape_cols * t)),
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".07" stop-color="#fff"/>'
        '<stop offset=".93" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>',
        "</linearGradient>",
        '<mask id="tape-mask" maskUnits="userSpaceOnUse" x="%s" y="%s" width="%s" height="%s">'
        '<rect x="%s" y="%s" width="%s" height="%s" fill="url(#fade)"/></mask>'
        % ((fmt(tx), fmt(ty), tape_cols * t, tape_rows * t) * 2),
        "</defs>",
        '<rect x="0.5" y="0.5" width="%d" height="%d" rx="16" fill="%s" stroke="%s"/>' % (W - 1, H - 1, VOID, EDGE_DIM),
        '<rect x="%s" y="%s" width="%d" height="%d" fill="url(#name-grid)"/>' % (fmt(gx), fmt(gy), grid_cols * p, grid_rows * p),
        '<g filter="url(#glow)" opacity="0.55">%s</g>' % name_uses,
        "<g>%s</g>" % name_uses,
        '<rect x="%s" y="%s" width="%d" height="%d" fill="url(#tape-grid)"/>' % (fmt(tx), fmt(ty), tape_cols * t, tape_rows * t),
        '<g mask="url(#tape-mask)"><g class="crawl">',
        '<g id="tape">%s</g>' % tape_uses,
        '<use id="tape-copy" href="#tape" x="%s"/>' % fmt(period),
        "</g></g>",
        "</svg>",
    ])


# ---------------------------------------------------------------------------------------------------------
# The card: a terminal window. `$ whoami`, then `$ watchlist` with Nate's projects as tickers.

CARD_W = 1200
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
TITLE = "Technical Multi-Asset Analyst, Options & Futures Trader. Since 2021."  # Nate's title, his words (2026-12-10)
BIO = "builds his own trading tools with Claude Code"
HANDLES = "@NATEAY · @NQTEAY"  # the same pair as the panels watermark

# (symbol, repository, LAST = its version, public?, what it is). Only public ones may ever be linked.
PROJECTS: List[Tuple[str, str, str, bool, str]] = [
    ("RPNL", "reaching-panels", "v0.2.0", True, "live pixel panels for Claude Code"),
    ("NQTY", "nqteay", "—", True, "this page: the $NATEAY board"),
    ("COPY", "tradovate-copier", "v0.6.1", False, "trade copier for Tradovate"),
    ("CHKL", "setup-checklist", "pine v6", False, "scores setups on TradingView"),
    ("NTAB", "nateay-tab", "v11.11.0", False, "NATEAY, my AltTab window switcher"),
    ("MODS", "my-mods", "—", False, "my Claude Code mods and tools"),
]
COLUMNS = (48, 152, 432, 612)  # SYM, NAME, LAST, ABOUT: fixed x, whatever monospace font the visitor has
STATUS_X = 588


def text_el(x: float, y: float, content: str, size: int = 24, fill: str = INK, extra: str = "") -> str:
    """One line of monospace text. `content` is inserted as is: escape it first if it isn't markup."""
    return '<text x="%s" y="%s" font-size="%d" fill="%s"%s>%s</text>' % (fmt(x), fmt(y), size, fill, extra, content)


def prompt(x: float, y: float, command: str) -> str:
    return text_el(x, y, '<tspan fill="%s">$</tspan> %s' % (GREEN, escape(command)))


def status_dot(cx: float, cy: float, public: bool, r: float = 7) -> str:
    if public:
        return '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (fmt(cx), fmt(cy), fmt(r), GREEN)
    return '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="2"/>' % (fmt(cx), fmt(cy), fmt(r - 1), FAINT)


def card_svg() -> str:
    W = CARD_W
    left, right = 48, W - 48
    whoami = [("nateay", INK), (TITLE, INK), (BIO, DIM)]  # what `$ whoami` prints, one line each
    y_whoami = 112
    y_watch = y_whoami + 40 * len(whoami) + 72
    y_head = y_watch + 48
    row_ys = [y_head + 56 + 44 * i for i in range(len(PROJECTS))]
    y_prompt = row_ys[-1] + 72
    H = y_prompt + 48

    head = "".join(text_el(x, y_head, word, 16, FAINT, ' letter-spacing="2"')
                   for x, word in zip(COLUMNS, ("SYM", "NAME", "LAST", "ABOUT")))
    rows = []
    for y, (symbol, name, last, public, about) in zip(row_ys, PROJECTS):
        cells = zip(COLUMNS, (symbol, name, last, about), (INK, INK, INK if last.startswith("v") else DIM, DIM))
        rows.append('<g class="row">%s%s</g>' % (
            "".join(text_el(x, y, escape(word), 24, colour) for x, word, colour in cells),
            status_dot(STATUS_X, y - 8, public)))

    pitch = 3
    handles_x = right - text_cols(HANDLES) * pitch
    label = ("$ whoami: nateay. %s %s. $ watchlist: %s." % (TITLE, BIO[0].upper() + BIO[1:], "; ".join(
        "%s %s %s (%s), %s" % (s, n, l, "public" if p else "private", a) for s, n, l, p, a in PROJECTS))
        + " " + HANDLES)
    return "".join([
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">'
        % (W, H, W, H, escape(label, {'"': "&quot;"})),
        "<title>%s</title>" % escape(label),
        "<defs>%s</defs>" % glyph_defs(HANDLES, "square"),
        '<rect x="0.5" y="0.5" width="%d" height="%d" rx="16" fill="%s" stroke="%s"/>' % (W - 1, H - 1, VOID, EDGE_DIM),
        '<g font-family="%s">' % MONO,
        # window bar
        "".join('<circle cx="%d" cy="28" r="6.5" fill="%s"/>' % (x, EDGE) for x in (32, 54, 76)),
        text_el(W / 2, 35, "nateay — zsh", 18, FAINT, ' text-anchor="middle"'),
        '<line x1="1" y1="56" x2="%d" y2="56" stroke="%s"/>' % (W - 1, EDGE_DIM),
        # $ whoami
        prompt(left, y_whoami, "whoami"),
        "".join(text_el(left, y_whoami + 40 * (i + 1), escape(line), 24, colour) for i, (line, colour) in enumerate(whoami)),
        # $ watchlist, with the legend on the right
        prompt(left, y_watch, "watchlist"),
        status_dot(902, y_watch - 7, True, 6), text_el(918, y_watch, "public", 18, FAINT),
        status_dot(1022, y_watch - 7, False, 6), text_el(1038, y_watch, "private", 18, FAINT),
        '<g class="head">%s</g>' % head,
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s"/>' % (left, y_head + 16, right, y_head + 16, EDGE_DIM),
        "".join(rows),
        # a resting prompt (the cursor never blinks) and the handles in the panels' pixel font
        prompt(left, y_prompt, ""),
        '<rect x="78" y="%d" width="14" height="26" fill="%s"/>' % (y_prompt - 21, DIM),
        "</g>",
        '<g id="handles">%s</g>' % led_text(HANDLES, handles_x, y_prompt - 19, pitch, DIM),
        "</svg>",
    ])


def main() -> None:
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    for filename, draw in (("board.svg", board_svg), ("card.svg", card_svg)):
        with open(os.path.join(ROOT, "assets", filename), "w", encoding="utf-8", newline="\n") as f:
            f.write(draw() + "\n")


if __name__ == "__main__":
    main()
