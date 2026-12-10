"""Tests for tools/build.py. Run from the repository root:

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

SVG = "{http://www.w3.org/2000/svg}"
TRANSLATE = re.compile(r"translate\(([-\d.]+) ([-\d.]+)\)")


def style_of(root: ET.Element) -> str:
    return "".join(el.text or "" for el in root.iter(SVG + "style"))


class Glyphs(unittest.TestCase):
    def test_glyphs_are_7_rows_of_equal_width(self):
        for ch, rows in build.GLYPHS.items():
            parts = rows.split("/")
            self.assertEqual(len(parts), 7, repr(ch))
            self.assertEqual(len({len(p) for p in parts}), 1, repr(ch))
            self.assertLessEqual(set(rows), set("01/"), repr(ch))

    def test_text_cols_counts_gaps(self):
        self.assertEqual(build.text_cols("AA"), 11)  # 5 + 1 gap + 5
        self.assertEqual(build.text_cols("A"), 5)
        self.assertEqual(build.text_cols(""), 0)

    def test_every_board_char_has_a_glyph(self):
        for ch in build.NAME_TEXT + build.NAME_MARK + build.TAPE_TEXT:
            self.assertIn(ch, build.GLYPHS, repr(ch))


class Board(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.svg = build.board_svg()
        cls.root = ET.fromstring(cls.svg)

    def test_board_is_valid_svg(self):
        self.assertEqual(self.root.tag, SVG + "svg")
        self.assertTrue(self.root.get("viewBox").startswith("0 0 1200 "))

    def test_tape_loop_is_seamless(self):
        cols = build.text_cols(build.TAPE_TEXT) + 1  # + the letter gap after the last glyph, as at every other join
        period = cols * build.TAPE_PITCH
        style = style_of(self.root)
        distance = float(re.search(r"translateX\(-([\d.]+)px\)", style).group(1))
        steps = int(re.search(r"steps\((\d+)\)", style).group(1))
        copy = self.root.find(".//*[@id='tape-copy']")
        self.assertAlmostEqual(float(copy.get("x")), period)
        self.assertAlmostEqual(distance, period)
        self.assertEqual(steps, cols)  # one LED column per step

    def test_tape_sits_on_the_grid(self):
        grid = self.root.find(".//*[@id='tape-grid']")
        self.assertAlmostEqual(float(grid.get("width")), build.TAPE_PITCH)
        x0, y0 = float(grid.get("x")), float(grid.get("y"))
        uses = self.root.find(".//*[@id='tape']").findall(SVG + "use")
        self.assertGreater(len(uses), 20)
        for use in uses:
            x, y = (float(v) for v in TRANSLATE.search(use.get("transform")).groups())
            self.assertAlmostEqual(((x - x0) / build.TAPE_PITCH) % 1, 0, places=6)
            self.assertAlmostEqual(((y - y0) / build.TAPE_PITCH) % 1, 0, places=6)

    def test_board_motion_rules(self):
        style = style_of(self.root)
        self.assertEqual(style.count("@keyframes"), 1)
        frames = re.search(r"@keyframes\s+[\w-]+\s*\{(.*?\})\s*\}", style, re.S).group(1)
        self.assertIn("translateX", frames)
        for banned in ("opacity", "scale", "visibility", "fill"):
            self.assertNotIn(banned, frames)
        self.assertIn("prefers-reduced-motion", style)
        self.assertNotIn("<animate", self.svg)  # no SMIL animation either

    def test_no_external_resources(self):
        assert_self_contained(self, self.svg)


def assert_self_contained(case: unittest.TestCase, svg: str) -> None:
    """GitHub shows README images with <img>: no scripts, and nothing loaded from elsewhere."""
    case.assertNotIn("<script", svg)
    case.assertNotIn("@import", svg)
    case.assertNotIn("@font-face", svg)
    without_namespaces = re.sub(r'xmlns(:\w+)?="[^"]*"', "", svg)
    case.assertNotIn("http", without_namespaces)


class Card(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.svg = build.card_svg()
        cls.root = ET.fromstring(cls.svg)
        cls.words = ["".join(t.itertext()) for t in cls.root.iter(SVG + "text")]

    def test_card_is_valid_svg(self):
        self.assertEqual(self.root.tag, SVG + "svg")
        self.assertTrue(self.root.get("viewBox").startswith("0 0 1200 "))
        assert_self_contained(self, self.svg)

    def test_card_does_not_move(self):
        self.assertNotIn("@keyframes", self.svg)
        self.assertNotIn("animation", self.svg)
        self.assertNotIn("<animate", self.svg)

    def test_card_lists_projects(self):
        self.assertEqual([p[:4] for p in build.PROJECTS], [
            ("RPNL", "reaching-panels", "v0.2.0", True),
            ("COPY", "tradovate-copier", "v0.6.1", False),
            ("CHKL", "setup-checklist", "pine v6", False),
        ])
        rows = self.root.findall(".//*[@class='row']")
        self.assertEqual(len(rows), len(build.PROJECTS))
        for row, (symbol, name, last, public, about) in zip(rows, build.PROJECTS):
            self.assertEqual(["".join(t.itertext()) for t in row.iter(SVG + "text")], [symbol, name, last, about])
            status = row.find(SVG + "circle")
            if public:
                self.assertEqual(status.get("fill"), build.GREEN)
            else:
                self.assertEqual((status.get("fill"), status.get("stroke")), ("none", build.FAINT))

    def test_card_has_whoami(self):
        for line in ("whoami", "nateay", "trades NQ futures · builds his own trading tools with Claude Code", "watchlist"):
            self.assertIn(line, " ".join(self.words))

    def test_card_has_handles(self):
        handles = self.root.find(".//*[@id='handles']")
        drawn = [use.get("href")[1:] for use in handles.iter(SVG + "use")]
        self.assertEqual(drawn, [build.gid(ch) for ch in "@NATEAY · @NQTEAY" if "1" in build.GLYPHS[ch]])
        for glyph in set(drawn):  # square pixels, like the panels' watermark
            self.assertEqual(self.root.find(".//*[@id='%s']" % glyph).tag, SVG + "path")

    def test_card_columns_use_fixed_x(self):
        head = self.root.find(".//*[@class='head']")
        head_x = [t.get("x") for t in head.iter(SVG + "text")]
        self.assertEqual(len(set(head_x)), len(head_x))  # one x per column
        for row in self.root.findall(".//*[@class='row']"):
            self.assertEqual([t.get("x") for t in row.iter(SVG + "text")], head_x)
        for words in self.words:
            self.assertNotIn("  ", words)  # no runs of spaces used as padding
        self.assertNotIn("xml:space", self.svg)


if __name__ == "__main__":
    unittest.main()
