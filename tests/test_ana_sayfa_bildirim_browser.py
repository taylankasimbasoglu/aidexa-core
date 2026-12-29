"""GRV-K25–K28: ana sayfada gruplu bildirimler, "Görevlere ekle" ve zil hareketi (sentetik veri; gerçek CSP)."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402

CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'none'; frame-ancestors 'none'"
UC = '/panel/people-v1/me/bildirimler'


def satir(a, metin, tur, simge, gorev='yok', okundu=False, **k): return {'anahtar': a, 'metin': metin, 'baslik': k.pop('baslik', metin), 'tur': tur, 'simge': simge, 'zaman': '2026-12-29T08:30:00+00:00', 'okundu': okundu, 'gorev': gorev, **k}
def veri(ekle=True):
    g = [{'id': 'gorevler', 'ad': 'Görevler', 'satirlar': [satir('g1', 'Haruto Sato size “Arşiv sayımı” görevini verdi · kabulünüz bekleniyor', 'Kabul ve onay', 'onay', 'gorevim', adres='/benim-sayfam?ekran=gorevler#gorev-1'), satir('g2', '“Aylık rapor” görevinin süresi doldu (son tarih 27.12.2026)', 'Süresi geçti', 'gecikme', 'gorevim'),
                                                           satir('g3', 'Verdiğiniz “Araç bakım listesi” görevi tamamlandı', 'Kabul ve onay', 'onay', baslik='Araç bakım listesi')]},
         {'id': 'takvim', 'ad': 'Takvim', 'satirlar': [satir('t1', 'Yangın tatbikatı <b>x</b> · 30.12.2030', 'Takvim', 'takvim', baslik='Yangın tatbikatı', son='2030-12-30'), satir('t2', 'Performans görüşmesi · 05.01.2031', 'Takvim', 'takvim', 'eklendi', True)]},
         {'id': 'sosyal', 'ad': 'Sosyal', 'satirlar': [satir('s1', 'Yeni servis saatleri', 'Duyuru', 'sosyal', ek='İdari İşler · Servisler 08.10’da kalkar.')]}]
    if not ekle:
        for x in g:
            for s in x['satirlar']: s.pop('gorev')
    return {'gorevlereEkle': ekle, 'acikGorev': 4, 'gruplar': g}


class Sunucu:
    def __init__(self, ekle=True): self.v, self.yazma, self.okuma, self.hata = veri(ekle), [], [], None
    def yanit(self):
        for g in self.v['gruplar']: g['okunmamis'] = sum(not s['okundu'] for s in g['satirlar'])
        return {**self.v, 'okunmamis': sum(g['okunmamis'] for g in self.v['gruplar'])}
    def bul(self, d): return [s for g in self.v['gruplar'] if g['id'] == d['grup'] for s in g['satirlar'] if d['anahtar'] in (None, s['anahtar'])]
    def uc(self, r):
        q = r.request
        if q.method != 'GET':
            assert q.headers['x-csrf-token'] == fx.CSRF; d = json.loads(q.post_data); self.yazma.append((q.method, q.url[len(fx.BASE):], d))
            if self.hata: return r.fulfill(status=409, content_type='application/json', body=json.dumps({'error': self.hata}))
            for s in self.bul(d): s['okundu'] = True; s.update({'gorev': 'eklendi'} if q.method == 'POST' else {})
        else: self.okuma.append(1)
        r.fulfill(status=200, content_type='application/json', body=json.dumps(self.yanit()))


def sayi(p, n):
    """Zildeki sayı n olana kadar bekler (None: herhangi bir sayı). Sayfanın güvenlik kuralı metinle bekleme işlevine izin vermez."""
    for _ in range(100):
        s = p.locator('#navUnread').text_content()
        if s and n in (None, s): return
        p.wait_for_timeout(50)
    raise AssertionError((n, s))


def main():
    cek = os.getenv('RESIM')
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox']); hatalar = []
        def ac(s, yol='/panel', saat=False, **k):
            p = b.new_context(viewport=k.pop('viewport', {'width': 1280, 'height': 960}), device_scale_factor=2 if cek else 1, timezone_id='Europe/Istanbul', **k).new_page()
            if saat: p.clock.install()
            p.on('pageerror', lambda e: hatalar.append(str(e))); p.on('console', lambda m: 'Content Security Policy' in m.text and hatalar.append(m.text))
            dosya = {'/panel/people-v1/gorevler/dosya/tarih-secici.' + u: (lambda r, u=u, t=t: r.fulfill(status=200, content_type=t, body=(fx.STATIC / f'tarih-secici.{u}').read_text(encoding='utf-8'))) for u, t in (('js', 'text/javascript'), ('css', 'text/css'))}
            ic = fx.make_handler(fx.make_context(fx.default_grants()), [], s.yanit(), {UC: s.uc, UC + '/gorev': s.uc, **dosya})
            def yonlendir(r):
                asil = r.fulfill
                if r.request.resource_type == 'document' and '/benim-sayfam' not in r.request.url:  # Benim Sayfam'ın kendi güvenlik kuralı vardır
                    r.fulfill = lambda **a: asil(**{**a, 'headers': {'Content-Security-Policy': CSP}})
                return ic(r)
            p.route(fx.BASE + '/**', yonlendir); p.goto(fx.BASE + yol); p.wait_for_selector('#nav .navbutton'); sayi(p, None); return p
        resim = lambda p, ad, **k: cek and (p.wait_for_timeout(400), p.screenshot(path=f'{cek}/{ad}.png', **k))

        # 1) Sol menü: gruplar ve sayılar; açık/kapalı seçimi hatırlanır; zil aynı toplamı gösterir ve hareket eder
        s = Sunucu(); p = ac(s); menu = p.locator('#noticeNav'); assert [x.split('\n') for x in menu.locator('button').all_inner_texts()] == [['Görevler', '3'], ['Takvim', '1'], ['Sosyal', '1']]
        assert p.inner_text('#navUnread') == '5' == p.inner_text('.taskrow .count') and p.locator('.kpi strong').nth(2).inner_text() == '4'
        zil = p.locator('.bellbutton'); assert zil.get_attribute('aria-label') == 'Bildirimler, 5 okunmamış'; ad = lambda q=p: q.evaluate("getComputedStyle(document.querySelector('.bellbutton svg')).animationName"); assert ad() == 'bell-new, bell-wait', ad()
        resim(p, '1-menu', clip={'x': 0, 'y': 0, 'width': 640, 'height': 560})
        ok = p.locator('[data-notice-toggle]'); ok.click(); assert menu.is_hidden() and ok.get_attribute('aria-expanded') == 'false'; p.reload(); sayi(p, '5'); assert menu.is_hidden() and ad() == 'bell-wait'; ok.click(); assert menu.is_visible()  # bilinen bildirim yeniden çalmaz
        s.v['gruplar'][2]['satirlar'].append(satir('s2', 'Mei Nakamura yaşam haberinizi kutladı', 'Sosyal', 'sosyal')); p.reload(); sayi(p, '6'); assert 'bell-new' in ad()

        # 2) Zile basınca gruplu pencere; menüden grup açılır; metin HTML sayılmaz
        zil.click(); p.wait_for_selector('#detailModal.show'); assert p.locator('.notice-group h3').all_inner_texts() == ['Görevler · 3 okunmamış', 'Takvim · 1 okunmamış', 'Sosyal · 2 okunmamış'] and '<b>x</b>' in p.inner_text('#modalBody')
        assert p.locator('.notice-state', has_text='Zaten görevinizde').count() == 2 and p.locator('.notice-state', has_text='Görevlere eklendi').count() == 1 and p.locator('[data-notice-add]').count() == 4; resim(p, '2-pencere')
        p.click('[data-notice-tab="takvim"]'); assert p.locator('.notice-group').count() == 1 and p.evaluate('document.activeElement.dataset.noticeTab') == 'takvim'
        p.keyboard.press('Escape'); p.wait_for_selector('#detailModal', state='hidden'); menu.locator('button', has_text='Sosyal').click(); p.wait_for_selector('#detailModal.show'); assert p.locator('.notice-group').get_attribute('aria-label') == 'Sosyal'
        p.locator('[data-notice-read="s1"]').click(); sayi(p, '5'); assert s.yazma[-1] == ('PUT', UC, {'grup': 'sosyal', 'anahtar': 's1'}) and p.locator('[data-notice-read="s1"] .notice-more.open').count() == 1

        # 3) Görevlere ekle: ad ve tarih dolu gelir; hata pencerede kalır; ekleyince satır değişir
        p.click('[data-notice-tab=""]'); p.click('[data-notice-add="t1"]'); f = p.locator('.notice-form'); f.wait_for(); assert p.input_value('#noticeName') == 'Yangın tatbikatı' and f.locator('.tarih input').input_value() == '30.12.2030' and p.input_value('#noticePriority') == 'normal'; resim(p, '3-ekle')
        n = len(s.yazma); f.get_by_role('button', name='Vazgeç').click(); assert len(s.yazma) == n and p.evaluate('document.activeElement.dataset.noticeRead') == 't1'
        p.click('[data-notice-add="t1"]'); p.fill('#noticeName', '  '); f.get_by_role('button', name='Görevlere ekle').click(); assert len(s.yazma) == n and f.locator('[role=alert]').inner_text() == 'Görev adını yazın.'
        # KAR-055: pencere yana yaslanır, arkadaki ana sayfa kullanılır; yazılmış bilgi habersiz silinmez
        m = p.locator('#detailModal'); m.get_by_role('button', name='Sağa yasla').click(); assert p.locator('.modal-backdrop').is_hidden(); p.locator('.pd-soru').wait_for(state='detached'); m.get_by_role('button', name='Eski yerine al').click(); assert p.locator('.modal-backdrop').is_visible()
        s.hata = 'Çok sayıda açık göreviniz var'; p.fill('#noticeName', 'Tatbikata hazırlan'); p.select_option('#noticePriority', 'urgent'); f.get_by_role('button', name='Görevlere ekle').click(); f.get_by_text('Çok sayıda açık').wait_for(); s.hata = None
        f.get_by_role('button', name='Görevlere ekle').click(); p.locator('.notice', has_text='Yangın tatbikatı').get_by_text('Görevlere eklendi').wait_for(); assert p.locator('.pd-cubuk').count() == 0; assert s.yazma[-1] == ('POST', UC + '/gorev', {'grup': 'takvim', 'anahtar': 't1', 'baslik': 'Tatbikata hazırlan', 'son': '2030-12-30', 'oncelik': 'urgent'}); assert p.locator('#noticeNav [data-notice-count="takvim"]').is_hidden()
        p.click('[data-notice-add="g3"]'); f.wait_for(); assert f.locator('.tarih input').input_value() == p.evaluate("new Date().toLocaleDateString('tr-TR',{day:'2-digit',month:'2-digit',year:'numeric',timeZone:'Europe/Istanbul'})"); f.get_by_role('button', name='Vazgeç').click()

        # 4) Tümü okununca zil durur; bildirime basınca göreve gider
        p.click('[data-notice-readall="sosyal"]'); sayi(p, '3'); p.click('[data-notice-read="g1"]'); p.wait_for_url('**/benim-sayfam?ekran=gorevler#gorev-1'); assert s.yazma[-1][2] == {'grup': 'gorevler', 'anahtar': 'g1'}
        for g in s.v['gruplar']:
            for x in g['satirlar']: x['okundu'] = True
        p.goto(fx.BASE + '/panel'); sayi(p, '0'); assert p.locator('#navUnread').is_hidden() and ad() == 'none'; p.close()

        # 4b) Sayfa yenilenmeden hepsi okununca da zil durur; yeniden çizimde odak satırda kalır; boş duran sekme yoklamaz
        s = Sunucu(); p = ac(s, saat=True); assert 'bell-new' in ad(p); n0 = len(s.okuma)
        p.locator('.bellbutton').click(); p.wait_for_selector('#detailModal.show'); p.clock.run_for(1000); p.wait_for_timeout(400); p.locator('[data-notice-read="t1"]').focus(); p.mouse.move(300, 300); p.clock.run_for(181000); p.wait_for_timeout(200); assert (len(s.okuma) - n0, p.evaluate('document.activeElement.dataset.noticeRead')) == (1, 't1'), (len(s.okuma) - n0, p.evaluate('document.activeElement.outerHTML.slice(0,200)'))
        p.clock.run_for(600000); p.wait_for_timeout(200); assert len(s.okuma) == n0 + 1, len(s.okuma)
        for g, n in (('gorevler', '2'), ('takvim', '1'), ('sosyal', '0')): p.click(f'[data-notice-readall="{g}"]'); sayi(p, n)
        assert ad(p) == 'none'; p.close()

        # 5) Yeni Görevler kapalıyken düğme yok; hareketi azalt seçiliyse zil sallanmaz
        p = ac(Sunucu(False), '/bildirim', reduced_motion='reduce'); p.locator('.notice').first.wait_for(); assert p.locator('[data-notice-add],.notice-state').count() == 0 and p.evaluate("getComputedStyle(document.querySelector('.bellbutton svg')).animationName") == 'none'; p.close()

        # 6) Telefon ve daraltılmış menü
        p = ac(Sunucu(), '/bildirim', viewport={'width': 390, 'height': 844}); p.locator('.notice').first.wait_for(); assert p.evaluate('document.documentElement.scrollWidth') <= 390 and p.evaluate("(m=>m.scrollWidth<=m.clientWidth)(document.getElementById('modalBody'))") and p.locator('#noticeNav').is_hidden(); resim(p, '4-telefon'); p.close()
        p = ac(Sunucu()); p.evaluate("document.getElementById('toggle').click()"); assert p.locator('#noticeNav').is_hidden() and p.locator('[data-notice-toggle]').is_hidden(); p.close()

        # 7) GRV-K29: Görevler satırı; alt menü ilk girişte kapalı, seçim hatırlanır, bölümler doğrudan açılır, simge yeni sekme açar
        p = ac(Sunucu()); ok, alt, tab = p.locator('[data-task-toggle]'), p.locator('#taskNav'), p.locator('.grouptab[data-newtab-mod=gorevler]'); y = lambda e: (lambda k: k['y'] + k['height'] / 2)(e.bounding_box())
        satiri = p.locator('.navbutton[title="Görevler"]'); assert ok.is_visible() and ok.get_attribute('aria-expanded') == 'false' and alt.is_hidden() and abs(y(ok) - y(satiri)) < 2 and abs(y(tab) - y(satiri)) < 2
        diger = p.locator('.groupbutton').first; assert abs(tab.bounding_box()['x'] - p.locator('.grouprow:has(.groupbutton) .grouptab').first.bounding_box()['x']) < 2 and abs(ok.bounding_box()['x'] - diger.locator('.chev').bounding_box()['x']) < 4
        ok.click(); assert alt.is_visible() and ok.get_attribute('aria-expanded') == 'true' and alt.locator('button').all_inner_texts() == ['Bugün', 'Tüm görevler', 'Görev takvimi', 'Gelen görevler', 'Ekip görevleri', 'Kabul ve onay', 'Raporlar']
        tab.hover(); p.wait_for_timeout(200); assert p.locator('.grouptab:hover .grouptab-tip').inner_text() == 'Görevler – yeni sekmede aç'; resim(p, '10-gorevler-menu', clip={'x': 0, 'y': 0, 'width': 300, 'height': 900})
        p.reload(); sayi(p, '5'); assert alt.is_visible()
        p.context.route(fx.BASE + '/**', lambda r: r.fulfill(status=200, content_type='text/html', body='<title>Görevler</title>'))  # yeni sekme
        with p.expect_popup() as acilan: tab.click()
        assert acilan.value.evaluate('window.name') == 'aidexa-mod-gorevler' and p.url.endswith('/panel'); acilan.value.wait_for_url('**/benim-sayfam?ekran=gorevler'); acilan.value.close()
        p.evaluate("document.getElementById('toggle').click()"); assert alt.is_hidden() and ok.is_hidden() and tab.is_hidden(); p.evaluate("document.getElementById('toggle').click()"); assert alt.is_visible()
        alt.get_by_text('Kabul ve onay').click(); p.wait_for_url('**/benim-sayfam?ekran=gorevler#bolum-onay'); p.goto(fx.BASE + '/panel'); sayi(p, '5'); satiri.click(); p.wait_for_url('**/benim-sayfam?ekran=gorevler'); p.close()
        # Yeni Görevler kapalıysa ok ve bölümler yok, yazı ve yeni sekme simgesi çalışır
        p = ac(Sunucu(False)); assert p.locator('[data-task-toggle]').is_hidden() and p.locator('#taskNav').is_hidden() and p.locator('.grouptab[data-newtab-mod=gorevler]').is_visible(); p.close()
        assert hatalar == [], hatalar; b.close()
    print('PASS ana sayfa bildirimleri')


if __name__ == '__main__': main()
