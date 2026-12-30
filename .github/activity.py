"""Render a public GitHub contribution calendar in the profile's Dusk palette."""
from datetime import date, timedelta
import json
import sys


COLORS = {
    "NONE": "#35334f",
    "FIRST_QUARTILE": "#836096",
    "SECOND_QUARTILE": "#c47b95",
    "THIRD_QUARTILE": "#f59979",
    "FOURTH_QUARTILE": "#ffe6a4",
}

# A five-by-seven pixel alphabet for the two counters.
DIGITS = [
    (14, 17, 19, 21, 25, 17, 14), (4, 12, 4, 4, 4, 4, 14),
    (14, 17, 1, 2, 4, 8, 31), (30, 1, 1, 14, 1, 1, 30),
    (2, 6, 10, 18, 31, 2, 2), (31, 16, 16, 30, 1, 1, 30),
    (14, 16, 16, 30, 17, 17, 14), (31, 1, 2, 4, 8, 8, 8),
    (14, 17, 17, 14, 17, 17, 14), (14, 17, 17, 15, 1, 1, 14),
]


def counter(n, x):
    dots = []
    for i, digit in enumerate(str(n)):
        for row, bits in enumerate(DIGITS[int(digit)]):
            for col in range(5):
                if bits & (16 >> col):
                    dots.append(f"M{x + 4*(6*i + col)} {20 + row*4}h4v4h-4Z")
    path = "".join(dots)
    return f'<path fill="#ffe6a4" d="{path}"/>', x + 24 * len(str(n)) + 8


def render(user):
    repos = int(user["repositories"]["totalCount"])
    calendar = user["contributionsCollection"]["contributionCalendar"]
    count = int(calendar["totalContributions"])
    days = [d for w in calendar["weeks"] for d in w["contributionDays"]]
    dates = [date.fromisoformat(d["date"]) for d in days]
    if not 365 <= len(dates) <= 372 or any(
        b - a != timedelta(days=1) for a, b in zip(dates, dates[1:])
    ):
        raise ValueError("Incomplete contribution calendar")
    first_sunday = dates[0] - timedelta(days=(dates[0].weekday() + 1) % 7)
    columns = (dates[-1] - first_sunday).days // 7 + 1
    start = (800 - columns * 14 + 2) // 2
    paths = {level: [] for level in COLORS}
    months = []
    for d, day in zip(dates, days):
        col, row = divmod((d - first_sunday).days, 7)
        x, y = start + col * 14, 87 + row * 14
        paths[day["contributionLevel"]].append(f"M{x} {y}h12v12h-12Z")
        if d.day == 1 and col < columns - 2:
            cls = "quarter" if d.month in (1, 4, 7, 10) else "other"
            months.append(f'<text class="{cls}" x="{x}" y="77">{d:%b}</text>')
    total, tx = counter(count, start)
    public, rx = counter(repos, 404)
    until = dates[-1].strftime("%d %b %Y")
    title = f"{count} contributions in the year through {until} · {repos} public repositories"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="206" viewBox="0 0 800 206" role="img">',
        f"<title>{title}</title>",
        '<style>.compact {display:none} @media(max-width:550px) {'
        '.compact {display:inline;font-size:27px} .wide,.other {display:none} '
        '.quarter {font-size:23px}}</style>',
        '<rect width="800" height="206" rx="7" fill="#1e1e36"/>',
        total, public,
        '<g font-family="Arial, sans-serif" font-size="20" fill="#fff5e3">',
        '<g class="wide">',
        f'<text x="{tx}" y="41">contributions this past year</text>',
        f'<text x="{rx}" y="41">public repos</text>',
        f'<text x="{800-start}" y="40" text-anchor="end" font-size="17" fill="#d6c6dd">{until}</text>',
        '</g><g class="compact">',
        f'<text x="{tx}" y="43">contributions</text>',
        f'<text x="{rx}" y="43">public repos</text></g>',
        '<g font-size="15" fill="#c7bbd8">', *months, '</g></g>',
    ]
    for level, cells in paths.items():
        if cells:
            parts.append(f'<path fill="{COLORS[level]}" d="{"".join(cells)}"/>')
    parts.append('</svg>')
    return "\n".join(parts)


if __name__ == "__main__":
    data = json.load(sys.stdin)
    if data.get("errors"):
        raise SystemExit("Could not read the public contribution calendar")
    print(render(data["data"]["user"]))
