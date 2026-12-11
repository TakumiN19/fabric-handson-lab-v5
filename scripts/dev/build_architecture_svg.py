#!/usr/bin/env python3
"""Generate labs/images/v5-overall-architecture.svg (README の全体アーキテクチャ図).

The diagram is drawn from code so that it stays consistent and reviewable:

* All text is converted to glyph outlines (BIZ UDPGothic / BIZ UDGothic, SIL OFL 1.1),
  so the SVG renders identically on GitHub (light / dark), VS Code and browsers
  without depending on installed fonts.
* A layout lint runs before writing: text must stay inside its card, nothing may
  overlap, connectors must not cross labels, cards or each other, and text
  contrast must meet WCAG AA. The build fails instead of writing a broken image.

Usage (maintainers only; participants never need this):

    python3 -m pip install fonttools
    python3 scripts/dev/build_architecture_svg.py           # lint and write the SVG
    python3 scripts/dev/build_architecture_svg.py --check   # lint and compare only

Fonts are cached in .lab/fonts/ (gitignored) and downloaded from google/fonts on
first use. Edit the layout in this file, run it, and commit both this file and
the generated SVG. Lab 12 (Microsoft Foundry) is drawn as a dashed extension
column so that it can be promoted to a regular lab without redrawing Fabric.
"""

from __future__ import annotations

import argparse
import math
import sys
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "labs" / "images" / "v5-overall-architecture.svg"
FONT_DIR = ROOT / ".lab" / "fonts"
FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/{family}/{name}.ttf"
FONT_FILES = {
    "r": ("bizudpgothic", "BIZUDPGothic-Regular"),
    "b": ("bizudpgothic", "BIZUDPGothic-Bold"),
    "m": ("bizudgothic", "BIZUDGothic-Regular"),
    "mb": ("bizudgothic", "BIZUDGothic-Bold"),
}
UNIT = 100  # glyph outlines are stored in 1/100 em
ASC, DESC = 0.88, 0.12  # BIZ UD fonts: ascender 1802 / descender 246 of 2048 units
MIN_TEXT = 14

# ---------------------------------------------------------------- palette
TEXT, MUTED, BORDER, WHITE = "#1F2328", "#59636E", "#D0D7DE", "#FFFFFF"
SLATE, SLATE_BG = "#57606A", "#F6F8FA"
TEAL, TEAL_BG = "#0F766E", "#F0FAF8"
INDIGO, INDIGO_BG = "#4338CA", "#F4F4FE"
BLUE, BLUE_BG = "#0969DA", "#F1F7FF"
ORANGE, ORANGE_BG = "#BC4C00", "#FFF6EF"
PURPLE, PURPLE_TEXT, PURPLE_BG = "#8250DF", "#6639BA", "#FAF7FF"
DARK, DARK_CARD, DARK_BORDER = "#0D1117", "#161B22", "#30363D"
DARK_TEXT, DARK_MUTED, DARK_GREEN, DARK_CODE = "#F0F6FC", "#C9D1D9", "#7EE787", "#A5D6FF"

# connector style -> (color, dash)
FLOW = {
    "data": (MUTED, None),
    "semantic": (INDIGO, None),
    "mcp": (BLUE, None),
    "lab12": (PURPLE, "7 5"),
}
ARROW_LEN, ARROW_HALF = 10.0, 5.0

# 24x24 stroke icons drawn in white on a colored tile
ICONS = {
    "terminal": '<rect x="2.5" y="4" width="19" height="16" rx="2.5"/><path d="M7 9.5l3 2.5-3 2.5M12.5 15h4.5"/>',
    "person": '<circle cx="12" cy="8" r="3.6"/><path d="M5 20.5c0-4 3.1-6.6 7-6.6s7 2.6 7 6.6"/>',
    "file": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    "cloud": '<path d="M7.2 18.5h10.3a4 4 0 0 0 .5-7.97A6 6 0 0 0 6.6 9.3a4.6 4.6 0 0 0 .6 9.2z"/>',
    "lakehouse": '<path d="M4 11l8-6 8 6"/><path d="M6.5 9.5V15h11V9.5"/>'
    '<path d="M3 19.2c1.5-1.2 3-1.2 4.5 0s3 1.2 4.5 0 3-1.2 4.5 0 3 1.2 4.5 0"/>',
    "warehouse": '<rect x="9" y="9" width="6" height="6" rx="1"/><circle cx="4.5" cy="4.5" r="2"/>'
    '<circle cx="19.5" cy="4.5" r="2"/><circle cx="4.5" cy="19.5" r="2"/><circle cx="19.5" cy="19.5" r="2"/>'
    '<path d="M6 6l3 3M18 6l-3 3M6 18l3-3M18 18l-3-3"/>',
    "model": '<path d="M17.5 5H6.5l6 7-6 7h11"/>',
    "graph": '<circle cx="12" cy="5.5" r="2.6"/><circle cx="5.5" cy="17.5" r="2.6"/><circle cx="18.5" cy="17.5" r="2.6"/>'
    '<path d="M10.7 7.8l-3.9 7.4M13.3 7.8l3.9 7.4M8.1 17.5h7.8"/>',
    "agent": '<path d="M4 5h16v11H9.5L4 20z"/><path d="M8.5 10.5h.01M12 10.5h.01M15.5 10.5h.01" stroke-width="2.6"/>',
    "chart": '<path d="M4 20h16M7.5 16v-5M12 16V6.5M16.5 16v-7.5"/>',
    "app": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M3 8.5h18M7 12.5h4.5M7 16h4.5M14.5 12.5h3v3.5h-3z"/>',
    "db": '<ellipse cx="12" cy="6" rx="7" ry="2.8"/><path d="M5 6v12c0 1.6 3.1 2.8 7 2.8s7-1.2 7-2.8V6"/>'
    '<path d="M5 12c0 1.6 3.1 2.8 7 2.8s7-1.2 7-2.8"/>',
    "foundry": '<path d="M12 2.8l8 4.6v9.2l-8 4.6-8-4.6V7.4z"/><circle cx="12" cy="12" r="3"/>',
    "check": '<circle cx="12" cy="12" r="8.6"/><path d="M8 12.3l2.7 2.7 5.3-5.4"/>',
    "book": '<path d="M4 5.6c2.6-1 5.4-1 8 .5 2.6-1.5 5.4-1.5 8-.5v13.3c-2.6-1-5.4-1-8 .5-2.6-1.5-5.4-1.5-8-.5z"/><path d="M12 6.1v13.3"/>',
    "plug": '<path d="M9 3v5M15 3v5M6.5 8h11v3.5a5.5 5.5 0 0 1-11 0zM12 17v4"/>',
    "globe": '<circle cx="12" cy="12" r="8.6"/><path d="M3.4 12h17.2M12 3.4c2.5 2.4 3.8 5.3 3.8 8.6s-1.3 6.2-3.8 8.6'
    'c-2.5-2.4-3.8-5.3-3.8-8.6s1.3-6.2 3.8-8.6z"/>',
    "package": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
    "code": '<path d="M8.5 7L4 12l4.5 5M15.5 7L20 12l-4.5 5M13.5 5l-3 14"/>',
}


def _n(v: float) -> str:
    """Format a coordinate with at most 2 decimals and no trailing zeros."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def _n1(v: float) -> str:
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def plain(s: str) -> str:
    """Strip the inline markup (`code`, **bold**) used by text labels."""
    return s.replace("`", "").replace("**", "")


def _download(family: str, name: str, path: Path) -> None:
    url = FONT_URL.format(family=family, name=name)
    print(f"downloading {url}", file=sys.stderr)
    path.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as response:  # noqa: S310 - fixed https URL
        data = response.read()
    if not data.startswith(b"\x00\x01\x00\x00"):
        raise SystemExit(f"unexpected font data from {url}")
    path.write_bytes(data)


class Fonts:
    """Glyph outlines and advances for the four BIZ UD faces (r, b, m, mb)."""

    def __init__(self) -> None:
        try:
            from fontTools.ttLib import TTFont
        except ImportError as exc:  # pragma: no cover - maintainer tooling
            raise SystemExit("fonttools is required: python3 -m pip install fonttools") from exc
        self._faces: dict[str, dict] = {}
        for key, (family, name) in FONT_FILES.items():
            path = FONT_DIR / f"{name}.ttf"
            if not path.exists():
                _download(family, name, path)
            font = TTFont(str(path))
            self._faces[key] = {
                "name": name,
                "cmap": font.getBestCmap(),
                "glyphs": font.getGlyphSet(),
                "hmtx": font["hmtx"],
                "upm": font["head"].unitsPerEm,
            }
        self._ids: dict[tuple[str, str], str | None] = {}
        self.defs: list[str] = []

    def _glyph(self, key: str, ch: str) -> str:
        face = self._faces[key]
        name = face["cmap"].get(ord(ch))
        if name is None:
            raise SystemExit(f"{face['name']} has no glyph for {ch!r} (U+{ord(ch):04X})")
        return name

    def advance(self, key: str, ch: str) -> float:
        """Advance width in em."""
        face = self._faces[key]
        return face["hmtx"][self._glyph(key, ch)][0] / face["upm"]

    def ref(self, key: str, ch: str) -> str | None:
        """Return the <defs> id of the glyph outline (None for blank glyphs)."""
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen

        name = self._glyph(key, ch)
        if (key, name) not in self._ids:
            face = self._faces[key]
            pen = SVGPathPen(face["glyphs"], ntos=_n1)
            scale = UNIT / face["upm"]
            face["glyphs"][name].draw(TransformPen(pen, (scale, 0, 0, -scale, 0, 0)))
            d = pen.getCommands()
            gid = None
            if d:
                gid = f"g{len(self.defs)}"
                self.defs.append(f'<path id="{gid}" d="{d}"/>')
            self._ids[(key, name)] = gid
        return self._ids[(key, name)]


def parse_rich(text: str, bold: bool = False) -> list[tuple[str, str]]:
    """Split `code` (monospace) and **bold** markup into (text, face) runs."""
    runs: list[tuple[str, str]] = []
    mono, strong, buf, i = False, bold, "", 0

    def flush() -> None:
        nonlocal buf
        if buf:
            runs.append((buf, ("mb" if strong else "m") if mono else ("b" if strong else "r")))
            buf = ""

    while i < len(text):
        if text.startswith("**", i):
            flush()
            strong = not strong
            i += 2
        elif text[i] == "`":
            flush()
            mono = not mono
            i += 1
        else:
            buf += text[i]
            i += 1
    flush()
    return runs


@dataclass
class Box:
    id: str
    x: float
    y: float
    w: float
    h: float
    kind: str  # region | card | sub | pill | icon | text
    parent: str | None = None
    fill: str | None = None
    contain: bool = True
    color: str = ""
    size: float = 0.0
    bold: bool = False
    label: str = ""

    @property
    def x2(self) -> float:
        return self.x + self.w

    @property
    def y2(self) -> float:
        return self.y + self.h


@dataclass
class Wire:
    id: str
    pts: list[tuple[float, float]]
    allow: set[str] = field(default_factory=set)  # cards the wire may pass through
    labels: set[str] = field(default_factory=set)  # pills that label this wire


def _rounded_path(pts: list[tuple[float, float]], radius: float = 8.0) -> str:
    """Polyline with rounded elbows."""
    d = [f"M{_n(pts[0][0])} {_n(pts[0][1])}"]
    last = len(pts) - 1
    for i in range(1, last):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        l1, l2 = math.hypot(x1 - x0, y1 - y0), math.hypot(x2 - x1, y2 - y1)
        r = min(radius, l1 * (1.0 if i == 1 else 0.5), l2 * (1.0 if i + 1 == last else 0.5))
        ax, ay = x1 - (x1 - x0) / l1 * r, y1 - (y1 - y0) / l1 * r
        bx, by = x1 + (x2 - x1) / l2 * r, y1 + (y2 - y1) / l2 * r
        d.append(f"L{_n(ax)} {_n(ay)}Q{_n(x1)} {_n(y1)} {_n(bx)} {_n(by)}")
    d.append(f"L{_n(pts[last][0])} {_n(pts[last][1])}")
    return "".join(d)


def _seg_hits_rect(p: tuple[float, float], q: tuple[float, float], b: Box, pad: float) -> bool:
    """Liang-Barsky: does segment pq enter the rectangle grown by pad (shrunk if negative)?"""
    x0, y0, x1, y1 = b.x - pad, b.y - pad, b.x2 + pad, b.y2 + pad
    if x1 <= x0 or y1 <= y0:
        return False
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if qq <= 0:
                return False
        else:
            t = qq / pp
            if pp < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 >= t1:
                return False
    return t0 < t1


def _orient(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return 0.0 if abs(v) < 1e-9 else v


def _segments_cross(p1, p2, q1, q2) -> bool:
    """Proper crossing or collinear overlap; touching at an end point is allowed."""
    o1, o2 = _orient(p1, p2, q1), _orient(p1, p2, q2)
    o3, o4 = _orient(q1, q2, p1), _orient(q1, q2, p2)
    if o1 * o2 < 0 and o3 * o4 < 0:
        return True
    if o1 == o2 == o3 == o4 == 0:
        axis = 0 if abs(p2[0] - p1[0]) >= abs(p2[1] - p1[1]) else 1
        a0, a1 = sorted((p1[axis], p2[axis]))
        b0, b1 = sorted((q1[axis], q2[axis]))
        return min(a1, b1) - max(a0, b0) > 1e-6
    return False


def _luminance(color: str) -> float:
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(fg: str, bg: str) -> float:
    hi, lo = sorted((_luminance(fg), _luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _overlap(a: Box, b: Box, gap: float) -> bool:
    return a.x < b.x2 + gap and b.x < a.x2 + gap and a.y < b.y2 + gap and b.y < a.y2 + gap


class Svg:
    LAYERS = ("bg", "region", "line", "card", "sub", "over", "pill", "icon", "text")

    def __init__(self, fonts: Fonts, width: float, height: float, background: str = WHITE) -> None:
        self.fonts, self.w, self.h, self.background = fonts, width, height, background
        self.layers: dict[str, list[str]] = {k: [] for k in self.LAYERS}
        self.boxes: dict[str, Box] = {}
        self.texts: list[Box] = []
        self.wires: dict[str, Wire] = {}
        self._seq = 0

    def _id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}{self._seq}"

    # ------------------------------------------------------------ measuring
    def measure(self, text: str, size: float, bold: bool = False) -> float:
        return sum(self.fonts.advance(face, ch) for run, face in parse_rich(text, bold) for ch in run) * size

    # ------------------------------------------------------------ primitives
    def rect(self, x, y, w, h, *, fill, stroke=None, r=10.0, sw=1.0, dash=None, layer="card", kind="card",
             parent=None, id=None, contain=True, label=""):
        attrs = f'x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" rx="{_n(r)}" fill="{fill}"'
        if stroke:
            attrs += f' stroke="{stroke}" stroke-width="{_n(sw)}"'
            if dash:
                attrs += f' stroke-dasharray="{dash}"'
        self.layers[layer].append(f"<rect {attrs}/>")
        bid = id or self._id(kind)
        if bid in self.boxes:
            raise SystemExit(f"duplicate box id {bid}")
        self.boxes[bid] = Box(bid, x, y, w, h, kind, parent, fill, contain, label=label or bid)
        return bid

    def text(self, x, baseline, s, *, size=15.0, color=TEXT, bold=False, anchor="start", owner=None):
        runs = parse_rich(s, bold)
        width = sum(self.fonts.advance(face, ch) for run, face in runs for ch in run) * size
        x0 = x - width / 2 if anchor == "middle" else x - width if anchor == "end" else x
        pen, uses = 0.0, []
        for run, face in runs:
            for ch in run:
                gid = self.fonts.ref(face, ch)
                if gid:
                    uses.append(f'<use xlink:href="#{gid}" x="{_n1(pen)}"/>')
                pen += self.fonts.advance(face, ch) * UNIT
        self.layers["text"].append(
            f'<g fill="{color}" transform="translate({_n(x0)} {_n(baseline)}) scale({size / UNIT:.4g})">'
            + "".join(uses) + "</g>"
        )
        self.texts.append(Box(self._id("t"), x0, baseline - ASC * size, width, size, "text", owner,
                              color=color, size=size, bold=bold or "**" in s, label=plain(s)))
        return width

    def para(self, x, y, items, *, owner, size=15.0, color=TEXT, bold=False, lh=None):
        """Stack lines from top y. Items are str or (str, options); returns the bottom y."""
        for item in items:
            s, opt = (item, {}) if isinstance(item, str) else item
            sz = opt.get("size", size)
            step = opt.get("lh", lh if (lh and sz == size) else round(sz * 1.45))
            y += opt.get("gap", 0)
            baseline = y + (step - sz) / 2 + ASC * sz
            self.text(x + opt.get("dx", 0), baseline, s, size=sz, color=opt.get("color", color),
                      bold=opt.get("bold", bold), owner=owner)
            y += step
        return y

    def wire(self, pts, style="data", *, arrow=True, start_arrow=False, allow=(), layer="line", width=1.8):
        color, dash = FLOW[style]
        pts = [(float(x), float(y)) for x, y in pts]
        draw = list(pts)

        def head(tip, prev):
            (tx, ty), (px, py) = tip, prev
            length = math.hypot(tx - px, ty - py)
            ux, uy = (tx - px) / length, (ty - py) / length
            bx, by = tx - ux * ARROW_LEN, ty - uy * ARROW_LEN
            nx, ny = -uy * ARROW_HALF, ux * ARROW_HALF
            self.layers[layer].append(
                f'<path d="M{_n(tx)} {_n(ty)}L{_n(bx + nx)} {_n(by + ny)}L{_n(bx - nx)} {_n(by - ny)}Z" fill="{color}"/>'
            )
            return (tx - ux * (ARROW_LEN - 1.5), ty - uy * (ARROW_LEN - 1.5))

        if arrow:
            draw[-1] = head(pts[-1], pts[-2])
        if start_arrow:
            draw[0] = head(pts[0], pts[1])
        attrs = f'fill="none" stroke="{color}" stroke-width="{_n(width)}" stroke-linecap="butt" stroke-linejoin="round"'
        if dash:
            attrs += f' stroke-dasharray="{dash}"'
        self.layers[layer].insert(len(self.layers[layer]) - int(arrow) - int(start_arrow),
                                  f'<path d="{_rounded_path(draw)}" {attrs}/>')
        wid = self._id("w")
        self.wires[wid] = Wire(wid, pts, set(allow))
        return wid

    def pill(self, cx, cy, label, *, color, fill=WHITE, stroke=None, size=14.0, bold=True, wire=None,
             parent=None, padx=9.0, h=24.0, contain=True, layer="pill", dash=None):
        w = self.measure(label, size, bold) + 2 * padx
        bid = self.rect(cx - w / 2, cy - h / 2, w, h, fill=fill, stroke=stroke or color, r=h / 2, layer=layer,
                        kind="pill", parent=parent, contain=contain, label=plain(label), dash=dash)
        self.text(cx, cy + 0.38 * size, label, size=size, color=color, bold=bold, anchor="middle", owner=bid)
        if wire:
            self.wires[wire].labels.add(bid)
        return bid

    def badge(self, right, top, label, *, color, fill=WHITE, parent, size=14.0, h=24.0):
        """Right-aligned rounded label such as 'Lab 05'; returns its left x."""
        w = self.measure(label, size, True) + 18
        self.pill(right - w / 2, top + h / 2, label, color=color, fill=fill, stroke=color, size=size,
                  parent=parent, h=h)
        return right - w

    def icon(self, name, x, y, *, color, parent, size=32.0):
        self.rect(x, y, size, size, fill=color, r=8, layer="icon", kind="icon", parent=parent, label=f"icon:{name}")
        scale = (size - 8) / 24
        self.layers["icon"].append(
            f'<g transform="translate({_n(x + 4)} {_n(y + 4)}) scale({scale:.4g})" fill="none" stroke="#FFFFFF" '
            f'stroke-width="{_n(2 / scale)}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>'
        )

    def head(self, x, y, w, *, owner, icon, color, title, sub=None, badge=None, pad=12.0, title_size=17.0,
             sub_color=MUTED, title_color=TEXT, badge_color=None, badge_fill=WHITE):
        """Icon tile + title (+ subtitle) + optional right badge; returns the y below the header.

        The badge sits beside the title line, so a long subtitle may run underneath it.
        """
        self.icon(icon, x + pad, y + pad, color=color, parent=owner)
        tx = x + pad + 42
        if sub:
            self.text(tx, y + pad + 15, title, size=title_size, color=title_color, bold=True, owner=owner)
            self.text(tx, y + pad + 34, sub, size=14, color=sub_color, owner=owner)
            bottom, badge_top = y + pad + 36, y + pad - 4
        else:
            self.text(tx, y + pad + 16 + 0.38 * title_size, title, size=title_size, color=title_color, bold=True,
                      owner=owner)
            bottom, badge_top = y + pad + 32, y + pad + 6
        if badge:
            self.badge(x + w - pad, badge_top, badge, color=badge_color or color, fill=badge_fill, parent=owner,
                       h=20)
        return bottom

    # ------------------------------------------------------------ lint
    def _chain(self, bid: str | None) -> set[str]:
        out: set[str] = set()
        while bid is not None and bid not in out:
            out.add(bid)
            bid = self.boxes[bid].parent if bid in self.boxes else None
        return out

    def _background(self, bid: str | None) -> str:
        while bid is not None:
            box = self.boxes.get(bid)
            if box is None:
                break
            if box.fill:
                return box.fill
            bid = box.parent
        return self.background

    def lint(self) -> list[str]:
        errors: list[str] = []
        canvas = Box("canvas", 0, 0, self.w, self.h, "region")
        boxes = list(self.boxes.values())
        chains = {b.id: self._chain(b.id) for b in boxes}

        def where(b: Box) -> str:
            return f"{b.kind} '{b.label}' @({b.x:.0f},{b.y:.0f},{b.w:.0f}x{b.h:.0f})"

        for b in boxes + self.texts:
            if b.parent is not None and b.parent not in self.boxes:
                errors.append(f"unknown parent {b.parent} for {where(b)}")
                continue
            if not b.contain:
                continue
            p = self.boxes[b.parent] if b.parent else canvas
            pad = 3.0
            if b.x < p.x + pad or b.y < p.y + pad - (1 if b.kind == "text" else 0) or b.x2 > p.x2 - pad \
                    or b.y2 > p.y2 - pad + (1 if b.kind == "text" else 0):
                errors.append(f"{where(b)} is not inside {where(p)}")
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                if a.id in chains[b.id] or b.id in chains[a.id]:
                    continue
                if (a.kind == "region" and not b.contain) or (b.kind == "region" and not a.contain):
                    continue  # floating tabs / pills may straddle region edges
                if _overlap(a, b, 2):
                    errors.append(f"overlap: {where(a)} / {where(b)}")
        for i, a in enumerate(self.texts):
            for b in self.texts[i + 1:]:
                if _overlap(a, b, 1):
                    errors.append(f"text overlap: {where(a)} / {where(b)}")
            owners = chains.get(a.parent, set()) if a.parent else set()
            floating = a.parent in self.boxes and not self.boxes[a.parent].contain
            for b in boxes:
                if b.id in owners or (floating and b.kind == "region"):
                    continue
                if _overlap(a, b, 1):
                    errors.append(f"text over box: {where(a)} / {where(b)}")
            bg = self._background(a.parent)
            need = 3.0 if a.size >= 24 or (a.bold and a.size >= 18.66) else 4.5
            ratio = contrast(a.color, bg)
            if ratio < need:
                errors.append(f"contrast {ratio:.2f} < {need}: {where(a)} {a.color} on {bg}")
            if a.size < MIN_TEXT:
                errors.append(f"text smaller than {MIN_TEXT}px: {where(a)}")
        segments = [(w.id, p, q) for w in self.wires.values() for p, q in zip(w.pts, w.pts[1:])]
        for wid, p, q in segments:
            wire = self.wires[wid]
            for b in boxes:
                if b.kind == "region" or b.id in wire.allow or b.id in wire.labels:
                    continue
                if _seg_hits_rect(p, q, b, -0.5):
                    errors.append(f"wire {wid} {p}->{q} crosses {where(b)}")
            for t in self.texts:
                if t.parent in wire.labels:
                    continue
                if _seg_hits_rect(p, q, t, 2.0):
                    errors.append(f"wire {wid} {p}->{q} crosses {where(t)}")
        for i, (wa, p1, p2) in enumerate(segments):
            for wb, q1, q2 in segments[i + 1:]:
                if wa != wb and _segments_cross(p1, p2, q1, q2):
                    errors.append(f"wires cross: {wa} {p1}->{p2} / {wb} {q1}->{q2}")
        return errors

    # ------------------------------------------------------------ output
    def render(self, title: str, desc: str) -> str:
        out = [
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{_n(self.w)}" height="{_n(self.h)}" viewBox="0 0 {_n(self.w)} {_n(self.h)}" '
            'role="img" aria-labelledby="arch-title arch-desc">',
            f'<title id="arch-title">{_esc(title)}</title>',
            f'<desc id="arch-desc">{_esc(desc)}</desc>',
            "<defs>" + "".join(self.fonts.defs) + "</defs>",
            f'<rect width="{_n(self.w)}" height="{_n(self.h)}" fill="{self.background}"/>',
        ]
        for layer in self.LAYERS:
            if self.layers[layer]:
                out.append(f'<g id="layer-{layer}">' + "".join(self.layers[layer]) + "</g>")
        out.append("</svg>")
        return "\n".join(out) + "\n"


# ---------------------------------------------------------------- layout
W = 1220.0
FX1, FX2 = 124.0, 900.0  # Fabric workspace boundary
LX1, LX2 = 916.0, 1200.0  # Lab 12 (Microsoft Foundry) column
BAND_GAP = 40.0  # vertical gap between bands; wire labels sit in its middle
TITLE = "Fabric ハンズオン Lab V5 全体アーキテクチャ（Lab 00〜11 と Lab 12 Microsoft Foundry 拡張）"
DESC = (
    "GitHub Codespaces 上の GitHub Copilot CLI が、仕様書・公式プラグイン・プロジェクト スキル・補助コマンドで "
    "受講者の Fabric ワークスペースを操作する。NYC Green Taxi の Parquet と共有 Blob のゾーン表を Lakehouse に取り込み、"
    "Notebook で Delta 化して Warehouse のスター スキーマを作る。Direct Lake セマンティックモデル sm_taxi と "
    "Ontology onto_taxi の 2 つの意味づけレイヤーに Data Agent を接続して比較し、Power BI レポートと Fabric App で使う。"
    "Lab 12 では Microsoft Foundry の Foundry IQ ナレッジベース・Ontology MCP サーバー・Data Agent MCP から "
    "同じ意味づけを再利用して外部 AI アプリへ拡張する。"
)


def body(svg: Svg, x: float, y: float, items, owner: str, color: str = TEXT) -> float:
    """14px body lines on a 20px grid; returns the bottom y."""
    return svg.para(x, y, items, owner=owner, size=14, color=color, lh=20)


def card_height(lines: int, header: float = 48.0) -> float:
    return header + 6 + 20 * lines + 10


def card(svg: Svg, x, y, w, h, *, parent, accent, icon, title, sub=None, badge=None, lines=(), id=None,
         title_size=17.0, stroke=None, fill=WHITE) -> str:
    cid = svg.rect(x, y, w, h, fill=fill, stroke=stroke or accent, sw=1.2, r=12, parent=parent, id=id,
                   label=plain(title))
    bottom = svg.head(x, y, w, owner=cid, icon=icon, color=accent, title=title, sub=sub, badge=badge,
                      title_size=title_size)
    if lines:
        body(svg, x + 12, bottom + 6, lines, cid)
    return cid


def boxed_list(svg: Svg, x, y, w, *, parent, title, lines, title_color, fill=WHITE, stroke=BORDER, layer="card",
               id=None, h=None) -> tuple[str, float]:
    """Small titled box (15px bold title + 14px lines); returns (id, bottom y)."""
    height = h or (6 + 22 + 20 * len(lines) + 8)
    bid = svg.rect(x, y, w, height, fill=fill, stroke=stroke, r=10, layer=layer, parent=parent, id=id,
                   label=plain(title))
    svg.para(x + 12, y + 6, [(title, {"size": 15, "bold": True, "color": title_color, "lh": 22}), *lines],
             owner=bid, size=14, lh=20)
    return bid, y + height


def section_header(svg: Svg) -> None:
    svg.text(20, 46, "Fabric × Copilot CLI ハンズオン Lab V5 — 全体アーキテクチャ", size=26, bold=True)
    svg.text(20, 74, "日本語の指示だけで Copilot CLI が Fabric を構築・検証し、2 つの意味づけレイヤーを AI とアプリで使い分ける",
             size=15, color=MUTED)
    label = "Lab 12 で Microsoft Foundry へ拡張（予定）"
    w = svg.measure(label, 14, True) + 24
    svg.pill(LX2 - w / 2, 40, label, color=PURPLE_TEXT, fill=PURPLE_BG, stroke=PURPLE, padx=12, h=28, dash="5 4")


def section_dev_plane(svg: Svg) -> float:
    y0, h = 92.0, 164.0
    plane = svg.rect(20, y0, W - 40, h, fill=DARK, r=14, layer="region", kind="region", id="plane",
                     label="dev plane")
    svg.head(20, y0, W - 40, owner=plane, icon="terminal", color="#238636",
             title="GitHub Codespaces × GitHub Copilot CLI（全 Lab 共通の開発・実行環境）",
             sub="受講者は日本語で作業を伝えるだけ。Copilot CLI が仕様書・スキル・補助コマンドで Fabric を操作",
             badge="Lab 00–01", pad=16, title_color=DARK_TEXT, sub_color=DARK_MUTED, badge_color=DARK_GREEN,
             badge_fill=DARK_CARD)
    chips = [
        ("仕様書から Notebook を生成", [("`notebooks/specs/*.md` を読み", DARK_MUTED),
                                        ("`work/notebooks/` に生成して実行", DARK_MUTED)]),
        ("公式プラグイン", [("`fabric-skills` · `powerbi-authoring`", DARK_CODE),
                         ("`rayfin`（Fabric Apps）", DARK_MUTED)]),
        ("プロジェクト スキル", [("`.github/skills/ontology-v2`", DARK_CODE),
                             ("`powerbi-digicho-dashboard-authoring`", DARK_CODE)]),
        ("補助コマンド", [("`scripts/lab.py`（確認・配置・照会）", DARK_MUTED),
                       ("`scripts/rayfin_az.py`（Rayfin 実行）", DARK_MUTED)]),
    ]
    cw, gap, cy = 278.0, 12.0, y0 + 66
    for i, (title, rows) in enumerate(chips):
        cx = 36 + i * (cw + gap)
        cid = svg.rect(cx, cy, cw, 82, fill=DARK_CARD, stroke=DARK_BORDER, r=10, parent=plane, label=title)
        svg.para(cx + 12, cy + 8, [(title, {"size": 15, "bold": True, "color": DARK_TEXT, "lh": 22}),
                                   *[(s, {"color": c}) for s, c in rows]], owner=cid, size=14, lh=20)
    rib_y = y0 + h + 12
    rib = svg.rect(20, rib_y, W - 40, 34, fill="#DAFBE1", stroke="#4AC26B", r=17, id="ribbon", label="ribbon")
    svg.text(W / 2, rib_y + 17 + 0.38 * 15, "▼ Copilot CLI が自分のワークスペースに Fabric アイテムを作成・検証する（Lab 02〜11）",
             size=15, color="#116329", bold=True, anchor="middle", owner=rib)
    return rib_y + 34


def section_sources(svg: Svg, top: float) -> dict:
    h = card_height(2)
    band = svg.rect(FX1, top, FX2 - FX1, h + 24, fill=SLATE_BG, stroke=BORDER, r=14, layer="region",
                    kind="region", id="band01", label="band 01")
    a = card(svg, 146, top + 12, 330, h, parent=band, accent=SLATE, icon="globe", title="NYC TLC 公開データ",
             sub="Green Taxi 2026 年 4 月（Parquet）", title_size=16, id="src_tlc",
             lines=["`green_tripdata_2026-04.parquet`", "44,238 行 × 21 列（原本は変更しない）"])
    b = card(svg, 492, top + 12, 354, h, parent=band, accent=SLATE, icon="cloud", title="共有 Azure Blob / ADLS Gen2",
             sub="講師が用意（読み取り専用）", title_size=16, id="src_blob",
             lines=["`Taxi_zone_lookup.csv`", "265 ゾーン（Borough・Zone）"])
    legend = svg.rect(LX1, top, LX2 - LX1, h + 24, fill=WHITE, stroke=BORDER, r=12, id="legend", label="legend")
    svg.text(LX1 + 14, top + 24, "凡例", size=15, bold=True, owner=legend)
    rows = [("data", "データの取り込み・加工"), ("semantic", "意味づけレイヤーへの接続"), ("mcp", "MCP 呼び出し"),
            ("lab12", "Lab 12 拡張（予定）")]
    for i, (style, text) in enumerate(rows):
        cy = top + 46 + i * 22
        svg.wire([(LX1 + 16, cy), (LX1 + 50, cy)], style, allow={legend}, layer="over")
        svg.text(LX1 + 60, cy + 0.38 * 14, text, size=14, owner=legend)
    return {"band": band, "a": a, "b": b, "bottom": top + h + 24}


def rail(svg: Svg, y1: float, y2: float, color: str, lines, bid: str) -> None:
    """Numbered band label on the left edge, vertically centred on its band."""
    rid = svg.rect(20, y1, 92, y2 - y1, fill=color, r=12, id=bid, label=bid)
    steps = [(s, sz, b, {24: 32, 15: 22, 14: 20}[sz]) for s, sz, b in lines]
    y = (y1 + y2) / 2 - sum(st for *_, st in steps) / 2
    for s, sz, b, st in steps:
        svg.text(66, y + (st - sz) / 2 + ASC * sz, s, size=sz, bold=b, color=WHITE, anchor="middle", owner=rid)
        y += st


def section_fabric(svg: Svg, top: float, src: dict) -> float:
    # Vertical rhythm: every band = 12 pad + cards + 12 pad, bands separated by BAND_GAP.
    b2 = top + 16
    lh_y, lh_h, sub_h = b2 + 12, 184.0, 116.0
    st = lh_y + 56  # top of the Bronze / Silver / Ontology stage boxes
    wh_y, wh_h = lh_y + lh_h + 36, card_height(5)
    b2_bot = wh_y + wh_h + 12
    b3 = b2_bot + BAND_GAP
    c3_y, c3_h = b3 + 12, card_height(6)
    b3_bot = c3_y + c3_h + 12
    b4 = b3_bot + BAND_GAP
    c4_y, c4_h = b4 + 12, card_height(2)
    b4_bot = c4_y + c4_h + 12
    b5 = b4_bot + BAND_GAP
    c5_y, c5_h = b5 + 12, card_height(5)
    b5_bot = c5_y + c5_h + 12
    bottom = b5_bot + 12

    fab = svg.rect(FX1, top, FX2 - FX1, bottom - top, fill=WHITE, stroke=SLATE, sw=1.5, r=16, layer="region",
                   kind="region", id="fabric", label="Fabric workspace")
    tab = "Fabric ワークスペース `studentNN`（各自）"
    tw = svg.measure(tab, 15, True) + 24
    svg.pill(FX2 - 16 - tw / 2, top, tab, color=WHITE, fill=SLATE, stroke=SLATE, size=15, padx=12, h=26,
             parent=fab, contain=False)

    def band(y1, y2, fill, bid):
        return svg.rect(FX1 + 12, y1, FX2 - FX1 - 24, y2 - y1, fill=fill, r=12, layer="region", kind="region",
                        parent=fab, id=bid, label=bid)

    # ---- 02 OneLake medallion & Warehouse
    band02 = band(b2, b2_bot, TEAL_BG, "band02")
    lh = svg.rect(146, lh_y, 732, lh_h, fill=WHITE, stroke=TEAL, sw=1.2, r=12, parent=band02, id="lakehouse",
                  label="taxi_lakehouse")
    svg.head(878 - 395, lh_y, 395, owner=lh, icon="lakehouse", color=TEAL, title="`taxi_lakehouse`",
             sub="Lakehouse（OneLake・Delta）", badge="Lab 02–03")

    def stage(x, w, title, lines, bid):
        sid = svg.rect(x, st, w, sub_h, fill=TEAL_BG, stroke=TEAL, r=10, layer="sub", parent=lh, id=bid,
                       label=title)
        svg.para(x + 12, st + 6, [(title, {"size": 15, "bold": True, "color": TEAL, "lh": 22}), *lines],
                 owner=sid, size=14, lh=20)

    stage(158, 180, "Bronze（Files）", ["`Files/raw/`", "Parquet 原本（不変）", "`Files/taxi_zone/`",
                                        "Shortcut（ゼロコピー）"], "bronze")
    stage(427, 190, "Silver（Delta）", ["`green_tripdata_2026`", "37,948 行 × 27 列", "`taxi_zone_lookup` ほか",
                                       "マスター 5 表"], "silver")
    stage(706, 160, "Ontology 用", ["`onto_trips` 37,948", "`onto_zones` 265", "`onto_vendors` 2"], "onto_tables")
    for x1, x2, y, label in ((338, 427, st + 38, "`nb_02`"), (338, 427, st + 78, "`nb_03`"),
                             (617, 706, st + 58, "`nb_07`")):
        wid = svg.wire([(x1, y), (x2, y)], "data", allow={lh}, layer="over")
        svg.pill((x1 + x2) / 2, y, label, color=TEAL, wire=wid, parent=lh)

    mid01 = (src["bottom"] + top) / 2
    wa = svg.wire([(200, svg.boxes[src["a"]].y2), (200, st)], "data", allow={lh}, layer="over")
    svg.pill(200, mid01, "アップロード", color=SLATE, wire=wa)
    wb = svg.wire([(520, svg.boxes[src["b"]].y2), (520, mid01), (320, mid01), (320, st)], "data", allow={lh},
                  layer="over")
    svg.pill(420, mid01, "Shortcut（ゼロコピー）", color=SLATE, wire=wb)

    card(svg, 146, wh_y, 334, wh_h, parent=band02, accent=TEAL, icon="warehouse", title="`taxi_warehouse`",
         sub="Warehouse（スター スキーマ）", badge="Lab 04", id="warehouse",
         lines=["`fact_trips` 37,948 行 ＋ `dim_*` 6 表", "`dim_vendor` · `dim_ratecode`",
                "`dim_payment_type` · `dim_trip_type`", "`dim_pickup_zone` · `dim_dropoff_zone`",
                "ゾーン表を乗車地・降車地の 2 役に"])
    w4 = svg.wire([(460, st + sub_h), (460, wh_y)], "data", allow={lh}, layer="over")
    svg.pill(460, (lh_y + lh_h + wh_y) / 2, "`nb_04` T-SQL CTAS", color=TEAL, wire=w4, parent=band02)
    card(svg, 520, wh_y, 270, card_height(3), parent=band02, accent=TEAL, icon="check", title="検証 Notebook",
         sub="`*_validate_*`（読み取り専用）", id="validate",
         lines=["Lab 02〜04 の答え合わせ", "期待値 `tests/expected/expected.json`", "データは変えず差異だけ報告"])

    # ---- 03 Fabric IQ: two semantic layers
    band03 = band(b3, b3_bot, INDIGO_BG, "band03")
    card(svg, 146, c3_y, 334, c3_h, parent=band03, accent=INDIGO, icon="model", title="`sm_taxi`",
         sub="Direct Lake セマンティックモデル", badge="Lab 05", id="sm_taxi",
         lines=["Warehouse のスター スキーマを参照", "6 リレーション・5 メジャー", "Trips · Total Amount · Avg Fare",
                "Max Fare · Avg Trip Distance", "DAX（`executeQuery`）で照会",
                ("得意: 定型 KPI・集計", {"bold": True, "color": INDIGO})])
    card(svg, 520, c3_y, 358, c3_h, parent=band03, accent=INDIGO, icon="graph", title="`onto_taxi`",
         sub="Ontology（新しい体験 V2・TMDL）", badge="Lab 07", id="onto_taxi",
         lines=["エンティティ Trip · Zone · Vendor", "関係 `pickedUpIn` · `droppedOffIn` · `recordedBy`",
                "SQL 分析エンドポイントにバインド", "Eventhouse・GraphModel を自動生成",
                "`ask_ontology`（Ontology MCP）で照会", ("得意: 関係をたどる質問", {"bold": True, "color": INDIGO})])
    mid23 = (b2_bot + b3) / 2
    wdl = svg.wire([(313, wh_y + wh_h), (313, c3_y)], "semantic")
    svg.pill(313, mid23, "Direct Lake", color=INDIGO, wire=wdl, parent=fab)
    wbind = svg.wire([(830, st + sub_h), (830, c3_y)], "semantic", allow={lh}, layer="over")
    svg.pill(830, mid23, "バインド", color=INDIGO, wire=wbind, parent=fab)

    # ---- 04 Data Agents (Lab 08)
    band04 = band(b4, b4_bot, BLUE_BG, "band04")
    card(svg, 206, c4_y, 274, c4_h, parent=band04, accent=BLUE, icon="agent", title="`taxi_metrics_agent`",
         sub="Data Agent（`sm_taxi` に接続）", title_size=16, id="metrics_agent",
         lines=["MCP エンドポイントとして公開", "得意: 数値の集計・KPI"])
    card(svg, 520, c4_y, 358, c4_h, parent=band04, accent=BLUE, icon="agent", title="`taxi_ontology_agent`",
         sub="Data Agent（`onto_taxi` に接続）", title_size=16, id="onto_agent",
         lines=["MCP エンドポイントとして公開", "同じ指示・同じ 6 問で 2 つを比較"])
    svg.wire([(350, c3_y + c3_h), (350, c4_y)], "semantic")
    svg.wire([(699, c3_y + c3_h), (699, c4_y)], "semantic")

    # ---- 05 Experience & business action
    band05 = band(b5, b5_bot, ORANGE_BG, "band05")
    card(svg, 146, c5_y, 276, c5_h, parent=band05, accent=ORANGE, icon="chart", title="`rpt_taxi_analysis`",
         sub="Power BI レポート", id="report",
         lines=["**Lab 06** `powerbi-report-cli` で作成", "KPI・日別売上・時間帯別運賃", "**Lab 10** デジタル庁デザインへ",
                "公式 7 パレット・1280×720", "数値は変えずに見た目を刷新"])
    app = card(svg, 438, c5_y, 440, c5_h, parent=band05, accent=ORANGE, icon="app", title="`taxi-insights`",
               sub="Fabric App（Rayfin 2.0.1）", badge="Lab 09・11", id="app")
    ay = c5_y + 54
    for i, (label, desc) in enumerate((("ダッシュボード", "← `sm_taxi` に委任 DAX（`executeQuery`）"),
                                       ("AI チャット", "← Rayfin Functions → Data Agent MCP"),
                                       ("ゾーンメモ", "⇄ アプリ専用 Fabric SQL DB（自分の行だけ）"))):
        base = ay + i * 20 + 3 + ASC * 14
        svg.text(450, base, label, size=14, bold=True, color=ORANGE, owner=app)
        svg.text(550, base, desc, size=14, owner=app)
    body(svg, 450, ay + 60, ["**Lab 11** Midnight Dispatch でオペレーションコンソールへ刷新",
                             ("見る → AI で深掘り → メモを残す", {"color": MUTED})], app)
    mid34, mid45 = (b3_bot + b4) / 2, (b4_bot + b5) / 2
    svg.wire([(176, c3_y + c3_h), (176, c5_y)], "semantic")
    wdax = svg.wire([(480, c3_y + c3_h - 20), (500, c3_y + c3_h - 20), (500, c5_y)], "semantic")
    svg.pill(500, mid34, "委任 DAX", color=INDIGO, wire=wdax, parent=fab)
    wmcp = svg.wire([(460, c4_y + c4_h), (460, c5_y)], "mcp")
    svg.pill(460, mid45, "MCP", color=BLUE, wire=wmcp, parent=fab)

    # ---- Lab 12: Microsoft Foundry extension column
    lab = svg.rect(LX1, top, LX2 - LX1, bottom - top, fill=PURPLE_BG, stroke=PURPLE, sw=1.5, dash="7 5", r=16,
                   layer="region", kind="region", id="lab12", label="Lab 12 column")
    t2 = "Lab 12（拡張予定・現 任意 B）"
    tw2 = svg.measure(t2, 14, True) + 24
    svg.pill(LX2 - 16 - tw2 / 2, top, t2, color=WHITE, fill=PURPLE_TEXT, stroke=PURPLE_TEXT, padx=12, h=26,
             parent=lab, contain=False)
    hb = svg.head(LX1, top + 12, LX2 - LX1, owner=lab, icon="foundry", color=PURPLE, title="Microsoft Foundry",
                  sub="連携レイヤー（任意 B で先行体験）")
    p1_y, p2_y = c3_y + 8, c3_y + 100
    p3_y = c4_y + c4_h / 2 - 38
    ct, cb = p1_y - 56, p3_y + 76 + 10
    goal = ["Fabric で定義した業務の意味を", "作り直さず、外部 AI アプリや", "マルチエージェントで再利用する"]
    pre = ["Azure サブスクリプション", "Foundry プロジェクト", "Azure AI Search（Foundry IQ 用）",
           "Search Index Data Contributor", ("を Foundry のマネージド ID に付与", {"dx": 12}),
           "Fabric と同じテナント・アカウント", "追加費用が発生（モデル・検索）"]
    h_goal, h_pre = 36 + 20 * len(goal), 36 + 20 * len(pre)
    space = (ct - hb - h_goal - h_pre) / 3
    boxed_list(svg, 926, hb + space, 264, parent=lab, title="ねらい", lines=goal, title_color=PURPLE_TEXT, id="goal")
    boxed_list(svg, 926, hb + 2 * space + h_goal, 264, parent=lab, title="前提（Foundry 側で用意）", lines=pre,
               title_color=PURPLE_TEXT, id="prereq")
    fa = svg.rect(926, ct, 264, cb - ct, fill=WHITE, stroke=PURPLE, sw=1.2, r=12, parent=lab, id="foundry_agent",
                  label="Foundry Agent Service")
    svg.text(940, ct + 26, "Foundry Agent Service", size=17, bold=True, owner=fa)
    svg.text(940, ct + 46, "知識とツールで Fabric IQ を使う", size=14, color=MUTED, owner=fa)
    paths = ((p1_y, "① Foundry IQ ナレッジベース", ["`onto_taxi` を知識源に", "ゼロコピーで再利用（推奨）"]),
             (p2_y, "② Ontology MCP サーバー", ["`onto_taxi` に直接照会", "MCP ツールとして接続"]),
             (p3_y, "③ Data Agent MCP（参考）", ["`taxi_ontology_agent` を呼ぶ", "`taxi_metrics_agent` も可"]))
    for i, (y, title, lines) in enumerate(paths, 1):
        boxed_list(svg, 936, y, 244, parent=fa, title=title, lines=lines, title_color=PURPLE_TEXT, fill=PURPLE_BG,
                   stroke=PURPLE, layer="sub", id=f"path{i}")
        svg.wire([(878, y + 38), (936, y + 38)], "lab12", allow={fa}, layer="over")
    ext_h = card_height(3)
    card(svg, 926, c5_y, 264, ext_h, parent=lab, accent=PURPLE, icon="globe", title="外部 AI アプリ",
         sub="Lab 12 の発展先", id="external",
         lines=["業務 API・Microsoft 365 と連携", "マルチエージェントで協調", "意味づけは Fabric 側で一元管理"])
    wext = svg.wire([(1058, cb), (1058, c5_y)], "lab12")
    svg.pill(1058, (cb + c5_y) / 2, "拡張", color=PURPLE_TEXT, stroke=PURPLE, wire=wext, parent=lab)

    # ---- rails
    rail(svg, b2, b2_bot, TEAL, [("02", 24, True), ("メダリオン", 15, True), ("Lab 02–04", 14, False)], "rail02")
    rail(svg, b3, b3_bot, INDIGO, [("03", 24, True), ("Fabric IQ", 15, True), ("意味づけ", 15, True),
                                   ("Lab 05・07", 14, False)], "rail03")
    rail(svg, b4, b4_bot, BLUE, [("04", 24, True), ("エージェント", 15, True), ("Lab 08", 14, False)], "rail04")
    rail(svg, b5, b5_bot, ORANGE, [("05", 24, True), ("体験・業務", 15, True), ("Lab 06・10", 14, False),
                                   ("Lab 09・11", 14, False)], "rail05")
    return bottom


def build(fonts: Fonts) -> Svg:
    svg = Svg(fonts, W, 2000)
    section_header(svg)
    rib_bottom = section_dev_plane(svg)
    src = section_sources(svg, rib_bottom + 20)
    rail(svg, src["bottom"] - 128, src["bottom"], SLATE, [("01", 24, True), ("ソース", 15, True),
                                                           ("Lab 02–03", 14, False)], "rail01")
    svg.h = section_fabric(svg, src["bottom"] + 40, src) + 20
    return svg


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="README の全体アーキテクチャ図（SVG）を生成する")
    ap.add_argument("--check", action="store_true", help="生成結果がコミット済み SVG と一致するかだけ確認する")
    args = ap.parse_args(argv)
    fonts = Fonts()
    svg = build(fonts)
    errors = svg.lint()
    if errors:
        for e in errors:
            print("LINT:", e, file=sys.stderr)
        print(f"{len(errors)} layout problem(s); SVG not written", file=sys.stderr)
        return 1
    data = svg.render(TITLE, DESC)
    if args.check:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == data
        print("up to date" if ok else f"outdated: {OUT.relative_to(ROOT)}")
        return 0 if ok else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(data, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(data.encode()) / 1024:.0f} KB, {len(fonts.defs)} glyphs, "
          f"{svg.w:.0f}x{svg.h:.0f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
