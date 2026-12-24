"""A-11 tarayici testi: Cikis once onay penceresini acar (A-14 sonrasi V10 kabugunda, profil menusunden).

Eski kontrat '#logoutBtn' + '#dialog' idi; A-14 ile arayuz bilerek degisti (profil menusu -> #logoutDialog, Benim Sayfam A-12
ile ayni). Guvenlik iddialari ayni: onaydan once istek yok, Vazgec/Esc istek gondermez, onay csrf ile POST /cikis yapar.
Yalniz sentetik route; gercek HTTP/Keycloak yok.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402


def main():
    ctx = fx.make_context(fx.default_grants())
    posts = []
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        p = b.new_page(viewport={'width': 1440, 'height': 900})
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.route(fx.BASE + '/**', fx.make_handler(ctx, posts))
        p.goto(fx.BASE + '/panel')
        p.wait_for_selector('#profileBtn')
        is_open = lambda: p.evaluate("document.getElementById('logoutDialog').open")

        # 1) Profil menusunden Oturumu kapat: form hemen gonderilmez; pencere acilir, odak Vazgec'te.
        p.click('#profileBtn')
        p.click('#menuLogout')
        assert is_open() is True
        assert p.inner_text('#logoutTitle') == 'Oturumu kapat'
        assert p.inner_text('#logoutText') == 'Oturumu kapatmak istiyor musunuz?'
        assert p.eval_on_selector_all('#logoutDialog button', 'bs=>bs.map(b=>b.textContent)') == ['Vazgeç', 'Oturumu kapat']
        assert p.evaluate("document.activeElement.id") == 'logoutCancel'
        assert posts == []

        # 2) Vazgec: pencere kapanir, ayni sayfada kalinir, istek gitmez.
        p.click('#logoutCancel')
        assert is_open() is False and p.url == fx.BASE + '/panel' and posts == []

        # 3) Esc = Vazgec.
        p.click('#profileBtn')
        p.click('#menuLogout')
        p.keyboard.press('Escape')
        assert is_open() is False and p.url == fx.BASE + '/panel' and posts == []

        # 4) A-20 ek (25.12.2026): soldaki profil karti kaldirildi; profil menusu yalniz sag ustteki dugmeden acilir.
        assert p.locator('.staff').count() == 0 and p.locator('[data-profile]').count() == 1
        p.click('#profileBtn')
        assert p.locator('#profileMenu').is_visible()
        p.click('#menuLogout')
        assert p.evaluate("document.activeElement.id") == 'logoutCancel'
        p.click('#logoutCancel')

        # 5) Oturumu kapat: csrf ile POST /cikis.
        p.click('#profileBtn')
        p.click('#menuLogout')
        with p.expect_navigation():
            p.click('#logoutConfirm')
        assert len(posts) == 1 and posts[0][0] == 'POST' and 'csrf=' + fx.CSRF in posts[0][1], posts
        assert not errors, errors
        b.close()
    print('portal-logout-browser OK')


if __name__ == '__main__':
    main()
