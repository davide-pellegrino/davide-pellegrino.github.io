"""Checks the built site before it is published. Any problem stops the deployment, so the old site stays up."""
import functools, glob, html, http.server, json, os, re, shutil, subprocess, sys, threading, xml.dom.minidom

out = os.path.abspath(sys.argv[1]); bad = []
pages = sorted(glob.glob(f'{out}/**/*.html', recursive=True))
for f in pages:
    s = open(f, encoding='utf-8').read(); name = os.path.relpath(f, out)
    if len(re.findall(r'<h1[ >]', s)) != 1: bad.append(f'{name}: needs exactly one h1')
    if not re.search(r'<title>[^<]{5,}</title>', s) or not re.search(r'name="description" content="[^"]{20,}"', s): bad.append(f'{name}: title or description missing')
    if re.search(r'<a [^>]*href="/feed\.xml"', s): bad.append(f'{name}: links to the feed file, which a browser shows as code; link to /feed/')
    ids = set(re.findall(r'\bid="([^"]+)"', s))
    for u in set(re.findall(r'(?:href|src)="(/[^"]*)"', s)):
        path, _, frag = html.unescape(u).partition('#'); t = os.path.join(out, path.strip('/')); t = os.path.join(t, 'index.html') if path.endswith('/') else t
        if not os.path.isfile(t): bad.append(f'{name}: {u} does not exist')
        elif frag and f'id="{frag}"' not in open(t, encoding='utf-8').read(): bad.append(f'{name}: {u} has no such section')
    data = json.loads(re.search(r'<script>const C=(\{.*?\});(?:const [A-Z]|</script>)', s, re.S)[1])
    for k in re.findall(r'data-c="([^"]+)"', s):
        if k not in data: bad.append(f'{name}: chart {k} has no data')
    og = re.search(r'property="og:image" content="https://[^/]+(/[^"]+)"', s)
    if not og or not os.path.isfile(out + og[1]): bad.append(f'{name}: link preview missing')
for x in ('sitemap.xml', 'feed.xml'): xml.dom.minidom.parse(f'{out}/{x}')

# open the home page, the newest analysis and the projects in Chrome and make sure the scripts really draw
chrome = next(filter(None, map(shutil.which, ('google-chrome', 'google-chrome-stable', 'chromium', 'chrome'))))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=out)); threading.Thread(target=server.serve_forever, daemon=True).start()
latest = json.load(open(f'{out}/version.json'))['latest']
projects = [f'/{p["slug"]}/' for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'projects.json'), encoding='utf-8'))]
for path in ('/', f'/{latest}/', *projects):
    dom = subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--window-size=1280,900', '--virtual-time-budget=4000', '--dump-dom', f'http://127.0.0.1:{server.server_port}{path}'], capture_output=True, text=True, timeout=90).stdout
    if re.search(r'<svg class="ch"[^>]*></svg>', dom): bad.append(f'{path}: a chart was not drawn')
    if path == '/market-risk-engine/' and len(re.findall(r'<circle', dom)) < 44: bad.append(f'{path}: the backtest explorer did not start')
    if path == '/' and ('role="slider"' not in dom or 't = −3.75' not in dom): bad.append('/: the event window did not start')
if bad: sys.exit('\n'.join(f'::error::{b}' for b in bad))
print(f'{len(pages)} pages checked, no problem found')
