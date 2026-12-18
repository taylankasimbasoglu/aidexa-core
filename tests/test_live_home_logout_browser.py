"""A-12 tarayici testi: Benim Sayfam profil menusu ve oturumu kapatma onay penceresi. Yalniz sentetik route; gercek HTTP/Keycloak yok."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
static = root / 'aidexa_people/static'
BASE = 'https://portal.test'
CHROME = next((c for c in ('/usr/bin/chromium', '/usr/bin/google-chrome') if Path(c).exists()), '/usr/bin/chromium')
SNAPSHOT = {'status': 'linked', 'profile': {'type': 'staff', 'first': 'Sentetik', 'last': 'Test', 'title': 'Görev', 'unit': 'Birim', 'start': '2020-12-10'},
            'revision': 1, 'orgRevision': 0, 'prefs': {}, 'family': [], 'celebrations': [],
            'leave': {'available': 12, 'carry': 4, 'earned': 20, 'used': 8, 'reserved': 4, 'workflowPending': 1},
            'tenure': {'years': 6, 'values': [6, 0, 0, 12, 0], 'remainingDays': 0, 'badges': []}}


def main():
    posts = []
    contexts = []

    def handle(route):
        req = route.request
        path = req.url[len(BASE):].split('?')[0]
        if path == '/cikis':
            posts.append((req.method, req.post_data))
            return route.fulfill(status=200, content_type='text/html', body='<p>cikis</p>')
        if path in ('/benim-sayfam', '/benim-sayfam/kartim'):
            return route.fulfill(status=200, content_type='text/html', body=(static / 'live-home.html').read_text(encoding='utf-8'))
        if path in ('/panel/people-v1/home-assets/live-home.js', '/panel/people-v1/home-assets/live-sync.js'):
            return route.fulfill(status=200, content_type='text/javascript', body=(static / path.rsplit('/', 1)[1]).read_text(encoding='utf-8'))
        if path == '/panel/people-v1/context':
            contexts.append(1)
            return route.fulfill(status=200, content_type='application/json', body=json.dumps({'subject': 's', 'csrf': 'csrf-test-token'}))
        if path == '/panel/people-v1/me':
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(SNAPSHOT))
        return route.fulfill(status=404, body='')

    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        p = b.new_page(viewport={'width': 1440, 'height': 900})
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.route(BASE + '/**', handle)
        p.goto(BASE + '/benim-sayfam')
        p.wait_for_function("document.getElementById('profileName').textContent==='Sentetik Test'")
        page_url = p.url
        is_open = lambda sel: p.evaluate("s=>document.querySelector(s).open", sel)
        menu_hidden = lambda: p.evaluate("document.getElementById('profileMenu').hidden")

        # 1) Profil dugmesi dogrudan kart acmaz; menu acilir.
        assert menu_hidden() is True
        p.click('.top .profile')
        assert menu_hidden() is False
        assert is_open('#drawer') is False
        labels = p.eval_on_selector_all('#profileMenu button', 'bs=>bs.map(b=>b.textContent)')
        assert labels == ['Personel kartım', 'Oturumu kapat'], labels

        # 2) Esc menuyu kapatir.
        p.keyboard.press('Escape')
        assert menu_hidden() is True and is_open('#logoutDialog') is False

        # 3) Personel kartim eskisi gibi calisir.
        p.click('.top .profile')
        p.click('#menuProfile')
        assert menu_hidden() is True
        assert is_open('#drawer') is True
        assert p.inner_text('#dialogTitle') == 'Personel kartım'
        assert 'Ad: Sentetik' in p.inner_text('#dialogBody')
        # A-69: kart penceresi acikken adres /benim-sayfam/kartim; kapaninca /benim-sayfam. Dogrudan adres pencereyi acar.
        at = lambda path: p.wait_for_function('x=>location.pathname===x', arg=path)
        at('/benim-sayfam/kartim')
        p.click('#close'); at('/benim-sayfam')
        p.goto(BASE + '/benim-sayfam/kartim')
        p.wait_for_function("document.querySelector('#drawer').open&&document.getElementById('dialogTitle').textContent==='Personel kartım'")
        assert p.evaluate('location.pathname') == '/benim-sayfam/kartim'
        p.keyboard.press('Escape'); at('/benim-sayfam')
        assert is_open('#drawer') is False

        # 4) Soldaki profil karti da ayni menuyu acar.
        p.click('.navProfile')
        assert menu_hidden() is False
        # Menu disina tiklamak menuyu kapatir.
        p.mouse.click(700, 500)
        assert menu_hidden() is True

        # 5) Oturumu kapat: onay penceresi; metinler, dugme sirasi, odak Vazgec'te; istek yok.
        p.click('.top .profile')
        p.click('#menuLogout')
        assert is_open('#logoutDialog') is True and menu_hidden() is True
        assert p.inner_text('#logoutTitle') == 'Oturumu kapat'
        assert p.inner_text('#logoutText') == 'Oturumu kapatmak istiyor musunuz?'
        labels = p.eval_on_selector_all('#logoutDialog button', 'bs=>bs.map(b=>b.textContent)')
        assert labels == ['Vazgeç', 'Oturumu kapat'], labels
        assert p.evaluate("document.activeElement.id") == 'logoutCancel'
        assert posts == []

        # 6) Vazgec: pencere kapanir, sayfada kalinir, POST yok.
        p.click('#logoutCancel')
        assert is_open('#logoutDialog') is False
        assert p.url == page_url and posts == []

        # 7) Esc = Vazgec.
        p.click('.top .profile')
        p.click('#menuLogout')
        assert p.evaluate("document.activeElement.id") == 'logoutCancel'
        p.keyboard.press('Escape')
        assert is_open('#logoutDialog') is False
        assert p.url == page_url and posts == []

        # 8) Oturumu kapat: CSRF ile POST /cikis.
        p.click('.top .profile')
        p.click('#menuLogout')
        with p.expect_navigation():
            p.click('#logoutConfirm')
        assert len(posts) == 1 and posts[0][0] == 'POST' and 'csrf=csrf-test-token' in posts[0][1], posts
        assert not errors, errors
        b.close()
    print('live-home-logout-browser OK')


if __name__ == '__main__':
    main()
