#!/usr/bin/env python3
"""Gather the Headlines feeds into headlines/data/feed.json.

Runs in the site's publish workflow every half hour, with the standard library only.
  * Every publication in headlines/sources.json: its RSS / Atom feed (the first URL that works).
  * Hacker News: the current front page, from its public API.
  * Stories without a usable picture get the article's own share image (og:image), fetched once and then remembered.
  * A feed that fails this time keeps the stories it had in the last build (read back from the live site),
    so one flaky site never empties its topic.

Usage: python3 scripts/build_headlines.py [--prev URL_OR_PATH] [--out PATH]
"""
import argparse, concurrent.futures as cf, email.utils, gzip, hashlib, html, html.entities, json, os, re, sys, time, zlib
import urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCES = REPO / 'headlines' / 'sources.json'
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15 HeadlinesReader/1.0 (+https://github.com/osodoso1/gallery-approach)'
PER_SOURCE = 14            # newest stories kept per publication
MAX_AGE_DAYS = 10          # older stories are dropped (the app narrows this further: 1 day, 3 days or a week)
OG_CAP = 220               # share-image lookups per build (the rest wait for the next build)
NOW = time.time()


# ── fetching ──────────────────────────────────────────────
def fetch(url, timeout=15, limit=6_000_000, accept='*/*'):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': accept, 'Accept-Encoding': 'gzip, deflate', 'Accept-Language': 'en-US,en;q=0.8'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit + 1)
        enc = (r.headers.get('Content-Encoding') or '').lower()
        final = r.geturl()
    if len(data) > limit and not enc:
        data = data[:limit]
    if enc == 'gzip':
        data = gzip.decompress(data)
    elif enc == 'deflate':
        try: data = zlib.decompress(data)
        except zlib.error: data = zlib.decompress(data, -zlib.MAX_WBITS)
    return data, final


# ── text helpers ──────────────────────────────────────────
TAGS = re.compile(r'<[^>]+>')
WS = re.compile(r'\s+')
JUNK = [re.compile(p, re.I) for p in (
    r'The post .{0,300}? appeared first on .{0,120}?\.?$', r'\s*(Continue reading|Read more|Read the full story|Keep reading)\b.*$',
    r'\[(…|\.\.\.|&#8230;)\]\s*$', r'\s+more\s*(…|\.\.\.)\s*$', r'This article originally appeared on .*$', r'\s*Image( credit)?:.*$')]


def clean_text(s):
    if not s:
        return ''
    s = re.sub(r'(?is)<(script|style|figure|figcaption)\b.*?</\1>', ' ', s)
    s = TAGS.sub(' ', s)
    s = html.unescape(html.unescape(s))
    s = WS.sub(' ', s).strip()
    for j in JUNK:
        s = j.sub('', s).strip()
    return s


def teaser(s, n=220):
    s = clean_text(s)
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(' ', 1)[0].rstrip(',;:—–- ')
    return cut + '…'


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
        if d is not None:
            return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()
    except (TypeError, ValueError, IndexError):
        pass
    try:
        d = datetime.fromisoformat(s.replace('Z', '+00:00'))
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()
    except ValueError:
        pass
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', s)
    if m:
        return datetime(int(m[1]), int(m[2]), int(m[3]), tzinfo=timezone.utc).timestamp()
    return None


TRACK = re.compile(r'^(utm_|fbclid|gclid|mc_|ref$|src$|cmpid|icid|_hs)', re.I)


def norm_url(u, base=''):
    if not u:
        return ''
    u = html.unescape(u.strip())
    if u.startswith('//'):
        u = 'https:' + u
    if base:
        u = urllib.parse.urljoin(base, u)
    try:
        p = urllib.parse.urlsplit(u)
    except ValueError:
        return ''
    if p.scheme not in ('http', 'https'):
        return ''
    q = urllib.parse.urlencode([(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True) if not TRACK.match(k)])
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, q, ''))


BAD_IMG = re.compile(r'(feedburner|doubleclick|stats\.wordpress|pixel|1x1|spacer|blank\.gif|gravatar\.com|/avatar|/emoji/|\.svg(\?|$)|placeholder|logo)', re.I)


def norm_img(u, base=''):
    u = norm_url(u, base)
    if not u or BAD_IMG.search(u):
        return ''
    if re.search(r'\.gif(\?|$)', u, re.I):
        return ''
    u = re.sub(r'^http://', 'https://', u)
    if '/uploads/' in u:   # WordPress thumbnails: ask for the full-size file
        u = re.sub(r'-\d{2,4}x\d{2,4}(?=\.(?:jpe?g|png|webp)(?:\?|$))', '', u, flags=re.I)
    # Big picture services: ask for about 1800px (some send 9000px originals, too heavy for a phone)
    if '/photos/' in u and '/master/pass/' in u:                  # Condé Nast (Vogue, GQ, Wired…)
        u = u.replace('/master/pass/', '/master/w_1800,c_limit/')
    p = urllib.parse.urlsplit(u)
    if p.netloc == 'hips.hearstapps.com':                         # Hearst (Esquire, Bazaar, ELLE, Car and Driver, Road & Track…)
        q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True) if k != 'resize'] + [('resize', '1800:*')]
        return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(q, safe=',:*'), ''))
    if '/uploads/' in p.path and p.query and not re.search(r'(^|&)(w|width|resize|fit)=', p.query):   # WordPress image service
        p = p._replace(query=p.query + '&w=1800')
        u = urllib.parse.urlunsplit(p)
    if p.query:
        qs = []
        for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True):
            kl = k.lower()
            if kl in ('w', 'width') and v.isdigit() and int(v) < 1200:
                v = '1600'
            elif kl in ('h', 'height') and v.isdigit() and int(v) < 800:
                continue
            elif kl in ('resize', 'fit') and re.match(r'^\d{2,3}[,:x]', v):
                continue
            qs.append((k, v))
        u = urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(qs, safe=',:*'), ''))
    return u


def looks_small(u, width=None):
    if width and width < 640:
        return True
    return bool(re.search(r'(thumb|thumbnail|-150x|-300x|_small|small_|/s\d{2,3}/|w=\d{2,3}(&|$)|resize=\d{2,3}[,:])', u or '', re.I))


IMG_IN_HTML = re.compile(r'<img\b[^>]*?\s(?:data-src|src)\s*=\s*["\']([^"\']+)["\']', re.I)


# ── feed parsing ──────────────────────────────────────────
def local(tag):
    return tag.rsplit('}', 1)[-1].lower() if isinstance(tag, str) else ''


XML_ENTS = {'amp', 'lt', 'gt', 'quot', 'apos'}


def to_xml(data):
    try:
        return ET.fromstring(data)
    except ET.ParseError:
        pass
    s = data.decode('utf-8', 'replace') if isinstance(data, bytes) else data
    s = re.sub(r'^\s*<\?xml[^>]*\?>', '', s)
    s = re.sub(r'<!DOCTYPE[^>]*>', '', s, flags=re.I)
    s = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', s)
    s = re.sub(r'&([a-zA-Z][a-zA-Z0-9]*);', lambda m: m.group(0) if m.group(1) in XML_ENTS else (f'&#{html.entities.name2codepoint[m.group(1)]};' if m.group(1) in html.entities.name2codepoint else ''), s)
    s = re.sub(r'&(?!#?\w+;)', '&amp;', s)
    return ET.fromstring(s.encode('utf-8'))


def kids(el, name):
    return [c for c in el if local(c.tag) == name]


def first_text(el, *names):
    for n in names:
        for c in kids(el, n):
            t = ''.join(c.itertext()).strip() if len(c) else (c.text or '').strip()
            if t:
                return t
    return ''


def parse_feed(data, base):
    root = to_xml(data)
    out = []
    for it in root.iter():
        if local(it.tag) not in ('item', 'entry'):
            continue
        title = clean_text(first_text(it, 'title'))
        link = ''
        for c in kids(it, 'origlink'):
            link = (c.text or '').strip()
        if not link:
            for c in kids(it, 'link'):
                href = c.get('href')
                if href and c.get('rel', 'alternate') == 'alternate':
                    link = href; break
                if not href and (c.text or '').strip():
                    link = c.text.strip(); break
        if not link:
            for c in kids(it, 'guid') + kids(it, 'id'):
                t = (c.text or '').strip()
                if t.startswith('http'):
                    link = t; break
        link = norm_url(link, base)
        if not title or not link:
            continue
        desc = first_text(it, 'description', 'summary', 'subtitle')
        body = first_text(it, 'encoded', 'content')
        when = None
        for n in ('pubdate', 'published', 'date', 'updated', 'issued', 'modified'):
            when = parse_date(first_text(it, n))
            if when:
                break
        author = clean_text(first_text(it, 'creator', 'author'))
        for a in kids(it, 'author'):
            nm = first_text(a, 'name')
            if nm:
                author = clean_text(nm)
        if '@' in author and '(' in author:      # "name@example.com (Jane Doe)"
            author = author.split('(', 1)[1].rstrip(')')
        if '@' in author:
            author = ''
        # pictures: media:content / media:thumbnail / enclosure / <image>, then the first <img> in the text
        imgs = []
        for el in it.iter():
            n = local(el.tag)
            url = el.get('url') or el.get('href') or ''
            typ = (el.get('type') or '').lower()
            medium = (el.get('medium') or '').lower()
            w = el.get('width')
            w = int(w) if w and w.isdigit() else None
            if n == 'content' and url and (medium == 'image' or typ.startswith('image/') or re.search(r'\.(jpe?g|png|webp)(\?|$)', url, re.I)):
                imgs.append((url, w, 3))
            elif n == 'thumbnail' and url:
                imgs.append((url, w, 1))
            elif n == 'enclosure' and url and typ.startswith('image/'):
                imgs.append((url, w, 2))
            elif n == 'link' and el.get('rel') == 'enclosure' and typ.startswith('image/'):
                imgs.append((url, w, 2))
            elif n == 'image' and not url:
                t = (el.text or '').strip() or first_text(el, 'url')
                if t.startswith('http'):
                    imgs.append((t, None, 2))
        for raw in (desc, body):
            m = IMG_IN_HTML.search(raw or '')
            if m:
                imgs.append((m.group(1), None, 0))
        img, small = '', True
        for url, w, rank in sorted(imgs, key=lambda x: (-(x[1] or 0), -x[2])):
            u = norm_img(url, link)
            if u:
                upgraded = u != re.sub(r'^http://', 'https://', norm_url(url, link))   # asked for a bigger size than the feed gave
                img, small = u, looks_small(u, None if upgraded else w)
                break
        out.append({'title': title, 'url': link, 'img': img, 'small': small, 'teaser': teaser(desc or body), 'author': author[:80], 'ts': when})
    return out


# ── picture sizes (read from the first bytes of the file) ─
def image_size(b):
    try:
        if b[:8] == b'\x89PNG\r\n\x1a\n':
            return int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big')
        if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
            kind = b[12:16]
            if kind == b'VP8 ':
                return int.from_bytes(b[26:28], 'little') & 0x3fff, int.from_bytes(b[28:30], 'little') & 0x3fff
            if kind == b'VP8L':
                v = int.from_bytes(b[21:25], 'little'); return (v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1
            if kind == b'VP8X':
                return int.from_bytes(b[24:27], 'little') + 1, int.from_bytes(b[27:30], 'little') + 1
        if b[4:8] == b'ftyp' and b'ispe' in b[:4096]:          # AVIF / HEIF
            i = b.index(b'ispe')
            return int.from_bytes(b[i + 8:i + 12], 'big'), int.from_bytes(b[i + 12:i + 16], 'big')
        if b[:2] == b'\xff\xd8':
            i = 2
            while i + 9 < len(b):
                if b[i] != 0xFF:
                    i += 1; continue
                m = b[i + 1]
                if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
                    i += 2; continue
                ln = int.from_bytes(b[i + 2:i + 4], 'big')
                if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                    return int.from_bytes(b[i + 7:i + 9], 'big'), int.from_bytes(b[i + 5:i + 7], 'big')
                i += 2 + ln
    except Exception:
        pass
    return None


def probe(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Range': 'bytes=0-98303', 'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8'})
        with urllib.request.urlopen(req, timeout=8) as r:
            return image_size(r.read(98304))
    except Exception:
        return None


# ── share images (og:image) ───────────────────────────────
META = re.compile(r'<meta\b[^>]*>', re.I)
ATTR = re.compile(r'([\w:-]+)\s*=\s*("([^"]*)"|\'([^\']*)\'|([^\s>]+))')


def og_image(page_url):
    try:
        data, final = fetch(page_url, timeout=8, limit=500_000, accept='text/html,application/xhtml+xml')
    except Exception:
        return ''
    s = data.decode('utf-8', 'replace')
    head = s.split('</head>', 1)[0] if '</head>' in s[:400_000] else s
    found = {}
    for m in META.finditer(head):
        a = {k.lower(): (v1 if v1 is not None else v2 if v2 is not None else v3) for k, _, v1, v2, v3 in ATTR.findall(m.group(0))}
        key = (a.get('property') or a.get('name') or '').lower()
        if key in ('og:image', 'og:image:url', 'og:image:secure_url', 'twitter:image', 'twitter:image:src') and a.get('content'):
            found.setdefault(key, a['content'])
    for key in ('og:image:secure_url', 'og:image', 'og:image:url', 'twitter:image', 'twitter:image:src'):
        if key in found:
            u = norm_img(found[key], final)
            if u:
                return u
    return ''


# ── sources ───────────────────────────────────────────────
def sid(url):
    return hashlib.sha1(url.encode()).hexdigest()[:12]


def read_feed(src):
    errs = []
    for url in src.get('feeds', []):
        try:
            data, final = fetch(url, accept='application/rss+xml, application/atom+xml, application/xml;q=0.9, text/xml;q=0.8, */*;q=0.5')
            items = parse_feed(data, final)
            if not items:
                errs.append(f'{url}: no stories'); continue
            return items, url, ''
        except Exception as e:
            errs.append(f'{url}: {type(e).__name__}: {str(e)[:120]}')
    return None, '', ' | '.join(errs)


def read_hn(src):
    try:
        ids = json.loads(fetch('https://hacker-news.firebaseio.com/v0/topstories.json', timeout=12)[0])[: src.get('count', 30)]
    except Exception as e:
        return None, '', f'topstories: {e}'

    def one(i):
        try:
            return json.loads(fetch(f'https://hacker-news.firebaseio.com/v0/item/{i}.json', timeout=10)[0])
        except Exception:
            return None
    with cf.ThreadPoolExecutor(12) as ex:
        got = [x for x in ex.map(one, ids) if x and x.get('type') == 'story' and x.get('title') and not x.get('dead') and not x.get('deleted')]
    out = []
    for rank, x in enumerate(got, 1):
        disc = f"https://news.ycombinator.com/item?id={x['id']}"
        url = norm_url(x.get('url') or disc)
        host = urllib.parse.urlsplit(url).netloc.replace('www.', '') if x.get('url') else 'news.ycombinator.com'
        pts, com = x.get('score', 0), x.get('descendants', 0)
        out.append({'title': html.unescape(x['title']), 'url': url, 'img': '', 'small': True, 'author': x.get('by', ''), 'ts': x.get('time'),
                    'teaser': f'#{rank} on the front page · {pts} points · {com} comments · {host}', 'hn': {'rank': rank, 'points': pts, 'comments': com, 'discuss': disc, 'host': host}})
    return (out or None), 'hacker-news.firebaseio.com', '' if out else 'no stories'


def load_prev(where):
    if not where:
        return {}
    try:
        data = Path(where).read_bytes() if not re.match(r'https?://', where) else fetch(where + ('&' if '?' in where else '?') + f't={int(NOW)}', timeout=20)[0]
        return json.loads(data)
    except Exception as e:
        print(f'(no previous feed: {e})')
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prev', default='', help='the live feed.json (URL or path), to keep stories from feeds that fail this time')
    ap.add_argument('--out', default=str(REPO / 'headlines' / 'data' / 'feed.json'))
    ap.add_argument('--only', default='', help='comma-separated source ids (for testing)')
    a = ap.parse_args()
    cfg = json.loads(SOURCES.read_text())
    srcs = [s for s in cfg['sources'] if not a.only or s['id'] in a.only.split(',')]
    prev = load_prev(a.prev)
    prev_items = prev.get('items', [])
    prev_og = {it['url']: it.get('img', '') for it in prev_items if it.get('og')}       # share picture looked up before ('' = none found)

    def run(src):
        t = time.time()
        items, used, err = (read_hn if src.get('kind') == 'hn' else read_feed)(src)
        return src, items, used, err, time.time() - t
    with cf.ThreadPoolExecutor(16) as ex:
        results = list(ex.map(run, srcs))

    items, report = [], []
    cutoff = NOW - MAX_AGE_DAYS * 86400
    for src, got, used, err, secs in results:
        kept = False
        if got is None:
            got = [dict(it) for it in prev_items if it.get('src') == src['id']]
            kept = bool(got)
        fresh = []
        for it in got:
            ts = it.get('ts') or NOW
            if ts > NOW + 3600:
                ts = NOW
            if ts < cutoff and src.get('kind') != 'hn':
                continue
            it['ts'] = int(ts)
            it['src'] = src['id']
            fresh.append(it)
        fresh.sort(key=lambda x: -x['ts'])
        fresh = fresh[: (src.get('count') or PER_SOURCE)]
        items += fresh
        report.append({'id': src['id'], 'name': src['name'], 'topic': src['topic'], 'home': src.get('home', ''), 'ok': not err, 'count': len(fresh),
                       **({'err': err[:300]} if err else {}), **({'kept': True} if kept else {}), 'feed': used, 'secs': round(secs, 1)})

    # one story once: the same link (or the same headline) from two places
    seen_u, seen_t, uniq = set(), set(), []
    for it in sorted(items, key=lambda x: -x['ts']):
        tkey = re.sub(r'\W+', '', it['title'].lower())[:80]
        if it['url'] in seen_u or tkey in seen_t:
            continue
        seen_u.add(it['url']); seen_t.add(tkey); uniq.append(it)
    items = uniq

    # share images for stories without a good picture (remembered from the last build when we've looked before)
    prev_w = {it['img']: it.get('iw', 0) for it in prev_items if it.get('img')}
    unknown = [it for it in items if it.get('img') and not it.get('small') and not prev_w.get(it['img'])]
    with cf.ThreadPoolExecutor(16) as ex:
        for it, wh in zip(unknown[:300], ex.map(lambda x: probe(x['img']), unknown[:300])):
            if wh:
                it['iw'] = wh[0]
                if wh[0] < 1000:
                    it['small'] = True       # a thumbnail: try the article's own share picture
    for it in items:
        if it.get('img') and 'iw' not in it and prev_w.get(it['img']):
            it['iw'] = prev_w[it['img']]
    need = []
    for it in items:
        if it.get('img') and not it.get('small'):
            continue
        if it['url'] in prev_og:
            it['og'] = 1
            if prev_og[it['url']]:
                it['img'] = norm_img(prev_og[it['url']]) or prev_og[it['url']]; it['small'] = False
                it['iw'] = prev_w.get(prev_og[it['url']], 0)
            elif not it.get('img'):
                it['img'] = ''
            continue
        need.append(it)
    need.sort(key=lambda x: (bool(x.get('img')), -x['ts']))   # no picture at all first, newest first
    looked = 0
    with cf.ThreadPoolExecutor(16) as ex:
        for it, og in zip(need[:OG_CAP], ex.map(lambda x: og_image(x['url']), need[:OG_CAP])):
            looked += 1
            it['og'] = 1
            if og and og != it.get('img'):
                wh = probe(og)
                if not it.get('img') or not it.get('iw') or (wh and wh[0] > it['iw']):
                    it['img'] = og; it['small'] = False; it['iw'] = wh[0] if wh else 0
            elif not it.get('img'):
                it['img'] = ''

    out_items = []
    for it in items:
        o = {'id': sid(it['url']), 'src': it['src'], 'title': it['title'][:300], 'url': it['url'], 'ts': it['ts']}
        if 'img' in it:
            o['img'] = it['img']
        if it.get('iw'):
            o['iw'] = it['iw']
        if it.get('og'):
            o['og'] = 1
        if it.get('teaser'):
            o['teaser'] = it['teaser']
        if it.get('author'):
            o['author'] = it['author']
        if it.get('hn'):
            o['hn'] = it['hn']
        out_items.append(o)

    feed = {'built': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'builtTs': int(NOW), 'topics': cfg['topics'], 'sources': report, 'items': out_items}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(feed, ensure_ascii=False, separators=(',', ':')))

    ok = sum(1 for r in report if r['ok'])
    pics = sum(1 for it in out_items if it.get('img'))
    lines = [f'Headlines: {len(out_items)} stories from {ok}/{len(report)} feeds · {pics} with pictures · {looked} share images looked up', '']
    lines += [f"{'ok ' if r['ok'] else ('old' if r.get('kept') else 'ERR')} {r['id']:<15} {r['count']:>3}  {r.get('err', '')}" for r in report]
    print('\n'.join(lines))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
            f.write('```\n' + '\n'.join(lines) + '\n```\n')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:   # never block the site from publishing: the app copes with a missing feed
        print(f'Headlines build failed: {type(e).__name__}: {e}', file=sys.stderr)
        sys.exit(0)
