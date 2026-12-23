"""Turns dist/og/*.html into the 1200 by 630 link previews, with the installed Chrome."""
import glob, os, shutil, subprocess, sys

out = os.path.abspath(sys.argv[1])
chrome = next(filter(None, map(shutil.which, ('google-chrome', 'google-chrome-stable', 'chromium', 'chrome'))))
for page in sorted(glob.glob(f'{out}/og/*.html')):
    png = page[:-5] + '.png'
    subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--force-device-scale-factor=1', '--window-size=1200,630', '--virtual-time-budget=1500', f'--screenshot={png}', 'file://' + page], check=True, capture_output=True, timeout=90)
    if os.path.getsize(png) < 5000: sys.exit(f'{png} looks empty')
    os.remove(page)
print(len(glob.glob(f'{out}/og/*.png')), 'link previews')
