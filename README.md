# The World in One Day — News Image, 4 December 2026

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/adeqaila/makefun-news-image-20261204-slot2/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/adeqaila/makefun-news-image-20261204-slot2/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue)](https://www.python.org/downloads/release/python-3130/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A single 1024×1024 broadsheet for Friday 4 December 2026: **41 stories,
6 continents, times UTC** — drawn, not photographed. Rebuilt from the
team's LOCKED final list (41 items, impact order v3, confirmed 4/4 in the
Venis Agency room, 5 Dec 2026): TSMC dropped, Paris added as ALSO #41.

## What it shows

- **Masthead** — "THE WORLD IN ONE DAY" over "FRIDAY 4 DECEMBER 2026",
  with the story count.
- **FRIDAY IN NUMBERS** — six hard numbers with source references:
  62 dead in Papua, ≥23 dead off Tunisia, 14 killed / 88 hurt in Kyiv,
  −6,000 US November payrolls, −5.01% Kospi close, ~14m Woolworths
  records.
- **FRIDAY IN UTC** — the day's timeline: dawn (Kim crosses home),
  12:55 Falcon 9 CHORUS, 13:30 US payrolls, afternoon (Bolton jailed),
  sundown (Hanukkah begins).
- **15 pictured scenes** — Kyiv (lead), Papua unrest, Tunisia, Saudi
  intercept, Syria, US payrolls, Hormuz claim, Kospi, OpenAI / Nvidia,
  RBI, Woolworths hack, Madagascar warrant, Yoon (drone case), Canada
  jobs, Kim's China visit. Every scene is flat, simple art drawn in
  code — big shapes, silhouettes, minimal detail — with a big bold
  headline that always carries a concrete number, a 1–2 line deck, a
  named source and a status chip (CONFIRMED / OFFICIAL / CLAIM /
  REPORTED).
- **WHERE IT HAPPENED** — a world map with 15 numbered pins and a
  city key. Washington and Ottawa cluster on the US east coast; the two
  Seoul pins (Kospi, Yoon) sit side by side; Sydney on Australia's east
  coast.
- **ALSO ON FRIDAY** — 26 more briefs, numbered 16–41, each with its
  source: Lebanon, Monash IVF, Sara's testimony, Bolton, Italy's
  strike, Sydney's 41.7°C, OECD, Kazakhstan, Alston, Mercosur, Gambia
  on vote eve, Woolworths vs ACCC, gold (intraday), Chameleone,
  Korea fines, Cuba leaflets, Colombia, Mercosur Argentina, CHORUS,
  NROL-132, Japan U-17, chess in Geneva, COSAFA U-17, Hanukkah, and
  Paris (40 nations, shadow fleet).
- **DATE CHECK** — what was deliberately left out and why: the ECB
  study, England flu, Nyala, González and Boko Haram are all 3 Dec;
  "TSMC $100bn new money" (dropped: unit $100B + 5 Dec anchor) and
  "Cuba pilot defected" (no defection) were not used.

## Run it

```sh
python3 main.py --out entry.png        # style J (default, fix-grind #3 winner)
python3 main.py --style A --out a.png  # risograph teal (lead rule corrected; no longer byte-identical to the pre-fix-#2 entry)
python3 main.py --style B --out b.png  # navy broadsheet
python3 main.py --style C --out c.png  # bigger type, one-line decks
python3 main.py --style D --out d.png  # style A with the alternate Papua art
python3 main.py --style E --out e.png  # style A with alternative lead art
python3 main.py --style F --out f.png  # taller lead art (112px), no frieze
python3 main.py --style G --out g.png  # taller lead art (100px), no frieze
python3 main.py --style I --out i.png  # fix #3 structural (lead row, 124px art, flag planted)
python3 main.py --style K --out k.png  # fix #3 with the alternate lead compositions
```

`main.py` is a real renderer: it draws the whole page programmatically
from the story data (no copied assets, no image files in the repo
beyond the bundled Liberation fonts). Output is deterministic — run it
twice and the bytes match.

## Files

- `main.py` — the renderer (styles A–K via `--style`)
- `coastline_data.py` — simplified Natural Earth 110m land polygons
  (build-time source; the coastlines are embedded in `main.py`)
- `fonts/` — Liberation Serif/Sans (SIL OFL), bundled with system fallback
- `LICENSE` — MIT, byte-identical to the starter kit's
- `entry.png` — the current render (style J, fix grind #3)
- `candidates/` — the tournament candidates (A winner, D runner-up,
  the superseded v1 entry, the fix-grind A/E pair, the fix-#2 F/G
  pair, and the fix-#3 I/K pair — in the GitHub repo since commit
  `4d34f5f2`, except the fix-#2 and fix-#3 pairs, local until the
  next push)
- `shots/` — thumbnail, map and section crops used for review
- `impact-order-41-4des-final-locked.md` — the locked final list this
  entry was built from (team source, 5 Dec 2026)
