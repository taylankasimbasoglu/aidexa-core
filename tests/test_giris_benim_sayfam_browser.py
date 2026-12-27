"""EXA-121 (67) · Girişten sonra açılan /benim-sayfam prototipteki Benim Sayfam ekranıdır (kullanıcı kararı 25.12.2026).

Gerçek people-v1 sayfa uçları ve gerçek modül dosyaları; kayıtlar sentetik. Sıradan personel, amir, İK yöneticisi, kapalı
anahtar, dosya yetkileri, menü bağlantıları, izin onayı, profil menüsü, çıkış ve 390 piksel.
"""
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_benim_fixture as bf  # noqa: E402
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else ''
PERSONEL, IK = {'portal-access'}, {'portal-access', 'access-human-resources'}
V = '/portal-v127/insan-kaynaklari/'


def uygulama(roles, acik=True):
    app = fx.make_app(roles, acik)
    from aidexa_people.api import register
    register(app, object(), lambda: roles, lambda: None, lambda s: False, 'aidexa-mfa', public_origin=fx.BASE)
    app.extensions['aidexa_yetki_v1'] = lambda sub: None  # yetki düzeni hazırlıkta (burada veritabanı yok)
    # security.py ile aynı kural: kişisel sayfa kendi güvenlik başlığını korur.
    import page_paths
    from flask import request

    def csp(r):
        if not (page_paths.people_path(request.path) and r.headers.get('Content-Security-Policy')):
            r.headers['Content-Security-Policy'] = page_paths.own_csp(request.path, fx.CSP)
        return r
    app.after_request_funcs[None] = [csp]
    app.add_url_rule('/cikis', 'cikis', lambda: 'cikis', methods=['GET', 'POST'])
    return app


class Tarayici:
    def __init__(self, b):
        self.b, self.hata, self.cikislar = b, [], []

    def ac(self, api, roles, yol='/benim-sayfam', w=1440, h=1000, bekle='h1:has-text("Ren Kobayashi")'):
        c, yollar = self.b.new_context(timezone_id='Europe/Istanbul', viewport={'width': w, 'height': h}), []
        asil, dosya = api.handler(fx.handler(uygulama(roles))), fx.handler(uygulama(roles))

        def yonlendir(route):
            u = route.request.url[len(fx.BASE):]
            yollar.append(u)
            if u.startswith('/cikis'):
                self.cikislar.append((route.request.method, route.request.post_data))
                return route.fulfill(status=200, body='cikis')
            if '/home-assets/' in u or '/self-assets/' in u or '/ui/' in u:
                return dosya(route)
            if u.endswith('/me/update-notice') or '/releases' in u:
                return route.fulfill(status=200, content_type='application/json', body='{}')
            return asil(route)
        c.route('**/*', yonlendir)
        p = c.new_page()
        p.set_default_timeout(8000)
        p.on('pageerror', lambda x: self.hata.append(str(x)[:300]))
        p.on('console', lambda m: self.hata.append(m.text[:300]) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        p.goto(fx.BASE + yol)
        p.wait_for_selector(bekle)
        p.wait_for_timeout(400)
        return p, yollar


def cek(p, ad, tam=True):
    if GORSEL:
        p.screenshot(path='%s/giris-%s.png' % (GORSEL, ad), full_page=tam)


def bekle(p, kosul):
    for _ in range(60):
        if p.evaluate('() => ' + kosul):
            return
        p.wait_for_timeout(100)
    raise AssertionError(kosul)


def menu(p):
    return [x.strip() for x in p.locator('.sh-side .sh-mi:visible > span:first-of-type').all_inner_texts()]


def onay_kaydi(**k):
    return dict(dict(id=gf.kimlik('onay', '1'), version=1, kind='annual', kind_name='Yıllık izin', starts=bf.gun(20), ends=bf.gun(24), return_date=bf.gun(25), requested=5, created_at=bf.AN,
                     first_name='Mei', last_name='Kimura', title='Yetim Birimi Uzmanı', unit='Yetim Birimi', deputy_first=None, deputy_last=None, deputy_title=None, status='pending'), **k)


def personel(t):
    a = bf.BenimApi()
    p, yollar = t.ac(a, PERSONEL)
    assert menu(p) == ['Benim Sayfam', 'Görevler', 'Bildirimler', 'Çalışma Sayfam', 'Yenilikler'], menu(p)
    assert p.title() == 'Benim Sayfam · AIDEXA CORE'
    assert not [y for y in yollar if '/admin' in y or 'kisiler' in y], yollar
    assert p.locator('.sh-top .urz').inner_text() == '2'  # kendi okunmamış duyuruları
    cek(p, 'personel')
    izinli = ('BenimSayfam.', 'Gorevler', 'Bildirimler', 'EgitimAkademisi')  # Eğitime git: kişinin kendi gelişim sayfası
    for k in ('ozet', 'profil', 'belge', 'zimmet', 'egitim', 'isg', 'talimat', 'kurum', 'izin'):
        p.evaluate('k => { location.hash = k }', k)
        p.wait_for_timeout(100)
        olu = [h for h in p.eval_on_selector_all('a[href]', 'l => l.filter(a => a.offsetParent).map(a => a.getAttribute("href"))') if h.endswith('.dc.html') and not h.startswith(izinli)]
        assert not olu, (k, olu)
    # arama yalnız açabildiği sayfaları bulur
    p.locator('.sh-search input').fill('per')
    p.wait_for_timeout(200)
    assert 'Personel Listesi' not in p.inner_text('.sh-search') and 'Personel Kartı' not in p.inner_text('.sh-search')
    p.locator('.sh-search input').fill('görev')
    p.wait_for_selector('.sh-search a:has-text("Görevler")')
    assert p.evaluate('["Gorevler","Bildirimler","EgitimAkademisi","BenimSayfam"].map(x => BKY_KISA(x + ".dc.html"))') == ['/benim-sayfam?ekran=gorevler', '/benim-sayfam#kurum', '/benim-sayfam/gelisimim', '/benim-sayfam']
    p.locator('.sh-search input').fill('')
    p.locator('.sh-side .sh-mi:has-text("Bildirimler")').click()
    bekle(p, "location.pathname + location.hash === '/benim-sayfam#kurum'")
    p.wait_for_selector('#bs-panel-kurum')
    p.locator('.sh-side .sh-mi:has-text("Görevler")').click()
    p.wait_for_url(fx.BASE + '/benim-sayfam?ekran=gorevler', wait_until='commit')


def kart_ve_cikis(t):
    p, _ = t.ac(bf.BenimApi(), PERSONEL, '/benim-sayfam/kartim')
    p.wait_for_selector('#bs-panel-profil')
    p.click('.pmn .sh-user')
    m = p.locator('[role=menu][aria-label="Profil menüsü"]')
    assert [x.strip() for x in m.locator('[role=menuitem]').all_inner_texts()] == ['Personel kartım', 'Çalışma Sayfam', 'Yenilikler', 'Oturumu kapat']
    assert m.locator('a').evaluate_all('l => l.map(a => a.getAttribute("href"))') == ['/panel', '/yenilikler']
    cek(p, 'profil-menu', False)
    p.keyboard.press('Escape')
    m.wait_for(state='detached')
    p.click('.pmn .sh-user')
    m.get_by_text('Oturumu kapat').click()
    d = p.get_by_role('alertdialog', name='Oturumu kapat')
    cek(p, 'cikis', False)
    d.get_by_role('button', name='Vazgeç').click()
    d.wait_for(state='detached')
    assert not t.cikislar
    p.click('.pmn .sh-user')
    m.get_by_text('Oturumu kapat').click()
    d.get_by_role('button', name='Oturumu kapat').click()
    p.wait_for_url(fx.BASE + '/cikis', wait_until='commit')
    assert t.cikislar == [('POST', 'csrf=' + gf.CSRF)]


def amir(t):
    a = bf.BenimApi()
    a.onay = [onay_kaydi(), onay_kaydi(id=gf.kimlik('onay', '2'), first_name='Sora', last_name='Abe')]
    p, _ = t.ac(a, PERSONEL)
    p.locator('button[aria-label^="Onayınızı bekleyen izin: 2 kayıt"]:visible').first.click()
    k = p.locator('section[aria-label="Onayımı bekleyen izinler"]')
    k.wait_for()
    assert 'Mei Kimura' in k.inner_text() and 'Sora Abe' in k.inner_text()
    cek(p, 'amir-liste')
    k.get_by_role('button', name=re.compile('^Mei Kimura')).click()
    d = p.locator('[role=dialog]:has-text("Onay zinciri")')
    cek(p, 'amir-kart', False)
    assert 'Kalan yıllık izin' not in d.inner_text() and 'undefined' not in d.inner_text()
    d.get_by_role('button', name='Reddet').click()
    p.wait_for_selector('text=Ret gerekçesini yazın.')
    assert not a.yazmalar
    d.get_by_label('Karar notu').fill('Sayım haftası.')
    d.get_by_role('button', name='Reddet').click()
    p.wait_for_selector('text=Talep reddedildi.')
    assert a.yazmalar[-1] == ('PATCH', '/me/leave-approvals/' + gf.kimlik('onay', '1'), {'version': 1, 'action': 'reject', 'note': 'Sayım haftası.'})
    a.onay[0]['version'] = 2  # bu arada değişti
    k.get_by_role('button', name=re.compile('^Sora Abe')).click()
    d.get_by_role('button', name='Onayla').click()
    p.wait_for_selector('text=Karar kaydedilemedi')
    d.get_by_role('button', name='Onayla').click()
    p.wait_for_selector('text=Talep onaylandı, İK onayına gönderildi.')
    k.wait_for(state='detached')
    assert a.yazmalar[-1][2] == {'version': 2, 'action': 'approve'}


def ik_yoneticisi(t):
    p, _ = t.ac(bf.BenimApi(), IK)
    m = menu(p)
    assert m[:4] == ['Panel', 'Benim Sayfam', 'Görevler', 'Bildirimler'] and 'Personel Listesi' in m and 'Sistem Ayarları' in m and 'Yenilikler' not in m, m
    assert p.evaluate('BKY_KISA("PersonelListesi.dc.html")') == '/insan-kaynaklari/personel-listesi'
    a = p.locator('.sh-side .sh-mi:has-text("Personel Listesi")')
    a.dispatch_event('pointerdown', {'button': 1})
    assert a.get_attribute('href') == '/insan-kaynaklari/personel-listesi'  # orta ve sağ tık doğru adresi açar


def dar(t):
    a = bf.BenimApi()
    a.onay = [onay_kaydi()]
    p, _ = t.ac(a, PERSONEL, w=390, h=844)
    assert p.evaluate('document.documentElement.scrollWidth') <= 390
    cek(p, 'dar', False)
    p.click('.pmn .sh-user')
    k = p.locator('[role=menu][aria-label="Profil menüsü"]').bounding_box()
    assert k['x'] >= 0 and k['x'] + k['width'] <= 390, k
    p.keyboard.press('Escape')
    p.evaluate("location.hash = 'izin'")
    p.wait_for_selector('section[aria-label="Onayımı bekleyen izinler"]')
    assert p.evaluate('document.documentElement.scrollWidth') <= 390


def yetkiler():
    """Sıradan personel yalnız Benim Sayfam'ın dosyalarını alır; diğer ekranlar, sayfalar ve görseller kapalıdır."""
    import insan_kaynaklari as ik
    al = lambda c, y: c.get(y, base_url=fx.BASE).status_code  # noqa: E731
    c = uygulama(PERSONEL).test_client()
    for y in ['/benim-sayfam', '/benim-sayfam/kartim'] + [V + x for x in sorted(ik.KISISEL_VARLIK)] + [V + 'fonts/inter-latin-400-normal.woff2'] + [V + 'ekran/' + d + '.' + u for d in ik.KISISEL for u in ('html', 'js', 'css')]:
        assert al(c, y) == 200, y
    for d in sorted(ik.DOSYALAR - ik.KISISEL):
        assert al(c, V + 'ekran/' + d + '.html') == 403, d
    for y in ['/insan-kaynaklari/' + a for a in ik.ADRES_DOSYA] + [V + 'gorsel/kisiler.png', V + 'gorsel/kisiler-2.png', V + 'fonts-x']:
        assert al(c, y) == 403, y
    assert al(c, V + 'fonts/../../__init__.py') in (403, 404) and al(c, V + 'fonts/%2e%2e/%2e%2e/api.py') in (403, 404)
    r = uygulama(PERSONEL).test_client().get('/benim-sayfam', base_url=fx.BASE)
    assert 'data-gor="calisan"' in r.text and r.headers['Cache-Control'] == 'no-store' and "form-action 'self'" in r.headers['Content-Security-Policy']
    assert 'data-gor' not in uygulama(IK).test_client().get('/benim-sayfam', base_url=fx.BASE).text
    y = uygulama(set()).test_client()
    assert y.get('/benim-sayfam', base_url=fx.BASE).location.endswith('/panel') and al(y, V + 'gercek.js') == 403
    o = uygulama(None).test_client()
    assert o.get('/benim-sayfam', base_url=fx.BASE).location.endswith('/giris') and al(o, V + 'gercek.js') == 302
    k = uygulama(PERSONEL, acik=False).test_client()  # anahtar kapalı: eski sayfa, modül dosyaları yok
    assert 'live-home.js' in k.get('/benim-sayfam', base_url=fx.BASE).text and al(k, V + 'gercek.js') == 404
    assert 'self-tasks' in uygulama(PERSONEL).test_client().get('/benim-sayfam?ekran=gorevler', base_url=fx.BASE).text


def main():
    secim = [x for x in sys.argv[1:] if x in globals()]
    if not secim:
        yetkiler()
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Tarayici(b)
        for f in (personel, kart_ve_cikis, amir, ik_yoneticisi, dar):
            if not secim or f.__name__ in secim:
                f(t)
        assert not t.hata, t.hata
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
