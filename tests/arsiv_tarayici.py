"""EXA-151: Arşiv Yönetimi ekranını tarayıcıda açan yardımcı. İstekler gerçek uca ve gerçek (tek kullanımlık) veritabanına gider; adlar uydurmadır."""
import os, sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT), str(ROOT / 'portal')]
import arsiv as sayfa, insan_kaynaklari_fixture as fx, marka_fixture  # noqa: E402

B, UC, CSRF = 'https://portal.test', '/panel/people-v1/arsiv', 'test-csrf-0123456789'
TUR = {'.png': 'image/png', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml'}


def tarayici(pw): return pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox', '--disable-dev-shm-usage'])


class Sunucu:
    """yanit(yöntem, yol, gövde) -> (kod, sözlük)"""
    sayfa, kok, uc, grup = sayfa, '/arsiv', UC, ('arsiv', 'Arşiv Yönetimi')  # Belge Koçan testi kendi modülünü yazar
    def __init__(self, yanit): self.yanit, self.durum, self.kopar = yanit, 200, 0

    def sun(self, route):
        q = route.request; u = urlparse(q.url); yol = u.path
        if yol == self.kok or yol.startswith(self.kok + '/'): route.fulfill(body=self.sayfa.SAYFA, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': fx.CSP})
        elif yol.startswith(self.sayfa.VARLIK):
            ad = yol[len(self.sayfa.VARLIK):]; d = self.sayfa.klasor(ad); assert d, yol; route.fulfill(body=(d / ad).read_bytes(), content_type=TUR[Path(ad).suffix])
        elif yol in ('/portal-v127/context', '/panel/people-v1/context'): route.fulfill(json={'csrf': CSRF, 'name': 'Deneme'})
        elif yol == self.uc or yol.startswith(self.uc + '/'):
            if self.durum != 200: route.fulfill(status=self.durum, json={'error': 'Veri servisi işlemi tamamlanamadı'}); return
            if q.method != 'GET': assert q.headers.get('x-csrf-token') == CSRF
            kod, r = self.yanit(q.method, yol[len(self.uc):] + ('?' + u.query if u.query else ''), q.post_data_json if q.post_data else None)
            if self.kopar and q.method != 'GET': self.kopar -= 1; route.abort()  # kayıt yapıldı, yanıt gelmedi
            else: route.fulfill(status=kod, json=r)
        elif getattr(self, 'zil', None) and yol.endswith('/me/bildirimler'):
            x = self.zil(); x['satirlar'] = [{'modul': self.grup[1], 'gorev': '', **r, 'zaman': r['zaman'].isoformat()} for r in x['satirlar']]
            route.fulfill(json={**marka_fixture.BILDIRIM_YOK, 'okunmamis': x['okunmamis'], 'gruplar': [{'id': self.grup[0], 'ad': self.grup[1], **x}]})
        elif not marka_fixture.sun(route, yol): route.fulfill(status=404)


def ac(b, s, yol='/arsiv', w=1440, h=900, hata=None):
    c = b.new_context(timezone_id='Europe/Istanbul', locale='tr-TR', viewport={'width': w, 'height': h}, accept_downloads=True); c.route('**/*', s.sun); p = c.new_page(); p.set_default_timeout(8000)
    if hata is not None:
        p.on('pageerror', lambda e: hata.append(str(e.stack or e))); p.on('console', lambda m: hata.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    p.goto(B + yol); p.wait_for_selector('#menu button, #bos h1', state='attached'); return p
