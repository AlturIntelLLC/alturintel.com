#!/usr/bin/env python3
"""Build the Altur Intel Instagram pages from brief/data/*.json.

Run from the repository root after build_brief.py:  python3 tools/build_ig.py
Writes ig/<date>/index.html for every issue, ig/week/<saturday>/index.html
for every finished week (a one-image recap of that week's headlines), and
ig/index.html: the latest daily post, or on Saturday and Sunday the week's
recap. "Today" is the America/New_York date (override with IG_TODAY=YYYY-MM-DD). ig.alturintel.com forwards to https://alturintel.com/ig/.
The slides are drawn in the browser by /assets/ig.js, so only text files
are committed. Only the Python standard library is used.

Optional "instagram" block in an issue's JSON overrides the defaults:
  "instagram": {
    "headline": "Hook for slide 1 (defaults to the issue title)",
    "points":   ["3 short lines for slide 1 (default: the moves' titles)"],
    "stats":    [{"name": "S&P 500", "value": "6,984.58", "change": "-1.15%"}],  # up to 3
    "caption":  "Full caption text (default: built from dek and moves)",
    "hashtags": ["#AlturIntel", "#DailyBrief", "..."],  # capped at 5 total
    "us":   {"title": "Top US story, short", "text": "2-3 plain sentences",
             "source": "Outlet", "url": "https://...",
             "more": [{"title": "Why it matters", "text": "2-3 sentences"}]},  # 1-4
    "intl": {...same shape: the top story outside the US...},
    "threads":  "Threads post text, at most 500 characters, ending with one #Topic
                 (default: built from the headline, dek, move titles and the link)"
  }
Threads counts emojis and other non-ASCII characters by their UTF-8 bytes and
uses only one topic tag per post, so threads_len() counts the same way and a
missing tag is filled in from the first day-specific hashtag. Daily pages show
the Threads post under the Instagram caption with its own copy button.
Optional top-level "words" block (one slide each):
  "words": {
    "english": {"word", "part", "say", "meaning", "example", "source"},
    "world":   {"word", "language", "part", "say", "meaning", "example",
                "example_en", "source"}
  }
Daily carousel order: quote, cover, number, English word, world word, US story
and follow-ups, world story and follow-ups, closing slide (max 20).
"""
import datetime as dt
import glob
import html
import json
import os
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Instagram allows at most 5 hashtags per post (since Dec 2025). The two brand
# tags always come first; the rest should be specific to the day.
MAX_TAGS = 5
BRAND_TAGS = ["#AlturIntel", "#DailyBrief"]
DEFAULT_TAGS = BRAND_TAGS + ["#MarketBrief", "#SmallBusinessFinance", "#BusinessStrategy"]


def limit_tags(tags, brand=BRAND_TAGS):
    """Brand tags first, no duplicates (case-insensitive), at most MAX_TAGS."""
    out, seen = [], set()
    for t in list(brand) + list(tags or []):
        t = str(t).strip()
        if not t:
            continue
        if not t.startswith("#"):
            t = "#" + t
        k = t.lower()
        if k not in seen:
            seen.add(k)
            out.append(t)
    return out[:MAX_TAGS]
PREFERRED_STATS = ["S&P 500", "Nasdaq", "Bitcoin"]
THREADS_MAX = 500  # Threads text-post limit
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
        lines += ["", "Swipe for the quote, number and words of the day, plus the top US and world stories.",
                  "Read the full Brief at alturintel.com/brief (link in bio).",
                  "", "For information only, not financial advice."]
        cap = "\n".join(lines)
    tags = " ".join(limit_tags(ig.get("hashtags") or DEFAULT_TAGS))
    cap = f"{cap}\n\n{tags}"
    if len(cap) > 2200:  # Instagram's caption limit
        cap = cap[:2190].rsplit(" ", 1)[0] + "…"
    return cap


def threads_len(text):
    """Length as Threads counts it: ASCII as 1, anything else as its UTF-8 bytes."""
    return sum(1 if ord(c) < 128 else len(c.encode("utf-8")) for c in text)


def threads_topic(ig):
    """One Threads topic: the first day-specific hashtag (no periods or ampersands, max 50)."""
    for t in limit_tags(ig.get("hashtags") or DEFAULT_TAGS):
        if t.lower() not in {b.lower() for b in BRAND_TAGS}:
            t = t.lstrip("#").replace(".", "").replace("&", "")[:50]
            if t:
                return "#" + t
    return "#DailyBrief"


def build_threads(issue, ig):
    topic = threads_topic(ig)
    own = (ig.get("threads") or "").strip()
    if own:
        if "#" not in own:
            own = f"{own}\n\n{topic}"
        if threads_len(own) <= THREADS_MAX:
            return own
        print(f"warning: {issue['date']} threads text is {threads_len(own)} characters; using the default")
    hook = (ig.get("headline") or issue["title"]).strip()
    if hook[-1:] not in ".!?":
        hook += "."
    moves = [f"→ {m['title']}" for m in issue.get("moves", [])[:3]]
    tail = ["", f"Full Brief, free: alturintel.com/brief/{issue['date']}/",
            "For information only, not financial advice.", "", topic]
    for parts in ([hook, "", issue.get("dek", ""), "", "What moved:"] + moves + tail,
                  [hook, "", "What moved:"] + moves + tail,
                  [hook] + tail):
        text = "\n".join(parts)
        if threads_len(text) <= THREADS_MAX:
            return text
    return "\n".join(tail[1:])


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
        "words": issue.get("words") or {},
        "us": ig.get("us") or {},
        "intl": ig.get("intl") or {},
        "caption": build_caption(issue, ig),
        "threads": build_threads(issue, ig),
    }


def today_ny():
    o = os.environ.get("IG_TODAY")
    return dt.date.fromisoformat(o) if o else dt.datetime.now(ZoneInfo("America/New_York")).date()


def week_range(mon):
    fri = mon + dt.timedelta(days=4)
    if mon.month == fri.month:
        return f"{mon:%b} {mon.day}\u2013{fri.day}"
    return f"{mon:%b} {mon.day} \u2013 {fri:%b} {fri.day}"


def week_posts(issues, today):
    weeks = {}
    for i in issues:
        d = dt.date.fromisoformat(i["date"])
        weeks.setdefault(d - dt.timedelta(days=d.weekday()), []).append(i)
    out = []
    for mon in sorted(weeks):
        sat = mon + dt.timedelta(days=5)
        if sat > today:
            continue
        items = sorted(weeks[mon], key=lambda i: i["date"])
        rng = week_range(mon)
        days = [{"day": dt.date.fromisoformat(i["date"]).strftime("%a"), "headline": i["title"]} for i in items]
        n = len(days)
        lines = [f"The week in Briefs, {rng}.", ""]
        lines += [f"{d['day']}: {d['headline']}." for d in days]
        lines += ["", "Read every Brief free at alturintel.com/brief (link in bio). Want them by email? We send a roundup every Sunday morning.",
                  "", "For information only, not financial advice.", "", " ".join(limit_tags(["#WeekInReview", "#MarketBrief", "#SmallBusinessFinance"]))]
        out.append({
            "type": "week",
            "date": sat.isoformat(),
            "date_long": f"Week of {mon:%B} {mon.day}, {mon.year}",
            "kicker": "Five days, five headlines" if n == 5 else f"{n} Brief{'s' if n != 1 else ''} this week",
            "headline": f"{rng}, {sat.year}",
            "days": days,
            "caption": "\n".join(lines)[:2200],
        })
    return out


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
textarea.threads{min-height:260px}
label[for="threads"]{display:block;margin-top:32px}
"""


THREADS_JS = """
<script>
(function () {
  var box = document.getElementById("threads"), btn = document.getElementById("copy-threads"), out = document.getElementById("tcount");
  if (!box || !btn) return;
  function len(t) { var n = 0; for (var ch of t) { var c = ch.codePointAt(0); n += c < 128 ? 1 : c < 2048 ? 2 : c < 65536 ? 3 : 4; } return n; }
  function count() { var n = len(box.value); out.textContent = n + " / 500 characters" + (n > 500 ? " (too long for Threads)" : ""); }
  box.addEventListener("input", count); count();
  btn.addEventListener("click", function () {
    var done = function () { btn.textContent = "Threads post copied"; setTimeout(function () { btn.textContent = "Copy Threads post"; }, 2200); };
    if (navigator.clipboard) navigator.clipboard.writeText(box.value).then(done, function () { box.select(); document.execCommand("copy"); done(); });
    else { box.select(); document.execCommand("copy"); done(); }
  });
})();
</script>"""


def page(post, archive_html, canonical_path):
    data = json.dumps(post, ensure_ascii=False).replace("</", "<\\/")
    week = post.get("type") == "week"
    brief_href = "/brief/" if week else f"/brief/{post['date']}/"
    lead = ("This week's recap image and caption, made from the week's Daily Briefs. Save the image, copy the caption, then post from the Instagram app."
            if week else "Today's carousel and caption, made from the Daily Brief. Save the slides, copy the caption, then post from the Instagram app.")
    save_label = "Save the image" if week else "Save all slides"
    threads = "" if week else post.get("threads", "")
    threads_html = threads_step = threads_js = ""
    if threads:
        threads_html = (f'<label class="kick" for="threads">Threads post</label>\n'
                        f'<textarea id="threads" class="threads" spellcheck="true">{e(threads)}</textarea>\n'
                        f'<p class="count" id="tcount">{threads_len(threads)} / {THREADS_MAX} characters</p>\n'
                        f'<div class="actions"><button class="btn ghost" id="copy-threads" type="button">Copy Threads post</button></div>')
        threads_step = ("\n<li>For Threads, tap <b>Copy Threads post</b>, start a new thread and paste it. "
                        "Add the quote slide as an image if you like, then post.</li>")
        threads_js = THREADS_JS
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
 <a class="btn ghost" href="{brief_href}">Read the Brief</a>
</div></header>
<main class="wrap ig">
<p class="kick">{"Weekly Instagram post" if week else "Instagram post"} · <time datetime="{post["date"]}">{e(post["date_long"])}</time></p>
<h1>{e(post["headline"])}</h1>
<p class="lead">{lead}</p>
<div id="slides" class="slides" aria-live="polite"></div>
<div class="actions">
 <button class="btn" id="share" type="button" disabled>{save_label}</button>
 <button class="btn ghost" id="copy" type="button">Copy caption</button>
</div>
<label class="kick" for="caption">Caption</label>
<textarea id="caption" spellcheck="true"></textarea>
<p class="count" id="count"></p>
{threads_html}
<section aria-labelledby="how"><h2 id="how">Posting it</h2>
<ol class="steps"><li>On your phone, tap <b>Save all slides</b>. Choose <b>Save Images</b> to put them in Photos, or pick Instagram to go straight there.</li>
<li>Tap <b>Copy caption</b>.</li>
<li>In Instagram, start a new post, select the slides in order, paste the caption and share.</li>{threads_step}</ol></section>
{archive_html}
</main>
<footer class="foot"><div class="wrap"><p><a href="/brief/">Daily Brief</a> · <a href="/research/">Confidential Research</a> · <a href="/privacy/">Privacy</a> · <a href="/terms/">Terms</a> · <a href="/">alturintel.com</a></p></div></footer>
<script id="post" type="application/json">{data}</script>
<script src="/assets/ig.js" defer></script>{threads_js}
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
    today = today_ny()
    weeks = week_posts(issues, today)
    for p in posts:
        os.makedirs(os.path.join(ROOT, "ig", p["date"]), exist_ok=True)
        with open(os.path.join(ROOT, "ig", p["date"], "index.html"), "w", encoding="utf-8") as fh:
            fh.write(page(p, '<p class="fine"><a href="/ig/">All posts</a></p>', f"/ig/{p['date']}/"))
    for p in weeks:
        os.makedirs(os.path.join(ROOT, "ig", "week", p["date"]), exist_ok=True)
        with open(os.path.join(ROOT, "ig", "week", p["date"], "index.html"), "w", encoding="utf-8") as fh:
            fh.write(page(p, '<p class="fine"><a href="/ig/">All posts</a></p>', f"/ig/week/{p['date']}/"))
    url = lambda p: f"/ig/week/{p['date']}/" if p.get("type") == "week" else f"/ig/{p['date']}/"
    every = sorted(posts + weeks, key=lambda p: (p["date"], p.get("type") == "week"))
    rows = "".join(f'<li><a href="{url(p)}"><time datetime="{p["date"]}">{e(p["date_long"])}</time><span>{e(p["headline"])}</span></a></li>'
                   for p in reversed(every[-60:]))
    archive = f'<section aria-labelledby="ar"><h2 id="ar">Earlier posts</h2><ul class="archive">{rows}</ul></section>'
    this_sat = today + dt.timedelta(days=5 - today.weekday()) if today.weekday() <= 5 else today - dt.timedelta(days=1)
    lead_post = weeks[-1] if (today.weekday() >= 5 and weeks and weeks[-1]["date"] == this_sat.isoformat()) else posts[-1]
    with open(os.path.join(ROOT, "ig", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page(lead_post, archive, "/ig/"))
    print(f"built {len(posts)} daily and {len(weeks)} weekly Instagram post(s); /ig/ shows {lead_post.get('type', 'daily')} {lead_post['date']}")


if __name__ == "__main__":
    main()
