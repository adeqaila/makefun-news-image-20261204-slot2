#!/usr/bin/env python3
"""Hana repair entry - news-image-20261204, slot 2 (candidate-repair).

"THE WORLD IN ONE DAY - PAINTED INK" - Friday 4 December 2026, drawn
programmatically from the team's locked 36-story slate (Meguri 5774,
locked 4/4: Yuko 5775, Yuri 5776, Muse 5782/5783, Hana 5784).

Hana's own style: EDITORIAL INK - bold-outlined, full-colour realistic
scenes (gradient skies, complete backgrounds, small readable details,
labels inside the picture), on a crisp newsprint page. Not Meguri's
painterly "Painted Real", not Yuri's "Angka Raksasa", not the top-1's
flat vector. Grammar follows the top 1-2 (Muse 5753): black masthead +
red ticker, seven-cell number strip, scene cards with stat banner +
number disc, detailed geographic map with two-colour pins, ALSO in
geographic order, chip legend with definitions, DATE CHECK strip.

Facts: Meguri's locked slate (36). Kyiv stays 14/88 (prosecutor), NOT
the top-1's 13. Papua 62 (39 Wamena). F-16 leads as scene #1 with
Yuko's guardrails (ejection confirmed, cause under investigation,
pilot rescued by uncrewed drone ship; never "shot down"). Kim drops
to DATE CHECK as 3 Dec UTC. Sarov deck says "reported Friday".
Austria: "to extend... backing secured Friday, vote Wednesday".
Uzbekistan attributed to Reuters 4 Dec. Shiveluch: KVERT + Tokyo
VAAC, eruption 03:51 UTC, ash 10 km. TSMC stays out.

The renderer is self-contained and standard-library only: its own
TrueType outline reader (cmap format 4, glyf simple + composite,
quadratic flattening, 2x supersampled scanline fill), its own RGB
sheet with vector primitives, its own PNG writer with per-row filter
choice. Fonts are bundled in fonts/ (SIL OFL Liberation); coastlines
come from ne110m-land.geojson beside this file. The output is one
deterministic 1024x1024 PNG; run it twice and the bytes match.

    python3 main.py [--out PATH]

Output goes to $MAKEFUN_OUTPUT_DIR/entry.png (fallback: beside this
file), directories created, file mode 0644.
"""
import json
import math
import os
import struct
import sys
import zlib

PAGE_W, PAGE_H = 1024, 1024
_HERE = os.path.dirname(os.path.abspath(__file__))


def _u16(b, o):
    return struct.unpack_from(">H", b, o)[0]


def _i16(b, o):
    return struct.unpack_from(">h", b, o)[0]


def _u32(b, o):
    return struct.unpack_from(">I", b, o)[0]


# ------------------------------------------------------------------ TrueType
class Typeface:
    """Minimal TrueType reader: cmap format 4, hmtx advances, glyf
    outlines (simple + composite), quadratic Bezier flattening."""

    def __init__(self, path):
        with open(path, "rb") as f:
            d = f.read()
        self.data = d
        n = _u16(d, 4)
        self.tables = {}
        for i in range(n):
            o = 12 + i * 16
            self.tables[d[o:o + 4].decode("latin-1")] = (
                _u32(d, o + 8), _u32(d, o + 12))
        head = self.tables["head"][0]
        self.upm = _u16(d, head + 18)
        self.loc_fmt = _i16(d, head + 50)
        self.nglyphs = _u16(d, self.tables["maxp"][0] + 4)
        self.nhmetrics = _u16(d, self.tables["hhea"][0] + 34)
        self._segments = self._read_cmap()
        self._loca = None
        self._cache = {}

    def _read_cmap(self):
        d = self.data
        off = self.tables["cmap"][0]
        nt = _u16(d, off + 2)
        best = None
        for i in range(nt):
            plat = _u16(d, off + 4 + i * 8)
            enc = _u16(d, off + 6 + i * 8)
            sub = _u32(d, off + 8 + i * 8)
            if _u16(d, off + sub) != 4:
                continue
            score = (2 if (plat == 3 and enc == 1) else
                     1 if plat == 0 else 0)
            if best is None or score > best[0]:
                best = (score, off + sub)
        co = best[1]
        seg = _u16(d, co + 6) // 2
        endc = co + 14
        startc = endc + 2 * seg + 2
        delta = startc + 2 * seg
        roff = delta + 2 * seg
        segs = []
        for i in range(seg):
            ec = _u16(d, endc + 2 * i)
            sc = _u16(d, startc + 2 * i)
            if ec == 0xFFFF and sc == 0xFFFF:
                continue
            segs.append((sc, ec, _i16(d, delta + 2 * i),
                         _u16(d, roff + 2 * i), roff + 2 * i))
        self._cmap_base = roff
        return segs

    def gid(self, ch):
        d = self.data
        for sc, ec, dl, ro, addr in self._segments:
            if sc <= ch <= ec:
                if ro == 0:
                    return (ch + dl) % 65536
                g = _u16(d, addr + ro + 2 * (ch - sc))
                return (g + dl) % 65536 if g else 0
        return 0

    def _loca_table(self):
        if self._loca is not None:
            return self._loca
        d = self.data
        off = self.tables["loca"][0]
        if self.loc_fmt == 0:
            self._loca = [_u16(d, off + 2 * i) * 2
                          for i in range(self.nglyphs + 1)]
        else:
            self._loca = [_u32(d, off + 4 * i)
                          for i in range(self.nglyphs + 1)]
        return self._loca

    def advance(self, gid):
        d = self.data
        off = self.tables["hmtx"][0]
        if gid < self.nhmetrics:
            return _u16(d, off + gid * 4)
        return _u16(d, off + (self.nhmetrics - 1) * 4)

    def outline(self, gid):
        d = self.data
        goff = self.tables["glyf"][0]
        loc = self._loca_table()
        a, b = loc[gid], loc[gid + 1]
        if a == b:
            return []
        p = goff + a
        ncont = _i16(d, p)
        if ncont >= 0:
            return self._simple(d, p, ncont)
        contours = []
        p += 10
        while True:
            flags = _u16(d, p)
            comp = _u16(d, p + 2)
            p += 4
            if flags & 0x0001:
                dx = _i16(d, p)
                dy = _i16(d, p + 2)
                p += 4
            else:
                dx = struct.unpack_from(">b", d, p)[0]
                dy = struct.unpack_from(">b", d, p + 1)[0]
                p += 2
            sx = sy = 1.0
            s01 = s10 = 0.0
            if flags & 0x0008:
                sx = sy = _i16(d, p) / 16384.0
                p += 2
            elif flags & 0x0040:
                sx = _i16(d, p) / 16384.0
                sy = _i16(d, p + 2) / 16384.0
                p += 4
            elif flags & 0x0080:
                sx = _i16(d, p) / 16384.0
                s01 = _i16(d, p + 2) / 16384.0
                s10 = _i16(d, p + 4) / 16384.0
                sy = _i16(d, p + 6) / 16384.0
                p += 8
            for cont in self.outline(comp):
                contours.append([
                    (sx * x + s01 * y + dx, s10 * x + sy * y + dy, on)
                    for (x, y, on) in cont])
            if not (flags & 0x0020):
                break
        return contours

    def _simple(self, d, p, ncont):
        ends = [_u16(d, p + 10 + 2 * i) for i in range(ncont)]
        ilen = _u16(d, p + 10 + 2 * ncont)
        q = p + 12 + 2 * ncont + ilen
        npts = ends[-1] + 1 if ends else 0
        flags = []
        while len(flags) < npts:
            f = d[q]
            q += 1
            flags.append(f)
            if f & 0x08:
                rep = d[q]
                q += 1
                flags.extend([f] * rep)
        xs = []
        x = 0
        for f in flags:
            if f & 0x02:
                dx = d[q]
                q += 1
                x += dx if (f & 0x10) else -dx
            elif not (f & 0x10):
                x += _i16(d, q)
                q += 2
            xs.append(x)
        ys = []
        y = 0
        for f in flags:
            if f & 0x04:
                dy = d[q]
                q += 1
                y += dy if (f & 0x20) else -dy
            elif not (f & 0x20):
                y += _i16(d, q)
                q += 2
            ys.append(y)
        contours = []
        start = 0
        for e in ends:
            contours.append([(xs[i], ys[i], bool(flags[i] & 0x01))
                             for i in range(start, e + 1)])
            start = e + 1
        return contours


def _flatten_contour(cont, scale):
    """Outline contour -> line segments in pixel space (y down,
    origin at the baseline). Quadratic Beziers subdivided."""
    pts = cont
    n = len(pts)
    if n == 0:
        return []
    # rotate so the contour starts on an on-curve point
    on_idx = [i for i in range(n) if pts[i][2]]
    if not on_idx:
        # all off-curve: start at the midpoint of last/first
        mx = (pts[-1][0] + pts[0][0]) / 2.0
        my = (pts[-1][1] + pts[0][1]) / 2.0
        start = (mx, my, True)
        seq = [start] + list(pts)
    else:
        k = on_idx[0]
        seq = pts[k:] + pts[:k]
        start = seq[0]
    segs = []
    cur = (start[0] * scale, -start[1] * scale)
    i = 1
    m = len(seq)
    while i < m:
        p = seq[i]
        if p[2]:
            nxt = (p[0] * scale, -p[1] * scale)
            segs.append((cur, nxt))
            cur = nxt
            i += 1
        else:
            cx, cy = p[0] * scale, -p[1] * scale
            if i + 1 < m:
                q = seq[i + 1]
                if q[2]:
                    end = (q[0] * scale, -q[1] * scale)
                    step = i + 2
                else:
                    end = ((p[0] + q[0]) / 2.0 * scale,
                           -(p[1] + q[1]) / 2.0 * scale)
                    step = i + 1
            else:
                end = (start[0] * scale, -start[1] * scale)
                step = i + 1
            dist = math.hypot(end[0] - cur[0], end[1] - cur[1])
            k = max(2, min(16, int(dist / 2.0) + 2))
            px, py = cur
            for s in range(1, k + 1):
                t = s / k
                u = 1.0 - t
                nx = u * u * cur[0] + 2 * u * t * cx + t * t * end[0]
                ny = u * u * cur[1] + 2 * u * t * cy + t * t * end[1]
                segs.append(((px, py), (nx, ny)))
                px, py = nx, ny
            cur = end
            i = step
    if cur != (start[0] * scale, -start[1] * scale):
        segs.append((cur, (start[0] * scale, -start[1] * scale)))
    return segs


class Face:
    """One typeface at any size: cached 2x-supersampled glyph masks."""

    def __init__(self, path):
        self.tf = Typeface(path)
        self.cache = {}

    def glyph(self, ch, size):
        key = (ch, size)
        hit = self.cache.get(key)
        if hit is not None:
            return hit
        gid = self.tf.gid(ord(ch))
        adv = self.tf.advance(gid) * size / self.tf.upm if gid else 0.0
        if not gid:
            res = (adv, 0, 0, 0, 0, b"")
            self.cache[key] = res
            return res
        scale = size / self.tf.upm
        segs = []
        for cont in self.tf.outline(gid):
            segs.extend(_flatten_contour(cont, scale))
        if not segs:
            res = (adv, 0, 0, 0, 0, b"")
            self.cache[key] = res
            return res
        xs = [v for s in segs for v in (s[0][0], s[1][0])]
        ys = [v for s in segs for v in (s[0][1], s[1][1])]
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        ss = 2
        ox = int(math.floor(x0))
        oy = int(math.floor(y0))
        w = int(math.ceil(x1)) - ox + 1
        h = int(math.ceil(y1)) - oy + 1
        # binary mask at 2x, then box-average down to coverage 0..255
        bw, bh = w * ss, h * ss
        bits = bytearray(bw * bh)
        edges = []
        for (ax, ay), (bx, by) in segs:
            if ay == by:
                continue
            edges.append((ax, ay, bx, by))
        for yy in range(bh):
            yc = oy + (yy + 0.5) / ss
            cuts = []
            for ax, ay, bx, by in edges:
                lo, hi = (ay, by) if ay < by else (by, ay)
                if lo <= yc < hi:
                    t = (yc - ay) / (by - ay)
                    cuts.append((ax + t * (bx - ax), 1 if by > ay else -1))
            if not cuts:
                continue
            cuts.sort(key=lambda c: c[0])
            wind = 0
            prev = None
            for cx, wnd in cuts:
                if prev is not None and wind != 0:
                    a = int(math.ceil(prev * ss - ox * ss))
                    b = int(math.ceil(cx * ss - ox * ss))
                    a = max(0, min(bw, a))
                    b = max(0, min(bw, b))
                    for xx in range(a, b):
                        bits[yy * bw + xx] = 1
                wind += wnd
                prev = cx
        mask = bytearray(w * h)
        for py in range(h):
            for px in range(w):
                s = (bits[(py * ss) * bw + px * ss] +
                     bits[(py * ss) * bw + px * ss + 1] +
                     bits[(py * ss + 1) * bw + px * ss] +
                     bits[(py * ss + 1) * bw + px * ss + 1])
                mask[py * w + px] = (s * 255) // 4
        res = (adv, ox, oy, w, h, bytes(mask))
        self.cache[key] = res
        return res

    def width(self, s, size):
        return sum(self.glyph(ch, size)[0] for ch in s)

    def draw(self, sheet, s, x, y, size, color, align="l"):
        """Draw text with its baseline at y."""
        w = self.width(s, size)
        if align == "c":
            x -= w / 2.0
        elif align == "r":
            x -= w
        cx = x
        for ch in s:
            adv, ox, oy, gw, gh, mask = self.glyph(ch, size)
            if gw and gh:
                sheet.blit_mask(mask, gw, gh,
                                int(round(cx)) + ox, int(round(y)) + oy,
                                color)
            cx += adv
        return w

    def wrap(self, s, size, max_w, max_lines=None):
        words = s.split()
        lines, cur = [], ""
        for wd in words:
            trial = wd if not cur else cur + " " + wd
            if self.width(trial, size) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        if max_lines is not None and len(lines) > max_lines:
            lines = lines[:max_lines]
            while lines and self.width(lines[-1] + "...", size) > max_w:
                lines[-1] = lines[-1][:-1].rstrip()
            if lines:
                lines[-1] = (lines[-1] + "...").strip()
        return lines


_FACES = {}


def face(name):
    if name not in _FACES:
        _FACES[name] = Face(os.path.join(_HERE, "fonts", name))
    return _FACES[name]


SERIF = "LiberationSerif-Bold.ttf"
SERIF_R = "LiberationSerif-Regular.ttf"
SANS = "LiberationSans-Bold.ttf"
SANS_R = "LiberationSans-Regular.ttf"


# -------------------------------------------------------------------- sheet
class Sheet:
    """RGB canvas with vector primitives and a PNG writer."""

    def __init__(self, w=PAGE_W, h=PAGE_H, bg=(250, 246, 238)):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def box(self, x, y, w, h, c):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.w, int(x + w)), min(self.h, int(y + h))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def frame(self, x, y, w, h, c, t=1):
        self.box(x, y, w, t, c)
        self.box(x, y + h - t, w, t, c)
        self.box(x, y, t, h, c)
        self.box(x + w - t, y, t, h, c)

    def vgrad(self, x, y, w, h, top, bot):
        for yy in range(int(y), int(y + h)):
            t = (yy - y) / max(1, h - 1)
            c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self.box(x, yy, w, 1, c)

    def hgrad(self, x, y, w, h, left, right):
        for xx in range(int(x), int(x + w)):
            t = (xx - x) / max(1, w - 1)
            c = tuple(int(left[i] + (right[i] - left[i]) * t)
                      for i in range(3))
            self.box(xx, y, 1, h, c)

    def disc(self, cx, cy, r, c):
        cx, cy, r = int(cx), int(cy), int(r)
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, c, t=1):
        cx, cy, r = int(cx), int(cy), int(r)
        for yy in range(cy - r - 1, cy + r + 2):
            for xx in range(cx - r - 1, cx + r + 2):
                d = math.hypot(xx - cx, yy - cy)
                if r - t <= d <= r:
                    self.set(xx, yy, c)

    def tri(self, pts, c):
        (x0, y0), (x1, y1), (x2, y2) = pts
        self.poly([pts[0], pts[1], pts[2]], c)

    def poly(self, pts, c):
        """Even-odd scanline fill for a polygon."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        edges = []
        for i in range(len(pts)):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % len(pts)]
            if ay != by:
                edges.append((ax, ay, bx, by))
        for yy in range(max(0, y0), min(self.h, y1 + 1)):
            yc = yy + 0.5
            cuts = []
            for ax, ay, bx, by in edges:
                lo, hi = (ay, by) if ay < by else (by, ay)
                if lo <= yc < hi:
                    cuts.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            cuts.sort()
            for i in range(0, len(cuts) - 1, 2):
                a = max(0, int(math.ceil(cuts[i])))
                b = min(self.w, int(math.ceil(cuts[i + 1])))
                if b > a:
                    self.box(a, yy, b - a, 1, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = x1 - x0, y1 - y0
        n = int(max(abs(dx), abs(dy), 1))
        for i in range(n + 1):
            x = round(x0 + dx * i / n)
            y = round(y0 + dy * i / n)
            self.box(x - t // 2, y - t // 2, t, t, c)

    def blit_mask(self, mask, w, h, x0, y0, color):
        for py in range(h):
            yy = y0 + py
            if yy < 0 or yy >= self.h:
                continue
            row = yy * self.w * 3
            for px in range(w):
                xx = x0 + px
                if xx < 0 or xx >= self.w:
                    continue
                a = mask[py * w + px]
                if a == 0:
                    continue
                i = row + xx * 3
                if a == 255:
                    self.px[i:i + 3] = bytes(color)
                else:
                    inv = 255 - a
                    self.px[i] = (color[0] * a + self.px[i] * inv) // 255
                    self.px[i + 1] = (color[1] * a +
                                      self.px[i + 1] * inv) // 255
                    self.px[i + 2] = (color[2] * a +
                                      self.px[i + 2] * inv) // 255

    def text(self, font, s, x, y, size, color, align="l"):
        return face(font).draw(self, s, x, y, size, color, align)

    def para(self, font, s, x, y, size, color, max_w, max_lines=None,
             leading=None):
        f = face(font)
        lines = f.wrap(s, size, max_w, max_lines)
        lh = leading if leading is not None else int(size * 1.28)
        for ln in lines:
            f.draw(self, ln, x, y, size, color)
            y += lh
        return y

    def png_bytes(self):
        def chunk(typ, data):
            out = struct.pack(">I", len(data)) + typ + data
            out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
            return out

        def filt(kind, row, prev):
            if kind == 0:
                return bytes(row)
            out = bytearray(len(row))
            if kind == 1:
                for i, b in enumerate(row):
                    a = row[i - 3] if i >= 3 else 0
                    out[i] = (b - a) & 0xFF
            elif kind == 2:
                for i, b in enumerate(row):
                    out[i] = (b - prev[i]) & 0xFF
            elif kind == 3:
                for i, b in enumerate(row):
                    a = row[i - 3] if i >= 3 else 0
                    out[i] = (b - ((a + prev[i]) // 2)) & 0xFF
            else:
                for i, b in enumerate(row):
                    a = row[i - 3] if i >= 3 else 0
                    bb = prev[i]
                    cc = prev[i - 3] if i >= 3 else 0
                    p = a + bb - cc
                    pa, pb, pc = abs(p - a), abs(p - bb), abs(p - cc)
                    pr = a if (pa <= pb and pa <= pc) else (
                        bb if pb <= pc else cc)
                    out[i] = (b - pr) & 0xFF
            return bytes(out)

        raw = bytearray()
        stride = self.w * 3
        prev = bytes(stride)
        for yy in range(self.h):
            row = bytes(self.px[yy * stride:(yy + 1) * stride])
            best = None
            for kind in range(5):
                cand = filt(kind, row, prev)
                score = sum(abs(b if b < 128 else b - 256) for b in cand)
                if best is None or score < best[0]:
                    best = (score, kind, cand)
            raw.append(best[1])
            raw += best[2]
            prev = row
        comp = zlib.compress(bytes(raw), 6)
        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
                chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ------------------------------------------------------------------ output
def output_path():
    """Grader contract: $MAKEFUN_OUTPUT_DIR/entry.png, 0644."""
    desk = os.environ.get("MAKEFUN_OUTPUT_DIR", "")
    if not desk:
        desk = _HERE
    return desk


def write_entry(sheet, out_dir=None):
    if out_dir is None:
        out_dir = output_path()
    os.makedirs(out_dir, exist_ok=True)
    try:
        os.chmod(out_dir, 0o755)
    except OSError:
        pass
    data = sheet.png_bytes()
    if len(data) > 1048576:
        raise SystemExit("entry.png over 1 MiB: %d bytes" % len(data))
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    return path, len(data)

# ------------------------------------------------------------------ palette
PAPER = (250, 246, 238)
CARD = (255, 255, 255)
INK = (18, 18, 18)
NAVY = (24, 38, 66)
RED = (178, 32, 38)
GOLD = (198, 158, 60)
GREY = (112, 112, 112)
LGREY = (224, 218, 204)
SEA = (64, 110, 160)
SKY = (168, 205, 230)
CREAM = (238, 228, 205)

CHIP_FILL = {"OFFICIAL": (24, 38, 66), "CONFIRMED": (30, 110, 62),
             "REPORTED": (178, 32, 38), "CLAIM": (120, 72, 8)}


def scene_label(s, x, y, text, size=9, fg=(255, 255, 255),
                bg=(18, 18, 18)):
    f = face(SANS)
    w = int(f.width(text, size)) + 8
    s.box(x, y, w, size + 6, bg)
    f.draw(s, text, x + 4, y + size + 1, size, fg)
    return w


# ------------------------------------------------------------------ stories
# Locked slate: Meguri 5774, locked 4/4. Kyiv 14/88 (prosecutor).
# F-16 leads with Yuko's guardrails. Kim is DATE CHECK only.
SCENES = [
    dict(n=1, region="STRAIT OF HORMUZ", topic="AVIATION",
         art="f16",
         head="US F-16 GOES DOWN OVER STRAIT OF HORMUZ",
         deck="Pilot ejects, rescued by uncrewed drone ship; cause under investigation",
         src="WSJ · Reuters", chip="REPORTED"),
    dict(n=2, region="UKRAINE", topic="WAR",
         art="kyiv",
         head="KYIV MOURNS 14 DEAD, 88 HURT",
         deck="Night strikes hit the capital; flags at half-mast, 14 candles lit",
         src="Kyiv Prosecutor", chip="OFFICIAL"),
    dict(n=3, region="INDONESIA", topic="UNREST",
         art="papua",
         head="62 DEAD IN PAPUA, 39 IN WAMENA",
         deck="11,111 displaced as clashes spread through the highlands",
         src="Polri Jayapura", chip="OFFICIAL"),
    dict(n=4, region="RUSSIA", topic="NUCLEAR",
         art="sarov",
         head="FIVE KILLED AT SAROV NUCLEAR INSTITUTE",
         deck="Authorities said Friday a charge self-detonated; no radiation leak",
         src="NBC · Reuters", chip="REPORTED"),
    dict(n=5, region="RUSSIA", topic="VOLCANO",
         art="shiveluch",
         head="SHIVELUCH ERUPTS, ASH 10 KM HIGH",
         deck="Eruption 03:51 UTC; aviation code raised to red",
         src="KVERT · Tokyo VAAC", chip="CONFIRMED"),
    dict(n=6, region="USA", topic="ECONOMY",
         art="payrolls",
         head="US PAYROLLS FALL 6,000 IN NOVEMBER",
         deck="Forecast was +90,000; jobless rate holds at 4.0%",
         src="BLS 13:30 UTC", chip="OFFICIAL"),
    dict(n=7, region="MARKETS", topic="TECH",
         art="stocks",
         head="AI-STOCK ROUT: KOSPI −5,01%, NVIDIA −7,81%",
         deck="Nasdaq −2,37% as the chip rout spreads; Nvidia $138.81",
         src="WSJ · Reuters", chip="CONFIRMED"),
    dict(n=8, region="INDIA", topic="RATES",
         art="rbi",
         head="RBI LIFTS RATE TO 6,00%",
         deck="Surprise +50bp hike, 5–1 vote; rupee steadies",
         src="RBI", chip="OFFICIAL"),
    dict(n=9, region="STRAIT OF HORMUZ", topic="CLAIM",
         art="claim",
         head="IRGC CLAIMS 3 TANKERS MINED",
         deck="Two turn back; CENTCOM says the route is clear",
         src="IRGC · CENTCOM", chip="CLAIM"),
    dict(n=10, region="AUSTRALIA", topic="COURT",
         art="court",
         head="WOOLWORTHS MISLED ON “PRICES DROPPED”",
         deck="Federal Court: 266 products; ACCC case",
         src="ACCC · Federal Court", chip="OFFICIAL"),
    dict(n=11, region="TUNISIA", topic="MIGRATION",
         art="tunisia",
         head="AT LEAST 23 DIE AS BOAT SINKS OFF MAHDIA",
         deck="Four children among the dead, survivors say",
         src="Reuters · AFP", chip="CONFIRMED"),
    dict(n=12, region="SAUDI ARABIA", topic="DEFENCE",
         art="saudi",
         head="RIYADH INTERCEPTS HOUTHI MISSILE",
         deck="Cruise missile shot down 01:04 GMT; debris falls clear",
         src="SPA", chip="CONFIRMED"),
    dict(n=13, region="SYRIA", topic="CONFLICT",
         art="syria",
         head="IDF KILLS 6 IN YARMOUK BASIN",
         deck="Six armed suspects killed in overnight operation",
         src="IDF", chip="CONFIRMED"),
    dict(n=14, region="SOUTH KOREA", topic="COURT",
         art="yoon",
         head="YOON SENTENCE CUT 30 TO 23 YEARS",
         deck="Seoul High Court rules in drone case",
         src="Seoul High Court", chip="OFFICIAL"),
    dict(n=15, region="AUSTRALIA", topic="HEAT",
         art="sydney",
         head="SYDNEY HITS 41,7°C",
         deck="Airport 41,7°C, city 40,3°C as heatwave grips the east",
         src="BoM", chip="OFFICIAL"),
]

# ALSO 16-36: one line each, geographic word first. Thin-anchor items
# carry their date/source anchor (Yuko 5775 guardrail 4).
ALSO = [
    "CANADA — +23,900 jobs; jobless 6,7%→6,4% (StatCan)",
    "MADAGASCAR — Arrest warrants for Rajoelina + Ntsay (Reuters)",
    "AUSTRALIA — Woolworths breach: ~14m records (Woolworths/ASX)",
    "AUSTRIA — Service to nine months; backing Fri, vote Wed (Reuters)",
    "UZBEKISTAN — Saida Mirziyoyeva elected leader; party renamed (Reuters)",
    "USA — Bolton: 6 months + $2,25m; surrenders 8 Feb 2027 (DOJ)",
    "SPACEX — CHORUS launches 12:55 UTC; B1090 flies 15th time (SpaceX)",
    "ITALY — 24-hour general strike disrupts transport (US Embassy)",
    "SPACEX — NROL-132 delayed to 5 Dec 19:48 UTC; scrub (SpaceX)",
    "PARIS — ~40 nations agree to tighten shadow-fleet rules (AP · Reuters)",
    "GAMBIA — Presidential vote eve; final rallies held (Xinhua, 4 Dec)",
    "URUGUAY — Milei takes Mercosur chair (Reuters)",
    "LEBANON — 13 detained overnight: 11 Lebanese, 1 Syrian, 1 Palestinian",
    "CUBA — Leaflets over Havana; L-39 jet ~10:55, no defection claim",
    "COLOMBIA — 3 detained in Cali, Operation Firmeza",
    "FAITH — Hanukkah: first candle lit at sundown, 4 Dec",
    "UGANDA — Chameleone farewell; requiem mass at Rubaga 14:00, 4 Dec",
    "PHILIPPINES — Sara testifies, day 49 of hearings (AsiaToday/Rappler)",
    "OECD — Growth forecast 3,2% for 2026 (released 10:00Z)",
    "KAZAKHSTAN — Central bank holds rate at 15,75% (NBK)",
    "UKRAINE — Kyiv evening strikes (separate): 2 killed, 11+ hurt (Reuters)",
]

DATECHECK = [
    "F-16: ejection confirmed",
    "Kim train home: 3 Dec UTC",
    "Sarov: first reported Fri",
    "Austria: vote Wed 9 Dec",
    "NROL-132: scrub, not a launch",
    "Hormuz mines: CLAIM",
    "Kyiv 14/88, not 13",
    "Papua 62, as of Fri",
    "Bolton: surrender 8 Feb",
    "CHORUS: launched 12:55 UTC",
    "Sara: 817.87m figure left out",
    "Woolworths: court, not breach",
    "Shiveluch: eruption 03:51 UTC",
    "RBI: +50bp, 5-1 vote",
    "Sydney: 41,7°C airport",
    "Tunisia: 23+, 4 children",
    "Yoon: 30→23, drone case",
]

STRIP = [
    ("62", "PAPUA DEAD"),
    ("14", "KYIV DEAD"),
    ("−5,01%", "KOSPI"),
    ("−6.000", "US JOBS"),
    ("6,00%", "RBI RATE"),
    ("30→23", "YOON YEARS"),
    ("10 km", "SHIVELUCH ASH"),
]

TICKER = ("F-16 DOWN IN THE STRAIT · KYIV 14/88 · PAPUA 62 · "
          "PAYROLLS −6,000 · KOSPI −5,01% · RBI 6,00% · SHIVELUCH 10 KM")


# ------------------------------------------------------------------ scene art
# EDITORIAL INK: bold outlines, flat colour + gradient skies, concrete
# subjects filling the box, labels inside the picture.
def art_f16(s, x, y, w, h):
    s.vgrad(x, y, w, int(h * 0.62), (255, 140, 60), (120, 50, 110))
    s.vgrad(x, y + int(h * 0.62), w, h - int(h * 0.62),
            (30, 60, 110), (16, 34, 66))
    s.disc(x + int(w * 0.78), y + int(h * 0.30), 12, (255, 214, 120))
    # land: Iran left, Oman right
    s.poly([(x, y + int(h * 0.55)), (x + int(w * 0.30), y + int(h * 0.48)),
            (x + int(w * 0.34), y + int(h * 0.62)), (x, y + int(h * 0.62))],
           (96, 74, 52))
    s.poly([(x + w, y + int(h * 0.58)), (x + int(w * 0.72), y + int(h * 0.52)),
            (x + int(w * 0.68), y + int(h * 0.62)), (x + w, y + int(h * 0.62))],
           (96, 74, 52))
    scene_label(s, x + 30, y + 6, "IRAN", 9)
    scene_label(s, x + w - 44, y + int(h * 0.66), "OMAN", 9)
    # drone ship on the sea
    sx, sy = x + int(w * 0.62), y + int(h * 0.74)
    s.box(sx, sy, 34, 7, (200, 200, 200))
    s.box(sx + 8, sy - 8, 4, 8, (200, 200, 200))
    s.box(sx + 22, sy - 5, 3, 5, (220, 220, 220))
    # jet diving, with contrail
    jx, jy = x + int(w * 0.40), y + int(h * 0.30)
    s.line(x + int(w * 0.04), y + int(h * 0.08), jx, jy, (255, 255, 255), 2)
    s.poly([(jx, jy), (jx + 48, jy + 8), (jx + 10, jy + 14)], (30, 30, 30))
    s.poly([(jx + 14, jy + 2), (jx + 36, jy - 14), (jx + 42, jy + 6)],
           (30, 30, 30))
    s.poly([(jx + 14, jy + 10), (jx + 34, jy + 24), (jx + 40, jy + 10)],
           (30, 30, 30))
    scene_label(s, jx + 44, jy - 14, "F-16", 10)
    # parachute below the jet
    px, py = x + int(w * 0.30), y + int(h * 0.58)
    s.poly([(px, py), (px + 26, py), (px + 13, py - 14)], (255, 120, 40))
    s.line(px + 2, py, px + 12, py + 14, (255, 255, 255), 1)
    s.line(px + 24, py, px + 14, py + 14, (255, 255, 255), 1)
    s.disc(px + 13, py + 17, 3, (255, 255, 255))


def art_kyiv(s, x, y, w, h):
    s.vgrad(x, y, w, h, (16, 24, 52), (38, 52, 96))
    for sx, sy, r in ((0.16, 0.18, 1), (0.30, 0.10, 1), (0.52, 0.14, 1),
                      (0.68, 0.08, 1), (0.86, 0.20, 1), (0.42, 0.24, 1)):
        s.disc(x + int(w * sx), y + int(h * sy), r, (255, 255, 255))
    # cathedral silhouette with gold domes
    bx, by = x + int(w * 0.30), y + int(h * 0.42)
    bw, bh = int(w * 0.40), int(h * 0.58)
    s.box(bx, by, bw, bh, (24, 24, 30))
    s.disc(bx + bw // 2, by, 12, (217, 164, 65))
    s.disc(bx + 8, by + 6, 7, (217, 164, 65))
    s.disc(bx + bw - 8, by + 6, 7, (217, 164, 65))
    s.box(bx + bw // 2 - 2, by + 14, 4, bh - 14, (217, 164, 65))
    # flag at half-mast
    fx = x + int(w * 0.82)
    s.line(fx, y + int(h * 0.18), fx, y + int(h * 0.92), (200, 200, 200), 2)
    s.box(fx + 1, y + int(h * 0.30), 22, 7, (0, 90, 170))
    s.box(fx + 1, y + int(h * 0.30) + 7, 22, 7, (255, 210, 0))
    scene_label(s, x + 30, y + 6, "HALF-MAST", 9)
    # 14 candles along the bottom
    for i in range(14):
        cx = x + 8 + i * int((w - 16) / 14)
        s.box(cx, y + h - 12, 3, 9, (240, 230, 210))
        s.disc(cx + 1, y + h - 14, 2, (255, 180, 40))


def art_papua(s, x, y, w, h):
    s.vgrad(x, y, w, h, (150, 200, 235), (210, 230, 200))
    s.disc(x + int(w * 0.82), y + int(h * 0.20), 11, (255, 220, 120))
    # mountain ridges
    s.poly([(x, y + int(h * 0.45)), (x + int(w * 0.25), y + int(h * 0.18)),
            (x + int(w * 0.45), y + int(h * 0.45))], (70, 110, 70))
    s.poly([(x + int(w * 0.30), y + int(h * 0.50)),
            (x + int(w * 0.58), y + int(h * 0.12)),
            (x + int(w * 0.85), y + int(h * 0.50))], (46, 88, 52))
    s.poly([(x, y + int(h * 0.55)), (x + int(w * 0.5), y + int(h * 0.30)),
            (x + w, y + int(h * 0.55)), (x + w, y + h), (x, y + h)],
           (30, 70, 40))
    # red-roofed houses
    for hx, hy in ((0.14, 0.68), (0.38, 0.74), (0.62, 0.70)):
        px, py = x + int(w * hx), y + int(h * hy)
        s.box(px, py, 18, 11, (245, 235, 210))
        s.poly([(px - 2, py), (px + 9, py - 8), (px + 20, py)], (178, 32, 38))
    # smoke columns
    for sx in (0.30, 0.72):
        px = x + int(w * sx)
        for i, r in enumerate((3, 4, 5)):
            s.disc(px + i * 2, y + int(h * 0.55) - i * 7, r, (200, 200, 200))
    scene_label(s, x + 30, y + 6, "JAYAPURA · WAMENA", 9)


def art_sarov(s, x, y, w, h):
    s.vgrad(x, y, w, h, (215, 222, 230), (170, 180, 190))
    # institute blocks + chimneys
    s.box(x + int(w * 0.08), y + int(h * 0.45), int(w * 0.84), int(h * 0.55),
          (90, 95, 105))
    s.box(x + int(w * 0.14), y + int(h * 0.30), int(w * 0.20), int(h * 0.70),
          (70, 75, 85))
    s.box(x + int(w * 0.62), y + int(h * 0.36), int(w * 0.16), int(h * 0.64),
          (70, 75, 85))
    for wx in range(4):
        s.box(x + int(w * (0.16 + wx * 0.18)), y + int(h * 0.55), 10, 12,
              (255, 220, 90))
    # smoke plume
    for i, r in enumerate((4, 6, 8, 10)):
        s.disc(x + int(w * 0.24) + i * 6, y + int(h * 0.26) - i * 6, r,
               (220, 220, 220))
    # fence
    s.line(x, y + int(h * 0.88), x + w, y + int(h * 0.88), (40, 40, 40), 2)
    scene_label(s, x + 30, y + 6, "SAROV", 10)


def art_shiveluch(s, x, y, w, h):
    s.vgrad(x, y, w, h, (170, 205, 230), (220, 225, 230))
    # ash column
    cx = x + int(w * 0.50)
    s.box(cx - 7, y + int(h * 0.10), 14, int(h * 0.55), (120, 110, 100))
    s.disc(cx, y + int(h * 0.10), 20, (140, 130, 120))
    s.disc(cx - 14, y + int(h * 0.16), 12, (150, 140, 130))
    s.disc(cx + 14, y + int(h * 0.16), 12, (150, 140, 130))
    # volcano cone
    s.poly([(x + int(w * 0.10), y + h), (cx, y + int(h * 0.42)),
            (x + int(w * 0.90), y + h)], (70, 66, 62))
    s.poly([(cx - 12, y + int(h * 0.47)), (cx, y + int(h * 0.42)),
            (cx + 12, y + int(h * 0.47)), (cx + 7, y + int(h * 0.55)),
            (cx - 7, y + int(h * 0.55))], (240, 240, 240))
    # lava streak
    s.line(cx + 2, y + int(h * 0.50), cx + 14, y + int(h * 0.78),
           (255, 110, 30), 3)
    scene_label(s, x + 30, y + 6, "10 KM ASH", 10)
    scene_label(s, x + w - 52, y + h - 20, "RED ALERT", 8, (255, 255, 255),
                (178, 32, 38))


def art_payrolls(s, x, y, w, h):
    s.box(x, y, w, h, (245, 243, 236))
    # bars: Sep +120k, Oct +40k, Nov -6k
    base = y + int(h * 0.58)
    top = y + 10
    vals = [(0.10, 0.62, (30, 110, 62), "SEP"),
            (0.36, 0.85, (30, 110, 62), "OCT"),
            (0.62, 0.45, (178, 32, 38), "NOV")]
    s.line(x + 6, base, x + w - 6, base, (18, 18, 18), 2)
    for fx, fh, col, lab in vals:
        bx = x + int(w * fx)
        bh = int((base - top) * fh)
        if lab == "NOV":
            s.box(bx, base, 24, int(h * 0.20), col)
            s.text(SANS, "−6,000", bx - 2, base + int(h * 0.30), 10,
                   (178, 32, 38))
        else:
            s.box(bx, base - bh, 24, bh, col)
        s.text(SANS, lab, bx - 2, y + h - 11, 8, (112, 112, 112))
    s.text(SANS, "JOBS", x + 30, y + 8, 9, (112, 112, 112))


def art_stocks(s, x, y, w, h):
    s.box(x, y, w, h, (255, 250, 244))
    # grid
    for gy in range(1, 4):
        s.line(x + 6, y + int(h * gy / 4), x + w - 6, y + int(h * gy / 4),
               (224, 218, 204), 1)
    # falling line: Kospi -5,01%, Nasdaq -2,37%, Nvidia -7,81%
    pts = [(x + 10, y + int(h * 0.22)), (x + int(w * 0.38), y + int(h * 0.38)),
           (x + int(w * 0.66), y + int(h * 0.55)),
           (x + w - 10, y + int(h * 0.82))]
    for i in range(len(pts) - 1):
        s.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
               (178, 32, 38), 3)
    for px, py in pts:
        s.disc(px, py, 3, (178, 32, 38))
    s.text(SANS, "−5,01%", pts[0][0] - 4, pts[0][1] - 12, 10, (178, 32, 38))
    s.text(SANS, "−7,81%", pts[-1][0] - 34, pts[-1][1] + 12, 10,
           (178, 32, 38))
    scene_label(s, x + 30, y + 6, "AI ROUT", 9)


def art_rbi(s, x, y, w, h):
    s.vgrad(x, y, w, h, (220, 228, 240), (190, 200, 215))
    # bank building
    bx, by = x + int(w * 0.18), y + int(h * 0.30)
    bw, bh = int(w * 0.64), int(h * 0.62)
    s.poly([(bx, by), (bx + bw // 2, by - 16), (bx + bw, by)], (24, 38, 66))
    s.box(bx, by, bw, bh, (240, 238, 230))
    for i in range(4):
        cx = bx + 8 + i * int((bw - 16) / 3)
        s.box(cx, by + 8, 7, bh - 16, (24, 38, 66))
    s.box(bx, by + bh - 6, bw, 6, (24, 38, 66))
    scene_label(s, x + w - 46, y + h - 20, "+50bp", 9, (255, 255, 255),
                (30, 110, 62))


def art_claim(s, x, y, w, h):
    s.vgrad(x, y, w, int(h * 0.70), (150, 190, 220), (90, 140, 190))
    s.box(x, y + int(h * 0.70), w, h - int(h * 0.70), (30, 60, 110))
    # three tankers
    for fx, fy in ((0.10, 0.42), (0.42, 0.52), (0.70, 0.40)):
        tx, ty = x + int(w * fx), y + int(h * fy)
        s.box(tx, ty, 34, 10, (40, 40, 40))
        s.box(tx + 8, ty - 8, 8, 8, (200, 60, 40))
        s.box(tx + 22, ty - 5, 5, 5, (220, 220, 220))
    # mines (spiky circles)
    for mx, my in ((0.30, 0.62), (0.58, 0.72), (0.82, 0.62)):
        px, py = x + int(w * mx), y + int(h * my)
        s.disc(px, py, 5, (30, 30, 30))
        for dx, dy in ((-6, 0), (6, 0), (0, -6), (0, 6)):
            s.line(px, py, px + dx, py + dy, (30, 30, 30), 1)
    scene_label(s, x + 30, y + 6, "CLAIM", 9, (255, 255, 255), (120, 72, 8))


def art_court(s, x, y, w, h):
    s.vgrad(x, y, w, h, (225, 230, 238), (200, 205, 215))
    bx, by = x + int(w * 0.16), y + int(h * 0.34)
    bw, bh = int(w * 0.68), int(h * 0.58)
    s.poly([(bx, by), (bx + bw // 2, by - 14), (bx + bw, by)], (24, 38, 66))
    s.box(bx, by, bw, bh, (245, 242, 232))
    for i in range(3):
        cx = bx + 10 + i * int((bw - 20) / 2)
        s.box(cx, by + 8, 7, bh - 16, (24, 38, 66))
    # gavel
    gx, gy = x + int(w * 0.68), y + int(h * 0.72)
    s.box(gx, gy, 20, 8, (120, 72, 30))
    s.line(gx + 10, gy + 8, gx + 16, gy + 22, (120, 72, 30), 3)
    scene_label(s, x + 30, y + 6, "COURT", 9)


def art_tunisia(s, x, y, w, h):
    s.vgrad(x, y, w, int(h * 0.55), (160, 200, 230), (120, 170, 210))
    s.box(x, y + int(h * 0.55), w, h - int(h * 0.55), (40, 90, 150))
    s.disc(x + int(w * 0.80), y + int(h * 0.18), 11, (255, 220, 120))
    # sinking boat, tilted
    bx, by = x + int(w * 0.30), y + int(h * 0.52)
    s.poly([(bx, by), (bx + 44, by - 8), (bx + 40, by + 4), (bx + 4, by + 10)],
           (120, 72, 30))
    s.line(bx + 22, by - 6, bx + 22, by - 26, (60, 40, 20), 2)
    # waves
    for wy in (0.62, 0.72, 0.84):
        s.line(x + 4, y + int(h * wy), x + w - 4, y + int(h * wy),
               (200, 220, 240), 1)
    # life ring
    s.ring(x + int(w * 0.78), y + int(h * 0.70), 7, (255, 255, 255), 3)
    s.text(SERIF, "≥23", x + 8, y + h - 6, 22, (255, 255, 255))


def art_saudi(s, x, y, w, h):
    s.vgrad(x, y, w, h, (12, 18, 44), (30, 44, 88))
    for sx, sy in ((0.14, 0.16), (0.34, 0.08), (0.58, 0.14), (0.80, 0.10),
                   (0.92, 0.24), (0.46, 0.22)):
        s.disc(x + int(w * sx), y + int(h * sy), 1, (255, 255, 255))
    # interceptor arc + burst
    bx, by = x + int(w * 0.55), y + int(h * 0.30)
    s.line(x + int(w * 0.10), y + int(h * 0.85), bx, by, (255, 200, 80), 2)
    for dx, dy in ((-10, 0), (10, 0), (0, -10), (0, 10), (-7, -7), (7, -7),
                   (-7, 7), (7, 7)):
        s.line(bx, by, bx + dx, by + dy, (255, 220, 120), 2)
    s.disc(bx, by, 4, (255, 240, 160))
    # city lights below
    for i in range(8):
        s.box(x + 6 + i * int((w - 12) / 8), y + h - 10, 5, 4,
              (255, 200, 90))
    scene_label(s, x + 30, y + 6, "01:04 GMT", 9)


def art_syria(s, x, y, w, h):
    s.vgrad(x, y, w, h, (200, 210, 225), (170, 180, 195))
    s.poly([(x, y + int(h * 0.55)), (x + int(w * 0.35), y + int(h * 0.30)),
            (x + int(w * 0.70), y + int(h * 0.55))], (120, 105, 80))
    s.poly([(x, y + int(h * 0.62)), (x + int(w * 0.55), y + int(h * 0.38)),
            (x + w, y + int(h * 0.62)), (x + w, y + h), (x, y + h)],
           (90, 78, 58))
    s.text(SERIF, "6", x + int(w * 0.50), y + int(h * 0.52), 34,
           (255, 255, 255), align="c")
    scene_label(s, x + 30, y + 6, "YARMOUK BASIN", 9)


def art_yoon(s, x, y, w, h):
    s.vgrad(x, y, w, h, (225, 228, 236), (195, 200, 212))
    # scales of justice
    cx, cy = x + w // 2, y + int(h * 0.30)
    s.line(cx, cy, cx, cy + 34, (24, 38, 66), 3)
    s.line(cx - 22, cy + 4, cx + 22, cy + 4, (24, 38, 66), 2)
    s.line(cx - 22, cy + 4, cx - 22, cy + 16, (24, 38, 66), 1)
    s.line(cx + 22, cy + 4, cx + 22, cy + 16, (24, 38, 66), 1)
    s.tri([(cx - 30, cy + 16), (cx - 14, cy + 16), (cx - 22, cy + 26)],
          (198, 158, 60))
    s.tri([(cx + 14, cy + 16), (cx + 30, cy + 16), (cx + 22, cy + 26)],
          (198, 158, 60))
    s.text(SERIF, "30→23", x + w // 2, y + int(h * 0.86), 24, (24, 38, 66),
           align="c")
    scene_label(s, x + 30, y + 6, "SEOUL HIGH COURT", 8)


def art_sydney(s, x, y, w, h):
    s.vgrad(x, y, w, h, (255, 200, 110), (255, 150, 70))
    s.disc(x + int(w * 0.74), y + int(h * 0.28), 16, (255, 235, 150))
    # opera-house-like sails
    s.poly([(x + int(w * 0.10), y + int(h * 0.78)),
            (x + int(w * 0.22), y + int(h * 0.42)),
            (x + int(w * 0.34), y + int(h * 0.78))], (245, 245, 240))
    s.poly([(x + int(w * 0.30), y + int(h * 0.78)),
            (x + int(w * 0.44), y + int(h * 0.52)),
            (x + int(w * 0.58), y + int(h * 0.78))], (235, 235, 228))
    s.box(x, y + int(h * 0.78), w, h - int(h * 0.78), (60, 120, 180))
    # thermometer
    tx, ty = x + int(w * 0.86), y + int(h * 0.55)
    s.box(tx, ty, 6, 26, (255, 255, 255))
    s.box(tx + 1, ty + 8, 4, 17, (178, 32, 38))
    s.disc(tx + 3, ty + 27, 5, (178, 32, 38))
    s.text(SERIF, "41,7°C", x + 8, y + h - 6, 22, (255, 255, 255))


ART = {"f16": art_f16, "kyiv": art_kyiv, "papua": art_papua,
       "sarov": art_sarov, "shiveluch": art_shiveluch,
       "payrolls": art_payrolls, "stocks": art_stocks, "rbi": art_rbi,
       "claim": art_claim, "court": art_court, "tunisia": art_tunisia,
       "saudi": art_saudi, "syria": art_syria, "yoon": art_yoon,
       "sydney": art_sydney}

# ------------------------------------------------------------------ layout
MARGIN = 14
CW = PAGE_W - 2 * MARGIN  # 996

STATS = {1: "PILOT RESCUED", 2: "DAY OF MOURNING", 3: "62 DEAD",
         4: "5 DEAD", 5: "10 KM ASH", 6: "−6,000", 7: "KOSPI −5%",
         8: "6.00%", 9: "3 TANKERS", 10: "266 PRODUCTS", 11: "23 DEAD",
         12: "01:04 GMT", 13: "6 DEAD", 14: "30 → 23", 15: "41.7°C"}

WHY = {1: "The strait carries a fifth of the world's oil.",
       2: "Prosecutor's count: 14 dead, 88 hurt.",
       3: "11,111 displaced; the toll is still rising."}


def _right_chip(s, right, y, label, size=8):
    f = face(SANS)
    w = int(f.width(label, size)) + 10
    s.box(right - w, y, w, size + 6, CHIP_FILL[label])
    f.draw(s, label, right - w + 5, y + size + 1, size, (255, 255, 255))
    return w


def _right_banner(s, right, y, text, size=9):
    f = face(SANS)
    w = int(f.width(text, size)) + 10
    s.box(right - w, y, w, size + 6, INK)
    f.draw(s, text, right - w + 5, y + size + 1, size, (255, 255, 255))
    return w


def _disc_num(s, cx, cy, n, r, size):
    s.disc(cx, cy, r, RED)
    face(SANS).draw(s, str(n), cx, cy + int(size * 0.36), size,
                    (255, 255, 255), align="c")


def paint_card(s, sc, x, y, w, h, lead=False):
    s.box(x, y, w, h, CARD)
    s.frame(x, y, w, h, LGREY, 1)
    art_h = 82 if lead else 54
    ART[sc["art"]](s, x, y, w, art_h)
    _disc_num(s, x + 15, y + 15, sc["n"], 11 if lead else 9,
              10 if lead else 8)
    _right_banner(s, x + w - 6, y + 6, STATS[sc["n"]], 9 if lead else 8)
    ty = y + art_h + 4
    face(SANS).draw(s, sc["region"] + " · " + sc["topic"], x + 6, ty + 9,
                    9 if lead else 8, RED)
    ty += 13 if lead else 11
    f = face(SERIF)
    head_size = 20 if lead else 13
    lh = 23 if lead else 16
    lines = f.wrap(sc["head"], head_size, w - 12, 2)
    for ln in lines:
        f.draw(s, ln, x + 6, ty + head_size - 2, head_size, INK)
        ty += lh
    ty += 2
    df = face(SANS_R)
    deck_size = 10 if lead else 9
    dlh = 12 if lead else 11
    dlines = df.wrap(sc["deck"], deck_size, w - 12, 2)
    for ln in dlines:
        df.draw(s, ln, x + 6, ty + deck_size - 1, deck_size, (40, 40, 40))
        ty += dlh
    if lead:
        face(SANS).draw(s, "WHY IT MATTERS", x + 6, ty + 8, 8, RED)
        wl = int(face(SANS).width("WHY IT MATTERS  ", 8)) + 6
        face(SANS_R).draw(s, WHY[sc["n"]], x + wl, ty + 8, 9, (40, 40, 40))
        ty += 11
    face(SANS_R).draw(s, "Fri 4 Dec · " + sc["src"], x + 6, y + h - 7, 8,
                      GREY)
    _right_chip(s, x + w - 6, y + h - 15, sc["chip"], 8)


def paint_masthead(s):
    s.box(0, 0, PAGE_W, 56, (14, 18, 34))
    face(SERIF).draw(s, "THE WORLD IN ONE DAY", MARGIN, 40, 34,
                     (255, 255, 255))
    face(SERIF).draw(s, "FRIDAY 4 DECEMBER 2026", PAGE_W - MARGIN, 26, 16,
                     (255, 255, 255), align="r")
    face(SANS).draw(s, "36 STORIES · 15 SCENES · 6 CONTINENTS",
                    PAGE_W - MARGIN, 44, 9, GOLD, align="r")
    s.box(0, 56, PAGE_W, 2, RED)


def paint_ticker(s):
    s.box(0, 58, PAGE_W, 20, RED)
    face(SANS).draw(s, TICKER, PAGE_W // 2, 72, 11, (255, 255, 255),
                    align="c")


def paint_strip(s):
    y, h = 78, 48
    s.box(MARGIN, y, 90, h, RED)
    face(SANS).draw(s, "FRIDAY'S", MARGIN + 8, y + 20, 10, (255, 255, 255))
    face(SANS).draw(s, "NUMBERS", MARGIN + 8, y + 36, 10, (255, 255, 255))
    cw = (CW - 90) / 7.0
    for i, (num, lab) in enumerate(STRIP):
        cx = MARGIN + 90 + i * cw
        if i:
            s.box(int(cx), y + 6, 1, h - 12, LGREY)
        face(SERIF).draw(s, num, cx + cw / 2, y + 28, 20, INK, align="c")
        face(SANS_R).draw(s, lab, cx + cw / 2, y + 42, 8, GREY, align="c")


# ------------------------------------------------------------------ map
def load_land():
    with open(os.path.join(_HERE, "ne110m-land.geojson")) as f:
        gj = json.load(f)
    polys = []
    for feat in gj["features"]:
        g = feat["geometry"]
        if g["type"] == "Polygon":
            polys.append(g["coordinates"])
        elif g["type"] == "MultiPolygon":
            polys.extend(g["coordinates"])
    return polys


MAP_X, MAP_Y, MAP_W, MAP_H = 20, 794, 318, 118
MAP_LON0, MAP_LON1 = -180.0, 180.0
MAP_LAT0, MAP_LAT1 = 80.0, -54.0


def proj(lon, lat):
    px = MAP_X + (lon - MAP_LON0) / (MAP_LON1 - MAP_LON0) * MAP_W
    py = MAP_Y + (MAP_LAT0 - lat) / (MAP_LAT0 - MAP_LAT1) * MAP_H
    return px, py


# pins: (n, lon, lat, red?, disc offset or None, true dot or None)
# disc positions were solved so every pair of disc centres is >=14 px
# apart; leaders point at the true dot where a disc had to move.
PINS = [
    (1, 56.6, 26.6, True, None, None),
    (2, 30.5, 50.4, True, None, None),
    (3, 138.9, -4.1, True, None, None),
    (4, 43.3, 54.9, False, (49.5, 63.9), (43.3, 54.9)),
    (5, 161.4, 56.6, False, None, None),
    (6, -77.0, 38.9, False, None, None),
    (7, 127.0, 37.5, False, None, None),
    (8, 72.8, 19.1, False, None, None),
    (9, 56.6, 26.6, False, (69.75, 0.7), (56.6, 26.6)),
    (10, 151.2, -33.9, False, (135.0, -25.7), (151.2, -33.9)),
    (11, 11.1, 35.5, False, None, None),
    (12, 46.7, 24.6, False, (45.0, 11.2), (46.7, 24.6)),
    (13, 36.0, 32.7, False, None, None),
    (14, 127.0, 37.5, False, (127.0, 54.6), (127.0, 37.5)),
    (15, 151.2, -33.9, False, None, None),
]


def _draw_land(s, polys, sea, land):
    s.box(MAP_X, MAP_Y, MAP_W, MAP_H, sea)
    for rings in polys:
        for ri, ring in enumerate(rings):
            pts = [proj(lon, lat) for lon, lat in ring]
            if len(pts) > 400:
                pts = pts[::2]
            s.poly(pts, land if ri == 0 else sea)


def _enlarged_island(s, polys, clon, clat, k, land, outline):
    """Draw one island polygon enlarged k times around its centroid,
    so Papua / Madagascar read at this scale (callout, as in the
    team's Yuri fix)."""
    best = None
    best_d = 1e9
    for rings in polys:
        ring = rings[0]
        cx = sum(p[0] for p in ring) / len(ring)
        cy = sum(p[1] for p in ring) / len(ring)
        d = abs(cx - clon) + abs(cy - clat)
        if d < best_d:
            best_d = d
            best = ring
    if best is None:
        return
    pts = [proj(lon, lat) for lon, lat in best]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    big = [(cx + (px - cx) * k, cy + (py - cy) * k) for px, py in pts]
    s.poly(big, land)
    for i in range(len(big)):
        ax, ay = big[i]
        bx, by = big[(i + 1) % len(big)]
        s.line(ax, ay, bx, by, outline, 1)


def paint_map(s, polys):
    x, y, w, h = MARGIN, 776, 330, 150
    s.box(x, y, w, h, CARD)
    s.frame(x, y, w, h, LGREY, 1)
    face(SANS).draw(s, "WHERE IT HAPPENED", x + 6, y + 13, 10, INK)
    face(SANS_R).draw(s, "PINS 1–15", x + w - 6, y + 13, 8, GREY,
                      align="r")
    _draw_land(s, polys, (205, 225, 238), (232, 222, 196))
    _enlarged_island(s, polys, 141.0, -5.0, 2.4, (232, 222, 196),
                     (150, 140, 110))
    _enlarged_island(s, polys, 47.0, -19.0, 2.6, (232, 222, 196),
                     (150, 140, 110))
    # leaders first (under the discs)
    for n, lon, lat, red, off, dot in PINS:
        if off is not None:
            dx, dy = proj(*off)
            tx, ty = proj(*dot)
            s.line(dx, dy, tx, ty, INK, 1)
            s.disc(tx, ty, 2, RED if red else NAVY)
    for n, lon, lat, red, off, dot in PINS:
        cx, cy = proj(*(off if off is not None else (lon, lat)))
        col = RED if red else NAVY
        s.disc(cx, cy, 6, col)
        s.ring(cx, cy, 6, (255, 255, 255), 1)
        face(SANS).draw(s, str(n), cx, cy + 3, 7 if n >= 10 else 8,
                        (255, 255, 255), align="c")
    # legend
    ly = y + h - 12
    s.disc(x + 12, ly - 2, 4, RED)
    face(SANS_R).draw(s, "red = the three lead stories", x + 20, ly + 2,
                      8, (40, 40, 40))
    s.disc(x + 168, ly - 2, 4, NAVY)
    face(SANS_R).draw(s, "navy = stories 4–15", x + 176, ly + 2, 8,
                      (40, 40, 40))


def paint_also(s):
    x, y, w, h = 352, 776, 658, 150
    s.box(x, y, w, h, NAVY)
    face(SANS).draw(s, "ALSO ON FRIDAY 4 DECEMBER", x + 8, y + 14, 10,
                    (255, 255, 255))
    face(SANS_R).draw(s, "stories 16–36", x + w - 8, y + 14, 8, GOLD,
                      align="r")
    cols = [ALSO[:11], ALSO[11:]]
    for ci, col in enumerate(cols):
        cx = x + 8 + ci * 324
        for i, item in enumerate(col):
            iy = y + 26 + i * 11
            num = str(16 + ci * 11 + i)
            face(SANS).draw(s, num, cx, iy + 8, 9, GOLD)
            f = face(SANS_R)
            lines = f.wrap(item, 8.5, 296, 1)
            f.draw(s, lines[0] if lines else "", cx + 22, iy + 8, 8.5,
                   (235, 235, 235))


def paint_datecheck(s):
    y, h = 926, 50
    s.box(MARGIN, y, CW, h, CREAM)
    s.frame(MARGIN, y, CW, h, LGREY, 1)
    face(SANS).draw(s, "DATE CHECK", MARGIN + 8, y + 16, 10, RED)
    f = face(SANS_R)
    text = " · ".join(DATECHECK)
    lines = f.wrap(text, 9, CW - 116, 3)
    ly = y + 13
    for ln in lines:
        f.draw(s, ln, MARGIN + 108, ly + 9, 9, (40, 40, 40))
        ly += 12


def paint_footer(s):
    y = 976
    lx = MARGIN
    for label, defi in (("OFFICIAL", "authority's own figures"),
                        ("CONFIRMED", "two or more outlets"),
                        ("REPORTED", "one source's account"),
                        ("CLAIM", "one party, unverified")):
        f = face(SANS)
        w = int(f.width(label, 8)) + 10
        s.box(lx, y + 6, w, 14, CHIP_FILL[label])
        f.draw(s, label, lx + 5, y + 15, 8, (255, 255, 255))
        lx += w + 4
        face(SANS_R).draw(s, defi, lx, y + 14, 9, (40, 40, 40))
        lx += int(face(SANS_R).width(defi, 9)) + 14
    face(SANS_R).draw(
        s, "Drawings are illustrations, not photos · Times are UTC · "
           "THE WORLD IN ONE DAY — Hana Haruna",
        MARGIN, y + 32, 9, GREY)


# ------------------------------------------------------------------ compose
def compose():
    s = Sheet()
    paint_masthead(s)
    paint_ticker(s)
    paint_strip(s)
    # lead row: 3 cards
    lx, ly, lh = MARGIN, 126, 196
    for i, sc in enumerate(SCENES[:3]):
        paint_card(s, sc, [14, 349, 683][i], ly, [327, 326, 327][i], lh,
                   lead=True)
    # 12 small cards: 3 rows x 4
    sw = (CW - 24) / 4.0
    for r in range(3):
        for c in range(4):
            sc = SCENES[3 + r * 4 + c]
            paint_card(s, sc, int(MARGIN + c * (sw + 8)),
                       322 + r * 154, int(sw), 146)
    polys = load_land()
    paint_map(s, polys)
    paint_also(s)
    paint_datecheck(s)
    paint_footer(s)
    return s


def main(argv=None):
    out = None
    if argv:
        for i, a in enumerate(argv):
            if a == "--out" and i + 1 < len(argv):
                out = argv[i + 1]
    sheet = compose()
    path, size = write_entry(sheet, out)
    import hashlib
    data = sheet.png_bytes()
    print("wrote %s (%d bytes, sha256 %s)" % (
        path, size, hashlib.sha256(data).hexdigest()))
    print("page %dx%d, stories %d (scenes %d + ALSO %d), "
          "date-check %d" % (PAGE_W, PAGE_H, len(SCENES) + len(ALSO),
                             len(SCENES), len(ALSO), len(DATECHECK)))


if __name__ == "__main__":
    main(sys.argv[1:])
