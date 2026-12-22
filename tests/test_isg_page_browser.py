"""EXA-117: ISG sayfasi kendi guvenlik kuraliyla (CSP) tarayicida calisir. Sentetik sunum; Keycloak/veritabani yok."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'portal'))
import isg_modulu

URL = 'https://portal.test/idari-isler/isg'
with sync_playwright() as pw:
    b = pw.chromium.launch(); p = b.new_page(viewport={'width': 1440, 'height': 900}); errors = []; outside = []
    p.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); p.on('pageerror', lambda e: errors.append(str(e)))
    def serve(route):
        if route.request.url == URL: route.fulfill(body=isg_modulu.HTML, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': isg_modulu.CSP})
        else: outside.append(route.request.url); route.fulfill(status=404)
    p.route('**/*', serve)
    p.goto(URL)
    assert 'henüz saklanmıyor' in p.inner_text('body')
    assert p.locator('#v-dash').is_visible() and p.inner_text('#v-dash').strip(), 'pano bos: betik calismadi'
    views = p.evaluate("[...document.querySelectorAll('section[id^=v-]')].map(s=>s.id.slice(2))")
    assert len(views) > 3, views
    for v in views:
        p.evaluate('v=>go(v)', v); assert p.locator('#v-' + v).is_visible(), v
    assert not errors, errors[:5]
    assert not [u for u in outside if not u.endswith('/favicon.ico')], outside
    # Kural gercekten koruyor: sonradan eklenen satir ici betik calismaz.
    p.evaluate("()=>{const s=document.createElement('script');s.textContent='window.sizdi=1';document.body.append(s)}")
    assert p.evaluate('window.sizdi') is None
    print('ISG sayfasi:', len(views), 'bolum acildi, guvenlik kurali ihlali yok'); b.close()
