"""EXA-16: Dokümantasyon Yönetimi ekranını tarayıcıda açan yardımcı. İstekler gerçek uca ve gerçek (tek kullanımlık) veritabanına gider; adlar uydurmadır."""
import os, sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT), str(ROOT / 'portal')]
import dokumantasyon as sayfa, insan_kaynaklari_fixture as fx, marka_fixture  # noqa: E402

B, UC, CSRF = 'https://portal.test', '/panel/people-v1/dokumantasyon', 'test-csrf-0123456789'
TUR = {'.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css'}


def tarayici(pw): return pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox', '--disable-dev-shm-usage'])


class Sunucu:
    """yanit(yöntem, yol, gövde) -> (kod, sözlük ya da (baytlar, başlıklar))"""
    def __init__(self, yanit): self.yanit, self.durum, self.kopar, self.beklet = yanit, 200, 0, None

    def sun(self, route):
        q = route.request; yol = urlparse(q.url).path
        if yol in (sayfa.ADRES, '/benim-sayfam'): route.fulfill(body=sayfa.SAYFA, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': fx.CSP})
        elif yol.startswith(sayfa.VARLIK): ad = yol[len(sayfa.VARLIK):]; d = sayfa.klasor(ad); assert d, yol; route.fulfill(body=(d / ad).read_bytes(), content_type=TUR[Path(ad).suffix])
        elif yol in ('/portal-v127/context', '/panel/people-v1/context'): route.fulfill(json={'csrf': CSRF, 'name': 'Deneme'})
        elif yol == UC or yol.startswith(UC + '/'):
            if self.beklet is not None: self.beklet.append(route); return
            if self.durum != 200: route.fulfill(status=self.durum, json={'error': 'Bu işlem için yetkiniz yok' if self.durum == 403 else 'Veri servisi işlemi tamamlanamadı'}); return
            if q.method != 'GET': assert q.headers.get('x-csrf-token') == CSRF
            kod, r = self.yanit(q.method, yol[len(UC):] + ('?' + urlparse(q.url).query if urlparse(q.url).query else ''), q.post_data_json if q.post_data else None)
            if self.kopar and q.method != 'GET': self.kopar -= 1; route.abort()  # kayıt yapıldı, yanıt gelmedi
            elif isinstance(r, tuple): route.fulfill(status=kod, body=r[0], headers=r[1])
            else: route.fulfill(status=kod, json=r)
        elif not marka_fixture.sun(route, yol): route.fulfill(status=404)


def ac(b, s, yol, w=1440, h=900, hata=None, bekle='#icerik:not([aria-busy])', olcek=1):
    c = b.new_context(timezone_id='Europe/Istanbul', locale='tr-TR', viewport={'width': w, 'height': h}, device_scale_factor=olcek); c.route('**/*', s.sun); p = c.new_page(); p.set_default_timeout(6000)
    if hata is not None:
        p.on('pageerror', lambda e: hata.append(str(e.stack or e))); p.on('console', lambda m: hata.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    p.goto(B + yol); p.wait_for_selector(bekle, state='attached'); return p
