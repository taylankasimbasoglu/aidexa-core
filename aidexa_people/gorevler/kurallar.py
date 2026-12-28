"""Görevler iş kuralları (GRV-K01, K02, K03). Veri tabanı ve web çatısı bilmez."""
import re

from .temel import Invalid, boolean, day, shape, text, uuid

DURUM = {'new': 'Başlatılmadı', 'doing': 'Devam ediyor', 'blocked': 'Takılı', 'review': 'Onay bekliyor', 'done': 'Tamamlandı', 'cancelled': 'Çöp kutusu'}
SECILEN_DURUM = ('new', 'doing', 'blocked', 'done')  # review ve cancelled yalnız kendi işlemleriyle oluşur
ONCELIK = {'critical': 'Kritik', 'urgent': 'Acil', 'high': 'Acil', 'normal': 'Normal', 'low': 'Düşük'}  # high: eski "Yüksek öncelik"
YENI_ONCELIK = ('critical', 'urgent', 'normal', 'low')
GORUNURLUK = ('calisma', 'ozel')
SON_TARIH = ('hepsi', 'baskasi', 'istege')
ROL = {'sahip': 'Sahip', 'icerik': 'İçerik düzenleyici', 'salt': 'Salt okunur', 'ozel': 'Özel izinler'}
BILDIRIM = {'atama': 'Görev atama', 'onay': 'Kabul ve onay', 'asama': 'Aşama sırası', 'yaklasan': 'Son tarihe 1 gün kaldı', 'gecikme': 'Süresi geçti', 'takili': 'Takılı'}
PLAN = ('', 'bugun', 'hafta', 'sonra')
ASAMA_SINIR, IZLEYEN_SINIR, ETIKET_SINIR = 30, 50, 20
SON_TARIH_BUGUN = 'Son tarih zorunlu olduğu için bugün olarak verildi'
ALANLAR = ('baslik', 'aciklama', 'birim', 'modul', 'ekip', 'oncelik', 'baslangic', 'son', 'saat', 'bitis', 'etiketler', 'kaynak', 'kayit', 'once', 'gorunurluk', 'panoda')
SAAT = re.compile(r'([01]\d|2[0-3]):[0-5]\d')
ANAHTAR = re.compile(r'[0-9a-f]{64}')


def satirlar(v, sinir=1000):
    """Açıklama birden çok satır olabilir; satır sonu dışındaki denetim karakterleri kabul edilmez."""
    if not isinstance(v, str): raise Invalid('Geçersiz metin')
    v = '\n'.join(text(x, sinir, False) for x in v.replace('\r\n', '\n').split('\n')).strip()
    if len(v) > sinir: raise Invalid(f'Açıklama en çok {sinir} karakter olabilir')
    return v


def saat(v):
    if v is None: return None
    if not isinstance(v, str) or not SAAT.fullmatch(v): raise Invalid('Saati SS:DD biçiminde yazın')
    return v


def secim(v, izinli, hata):
    if not isinstance(v, str) or v not in izinli: raise Invalid(hata)
    return v


def kisi_anahtari(v, hata='Kişiyi listeden seçin'):
    if not isinstance(v, str) or not ANAHTAR.fullmatch(v): raise Invalid(hata)
    return v


def liste(v, sinir, hata):
    if not isinstance(v, list) or len(v) > sinir: raise Invalid(hata)
    return v


def etiketler(v):
    out = []
    for x in liste(v, ETIKET_SINIR, f'En çok {ETIKET_SINIR} etiket eklenebilir'):
        x = text(x, 40)
        if x.casefold() not in {y.casefold() for y in out}: out.append(x)
    return out


def alanlar(d, moduller):
    """Verilen alanların denetlenmiş değerleri; anahtarlar ALANLAR içindendir."""
    bos = lambda f: lambda v: None if v is None else f(v)
    if 'baslik' in d and (not isinstance(d['baslik'], str) or not d['baslik'].strip()): raise Invalid('Görev başlığını yazın')
    cevir = {'baslik': lambda v: text(v, 160), 'aciklama': satirlar, 'birim': bos(uuid), 'ekip': bos(uuid), 'kaynak': bos(uuid), 'once': bos(uuid),
             'modul': lambda v: secim(v, {'', *moduller}, 'Modülü listeden seçin'), 'oncelik': lambda v: secim(v, YENI_ONCELIK, 'Önceliği seçin'),
             'baslangic': bos(day), 'son': bos(day), 'saat': saat, 'bitis': saat, 'etiketler': etiketler, 'kayit': lambda v: text(v, 60, False),
             'gorunurluk': lambda v: secim(v, GORUNURLUK, 'Görünürlüğü seçin'), 'panoda': boolean}
    return {k: cevir[k](d[k]) for k in ALANLAR if k in d}


def sira_denetle(g, now, son_degisti):
    """g: görevin son hâlindeki tarih ve saat değerleri."""
    if son_degisti and g['son'] and g['son'] < now: raise Invalid('Son tarih geçmişte olamaz')
    if g['baslangic'] and g['son'] and g['baslangic'] > g['son']: raise Invalid('Başlangıç son tarihten sonra olamaz')
    if g['bitis'] and not g['saat']: raise Invalid('Bitiş saati için başlangıç saatini de seçin')
    if g['bitis'] and g['bitis'] <= g['saat']: raise Invalid('Bitiş saati başlangıç saatinden sonra olmalı')


def son_tarih_zorunlu(ayar, kendine):
    return ayar['son_tarih'] == 'hepsi' or (ayar['son_tarih'] == 'baskasi' and not kendine)


def disaridan(birim_a, birim_b):
    """K01: birimi bilinmeyen kişi başka birimden sayılır."""
    return birim_a is None or birim_b is None or birim_a != birim_b


def atama(ayar, veren, veren_birim, sorumlu, sorumlu_birim, oncelik, amir_var):
    """K01: atama sonrası kabul ve amir onayı durumu. Dönüş: (alanlar, geçmiş notu)."""
    s = {'kabul': '', 'amir_onay': '', 'disaridan': False, 'donus': '', 'donus_kim': None, 'donus_gerekce': ''}; notu = ''
    if veren == sorumlu or not disaridan(veren_birim, sorumlu_birim): return s, notu
    s['disaridan'] = True
    if ayar['kabul']: s['kabul'] = 'bekliyor'
    if ayar['kritik_onay'] and oncelik == 'critical':
        if amir_var: s['amir_onay'] = 'bekliyor'
        else: notu = 'Alanın ekip amiri tanımlı değil, amir onayı adımı uygulanmadı'
    return s, notu


def bekliyor(g): return g['kabul'] == 'bekliyor' or g['amir_onay'] == 'bekliyor'


def onay_gerekir(ayar, ben, atayan, sorumlu, onaylayanlar):
    """K02: sorumlu tamamladığında görevi verenin onayı beklenir; veren kendisi tamamlarsa görev kapanır."""
    return bool(ayar['tam_onay'] and atayan != sorumlu and onaylayanlar and ben not in onaylayanlar)


def ekip_denetle(ayar, ben, sorumlu, uyeler):
    """uyeler: {kişi: rol}; None: ekip yok ya da kapalı."""
    if uyeler is None: raise Invalid('Ekibi listeden seçin')
    if ayar['ekip_amir'] and uyeler.get(ben) != 'sahip': raise Invalid('Ekibe görevi yalnız ekip amiri atayabilir. Ekip seçimini kaldırıp görevi doğrudan bir kişiye verebilirsiniz.')
    if sorumlu not in uyeler: raise Invalid('Seçilen kişi bu ekipte değil. Ekipten birini seçin ya da ekip seçimini kaldırın.')


def yapabilir(ben, g, ayar):
    """Kişinin bu görevde yapabileceği işlemler; sunucu her işlemde bununla denetler, ekran düğmeleri bununla gösterir.

    g: assignee, atayan, creator, status, kabul, amir_onay, arsiv, bagli (İşe Başlatma), amirim (sorumlunun ekip amiriyim),
    rol ve duzenle (görevin ekibindeki rolüm), onaylayan (tamamlama onayını verebilirim).
    """
    sorumlu, veren = ben == g['assignee'], ben in (g['atayan'], g['creator']); s = set()
    salt = g['rol'] == 'salt'
    yonetir = veren or g['amirim'] or g['rol'] in ('sahip', 'icerik') or (g['rol'] == 'ozel' and g['duzenle'])
    duzenler = (sorumlu or yonetir) and not salt
    if g['status'] == 'cancelled': return {'geri_al'} if (yonetir or sorumlu) and not salt and not g['bagli'] else s
    if g['arsiv']: return {'arsivden'} if duzenler else s
    if g['kabul'] == 'bekliyor' and sorumlu: s |= {'kabul', 'kabul_ret'}
    if g['amir_onay'] == 'bekliyor' and g['amirim']: s |= {'amir_onay', 'amir_ret'}
    if g['status'] == 'review' and g['onaylayan']: s |= {'onayla', 'geri_gonder'}
    if g['bagli']:  # plan İşe Başlatma ekranından yönetilir; burada yalnız bugünkü işlemler vardır
        if sorumlu: s |= {'durum', 'arsiv'}
        if g['creator'] == ben and g['status'] in ('new', 'doing'): s.add('cop')
        return s
    if sorumlu and g.get('donus'): s.add('donus_kapat')
    if duzenler: s |= {'duzenle', 'ata', 'acil', 'asamalar', 'izleyenler', 'arsiv'}
    if yonetir and not salt or (sorumlu and veren): s.add('cop')
    if (sorumlu or duzenler) and not bekliyor(g): s |= {'durum', 'asama'}
    return s


def yeni(d, moduller, now, ayar):
    shape(d, ('baslik', 'kime'), (*ALANLAR, 'acil', 'izleyenler', 'asamalar', 'hizli'))
    v = {'aciklama': '', 'birim': None, 'modul': '', 'ekip': None, 'oncelik': 'normal', 'baslangic': None, 'son': None, 'saat': None, 'bitis': None,
         'etiketler': [], 'kaynak': None, 'kayit': '', 'once': None, 'gorunurluk': 'calisma', 'panoda': False, **alanlar(d, moduller)}
    kime = None if d['kime'] is None else kisi_anahtari(d['kime'], 'Görevin verileceği kişiyi seçin'); notu = ''
    if v['son'] is None and son_tarih_zorunlu(ayar, kime is None):
        if not boolean(d.get('hizli', False)): raise Invalid('Son tarihi seçin')
        v['son'], notu = now, SON_TARIH_BUGUN
    sira_denetle(v, now, True)
    return v, kime, boolean(d.get('acil', False)), izleyenler(d.get('izleyenler', [])), asamalar(d.get('asamalar', [])), notu


def izleyenler(v): return list(dict.fromkeys(kisi_anahtari(x) for x in liste(v, IZLEYEN_SINIR, f'En çok {IZLEYEN_SINIR} izleyen eklenebilir')))


def asamalar(v):
    out, gorulen = [], set()
    for a in liste(v, ASAMA_SINIR, f'En çok {ASAMA_SINIR} aşama eklenebilir'):
        shape(a, ('ad',), ('id', 'kim')); i = uuid(a['id']) if a.get('id') is not None else None
        if i in gorulen: raise Invalid('Aynı aşama iki kez gönderildi')
        if i: gorulen.add(i)
        out.append((i, text(a['ad'], 160), None if a.get('kim') is None else kisi_anahtari(a['kim'], 'Aşama sorumlusunu listeden seçin')))
    return out


def ayarlar(d):
    shape(d, ('version', 'ekip_amir', 'kabul', 'kritik_onay', 'tam_onay', 'son_tarih', 'gorunurluk_kapsam', 'bitti_oto', 'kapali_bildirim'))
    kapali = sorted({secim(x, BILDIRIM, 'Bildirim türünü seçin') for x in liste(d['kapali_bildirim'], len(BILDIRIM), 'Bildirim türünü seçin')})
    return {**{k: boolean(d[k]) for k in ('ekip_amir', 'kabul', 'kritik_onay', 'tam_onay', 'bitti_oto')}, 'son_tarih': secim(d['son_tarih'], SON_TARIH, 'Son tarih kuralını seçin'),
            'gorunurluk_kapsam': secim(d['gorunurluk_kapsam'], ('birim', 'kurum'), 'Görünürlük kapsamını seçin'), 'kapali_bildirim': kapali}


def ekip(d):
    shape(d, ('version', 'ad', 'birim', 'aktif', 'uyeler')); uyeler = {}
    for u in liste(d['uyeler'], 200, 'Bir ekipte en çok 200 üye olabilir'):
        shape(u, ('kim', 'rol'), ('duzenle',)); k = kisi_anahtari(u['kim'])
        if k in uyeler: raise Invalid('Aynı kişi ekibe iki kez eklenemez')
        rol = secim(u['rol'], ROL, 'Ekip rolünü seçin'); uyeler[k] = (rol, rol == 'ozel' and boolean(u.get('duzenle', False)))
    return text(d['ad'], 80), None if d['birim'] is None else uuid(d['birim']), boolean(d['aktif']), uyeler
