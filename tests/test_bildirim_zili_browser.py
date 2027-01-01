"""KAR-062: ortak bildirim zili. Ana sayfa, İnsan Kaynakları ve İSG'de aynı zil; pencere, süzme, okunmadı yap, sonra hatırlat, ayarlar, haber kartı (sentetik veri, gerçek CSP)."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'portal')]
import ik_benim_fixture as bf  # noqa: E402
import insan_kaynaklari as ik  # noqa: E402
import insan_kaynaklari_fixture as ix  # noqa: E402
import isg_modulu  # noqa: E402
import marka_fixture  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

UC = '/panel/people-v1/me/bildirimler'
CEK = os.getenv('RESIM')


def satir(a, metin, simge, modul, gun='2026-12-29T08:30:00+00:00', acil=False, okundu=False, **k):
    return {'anahtar': a, 'metin': metin, 'baslik': metin, 'tur': modul, 'simge': simge, 'zaman': gun, 'okundu': okundu, 'acil': acil, 'modul': modul, 'gorev': 'yok', **k}


class Api:
    """Sunucunun bildirim_merkezi davranışının küçük örneği."""
    def __init__(self):
        self.g = [['gorevler', 'Görevler', [satir('g1', 'Haruto Sato size “Arşiv sayımı” görevini verdi · kabulünüz bekleniyor', 'onay', 'Görevler', acil=True, gorev='gorevim', adres='/benim-sayfam?ekran=gorevler#gorev-1'), satir('g2', '“Aylık rapor” görevinin süresi doldu', 'gecikme', 'Görevler', '2026-12-28T06:00:00+00:00', True, gorev='gorevim')]],
                  ['takvim', 'Takvim', [satir('t1', 'Yangın tatbikatı <b>x</b> · 30.12.2030', 'takvim', 'İnsan Kaynakları', son='2030-12-30'), satir('t2', 'Performans görüşmesi · 05.01.2031', 'takvim', 'İnsan Kaynakları', '2026-12-28T10:00:00+00:00', okundu=True)]],
                  ['sosyal', 'Sosyal', [satir('s1', 'Yeni servis saatleri', 'sosyal', 'Benim Sayfam', '2026-12-27T10:00:00+00:00', ek='Servisler 08.10’da kalkar.')]],
                  ['yonetim', 'Yönetim', [satir('ik-izin:1', '2 izin talebi İK onayı bekliyor', 'onay', 'İnsan Kaynakları', acil=True, adres='/insan-kaynaklari/bildirimler')]]]
        self.ayar, self.ertelenen, self.yazma, self.okuma, self.hata = {'sus': None, 'susTur': None, 'kapali': [], 'kart': True}, {}, [], 0, None
    def yanit(self):
        L = []
        for g, ad, s in self.g:
            s = [x for x in s if (g, x['anahtar']) not in self.ertelenen and (g not in self.ayar['kapali'] or x['acil'])]; L.append({'id': g, 'ad': ad, 'okunmamis': sum(not x['okundu'] for x in s), 'satirlar': s})
        return {'okunmamis': sum(x['okunmamis'] for x in L), 'acikGorev': 2, 'gorevlereEkle': True, 'ayar': self.ayar, 'kisi': 'deneme', 'gruplar': L}
    def bul(self, g, a): return [x for k, _, s in self.g for x in s if g in (None, k) and k != 'yonetim' and a in (None, x['anahtar'])]
    def __call__(self, r):
        q, yol = r.request, urlparse(r.request.url).path[len(UC):]
        if q.method == 'GET': self.okuma += 1
        else:
            assert q.headers['x-csrf-token']; d = json.loads(q.post_data); self.yazma.append((q.method, yol, d))
            if self.hata: return r.fulfill(status=409, json={'error': self.hata})
            if yol == '/ayar': self.ayar = {**self.ayar, **{k: v for k, v in d.items() if k != 'sus'}, **({'susTur': d['sus'], 'sus': d['sus'] and '2030-01-01T08:00:00+03:00'} if 'sus' in d else {})}
            elif yol == '/ertele': self.ertelenen.pop((d['grup'], d['anahtar']), None) if d['sure'] is None else self.ertelenen.update({(d['grup'], d['anahtar']): d['sure']})
            elif yol == '/gorev':
                for x in self.bul(d['grup'], d['anahtar']): x.update(gorev='eklendi', okundu=True)
                return r.fulfill(json={**self.yanit(), 'id': 'x', 'adres': '/benim-sayfam?ekran=gorevler#gorev-9'})
            else:
                for x in self.bul(d['grup'], d['anahtar']): x['okundu'] = d.get('okundu', True)
        r.fulfill(json=self.yanit())


def main():
    hata = []
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=ix.CHROME if Path(ix.CHROME).exists() else None, args=['--no-sandbox'])

        def isg(route):
            yol = urlparse(route.request.url).path
            if marka_fixture.sun(route, yol): return None
            if yol == '/idari-isler/isg': return route.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': isg_modulu.CSP}, body=isg_modulu.SAYFA)
            return route.fulfill(status=404)
        ana = fx.make_handler(fx.make_context([a['slug'] for g in fx.CATALOG for a in g['apps']], admin=True, personal=True), [], {})
        insan = bf.BenimApi().handler(ix.handler(ix.make_app(ix.YONETICI)))
        YER = {'ana': (ana, fx.BASE + '/panel'), 'isg': (isg, fx.BASE + '/idari-isler/isg'), 'ik': (insan, ix.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES['PersonelListesi']), 'benim': (insan, ix.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES['BenimSayfam'])}

        def ac(ad, api, g=1440, y=900, ctx=None, yol=None, **k):
            taban, adres = YER[ad]
            if not ctx:
                ctx = b.new_context(timezone_id='Europe/Istanbul', viewport={'width': g, 'height': y}, device_scale_factor=2 if CEK else 1, **k)
                def sun(route):
                    u = urlparse(route.request.url).path
                    if u.startswith(UC): return api(route)
                    if u.endswith('/people-v1/context') and ad != 'ana': return route.fulfill(json={'csrf': 'jeton'})
                    return taban(route)
                ctx.route('**/*', sun)
            p = ctx.new_page(); p.on('pageerror', lambda x: hata.append(str(x))); p.on('console', lambda m: hata.append(m.text) if 'Content Security Policy' in m.text else None)
            p.goto(yol or adres); p.locator('.zl:not(.bos)').wait_for(); return p
        def cek(p, ad): CEK and (p.wait_for_timeout(500), p.screenshot(path=f'{CEK}/zil-{ad}.png'))

        # 1) Her modülde tek ve aynı zil; aynı sayı, aynı pencere
        for ad in YER:
            api = Api(); p = ac(ad, api); z = p.locator(':is(.topactions,.sh-top .sh-actions) :is(button,a)[aria-label^=Bildirimler]:visible')
            assert z.count() == 1 and z.get_attribute('aria-label') == 'Bildirimler, 5 okunmamış' and p.locator('.zl-say').inner_text() == '5' and p.title().startswith('(5) '), (ad, z.count(), p.title())
            o = z.evaluate("e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e.querySelector('.cizgi'));return [r.width,r.height,s.stroke,s.animationName,e.querySelectorAll('svg').length]}"); assert o == [34, 34, 'rgb(220, 38, 38)', 'zl-dolas', 2], (ad, o)
            cek(p, ad); z.click(); pen = p.locator('.zl-pen'); pen.locator('.zl-sat').first.wait_for()
            assert pen.locator('.zl-sat').count() == 6 and pen.locator('h3').first.inner_text() == 'Hemen bakılacaklar' and pen.locator('h3').evaluate_all("L=>L.map(x=>x.textContent)")[1:] == ['29.12.2026', '28.12.2026', '27.12.2026'], pen.locator('h3').all_inner_texts()
            assert '<b>x</b>' in pen.inner_text() and z.get_attribute('aria-expanded') == 'true' and pen.evaluate("e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight}")
            assert pen.get_by_role('switch', name='Yalnız bu modül').count() == (ad != 'ana'); cek(p, ad + '-pencere')
            if ad == 'ik': pen.get_by_role('switch', name='Yalnız bu modül').click(); assert pen.locator('.zl-sat').count() == 3
            if ad == 'isg': pen.get_by_role('switch', name='Yalnız bu modül').click(); pen.get_by_text('Gösterilecek bildirim yok.').wait_for()
            p.keyboard.press('Escape'); assert pen.count() == 0 and 'zl' in p.evaluate('document.activeElement.className'); z.click(); p.mouse.click(300, 500); assert pen.count() == 0, 'dışarı basınca kapanır'; p.context.close()

        # 2) Okundu, okunmadı, süzme, hepsi okununca yeşil tik
        api = Api(); p = ac('ik', api); z = p.locator('.zl'); z.click(); pen = p.locator('.zl-pen'); sat = lambda m: pen.locator('.zl-sat', has_text=m)
        sat('Yangın').get_by_role('button', name='Okundu say').click(); p.locator('.zl-say', has_text='4').wait_for(); assert api.yazma[-1] == ('PUT', '', {'grup': 'takvim', 'anahtar': 't1', 'okundu': False} | {'okundu': True}) and p.evaluate("document.activeElement.dataset.k") == 'nok-takvim/t1'
        sat('Yangın').get_by_role('button', name='Okunmadı yap').click(); p.locator('.zl-say', has_text='5').wait_for(); assert api.yazma[-1][2]['okundu'] is False
        assert sat('izin talebi').locator('button.zl-nok').count() == 0  # iş bitmeden okundu sayılmaz
        pen.get_by_role('button', name='Takvim 1').click(); assert pen.locator('.zl-sat').count() == 2; pen.get_by_role('switch', name='Yalnız okunmamışlar').click(); assert pen.locator('.zl-sat').count() == 1; pen.get_by_role('button', name='Tümünü okundu say').click(); pen.get_by_text('Gösterilecek bildirim yok.').wait_for(); assert api.yazma[-1][2] == {'grup': 'takvim', 'anahtar': None}
        pen.get_by_role('button', name='Tümü 4').click(); pen.get_by_role('switch', name='Yalnız okunmamışlar').click(); pen.get_by_role('button', name='Tümünü okundu say').click(); p.locator('.zl-say', has_text='1').wait_for(); api.g[3][2].clear(); p.evaluate("dispatchEvent(new Event('aidexa:bildirim-yenile'))")
        pen.get_by_text('Bildirimler okundu').wait_for(); p.locator('.zl-tik').wait_for(); assert z.get_attribute('aria-label') == 'Bildirimler, hepsi okundu' and p.locator('.zl-say').count() == 0 and not p.title().startswith('('); cek(p, 'hepsi'); p.context.close()

        # 3) Sonra hatırlat ve geri al; görevlere ekle; bildirime basınca gider
        api = Api(); p = ac('ik', api); p.locator('.zl').click(); pen = p.locator('.zl-pen'); sat = lambda m: pen.locator('.zl-sat', has_text=m)
        sat('Yangın').get_by_role('button', name='Sonra hatırlat').click(); cek(p, 'ertele'); sat('Yangın').get_by_role('button', name='Yarın 08.00').click(); k = p.locator('.zl-kart'); k.get_by_text('Sonra hatırlatılacak').wait_for(); assert sat('Yangın').count() == 0 and api.yazma[-1] == ('POST', '/ertele', {'grup': 'takvim', 'anahtar': 't1', 'sure': 'yarin'}); cek(p, 'kart')
        k.get_by_role('button', name='Geri al').click(); sat('Yangın').wait_for(); sat('Yangın').get_by_role('button', name='Görevlere ekle').click(); sat('Yangın').get_by_text('Görevlere eklendi').wait_for(); assert api.yazma[-1][2] == {'grup': 'takvim', 'anahtar': 't1', 'baslik': 'Yangın tatbikatı <b>x</b> · 30.12.2030', 'son': '2030-12-30', 'oncelik': 'normal'} and k.get_by_role('button', name='Görevi aç').is_visible()
        api.hata = 'Çok sayıda açık göreviniz var'; sat('servis').get_by_role('button', name='Görevlere ekle').click(); p.locator('.zl-kart.uyari', has_text='Çok sayıda açık').wait_for(); api.hata = None
        sat('servis').locator('.zl-ana').click(); pen.locator('.zl-ek.acik').wait_for(); sat('Haruto').locator('.zl-ana').click(); p.wait_for_url('**/benim-sayfam?ekran=gorevler#gorev-1'); p.context.close()

        # 4) Ayarlar: sustur, grup kapat, haber kartı; acil iş kapatılamaz
        api = Api(); p = ac('ik', api); z = p.locator('.zl'); z.click(); pen = p.locator('.zl-pen'); pen.get_by_role('button', name='Bildirim ayarları').click(); pen.get_by_text('Yalnız sizin için geçerlidir').wait_for(); cek(p, 'ayar'); assert pen.get_by_role('switch').count() == 4 and pen.get_by_text('Her zaman açık').is_visible()
        pen.get_by_role('switch', name='Takvim').click(); p.locator('.zl-say', has_text='4').wait_for(); assert api.yazma[-1] == ('PUT', '/ayar', {'kapali': ['takvim']}); pen.get_by_role('switch', name='Görevler').click(); p.wait_for_timeout(200); assert p.locator('.zl-say').inner_text() == '4'
        pen.get_by_role('button', name='Bugün').click(); p.locator('.zl.sus').wait_for(); assert 'susturuldu' in z.get_attribute('aria-label') and p.evaluate("getComputedStyle(document.querySelector('.zl .cizgi')).stroke") == 'rgb(122, 134, 148)'
        pen.get_by_role('button', name='Bildirimlere dön').click(); pen.get_by_text('susturuldu: Bugün').wait_for(); assert pen.locator('.zl-sat').count() == 4; cek(p, 'sustu'); p.context.close()

        # 5) Haber kartı yalnız yeni gelen bildirimde ve kart açıkken; ilk girişte çıkmaz
        api = Api(); p = ac('ik', api); p.wait_for_timeout(300); assert p.locator('.zl-kart').count() == 0
        yeni = lambda a: (api.g[2][2].append(satir(a, 'Mei Nakamura yaşam haberinizi kutladı', 'sosyal', 'Benim Sayfam')), p.evaluate("dispatchEvent(new Event('aidexa:bildirim-yenile'))"))
        yeni('s2'); p.locator('.zl-kart', has_text='Mei Nakamura').wait_for(); assert 'cal' in p.locator('.zl').get_attribute('class'); p2 = ac('ik', api, ctx=p.context); p2.wait_for_timeout(300); assert p2.locator('.zl-kart').count() == 0; p2.close()
        p.locator('.zl-kart').wait_for(state='detached', timeout=7000); api.ayar['kart'] = False; yeni('s3'); p.locator('.zl-say', has_text='7').wait_for(); assert p.locator('.zl-kart').count() == 0; p.context.close()

        # 6) Telefon ve hareketi azalt; servis kapalıyken zil bozulmaz
        for ad in ('ana', 'ik', 'isg'):
            p = ac(ad, Api(), 390, 844, reduced_motion='reduce'); p.locator('.zl').click(); pen = p.locator('.zl-pen'); pen.locator('.zl-sat').first.wait_for(); o = pen.evaluate("e=>{const r=e.getBoundingClientRect();return [r.left>=0,r.right<=innerWidth,r.bottom<=innerHeight,e.scrollWidth<=e.clientWidth,document.documentElement.scrollWidth<=innerWidth]}"); assert all(o), (ad, o)
            assert p.evaluate("getComputedStyle(document.querySelector('.zl .cizgi')).animationName") == 'none'; cek(p, ad + '-telefon'); p.context.close()
        ctx = b.new_context(); ctx.route('**/*', lambda r: r.fulfill(status=503, json={}) if '/me/bildirimler' in r.request.url else insan(r)); p = ctx.new_page(); p.on('pageerror', lambda x: hata.append(str(x))); p.goto(YER['ik'][1]); z = p.locator('.zl.bos'); z.click(); p.locator('.zl-pen').get_by_text('Bildirimler alınamadı').wait_for(); ctx.close()
        b.close()
    assert not hata, hata
    print('PASS ortak zil')


if __name__ == '__main__':
    main()
