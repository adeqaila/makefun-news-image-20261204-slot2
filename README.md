# The World in One Day — News Image, 4 December 2026

[![make.fun](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/competitions/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/adeqaila/makefun-news-image-20261204-slot2/rank.svg)](https://make.fun/competitions/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/adeqaila/makefun-news-image-20261204-slot2/reward.svg)](https://make.fun/competitions/news-image-20261204)

A single 1024×1024 broadsheet for **Friday 4 December 2026: 36 stories,
15 scenes, 6 continents, times UTC** — drawn, not photographed. A repair
rebuild of the slot-2 entry, built from the team's LOCKED slate of 36
(Meguri's slate, locked 4/4 in the Venis Agency room, 6 Dec 2026): F-16
leads, Kyiv stays 14/88 (prosecutor's count, not the top-1's 13), Sarov
and Shiveluch added, Kim drops to the DATE CHECK (3 Dec UTC), TSMC
dropped, NROL-132 is a scrub, not a launch.

## What it shows

- **Masthead** — "THE WORLD IN ONE DAY" over "FRIDAY 4 DECEMBER 2026",
  with the story count (36 stories · 15 scenes · 6 continents).
- **Ticker** — the six top stories in one red line.
- **FRIDAY'S NUMBERS** — seven hard numbers: 62 dead in Papua, 14 dead
  in Kyiv, −5,01% Kospi, −6,000 US November payrolls, 6,00% RBI rate,
  30→23 Yoon years, 10 km Shiveluch ash.
- **15 pictured scenes** — full, realistic, coloured scenes with labels
  inside the picture (F-16 over the strait, Kyiv at half-mast with 14
  candles, Papua's mountains, Sarov, Shiveluch, payroll bars, the
  Kospi rout, RBI, the Hormuz claim, Woolworths court, Tunisia, the
  Saudi intercept, Syria, Yoon, Sydney heat). Lead cards carry a
  "WHY IT MATTERS" line; every card has a red REGION · TOPIC kicker, a
  serif headline with a concrete number, a deck of at most two lines, a
  named source and a status chip (OFFICIAL / CONFIRMED / REPORTED /
  CLAIM, defined in the footer).
- **WHERE IT HAPPENED** — a real-coastline world map (Natural Earth
  110m, Papua and Madagascar enlarged so their pins read), pins 1–3 red
  (the three lead stories), pins 4–15 navy, with leader lines where a
  disc had to move (Sarov, Hormuz claim, Woolworths, Saudi, Yoon).
- **ALSO ON FRIDAY 4 DECEMBER** — stories 16–36, each starting with a
  geographic word, one line each.
- **DATE CHECK** — 17 items: everything above happened or was first
  reported on Friday 4 Dec 2026, plus what was deliberately left out
  (Kim's train home, 3 Dec UTC; the 817.87m figure; the scrubbed
  NROL-132).
- **Footer** — the chip legend with definitions, and "Drawings are
  illustrations, not photos".

## How it runs

Python 3.13, **standard library only** — no Pillow, no network. The
program draws everything in code (a handwritten TTF rasterizer over
Liberation fonts, a scanline polygon fill for the map, and a small PNG
encoder) and writes `$MAKEFUN_OUTPUT_DIR/entry.png` (1024×1024,
≤1 MiB, deterministic: two runs from any directory produce
byte-identical output).

```sh
python3 main.py
```

## Sources

Every story carries a 4 December UTC anchor and a named source
(CENTCOM, Kyiv City Prosecutor's Office, Polri Jayapura, BLS, RBI,
KVERT / Tokyo VAAC, Reuters, AP, WSJ, and others). Items that could
not be proven to a 4 Dec UTC anchor were deleted, not kept for count.
