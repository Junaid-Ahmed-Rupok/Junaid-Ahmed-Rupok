"""Draws dist/activity.svg from live GitHub data. Run daily by .github/workflows/activity.yml."""
import json, os, pathlib, urllib.request
from collections import Counter

USER = os.environ["GITHUB_REPOSITORY_OWNER"]
Q = """query($u:String!){user(login:$u){
 repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){totalCount nodes{languages(first:10){edges{size node{name}}}}}
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}"""


def fetch():
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": Q, "variables": {"u": USER}}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=30))
    if d.get("errors"):
        raise SystemExit(d["errors"])
    return d["data"]["user"]


def draw(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    best = run = 0
    for n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    # count each repository's main languages equally, so one huge notebook does not hide everything else
    langs = Counter()
    for r in u["repositories"]["nodes"]:
        tot = sum(e["size"] for e in r["languages"]["edges"])
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"] / tot
    top = langs.most_common(5); s = sum(langs.values()) or 1
    cols = ["#ffc06a", "#8fdcff", "#3f7cff", "#7d9cd6", "#4a628f"]
    esc = lambda t: str(t).replace("&", "&amp;").replace("<", "&lt;")
    F = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'
    out = ""
    stats = [(f'{cal["totalContributions"]:,}', "contributions", "in the last year"), (sum(n > 0 for n in days), "active days", "in the last year"),
             (best, "days in a row", "longest streak"), (u["repositories"]["totalCount"], "public", "repositories")]
    for i, (n, a, b) in enumerate(stats):
        x = 48 + i * 288
        out += (f'<text x="{x}" y="86" font-size="54" font-weight="700" fill="{"#ffc06a" if i == 0 else "#f0f8ff"}">{n}</text>'
                f'<text x="{x}" y="122" font-size="22" fill="#a9bdd8">{a}</text><text x="{x}" y="150" font-size="22" fill="#a9bdd8">{b}</text>')
    x, bar, leg = 0, "", ""
    for i, (name, v) in enumerate(top):
        w = 1104 * v / sum(q for _, q in top)
        bar += f'<rect x="{48+x:.1f}" y="188" width="{max(2, w-4):.1f}" height="16" rx="4" fill="{cols[i]}"/>'
        leg += f'<circle cx="{56+i*222}" cy="240" r="7" fill="{cols[i]}"/><text x="{72+i*222}" y="247" font-size="20" fill="#a9bdd8">{esc(name.replace("Jupyter Notebook", "Jupyter"))[:13]} {100*v/s:.0f}%</text>'
        x += w
    css = ("@keyframes s{0%,40%{transform:translateX(0)}100%{transform:translateX(1500px)}}.s{animation:s 6s ease-in-out infinite}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="280" viewBox="0 0 1200 280" role="img"><title>{esc(USER)}: GitHub activity, updated daily</title><style>{css}</style>'
            '<defs><clipPath id="b"><rect x="48" y="188" width="1104" height="16" rx="4"/></clipPath><linearGradient id="g"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
            f'<rect x="1" y="1" width="1198" height="278" rx="16" fill="#0e1624" stroke="#22365a" stroke-width="2"/><g {F}>{out}{leg}</g>{bar}'
            '<g clip-path="url(#b)"><rect class="s" x="-160" y="188" width="160" height="16" fill="url(#g)"/></g></svg>')


if __name__ == "__main__":
    p = pathlib.Path("dist"); p.mkdir(exist_ok=True)
    (p / "activity.svg").write_text(draw(fetch()))
