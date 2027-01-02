"""EXA-16: Dokümantasyon Yönetimi ekranları tarayıcıda, portalın güvenlik kuralıyla (CSP), gerçek uç ve gerçek PostgreSQL ile. Veritabanı yoksa atlanır
(GitHub'da acceptance/run-postgres.sh içinde çalışır). Bütün kişiler ve kayıtlar uydurmadır. DOKUMANTASYON_GORSEL=DİZİN: ekran görüntüleri."""
import os, sys, unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import test_dokumantasyon_postgres as A  # noqa: E402

if A.HAZIR:
    import dokumantasyon_tarayici as DT
    from playwright.sync_api import sync_playwright
GORSEL = os.getenv('DOKUMANTASYON_GORSEL')
KOTU = '<img src=x onerror="window.kotu=1">'  # ekranda yazı olarak görünmeli, çalışmamalı
M, B = '/kalite/dokumanlar', '/benim-sayfam?ekran=dokumanlar'
OLCU = """()=>({tasma:document.documentElement.scrollWidth-document.documentElement.clientWidth,kucuk:[...document.querySelectorAll('main *,dialog *,#bildir *,.sh-top .ttl *,#menu *')].filter(e=>e.offsetParent&&[...e.childNodes].some(n=>n.nodeType===3&&n.data.trim())&&parseFloat(getComputedStyle(e).fontSize)<12).map(e=>e.textContent.slice(0,40)),
adsiz:[...document.querySelectorAll('button,input,select,textarea')].filter(e=>e.offsetParent&&!(e.textContent.trim()||e.getAttribute('aria-label')||e.labels?.length||e.title)).map(e=>e.className)})"""


@unittest.skipUnless(A.HAZIR, 'Dedicated PostgreSQL test database not configured')
class DokumantasyonTarayici(unittest.TestCase):
    """Kurulum ve yardımcılar test_dokumantasyon_postgres ile aynıdır; oradaki testler burada yinelenmez."""
    for _ad in ('kok', 'al', 'temizle', 'istemci', 'is_', 'oku', 'sor', 'tip', 'kur', 'talepli', 'izin'): locals()[_ad] = getattr(A.DokumantasyonPostgres, _ad)
    del _ad

    def setUp(self):
        A.DokumantasyonPostgres.setUp(self); self.addCleanup(A.DokumantasyonPostgres.tearDown, self); self.hata_ = []
        self.pw = sync_playwright().start(); self.addCleanup(self.pw.stop); self.tar = DT.tarayici(self.pw); self.addCleanup(self.tar.close)

    def sunucu(self, kim):
        def yanit(m, yol, g):
            c = self.istemci(kim); u = self.e.P + '/dokumantasyon' + yol; r = c.get(u) if m == 'GET' else c.post(u, json=g, headers=self.e.H); return r.status_code, r.get_json() if r.is_json else (r.data, dict(r.headers))
        return DT.Sunucu(yanit)
    def ac(self, kim, yol=M, s=None, **k): s = s or self.sunucu(kim); p = DT.ac(self.tar, s, yol, hata=self.hata_, olcek=2 if GORSEL else 1, **k); p.sunucu = s; return p
    def menu(self, p): return [x.split('\n')[0] for x in p.locator('#menu button span').all_inner_texts()]
    def git(self, p, ad): p.locator('#menu').get_by_role('button', name=ad).click(); p.wait_for_function('a=>document.querySelector("main h1")?.textContent===a', arg=ad)
    def bas(self, p, ad, yer='main', n=0): p.locator(yer).get_by_role('button', name=ad, exact=True).nth(n).click()
    def bekle(self, p, metin, yer='main'):
        try: p.locator(yer).get_by_text(metin).first.wait_for()
        except Exception: raise AssertionError((metin, p.inner_text('#bildir'), p.inner_text('dialog') if p.locator('dialog').count() else '', p.inner_text('main')[:900])) from None
    def kapandi(self, p): p.locator('dialog').wait_for(state='detached')
    def cek(self, p, ad):
        o = p.evaluate(OLCU); self.assertEqual((o['tasma'], o['kucuk'], o['adsiz']), (0, [], []), ad)
        if GORSEL: p.wait_for_timeout(200); p.screenshot(path=f'{GORSEL}/{ad}.png')
    def saglam(self, p): self.assertEqual(self.hata_, []); self.assertIsNone(p.evaluate('window.kotu||null'))

    def test_odadan_yetkiye(self):
        p = self.ac('ben'); self.assertEqual(self.menu(p), ['Genel Durum', 'Kütüphane', 'Üzerimdekiler', 'Onay Bekleyenler', 'Dolap Talepleri', 'Ayarlar ve Tanımlar']); self.assertEqual((p.inner_text('#yer'), p.inner_text('#modul')), ('Kalite', 'Dokümantasyon Yönetimi'))
        self.git(p, 'Ayarlar ve Tanımlar'); self.bekle(p, 'Henüz oda yok'); self.cek(p, 'ayar-bos'); self.bas(p, 'Oda ekle'); self.bas(p, 'Kaydet', 'dialog'); self.bekle(p, 'en az 3 karakter', 'dialog'); p.fill('dialog [name=ad]', 'Kalite Odası ' + KOTU); p.fill('dialog [name=aciklama]', 'Deneme odası'); p.press('dialog [name=aciklama]', 'Enter'); self.kapandi(p); self.bekle(p, 'Kalite Odası <img')
        self.bas(p, 'Dolap ekle'); p.fill('dialog [name=ad]', 'Lojistik Dolabı'); self.bas(p, 'Kaydet', 'dialog'); self.bekle(p, 'Birim seçin', 'dialog'); p.select_option('dialog [name=birim]', label='Deneme Lojistik'); self.bas(p, 'Kaydet', 'dialog'); self.bekle(p, 'En az bir doküman tipi', 'dialog')
        p.locator('dialog').get_by_label('Prosedür').check(); self.cek(p, 'dolap-ekle'); self.bas(p, 'Kaydet', 'dialog'); self.kapandi(p); self.bekle(p, 'Yetkileri Haruto Mori belirleyecek', '#bildir'); self.bekle(p, 'Yetkileri Haruto Mori belirler')
        self.bas(p, 'Düzenle'); self.assertTrue(p.locator('dialog [name=birim]').is_disabled()); p.locator('dialog').get_by_label('Sözleşme').check(); self.bas(p, 'Kaydet', 'dialog'); self.kapandi(p); self.bekle(p, 'Prosedür, Sözleşme')
        p.get_by_role('tab', name='Görevliler ve onay vekilleri').click(); self.bekle(p, 'Kenji Sato'); p.select_option('[name=doky]', label='Yuki Tanaka, Kalite Uzmanı'); self.bekle(p, 'Doküman yöneticisi kaydedildi: Yuki Tanaka', '#bildir'); self.cek(p, 'ayar-vekil'); self.saglam(p)
        s = self.ac('sef'); self.assertEqual(self.menu(s), ['Genel Durum', 'Kütüphane', 'Üzerimdekiler', 'Onay Bekleyenler', 'Birim Yetkileri', 'Dolap Talepleri']); self.git(s, 'Kütüphane'); self.bekle(s, 'Size açık dolap yok'); self.git(s, 'Birim Yetkileri'); self.bas(s, 'Yetkileri düzenle')
        s.get_by_label('Aiko Kondo yetkisi').select_option('oku'); self.bas(s, 'Kaydet', 'dialog'); self.bekle(s, 'en az bir tam yetkili', 'dialog'); s.get_by_label('Haruto Mori yetkisi').select_option('tam'); self.cek(s, 'yetki-pencere'); self.bas(s, 'Kaydet', 'dialog'); self.kapandi(s); self.bekle(s, 'Aiko Kondo: Salt okunur'); self.cek(s, 'yetki')
        self.git(s, 'Kütüphane'); s.locator('.kutu').click(); s.wait_for_selector('.yol'); self.bas(s, 'Klasör ekle'); s.fill('dialog [name=ad]', '2027'); self.bas(s, 'Kaydet', 'dialog'); self.kapandi(s); self.assertEqual(s.locator('.kutu b').all_inner_texts(), ['2027', 'Genel']); self.cek(s, 'dolap')
        i = self.ac('ipk', M + s.evaluate('location.hash')); i.wait_for_selector('.yol'); self.assertEqual(i.locator('main').get_by_role('button', name='Klasör ekle').count(), 0); self.saglam(s)

    def test_talep_benim_sayfamdan_acilir_ve_uc_adimda_sonuclanir(self):
        self.kur({'sef': 'tam'}); s = self.ac('sef', B + '#yetki'); s.select_option('[name=talepci]', label='Ren Ito, Depo Görevlisi'); self.bekle(s, 'Talep rolü verildi: Ren Ito', '#bildir')
        p = self.ac('per', B + '#taleplerim'); self.assertEqual((self.menu(p), p.inner_text('#yer'), p.inner_text('#modul')), (['Dolap ve Oda Talebi'], 'AIDEXA CORE', 'Benim Sayfam')); self.bas(p, 'Yeni talep'); p.fill('dialog [name=ad]', 'Sözleşmeler ' + KOTU); self.bas(p, 'Talebi gönder', 'dialog'); self.bekle(p, 'Gerekçeyi en az 5', 'dialog')
        p.fill('dialog [name=neden]', 'Yeni sözleşmeler için gerekli'); p.sunucu.kopar = 1; self.cek(p, 'talep-pencere'); self.bas(p, 'Talebi gönder', 'dialog'); self.kapandi(p); self.bekle(p, 'Haruto Mori: bekliyor'); self.assertEqual(self.sor('SELECT count(*) FROM aidexa_people.dokumantasyon_talep')[0][0], 1)  # bağlantı koptu, kayıt bir kez yazıldı
        self.cek(p, 'taleplerim'); s.reload(); s.wait_for_selector('#menu button'); self.git(s, 'Dolap Talepleri'); self.cek(s, 'talep'); self.bas(s, 'Onayla'); self.bekle(s, 'Genel müdürde')
        g = self.ac('gm'); self.bekle(g, 'onayınızı bekliyor'); self.assertEqual(g.inner_text('#menu .sayi'), '1'); self.cek(g, 'genel'); g.locator('main .bag').first.click(); self.bas(g, 'Onayla'); self.bekle(g, 'Doküman yöneticisinde')
        d = self.ac('dy', M + '#talep'); self.bas(d, 'Dolap aç'); self.assertEqual((d.input_value('dialog [name=ad]'), d.locator('dialog [name=birim]').is_disabled()), ('Sözleşmeler ' + KOTU, True)); d.locator('dialog').get_by_label('Sözleşme').check(); self.bas(d, 'Kaydet', 'dialog'); self.kapandi(d); self.bekle(d, 'Açıldı')
        for x in (p, s, g, d): self.saglam(x)

    def test_red_vekil_ve_eskimis_ekran(self):
        self.kur({'sef': 'tam'}); self.talepli(); self.izin('sef', 'ipk'); v = self.ac('ipk', M + '#talep'); self.bekle(v, 'tarihine kadar izinde'); self.cek(v, 'vekil'); e = self.ac('sef', M + '#talep')
        self.bas(v, 'Reddet'); self.bas(v, 'Reddet', 'dialog'); self.bekle(v, 'Gerekçeyi', 'dialog'); v.fill('dialog [name=neden]', 'Mevcut dolap yeterli'); self.bas(v, 'Reddet', 'dialog'); self.kapandi(v); self.bekle(v, 'Aiko Kondo reddetti. Gerekçe: Mevcut dolap yeterli')
        self.bas(e, 'Onayla'); self.bekle(e, 'Güncel hâli getirildi', '#bildir'); self.bekle(e, 'Reddedildi'); self.saglam(v); self.saglam(e)

    def test_yetkisiz_hata_yukleniyor_ve_bos(self):
        p = self.ac('dis', B); self.bekle(p, 'Bu ekran size açık değil'); self.cek(p, 'yetkisiz'); s = self.sunucu('sef'); s.durum = 503; p = self.ac('sef', s=s); self.bekle(p, 'Kayıtlar yüklenemedi'); self.cek(p, 'hata'); s.durum = 200; self.bas(p, 'Tekrar dene'); self.bekle(p, 'Size açık dolap yok'); self.bekle(p, 'Bekleyen iş yok')
        s = self.sunucu('sef'); s.durum = 403; self.bekle(self.ac('sef', s=s), 'yetkiniz yok'); s = self.sunucu('sef'); s.beklet = []; p = self.ac('sef', s=s, bekle='main .isk'); self.assertEqual(p.get_attribute('main', 'aria-busy'), 'true')
        self.kur({'sef': 'tam'}, 'Gizli Dolap'); p = self.ac('ipk', M + '#dolap-' + str(self.oku('sef')['dolaplar'][0]['id'])); self.bekle(p, 'Bu ekran size açık değil'); self.assertNotIn('Gizli', p.content()); p = self.ac('ipk', M + '#ayar'); self.assertEqual(p.evaluate('location.hash'), '#genel'); self.saglam(p)

    def test_dar_ekran_klavye_ve_geri(self):
        self.kur({'sef': 'tam', 'ipk': 'oku'}); self.talepli()
        for w in (390, 1024):
            p = self.ac('sef', w=w)
            for ad, a in (('Genel Durum', 'genel'), ('Kütüphane', 'kutuphane'), ('Birim Yetkileri', 'yetki'), ('Dolap Talepleri', 'talep')):
                if w == 390: p.click('#menu-ac'); self.assertEqual(p.get_attribute('#menu-ac', 'aria-expanded'), 'true')
                self.git(p, ad); self.cek(p, f'{a}-{w}')
            d = self.ac('dy', M + '#ayar', w=w); self.cek(d, f'ayar-{w}')
        self.git(p, 'Kütüphane'); p.locator('.kutu').first.focus(); p.keyboard.press('Enter'); p.wait_for_selector('.yol'); p.go_back(); p.wait_for_selector('.oda'); self.assertEqual(p.evaluate('document.activeElement.id'), 'icerik')
        self.git(p, 'Birim Yetkileri'); self.bas(p, 'Yetkileri düzenle'); p.keyboard.press('Escape'); self.kapandi(p); self.assertEqual(p.evaluate('document.activeElement.dataset.a'), 'yetki'); self.saglam(p)


if __name__ == '__main__': unittest.main()
