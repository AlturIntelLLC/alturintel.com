#!/usr/bin/env python3
"""Build the Altur Intel Instagram pages from brief/data/*.json.

Run from the repository root after build_brief.py:  python3 tools/build_ig.py
Writes ig/<date>/index.html for every issue and ig/index.html (latest post
plus archive). ig.alturintel.com forwards to https://alturintel.com/ig/.
The slides are drawn in the browser by /assets/ig.js, so only text files
are committed. Only the Python standard library is used.

Optional "instagram" block in an issue's JSON overrides the defaults:
  "instagram": {
    "headline": "Hook for slide 1 (defaults to the issue title)",
    "points":   ["3 short lines for slide 1 (default: the moves' titles)"],
    "stats":    [{"name": "S&P 500", "value": "6,984.58", "change": "-1.15%"}],  # up to 3
    "caption":  "Full caption text (default: built from dek and moves)",
    "hashtags": ["#DailyBrief", "..."]
  }
"""
import datetime as dt
import glob
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_TAGS = ["#DailyBrief", "#AlturIntel", "#Markets", "#StockMarket", "#Investing",
                "#Economy", "#SmallBusiness", "#PersonalFinance", "#Bitcoin", "#WorldNews"]
PREFERRED_STATS = ["S&P 500", "Nasdaq", "Bitcoin"]
e = lambda s: html.escape(str(s or ""), quote=True)


def pick_stats(markets):
    by = {m["name"]: m for m in markets or []}
    out = [by[n] for n in PREFERRED_STATS if n in by]
    for m in markets or []:
        if len(out) >= 3:
            break
        if m not in out:
            out.append(m)
    return out[:3]


def build_caption(issue, ig):
    if ig.get("caption"):
        cap = ig["caption"].strip()
    else:
        lines = [issue["title"] + ".", "", issue["dek"], ""]
        for m in issue.get("moves", [])[:3]:
            lines.append(f"→ {m['title']}. {m['move']}")
        n = issue.get("number")
        if n:
            lines += ["", f"Number of the day: {n['value']} {n['stat']}"]
        lines += ["", "Swipe for the number of the day and something to think on.",
                  "Read the full Brief at alturintel.com/brief (link in bio).",
                  "", "For information only, not financial advice."]
        cap = "\n".join(lines)
    tags = " ".join(ig.get("hashtags") or DEFAULT_TAGS)
    cap = f"{cap}\n\n{tags}"
    if len(cap) > 2200:  # Instagram's caption limit
        cap = cap[:2190].rsplit(" ", 1)[0] + "…"
    return cap


def post_data(issue):
    ig = issue.get("instagram") or {}
    d = dt.date.fromisoformat(issue["date"])
    q = issue.get("quote") or {}
    return {
        "date": d.isoformat(),
        "date_long": d.strftime("%A, %B %-d, %Y"),
        "headline": ig.get("headline") or issue["title"],
        "points": ig.get("points") or [m["title"] for m in issue.get("moves", [])][:3],
        "stats": ig.get("stats") or pick_stats(issue.get("markets")),
        "number": issue.get("number") or {},
        "quote": {"text": q.get("text", ""), "author": q.get("author", ""), "work": q.get("work", "")},
        "caption": build_caption(issue, ig),
    }


CSS = """
.ig h1{font-size:clamp(34px,5vw,54px);margin:6px 0 10px}
.ig .lead{color:var(--mute);max-width:60ch}
.slides{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:18px;margin:28px 0}
.slides figure{margin:0}
.slides canvas{display:block;width:100%;height:auto;border-radius:14px;border:1px solid var(--line);background:#080808}
.slides figcaption{margin-top:8px;font-size:15px}
.actions{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 20px}
.btn.ghost{background:transparent;color:var(--ink)}
.btn[disabled]{opacity:.5}
textarea{width:100%;min-height:300px;padding:16px;border-radius:14px;border:1px solid var(--line);background:var(--panel);color:var(--ink);font:300 16px/1.55 Jost,system-ui,sans-serif;resize:vertical}
.count{color:var(--mute);font-size:14px;margin-top:6px}
.steps{color:var(--mute);padding-left:20px}
"""


def page(post, archive_html, canonical_path):
    data = json.dumps(post, ensure_ascii=False).replace("</", "<\\/")
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Instagram post · {e(post["date_long"])} · Altur Intel</title>
<meta name="theme-color" content="#080808">
<link rel="icon" type="image/png" href="/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/brief.css">
<link rel="stylesheet" href="/assets/brand.css">
<style>{CSS}</style>
</head>
<body>
<header class="top"><div class="wrap bar">
 <a class="brand" href="/" aria-label="Altur Intel home"><span class="logo" aria-hidden="true"></span><span class="word"><b>ALTUR</b><span>INTEL</span></span></a>
 <a class="btn ghost" href="/brief/{post["date"]}/">Read the Brief</a>
</div></header>
<main class="wrap ig">
<p class="kick">Instagram post · <time datetime="{post["date"]}">{e(post["date_long"])}</time></p>
<h1>{e(post["headline"])}</h1>
<p class="lead">Today's carousel and caption, made from the Daily Brief. Save the slides, copy the caption, then post from the Instagram app.</p>
<div id="slides" class="slides" aria-live="polite"></div>
<div class="actions">
 <button class="btn" id="share" type="button" disabled>Save all slides</button>
 <button class="btn ghost" id="copy" type="button">Copy caption</button>
</div>
<label class="kick" for="caption">Caption</label>
<textarea id="caption" spellcheck="true"></textarea>
<p class="count" id="count"></p>
<section aria-labelledby="how"><h2 id="how">Posting it</h2>
<ol class="steps"><li>On your phone, tap <b>Save all slides</b>. Choose <b>Save Images</b> to put them in Photos, or pick Instagram to go straight there.</li>
<li>Tap <b>Copy caption</b>.</li>
<li>In Instagram, start a new post, select the slides in order, paste the caption and share.</li></ol></section>
{archive_html}
</main>
<footer class="foot"><div class="wrap"><p><a href="/brief/">Daily Brief</a> · <a href="/research/">Confidential Research</a> · <a href="/privacy/">Privacy</a> · <a href="/">alturintel.com</a></p></div></footer>
<script id="post" type="application/json">{data}</script>
<script src="/assets/ig.js" defer></script>
</body>
</html>
'''


def main():
    issues = []
    for f in sorted(glob.glob(os.path.join(ROOT, "brief", "data", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            issues.append(json.load(fh))
    issues.sort(key=lambda i: i["date"])
    if not issues:
        raise SystemExit("no issues in brief/data")
    posts = [post_data(i) for i in issues]
    for p in posts:
        os.makedirs(os.path.join(ROOT, "ig", p["date"]), exist_ok=True)
        with open(os.path.join(ROOT, "ig", p["date"], "index.html"), "w", encoding="utf-8") as fh:
            fh.write(page(p, '<p class="fine"><a href="/ig/">All posts</a></p>', f"/ig/{p['date']}/"))
    rows = "".join(f'<li><a href="/ig/{p["date"]}/"><time datetime="{p["date"]}">{e(p["date_long"])}</time><span>{e(p["headline"])}</span></a></li>'
                   for p in reversed(posts[-60:]))
    archive = f'<section aria-labelledby="ar"><h2 id="ar">Earlier posts</h2><ul class="archive">{rows}</ul></section>'
    with open(os.path.join(ROOT, "ig", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page(posts[-1], archive, "/ig/"))
    print(f"built {len(posts)} Instagram post(s); latest {posts[-1]['date']}")


if __name__ == "__main__":
    main()
