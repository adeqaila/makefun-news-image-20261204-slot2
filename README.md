# The World in One Day — News Image, 4 December 2026

[![make.fun](https://img.shields.io/badge/make.fun-news--image--20261204-teal)](https://make.fun/competitions/news-image-20261204)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue)](https://www.python.org/downloads/release/python-3130/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A single 1024×1024 broadsheet for Friday 4 December 2026: **39 stories,
6 continents, times UTC** — drawn, not photographed.

## What it shows

- **Masthead** — "THE WORLD IN ONE DAY" over "FRIDAY 4 DECEMBER 2026",
  with the story count.
- **FRIDAY IN NUMBERS** — six hard numbers with source references:
  14 dead in Kyiv, 6.00% RBI repo rate, −6,000 US November payrolls,
  62 dead in Papua, −5.01% Kospi close, +24,000 Canada jobs added.
- **FRIDAY IN UTC** — the day's timeline: dawn (Kim crosses home),
  12:55 Falcon 9 CHORUS, 13:30 US payrolls, afternoon (Bolton jailed),
  sundown (Hanukkah begins).
- **15 pictured scenes** — Kyiv (lead), RBI, Hormuz, payrolls, Kim's
  China visit, Duterte's trial, Sydney's 41.7°C, OpenAI, Kospi, chess
  in Geneva, Bitcoin, Bolton, Falcon 9, Italy's strike, Riyadh.
  Every scene is flat, simple art drawn in code — big shapes,
  silhouettes, minimal detail — with a big bold headline that always
  carries a concrete number, a 1–2 line deck, a named source and a
  status chip (CONFIRMED / OFFICIAL / CLAIM / REPORTED).
- **WHERE IT HAPPENED** — a world map with 15 numbered pins and a
  city key. Washington, New York and Greenbelt cluster on the US east
  coast; Geneva sits in Western Europe; Sydney on Australia's east
  coast.
- **ALSO ON FRIDAY** — 24 more briefs, numbered 16–39, each with its
  source: Papua, Yoon, NROL-132, Woolworths (court + hack), Monash IVF,
  Alston, Gambia, COSAFA, Korea fines, jobless 4.0%, RBI growth, Canada
  jobs, TSMC, Madagascar, Tunisia, OECD, gold/silver, Lebanon,
  Kazakhstan, Cuba leaflets, Syria, Colombia, the Paris shadow-fleet
  meeting.
- **DATE CHECK** — what was deliberately left out and why: the ECB
  study, England flu, Nyala, González and Boko Haram are all 3 Dec;
  "TSMC $100bn new money" (already counted) and "Cuba pilot defected"
  (no defection) were not used.

## Run it

```sh
python3 main.py --out entry.png        # style A (default, risograph teal)
python3 main.py --style B --out b.png  # navy broadsheet
python3 main.py --style C --out c.png  # bigger type, one-line decks
```

`main.py` is a real renderer: it draws the whole page programmatically
from the story data (no copied assets, no image files in the repo
beyond the bundled Liberation fonts). Output is deterministic — run it
twice and the bytes match.

## Files

- `main.py` — the renderer (styles A/B/C via `--style`)
- `coastline_data.py` — simplified Natural Earth 110m land polygons
- `fonts/` — Liberation Serif/Sans (SIL OFL), bundled with system fallback
- `LICENSE` — MIT, byte-identical to the starter kit's
- `entry.png` — the submitted render (style A)
- `candidates/` — the three tournament candidates
- `shots/` — thumbnail, map and section crops used for review
