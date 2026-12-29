"""Style Platane/snk with Night City. Retain helpers for older profile cards."""

import re
from pathlib import Path
from xml.etree import ElementTree

import night_city as nc

LEVELS = nc.LEVELS
INK = "#153f35"
LABEL = "#425f54"


def panel(width, height, title, note="", dark=False):
    """An ivory card and a small sprig, with room for a right-aligned note."""
    paper, edge = ("#e4ebdb", "#cddfcf") if dark else ("#faf7ec", "#edf1e2")
    return f"""<defs>
<linearGradient id="paper" x2="1" y2=".35">
<stop stop-color="{paper}"/><stop offset="1" stop-color="{edge}"/>
</linearGradient>
</defs>
<rect width="{width}" height="{height}" rx="16" fill="url(#paper)"/>
<g transform="translate(24 13)">
<path d="M3 25Q7 14 19 4" fill="none" stroke="#36795e" stroke-width="1.5"/>
<path d="M6 20Q-1 16 1 7Q9 11 6 20M13 11Q14 2 24 1Q22 9 13 11" fill="#286653"/>
<path d="M8 17Q14 10 23 15Q16 21 8 17" fill="#7c9f70"/>
<path d="M10 13Q5 7 10 1Q15 6 10 13" fill="#d98d47"/>
</g>
<text x="58" y="35" font-family="Georgia,serif" font-size="24" fill="{INK}">{title}</text>
<text x="{width - 24}" y="33" text-anchor="end" font-family="Arial,sans-serif" font-size="15" fill="{LABEL}">{note}</text>"""


def style_snake(svg, dark=False):
    """Frame the unmodified grid, progress strip and motion paths from snk."""
    viewport = re.search(r'viewBox="(-?\d+) (-?\d+) (\d+) (\d+)"', svg)
    if not viewport or "class=\"c" not in svg or "class=\"s " not in svg:
        raise ValueError("Unexpected contribution snake layout")
    x, y, w, h = map(int, viewport.groups())
    colors = {"cb": "#c5c5fb1c", "cs": nc.PINK, "ce": LEVELS[0]}
    colors.update((f"c{i}", color) for i, color in enumerate(LEVELS))
    for key, color in colors.items():
        svg, count = re.subn(rf"--{key}:[^;}}]+", f"--{key}:{color}", svg)
        if not count:
            raise ValueError(f"Missing snake color --{key}")
    # Static SVG readers may ignore CSS geometry, custom properties or keyframes.
    # Mirror the initial grid in presentation attributes, below the animated CSS.
    fills = dict(re.findall(r"\.c\.(\w+)\{fill:var\(--(c\d+)\)", svg))
    def square(match):
        key = fills.get(match.group(1), "ce")
        return f'{match.group(0)} width="12" height="12" fill="{colors[key]}"'

    svg = re.sub(r'<rect class="c(?: (\w+))?"', square, svg)
    svg = re.sub(r'<rect class="[su] \w+"', r'\g<0> fill="none"', svg)
    reduced = "@media(prefers-reduced-motion:reduce){.s,.u{display:none}.c{animation:none!important}}"
    neon = (".s{stroke:#ffe0f6;stroke-width:.6px;filter:drop-shadow(0 0 3px #ff51b5)}"
            ".s.s0{fill:#ffdf84;stroke:#fffadd;stroke-width:1.1px;filter:drop-shadow(0 0 4px #ffb951)}"
            ".s.s1{fill:#ffae90}.s.s2{fill:#ff80bd}.s.s3{fill:#f357bc}")
    svg = svg.replace("</style>", neon + reduced + "</style>", 1)
    # Keep the animation inside its original coordinate system.
    width, height = w + 40, h + 66
    body = svg.split(">", 1)[1].rsplit("</svg>", 1)[0]
    parts = nc.activity_card(width, height, "Contribution snake",
                             "A snake collecting daily GitHub contributions.", 719)
    parts.append(f'<rect x="{20-x}" y="{height-32}" width="{w+2*x}" height="12" '
                 'rx="3" fill="#1c123f" stroke="#594099"/>')
    parts.append(f'<g transform="translate({20-x} {50-y})">{body}</g>')
    result = nc.finish(parts)
    ElementTree.fromstring(result)
    return result


if __name__ == "__main__":
    for variant in ("", "-dark"):
        path = Path(f"dist/github-contribution-grid-snake{variant}.svg")
        path.write_text(style_snake(path.read_text(encoding="utf-8"), bool(variant)), encoding="utf-8")
