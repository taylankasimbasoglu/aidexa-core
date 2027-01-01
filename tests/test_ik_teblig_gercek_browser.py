"""EXA-132 · Dijital Talimatlar ekranı: tebliğ hazırlama ve onay (sentetik yönetici API'si, sunucunun gerçek biçim denetimleri, gerçek CSP).

Yetki, kapsam, numara ve dondurma kuralları gerçek PostgreSQL ile tests/test_teblig_postgres.py içindedir; burada ekranın gönderdiği gövde ve gösterdiği durum denenir.
"""
import base64
import re
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
from hassas_ornek import png  # noqa: E402
from aidexa_people import teblig, teblig_duzen, teblig_kaynak, teblig_okuma as okuma  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402
import test_ik_rapor_ayar_gercek_browser as ortak  # noqa: E402

YOL, KOK, ARSIV, KAY = '/insan-kaynaklari/dijital-talimatlar', '/admin/hr/notices', '/admin/hr/notice-archive', '/admin/hr/notice-sources'
KAYNAK = [dict(id=gf.kimlik('kay', '1'), cesit='talimat', ad='Forklift kullanımı', no='DFD-TLM-2026-0001', surum='2.0', yer='Talimat ve kurallar', bicim='application/pdf', boyut=9000), dict(id=gf.kimlik('kay', '2'), cesit='belge', ad='İzin yönetmeliği', no='', surum='1.0', yer='Yönetmelikler', bicim='application/pdf', boyut=9000)]
SQL = (Path(__file__).resolve().parents[1] / 'migrations/093_teblig.sql').read_text(encoding='utf-8')
gun = lambda n: str(today() + timedelta(days=n))  # noqa: E731
cek, temiz = ortak.cek, ortak.temiz
bicim = lambda v: 'application/pdf' if v[:4] == b'%PDF' else 'image/png'  # noqa: E731


class TebligApi(gf.Api):
    """ben: hazırlayan ya da onaylayan oturum. Muhatap hesabı yalnız kişi ve 'tüm personel' seçimini bilir."""
    def __init__(self, hazirlar=True):
        super().__init__(gf.KISILER); self.tebligler, self.no, self.hazirlar, self.tb_ayar, self.tb_dosya, self.tb_kisi, self.tb_soru = {}, 0, hazirlar, dict(ana_sn=60, bilgi_sn=60, onay_sn=90, dosya_mb=None, amir_gun=1, ik_gun=3, izin_gun=3, gozden_ay=12, version=1), {}, {}, []
        self.seriler = [dict(id=gf.kimlik('seri', k), ad=a, kod=k, basamak=4, yil='bas', version=1, sonraki=1, enAz=1, ornek='DFD-%s-2026-0001' % k) for a, k in (('Tebliğ', 'TBL'), ('Talimat', 'TLM'))]; self.duzen = dict(kisaltma='DFD', ayrac='-', rev='R', talimatSeri=self.seriler[1]['id'], kurum='Deneme Kurumu', logoYer='sol', logo=None, renk='#1147b8', alanlar=list(teblig_duzen.ALANLAR), alt='Basılı kopya kontrolsüzdür.', version=1); self.numarasiz, self.erisim, self.logo_, self.unvanEtkin = 2, [], None, True
        self.unvan_ = [dict(id=gf.kimlik('unvan', a), ad=a, kisiler=k, hazirlar=False, onaylar=False, kapsam='kurum', version=None) for a, k in (('Depo Sorumlusu', ['Haruto Sato']), ('Genel Müdür', ['Ren Kobayashi']), ('Şube Müdürü', []))]
        self.tebligTur = [dict(ad=a, imza=i == 'true', version=1, seri=self.seriler['Talimat' in a]['id']) for a, i in re.findall(r"^\('([^']+)',(true|false),\d+\)", SQL, re.M)]
        self.kitaplik = [dict(id=gf.kimlik('hz', a), cesit='konu', kod=k, alan=al, ad=a, tur=t, metin=m, aktif=True, version=1, yaz=True) for k, al, a, t, m in re.findall(r"^\('konu','([^']*)','([^']*)','([^']*)','([^']*)','([^']*)'\)", SQL, re.M)]
        self.kitaplik += [dict(id=gf.kimlik('hz', a), cesit='sablon', kod=None, alan='', ad=a, tur=t, metin=m, aktif=True, version=1, yaz=True) for a, t, m in re.findall(r"^\('sablon','([^']*)','([^']*)','([^']*)'\)", SQL, re.M)]

    def ad(self, s): p = next(p for p in super().oku('/admin/hr/people')['items'] if p['subject'] == s); return (p['first_name'] + ' ' + p['last_name']).strip()

    def muhatap(self, h):
        L = [p for p in super().oku('/admin/hr/people')['items'] if h['tum'] or p['subject'] in h['kisiler']]
        return [dict(subject=p['subject'], ad=(p['first_name'] + ' ' + p['last_name']).strip(), unvan=p['title'], birim='', haric=p['subject'] in h['haric']) for p in L]

    def satir(self, t):
        h = t['hedef']; k = [x for x in self.muhatap(h) if not x['haric']]
        return dict({a: t.get(a) for a in ('id', 'no', 'revizyon', 'durum', 'konu', 'tur', 'oncelik', 'imza', 'yururluk', 'hazirlayan', 'version', 'gerekce', 'onceki', 'son', 'yayinGunu', 'yayinAt', 'onayAt')}, rev='R%d' % t['revizyon'], kime=['Tüm personel'] if h['tum'] else [self.ad(x) for x in h['kisiler']], kisi=len(k), biten=sum(self.tb_kisi.get(x['subject'], {}).get('bitti', False) for x in k) if t.get('yayinAt') else 0, geciken=0,
                    hazirlayanAd=self.ad(t['hazirlayan']), onaylayanAd=self.ad(t['onaylayan']) if t.get('onaylayan') else '', engel=self.engel(t) if t['durum'] == 'onayda' else None)

    def engel(self, t): return 'Bu tebliği siz hazırladınız. Kendi tebliğinizi onaylayamazsınız.' if t['hazirlayan'] == self.ben else ''

    def eylem(self, t):
        b, d = t['hazirlayan'] == self.ben, t['durum']
        return {'taslak': ['duzenle', 'gonder', 'iptal'] if b else [], 'duzeltme': ['duzenle', 'gonder', 'iptal'] if b else [], 'onayda': ['geri_al', 'iptal'] if b else ['iptal', 'karar'], 'planli': ['cek'], 'yayinda': ['hatirlat', 'yanitla', 'cek', 'yeni_surum']}.get(d, [])

    def oku(self, yol):
        if yol == KOK:
            return dict(today=today(), hazirlar=self.hazirlar, kurum=self.hazirlar, birimler=None, items=[self.satir(t) for t in reversed(self.tebligler.values())], ayar=self.tb_ayar, turler=self.tebligTur, gruplar=[], yerler=[dict(id=self.b('0006')['id'], ad='Ankara Şubesi')], hazir=self.kitaplik, duzen=self.duzen, seriler=self.seriler, unvanlar=self.unvan_ if self.hazirlar else None, unvanEtkin=self.unvanEtkin, numarasiz=self.numarasiz)
        if yol == KAY: return dict(items=KAYNAK)
        if yol == ARSIV:
            G = {}
            for t in self.tebligler.values():
                if t.get('yayinAt'): x = self.satir(t); G.setdefault(t['no'], dict(no=t['no'], konu=t['konu'], tur=t['tur'], seri='Talimat' if 'Talimat' in t['tur'] else 'Tebliğ', surumler=[]))['surumler'].insert(0, dict({a: x[a] for a in ('id', 'revizyon', 'rev', 'yayinAt', 'hazirlayanAd', 'onaylayanAd', 'durum', 'kisi', 'biten')}, degisiklik=t['degisiklik']))
            return dict(items=list(G.values()))
        if yol.startswith(ARSIV + '/'):
            i, _, s = yol[len(ARSIV) + 1:].partition('?islem='); self.erisim.insert(0, dict(islem=s or 'ac', ad=self.ad(self.ben), at='2026-12-21T09:00:00+03:00')); t = self.tebligler[i]; return dict(self.satir(t), **self.gorunum(t), metin=t['metin'], ekler=self.ekleri(t), erisim=self.erisim)
        if yol.startswith(KOK + '/'):
            t = self.tebligler[yol.split('/')[4]]
            return dict(self.satir(t), metin=t['metin'], hedef=t['hedef'], sinav=t['sinav'], ekler=self.ekleri(t), **self.gorunum(t), sorular=self.tb_soru, kisiler=[dict(k, **self.kisi_durumu(k['subject'], t)) for k in self.muhatap(t['hedef']) if not k['haric']], olaylar=t['olay'], surumler=[dict(id=x['id'], revizyon=x['revizyon'], rev='R%d' % x['revizyon'], durum=x['durum']) for x in self.tebligler.values() if t['id'] in (x['id'], x.get('onceki')) or x['id'] == t.get('onceki')], eylem=self.eylem(t))
        return super().oku(yol)

    def ekleri(self, t): return [dict(e, ad=self.tb_dosya[e['dosya']]['ad'], boyut=self.tb_dosya[e['dosya']]['boyut'], bicim=bicim(self.tb_dosya[e['dosya']]['veri']), kimeAd='Bilgi Teknolojileri' if e['kime'] else 'Herkese') for e in t['ekler']]

    def gorunum(self, t):
        b = self.tb_dosya.get(t['belge']); return dict(degisiklik=t['degisiklik'], ilkYayin=next((x['yayinAt'] for x in self.tebligler.values() if t['no'] and x['no'] == t['no']), None), tasarim=t.get('tasarim') or dict(self.duzen, baslik='Tebliğ'), belge=b and dict(dosya=t['belge'], ad=b['ad'], bicim=bicim(b['veri']), boyut=b['boyut'], kaynak=b.get('kaynak')))

    def handler(self, sonraki):
        asil = super().handler(sonraki)

        def handle(route):
            y = route.request.url; i = y.split('/')[-1]
            if ('/files/' in y or '/notice-sources/' in y and route.request.method == 'GET') and i in self.tb_dosya: v = self.tb_dosya[i]['veri']; return route.fulfill(status=200, content_type=bicim(v), body=v, headers={'Content-Disposition': 'attachment'})
            if '/me/notice-logo/' in y: return route.fulfill(status=200, content_type='image/png', body=self.logo_)
            return asil(route)
        return handle

    def tanim_yaz(self, yol, d):
        T = teblig_duzen.TebligDuzen(gf.DogrulayanStore(), None); i = yol.split('/')[-1]
        if '/notice-series/' in yol:
            gf.dogrula(T.seri, self.ben, i, d); s = next((s for s in self.seriler if s['id'] == i), None)
            if s and d['sonraki'] < s['enAz']: return 400, {'error': 'Bu numara verilmiş. En az %d olabilir.' % s['enAz']}
            if not s: s = dict(id=i, enAz=1, ornek=''); self.seriler.append(s)
            s.update(d, version=(d['version'] or 0) + 1)
        elif yol.endswith('/notice-design'):
            gf.dogrula(T.duzenle, self.ben, d); v = dict(d); y = v.pop('logoYeni')
            if y: self.logo_ = base64.b64decode(y)
            self.duzen = dict(v, logo=gf.kimlik('logo') if y else self.duzen['logo'] if d['logo'] else None, version=d['version'] + 1)
        elif yol.endswith('/notice-numbers'): n, self.numarasiz = self.numarasiz, 0; return 200, dict(verilen=n)
        else: gf.dogrula(T.yetki, self.ben, i, d); next(u for u in self.unvan_ if u['id'] == i).update(d, version=(d['version'] or 0) + 1)
        return 200, dict(version=2)

    def kisi_durumu(self, s, t): return dict(dict(acildi=None, onay=None, imza=None, dosya=None, son=t['son'], bitti=False, gecikti=False, izinli=False, durum='yeni'), **self.tb_kisi.get(s, {})) if t.get('yayinAt') else {}

    def yaz(self, yontem, yol, d):
        if yol.startswith(('/admin/hr/notice-series/', '/admin/hr/notice-design', '/admin/hr/notice-numbers', '/admin/hr/notice-authority/')): return self.tanim_yaz(yol, d)
        O = okuma.TebligOkuma(gf.DogrulayanStore(), None)
        if yol.startswith('/admin/hr/notice-sources/'):
            i = yol.split('/')[-1]; gf.dogrula(teblig_kaynak.TebligKaynak(gf.DogrulayanStore(), None, O, None).bagla, self.ben, i, d); x = next(x for x in KAYNAK if x['id'] == d['kaynak']); self.tb_dosya[i] = dict(ad=x['ad'], boyut=len(PDF), veri=PDF, kaynak=dict(no=x['no'], surum=x['surum']))
            return 200, dict(dosya=i, ad=x['ad'], bicim='application/pdf', boyut=len(PDF), kaynak=self.tb_dosya[i]['kaynak'])
        if yol == '/admin/hr/notice-settings': gf.dogrula(O.ayarla, self.ben, d); self.tb_ayar = dict(d, version=d['version'] + 1); return 200, dict(version=self.tb_ayar['version'])
        if yol.startswith('/admin/hr/notice-files/'):
            i, *n = yol.split('/')[4:]
            if not n: gf.dogrula(O.baslat, self.ben, i, d, 'ek'); self.tb_dosya[i] = dict(ad=d['ad'].rsplit('.', 1)[0], boyut=d['boyut'], veri=b''); return 200, dict(parca=-(-d['boyut'] // okuma.PARCA), parcaBoyu=okuma.PARCA)
            self.tb_dosya[i]['veri'] += base64.b64decode(d['icerik']); return 200, dict(hazir=True)
        if yol.startswith(KOK + '/') and yol.endswith('/remind'): return 200, dict(sent=1, waiting=2)
        if '/questions/' in yol: q = self.tb_soru[0]; gf.dogrula(teblig.Teblig(gf.DogrulayanStore()).yanitla, self.ben, yol.split('/')[4], q['id'], d); q.update(yanit=d['yanit'], yanit_at='2026-12-21T09:00:00+03:00'); return 200, dict(id=q['id'])
        if yol == '/admin/hr/notice-audience':
            h = teblig.hedef_oku(d['hedef']); L = self.muhatap(h); return 200, dict(sayi=sum(not k['haric'] for k in L), yol='Onay yetkilisinin tek onayı yeter.', kisiler=L)
        if yol == '/admin/hr/notice-types':
            t = next(t for t in self.tebligTur if t['ad'] == d['ad']); t.update(imza=d['imza'], seri=d['seri'], version=t['version'] + 1); return 200, dict(version=t['version'])
        if yol.startswith('/admin/hr/notice-library/'):
            i = yol.split('/')[-1]; gf.dogrula(teblig.Teblig(gf.DogrulayanStore()).hazir, self.ben, i, d); self.kitaplik = [h for h in self.kitaplik if h['id'] != i] + [dict(d, id=i, kod=None, alan='', yaz=True, version=(d['version'] or 0) + 1)]; return 200, dict(id=i, version=1)
        if not yol.startswith(KOK + '/'): return super().yaz(yontem, yol, d)
        i, ek = (yol.split('/') + [''])[4:6]; T = teblig.Teblig(gf.DogrulayanStore()); t = self.tebligler.get(i); o = lambda olay, a='': t['olay'].insert(0, dict(olay=olay, aciklama=a, at='2026-12-20T09:00:00+03:00', ad=self.ad(self.ben)))  # noqa: E731
        if yontem == 'PUT' and ek == 'revision':
            gf.dogrula(T.yeni_surum, self.ben, i, d); k = self.tebligler[d['kaynak']]; t = self.tebligler[i] = dict(k, id=i, onceki=k['id'], revizyon=k['revizyon'] + 1, durum='taslak', version=1, olay=[], hazirlayan=self.ben, degisiklik='', tasarim=None, yayinAt=None, onayAt=None, onaylayan=None, yururluk=None, son=None); o('surum_acildi', 'R1'); return 200, dict(id=i, version=1)
        if yontem == 'PUT':
            gf.dogrula(T.kaydet, self.ben, i, d); teblig.hedef_oku(d['veri']['hedef']); teblig.uzun(d['veri']['metin']); okuma.sinav_oku(d['veri']['sinav'])
            if not d['veri']['konu'].strip(): return 400, {'error': 'Konuyu yazın'}
            if not t: t = self.tebligler[i] = dict(id=i, no=None, revizyon=0, durum='taslak', version=0, hazirlayan=self.ben, gerekce='', olay=[])
            t.update(d['veri'], version=t['version'] + 1); o('kaydedildi'); return 200, dict(id=i, version=t['version'])
        if t['version'] != d['version']: return 409, {'error': 'Tebliğ siz açtıktan sonra değişti. Güncel hâlini yeniden açın.'}
        gf.dogrula(T.karar if ek else T.islem, self.ben, i, d); x = d['karar'] if ek else d['islem']
        if x == 'gonder' and t['revizyon'] and len(t['degisiklik']) < 5: return 400, {'error': 'Bu sürümde neyin değiştiğini yazın (en az 5 karakter)'}
        if x == 'gonder' and teblig.BOSLUK.search(t['metin']): return 400, {'error': 'Metinde köşeli parantezli boş yerler kaldı. Doldurup yeniden gönderin.'}
        if x in ('duzelt', 'cek'): teblig.gerekce_oku(d['gerekce'])
        durum = {'gonder': 'onayda', 'geri_al': 'taslak', 'iptal': 'iptal', 'cek': 'geri_cekildi', 'duzelt': 'duzeltme', 'onayla': 'planli' if (t['yayinGunu'] or '') > gun(0) else 'yayinda'}[x]; t.update(durum=durum, gerekce=d['gerekce'], version=t['version'] + 1); o(x, d['gerekce'])
        if x == 'onayla':
            if not t['no']: self.no += 1; t['no'] = 'DFD-TBL-2026-%04d' % self.no
            t.update(tasarim=dict(self.duzen, baslik='Tebliğ'), onaylayan=self.ben, onayAt='2026-12-20T10:00:00+03:00', yayinAt='2026-12-20T10:00:00+03:00' if durum == 'yayinda' else None)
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
    a = TebligApi(); i = gf.kimlik('teblig', '1'); veri = dict(konu='Depo giriş saatleri', tur='Tebliğ', oncelik='Önemli', metin='Birinci satır.\n\n<b>İkinci</b> satır.', imza=True, yururluk=gun(3), son=gun(5), yayinGunu=None, sinav=[], ekler=[], belge=None, degisiklik='', hedef=dict(tum=False, birimler=[], unvanlar=[], loks=[], gruplar=[], kisiler=['kisi-3', 'kisi-6'], haric=[]))
    a.yaz('PUT', KOK + '/' + i, dict(version=None, veri=veri)); a.yaz('PATCH', KOK + '/' + i, dict(version=1, islem='gonder', gerekce='')); a.ben = 'kisi-1'; p = t.ac(a, YOL)
    p.get_by_role('button', name=re.compile('Onay bekleyenler')).click(); cek(p, 'teblig-2-bekleyen'); p.get_by_role('button', name='Depo giriş saatleri: incele').click(); bas(p, 'Düzeltmeye geri gönder'); p.wait_for_selector('[role=alert]:has-text("Gerekçeyi yazın")')
    assert '<b>İkinci</b> satır.' in p.inner_text('main'); a.tebligler[i]['version'] += 1; bas(p, 'Onayla ve yayımla'); p.wait_for_selector('[role=alert]:has-text("sonra değişti")'); assert a.tebligler[i]['durum'] == 'onayda'
    bas(p, 'Listeye dön'); p.get_by_role('button', name='Depo giriş saatleri: incele').click(); bas(p, 'Onayla ve yayımla'); tost(p, 'DFD-TBL-2026-0001 yayımlandı'); m = p.inner_text('main'); assert 'Yayında' in m and '0 / 2 kişi tamamladı' in m and 'Açmadı' in m; cek(p, 'teblig-3-yayinda')
    bas(p, 'Yeni sürüm hazırla'); p.wait_for_selector('text=R1 sürümü'); p.get_by_label('Bu sürümde ne değişti?').fill('Giriş saati değişti'); p.get_by_label('Yürürlük tarihi').fill(gun(4)); p.get_by_label('Son onay tarihi').fill(gun(9)); bas(p, 'İleri bir tarihte'); bas(p, 'Onaya gönder'); p.wait_for_selector('[role=alert]:has-text("Yayın gününü seçin")'); p.get_by_label('Yayın günü').fill(gun(2)); bas(p, 'Onaya gönder'); tost(p, 'Onaya gönderildi')
    a.ben = 'kisi-0'; p = t.ac(a, YOL); p.get_by_role('button', name=re.compile('Onay bekleyenler')).click(); p.get_by_role('button', name='Depo giriş saatleri: incele').click(); bas(p, 'Onayla ve planla'); tost(p, 'yayın günü bekleniyor'); m = p.inner_text('main'); assert 'DFD-TBL-2026-0001 / R1' in m and 'Yayın bekliyor' in m
    bas(p, 'Geri çek'); bas(p, 'Geri çekmeyi onayla'); p.wait_for_selector('[role=alert]:has-text("Gerekçeyi yazın")'); p.get_by_label('Neden').fill('Tarih yanlış'); bas(p, 'Geri çekmeyi onayla'); tost(p, 'geri çekildi'); m = ' '.join(p.inner_text('main').split()); cek(p, 'teblig-6-cekildi'); assert 'Geri çekme nedeni: Tarih yanlış' in m and 'liste sabitlenmedi' in m and 'Yayın Yayımlanmadı' in m and 'R0 · Yayında' in m, m; temiz(p)


def ekler(t):
    """Ek yükleme, kısa sınav, yayından sonra kişi takibi, hatırlatma ve soru yanıtı."""
    a = TebligApi(); p = t.ac(a, YOL); bas(p, 'Yeni tebliğ'); p.get_by_label('Konu', exact=True).fill('Yeni raf düzeni'); p.get_by_label('Metin', exact=True).fill('Raflar yenilendi.'); d = p.get_by_label('Dosya ekle')
    d.set_input_files(dict(name='x.docx', mimeType='application/msword', buffer=b'PK\x03\x04')); p.wait_for_selector('[role=alert]:has-text("önce PDF olarak kaydedin")'); veri = png() + b'\0' * 900000; d.set_input_files(dict(name='Raf planı.png', mimeType='image/png', buffer=veri)); p.wait_for_selector('text=879 KB'); assert next(iter(a.tb_dosya.values()))['veri'] == veri
    p.get_by_label('Ek türü').select_option('onay'); p.locator('#ek-k0').select_option(a.b('BTM')['id']); bas(p, 'Soru ekle'); p.get_by_label('1. soru', exact=True).fill('Ağır yük nereye konur?'); p.get_by_label('1. soru, 1. seçenek').fill('Üst rafa'); p.get_by_label('1. soru, 2. seçenek').fill('Alt rafa'); p.get_by_label('2. seçenek doğru').check(); bas(p, 'Seçenek ekle'); p.get_by_label('3. seçeneği sil').click()
    bas(p, 'Tüm personel'); p.wait_for_selector('text=7 kişiye gidecek'); cek(p, 'teblig-7-ek-sinav'); bas(p, 'Onaya gönder'); tost(p, 'Onaya gönderildi'); x = next(iter(a.tebligler.values())); assert x['sinav'] == [dict(s='Ağır yük nereye konur?', o=['Üst rafa', 'Alt rafa'], d=1)] and x['ekler'] == [dict(dosya=next(iter(a.tb_dosya)), tip='onay', kime=a.b('BTM')['id'])], x
    an = '2026-12-20T10:00:00+03:00'; x.update(durum='yayinda', no='DFD-TBL-2026-0001', yayinAt=an, onayAt=an, onaylayan='kisi-1'); a.tb_kisi = {'kisi-1': dict(durum='tamam', bitti=True, onay=an, imza=an, dosya=gf.kimlik('imza')), 'kisi-2': dict(durum='gecikti', gecikti=True), 'kisi-3': dict(durum='izinli', izinli=True)}; a.tb_soru = [dict(id=gf.kimlik('soru'), subject='kisi-2', ad='Haruto Sato', soru='<b>Ne zaman</b> başlıyor?', at=an, yanit=None, yanit_at=None)]
    p = t.ac(a, YOL); assert '1 / 7' in p.inner_text('main table'); bas(p, 'Yeni raf düzeni'); p.wait_for_selector('text=1 / 7 kişi tamamladı'); m = p.inner_text('main'); assert 'Alt rafa (doğru)' in m and 'Zorunlu onaylı' in m and '<b>Ne zaman</b>' in m; cek(p, 'teblig-8-takip'); bas(p, 'Geciken (1)'); assert p.locator('main .kay tbody tr').filter(has_text='Haruto Sato').count() == 1 and not p.locator('main .kay tbody tr').filter(has_text='Ren Kobayashi').count()
    bas(p, 'Bekleyenlere hatırlat'); tost(p, '1 kişiye hatırlatma'); bas(p, 'Yanıtla'); p.wait_for_selector('[role=alert]:has-text("Yanıtı yazın")'); p.get_by_label('Yanıtınız').fill('Pazartesi.'); bas(p, 'Yanıtla'); p.wait_for_selector('text=Yanıt: Pazartesi.')


def ayarlar(t):
    a = TebligApi(); p = t.ac(a, YOL); bas(p, 'Tanımlar ve ayarlar'); assert p.get_by_role('button', name='Ayarları kaydet').is_disabled(); p.get_by_label('Bir dosya en çok (MB)').fill('25'); p.get_by_label('Ana metin en az (sn)').fill(''); bas(p, 'Ayarları kaydet'); p.wait_for_selector('[role=alert]:has-text("Sayı alanlarını")'); p.get_by_label('Ana metin en az (sn)').fill('45'); g = p.get_by_label('Talimatı gözden geçirme (kaç ayda bir)'); assert g.input_value() == '12'; g.fill(''); bas(p, 'Ayarları kaydet'); tost(p, 'Ayarlar kaydedildi'); assert (a.tb_ayar['dosya_mb'], a.tb_ayar['ana_sn'], a.tb_ayar['gozden_ay'], a.tb_ayar['version']) == (25, 45, None, 2)
    a = TebligApi(); p = t.ac(a, YOL); bas(p, 'Tanımlar ve ayarlar'); s = p.get_by_role('switch', name='Duyuru için ıslak imza'); assert s.get_attribute('aria-checked') == 'false' and p.get_by_role('switch').count() == 17 + 6; s.click(); tost(p, 'Duyuru için'); assert s.get_attribute('aria-checked') == 'true'
    assert p.locator('main tbody tr').count() == 143 + 3; bas(p, 'Yeni kayıt'); p.get_by_label('Ad', exact=True).fill('Toplantı çağrısı'); bas(p, 'Kaydet'); p.wait_for_selector('[role=alert]:has-text("Metni yazın")'); p.get_by_label('Metin', exact=True).fill('[tarih] günü toplantı.'); bas(p, 'Kaydet'); tost(p, 'Kaydedildi'); cek(p, 'teblig-4-ayar')
    p.get_by_label('Kütüphanede ara').fill('toplantı ça'); bas(p, 'Toplantı çağrısı'); bas(p, 'Listeden kaldır'); tost(p, 'Listeden kaldırıldı'); assert p.locator('main tbody tr').count() == 3
    p = t.ac(TebligApi(hazirlar=False), YOL); assert not p.get_by_role('button', name='Yeni tebliğ').count() and not p.get_by_role('button', name='Tanımlar ve ayarlar', exact=True).count()
    p = t.ac(TebligApi(), YOL, w=390, h=844)
    for ad in (None, 'Tanımlar ve ayarlar', 'Tebliğler', 'Yeni tebliğ'):
        if ad: bas(p, ad)
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), ad
    cek(p, 'teblig-5-telefon')


def yaz_say(p): p.evaluate("() => { window.yazdi = []; window.print = () => { const k = document.getElementById('teblig-baski'); window.yazdi.push([k.innerText, k.querySelectorAll('.tkpdf img').length, k.querySelectorAll('canvas').length]) } }")


def tanimlar(t):
    a = TebligApi(); a.seriler[0].update(enAz=12, sonraki=12); p = t.ac(a, YOL); bas(p, 'Tanımlar ve ayarlar'); n = p.get_by_role('group', name='Tebliğ', exact=True); assert 'DFD-TBL-%s-0012' % str(today())[:4] in n.inner_text()
    n.get_by_label('Sıradaki numara').fill('5'); n.get_by_role('button', name='Tebliğ serisini kaydet').click(); p.wait_for_selector('[role=alert]:has-text("En az 12 olabilir")'); n.get_by_label('Sıradaki numara').fill('500'); n.get_by_label('Yıl').select_option('yok'); assert 'DFD-TBL-0500' in n.inner_text(); n.get_by_role('button', name='Tebliğ serisini kaydet').click(); tost(p, 'Numara serisi kaydedildi'); assert (a.seriler[0]['sonraki'], a.seriler[0]['yil']) == (500, 'yok')
    bas(p, 'Yeni numara serisi ekle'); y = p.get_by_role('group', name='Yeni numara serisi'); y.get_by_label('Belge adı').fill('Karar'); y.get_by_label('Kod').fill('krr'); assert 'DFD-KRR-' in y.inner_text(); y.get_by_role('button', name='Yeni serisini kaydet').click(); tost(p, 'Numara serisi kaydedildi'); p.get_by_label('Duyuru numara serisi').select_option(label='krr'); tost(p, 'Duyuru için'); assert next(x for x in a.tebligTur if x['ad'] == 'Duyuru')['seri'] == a.seriler[2]['id']
    bas(p, 'Numara ver'); bas(p, 'Evet, 2 talimata numara ver'); tost(p, '2 talimata numara verildi'); assert not p.get_by_text('talimatın numarası yok').count()
    o = p.get_by_role('article', name='Belge görünümü'); assert 'Logo yüklenmedi' in o.inner_text() and p.get_by_role('button', name='Tasarımı kaydet').is_disabled(); p.get_by_label('Kurum adı').fill('Yeni Kurum'); bas(p, 'Kırmızı'); p.get_by_label('Yürürlük', exact=True).uncheck(); p.get_by_label('Logo yükle').set_input_files(dict(name='l.png', mimeType='image/png', buffer=png())); p.wait_for_selector('.tkust img')
    assert 'Yeni Kurum' in o.inner_text() and 'Yürürlük' not in o.inner_text() and p.evaluate("getComputedStyle(document.querySelector('.tkust')).borderBottomColor") == 'rgb(177, 14, 28)'; cek(p, 'teblig-9-tanim'); bas(p, 'Tasarımı kaydet'); tost(p, 'Belge tasarımı kaydedildi'); assert a.logo_ == png() and a.duzen['renk'] == '#b10e1c' and 'yururluk' not in a.duzen['alanlar']; bekle_resim(p, '.tkust img')
    p.get_by_label('Unvan veya kişi ara').fill('haruto'); g = p.get_by_role('region', name='Görev yetkileri'); assert g.locator('tbody tr').count() == 1; p.get_by_role('switch', name='Depo Sorumlusu hazırlama ve gönderme yetkisi').click(); tost(p, 'Depo Sorumlusu unvanının'); p.get_by_label('Depo Sorumlusu kimlere').select_option('kendi_birim'); p.wait_for_function('() => !document.querySelector("[aria-label=\\"Depo Sorumlusu kimlere\\"]").disabled'); assert (a.unvan_[0]['hazirlar'], a.unvan_[0]['kapsam'], a.unvan_[0]['version']) == (True, 'kendi_birim', 2)
    p.get_by_label('Unvan veya kişi ara').fill(''); assert 'Şu an kimse yok' in g.inner_text(); bas(p, 'Yetkisi olanlar (1)'); assert g.locator('tbody tr').count() == 1
    p = t.ac(a, YOL, w=390, h=844); bas(p, 'Tanımlar ve ayarlar'); p.wait_for_selector('.tkagit'); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'); cek(p, 'teblig-15-tanim-telefon')
    bas(p, 'Yeni tebliğ'); bas(p, 'Ön izleme'); p.wait_for_selector('.tkagit'); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'); cek(p, 'teblig-16-on-izleme-telefon')


def bekle_resim(p, s): p.wait_for_function("s => { const r = document.querySelector(s); return r && r.complete && r.naturalWidth > 0 }", arg=s)


def hazir_belge(t):
    a = TebligApi(); p = t.ac(a, YOL); bas(p, 'Yeni tebliğ'); p.get_by_label('Konu', exact=True).fill('Forklift kullanımı'); bas(p, 'Hazır belge yükleyeceğim'); assert p.get_by_label('Açıklama (isteğe bağlı)').count(); bas(p, 'Onaya gönder'); p.wait_for_selector('[role=alert]:has-text("Hazır belgeyi yükleyin")'); assert not a.tebligler
    p.get_by_label('Belge seç').set_input_files(dict(name='Forklift Talimatı.pdf', mimeType='application/pdf', buffer=PDF)); p.wait_for_selector('text=Yüklenen: Forklift Talimatı'); p.get_by_label('Fotoğraf ekle').set_input_files(dict(name='Alan.png', mimeType='image/png', buffer=png())); p.wait_for_selector('#ek-t0'); bas(p, 'Tüm personel'); p.wait_for_selector('text=7 kişiye gidecek'); cek(p, 'teblig-10-hazir-form')
    bas(p, 'Ön izleme'); p.wait_for_selector('.tkagit canvas'); m = p.locator('.tkagit').inner_text(); assert 'Onayda verilir' in m and 'Forklift Talimatı' in m and 'Kime: Tüm personel' in m and 'Onay bekliyor' in m; cek(p, 'teblig-11-on-izleme'); yaz_say(p); bas(p, 'Yazdır'); p.wait_for_function('() => window.yazdi.length'); assert p.evaluate('window.yazdi[0].slice(1)') == [2, 0] and not p.locator('#teblig-baski').count()
    bas(p, 'Personelin telefonunda'); p.wait_for_selector('.tktel canvas'); m = p.locator('.tktel').inner_text(); assert '60 saniye' in m and 'Alan' in m and p.locator('.tktel input').is_disabled(); cek(p, 'teblig-12-telefonda'); bas(p, 'Düzenlemeye dön'); assert p.get_by_label('Konu', exact=True).input_value() == 'Forklift kullanımı'
    bas(p, 'Onaya gönder'); tost(p, 'Onaya gönderildi'); x = next(iter(a.tebligler.values())); assert a.tb_dosya[x['belge']]['ad'] == 'Forklift Talimatı' and len(x['ekler']) == 1; assert 'Hazır belge' in p.inner_text('main'); bas(p, 'Ön izleme'); p.wait_for_selector('.tkagit canvas'); bas(p, 'Tebliğe dön'); bas(p, 'Onaydan geri al'); tost(p, 'taslağa döndü'); bas(p, 'Düzenle'); assert 'Forklift Talimatı' in p.inner_text('main'); bas(p, 'Burada yazacağım'); p.get_by_label('Metin', exact=True).fill('Burada yazıldı.'); bas(p, 'Taslak olarak kaydet'); tost(p, 'Taslak kaydedildi'); assert next(iter(a.tebligler.values()))['belge'] is None


def kutuphaneden(t):
    a = TebligApi(); p = t.ac(a, YOL); bas(p, 'Yeni tebliğ'); a.zorla = {KAY: 503}; bas(p, 'Kütüphaneden seçeceğim'); p.wait_for_selector('[role=alert]'); a.zorla = {}; bas(p, 'Kütüphaneden seçeceğim'); s = p.get_by_label('Kütüphanedeki doküman'); s.wait_for(); bas(p, 'Onaya gönder'); p.wait_for_selector('[role=alert]:has-text("Kütüphaneden doküman seçin")'); assert not a.tebligler
    assert s.locator('optgroup').count() == 2; s.select_option(label='DFD-TLM-2026-0001 · Forklift kullanımı (v2.0)'); p.wait_for_selector('text=Bağlanan: DFD-TLM-2026-0001'); assert p.get_by_label('Konu', exact=True).input_value() == 'Forklift kullanımı'; bas(p, 'Tüm personel'); p.wait_for_selector('text=7 kişiye gidecek'); cek(p, 'teblig-17-kutuphaneden')
    bas(p, 'Ön izleme'); p.wait_for_selector('.tkagit canvas'); assert 'DFD-TLM-2026-0001, sürüm 2.0' in p.locator('.tkagit').inner_text(); bas(p, 'Düzenlemeye dön'); bas(p, 'Onaya gönder'); tost(p, 'Onaya gönderildi'); x = next(iter(a.tebligler.values())); assert a.tb_dosya[x['belge']]['kaynak']['surum'] == '2.0' and x['metin'] == ''; assert 'Kütüphanedeki doküman' in p.inner_text('main')
    bas(p, 'Onaydan geri al'); tost(p, 'taslağa döndü'); bas(p, 'Düzenle'); p.wait_for_selector('text=Bağlanan: DFD-TLM-2026-0001'); bas(p, 'Hazır belge yükleyeceğim'); assert 'Yüklenen:' not in p.inner_text('main')


def kutuphane(t):
    a = TebligApi(); i, j = gf.kimlik('kt', '1'), gf.kimlik('kt', '2'); an = '2026-12-20T10:00:00+03:00'; d = gf.kimlik('kt', 'dosya'); a.tb_dosya[d] = dict(ad='Hazır talimat', boyut=len(PDF), veri=PDF); T = dict(a.duzen, baslik='Tebliğ')
    ortak_ = dict(konu='Depo giriş saatleri', tur='Tebliğ', oncelik='Normal', imza=True, yururluk=gun(3), son=gun(5), yayinGunu=None, sinav=[], ekler=[], hedef=dict(tum=True, birimler=[], unvanlar=[], loks=[], gruplar=[], kisiler=[], haric=[]), hazirlayan='kisi-0', onaylayan='kisi-1', gerekce='', olay=[], version=3, onayAt=an, yayinAt=an, no='DFD-TBL-2026-0004', tasarim=T)
    a.tebligler = {i: dict(ortak_, id=i, revizyon=0, durum='yenilendi', metin='', belge=d, degisiklik=''), j: dict(ortak_, id=j, onceki=i, revizyon=1, durum='yayinda', metin='Yeni metin <b>x</b>', belge=None, degisiklik='Çıkış saati eklendi')}
    p = t.ac(a, YOL); p.get_by_role('button', name='Depo giriş saatleri').first.click(); bas(p, 'Kütüphanedeki sürümleri'); p.wait_for_selector('#tu-baslik'); S = p.locator('.tut tbody tr'); assert S.count() == 2 and 'Çıkış saati eklendi' in S.nth(0).inner_text() and 'İlk yayın' in S.nth(1).inner_text() and not a.erisim; cek(p, 'teblig-13-surumler')
    p.get_by_role('button', name='R0 sürümünü aç').click(); p.wait_for_selector('.tkagit canvas'); assert 'Yerine yenisi geçti' in p.inner_text('main') and p.get_by_role('link', name='Hazır talimat').count(); yaz_say(p); bas(p, 'Yazdır'); p.wait_for_function('() => window.yazdi.length'); assert [x['islem'] for x in a.erisim] == ['yazdir', 'ac'] and p.evaluate('window.yazdi[0][1]') == 2
    bas(p, 'Sürümlere dön'); p.get_by_role('button', name='R1 sürümünü aç').click(); p.wait_for_selector('.tkagit:has-text("Yeni metin <b>x</b>")'); m = p.locator('.tkagit').inner_text(); assert 'Bu sürümde değişen' in m and 'R1' in m; bas(p, 'Kim açtı, kim indirdi'); assert 'Yazdırdı' in p.inner_text('main'); bas(p, 'Sürümlere dön'); bas(p, 'Kütüphaneye dön'); bas(p, 'Geri çekilenler (0)'); assert 'Uyan belge yok' in p.inner_text('main'); bas(p, 'Hepsi (1)'); cek(p, 'teblig-14-kutuphane')
    p = t.ac(a, '/insan-kaynaklari/dokuman-yonetimi', w=390, h=844); bas(p, 'Kütüphane'); p.wait_for_selector('text=DFD-TBL-2026-0004'); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'); a.zorla = {ARSIV + '/' + j: 503}; bas(p, 'Depo giriş saatleri'); p.get_by_role('button', name='R1 sürümünü aç').click(); p.wait_for_selector('[role=alert]')


def siralama(t):
    """KAR-035 ve KAR-038: aramada büyüteç, başlıklarda Sırala ve Filtrele."""
    a = TebligApi(); ortak_ = dict(tur='Tebliğ', oncelik='Normal', imza=False, yururluk=gun(3), yayinGunu=None, sinav=[], ekler=[], hedef=dict(tum=True, birimler=[], unvanlar=[], loks=[], gruplar=[], kisiler=[], haric=[]), hazirlayan='kisi-0', gerekce='', metin='M', belge=None, degisiklik='', revizyon=0, durum='taslak')
    a.tebligler = {i: dict(ortak_, id=i, konu=k, son=s, durum=d) for i, k, s, d in ((gf.kimlik('sr', '1'), 'Çay saati', gun(9), 'taslak'), (gf.kimlik('sr', '2'), 'Zimmet düzeni', gun(5), 'onayda'), (gf.kimlik('sr', '3'), 'Ağ kullanımı', gun(20), 'taslak'))}
    p = t.ac(a, YOL); konular = lambda: p.locator('main table.tbl tbody tr td:nth-child(2) button').all_inner_texts(); B = lambda ad: p.get_by_role('button', name=ad, exact=True); th = lambda n: p.locator('main table.tbl thead th').nth(n).get_attribute('aria-sort')
    assert p.locator('.bky-ar svg').count() and [th(n) for n in range(6)] == ['none'] * 6
    B('Konu sütununa göre sırala').click(); assert konular() == ['Ağ kullanımı', 'Çay saati', 'Zimmet düzeni'] and th(1) == 'ascending'
    B('Konu sütununa göre sırala').click(); assert konular() == ['Zimmet düzeni', 'Çay saati', 'Ağ kullanımı'] and th(1) == 'descending'
    B('Son tarih sütununa göre sırala').click(); assert konular() == ['Zimmet düzeni', 'Çay saati', 'Ağ kullanımı'] and th(1) == 'none' and th(4) == 'ascending'
    B('Son tarih sütununu filtrele').click(); g = p.get_by_label('Tebliğ ara'); p.wait_for_function("() => document.activeElement.id === 'teb-ara'"); assert g.get_attribute('placeholder') == 'Son tarih sütununda ara'
    g.fill('çay'); assert konular() == []; B('Son tarih sütununu filtrele').click(); assert konular() == ['Çay saati'] and g.get_attribute('placeholder') == 'Konu veya numara ara'; g.fill('')
    B('Durum sütununu filtrele').click(); p.wait_for_function("() => document.activeElement.closest('#teb-suz')"); p.get_by_role('button', name='Taslak (2)').click(); assert konular() == ['Çay saati', 'Ağ kullanımı'] and B('Durum sütununu filtrele').get_attribute('data-on') == '1'
    ortak.cek(p, 'siralama'); bas(p, 'Tanımlar ve ayarlar'); B('Unvan sütununa göre sırala').click(); U = p.locator('table:has(th:has-text("Kimlere")) tbody tr td:first-child'); d = U.all_inner_texts(); B('Unvan sütununa göre sırala').click(); assert len(d) > 1 and U.all_inner_texts() == d[::-1]; ortak.cek(p, 'siralama-ayar')
    p = t.ac(a, YOL, w=390, h=844); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'); ortak.cek(p, 'siralama-390')


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(); s = b.new_page(); s.set_content(''.join('<div style="break-after:%s"><h1>Sayfa %d</h1><p>Hazır talimat ğüşıöç</p></div>' % ('auto' if i == 2 else 'page', i) for i in (1, 2))); global PDF; PDF = s.pdf(format='A4'); t = Dizi(b); tum = [kapilar, hazirlama, onay, ekler, ayarlar, tanimlar, hazir_belge, kutuphaneden, kutuphane, siralama]
        for f in [f for f in tum if f.__name__ in sys.argv] or tum: f(t)
        b.close(); assert not t.hata, t.hata[:5]
    print('PASS')


if __name__ == '__main__': main()
