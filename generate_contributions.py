"""Render the owner's actual GitHub contribution calendar; never synthesize counts."""
import datetime as dt
import html
import json
import os
from pathlib import Path
import urllib.request

USERNAME = "HarshavardhanKurtkoti"
OUTPUT = Path(__file__).resolve().parent / "assets" / "contributions.svg"
COLORS = ["#1d302b", "#245443", "#2e805c", "#34d399", "#a7f3d0"]
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def fetch_calendar(token):
    query = """query($login:String!) {
      user(login:$login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount contributionLevel } }
          }
        }
      }
    }"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USERNAME}}).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
                 "User-Agent": "harsha-profile-calendar"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise RuntimeError("GitHub GraphQL returned errors")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def render(calendar):
    weeks = calendar["weeks"]
    if not 1 <= len(weeks) <= 54:
        raise ValueError("Invalid contribution calendar length")
    counts = []
    cells = []
    months = []
    last_month = None
    for col, week in enumerate(weeks):
        x = 26 + col * 13
        for day in week["contributionDays"]:
            d = dt.date.fromisoformat(day["date"])
            count = int(day["contributionCount"])
            counts.append(count)
            row = (d.weekday() + 1) % 7
            y = 100 + row * 13
            color = COLORS[LEVELS.index(day["contributionLevel"])]
            label = html.escape(f"{d.isoformat()}: {count} contributions")
            cells.append(f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{color}"><title>{label}</title></rect>')
            if d.month != last_month:
                if col < 51:
                    months.append(f'<text x="{x}" y="91" font-size="10" fill="#b4c0bf">{d.strftime("%b")}</text>')
                last_month = d.month
    total = int(calendar["totalContributions"])
    active = sum(c > 0 for c in counts)
    if sum(counts) != total:
        raise ValueError("Calendar totals do not reconcile")
    legend = "".join(f'<rect x="{570+i*14}" y="210" width="11" height="11" rx="2" fill="{c}"/>' for i,c in enumerate(COLORS))
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="242" viewBox="0 0 760 242" role="img" '
        f'aria-label="GitHub activity: {total} contributions across {active} active days">'
        '<rect x="1" y="1" width="758" height="240" rx="15" fill="#080d10" stroke="#33413e"/>'
        '<g font-family="Arial,sans-serif">'
        '<text x="26" y="29" fill="#a7f3d0" font-family="monospace" font-size="11">ACTIVITY / ROLLING YEAR</text>'
        f'<text x="26" y="63" fill="#f1f5f4" font-size="25" font-weight="bold">{total:,} contributions</text>'
        f'<text x="734" y="63" text-anchor="end" fill="#a7f3d0" font-size="17">{active} active days</text>'
        + "".join(months) + "".join(cells)
        + '<text x="26" y="219" fill="#b4c0bf" font-size="11">GitHub contribution calendar</text>'
        '<text x="560" y="219" text-anchor="end" fill="#b4c0bf" font-size="10">Less</text>'
        + legend + '<text x="647" y="219" fill="#b4c0bf" font-size="10">More</text></g></svg>'
    )


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("Missing GitHub token; keeping previous calendar")
    result = render(fetch_calendar(token))
    OUTPUT.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
