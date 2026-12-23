#!/usr/bin/env python3
"""Compose the README telemetry panel.

Takes the cards written by github-profile-summary-cards and the snake written
by Platane/snk, re-skins them to the README palette and lays them out inside
one framed SVG, so the README needs a single image.
"""
from __future__ import annotations

import argparse
import re
import sys
import xml.dom.minidom
from pathlib import Path

BG0, BG1, LINE = "#f7f9fc", "#e3eaf3", "#d2dbe6"
PANEL = "#f7f9fc"
# Same palette as the portfolio (app/globals.css there): one neutral scale, one blue.
ACCENT, ACCENT_SOFT, ACCENT_INK, MUTED = "#2563eb", "#9db4e8", "#1d4ed8", "#56667b"
MONO = ("ui-monospace,'SF Mono','Cascadia Mono','JetBrains Mono',Menlo,"
        "Consolas,'DejaVu Sans Mono',monospace")

# github_dark colour -> README palette
RECOLOUR = {
    "#0d1117": PANEL,
    "#2e343b": LINE,
    "#0366d6": ACCENT,
    "#77909c": "#334155",
    "#8b949e": MUTED,
    "#40c463": ACCENT,
}

W, PAD, GAP = 1000, 30, 20
ROW1_Y = 66
# (file stem, x, width, row, title override)
CARDS = [
    ("0-profile-details", PAD, 620, 0, "{user} // ACTIVITY"),
    ("3-stats", PAD + 620 + GAP, 300, 0, None),
    ("2-most-commit-language", PAD, 300, 1, None),
    ("1-repos-per-language", PAD + 300 + GAP, 300, 1, None),
    ("4-productive-time", PAD + 2 * (300 + GAP), 300, 1, None),
]

SVG_RE = re.compile(r"^\s*(?:<\?xml[^>]*\?>\s*)?<svg\b([^>]*)>(.*)</svg>\s*$", re.S)
TITLE_RE = re.compile(
    r'(<text x="30" y="40"[^>]*?style=")([^"]*?)(">)([^<]*)(</text>)')


def warn(msg: str) -> None:
    print(f"::warning::{msg}")


def unwrap(svg: str, name: str) -> tuple[tuple[float, float, float, float], str]:
    """Return (viewBox, inner markup) of a standalone SVG document."""
    m = SVG_RE.match(svg)
    if not m:
        sys.exit(f"::error::{name} is not a standalone SVG document")
    attrs, inner = m.groups()
    vb = re.search(r'viewBox="([^"]+)"', attrs)
    if not vb:
        sys.exit(f"::error::{name} has no viewBox")
    x, y, w, h = (float(v) for v in vb.group(1).replace(",", " ").split())
    return (x, y, w, h), inner


def reskin_card(inner: str, name: str, title: str | None) -> str:
    for old, new in RECOLOUR.items():
        inner = re.sub(re.escape(old), new, inner, flags=re.I)
    # The font rule is re-declared once, scoped, in the panel's own stylesheet.
    inner = re.sub(r"<style>.*?</style>", "", inner, count=1, flags=re.S)
    # Card background: translucent tile with a hairline border.
    inner, n = re.subn(
        r'(<rect x="1" y="1") rx="5" ry="5"([^>]*?) fill="[^"]*"',
        rf'\1 rx="10" ry="10"\2 fill="{PANEL}" fill-opacity=".85"', inner, count=1)
    if not n:
        warn(f"{name}: background not restyled; upstream markup may have changed")

    def restyle(m: re.Match[str]) -> str:
        text = (title or m.group(4)).upper()
        style = (f"font-family:{MONO};font-size:12.5px;font-weight:600;"
                 f"letter-spacing:2.2px;fill:{ACCENT_INK}")
        return f"{m.group(1)}{style}{m.group(3)}{text}{m.group(5)}"

    inner, n = TITLE_RE.subn(restyle, inner, count=1)
    if not n:
        warn(f"{name}: title not restyled; upstream markup may have changed")
    return inner


def brackets(w: float, h: float, inset: int = 14, arm: int = 14) -> str:
    i, a = inset, arm
    return (f'<path d="M{i} {i + a}V{i}h{a}M{w - i - a} {i}h{a}v{a}'
            f'M{w - i} {h - i - a}v{a}h{-a}M{i + a} {h - i}h{-a}v{-a}" '
            f'fill="none" stroke="{ACCENT}" stroke-width="1.5" opacity=".8"/>')


def build(cards_dir: Path, snake_path: Path, user: str) -> str:
    parts: list[str] = []
    row_y = [float(ROW1_Y), 0.0]
    row_h = [0.0, 0.0]

    placed = []
    for stem, x, width, row, title in CARDS:
        path = cards_dir / f"{stem}.svg"
        if not path.is_file() or path.stat().st_size == 0:
            sys.exit(f"::error::missing or empty card: {path}")
        vb, inner = unwrap(path.read_text(encoding="utf-8"), path.name)
        height = round(width * vb[3] / vb[2], 1)
        row_h[row] = max(row_h[row], height)
        inner = reskin_card(inner, path.name, title.format(user=user) if title else None)
        placed.append((x, row, width, height, vb, inner))

    row_y[1] = row_y[0] + row_h[0] + 16
    for x, row, width, height, vb, inner in placed:
        parts.append(
            f'<svg x="{x}" y="{row_y[row]:g}" width="{width}" height="{height:g}" '
            f'viewBox="{vb[0]:g} {vb[1]:g} {vb[2]:g} {vb[3]:g}">{inner}</svg>')

    if not snake_path.is_file() or snake_path.stat().st_size == 0:
        sys.exit(f"::error::missing or empty snake: {snake_path}")
    (sx, sy, sw, sh), snake = unwrap(snake_path.read_text(encoding="utf-8"), snake_path.name)
    snake = re.sub(r"<desc>.*?</desc>", "", snake, count=1, flags=re.S)
    label_y = round(row_y[1] + row_h[1] + 40)
    snake_y = label_y + 14
    snake_w = W - 2 * PAD
    snake_h = round(snake_w * sh / sw, 1)
    height = round(snake_y + snake_h + 26)
    cards = "\n".join(parts)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" aria-labelledby="tm-t tm-d">
<title id="tm-t">GitHub telemetry for {user}</title>
<desc id="tm-d">Contributions over the last year, statistics, top languages by commit and by repository, commits by hour of day, and a snake travelling across the contribution graph.</desc>
<defs>
<linearGradient id="tm-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>
<radialGradient id="tm-halo" cx="{W // 2}" cy="0" r="620" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{ACCENT}" stop-opacity=".10"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></radialGradient>
<pattern id="tm-grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="{ACCENT}" stroke-opacity=".08"/></pattern>
<clipPath id="tm-clip"><rect width="{W}" height="{height}" rx="20"/></clipPath>
</defs>
<style>
.gpsc-root *{{font-family:'Segoe UI',Ubuntu,"Helvetica Neue",sans-serif}}
.tm-micro{{font-family:{MONO};font-size:10.5px;letter-spacing:2px;fill:{MUTED}}}
.tm-accent{{fill:{ACCENT_INK}}}
.tm-blink{{animation:tm-blink 2.4s ease-in-out infinite}}
@keyframes tm-blink{{0%,100%{{opacity:1}}50%{{opacity:.25}}}}
@media (prefers-reduced-motion:reduce){{.tm-blink{{animation:none}}}}
</style>
<g clip-path="url(#tm-clip)">
<rect width="{W}" height="{height}" fill="url(#tm-bg)"/>
<rect width="{W}" height="{height}" fill="url(#tm-grid)"/>
<rect width="{W}" height="{height}" fill="url(#tm-halo)"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{height - 1}" rx="19.5" fill="none" stroke="{LINE}"/>
{brackets(W, height)}
<text class="tm-micro" x="{PAD + 10}" y="46">TELEMETRY <tspan fill="{ACCENT_SOFT}">//</tspan> GITHUB.SYS</text>
<circle class="tm-blink" cx="{W - PAD - 13}" cy="42" r="3" fill="{ACCENT_INK}"/>
<text class="tm-micro tm-accent" x="{W - PAD - 26}" y="46" text-anchor="end">AUTO-REFRESH 12H</text>
{cards}
<text class="tm-micro" x="{PAD + 10}" y="{label_y}">CONTRIBUTION GRID <tspan fill="{ACCENT_SOFT}">//</tspan> TRAVERSAL</text>
<path d="M{PAD + 290} {label_y - 4}H{W - PAD - 10}" stroke="{LINE}"/>
<svg x="{PAD}" y="{snake_y}" width="{snake_w}" height="{snake_h:g}" viewBox="{sx:g} {sy:g} {sw:g} {sh:g}">{snake}</svg>
</svg>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cards", type=Path, required=True, help="directory with the generated cards")
    ap.add_argument("--snake", type=Path, required=True, help="generated snake SVG")
    ap.add_argument("--user", required=True, help="GitHub user name shown in the panel")
    ap.add_argument("--out", type=Path, required=True, help="output SVG path")
    args = ap.parse_args()

    svg = build(args.cards, args.snake, args.user)
    xml.dom.minidom.parseString(svg.encode("utf-8"))  # fail on malformed output
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(svg, encoding="utf-8")
    print(f"wrote {args.out} ({len(svg.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
