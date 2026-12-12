"""Tests for tools/build.py. Run from the repository root:

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import os
import re
import subprocess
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

    def test_board_label_lists_the_tape(self):
        self.assertEqual(build.tape_words(),
                         "NQ ▲ · PINE V6 · ES ▼ · GIT PUSH · $ANT ▲ · CLAUDE CODE · QQQ ▲ · TRADINGVIEW · SPY ▼")
        self.assertIn(build.tape_words(), self.root.get("aria-label"))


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
        # Every project Nate has (2026-12-11: "update readme with all my project names"), public ones first.
        self.assertEqual([p[:4] for p in build.PROJECTS], [
            ("RPNL", "reaching-panels", "v0.2.0", True),
            ("NQTY", "nqteay", "—", True),
            ("COPY", "tradovate-copier", "v0.6.1", False),
            ("CHKL", "setup-checklist", "pine v6", False),
            ("NTAB", "tab", "v11.11.0", True),
            ("MODS", "my-mods", "—", False),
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
        # Nate's title, in his words (2026-12-10). He is not to be described as an "NQ futures trader".
        for line in ("whoami", "nateay", "Technical Multi-Asset Analyst, Options & Futures Trader. Since 2021.",
                     "builds his own trading tools with Claude Code", "watchlist"):
            self.assertIn(line, self.words if line != "whoami" and line != "watchlist" else " ".join(self.words))
        self.assertNotIn("NQ futures", " ".join(self.words))

    def test_card_has_handles(self):
        handles = self.root.find(".//*[@id='handles']")
        drawn = [use.get("href")[1:] for use in handles.iter(SVG + "use")]
        self.assertEqual(drawn, [build.gid(ch) for ch in "@NATEAY · @NQTEAY" if "1" in build.GLYPHS[ch]])
        for glyph in set(drawn):  # square pixels, like the panels' watermark
            self.assertEqual(self.root.find(".//*[@id='%s']" % glyph).tag, SVG + "path")

    def test_card_columns_fit(self):
        # Most monospace fonts run up to ~0.62em per character: 24px text needs ~15px a character.
        # SYM, NAME and LAST end before the next column (and the status dot); ABOUT ends before the card's margin.
        for symbol, name, last, _, about in build.PROJECTS:
            self.assertLessEqual(len(symbol), 4, symbol)
            self.assertLessEqual(len(name), 17, name)
            self.assertLessEqual(len(last), 8, last)
            self.assertLessEqual(len(about), 35, about)

    def test_card_columns_use_fixed_x(self):
        head = self.root.find(".//*[@class='head']")
        head_x = [t.get("x") for t in head.iter(SVG + "text")]
        self.assertEqual(len(set(head_x)), len(head_x))  # one x per column
        for row in self.root.findall(".//*[@class='row']"):
            self.assertEqual([t.get("x") for t in row.iter(SVG + "text")], head_x)
        for words in self.words:
            self.assertNotIn("  ", words)  # no runs of spaces used as padding
        self.assertNotIn("xml:space", self.svg)


# This repository is Nate's PUBLIC profile. Only these links may appear in the README.
# The account was renamed from Nateay0 to nqteay on 2026-12-10: links to the old profile page no longer work.
ALLOWED_LINKS = {"https://github.com/nqteay?tab=repositories", "https://github.com/nqteay/reaching-panels", "https://github.com/nqteay/tab"}
PRIVATE_REPO_LINK = r"github\.com/(?:Nateay0|nqteay)/(tradovate-copier|setup-checklist|my-mods|nateay-tab|tab-private)"


def public_files():
    """(path, text) for every file a commit would publish: tracked, plus untracked ones that aren't ignored."""
    listing = subprocess.run(["git", "-C", build.ROOT, "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                             capture_output=True, text=True, check=True).stdout
    for path in filter(None, listing.split("\0")):
        full = os.path.join(build.ROOT, path)
        if os.path.isfile(full):
            with open(full, encoding="utf-8", errors="replace") as f:
                yield path, f.read()


class PublicRepo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(build.ROOT, "README.md"), encoding="utf-8") as f:
            cls.readme = f.read()

    def test_readme_images_exist(self):
        sources = re.findall(r'src="([^"]+)"', self.readme)
        self.assertEqual(sources, ["assets/board.svg", "assets/card.svg"])
        for src in sources:
            self.assertTrue(os.path.isfile(os.path.join(build.ROOT, src)), src)

    def test_readme_images_sit_in_paragraphs(self):
        # GitHub treats a line that is only <img ...> as a raw HTML block (no <p>, so no 16px gap under it), but
        # wraps an <a><img></a> line in a <p>. Explicit <p> tags make both behave the same, as in the preview.
        image_lines = [line for line in self.readme.splitlines() if "<img" in line]
        self.assertEqual(len(image_lines), 2)
        for line in image_lines:
            self.assertTrue(line.startswith("<p>") and line.endswith("</p>"), line[:40])

    def test_readme_alt_text_matches_the_pictures(self):
        # The alt text is what screen readers (and anyone whose images don't load) get instead of the pictures.
        board_alt, card_alt = re.findall(r'alt="([^"]*)"', self.readme)
        self.assertIn(build.tape_words(), board_alt)
        for words in (build.TITLE, build.BIO):
            self.assertIn(words.lower(), card_alt.lower())
        for _, name, last, _, _ in build.PROJECTS:
            self.assertIn(name, card_alt)
            if last != "—":  # "—" just means the project has no version
                self.assertIn(last.lower(), card_alt.lower())
        self.assertNotIn("NQ futures", card_alt)

    def test_readme_links_are_public(self):
        links = re.findall(r'href="([^"]+)"', self.readme) + re.findall(r"\]\(([^)\s]+)\)", self.readme)
        self.assertTrue(links)
        for link in links:
            self.assertIn(link, ALLOWED_LINKS)

    def test_public_files_have_no_private_details(self):
        for path, text in public_files():
            for email in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text):
                self.assertTrue(email.endswith("@users.noreply.github.com"), "%s has an email address" % path)
            self.assertIsNone(re.search(PRIVATE_REPO_LINK, text), "%s links a private repository" % path)

    def test_public_files_avoid_private_words(self):
        # The words themselves live in .private-words, which is gitignored: listing them here would publish them.
        words_file = os.path.join(build.ROOT, ".private-words")
        if not os.path.isfile(words_file):
            self.skipTest("no local .private-words list on this machine")
        with open(words_file, encoding="utf-8") as f:
            words = [w.strip().lower() for w in f if w.strip() and not w.startswith("#")]
        self.assertTrue(words)
        for path, text in public_files():
            lowered = text.lower()
            for number, word in enumerate(words, 1):
                self.assertFalse(word in lowered, "%s contains private word #%d" % (path, number))

    def test_assets_match_generator(self):
        for name, draw in (("board.svg", build.board_svg), ("card.svg", build.card_svg)):
            with open(os.path.join(build.ROOT, "assets", name), encoding="utf-8") as f:
                self.assertEqual(f.read(), draw() + "\n", "assets/%s is stale: run python3 tools/build.py" % name)


if __name__ == "__main__":
    unittest.main()
