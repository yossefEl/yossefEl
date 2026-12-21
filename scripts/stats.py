"""Draw the ASCII stats and the landscape of the year from a GitHub contribution calendar.

Usage: python scripts/stats.py calendar.json   (standard library only)
"""
import json
import math
import sys
from datetime import date
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
THEMES = {
    "dark": dict(ink="#f0f6fc", mut="#9aa7b5", tile="#161d27", line="#2d3846", acc="#5b9dff", dot="#3a4656", best="#ff7a5c",
                 flat="#1a2230", ramp=["#1b3f78", "#2467c4", "#4b93f7", "#a9d0ff"], shadow="#070b14", glow="#ffb59e"),
    "light": dict(ink="#16202c", mut="#56636f", tile="#f3f6fa", line="#d5dee8", acc="#1f6feb", dot="#b4c0cd", best="#f0532d",
                  flat="#e9eef4", ramp=["#c3dbfb", "#86b7f7", "#3f86ea", "#1a56b0"], shadow="#16305a", glow="#ff8a6b"),
}
MONO = "ui-monospace,SFMono-Regular,SF Mono,Menlo,Consolas,Liberation Mono,monospace"
SANS = "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"
WEEKDAYS = ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays"]

cal = json.load(open(sys.argv[1]))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks = [[(date.fromisoformat(d["date"]), d["contributionCount"]) for d in w["contributionDays"]] for w in cal["weeks"]]
days = [d for w in weeks for d in w]
if not any(c for _, c in days):
    sys.exit("No contributions in the calendar; keeping the old drawings")


def summary():
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    best_day, best = max(days, key=lambda d: d[1])
    per_weekday = [0] * 7
    months = {}
    for d, c in days:
        per_weekday[d.weekday()] += c
        months[d.year, d.month] = months.get((d.year, d.month), 0) + c
    rows = [
        ("contributions", f"{cal['totalContributions']:,}"),
        ("active days", f"{sum(c > 0 for _, c in days)} of {len(days)}"),
        ("longest streak", f"{longest} days"),
        ("best day", f"{best} on {best_day.day} {best_day:%b}"),
        ("busiest on", WEEKDAYS[per_weekday.index(max(per_weekday))]),
        ("updated", f"{days[-1][0].day} {days[-1][0]:%b %Y}"),
    ]
    return rows, [(f"{date(y, m, 1):%b}".lower(), c) for (y, m), c in list(months.items())[-12:]]


def stats(t, wide):
    rows, months = summary()
    top = max(c for _, c in months)
    size, step = (14, 21) if wide else (12.5, 20)
    ch = size * 0.602
    bar = 38 if wide else 24  # characters in a full bar
    W, H = (846, 12 * step + 46) if wide else (340, 18 * step + 66)
    o = []

    def put(x, y, s, fill, cls="", delay=0.0, bold=False):
        # textLength keeps the columns aligned whichever monospace font the visitor has
        extra = f' class="{cls}" style="animation-delay:{delay:.2f}s"' if cls else ""
        weight = ' font-weight="700"' if bold else ""
        o.append(f'<text x="{x:.1f}" y="{y}" fill="{fill}" textLength="{len(s) * ch:.1f}"{weight}{extra}>{s}</text>')

    x = 26 if wide else 18
    y = 23 + size if wide else 18 + size
    gap = step * (11 / 5) if wide else step
    for i, (k, v) in enumerate(rows):
        yy = round(y + i * gap, 1)
        put(x, yy, k, t["mut"])
        put(x + 16 * ch, yy, v, t["ink"], bold=True)
    bx = 846 - 26 - (3 + 2 + bar + 2 + 5) * ch if wide else x
    by = y if wide else y + 6 * step + 20
    for i, (name, c) in enumerate(months):
        yy = by + i * step
        full = max(round(c / top * bar), 1 if c else 0)
        put(bx, yy, name, t["mut"])
        put(bx + 5 * ch, yy, "." * bar, t["dot"])
        if full:
            width = full * ch
            o.append(f'<rect x="{bx + 5 * ch:.1f}" y="{yy - size}" width="{width:.1f}" height="{size + 5}" fill="{t["tile"]}" class="g" style="animation-delay:{i * .07:.2f}s"/>')
            put(bx + 5 * ch, yy, "#" * full, t["acc"], "g", i * .07, True)
        num = f"{c:,}"
        put(bx + (5 + bar + 2 + 5 - len(num)) * ch, yy, num, t["ink"])
    css = ("text{white-space:pre}.g{animation:g .9s steps(12) backwards}@keyframes g{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}"
           "@media(prefers-reduced-motion:reduce){.g{animation:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{MONO}" font-size="{size}"><style>{css}</style>'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="20" fill="{t["tile"]}" stroke="{t["line"]}"/>{"".join(o)}</svg>')


def mix(a, b, k):
    """Blend two #rrggbb colors: k = 0 gives a, k = 1 gives b."""
    pair = [(int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in pair)


def ridge(t, wide):
    """The year as a landscape, one block per day. The best day sends a ripple through the rest."""
    shown = weeks if wide else weeks[-26:]
    n = len(shown)
    W = 846 if wide else 340
    vx, vy, uy = (-8.5, 7.2, 1.5) if wide else (-6.5, 6.4, 1.6)  # one weekday step, and the slope of a week
    ux = (W - 8 + 7 * vx) / n
    tall = 118 if wide else 96
    fill = .84
    most = max(c for w in shown for _, c in w)
    best = next((i, j, d) for i, w in enumerate(shown) for d, c in w if c == most for j in [(d.weekday() + 1) % 7])
    stops = t["ramp"]

    def shade(c):
        if not c:
            return t["flat"]
        k = (c / most) ** .7 * (len(stops) - 1)
        i = min(int(k), len(stops) - 2)
        return mix(stops[i], stops[i + 1], k - i)

    def corner(i, j):
        return -7 * vx + 4 + i * ux + j * vx, i * uy + j * vy

    height = lambda c: 2 + tall * (c / most) ** .85 if c else 0
    head = 42 - min(corner(i, (d.weekday() + 1) % 7)[1] - height(c) for i, w in enumerate(shown) for d, c in w)
    H = round(head + corner(n, 7)[1] + 22)
    a, b = (ux * fill, uy * fill), (vx * fill, vy * fill)
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    blocks, labels, last_label = [], [], -9
    for i, w in enumerate(shown):
        d0 = w[0][0]
        # name a month at its first full week, so a few leftover days at the start get no label
        if i and shown[i - 1][0][0].month != d0.month and i - last_label > 2 and i < n - 1:
            x, y = corner(i, 7)
            labels.append(f'<text transform="matrix(1 {uy / ux:.3f} 0 1 {x:.1f} {y + head + 14:.1f})">{d0:%b}</text>')
            last_label = i
        for d, c in w:
            j = (d.weekday() + 1) % 7
            x, y = corner(i, j)
            y += head
            h = height(c)
            top = t["best"] if (i, j) == best[:2] else shade(c)
            far = math.hypot(i - best[0], (j - best[1]) * 1.3)
            glow = math.exp(-far / (20 if wide else 13))
            walls = ""
            if h:
                walls = (f'<path d="M{f(x + b[0])} {f(y + b[1])}l{f(a[0])} {f(a[1])}v{f(-h)}l{f(-a[0])} {f(-a[1])}z" fill="{mix(top, t["shadow"], .28)}"/>'
                         f'<path d="M{f(x + a[0])} {f(y + a[1])}l{f(b[0])} {f(b[1])}v{f(-h)}l{f(-b[0])} {f(-b[1])}z" fill="{mix(top, t["shadow"], .5)}"/>')
            face = (f'<path class="l" d="M{f(x)} {f(y - h)}l{f(a[0])} {f(a[1])}l{f(b[0])} {f(b[1])}l{f(-a[0])} {f(-a[1])}z" '
                    f'fill="{top}" style="--c:{top};--h:{mix(top, t["glow"], .25 + .75 * glow)}"/>')
            blocks.append(f'<g class="r" style="transform-origin:0 {f(y + b[1])}px;--t:{far * (.055 if wide else .08):.2f}s;--u:{1.1 if far == 0 else 1 + .3 * glow:.2f};--v:{1 - .1 * glow:.2f}">{walls}{face}</g>')
    bx, by = corner(best[0] + fill / 2, best[1] + fill / 2)
    by += head - height(most) - 21  # leaves room for the block to rise under its label
    right = bx > W * .6
    note = f"{most} on {best[2].day} {best[2]:%b}, my best day"
    labels.append(f'<text x="{bx + (6 if right else -6):.1f}" y="{by - 6:.1f}" text-anchor="{"end" if right else "start"}" fill="{t["ink"]}" font-weight="600">{note}</text>')
    css = (".r{animation:r 5s ease-in-out calc(var(--t) + 1s) infinite}.l{animation:l 5s ease-out calc(var(--t) + 1s) infinite}"
           "@keyframes r{0%,24%,100%{transform:scaleY(1)}7%{transform:scaleY(var(--u))}15%{transform:scaleY(var(--v))}}"
           "@keyframes l{0%,20%,100%{fill:var(--c)}6%{fill:var(--h)}}"
           "@media(prefers-reduced-motion:reduce){.r,.l{animation:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{SANS}" font-size="12" fill="{t["mut"]}"><style>{css}</style>'
            f'{"".join(blocks)}{"".join(labels)}</svg>')


for name, theme in THEMES.items():
    for wide in (True, False):
        suffix = "" if wide else "-narrow"
        (ASSETS / f"stats-{name}{suffix}.svg").write_text(stats(theme, wide))
        (ASSETS / f"year-{name}{suffix}.svg").write_text(ridge(theme, wide))
