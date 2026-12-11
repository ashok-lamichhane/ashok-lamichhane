"""Builds the SVG cards shown on the GitHub profile README.

    python scripts/build_profile.py            # hero + node palette + execution log
    python scripts/build_profile.py --static   # hero + node palette only (no API calls)

The execution log reads public data from the GitHub API, using GH_TOKEN or
GITHUB_TOKEN when set. Everything is drawn here, so the profile never depends
on a third-party stats service.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape
from pathlib import Path

USER = "ashok-lamichhane"
OUT = Path(__file__).resolve().parent.parent / "assets"

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

THEMES = {
    "dark": dict(bg="#0d1117", canvas="#10151d", dot="#262d38", node="#171c25", border="#2b3240",
                 text="#e6edf3", muted="#8b949e", edge="#4b5563", ok="#3fb950", okbg="#12261a"),
    "light": dict(bg="#ffffff", canvas="#f6f8fa", dot="#d5dbe1", node="#ffffff", border="#d0d7de",
                  text="#1f2328", muted="#59636e", edge="#9aa4af", ok="#1a7f37", okbg="#dafbe1"),
}
TRIGGER, AI, LOGIC, N8N, MSFT, PY = "#ff6d5a", "#8b5cf6", "#f59e0b", "#ea4b71", "#0f6cbd", "#14b8a6"
AGENTIC = "#6366f1"


def svg_open(w, h, t, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>'
            f'<defs><pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse">'
            f'<circle cx="1.5" cy="1.5" r="1.2" fill="{t["dot"]}"/></pattern></defs>')


def canvas(x, y, w, h, t):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{t["canvas"]}" stroke="{t["border"]}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="url(#dots)"/>')


def txt(x, y, s, size, fill, weight=400, family=SANS, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{escape(s)}</text>')


def check(cx, cy, t, r=9):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{t["okbg"]}" stroke="{t["ok"]}" stroke-width="1.3"/>'
            f'<path d="M{cx - r * .45},{cy} l{r * .3},{r * .32} l{r * .55},{-r * .62}" fill="none" '
            f'stroke="{t["ok"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')


def node(x, y, w, h, color, title, sub, t, icon, rounded_left=False, glow=False):
    r = h / 2 if rounded_left else 10
    if rounded_left:
        shape = (f'<path d="M{x + r},{y} H{x + w - 10} Q{x + w},{y} {x + w},{y + 10} V{y + h - 10} '
                 f'Q{x + w},{y + h} {x + w - 10},{y + h} H{x + r} A{r},{r} 0 0 1 {x + r},{y} Z" ')
    else:
        shape = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" '
    out = shape + f'fill="{t["node"]}" stroke="{color}" stroke-width="1.6"/>'
    if glow:
        out += (f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" rx="13" fill="none" '
                f'stroke="{color}" stroke-width="2"><animate attributeName="opacity" values="0;.55;0" '
                f'dur="2.4s" repeatCount="indefinite"/></rect>')
    ix, iy = x + 14, y + h / 2 - 17
    out += f'<rect x="{ix}" y="{iy}" width="34" height="34" rx="8" fill="{color}"/>' + icon(ix + 17, iy + 17)
    out += txt(ix + 46, y + h / 2 - 3, title, 13.5, t["text"], 700)
    out += txt(ix + 46, y + h / 2 + 14, sub, 11, t["muted"])
    return out


def icon_bolt(cx, cy):
    return f'<path d="M{cx + 2},{cy - 11} L{cx - 7},{cy + 2} H{cx} L{cx - 2},{cy + 11} L{cx + 7},{cy - 2} H{cx} Z" fill="#fff"/>'


def icon_robot(cx, cy):
    return (f'<rect x="{cx - 9}" y="{cy - 6}" width="18" height="14" rx="4" fill="#fff"/>'
            f'<circle cx="{cx - 4}" cy="{cy + 1}" r="2" fill="{AI}"/><circle cx="{cx + 4}" cy="{cy + 1}" r="2" fill="{AI}"/>'
            f'<line x1="{cx}" y1="{cy - 6}" x2="{cx}" y2="{cy - 11}" stroke="#fff" stroke-width="2"/>'
            f'<circle cx="{cx}" cy="{cy - 12}" r="2" fill="#fff"/>')


def icon_switch(cx, cy):
    return (f'<path d="M{cx - 9},{cy} H{cx - 2} M{cx - 2},{cy} L{cx + 8},{cy - 7} M{cx - 2},{cy} H{cx + 8} '
            f'M{cx - 2},{cy} L{cx + 8},{cy + 7}" stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round"/>')


def icon_flow(cx, cy):
    return (f'<circle cx="{cx - 6}" cy="{cy - 5}" r="3.5" fill="#fff"/><circle cx="{cx + 7}" cy="{cy - 5}" r="3.5" fill="#fff"/>'
            f'<circle cx="{cx}" cy="{cy + 7}" r="3.5" fill="#fff"/><path d="M{cx - 6},{cy - 5} H{cx + 7} L{cx},{cy + 7} Z" '
            f'stroke="#fff" stroke-width="1.6" fill="none"/>')


def icon_arrow(cx, cy):
    return (f'<path d="M{cx - 9},{cy + 4} C{cx - 9},{cy - 6} {cx + 1},{cy - 6} {cx + 6},{cy - 6}" stroke="#fff" '
            f'stroke-width="2.4" fill="none" stroke-linecap="round"/><path d="M{cx + 3},{cy - 11} L{cx + 9},{cy - 6} '
            f'L{cx + 3},{cy - 1}" stroke="#fff" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M{cx - 9},{cy + 9} H{cx + 9}" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>')


def icon_spark(cx, cy):
    """Three linked agents: a small network of nodes."""
    pts = [(cx, cy - 8), (cx - 8, cy + 6), (cx + 8, cy + 6)]
    lines = "".join(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#fff" stroke-width="1.8"/>'
                    for a, b in ((pts[0], pts[1]), (pts[1], pts[2]), (pts[2], pts[0])))
    return lines + "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="#fff"/>' for x, y in pts)


def icon_code(cx, cy):
    return (f'<path d="M{cx - 4},{cy - 7} L{cx - 10},{cy} L{cx - 4},{cy + 7} M{cx + 4},{cy - 7} L{cx + 10},{cy} '
            f'L{cx + 4},{cy + 7}" stroke="#fff" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


def edge(d, t, pid, begin, dur=3.0, dashed=False):
    style = 'stroke-dasharray="5 5"' if dashed else ""
    out = f'<path id="{pid}" d="{d}" fill="none" stroke="{t["edge"]}" stroke-width="2" {style}/>'
    if not dashed:
        out += (f'<circle r="4" fill="{t["ok"]}" opacity="0"><animateMotion dur="{dur}s" begin="{begin}s" '
                f'repeatCount="indefinite" keyPoints="0;1;1" keyTimes="0;.35;1" calcMode="linear">'
                f'<mpath href="#{pid}"/></animateMotion><animate attributeName="opacity" values="1;1;0;0" '
                f'keyTimes="0;.34;.36;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/></circle>')
    return out


def rotating(x, y, lines, size, color, period=12.0):
    n, out = len(lines), ""
    for i, line in enumerate(lines):
        s, e = i / n, (i + 1) / n
        pts = [(0, 0), (s, 0), (s + .02, 1), (e - .02, 1), (e, 0), (1, 0)]
        dedup = []
        for k, v in pts:
            if dedup and k == dedup[-1][0]:
                dedup[-1] = (k, v)
            else:
                dedup.append((k, v))
        out += txt(x, y, line, size, color, 600, extra=f'opacity="{1 if i == 0 else 0}"')[:-7]
        out += (f'<animate attributeName="opacity" dur="{period}s" repeatCount="indefinite" '
                f'keyTimes="{";".join(f"{k:.3f}" for k, _ in dedup)}" values="{";".join(str(v) for _, v in dedup)}"/></text>')
    return out


def hero(t):
    W, H = 900, 380
    o = svg_open(W, H, t, "Ashok Lamichhane, AI and Automation Engineer: a profile drawn as an automation workflow")
    o += txt(32, 38, "// workflow: ashok-lamichhane.json", 12.5, t["muted"], family=MONO)
    o += txt(30, 78, "Ashok Lamichhane", 36, t["text"], 800)
    o += rotating(32, 109, ["AI & Automation Engineer", "n8n · Power Automate · AI agents",
                            "LLMs, RAG & machine learning", "I turn manual work into workflows"], 18, TRIGGER)
    # active toggle + status
    o += f'<rect x="756" y="24" width="112" height="28" rx="14" fill="{t["node"]}" stroke="{t["border"]}"/>'
    o += txt(772, 43, "Active", 13, t["text"], 600)
    o += f'<rect x="824" y="30" width="34" height="16" rx="8" fill="{t["ok"]}"/><circle cx="850" cy="38" r="6" fill="#fff"/>'
    o += check(733, 38, t, 8)
    o += txt(868, 82, "Executed successfully", 13, t["ok"], 600, anchor="end")
    o += txt(868, 102, "Kathmandu, Nepal · UTC+5:45", 11.5, t["muted"], family=MONO, anchor="end")

    o += canvas(16, 128, 868, 238, t)
    cy = 232
    o += edge(f"M196,{cy} H240", t, "e1", 0)
    o += txt(218, cy - 9, "1 item", 9.5, t["muted"], family=MONO, anchor="middle")
    o += edge(f"M440,{cy} H474", t, "e2", 1.05)
    for i, yc in enumerate((172, 232, 292)):
        o += edge(f"M606,{cy} C636,{cy} 618,{yc} 648,{yc}", t, f"o{i}", 1.9 + i * .12)
    # sub-nodes of the agent (n8n style)
    for x, label in ((272, "LLM"), (340, "Memory"), (408, "Tools")):
        o += edge(f"M{x},276 V306", t, f"s{x}", 0, dashed=True)
        o += f'<rect x="{x - 5}" y="271" width="10" height="10" transform="rotate(45 {x} 276)" fill="{AI}"/>'
        o += f'<circle cx="{x}" cy="322" r="15" fill="{t["node"]}" stroke="{AI}" stroke-width="1.5"/>'
        o += f'<circle cx="{x}" cy="322" r="4" fill="{AI}"/>'
        o += txt(x, 353, label, 10.5, t["muted"], anchor="middle")
    o += node(34, cy - 34, 162, 68, TRIGGER, "Profile opened", "trigger · on visit", t, icon_bolt, rounded_left=True)
    o += node(240, cy - 44, 200, 88, AI, "AI Agent", "Ashok Lamichhane", t, icon_robot, glow=True)
    o += txt(300, cy + 27, "reason → act", 10, t["muted"], family=MONO)
    o += node(474, cy - 30, 132, 60, LOGIC, "Route", "by use-case", t, icon_switch)
    outs = ((N8N, "n8n workflows", "self-hosted · AI agents", icon_flow),
            (AGENTIC, "Agentic AI Systems", "multi-agent · tool use", icon_spark),
            (PY, "Python & ML", "pipelines · GitHub Actions", icon_code))
    for (color, title, sub, ic), yc in zip(outs, (172, 232, 292)):
        o += node(648, yc - 25, 198, 50, color, title, sub, t, ic)
        o += check(864, yc, t, 8)
    return o + "</svg>"


PALETTE = [
    ("ORCHESTRATION", TRIGGER, ["n8n", "Power Automate", "Make", "Zapier", "GitHub Actions", "Webhooks & cron"]),
    ("AI & LLM", AI, ["AI agents", "RAG", "LLM APIs (OpenAI · Claude)", "LangChain", "Hugging Face", "PyTorch", "QLoRA fine-tuning"]),
    ("CONNECTORS", MSFT, ["Microsoft 365", "SharePoint", "Outlook", "Teams", "Excel", "Gmail", "Telegram Bot API", "REST APIs"]),
    ("DATA & CODE", PY, ["Python", "FastAPI", "Node.js", "SQL", "MongoDB", "pandas", "Docker"]),
]


def palette(t):
    W, x0, x1 = 900, 196, 868
    rows, y = [], 82
    for cat, color, items in PALETTE:
        x, chips = x0, []
        for it in items:
            w = len(it) * 7.3 + 34
            if x + w > x1:
                x, y = x0, y + 40
            chips.append((x, y, w, it))
            x += w + 10
        rows.append((cat, color, chips, chips[0][1]))
        y += 52
    H = y + 6
    o = svg_open(W, H, t, "Tools: n8n, Power Automate, Make, Zapier, AI agents, RAG, LLM APIs, Microsoft 365 connectors, Python")
    o += canvas(16, 16, 868, H - 24, t)
    o += txt(40, 50, "Node palette", 16, t["text"], 700)
    o += txt(152, 50, "· the building blocks I wire together", 12.5, t["muted"])
    o += f'<rect x="676" y="34" width="190" height="26" rx="13" fill="{t["node"]}" stroke="{t["border"]}"/>'
    o += txt(696, 51, "⌕  search nodes…", 12, t["muted"], family=MONO)
    for cat, color, chips, ry in rows:
        o += f'<rect x="40" y="{ry + 9}" width="4" height="16" rx="2" fill="{color}"/>'
        o += txt(52, ry + 22, cat, 11.5, color, 700, family=MONO)
        for x, cy, w, it in chips:
            o += f'<rect x="{x}" y="{cy}" width="{w}" height="32" rx="8" fill="{t["node"]}" stroke="{t["border"]}"/>'
            o += f'<circle cx="{x + 14}" cy="{cy + 16}" r="4" fill="{color}"/>'
            o += txt(x + 25, cy + 20.5, it, 12.5, t["text"], 500)
    return o + "</svg>"


LANG_COLORS = {"Python": "#3572A5", "Jupyter Notebook": "#DA5B0B", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
               "HTML": "#e34c26", "CSS": "#663399", "SCSS": "#c6538c", "PHP": "#4F5D95", "Dart": "#00B4AB",
               "Shell": "#89e051", "C++": "#f34b7d", "Java": "#b07219"}


def api(path, query=None):
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    url = "https://api.github.com/" + ("graphql" if query else path)
    data = json.dumps({"query": query}).encode() if query else None
    req = urllib.request.Request(url, data=data, headers={"Accept": "application/vnd.github+json",
                                                         "User-Agent": "profile-stats"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect():
    q = """{ user(login: "%s") {
      contributionsCollection { totalCommitContributions contributionCalendar { totalContributions } }
      pullRequests { totalCount }
      repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 100, isFork: false) {
        totalCount nodes { name defaultBranchRef { name }
          languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } } } } }""" % USER
    u = api("", q)["data"]["user"]
    langs, scheduled = {}, 0
    for repo in u["repositories"]["nodes"]:
        edges = repo["languages"]["edges"]
        total = sum(e["size"] for e in edges) or 1
        for e in edges:  # every repository counts equally, split by its own byte share
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"] / total
        wfs = api(f"repos/{USER}/{repo['name']}/actions/workflows").get("workflows", [])
        for wf in wfs:
            if wf["state"] != "active" or not wf["path"].startswith(".github/workflows/"):
                continue
            branch = (repo["defaultBranchRef"] or {}).get("name", "main")
            raw = f"https://raw.githubusercontent.com/{USER}/{repo['name']}/{branch}/{wf['path']}"
            with urllib.request.urlopen(urllib.request.Request(raw, headers={"User-Agent": "profile-stats"}), timeout=30) as r:
                scheduled += "schedule:" in r.read().decode(errors="replace")
    c = u["contributionsCollection"]
    return dict(contrib=c["contributionCalendar"]["totalContributions"], commits=c["totalCommitContributions"],
                prs=u["pullRequests"]["totalCount"], repos=u["repositories"]["totalCount"],
                scheduled=scheduled, langs=langs)


def stats(t, s):
    W, H = 900, 262
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    o = svg_open(W, H, t, f"GitHub activity: {s['contrib']} contributions in the last year, {s['commits']} commits, "
                          f"{s['prs']} pull requests, {s['scheduled']} scheduled automations")
    o += canvas(16, 16, 868, 230, t)
    o += txt(40, 50, "Execution log", 16, t["text"], 700)
    o += txt(158, 50, "· GitHub activity", 12.5, t["muted"])
    o += check(700, 45, t, 8)
    o += txt(714, 50, f"Success · {today}", 12, t["ok"], 600, family=MONO)
    rows = [("Contributions · last 12 months", s["contrib"]), ("Commits · last 12 months", s["commits"]),
            ("Pull requests opened", s["prs"]), ("Public repositories", s["repos"]),
            ("Scheduled automations running", s["scheduled"])]
    for i, (label, val) in enumerate(rows):
        y = 86 + i * 31
        o += f'<line x1="70" y1="{y + 15}" x2="70" y2="{y + 31 - 15}" stroke="{t["border"]}"/>' if i < 4 else ""
        o += check(70, y, t, 8)
        o += txt(88, y + 4.5, label, 13, t["text"])
        o += txt(440, y + 4.5, f"{val:,}", 14, t["text"], 700, family=MONO, anchor="end")
    # languages
    o += f'<line x1="474" y1="72" x2="474" y2="226" stroke="{t["border"]}"/>'
    o += txt(500, 88, "OUTPUT · languages across repositories", 11, t["muted"], 700, family=MONO)
    total = sum(s["langs"].values()) or 1
    top = sorted(s["langs"].items(), key=lambda kv: -kv[1])[:6]
    x, bw = 500, 360
    o += f'<clipPath id="bar"><rect x="500" y="102" width="{bw}" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">'
    o += f'<rect x="500" y="102" width="{bw}" height="10" fill="{t["border"]}"/>'
    for name, v in top:
        w = bw * v / total
        o += f'<rect x="{x:.1f}" y="102" width="{w:.1f}" height="10" fill="{LANG_COLORS.get(name, "#8b949e")}"/>'
        x += w
    o += "</g>"
    for i, (name, v) in enumerate(top):
        lx, ly = 500 + (i % 2) * 184, 140 + (i // 2) * 30
        o += f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{LANG_COLORS.get(name, "#8b949e")}"/>'
        o += txt(lx + 16, ly, name, 12.5, t["text"])
        o += txt(lx + 172, ly, f"{100 * v / total:.0f}%", 12, t["muted"], family=MONO, anchor="end")
    return o + "</svg>"


def main():
    OUT.mkdir(exist_ok=True)
    for name, t in THEMES.items():
        (OUT / f"hero-{name}.svg").write_text(hero(t))
        (OUT / f"palette-{name}.svg").write_text(palette(t))
    if "--static" not in sys.argv:
        s = collect()
        for name, t in THEMES.items():
            (OUT / f"stats-{name}.svg").write_text(stats(t, s))
        print({k: v for k, v in s.items() if k != "langs"})


if __name__ == "__main__":
    main()
