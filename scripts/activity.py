"""Draws the Activity picture on the profile from the GitHub contribution calendar.

    python activity.py OUTPUT_FOLDER     draws it into a folder
    python activity.py --publish         draws it and puts it on the profile

The picture comes in three widths. They live on the branch "live", which holds
one commit and is replaced each time. My PC runs --publish once a month, signed
in through the GitHub command line app. What happened is in last-run.txt.
"""
import json
import subprocess
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

USER = "ayushchinmay"
REPO = f"https://api.github.com/repos/{USER}/{USER}"
AUTHOR = {"name": "Ayush Chinmay", "email": f"44492262+{USER}@users.noreply.github.com"}
WEEKS = 53
COLOURS = {
    "NONE": "#403958",
    "FIRST_QUARTILE": "#795798",
    "SECOND_QUARTILE": "#ba7095",
    "THIRD_QUARTILE": "#ff9976",
    "FOURTH_QUARTILE": "#ffe3a3",
}
QUERY = """query($user: String!) { user(login: $user) { contributionsCollection { contributionCalendar {
  totalContributions weeks { contributionDays { date contributionCount contributionLevel } } } } } }"""

# Each digit is five dots wide and seven high.
DIGITS = {
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "11110 00001 00001 01110 10000 10000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "10010 10010 10010 11111 00010 00010 00010",
    "5": "11111 10000 10000 11110 00001 00001 11110",
    "6": "01110 10000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00001 01110",
}

WIDE = dict(name="contribution-grid", w=846, h=226, pad=28, top=21, dot=1, title=(39, 18), gap=11,
            days=(68, 104, 28, 12), months=(70, 13), least=2, left=78, grid=80, cell=12, step=14,
            foot=(207, 13), less=697, key=(705, 197, 11, 15), right=818)
MIDDLE = dict(name="contribution-grid-md", w=540, h=178, pad=17, top=16, dot=1, title=(34, 16), gap=11,
              days=(41, 86, 18, 11), months=(60, 12), least=2, left=48, grid=70, cell=7, step=9,
              foot=(163, 12), less=418, key=(426, 155, 9, 13), right=523)
NARROW = dict(name="contribution-grid-sm", w=332, h=143, pad=13, top=16, dot=2 / 3, title=(28, 14), gap=8,
              days=None, months=(58, 11.5), least=3, left=13, grid=67, cell=(306 - 52) / 53, step=(306 - 52) / 53 + 1,
              foot=(128, 11.5), less=214, key=(222, 120, 9, 13), right=319)


def sign_in():
    """The sign-in that the GitHub command line app keeps for this account."""
    try:
        done = subprocess.run(["gh", "auth", "token", "--user", USER], capture_output=True, text=True, timeout=60,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except FileNotFoundError:
        raise RuntimeError("the GitHub command line app (gh) is missing") from None
    if done.returncode or not done.stdout.strip():
        raise RuntimeError(f"not signed in to GitHub as {USER}: run gh auth login")
    return done.stdout.strip()


def call(token, url, data, method="POST"):
    request = urllib.request.Request(url, data=json.dumps(data).encode(), method=method, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        return json.load(reply)


def fetch(token):
    answer = call(token, "https://api.github.com/graphql", {"query": QUERY, "variables": {"user": USER}})
    if answer.get("errors"):
        raise RuntimeError(f"GitHub said no: {answer['errors']}")
    calendar = answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(date.fromisoformat(d["date"]), d["contributionCount"], d["contributionLevel"]) for d in w["contributionDays"]]
             for w in calendar["weeks"]][-WEEKS:]
    if len(weeks) < WEEKS - 1:
        raise RuntimeError(f"GitHub sent only {len(weeks)} weeks")
    return calendar["totalContributions"], weeks


def publish(token, pictures):
    """Replaces everything on the live branch with these pictures, as one commit."""
    tree = call(token, f"{REPO}/git/trees", {"tree": [{"path": n, "mode": "100644", "type": "blob", "content": s} for n, s in pictures.items()]})
    commit = call(token, f"{REPO}/git/commits", {"message": "Activity picture", "tree": tree["sha"], "parents": [], "author": AUTHOR, "committer": AUTHOR})
    call(token, f"{REPO}/git/refs/heads/live", {"sha": commit["sha"], "force": True}, "PATCH")


def nice(number):
    return f"{number:.3f}".rstrip("0").rstrip(".")


def text(x, y, size, weight, colour, words, anchor="start"):
    return (f'<text x="{nice(x)}" y="{y}" font-family="Segoe UI,Arial,sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{colour}" text-anchor="{anchor}">{words}</text>')


def months(weeks):
    """The week each month starts in, and how many weeks it covers here."""
    starts = []
    for column, week in enumerate(weeks):
        sunday = week[0][0] if week[0][0].weekday() == 6 else week[-1][0] - timedelta(6)
        first = next((d for d in (sunday + timedelta(n) for n in range(7)) if d.day == 1), None)
        if first:
            starts.append((column, first.strftime("%b")))
        elif column == 0:
            starts.append((0, sunday.strftime("%b")))
    ends = [column for column, _ in starts[1:]] + [len(weeks)]
    return [(column, end - column, name) for (column, name), end in zip(starts, ends)]


def draw(s, total, weeks):
    first, last = weeks[0][0][0], weeks[-1][-1][0]
    day = lambda d: f"{d.day} {d:%b %Y}"
    left, top, cell, step = s["left"], s["grid"], s["cell"], s["step"]
    number = str(total)
    dots = "".join(f"M{18 * i + 3 * x} {3 * y}h3v3h-3z" for i, digit in enumerate(number)
                   for y, row in enumerate(DIGITS[digit].split()) for x, on in enumerate(row) if on == "1")
    after = s["pad"] + (18 * len(number) - 3) * s["dot"] + s["gap"]
    title_y, title_size = s["title"]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{s["w"]}" height="{s["h"]}" viewBox="0 0 {s["w"]} {s["h"]}" role="img">',
        f"<title>{total} contributions in the last year</title>",
        f"<desc>Daily contributions on GitHub from {day(first)} through {day(last)}. Brighter squares mark more contributions.</desc>",
        '<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#171933"/><stop offset="1" stop-color="#292341"/></linearGradient></defs>',
        f'<rect width="{s["w"]}" height="{s["h"]}" rx="8" fill="url(#sky)"/>',
        f'<g transform="translate({s["pad"]} {s["top"]}) scale({s["dot"]})"><path fill="#ffe3a3" d="{dots}"/></g>',
        text(after, title_y, title_size, 600, "#fff4da", "contributions in the last year"),
    ]
    if s["days"]:
        x, y, apart, size = s["days"]
        out += [text(x, y + apart * i, size, 400, "#bcb3d0", name, "end") for i, name in enumerate(("Mon", "Wed", "Fri"))]
    y, size = s["months"]
    for column, span, name in months(weeks):
        if span < s["least"]:
            continue
        if s["days"]:
            out.append(text(left + column * step, y, size, 500, "#e0d6ec", name))
        else:
            out.append(text(left + (column + span / 2) * step - 0.5, y, size, 500, "#e0d6ec", name, "middle"))
    out.append('<g shape-rendering="crispEdges">')
    for column, week in enumerate(weeks):
        for when, count, level in week:
            x, y = left + column * step, top + (when.weekday() + 1) % 7 * step
            out.append(f'<g><title>{when} · {count} contribution{"" if count == 1 else "s"}</title><rect x="{nice(x)}" y="{nice(y)}" '
                       f'width="{nice(cell)}" height="{nice(cell)}" fill="{COLOURS[level]}"/></g>')
    out.append("</g>")
    y, size = s["foot"]
    out += [text(s["pad"], y, size, 400, "#d9cde6", f"As of {day(last)}"), text(s["less"], y, size, 400, "#d9cde6", "Less", "end")]
    x, y, size, apart = s["key"]
    out += [f'<rect x="{x + apart * i}" y="{y}" width="{size}" height="{size}" fill="{c}"/>' for i, c in enumerate(COLOURS.values())]
    out += [text(s["right"], s["foot"][0], s["foot"][1], 400, "#d9cde6", "More", "end"), "</svg>", ""]
    return "\n".join(out)


def main(where):
    token = sign_in()
    total, weeks = fetch(token)
    pictures = {f"{s['name']}.svg": draw(s, total, weeks) for s in (WIDE, MIDDLE, NARROW)}
    if where == "--publish":
        publish(token, pictures)
        return f"updated, {total} contributions"
    folder = Path(where)
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in pictures.items():
        (folder / name).write_text(text, encoding="utf-8", newline="\n")
    return f"drawn, {total} contributions"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    # With only one turn a month, a bad connection gets a few more tries.
    for wait in (60, 600, 1800, 0) if sys.argv[1] == "--publish" else (0,):
        try:
            said, failed, again = main(sys.argv[1]), False, False
        except Exception as e:  # There is no window to show it in, so it goes in the note.
            said, failed, again = f"not updated: {e}", True, isinstance(e, OSError)
        if not again or not wait:
            break
        time.sleep(wait)
    if sys.argv[1] == "--publish":
        Path(__file__).with_name("last-run.txt").write_text(f"{datetime.now():%d %b %Y %H:%M}: {said}\n", encoding="utf-8")
    if sys.stdout:
        print(said)
    sys.exit(failed)
