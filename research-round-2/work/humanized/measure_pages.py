from pathlib import Path as P
from playwright.sync_api import sync_playwright
import sys
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True);page=b.new_page(viewport={'width':1024,'height':1400});page.emulate_media(media='print');page.goto((P('work/humanized/print.html')).resolve().as_uri());page.evaluate('document.fonts.ready')
 for n in sys.argv[1:]:
  print('PAGE',n)
  for x in page.evaluate('''id => [...document.querySelectorAll('#p'+id+' main > *,#p'+id+' tr,#p'+id+' h2')].map(e=>[e.tagName,e.textContent.replace(/\\s+/g,' ').slice(0,43),Math.round(e.getBoundingClientRect().height/3.78),Math.round(e.getBoundingClientRect().top-e.closest('section').getBoundingClientRect().top), [...(e.tagName==='TR'?e.children:[])].map(u=>Math.round(u.getBoundingClientRect().width))])''',n.zfill(2)): print(*x)
 b.close()
