"""Aile formu: girişsiz, yalnız aileye özel bağlantıyla açılır. Personelin doldurduğu ve düzelttiği form da aynı kayıttan geçer (form_kaydet)."""
import json
import re
from datetime import timedelta
from pathlib import Path

from . import kurallar as K
from .temel import Conflict, Invalid, Missing, RizaGerek, shape, simdi, text
from .veri import Veri, coz, paketle

ANAHTAR = re.compile(r'[A-Za-z0-9_-]{32,64}', re.A)
GECERSIZ = 'Bu bağlantı geçerli değil. Mesajdaki bağlantıyı eksiksiz açtığınızdan emin olunuz.'


def secilen_noktalar(v, d):
    """Bu dağıtımda kullanılabilen etkin noktalar, formdaki sırasıyla."""
    return sorted((n for n in v.noktalar([d['birim']]) if n['aktif'] and (d['noktalar'] is None or n['id'] in d['noktalar'])), key=lambda n: (n['sira'], n['no']))


def bedenler(v): return {k: [x['k'] for x in l if x['aktif']] for k, l in (v.tanim('beden') or K.beden_varsayilan()).items()}
def genel(v, d): return {**K.genel_varsayilan(d['birim_ad']), **(v.tanim('genel', d['birim']) or {})}
def form_oku(kapi, a): return coz(kapi.coz(a['form_anahtar'], a['form'], 'beden_aile', 'form', str(a['id']))) if a['form'] is not None else None


def riza_metni(v, dil):
    """Ailenin gördüğü açık rıza cümlesi: Dil Sözlüğü'ndeki, yoksa ilk metin."""
    s = (v.tanim('sozluk') or {}).get('Y:rizaMetin'); return s[dil] if s else json.loads((Path(__file__).parent / 'sozluk-ek.json').read_text('utf-8'))[dil]['rizaMetin']


def degistir(v, a, alanlar, metin='', kaynak='personel', kim=None):
    """Aile kaydını günceller, geçmişe eski ve yeni durumu yazar."""
    v.aile_yaz(a['id'], alanlar)
    if metin: v.gecmis_ekle(a['id'], metin, a['durum'], alanlar.get('durum', a['durum']), kaynak, kim)
    a.update(alanlar)


def adres_yaz(d):
    if d is None: return ''
    shape(d, ('il', 'ilce', 'mah'))
    return ' / '.join(text(d[k], n) for k, n in (('il', 60), ('ilce', 60), ('mah', 120)))


def form_kaydet(kapi, c, v, d, a, x, kim=None, duzelt=False):
    """Formu doğrular, şifreli yazar, durumu belirler. kim boşsa formu aile göndermiştir. Dönen: kuyruğa eklenen iş."""
    shape(x, ('f', 'nokta', 'adres', 'dil', 'uyruk', 'diger', 'altTel'), ('riza',))
    eski = form_oku(kapi, a); g = genel(v, d)
    if x['dil'] not in K.DILLER: raise Invalid('Geçersiz dil')
    if not isinstance(x['f'], list) or not 1 <= len(x['f']) <= max(g['azami'], len(eski['uyeler']) if eski else 0): raise Invalid('Kişi sayısı geçersiz')
    e = {u[k] for u in eski['uyeler'] for k in ('ust', 'alt', 'ayak', 'ic', 'mont', 'hBez', 'bBez')} - {''} if eski else ()  # önce seçilmiş beden sonradan pasif yapılmış olabilir
    b = bedenler(v); uyeler = [K.uye(u, d['ic'], b, a['ad'] if i == 0 else None, e) for i, u in enumerate(x['f'])]
    if eski:  # açıklaması değişmeyen kişinin çevirisi korunur
        cev = {u['not']: u.get('cev', '') for u in eski['uyeler']}
        for u in uyeler: u['cev'] = cev.get(u['not'], u['not'] if duzelt and a['dil'] != 'tr' else '')  # düzeltmede yeni açıklamayı personel Türkçe yazar
    nokta = a['nokta']
    if d['nokta_secen'] == 'aile' and not duzelt:
        if type(x['nokta']) is not int or x['nokta'] not in {n['id'] for n in secilen_noktalar(v, d)}: raise Invalid('Teslimat noktasını seçiniz.')
        nokta = x['nokta']
    adres = adres_yaz(x['adres']) or a['yeni_adres']  # adresini yeniden yazmayan ailenin önce bildirdiği adres kalır
    bekleyen = bool(a['yeni_adres']) and a['yeni_adres'] in a['kontrol']  # önceki adres bildirimine personel henüz bakmadı
    if x['uyruk'] not in ('', *K.UYRUK): raise Invalid('Geçersiz uyruk')
    form = {'uyeler': uyeler, 'uyruk': x['uyruk'], 'diger': text(x['diger'], 60, False) if x['uyruk'] == 'OTHER' else '', 'altTel': text(x['altTel'], 30, False)}
    if any(K.saglik(u) for u in uyeler):  # rıza, verildiği cümleyle birlikte formun içinde şifreli saklanır; bilgi silinince rıza da kalkar
        onceki = eski.get('riza') if duzelt and eski else None
        if not onceki and g['riza'] == 'yayinda' and x.get('riza') is not True: raise RizaGerek('Engellilik, özel bakım veya hasta bezi bilgisi için açık rıza kutusunu işaretleyiniz ya da bu bilgileri siliniz.')
        if onceki: form['riza'] = onceki
        elif g['riza'] == 'yayinda': form['riza'] = {'at': simdi().isoformat(timespec='seconds'), 'dil': x['dil'], 'metin': riza_metni(v, x['dil']), 'kim': 'personel' if kim else 'aile'}
    no, ham = kapi.sifrele(c, 'beden_aile', 'form', str(a['id']), paketle(form)); neden = K.kontrol_nedeni(uyeler, adres if x['adres'] or bekleyen else '')
    metin = 'Ölçüler düzeltildi: ' + duzelt if duzelt else ('Formu personel doldurdu (' if kim else 'Form geldi (') + '%d kişi)' % len(uyeler)
    degistir(v, a, dict(form_anahtar=no, form=ham, form_at=a['form_at'] if duzelt else simdi(), kisi=len(uyeler), nokta=nokta, yeni_adres=adres, dil=a['dil'] if duzelt else x['dil'], kontrol=neden, durum='Kontrol Gerekli' if neden else 'Form Alındı',
                        acik_gun=None, pdf=False, elle=a['elle'] if duzelt else bool(kim)), metin, 'personel' if kim else 'aile', kim)
    v.pdf_boz([a['id']])
    return v.is_ekle(d['birim'], d['id'], 'liste', a['no'] + ' ' + a['ad'], {'aile': a['id']}, kim)


class AileFormu:
    def __init__(self, kapi, baslat=lambda ids: None): self.kapi, self.baslat = kapi, baslat

    def _bul(self, v, anahtar):
        """Kilit sırası personel işlemleriyle aynıdır (önce dağıtım, sonra aile); karşılıklı bekleme olmaz."""
        a = v.aile_anahtar(anahtar) if isinstance(anahtar, str) and ANAHTAR.fullmatch(anahtar) else None
        d = v.dagitim(a['dagitim']) if a else None; a = a and v.aile_anahtar(anahtar, True)
        if not a: raise Missing(GECERSIZ)
        return a, d

    def ac(self, x):
        shape(x, ('t',))
        with self.kapi.islem() as c:
            v = Veri(c); a, d = self._bul(v, x['t']); g = genel(v, d); durum = K.form_durumu(a, d['acik'], simdi())
            o = {'durum': durum, 'iletisim': g['iletisim'], 'kurum': d['birim_ad'], 'dil': a['dil'], 'sozlukEk': v.tanim('sozluk') or {}, 'dagitimKapali': not d['acik'] and a['durum'] != 'İptal', 'aile': {'no': '', 'ad': ''}}
            if durum != 'acik': return o  # kapalı bağlantı aile bilgisi vermez
            self.kapi.hazirla()
            if a['durum'] in ('Beklemede', 'Mesaj Hazırlandı', 'Mesaj Gönderildi'): degistir(v, a, {'durum': 'Form Açıldı'}, 'Aile formu açtı', 'aile')
            if not a['bitis']: degistir(v, a, {'bitis': simdi() + timedelta(days=a['gun'] or d['sure'])})  # mesaj gönderildi diye işaretlenmemişse süre ilk açılışta başlar
            f = form_oku(self.kapi, a); y = a['yeni_adres'].split(' / ', 2); il, ilce, mah = y if len(y) == 3 else (a['il'], a['ilce'], a['mah'])
            return {**o, 'aile': {'no': a['no'], 'ad': a['ad'], 'tel': re.sub(r'^(\d{4}) \d{3} \d{2} (\d{2})$', r'\1 ••• •• \2', a['tel']), 'il': il, 'ilce': ilce, 'mah': mah, 'nokta': a['nokta'] or ''},
                    'noktaAile': d['nokta_secen'] == 'aile', 'icGiyim': d['ic'], 'noktalar': [{k: n[k] for k in ('id', 'tr', 'ar', 'fa', 'so', 'adres')} for n in secilen_noktalar(v, d)],
                    'bedenler': bedenler(v), 'azami': g['azami'], 'kvkkYayin': g['kvkk'] == 'yayinda', 'rizaYayin': g['riza'] == 'yayinda', 'taslak': g['taslak'], 'yenidenAcik': bool(f), 'baslangic': [{k: u[k] for k in K.UYE} for u in f['uyeler']] if f else None,
                    'ek': {k: f[k] for k in ('uyruk', 'diger', 'altTel')} if f else {}}

    def gonder(self, x):
        shape(x, ('t', 'f', 'nokta', 'adres', 'dil', 'uyruk', 'diger', 'altTel'), ('riza',)); t = x.pop('t')
        with self.kapi.islem() as c:
            v = Veri(c); a, d = self._bul(v, t)
            if K.form_durumu(a, d['acik'], simdi()) != 'acik': raise Conflict('Bu form artık açık değil.')
            i = form_kaydet(self.kapi, c, v, d, a, x)
        self.baslat([i]); return {'tamam': True}
