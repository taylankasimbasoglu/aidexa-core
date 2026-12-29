"""Görevler iş kuralları (GRV-K01, K02, K03). Veri tabanı ve web çatısı bilmez."""
import json
import re
from calendar import monthrange
from datetime import date, datetime, timedelta

from .temel import TZ, Conflict, Invalid, boolean, day, shape, text, uuid

DURUM = {'new': 'Başlatılmadı', 'doing': 'Devam ediyor', 'blocked': 'Takılı', 'review': 'Onay bekliyor', 'done': 'Tamamlandı', 'cancelled': 'Çöp kutusu'}
SECILEN_DURUM = ('new', 'doing', 'blocked', 'done')  # review ve cancelled yalnız kendi işlemleriyle oluşur
ONCELIK = {'critical': 'Kritik', 'urgent': 'Acil', 'high': 'Acil', 'normal': 'Normal', 'low': 'Düşük'}  # high: eski "Yüksek öncelik"
YENI_ONCELIK = ('critical', 'urgent', 'normal', 'low')
GORUNURLUK = ('calisma', 'ozel')
SON_TARIH = ('hepsi', 'baskasi', 'istege')
ROL = {'sahip': 'Sahip', 'icerik': 'İçerik düzenleyici', 'salt': 'Salt okunur', 'ozel': 'Özel izinler'}
BILDIRIM = {'atama': 'Görev atama', 'onay': 'Kabul ve onay', 'asama': 'Aşama sırası', 'yaklasan': 'Son tarihe 1 gün kaldı', 'gecikme': 'Süresi geçti', 'takili': 'Takılı', 'hatirlatici': 'Hatırlatıcı', 'davet': 'Etkinlik daveti', 'otomasyon': 'Otomasyon'}
OTO_ISLEM = {'bildir': 'Sorumluya bildir', 'izleyen': 'İzleyenleri bildir', 'kritik': 'Önceliği Kritik yap', 'acil': "Acil İşler'e ekle", 'bugun': 'Sorumlunun Bugün listesine ekle', 'takip': 'Takip görevi oluştur'}
KURAL_ISLEM = ('bildir', 'kritik', 'acil')  # tek satırlık kuralda seçilebilenler
OTO_KURAL_SINIR, OTO_CALISMA_SINIR = 50, 20  # kurumdaki kural sayısı; bir ekran işleminde çalışan en çok kural
SABLON_SINIR = 50
PLAN = ('', 'bugun', 'hafta', 'sonra')
ASAMA_SINIR, IZLEYEN_SINIR, ETIKET_SINIR = 30, 50, 20
SON_TARIH_BUGUN = 'Son tarih zorunlu olduğu için bugün olarak verildi'
ALANLAR = ('baslik', 'aciklama', 'birim', 'modul', 'ekip', 'oncelik', 'baslangic', 'son', 'saat', 'bitis', 'etiketler', 'kaynak', 'kayit', 'once', 'gorunurluk', 'panoda', 'notlar', 'yineleme', 'renk', 'hedef')
RENK = re.compile(r'#[0-9a-fA-F]{6}')
SAAT = re.compile(r'([01]\d|2[0-3]):[0-5]\d')
ANAHTAR = re.compile(r'[0-9a-f]{64}')
BAGLANTI = re.compile(r'(https?://|mailto:)[^\s<>"\\]{1,480}')
YINELEME = re.compile(r'|gun|haftaici|hafta|ay|yil|ozel:[1-9]\d?:(gun|hafta|ay|yil)', re.ASCII)
RENKLER = ('', '#c7d2fe', '#fbcfe8', '#bae6fd', '#fde68a', '#ddd6fe', '#bbf7d0', '#fed7aa', '#e2e8f0')  # takvim rengi; boş: modülün rengi
NOT_ETIKET, NOT_DUGUM, NOT_DERINLIK = ('b', 'i', 'u', 's', 'mark', 'ul', 'ol', 'li', 'p', 'a', 'br'), 500, 12
DOSYA_SINIR, DOSYA_TOPLAM = 20, 60  # bir görevde: listede duran, bugüne kadar eklenen (kaldırılan dosya silinmediği için sayılır)
HEDEF_SINIR = 50  # bir kişinin eklediği açık hedef
YANIT = ('kabul', 'belki', 'ret')  # etkinlik davetine verilebilen yanıtlar
DAVET_SINIR, ETKINLIK_SINIR = 50, 200  # bir etkinliğin davetlisi, bir kişinin düzenlediği gelecek etkinlik
BOS_SAAT = (8, 18)  # ortak boş saat aranan aralık
ODAK_SURE = (15, 25, 45, 50)  # dakika
ODAK_GUN_SINIR, KISISEL_SINIR = 60, 50  # bir günde odak kaydı; kişinin alışkanlığı ve geri sayımı
TOPLU_SINIR = 100
# Değişebilecek başlangıç değerleri (tek yer): kişi Görevler'i ilk açtığında kurulan kendi grupları (ad, renk, Bitti grubu mu)
ILK_GRUPLAR = (('Yapılacaklar', '#315f97', False), ('Bitti', '#2e9e5b', True))


def satirlar(v, sinir=1000):
    """Açıklama birden çok satır olabilir; satır sonu dışındaki denetim karakterleri kabul edilmez."""
    if not isinstance(v, str): raise Invalid('Geçersiz metin')
    v = '\n'.join(text(x, sinir, False) for x in v.replace('\r\n', '\n').split('\n')).strip()
    if len(v) > sinir: raise Invalid(f'Açıklama en çok {sinir} karakter olabilir')
    return v


def notlar(v):
    """Biçimli not: HTML değil, izinli düğümlerin listesi. Dönüş: (düğümler, düz yazı). Düğüm: metin ya da {'e': etiket, 'c': [...], 'h': bağlantı}."""
    if v is None: return None, ''
    sayac, duz = [0], []
    def gez(l, derin):
        if not isinstance(l, list) or derin > NOT_DERINLIK: raise Invalid('Not kaydedilemedi: biçim geçersiz')
        out = []
        for x in l:
            sayac[0] += 1
            if sayac[0] > NOT_DUGUM: raise Invalid('Notta çok fazla biçim var; sadeleştirip tekrar deneyin')
            if isinstance(x, str):
                if any(ord(c) < 32 or 0xD800 <= ord(c) < 0xE000 for c in x): raise Invalid('Geçersiz metin')
                out.append(x); duz.append(x); continue
            shape(x, ('e',), ('c', 'h')); e = secim(x['e'], NOT_ETIKET, 'Not kaydedilemedi: biçim geçersiz')
            if e == 'br': shape(x, ('e',)); out.append({'e': e}); duz.append('\n'); continue
            if (e == 'a') != ('h' in x): raise Invalid('Not kaydedilemedi: biçim geçersiz')
            if e in ('p', 'li') and duz and not duz[-1].endswith('\n'): duz.append('\n')
            y = {'e': e, 'c': gez(x.get('c', []), derin + 1)}
            if e == 'a': y['h'] = baglanti(x['h'])
            if e in ('p', 'li'): duz.append('\n')
            out.append(y)
        return out
    agac = gez(v, 0); metin = ''.join(duz).strip()
    if len(metin) > 1000: raise Invalid('Not en çok 1000 karakter olabilir')
    return (agac, metin) if metin else (None, '')


def baglanti(v):
    if not isinstance(v, str) or not BAGLANTI.fullmatch(v.strip()): raise Invalid('Bağlantı https:// ile başlamalı')
    return v.strip()


def saat(v):
    if v is None: return None
    if not isinstance(v, str) or not SAAT.fullmatch(v): raise Invalid('Saati SS:DD biçiminde yazın')
    return v


def yineleme(v):
    if not isinstance(v, str) or not YINELEME.fullmatch(v): raise Invalid('Yinelemeyi seçin')
    return v


def sonraki(kural, son, now, gun):
    """Yinelenen görevin sıradaki son tarihi: aralık korunur, geçmiş günler atlanır. gun: ayın asıl günü; kısa ayda ayın son günü olur."""
    tur, *ek = kural.split(':'); n, birim = (int(ek[0]), ek[1]) if ek else (1, tur); d, i = son, 0
    while i == 0 or d < now:
        i += 1
        if birim == 'haftaici': d += timedelta(days={4: 3, 5: 2}.get(d.weekday(), 1))
        elif birim in ('gun', 'hafta'): d = son + timedelta(days=i * n * (7 if birim == 'hafta' else 1))
        else: y, ay = divmod(son.year * 12 + son.month - 1 + i * n * (12 if birim == 'yil' else 1), 12); d = date(y, ay + 1, min(gun, monthrange(y, ay + 1)[1]))
    return d


def hatirlatici(v, simdi):
    """Kişinin seçtiği yerel (İstanbul) gün ve saat."""
    if v is None: return None
    try: z = datetime.strptime(v, '%Y-%m-%dT%H:%M').replace(tzinfo=TZ)
    except (TypeError, ValueError): raise Invalid('Hatırlatıcının gününü ve saatini seçin') from None
    if z <= simdi: raise Invalid('Hatırlatıcı geçmiş bir zamana kurulamaz')
    return z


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
    cevir = {'baslik': lambda v: text(v, 160), 'aciklama': satirlar, 'birim': bos(uuid), 'ekip': bos(uuid), 'kaynak': bos(uuid), 'once': bos(uuid), 'hedef': bos(uuid),
             'modul': lambda v: secim(v, {'', *moduller}, 'Modülü listeden seçin'), 'oncelik': lambda v: secim(v, YENI_ONCELIK, 'Önceliği seçin'),
             'baslangic': bos(day), 'son': bos(day), 'saat': saat, 'bitis': saat, 'etiketler': etiketler, 'kayit': lambda v: text(v, 60, False),
             'gorunurluk': lambda v: secim(v, GORUNURLUK, 'Görünürlüğü seçin'), 'panoda': boolean, 'notlar': lambda v: v, 'yineleme': yineleme, 'renk': lambda v: secim(v, RENKLER, 'Takvim rengini listeden seçin')}
    out = {k: cevir[k](d[k]) for k in ALANLAR if k in d}
    if 'notlar' in out: out['notlar'], out['aciklama'] = notlar(d['notlar'])
    elif 'aciklama' in out: out['notlar'] = None  # düz yazı gelirse eski biçim kalmaz
    return out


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


AMIR_YOK = 'Alanın ekip amiri ve birim yöneticisi tanımlı değil, amir onayı adımı uygulanmadı'


def atama(ayar, veren, veren_birim, sorumlu, sorumlu_birim, oncelik, amir_var):
    """K01: atama sonrası kabul ve amir onayı durumu. Dönüş: (alanlar, geçmiş notu)."""
    s = {'kabul': '', 'amir_onay': '', 'disaridan': False, 'donus': '', 'donus_kim': None, 'donus_gerekce': ''}; notu = ''
    if veren == sorumlu or not disaridan(veren_birim, sorumlu_birim): return s, notu
    s['disaridan'] = True
    if ayar['kabul']: s['kabul'] = 'bekliyor'
    if ayar['kritik_onay'] and oncelik == 'critical':
        if amir_var: s['amir_onay'] = 'bekliyor'
        else: notu = AMIR_YOK
    return s, notu


def devir(ayar, oncelik, zincir, ben, yeni, birim, amir):
    """Görev el değiştirince (atama, geri alma, geri çevirme) ne olur; bütün devir kuralları buradadır.

    zincir: eskiden yeniye {veren, sorumlu, kabul, amir_onay, disaridan}; sonuncusu bugünkü durum. birim: {kişi: birimi}; amir: {bugünkü ve yeni sorumlu: Kritik görevi onaylayacaklar}.
    Dönüş: (alanlar, kalan zincir, geçmiş notu).

    1. Görev daha önce geçtiği sorumluya dönerse o günkü veren, kabul ve onay geri gelir: kimse başkasının verdiği işi dolaştırıp kendi onaylayamaz.
       Aynı verenin işinde bu arada verilen amir onayı, yalnız iki sorumlunun amiri ortaksa geçer.
    2. Görevi vermiş ama üstlenmemiş kişiye dönerse veren, ona görevi verendir; yoksa görev kendisinindir ve onay adımı yoktur.
    3. Yeni kişiye, başka birimden verilirse veren değişir ve K01 baştan uygulanır.
    4. Yeni kişiye, kendi biriminden verilirse veren değişmez. Kabul ve amir onayı asıl verenin birimine göredir: aynı birimdeyse gerekmez, değilse korunur; bekleyen kabul yeni kişiden istenir, üstlenen kabul etmiş sayılır.
    """
    son = zincir[-1]; amirler = set(amir[yeni]); ortak = bool(amirler & set(amir[son['sorumlu']])); kritik = oncelik == 'critical' and ayar['kritik_onay']
    def sonuc(veren, kabul, disarida, onay, kalan):
        """onay: bu kişi için geçerli sayılan amir onayı. Dışarıdan gelmiş Kritik görevde verilmiş onay yoksa istenir."""
        if not disarida: onay = kabul = ''
        elif onay != 'onay': onay = 'bekliyor' if amirler and (kritik or onay == 'bekliyor') else ''
        return {'atayan': veren, 'kabul': kabul, 'amir_onay': onay, 'disaridan': disarida, 'donus': '', 'donus_kim': None, 'donus_gerekce': ''}, kalan, AMIR_YOK if disarida and kritik and not amirler and onay != 'onay' else ''
    ilk = lambda alan: next((i for i, x in enumerate(zincir) if x[alan] == yeni), None)
    if (n := ilk('sorumlu')) is not None:  # 1
        x = zincir[n]; return sonuc(x['veren'], x['kabul'], x['disaridan'], 'onay' if ortak and son['amir_onay'] == 'onay' and x['veren'] == son['veren'] else x['amir_onay'], zincir[:n])
    if (n := ilk('veren')) is not None:  # 2
        veren = zincir[n - 1]['veren'] if n else yeni; return sonuc(veren, '', veren != yeni and disaridan(birim.get(veren), birim[yeni]), '', zincir[:n])
    if ben != yeni and disaridan(birim[ben], birim[yeni]):  # 3
        d, notu = atama(ayar, ben, birim[ben], yeni, birim[yeni], oncelik, bool(amirler)); return {**d, 'atayan': ben}, zincir, notu
    veren = son['veren'] or (ben if ben != yeni else None)  # 4; veren kaydı kalmamışsa veren kişi yeni veren olur
    disarida = disaridan(birim.get(veren), birim[yeni]) if veren else son['disaridan']
    if disarida and son['amir_onay'] == 'bekliyor' and not amirler and not (ben == yeni and ben in amir[son['sorumlu']]):
        raise Conflict('Bu görevde amir onayı bekleniyor. Onaylayacak yöneticisi olmayan birine vermeden önce onayın tamamlanmasını bekleyin.')
    bekler = son['kabul'] == 'bekliyor' or (not son['disaridan'] and ayar['kabul'])
    return sonuc(veren, '' if not bekler else 'kabul' if ben == yeni else 'bekliyor', disarida, son['amir_onay'] if son['amir_onay'] != 'onay' or ortak else '', zincir)


def bekliyor(g): return g['kabul'] == 'bekliyor' or g['amir_onay'] == 'bekliyor'


def onay_gerekir(ayar, ben, atayan, sorumlu, onaylayanlar):
    """K02: sorumlu tamamladığında görevi verenin onayı beklenir; veren kendisi tamamlarsa görev kapanır."""
    return bool(ayar['tam_onay'] and atayan != sorumlu and onaylayanlar and ben not in onaylayanlar)


def acik_gecmis(satirlar):
    """Görevin son kez özelden çalışmaya açılmasından sonraki kayıtlar (satırlar yeniden eskiye); açılma kaydında yalnız görünürlük kalır."""
    out = []
    for s in satirlar:
        if s['degisen'].get('gorunurluk') == ['ozel', 'calisma']: return [*out, {**s, 'degisen': {'gorunurluk': s['degisen']['gorunurluk']}, 'aciklama': ''}]
        out.append(s)
    return out


def ekip_denetle(ayar, ben, sorumlu, uyeler):
    """uyeler: {kişi: rol}; None: ekip yok ya da kapalı."""
    if uyeler is None: raise Invalid('Ekibi listeden seçin')
    if ayar['ekip_amir'] and uyeler.get(ben) != 'sahip': raise Invalid('Ekibe görevi yalnız ekip amiri atayabilir. Ekip seçimini kaldırıp görevi doğrudan bir kişiye verebilirsiniz.')
    if sorumlu not in uyeler: raise Invalid('Seçilen kişi bu ekipte değil. Ekipten birini seçin ya da ekip seçimini kaldırın.')


def yapabilir(ben, g, ayar):
    """Kişinin bu görevde yapabileceği işlemler; sunucu her işlemde bununla denetler, ekran düğmeleri bununla gösterir.

    g: assignee, atayan, creator, status, kabul, amir_onay, arsiv, bagli (İşe Başlatma), amirim (sorumlunun ekip amiriyim), onayim (bekleyen amir onayı bende; birim yöneticisi yalnız bu yetkiyi alır),
    rol ve duzenle (görevin ekibindeki rolüm), onaylayan (tamamlama onayını verebilirim).
    """
    sorumlu, veren = ben == g['assignee'], ben in (g['atayan'], g['creator']); s = set()
    salt = g['rol'] == 'salt'
    yonetir = veren or g['amirim'] or g['rol'] in ('sahip', 'icerik') or (g['rol'] == 'ozel' and g['duzenle'])
    duzenler = (sorumlu or yonetir) and not salt
    if g['status'] == 'cancelled': return {'geri_al'} if (yonetir or sorumlu) and not salt and not g['bagli'] and not g.get('plani_silindi') else s
    if g['arsiv']: return {'arsivden'} if duzenler else s
    if g['kabul'] == 'bekliyor' and sorumlu: s |= {'kabul', 'kabul_ret'}
    if g['amir_onay'] == 'bekliyor' and g['onayim']: s |= {'amir_onay', 'amir_ret'}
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
         'etiketler': [], 'kaynak': None, 'kayit': '', 'once': None, 'gorunurluk': 'calisma', 'panoda': False, 'yineleme': '', 'renk': '', 'hedef': None, **alanlar(d, moduller)}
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


def renk(v):
    if not isinstance(v, str) or not RENK.fullmatch(v): raise Invalid('Renk #RRGGBB biçiminde olmalı')
    return v.lower()


def renkler(d, moduller):
    shape(d, ('version', 'moduller', 'yuzde'))
    if not isinstance(d['moduller'], dict) or len(d['moduller']) > 200: raise Invalid('Modülü listeden seçin')
    y = liste(d['yuzde'], 5, 'Yüzde renkleri eksik')
    if len(y) != 5: raise Invalid('Yüzde renkleri eksik')
    return {secim(k, moduller, 'Modülü listeden seçin'): renk(v) for k, v in d['moduller'].items()}, [renk(v) for v in y]


def sablon(d):
    """Dönüş: (ad, [(aşama adı, sorumlunun anahtarı ya da None)])."""
    shape(d, ('version', 'ad', 'adimlar'))
    if not isinstance(d['ad'], str) or not d['ad'].strip(): raise Invalid('Şablon adı girin')
    l = [(ad, kim) for _, ad, kim in asamalar(d['adimlar'])]
    if not l: raise Invalid('En az bir aşama girin')
    return text(d['ad'], 80), l


def otomasyon(d, moduller):
    """Denetlenmiş kural. Koşul sorumluysa deger kişinin anahtarıdır; çağıran kişiye çevirir."""
    shape(d, ('tur', 'ad', 'tetik', 'durum', 'kosul', 'deger', 'dogru', 'yanlis')); akis = secim(d['tur'], ('kural', 'akis'), 'Geçersiz kural') == 'akis'
    if akis and (not isinstance(d['ad'], str) or not d['ad'].strip()): raise Invalid('Akış adı girin')
    tetik = secim(d['tetik'], ('durum', 'olustur') if akis else ('durum',), 'Tetikleyiciyi seçin'); durum = secim(d['durum'], [k for k in DURUM if k != 'cancelled'], 'Durumu seçin') if tetik == 'durum' else None
    kosul = None if d['kosul'] is None or not akis else secim(d['kosul'], ('oncelik', 'modul', 'sorumlu'), 'Koşulu seçin'); deger = None
    if kosul:
        if not d['deger']: raise Invalid('Koşul değerini seçin')
        deger = kisi_anahtari(d['deger']) if kosul == 'sorumlu' else secim(d['deger'], YENI_ONCELIK if kosul == 'oncelik' else moduller, 'Koşul değerini seçin')
    return {'tur': d['tur'], 'ad': text(d['ad'], 80) if akis else '', 'tetik': tetik, 'durum': durum, 'kosul': kosul, 'deger': deger, 'dogru': secim(d['dogru'], OTO_ISLEM if akis else KURAL_ISLEM, 'İşlemi seçin'),
            'yanlis': secim(d['yanlis'], OTO_ISLEM, 'İşlemi seçin') if kosul and d['yanlis'] is not None else None}


def kosul_tutar(kural, g):
    """Koşulsuz kural her zaman tutar. Eski "Yüksek öncelik" Acil sayılır."""
    if not kural['kosul']: return True
    return {'oncelik': 'urgent' if g['priority'] == 'high' else g['priority'], 'modul': g['modul'], 'sorumlu': g['assignee']}[kural['kosul']] == kural['deger']


def oto_not(kural, notu): return (f"Akış «{kural['ad']}»: " if kural['tur'] == 'akis' else 'Otomasyon: ') + notu


def ekip(d):
    shape(d, ('version', 'ad', 'birim', 'aktif', 'uyeler')); uyeler = {}
    for u in liste(d['uyeler'], 200, 'Bir ekipte en çok 200 üye olabilir'):
        shape(u, ('kim', 'rol'), ('duzenle',)); k = kisi_anahtari(u['kim'])
        if k in uyeler: raise Invalid('Aynı kişi ekibe iki kez eklenemez')
        rol = secim(u['rol'], ROL, 'Ekip rolünü seçin'); uyeler[k] = (rol, rol == 'ozel' and boolean(u.get('duzenle', False)))
    return text(d['ad'], 80), None if d['birim'] is None else uuid(d['birim']), boolean(d['aktif']), uyeler


def hedef(d):
    """Dönüş: (ad, bitiş, sahibin anahtarı ya da None)."""
    shape(d, ('ad', 'bitis', 'kim'))
    if not isinstance(d['ad'], str) or not d['ad'].strip(): raise Invalid('Hedef adı girin')
    if d['bitis'] is None: raise Invalid('Bitiş tarihi seçin')
    return text(d['ad'], 160), day(d['bitis']), None if d['kim'] is None else kisi_anahtari(d['kim'], 'Hedefin sahibini seçin')


def odak(d):
    shape(d, ('dk', 'gorev'))
    if type(d['dk']) is not int or d['dk'] not in ODAK_SURE: raise Invalid('Odak süresini listeden seçin')
    return d['dk'], None if d['gorev'] is None else uuid(d['gorev'])


def aliskanlik_gunu(d, bugun):
    """Yalnız son yedi gün işaretlenir."""
    shape(d, ('gun', 'yapildi')); g = day(d['gun'])
    if not 0 <= (bugun - g).days <= 6: raise Invalid('Yalnız son yedi gün işaretlenebilir')
    return g, boolean(d['yapildi'])


def seri(gunler, bugun):
    """Bugünden geriye aralıksız yapılan gün sayısı."""
    n = 0
    while bugun - timedelta(days=n) in gunler: n += 1
    return n


def etkinlik(d):
    """Dönüş: ({baslik, gun, saat, bitis, yer, aciklama}, davetlilerin anahtarları)."""
    shape(d, ('version', 'baslik', 'gun', 'saat', 'bitis', 'yer', 'aciklama', 'davetliler'))
    if not isinstance(d['baslik'], str) or not d['baslik'].strip(): raise Invalid('Etkinlik adı zorunlu')
    if d['gun'] is None: raise Invalid('Etkinlik gününü seçin')
    a, b = saat(d['saat']), saat(d['bitis'])
    if (a is None) != (b is None): raise Invalid('Başlangıç ve bitiş saatini birlikte seçin')
    if a and b <= a: raise Invalid('Bitiş saati başlangıç saatinden sonra olmalı')
    kim = [kisi_anahtari(k, 'Katılımcıyı listeden seçin') for k in liste(d['davetliler'], DAVET_SINIR, f'En çok {DAVET_SINIR} katılımcı eklenebilir')]
    return {'baslik': text(d['baslik'], 160), 'gun': day(d['gun']), 'saat': a, 'bitis': b, 'yer': text(d['yer'], 160, False), 'aciklama': satirlar(d['aciklama'], 500)}, list(dict.fromkeys(kim))


def bos_saatler(dolu):
    """dolu: [(başlangıç, bitiş)] 'SS:DD'. Dönüş: kimsenin dolu olmadığı 1 saatlik aralıkların başlangıcı."""
    s = lambda n: f'{n:02d}:00'; return [s(n) for n in range(*BOS_SAAT) if all(b <= s(n) or a >= s(n + 1) for a, b in dolu)]


def hedef_durum(bitis, bugun, toplam, biten, riskli):
    """Tamamlandı, Süresi geçti, Risk altında (geciken ya da takılı görevi var) ya da Yolunda."""
    return 'tamam' if toplam and biten == toplam else 'gecti' if bitis < bugun else 'risk' if riskli else 'yolunda'


def toplu(d):
    """Toplu işlem: her görev kendi sürümü ve kendi kurallarıyla tek tek işlenir. Dönüş: (işlem, ek alanlar, [(kimlik, sürüm)])."""
    shape(d, ('islem', 'kayitlar'), ('durum', 'kime', 'alanlar', 'grup')); ad = secim(d['islem'], ('durum', 'ata', 'duzenle', 'cop', 'grup'), 'Geçersiz işlem')
    ek = {'durum': ('durum',), 'ata': ('kime',), 'duzenle': ('alanlar',), 'cop': (), 'grup': ('grup',)}[ad]; shape(d, ('islem', 'kayitlar', *ek))
    if ad == 'duzenle': shape(d['alanlar'], (), ('son', 'oncelik'))
    l = [(uuid(shape(x, ('id', 'version'))['id']), x['version']) for x in liste(d['kayitlar'], TOPLU_SINIR, f'Bir kerede en çok {TOPLU_SINIR} görev seçilebilir')]
    if not l or len({i for i, _ in l}) != len(l): raise Invalid('Görevleri seçin')
    return ad, {k: d[k] for k in ek}, l


SIRA = ('son', 'oncelik', 'baslik', 'ekleme')
GRUPLA = ('durum', 'sorumlu', 'birim', 'modul', 'oncelik', 'gun', 'plan', 'ozel')
TAKVIM = ('yil', 'ay', 'hafta', 'gun', 'gundem', 'cokgun', 'cokhafta')
TAKVIM_RENK = ('gorev', 'birim', 'durum', 'oncelik')
GORUNUM = ('pano', 'liste', 'grafik', 'cizelge')
PANEL = ('stat', 'yuzde', 'birim', 'yak', 'gec', 'bana', 'buhafta', 'takili', 'durum', 'oncelik', 'trend', 'bolum', 'disgelen')  # panel kartları
LISTE_KAYDI = ('k', 'ad', 'fil', 'tur', 'birim', 'modul', 'gorunum')


def tercih(d):
    """Kişinin görünüm seçimleri; yalnız bilinen anahtarlar, sınırlı boyut."""
    m = lambda sinir=160: lambda v: text(v, sinir, False)
    kart = lambda v: secim(v, PANEL, 'Panel kartını seçin')
    dizi = lambda f, sinir: lambda v: [f(x) for x in liste(v, sinir, 'Görünüm seçimi kaydedilemedi: çok fazla kayıt')]
    def sozluk(f):
        def coz(v):
            if not isinstance(v, dict) or len(v) > 100: raise Invalid('Görünüm seçimi geçersiz')
            return {text(k, 80): f(x) for k, x in v.items()}
        return coz
    cevir = {'gorunum': lambda v: secim(v, GORUNUM, 'Görünümü seçin'), 'sort': lambda v: secim(v, SIRA, 'Sıralamayı seçin'), 'grupla': lambda v: secim(v, GRUPLA, 'Gruplamayı seçin'),
             'gizliKol': dizi(m(20), 20), 'ekKol': dizi(m(20), 20), 'ayir': sozluk(boolean), 'sekme': sozluk(m(120)), 'sabitListe': dizi(lambda x: {k: text(shape(x, LISTE_KAYDI)[k], 160, False) for k in LISTE_KAYDI}, 30),
             'son': dizi(lambda x: str(uuid(x)), 20), 'kapaliGrup': dizi(m(), 100), 'menu': sozluk(boolean),
             'takvim': lambda v: secim(v, TAKVIM, 'Takvim görünümünü seçin'), 'takvimRenk': lambda v: secim(v, TAKVIM_RENK, 'Takvim rengini seçin'), 'altKapali': boolean, 'panelKart': dizi(kart, len(PANEL)), 'panelSira': dizi(kart, len(PANEL)), 'panelSekme': m(120), 'ekipSekme': m(40), 'tanimSekme': m(20), 'panelKapali': dizi(m(40), 100), 'matSekme': m(120), 'matSira': sozluk(lambda v: secim(v, ('artan', 'azalan'), 'Sıralamayı seçin'))}
    shape(d, (), tuple(cevir))
    if not d: raise Invalid('Değişen alan yok')
    out = {k: cevir[k](v) for k, v in d.items()}
    if len(json.dumps(out, ensure_ascii=False).encode()) > 16384: raise Invalid('Görünüm seçimi kaydedilemedi: çok fazla kayıt')
    return out
