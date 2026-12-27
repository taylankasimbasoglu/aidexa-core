"""EXA-121 / A-272: Admin › Şifreli bilgiler. Şifreleme anahtarının parolayla kilitli yedeği, yedeğin denetimi, kimlerin gördüğü ve hatırlatmalar.

Anahtar ve yedek parolası hiçbir yanıta, bildirime, denetim kaydına veya günlüğe yazılmaz; anahtar yalnız parolayla şifrelenmiş dosyanın içinde sunucudan çıkar.
Yedekten geri yükleme ekranda yoktur: sunucuda bu dosya tek başına çalıştırılır (deploy/canli/HASSAS-ANAHTAR.md › Yedekten geri yükleme).
"""
import base64, binascii, hashlib, json, os, threading
from datetime import datetime, timedelta, timezone
from uuid import UUID

BICIM = 'aidexa-anahtar-yedegi/1'
KDF = {'ad': 'scrypt', 'n': 2 ** 17, 'r': 8, 'p': 1}  # dosyadaki değerler bununla aynı olmalıdır; dosya sunucuya ağır hesap yaptıramaz
EN_AZ, EN_COK = 12, 256
DOSYA_BAYT = 32768
GOVDE = DOSYA_BAYT * 4 // 3 + 4096
TAZE = 300  # yedek alırken tek kullanımlık şifre en çok bu kadar saniye önce girilmiş olmalı
UC_AY, YIL, TEKRAR, YEDEKSIZ_TEKRAR = timedelta(days=90), timedelta(days=365), timedelta(days=30), timedelta(days=7)
GOREV = 'ik'
_sira = threading.Lock()  # parola hesabı 128 MB bellek kullanır; aynı anda yalnız biri yapılır


class Acilamadi(Exception):
    """Yedek açılamadı. İletide parola, dosya veya anahtar içeriği yoktur."""


def _anahtar(parola, tuz):
    with _sira: return hashlib.scrypt(parola.encode('utf-8'), salt=tuz, n=KDF['n'], r=KDF['r'], p=KDF['p'], maxmem=2 ** 28, dklen=32)


def _baslik(d): return json.dumps({k: d[k] for k in ('bicim', 'tarih', 'kdf', 'tuz', 'nonce')}, sort_keys=True, separators=(',', ':')).encode()


def kilitle(anahtarlar, parola, an=None):
    """Anahtar dosyasının bütün satırları (sırasıyla) -> yedek dosyası (JSON metni)."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    tuz, nonce = os.urandom(16), os.urandom(12)
    d = {'bicim': BICIM, 'tarih': (an or datetime.now(timezone.utc)).isoformat(timespec='seconds'), 'kdf': dict(KDF), 'tuz': base64.b64encode(tuz).decode(), 'nonce': base64.b64encode(nonce).decode()}
    acik = ''.join(base64.b64encode(k).decode() + '\n' for k in anahtarlar).encode()
    d['veri'] = base64.b64encode(AESGCM(_anahtar(parola, tuz)).encrypt(nonce, acik, _baslik(d))).decode()
    return (json.dumps(d, indent=1) + '\n').encode()


def coz(ham, parola):
    """Yedek dosyası -> [anahtar]. Yanlış parola ile bozuk dosya ayırt edilemez."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    try:
        if len(ham) > DOSYA_BAYT: raise ValueError
        d = json.loads(ham.decode('ascii'))
        if not isinstance(d, dict) or d.get('bicim') != BICIM or d.get('kdf') != KDF: raise ValueError
        tuz, nonce, veri = (base64.b64decode(d[k], validate=True) for k in ('tuz', 'nonce', 'veri')); aad = _baslik(d)
        if len(tuz) != 16 or len(nonce) != 12: raise ValueError
    except (ValueError, KeyError, TypeError, RecursionError): raise Acilamadi('Bu dosya AIDEXA anahtar yedeği değil veya bozuk') from None
    try: acik = AESGCM(_anahtar(parola, tuz)).decrypt(nonce, veri, aad)
    except (InvalidTag, ValueError): raise Acilamadi('Yedek açılamadı: parola yanlış veya dosya bozuk') from None
    try: L = [base64.b64decode(s, validate=True) for s in acik.decode('ascii').splitlines()]
    except ValueError: L = []
    if not L or any(len(k) != 32 for k in L): raise Acilamadi('Yedeğin içeriği geçersiz')
    return L


def ozet(anahtarlar):
    """anahtarlar: Kasa.anahtarlar(). Sırası dahil anahtar takımının kimliği; anahtarı ele vermez."""
    return hashlib.sha256('\n'.join(no for no, _ in anahtarlar).encode()).hexdigest()[:16]


def parola_oku(v):
    from .domain import Invalid
    if not isinstance(v, str) or not EN_AZ <= len(v) <= EN_COK or any(ord(x) < 32 for x in v) or v != v.strip(): raise Invalid('Yedek parolası en az 12 karakter olmalı; başında ve sonunda boşluk olamaz')
    try: v.encode('utf-8')
    except UnicodeEncodeError: raise Invalid('Yedek parolasında geçersiz karakter var') from None
    return v


class AnahtarYedek:
    def __init__(self, store, hassas): self.store, self.hassas = store, hassas

    # ---- Durum
    def _anahtarlar(self, c):
        """Sunucudaki anahtarlar; kullanılmış bir anahtar dosyada yoksa eksik dosyanın yedeği alınmaz."""
        from .hassas import Kapali
        L = self.hassas.kasa.anahtarlar()
        if c.execute('SELECT 1 FROM aidexa_people.hassas_anahtar WHERE NOT anahtar_no=ANY(%s) LIMIT 1', ([no for no, _ in L],)).fetchone(): raise Kapali('Hassas bilgiler kapalı: daha önce kullanılan bir şifreleme anahtarı sunucuda eksik')
        return L

    @staticmethod
    def _gecmis(c, oz, no):
        r = c.execute("SELECT max(at) FILTER(WHERE islem='yedek') AS yedek,max(id) FILTER(WHERE islem='yedek') AS yedek_id,max(at) FILTER(WHERE sonuc='tamam') AS dogru,min(at) AS ilk FROM aidexa_people.hassas_yedek WHERE anahtar_ozeti=%s", (oz,)).fetchone()
        d = c.execute("SELECT sonuc,at FROM aidexa_people.hassas_yedek WHERE anahtar_ozeti=%s AND islem='denetim' AND sonuc<>'acilamadi' AND id>%s ORDER BY id DESC LIMIT 1", (oz, r['yedek_id'] or 0)).fetchone()
        k = c.execute('SELECT ilk_kullanim FROM aidexa_people.hassas_anahtar WHERE anahtar_no=%s', (no,)).fetchone()
        ilk = min([x for x in (r['ilk'], k and k['ilk_kullanim']) if x], default=None)
        return {'yedek': r['yedek'], 'denetim': d, 'dogru': r['dogru'], 'ilk': ilk}

    def durum(self, c):
        from .hassas import Kapali
        try: L = self._anahtarlar(c)
        except Kapali as e: return {'calisiyor': False, 'neden': str(e), 'yedek': None, 'denetim': None, 'eskiYedek': False}
        g = self._gecmis(c, ozet(L), L[0][0]); d = g['denetim']
        eski = not g['yedek'] and c.execute("SELECT 1 FROM aidexa_people.hassas_yedek WHERE islem='yedek' LIMIT 1").fetchone() is not None
        return {'calisiyor': True, 'neden': None, 'yedek': g['yedek'], 'denetim': d and {'dogru': d['sonuc'] == 'tamam', 'at': d['at']}, 'eskiYedek': eski}

    def listele(self, actor):
        """Ekranın bütün kayıtları. Anahtar ve şifreli değer yoktur; görüntüleme kaydı ayrı uçtadır."""
        from .domain import today
        with self.store.tx() as c:
            t = today(); g = c.execute('SELECT name,scope,active,health,can_view,can_edit FROM aidexa_people.duty WHERE code=%s', (GOREV,)).fetchone()
            K = c.execute("SELECT a.id,a.subject,a.starts,a.ends,a.version,a.health,btrim(concat(p.first_name,' ',p.last_name)) AS name,p.title,u.name AS unit FROM aidexa_people.duty_assignment a JOIN aidexa_people.person p ON p.subject=a.subject "
                          'LEFT JOIN aidexa_people.units u ON u.id=a.unit_id WHERE a.duty_code=%s AND a.ended_at IS NULL AND (a.ends IS NULL OR a.ends>=%s) ORDER BY name,a.starts,a.id LIMIT 500', (GOREV, t)).fetchall()
            for r in K: r['health'] = bool(r['health'] or g['health'])
            duzen = (c.execute('SELECT durum FROM aidexa_people.yetki_duzeni').fetchone() or {}).get('durum') == 'etkin'
            return {'durum': self.durum(c), 'bugun': t, 'gorev': g and {'etkin': bool(g['active'] and g['can_view']), 'yaz': g['can_edit'], 'saglik': g['health'], 'birimli': g['scope'] == 'birim'},
                    'kisiler': K, 'vekiller': self._vekiller(c, t), 'rolden': duzen, 'bildirimler': self.bildirimler(c, actor)}

    def _vekiller(self, c, t):
        from .yetki import VEKALET
        out = []
        for r in c.execute("SELECT DISTINCT v.deputy,v.principal,v.ends,btrim(concat(d.first_name,' ',d.last_name)) AS name,d.title,btrim(concat(k.first_name,' ',k.last_name)) AS principal_name FROM " + VEKALET + ' v JOIN aidexa_people.person d ON d.subject=v.deputy '
                           'JOIN aidexa_people.person k ON k.subject=v.principal WHERE v.starts<=%s AND v.ends>=%s ORDER BY name,v.ends LIMIT 500', (t, t)).fetchall():
            V = [x for x in self.hassas.devralinan(c, r['deputy']) if x['principal'] == r['principal']]
            if V: out.append({**r, 'yaz': any(x['yaz'] for x in V)})
        return out

    # ---- Yedek
    def yedekle(self, actor, d):
        """(dosya adı, içerik). Kayıt ve bildirim aynı işlemde yazılır; yazılamazsa dosya verilmez."""
        from .domain import TZ, shape
        shape(d, ('parola',)); p = parola_oku(d['parola']); an = datetime.now(TZ)
        with self.store.tx() as c: L = self._anahtarlar(c)
        dosya = kilitle([k for _, k in L], p, an)
        with self.store.tx() as c:
            self._yaz(c, actor, 'yedek', 'tamam', ozet(L)); self.store.audit(c, actor, 'anahtar', 'hassas.yedek_al')
            bildir(c, 'hassas.yedek', 'Şifreli bilgilerin anahtar yedeği alındı: ' + self._ad(c, actor) + ' · ' + an.strftime('%d.%m.%Y %H:%M'), actor)
        return 'aidexa-anahtar-yedegi-' + an.date().isoformat() + '.yedek', dosya

    def denetle(self, actor, d):
        """Dosyayı sunucudaki anahtarla karşılaştırır; hiçbir şeyi değiştirmez, yalnız sonucu kayda geçirir."""
        from .domain import Invalid, shape
        shape(d, ('dosya', 'parola')); p = d['parola']
        if not isinstance(p, str) or not 1 <= len(p) <= EN_COK: raise Invalid('Yedek parolasını yazın')
        try: p.encode('utf-8'); ham = base64.b64decode(d['dosya'], validate=True) if isinstance(d['dosya'], str) else b''
        except (binascii.Error, ValueError): raise Invalid('Dosya okunamadı') from None
        if not ham or len(ham) > DOSYA_BAYT: raise Invalid('Yedek dosyasını seçin')
        with self.store.tx() as c: L = self._anahtarlar(c)
        ileti = None
        try: sonuc = 'tamam' if coz(ham, p) == [k for _, k in L] else 'farkli'
        except Acilamadi as e: sonuc, ileti = 'acilamadi', str(e)
        with self.store.tx() as c: self._yaz(c, actor, 'denetim', sonuc, ozet(L)); self.store.audit(c, actor, 'anahtar', 'hassas.yedek_denetle:' + sonuc)
        return {'dogru': sonuc == 'tamam', 'ileti': ileti or {'tamam': 'Yedek doğru. Sunucudaki anahtarla aynı.', 'farkli': 'Bu yedek sunucudaki anahtarla aynı değil. Yeni bir yedek alın.'}[sonuc]}

    @staticmethod
    def _yaz(c, actor, islem, sonuc, oz): c.execute('INSERT INTO aidexa_people.hassas_yedek(islem,sonuc,anahtar_ozeti,actor) VALUES(%s,%s,%s,%s)', (islem, sonuc, oz, actor))

    @staticmethod
    def _ad(c, sub):
        r = c.execute("SELECT btrim(concat(first_name,' ',last_name)) AS ad FROM aidexa_people.person WHERE subject=%s", (sub,)).fetchone()
        return (r and r['ad']) or 'portal yöneticisi'

    # ---- Kimler görür (Sistem Ayarları › Görev Yetkileri'ndeki İK görev yetkisiyle aynı kayıt)
    def kisi_ekle(self, actor, ident, d):
        from .db import uuid
        from .domain import Conflict, Invalid, boolean, day, shape, subject, today
        from .personnel import WORKING
        shape(d, ('subject', 'saglik', 'baslangic')); ident = uuid(ident); sub = subject(d['subject']); saglik = boolean(d['saglik']); bas = day(d['baslangic'])
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216042)')
            g = c.execute('SELECT scope,active,can_view FROM aidexa_people.duty WHERE code=%s', (GOREV,)).fetchone()
            if not g:  # ilk kişi eklenirken tanım kurulur; Görev Yetkileri ekranından değiştirilebilir
                c.execute("INSERT INTO aidexa_people.duty(code,name,description,scope,can_view,can_edit,can_approve,can_close,can_delete,delegable,active) VALUES(%s,'İK','Ücret, IBAN, TC kimlik no ve özlük belgeleri','kurum',true,true,true,true,true,true,true)", (GOREV,))
                self.store.audit(c, actor, GOREV, 'duty.upsert')
            elif not g['active'] or not g['can_view']: raise Conflict('İK görev yetkisi pasif. Önce Sistem Ayarları › Görev Yetkileri’nden etkinleştirin.')
            elif g['scope'] != 'kurum': raise Conflict('İK görev yetkisi birim kapsamlı. Kişiyi Sistem Ayarları › Görev Yetkileri’nden birimiyle ekleyin.')
            if not c.execute("SELECT 1 FROM aidexa_people.person p WHERE p.subject=%s AND p.account_type='staff' AND " + WORKING, (sub, today())).fetchone(): raise Invalid('Aktif bir personel seçin')
            c.execute('UPDATE aidexa_people.duty_assignment SET ended_by=%s,ended_at=clock_timestamp(),version=version+1 WHERE subject=%s AND duty_code=%s AND unit_id IS NULL AND ended_at IS NULL AND ends<%s', (actor, sub, GOREV, today()))
            if c.execute('SELECT 1 FROM aidexa_people.duty_assignment WHERE subject=%s AND duty_code=%s AND unit_id IS NULL AND ended_at IS NULL', (sub, GOREV)).fetchone(): raise Conflict('Bu kişi listede var. Sağlık seçimini değiştirmek için önce kaldırın, sonra yeniden ekleyin.')
            c.execute("INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,starts,reason,assigned_by,health) VALUES(%s,%s,%s,%s,'Şifreli bilgiler ekranından eklendi',%s,%s)", (ident, sub, GOREV, bas, actor, saglik))
            self.store.audit(c, actor, sub, 'duty.assign:' + GOREV + (':saglik' if saglik else ''))
        return {'id': str(UUID(str(ident)))}

    # ---- Bildirim ve hatırlatma
    def bildirimler(self, c, actor):
        """Yöneticinin okumadığı anahtar bildirimleri. Karşılanmış hatırlatma ile aynı hatırlatmanın eskisi gösterilmez."""
        R = c.execute("SELECT n.id,n.kind,n.message,n.created_at FROM aidexa_people.theme_notification n WHERE n.kind LIKE 'hassas.%%' AND NOT EXISTS (SELECT 1 FROM aidexa_people.theme_notification_read r WHERE r.notification_id=n.id AND r.subject=%s) ORDER BY n.id DESC LIMIT 50", (actor,)).fetchall()
        if not any(r['kind'] in HATIRLATMA for r in R): return R
        acik = set(self.gereken(c)); out, gorulen = [], set()
        for r in R:
            if r['kind'] in HATIRLATMA:
                if r['kind'] not in acik or r['kind'] in gorulen: continue
                gorulen.add(r['kind'])
            out.append(r)
        return out

    def gereken(self, c, an=None):
        """Bugün geçerli hatırlatmalar: tür -> başlangıç anı (bu andan önce yazılan bildirim sayılmaz)."""
        from .hassas import Kapali
        an = an or datetime.now(timezone.utc)
        try: L = self._anahtarlar(c)
        except Kapali: return {}
        g = self._gecmis(c, ozet(L), L[0][0]); out = {}
        if not g['yedek']: out['hassas.yedek_yok'] = an - YEDEKSIZ_TEKRAR
        elif an - g['dogru'] >= UC_AY: out['hassas.denetim_zamani'] = max(g['dogru'], an - TEKRAR)
        if g['ilk'] and an - g['ilk'] >= YIL: out['hassas.yenileme_zamani'] = max(g['ilk'], an - TEKRAR)
        return out

    def hatirlat(self, an=None):
        """Saatlik iş çağırır; aynı hatırlatma yedek yokken haftada, diğerlerinde ayda bir yazılır."""
        n = 0
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216078)')
            for tur, sinir in self.gereken(c, an).items():
                if c.execute('SELECT 1 FROM aidexa_people.theme_notification WHERE kind=%s AND created_at>%s LIMIT 1', (tur, sinir)).fetchone(): continue
                bildir(c, tur, HATIRLATMA[tur], 'sistem'); n += 1
        return {'keyReminders': n}


HATIRLATMA = {
    'hassas.yedek_yok': 'Şifreli bilgilerin anahtar yedeği yok. Yedek alınana kadar ücret, IBAN, TC kimlik no, sağlık bilgisi ve belge girilmemeli.',
    'hassas.denetim_zamani': 'Anahtar yedeği üç aydır denetlenmedi. Yedek dosyanızı ve parolasını “Yedeği denetle” ile kontrol edin.',
    'hassas.yenileme_zamani': 'Şifreleme anahtarı bir yıldır aynı. Yenileme sunucuda, sizin onayınızla yapılır; yenilenince yeni yedek alın.',
}


def bildir(c, tur, ileti, actor):
    """Bütün portal yöneticilerine portal içi bildirim (theme_notification; okundu işareti kişi başınadır)."""
    from .theme_notify import notify
    notify(c, tur, ileti, actor)


# ---------- Sunucuda geri yükleme: python anahtar_yedek.py geri-yukle <yedek dosyası> <yazılacak yol>
def geri_yukle(yedek, hedef, parola):
    """Anahtar dosyasını yalnız sahibinin okuyacağı izinle (0400) yazar; var olan dosyanın üzerine yazmaz. Anahtarı ekrana basmaz."""
    with open(yedek, 'rb') as f: L = coz(f.read(DOSYA_BAYT + 1), parola)
    fd = os.open(hedef, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o400)
    with os.fdopen(fd, 'wb') as f:
        for k in L: f.write(base64.b64encode(k) + b'\n')
        f.flush(); os.fsync(f.fileno())
    return len(L)


def main(argv):
    import getpass
    if len(argv) != 3 or argv[0] != 'geri-yukle': raise SystemExit('Kullanım: anahtar_yedek.py geri-yukle <yedek dosyası> <yazılacak yol>')
    try: n = geri_yukle(argv[1], argv[2], getpass.getpass('Yedek parolası: '))
    except FileExistsError: raise SystemExit('Durduruldu: hedef dosya zaten var, üzerine yazılmadı') from None
    except (Acilamadi, OSError) as e: raise SystemExit('Geri yüklenmedi: ' + (str(e) if isinstance(e, Acilamadi) else e.strerror or 'dosya işlemi başarısız')) from None
    print('Anahtar dosyası yazıldı (%d anahtar). İçeriği ekrana basılmadı.' % n)


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])
