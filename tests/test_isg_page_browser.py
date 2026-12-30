"""EXA-117: ISG sayfasi kendi guvenlik kuraliyla (CSP) tarayicida calisir. Sentetik sunum; Keycloak/veritabani yok."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'portal'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import isg_modulu, marka_fixture
from urllib.parse import urlparse

URL = 'https://portal.test/idari-isler/isg'
BOS = {'bugun': '2026-12-30', 'yaz': True, 'neden': '', 'items': [], 'merkez': {'lokasyon': '', 'adres': ''}, 'kisi': [], 'eski': {}, 'birim': [], 'kapali': {}, 'isyeri': [], 'kaza': [], 'kkd': [], 'egitim': [], 'muayeneTuru': []}
with sync_playwright() as pw:
    b = pw.chromium.launch(); p = b.new_page(viewport={'width': 1440, 'height': 900}); errors = []; outside = []
    p.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); p.on('pageerror', lambda e: errors.append(str(e)))
    def serve(route):
        if route.request.url == URL: route.fulfill(body=isg_modulu.SAYFA, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': isg_modulu.CSP})
        elif route.request.url == 'https://portal.test/panel/people-v1/isg/kayitlar': route.fulfill(json=BOS)
        elif route.request.url == 'https://portal.test/panel/people-v1/isg/saglik': route.fulfill(json={'muayene': [], 'test': [], 'kapali': ''})
        elif marka_fixture.sun(route, urlparse(route.request.url).path): pass
        else: outside.append(route.request.url); route.fulfill(status=404)
    p.route('**/*', serve)
    p.goto(URL)
    p.wait_for_function("!document.getElementById('isg-uyari')")  # İSG-K11: kayitlar saklanir; 'saklanmiyor' uyarisi kalkti
    assert 'saklanmıyor' not in p.inner_text('body') and not p.locator('.kayit-uyari').count()
    assert p.locator('#v-dash').is_visible() and p.inner_text('#v-dash').strip(), 'pano bos: betik calismadi'
    views = p.evaluate("[...document.querySelectorAll('section[id^=v-]')].map(s=>s.id.slice(2))")
    assert len(views) > 3, views
    sample = p.evaluate("[DEMO_SEED.kurum.ad, ...DEMO_SEED.personel.map(x=>x.ad), ...DEMO_SEED.firmalar.flatMap(x=>[x.ad,x.uzman,x.hekim])].filter(Boolean)")
    assert len(sample) > 8 and p.evaluate('DEMO') is False, sample
    assert p.evaluate("['personel','firmalar','risk','egitim','muayene','kaza'].every(k=>S[k].length===0)")
    for v in views:
        p.evaluate('v=>go(v)', v); assert p.locator('#v-' + v).is_visible(), v
        # Ornek veri canliya aktarilmaz (kullanici karari 23.12.2026): hicbir bolumde uydurma kisi/kurum gorunmez.
        found = [n for n in sample if n in p.locator('#v-' + v).inner_html()]; assert not found, (v, found)
    assert not errors, errors[:5]
    assert not [u for u in outside if not u.endswith('/favicon.ico')], outside
    # Kural gercekten koruyor: sonradan eklenen satir ici betik calismaz.
    p.evaluate("()=>{const s=document.createElement('script');s.textContent='window.sizdi=1';document.body.append(s)}")
    assert p.evaluate('window.sizdi') is None
    print('ISG sayfasi:', len(views), 'bolum acildi, guvenlik kurali ihlali yok'); b.close()
