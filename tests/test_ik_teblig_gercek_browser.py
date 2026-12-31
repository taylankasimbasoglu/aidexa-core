"""EXA-132 · Dijital Talimatlar ekranı: tebliğ hazırlama ve onay (sentetik yönetici API'si, sunucunun gerçek biçim denetimleri, gerçek CSP).

Yetki, kapsam, numara ve dondurma kuralları gerçek PostgreSQL ile tests/test_teblig_postgres.py içindedir; burada ekranın gönderdiği gövde ve gösterdiği durum denenir.
"""
import re
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
from aidexa_people import teblig  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402
import test_ik_rapor_ayar_gercek_browser as ortak  # noqa: E402

YOL, KOK = '/insan-kaynaklari/dijital-talimatlar', '/admin/hr/notices'
SQL = (Path(__file__).resolve().parents[1] / 'migrations/092_teblig.sql').read_text(encoding='utf-8')
gun = lambda n: str(today() + timedelta(days=n))  # noqa: E731
cek, temiz = ortak.cek, ortak.temiz


class TebligApi(gf.Api):
    """ben: hazırlayan ya da onaylayan oturum. Muhatap hesabı yalnız kişi ve 'tüm personel' seçimini bilir."""
    def __init__(self, hazirlar=True):
        super().__init__(gf.KISILER); self.tebligler, self.no, self.hazirlar = {}, 0, hazirlar
        self.tebligTur = [dict(ad=a, imza=i == 'true', version=1) for a, i in re.findall(r"^\('([^']+)',(true|false),\d+\)", SQL, re.M)]
        self.kitaplik = [dict(id=gf.kimlik('hz', a), cesit='konu', kod=k, alan=al, ad=a, tur=t, metin=m, aktif=True, version=1, yaz=True) for k, al, a, t, m in re.findall(r"^\('konu','([^']*)','([^']*)','([^']*)','([^']*)','([^']*)'\)", SQL, re.M)]
        self.kitaplik += [dict(id=gf.kimlik('hz', a), cesit='sablon', kod=None, alan='', ad=a, tur=t, metin=m, aktif=True, version=1, yaz=True) for a, t, m in re.findall(r"^\('sablon','([^']*)','([^']*)','([^']*)'\)", SQL, re.M)]

    def ad(self, s): p = next(p for p in super().oku('/admin/hr/people')['items'] if p['subject'] == s); return (p['first_name'] + ' ' + p['last_name']).strip()

    def muhatap(self, h):
        L = [p for p in super().oku('/admin/hr/people')['items'] if h['tum'] or p['subject'] in h['kisiler']]
        return [dict(subject=p['subject'], ad=(p['first_name'] + ' ' + p['last_name']).strip(), unvan=p['title'], birim='', haric=p['subject'] in h['haric']) for p in L]

    def satir(self, t):
        h = t['hedef']; k = [x for x in self.muhatap(h) if not x['haric']]
        return dict({a: t.get(a) for a in ('id', 'no', 'revizyon', 'durum', 'konu', 'tur', 'oncelik', 'imza', 'yururluk', 'hazirlayan', 'version', 'gerekce', 'onceki', 'son', 'yayinGunu', 'yayinAt', 'onayAt')}, kime=['Tüm personel'] if h['tum'] else [self.ad(x) for x in h['kisiler']], kisi=len(k),
                    hazirlayanAd=self.ad(t['hazirlayan']), onaylayanAd=self.ad(t['onaylayan']) if t.get('onaylayan') else '', engel=self.engel(t) if t['durum'] == 'onayda' else None)

    def engel(self, t): return 'Bu tebliği siz hazırladınız. Kendi tebliğinizi onaylayamazsınız.' if t['hazirlayan'] == self.ben else ''

    def eylem(self, t):
        b, d = t['hazirlayan'] == self.ben, t['durum']
        return {'taslak': ['duzenle', 'gonder', 'iptal'] if b else [], 'duzeltme': ['duzenle', 'gonder', 'iptal'] if b else [], 'onayda': ['geri_al', 'iptal'] if b else ['iptal', 'karar'], 'planli': ['cek'], 'yayinda': ['cek', 'yeni_surum']}.get(d, [])

    def oku(self, yol):
        if yol == KOK:
            return dict(today=today(), hazirlar=self.hazirlar, kurum=self.hazirlar, birimler=None, items=[self.satir(t) for t in reversed(self.tebligler.values())], turler=self.tebligTur, gruplar=[], yerler=[dict(id=self.b('0006')['id'], ad='Ankara Şubesi')], hazir=self.kitaplik)
        if yol.startswith(KOK + '/'):
            t = self.tebligler[yol.split('/')[4]]
            return dict(self.satir(t), metin=t['metin'], hedef=t['hedef'], kisiler=[k for k in self.muhatap(t['hedef']) if not k['haric']], olaylar=t['olay'], surumler=[dict(id=x['id'], revizyon=x['revizyon'], durum=x['durum']) for x in self.tebligler.values() if t['id'] in (x['id'], x.get('onceki')) or x['id'] == t.get('onceki')], eylem=self.eylem(t))
        return super().oku(yol)

    def yaz(self, yontem, yol, d):
        if yol == '/admin/hr/notice-audience':
            h = teblig.hedef_oku(d['hedef']); L = self.muhatap(h); return 200, dict(sayi=sum(not k['haric'] for k in L), yol='Onay yetkilisinin tek onayı yeter.', kisiler=L)
        if yol == '/admin/hr/notice-types':
            t = next(t for t in self.tebligTur if t['ad'] == d['ad']); t.update(imza=d['imza'], version=t['version'] + 1); return 200, dict(version=t['version'])
        if yol.startswith('/admin/hr/notice-library/'):
            i = yol.split('/')[-1]; gf.dogrula(teblig.Teblig(gf.DogrulayanStore()).hazir, self.ben, i, d); self.kitaplik = [h for h in self.kitaplik if h['id'] != i] + [dict(d, id=i, kod=None, alan='', yaz=True, version=(d['version'] or 0) + 1)]; return 200, dict(id=i, version=1)
        if not yol.startswith(KOK + '/'): return super().yaz(yontem, yol, d)
        i, ek = (yol.split('/') + [''])[4:6]; T = teblig.Teblig(gf.DogrulayanStore()); t = self.tebligler.get(i); o = lambda olay, a='': t['olay'].insert(0, dict(olay=olay, aciklama=a, at='2026-12-20T09:00:00+03:00', ad=self.ad(self.ben)))  # noqa: E731
        if yontem == 'PUT' and ek == 'revision':
            gf.dogrula(T.yeni_surum, self.ben, i, d); k = self.tebligler[d['kaynak']]; t = self.tebligler[i] = dict(k, id=i, onceki=k['id'], revizyon=k['revizyon'] + 1, durum='taslak', version=1, olay=[], hazirlayan=self.ben, yayinAt=None, onayAt=None, onaylayan=None, yururluk=None, son=None); o('surum_acildi', 'R1'); return 200, dict(id=i, version=1)
        if yontem == 'PUT':
            gf.dogrula(T.kaydet, self.ben, i, d); teblig.hedef_oku(d['veri']['hedef']); teblig.uzun(d['veri']['metin'])
            if not d['veri']['konu'].strip(): return 400, {'error': 'Konuyu yazın'}
            if not t: t = self.tebligler[i] = dict(id=i, no=None, revizyon=0, durum='taslak', version=0, hazirlayan=self.ben, gerekce='', olay=[])
            t.update(d['veri'], version=t['version'] + 1); o('kaydedildi'); return 200, dict(id=i, version=t['version'])
        if t['version'] != d['version']: return 409, {'error': 'Tebliğ siz açtıktan sonra değişti. Güncel hâlini yeniden açın.'}
        gf.dogrula(T.karar if ek else T.islem, self.ben, i, d); x = d['karar'] if ek else d['islem']
        if x == 'gonder' and teblig.BOSLUK.search(t['metin']): return 400, {'error': 'Metinde köşeli parantezli boş yerler kaldı. Doldurup yeniden gönderin.'}
        if x in ('duzelt', 'cek'): teblig.gerekce_oku(d['gerekce'])
        durum = {'gonder': 'onayda', 'geri_al': 'taslak', 'iptal': 'iptal', 'cek': 'geri_cekildi', 'duzelt': 'duzeltme', 'onayla': 'planli' if (t['yayinGunu'] or '') > gun(0) else 'yayinda'}[x]; t.update(durum=durum, gerekce=d['gerekce'], version=t['version'] + 1); o(x, d['gerekce'])
        if x == 'onayla':
            if not t['no']: self.no += 1; t['no'] = 'DFD-TBL-2026-%04d' % self.no
            t.update(onaylayan=self.ben, onayAt='2026-12-20T10:00:00+03:00', yayinAt='2026-12-20T10:00:00+03:00' if durum == 'yayinda' else None)
            if t.get('onceki') and durum == 'yayinda': self.tebligler[t['onceki']]['durum'] = 'yenilendi'
        return 200, dict(id=i, version=t['version'], durum=durum, no=t['no'])


def bas(p, ad, **k): p.locator('main').get_by_role('button', name=ad, exact=True, **k).first.click()
def tost(p, metin): p.wait_for_selector('.tt:has-text("%s")' % metin)


def kapilar(t):
    for zorla, metin, href in (({KOK: 503}, 'Kayıtlar alınamadı', None), ({KOK: 'kes'}, 'Sunucuya ulaşılamadı', None), ({'/admin/context': 401}, '', '/giris'), ({KOK: 403}, '', '/giris/yeniden-dogrula?next=' + YOL.replace('/', '%2F'))):
        a = TebligApi(); a.zorla = zorla; p = t.ac(a, YOL, bekle='#bky-durum [role=alert]'); assert metin in p.inner_text('#bky-durum') and 'Ren Kobayashi' not in p.inner_text('body')
        assert href is None or p.locator('#bky-durum a[href="%s"]' % href).count(), zorla; temiz(p)


def hazirlama(t):
    a = TebligApi(); p = t.ac(a, YOL)
    assert 'Henüz tebliğ yok' in p.inner_text('main') and 'Sürüm 2' not in p.inner_text('main'); temiz(p); bas(p, 'Yeni tebliğ')
    p.get_by_label('Şablondan başla').select_option(label='Eğitime çağrı'); assert p.get_by_label('Tür', exact=True).input_value() == 'Eğitim Bildirimi' and p.get_by_role('button', name='Islak imza gerekli değil').get_attribute('aria-pressed') == 'true'
    bas(p, 'Kişi'); p.get_by_label('Seçeneklerde ara').fill('kobay'); p.get_by_role('group', name='Seçenekler').get_by_role('checkbox').check(); p.wait_for_selector('text=1 kişiye gidecek')
    bas(p, 'Onaya gönder'); p.wait_for_selector('[role=alert]:has-text("köşeli parantezli")'); assert 'taslak olarak kaydedildi' in p.inner_text('[role=alert]') and len(a.tebligler) == 1
    p.get_by_label('Konu kütüphanesinden seç').select_option(label='Yangın Güvenliği'); assert p.get_by_label('Konu', exact=True).input_value() == 'Yangın Güvenliği' and p.get_by_role('button', name='Islak imza gerekli', exact=True).get_attribute('aria-pressed') == 'true'
    bas(p, 'Tüm personel'); p.wait_for_selector('text=7 kişiye gidecek'); p.get_by_role('button', name='Kişileri gör').click(); p.get_by_role('checkbox', name='Sora Mori').uncheck(); p.wait_for_selector('text=6 kişiye gidecek'); cek(p, 'teblig-1-form')
    bas(p, 'Onaya gönder'); tost(p, 'Onaya gönderildi'); x = next(iter(a.tebligler.values())); assert x['durum'] == 'onayda' and x['hedef']['haric'] == ['kisi-4'] and x['hedef']['kisiler'] == [], x
    m = p.inner_text('main'); assert 'Kendi tebliğinizi onaylayamazsınız' in m and not p.get_by_role('button', name='Onayla ve yayımla').count() and 'Onayda verilir' in m; bas(p, 'Onaydan geri al'); tost(p, 'taslağa döndü'); temiz(p)


def onay(t):
    a = TebligApi(); i = gf.kimlik('teblig', '1'); veri = dict(konu='Depo giriş saatleri', tur='Tebliğ', oncelik='Önemli', metin='Birinci satır.\n\n<b>İkinci</b> satır.', imza=True, yururluk=gun(3), son=gun(5), yayinGunu=None, hedef=dict(tum=False, birimler=[], unvanlar=[], loks=[], gruplar=[], kisiler=['kisi-3', 'kisi-6'], haric=[]))
    a.yaz('PUT', KOK + '/' + i, dict(version=None, veri=veri)); a.yaz('PATCH', KOK + '/' + i, dict(version=1, islem='gonder', gerekce='')); a.ben = 'kisi-1'; p = t.ac(a, YOL)
    p.get_by_role('button', name=re.compile('Onay bekleyenler')).click(); cek(p, 'teblig-2-bekleyen'); p.get_by_role('button', name='Depo giriş saatleri: incele').click(); bas(p, 'Düzeltmeye geri gönder'); p.wait_for_selector('[role=alert]:has-text("Gerekçeyi yazın")')
    assert '<b>İkinci</b> satır.' in p.inner_text('main'); a.tebligler[i]['version'] += 1; bas(p, 'Onayla ve yayımla'); p.wait_for_selector('[role=alert]:has-text("sonra değişti")'); assert a.tebligler[i]['durum'] == 'onayda'
    bas(p, 'Listeye dön'); p.get_by_role('button', name='Depo giriş saatleri: incele').click(); bas(p, 'Onayla ve yayımla'); tost(p, 'DFD-TBL-2026-0001 yayımlandı'); m = p.inner_text('main'); assert 'Yayında' in m and 'Personelin tebliği okuyup onayladığı bölüm henüz açılmadı' in m and '2 kişi' in m; cek(p, 'teblig-3-yayinda')
    bas(p, 'Yeni sürüm hazırla'); p.wait_for_selector('text=R1 sürümü'); p.get_by_label('Yürürlük tarihi').fill(gun(4)); p.get_by_label('Son onay tarihi').fill(gun(9)); bas(p, 'İleri bir tarihte'); bas(p, 'Onaya gönder'); p.wait_for_selector('[role=alert]:has-text("Yayın gününü seçin")'); p.get_by_label('Yayın günü').fill(gun(2)); bas(p, 'Onaya gönder'); tost(p, 'Onaya gönderildi')
    a.ben = 'kisi-0'; p = t.ac(a, YOL); p.get_by_role('button', name=re.compile('Onay bekleyenler')).click(); p.get_by_role('button', name='Depo giriş saatleri: incele').click(); bas(p, 'Onayla ve planla'); tost(p, 'yayın günü bekleniyor'); m = p.inner_text('main'); assert 'DFD-TBL-2026-0001 / R1' in m and 'Yayın bekliyor' in m
    bas(p, 'Geri çek'); bas(p, 'Geri çekmeyi onayla'); p.wait_for_selector('[role=alert]:has-text("Gerekçeyi yazın")'); p.get_by_label('Neden').fill('Tarih yanlış'); bas(p, 'Geri çekmeyi onayla'); tost(p, 'geri çekildi'); m = ' '.join(p.inner_text('main').split()); cek(p, 'teblig-6-cekildi'); assert 'Geri çekme nedeni: Tarih yanlış' in m and 'liste sabitlenmedi' in m and 'Yayın Yayımlanmadı' in m and 'R0 · Yayında' in m, m; temiz(p)


def ayarlar(t):
    a = TebligApi(); p = t.ac(a, YOL); bas(p, 'Ayarlar'); s = p.get_by_role('switch', name='Duyuru için ıslak imza'); assert s.get_attribute('aria-checked') == 'false' and p.get_by_role('switch').count() == 17; s.click(); tost(p, 'Duyuru için'); assert s.get_attribute('aria-checked') == 'true'
    assert p.locator('main tbody tr').count() == 143; bas(p, 'Yeni kayıt'); p.get_by_label('Ad', exact=True).fill('Toplantı çağrısı'); bas(p, 'Kaydet'); p.wait_for_selector('[role=alert]:has-text("Metni yazın")'); p.get_by_label('Metin', exact=True).fill('[tarih] günü toplantı.'); bas(p, 'Kaydet'); tost(p, 'Kaydedildi'); cek(p, 'teblig-4-ayar')
    p.get_by_label('Kütüphanede ara').fill('toplantı ça'); bas(p, 'Toplantı çağrısı'); bas(p, 'Listeden kaldır'); tost(p, 'Listeden kaldırıldı'); assert not p.locator('main tbody tr').count()
    p = t.ac(TebligApi(hazirlar=False), YOL); assert not p.get_by_role('button', name='Yeni tebliğ').count() and not p.get_by_role('button', name='Ayarlar', exact=True).count()
    p = t.ac(TebligApi(), YOL, w=390, h=844)
    for ad in (None, 'Ayarlar', 'Tebliğler', 'Yeni tebliğ'):
        if ad: bas(p, ad)
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), ad
    cek(p, 'teblig-5-telefon')


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(); t = Dizi(b); tum = [kapilar, hazirlama, onay, ayarlar]
        for f in [f for f in tum if f.__name__ in sys.argv] or tum: f(t)
        b.close(); assert not t.hata, t.hata[:5]
    print('PASS')


if __name__ == '__main__': main()
