"""Excel raporlarının satırları; ekrandaki Gelen Formlar ve Beden Toplam Listesi ile aynı hesap."""
import json
from pathlib import Path

from . import kurallar as K
from .temel import z

SOZLUK = json.loads((Path(__file__).parent / 'sozluk.json').read_text(encoding='utf-8'))
def sz(k): return SOZLUK['O']['tr'].get(k) or K.etiket(k)
def _bitisik(*l): return ' | '.join(x for x in l if x)
def _yer(a): return ' / '.join(x for x in (a['il'], a['ilce'], a['mah']) if x)


def aciklama(u, dil='tr', turkce=False):
    """turkce: ailenin dilinde yazılmış açıklamanın çevirisi; çeviri yoksa açıkça yazılır, özgün metin Türkçe sanılmasın."""
    n = u['not']
    if turkce and n: n = u.get('cev') or (n if dil == 'tr' else 'Çeviri bekleniyor')
    return _bitisik(', '.join(sz(x) for x in u['ozel']), n)


BEZ = (('bBez', 'Bebek bezi', 'babyDiaper'), ('hBez', 'Hasta bezi', 'patientDiaper'))


def bez(u):
    """Kişinin bez talepleri: [(alan, 'Bebek bezi: 4 numara')]."""
    return [(k, ad + ': ' + K.etiket(u[k])) for k, ad, _ in BEZ if u[k]]


def bez_talepleri(aileler):
    """PDF'in sonundaki bez listesi: önce bebek, sonra hasta bezi. Formda adet sorulmadığı için toplam kişi sayısıdır."""
    satir, toplam = [], []
    for k, ad, liste in BEZ:
        l = [(a, u, k) for a in aileler for u in a['uyeler'] if u[k]]; satir += l
        if not l: continue
        sira = K._BEDEN[liste]; v = [u[k] for _, u, _ in l]; b = sorted(set(v), key=lambda x: (x == 'UNKNOWN', sira.index(x) if x in sira else 999, x))
        toplam.append('%s toplamı: %d kişi (%s)' % (ad, len(v), ', '.join('%s: %d kişi' % (K.etiket(x), v.count(x)) for x in b)))
    return satir, toplam


def gelen_formlar(aileler, noktalar, ic, yil):
    """aileler: [(kayıt, form)]; noktalar: id -> 'no · ad'."""
    bas = ['Durum', 'Dosya no', 'Dosya sahibi', 'Yakınlık durumu', 'Kişi', 'Cinsiyet', 'Yaş', 'Kişi grubu', 'Üst', 'Alt', *(['İç giyim'] if ic else []), 'Ayakkabı', 'Mont', 'Bez', 'Teslimat noktası', 'Form zamanı', 'Dolduran', 'Açıklama', 'Türkçe çevirisi',
           'Bakım', 'Adres değişikliği', 'Kayıtlı adres', 'Güncel adres', 'Telefon', 'Diğer telefon', 'Uyruk']
    out = []
    for a, f in aileler:
        for i, u in enumerate(f['uyeler']):
            y = K.yas(u, yil); dil = 'tr' if a['elle'] else a['dil']
            out.append([a['durum'], a['no'], a['ad'], 'Hane Ferdi' if i else 'Kendisi', u['ad'], 'Kadın' if u['cins'] == 'FEMALE' else 'Erkek', y, K.grup(y, u['cins']), K.etiket(u['ust']), K.etiket(u['alt']), *([K.etiket(u['ic'])] if ic else []), K.etiket(u['ayak']),
                        K.etiket(u['mont'] if u['montFarkli'] else u['ust']), K.etiket(u['bBez'] or u['hBez']), noktalar.get(a['nokta'], 'Belirsiz'), z(a['form_at']), 'Personel' if a['elle'] else 'Aile', aciklama(u), aciklama(u, dil, True),
                        '' if u['bakim'] == 'SPECIAL_CARE_NONE' else sz(u['bakim']), 'Evet' if a['yeni_adres'] else 'Hayır', _yer(a), a['yeni_adres'], a['tel'], f['altTel'], f['diger'] or (sz(f['uyruk']) if f['uyruk'] else '')])
    return bas, out


LISTE = [('Üst giyim', lambda u: u['ust'], ('upperChild', 'upperAdult')), ('Alt giyim', lambda u: u['alt'], ('lowerChild', 'lowerAdult')), ('İç giyim', lambda u: u['ic'], ('underwear',)), ('Ayakkabı', lambda u: u['ayak'], ('shoe',)),
         ('Mont ve kaban', lambda u: u['mont'] if u['montFarkli'] else u['ust'], ('coatChild', 'coatAdult')), ('Bebek bezi', lambda u: u['bBez'], ('babyDiaper',)), ('Hasta bezi', lambda u: u['hBez'], ('patientDiaper',))]


def toplam_listesi(aileler, noktalar, bedenler, cins='', durum=''):
    """Her bedenden, her teslimat noktasında kaç adet gerektiği. bedenler: liste adı -> [{k}] (sıralama için)."""
    hazir = ('Hazırlandı', *K.KILIT[:2]); l = [(a, f) for a, f in aileler if a['durum'] != 'İptal' and (not durum or (a['durum'] in hazir) == (durum == 'hazir'))]
    N = [i for i in [*noktalar, None] if any(a['nokta'] == i for a, _ in l)]; bas = ['Tür', 'Beden', *(noktalar.get(i, 'Noktası belirsiz') for i in N), 'Toplam']; out = []
    for ad, al, listeler in LISTE:
        k = [(a['nokta'], al(u)) for a, f in l for u in f['uyeler'] if al(u) and (not cins or u['cins'] == cins)]
        if not k: continue
        sira = {b: i for i, b in enumerate(dict.fromkeys(x['k'] for y in listeler for x in bedenler[y] if x['k'] != 'UNKNOWN'))}
        for b in sorted({b for _, b in k}, key=lambda b: (b == 'UNKNOWN', sira.get(b, 999), b)): out.append([ad, K.etiket(b), *(sum(1 for n, x in k if n == i and x == b) for i in N), sum(1 for _, x in k if x == b)])
        out.append([ad, 'Toplam', *(sum(1 for n, _ in k if n == i) for i in N), len(k)])
    return bas, out
