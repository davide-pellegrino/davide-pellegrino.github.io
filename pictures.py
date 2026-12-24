"""Makes the files that need a browser, with the installed Chrome: the 1200 by 630 link previews and the CV as a PDF."""
import functools, glob, http.server, os, re, shutil, subprocess, sys, threading

out = os.path.abspath(sys.argv[1]); SITE = 'https://davide-pellegrino.github.io'
chrome = next(filter(None, map(shutil.which, ('google-chrome', 'google-chrome-stable', 'chromium', 'chrome'))))
def run(*args): subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', *args], check=True, capture_output=True, timeout=90)

for page in sorted(glob.glob(f'{out}/og/*.html')):
    png = page[:-5] + '.png'
    run('--hide-scrollbars', '--allow-file-access-from-files', '--force-device-scale-factor=1', '--window-size=1200,630', '--virtual-time-budget=1500', f'--screenshot={png}', 'file://' + page)
    if os.path.getsize(png) < 5000: sys.exit(f'{png} looks empty')
    os.remove(page)
print(len(glob.glob(f'{out}/og/*.png')), 'link previews')

# The PDF is printed from a copy of the page whose links point to the public site, because a PDF keeps full addresses.
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=out)); threading.Thread(target=server.serve_forever, daemon=True).start()
for page, pdf in (('cv/index.html', 'Davide_Pellegrino_CV.pdf'), ('cv/fr/index.html', 'Davide_Pellegrino_CV_FR.pdf')):
    s = open(f'{out}/{page}', encoding='utf-8').read(); copy = f'{out}/print.html'
    open(copy, 'w', encoding='utf-8').write(re.sub(r'<a ([^>]*)href="/', rf'<a \1href="{SITE}/', s))
    run('--no-pdf-header-footer', '--virtual-time-budget=3000', f'--print-to-pdf={out}/cv/{pdf}', f'http://127.0.0.1:{server.server_port}/print.html'); os.remove(copy)
    pages = len(re.findall(rb'/Type\s*/Page\b', open(f'{out}/cv/{pdf}', 'rb').read()))
    if pages != 1: sys.exit(f'{pdf} has {pages} pages instead of one')
    print(pdf, os.path.getsize(f'{out}/cv/{pdf}') // 1024, 'KB')
