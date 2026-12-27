"""EXA-121: hassas kişisel veri (TC kimlik no, IBAN, ücret, sağlık, özlük belgeleri).

Kurallar:
- Değer uygulamada AES-256-GCM ile şifrelenir. Anahtar yalnız sunucudaki dosyadadır (AIDEXA_HASSAS_ANAHTAR_DOSYASI dosyanın
  yolunu verir); depoda, veritabanında, günlükte ve hata iletisinde yer almaz. Anahtar yoksa veya bozuksa Kapali (503): düz metin yazılmaz.
- Erişim tek yerdedir: Hassas.erisim(). Rol ve taze MFA'yı API katmanı (actor) doğrular; burada etkin Görev Yetkisi aranır.
- Açık değer yalnız goster() ve belge_indir() ile, tek alan olarak verilir; görüntüleme aynı işlemde kayda geçer, kayıt yazılamazsa değer dönmez.

Başka modül kullanımı (bordro, borç, avans, doküman), tek veritabanı işlemi içinde:
    h.erisim(c, actor, sub, yaz=True); no, veri = h.sifrele(c, 'tablo', 'alan', sub, b'...')   # no ve veri kendi tablosuna yazılır
    h.erisim(c, actor, sub); deger = h.kasa.ac(no, veri, 'tablo', 'alan', sub); h.goruntulendi(c, actor, sub, 'alan', kayit)
Bir kişinin birden çok kaydı varsa alan adına kayıt kimliği eklenir ('tutar:<uuid>'); şifreli değer başka kayda taşınamaz.
"""
import base64
import binascii
import hashlib
import io
import json
import os
import re
import stat
from uuid import uuid4
from decimal import Decimal
from .domain import Invalid, Conflict, Missing, Forbidden, day, shape, subject, text, today, version
from .db import uuid
from .personnel import WORKING
from .yetki import GOREV_IK, SECIM, VEKALET, Yetki

ORTAM = 'AIDEXA_HASSAS_ANAHTAR_DOSYASI'
# Nginx istek sınırı 1 MB: base64 gövde (4/3) ile bugün geçebilen en büyük dosya. Artırmak için Nginx'te bu adrese ayrı sınır gerekir.
BELGE_BAYT = 700 * 1024
BELGE_GOVDE = BELGE_BAYT * 4 // 3 + 4096
BELGE_SAYI = 60
YETKI_YOK = 'Bu bilgi için etkin İK görev yetkisi gerekli (Sistem Ayarları › Görev Yetkileri)'
SAGLIK_YOK = 'Sağlık bilgisi için sağlık verisi izni olan görev yetkisi gerekli'
KENDI = 'Kendi ücret, kimlik, sağlık ve belge bilgilerinizi değiştiremezsiniz; işlemi başka bir yetkili yapmalıdır'


class Kapali(Exception):
    """Şifreleme kullanılamıyor: API 503 döner. İletide dosya yolu, anahtar veya değer yoktur."""


# ---------- Şifreleme ----------
class Kasa:
    """Anahtar dosyası: her satırda bir base64 anahtar (32 bayt). İlk satır yeni kayıtlar içindir, sonrakiler yalnız eski kayıtları açar."""
    def __init__(self, yol): self.yol = yol

    def anahtarlar(self):
        """[(anahtar_no, anahtar)]. anahtar_no anahtarın özetidir; elle numara verilmez, yanlış anahtar aynı kimliği taşıyamaz."""
        if not self.yol: raise Kapali('Hassas bilgiler kapalı: sunucuda şifreleme anahtarı tanımlı değil')
        try:
            with open(self.yol, 'rb') as f:
                s = os.fstat(f.fileno()); ham = f.read(8193)
        except OSError: raise Kapali('Hassas bilgiler kapalı: şifreleme anahtarı okunamadı') from None
        if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o077: raise Kapali('Hassas bilgiler kapalı: anahtar dosyasının izinleri fazla açık')
        out = []
        try:
            if len(ham) > 8192: raise ValueError
            for satir in ham.decode('ascii').splitlines():
                if not satir.strip(): continue
                k = base64.b64decode(satir.strip(), validate=True)
                if len(k) != 32 or len(set(k)) < 8: raise ValueError
                out.append((hashlib.sha256(b'aidexa-hassas-anahtar\0' + k).hexdigest()[:16], k))
        except ValueError: out = []  # binascii.Error ve UnicodeDecodeError dahil
        if not out or len({no for no, _ in out}) != len(out): raise Kapali('Hassas bilgiler kapalı: şifreleme anahtarı bozuk')
        return out

    @staticmethod
    def _aad(tablo, alan, kisi): return json.dumps([tablo, alan, kisi], ensure_ascii=True).encode()

    def sifrele(self, tablo, alan, kisi, veri):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        no, k = self.anahtarlar()[0]; nonce = os.urandom(12)
        return no, nonce + AESGCM(k).encrypt(nonce, veri, self._aad(tablo, alan, kisi))

    def ac(self, no, paket, tablo, alan, kisi):
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        k = dict(self.anahtarlar()).get(no); paket = bytes(paket)
        if k is None: raise Kapali('Bu kayıt sunucuda bulunmayan bir anahtarla şifrelenmiş')
        try: return AESGCM(k).decrypt(paket[:12], paket[12:], self._aad(tablo, alan, kisi))
        except (InvalidTag, ValueError): raise Kapali('Kayıt açılamadı: şifreli içerik bozulmuş') from None


# ---------- Doğrulama ----------
def tc_kimlik(v):
    s = re.sub(r'\s', '', v) if isinstance(v, str) else ''
    if not re.fullmatch(r'[1-9][0-9]{10}', s): raise Invalid('TC kimlik no 11 rakamdan oluşur ve 0 ile başlamaz')
    d = [int(x) for x in s]
    if (sum(d[0:9:2]) * 7 - sum(d[1:8:2])) % 10 != d[9] or sum(d[:10]) % 10 != d[10]: raise Invalid('TC kimlik no geçersiz; rakamları kontrol edin')
    return s


def iban(v):
    s = re.sub(r'\s', '', v).upper() if isinstance(v, str) else ''
    if not re.fullmatch(r'TR[0-9]{24}', s): raise Invalid('IBAN, TR ile başlar ve 24 rakamla devam eder')
    if int(s[4:] + '2927' + s[2:4]) % 97 != 1: raise Invalid('IBAN geçersiz; rakamları kontrol edin')
    return s


def ucret(v):
    """Yalnız metin kabul edilir (JSON sayısı ikili kesirdir). '45000', '45000.50' veya '45000,50'."""
    if not isinstance(v, str) or not re.fullmatch(r'[0-9]{1,9}([.,][0-9]{1,2})?', v.strip()): raise Invalid('Ücreti yalnız rakamla yazın (örnek: 45000 veya 45000,50)')
    n = Decimal(v.strip().replace(',', '.')).quantize(Decimal('0.01'))
    if n <= 0: raise Invalid('Ücret sıfırdan büyük olmalı')
    return str(n)


def _gecmis(v, ad):
    t = day(v)
    if t > today(): raise Invalid(ad + ' bugünden ileri olamaz')
    return t


def _secim(*izinli):
    def f(v):
        if not isinstance(v, str) or v not in izinli: raise Invalid('Geçersiz seçim')
        return v
    return f


def _tarih(v): return _gecmis(v, 'Tarih').isoformat()


def _muayene(v):
    shape(v, ('son', 'gecerlilik')); a, b = _gecmis(v['son'], 'Muayene tarihi'), day(v['gecerlilik'])
    if b <= a: raise Invalid('Muayene geçerliliği muayene tarihinden sonra olmalı')
    return {'son': a.isoformat(), 'gecerlilik': b.isoformat()}


KAN = ('0 Rh+', '0 Rh-', 'A Rh+', 'A Rh-', 'B Rh+', 'B Rh-', 'AB Rh+', 'AB Rh-')


def _kan(v):
    shape(v, ('grup', 'riza'))
    if v['riza'] is not True: raise Invalid('Kan grubu yalnız personelin açık rızası alındıysa kaydedilir')
    return {'grup': _secim(*KAN)(v['grup']), 'riza': True}


def _pasaport(v):
    shape(v, ('no', 'gecerlilik')); no = text(v['no'], 20).upper()
    if not re.fullmatch(r'[A-Z0-9]{5,20}', no): raise Invalid('Pasaport no yalnız harf ve rakamdan oluşur')
    return {'no': no, 'gecerlilik': day(v['gecerlilik']).isoformat()}


def _isg(v):
    if not isinstance(v, list) or not 1 <= len(v) <= 50: raise Invalid('İSG eğitimi listesi geçersiz')
    out = []
    for r in v:
        shape(r, ('ad', 'sure', 'alinis', 'tekrar')); a = _gecmis(r['alinis'], 'Eğitim tarihi'); t = day(r['tekrar']) if r['tekrar'] not in (None, '') else None
        if t and t <= a: raise Invalid('Tekrar tarihi eğitim tarihinden sonra olmalı')
        out.append({'ad': text(r['ad'], 120), 'sure': text(r['sure'], 40, False), 'alinis': a.isoformat(), 'tekrar': t.isoformat() if t else None})
    return out


def _metin(cok): return lambda v: text(v, cok)


def _gizli(v): return '••••••'


# alan: (ad, doğrulama, maske, sağlık verisi mi)
ALANLAR = {
    'tc_kimlik_no': ('TC kimlik no', tc_kimlik, lambda v: '•••••••' + v[-4:], False),
    'iban': ('IBAN', iban, lambda v: 'TR•• •••• •••• •••• •••• ••' + v[-4:-2] + ' ' + v[-2:], False),
    'ucret_brut': ('Aylık brüt ücret', ucret, _gizli, False),
    'pasaport': ('Pasaport', _pasaport, _gizli, False),
    'engellilik': ('Engellilik durumu', _secim('yok', 'derece_1', 'derece_2', 'derece_3'), _gizli, True),
    'kan_grubu': ('Kan grubu', _kan, _gizli, True),
    'saglik_muayenesi': ('Sağlık muayenesi', _muayene, _gizli, True),
    'muayene_sonucu': ('Muayene sonucu', _metin(200), _gizli, True),
    'renk_testi': ('Renk körlüğü testi', _tarih, _gizli, True),
    'gorme_testi': ('Görme keskinliği testi', _tarih, _gizli, True),
    'isg_egitimleri': ('İSG eğitimleri', _isg, _gizli, True),
}
def bilgi_turu(alan): return {'ucret_brut': 'ucret', 'iban': 'iban', 'tc_kimlik_no': 'kimlik', 'pasaport': 'kimlik'}.get(alan, 'saglik')


# tur: (ad, sağlık verisi mi)
BELGELER = {
    'kimlik': ('Kimlik fotokopisi', False), 'diploma': ('Diploma', False), 'is_sozlesmesi': ('İş sözleşmesi', False),
    'sgk_giris': ('SGK işe giriş bildirgesi', False), 'sabika_kaydi': ('Sabıka kaydı', False), 'saglik_raporu': ('İşe giriş sağlık raporu', True),
    'ikametgah': ('İkametgâh belgesi', False), 'vesikalik': ('Vesikalık fotoğraf', False), 'iban_beyani': ('Banka IBAN beyanı', False),
    'kvkk_onayi': ('KVKK aydınlatma onayı', False),
}


# Diğer modüllerin görüntüleme ve belge adları (borc.py, harcama.py, bordro.py)
PARA_ALAN = {'borc': 'Borç ve alacak kayıtları', 'harcama': 'Harcama ve avans talepleri', 'bordro': 'Bordro tutarları', 'ucretler': 'Ücret kayıtları', 'disiplin': 'Disiplin kaydı', 'isg_saglik': 'İSG sağlık gözetimi kayıtları'}
PARA_BELGE = {'harcama_fis': 'Harcama fişi', 'harcama_ek': 'Harcama ek belgesi'}
# Başka modülün aynı kasayla sakladığı belge; görüntüleme kaydında adı okunsun diye
DIS_BELGE = {'dokuman': 'Personel belgesi (Doküman Yönetimi)', 'aday_cv': 'Aday özgeçmişi (İşe Alım)', 'giris_cikis': 'Giriş-Çıkış destekleyici belgesi'}


def belge_coz(v):
    """base64 -> (biçim, bayt). Biçim içerikten bulunur; bildirilen ad ve türe güvenilmez. Virüs taraması yapılmaz."""
    if not isinstance(v, str) or not v: raise Invalid('Dosya boş')
    if len(v) > BELGE_BAYT * 4 // 3 + 4: raise Invalid('Dosya en çok 700 KB olabilir')
    try: b = base64.b64decode(v, validate=True)
    except (binascii.Error, ValueError): raise Invalid('Dosya okunamadı') from None
    if not b or len(b) > BELGE_BAYT: raise Invalid('Dosya boş veya 700 KB sınırından büyük')
    if b[:5] == b'%PDF-' and b'%%EOF' in b[-2048:]: return 'application/pdf', b
    bicim = 'JPEG' if b[:3] == b'\xff\xd8\xff' else 'PNG' if b[:8] == b'\x89PNG\r\n\x1a\n' else None
    if not bicim: raise Invalid('Yalnız PDF, JPEG ve PNG dosyası yüklenebilir')
    from PIL import Image
    try:
        img = Image.open(io.BytesIO(b), formats=[bicim])
        if img.size[0] * img.size[1] > 60_000_000: raise ValueError
        img.verify()
    except Exception: raise Invalid('Görüntü dosyası okunamadı') from None
    return 'image/' + bicim.lower(), b


def belge_adi(v, bicim):
    """Yol, denetim karakteri ve uzantı atılır; uzantı içeriğe göre yazılır."""
    if not isinstance(v, str): raise Invalid('Dosya adı geçersiz')
    s = re.sub(r'[^\w .()\-]', '_', re.split(r'[\\/]', v)[-1]); s = re.sub(r'\.[A-Za-z0-9]{1,5}$', '', s).strip(' ._')[:100].strip(' ._')
    return (s or 'belge') + {'application/pdf': '.pdf', 'image/jpeg': '.jpg', 'image/png': '.png'}[bicim]


class Hassas:
    def __init__(self, store, kasa=None): self.store = store; self.kasa = kasa or Kasa(os.environ.get(ORTAM, '')); self.duzen = Yetki(store)

    # ---- Rolden gelen görme yetkisi (A-265): yalnız yetki düzeni etkinken, yalnız görüntüleme. Yazma ve silme görev yetkisi ister.
    def rolden(self, c, actor):
        """[(bilgi türleri, birimler (None: bütün kurum), vekil eden, kendi kaydı mı)]; aynı işlemde bir kez okunur."""
        x = c.__dict__.get('aidexa_rolden') if hasattr(c, '__dict__') else None
        if x and x[0] == actor: return x[1]
        out = []
        if (c.execute('SELECT durum FROM aidexa_people.yetki_duzeni').fetchone() or {}).get('durum') == 'etkin':
            try: L = self.duzen.etkin(c, actor)
            except Missing: L = []
            out = [(frozenset(r['sensitive']), self.duzen.birimler(c, k, r), k['_kisi'] if k['kind'] == 'vekalet' else None) for k, r in L if r['sensitive']]
        if hasattr(c, '__dict__'): c.__dict__['aidexa_rolden'] = (actor, out)
        return out

    def turleri(self, c, actor, sub):
        """Rolün bu personelde gösterdiği hassas bilgi türleri. sub None: herhangi bir kapsam."""
        out = set(); birim = None
        for h, B, vekil in self.rolden(c, actor):
            if sub is not None:
                if vekil == sub: continue
                if B is not None and not (vekil is None and actor == sub):
                    birim = birim or (self._birim(c, sub),)
                    if birim[0] not in B: continue
            out |= h
        return frozenset(out)

    def gorur(self, c, actor, sub, tur='belge', kurum=False):
        """Bu bilgi türünü görebilir mi: etkin görev yetkisi ya da rol. kurum: kişiye bağlı olmayan kayıt; rolün kapsamı bütün kurum olmalıdır."""
        if self.yetkiler(c, actor, sub)['saglik' if tur == 'saglik' else 'gor']: return True
        return any(tur in h and B is None for h, B, _ in self.rolden(c, actor)) if kurum else tur in self.turleri(c, actor, sub)

    # ---- Erişim ve kayıt: diğer modüller de yalnız bunları kullanır
    def yetkiler(self, c, actor, sub):
        """Kişinin bu personel için etkin yetkisi. Birim kapsamlı yetki yalnız o birimin personelini açar.
        sub None: henüz kaydı olmayan kişi; herhangi bir kapsamdaki yetki sayılır. Yazarken gerçek kişiyle yeniden bakılır.
        Sağlık: görev tanımında (d.health) ya da yalnız o kişinin atamasında (a.health, A-272) açıktır."""
        t = today()
        r = c.execute("SELECT count(*) FILTER(WHERE d.code='ik') AS gor,bool_or(d.can_edit) FILTER(WHERE d.code='ik') AS yaz,bool_or(d.can_delete) FILTER(WHERE d.code='ik') AS sil,"
                      "count(*) FILTER(WHERE d.health OR a.health) AS saglik,bool_or(d.can_edit) FILTER(WHERE d.health OR a.health) AS saglik_yaz,bool_or(d.can_delete) FILTER(WHERE d.health OR a.health) AS saglik_sil "
                      'FROM aidexa_people.duty_assignment a JOIN aidexa_people.duty d ON d.code=a.duty_code JOIN aidexa_people.person p ON p.subject=a.subject '
                      'WHERE a.subject=%s AND d.active AND d.can_view AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s) '
                      'AND (%s::text IS NULL OR a.unit_id IS NULL OR a.unit_id=(SELECT k.unit_id FROM aidexa_people.person k WHERE k.subject=%s)) AND ' + WORKING, (actor, t, t, sub, sub, t)).fetchone()
        r = dict(r)
        for v in self.devralinan(c, actor):  # sağlık ve silme devredilmez; vekil, yetkisini kullandığı kişinin kaydını açamaz
            if sub is None or v['principal'] != sub and (v['unit_id'] is None or v['unit_id'] == self._birim(c, sub)): r.update(gor=True, yaz=r['yaz'] or v['yaz'])
        kendi = sub is not None and actor.casefold() == sub.casefold()
        return {k: bool(r[k]) and not (kendi and k not in ('gor', 'saglik')) for k in ('gor', 'yaz', 'sil', 'saglik', 'saglik_yaz', 'saglik_sil')}

    @staticmethod
    def _birim(c, sub): return (c.execute('SELECT unit_id FROM aidexa_people.person WHERE subject=%s', (sub,)).fetchone() or {}).get('unit_id')

    @staticmethod
    def devralinan(c, actor):
        """Süren vekaletle devralınan İK görev yetkisi. Yalnız Admin'de seçilmişse geçer (A-270). Yalnız vekil edenin doğrudan atanmış, bugün geçerli ve devredilebilir yetkisi okunur:
        devralınan yetki yeniden devredilemez, atama ya da vekalet bitince kendiliğinden biter. Sağlık ve silme hiçbir durumda gelmez."""
        t = today()
        return c.execute("SELECT DISTINCT v.principal,a.unit_id,true AS gor,d.can_edit AS yaz,d.can_approve AS onay,d.can_close AS kapat,false AS sil FROM " + VEKALET + ' v' + SECIM +
                         "JOIN aidexa_people.duty_assignment a ON a.subject=v.principal JOIN aidexa_people.duty d ON d.code=a.duty_code JOIN aidexa_people.person p ON p.subject=v.deputy JOIN aidexa_people.person k ON k.subject=v.principal "
                         "WHERE v.deputy=%s AND v.starts<=%s AND v.ends>=%s AND %s=ANY(s.items) AND d.code='ik' AND d.active AND d.delegable AND d.can_view AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s) AND "
                         + WORKING + ' AND ' + WORKING.replace('p.', 'k.'), (actor, t, t, GOREV_IK, t, t, t, t)).fetchall()

    def kapsam(self, c, actor):
        """Kişinin İK görev yetkisi, bir kerede: işlem -> True (bütün kurum) veya birim kimlikleri kümesi (boşsa yetki yok).
        'vekil': (yetkisi devralınan kişiler, yalnız doğrudan yetki); bu kişilerin kendi kaydında devralınan yetki sayılmaz."""
        t = today(); out = {k: set() for k in ('gor', 'yaz', 'onay', 'kapat', 'sil')}
        for r in c.execute("SELECT a.unit_id,true AS gor,d.can_edit AS yaz,d.can_approve AS onay,d.can_close AS kapat,d.can_delete AS sil FROM aidexa_people.duty_assignment a JOIN aidexa_people.duty d ON d.code=a.duty_code "
                           "JOIN aidexa_people.person p ON p.subject=a.subject WHERE a.subject=%s AND d.code='ik' AND d.active AND d.can_view AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s) AND " + WORKING, (actor, t, t, t)).fetchall():
            for k in out:
                if r[k] and out[k] is not True:
                    if r['unit_id'] is None: out[k] = True
                    else: out[k].add(r['unit_id'])
        V = self.devralinan(c, actor)
        if V:
            dogrudan = {k: v if v is True else set(v) for k, v in out.items()}
            for r in V:
                for k in dogrudan:
                    if r[k] and out[k] is not True:
                        if r['unit_id'] is None: out[k] = True
                        else: out[k].add(r['unit_id'])
            out['vekil'] = ({r['principal'] for r in V}, dogrudan)
        # Rolden gelen ücret görme yetkisi (yalnız 'gor'); kendi biriminde olmayan kişinin kendi kaydı 'kisi' ile gelir.
        for h, B, vekil in self.rolden(c, actor):
            if 'ucret' not in h: continue
            hedef = [out] + ([out['vekil'][1]] if vekil is None and 'vekil' in out else [])
            if vekil is not None: out['vekil'] = (out['vekil'][0] | {vekil}, out['vekil'][1]) if 'vekil' in out else ({vekil}, {k: v if v is True else set(v) for k, v in out.items() if k != 'kisi'})
            else: out['kisi'] = {actor}
            for o in hedef:
                if o['gor'] is not True: o['gor'] = True if B is None else o['gor'] | B
        return out

    def erisim(self, c, actor, sub, saglik=False, islem='gor', tur='belge'):
        """Tek erişim kapısı. islem: gor | yaz | sil. Rol ve taze MFA'yı çağıran uç actor(True) ile doğrulamış olmalıdır.
        tur: rolde seçilen bilgi türü (ucret, kimlik, iban, belge; saglik True ise saglik). Rolden gelen yetki yalnız görmeye yeter."""
        if islem not in ('gor', 'yaz', 'sil'): raise ValueError('islem')
        if islem != 'gor' and actor.casefold() == sub.casefold(): raise Forbidden(KENDI)
        y = self.yetkiler(c, actor, sub)
        if islem == 'gor' and ('saglik' if saglik else tur) in self.turleri(c, actor, sub): return y
        if not y['saglik' if saglik else 'gor']: raise Forbidden(SAGLIK_YOK if saglik else YETKI_YOK)
        if islem != 'gor' and not y[('saglik_' if saglik else '') + islem]: raise Forbidden('Görev yetkiniz bu bilgiyi değiştirmeye izin vermiyor')
        return y

    def goruntulendi(self, c, actor, sub, alan, kayit=None):
        """Değeri döndürecek işlemin içinde çağrılır; ekleme başarısızsa işlem de başarısızdır."""
        c.execute('INSERT INTO aidexa_people.hassas_goruntuleme(actor,subject,alan,kayit) VALUES(%s,%s,%s,%s)', (actor, sub, alan, kayit))

    def sifrele(self, c, tablo, alan, kisi, veri):
        """Şifreler ve anahtarın kimliğini kaydeder. Daha önce kullanılmış bir anahtar dosyada yoksa yazmaz (yanlış dosya koruması)."""
        eldeki = [no for no, _ in self.kasa.anahtarlar()]
        if c.execute('SELECT 1 FROM aidexa_people.hassas_anahtar WHERE NOT anahtar_no=ANY(%s) LIMIT 1', (eldeki,)).fetchone(): raise Kapali('Hassas bilgiler kapalı: daha önce kullanılan bir şifreleme anahtarı sunucuda eksik')
        no, paket = self.kasa.sifrele(tablo, alan, kisi, veri)
        c.execute('INSERT INTO aidexa_people.hassas_anahtar(anahtar_no) VALUES(%s) ON CONFLICT DO NOTHING', (no,))
        return no, paket

    def _kisi(self, c, sub):
        r = c.execute('SELECT account_type FROM aidexa_people.person WHERE subject=%s FOR UPDATE', (sub,)).fetchone()
        if not r: raise Missing('Personel kaydı bulunamadı')
        if r['account_type'] != 'staff': raise Invalid('Bu işlem yalnız personel hesapları içindir')

    def _alan(self, alan):
        if alan not in ALANLAR: raise Missing('Bilgi alanı bulunamadı')
        return ALANLAR[alan]

    def _deger(self, r, sub): return json.loads(self.kasa.ac(r['anahtar_no'], r['veri'], 'hassas_deger', r['alan'], sub))

    @staticmethod
    def turler(c):
        """Personel Listesi > Tanımlar'daki özlük belge türleri: kod -> (ad, sağlık verisi mi, tanım). Tanım yoksa sabit on tür."""
        rows = c.execute("SELECT data FROM aidexa_people.hr_record WHERE kind='kbelge' ORDER BY sort,created_at,id LIMIT 500").fetchall()
        out = {r['data']['kod']: (r['data']['ad'], r['data']['saglik'] or BELGELER.get(r['data']['kod'], ('', False))[1], r['data']) for r in rows}
        for k, v in BELGELER.items(): out.setdefault(k, (*v, {'zorunlu': True, 'kosul': 'tum', 'aktif': not rows}))
        return out

    @staticmethod
    def _tur_listesi(T, gor): return [{'tur': k, 'ad': v[0], 'zorunlu': v[2]['zorunlu'], 'kosul': v[2]['kosul'], 'saglik': v[1]} for k, v in T.items() if v[2]['aktif'] and gor(v[1])]

    # ---- Alanlar
    def ozet(self, actor, sub):
        """Maskeli liste: yetki dışındaki alan ve belge hiç dönmez."""
        with self.store.tx() as c:
            y = self.yetkiler(c, actor, sub); R = self.turleri(c, actor, sub)
            if not y['gor'] and not y['saglik'] and not R: raise Forbidden(YETKI_YOK)
            self.kasa.anahtarlar()
            gor = lambda saglik, tur='belge': (y['saglik'] or 'saglik' in R) if saglik else y['gor'] or tur in R
            degerler = c.execute('SELECT alan,anahtar_no,veri,version,updated_at FROM aidexa_people.hassas_deger WHERE subject=%s', (sub,)).fetchall()
            T = self.turler(c)
            belgeler = c.execute('SELECT id,tur,bicim,boyut,anahtar_no,ad,created_at FROM aidexa_people.hassas_belge WHERE subject=%s AND tur=ANY(%s) ORDER BY created_at DESC,id LIMIT %s', (sub, list(T), BELGE_SAYI)).fetchall()
        gizli = [a for a, v in ALANLAR.items() if not v[3] and not gor(False, bilgi_turu(a))]  # rolün göstermediği bilgi 'girilmemiş' sanılmasın
        return {'yetki': {**y, 'gor': y['gor'] or bool(R - {'saglik'}), 'saglik': gor(True)}, 'gizli': gizli, 'enCokBayt': BELGE_BAYT, 'turler': self._tur_listesi(T, gor),
                'alanlar': {r['alan']: {'maske': ALANLAR[r['alan']][2](self._deger(r, sub)), 'version': r['version'], 'updated_at': r['updated_at']} for r in degerler if r['alan'] in ALANLAR and gor(ALANLAR[r['alan']][3], bilgi_turu(r['alan']))},
                'belgeler': [{'id': r['id'], 'tur': r['tur'], 'turAd': T[r['tur']][0], 'bicim': r['bicim'], 'boyut': r['boyut'], 'created_at': r['created_at'], 'ad': self.kasa.ac(r['anahtar_no'], r['ad'], 'hassas_belge', 'ad:' + str(r['id']), sub).decode()}
                             for r in belgeler if r['tur'] in T and gor(T[r['tur']][1])]}

    def yeni(self, actor):
        """Yeni Personel formu için ozet() biçiminde boş kayıt; formun kilitli mi açık mı olacağını belirler."""
        with self.store.tx() as c: y = self.yetkiler(c, actor, None); T = self.turler(c)
        if not y['gor'] and not y['saglik']: raise Forbidden(YETKI_YOK)
        self.kasa.anahtarlar()
        return {'yetki': y, 'enCokBayt': BELGE_BAYT, 'turler': self._tur_listesi(T, lambda saglik: y['saglik' if saglik else 'gor']), 'alanlar': {}, 'belgeler': []}

    def goster(self, actor, sub, alan):
        saglik = self._alan(alan)[3]
        with self.store.tx() as c:
            self.erisim(c, actor, sub, saglik, tur=bilgi_turu(alan))
            if alan == 'ucret_brut': self.ucret_vadesi(c, sub)
            r = c.execute('SELECT alan,anahtar_no,veri,version FROM aidexa_people.hassas_deger WHERE subject=%s AND alan=%s', (sub, alan)).fetchone()
            if not r: raise Missing('Bu bilgi girilmemiş')
            deger = self._deger(r, sub); self.goruntulendi(c, actor, sub, alan)
        return {'alan': alan, 'deger': deger, 'version': r['version']}  # işlem tamamlandıktan sonra

    def yaz(self, actor, sub, alan, d):
        """deger null ise alan silinir."""
        shape(d, ('version', 'deger')); _, dogrula, _, saglik = self._alan(alan)
        with self.store.tx() as c:
            self.erisim(c, actor, sub, saglik, 'yaz'); self._kisi(c, sub)
            deger = None if d['deger'] is None else dogrula(d['deger'])
            eski = c.execute('SELECT version FROM aidexa_people.hassas_deger WHERE subject=%s AND alan=%s FOR UPDATE', (sub, alan)).fetchone()
            if (eski['version'] if eski else None) != (version(d['version']) if d['version'] is not None else None): raise Conflict('Bilgi değişti. Güncel kaydı yeniden alın.')
            if deger is None:
                if eski: c.execute('DELETE FROM aidexa_people.hassas_deger WHERE subject=%s AND alan=%s', (sub, alan)); self.store.audit(c, actor, sub, 'hassas.sil:' + alan)
                if alan == 'ucret_brut': self._ucret_gecmisi(c, actor, sub, None)
                return {'alan': alan, 'version': None}
            no, veri = self.sifrele(c, 'hassas_deger', alan, sub, json.dumps(deger, ensure_ascii=False).encode())
            v = c.execute('INSERT INTO aidexa_people.hassas_deger(subject,alan,anahtar_no,veri,updated_by) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(subject,alan) DO UPDATE SET anahtar_no=EXCLUDED.anahtar_no,veri=EXCLUDED.veri,updated_by=EXCLUDED.updated_by,updated_at=clock_timestamp(),version=aidexa_people.hassas_deger.version+1 RETURNING version', (sub, alan, no, veri, actor)).fetchone()['version']
            self.store.audit(c, actor, sub, 'hassas.yaz:' + alan)
            if alan == 'ucret_brut': self._ucret_gecmisi(c, actor, sub, deger)
        return {'alan': alan, 'version': v}

    # ---- Ücret geçmişi (para_kayit, tur='ucret'; Bordro ve Puantaj ekranı). Geçerli ücret her zaman hassas_deger'dedir.
    def _ucret_yaz(self, c, actor, sub, deger):
        no, veri = self.sifrele(c, 'hassas_deger', 'ucret_brut', sub, json.dumps(deger).encode())
        c.execute("INSERT INTO aidexa_people.hassas_deger(subject,alan,anahtar_no,veri,updated_by) VALUES(%s,'ucret_brut',%s,%s,%s) ON CONFLICT(subject,alan) DO UPDATE SET anahtar_no=EXCLUDED.anahtar_no,veri=EXCLUDED.veri,updated_by=EXCLUDED.updated_by,updated_at=clock_timestamp(),version=aidexa_people.hassas_deger.version+1", (sub, no, veri, actor))
        self.store.audit(c, actor, sub, 'hassas.yaz:ucret_brut')

    def ucret_vadesi(self, c, sub=None):
        """Geçerlilik tarihi gelen ileri tarihli ücreti Personel Kartı'na işler. Anahtar yoksa sessizce bekler: değer zaten gösterilemez."""
        R = c.execute("SELECT id,subject,anahtar_no,veri,created_by FROM aidexa_people.para_kayit WHERE tur='ucret' AND acik AND baslar<=%s AND (%s::text IS NULL OR subject=%s) ORDER BY baslar FOR UPDATE SKIP LOCKED", (today(), sub, sub)).fetchall()
        for r in R:
            try: kr = json.loads(self.kasa.ac(r['anahtar_no'], r['veri'], 'para_kayit', 'veri:' + str(r['id']), r['subject']))['brut']; self.kasa.anahtarlar()
            except Kapali: return
            self._ucret_yaz(c, r['created_by'], r['subject'], '%d.%02d' % divmod(kr, 100)); c.execute('UPDATE aidexa_people.para_kayit SET acik=false,updated_at=clock_timestamp(),version=version+1 WHERE id=%s', (r['id'],))

    def _ucret_gecmisi(self, c, actor, sub, deger):
        """Karttan yapılan değişiklik: geçmiş tutulan kişide bugünün satırı yazılır, ücret silinirse geçmiş de silinir."""
        if deger is None: return c.execute("DELETE FROM aidexa_people.para_kayit WHERE tur='ucret' AND subject=%s", (sub,))
        if not c.execute("SELECT 1 FROM aidexa_people.para_kayit WHERE tur='ucret' AND subject=%s LIMIT 1", (sub,)).fetchone(): return
        r = c.execute("SELECT id FROM aidexa_people.para_kayit WHERE tur='ucret' AND subject=%s AND baslar=%s", (sub, today())).fetchone(); ident = r['id'] if r else uuid4()
        tam, _, kesir = deger.partition('.'); no, veri = self.sifrele(c, 'para_kayit', 'veri:' + str(ident), sub, json.dumps({'brut': int(tam) * 100 + int(kesir), 'gerekce': 'Personel Kartı kaydı'}, ensure_ascii=False).encode())
        c.execute("INSERT INTO aidexa_people.para_kayit(id,subject,tur,acik,baslar,anahtar_no,veri,created_by) VALUES(%s,%s,'ucret',false,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET acik=false,anahtar_no=EXCLUDED.anahtar_no,veri=EXCLUDED.veri,created_by=EXCLUDED.created_by,version=aidexa_people.para_kayit.version+1,updated_at=clock_timestamp()", (ident, sub, today(), no, veri, actor))

    # ---- Belgeler
    def belge_ekle(self, actor, sub, ident, d):
        shape(d, ('tur', 'ad', 'icerik')); ident = uuid(ident)
        if not isinstance(d['tur'], str): raise Invalid('Belge türünü seçin')
        with self.store.tx() as c:
            T = self.turler(c)
            if d['tur'] not in T or not T[d['tur']][2]['aktif']: raise Invalid('Belge türünü seçin')
            self.erisim(c, actor, sub, T[d['tur']][1], 'yaz'); self._kisi(c, sub)
            bicim, veri = belge_coz(d['icerik']); ad = belge_adi(d['ad'], bicim)
            if c.execute('SELECT count(*) AS n FROM aidexa_people.hassas_belge WHERE subject=%s AND tur=ANY(%s)', (sub, list(T))).fetchone()['n'] >= BELGE_SAYI: raise Invalid('Bir personele en çok 60 belge yüklenebilir')
            no, paket = self.sifrele(c, 'hassas_belge', 'veri:' + str(ident), sub, veri); no_ad, ad_paket = self.kasa.sifrele('hassas_belge', 'ad:' + str(ident), sub, ad.encode())
            if no != no_ad: raise Kapali('Hassas bilgiler kapalı: anahtar dosyası işlem sırasında değişti')
            c.execute('INSERT INTO aidexa_people.hassas_belge(id,subject,tur,bicim,boyut,anahtar_no,ad,veri,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)', (ident, sub, d['tur'], bicim, len(veri), no, ad_paket, paket, actor))
            self.store.audit(c, actor, sub, 'hassas.belge_ekle:' + d['tur'])
        return {'id': ident, 'ad': ad, 'bicim': bicim, 'boyut': len(veri)}

    def _belge(self, c, sub, ident, kolon):
        r = c.execute('SELECT ' + kolon + ' FROM aidexa_people.hassas_belge WHERE id=%s AND subject=%s', (ident, sub)).fetchone()
        T = self.turler(c)
        if not r or r['tur'] not in T: raise Missing('Belge bulunamadı')
        return dict(r, saglik=T[r['tur']][1])

    def belge_indir(self, actor, sub, ident):
        ident = uuid(ident)
        with self.store.tx() as c:
            y = self.yetkiler(c, actor, sub)
            if not y['gor'] and not y['saglik'] and not self.turleri(c, actor, sub): raise Forbidden(YETKI_YOK)
            r = self._belge(c, sub, ident, 'tur,bicim,anahtar_no,ad,veri'); self.erisim(c, actor, sub, r['saglik'])
            ad = self.kasa.ac(r['anahtar_no'], r['ad'], 'hassas_belge', 'ad:' + str(ident), sub).decode(); veri = self.kasa.ac(r['anahtar_no'], r['veri'], 'hassas_belge', 'veri:' + str(ident), sub)
            self.goruntulendi(c, actor, sub, 'belge:' + r['tur'], ident)
        return ad, r['bicim'], veri

    def belge_sil(self, actor, sub, ident):
        ident = uuid(ident)
        if actor.casefold() == sub.casefold(): raise Forbidden(KENDI)
        with self.store.tx() as c:
            y = self.yetkiler(c, actor, sub)
            if not y['gor'] and not y['saglik']: raise Forbidden(YETKI_YOK)
            r = self._belge(c, sub, ident, 'tur'); self.erisim(c, actor, sub, r['saglik'], 'sil')
            c.execute('DELETE FROM aidexa_people.hassas_belge WHERE id=%s AND subject=%s', (ident, sub)); self.store.audit(c, actor, sub, 'hassas.belge_sil:' + r['tur'])
        return {'silindi': True}

    # ---- Görüntüleme kaydı (uç yalnız portal yöneticisinindir)
    def goruntulemeler(self, sub=None, once=None):
        """En yeni 200 kayıt; daha eskisi için once = listedeki en küçük id."""
        sub = subject(sub) if sub else None
        if once is not None and not re.fullmatch(r'[0-9]{1,18}', str(once)): raise Invalid('Sayfa bilgisi geçersiz')
        with self.store.tx() as c:
            rows = c.execute("SELECT g.id,g.actor,g.subject,g.alan,g.kayit,g.at,btrim(concat(a.first_name,' ',a.last_name)) AS actor_ad,btrim(concat(s.first_name,' ',s.last_name)) AS subject_ad FROM aidexa_people.hassas_goruntuleme g "
                             'LEFT JOIN aidexa_people.person a ON a.subject=g.actor LEFT JOIN aidexa_people.person s ON s.subject=g.subject WHERE (%s::text IS NULL OR g.subject=%s) AND (%s::bigint IS NULL OR g.id<%s) ORDER BY g.id DESC LIMIT 200', (sub, sub, once, once)).fetchall()
            T = self.turler(c)
        for r in rows:
            tur, _, belge = r['alan'].partition(':'); r['alan_ad'] = T[belge][0] if tur == 'belge' and belge in T else DIS_BELGE[belge] if tur == 'belge' and belge in DIS_BELGE else ALANLAR[tur][0] if tur in ALANLAR else PARA_BELGE.get(belge) or PARA_ALAN.get(tur, r['alan'])
        return {'items': rows}
