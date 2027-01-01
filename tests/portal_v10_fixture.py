"""A-14 tarayici testleri icin ortak sentetik duzen: gercek HTTP/Keycloak/Postgres yok.

Baglam, gercek portal_backend.portal_context ile uretilir (yetkisiz uygulamalarin alanlari gercekteki gibi cikarilir).
"""
import marka_fixture
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
STATIC = ROOT / 'aidexa_people' / 'static'
BASE = 'https://portal.test'
CHROME = next((c for c in ('/usr/bin/chromium', '/usr/bin/google-chrome') if Path(c).exists()), '/usr/bin/chromium')
CSRF = 'csrf-test-token-0123456789abcdef'

sys.path.insert(0, str(PORTAL))
import portal_backend  # noqa: E402

CATALOG = portal_backend.CATALOG


def make_context(granted_slugs, publication=None, personal=True, admin=False, is_admin=None, name='Sentetik Kullanıcı'):
    roles = {'portal-access'} | {'access-' + s for s in granted_slugs}
    ctx = portal_backend.portal_context({'name': name, 'sub': 'sentetik', 'csrf': CSRF}, roles, publication or {})
    ctx['personal_available'] = personal
    ctx['admin_available'] = admin
    ctx['is_admin'] = admin if is_admin is None else is_admin
    return ctx


def default_grants():
    """Grup 0'dan ilk 2, grup 2'nin tamami, grup 3'ten 1 uygulama; kalan 6 grup yetkisiz."""
    g = CATALOG
    return [a['slug'] for a in g[0]['apps'][:2]] + [a['slug'] for a in g[2]['apps']] + [g[3]['apps'][0]['slug']]


def bildirimler(me, ekle=False):
    """Eski özet biçiminden (sayılar) ana sayfa bildirim yanıtı; 'gruplar' verilmişse olduğu gibi kullanılır."""
    if 'gruplar' in me: return me
    s, y = me.get('social') or {}, me.get('adminNotices')
    g = [{'id': 'gorevler', 'ad': 'Görevler', 'okunmamis': 0, 'satirlar': []}, {'id': 'takvim', 'ad': 'Takvim', 'okunmamis': me.get('calendarUnread', 0), 'satirlar': []}, {'id': 'sosyal', 'ad': 'Sosyal', 'okunmamis': s.get('unread', 0), 'satirlar': []}]
    if y is not None: g.append({'id': 'yonetim', 'ad': 'Yönetim', 'okunmamis': len(y), 'satirlar': [{'anahtar': str(n['id']), 'metin': n['message'], 'baslik': n['message'], 'tur': 'Şifreli bilgiler', 'simge': 'yonetim', 'zaman': n['created_at'], 'okundu': False, 'adres': '/admin#sifreli'} for n in y]})
    for x in g:
        for r in x['satirlar']: r.setdefault('acil', False); r.setdefault('modul', '')
    return {'kisi': 'k1', 'ayar': {'sus': None, 'susTur': None, 'kapali': [], 'kart': True}, 'okunmamis': sum(x['okunmamis'] for x in g), 'acikGorev': s.get('openTasks'), 'gorevlereEkle': ekle, 'gruplar': g}


def make_handler(ctx, posts, people_me=None, extra=None):
    def handle(route):
        req = route.request
        path = req.url[len(BASE):].split('?')[0]
        if path == '/cikis':
            posts.append((req.method, req.post_data))
            return route.fulfill(status=200, content_type='text/html', body='<p>cikis</p>')
        if path == '/portal-v127/context':
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(ctx))
        if path == '/panel/people-v1/me/bildirimler' and people_me is not None and not (extra and path in extra):
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(bildirimler(people_me)))
        if path == '/panel/people-v1/me':
            if people_me is None:
                return route.fulfill(status=404, body='')
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(people_me))
        if not (extra and path in extra) and marka_fixture.sun(route, path):
            return None
        if path in ('/panel', '/panel/', '/Anasayfa', '/bildirim') or path in portal_backend.page_paths.catalog_paths(CATALOG):
            return route.fulfill(status=200, content_type='text/html', body=(PORTAL / 'index.html').read_text(encoding='utf-8'))
        static = {'/portal-v127/portal.js': ('text/javascript', PORTAL / 'portal.js'), '/portal-v127/v10.css': ('text/css', PORTAL / 'v10.css'),
                  '/portal-v127/vendor/bootstrap.min.css': ('text/css', PORTAL / 'vendor/bootstrap.min.css'),
                  '/portal-v127/vendor/bootstrap.bundle.min.js': ('text/javascript', PORTAL / 'vendor/bootstrap.bundle.min.js'),
                  '/portal-v127/assets/logo.png': ('image/png', PORTAL / 'assets/logo.png'), '/portal-v127/assets/favicon.ico': ('image/x-icon', PORTAL / 'assets/favicon.ico')}
        if path in static:
            ct, f = static[path]
            return route.fulfill(status=200, content_type=ct, body=f.read_bytes())
        if path == '/benim-sayfam':
            return route.fulfill(status=200, content_type='text/html', body=(STATIC / 'live-home.html').read_text(encoding='utf-8'))
        if extra and path in extra:
            return extra[path](route)
        return route.fulfill(status=404, body='')
    return handle
