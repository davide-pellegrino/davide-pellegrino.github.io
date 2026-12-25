"""Builds davide-pellegrino.github.io from the event-window repository.

Every numbered folder of event-window becomes one page, and so does every folder in posts/
(short pieces without code). The project pages come from projects.json, the CV from cv.json. The text and the chart come from the folder's site.json; without
a valid one, a numbered folder falls back to its README table row, so a new analysis always
appears. Standard library only.

    python build.py ../event-window dist        build the site
    python build.py ../event-window --needed    print true if the live site is out of date
    python build.py --check path/to/site.json   check one page file before uploading it
    python build.py dist --announce             tell the search engines that the pages have changed
"""
import csv, datetime as dt, html, json, math, os, re, shutil, subprocess, sys, urllib.request

BASE = 'https://davide-pellegrino.github.io'
CODE = 'https://github.com/davidepellegrino-stack'
LINKEDIN = 'https://www.linkedin.com/in/pellegrino-davide/'
INDEXNOW = 'b3f1c7a94e2d48d6a05f8c9172e6d3ab'  # public by design: search engines read it from the site to check that a request is ours
HERE = os.path.dirname(os.path.abspath(__file__))
esc = html.escape
PROJECTS = json.load(open(os.path.join(HERE, 'projects.json'), encoding='utf-8'))
RESERVED = {'method', 'og', 'cv', *(p['slug'] for p in PROJECTS)}
NOW = dt.datetime.now(dt.timezone.utc)


def warn(m): print(f'::warning::{m}', file=sys.stderr)


# ---------------------------------------------------------------- reading the analyses

def check(d):
    """Raise ValueError if a site.json cannot make a good page."""
    for k, n in (('slug', 60), ('date', 10), ('theme', 24), ('title', 110), ('number', 14), ('number_label', 90), ('limits', 500)):
        if not isinstance(d.get(k), str) or not d[k].strip() or len(d[k]) > n: raise ValueError(f'"{k}" is missing, empty or longer than {n} characters')
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', d['slug']) or d['slug'] in RESERVED: raise ValueError('"slug" must be lower-case words joined by hyphens, and not the name of another page')
    dt.date.fromisoformat(d['date'])
    if not isinstance(d.get('text'), list) or not 1 <= len(d['text']) <= 6 or not all(isinstance(p, str) and p.strip() for p in d['text']): raise ValueError('"text" must be a list of one to six paragraphs')
    for x in d.get('sources', []):
        if not isinstance(x, dict) or not x.get('label') or not str(x.get('url', '')).startswith('https://'): raise ValueError('each source needs a label and an https url')


def check_chart(c):
    if c.get('type') not in ('bar', 'column', 'line'): raise ValueError('chart type must be bar, column or line')
    if not c.get('title') or not c.get('source'): raise ValueError('the chart needs a title and a source')
    m = len(c.get('series', [])) if c['type'] == 'line' else 1
    rows = c.get('rows')
    if not isinstance(rows, list) or len(rows) < 2 or (c['type'] == 'line' and not 1 <= m <= 3): raise ValueError('the chart needs at least two rows (and one to three series for a line)')
    for r in rows:
        if not isinstance(r, list) or len(r) < 1 + m or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in r[1:1 + m]): raise ValueError(f'bad chart row: {r}')


def shape(c):
    """The chart of a site.json or of a project, in the short form that the drawing code uses."""
    m = len(c['series']) if c['type'] == 'line' else 1
    rows = [[str(r[0]), *r[1:1 + m]] + ([1 if len(r) > 2 and r[2] else 0] if c['type'] != 'line' else []) for r in c['rows']]
    neg = any(x < 0 for r in rows for x in r[1:1 + m])
    return dict(t=c['type'], u=c.get('unit', ''), d=int(c.get('decimals', 1)), plus=bool(c.get('show_plus') or neg), title=c['title'], src=c.get('source', ''), v=rows, names=c.get('series', ['Value']), ticks=c.get('ticks', []), zero=bool(c.get('from_zero')))


def curly(s): return re.sub(r"(?<=\w)'", '’', s)


def check_file(path):
    d = json.load(open(path, encoding='utf-8')); check(d)
    if d.get('chart') is not None: check_chart(d['chart'])
    if d.get('publish_after'): dt.datetime.fromisoformat(d['publish_after'])
    return f'OK: {BASE}/{d["slug"]}/'


def table_rows(repo):
    """README table of event-window: folder -> (date, title, result)."""
    out = {}
    for ln in open(os.path.join(repo, 'README.md'), encoding='utf-8'):
        m = re.match(r'\|\s*\d+\s*\|\s*([^|]+?)\s*\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|\s*(.+?)\s*\|\s*$', ln)
        if m: out[m[3].strip('/')] = (m[1], m[2], m[4])
    return out


def load(repo):
    items, pending, seen, table = [], [], set(), table_rows(repo)
    posts = os.path.join(repo, 'posts')
    names = sorted(x for x in os.listdir(repo) if re.match(r'\d+-', x)) + sorted('posts/' + x for x in (os.listdir(posts) if os.path.isdir(posts) else []))
    for f in (x for x in names if os.path.isdir(os.path.join(repo, x))):
        d, p = None, os.path.join(repo, f, 'site.json')
        if os.path.exists(p):
            try:
                d = json.load(open(p, encoding='utf-8')); check(d)
            except Exception as e:
                warn(f'{f}/site.json not used: {e}'); d = None
        if d is None and f in table:
            when, title, res = table[f]
            try: day = dt.datetime.strptime(when, '%d %b %Y').date().isoformat()
            except ValueError: warn(f'{f}: date "{when}" not understood'); continue
            n = re.search(r'[−+-]?\d[\d.,]*\s?(?:%|pp|bp|bn)', res)
            d = dict(slug=re.sub(r'^\d+-', '', f), date=day, theme='Markets', title=title, number=(n[0] if n else day[:4]).strip(), number_label='main result', text=[res + '.'], limits='Read the method and the caveats in the repository before using this figure.')
            warn(f'{f}: page built from the README table')
        if d is None: warn(f'{f}: skipped, no usable site.json and no README row'); continue
        if d.get('publish_after'):
            try:
                due = dt.datetime.fromisoformat(d['publish_after']); due = due if due.tzinfo else due.replace(tzinfo=dt.timezone.utc)
                if due > NOW: pending.append(due.astimezone(dt.timezone.utc).isoformat()); continue
            except ValueError: warn(f'{f}: publish_after not understood, published now')
        if d['slug'] in seen: warn(f'{f}: slug {d["slug"]} already used'); d['slug'] = f.split('/')[-1]
        seen.add(d['slug'])
        c = d.get('chart')
        try:
            if c is not None: check_chart(c)
        except Exception as e:
            warn(f'{f}: chart not used: {e}'); c = None
        if c: c = shape(c)
        for k in ('title', 'number_label', 'limits'): d[k] = curly(d[k])
        d['text'] = [curly(x) for x in d['text']]
        py = sorted(x for x in os.listdir(os.path.join(repo, f)) if x.endswith('.py'))
        items.append(dict(d, folder=f, c=c, py=py[0] if py else None, study=bool(d.get('event_study', py and py[0].startswith('event_study'))), day=dt.date.fromisoformat(d['date'])))
    items.sort(key=lambda a: (a['day'], a['folder']))
    return items, pending


# ---------------------------------------------------------------- drawing

def fm(v, c): return ('−' if v < 0 else '+' if c['plus'] and v > 0 else '') + f"{abs(v):,.{c['d']}f}" + c['u']
def big(n, extra=''):
    """Key figure sized so that it always fills its column without overflowing."""
    w = sum({'.': .33, ',': .33, ' ': .26, '%': 1.04, 'm': 1, 'w': .95, 'i': .33, 'l': .33}.get(c, .71) for c in n)
    return f'<div class="fit"><b class="num" style="--w:{w:.2f}{extra}">{esc(n)}</b></div>'


def long_date(d): return f'{d.day} {d:%B %Y}'


def bars(c):
    v = c['v']; lo = min(0, *[r[1] for r in v]); hi = max(0, *[r[1] for r in v]); R = (hi - lo) or 1; z = -lo / R * 100
    o = f'<div class="hb" style="--z:{z:.2f}%">'
    for n, x, h in v:
        w = abs(x) / R * 100; k = 'h' if h else ''
        o += f'<div><span class="{k}">{esc(n)}</span><i class="{k}"><u class="{"neg" if x < 0 else ""}" style="left:{(z - w if x < 0 else z):.2f}%;width:{w:.2f}%"></u></i><em class="{k}">{fm(x, c)}</em></div>'
    return o + '</div>'


def chart(a, h):
    c = a['c']
    return bars(c) if c['t'] == 'bar' else f'<svg class="ch" data-c="{a["slug"]}" height="{h}" role="img" aria-label="{esc(c["title"])}. The values are in the table on the page of the analysis."></svg>'


def mini(c, W=120, H=44, cls='mini'):
    """Small static picture of the chart, drawn at build time."""
    if not c: return '<span></span>'
    v = c['v']; o = ''
    if c['t'] == 'line':
        step = max(1, len(v) // 90); p = v[::step] + ([v[-1]] if (len(v) - 1) % step else [])
        allv = [x for r in p for x in r[1:]]; lo, hi = (0 if c['zero'] else min(allv)), max(allv)
        for j in range(len(c['names']) - 1, -1, -1):
            pts = ' '.join(f'{i / (len(p) - 1) * W:.1f} {2 + (hi - r[j + 1]) / ((hi - lo) or 1) * (H - 4):.1f}' for i, r in enumerate(p))
            o += f'<path class="{"h" if j == 0 else ""}" d="M{pts}"/>'
    else:
        lo, hi = min(0, *[r[1] for r in v]), max(0, *[r[1] for r in v]); y = lambda x: 2 + (hi - x) / ((hi - lo) or 1) * (H - 4); bw = W / len(v)
        for i, r in enumerate(v): o += f'<rect class="{"h" if r[2] else ""}" x="{i * bw + bw * .12:.1f}" y="{y(max(0, r[1])):.1f}" width="{bw * .76:.1f}" height="{max(1, abs(y(r[1]) - y(0))):.1f}"/>'
    return f'<svg class="{cls}" viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true">{o}</svg>'


def js_chart(a):
    c = a['c']; return dict(t=c['t'], u=c['u'], d=c['d'], plus=c['plus'], v=c['v'], names=c['names'], ticks=c['ticks'], zero=c['zero'])


# ---------------------------------------------------------------- page parts

# proves to Google Search Console who owns the site; it has to stay on the home page
# ICO for old browsers and for whoever asks for /favicon.ico, SVG for the others, PNG for Google and for iPhones
ICONS = '<link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="icon" href="/icon-96.png" type="image/png" sizes="96x96"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">'
GOOGLE = '<meta name="google-site-verification" content="sBQ1FaKFHsHUoNg5wvUxeBAov8LBw9Ugm9u77xUTxRY">'

def head(title, desc, path, kind='website', image='home', extra='', lang='en', alt=()):
    u = BASE + path; full = title if 'Davide Pellegrino' in title else f'{title} | Davide Pellegrino'
    person = {'@type': 'Person', 'name': 'Davide Pellegrino', 'url': BASE + '/', 'image': BASE + '/davide-pellegrino.jpg', 'jobTitle': 'M2 Financial Economics student', 'affiliation': {'@type': 'CollegeOrUniversity', 'name': 'Université Paris 1 Panthéon-Sorbonne'}, 'alumniOf': {'@type': 'CollegeOrUniversity', 'name': 'University of Bologna'}, 'knowsAbout': ['Market risk', 'Credit risk', 'Event studies', 'Value-at-Risk', 'Financial econometrics'], 'knowsLanguage': ['it', 'en', 'fr'], 'sameAs': [LINKEDIN, CODE]}
    ld = {'@context': 'https://schema.org', '@type': 'ProfilePage', 'url': u, 'mainEntity': person} if kind == 'profile' else {'@context': 'https://schema.org', **person} if kind == 'website' else {'@context': 'https://schema.org', '@type': 'Article', 'headline': title, 'description': desc, 'url': u, 'image': f'{BASE}/og/{image}.png', 'datePublished': extra, 'author': person}
    return f'''<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#1238d6">
{GOOGLE if path == "/" else ""}<link rel="canonical" href="{u}">{"".join(f"""<link rel="alternate" hreflang="{k}" href="{BASE}{v}">""" for k, v in alt)}
<meta property="og:type" content="{"website" if kind == "website" else "article" if kind == "article" else "profile"}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{u}"><meta property="og:site_name" content="Davide Pellegrino"><meta property="og:image" content="{BASE}/og/{image}.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="/archivo.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/site.css">
{ICONS}
<link rel="alternate" type="application/atom+xml" title="Event Window" href="/feed.xml">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body><a class="skip" href="#main">{"Aller au contenu" if lang == "fr" else "Skip to the content"}</a>
'''


MENU = (('/#analyses', 'Analyses'), ('/#projects', 'Projects'), ('/#about', 'About'), ('/cv/', 'CV'), ('/method/', 'Method'))
MENU_FR = (('/#analyses', 'Analyses'), ('/#projects', 'Projets'), ('/#about', 'À propos'), ('/cv/fr/', 'CV'), ('/method/', 'Méthode'))


def top(here='', menu=MENU):
    """The name leads to the home page. On the home page itself it leads to the profile, or the click would change nothing."""
    links = ''.join(f'<a href="{u}"{" aria-current=page" if u == here else ""}>{t}</a>' for u, t in menu)
    return f'''<header class="blue top"><div class="wrap"><nav aria-label="Main"><a class="me" href="{"/#about" if here == "/" else "/"}">Davide Pellegrino</a>{links}<a class="out-link" href="{CODE}">GitHub</a><a class="out-link" href="{LINKEDIN}">LinkedIn</a></nav></div></header>
'''


FOOT = dict(
    en=('Available from June 2027', 'I am looking for an internship of up to six months or a first role in financial markets, risk and investments. I am an EU citizen, based in Paris. LinkedIn is the fastest way to reach me.', 'Message me on LinkedIn', 'Descriptive analysis of past prices, not investment advice.', 'Feed'),
    fr=('Disponible à partir de juin 2027', 'Je cherche un stage de six mois maximum ou un premier poste en marchés financiers, risques et investissements. Je suis citoyen de l’UE et je vis à Paris. LinkedIn est le moyen le plus rapide de me joindre.', 'Écrivez-moi sur LinkedIn', 'Analyse descriptive de prix passés, pas un conseil en investissement.', 'Flux'))


def foot(charts=(), script='', cv=True, lang='en'):
    data = json.dumps({a['slug']: js_chart(a) for a in charts if a['c'] and a['c']['t'] != 'bar'}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    t = FOOT[lang]
    return f'''
<footer class="blue band" id="contact"><div class="wrap"><div class="g"><h2>{t[0]}</h2><div><p>{t[1]}</p><p class="go"><a class="btn" href="{LINKEDIN}">{t[2]}</a>{"<a href=/cv/>Read my CV</a>" if cv else ""}</p></div></div>
<div class="fine"><span>{t[3]}</span><a href="{LINKEDIN}">LinkedIn</a><a href="{CODE}">GitHub</a><a href="/feed/">{t[4]}</a></div></div></footer>
<div id="tip" hidden></div>
<script>const C={data};{script}</script>
<script src="/site.js"></script>
</body></html>
'''


# ---------------------------------------------------------------- pages

def lab(repo):
    """Daily abnormal returns of BNB around the Binance hack, for the draggable window."""
    R = list(csv.DictReader(open(os.path.join(repo, '01-binance-hack/results/abnormal_returns.csv'))))
    z = next(r for r in R if int(r['day']) == 0); sigma = float(z['ar']) / float(z['t_ar'])
    days = [dict(d=f"{int(r['date'][8:])} {dt.date.fromisoformat(r['date']):%b}", day=int(r['day']), ar=round(float(r['ar']), 6)) for r in R]
    e = next(i for i, d in enumerate(days) if d['day'] == 0)
    return dict(days=days, sigma=round(sigma, 6)), e, len(days) - 1


def home(A, repo):
    last = A[-1]; L, e, n = lab(repo); themes = ['All'] + sorted({a['theme'] for a in A})
    pre = [('Day of the hack', e, e), ('First two days', e, e + 1), ('The week after', e, min(n, e + 7)), ('Ten days before', 0, e - 1)]
    rows = ''.join(f'<a class="row" href="/{a["slug"]}/" data-k="{esc(a["theme"])}" data-s="{esc(" ".join([a["title"], a["theme"], a["number"], a["number_label"], long_date(a["day"])]).lower())}">{mini(a["c"])}<div class="t"><h3{"" if a is last else f""" style="view-transition-name:t-{a["slug"]}" """}>{esc(a["title"])}</h3><span>{long_date(a["day"])}, {esc(a["theme"].lower() if a["theme"] != "IPOs" else "IPOs")}</span></div><b class="num">{esc(a["number"])}</b></a>' for a in reversed(A))
    proj = ''.join(f'<article><div class="num">{esc(p["card_number"])}</div><h3><a href="/{p["slug"]}/">{esc(p["name"])}</a></h3><p>{esc(p["card"])}</p><figure><p class="cap" style="font-size:15.5px;margin-bottom:12px">{esc(p["card_chart"]["title"])}</p>{bars(shape(p["card_chart"]))}</figure><p class="two"><a href="/{p["slug"]}/">Read the project</a><a href="{CODE}/{p["repo"]}">Code</a></p></article>' for p in PROJECTS)
    lead = last['text'][1] if len(last['text']) > 2 and len(last['text'][0]) < 90 else last['text'][0]
    return head('Davide Pellegrino, financial economics', 'M2 Financial Economics student at Paris 1 Panthéon-Sorbonne. Every week I take one market event, measure it with real data and publish the result with the code.', '/') + top('/') + f'''<main id="main">
<section class="blue hero"><div class="wrap"><div class="say"><h1>I measure how markets react to events</h1><div><p>I am finishing an M2 in Financial Economics at Université Paris 1 Panthéon-Sorbonne. Every week I take one market event, measure it with real data and publish the result with the code.</p><p>Available from June 2027 for an internship or a first role in financial markets, risk and investments.</p><div class="go"><a class="btn" href="{LINKEDIN}">Message me on LinkedIn</a><a href="/cv/">Read my CV</a></div></div></div>
<div class="lab"><div class="read"><h2>Drag the window over the Binance hack</h2><p>About $6.3bn left the exchange on 29 October 2026. The bars show how much BNB, its own token, moved each day beyond what Bitcoin explains.</p><output class="num" id="car">−5.3%</output><p class="out" id="lab-say" aria-live="polite">Move of BNB that Bitcoin does not explain, on 29 Oct. <b>Statistically significant</b> (t = −3.75).</p></div>
<div><svg class="ch" id="lab" height="340" role="group" aria-label="Daily abnormal return of BNB from 19 October to 5 November 2026, with an adjustable event window"></svg><div class="pre" id="pre" role="group" aria-label="Ready-made windows">{''.join(f'<button type="button" class="chip" data-a="{a}" data-z="{z}" aria-pressed="{str(a == e and z == e).lower()}">{t}</button>' for t, a, z in pre)}</div></div></div></div></section>

<section class="band"><div class="wrap latest"><div><h2>Latest analysis</h2>{big(last["number"])}<h3 style="view-transition-name:t-{last["slug"]}"><a href="/{last["slug"]}/">{esc(last["title"])}</a></h3><p class="meta">{long_date(last["day"])}, {esc(last["number_label"])}</p><p>{esc(lead)}</p><p><a href="/{last["slug"]}/">Read the analysis</a></p></div>{f'<figure><p class="cap">{esc(last["c"]["title"])}</p>{chart(last, 360)}<figcaption>Source: {esc(last["c"]["src"])}. Own calculations.</figcaption></figure>' if last["c"] else ''}</div></section>

<section class="band" id="analyses" style="padding-top:0"><div class="wrap"><h2>All {len(A)} analyses</h2><div class="tools" hidden><div class="pre" style="margin:0" id="themes" role="group" aria-label="Filter by theme">{''.join(f'<button type="button" class="chip" aria-pressed="{str(t == "All").lower()}">{esc(t)}</button>' for t in themes)}</div><input id="q" type="search" placeholder="Search, for example SoftBank" aria-label="Search the analyses"></div><div>{rows}</div><p class="none" id="none" hidden>No analysis matches. Try another word or theme.</p><button type="button" class="chip more" id="more" hidden>Show all {len(A)} analyses</button></div></section>

<section class="band" id="projects" style="padding-top:0"><div class="wrap"><h2>Research projects</h2><div class="proj">{proj}</div></div></section>

<section class="band" id="about" style="padding-top:0"><div class="wrap"><h2>About</h2><div class="who"><img src="/davide-pellegrino.jpg" width="640" height="640" loading="lazy" decoding="async" alt="Portrait of Davide Pellegrino"><p>I am an Italian student of financial economics, based in Paris. Outside work I like golf, Formula 1 and classical music, and I hold conservatory diplomas in cello and piano.</p></div><div class="ab">
<div><h3>Education</h3><dl><dt>M2 Financial Economics</dt><dd>Université Paris 1 Panthéon-Sorbonne, 2026 to 2027</dd><dt>M1 Economics</dt><dd>Université Paris 1 Panthéon-Sorbonne, 2025 to 2026. Thesis supervised by Prof. Olena Havrylchyk</dd><dt>BSc Economics and Management</dt><dd>University of Bologna, 2025, with a semester in Brussels</dd></dl></div>
<div><h3>Working with people</h3><dl><dt>Flood volunteer network, Forlì, 2023</dt><dd>I founded it when the floods hit and led about 1,700 volunteers in two WhatsApp groups. The local Red Cross then opened its official Telegram group with them</dd><dt>Student spokesperson, Bologna</dt><dd>I spoke for about 1,200 students with professors and course management</dd><dt>World Bank Group Youth Summit 2025</dt><dd>One of 50 delegates selected worldwide</dd></dl></div>
<div><h3>Skills</h3><dl><dt>Methods</dt><dd>Event studies, VaR and Expected Shortfall, backtesting, GARCH, difference-in-differences, credit scoring</dd><dt>Tools</dt><dd>Python, R, Stata, SQL, Excel with VBA, Power BI, Bloomberg Terminal</dd><dt>Languages</dt><dd>Italian (native), English (C2), French (B1)</dd><dt>Certificates</dt><dd>Bloomberg Market Concepts, Bloomberg ESG</dd></dl></div>
</div><p style="margin-top:36px"><a href="/cv/">Read my full CV</a></p></div></section>
</main>''' + foot([last], 'const LAB=' + json.dumps({**L, 'from': e, 'to': e}, separators=(',', ':')))


def figure(a, h=420, table=True):
    """Chart with its title, its source and, where the picture needs one, a table of the numbers."""
    c = a['c']
    rows = ''.join('<tr><td>' + esc(r[0]) + '</td>' + (''.join(f'<td data-v="{x}">{fm(x, c)}</td>' for x in r[1:]) if c['t'] == 'line' else f'<td data-v="{r[1]}">{fm(r[1], c)}</td>') + '</tr>' for r in c['v'])
    dated = c['t'] == 'line' and re.search('[0-9]', c['v'][0][0]) and ' ' in c['v'][0][0]
    numbers = f'<details><summary>Show the numbers</summary><div class="tw"><table><thead><tr><th>{"Date" if dated else "Item"}</th>{"".join(f"<th>{esc(n)}</th>" for n in c["names"])}</tr></thead><tbody>{rows}</tbody></table></div></details>' if table else ''
    return f'<figure><p class="cap">{esc(c["title"])}</p>{chart(a, h)}<figcaption>Source: {esc(c["src"])}.{"" if c["src"].startswith("Own ") else " Own calculations."}</figcaption>{numbers}</figure>'


def code_box(run): return f'<div class="code"><pre id="run">{esc(run)}</pre><button type="button" class="chip" data-copy="run">Copy</button></div>' if run else ''


def article(A, i):
    a = A[i]; c = a['c']; p = A[i - 1] if i else None; q = A[i + 1] if i + 1 < len(A) else None
    fig = figure(a) if c else ''
    run = f'git clone {CODE}/event-window\ncd event-window/{a["folder"]}\npip install -r ../requirements.txt\npython {a["py"]}' if a['py'] else ''
    nav = lambda x, l: f'<a href="/{x["slug"]}/"><small>{l}</small>{esc(x["title"])}</a>' if x else '<span></span>'
    desc = a['text'][0] if len(a['text'][0]) <= 200 else a['text'][0][:197].rsplit(' ', 1)[0] + '…'
    return head(a['title'], desc, f'/{a["slug"]}/', 'article', a['slug'], a['date']) + top() + f'''<main id="main"><header class="blue head"><div class="wrap"><a class="back" href="/#analyses">All analyses</a><div class="g"><h1 style="view-transition-name:t-{a["slug"]}">{esc(a["title"])}</h1><div>{big(a["number"])}<p>{esc(a["number_label"])}</p></div></div></div></header>
<div class="band art"><div class="wrap">{fig}
<div class="body"><div class="txt">{''.join(f'<p>{esc(x)}</p>' for x in a['text'])}<p class="lim"><b>What this does not show.</b> {esc(a['limits'])}</p><p class="meta" style="margin-top:24px"><time datetime="{a["date"]}">{long_date(a["day"])}</time>, by Davide Pellegrino</p></div>
<aside class="side"><h2>{'Check the result' if a['py'] else 'Sources'}</h2>{code_box(run)}<ul>{f'<li><a href="{CODE}/event-window/tree/main/{a["folder"]}">Code, data and method on GitHub</a></li>' if a['py'] else ''}{f'<li><button type="button" data-csv="{a["slug"]}">Download the chart data (CSV)</button></li>' if c else ''}{'<li><a href="/method/">How an event study works</a></li>' if a['study'] else ''}{''.join(f'<li><a href="{esc(x["url"])}">{esc(x["label"])}</a></li>' for x in a.get('sources', []))}</ul></aside></div>
<nav class="pn" aria-label="More analyses">{nav(p, 'Previous')}{nav(q, 'Next')}</nav></div></div></main>''' + foot([a])


def method():
    mi = lambda s: f'<mi>{s}</mi>'; sub = lambda x, y: f'<msub>{x}<mrow>{y}</mrow></msub>'
    M = lambda s: f'<div class="eq"><math><mstyle displaystyle="true">{s}</mstyle></math></div>'
    return head('How an event study works', 'The method behind my event studies: a market model estimated before the event, the abnormal return, the t-statistic, and what the result cannot show.', '/method/') + top('/method/') + f'''<main id="main"><header class="blue head"><div class="wrap"><a class="back" href="/">Home</a><div class="g"><h1>How an event study works</h1><p style="color:#fff">A price moves for many reasons at once. An event study separates the part that the whole market explains from the part that belongs to the event.</p></div></div></header>
<div class="band art"><div class="wrap"><div class="tl" role="img" aria-label="Timeline: 180 trading days of estimation, a gap of about 20 days, then the event window"><div><b>Estimation window</b><span>180 trading days, from day −200 to day −20</span></div><div class="gap"><b>Gap</b><span>20 days left out</span></div><div class="ev"><b>Event window</b><span>day 0 and the days around it</span></div></div>
<section class="met"><h2>Learn the normal relationship</h2><div><p>On the estimation window I fit a market model: how much the asset usually moves when its benchmark moves. The gap before the event keeps early leaks out of the estimate.</p>{M(sub(mi("R"), "<mi>i</mi><mi>t</mi>") + "<mo>=</mo>" + mi("α") + "<mo>+</mo>" + mi("β") + sub(mi("R"), "<mi>m</mi><mi>t</mi>") + "<mo>+</mo>" + sub(mi("ε"), "<mi>t</mi>"))}</div></section>
<section class="met"><h2>Subtract it on the day of the event</h2><div><p>The abnormal return is what remains once the expected move is taken away. Adding it up over several days gives the cumulative abnormal return, the figure in large type on the event study pages.</p>{M(sub(mi("AR"), "<mi>t</mi>") + "<mo>=</mo>" + sub(mi("R"), "<mi>i</mi><mi>t</mi>") + "<mo>−</mo><mo>(</mo>" + mi("α") + "<mo>+</mo>" + mi("β") + sub(mi("R"), "<mi>m</mi><mi>t</mi>") + "<mo>)</mo><mo>,</mo><mspace width='1em'/>" + mi("CAR") + "<mo>=</mo><mo>∑</mo>" + sub(mi("AR"), "<mi>t</mi>"))}</div></section>
<section class="met"><h2>Ask whether it could be noise</h2><div><p>The t-statistic compares the result with the usual daily noise of the asset, over a window of L days. Beyond about 1.96 in either direction, a move this large would be rare without an event.</p>{M("<mi>t</mi><mo>=</mo><mfrac><mi>CAR</mi><mrow>" + sub(mi("σ"), "<mi>ε</mi>") + "<msqrt><mi>L</mi></msqrt></mrow></mfrac>")}<p>On the home page you can drag the window over the Binance hack and watch this number change.</p></div></section>
<section class="met"><h2>Know what it cannot show</h2><div><p>A window contains every piece of news of those days, so the result is a reaction, not proof of a cause. If the event also moved the benchmark, the estimate is usually too small. One event is one observation.</p><p>Some analyses need another tool. New listings have no past, so they are compared directly with the market. Slow effects use a monthly regression. Drawdowns and clusters are counted, not estimated. Each repository folder says which method was used.</p></div></section>
<section class="met"><h2>Where it comes from</h2><div><p>MacKinlay, A. C. (1997). Event Studies in Economics and Finance. Journal of Economic Literature 35(1), 13–39. I used the same set-up in my <a href="/sanctions-privacy-coins/">M1 thesis on sanctions and privacy coins</a>.</p></div></section></div></div></main>''' + foot()


def feed_page(A):
    """Where the Feed link goes. The file itself, feed.xml, is for news readers: a browser shows it as code."""
    rows = ''.join(f'<a class="row" href="/{a["slug"]}/">{mini(a["c"])}<div class="t"><h3>{esc(a["title"])}</h3><span>{long_date(a["day"])}</span></div><b class="num">{esc(a["number"])}</b></a>' for a in reversed(A[-20:]))
    return head('Follow the analyses in a news reader', 'The feed of this site: copy its address into a news reader and each new analysis appears there on its own.', '/feed/') + top() + f'''<main id="main"><header class="blue head"><div class="wrap"><a class="back" href="/">Home</a><div class="g"><h1>Follow the analyses in a news reader</h1><p style="color:#fff">A news reader checks this site for you and shows each new analysis when it comes out. There is no form to fill in and I do not see who follows.</p></div></div></header>
<div class="band art"><div class="wrap"><section class="met"><h2>Add this address to your reader</h2><div><p>Copy it, then paste it where your reader asks for a new feed. It works in Feedly, Inoreader, NetNewsWire and any other reader that accepts Atom feeds.</p><div class="code"><pre id="feed-url" style="white-space:pre-wrap;overflow-wrap:anywhere">{BASE}/feed.xml</pre><button type="button" class="chip" data-copy="feed-url">Copy</button></div></div></section>
<section style="margin-top:clamp(20px,3vw,40px)"><h2 class="sub" style="margin-bottom:18px">In the feed now</h2><div>{rows}</div></section></div></div></main>''' + foot()


def explorer(p):
    """Every breach of five VaR models. The data are in backtest.json, written by backtest_data.py."""
    m = [x['n'] for x in json.load(open(os.path.join(HERE, 'src', 'backtest.json'), encoding='utf-8'))['models']]
    chips = lambda i, l, xs: f'<div class="pre" id="{i}" role="group" aria-label="{l}">' + ''.join(f'<button type="button" class="chip" data-k="{k}" aria-pressed="{str(j == 0).lower()}">{t}</button>' for j, (k, t) in enumerate(xs)) + '</div>'
    return f'''<section class="xp"><div class="read"><h2>See every breach</h2><p>Each bar is one day of profit or loss. The line is the loss that the model says should be exceeded one day in a hundred. Choose a model and a period.</p><output class="num" id="bt-n">44</output><p class="out" id="bt-say" aria-live="polite">days beyond the 99% VaR of the normal model, where 20 are expected.</p></div>
<div>{chips('bt-m', 'Model', list(enumerate(m)))}<svg class="ch" id="bt" height="380" role="img" aria-label="Daily result of the portfolio from November 2018 to October 2026, with the 99% VaR forecast of the chosen model. Days with a loss beyond the forecast are marked."></svg>{chips('bt-p', 'Period', (('', 'All eight years'), ('2020', '2020, COVID'), ('2022', '2022, rate shock'), ('2025', '2025, tariffs')))}<p class="src">Source: Yahoo Finance adjusted closes, 29 November 2018 to 30 October 2026. Own forecasts.</p></div></section>''', ''


def cutoff(p):
    """Refuse the riskiest tenths of the loans and see what that costs. Observed default rates of the test loans."""
    rows = ''.join(f'<tr><td>{i + 1}</td><td>{a:.1f}%</td><td>{b:.1f}%</td></tr>' for i, (a, b) in enumerate(p['cutoff']))
    return f'''<section class="xp"><div class="read"><h2>Choose where to say no</h2><p>The 61,503 test loans are sorted by predicted risk and split into tenths. Move the slider to refuse the riskiest ones.</p><output class="num" id="cut-n" for="cut">36%</output><p class="out" id="cut-say" aria-live="polite">of all defaults avoided by refusing the riskiest 10% of loans.</p></div>
<div><p class="cap">Share of loans that defaulted, by tenth of predicted risk</p><svg class="ch" id="cut-c" height="300" role="img" aria-label="Observed default rate of each tenth of the loans, from the riskiest to the safest. The values are in the table below."></svg><label class="range"><span>Loans refused</span><input type="range" id="cut" min="0" max="9" step="1" value="1" aria-valuetext="Riskiest 10%"></label><p class="src">Source: Home Credit Default Risk data. Own calculations.</p><details><summary>Show the numbers</summary><div class="tw"><table><thead><tr><th>Tenth, riskiest first</th><th>Defaulted</th><th>Share of all defaults, cumulative</th></tr></thead><tbody>{rows}</tbody></table></div></details></div></section>''', 'const CUT=' + json.dumps(p['cutoff'], separators=(',', ':')) + ';'


TOOLS = dict(explorer=explorer, cutoff=cutoff)


def project(k):
    """One page for each research project: a short section and a chart for each finding."""
    p = PROJECTS[k]; draw = []; body, script = TOOLS[p['tool']](p) if p.get('tool') else ('', '')
    for i, x in enumerate(p['sections']):
        t = ''.join(f'<p>{esc(q)}</p>' for q in x['text'])
        if x.get('chart'):
            check_chart(x['chart']); a = dict(slug=f'{p["slug"]}-{i}', c=shape(x['chart'])); draw.append(a)
            body += f'<section><div><h2>{esc(x["h"])}</h2>{t}</div>{figure(a, 330, a['c']['t'] != 'bar')}</section>'
        else: body += f'<section><h2>{esc(x["h"])}</h2><div>{t}</div></section>'
    others = [q for q in PROJECTS if q is not p]
    facts = ''.join(f'<dt>{esc(a)}</dt><dd>{esc(b)}</dd>' for a, b in p['facts'])
    return head(p['title'], p['desc'], f'/{p["slug"]}/', 'article', p['slug'], p['date']) + top() + f'''<main id="main"><header class="blue head"><div class="wrap"><a class="back" href="/#projects">All projects</a><div class="g"><h1>{esc(p["title"])}</h1><div>{big(p["number"])}<p>{esc(p["number_label"])}</p></div></div></div></header>
<div class="band art"><div class="wrap"><div class="pj">{body}</div>
<div class="body"><div class="txt"><p><b>What this does not show.</b> {esc(p["limits"])}</p><dl class="facts">{facts}</dl></div>
<aside class="side"><h2>Check the result</h2>{code_box(p["run"])}<ul><li><a href="{CODE}/{p["repo"]}">Code, tests and every table on GitHub</a></li></ul></aside></div>
<nav class="pn" aria-label="Other projects">{''.join(f'<a href="/{q["slug"]}/"><small>{esc(q["name"])}</small>{esc(q["title"])}</a>' for q in others)}</nav></div></div></main>''' + foot(draw, script)


CV = dict(
    en=dict(file='cv.json', path='/cv/', pdf='Davide_Pellegrino_CV.pdf', title='CV of Davide Pellegrino', home='Home', get='Download the PDF', other='Version française', menu=MENU),
    fr=dict(file='cv.fr.json', path='/cv/fr/', pdf='Davide_Pellegrino_CV_FR.pdf', title='CV de Davide Pellegrino', home='Accueil', get='Télécharger le PDF', other='English version', menu=MENU_FR))


def cv(lang):
    """The CV as a page and as a one-page A4 PDF, which pictures.py prints. No phone number and no email address: both are public."""
    t = CV[lang]; other = CV['fr' if lang == 'en' else 'en']; d = json.load(open(os.path.join(HERE, t['file']), encoding='utf-8'))
    def item(x):
        h = f'<a href="{esc(x["url"])}">{esc(x["title"])}</a>' if x.get('url') else esc(x['title'])
        return f'<div class="it"><div class="when">{esc(x.get("when", ""))}</div><div><h3>{h}</h3>{f"""<p class="meta">{esc(x["place"])}</p>""" if x.get("place") else ""}{"<ul>" + "".join(f"<li>{esc(q)}</li>" for q in x["points"]) + "</ul>" if x.get("points") else ""}</div></div>'
    secs = ''.join(f'<section><h2>{esc(x["h"])}</h2><div>{"".join(map(item, x["items"]))}</div></section>' for x in d['sections'])
    alt = [('en', CV['en']['path']), ('fr', CV['fr']['path']), ('x-default', CV['en']['path'])]
    return head(t['title'], d['desc'], t['path'], 'profile', 'cv', lang=lang, alt=alt) + top(t['path'], t['menu']) + f'''<main id="main"><header class="blue head"><div class="wrap"><a class="back" href="/">{t["home"]}</a><div class="g"><h1>Davide Pellegrino</h1><div><p style="color:#fff">{esc(d["profile"])}</p><p class="line">{esc(d["line"])}</p><p class="line paper"><a href="{LINKEDIN}">linkedin.com/in/pellegrino-davide</a> &nbsp; <a href="{BASE}/">davide-pellegrino.github.io</a></p><p class="go"><a class="btn" href="{CV['en']['path']}{t["pdf"]}" download>{t["get"]}</a><a href="{LINKEDIN}">LinkedIn</a><a href="{other["path"]}" lang="{'fr' if lang == 'en' else 'en'}">{t["other"]}</a></p></div></div></div></header>
<div class="band art"><div class="wrap cv">{secs}</div></div></main>''' + foot(cv=False, lang=lang)


OG = '''<!DOCTYPE html><meta charset="utf-8"><style>@font-face{{font-family:Archivo;src:url(file://{font});font-weight:400 800;font-stretch:100% 125%}}
body{{margin:0;width:1200px;height:630px;background:#1238d6;color:#fff;font:500 30px Archivo,Arial;overflow:hidden;position:relative}}
h1{{position:absolute;left:64px;top:56px;margin:0;width:1000px;font-weight:760;font-stretch:118%;font-size:{size}px;line-height:1.04;letter-spacing:-.025em;text-wrap:balance}}
b{{position:absolute;left:64px;bottom:104px;font-weight:760;font-stretch:118%;font-size:{big}px;line-height:.9;letter-spacing:-.03em;white-space:nowrap}}p{{position:absolute;left:64px;bottom:44px;margin:0;font-size:27px}}p+p{{left:auto;right:64px;font-weight:650}}
svg{{position:absolute;right:64px;bottom:112px;width:{sw}px;height:200px;color:#ffffff70}}svg .h{{color:#fff}}svg rect{{fill:currentColor}}svg path{{fill:none;stroke:currentColor;stroke-width:5;vector-effect:non-scaling-stroke;stroke-linejoin:round}}</style>
<h1>{title}</h1>{pic}<b>{number}</b><p>{label}</p><p>Davide Pellegrino</p>'''


def og_pages(A, repo):
    font = os.path.join(HERE, 'src/archivo.woff2'); L, e, n = lab(repo)
    out = {a['slug']: OG.format(font=font, size=66 if len(a['title']) < 62 else 58, big=118 if len(a['number']) < 9 else 92, sw=470 if len(a['number']) < 9 else 400, title=esc(a['title']), pic=mini(a['c'], 470, 200, ''), number=esc(a['number']), label=esc(a['number_label'])) for a in A}
    for p in PROJECTS: out[p['slug']] = OG.format(font=font, size=66, big=118 if len(p['number']) < 9 else 92, sw=470, title=esc(p['title']), pic=mini(shape(p['card_chart']), 470, 200, ''), number=esc(p['number']), label=esc(p['number_label'] if len(p['number_label']) < 62 else p['name']))
    out['cv'] = OG.format(font=font, size=84, big=92, sw=1, title='Davide Pellegrino, CV', pic='', number='June 2027', label='Available for an internship or a first role in markets, risk and investments').replace('<p>Davide Pellegrino</p>', '')
    out['home'] = OG.format(font=font, size=84, big=1, sw=1072, title='I measure how markets react to events', pic=mini(dict(t='column', v=[['', d['ar'], int(d['day'] == 0)] for d in L['days']], names=['']), 1072, 200, '').replace('<svg', '<svg style="height:165px;bottom:98px"'), number='', label='M2 Financial Economics, Paris 1 Panthéon-Sorbonne')
    return out


# ---------------------------------------------------------------- build

def sha(p):
    try: return subprocess.run(['git', '-C', p, 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
    except Exception: return 'unknown'


def needed(repo):
    """True unless the live site was built from exactly these commits and nothing has come due since."""
    try: v = json.load(urllib.request.urlopen(urllib.request.Request(f'{BASE}/version.json?{int(NOW.timestamp())}', headers={'Cache-Control': 'no-cache'}), timeout=20))
    except Exception: return True
    due = any(dt.datetime.fromisoformat(x) <= NOW for x in v.get('pending', []))
    return due or v.get('analyses') != sha(repo) or v.get('site') != sha(HERE)


def announce(out):
    """Send the list of pages to IndexNow, which passes it to Bing and the other engines that take part (Google does not)."""
    urls = re.findall('<loc>([^<]+)</loc>', open(os.path.join(out, 'sitemap.xml'), encoding='utf-8').read())
    body = json.dumps(dict(host=BASE.split('//')[1], key=INDEXNOW, keyLocation=f'{BASE}/{INDEXNOW}.txt', urlList=urls)).encode()
    with urllib.request.urlopen(urllib.request.Request('https://api.indexnow.org/indexnow', body, {'Content-Type': 'application/json; charset=utf-8'}), timeout=20) as r: return f'{len(urls)} pages announced, answer {r.status}'


def build(repo, out):
    A, pending = load(repo)
    if not A: sys.exit('No analysis found: nothing was built.')
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    def W(p, s):
        p = os.path.join(out, p); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(s)
    for f in ('site.css', 'site.js', 'feed.css', 'archivo.woff2', 'backtest.json', 'favicon.svg', 'favicon.ico', 'icon-96.png', 'icon-192.png', 'icon-512.png', 'icon-maskable.png', 'apple-touch-icon.png', 'site.webmanifest', 'davide-pellegrino.jpg'): shutil.copy(os.path.join(HERE, 'src', f), out)
    shutil.copy(os.path.join(out, 'favicon.svg'), os.path.join(out, 'icon.svg'))  # a new address, because browsers keep the old picture of an old address
    W('index.html', home(A, repo)); W('method/index.html', method()); W('feed/index.html', feed_page(A)); W('cv/index.html', cv('en')); W('cv/fr/index.html', cv('fr'))
    for k, p in enumerate(PROJECTS): W(f'{p["slug"]}/index.html', project(k))
    for i, a in enumerate(A): W(f'{a["slug"]}/index.html', article(A, i))
    W('404.html', head('Page not found', 'This page does not exist.', '/').replace('<link rel="canonical"', '<meta name="robots" content="noindex"><link rel="canonical"') + top() + '<main id="main"><header class="blue head done"><div class="wrap"><h1>This page does not exist</h1><p style="margin-top:20px"><a class="btn" href="/">Go to the home page</a></p></div></header></main>' + foot())
    W('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')
    W('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + f'<url><loc>{BASE}/</loc><lastmod>{A[-1]["date"]}</lastmod></url>\n<url><loc>{BASE}/cv/</loc></url>\n<url><loc>{BASE}/cv/fr/</loc></url>\n<url><loc>{BASE}/method/</loc></url>\n' + ''.join(f'<url><loc>{BASE}/{p["slug"]}/</loc><lastmod>{p["date"]}</lastmod></url>\n' for p in PROJECTS) + ''.join(f'<url><loc>{BASE}/{a["slug"]}/</loc><lastmod>{a["date"]}</lastmod></url>\n' for a in reversed(A)) + '</urlset>\n')
    W('feed.xml', f'<?xml version="1.0" encoding="utf-8"?>\n<?xml-stylesheet type="text/css" href="/feed.css"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>Event Window, by Davide Pellegrino</title><link href="{BASE}/"/><link rel="self" href="{BASE}/feed.xml"/><id>{BASE}/</id><icon>{BASE}/icon-96.png</icon><updated>{A[-1]["date"]}T12:00:00Z</updated><author><name>Davide Pellegrino</name></author>\n' + ''.join(f'<entry><title>{esc(a["title"])}</title><link href="{BASE}/{a["slug"]}/"/><id>{BASE}/{a["slug"]}/</id><updated>{a["date"]}T12:00:00Z</updated><summary>{esc(" ".join(a["text"]))}</summary></entry>\n' for a in reversed(A[-20:])) + '</feed>\n')
    W(f'{INDEXNOW}.txt', INDEXNOW)
    W('version.json', json.dumps(dict(analyses=sha(repo), site=sha(HERE), pending=pending, count=len(A), latest=A[-1]['slug'])) + '\n')
    for k, v in og_pages(A, repo).items(): W(f'og/{k}.html', v)
    print(f'{len(A)} analyses, latest: {A[-1]["title"]}' + (f'; waiting: {len(pending)}' if pending else ''))


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        try: print(check_file(sys.argv[2])); sys.exit(0)
        except (ValueError, OSError) as e: sys.exit(f'NOT OK: {e}')
    if sys.argv[2] == '--announce': print(announce(sys.argv[1])); sys.exit(0)
    repo, arg = os.path.abspath(sys.argv[1]), sys.argv[2]
    print(str(needed(repo)).lower()) if arg == '--needed' else build(repo, arg)
