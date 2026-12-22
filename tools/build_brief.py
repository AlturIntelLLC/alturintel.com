#!/usr/bin/env python3
"""Build the Altur Intel Daily Brief from brief/data/*.json.

Run from the repository root:  python3 tools/build_brief.py
Writes:  brief/<date>/index.html for every issue, brief/index.html (latest
issue plus archive), brief/feed.xml (RSS, newest 10) and sitemap.xml.
Only the Python standard library is used.

Issue JSON (one file per day, brief/data/YYYY-MM-DD.json):
{
  "date": "2026-12-15",                      # publish date, America/New_York
  "title": "Short headline for the day",
  "dek": "One-sentence summary of the day.",
  "markets_as_of": "Monday, Dec 14 close",
  "markets": [{"name": "S&P 500", "value": "6,984.58", "change": "-1.15%"}],
  "moves": [{"title": "...", "changed": "...", "matters": "...", "move": "...",
             "sources": [{"name": "AP", "url": "https://..."}]}],   # 3 items
  "world": [{"tone": "Bad|Good|Watch", "headline": "...", "summary": "...",
             "source": "...", "url": "https://..."}],                # 3-5 items
  "calendar": [{"when": "Tue Dec 15", "what": "..."}],               # 2-5 items
  "number": {"value": "15.7%", "stat": "...", "detail": "...", "source": "...", "url": "https://..."},
  "quote": {"text": "...", "author": "...", "work": "...", "translator": "...", "url": "https://..."}
}
"""
import datetime as dt
import glob
import html
import json
import os
import re

SITE = "https://alturintel.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GC = "https://alturintel.goatcounter.com/count"  # visitor analytics endpoint, e.g. "https://alturintel.goatcounter.com/count"; empty turns analytics off

e = lambda s: html.escape(str(s or ""), quote=True)


def nice_date(d):
    return d.strftime("%A, %B %-d, %Y")


def short_date(d):
    return d.strftime("%b %-d, %Y")


def change_class(c):
    c = str(c).strip()
    if c.startswith(("-", "−", "–")):
        return "dn"
    if c.startswith("+") or re.match(r"^\d", c):
        return "up"
    return ""


def links(sources):
    parts = [f'<a href="{e(s["url"])}" rel="noopener">{e(s["name"])}</a>' for s in sources or [] if s.get("url")]
    return f'<p class="src">Source: {", ".join(parts)}</p>' if parts else ""


def body(issue):
    d = dt.date.fromisoformat(issue["date"])
    out = []
    out.append(f'''<div class="head">
 <p class="kick">Daily Brief · <time datetime="{d.isoformat()}">{nice_date(d)}</time></p>
 <h1>{e(issue["title"])}</h1>
 <p class="dek">{e(issue["dek"])}</p>''')
    if issue.get("markets"):
        cells = "".join(
            f'<div><b>{e(m["name"])}</b><span>{e(m["value"])}</span><i class="{change_class(m.get("change", ""))}">{e(m.get("change", ""))}</i></div>'
            for m in issue["markets"])
        out.append(f' <div class="tape">{cells}</div>\n <p class="asof">Prices as of {e(issue.get("markets_as_of", ""))}.</p>')
    out.append("</div>")

    if issue.get("moves"):
        items = []
        for m in issue["moves"]:
            items.append(f'''<div class="item"><h3>{e(m["title"])}</h3><dl>
<dt>What changed</dt><dd>{e(m["changed"])}</dd>
<dt>Why it matters</dt><dd>{e(m["matters"])}</dd>
<dt>What you might do</dt><dd>{e(m["move"])}</dd></dl>{links(m.get("sources"))}</div>''')
        out.append(f'<section aria-labelledby="mv"><h2 id="mv">What moved</h2>{"".join(items)}</section>')

    if issue.get("world"):
        lis = "".join(
            f'<li><span class="tag {e(w.get("tone", "Watch"))}">{e(w.get("tone", "Watch"))}</span><div><b>{e(w["headline"])}.</b> {e(w["summary"])} '
            f'<a class="mute" href="{e(w["url"])}" rel="noopener">{e(w["source"])}</a></div></li>'
            for w in issue["world"])
        out.append(f'<section aria-labelledby="wd"><h2 id="wd">World, in brief</h2><ul class="news">{lis}</ul></section>')

    if issue.get("calendar"):
        lis = "".join(f'<li><time>{e(c["when"])}</time><span>{e(c["what"])}</span></li>' for c in issue["calendar"])
        out.append(f'<section aria-labelledby="cl"><h2 id="cl">On the calendar</h2><ul class="cal">{lis}</ul></section>')

    n, q = issue.get("number"), issue.get("quote")
    if n or q:
        cards = ""
        if n:
            cards += (f'<div class="card"><p class="kick">Number of the day</p><p class="big">{e(n["value"])}</p>'
                      f'<p>{e(n["stat"])}</p><p class="mute">{e(n["detail"])}</p>'
                      f'<p class="src"><a href="{e(n["url"])}" rel="noopener">{e(n["source"])}</a></p></div>')
        if q:
            tr = f', tr. {e(q["translator"])}' if q.get("translator") and q["translator"] != "—" else ""
            cards += (f'<div class="card"><p class="kick">To think on</p><blockquote><p>“{e(q["text"])}”</p></blockquote>'
                      f'<p class="mute">{e(q["author"])}, <a href="{e(q["url"])}" rel="noopener">{e(q["work"])}</a>{tr}</p></div>')
        out.append(f'<section aria-label="Number and quote of the day"><div class="pair">{cards}</div></section>')

    out.append('''<div class="cta"><div><h2>Get the week's Briefs by email</h2><p>A roundup every Sunday morning. Free, and you can unsubscribe at any time.</p></div><a class="btn" href="/#signup">Sign up</a></div>
<p class="fine">For information only, not financial advice. Summaries are Altur Intel's own; follow the links for the full reporting.</p>''')
    return "\n".join(out)


def page(title, desc, canonical, content, prev_next=""):
    analytics = f'<script data-goatcounter="{GC}" async src="//gc.zgo.at/count.js"></script>' if GC else ""
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Altur Intel">
<meta property="og:image" content="https://alturintel.com/assets/logo.webp">
<meta property="og:image:alt" content="Altur Intel logo: a brain, half maze and half circuit, with a keyhole at the center">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#080808">
<link rel="icon" type="image/png" href="/favicon.png">
<link rel="alternate" type="application/rss+xml" title="Altur Intel Daily Brief" href="{SITE}/brief/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/brief.css">
<link rel="stylesheet" href="/assets/brand.css">
{analytics}
</head>
<body>
<header class="top"><div class="wrap bar">
 <a class="brand" href="/" aria-label="Altur Intel home"><span class="logo" aria-hidden="true"></span><span class="word"><b>ALTUR</b><span>INTEL</span></span></a>
 <a class="btn" href="/#signup">Sign up</a>
</div></header>
<main class="wrap">
{content}
{prev_next}
</main>
<footer class="foot"><div class="wrap">
 <p><a href="/brief/">Daily Brief</a> · <a href="/brief/feed.xml">RSS</a> · <a href="/research/">Confidential Research</a> · <a href="/field/">Field Work</a> · <a href="/privacy/">Privacy</a> · <a href="/terms/">Terms</a> · <a href="/">alturintel.com</a></p>
 <p>© {dt.date.today().year} Altur Intel · <a href="mailto:info@alturintel.com">info@alturintel.com</a></p>
</div></footer>
</body>
</html>
'''


def rfc822(d):
    # 6:30 AM Eastern, as UTC (EST, UTC-5)
    t = dt.datetime(d.year, d.month, d.day, 11, 30, tzinfo=dt.timezone.utc)
    return t.strftime("%a, %d %b %Y %H:%M:%S +0000")


def feed_html(issue):
    parts = [f"<p>{e(issue['dek'])}</p>"]
    if issue.get("moves"):
        parts.append("<ul>" + "".join(f"<li><b>{e(m['title'])}.</b> {e(m['changed'])}</li>" for m in issue["moves"]) + "</ul>")
    return "".join(parts)


def main():
    issues = []
    for f in sorted(glob.glob(os.path.join(ROOT, "brief", "data", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            issues.append(json.load(fh))
    issues.sort(key=lambda i: i["date"])
    if not issues:
        raise SystemExit("no issues in brief/data")

    for idx, issue in enumerate(issues):
        d = dt.date.fromisoformat(issue["date"])
        url = f"{SITE}/brief/{d.isoformat()}/"
        nav = []
        if idx > 0:
            p = issues[idx - 1]
            nav.append(f'<a href="/brief/{p["date"]}/">← {short_date(dt.date.fromisoformat(p["date"]))}</a>')
        nav.append('<a href="/brief/">All Briefs</a>')
        if idx < len(issues) - 1:
            n = issues[idx + 1]
            nav.append(f'<a href="/brief/{n["date"]}/">{short_date(dt.date.fromisoformat(n["date"]))} →</a>')
        pn = f'<p class="fine">{" · ".join(nav)}</p>'
        os.makedirs(os.path.join(ROOT, "brief", d.isoformat()), exist_ok=True)
        with open(os.path.join(ROOT, "brief", d.isoformat(), "index.html"), "w", encoding="utf-8") as fh:
            fh.write(page(f"{issue['title']} · Altur Intel Daily Brief, {short_date(d)}", issue["dek"], url, body(issue), pn))

    latest = issues[-1]
    rows = "".join(
        f'<li><a href="/brief/{i["date"]}/"><time datetime="{i["date"]}">{short_date(dt.date.fromisoformat(i["date"]))}</time><span>{e(i["title"])}</span></a></li>'
        for i in reversed(issues[-60:]))
    archive = f'<section aria-labelledby="ar"><h2 id="ar">Earlier Briefs</h2><ul class="archive">{rows}</ul></section>'
    with open(os.path.join(ROOT, "brief", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page("Daily Brief: Markets and World News in Plain Language · Altur Intel",
                      "A short, plain-language read on markets, digital assets and world affairs every morning: what changed, why it matters and what you might do.",
                      f"{SITE}/brief/", body(latest), archive))

    items = []
    for i in reversed(issues[-10:]):
        d = dt.date.fromisoformat(i["date"])
        link = f"{SITE}/brief/{d.isoformat()}/"
        items.append(f"""  <item>
   <title>{e(i['title'])}</title>
   <link>{link}</link>
   <guid isPermaLink="true">{link}</guid>
   <pubDate>{rfc822(d)}</pubDate>
   <description><![CDATA[{feed_html(i)}]]></description>
  </item>""")
    with open(os.path.join(ROOT, "brief", "feed.xml"), "w", encoding="utf-8") as fh:
        fh.write(f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
 <channel>
  <title>Altur Intel Daily Brief</title>
  <link>{SITE}/brief/</link>
  <atom:link href="{SITE}/brief/feed.xml" rel="self" type="application/rss+xml"/>
  <description>Markets, digital assets and world affairs in plain language, every morning.</description>
  <language>en-us</language>
  <lastBuildDate>{rfc822(dt.date.fromisoformat(latest['date']))}</lastBuildDate>
{chr(10).join(items)}
 </channel>
</rss>
""")

    urls = [f"{SITE}/", f"{SITE}/brief/", f"{SITE}/research/", f"{SITE}/field/", f"{SITE}/field/property-check/", f"{SITE}/access/", f"{SITE}/directory/", f"{SITE}/privacy/", f"{SITE}/terms/"] + [f"{SITE}/brief/{i['date']}/" for i in issues]
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                 + "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    print(f"built {len(issues)} issue(s); latest {latest['date']}")


if __name__ == "__main__":
    main()
