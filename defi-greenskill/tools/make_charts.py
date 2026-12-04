"""Draws the README charts (docs/charts/*.svg) from the measured results in README.md.

    python tools/make_charts.py

The numbers are copied from the measurement reports (examples/*/REPORT.md,
examples/costly-patterns/RESULTS.md and the "v2 improvements" section): nothing is simulated.
Each SVG follows the reader's light/dark theme and shows exact values on hover (<title>).
"""

from html import escape
from math import log10
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "charts"

STYLE = """<style>
  svg { --surface:#ffffff; --ink:#191919; --ink2:#666666; --grid:#e6e6e6; --bar:#257de0; }
  @media (prefers-color-scheme: dark) {
    svg { --surface:#191919; --ink:#efefef; --ink2:#9c9c9c; --grid:#333333; --bar:#338ced; }
  }
  .bg { fill: var(--surface); }
  .t { fill: var(--ink); font: 600 15px system-ui, -apple-system, 'Segoe UI', sans-serif; }
  .s { fill: var(--ink2); font: 12px system-ui, -apple-system, 'Segoe UI', sans-serif; }
  .l { fill: var(--ink); font: 13px system-ui, -apple-system, 'Segoe UI', sans-serif; }
  .v { fill: var(--ink); font: 600 12px system-ui, -apple-system, 'Segoe UI', sans-serif; }
  .g { stroke: var(--grid); stroke-width: 1; }
  .bar { fill: var(--bar); }
  .bar:hover, .dot:hover { opacity: .8; }
  .dot { fill: var(--bar); stroke: var(--surface); stroke-width: 2; }
  .rng { stroke: var(--bar); stroke-width: 2; }
</style>"""


def bar_path(x, y, w, h, r=4):
    """Horizontal bar anchored on the left axis, 4px rounded data-end on the right."""
    r = min(r, w, h / 2)
    return (f"M{x},{y} H{x + w - r} Q{x + w},{y} {x + w},{y + r} V{y + h - r} "
            f"Q{x + w},{y + h} {x + w - r},{y + h} H{x} Z")


def svg(width, height, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img" aria-label="{escape(title)}">{STYLE}'
            f'<rect class="bg" width="{width}" height="{height}" rx="8"/>{body}</svg>\n')


# 1. How many times fewer resources, per accepted optimisation (log scale) ------------------
CASES = [  # (label, measured before -> after, factor before/after)
    ("Python + SQLite: N+1 queries", "SQL queries 20,001 → 1", 20001),
    ("JS: fetch per order line", "HTTP requests 2,000 → 1", 2000),
    ("C# challenge 2: web service in a loop", "HTTP requests 1,000 → 1", 1000),
    ("React useEffect without deps", "HTTP requests 302 → 1", 302),
    ("JS reduce with {...acc}", "CPU 5.61 s → 47 ms", 5.61 / 0.047),
    ("C# ReDoS nested quantifier", "CPU 5.03 s → 47 ms", 5.03 / 0.047),
    ("JS ReDoS nested quantifier", "CPU 1.80 s → 31 ms", 1.80 / 0.031),
    ("Python ReDoS nested quantifier", "CPU 1.64 s → 31 ms", 1.64 / 0.031),
    ("C# challenge 1: string += in foreach", "CPU 2.84 s → 78 ms", 2.84 / 0.078),
    ("C# Any(...) per item → HashSet", "CPU 906 ms → 47 ms", 0.906 / 0.047),
    ("Python: x in list + += in loop", "CPU 1.55 s → 94 ms", 1.55 / 0.094),
    ("PHP array_merge in a loop", "CPU 641 ms → 47 ms", 0.641 / 0.047),
    ("pandas concat / np.append in a loop", "CPU 1.53 s → 516 ms", 1.53 / 0.516),
]


def chart_factors():
    left, top, row, bar_h = 300, 70, 30, 16
    plot_w, width = 380, 300 + 380 + 190
    height = top + row * len(CASES) + 50
    scale = lambda f: plot_w * log10(f) / 5  # 1× .. 100,000×
    parts = [f'<text class="t" x="20" y="30">Accepted optimisations: how many times fewer resources</text>',
             f'<text class="s" x="20" y="50">Target metric, before ÷ after (log scale). Measured, 5–10 runs per side, '
             f'output identical. 13 of 13 accepted.</text>']
    for p in range(0, 6):
        x = left + plot_w * p / 5
        parts.append(f'<line class="g" x1="{x}" y1="{top - 6}" x2="{x}" y2="{top + row * len(CASES)}"/>')
        parts.append(f'<text class="s" x="{x}" y="{top + row * len(CASES) + 18}" text-anchor="middle">'
                     f'{10 ** p:,}×</text>')
    for i, (label, detail, factor) in enumerate(CASES):
        y = top + i * row
        w = max(scale(factor), 2)
        tip = f"{label}: {detail} (×{factor:,.0f})"
        parts.append(f'<text class="l" x="{left - 12}" y="{y + 12}" text-anchor="end">{escape(label)}</text>')
        parts.append(f'<path class="bar" d="{bar_path(left, y, w, bar_h)}"><title>{escape(tip)}</title></path>')
        parts.append(f'<text class="v" x="{left + w + 8}" y="{y + 12}">×{factor:,.0f}'
                     f'<tspan class="s" dx="6">{escape(detail)}</tspan></text>')
    return svg(width, height, "Accepted optimisations: resource reduction factor per case", "".join(parts))


# 2. Precision on real websites: rules v1 vs v2 -------------------------------------------
def chart_precision():
    rows = [("v1 · 49 rules · 1,190 findings", 28), ("v2 · 63 rules · 1,012 findings", 39)]
    left, top, row, bar_h, plot_w = 250, 70, 40, 20, 360
    width, height = left + plot_w + 90, top + row * len(rows) + 40
    parts = ['<text class="t" x="20" y="30">Real websites: top-10 findings judged real and worth a look</text>',
             '<text class="s" x="20" y="50">nopCommerce (C#), Saleor (Python), Ghost (Node/TS), Monica (PHP): '
             '40 findings reviewed per version.</text>']
    for p in range(0, 5):
        x = left + plot_w * p / 4
        parts.append(f'<line class="g" x1="{x}" y1="{top - 6}" x2="{x}" y2="{top + row * len(rows) - 10}"/>')
        parts.append(f'<text class="s" x="{x}" y="{top + row * len(rows) + 8}" text-anchor="middle">{p * 10}</text>')
    for i, (label, value) in enumerate(rows):
        y = top + i * row
        w = plot_w * value / 40
        parts.append(f'<text class="l" x="{left - 12}" y="{y + 15}" text-anchor="end">{label}</text>')
        parts.append(f'<path class="bar" d="{bar_path(left, y, w, bar_h)}"><title>{label}: {value} / 40 '
                     f'({value / 40:.0%})</title></path>')
        parts.append(f'<text class="v" x="{left + w + 8}" y="{y + 15}">{value} / 40</text>')
    return svg(width, height, "Top-10 findings judged real: v1 28 of 40, v2 39 of 40", "".join(parts))


def fmt(unit, value):
    return f"${value:.2f}" if unit == "$" else f"{value:g} s"


# 3. Audit of a real site: Claude alone vs Claude + GreenSkill (two runs each) --------------
def chart_audit():
    panels = [("Cost per audit (USD)", "$", [("Claude alone", [3.35, 3.60]), ("Claude + GreenSkill", [2.20, 2.23])], 4),
              ("Duration per audit (s)", "", [("Claude alone", [191, 210]), ("Claude + GreenSkill", [159, 162])], 240)]
    label_w, plot_w, gap, top, row = 160, 230, 90, 80, 36
    width = 20 + (label_w + plot_w + gap) * 2
    height = top + row * 2 + 40
    parts = ['<text class="t" x="20" y="30">Audit of nopCommerce (14.6 k lines of C#): Claude alone vs Claude + GreenSkill</text>',
             '<text class="s" x="20" y="50">Each dot is one run (2 runs per side). Same model, prompt and tools. '
             'Both found the known hot spots (10/10 and 10/10 vs 10/10 and 8/10).</text>']
    for k, (name, unit, series, vmax) in enumerate(panels):
        x0 = 20 + k * (label_w + plot_w + gap) + label_w
        parts.append(f'<text class="s" x="{x0}" y="{top - 14}" font-weight="600">{name}</text>')
        for p in range(0, 5):
            x = x0 + plot_w * p / 4
            v = vmax * p / 4
            parts.append(f'<line class="g" x1="{x}" y1="{top - 6}" x2="{x}" y2="{top + row * 2 - 10}"/>')
            parts.append(f'<text class="s" x="{x}" y="{top + row * 2 + 8}" text-anchor="middle">'
                         f'{unit}{v:g}</text>')
        for i, (label, runs) in enumerate(series):
            y = top + i * row + 8
            xs = [x0 + plot_w * r / vmax for r in runs]
            parts.append(f'<text class="l" x="{x0 - 12}" y="{y + 4}" text-anchor="end">{label}</text>')
            parts.append(f'<line class="rng" x1="{xs[0]}" y1="{y}" x2="{xs[1]}" y2="{y}"/>')
            for x, r in zip(xs, runs):
                parts.append(f'<circle class="dot" cx="{x}" cy="{y}" r="5"><title>{label}: {fmt(unit, r)}</title></circle>')
            parts.append(f'<text class="v" x="{xs[1] + 10}" y="{y + 4}">{fmt(unit, runs[0])}–{fmt(unit, runs[1])}</text>')
    return svg(width, height, "Audit cost and duration: Claude alone vs Claude + GreenSkill", "".join(parts))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in (("reduction-factors", chart_factors), ("real-sites-precision", chart_precision),
                       ("audit-claude-vs-skill", chart_audit)):
        (OUT / f"{name}.svg").write_text(make(), encoding="utf-8")
        print("wrote", OUT / f"{name}.svg")
