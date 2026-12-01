"""Genera le card del profilo (stats, linguaggi, attivita) in stile terminale.

Uso:
  GH_TOKEN=... python scripts/profile_cards.py <username> <out_dir>
  MOCK_DATA=file.json python scripts/profile_cards.py <username> <out_dir>   # test offline
Solo libreria standard: nessuna dipendenza da installare.
"""
import json
import os
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

MONO = "'Fira Code','JetBrains Mono','Cascadia Code',Consolas,'Courier New',monospace"
G = "#00ff41"
TXT = "#b4ffc6"
DIM = "#4f8a5b"

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch(login: str) -> dict:
    mock = os.environ.get("MOCK_DATA")
    if mock:
        return json.loads(Path(mock).read_text(encoding="utf-8"))
    token = os.environ["GH_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors"):
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def frame(w: int, h: int, title: str, inner: str, extra_css: str = "") -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<defs>
  <pattern id="scan" width="3" height="3" patternUnits="userSpaceOnUse"><rect width="3" height="1" fill="#000" fill-opacity=".3"/></pattern>
  <linearGradient id="barg" x1="0" x2="1"><stop offset="0" stop-color="#003b00"/><stop offset="1" stop-color="{G}"/></linearGradient>
  <linearGradient id="barv" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#003b00"/><stop offset="1" stop-color="{G}"/></linearGradient>
</defs>
<style>
  text {{ font-family: {MONO}; }}
  .t {{ fill: {G}; font-size: 14px; font-weight: 700; }}
  .k {{ fill: {TXT}; font-size: 13px; }}
  .d {{ fill: {DIM}; font-size: 13px; }}
  .v {{ fill: {G}; font-size: 13px; font-weight: 700; }}
  .fade {{ animation: fade .4s ease-out backwards; }}
  @keyframes fade {{ from {{ opacity: 0; }} }}
  .grow {{ transform-box: fill-box; transform-origin: left; animation: grow 1.1s cubic-bezier(.2,.8,.2,1) backwards; }}
  @keyframes grow {{ from {{ transform: scaleX(0); }} }}
  .rise {{ transform-box: fill-box; transform-origin: bottom; animation: rise .9s cubic-bezier(.2,.8,.2,1) backwards; }}
  @keyframes rise {{ from {{ transform: scaleY(0); }} }}
  .cur {{ animation: blink 1s steps(1) infinite; }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}
  {extra_css}
</style>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="8" fill="#000" stroke="{G}" stroke-opacity=".8"/>
<text class="t" x="20" y="30">{escape(title)}</text>
<rect class="cur" x="{20 + len(title) * 8.5 + 6}" y="18" width="8" height="15" fill="{G}"/>
<line x1="20" y1="42" x2="{w-20}" y2="42" stroke="{G}" stroke-opacity=".35" stroke-dasharray="4 4"/>
{inner}
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="8" fill="url(#scan)"/>
</svg>
'''


def rank(total: int) -> tuple[str, float]:
    tiers = [(50, "SCRIPT KIDDIE"), (200, "APPRENTICE"), (500, "HACKER"), (1000, "ELITE"), (2000, "ROOT")]
    lo = 0
    for hi, name in tiers:
        if total < hi:
            return name, (total - lo) / (hi - lo)
        lo = hi
    return "1337", 1.0


def stats_card(u: dict) -> str:
    cc = u["contributionsCollection"]
    repos = u["repositories"]
    stars = sum(r["stargazerCount"] for r in repos["nodes"])
    total = cc["contributionCalendar"]["totalContributions"]
    rows = [
        ("contributions (1y)", total),
        ("commits (1y)", cc["totalCommitContributions"]),
        ("pull requests", u["pullRequests"]["totalCount"]),
        ("issues", u["issues"]["totalCount"]),
        ("public repos", repos["totalCount"]),
        ("stars earned", stars),
        ("followers", u["followers"]["totalCount"]),
    ]
    parts = []
    for i, (k, v) in enumerate(rows):
        y = 70 + i * 22
        dots = "." * (24 - len(k))
        parts.append(
            f'<g class="fade" style="animation-delay:{0.15 + i * 0.12:.2f}s">'
            f'<text x="20" y="{y}"><tspan class="d">&gt; </tspan><tspan class="k">{escape(k)}</tspan>'
            f'<tspan class="d"> {dots} </tspan><tspan class="v">{v}</tspan></text></g>'
        )
    name, frac = rank(total)
    cx, cy, r = 398, 128, 60
    name_size = 12 if len(name) <= 8 else 10
    circ = 2 * 3.14159 * r
    off = circ * (1 - max(0.04, min(frac, 1)))
    ring_css = (f".ring {{ stroke-dasharray: {circ:.1f}; stroke-dashoffset: {off:.1f}; "
                f"animation: ring 1.6s .4s cubic-bezier(.2,.8,.2,1) backwards; }} "
                f"@keyframes ring {{ from {{ stroke-dashoffset: {circ:.1f}; }} }} "
                f".spin {{ transform-origin: {cx}px {cy}px; animation: spin 8s linear infinite; }} "
                f"@keyframes spin {{ to {{ transform: rotate(360deg); }} }}")
    parts.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r + 10}" fill="none" stroke="{G}" stroke-opacity=".35" stroke-dasharray="2 6" class="spin"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#062b0e" stroke-width="8"/>'
        f'<circle class="ring" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{G}" stroke-width="8" '
        f'stroke-linecap="round" transform="rotate(-90 {cx} {cy})"/>'
        f'<text x="{cx}" y="{cy - 4}" text-anchor="middle" class="d" font-size="11">CLEARANCE</text>'
        f'<text x="{cx}" y="{cy + 16}" text-anchor="middle" class="v" font-size="{name_size}">{escape(name)}</text>'
    )
    return frame(495, 240, "root@matteo-spolaor :: /proc/stats", "".join(parts), ring_css)


def langs_card(u: dict) -> str:
    sizes = defaultdict(int)
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] += e["size"]
    tot = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:6]
    parts = []
    if not top:
        parts.append('<text x="20" y="80" class="d">&gt; no public code yet... compiling</text>')
    bar_x, bar_w = 150, 245
    for i, (lang, s) in enumerate(top):
        pct = s / tot * 100
        y = 72 + i * 26
        w = max(3, bar_w * pct / 100)
        parts.append(
            f'<g class="fade" style="animation-delay:{0.1 + i * 0.12:.2f}s">'
            f'<text x="20" y="{y}" class="k">{escape(lang[:16])}</text>'
            f'<rect x="{bar_x}" y="{y - 11}" width="{bar_w}" height="12" rx="2" fill="#062b0e"/>'
            f'<text x="{bar_x + bar_w + 12}" y="{y}" class="v">{pct:5.1f}%</text></g>'
            f'<rect class="grow" style="animation-delay:{0.2 + i * 0.12:.2f}s" x="{bar_x}" y="{y - 11}" '
            f'width="{w:.1f}" height="12" rx="2" fill="url(#barg)"/>'
        )
    return frame(495, 240, "/proc/languages --by-size", "".join(parts))


def activity_card(u: dict) -> str:
    days = [d for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    days = days[-30:]
    W, H = 900, 250
    left, right, top, bottom = 50, 20, 60, 200
    mx = max([d["contributionCount"] for d in days] + [1])
    n = max(len(days), 1)
    slot = (W - left - right) / n
    bw = slot * 0.62
    parts = [
        f'<line x1="{left}" y1="{bottom}" x2="{W - right}" y2="{bottom}" stroke="{G}" stroke-opacity=".5"/>',
        f'<text x="{left - 8}" y="{top + 4}" text-anchor="end" class="d" font-size="11">{mx}</text>',
        f'<text x="{left - 8}" y="{bottom + 4}" text-anchor="end" class="d" font-size="11">0</text>',
        f'<line x1="{left}" y1="{top}" x2="{W - right}" y2="{top}" stroke="{G}" stroke-opacity=".12" stroke-dasharray="3 5"/>',
    ]
    for i, d in enumerate(days):
        c = d["contributionCount"]
        x = left + i * slot + (slot - bw) / 2
        h = (bottom - top) * c / mx
        if c == 0:
            parts.append(f'<rect x="{x:.1f}" y="{bottom - 2}" width="{bw:.1f}" height="2" fill="{G}" fill-opacity=".25"/>')
        else:
            parts.append(
                f'<rect class="rise" style="animation-delay:{i * 0.03:.2f}s" x="{x:.1f}" y="{bottom - h:.1f}" '
                f'width="{bw:.1f}" height="{h:.1f}" rx="2" fill="url(#barv)"/>'
            )
        if i % 5 == 0 or i == n - 1:
            parts.append(f'<text x="{x + bw / 2:.1f}" y="{bottom + 18}" text-anchor="middle" class="d" font-size="10">{d["date"][5:]}</text>')
    total = sum(d["contributionCount"] for d in days)
    parts.append(f'<text x="{W - 20}" y="30" text-anchor="end" class="v">{total} packets / 30d</text>')
    return frame(W, H, "> packets sent to github.com", "".join(parts))


def main() -> None:
    login, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    u = fetch(login)
    (out / "stats.svg").write_text(stats_card(u), encoding="utf-8")
    (out / "langs.svg").write_text(langs_card(u), encoding="utf-8")
    (out / "activity.svg").write_text(activity_card(u), encoding="utf-8")
    print("cards written to", out)


if __name__ == "__main__":
    main()
