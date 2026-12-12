"""A-11 tarayici testi: Cikis once portal onay penceresini acar. Yalniz sentetik fetch/route; gercek HTTP/Keycloak yok."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
portal = root / 'portal'
BASE = 'https://portal.test'
CHROME = next((c for c in ('/usr/bin/chromium', '/usr/bin/google-chrome') if Path(c).exists()), '/usr/bin/chromium')


def synthetic_context():
    catalog = json.loads((portal / 'catalog.json').read_text(encoding='utf-8'))
    for g in catalog:
        for a in g['apps']:
            a['access_granted'] = True
            a['publication_state'] = 'unpublished'
        g['access_granted'] = True
    return {'name': 'Sentetik Kullanıcı', 'preference_key': 'k', 'csrf': 'csrf-test-token', 'catalog': catalog,
            'app_count': 1, 'catalog_count': 1, 'admin_available': False}


def main():
    ctx = synthetic_context()
    posts = []

    def handle(route):
        req = route.request
        path = req.url[len(BASE):].split('?')[0]
        if path == '/cikis':
            posts.append((req.method, req.post_data))
            return route.fulfill(status=200, content_type='text/html', body='<p>cikis</p>')
        if path in ('/panel', '/panel/') or path.startswith('/panel/'):
            return route.fulfill(status=200, content_type='text/html', body=(portal / 'index.html').read_text(encoding='utf-8'))
        if path == '/portal-v127/portal.js':
            return route.fulfill(status=200, content_type='text/javascript', body=(portal / 'portal.js').read_text(encoding='utf-8'))
        if path == '/portal-v127/ui.css':
            return route.fulfill(status=200, content_type='text/css', body=(portal / 'ui.css').read_text(encoding='utf-8'))
        if path == '/portal-v127/context':
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(ctx))
        if path == '/portal-v127/weather':
            return route.fulfill(status=503, content_type='application/json', body='{}')
        return route.fulfill(status=404, body='')

    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        p = b.new_page(viewport={'width': 1440, 'height': 900})
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.route(BASE + '/**', handle)
        p.goto(BASE + '/panel')
        p.wait_for_selector('#logoutBtn')

        # 1) Cikis tiklaninca form hemen gonderilmez; onay penceresi acilir, odak Vazgec'te.
        p.click('#logoutBtn')
        assert p.evaluate("document.getElementById('dialog').open") is True
        assert p.inner_text('#dialogTitle') == 'Oturumu kapat'
        assert p.inner_text('#dialogText') == 'Oturumu kapatmak istiyor musunuz?'
        labels = p.eval_on_selector_all('#dialogExtra button', 'bs=>bs.map(b=>b.textContent)')
        assert labels == ['Vazgeç', 'Oturumu kapat'], labels
        assert p.evaluate("document.getElementById('dialogClose').hidden") is True
        assert p.evaluate("document.activeElement.id") == 'logoutCancel'
        assert posts == []

        # 2) Vazgec: pencere kapanir, ayni sayfada kalinir, istek gitmez.
        p.click('#logoutCancel')
        assert p.evaluate("document.getElementById('dialog').open") is False
        assert p.url == BASE + '/panel' and posts == []

        # 3) Esc = Vazgec.
        p.click('#logoutBtn')
        p.keyboard.press('Escape')
        assert p.evaluate("document.getElementById('dialog').open") is False
        assert p.url == BASE + '/panel' and posts == []

        # 4) Profil menusundeki "Oturumu kapat" ayni pencereyi acar.
        p.click('#profileBtn')
        p.click('#dialogExtra >> text=Oturumu kapat')
        assert p.inner_text('#dialogText') == 'Oturumu kapatmak istiyor musunuz?'
        assert p.evaluate("document.activeElement.id") == 'logoutCancel'
        assert posts == []
        p.click('#logoutCancel')

        # 5) Diger pencereler varsayilan Kapat dugmesini geri alir.
        p.click('#helpBtn')
        assert p.evaluate("document.getElementById('dialogClose').hidden") is False

        # 6) Oturumu kapat: csrf ile POST /cikis gonderilir.
        p.keyboard.press('Escape')
        p.click('#logoutBtn')
        with p.expect_navigation():
            p.click('#logoutConfirm')
        assert len(posts) == 1 and posts[0][0] == 'POST' and 'csrf=csrf-test-token' in posts[0][1], posts
        assert not errors, errors
        b.close()
    print('portal-logout-browser OK')


if __name__ == '__main__':
    main()
