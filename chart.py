"""A paired dot plot with the same scale and counts at two reading widths."""
import argparse
import csv
from html import escape
from pathlib import Path

LOW, HIGH = 10, 26               # Percent, for point positions on both plots
BLACK, GRAY = "#232323", "#515151"
OCHRE = "#865e31"
MONTH = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def rates(row):
    return [100 * int(row[key]) / int(row["customers"]) for key in ("day30", "invoice30")]


def plot(data, small, solid=OCHRE):
    if small:
        width, height = 310, 563
        left, right, count_x = 99, 292, 78
        start, step, size, radius = 147, 30, 15, 4
    else:
        width, height = 780, 618
        left, right, count_x = 152, 753, 123
        start, step, size, radius = 139, 36, 17, 5
    pooled_y = start + 10 * step + 12
    margin = 4 if small else 12

    def x(percent):
        if not LOW <= percent <= HIGH:
            raise ValueError("Rate outside the shared plotting range. Review both scales.")
        return left + (right - left) * (percent - LOW) / (HIGH - LOW)

    a, b = rates(data[-1])
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">30-day repeat purchase rates by first observed purchase month, UK, 2011</title>',
        f'<desc id="desc">Among {int(data[-1]["customers"]):,} IDs, {a:.2f}% purchased on another '
        f'day and {b:.2f}% had another invoice, including same-day invoices. '
        'Each row uses the same 10 to 26 percent scale. Monthly counts are in cohorts.csv.</desc>',
        f'<rect width="{width}" height="{height}" fill="white"/>',
        '<g font-family="Arial, Helvetica, sans-serif" font-weight="400" '
        'style="font-variant-numeric:tabular-nums">',
    ]

    def text(px, py, words, font=size, anchor="start", color=BLACK):
        svg.append(f'<text x="{px:.2f}" y="{py}" font-size="{font}" fill="{color}" '
                   f'text-anchor="{anchor}">{escape(str(words))}</text>')

    def line(x1, y1, x2, y2, color="#aaa", weight=1):
        svg.append(f'<line x1="{x1:.2f}" y1="{y1}" x2="{x2:.2f}" y2="{y2}" '
                   f'stroke="{color}" stroke-width="{weight}"/>')

    def dot(px, py, filled):
        fill = solid if filled else "white"
        edge = solid if filled else BLACK
        svg.append(f'<circle cx="{px:.2f}" cy="{py}" r="{radius}" fill="{fill}" '
                   f'stroke="{edge}" stroke-width="{1 if filled else 1.6}"/>')

    if small:
        text(margin, 18, "30-day repeat purchase rates")
        text(margin, 37, "UK, by month of first observed purchase, 2011", 14)
    else:
        text(margin, 25, "30-day repeat purchase rates by first observed purchase month, UK, 2011", 19)
    for i, label in enumerate(("Purchase on another day (days 1–30)", "Second invoice (days 0–30)")):
        px, py = (10, 62 + i * 23) if small else (18 + i * 363, 57)
        dot(px, py - 5, i == 0)
        text(px + 14, py, label)

    # The month and n are fixed columns. All percentages share the same x mapping.
    head = start - 24
    text(margin, head, "Month", color=GRAY)
    text(count_x, head, "IDs", anchor="end", color=GRAY)
    for tick in range(LOW, HIGH + 1, 4 if small else 2):
        text(x(tick), head, tick, size, "middle", GRAY)
        line(x(tick), head + 9, x(tick), pooled_y - 21, "#e2e2e2")
    line(margin, pooled_y - 21, right + 10, pooled_y - 21, "#a4a4a4")
    for i, row in enumerate(data):
        pooled = row["cohort"] == "Pooled"
        y = pooled_y if pooled else start + i * step
        name = ("All" if small else "Pooled") if pooled else MONTH[int(row["cohort"][-2:]) - 1]
        n = int(row["customers"])
        r1, r2 = rates(row)
        x1, x2 = x(r1), x(r2)
        svg.append(f'<g data-cohort="{row["cohort"]}"><title>{name}, {n:,} IDs. '
                   f'Purchase on another day {r1:.2f}%, second invoice {r2:.2f}%.</title>')
        text(margin, y + 5, name)
        text(count_x, y + 5, f"{n:,}", anchor="end")
        line(x1, y, x2, y, "#858585", 1.35)
        dot(x1, y, True)
        dot(x2, y, False)
        if pooled:
            text(x1 - 10, y + 5, f"{r1:.2f}%", anchor="end")
            text(x2 + 10, y + 5, f"{r2:.2f}%")
        svg.append("</g>")
    text((left + right) / 2, 105 if small else 91, "Repeat rate (%)", size, "middle")
    if small:
        text(margin, 495, "Day 0 is the first observed purchase.", 14, color=GRAY)
        text(margin, 529, "Source: Chen (2015), UCI Online Retail.", 14, color=GRAY)
        text(margin, 548, "CC BY 4.0", 14, color=GRAY)
    else:
        text(margin, 554, "Day 0 is the first observed purchase. Each customer ID counts once.", 16, color=GRAY)
        text(margin, 591, "Source: Chen (2015), UCI Online Retail, CC BY 4.0.", 16, color=GRAY)
    svg.append("</g></svg>")
    return "\n".join(svg) + "\n"


def draw(rows, path, solid=OCHRE):
    data = [r for r in rows if r["cohort_status"] == "included"]
    expected = [f"2011-{m:02d}" for m in range(1, 11)] + ["Pooled"]
    if [r["cohort"] for r in data] != expected:
        raise ValueError("Expected ten monthly cohorts and their pooled total.")
    path.write_text(plot(data, False, solid), encoding="utf-8")
    path.with_name(path.stem + "-mobile.svg").write_text(plot(data, True, solid), encoding="utf-8")


if __name__ == "__main__":
    results = Path(__file__).resolve().parent / "results"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gray", type=Path, metavar="DIRECTORY",
                        help="Draw an alternate pair in an existing directory, changing only the solid dots.")
    alternate = parser.parse_args().gray
    if alternate is not None and not alternate.is_dir():
        parser.error("Choose an existing output directory.")
    with (results / "cohorts.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    if alternate is None:
        draw(rows, results / "repeat.svg")
    else:
        draw(rows, alternate / "repeat-gray.svg", BLACK)
