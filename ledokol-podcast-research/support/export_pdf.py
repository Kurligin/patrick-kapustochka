#!/usr/bin/env python3
"""Print the edited Markdown as a Cyrillic, linked A4 PDF via local Chromium."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--channel', default='chrome', help='Playwright Chromium channel (default: chrome)')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='ledokol-pdf-') as tmp:
        html_path = Path(tmp) / 'print.html'
        subprocess.run([
            'pandoc', str(ROOT / 'report.md'), '-f', 'markdown+fenced_divs+raw_html', '-t', 'html5',
            '--standalone', '--embed-resources', '--css', str(ROOT / 'support' / 'print.css'),
            '-V', 'lang=ru', '-M', 'pagetitle=Интерактивный учебный аудио/видеоподкаст — Ледокол идей',
            '--output', str(html_path),
        ], check=True)
        with sync_playwright() as driver:
            browser = driver.chromium.launch(channel=args.channel, headless=True)
            page = browser.new_page()
            page.goto(html_path.as_uri(), wait_until='load')
            page.evaluate('document.fonts.ready')
            page.emulate_media(media='print')
            issues = page.locator('a[href^="#"]').evaluate_all('''a => a.map(x => x.getAttribute('href').slice(1))
                 .filter(x => !document.getElementById(decodeURIComponent(x)))''')
            if issues:
                raise ValueError(f'Broken internal anchors: {issues}')
            page.pdf(path=ROOT / 'report.pdf', prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
            browser.close()
    print(ROOT / 'report.pdf')


if __name__ == '__main__':
    main()
