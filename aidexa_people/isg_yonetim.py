"""EXA-117 (İSG-K11): İSG Yönetimi modülünün kayıtları.

Kişi, birim ve lokasyon İnsan Kaynakları'ndan okunur; burada yalnız kimlikleri saklanır, adları her okumada güncel kayıttan gelir.
Kaza, KKD teslimi, eğitim ve NACE kaydı İSG ve Uyum ekranıyla ORTAKTIR (hr_records 'isg' alanı ve learning_record); kopyası tutulmaz.
Bu modülün kendi kayıtları hr_record tablosunda 'iy' ile başlayan türlerdir; tür başına kapalı alan listesi ve kurallar aşağıdadır.
TC kimlik no, ücret, IBAN, muayene sonucu ve sağlık ayrıntısı bu yoldan dönmez.
"""
import re
from datetime import date, timedelta
from .domain import Conflict, Forbidden, Invalid, today
from .hr_records import MODUL, SGK_TUR, TEKIL, Bool, Bos, Gun, IsgEgitim, Kimlik, Kisi, Liste, Nesne, Sec, T, Tam, kucuk, tekil_ad
from .izinli import gunluk, izinler
from .personnel import WORKING
from .titles import tr_sort_key
from .yetki_kapi import SALT, TANITIM, YOK, Izin

ALAN = 'isgyon'
UYGULAMA = 'occupational-safety'  # katalogdaki İSG uygulaması; sayfayı açan yetkiyle aynıdır
EN_COK = 20000
CL = ('az', 'tehlikeli', 'cok')
HESAP = {'az_tehlikeli': 'az', 'tehlikeli': 'tehlikeli'}
EKIP_TUR = ('İlk yardım', 'Yangın söndürme', 'Tahliye', 'Arama kurtarma', 'Koruma ve güvenlik')


def Saat(v):
    if not isinstance(v, str) or not re.fullmatch(r'([01][0-9]|2[0-3]):[0-5][0-9]', v): raise Invalid('Saat 00:00 biçiminde olmalı')
    return v


def Oge(v):
    if not isinstance(v, str) or not re.fullmatch(r'[a-z0-9-]{1,20}', v): raise Invalid('Geçersiz belge kodu')
    return v


def Baglanti(v):
    v = T(300, False)(v)
    if v and not re.match(r'https?://', v): raise Invalid('Bağlantı https:// ile başlamalı')
    return v


def Uclu(f): return Nesne(az=f, tehlikeli=f, cok=f)


MEVZUAT = dict(ad=T(300), tarih=T(300), kapsam=T(2000, False), durum=T(300, False))
# tür: (alan doğrulayıcı, kişiye bağlı mı: None hayır / True zorunlu / False isteğe bağlı)
TURLER = {
    'iykurum': (Nesne(ad=T(200, False), lokasyon=T(160, False), adres=T(300, False), surekli=Bool, hizmet=Sec('dis', 'ic'), baslangic=Bos(Gun)), None),
    'iyayar': (Nesne(tekrarYil=Uclu(Tam(1, 20)), temelSaat=Uclu(Tam(1, 100)), muayeneAy=Uclu(Bos(Tam(1, 120))), tatbikatAy=Tam(1, 120), esik=Liste(Tam(1, 25), 3, 3)), None),
    'iymevayar': (Nesne(siklik=Sec('gunluk', 'haftalik'), saat=Saat, kaynak=Nesne(rg=Bool, mbs=Bool, csgb=Bool), onay=Sec('İSG sorumlusu', 'İş güvenliği uzmanı', 'İşyeri hekimi'), bildirim=Bool), None),
    'iysinif': (Uclu(T(1000, False)), None),
    'iyfaaliyet': (Nesne(kod=T(20), tanim=T(300), sinif=Sec(*CL), asil=Bool), None),
    'iykatalog': (Nesne(kod=T(20), tanim=T(300), sinif=Sec(*CL)), None),
    'iyegttanim': (Nesne(ad=T(120), kaynak=T(80, False), uygulama=T(300, False), sure=T(120, False), durum=T(120, False)), None),
    'iyevrak': (Nesne(ad=T(120), aciklama=T(300, False), periyot=Sec(0, 30, 91, 182, 365, 730, 1095)), None),
    'iyrisk': (Nesne(tehlike=T(300), faaliyet=Kimlik, o=Tam(1, 5), s=Tam(1, 5), onlem=T(500, False)), False),  # kişi: sorumlu
    'iytemsilci': (Nesne(baslangic=Bos(Gun)), True),
    'iyekip': (Nesne(ad=T(120), tur=Sec(*EKIP_TUR), birim=Bos(Kimlik), uyeler=Liste(Kisi, 200), baslangic=Bos(Gun)), False),  # kişi: sorumlu
    'iysablon': (Nesne(ad=T(120), kanal=Sec('sms', 'eposta', 'bildirim'), konu=T(160, False), tetik=T(120, False), metin=T(1000)), None),
    'iytakip': (Nesne(ad=T(120), istenme=Bos(Gun), son=Bos(Gun), teslim=Bos(Gun)), True),
    'iyfirma': (Nesne(ad=T(160), tel=T(40, False), birim=Bos(Kimlik), onay=Gun, bitis=Gun, uzman=T(120), uzmanSinif=Sec('', 'A', 'B', 'C'), uzmanTel=T(40, False), uzmanEp=T(160, False), hekim=T(120), hekimTel=T(40, False), hekimEp=T(160, False)), None),
    'iytalep': (Nesne(belge=T(200), firma=T(160), birim=Bos(Kimlik), istenme=Gun, son=Bos(Gun), gelis=Bos(Gun), not_=T(300, False)), None),
    'iytatbikat': (Nesne(tur=Sec('yangin', 'tahliye', 'patlama', 'kimyasal', 'deprem', 'ilkyardim'), tarih=Gun, senaryo=T(300), katilim=Tam(0, 100000), periyot=Tam(1, 12), belge=Nesne(katilim=Bool, form=Bool, rapor=Bool, dof=Bool, plan=Bool)), None),
    'iyekipman': (Nesne(ad=T(160), grup=Sec('kaldirma', 'yapi', 'basinc', 'lpg', 'elektrik', 'yangin'), kod=T(80, False), son=Bos(Gun), periyot=Tam(0, 120), kontrolor=T(160, False)), None),
    'iydof': (Nesne(tespit=Gun, kaynak=Sec('kaza', 'ramak', 'denetim', 'tatbikat', 'diger'), aciklama=T(500), kok=T(500, False), faaliyet=T(500), termin=Bos(Gun), kapanis=Bos(Gun)), True),  # kişi: sorumlu
    'iyklasor': (Nesne(birim=Bos(Kimlik), isaret=Liste(Nesne(k=Oge, d=Sec('var', 'yok', 'teyit')), 300)), None),
    'iymevek': (Nesne(kod=T(20), link=Baglanti, **MEVZUAT), None),
    'iymevust': (Nesne(kod=T(20), **MEVZUAT), None),
    'iymevaday': (Nesne(kod=T(20), tarih=T(300), kapsam=T(2000, False), durum=T(300, False)), None),
    'iymevarsiv': (Nesne(kod=T(20), arsivTarih=Gun, **MEVZUAT), None),
    'iymevlog': (Nesne(tarih=Gun, kaynak=T(80), baslik=T(400), kod=T(20), aciklama=T(400, False)), None),
}
TEKIL |= {'iykurum', 'iyayar', 'iymevayar', 'iysinif'}


def kural(D, degisen):
    bugun = today().isoformat(); degisen_tur = {t for t, *_ in degisen}
    for tur, _, eski, yeni in degisen:
        e = eski and eski['data']; y = yeni and yeni['data']
        if not y: continue
        if tur == 'iyayar' and not y['esik'][0] < y['esik'][1] < y['esik'][2]: raise Invalid('Risk eşikleri küçükten büyüğe sıralı olmalı')
        elif tur == 'iyfirma' and y['bitis'] < y['onay']: raise Invalid('Sözleşme bitiş tarihi onay tarihinden önce olamaz')
        elif tur == 'iyekip' and len(set(y['uyeler'])) != len(y['uyeler']): raise Invalid('Bir üye birden fazla yazılmış')
        elif tur == 'iyklasor' and len({x['k'] for x in y['isaret']}) != len(y['isaret']): raise Invalid('Bir belge birden fazla yazılmış')
        elif tur == 'iytakip':
            if y['teslim'] and y['teslim'] > bugun: raise Invalid('Teslim tarihi bugünden sonra olamaz')
            if y['son'] and y['istenme'] and y['son'] < y['istenme']: raise Invalid('Son tarih istenme tarihinden önce olamaz')
            if e and eski['subject'] != yeni['subject']: raise Conflict('Takip kaydının kişisi değişmez')
        elif tur == 'iytalep':
            if y['son'] and y['son'] < y['istenme']: raise Invalid('Son tarih istenme tarihinden önce olamaz')
            if y['gelis'] and not y['istenme'] <= y['gelis'] <= bugun: raise Invalid('Geliş tarihi istenme tarihinden önce veya bugünden sonra olamaz')
        elif tur == 'iytatbikat' and y['tarih'] > bugun: raise Invalid('Tatbikat tarihi bugünden sonra olamaz')
        elif tur == 'iyekipman' and y['son'] and y['son'] > bugun: raise Invalid('Son kontrol tarihi bugünden sonra olamaz')
        elif tur == 'iydof':
            if y['tespit'] > bugun: raise Invalid('Tespit tarihi bugünden sonra olamaz')
            if y['termin'] and y['termin'] < y['tespit']: raise Invalid('Termin tarihi tespit tarihinden önce olamaz')
            if y['kapanis'] and not y['tespit'] <= y['kapanis'] <= bugun: raise Invalid('Kapanış tarihi geçersiz')
            if e and e['kapanis']: raise Conflict('Kapanmış DÖF kaydı değiştirilemez')
    if sum(r['data']['asil'] for r in D['iyfaaliyet'].values()) > 1: raise Conflict('Yalnız bir faaliyet asıl iş olabilir')
    if any(r['data']['faaliyet'] not in D['iyfaaliyet'] for r in D['iyrisk'].values()): raise Conflict('Bu faaliyet risk değerlendirmesinde kullanılıyor; önce o risk kaydını silin')
    if 'iyegttanim' in degisen_tur and not D['iyegttanim']: raise Conflict('En az bir eğitim tanımı kalmalı')
    for t, m in (('iyegttanim', 'eğitim tanımı'), ('iyevrak', 'evrak tanımı'), ('iysablon', 'şablon'), ('iyekip', 'ekip')): tekil_ad(D[t].values(), lambda r: r['data']['ad'], f'Bu adla bir {m} zaten var')
    for t, m in (('iykatalog', 'NACE kodu katalogda'), ('iymevek', 'mevzuat kodu havuzda'), ('iymevust', 'mevzuat kodu güncel sürümlerde')): tekil_ad(D[t].values(), lambda r: r['data']['kod'], f'Bu {m} zaten var')
    if len({r['subject'] for r in D['iytemsilci'].values()}) != len(D['iytemsilci']): raise Conflict('Bu kişi zaten çalışan temsilcisi')
    if len({r['data']['birim'] for r in D['iyklasor'].values()}) != len(D['iyklasor']): raise Conflict('Bu birimin klasör kaydı zaten var; sayfayı yenileyin')


def birimler(tur, d): return {d['birim']} - {None} if 'birim' in d else set()
def kisiler(tur, d): return set(d['uyeler']) if tur == 'iyekip' else set()


MODUL[ALAN] = (TURLER, kural, birimler, kisiler)


def yetki(roller, k, uygulama=UYGULAMA):
    """(yazabilir mi, neden, okuma kapsamı, yazma izni). roller: portal rolleri; k: yetki düzeni etkinse kişinin kararı. Kural sayfayı açan yetkiyle aynıdır."""
    if 'access-' + uygulama not in roller: raise Forbidden('Bu modüle erişim yetkiniz yok')
    if k is None or 'portal-admin' in roller: return True, '', None, Izin()
    L = [(max(n for e, n in d.items() if e.startswith('app/' + uygulama + '/')), kisi, tur, v) for (d, kisi, tur), v in zip(k.satir, k.vekil) if any(n and e.startswith('app/' + uygulama + '/') for e, n in d.items())]
    if not L: raise Forbidden(YOK)
    def kapsam(S): return None if any(x is None for x in S) else frozenset().union(*S)
    W = [(kisi, v) for n, kisi, tur, v in L if n >= 2 and tur == 'tam']
    z = Izin('' if W else TANITIM if all(tur == 'tanitim' for _, _, tur, _ in L) else SALT)
    if W: z.sinir = kapsam([x for x, _ in W]); z.kaynak = W if any(v for _, v in W) else ()
    return bool(W), z.red, kapsam([x for _, x, _, _ in L]), z


def ayri(satirlar, kimlik, ad, *ekler):
    """Ekranda karışmasın diye aynı adı taşıyanlara sırayla ekler (sicil no, birim, üst birim, kod) eklenir; sonuç tekildir."""
    out, kalan = {}, list(satirlar)
    for ek in (lambda r: '', *ekler):
        grup = {}
        for r in kalan: x = ek(r); grup.setdefault(kucuk(ad(r) + (f' ({x})' if x else '')), []).append((r, ad(r) + (f' ({x})' if x else '')))
        kalan = []
        for l in grup.values():
            if len(l) == 1 and kucuk(l[0][1]) not in {kucuk(v) for v in out.values()}: out[kimlik(l[0][0])] = l[0][1]
            else: kalan += [r for r, _ in l]
    for n, r in enumerate(sorted(kalan, key=kimlik), 1): out[kimlik(r)] = f'{ad(r)} · {n}'
    return out


class IsgYonetim:
    def __init__(self, store, kayit, saglik, tatil=None):
        """kayit: HrRecords; saglik: IsgSaglik; tatil(ilk, son): resmî tatil günleri."""
        self.store, self.kayit, self.saglik, self.tatil = store, kayit, saglik, tatil or (lambda a, b: ())
        self.egitim = IsgEgitim(store, None)

    # ---- satır okuma (veritabanı); çevirme aşağıdaki işlevlerdedir
    def birim_satir(self, c):
        return c.execute("""SELECT u.id,u.code,u.name,u.parent_id,u.active,u.hazard_class,u.location_id,l.name AS lok,l.kind,l.address,y.name AS sehir FROM aidexa_people.units u
          LEFT JOIN aidexa_people.location l ON l.id=u.location_id LEFT JOIN aidexa_people.city y ON y.code=l.city_code LIMIT 5000""").fetchall()

    def kisi_satir(self, c):
        return c.execute("SELECT p.subject,p.registry_no,concat_ws(' ',p.first_name,p.last_name) AS ad,p.title,p.unit_id,p.start_date,p.hazard_class," + WORKING + " AS calisan FROM aidexa_people.person p WHERE p.account_type='staff' LIMIT 10000", (today(),)).fetchall()

    def izin_satir(self, c): return izinler(c, today(), today())

    def test_seti(self, c): return {str(x['id']): x['data']['ad'] for x in c.execute("SELECT id,data FROM aidexa_people.hr_record WHERE kind='testset'").fetchall()}

    @staticmethod
    def _birim(R):
        U = {str(r['id']): r for r in R}
        def ust(r): return U.get(str(r['parent_id']))
        def yer(r):
            n = 0
            while r and not r['location_id'] and n < 50: r = ust(r); n += 1
            return r if r and r['location_id'] else None
        ad = ayri(R, lambda r: str(r['id']), lambda r: r['name'], lambda r: (ust(r) or {}).get('name') or '', lambda r: r['code'])
        out = {}
        for i, r in U.items():
            y = yer(r); out[i] = {'id': i, 'ad': ad[i], 'lokasyon': lokasyon(y), 'adres': (y or {}).get('address') or '', 'merkez': bool(y and y['kind'] == 'merkez'), 'sinif': HESAP.get(r['hazard_class'], ''), 'aktif': r['active']}
        m = next((r for r in R if r['kind'] == 'merkez'), None)
        return out, {'lokasyon': lokasyon(m), 'adres': (m or {}).get('address') or ''}

    @staticmethod
    def _kisi(R, birim, kapsam, izin):
        B = lambda r: birim.get(str(r['unit_id']))  # noqa: E731
        ad = ayri([r for r in R if r['calisan']], lambda r: r['subject'], lambda r: r['ad'], lambda r: r['registry_no'] or (B(r) or {}).get('ad') or '', lambda r: (B(r) or {}).get('ad') or '')
        var = {kucuk(a) for a in ad.values()}
        L = [{'id': r['subject'], 'ad': ad[r['subject']], 'gorev': r['title'] or '', 'birim': str(r['unit_id']) if B(r) else None, 'giris': r['start_date'], 'sinif': HESAP.get(r['hazard_class'], '') or (B(r) or {}).get('sinif', '')}
             | ({'izinli': {'vekil': izin[r['subject']], 'ad': ad.get(izin[r['subject']], '')}} if r['subject'] in izin else {})  # A-286: yalnız bugün izinli olduğu ve vekili
             for r in R if r['calisan'] and (kapsam is None or r['subject'] in kapsam)]
        eski = ayri([r for r in R if not r['calisan']], lambda r: r['subject'], lambda r: r['ad'] + ' (ayrıldı)', lambda r: r['registry_no'] or '')
        return sorted(L, key=lambda r: tr_sort_key(r['ad'])), {s: a if kucuk(a) not in var else a + ' · eski kayıt' for s, a in eski.items()}

    def oku(self, roller, k):
        from .ik_bildirim import is_gunu
        yaz, neden, kapsam, _ = yetki(roller, k); ic = lambda s: s is None or kapsam is None or s in kapsam  # noqa: E731
        with self.store.tx() as c:
            birim, merkez = self._birim(self.birim_satir(c)); kisi, eski = self._kisi(self.kisi_satir(c), birim, kapsam, gunluk(self.izin_satir(c), today()))
            kendi = [r for r in self.kayit._oku(c, TURLER, en_cok=EN_COK) if ic(r['subject'])]
            ortak = {}
            for r in self.kayit._oku(c, ('olay', 'kkt', 'kk', 'egturu', 'mturu', 'isyeri'), en_cok=EN_COK): ortak.setdefault(r['kind'], []).append(r)
        olay = [r['data'] | {'id': r['id']} for r in ortak.get('olay', [])]; gun = [date.fromisoformat(d['d']) for d in olay if d['tur'] in SGK_TUR]
        tatil = set(self.tatil(min(gun), max(gun) + timedelta(days=20))) if gun else set()
        kalem = {r['id']: r['data']['ad'] for r in ortak.get('kk', [])}; tur = {r['data']['kid']: r['data'] for r in ortak.get('egturu', [])}
        egitim = [x for x in self.egitim.listing()['items'] if ic(x['subject']) and str(x['training_id']) in tur]
        kullanilan = {r['subject'] for r in kendi} | {u for r in kendi if r['kind'] == 'iyekip' for u in r['data']['uyeler']} | {r['subject'] for r in ortak.get('kkt', [])} | {x['subject'] for x in egitim}
        dolu = {p['birim'] for p in kisi}
        return {
            'bugun': today(), 'yaz': yaz, 'neden': neden, 'items': [{f: r[f] for f in ('id', 'kind', 'subject', 'sort', 'data', 'version')} for r in kendi], 'merkez': merkez, 'kisi': kisi,
            'eski': {s: a for s, a in eski.items() if s in kullanilan and ic(s)}, 'birim': [b for i, b in sorted(birim.items(), key=lambda q: (not q[1]['merkez'], tr_sort_key(q[1]['ad']))) if b['aktif'] or i in dolu], 'kapali': {i: b['ad'] for i, b in birim.items() if not b['aktif'] and i not in dolu},
            'isyeri': [{'id': r['id'], 'version': r['version'], 'sort': r['sort'], **r['data']} for r in ortak.get('isyeri', [])],
            'kaza': [{**{f: d[f] for f in ('id', 'tur', 'd', 'yer', 't', 'sgk', 'dof')}, 'loc': (birim.get(d['loc']) or {}).get('ad', 'Kapanmış lokasyon'), 'kolluk': d.get('kolluk'), 'son': is_gunu(date.fromisoformat(d['d']), 3, tatil) if d['tur'] in SGK_TUR else None} for d in sorted(olay, key=lambda d: d['d'], reverse=True)],
            'kkd': [{'id': r['id'], 'subject': r['subject'], 'kkd': kalem.get(r['data']['k'], 'Silinmiş kalem'), 'model': r['data'].get('model', ''), 'adet': r['data'].get('adet'), 'verilis': r['data']['teslim'], 'yenileme': r['data']['yen'], 'tutanak': r['data']['tut'] == 'İmzalı', 'egitim': r['data'].get('egitim'), 'durum': r['data']['durum']}
                    for r in sorted(ortak.get('kkt', []), key=lambda r: r['data']['no'], reverse=True) if ic(r['subject'])],
            'egitim': [{'subject': x['subject'], 'tur': 'temel' if tur[str(x['training_id'])]['per'] == 'sinif' else 'diger', 'ad': tur[str(x['training_id'])]['ad'], 'ay': tur[str(x['training_id'])]['ay'], 'tarih': x['completed'], 'bitis': x['expires']} for x in egitim if x['completed']],
            'muayeneTuru': [{'id': r['id'], 'ad': r['data']['ad'], 'kay': r['data']['kay'], 'ay': r['data']['ay']} for r in ortak.get('mturu', []) if r['data']['aktif']]}

    def yaz(self, actor, roller, k, d):
        """NACE ve resmî sınıf ('isyeri') İSG ve Uyum ile ortak kayıttır ve onun kurallarıyla yazılır; diğer türler bu modülündür. İki alan aynı istekte yazılmaz."""
        from .db import vekaleten
        _, _, _, z = yetki(roller, k)
        if z.red: raise Forbidden(z.red)
        if z.kaynak: vekaleten.set({'kisiler': z.vekaleten(None), 'n': 0})
        L = d.get('changes'); isyeri = isinstance(L, list) and bool(L) and all(isinstance(x, dict) and x.get('kind') == 'isyeri' for x in L)
        return self.kayit.save(actor, 'isg' if isyeri else ALAN, d, sinir=z.sinir)

    def saglik_oku(self, actor, roller, k):
        """Yalnız tür, tarih, yenileme ve talep durumu. Sağlık yetkisi ayrıca aranır (hassas.py); muayene sonucu, özel durum ve not dönmez."""
        _, _, kapsam, _ = yetki(roller, k); r = self.saglik.listele(actor)
        if r['kapali']: return {'kapali': r['kapali'], 'muayene': [], 'test': []}
        with self.store.tx() as c: S = self.test_seti(c)
        L = [x for x in r['items'] if kapsam is None or x['subject'] in kapsam]
        return {'kapali': '', 'muayene': [{'subject': x['subject'], 'tur': x['data']['tip'], 'tarih': x['data']['taken'], 'yenileme': x['data']['renew']} for x in L if x['tur'] == 'muayene'],
                'test': [{'subject': x['subject'], 'ad': S.get(x['data']['tsid'], 'Rapor / test'), 'istenme': x['data']['ist'], 'son': x['data']['son'], 'durum': x['data']['durum']} for x in L if x['tur'] == 'talep' and x['data']['durum'] != 'İptal']}


def lokasyon(r): return '' if not r else r['lok'] + (' · ' + r['sehir'] if r['sehir'] and kucuk(r['sehir']) not in kucuk(r['lok']) else '')
