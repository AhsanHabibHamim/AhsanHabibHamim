"""Builds assets/dashboard.svg (KinTech palette) from public GitHub data. Stdlib only."""
import json, os, re, sys, datetime as dt, urllib.request
from html import escape

USER = os.environ.get("GH_USER", "AhsanHabibHamim")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "dashboard.svg")
BG, LIME, WHITE, MUTED, DIM, PANEL = "#0A1F1C", "#C6FF3D", "#F2F6F4", "#8FA8A0", "#6F8A82", "#0F2B27"

def get(url, accept="application/vnd.github+json"):
    h = {"User-Agent": "profile-stats", "Accept": accept}
    if TOKEN and "api.github.com" in url:
        h["Authorization"] = f"Bearer {TOKEN}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def rest():
    user = json.loads(get(f"https://api.github.com/users/{USER}"))
    repos, page = [], 1
    while True:
        chunk = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}"))
        repos += chunk
        if len(chunk) < 100: break
        page += 1
    own = [r for r in repos if not r["fork"]]
    stars = sum(r["stargazers_count"] for r in own)
    langs = {}
    for r in own:
        if r["language"]: langs[r["language"]] = langs.get(r["language"], 0) + 1
    return user, len(own), stars, langs

def contributions():
    html = get(f"https://github.com/users/{USER}/contributions", "text/html")
    days = {}
    for m in re.finditer(r'<td[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="([^"]+)"', html):
        days[m.group(2)] = [m.group(1), 0]
    for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>\s*([^<]*?)\s*</tool-tip>', html):
        if m.group(1) in days:
            n = re.match(r"(\d+) contribution", m.group(2))
            days[m.group(1)][1] = int(n.group(1)) if n else 0
    series = sorted((d, c) for d, c in days.values())
    total = sum(c for _, c in series)
    longest = run = 0
    for _, c in series:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur = 0
    rev = list(reversed(series))
    if rev and rev[0][1] == 0: rev = rev[1:]
    for _, c in rev:
        if c: cur += 1
        else: break
    return total, cur, longest

def tile(x, y, label, value, sub):
    return (f'<g transform="translate({x} {y})"><rect class="tl" width="190" height="130" rx="16" fill="{PANEL}" stroke="{LIME}" stroke-opacity=".14"/>'
            f'<text x="20" y="34" class="lb">{escape(label)}</text>'
            f'<text x="20" y="84" class="num">{escape(str(value))}</text>'
            f'<text x="20" y="108" class="sb">{escape(sub)}</text></g>')

def build():
    user, repos, stars, langs = rest()
    try: total, cur, longest = contributions()
    except Exception as e:
        print("contrib fetch failed:", e, file=sys.stderr); total = cur = longest = "-"
    tiles = [("CONTRIBUTIONS", total, "last 12 months"), ("CURRENT STREAK", cur, "days in a row"),
             ("LONGEST STREAK", longest, "days in a row"), ("PUBLIC REPOS", repos, "original work"),
             ("TOTAL STARS", stars, "across repos"), ("FOLLOWERS", user["followers"], "on GitHub")]
    t = "".join(tile(24 + (i % 3) * 214, 24 + (i // 3) * 152, *x) for i, x in enumerate(tiles))
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    s = sum(v for _, v in top) or 1
    rows = ""
    for i, (name, v) in enumerate(top):
        y = 92 + i * 44; pct = v / s
        rows += (f'<text x="684" y="{y}" class="ln">{escape(name)}</text><text x="976" y="{y}" class="ln" text-anchor="end" fill="{MUTED}">{round(pct*100)}%</text>'
                 f'<rect x="684" y="{y+10}" width="292" height="8" rx="4" fill="{PANEL}"/>'
                 f'<rect x="684" y="{y+10}" width="{max(8, round(292*pct))}" height="8" rx="4" fill="{LIME}"/>')
    today = dt.date.today().isoformat()
    svg = f'''<svg width="1000" height="330" viewBox="0 0 1000 330" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub stats">
<style>text{{font-family:'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif}}
.lb{{font-size:12px;font-weight:700;letter-spacing:2px;fill:{MUTED}}}.num{{font-size:46px;font-weight:800;fill:{LIME}}}
.sb{{font-size:13px;fill:{DIM}}}.ln{{font-size:15px;font-weight:600;fill:{WHITE}}}
@keyframes up{{from{{opacity:0}}to{{opacity:1}}}}rect.tl,text{{animation:up .8s ease both}}</style>
<rect x="1" y="1" width="998" height="328" rx="22" fill="{BG}" stroke="{LIME}" stroke-opacity=".22" stroke-width="2"/>
{t}
<line x1="652" y1="28" x2="652" y2="302" stroke="{LIME}" stroke-opacity=".14"/>
<text x="684" y="52" class="lb">TOP LANGUAGES</text>
{rows}
<text x="976" y="314" font-size="11" fill="{DIM}" text-anchor="end">auto-updated {today}</text>
</svg>'''
    open(OUT, "w", encoding="utf-8").write(svg)
    print("wrote", OUT, dict(total=total, cur=cur, longest=longest, repos=repos, stars=stars, langs=top))

if __name__ == "__main__":
    build()
