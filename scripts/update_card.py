"""Refresh the live numbers in assets/card.svg with real GitHub data."""
import json
import os
import re
import urllib.request
from datetime import date

CARD = "assets/card.svg"
QUERY = """query($login: String!) {
  user(login: $login) {
    createdAt
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
    contributionsCollection { contributionCalendar {
      totalContributions
      weeks { contributionDays { contributionCount } }
    } }
  }
}"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"Bearer {token}"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(f"GitHub error: {body['errors']}")
    return body["data"]["user"]


def plural(number, unit):
    return f"{number} {unit}{'' if number == 1 else 's'}"


def summarize(user, today):
    start = date.fromisoformat(user["createdAt"][:10])
    months = (today.year - start.year) * 12 + today.month - start.month - (today.day < start.day)
    calendar = user["contributionsCollection"]["contributionCalendar"]
    counts = [d["contributionCount"] for w in calendar["weeks"] for d in w["contributionDays"]]
    best = run = 0
    for count in counts:
        run = run + 1 if count else 0
        best = max(best, run)
    return {
        "uptime": f"{plural(months // 12, 'year')}, {plural(months % 12, 'month')}",
        "contributions": str(calendar["totalContributions"]),
        "active": str(sum(c > 0 for c in counts)),
        "repos": str(user["repositories"]["totalCount"]),
        "streak": plural(best, "day"),
    }


def fill(svg, values):
    for key, value in values.items():
        svg, found = re.subn(rf'(id="{key}">)[^<]*', rf"\g<1>{value}", svg)
        if found != 1:
            raise SystemExit(f"Field not found in card: {key}")
    return svg


if __name__ == "__main__":
    values = summarize(fetch(os.environ["PROFILE_USER"], os.environ["GITHUB_TOKEN"]), date.today())
    with open(CARD, encoding="utf-8") as f:
        svg = fill(f.read(), values)
    with open(CARD, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    print(values)
