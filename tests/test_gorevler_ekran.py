"""EXA-109: yeni Görevler ekranının dosyaları, simgeleri, güvenlik başlığı ve geçiş ayarı."""
import os, re, time, unittest
from pathlib import Path
from unittest import mock
from flask import Flask
from aidexa_people.api import register
from aidexa_people.gorevler import aidexa, kurallar as K

KOK = Path(__file__).resolve().parents[1]; EKRAN = aidexa.EKRAN; SIMGE = KOK / 'shared/design-system/icons/src'; P = '/panel/people-v1'


def istemci(deger, oturum=True):
    app = Flask('t'); app.secret_key = 'x' * 32
    with mock.patch.dict(os.environ, {'AIDEXA_GOREVLER_YENI': deger}):
        register(app, mock.Mock(), lambda: ['portal-access'], lambda: dict(active=True, sub='aoi', acr='2', auth_time=time.time()), lambda s: True, '2', public_origin='https://portal.test', catalog=[])
    c = app.test_client()
    if oturum:
        with c.session_transaction() as s: s.update(sub='aoi', access_token='t', csrf='c' * 32)
    return c


class GorevlerEkran(unittest.TestCase):
    def test_gecis_ayari_kapaliyken_eski_ekran(self):
        c = istemci('')
        with mock.patch.dict(os.environ, {'AIDEXA_GOREVLER_YENI': ''}): r = c.get('/benim-sayfam?ekran=gorevler')
        self.assertEqual(r.status_code, 200); self.assertIn('self-tasks.js', r.get_data(as_text=True)); r.close()
        self.assertEqual(c.get(P + '/gorevler/dosya/ana.js').status_code, 404); self.assertFalse(aidexa.acik({})); self.assertFalse(aidexa.acik({'AIDEXA_GOREVLER_YENI': '0'}))

    def test_acikken_yeni_ekran_ve_dosyalar(self):
        c = istemci('1')
        with mock.patch.dict(os.environ, {'AIDEXA_GOREVLER_YENI': '1'}):
            r = c.get('/benim-sayfam?ekran=gorevler'); html = r.get_data(as_text=True); self.assertIn('/gorevler/dosya/ana.js', html); self.assertEqual(r.headers['Content-Security-Policy'], aidexa.CSP); r.close()
            self.assertEqual(istemci('1', False).get('/benim-sayfam?ekran=gorevler').status_code, 302)
        for ad in re.findall(r'gorevler/dosya/([\w.-]+)', html) + list(aidexa.MODUL):
            r = c.get(f'{P}/gorevler/dosya/{ad}'); self.assertEqual((r.status_code, r.headers['Content-Security-Policy']), (200, aidexa.CSP), ad); r.close()
        for ad in ('gorevler.html', 'management.js', '../aidexa.py', 'yok.js'): self.assertEqual(c.get(f'{P}/gorevler/dosya/{ad}').status_code, 404, ad)
        # Kalp düğmesi İnsan Kaynakları'nın adresine bağlı değildir; aynı dosyalar buradan gelir.
        self.assertNotIn('insan-kaynaklari', html)
        for ad, asil in aidexa.KABUK.items(): r = c.get(f'{P}/gorevler/dosya/{ad}'); self.assertEqual(r.get_data(), (KOK / 'portal/insan_kaynaklari' / asil).read_bytes()); r.close()
        self.assertEqual(istemci('1', False).get(f'{P}/gorevler/dosya/ana.js').status_code, 401)
        self.assertNotIn('unsafe', aidexa.CSP)

    def test_listedeki_dosyalar_ile_klasor_ayni(self):
        self.assertEqual({f.name for f in EKRAN.iterdir() if f.is_file()}, {'gorevler.html', *aidexa.MODUL})
        for f in EKRAN.glob('*.js'):
            for ad in re.findall(r"from '\./([\w-]+\.js)'", f.read_text('utf-8')): self.assertIn(ad, aidexa.MODUL, f.name)

    def test_simgeler_kutuphanedeki_cizimle_ayni(self):
        metin = (EKRAN / 'simge.js').read_text('utf-8'); satir = re.findall(r"^\s+'([\w-]+)': \['([\w/-]+)', '(.*)'\],?$", metin, re.M); self.assertGreater(len(satir), 35)
        for ad, kaynak, cizim in satir: self.assertIn(cizim, (SIMGE / (kaynak + '.svg')).read_text('utf-8'), ad)
        self.assertEqual(len({k for _, k, _ in satir}), len(satir), 'aynı simge iki adla')
        adlar = {a for a, _, _ in satir}
        for f in EKRAN.glob('*.js'):
            for ad in re.findall(r"\bsimge\('([\w-]+)'", f.read_text('utf-8')): self.assertIn(ad, adlar, f.name)

    def test_takvim_secenekleri_sunucuyla_ayni(self):
        v = (EKRAN / 'veri.js').read_text('utf-8'); liste = lambda ad: tuple(re.findall(r"\['([^']*)'", re.search(rf'\b{ad} = \[(.*?)\]\]', v)[1] + ']'))
        self.assertEqual(liste('RENKLER'), K.RENKLER[1:]); self.assertEqual(liste('TAKVIM'), K.TAKVIM)
        for y in liste('YINELEME'): K.yineleme(y + ':99:gun' if y == 'ozel' else y)

    def test_veritabani_hazir_degilse_ayri_durum(self):
        """083 uygulanmamış sunucu: uç 503 ve hazir_degil der, ekranın kendisi ve dosyaları açılır."""
        with mock.patch.object(aidexa.Veri, 'hazir', return_value=False), mock.patch.dict(os.environ, {'AIDEXA_GOREVLER_YENI': '1'}):
            app = Flask('t'); app.secret_key = 'x' * 32
            register(app, mock.MagicMock(), lambda: ['portal-access'], lambda: dict(active=True, sub='aoi', acr='2', auth_time=time.time()), lambda s: True, '2', public_origin='https://portal.test', catalog=[]); c = app.test_client()
            with c.session_transaction() as s: s.update(sub='aoi', access_token='t', csrf='c' * 32)
            for yol in ('secenekler', 'ozet', 'bildirimler'):
                r = c.get(f'{P}/gorevler/{yol}'); self.assertEqual((r.status_code, r.get_json()['code']), (503, 'hazir_degil'), yol)
            r = c.get('/benim-sayfam?ekran=gorevler'); self.assertEqual(r.status_code, 200); r.close()

    def test_panel_kartlari_sunucuyla_ayni(self):
        v = (EKRAN / 'veri.js').read_text('utf-8'); self.assertEqual(tuple(re.findall(r"'(\w+)'", re.search(r'panelSira: \[(.*?)\]', v)[1])), K.PANEL)
        kart = (EKRAN / 'panel.js').read_text('utf-8').split('export const KART = {')[1].split('\n};')[0]; self.assertEqual(set(re.findall(r"(\w+): \['[A-ZİÖÜŞÇ]", kart)), set(K.PANEL))
        l = (EKRAN / 'liste.js').read_text('utf-8'); self.assertEqual(set(re.findall(r"\['(\w+)', '[^']+', \{ simge: '\w+' \}\]", re.search(r"sekmeler\('Görünüm', (.*?)\], T\.gorunum", l)[1])), set(K.GORUNUM))

    def test_yazim_kurallari(self):
        """Satır içi stil ve betik, HTML olarak yazılan veri, emoji ve kalıcı silme düğmesi yoktur."""
        for f in [*EKRAN.glob('*.js'), *EKRAN.glob('*.html'), *EKRAN.glob('*.css')]:
            m = f.read_text('utf-8'); self.assertIsNone(re.search('[\U0001F000-\U0001FAFF\u2600-\u27BF]', m), f.name); self.assertNotIn('Kalıcı sil', m, f.name)
            if f.suffix == '.js' and f.name != 'simge.js': self.assertNotIn('innerHTML', m, f.name)
            for y in ('eval(', 'cssText', "'style'", 'document.write'): self.assertNotIn(y, m, f.name)
        html = (EKRAN / 'gorevler.html').read_text('utf-8'); self.assertNotIn('style=', html); self.assertIsNone(re.search(r'<script(?![^>]*\bsrc=)', html)); self.assertIsNone(re.search(r'\son\w+=', html)); self.assertNotIn('http', html)


if __name__ == '__main__': unittest.main()
