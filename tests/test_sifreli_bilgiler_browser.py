"""A-272: Admin › Şifreli bilgiler. Ekran gerçek dosyalardan; yedek dosyası gerçek modülle kilitlenir ve denetlenir. Anahtar ve kişiler sentetik."""
import base64, json, os, sys, tempfile
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import marka_fixture
from aidexa_people import anahtar_yedek as Y

root = Path(__file__).resolve().parents[1]; portal = root / 'portal'; static = root / 'aidexa_people/static'; P = '/panel/people-v1/admin/'; PAROLA = 'deneme parolası 42'
CTX = {'csrf': 'csrf-test-token-0123456789abcdef', 'links': [], 'name': 'Yönetici', 'users': [], 'apps': [], 'roles': [], 'mfa': {}}
KISI = [{'subject': 's-1', 'name': 'Ren Kobayashi', 'title': 'İK Müdürü', 'unit': None}, {'subject': 's-2', 'name': 'Yui Nakamura', 'title': 'İK Uzmanı', 'unit': 'Merkez'}]


class Sahte:
    def __init__(self):
        self.k = [os.urandom(32)]; self.taze = False; self.suresi_doldu = False; self.yazma = []; self.kisi = []; self.vekil = []; self.gorev = None; self.rolden = False
        self.durum = {'calisiyor': True, 'neden': None, 'yedek': None, 'denetim': None, 'eskiYedek': False}; self.bild = [{'id': 1, 'kind': 'hassas.yedek_yok', 'message': Y.HATIRLATMA['hassas.yedek_yok'], 'created_at': '2026-12-27T08:00:00+00:00'}]
        self.gor = [{'id': 300 - i, 'at': '2026-12-27T09:%02d:00+00:00' % (59 - i), 'actor_ad': 'Ren Kobayashi', 'subject_ad': 'Haruto Sato', 'alan_ad': 'IBAN', 'alan': 'iban'} for i in range(25)]
    def cevap(self, m, yol, g):
        if m == 'GET' and yol == P + 'sifreli': return 200, {'durum': self.durum, 'bugun': '2026-12-27', 'gorev': self.gorev, 'kisiler': self.kisi, 'vekiller': self.vekil, 'rolden': self.rolden, 'bildirimler': self.bild, 'taze': self.taze}
        if m == 'GET' and yol == P + 'yetki': return 200, {'people': KISI}
        if m == 'GET' and yol == P + 'hassas/goruntulemeler': return 200, {'items': self.gor}
        self.yazma.append((m, yol, g))
        if yol == P + 'sifreli/yedek':
            if self.suresi_doldu: self.taze = self.suresi_doldu = False; return 403, {'error': 'Tek kullanımlık şifrenizi yeniden girmeniz gerekiyor', 'code': 'yeniden_dogrula'}
            self.durum = {**self.durum, 'yedek': '2026-12-27T10:05:00+00:00', 'denetim': None}; self.bild = [{'id': 2, 'kind': 'hassas.yedek', 'message': 'Şifreli bilgilerin anahtar yedeği alındı: Ren Kobayashi · 27.12.2026 13:05', 'created_at': '2026-12-27T10:05:00+00:00'}]
            return 200, Y.kilitle(self.k, g['parola'])
        if yol == P + 'sifreli/denetle':
            try: ok = Y.coz(base64.b64decode(g['dosya']), g['parola']) == self.k
            except Y.Acilamadi as e: return 200, {'dogru': False, 'ileti': str(e)}
            self.durum = {**self.durum, 'denetim': {'dogru': ok, 'at': '2026-12-27T10:06:00+00:00'}}; return 200, {'dogru': ok, 'ileti': 'Yedek doğru. Sunucudaki anahtarla aynı.' if ok else 'Bu yedek sunucudaki anahtarla aynı değil. Yeni bir yedek alın.'}
        if '/sifreli/kisi/' in yol:
            k = next(x for x in KISI if x['subject'] == g['subject']); self.gorev = {'etkin': True, 'yaz': True, 'saglik': False, 'birimli': False}
            self.kisi.append({'id': yol.rsplit('/', 1)[-1], **k, 'unit': None, 'starts': g['baslangic'], 'ends': None, 'version': 1, 'health': g['saglik']}); return 200, {}
        if '/duty-assignments/' in yol: self.kisi = [x for x in self.kisi if x['id'] != yol.rsplit('/', 1)[-1]]; return 200, {}
        if yol.endswith('/read'): self.bild = []; return 200, {}
        return 404, {'error': 'yok'}


def main():
    cek = os.environ.get('SIFRELI_CEKIM')
    with sync_playwright() as w, tempfile.TemporaryDirectory() as t:
        b = w.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH', '/usr/bin/chromium'), args=['--no-sandbox']); hatalar = []; a = Sahte(); yon = []
        D = {'/admin': (portal / 'admin.html', 'text/html'), '/portal-v127/ui.css': (portal / 'ui.css', 'text/css'), **{'/portal-admin-v128/' + n: (portal / n, 'text/css' if n.endswith('css') else 'text/javascript') for n in ('admin.js', 'yetki.js', 'sifreli.js', 'admin.css')},
             **{'/portal-admin-v128/' + n: (static / n, 'text/css' if n.endswith('css') else 'text/javascript') for n in ('ui-kit.css', 'ui-kit.js', 'field-help-texts.js', 'searchable-select.js', 'aidx-icons.js')}}
        def yanit(r):
            u = urlparse(r.request.url).path
            if u == '/giris/yeniden-dogrula':  # giriş ekranı: tek kullanımlık şifre girildi, yönetime dönüldü
                yon.append(urlparse(r.request.url).query); a.taze = True; return r.fulfill(status=302, headers={'Location': 'https://portal.test/admin'})
            if u in D: return r.fulfill(status=200, content_type=D[u][1], headers={'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'"}, body=D[u][0].read_text(encoding='utf-8'))
            if u.endswith('/api/context'): return r.fulfill(status=200, content_type='application/json', body=json.dumps(CTX))
            if u.startswith(P):
                if r.request.method != 'GET': assert r.request.headers.get('x-csrf-token') == CTX['csrf']
                k, g = a.cevap(r.request.method, u, r.request.post_data_json if r.request.method != 'GET' else None)
                if isinstance(g, bytes): return r.fulfill(status=k, headers={'Content-Type': 'application/octet-stream', 'Content-Disposition': 'attachment; filename=aidexa-anahtar-yedegi-2026-12-27.yedek'}, body=g)
                return r.fulfill(status=k, content_type='application/json', body=json.dumps(g))
            if marka_fixture.sun(r): return
            r.fulfill(status=404, body='')
        ctx = b.new_context(viewport={'width': 1440, 'height': 1000}, device_scale_factor=2 if cek else 1, accept_downloads=True, timezone_id='UTC'); p = ctx.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: hatalar.append(str(e))); p.route('https://portal.test/**', yanit)
        p.on('console', lambda m: hatalar.append(m.text) if 'Content Security Policy' in m.text else None)
        resim = lambda ad, **k: cek and p.screenshot(path='%s/%s.png' % (cek, ad), **k)
        G, dlg = p.locator('#admPanel'), p.locator('#admDialog'); dug = lambda ad: G.get_by_role('button', name=ad, exact=True); pd = lambda ad: dlg.locator('form').get_by_role('button', name=ad, exact=True)
        p.goto('https://portal.test/admin'); L = p.locator('.nav[data-tab]').all_inner_texts(); i = [x.strip() for x in L].index('Roller ve yetkiler'); assert L[i + 1].strip() == 'Şifreli bilgiler', L
        # 1) İlk durum: yedek yok uyarısı bir kez; anahtarı gösteren, silen, değiştiren düğme yok
        p.get_by_role('button', name='Şifreli bilgiler').click(); G.get_by_text('Kurulu ve çalışıyor').wait_for(); G.get_by_text('Haruto Sato').first.wait_for()
        assert G.get_by_text('Anahtarın yedeği yok.').count() == 1 and G.locator('.sif-b').count() == 0 and G.get_by_text('Hiç alınmadı').count() == 1
        assert set(x.strip() for x in G.get_by_role('button').all_inner_texts()) == {'Yedek al', 'Yedeği denetle', 'Kişi ekle', 'Daha eskiler'}, G.get_by_role('button').all_inner_texts()
        assert G.locator('.sif-tam').nth(1).locator('tbody tr').count() == 20 and '27.12.2026 12:59' in G.inner_text(); resim('1-ilk-durum', full_page=True)
        dug('Daha eskiler').click(); assert G.locator('.sif-tam').nth(1).locator('tbody tr').count() == 25 and dug('Daha eskiler').count() == 0
        # 2) Taze giriş yok: önce tek kullanımlık şifre, dönünce parola penceresi kendiliğinden açılır; adreste ve saklama alanında parola yok
        dug('Yedek al').click(); pd('Devam et').wait_for(); assert dlg.locator('input').count() == 0 and a.yazma == []; resim('2-once-dogrulama'); pd('Devam et').click()
        dlg.get_by_label('Yedek parolası', exact=False).first.wait_for(); assert yon == ['next=/admin'] and p.evaluate('sessionStorage.length+localStorage.length') == 0; resim('3-yedek-parolasi')
        ilk, son = dlg.locator('input[type=password]').nth(0), dlg.locator('input[type=password]').nth(1)
        ilk.fill('kisa'); son.fill('kisa'); pd('Yedeği indir').click(); assert a.yazma == []
        ilk.fill(PAROLA); son.fill(PAROLA + 'x'); pd('Yedeği indir').click(); dlg.get_by_text('İki parola aynı değil.').wait_for(); assert a.yazma == []
        # 3) Süre pencere açıkken dolarsa sunucu reddeder, doğrulama yeniden istenir
        a.suresi_doldu = True; son.fill(PAROLA); pd('Yedeği indir').click(); pd('Devam et').wait_for(); pd('Devam et').click(); pd('Yedeği indir').wait_for(); assert len(yon) == 2 and ilk.input_value() == ''
        ilk.fill(PAROLA); son.fill(PAROLA)
        with p.expect_download() as ind: pd('Yedeği indir').click()
        f = Path(t, ind.value.suggested_filename); ind.value.save_as(f); assert f.name == 'aidexa-anahtar-yedegi-2026-12-27.yedek' and Y.coz(f.read_bytes(), PAROLA) == a.k
        dlg.get_by_text('Dosyayı iki ayrı yerde saklayın.').wait_for(); resim('4-yedek-indi'); assert G.get_by_text('Anahtarın yedeği yok.').count() == 0 and '27.12.2026 13:05' in G.inner_text()
        # 4) Denetim: yanlış parola, doğru dosya, değişmiş anahtar
        pd('Yedeği denetle').click(); d = dlg.locator('input[type=file]'); d.set_input_files(str(f)); par = dlg.locator('input[type=password]')
        par.fill('yanlis parola'); pd('Denetle').click(); dlg.get_by_text('parola yanlış veya dosya bozuk').wait_for(); assert G.get_by_text('Yedek doğru', exact=True).count() == 0
        par.fill(PAROLA); assert dlg.get_by_text('parola yanlış').is_hidden(); pd('Denetle').click(); dlg.get_by_text('Yedek doğru. Sunucudaki anahtarla aynı.').wait_for(); G.get_by_text('Yedek doğru', exact=True).wait_for(); resim('5-yedek-dogru')
        gercek, a.k = a.k, [os.urandom(32)]; pd('Denetle').click(); dlg.get_by_text('aynı değil. Yeni bir yedek alın.').wait_for(); a.k = gercek; pd('Kapat').click(); dlg.wait_for(state='hidden'); p.wait_for_timeout(100); assert par.input_value() == ''
        a.durum['denetim'] = {'dogru': True, 'at': '2026-12-27T10:06:00+00:00'}
        # 5) Bildirim okundu
        n = G.get_by_role('button', name='Okundu: Şifreli bilgilerin anahtar yedeği alındı'); n.click(); G.locator('.sif-b').wait_for(state='detached'); assert a.yazma[-1][1] == P + 'theme/notifications/2/read'
        # 6) Kişi ekle: sağlık kapalı gelir; kaldırma onay ister
        dug('Kişi ekle').click(); s = dlg.locator('select[aria-label="Kişi"]'); s.select_option('s-1', force=True); sw = dlg.get_by_role('switch'); assert sw.get_attribute('aria-checked') == 'false'; resim('6-kisi-ekle'); pd('Kişiyi ekle').click(); G.get_by_text('Ren Kobayashi').first.wait_for()
        assert a.yazma[-1][2] == {'subject': 's-1', 'saglik': False, 'baslangic': '2026-12-27'}, a.yazma[-1]
        dlg.wait_for(state='hidden'); dug('Kişi ekle').click(); dlg.wait_for(); assert s.locator('option').count() == 2; s.select_option('s-2', force=True); sw.click(); pd('Kişiyi ekle').click(); k = G.locator('.sif-tam').first; k.get_by_text('Yui Nakamura').wait_for(); assert a.yazma[-1][2]['saglik'] is True
        assert 'Görmez' in k.locator('tr', has_text='Ren Kobayashi').inner_text() and 'Görmez' not in k.locator('tr', has_text='Yui Nakamura').inner_text();  resim('7-dolu-ekran', full_page=True)
        k.get_by_role('button', name='Kaldır: Ren Kobayashi').click(); o = p.get_by_role('dialog').filter(has_text='kaldırılsın mı?'); o.wait_for(); y = len(a.yazma); resim('8-kaldir'); o.get_by_role('button', name='Vazgeç').click(); assert len(a.yazma) == y
        k.get_by_role('button', name='Kaldır: Ren Kobayashi').click(); o.get_by_role('button', name='Kaldır').click(); k.get_by_text('Ren Kobayashi').wait_for(state='detached'); assert a.yazma[-1][0] == 'PATCH' and a.yazma[-1][2] == {'version': 1}
        # 7) Vekil ve rol notu; anahtar yoksa yedek düğmesi yok; bağlantıyla doğrudan açılır; dar ekranda taşma yok
        a.vekil = [{'deputy': 's-9', 'name': 'Haruto Sato', 'title': 'Uzman', 'principal_name': 'Yui Nakamura', 'yaz': False, 'ends': '2027-01-05'}]; a.rolden = True; a.durum = {'calisiyor': False, 'neden': 'Hassas bilgiler kapalı: şifreleme anahtarı kurulmamış', 'yedek': None, 'denetim': None, 'eskiYedek': False}
        p.goto('about:blank'); p.goto('https://portal.test/admin#sifreli'); G.get_by_text('Çalışmıyor').wait_for(); assert dug('Yedek al').count() == 0 and 'Yui Nakamura yerine vekil' in G.inner_text() and 'Kim neyi görür?' in G.inner_text() and G.locator('tr', has_text='yerine vekil').get_by_role('button').count() == 0
        p.set_viewport_size({'width': 390, 'height': 844}); assert p.evaluate('document.documentElement.scrollWidth') <= 390, p.evaluate('document.documentElement.scrollWidth'); resim('9-telefon', full_page=True)
        assert PAROLA not in p.content() and hatalar == [], hatalar
        # 8) Ana sayfa › Bildirimler: yöneticiye anahtar bildirimi görünür ve ekrana götürür; metin HTML sayılmaz
        import portal_v10_fixture as fx
        for liste, sayi in (([{'id': 7, 'kind': 'hassas.denetim_zamani', 'message': 'Yedek üç aydır denetlenmedi <b>x</b>', 'created_at': '2026-12-27T08:00:00+00:00'}], 1), (None, 0)):
            q = b.new_page(viewport={'width': 1600, 'height': 1000}, device_scale_factor=2 if cek else 1); q.on('pageerror', lambda e: hatalar.append(str(e)))
            q.route(fx.BASE + '/**', fx.make_handler(fx.make_context(fx.default_grants()), [], {'status': 'linked', 'social': {'unread': 0}, 'calendarInbox': [], **({'adminNotices': liste} if liste else {})}))
            q.route(fx.BASE + '/admin', lambda r: r.fulfill(status=200, content_type='text/html', body='<p>Admin</p>')); q.goto(fx.BASE + '/bildirim'); q.locator('#modalBody .zl-suz').first.wait_for(); n = q.locator('#modalBody [data-bildirim^="yonetim/"] .zl-ana'); assert n.count() == sayi and q.locator('#modalBody .zl-suz', has_text='Yönetim').count() == sayi == q.locator('[data-notice-open="yonetim"]').count()
            if sayi: n.wait_for(); assert '<b>x</b>' in n.inner_text(); q.wait_for_timeout(400); cek and q.screenshot(path=cek + '/10-ana-sayfa-bildirim.png'); n.click(); q.wait_for_url('**/admin#sifreli')
            q.close()
        assert hatalar == [], hatalar
        b.close()
    print('PASS sifreli bilgiler')


if __name__ == '__main__': main()
