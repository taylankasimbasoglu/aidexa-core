"""EXA-121: para ekranlarının (Personel Borçları, Harcama ve Avans, Bordro ve Puantaj, İK Bütçesi) ortak katmanı.

- Kişiye ait tutar ve gerekçe para_kayit.veri içinde şifreli JSON'dur (hassas.py; alan adı 'veri:<kayıt no>'). Tutarlar kuruştur.
- Rol ve taze MFA'yı API katmanı doğrular; burada etkin İK görev yetkisi ve kapsamı aranır. Kimse kendi kaydını değiştiremez.
- Tutar döndüren her okuma, gösterilen her kişi için görüntüleme kaydına yazılır; kayıt yazılamazsa tutar da dönmez.
- Değişiklik kaydına (para_log) kişi adı ve tutar yazılmaz.
Ekran kuralları borc, harcama, bordro ve butce modüllerindedir; veritabanına yalnız buradaki Defter üzerinden erişirler.
"""
import json
import re
from contextlib import contextmanager
from datetime import timedelta
from uuid import uuid4
from .db import uuid
from .domain import TZ, Conflict, Forbidden, Invalid, Missing, day, subject, today, version
from .hassas import KENDI, Kapali, YETKI_YOK, belge_adi, belge_coz
from .personnel import WORKING

KILIT = 8216060
DEGISTI = 'Kayıt siz açtıktan sonra değişti. Liste yenilendi, tekrar deneyin.'
KURUM = 'Tanım ve dönemleri yalnız kurum genelinde İK görev yetkisi olan kişi değiştirebilir (Sistem Ayarları › Görev Yetkileri)'
ISLEM_YOK = 'Görev yetkiniz bu işleme izin vermiyor (Sistem Ayarları › Görev Yetkileri)'
AYLAR = ('Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık')
UST = 100_000_000  # 1.000.000 lira
GECMIS = 183  # kapanmış kayıt ekranda bu kadar gün kalır; silinmez
NET = 715  # prototipteki tahmini net/brüt oranı (binde); resmî hesap değildir


# ---------- Ay, tutar ve doğrulama
def ay_no(d): return d.year * 12 + d.month - 1
def ay_ad(i): return AYLAR[i % 12] + ' ' + str(i // 12)
def donem(i): return '%04d-%02d' % (i // 12, i % 12 + 1)
def donem_no(k): return int(k[:4]) * 12 + int(k[5:]) - 1


def tl(kr):
    s = f'{abs(kr) // 100:,}'.replace(',', '.') + (',%02d' % (abs(kr) % 100) if kr % 100 else '')
    return ('−' if kr < 0 else '') + '₺\u00a0' + s


def yuvarla(pay, payda): return (2 * pay + payda) // (2 * payda)
def kucuk(s): return s.replace('I', 'ı').replace('İ', 'i').lower()


def govde(d, *alanlar):
    if not isinstance(d, dict) or set(d) != set(alanlar) | {'islem'}: raise Invalid('Eksik veya fazla alan')
    return d


def tutar(v, ileti='Tutar için sıfırdan büyük bir değer girin.', ust=UST, ust_ileti=None, sifir=False):
    if type(v) is not int or v < (0 if sifir else 1): raise Invalid(ileti)
    if v > ust: raise Invalid(ust_ileti or 'Tutar en çok ' + tl(ust) + ' olabilir.')
    return v


def tam(v, alt, ust, ileti):
    if type(v) is not int or not alt <= v <= ust: raise Invalid(ileti)
    return v


def metin(v, en, ileti, cok=500):
    if not isinstance(v, str) or any(ord(x) < 32 and x not in '\n\t' for x in v): raise Invalid('Geçersiz metin')
    v = re.sub(r'\s+', ' ', v).strip()
    if len(v) < en: raise Invalid(ileti)
    if len(v) > cok: raise Invalid('Metin en çok %d karakter olabilir.' % cok)
    return v


def secim(v, izinli, ileti='Geçersiz seçim'):
    if not isinstance(v, (str, type(None))) or v not in izinli: raise Invalid(ileti)
    return v


def dogru(v):
    if type(v) is not bool: raise Invalid('Geçersiz seçim')
    return v


def kimlik(v):
    if not isinstance(v, str) or not re.fullmatch(r'[A-Za-z0-9-]{1,40}', v): raise Invalid('Geçersiz kayıt kimliği')
    return v


def tahmini_net(brut): return yuvarla(brut * NET, 1000)


class Defter:
    """Tek veritabanı işlemi. Ekran modülleri SQL yazmaz; tarayıcı testlerindeki sunucu yalnız bu sınıfı bellekte karşılar."""
    def __init__(self, c, hassas, actor):
        self.c, self.h, self.actor, self.bugun = c, hassas, actor, today()
        self._kapsam = self._kisi = None

    # ---- yetki
    def kapsam(self):
        if self._kapsam is None: self._kapsam = self.h.kapsam(self.c, self.actor)
        return self._kapsam

    def izin(self, sub, islem='gor'):
        if islem != 'gor' and sub.casefold() == self.actor.casefold(): return False
        K = self.kapsam()
        if sub in K.get('vekil', ((), None))[0]: K = K['vekil'][1]  # vekil, yetkisini devraldığı kişinin kaydında yalnız kendi yetkisini kullanır
        k, p = K[islem], self.kisiler().get(sub)
        return bool(p) and (k is True or p['birim'] in k or islem == 'gor' and sub in K.get('kisi', ()))

    def kurum(self, islem='yaz'): return self.kapsam()[islem] is True

    def ister(self, sub, islem='yaz', kendi=False):
        """kendi=True: kişi kendi adına talep açabilir (onaylayamaz)."""
        if sub not in self.kisiler(): raise Missing('Personel kaydı bulunamadı')
        if kendi and sub.casefold() == self.actor.casefold():
            if self.kapsam()[islem]: return
            raise Forbidden(ISLEM_YOK)
        if sub.casefold() == self.actor.casefold(): raise Forbidden(KENDI)
        if not self.kapsam()['gor']: raise Forbidden(YETKI_YOK)
        if not self.izin(sub, islem): raise Forbidden(ISLEM_YOK)

    def kurum_ister(self, islem='yaz'):
        if not self.kapsam()['gor']: raise Forbidden(YETKI_YOK)
        if not self.kurum(islem): raise Forbidden(KURUM if islem == 'yaz' else ISLEM_YOK)

    def neden(self):
        """Tutarlar gösterilemiyorsa düz Türkçe nedeni, gösterilebiliyorsa ''."""
        if not self.kapsam()['gor']: return YETKI_YOK
        try: self.h.kasa.anahtarlar()
        except Kapali as e: return str(e)
        return ''

    # ---- kişiler
    def kisiler(self):
        if self._kisi is None:
            self._kisi = {r['subject']: r for r in self.c.execute(
                "SELECT p.subject,concat_ws(' ',p.first_name,p.last_name) AS ad,p.title AS unvan,p.unit_id AS birim,p.start_date AS giris,d.leave_date AS cikis," + WORKING + ' AS calisiyor,p.active '
                "FROM aidexa_people.person p LEFT JOIN aidexa_people.person_detail d ON d.subject=p.subject WHERE p.account_type='staff' ORDER BY p.first_name,p.last_name,p.subject LIMIT 5000", (self.bugun,)).fetchall()}
        return self._kisi

    def ad(self, sub): return self.kisiler().get(sub, {}).get('ad') or 'Eski personel'

    def calisan(self, sub):
        sub = subject(sub)
        if not self.kisiler().get(sub, {}).get('calisiyor'): raise Invalid('Personel seçin.')
        return sub

    # ---- tanımlar (kişisel veri değildir)
    def tanimlar(self, ekran, tur=None):
        return self.c.execute('SELECT tur,id,sira,veri,version FROM aidexa_people.para_tanim WHERE ekran=%s AND (%s::text IS NULL OR tur=%s) ORDER BY tur,sira,id', (ekran, tur, tur)).fetchall()

    def tanim(self, ekran, tur, ident, ver=None, ileti='Tanım bulunamadı'):
        r = self.c.execute('SELECT tur,id,sira,veri,version FROM aidexa_people.para_tanim WHERE ekran=%s AND tur=%s AND id=%s', (ekran, tur, kimlik(ident))).fetchone()
        if not r: raise Missing(ileti)
        if ver is not None and r['version'] != version(ver): raise Conflict(DEGISTI)
        return r

    def tanim_ekle(self, ekran, tur, veri, ident=None):
        ident = ident or uuid4().hex[:12]
        self.c.execute('INSERT INTO aidexa_people.para_tanim(ekran,tur,id,sira,veri) VALUES(%s,%s,%s,(SELECT coalesce(max(sira),0)+1 FROM aidexa_people.para_tanim WHERE ekran=%s AND tur=%s),%s)', (ekran, tur, ident, ekran, tur, json.dumps(veri, ensure_ascii=False)))
        return ident

    def tanim_yaz(self, ekran, r, veri=None, sira=None):
        self.c.execute('UPDATE aidexa_people.para_tanim SET veri=%s,sira=%s,version=version+1,updated_at=clock_timestamp() WHERE ekran=%s AND tur=%s AND id=%s', (json.dumps(r['veri'] if veri is None else veri, ensure_ascii=False), r['sira'] if sira is None else sira, ekran, r['tur'], r['id']))

    def tanim_sil(self, ekran, r): self.c.execute('DELETE FROM aidexa_people.para_tanim WHERE ekran=%s AND tur=%s AND id=%s', (ekran, r['tur'], r['id']))

    def tanim_tasi(self, ekran, tur, ident, yon):
        """Bir satırı komşusuyla yer değiştirir; satır yoksa veya uçtaysa False."""
        L = self.tanimlar(ekran, tur); i = next((n for n, r in enumerate(L) if r['id'] == kimlik(ident)), -1)
        if yon not in (-1, 1) or type(yon) is not int: raise Invalid('Geçersiz işlem')
        if i < 0: raise Missing('Tanım bulunamadı')
        if not 0 <= i + yon < len(L): raise Invalid('Satır daha fazla taşınamaz.')
        L[i], L[i + yon] = L[i + yon], L[i]
        for n, r in enumerate(L, 1):
            if r['sira'] != n: self.tanim_yaz(ekran, r, sira=n)
        return L[i + yon]['veri']

    # ---- kişi kayıtları (şifreli)
    _KOLON = 'id,subject,tur,acik,donem,baslar,anahtar_no,veri,version,created_by,created_at,updated_at'

    def _ac(self, r):
        r = dict(r); r['veri'] = json.loads(self.h.kasa.ac(r.pop('anahtar_no'), r['veri'], 'para_kayit', 'veri:' + str(r['id']), r['subject'])); return r

    def kayitlar(self, *turler, sub=None, donem=None, hepsi=False):
        """Açık kayıtlar ile son altı ayda kapananlar; hepsi=True: bütün geçmiş."""
        return [self._ac(r) for r in self.c.execute(
            'SELECT ' + self._KOLON + ' FROM aidexa_people.para_kayit WHERE tur=ANY(%s) AND (%s::text IS NULL OR subject=%s) AND (%s::text IS NULL OR donem=%s) AND (%s OR acik OR updated_at>=%s) ORDER BY created_at DESC,id LIMIT 20000',
            (list(turler), sub, sub, donem, donem, hepsi, self.bugun - timedelta(days=GECMIS))).fetchall()]

    def kayit(self, ident, ver, *turler):
        r = self.c.execute('SELECT ' + self._KOLON + ' FROM aidexa_people.para_kayit WHERE id=%s AND tur=ANY(%s) FOR UPDATE', (uuid(ident), list(turler))).fetchone()
        if not r: raise Missing('Kayıt bulunamadı')
        if ver is not None and r['version'] != version(ver): raise Conflict(DEGISTI)
        return self._ac(r)

    def ekle(self, tur, sub, veri, donem=None, baslar=None, acik=True, ident=None):
        ident = ident or uuid4(); no, paket = self.h.sifrele(self.c, 'para_kayit', 'veri:' + str(ident), sub, json.dumps(veri, ensure_ascii=False).encode())
        self.c.execute('INSERT INTO aidexa_people.para_kayit(id,subject,tur,acik,donem,baslar,anahtar_no,veri,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)', (ident, sub, tur, acik, donem, baslar, no, paket, self.actor))
        return ident

    def yaz(self, r):
        no, paket = self.h.sifrele(self.c, 'para_kayit', 'veri:' + str(r['id']), r['subject'], json.dumps(r['veri'], ensure_ascii=False).encode())
        r['version'] = self.c.execute('UPDATE aidexa_people.para_kayit SET acik=%s,anahtar_no=%s,veri=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING version', (r['acik'], no, paket, r['id'])).fetchone()['version']

    def sil(self, r): self.c.execute('DELETE FROM aidexa_people.para_kayit WHERE id=%s', (r['id'],))

    # ---- ücret (Personel Kartı'ndaki şifreli alan; ayrı kopyası tutulmaz)
    def ucret(self, sub):
        r = self.c.execute("SELECT alan,anahtar_no,veri FROM aidexa_people.hassas_deger WHERE subject=%s AND alan='ucret_brut'", (sub,)).fetchone()
        return kurus(self.h._deger(r, sub)) if r else None

    def ucretler(self):
        return {r['subject']: kurus(self.h._deger(r, r['subject'])) for r in self.c.execute("SELECT subject,alan,anahtar_no,veri FROM aidexa_people.hassas_deger WHERE alan='ucret_brut'").fetchall()}

    def ibanli(self): return {r['subject'] for r in self.c.execute("SELECT subject FROM aidexa_people.hassas_deger WHERE alan='iban'").fetchall()}

    def ucret_yaz(self, sub, kr): self.h._ucret_yaz(self.c, self.actor, sub, '%d.%02d' % divmod(kr, 100))

    def ucret_gecmisi(self, sub=None):
        """subject -> eskiden yeniye [{tarih,brut,gerekce,kim,id}]. Geçmiş satırı yoksa Personel Kartı'ndaki değer tek satır olarak döner."""
        out = {}
        for r in sorted(self.kayitlar('ucret', sub=sub, hepsi=True), key=lambda r: r['baslar']):
            out.setdefault(r['subject'], []).append({'tarih': r['baslar'], 'brut': r['veri']['brut'], 'gerekce': r['veri']['gerekce'], 'kim': r['created_by'], 'id': r['id']})
        for r in self.c.execute("SELECT subject,alan,anahtar_no,veri,updated_by,updated_at FROM aidexa_people.hassas_deger WHERE alan='ucret_brut' AND (%s::text IS NULL OR subject=%s)", (sub, sub)).fetchall():
            if r['subject'] not in out: out[r['subject']] = [{'tarih': r['updated_at'].astimezone(TZ).date(), 'brut': kurus(self.h._deger(r, r['subject'])), 'gerekce': 'Personel Kartı kaydı', 'kim': r['updated_by'], 'id': None}]
        return out

    # ---- puantaj kaynakları: izin, tatil ve fazla mesai kendi ekranlarının kayıtlarından okunur
    def izinler(self, bas, bit):
        return self.c.execute("SELECT r.subject,r.starts,r.ends,r.kind,t.name AS ad,t.paid FROM aidexa_people.leave_request r JOIN aidexa_people.leave_type t ON t.code=r.kind WHERE r.status IN ('approved','completed') AND r.starts<=%s AND r.ends>=%s ORDER BY r.starts", (bit, bas)).fetchall()

    def mesailer(self, bas, bit): return self.c.execute("SELECT subject,day,sum(minutes)::int AS dakika FROM aidexa_people.overtime_request WHERE status='approved' AND day BETWEEN %s AND %s GROUP BY subject,day", (bas, bit)).fetchall()

    def bekleyenler(self, bas, bit):
        """Dönemi etkileyen, henüz sonuçlanmamış izin, fazla mesai ve düzeltme talepleri: (subject, created_at)."""
        return self.c.execute("SELECT subject,created_at FROM aidexa_people.leave_request WHERE status='pending' AND starts<=%s AND ends>=%s UNION ALL SELECT subject,created_at FROM aidexa_people.overtime_request WHERE status='pending' AND day BETWEEN %s AND %s "
                              "UNION ALL SELECT subject,created_at FROM aidexa_people.attendance_correction WHERE status='pending' AND day BETWEEN %s AND %s", (bit, bas, bas, bit, bas, bit)).fetchall()

    def tatiller(self, bas, bit):
        from datetime import date
        from .calendar_service import CalendarService
        cal = CalendarService(self.h.store); out = set()
        for y in range(bas.year, bit.year + 1):
            for h in cal.snapshot(now=date(y, 1, 1), c=self.c)['holidays']:
                if not h['half_day']: out |= {x for n in range((h['ends'] - h['starts']).days + 1) if bas <= (x := h['starts'] + timedelta(days=n)) <= bit}
        return out

    def vardiyalar(self):
        from .vardiya import oku
        return oku(self.c)

    def akislar(self):
        from .ik_ayar import akislar
        return akislar(self.c)

    def gunler(self, bas, bit): return self.c.execute('SELECT subject,gun,kod,dakika FROM aidexa_people.puantaj_gun WHERE gun BETWEEN %s AND %s', (bas, bit)).fetchall()
    def kod_kullanimi(self, kod): return self.c.execute('SELECT count(*) AS n FROM aidexa_people.puantaj_gun WHERE kod=%s', (kod,)).fetchone()['n']

    def gun_yaz(self, sub, gun, kod, dakika):
        if kod is None: return self.c.execute('DELETE FROM aidexa_people.puantaj_gun WHERE subject=%s AND gun=%s', (sub, gun))
        self.c.execute('INSERT INTO aidexa_people.puantaj_gun(subject,gun,kod,dakika,actor) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(subject,gun) DO UPDATE SET kod=EXCLUDED.kod,dakika=EXCLUDED.dakika,actor=EXCLUDED.actor,updated_at=clock_timestamp()', (sub, gun, kod, dakika, self.actor))

    def onaylar(self, k): return {r['subject']: r['created_at'] for r in self.c.execute('SELECT subject,created_at FROM aidexa_people.puantaj_onay WHERE donem=%s', (k,)).fetchall()}

    def onay_yaz(self, k, sub, ver=True):
        self.c.execute('DELETE FROM aidexa_people.puantaj_onay WHERE donem=%s AND subject=%s', (k, sub))
        if ver: self.c.execute('INSERT INTO aidexa_people.puantaj_onay(subject,donem,actor) VALUES(%s,%s,%s)', (sub, k, self.actor))

    # ---- belge (fiş ve ek): Personel Kartı belgeleriyle aynı şifreli tablo, ayrı tür
    def belge_ekle(self, sub, tur, d):
        if not isinstance(d, dict) or set(d) != {'ad', 'icerik'}: raise Invalid('Dosya okunamadı')
        ident = uuid4(); bicim, veri = belge_coz(d['icerik']); ad = belge_adi(d['ad'], bicim)
        no, paket = self.h.sifrele(self.c, 'hassas_belge', 'veri:' + str(ident), sub, veri); no2, ad_paket = self.h.sifrele(self.c, 'hassas_belge', 'ad:' + str(ident), sub, ad.encode())
        if no != no2: raise Kapali('Hassas bilgiler kapalı: anahtar dosyası işlem sırasında değişti')
        self.c.execute('INSERT INTO aidexa_people.hassas_belge(id,subject,tur,bicim,boyut,anahtar_no,ad,veri,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)', (ident, sub, tur, bicim, len(veri), no, ad_paket, paket, self.actor))
        self.denetim(sub, 'hassas.belge_ekle:' + tur)
        return {'id': str(ident), 'ad': ad, 'bicim': bicim}

    def belge(self, sub, tur, ident):
        r = self.c.execute('SELECT bicim,anahtar_no,ad,veri FROM aidexa_people.hassas_belge WHERE id=%s AND subject=%s AND tur=%s', (uuid(ident), sub, tur)).fetchone()
        if not r: raise Missing('Belge bulunamadı')
        ac = lambda k: self.h.kasa.ac(r['anahtar_no'], r[k], 'hassas_belge', k + ':' + str(ident), sub)
        return ac('ad').decode(), r['bicim'], ac('veri')

    # ---- izler
    def goruldu(self, subs, alan, kayit=None):
        subs = sorted(set(subs))
        if subs: self.c.execute('INSERT INTO aidexa_people.hassas_goruntuleme(actor,subject,alan,kayit) SELECT %s,s,%s,%s FROM unnest(%s::text[]) s', (self.actor, alan, kayit, subs))

    def denetim(self, hedef, islem): self.h.store.audit(self.c, self.actor, hedef, islem)

    def log(self, ekran, islem, sub=None, kod=''):
        self.c.execute('INSERT INTO aidexa_people.para_log(ekran,actor,subject,islem) VALUES(%s,%s,%s,%s)', (ekran, self.actor, sub, islem[:300]))
        self.denetim(sub or ekran, 'para.' + ekran + (':' + kod if kod else ''))

    def loglar(self, ekran, n=12):
        """Ekranın değişiklik listesi; kapsam dışındaki kişinin satırı dönmez."""
        L = self.c.execute('SELECT actor,subject,islem,created_at AS at FROM aidexa_people.para_log WHERE ekran=%s ORDER BY id DESC LIMIT 200', (ekran,)).fetchall()
        return [dict(r, kisi=self.ad(r['subject']) if r['subject'] else None, kim=self.ad(r['actor'])) for r in L if not r['subject'] or self.izin(r['subject'])][:n]

    # ---- bütçe (kişisel veri değildir)
    def planlar(self): return {r['yil']: r for r in self.c.execute('SELECT yil,durum,veri,version FROM aidexa_people.butce_plan').fetchall()}

    def plan_yaz(self, yil, durum, veri):
        self.c.execute('INSERT INTO aidexa_people.butce_plan(yil,durum,veri) VALUES(%s,%s,%s) ON CONFLICT(yil) DO UPDATE SET durum=EXCLUDED.durum,veri=EXCLUDED.veri,version=aidexa_people.butce_plan.version+1,updated_at=clock_timestamp()', (yil, durum, json.dumps(veri, ensure_ascii=False)))

    def revizyonlar(self): return self.c.execute('SELECT yil,sira,durum,veri,version,created_by,created_at FROM aidexa_people.butce_revizyon ORDER BY created_at DESC,sira DESC LIMIT 2000').fetchall()

    def revizyon_yaz(self, r):
        """version None: yeni kayıt."""
        if r['version'] is None: self.c.execute('INSERT INTO aidexa_people.butce_revizyon(yil,sira,veri,created_by) VALUES(%s,%s,%s,%s)', (r['yil'], r['sira'], json.dumps(r['veri'], ensure_ascii=False), self.actor))
        else: self.c.execute('UPDATE aidexa_people.butce_revizyon SET durum=%s,veri=%s,version=version+1 WHERE yil=%s AND sira=%s', (r['durum'], json.dumps(r['veri'], ensure_ascii=False), r['yil'], r['sira']))

    def birimler(self): return self.c.execute('SELECT u.id,u.name AS ad,u.parent_id AS ust,u.manager_subject AS amir,t.name AS tur FROM aidexa_people.units u LEFT JOIN aidexa_people.unit_types t ON t.id=u.unit_type_id WHERE u.active ORDER BY u.sort_order,u.name').fetchall()
    def acik_kadro(self): return {r['unit_id']: r['n'] for r in self.c.execute("SELECT unit_id,sum(quantity)::int AS n FROM aidexa_people.position_request WHERE status='open' GROUP BY unit_id").fetchall()}

    # ---- bordro dönemi
    def son_bordro(self):
        """Bordrosu hazırlanan son ay (ay_no) veya None."""
        L = [donem_no(r['id']) for r in self.tanimlar('bordro', 'donem') if r['veri']['adim'] >= 4]
        return max(L) if L else None

    def bu_ay(self):
        """Sıradaki kesinti ayı: bu ayın bordrosu hazırlandıysa bir sonraki ay."""
        n, s = ay_no(self.bugun), self.son_bordro()
        return max(n, s + 1) if s is not None else n


def kurus(s): a, _, b = str(s).partition('.'); return int(a) * 100 + int((b + '00')[:2])


class Para:
    def __init__(self, store, hassas): self.store, self.hassas = store, hassas

    @contextmanager
    def ac(self, actor, yaz=True):
        """Yazmalar tek sıraya girer: plan, talep, bütçe ve bordro birbirinin tutarına bakar."""
        with self.store.tx() as c:
            if yaz: c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,))
            self.hassas.ucret_vadesi(c)
            yield Defter(c, self.hassas, actor)
