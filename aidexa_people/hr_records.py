"""EXA-121: Performans ve Zimmet Paneli ekranlarının sunucuda karşılığı olmayan kayıtları (migrations/053).

Tek tablo, tür başına kapalı alan listesi: burada tanımlı olmayan tür veya alan kabul edilmez. Bir ekranın işlemi birden çok
kaydı birlikte değiştirir (demirbaş + servis kaydı gibi); hepsi tek işlemde, tek kilit altında ve kayıt sürümüyle yazılır.
Kurallar değişiklik uygulandıktan SONRAKİ duruma bakar; biri tutmazsa hiçbiri yazılmaz.
Sağlık raporu, muayene ve test sonucu, belge dosyası için tür YOKTUR; bu yoldan kaydedilemez.
"""
import re
from psycopg.types.json import Jsonb
from . import ik_erisim
from .db import uuid
from .domain import Conflict, Forbidden, Invalid, day, shape, subject, text, today, version

KILIT = 8216053
EN_COK_DEGISIKLIK = 200
EN_COK_KAYIT = 5000


# ---- alan doğrulayıcıları: değer alır, temizlenmiş değeri döndürür
def T(n, zorunlu=True): return lambda v: text(v, n, zorunlu)


def Cok(n, en_az=0):
    """Satır sonu içerebilen metin (tutanak)."""
    def f(v):
        if not isinstance(v, str): raise Invalid('Geçersiz metin')
        v = v.replace('\r\n', '\n').strip()
        if not en_az <= len(v) <= n or any(ord(c) < 32 and c != '\n' for c in v): raise Invalid('Geçersiz metin uzunluğu veya karakter')
        return v
    return f


def Tam(a, b):
    def f(v):
        if type(v) is not int or not a <= v <= b: raise Invalid(f'Değer {a} ile {b} arasında tam sayı olmalı')
        return v
    return f


def Sayi(a, b):
    def f(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not a <= v <= b: raise Invalid(f'Değer {a} ile {b} arasında olmalı')
        return round(v, 2)
    return f


def Bool(v):
    if type(v) is not bool: raise Invalid('Geçersiz seçim')
    return v


def Gun(v): return day(v).isoformat()
def Kimlik(v): return str(uuid(v))
def Kisi(v): return subject(v)


def Sec(*l):
    def f(v):
        if not isinstance(v, (str, int)) or isinstance(v, bool) or v not in l: raise Invalid('Geçersiz seçim')
        return v
    return f


def Bos(f): return lambda v: None if v is None else f(v)


def Liste(f, en_cok, en_az=0):
    def g(v):
        if not isinstance(v, list) or not en_az <= len(v) <= en_cok: raise Invalid('Geçersiz liste')
        return [f(x) for x in v]
    return g


def Nesne(**alan):
    alan = {k.rstrip('_'): d for k, d in alan.items()}  # not_ ve def_: Python'un ayrılmış sözcükleri

    def f(v):
        shape(v, tuple(alan))
        return {k: d(v[k]) for k, d in alan.items()}
    return f


ROL360 = ('Kendisi', 'Üst', 'Ast', 'Eşdeğer')
KIMLIK = r'[A-Za-z0-9_-]{1,40}'


def Ic(v):
    """Form içindeki bölüm/yetkinlik/soru kimliği."""
    if not isinstance(v, str) or not re.fullmatch(KIMLIK, v): raise Invalid('Geçersiz kimlik')
    return v


FORM = Nesne(ad=T(120), kitle=Sec('Tüm çalışanlar', 'Yöneticiler'), aktif=Bool, bolumler=Liste(Nesne(
    id=Ic, ad=T(120), ag=Tam(0, 100), yet=Liste(Nesne(id=Ic, ad=T(120), ag=Tam(0, 100), sorular=Liste(Nesne(id=Ic, m=T(300)), 30, 1)), 20, 1)), 20, 1))

# tür: (alan doğrulayıcı, kişiye bağlı mı: None hayır / True zorunlu / False isteğe bağlı)
PERFORMANS = {
    'donem': (Nesne(ad=T(80), bas=Gun, bit=Gun, son=Gun, hB=Gun, hS=Gun, oB=Gun, oS=Gun, yB=Gun, yS=Gun, tB=Gun, tS=Gun, kal=Gun, sonuc=Gun, form=Kimlik, formY=Kimlik, durum=Sec('Planlandı', 'Açık', 'Kapandı')), None),
    'form': (FORM, None),
    'skala': (Nesne(etiket=Liste(Nesne(n=Tam(1, 5), ad=T(40), acik=T(200, False)), 5, 5)), None),
    'hkategori': (Nesne(ad=T(80), tur=Sec('all', 'yer', 'birim'), aktif=Bool), None),
    'hsablon': (Nesne(ad=T(120), acik=T(300, False), tip=Sec('Sayısal', 'Sözel'), ag=Tam(1, 100), deger=T(40, False), olcu=T(40), kat=Kimlik, aktif=Bool), None),
    'kalibrasyon': (Nesne(kalOn=Bool, hedefAg=Tam(0, 100), fark=Sayi(0, 4), azami=Sayi(0, 2), dagilim=Bool, kilit=Bool, roller=Liste(Sec('İK', 'Birim Yöneticisi', 'Eğitim ve Yetkinlik Yöneticisi', 'Denetmen'), 4)), None),
    'hatirlatma': (Nesne(asama=Sec('Hedef belirleme', 'Öz değerlendirme', 'Yönetici değerlendirmesi', '360° geri bildirim', 'Kalibrasyon toplantısı', 'Sonuçların paylaşılması'), grup=Sec('Öz değerlendirme bekleyen', 'Yönetici değerlendirmesi bekleyen', 'Başlamayan', 'Tüm katılımcılar'), zaman=Sec(-7, -3, -1, 0, 1, 3), kanal=Liste(Sec('Portal', 'E-posta', 'Mobil'), 3, 1), yon=Bool, aktif=Bool), None),
    'amir360': (Nesne(birim=Kimlik), True),
    'sayi360': (Nesne(ast=Tam(1, 5), es=Tam(1, 5)), None),
    'degerlendirme': (Nesne(donem=Kimlik, hedef=Tam(0, 100), oz=Bos(Sayi(1, 5)), yon=Bos(Sayi(1, 5)), not_=T(500, False), durum=Sec('Başlamadı', 'Öz değerlendirme', 'Yöneticide', 'Tamamlandı')), True),
    'hedef': (Nesne(ad=T(120), acik=T(300, False), tip=Sec('Sayısal', 'Sözel'), kat=Kimlik, birim=Bos(Kimlik), ag=Tam(1, 100), il=Tam(0, 100), gercek=T(120)), None),
    'geri360': (Nesne(deg=Sec(90, 180, 270, 360), kapsam=T(160), kisiler=Liste(Nesne(s=Kisi, il=Sec(*ROL360)), 60, 1), yanit=Liste(Nesne(i=Tam(0, 59), p=Sayi(1, 5), n=T(500, False)), 60)), True),
}
DEPODA, ZIMMETTE, IADE, SERVISTE, HURDA = ST = ('Depoda', 'Zimmette', 'İade bekliyor', 'Serviste', 'Hurda')
KKDLER = {
    'kk': (Nesne(ad=T(80), kat=T(60), ay=Tam(1, 120), std=T(80, False), aktif=Bool), None),
    'gr': (Nesne(ad=T(120), risk=T(300, False), hedef=T(40), items=Liste(Kimlik, 60), per=Liste(Nesne(k=Kimlik, ay=Tam(1, 120)), 60)), None),
}
ZIMMET = {
    'zkat': (Nesne(ad=T(80), ac=T(200, False), on=Bool), None),
    'zkalem': (Nesne(cat=Kimlik, ad=T(120), marka=T(80), model=T(80), on=Bool), None),
    'zdemirbas': (Nesne(no=Tam(1, 9999999), k=Kimlik, seri=T(80), d=Gun, st=Sec(*ST), tut=Sec('—', 'İmza bekliyor', 'İmzalı', 'Eksik'), alis=Gun, bedel=Sayi(0, 1e9), loc=Kimlik, raf=T(120, False),
                        used=Bool, yen=Bos(Gun), tpl=Bos(Kimlik), rtpl=Bos(Kimlik), hg=T(300, False)), False),
    'zservis': (Nesne(no=Tam(1, 9999999), item=Kimlik, giris=Gun, neden=T(300), firma=T(120, False), bedel=Sayi(0, 1e9), durum=Sec('Açık', 'Kapalı', 'İptal'), cikis=Bos(Gun), sonuc=T(60, False)), None),
    'ztutanak': (Nesne(tur=Sec('Zimmet teslim', 'İade'), ad=T(120), metin=Cok(4000, 30), on=Bool, def_=Bool), None),
    'kkt': (Nesne(no=Tam(1, 9999999), k=Kimlik, teslim=Gun, yen=Gun, tut=Sec('İmza bekliyor', 'İmzalı', 'Eksik'), tpl=Bos(Kimlik), durum=Sec('Aktif', 'Yenilendi', 'İptal')), True),
    **KKDLER,
}
ALANLAR = {'performans': PERFORMANS, 'zimmet': ZIMMET}
# KKD kalemi ve görev tanımı İSG ve Uyum ekranında yapılır; Zimmet Paneli yalnız okur.
OKUNAN = {'zimmet': set(KKDLER)}
TEKIL = {'skala', 'kalibrasyon', 'sayi360'}


def kucuk(s): return s.strip().replace('İ', 'i').replace('I', 'ı').casefold()


def tekil_ad(rows, ad, mesaj):
    gorulen = set()
    for r in rows:
        k = kucuk(ad(r))
        if k in gorulen: raise Conflict(mesaj)
        gorulen.add(k)


def _form(d):
    if sum(b['ag'] for b in d['bolumler']) != 100: raise Invalid('Bölüm ağırlıkları toplamı 100 olmalı')
    if any(sum(y['ag'] for y in b['yet']) != 100 for b in d['bolumler']): raise Invalid('Her bölümde yetkinlik ağırlıkları toplamı 100 olmalı')


def _donem(d):
    if d['bit'] <= d['bas']: raise Invalid('Bitiş tarihi başlangıçtan sonra olmalı')
    if not d['bas'] <= d['son'] <= d['bit']: raise Invalid('Son gün dönem aralığı içinde olmalı')
    for a, b in (('hB', 'hS'), ('oB', 'oS'), ('yB', 'yS'), ('tB', 'tS')):
        if not d['bas'] <= d[a] <= d[b] <= d['bit']: raise Invalid('Aşama tarihleri dönem aralığı içinde ve sıralı olmalı')
    if d['oB'] < d['hS']: raise Invalid('Öz değerlendirme, hedef belirleme bittikten sonra başlamalı')
    if d['kal'] < d['yS']: raise Invalid('Kalibrasyon toplantısı yönetici değerlendirmesi bittikten sonra olmalı')
    if not d['kal'] <= d['sonuc'] <= d['bit']: raise Invalid('Sonuç paylaşım tarihi kalibrasyondan sonra ve dönem bitişinden önce olmalı')


def performans(D, degisen):
    """D: tür -> {id: kayıt}; degisen: [(tür, id, eski, yeni)]"""
    don, form, kat = D['donem'], D['form'], D['hkategori']
    for tur, _, eski, yeni in degisen:
        e = eski and eski['data']; y = yeni and yeni['data']
        if tur == 'donem':
            if e is None:
                if y['durum'] != 'Planlandı': raise Invalid('Yeni dönem Planlandı durumunda başlar')
            elif e['durum'] == 'Kapandı': raise Conflict('Kapanmış dönem değiştirilemez')
            elif y is None:
                if e['durum'] != 'Planlandı': raise Conflict('Yalnız planlanan dönem silinebilir')
            elif (e['durum'], y['durum']) not in {('Planlandı', 'Planlandı'), ('Planlandı', 'Açık'), ('Açık', 'Açık'), ('Açık', 'Kapandı')}: raise Conflict('Dönem durumu bu şekilde değişmez')
            if y:
                _donem(y)
                if y['durum'] != 'Kapandı':
                    for k, kitle in (('form', 'Tüm çalışanlar'), ('formY', 'Yöneticiler')):
                        f = form.get(y[k])
                        if not f or not f['data']['aktif'] or f['data']['kitle'] != kitle: raise Invalid('Çalışan ve yönetici formunu seçin')
        elif tur == 'form':
            if y: _form(y)
        elif tur == 'skala':
            if [x['n'] for x in y['etiket']] != [1, 2, 3, 4, 5]: raise Invalid('Skala 1 ile 5 arasındaki puanlardan oluşur')
            tekil_ad(y['etiket'], lambda x: x['ad'], 'Bir etiket birden fazla puanda kullanılmış')
        elif tur == 'hsablon':
            if y and y['tip'] == 'Sayısal' and not y['deger']: raise Invalid('Sayısal şablonda hedef değeri gerekir')
        elif tur == 'kalibrasyon':
            if len(set(y['roller'])) != len(y['roller']) or (y['kalOn'] and not y['roller']): raise Invalid('Kalibrasyon açıkken en az bir katılımcı rol seçin')
        elif tur == 'hatirlatma':
            if y and len(set(y['kanal'])) != len(y['kanal']): raise Invalid('Bir kanal birden fazla yazılmış')
        elif tur == 'degerlendirme':
            if e and y and (e['donem'] != y['donem'] or eski['subject'] != yeni['subject']): raise Invalid('Değerlendirmenin kişisi ve dönemi değişmez')
            p = don.get((y or e)['donem'])
            if not p or p['data']['durum'] != 'Açık': raise Conflict('Değerlendirme yalnız açık dönemde değişir')
            if y is None:
                if e['durum'] != 'Başlamadı': raise Conflict('Yalnız başlamamış değerlendirme listeden çıkarılır')
            else:
                if y['yon'] is not None and y['oz'] is None: raise Invalid('Yönetici puanından önce öz değerlendirme puanı girilmeli')
                uygun = {'Tamamlandı'} if y['yon'] is not None else {'Yöneticide'} if y['oz'] is not None else {'Başlamadı', 'Öz değerlendirme'}
                if y['durum'] not in uygun: raise Invalid('Değerlendirme durumu puanlarla uyuşmuyor')
        elif tur == 'geri360':
            if e is None:
                if y['yanit']: raise Invalid('Yeni 360° değerlendirme yanıtsız başlar')
                ks = [k['s'] for k in y['kisiler']]
                if len(set(ks)) != len(ks): raise Invalid('Bir değerlendirici birden fazla seçilmiş')
                if any((k['il'] == 'Kendisi') != (k['s'] == yeni['subject']) for k in y['kisiler']): raise Invalid('Değerlendirici ilişkisi geçersiz')
                if y['deg'] != 90 * len({k['il'] for k in y['kisiler']}): raise Invalid('Değerlendirme kapsamı seçilen gruplarla uyuşmuyor')
            elif y:
                if eski['subject'] != yeni['subject'] or any(e[k] != y[k] for k in ('deg', 'kapsam', 'kisiler')): raise Conflict('Başlatılmış 360° değerlendirmenin kişileri değişmez')
                i = [a['i'] for a in y['yanit']]
                if len(set(i)) != len(i) or any(a >= len(y['kisiler']) for a in i) or not {a['i'] for a in e['yanit']} <= set(i): raise Invalid('Geçersiz yanıt')
    dl = sorted((r['data'] for r in don.values()), key=lambda d: d['bas'])
    tekil_ad(dl, lambda d: d['ad'], 'Bu adla başka bir dönem var')
    if any(a['bit'] >= b['bas'] for a, b in zip(dl, dl[1:])): raise Conflict('Dönem tarihleri başka bir dönemle çakışıyor')
    if sum(d['durum'] == 'Açık' for d in dl) > 1: raise Conflict('Aynı anda yalnız bir dönem açık olabilir')
    tekil_ad(form.values(), lambda r: r['data']['ad'], 'Bu adla başka bir form var')
    for d in dl:
        for k in ('form', 'formY'):
            if d[k] not in form: raise Conflict('Dönemde kullanılan form silinemez')
            if d['durum'] != 'Kapandı' and not form[d[k]]['data']['aktif']: raise Conflict('Dönemde kullanılan form pasife alınamaz')
    if any(d['donem'] not in don for d in (r['data'] for r in D['degerlendirme'].values())): raise Conflict('Değerlendirmesi olan dönem silinemez')
    tekil_ad(kat.values(), lambda r: r['data']['ad'], 'Bu adla başka bir kategori var')
    if not any(r['data']['aktif'] for r in kat.values()): raise Conflict('En az bir etkin hedef kategorisi kalmalı')
    tekil_ad(D['hsablon'].values(), lambda r: r['data']['ad'], 'Bu adla başka bir şablon var')
    for r in list(D['hsablon'].values()) + list(D['hedef'].values()):
        if r['data']['kat'] not in kat: raise Conflict('Hedef veya şablonda kullanılan kategori silinemez')
    if sum(r['data']['ag'] for r in D['hedef'].values()) > 100: raise Conflict('Hedeflerin toplam ağırlığı 100 değerini aşamaz')
    if len({(r['data']['asama'], r['data']['grup'], r['data']['zaman']) for r in D['hatirlatma'].values()}) != len(D['hatirlatma']): raise Conflict('Aynı aşama, kitle ve zamanlamayla başka bir kural var')
    if len({r['data']['birim'] for r in D['amir360'].values()}) != len(D['amir360']): raise Conflict('Bu birimin amiri zaten tanımlı')
    if len({(r['subject'], r['data']['donem']) for r in D['degerlendirme'].values()}) != len(D['degerlendirme']): raise Conflict('Bu kişi değerlendirme listesinde zaten var')
    acik = [r['subject'] for r in D['geri360'].values() if len(r['data']['yanit']) < len(r['data']['kisiler'])]
    if len(set(acik)) != len(acik): raise Conflict('Bu kişi için süren bir 360° değerlendirme var')


GECIS = {(DEPODA, ZIMMETTE), (DEPODA, SERVISTE), (DEPODA, HURDA), (ZIMMETTE, IADE), (ZIMMETTE, DEPODA), (ZIMMETTE, SERVISTE), (IADE, DEPODA), (IADE, SERVISTE), (SERVISTE, DEPODA), (SERVISTE, HURDA)}


def kkt_kurali(D, degisen):
    """KKD teslim kayıtları: silinmez, kişi ve kalem değişmez, kişi başına kalemde tek geçerli kayıt olur."""
    bugun = today().isoformat()
    for tur, _, eski, yeni in degisen:
        if tur != 'kkt': continue
        if yeni is None: raise Conflict('KKD teslim kaydı silinmez, iptal edilir')
        e = eski and eski['data']; y = yeni['data']
        if y['k'] not in D['kk']: raise Invalid('KKD kalemi bulunamadı')
        if y['yen'] <= y['teslim']: raise Invalid('Yenileme tarihi teslim tarihinden sonra olmalı')
        if y['teslim'] > bugun: raise Invalid('Teslim tarihi bugünden ileri olamaz')
        if e is None:
            if y['durum'] != 'Aktif' or y['tut'] == 'İmzalı': raise Invalid('Yeni teslim kaydı geçerli ve imzasız başlar')
        else:
            if e['durum'] != 'Aktif': raise Conflict('Kapanmış KKD teslim kaydı değiştirilemez')
            if eski['subject'] != yeni['subject'] or any(e[k] != y[k] for k in ('no', 'k', 'teslim')): raise Conflict('KKD teslim kaydının kişisi, kalemi ve teslim tarihi değişmez')
    tekil_ad(D['kkt'].values(), lambda r: str(r['data']['no']), 'Kayıt numarası başka bir oturumda kullanıldı; ekran yenilendi')
    ak = [(r['subject'], r['data']['k']) for r in D['kkt'].values() if r['data']['durum'] == 'Aktif']
    if len(set(ak)) != len(ak): raise Conflict('Bu kişide bu KKD kaleminin geçerli bir teslim kaydı var')


def zimmet(D, degisen):
    kat, kalem, dem, srv, tut = D['zkat'], D['zkalem'], D['zdemirbas'], D['zservis'], D['ztutanak']
    bugun = today().isoformat()
    for tur, ident, eski, yeni in degisen:
        e = eski and eski['data']; y = yeni and yeni['data']
        if tur == 'zdemirbas':
            if y is None:
                if e['st'] != DEPODA or e['used'] or any(r['data']['item'] == ident for r in srv.values()): raise Conflict('Zimmet veya servis geçmişi olan demirbaş silinmez, hurdaya ayrılır')
                continue
            if (yeni['subject'] is not None) != (y['st'] in (ZIMMETTE, IADE)) or (y['tut'] == '—') != (yeni['subject'] is None): raise Invalid('Demirbaş durumu ile zimmet kişisi uyuşmuyor')
            if y['alis'] > bugun: raise Invalid('Alış tarihi bugünden ileri olamaz')
            if y['st'] == HURDA and not y['hg']: raise Invalid('Hurdaya ayırma gerekçesi zorunludur')
            if yeni['subject'] and y['yen'] and y['yen'] <= y['d']: raise Invalid('Yenileme tarihi teslim tarihinden sonra olmalı')
            if y['k'] not in kalem: raise Invalid('Kalem tanımı bulunamadı')
            if any(y[k] and y[k] not in tut and (not e or e[k] != y[k]) for k in ('tpl', 'rtpl')): raise Invalid('Tutanak şablonu bulunamadı')
            if e is None:
                if y['st'] != DEPODA or y['used']: raise Invalid('Yeni demirbaş depoda başlar')
            else:
                if e['st'] == HURDA: raise Conflict('Hurdaya ayrılmış demirbaş değiştirilemez')
                if e['st'] != y['st'] and (e['st'], y['st']) not in GECIS: raise Conflict('Demirbaş durumu bu şekilde değişmez')
                if e['no'] != y['no']: raise Conflict('Demirbaş numarası değişmez')
                if e['used'] and (not y['used'] or e['k'] != y['k']): raise Conflict('Zimmet veya servis geçmişi olan demirbaşın kalem tanımı değiştirilemez')
                if e['st'] != y['st'] and not y['used']: raise Invalid('Zimmet veya servis geçmişi olan demirbaş kullanılmış sayılır')
                if e['st'] == y['st'] and eski['subject'] != yeni['subject']: raise Conflict('Zimmet kişisi değişmez; önce iade alın')
            if y['st'] == ZIMMETTE and (not e or e['st'] == DEPODA) and not kalem[y['k']]['data']['on']: raise Conflict('Kalem tanımı pasif; bu demirbaş zimmete verilemez')
        elif tur == 'zservis':
            if y is None: raise Conflict('Servis kaydı silinmez, iptal edilir')
            if y['item'] not in dem: raise Invalid('Demirbaş bulunamadı')
            if y['giris'] > bugun: raise Invalid('Giriş tarihi bugünden ileri olamaz')
            if (y['cikis'] is not None) != (y['durum'] == 'Kapalı'): raise Invalid('Çıkış tarihi yalnız kapanan kayıtta bulunur')
            if y['cikis'] and not y['giris'] <= y['cikis'] <= bugun: raise Invalid('Çıkış tarihi girişten önce veya bugünden ileri olamaz')
            if e is None:
                if y['durum'] != 'Açık': raise Invalid('Yeni servis kaydı açık başlar')
            elif e['durum'] != 'Açık': raise Conflict('Kapanmış servis kaydı değiştirilemez')
            elif e['item'] != y['item'] or e['no'] != y['no']: raise Conflict('Servis kaydının demirbaşı değişmez')
        elif tur == 'ztutanak':
            if y and ('[KİŞİ]' not in y['metin'] or '[DEMİRBAŞ]' not in y['metin']): raise Invalid('Metinde [KİŞİ] ve [DEMİRBAŞ] alanları bulunmalı')
            if y is None and any(ident in (r['data']['tpl'], r['data'].get('rtpl')) for t in ('zdemirbas', 'kkt') for r in D[t].values()): raise Conflict('Tutanakta kullanılmış şablon silinemez; pasife alabilirsiniz')
        elif tur == 'zkalem' and y and (not e or e['cat'] != y['cat']) and not (y['cat'] in kat and kat[y['cat']]['data']['on']): raise Invalid('Etkin bir kategori seçin')
    kkt_kurali(D, degisen)
    tekil_ad(kat.values(), lambda r: r['data']['ad'], 'Bu adla bir kategori zaten var')
    if any(t == 'zkat' for t, *_ in degisen) and kat and not any(r['data']['on'] for r in kat.values()): raise Conflict('En az bir aktif kategori kalmalı')
    tekil_ad(kalem.values(), lambda r: '\n'.join(kucuk(r['data'][k]) for k in ('ad', 'marka', 'model')), 'Aynı ad, marka ve model ile bir kalem tanımı zaten var')
    if any(r['data']['cat'] not in kat for r in kalem.values()): raise Conflict('Kalem tanımı bağlı kategori silinemez')
    if any(r['data']['k'] not in kalem for r in dem.values()): raise Conflict('Demirbaşı olan kalem tanımı silinemez')
    tekil_ad(dem.values(), lambda r: r['data']['seri'], 'Bu seri no başka bir demirbaşta kayıtlı')
    for t in (dem, srv): tekil_ad(t.values(), lambda r: str(r['data']['no']), 'Kayıt numarası başka bir oturumda kullanıldı; ekran yenilendi')
    acik = sorted(r['data']['item'] for r in srv.values() if r['data']['durum'] == 'Açık')
    if acik != sorted(i for i, r in dem.items() if r['data']['st'] == SERVISTE): raise Conflict('Servisteki demirbaş ile açık servis kaydı uyuşmuyor')
    tekil_ad(tut.values(), lambda r: r['data']['tur'] + '\n' + kucuk(r['data']['ad']), 'Bu türde aynı adla bir şablon var')
    for t in ('Zimmet teslim', 'İade'):
        l = [r['data'] for r in tut.values() if r['data']['tur'] == t]
        v = [d for d in l if d['def']]
        if len(v) > 1 or any(not d['on'] for d in v) or (not v and any(d['on'] for d in l)): raise Conflict('Her türde bir etkin varsayılan şablon bulunur')


KURAL = {'performans': performans, 'zimmet': zimmet}


def birimler(tur, d):
    """Kayıttaki birim kimlikleri: gerçek birim kaydı olmalı."""
    alan = {'amir360': ('birim',), 'hedef': ('birim',), 'zdemirbas': ('loc',)}.get(tur, ())
    return {d[k] for k in alan if d[k]}


def kisiler(tur, d): return {k['s'] for k in d['kisiler']} if tur == 'geri360' else set()


def alan(area):
    if area not in ALANLAR: raise Invalid('Geçersiz kayıt alanı')
    return ALANLAR[area]


def coz(area, d):
    """İstek gövdesi -> (konu, özet, [(tür, kimlik, sürüm, yeni kayıt ya da None)]); biçim denetimi, veritabanı gerekmez."""
    turler = alan(area); shape(d, ('changes', 'topic', 'summary'))
    konu = text(d['topic'], 60, False); ozet = text(d['summary'], 300, False)
    if not isinstance(d['changes'], list) or not 1 <= len(d['changes']) <= EN_COK_DEGISIKLIK: raise Invalid('Geçersiz değişiklik listesi')
    istek = []
    for x in d['changes']:
        shape(x, ('kind', 'id', 'version', 'subject', 'sort', 'data'))
        if not isinstance(x['kind'], str) or x['kind'] not in turler or x['kind'] in OKUNAN.get(area, ()): raise Invalid('Geçersiz kayıt türü')
        tur = x['kind']; dogrula, kisi = turler[tur]; ident = str(uuid(x['id']))
        surum = None if x['version'] is None else version(x['version'])
        if x['data'] is None:
            if surum is None or tur in TEKIL: raise Invalid('Bu kayıt silinemez')
            istek.append((tur, ident, surum, None)); continue
        if not isinstance(x['data'], dict): raise Invalid('Geçersiz alanlar')
        sub = None if x['subject'] is None else subject(x['subject'])
        if (kisi is True and sub is None) or (kisi is None and sub is not None): raise Invalid('Personel seçimi geçersiz')
        if type(x['sort']) is not int or not 0 <= x['sort'] <= 100000: raise Invalid('Geçersiz sıra')
        istek.append((tur, ident, surum, {'id': ident, 'kind': tur, 'subject': sub, 'sort': x['sort'], 'data': dogrula(x['data'])}))
    if len({i[1] for i in istek}) != len(istek): raise Invalid('Bir kayıt birden fazla yazılmış')
    return konu, ozet, istek


def uygula(area, hepsi, istek, actor, ik=False):
    """hepsi: {kimlik: kayıt}. Sürüm, kendi kaydı ve alan kuralları; sonuç [(tür, kimlik, eski, yeni)]."""
    turler = alan(area); D = {t: {} for t in turler}; degisen = []
    for r in hepsi.values(): D[r['kind']][r['id']] = r
    for tur, ident, surum, yeni in istek:
        eski = hepsi.get(ident)
        if (eski is None) != (surum is None) or (eski and (eski['version'] != surum or eski['kind'] != tur)): raise Conflict('Kayıt başka bir oturumda değişti; ekran yenilendi')
        if ik and actor.casefold() in {str(r['subject']).casefold() for r in (eski, yeni) if r}: raise Forbidden(ik_erisim.KENDI_KAYDI)
        if yeni: D[tur][ident] = yeni
        else: del D[tur][ident]
        degisen.append((tur, ident, eski, yeni))
    for t in TEKIL & set(turler):
        if len(D[t]) > 1: raise Conflict('Bu tanım zaten kayıtlı')
    KURAL[area](D, degisen)
    return degisen


class HrRecords:
    def __init__(self, store): self.store = store

    @staticmethod
    def _oku(c, turler, kilit=False):
        rows = c.execute('SELECT id,kind,subject,sort,data,version,created_at,updated_at FROM aidexa_people.hr_record WHERE kind=ANY(%s) ORDER BY kind,sort,created_at,id LIMIT %s' + (' FOR UPDATE' if kilit else ''), (list(turler), EN_COK_KAYIT + 1)).fetchall()
        if len(rows) > EN_COK_KAYIT: raise Conflict('Kayıt sayısı sınırı aşıldı')
        for r in rows: r['id'] = str(r['id'])
        return rows

    def listing(self, area):
        turler = alan(area)
        with self.store.tx() as c:
            rows = self._oku(c, turler)
            log = c.execute('SELECT topic,summary,created_at,actor FROM aidexa_people.hr_record_log WHERE area=%s ORDER BY id DESC LIMIT 40', (area,)).fetchall()
        return {'items': rows, 'log': log, 'today': today()}

    def save(self, actor, area, d, ik=False):
        """ik: isteği İK yöneticisi rolüyle yapan kişi; kendisine ait kaydı yazamaz."""
        konu, ozet, istek = coz(area, d)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,))
            hepsi = {r['id']: r for r in self._oku(c, alan(area), True)}
            degisen = uygula(area, hepsi, istek, actor, ik)
            self._baglar(c, degisen)
            for tur, ident, eski, yeni in degisen:
                if yeni is None: c.execute('DELETE FROM aidexa_people.hr_record WHERE id=%s', (ident,)); islem = 'delete'
                elif eski is None:
                    if c.execute('INSERT INTO aidexa_people.hr_record(id,kind,subject,sort,data,updated_by) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id', (ident, tur, yeni['subject'], yeni['sort'], Jsonb(yeni['data']), actor)).fetchone() is None: raise Conflict('Bu kayıt zaten mevcut')
                    islem = 'create'
                else: c.execute('UPDATE aidexa_people.hr_record SET subject=%s,sort=%s,data=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (yeni['subject'], yeni['sort'], Jsonb(yeni['data']), actor, ident)); islem = 'update'
                self.store.audit(c, actor, (yeni or eski)['subject'] or ident, 'hr.' + tur + '.' + islem)
            if ozet: c.execute('INSERT INTO aidexa_people.hr_record_log(area,actor,topic,summary) VALUES(%s,%s,%s,%s)', (area, actor, konu, ozet))
        return {'saved': len(degisen)}

    @staticmethod
    def _baglar(c, degisen):
        """Yeni bağlanan kişi gerçek personel, yeni bağlanan birim gerçek birim olmalı (eski bağlar geçmiş kayıt olarak kalır)."""
        kisi, birim = set(), set()
        for tur, _, eski, yeni in degisen:
            if not yeni: continue
            e = eski['data'] if eski else None
            kisi |= ({yeni['subject']} | kisiler(tur, yeni['data'])) - (({eski['subject']} | kisiler(tur, e)) if eski else set())
            birim |= birimler(tur, yeni['data']) - (birimler(tur, e) if eski else set())
        kisi.discard(None)
        if kisi and c.execute("SELECT count(*) AS n FROM aidexa_people.person WHERE subject=ANY(%s) AND account_type='staff' AND active", (list(kisi),)).fetchone()['n'] != len(kisi): raise Invalid('Seçilen kişi çalışan personel kaydında yok')
        if birim and c.execute('SELECT count(*) AS n FROM aidexa_people.units WHERE id=ANY(%s::uuid[])', (list(birim),)).fetchone()['n'] != len(birim): raise Invalid('Seçilen birim bulunamadı')
