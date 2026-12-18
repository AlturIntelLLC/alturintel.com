/* Altur Intel Instagram post builder.
   Draws the day's carousel (1080x1350, 4:5) on canvases from the JSON in
   <script id="post" type="application/json">, then offers save/share and a
   copyable caption. Everything runs in the browser; nothing is uploaded. */
(function () {
  "use strict";
  var W = 1080, H = 1350, M = 88;
  var C = { bg: "#080808", panel: "#111111", raise: "#1A1A1A", line: "rgba(255,255,255,0.14)",
            ink: "#F5F5F5", mute: "#A3A3A3", up: "#B9D9B5", dn: "#E8A49B" };
  var FONT = 'Jost, "Futura", "Avenir Next", "Century Gothic", system-ui, sans-serif';
  var post = JSON.parse(document.getElementById("post").textContent);

  function font(weight, size) { return weight + " " + size + "px " + FONT; }

  function wrap(ctx, text, maxW) {
    var words = String(text || "").split(/\s+/).filter(Boolean), lines = [], line = "";
    for (var i = 0; i < words.length; i++) {
      var test = line ? line + " " + words[i] : words[i];
      if (ctx.measureText(test).width > maxW && line) { lines.push(line); line = words[i]; }
      else line = test;
    }
    if (line) lines.push(line);
    return lines;
  }

  /* Largest size from start..min at which text fits maxLines within maxW. */
  function fit(ctx, text, weight, start, min, maxW, maxLines) {
    for (var s = start; s >= min; s -= 2) {
      ctx.font = font(weight, s);
      var l = wrap(ctx, text, maxW);
      if (l.length <= maxLines) return { size: s, lines: l };
    }
    ctx.font = font(weight, min);
    var lines = wrap(ctx, text, maxW).slice(0, maxLines);
    lines[maxLines - 1] = lines[maxLines - 1].replace(/\s*\S*$/, "") + "…";
    return { size: min, lines: lines };
  }

  function drawLines(ctx, lines, x, y, size, lh, color) {
    ctx.fillStyle = color;
    for (var i = 0; i < lines.length; i++) ctx.fillText(lines[i], x, y + i * size * lh);
    return y + lines.length * size * lh;
  }

  function tracked(ctx, text, x, y, spacing) {
    if ("letterSpacing" in ctx) { ctx.letterSpacing = spacing + "px"; ctx.fillText(text, x, y); ctx.letterSpacing = "0px"; return; }
    for (var i = 0; i < text.length; i++) { ctx.fillText(text[i], x, y); x += ctx.measureText(text[i]).width + spacing; }
  }

  function trackedWidth(ctx, text, spacing) { return ctx.measureText(text).width + spacing * Math.max(text.length - 1, 0); }

  function frame(ctx, logo, label) {
    ctx.fillStyle = C.bg; ctx.fillRect(0, 0, W, H);
    var g = ctx.createRadialGradient(W * 0.85, 0, 0, W * 0.85, 0, 900);
    g.addColorStop(0, "rgba(255,255,255,0.06)"); g.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    ctx.textBaseline = "alphabetic";
    if (logo) {
      ctx.save(); ctx.beginPath(); ctx.arc(M + 36, M + 36, 36, 0, Math.PI * 2); ctx.fillStyle = C.raise; ctx.fill(); ctx.clip();
      ctx.drawImage(logo, M, M, 72, 72); ctx.restore();
    }
    ctx.fillStyle = C.ink; ctx.font = font(400, 30); tracked(ctx, "ALTUR", M + 92, M + 34, 2.4);
    ctx.fillStyle = C.mute; ctx.font = font(300, 17); tracked(ctx, "INTEL", M + 93, M + 62, 7);
    ctx.font = font(400, 20); ctx.fillStyle = C.mute;
    var right = label.toUpperCase(); tracked(ctx, right, W - M - trackedWidth(ctx, right, 3), M + 34, 3);
    ctx.font = font(300, 22); var d = post.date_long; ctx.fillText(d, W - M - ctx.measureText(d).width, M + 64);
    ctx.fillStyle = C.line; ctx.fillRect(M, M + 112, W - 2 * M, 2);
    ctx.fillRect(M, H - M - 62, W - 2 * M, 2);
    ctx.font = font(400, 24); ctx.fillStyle = C.ink; ctx.fillText("alturintel.com/brief", M, H - M - 10);
    ctx.font = font(300, 20); ctx.fillStyle = C.mute; var f = "For information only, not financial advice.";
    ctx.fillText(f, W - M - ctx.measureText(f).width, H - M - 12);
  }

  function slideMoves(ctx, logo) {
    frame(ctx, logo, "The Daily Brief");
    var x = M, w = W - 2 * M, y = M + 200;
    var h = fit(ctx, post.headline, 300, 92, 58, w, 4);
    ctx.font = font(300, h.size);
    y = drawLines(ctx, h.lines, x, y + h.size * 0.2, h.size, 1.08, C.ink) + 36;
    ctx.font = font(400, 21); ctx.fillStyle = C.mute; tracked(ctx, "WHAT MOVED", x, y, 4); y += 30;
    var pts = post.points.slice(0, 3);
    var tapeTop = H - M - 62 - 40 - 150;
    var room = tapeTop - y - 20, each = room / Math.max(pts.length, 1);
    for (var i = 0; i < pts.length; i++) {
      ctx.fillStyle = C.line; ctx.fillRect(x, y, w, 1);
      var p = fit(ctx, pts[i], 400, 42, 30, w - 76, 2);
      ctx.font = font(300, 30); ctx.fillStyle = C.mute; ctx.fillText("0" + (i + 1), x, y + 26 + p.size);
      ctx.font = font(400, p.size);
      drawLines(ctx, p.lines, x + 76, y + 26 + p.size, p.size, 1.16, C.ink);
      y += Math.min(each, 40 + p.lines.length * p.size * 1.16 + 24);
    }
    var stats = post.stats.slice(0, 3), n = stats.length;
    if (n) {
      var gap = 16, cw = (w - gap * (n - 1)) / n;
      for (var j = 0; j < n; j++) {
        var cx = x + j * (cw + gap), s = stats[j];
        ctx.fillStyle = C.panel; roundRect(ctx, cx, tapeTop, cw, 150, 18); ctx.fill();
        ctx.strokeStyle = C.line; ctx.lineWidth = 1.5; ctx.stroke();
        ctx.font = font(400, 22); ctx.fillStyle = C.mute; ctx.fillText(s.name, cx + 24, tapeTop + 42);
        var v = fit(ctx, s.value, 300, 46, 30, cw - 48, 1); ctx.font = font(300, v.size); ctx.fillStyle = C.ink;
        ctx.fillText(v.lines[0], cx + 24, tapeTop + 96);
        var ch = String(s.change || ""); ctx.font = font(400, 24);
        ctx.fillStyle = /^[-−–]/.test(ch) ? C.dn : (/^\+|^\d/.test(ch) ? C.up : C.mute);
        ctx.fillText(ch, cx + 24, tapeTop + 132);
      }
    }
  }

  function slideNumber(ctx, logo) {
    frame(ctx, logo, "Number of the day");
    var n = post.number, x = M, w = W - 2 * M;
    var v = fit(ctx, n.value, 300, 300, 120, w, 1);
    ctx.font = font(300, v.size); ctx.fillStyle = C.ink;
    var y = M + 190 + v.size * 0.86; ctx.fillText(v.lines[0], x - v.size * 0.04, y); y += 70;
    var s = fit(ctx, n.stat, 300, 60, 40, w, 5); ctx.font = font(300, s.size);
    y = drawLines(ctx, s.lines, x, y + s.size, s.size, 1.18, C.ink) + 24;
    if (n.detail) { var d = fit(ctx, n.detail, 300, 36, 28, w, 4); ctx.font = font(300, d.size); y = drawLines(ctx, d.lines, x, y + d.size, d.size, 1.3, C.mute) + 10; }
    if (n.source) { ctx.font = font(400, 22); ctx.fillStyle = C.mute; ctx.fillText("Source: " + n.source, x, H - M - 62 - 40); }
  }

  function slideQuote(ctx, logo) {
    frame(ctx, logo, "To think on");
    var q = post.quote, x = M, w = W - 2 * M;
    ctx.font = font(300, 220); ctx.fillStyle = "rgba(255,255,255,0.16)"; ctx.fillText("“", x - 12, M + 360);
    var avail = (H - M - 62 - 40) - 200 - (M + 400), t;
    for (var sz = 70; sz >= 34; sz -= 2) { ctx.font = font(300, sz); var ls = wrap(ctx, q.text, w); if (ls.length * sz * 1.2 <= avail) { t = { size: sz, lines: ls }; break; } }
    if (!t) t = fit(ctx, q.text, 300, 34, 34, w, Math.floor(avail / (34 * 1.2)));
    ctx.font = font(300, t.size);
    var y = drawLines(ctx, t.lines, x, M + 400, t.size, 1.2, C.ink) - t.size * 1.2 + 50;
    ctx.fillStyle = C.ink; ctx.fillRect(x, y, 56, 2); y += 52;
    ctx.font = font(400, 30); ctx.fillStyle = C.ink; ctx.fillText(q.author, x, y);
    if (q.work) { var wk = fit(ctx, q.work, 300, 26, 22, w, 2); ctx.font = font(300, wk.size); drawLines(ctx, wk.lines, x, y + 44, wk.size, 1.3, C.mute); }
  }

  function slideWeek(ctx, logo) {
    frame(ctx, logo, "The week in Briefs");
    var x = M, w = W - 2 * M, y = M + 196;
    ctx.font = font(300, 30); ctx.fillStyle = C.mute; ctx.fillText(post.kicker || "", x, y); y += 22;
    var h = fit(ctx, post.headline, 300, 104, 64, w, 2);
    ctx.font = font(300, h.size);
    y = drawLines(ctx, h.lines, x, y + h.size, h.size, 1.05, C.ink) + 30;
    var days = post.days.slice(0, 5), bottom = H - M - 62 - 36;
    var each = Math.min(170, (bottom - y) / Math.max(days.length, 1));
    for (var i = 0; i < days.length; i++) {
      var d = days[i], top = y + i * each;
      ctx.fillStyle = C.line; ctx.fillRect(x, top, w, 1);
      ctx.font = font(400, 22); ctx.fillStyle = C.mute; tracked(ctx, d.day.toUpperCase(), x, top + 50, 4);
      var t = fit(ctx, d.headline, 300, 40, 28, w - 150, 2);
      ctx.font = font(300, t.size);
      drawLines(ctx, t.lines, x + 150, top + 50, t.size, 1.18, C.ink);
    }
    if (days.length) { ctx.fillStyle = C.line; ctx.fillRect(x, y + days.length * each, w, 1); }
  }

  /* Small caps label under the header rule, e.g. "TRENDING" or "WORD OF THE DAY". */
  function kicker(ctx, text, x, y) { ctx.font = font(400, 22); ctx.fillStyle = C.mute; tracked(ctx, String(text).toUpperCase(), x, y, 4); }

  function sourceLine(ctx, src) {
    if (!src) return;
    var t = "Source: " + src; ctx.font = font(400, 22); ctx.fillStyle = C.mute;
    var f = fit(ctx, t, 400, 22, 18, W - 2 * M, 1); ctx.font = font(400, f.size); ctx.fillText(f.lines[0], M, H - M - 62 - 40);
  }

  function swipeHint(ctx, text) {
    ctx.font = font(400, 22); ctx.fillStyle = C.mute; var t = text + "  →";
    ctx.fillText(t, W - M - ctx.measureText(t).width, H - M - 62 - 40);
  }

  function slideWord(ctx, logo, wd, label) {
    frame(ctx, logo, label);
    var x = M, w = W - 2 * M, y = M + 210, bottom = H - M - 62 - 70;
    kicker(ctx, wd.language ? "Word of the day · " + wd.language : "Word of the day", x, y);
    var t = fit(ctx, wd.word, 300, 160, 72, w, 2); ctx.font = font(300, t.size);
    y = drawLines(ctx, t.lines, x - t.size * 0.03, y + 24 + t.size * 0.86, t.size, 1.0, C.ink) - t.size + 36;
    var meta = [wd.part, wd.say].filter(Boolean).join("  ·  ");
    if (meta) { var mm = fit(ctx, meta, 300, 32, 24, w, 1); ctx.font = font(300, mm.size); ctx.fillStyle = C.mute; ctx.fillText(mm.lines[0], x, y + 40); y += 70; }
    ctx.fillStyle = C.ink; ctx.fillRect(x, y, 56, 2); y += 22;
    var m = fit(ctx, wd.meaning, 300, 50, 30, w, 4); ctx.font = font(300, m.size);
    y = drawLines(ctx, m.lines, x, y + m.size, m.size, 1.2, C.ink) + 18;
    if (wd.example) {
      var e = fit(ctx, "“" + wd.example + "”", 300, 34, 24, w, 3); ctx.font = font(300, e.size);
      if (y + e.lines.length * e.size * 1.3 < bottom) y = drawLines(ctx, e.lines, x, y + e.size, e.size, 1.3, C.mute) + 4;
    }
    if (wd.example_en) {
      var en = fit(ctx, wd.example_en, 300, 28, 22, w, 2); ctx.font = font(300, en.size);
      if (y + en.lines.length * en.size * 1.3 < bottom) drawLines(ctx, en.lines, x, y + en.size, en.size, 1.3, C.mute);
    }
    sourceLine(ctx, wd.source);
  }

  function slideStory(ctx, logo, st, label, more) {
    frame(ctx, logo, label);
    var x = M, w = W - 2 * M, y = M + 210;
    kicker(ctx, "Trending", x, y);
    var t = fit(ctx, st.title, 300, 88, 52, w, 4); ctx.font = font(300, t.size);
    y = drawLines(ctx, t.lines, x, y + 30 + t.size * 0.9, t.size, 1.08, C.ink) + 34;
    ctx.fillStyle = C.ink; ctx.fillRect(x, y, 56, 2); y += 34;
    var bottom = H - M - 62 - 90;
    var room = Math.max(4, Math.floor((bottom - y) / (40 * 1.3)));
    var b = fit(ctx, st.text, 300, 40, 30, w, room); ctx.font = font(300, b.size);
    drawLines(ctx, b.lines, x, y + b.size, b.size, 1.3, C.ink);
    if (more) swipeHint(ctx, "More"); else sourceLine(ctx, st.source);
    if (more && st.source) { ctx.font = font(400, 22); ctx.fillStyle = C.mute; var s = "Source: " + st.source;
      var f = fit(ctx, s, 400, 22, 18, w - 200, 1); ctx.font = font(400, f.size); ctx.fillText(f.lines[0], x, H - M - 62 - 40); }
  }

  function slideMore(ctx, logo, it, label, idx, total, last) {
    frame(ctx, logo, label);
    var x = M, w = W - 2 * M, y = M + 210;
    kicker(ctx, (it.title || "More") + (total > 1 ? "  ·  " + idx + " of " + total : ""), x, y);
    var bottom = H - M - 62 - 90;
    var room = Math.max(4, Math.floor((bottom - y - 60) / (40 * 1.25)));
    var b = fit(ctx, it.text, 300, 62, 34, w, room); ctx.font = font(300, b.size);
    drawLines(ctx, b.lines, x, y + 60 + b.size, b.size, 1.25, C.ink);
    if (!last) swipeHint(ctx, "More"); else if (it.source) sourceLine(ctx, it.source);
  }

  function slideClose(ctx, logo) {
    frame(ctx, logo, "The Daily Brief");
    var x = M, w = W - 2 * M, y = M + 210;
    var t = fit(ctx, "Uncover your options.", 300, 104, 64, w, 2); t.lines = ["Uncover", "your options."]; ctx.font = font(300, t.size);
    y = drawLines(ctx, t.lines, x, y + t.size, t.size, 1.05, C.ink) + 40;
    var b = fit(ctx, "Clear research for people who build things, or plan to.", 300, 44, 32, w, 3); ctx.font = font(300, b.size);
    y = drawLines(ctx, b.lines, x, y + b.size, b.size, 1.25, C.mute) + 50;
    var rows = ["Read the full Brief free at alturintel.com/brief", "Link in bio", "Save this post. Share it with someone who'd use it."];
    for (var i = 0; i < rows.length; i++) {
      ctx.fillStyle = C.line; ctx.fillRect(x, y, w, 1);
      var r = fit(ctx, rows[i], 400, 36, 26, w, 2); ctx.font = font(400, r.size);
      drawLines(ctx, r.lines, x, y + 30 + r.size, r.size, 1.2, C.ink); y += 40 + r.lines.length * r.size * 1.2 + 22;
    }
    ctx.fillStyle = C.line; ctx.fillRect(x, y, w, 1);
  }

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }

  function loadLogo() {
    return new Promise(function (res) { var i = new Image(); i.onload = function () { res(i); }; i.onerror = function () { res(null); }; i.src = "/assets/logo.webp"; });
  }

  function blobOf(cv) { return new Promise(function (res) { cv.toBlob(res, "image/png"); }); }

  /* Daily order: quote, cover, number, English word, world word, top US story
     and its follow-ups, top world story and its follow-ups, closing slide.
     Missing parts are skipped; Instagram allows at most 20 slides. */
  var slides = [];
  function add(name, fn) { slides.push([name, fn]); }
  function story(key, st, label) {
    if (!st || !st.title) return;
    var more = (st.more || []).filter(function (m) { return m && m.text; }).slice(0, 4);
    add(key, function (ctx, logo) { slideStory(ctx, logo, st, label, more.length > 0); });
    more.forEach(function (m, i) {
      var it = { title: m.title, text: m.text, source: st.source };
      add(key + "-" + (i + 2), function (ctx, logo) { slideMore(ctx, logo, it, label, i + 1, more.length, i === more.length - 1); });
    });
  }
  if (post.type === "week") add("week", slideWeek);
  else {
    if (post.quote && post.quote.text) add("quote", slideQuote);
    if (post.points && post.points.length) add("brief", slideMoves);
    if (post.number && post.number.value) add("number", slideNumber);
    var wd = post.words || {};
    if (wd.english && wd.english.word) add("word", function (ctx, logo) { slideWord(ctx, logo, wd.english, "English"); });
    if (wd.world && wd.world.word) add("world-word", function (ctx, logo) { slideWord(ctx, logo, wd.world, "Around the world"); });
    story("us", post.us, "United States");
    story("world", post.intl, "Around the world");
    if (slides.length > 3) add("close", slideClose);
  }
  slides = slides.slice(0, 20);

  var holder = document.getElementById("slides"), files = [];
  Promise.all([document.fonts ? Promise.all([document.fonts.load(font(300, 40)), document.fonts.load(font(400, 40))]) : null, loadLogo()])
    .then(function (r) {
      var logo = r[1];
      return Promise.all(slides.map(function (s, i) {
        var cv = document.createElement("canvas"); cv.width = W; cv.height = H;
        cv.setAttribute("role", "img"); cv.setAttribute("aria-label", "Slide " + (i + 1) + " of " + slides.length);
        s[1](cv.getContext("2d"), logo);
        var fig = document.createElement("figure"), cap = document.createElement("figcaption"), a = document.createElement("a");
        var name = "altur-intel-" + post.date + "-" + (i + 1) + "-" + s[0] + ".png";
        a.textContent = "Save slide " + (i + 1); a.download = name; a.href = "#";
        fig.appendChild(cv); cap.appendChild(a); fig.appendChild(cap); holder.appendChild(fig);
        return blobOf(cv).then(function (b) { a.href = URL.createObjectURL(b); files[i] = new File([b], name, { type: "image/png" }); });
      }));
    })
    .then(function () {
      var share = document.getElementById("share");
      share.disabled = false;
      share.addEventListener("click", function () {
        if (navigator.canShare && navigator.canShare({ files: files })) {
          navigator.share({ files: files, text: post.caption }).catch(function () {});
        } else {
          files.forEach(function (f, i) { setTimeout(function () { var a = document.createElement("a"); a.href = URL.createObjectURL(f); a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); }, i * 400); });
        }
      });
    });

  var copy = document.getElementById("copy"), box = document.getElementById("caption");
  box.value = post.caption;
  document.getElementById("count").textContent = post.caption.length + " / 2,200 characters";
  copy.addEventListener("click", function () {
    var done = function () { copy.textContent = "Caption copied"; setTimeout(function () { copy.textContent = "Copy caption"; }, 2200); };
    if (navigator.clipboard) navigator.clipboard.writeText(box.value).then(done, function () { box.select(); document.execCommand("copy"); done(); });
    else { box.select(); document.execCommand("copy"); done(); }
  });
})();
