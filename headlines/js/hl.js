/* Headlines — a revolving magazine of the latest stories: style, watches, tech, Hacker News, cars and science.
   The feeds are gathered every half hour by scripts/build_headlines.py (in the site's publish workflow) into
   data/feed.json; this file turns each story into a full-screen magazine page and mixes them like the gallery does. */
(function () {
  'use strict';
  const U = SS.u, h = U.h;
  const CONF = (SS.theme && SS.theme.hl) || { topics: [], sources: [] };
  const TOP = {}, SRC = {};
  CONF.topics.forEach(t => (TOP[t.id] = t));
  CONF.sources.forEach(s => (SRC[s.id] = s));
  const HL = (SS.headlines = { feed: null, at: 0, err: '', bySrc: {}, byId: {} });
  const cfg = () => SS.settings.hl || (SS.settings.hl = { maxAge: 72, text: true });
  const pid = id => 'hl_' + id;

  /* ── the feed ── */
  let loading = null;
  HL.load = function (force) {
    if (loading) return loading;
    if (!force && HL.feed && Date.now() - HL.at < 10 * 60e3) return Promise.resolve(HL.feed);
    loading = (async () => {
      try {
        const r = await fetch('data/feed.json', { cache: 'no-store' });
        if (!r.ok) throw new Error(r.status === 404 ? 'No stories gathered yet' : 'Feed unavailable (' + r.status + ')');
        const d = await r.json();
        if (!d || !Array.isArray(d.items)) throw new Error('Feed unreadable');
        HL.feed = d; HL.at = Date.now(); HL.err = '';
        HL.bySrc = {}; HL.byId = {};
        d.items.forEach(s => { if (!SRC[s.src]) return; (HL.bySrc[s.src] = HL.bySrc[s.src] || []).push(s); HL.byId[s.id] = s; });
        for (const k in HL.bySrc) HL.bySrc[k].sort((a, b) => b.ts - a.ts);
        CONF.sources.forEach(s => { if (SS.pool.cooldown) SS.pool.cooldown[pid(s.id)] = 0; });
        SS.emit('headlines'); SS.emit('pool');
        return d;
      } catch (e) {
        HL.err = e.message || 'Feed unavailable';
        SS.emit('headlines');
        if (HL.feed) return HL.feed;
        throw e;
      } finally { loading = null; }
    })();
    return loading;
  };
  let fontsP = null;
  const fonts = () => fontsP || (fontsP = Promise.race([
    Promise.all(['540 40px Fraunces', 'italic 300 40px Fraunces', '400 20px Inter', '600 20px Inter'].map(f => document.fonts ? document.fonts.load(f).catch(() => {}) : null)),
    U.sleep(4000)]));
  HL.ready = () => Promise.all([HL.load(), fonts()]);

  // What's been on screen, so the newest unseen stories come first and repeats wait their turn.
  const seen = U.store.get('seen', {});
  const saveSeen = U.debounce(() => { const cut = Date.now() - 14 * 864e5; for (const k in seen) if (seen[k] < cut) delete seen[k]; U.store.set('seen', seen); }, 3000);
  HL.seen = seen;

  /* ── time ── */
  HL.ago = function (ts) {
    const s = Math.max(0, Date.now() / 1000 - ts);
    if (s < 90) return 'just now';
    if (s < 3600) return Math.round(s / 60) + ' min ago';
    if (s < 86400) { const n = Math.round(s / 3600); return n + (n === 1 ? ' hour ago' : ' hours ago'); }
    if (s < 7 * 86400) { const n = Math.round(s / 86400); return n === 1 ? 'yesterday' : n + ' days ago'; }
    return new Date(ts * 1000).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
  };
  const fresh = s => s.hn || s.ts * 1000 > Date.now() - (cfg().maxAge || 72) * 3600e3;

  /* ── the magazine page ── */
  const hexA = (hex, a) => { const n = parseInt(String(hex).replace('#', ''), 16) || 0xffffff; return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; };
  function coverDraw(g, img, x, y, w, hh, fy = 0.42, fx = 0.5) {
    const iw = img.naturalWidth, ih = img.naturalHeight, s = Math.max(w / iw, hh / ih), dw = iw * s, dh = ih * s;
    g.drawImage(img, x + (w - dw) * fx, y + (hh - dh) * fy, dw, dh);
  }
  // Blurred and darkened copy of the picture behind everything (works in every browser: shrink, then scale back up).
  function blurBack(g, img, W, H, dark) {
    const tw = 36, th = Math.max(8, Math.round(36 * H / W));
    const a = U.mk(tw, th); coverDraw(a.getContext('2d'), img, 0, 0, tw, th, 0.5);
    const b = U.mk(tw * 5, th * 5), bg = b.getContext('2d'); bg.imageSmoothingQuality = 'high'; bg.drawImage(a, 0, 0, b.width, b.height);
    g.imageSmoothingQuality = 'high'; g.drawImage(b, 0, 0, W, H);
    g.fillStyle = `rgba(8,9,12,${dark})`; g.fillRect(0, 0, W, H);
  }
  // The picture in a band whose edges melt into the background.
  function band(g, img, x, y, w, hh, e, fy) {
    const o = U.mk(Math.round(w), Math.round(hh)), og = o.getContext('2d');
    og.imageSmoothingQuality = 'high';
    coverDraw(og, img, 0, 0, o.width, o.height, fy == null ? 0.4 : fy);
    og.globalCompositeOperation = 'destination-in';
    const mask = (x1, y1, x2, y2, a, b) => {
      const m = og.createLinearGradient(x1, y1, x2, y2);
      m.addColorStop(0, `rgba(0,0,0,${a ? 0 : 1})`); if (a) m.addColorStop(a, '#000');
      if (b) m.addColorStop(1 - b, '#000'); m.addColorStop(1, `rgba(0,0,0,${b ? 0 : 1})`);
      og.fillStyle = m; og.fillRect(0, 0, o.width, o.height);
    };
    if (e.t || e.b) mask(0, 0, 0, o.height, e.t || 0, e.b || 0);
    if (e.l || e.r) mask(0, 0, o.width, 0, e.l || 0, e.r || 0);
    g.drawImage(o, x, y);
  }
  function textBack(g, W, H, col, word) {
    g.fillStyle = '#0c0d11'; g.fillRect(0, 0, W, H);
    const d = Math.hypot(W, H);
    let r = g.createRadialGradient(W * 0.88, H * 0.06, 0, W * 0.88, H * 0.06, d * 0.8);
    r.addColorStop(0, hexA(col, 0.4)); r.addColorStop(0.55, hexA(col, 0.08)); r.addColorStop(1, hexA(col, 0));
    g.fillStyle = r; g.fillRect(0, 0, W, H);
    r = g.createRadialGradient(0, H, 0, 0, H, d * 0.55);
    r.addColorStop(0, hexA(col, 0.16)); r.addColorStop(1, hexA(col, 0));
    g.fillStyle = r; g.fillRect(0, 0, W, H);
    // the publication's name, huge and faint, as a watermark
    g.save();
    let fs = Math.min(W, H) * 0.42;
    g.font = `italic 300 ${fs}px Fraunces, Georgia, serif`;
    const tw = g.measureText(word).width;
    if (tw > W * 1.25) { fs *= W * 1.25 / tw; g.font = `italic 300 ${fs}px Fraunces, Georgia, serif`; }
    g.fillStyle = 'rgba(255,255,255,0.045)'; g.textAlign = 'right'; g.textBaseline = 'alphabetic';
    g.fillText(word, W * 1.03, H * 0.16 + fs * 0.9);
    g.restore();
    if (SS.gen && SS.gen.grain) SS.gen.grain(g, W, H, 0.05);
  }

  function wrap(g, text, maxW) {
    const words = String(text || '').split(/\s+/).filter(Boolean), lines = [];
    let cur = '';
    for (const w of words) {
      const t = cur ? cur + ' ' + w : w;
      if (!cur || g.measureText(t).width <= maxW) cur = t; else { lines.push(cur); cur = w; }
    }
    if (cur) lines.push(cur);
    return lines;
  }
  function clampLines(g, lines, n, maxW) {
    if (lines.length <= n) return lines;
    const out = lines.slice(0, n);
    let last = out[n - 1];
    while (last.length > 1 && g.measureText(last + '…').width > maxW) { const i = last.lastIndexOf(' '); last = i > 0 ? last.slice(0, i) : last.slice(0, -1); }
    out[n - 1] = last.replace(/[\s,;:—–-]+$/, '') + '…';
    return out;
  }
  function fit(g, text, font, size, maxW, maxLines) {
    for (let s = size; s >= size * 0.72; s *= 0.94) {
      g.font = font(s);
      const ls = wrap(g, text, maxW);
      if (ls.length <= maxLines) return { lines: ls, size: s };
    }
    const s = size * 0.72; g.font = font(s);
    return { lines: clampLines(g, wrap(g, text, maxW), maxLines, maxW), size: s };
  }
  const fHead = s => `540 ${s.toFixed(1)}px Fraunces, Georgia, serif`;
  const fSans = (w, s) => `${w} ${s.toFixed(1)}px Inter, system-ui, -apple-system, sans-serif`;
  const spacing = (g, px) => { if ('letterSpacing' in g) g.letterSpacing = px.toFixed(1) + 'px'; };

  HL.paint = function (g, W, H, img, st, s) {
    const src = SRC[s.src] || {}, top = TOP[src.topic] || {}, col = top.color || '#ffffff';
    const k = (st && st.k) || 1;
    const portrait = H > W * 1.15;
    const padX = Math.round(Math.max(W * (portrait ? 0.07 : 0.05), 22 * k));
    const padB = Math.round(k * (H / k * 0.04 + 66 + (SS.stripMode && SS.stripMode() === 'always' ? 40 : 0)));   // room for the "Read the story" button
    g.fillStyle = '#0b0c0f'; g.fillRect(0, 0, W, H);
    const ar = img ? img.naturalWidth / img.naturalHeight : 1;
    let maxW, sz, y0 = null, x0 = padX, shadow = false, headMax;
    if (img && portrait) {
      // magazine page: clock on a blurred wash at the top, the picture edge to edge, the headline below
      blurBack(g, img, W, H, 0.66);
      const bandY = Math.round(H * 0.17), bandH = Math.round(U.clamp(W / ar * 1.08, H * 0.3, H * 0.46));
      band(g, img, 0, bandY, W, bandH, { t: 0.12, b: 0.3 });
      y0 = bandY + bandH - H * 0.018;
      shadow = true;
      sz = { head: W * 0.074, teaser: W * 0.037, meta: W * 0.031, kick: W * 0.03 }; maxW = W - padX * 2; headMax = 5;
    } else if (img && (ar < 1.25 || img.naturalWidth < W * 0.6)) {   // (a small picture isn't stretched across the whole screen either)
      // a tall or square picture on a wide screen: picture on the right, words on the left
      blurBack(g, img, W, H, 0.7);
      const bw = Math.round(Math.min(W * 0.52, H * ar * 1.05)), bx = W - bw;
      band(g, img, bx, 0, bw, H, { l: 0.3 }, 0.35);
      sz = { head: H * 0.064, teaser: H * 0.026, meta: H * 0.021, kick: H * 0.02 }; maxW = Math.min(bx - padX * 1.4, H * 1.0); headMax = 5;
    } else if (img) {
      // a wide picture fills the screen; the words sit in the shadow at the bottom left
      coverDraw(g, img, 0, 0, W, H, 0.4);
      let gr = g.createLinearGradient(0, H * 0.3, 0, H);
      gr.addColorStop(0, 'rgba(6,7,9,0)'); gr.addColorStop(0.55, 'rgba(6,7,9,0.55)'); gr.addColorStop(1, 'rgba(6,7,9,0.92)');
      g.fillStyle = gr; g.fillRect(0, 0, W, H);
      gr = g.createLinearGradient(0, 0, W * 0.75, 0);
      gr.addColorStop(0, 'rgba(6,7,9,0.5)'); gr.addColorStop(1, 'rgba(6,7,9,0)');
      g.fillStyle = gr; g.fillRect(0, 0, W, H);
      gr = g.createLinearGradient(0, 0, 0, H * 0.28);
      gr.addColorStop(0, 'rgba(6,7,9,0.45)'); gr.addColorStop(1, 'rgba(6,7,9,0)');
      g.fillStyle = gr; g.fillRect(0, 0, W, H);
      sz = { head: H * 0.066, teaser: H * 0.026, meta: H * 0.021, kick: H * 0.02 }; maxW = Math.min(W * 0.6, H * 1.15); headMax = 3; shadow = true;
    } else {
      // no picture: a type-only page in the topic's colour
      textBack(g, W, H, col, src.name || '');
      sz = portrait ? { head: W * 0.092, teaser: W * 0.04, meta: W * 0.032, kick: W * 0.031 } : { head: H * 0.084, teaser: H * 0.03, meta: H * 0.023, kick: H * 0.022 };
      maxW = portrait ? W - padX * 2 : Math.min(W * 0.72, H * 1.35); headMax = portrait ? 6 : 4;
    }

    // the words
    const hn = s.hn;
    const meta = hn ? `${hn.points} points · ${hn.comments} comments · ${hn.host} · ${HL.ago(s.ts)}` : [HL.ago(s.ts), s.author && s.author !== src.name ? 'by ' + s.author : ''].filter(Boolean).join(' · ');
    const teaserText = hn ? '' : (s.teaser || '');
    const head = fit(g, s.title, fHead, sz.head, maxW, teaserText ? headMax : headMax + 1);
    g.font = fSans(400, sz.teaser);
    const tz = teaserText ? clampLines(g, wrap(g, teaserText, maxW), portrait ? 3 : 2, maxW) : [];
    g.font = fSans(500, sz.meta);
    const metaLine = clampLines(g, wrap(g, meta, maxW), 1, maxW)[0] || '';
    const kickH = sz.kick * 1.2, gap1 = sz.kick * 1.1, headLH = head.size * 1.08, gap2 = sz.teaser * 0.85, tzLH = sz.teaser * 1.42, gap3 = sz.meta * 1.0, metaH = sz.meta * 1.3;
    const blockH = kickH + gap1 + head.lines.length * headLH + (tz.length ? gap2 + tz.length * tzLH : 0) + gap3 + metaH;
    if (y0 == null) y0 = img ? H - padB - blockH : H * 0.24 + Math.max(0, H - padB - H * 0.24 - blockH) * 0.55;
    y0 = Math.min(y0, H - padB - blockH);
    g.save();
    g.textBaseline = 'top'; g.textAlign = 'left';
    if (shadow) { g.shadowColor = 'rgba(0,0,0,0.55)'; g.shadowBlur = 22 * k; }
    let y = y0;
    // kicker: ● TOPIC · Publication
    const dotR = sz.kick * 0.3;
    g.fillStyle = col; g.beginPath(); g.arc(x0 + dotR, y + sz.kick * 0.58, dotR, 0, Math.PI * 2); g.fill();
    let x = x0 + dotR * 2 + sz.kick * 0.55;
    g.font = fSans(650, sz.kick); spacing(g, sz.kick * 0.14);
    const tname = (top.name || '').toUpperCase();
    g.fillText(tname, x, y); x += g.measureText(tname).width;
    spacing(g, sz.kick * 0.02);
    g.font = fSans(500, sz.kick); g.fillStyle = 'rgba(244,241,234,0.75)';
    g.fillText('  ·  ' + (hn ? 'Hacker News #' + hn.rank : src.name || ''), x, y);
    spacing(g, 0);
    y += kickH + gap1;
    g.font = fHead(head.size); g.fillStyle = '#f6f3ec';
    for (const l of head.lines) { g.fillText(l, x0, y); y += headLH; }
    if (tz.length) {
      y += gap2; g.font = fSans(400, sz.teaser); g.fillStyle = 'rgba(240,238,232,0.8)';
      for (const l of tz) { g.fillText(l, x0, y); y += tzLH; }
    }
    y += gap3; g.font = fSans(500, sz.meta); g.fillStyle = 'rgba(240,238,232,0.56)';
    g.fillText(metaLine, x0, y);
    g.restore();
  };

  /* ── stories → slides ── */
  function item(s, again) {
    const src = SRC[s.src] || {}, top = TOP[src.topic] || {};
    return {
      key: 'hl:' + s.id + ':' + Date.now(), ephemeral: true, again, hl: s,
      src: pid(s.src), kind: 'news', urls: s.img ? [s.img] : [],
      paint: (g, W, H, img, st) => HL.paint(g, W, H, img, st, s), needsImg: !cfg().text, capPill: 'Read the story',
      title: s.title, creator: s.author || '', date: HL.ago(s.ts), detail: s.teaser || '', link: s.url, about: 'About this story',
      rows: [['Publication', src.name], ['Topic', top.name], ['By', s.author], ['Published', `${HL.ago(s.ts)} · ${new Date(s.ts * 1000).toLocaleString(undefined, { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })}`],
        s.hn ? ['On Hacker News', `#${s.hn.rank} on the front page · ${s.hn.points} points · ${s.hn.comments} comments`] : ['Summary', s.teaser]],
    };
  }
  function queuedIds(id) { return new Set((SS.pool.queues[pid(id)] || []).map(i => i.hl && i.hl.id)); }
  HL.batch = async function (id) {
    await HL.ready();
    const c = cfg();
    const list = (HL.bySrc[id] || []).filter(fresh).filter(s => c.text || s.img);
    const q = queuedIds(id);
    let pick = list.filter(s => !seen[s.id] && !q.has(s.id)).slice(0, 3);   // newest unseen first
    if (!pick.length) {   // all seen: bring back the ones seen longest ago (not in the last half hour)
      const cut = Date.now() - 30 * 60e3;
      pick = list.filter(s => !q.has(s.id) && seen[s.id] < cut).sort((a, b) => seen[a.id] - seen[b.id]).slice(0, 2);
    }
    return pick.map(s => item(s, !!seen[s.id]));
  };
  HL.unseen = () => CONF.sources.reduce((n, s) => n + (HL.bySrc[s.id] || []).filter(x => fresh(x) && !seen[x.id]).length, 0);

  /* ── settings → Headlines ── */
  function section(m) {
    const ui = SS.settingsUI.ui, f = HL.feed;
    const built = f && f.builtTs ? HL.ago(f.builtTs) : '';
    const rep = {}; ((f && f.sources) || []).forEach(r => (rep[r.id] = r));
    const okN = f ? f.sources.filter(r => r.ok || r.count).length : 0;
    m.append(h('h2', null, 'Headlines'),
      h('p', { class: 'note' }, 'The latest stories from the publications below, gathered every half hour and shown one page at a time. Tap “Read the story” on any page to open it. Untick a topic in the Genres menu (or a single publication under Genres & sources) to leave it out.'),
      ui.row('Last gathered', f ? `${built} · ${f.items.length} stories from ${okN} of ${f.sources.length} publications${HL.err ? ' · ' + HL.err : ''}` : (HL.err || 'Loading…'),
        h('button', { class: 'btn small', onclick: async e => { e.target.disabled = true; try { await HL.load(true); U.toast('Up to date'); } catch (er) { U.toast(er.message); } ui.render(); } }, 'Check now')),
      ui.row('How far back', 'Stories older than this are left out (Hacker News always shows the current front page)', ui.seg('hl.maxAge', [[24, '1 day'], [72, '3 days'], [168, 'A week']], () => HL.reset())),
      ui.row('Stories without a photo', 'Shown as a type-only page in the topic’s colour', ui.toggle('hl.text', () => HL.reset())),
      h('h3', null, 'Publications'));
    CONF.topics.forEach(t => {
      const rows = CONF.sources.filter(s => s.topic === t.id).map(s => {
        const r = rep[s.id], n = (HL.bySrc[s.id] || []).filter(fresh).length;
        const state = !r ? '' : r.ok ? `${n} recent ${n === 1 ? 'story' : 'stories'}` : r.kept ? `${n} from earlier · its feed didn't answer last time` : 'its feed isn\'t answering right now';
        return h('div', { class: 'hl-pub' }, h('a', { href: s.home, target: '_blank', rel: 'noopener' }, s.name), h('small', { class: r && !r.ok ? 'bad' : '' }, state));
      });
      m.append(h('div', { class: 'hl-topic' }, h('div', { class: 'hl-th' }, h('span', { class: 'cap-dot', style: { '--c': t.color } }), t.name), ...rows));
    });
    m.append(h('p', { class: 'note' }, 'Pictures, headlines and summaries belong to each publication; every page links to the original story.'));
  }
  // Settings changed: drop the stories already lined up so the next ones follow the new choice.
  HL.reset = function () {
    CONF.sources.forEach(s => { SS.pool.queues[pid(s.id)] = []; SS.pool.cooldown[pid(s.id)] = 0; SS.pool.fails[pid(s.id)] = 0; });
    SS.show.nextP = null; SS.pool.warm();
  };

  /* ── start ── */
  HL.init = async function () {
    let after = null;
    CONF.topics.forEach(t => {
      const srcs = CONF.sources.filter(s => s.topic === t.id).map(s => pid(s.id));
      CONF.sources.filter(s => s.topic === t.id).forEach(s => {
        SS.addSource({ id: pid(s.id), name: s.name, sub: t.name, color: t.color, api: (s.home || '').replace(/^https?:\/\/(www\.)?/, '').replace(/\/.*$/, '') + ' · RSS',
          fetchBatch: () => HL.batch(s.id) });
        if (SS.settings.weights[pid(s.id)] == null) SS.settings.weights[pid(s.id)] = 2;
      });
      SS.addGenre({ id: 'hl-' + t.id, name: t.name, sub: t.sub, color: t.color, srcs }, after);
      after = 'hl-' + t.id;
    });
    SS.settingsUI.addSection('headlines', 'Headlines', section);
    SS.settingsUI.section = 'headlines';
    SS.ui.actions.push(it => (it && it.hl ? [
      { label: 'Read the story', fn: () => window.open(it.link, '_blank', 'noopener') },
      it.hl.hn && it.hl.hn.discuss !== it.link ? { label: 'Comments on Hacker News', ghost: true, fn: () => window.open(it.hl.hn.discuss, '_blank', 'noopener') } : null,
    ].filter(Boolean) : []));
    SS.on('slide', ({ item: it }) => { if (it && it.hl) { seen[it.hl.id] = Date.now(); saveSeen(); } });
    SS.on('settings', p => { if (p === 'cloud') HL.reset(); });
    SS.on('headlines', () => { const st = SS.settingsUI; if (st.isOpen && st.section === 'headlines' && !(document.activeElement && /INPUT|SELECT/.test(document.activeElement.tagName))) st.ui.render(); });
    document.body.classList.add('ed-headlines');
    if (SS.ui.genreLabel) SS.ui.genreLabel();
    HL.load().catch(() => {});
    fonts();
    setInterval(() => HL.load(true).catch(() => {}), 12 * 60e3);
    document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - HL.at > 10 * 60e3) HL.load(true).catch(() => {}); });
  };
  if (SS.theme) SS.theme.init = HL.init;
})();
