# Nate's GitHub profile (`nqteay/nqteay`)

This repository is Nate's **public** GitHub profile. Its `README.md` is what shows on github.com/nqteay. (The account and this repository were renamed from Nateay0 to nqteay in December 2026: GitHub only shows a profile README from a repository named after the account.)
Anyone can read everything committed here, so keep private details out: no broker or account details, no
email addresses, no links to private repositories. The tests check this (see below).

## How it's made

- `README.md` only places two pictures:
  - `assets/board.svg` is the `$NATEAY ▲` LED ticker board, with a tape crawling under it;
  - `assets/card.svg` is the terminal card: `$ whoami`, `$ watchlist`, and the handles.
- `tools/build.py` draws both (Python 3.9, standard library only). **Never edit the SVGs by hand.** Change
  `tools/build.py`, then run:

  ```bash
  python3 tools/build.py
  python3 -m unittest discover -s tools -v
  ```

- The 5×7 pixel font and the colors come from Nate's reaching-panels mod (`hooks/pixel.ts`, `hooks/palette.ts`).
- The tests check:
  - that both SVGs are valid and load nothing from outside;
  - that the tape loops with no visible seam and stays on its LED grid;
  - that nothing else moves;
  - that the card's columns line up in any font;
  - that the committed SVGs match the generator;
  - what this public repository may contain.

  A local, uncommitted `.private-words` file lists words that must never appear here. The tests use it when
  it exists.

## Design rules (Nate's)

- Black, minimal, money × code. `$` is the money sign, a cashtag and the shell prompt.
- Every part is an image with its own black background, so it stays black in GitHub's light and dark modes.
- Nothing blinks or flashes. The tape is the only motion: it moves one LED column per step and stops for
  visitors who ask for reduced motion.
- No stats cards, badge walls or other third-party widgets. No made-up prices: a project's LAST is its version.

## Updating

- **Watchlist:** edit `PROJECTS` in `tools/build.py`: symbol, repository, version, public or not, and one line
  about it. Bump a version there when the project ships a new one.
- **Tape:** edit `TAPE_RUNS` in `tools/build.py`. Every character needs a glyph in `GLYPHS`.
- Only public repositories may be linked from the README.

## Publishing

Pushing to `main` updates the live profile immediately. Nate decides when that happens.
