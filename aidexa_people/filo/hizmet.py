"""EXA-144: Araç ve Filo işlemleri. Bütün yazmalar tek kapıdan (islem) geçer: yetki, kural, kayıt ve geçmiş aynı veritabanı işlemindedir.

İstek numarası (istek) aynı düğmeye iki kez basılmasını ya da bağlantı kopunca yeniden gönderilmesini zararsız kılar: ikinci istek ilk yanıtı alır.
"""
import json
from uuid import uuid4

from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb

from ..db import uuid, vekaleten
from ..domain import Conflict, Forbidden, Invalid, Missing, boolean, shape, subject, text, today, version
from ..hassas import Kapali, belge_adi, belge_coz
from ..hr_records import ARAC_KONU, DEPODA, KILIT as ZIMMET_KILIDI, ZIMMETTE
from ..isg_yonetim import yetki
from ..yetki_kapi import KURUM
from . import kurallar as K
from .aktarim import TUR as AKTARIM, Aktarim
from .veri import ADLI, S, ayar, baskasinin, bul, goruntu, surucu, tek, yakit_araclari

KILIT = 8216144
YETKISIZ = 'Araç ve Filo modülüne erişim yetkiniz yok'


class _Geri(Exception):
    """Önizleme bitti: veritabanı işlemi geri alınır."""


class Kim:
    """İsteği yapan. filo: bütün araçları yönetir; onayci: servis onaylar; surucu: yalnız kendi aracı ve işleri."""
    def __init__(self, sub, filo=False, onayci=False, surucu=False, neden='', izin=None, eposta_acik=False): self.sub, self.filo, self.onayci, self.surucu, self.neden, self.izin, self.eposta_acik = sub, filo, onayci, surucu, neden, izin, eposta_acik


def yetki_coz(roller, k):
    """Rol kaydından (filo mu, onaycı mı, neden, izin). Erişimi yoksa None: kişi sürücü olarak denenir."""
    if 'access-' + K.UYGULAMA not in roller: return None
    yazar, neden, kapsam, z = yetki(roller, k, K.UYGULAMA)
    if kapsam is not None: raise Forbidden(KURUM)
    if k is None or 'portal-admin' in roller: return True, True, '', z
    def duzey(ekran): return max((d.get(f'app/{K.UYGULAMA}/{ekran}', 0) for d, kisi, tur in k.satir if tur == 'tam' and kisi is None), default=0)
    filo = yazar and duzey('arac-kayitlari') >= 2
    return filo, duzey('bakim') >= 3, neden, z


class Dosyalar:
    def __init__(self, hassas): self.hassas = hassas
    def kapali(self):
        try: self.hassas.kasa.anahtarlar(); return ''
        except Kapali: return 'Dosya ekleme şu anda kapalı: sunucuda şifreleme anahtarı hazır değil.'
    def ad(self, f):
        try: return self.hassas.kasa.ac(f['ad_anahtar_no'], f['ad'], 'filo_dosya', 'ad:' + str(f['id']), 'filo').decode()
        except Kapali: return 'Adı okunamayan dosya'
    def veri(self, f): return self.hassas.kasa.ac(f['anahtar_no'], f['veri'], 'filo_dosya', 'veri:' + str(f['id']), 'filo')
    def sifrele(self, c, alan, b): return self.hassas.sifrele(c, 'filo_dosya', alan, 'filo', b)


class Filo:
    def __init__(self, store, hassas, hr, eposta_acik=False): self.store, self.dosya, self.hr, self.eposta_acik = store, Dosyalar(hassas), hr, eposta_acik

    # ---- giriş
    def _kim(self, c, sub, roller, k):
        r = yetki_coz(roller, k)
        if r is None:
            if not surucu(c, sub): raise Forbidden(YETKISIZ)
            return Kim(sub, surucu=True, eposta_acik=self.eposta_acik)
        filo, onayci, neden, z = r
        return Kim(sub, filo, onayci or (not neden and sub in ayar(c)['onaycilar']), False, neden, z, self.eposta_acik)

    def erisim(self, sub, roller, k):
        """Sayfayı açabilir mi (portal sayfa kapısı kullanır)."""
        try:
            with self.store.tx() as c: self._kim(c, sub, roller, k); return True
        except Forbidden: return False

    def oku(self, sub, roller, k):
        with self.store.tx() as c: return goruntu(c, self._kim(c, sub, roller, k), self.dosya)

    def islem(self, sub, roller, k, d):
        shape(d, ('istek', 'islem', 'veri')); istek = uuid(d['istek']); ad = d['islem']
        if not isinstance(ad, str) or ad not in ISLEMLER: raise Invalid('Geçersiz işlem')
        kural, alanlar = ISLEMLER[ad]; shape(d['veri'], alanlar)
        try:
            with self.store.tx() as c:
                c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,)); kim = self._kim(c, sub, roller, k)
                eski = tek(c, f'SELECT islem,yanit,kim FROM {S}filo_gecmis WHERE istek=%s', istek)
                if eski:
                    if eski['kim'] != sub or eski['islem'] != ad: raise Conflict('Bu istek numarası kullanılmış')
                    return eski['yanit']
                if kim.neden and not (kural == 'herkes' and surucu(c, sub)): raise Forbidden(kim.neden)  # salt okunur rol, kişinin kendi sürücü işini engellemez
                if (kural == 'filo' and not kim.filo) or (kural == 'onay' and not kim.onayci) or (kural == 'yonetim' and not (kim.filo or kim.onayci)): raise Forbidden('Bu işlem için yetkiniz yok')
                if kim.izin is not None and kim.izin.kaynak: vekaleten.set({'kisiler': kim.izin.vekaleten(None), 'n': 0})
                hedef, yanit = getattr(self, '_' + ad)(c, kim, d['veri'])
                c.execute(f'INSERT INTO {S}filo_gecmis(istek,islem,veri,yanit,kim) VALUES(%s,%s,%s,%s,%s)', (istek, ad, Jsonb(d['veri']), Jsonb(yanit), sub)); self.store.audit(c, sub, 'filo:' + hedef, 'filo.' + ad)
                return yanit
        except UniqueViolation as e: raise Conflict(TEKIL.get(e.diag.constraint_name, 'Bu kayıt zaten var; ekran yenilendi')) from None

    def aktar(self, sub, roller, k, d):
        """Excel satırları. onizle: aynı yoldan geçer, sonunda her şey geri alınır."""
        shape(d, ('istek', 'tur', 'onizle', 'satirlar')); istek = uuid(d['istek']); tur = K.secim(d['tur'], AKTARIM, 'Aktarım türü'); onizle = boolean(d['onizle']); sonuc = None
        try:
            with self.store.tx() as c:
                c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,)); kim = self._kim(c, sub, roller, k); eski = tek(c, f'SELECT islem,yanit,kim FROM {S}filo_gecmis WHERE istek=%s', istek)
                if eski:
                    if eski['kim'] != sub or eski['islem'] != 'aktar': raise Conflict('Bu istek numarası kullanılmış')
                    return eski['yanit']
                if kim.neden: raise Forbidden(kim.neden)
                if not kim.filo: raise Forbidden('Bu işlem için yetkiniz yok')
                if kim.izin is not None and kim.izin.kaynak: vekaleten.set({'kisiler': kim.izin.vekaleten(None), 'n': 0})
                hata = Aktarim(self, c, kim).yap(tur, d['satirlar'], TEKIL); sonuc = {'kaydedilen': len(d['satirlar']) - len(hata), 'hatalar': hata}
                if onizle: raise _Geri
                c.execute(f'INSERT INTO {S}filo_gecmis(istek,islem,veri,yanit,kim) VALUES(%s,%s,%s,%s,%s)', (istek, 'aktar', Jsonb({'tur': tur, 'satir': len(d['satirlar'])}), Jsonb(sonuc), sub)); self.store.audit(c, sub, 'filo:' + tur, 'filo.aktar')
        except _Geri: pass
        return sonuc

    # ---- ortak yardımcılar
    def _satir(self, c, tablo, ident, ad, surum=None):
        r = tek(c, f'SELECT * FROM {S}{tablo} WHERE id=%s FOR UPDATE', K.kimlik(ident))
        if not r: raise Missing(ad + ' bulunamadı')
        if surum is not None and r['version'] != version(surum): raise Conflict('Bu kayıt başka biri tarafından değiştirildi; ekran yenilendi')
        return r

    def _arac(self, c, ident, kim=None, aktif=True):
        a = self._satir(c, 'filo_arac', ident, 'Araç')
        if aktif and not a['aktif']: raise Conflict('Araç pasif; işlem yapılamaz')
        if kim and not kim.filo and not self._benim(c, kim, a['id']): raise Forbidden('Bu araç üzerinize kayıtlı değil')
        return a

    @staticmethod
    def _benim(c, kim, arac): return tek(c, f'SELECT 1 FROM {S}filo_zimmet WHERE arac=%s AND kisi=%s AND iade IS NULL', arac, kim.sub) is not None

    @staticmethod
    def _kisi(c, v, yetkili=False):
        r = tek(c, f"""SELECT p.subject,{ADLI} AS ad,COALESCE(s.status,'pasif') AS durum,COALESCE(d.work_email,'')<>'' AS eposta FROM {S}person p LEFT JOIN {S}vehicle_authority_status s ON s.subject=p.subject LEFT JOIN {S}person_detail d ON d.subject=p.subject
          WHERE p.subject=%s AND p.active AND p.account_type='staff'""", subject(v))
        if not r: raise Invalid('Seçilen kişi çalışan personel kaydında yok')
        if yetkili and r['durum'] == 'pasif': raise Conflict(r['ad'] + ' için sürücü yetkisi pasif. Ehliyet, SRC ve psikoteknik İnsan Kaynakları\'nda güncellenmeli')
        return r

    @staticmethod
    def _guncelle(c, tablo, ident, kim, /, **alan):
        c.execute(f'UPDATE {S}{tablo} SET ' + ','.join(x + '=%s' for x in alan) + ',version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (*alan.values(), kim.sub, ident))

    @staticmethod
    def _ekle(c, tablo, /, **alan): return tek(c, f'INSERT INTO {S}{tablo}(' + ','.join(alan) + ') VALUES(' + ','.join(['%s'] * len(alan)) + ') RETURNING id', *alan.values())['id']

    @staticmethod
    def _no(c, tablo, on): return '%s-%04d' % (on, tek(c, f'SELECT COALESCE(max(substr(no,5)::bigint),0)+1 AS n FROM {S}{tablo}')['n'])

    @staticmethod
    def _tanim(c, liste, ad, eski=None):
        if not isinstance(ad, str) or (ad != eski and not tek(c, f'SELECT 1 FROM {S}filo_tanim WHERE liste=%s AND ad=%s AND aktif', liste, ad)): raise Invalid(K.LISTE[liste] + ' listesinden seçin')
        return ad

    def _km(self, c, a, km, tarih, kaynak, kim, kayit=None):
        """Yeni okuma: aracın kilometresi geriye gitmez."""
        km = K.km(km)
        if km < a['km']: raise Invalid(f"Kilometre {K.bin_(a['km'])} değerinden küçük olamaz")
        if not kim.filo and km - a['km'] > K.KM_SICRAMA: raise Invalid(f"Kilometre, son kayıttan ({K.bin_(a['km'])}) çok büyük. Göstergeyi yeniden okuyun; doğruysa filo sorumlusu girmeli")
        a['km'] = km; i = self._ekle(c, 'filo_km', arac=a['id'], tarih=tarih, km=km, kaynak=kaynak, kayit=kayit, kim=kim.sub)
        c.execute(f'UPDATE {S}filo_arac SET km=%s,updated_at=clock_timestamp() WHERE id=%s', (km, a['id'])); return i

    def _km_gecmis(self, c, a, km, tarih, kaynak, kim, kayit):
        """Aktarılan eski okuma: o günden önceki okumalardan küçük, sonrakilerden büyük olamaz. Aracın kilometresi yalnız daha büyükse değişir."""
        r = tek(c, f'SELECT max(km) FILTER(WHERE tarih<%s) AS once,min(km) FILTER(WHERE tarih>%s) AS sonra FROM {S}filo_km WHERE arac=%s AND NOT iptal', tarih, tarih, a['id'])
        if r['once'] is not None and km < r['once']: raise Invalid(f"Kilometre, daha eski bir kayıttan ({K.bin_(r['once'])}) küçük")
        if r['sonra'] is not None and km > r['sonra']: raise Invalid(f"Kilometre, daha yeni bir kayıttan ({K.bin_(r['sonra'])}) büyük")
        self._ekle(c, 'filo_km', arac=a['id'], tarih=tarih, km=km, kaynak=kaynak, kayit=kayit, kim=kim.sub); c.execute(f'UPDATE {S}filo_arac SET km=GREATEST(km,%s) WHERE id=%s', (km, a['id']))

    def _km_geri(self, c, arac, kaynaklar, kayit):
        c.execute(f'UPDATE {S}filo_km SET iptal=true WHERE arac=%s AND kaynak=ANY(%s) AND kayit=%s', (arac, list(kaynaklar), kayit))
        c.execute(f'UPDATE {S}filo_arac a SET km=(SELECT max(km) FROM {S}filo_km k WHERE k.arac=a.id AND NOT k.iptal) WHERE id=%s', (arac,))

    def _servis_acik(self, c, arac): return tek(c, f"SELECT * FROM {S}filo_servis WHERE arac=%s AND durum IN ('Açıldı','Onaylandı','Serviste')", arac)
    def _gorevde(self, c, arac):
        if tek(c, f'SELECT 1 FROM {S}filo_gorev WHERE arac=%s AND bit IS NULL AND NOT iptal', arac): raise Conflict('Araç şu anda görevde. Önce görev formu bitirilmeli')
    @staticmethod
    def _ilk_km(c, a, tarih, ad='Tarih'):
        """Kilometre sırası tarih sırasıyla çelişmesin: okuma, aracın son okumasından önceki bir güne yazılamaz. İlk kayıt sayılmaz: araç eklendikten sonra eski kayıtlar da girilir."""
        r = tek(c, f"SELECT max(tarih) AS t FROM {S}filo_km WHERE arac=%s AND NOT iptal AND kaynak<>'ilk'", a['id'])
        if r['t'] and tarih < r['t']: raise Invalid(f"{ad}, aracın son kilometre kaydından ({K.tr(r['t'])}) önce olamaz")

    def _bildir(self, c, kisiler, anahtar, metin, adres, tarih=None):
        for s in {*kisiler} - {None}: c.execute(f"INSERT INTO {S}filo_bildirim(kisi,anahtar,metin,adres,tarih) SELECT subject,%s,%s,%s,%s FROM {S}person WHERE subject=%s AND active ON CONFLICT DO NOTHING", (anahtar, metin[:500], adres, tarih, s))

    # ---- araç
    def _aracYaz(self, c, kim, d):
        yeni = d['id'] is None; a = None if yeni else self._satir(c, 'filo_arac', d['id'], 'Araç', d['s'])
        sahip = K.secim(d['sahip'], K.SAHIP, 'Aracın sahibi'); sahip_ad = text(d['sahipAd'], 160, False)
        if sahip == 'Dernek malı': sahip_ad = ''
        elif not sahip_ad: raise Invalid('Aracın sahibini yazın')
        birim = None if not d['birim'] else uuid(d['birim'])
        if birim and not tek(c, f'SELECT 1 FROM {S}units WHERE id=%s', birim): raise Invalid('Birim bulunamadı')
        y = dict(plaka=K.plaka(d['plaka']), ad=text(d['ad'], 120), tip=self._tanim(c, 'arac', d['tip'], a and a['tip']), yil=K.tam(d['yil'], 1950, today().year + 1, 'Model yılı'), yakit=self._tanim(c, 'yakit', d['yakit'], a and a['yakit']), birim=birim,
                 sasi=K.sasi(d['sasi']), motor=text(d['motor'], 40, False), tescil=K.gun(d['tescil']) if d['tescil'] else None, sahip=sahip, sahip_ad=sahip_ad, demirbas_no=text(d['dn'], 40, False), aciklama=K.uzun(d['not'], 1000))
        if a:
            aktif = boolean(d['aktif'])
            if a['aktif'] and not aktif:
                self._gorevde(c, a['id'])
                if tek(c, f'SELECT 1 FROM {S}filo_zimmet WHERE arac=%s AND iade IS NULL', a['id']) or self._servis_acik(c, a['id']): raise Conflict('Araç birinde ya da açık servis kaydı varken pasife alınamaz')
                if self._demirbas_say(c, a['id']): raise Conflict('Araçta zimmetli demirbaş var. Önce iade alın veya başka araca aktarın')
            self._guncelle(c, 'filo_arac', a['id'], kim, **y, aktif=aktif); return str(a['id']), {'ileti': 'Araç güncellendi.'}
        i = self._ekle(c, 'filo_arac', **y, km=K.km(d['km']), updated_by=kim.sub); self._ekle(c, 'filo_km', arac=i, tarih=today(), km=d['km'], kaynak='ilk', kim=kim.sub)
        for alan, tur in (('muayene', 'Muayene'), ('sigorta', 'Trafik sigortası'), ('bakim', 'Yıllık bakım')):
            if d[alan]: self._ekle(c, 'filo_tarih', arac=i, tur=tur, bitis=K.ileri(d[alan]), updated_by=kim.sub)
        return str(i), {'ileti': 'Araç eklendi.', 'git': 'arac-%d' % i}

    def _kmYaz(self, c, kim, d):
        a = self._arac(c, d['v'], kim); t = K.gun(d['tarih']); self._ilk_km(c, a, t); i = self._km(c, a, d['km'], t, 'elle', kim); c.execute(f'UPDATE {S}filo_km SET kayit=id WHERE id=%s', (i,)); return str(a['id']), {'ileti': 'Kilometre kaydedildi.'}

    # ---- tarihler
    def _tarihEkle(self, c, kim, d):
        a = self._arac(c, d['v']); tur = K.secim(d['tur'], K.TAKIP, 'Konu'); pol, sir = text(d['pol'], 60, False), text(d['sir'], 160, False)
        if tek(c, f'SELECT 1 FROM {S}filo_tarih WHERE arac=%s AND tur=%s', a['id'], tur): raise Conflict(f'Bu araçta {K.kucuk(tur)} zaten takip ediliyor. Listedeki "Yenile" ile güncelleyin')
        if tur not in K.POLICELI: pol = sir = ''
        elif not pol or not sir: raise Invalid('Poliçe veya sözleşme numarasını ve şirketi yazın')
        self._ekle(c, 'filo_tarih', arac=a['id'], tur=tur, bitis=K.ileri(d['bitis']), km=K.tam(d['km'], 1, 9999999, 'Bakım kilometresi') if tur == 'Yıllık bakım' and d['km'] else None, police=pol, sirket=sir, updated_by=kim.sub)
        return str(a['id']), {'ileti': tur + ' takibe alındı.'}

    def _tarihYenile(self, c, kim, d):
        b = self._satir(c, 'filo_tarih', d['id'], 'Tarih', d['s']); bitis = K.ileri(d['bitis']); pol, sir = text(d['pol'], 60, False), text(d['sir'], 160, False); km = None
        if bitis <= today(): raise Invalid('Yeni tarih bugünden sonra olmalı')
        if b['tur'] in K.POLICELI:
            if not pol or not sir: raise Invalid('Poliçe veya sözleşme numarasını ve şirketi yazın')
            if b['police'] and K.kucuk(b['police']) == K.kucuk(pol): raise Invalid('Bu, eski poliçenin numarası. Yeni numarayı yazın')
        else: pol = sir = ''
        if b['tur'] == 'Yıllık bakım' and d['km']:
            km = K.tam(d['km'], 1, 9999999, 'Bakım kilometresi')
            if km <= self._arac(c, b['arac'], aktif=False)['km']: raise Invalid('Bakım kilometresi aracın kilometresinden büyük olmalı')
        self._guncelle(c, 'filo_tarih', b['id'], kim, bitis=bitis, km=km, police=pol, sirket=sir, yapildi=None); tutar = K.para(d['tutar'] or 0, sifir=True)
        no = self._islemEkle(c, kim, b['arac'], today(), b['tur'] + ' yenilendi', f'Yeni son tarih {bitis:%d.%m.%Y}' + (f', {sir}, no {pol}' if pol else ''))
        if tutar: self._ekle(c, 'filo_gider', arac=b['arac'], tur='Muayene ve ölçüm' if b['tur'] in K.OLCUMLU else 'Sigorta' if b['tur'] in ('Trafik sigortası', 'Kasko') else 'Diğer', tarih=today(), tutar=tutar, aciklama=b['tur'], kim=kim.sub)
        return str(b['arac']), {'ileti': b['tur'] + ' tarihi yenilendi.', 'dosya': {'v': b['arac'], 'bag': no}}

    def _sorumluAta(self, c, kim, d):
        b = self._satir(c, 'filo_tarih', d['id'], 'Tarih', d['s'])
        if not d['kisi']: self._guncelle(c, 'filo_tarih', b['id'], kim, sorumlu=None, sorumlu_not='', yapildi=None); return str(b['arac']), {'ileti': 'Sorumlu kaldırıldı.'}
        p = self._kisi(c, d['kisi']); n = K.uzun(d['not'], 500, ad='Not'); a = self._arac(c, b['arac'], aktif=False)
        self._guncelle(c, 'filo_tarih', b['id'], kim, sorumlu=p['subject'], sorumlu_not=n, yapildi=None)
        self._bildir(c, [p['subject']], f"a{b['id']}-{b['version'] + 1}", f"{a['plaka']} aracının {K.kucuk(b['tur'])} işi size verildi. Son tarih {K.tr(b['bitis'])}." + (f' Not: {n}' if n else ''), '/filo#takvim', b['bitis'])
        return str(b['arac']), {'ileti': p['ad'] + ' sorumlu atandı, paneline bildirim gitti.' + ('' if p['eposta'] else ' İnsan Kaynakları\'nda e-posta adresi yok; e-posta yalnız filo sorumlusuna gider.')}

    def _sorumluYapti(self, c, kim, d):
        b = self._satir(c, 'filo_tarih', d['id'], 'Tarih')
        if b['sorumlu'] != kim.sub: raise Forbidden('Bu iş size verilmemiş')
        if not b['yapildi']:
            self._guncelle(c, 'filo_tarih', b['id'], kim, yapildi=today()); a = self._arac(c, b['arac'], aktif=False)
            self._bildir(c, ayar(c)['sorumlular'], f"p{b['id']}-{b['version'] + 1}", f"{a['plaka']} aracının {K.kucuk(b['tur'])} işi yapıldı olarak bildirildi. Tarihi yenileyin.", '/filo#takvim', b['bitis'])
        return str(b['arac']), {'ileti': 'Filo sorumlusuna bildirildi. Tarih yenilenince hatırlatma kapanır.'}

    # ---- yakıt, gider, ceza, iptal
    def _yakit(self, c, kim, d, gecmis=False):
        a = self._arac(c, d['v']); t = K.gun(d['tarih'] or today().isoformat())
        if not kim.filo and a['id'] not in yakit_araclari(c, kim.sub): raise Forbidden('Bu araç üzerinize kayıtlı değil')
        gecmis or self._ilk_km(c, a, t); lt, tutar = K.para(d['lt'], 'Litre'), K.para(d['tutar']); K.km(d['km'])
        if lt > 9999: raise Invalid('Litre geçersiz')
        i = self._ekle(c, 'filo_yakit', arac=a['id'], tarih=t, km=d['km'], litre=lt, cins=self._tanim(c, 'cins', d['cins']), tutar=tutar, dolu=boolean(d['dolu']), istasyon=text(d['ist'], 120, False), kim=kim.sub); (self._km_gecmis if gecmis else self._km)(c, a, d['km'], t, 'yakit', kim, i); return str(a['id']), {'ileti': 'Yakıt fişi kaydedildi.', 'dosya': {'v': a['id'], 'bag': 'YKT-%d' % i}}

    def _gider(self, c, kim, d):
        a = self._arac(c, d['v'], kim); i = self._ekle(c, 'filo_gider', arac=a['id'], tur=self._tanim(c, 'gider', d['tur']), tarih=K.gun(d['tarih']), tutar=K.para(d['tutar']), aciklama=text(d['not'], 500, False), kim=kim.sub); return str(a['id']), {'ileti': 'Gider kaydedildi.', 'dosya': {'v': a['id'], 'bag': 'GDR-%d' % i}}

    def _kullanan(self, c, arac, z):
        D = c.execute(f'SELECT * FROM {S}filo_gorev WHERE arac=%s AND NOT iptal', (arac,)).fetchall(); Z = c.execute(f'SELECT * FROM {S}filo_zimmet WHERE arac=%s', (arac,)).fetchall(); return bul(D, Z, arac, z)[0]

    def _islemEkle(self, c, kim, arac, tarih, baslik, aciklama):
        no = self._no(c, 'filo_islem', 'ISL'); self._ekle(c, 'filo_islem', no=no, arac=arac, tarih=tarih, baslik=baslik, aciklama=aciklama, kim=kim.sub); return no

    def _islemYaz(self, c, kim, d):
        a = self._arac(c, d['v'], kim); no = self._islemEkle(c, kim, a['id'], K.gun(d['tarih']), text(d['b'], 160), K.uzun(d['ac'], 2000)); return no, {'ileti': 'İşlem kaydedildi.', 'dosya': {'v': a['id'], 'bag': no}}

    def _cezaYaz(self, c, kim, d):
        a = self._arac(c, d['v'], aktif=False); z = K.zaman(d['tarih'], d['saat']); no = text(d['no'], 60)
        if tek(c, f'SELECT 1 FROM {S}filo_ceza WHERE lower(tutanak_no)=lower(%s) AND NOT iptal', no): raise Conflict('Bu tutanak numarası zaten kayıtlı')
        self._ekle(c, 'filo_ceza', arac=a['id'], zaman=z, yer=text(d['yer'], 200, False), ihlal=text(d['ihlal'], 200), tutar=K.para(d['tutar']), tutanak_no=no, odeme=K.secim(d['odeme'], ('Ödenecek', 'Ödendi'), 'Ödeme'), kim=kim.sub); s = self._kullanan(c, a['id'], z)
        return str(a['id']), {'ileti': 'Ceza kaydedildi. Kullanan: ' + (tek(c, f'SELECT {ADLI} AS ad FROM {S}person p WHERE subject=%s', s)['ad'] if s else 'bulunamadı') + '.', 'dosya': {'v': a['id'], 'bag': no}}

    def _cezaOde(self, c, kim, d):
        x = self._satir(c, 'filo_ceza', d['id'], 'Ceza')
        if x['iptal']: raise Conflict('İptal edilmiş kayıt değişmez')
        c.execute(f"UPDATE {S}filo_ceza SET odeme='Ödendi' WHERE id=%s", (x['id'],)); return str(x['arac']), {'ileti': x['tutanak_no'] + ' ödendi olarak kaydedildi.'}

    def _kayitIptal(self, c, kim, d):
        T = {'y': ('yakit', 'Yakıt', ('yakit',)), 'g': ('gider', 'Gider', ()), 'c': ('ceza', 'Trafik cezası', ()), 'd': ('gorev', 'Araç görev formu', ('gorev_bas', 'gorev_bit')), 'k': ('km', 'Kilometre', ('elle',)), 'is': ('islem', 'İşlem', ())}
        if not isinstance(d['k'], str) or d['k'] not in T: raise Invalid('Geçersiz kayıt türü')
        tablo, ad, kaynak = T[d['k']]; neden = K.uzun(d['neden'], 500, True, 'İptal nedeni'); x = self._satir(c, 'filo_' + tablo, d['id'], 'Kayıt')
        if x['iptal']: raise Conflict('Bu kayıt zaten iptal edilmiş')
        if tablo == 'km' and x['kaynak'] != 'elle': raise Conflict('Bu kilometre başka bir kayıttan geldi; o kaydı iptal edin')
        if tablo == 'yakit': ozet = f"{x['litre'].normalize():f} litre".replace('.', ',') + f", {K.bin_(x['km'])} km"
        elif tablo == 'gider': ozet = x['tur'] + (', ' + x['aciklama'] if x['aciklama'] else '')
        elif tablo == 'ceza': ozet = x['tutanak_no'] + ', ' + x['ihlal']
        elif tablo == 'islem': ozet = x['no'] + ', ' + x['baslik']
        elif tablo == 'km': ozet = K.bin_(x['km']) + ' km'
        else: ozet = x['no'] + ', ' + tek(c, f'SELECT {ADLI} AS ad FROM {S}person p WHERE subject=%s', x['kisi'])['ad'] + ', ' + x['amac']
        self._ekle(c, 'filo_iptal', tablo=tablo, kayit=x['id'], arac=x['arac'], ozet=ozet[:500], tarih=x['zaman'].date() if tablo == 'ceza' else x['bas'].date() if tablo == 'gorev' else x['tarih'], tutar=x.get('tutar') or 0, neden=neden, kim=kim.sub)
        c.execute(f'UPDATE {S}filo_{tablo} SET iptal=true WHERE id=%s', (x['id'],))
        if kaynak: self._km_geri(c, x['arac'], kaynak, x['id'])
        return str(x['arac']), {'ileti': ad + ' kaydı iptal edildi.'}

    # ---- görev formu
    def _gorevBasla(self, c, kim, d):
        self._kisi(c, kim.sub, yetkili=True); a = self._arac(c, d['v']); z = K.zaman_ya_simdi(d['tarih'], d['saat'])
        if tek(c, f'SELECT 1 FROM {S}filo_gorev WHERE kisi=%s AND bit IS NULL AND NOT iptal', kim.sub): raise Conflict('Açık bir göreviniz var. Önce onu bitirin')
        s = self._servis_acik(c, a['id'])
        if s and s['durum'] == 'Serviste': raise Conflict('Araç serviste')
        self._gorevde(c, a['id']); self._ilk_km(c, a, z.date()); r = tek(c, f'SELECT max(bit) AS b FROM {S}filo_gorev WHERE arac=%s AND NOT iptal', a['id'])
        if r['b'] and z < r['b']: raise Invalid('Başlangıç, aracın önceki görevinin bitişinden (' + r['b'].strftime('%d.%m.%Y %H:%M') + ') önce olamaz')
        no = self._no(c, 'filo_gorev', 'GRV'); K.km(d['km']); i = self._ekle(c, 'filo_gorev', no=no, arac=a['id'], kisi=kim.sub, bas=z, bkm=d['km'], amac=self._tanim(c, 'gorev', d['amac'])); self._km(c, a, d['km'], z.date(), 'gorev_bas', kim, i)
        return no, {'ileti': a['plaka'] + ' ile görev başladı. İyi yolculuklar.', 'dosya': {'v': a['id'], 'bag': no}}

    def _gorevBitir(self, c, kim, d):
        g = tek(c, f'SELECT * FROM {S}filo_gorev WHERE kisi=%s AND bit IS NULL AND NOT iptal FOR UPDATE', kim.sub)
        if not g or g['id'] != K.kimlik(d['id']): raise Conflict('Açık göreviniz bulunamadı; ekran yenilendi')
        z = K.zaman_ya_simdi(d['tarih'], d['saat']); amac = self._tanim(c, 'gorev', d['amac'], g['amac'])
        if z < g['bas']: raise Invalid('Bitiş, başlangıçtan önce olamaz')
        a = self._arac(c, g['arac'], aktif=False); self._ilk_km(c, a, z.date(), 'Bitiş'); sorun = K.uzun(d['not'], 1000); self._km(c, a, d['km'], z.date(), 'gorev_bit', kim, g['id'])
        c.execute(f'UPDATE {S}filo_gorev SET bit=%s,ekm=%s,sorun=%s,amac=%s,updated_at=clock_timestamp() WHERE id=%s', (z, d['km'], sorun, amac, g['id']))
        if sorun: self._bildir(c, ayar(c)['sorumlular'], 'g%d' % g['id'], f"{a['plaka']} aracında sorun bildirildi ({g['no']}): {sorun}", '/filo#gorev')
        return g['no'], {'ileti': f"Görev bitti, {K.bin_(d['km'] - g['bkm'])} km yol yapıldı.", 'dosya': {'v': a['id'], 'bag': g['no']}}

    # ---- görev formu telefonları
    def _telefonOnayla(self, c, kim, d):
        t = self._satir(c, 'filo_telefon', d['id'], 'Telefon', d['s'])
        if t['durum'] != 'Bekliyor': raise Conflict('Bu telefon onay beklemiyor; ekran yenilendi')
        p = self._kisi(c, d['kisi'], yetkili=True); self._guncelle(c, 'filo_telefon', t['id'], kim, durum='Onaylı', kisi=p['subject'])
        c.execute(f'UPDATE {S}filo_telefon SET onay_at=clock_timestamp() WHERE id=%s', (t['id'],)); return 'telefon-%d' % t['id'], {'ileti': p['ad'] + ' artık telefonundan görev formunu doldurabilir.'}

    def _telefonKapat(self, c, kim, d):
        t = self._satir(c, 'filo_telefon', d['id'], 'Telefon', d['s'])
        if t['durum'] == 'Kapalı': raise Conflict('Bu telefon zaten kapalı; ekran yenilendi')
        self._guncelle(c, 'filo_telefon', t['id'], kim, durum='Kapalı'); return 'telefon-%d' % t['id'], {'ileti': 'Kayıt reddedildi.' if t['durum'] == 'Bekliyor' else 'Telefonun erişimi kapatıldı.'}

    # ---- servis
    def _firma(self, c, ad):
        r = tek(c, f'SELECT id FROM {S}filo_firma WHERE ad=%s', ad if isinstance(ad, str) else '')
        if not r: raise Invalid('Servis firmasını listeden seçin')
        return r['id']

    def _servisAc(self, c, kim, d):
        a = self._arac(c, d['v'], kim)
        if self._servis_acik(c, a['id']): raise Conflict('Bu aracın zaten açık bir servis kaydı var')
        if not isinstance(d['neden'], list) or not 1 <= len(d['neden']) <= 20: raise Invalid('En az bir neden seçin')
        no = self._no(c, 'filo_servis', 'SRV'); self._ekle(c, 'filo_servis', no=no, arac=a['id'], acan=kim.sub, tarih=today(), neden=[self._tanim(c, 'neden', x) for x in d['neden']], sikayet=K.uzun(d['sikayet'], 2000, True, 'Arıza ve istenen iş'), firma=self._firma(c, d['firma']), updated_by=kim.sub)
        ay = ayar(c); self._bildir(c, ay['onaycilar'] or ay['sorumlular'], no, f"{a['plaka']} için {no} servis talebi onay bekliyor.", '/filo#servis-' + no); return no, {'ileti': no + ' açıldı, onay bekliyor.', 'git': 'servis-' + no, 'dosya': {'v': a['id'], 'bag': no}}

    def _arizaBildir(self, c, kim, d):
        """Telefondaki araç arızası (FLO-K31): firması sonra seçilen servis talebi açar. Aracın açık servis kaydı varsa arıza o kayda eklenir."""
        a = self._arac(c, d['v'])
        if not kim.filo and a['id'] not in yakit_araclari(c, kim.sub): raise Forbidden('Bu araç üzerinize kayıtlı değil')
        yer = self._tanim(c, 'neden', d['yer']); metin = K.uzun(d['ac'], 1000, True, 'Arıza açıklaması'); dur = '\nAraç bu hâlde kullanılamaz.' if boolean(d['durdu']) else ''
        if yer in K.ARIZA_DEGIL: raise Invalid('Arızanın yerini listeden seçin')
        ay = ayar(c); s = self._servis_acik(c, a['id'])
        if s:
            no = s['no']; ek = f"{s['sikayet']}\n{K.tr(today())}, {yer}: {metin}{dur}"
            if len(ek) > 2000: raise Conflict(f'Aracın açık servis kaydında ({no}) yer kalmadı. Arızayı filo sorumlusuna bildirin')
            self._guncelle(c, 'filo_servis', s['id'], kim, sikayet=ek); anahtar, son = '%s-ariza%d' % (no, s['version']), f'açık servis kaydına ({no}) eklendi.'
        else:
            no = anahtar = self._no(c, 'filo_servis', 'SRV'); self._ekle(c, 'filo_servis', no=no, arac=a['id'], acan=kim.sub, tarih=today(), neden=[yer], sikayet=metin + dur, updated_by=kim.sub); son = f'{no} kaydı onay bekliyor.'
        self._bildir(c, {*ay['onaycilar'], *ay['sorumlular']}, anahtar, f"{a['plaka']} için araç arızası bildirildi; {son}{dur}".replace('\n', ' '), '/filo#servis-' + no); return no, {'ileti': 'Araç arızası bildirildi; ' + son, 'git': 'servis-' + no, 'dosya': {'v': a['id'], 'bag': no}}

    def _servisFirma(self, c, kim, d):
        s = self._servis(c, d, 'Açıldı', 'Onaylandı')
        if s['firma'] is not None: raise Conflict('Bu kaydın servis firması zaten seçili')
        self._guncelle(c, 'filo_servis', s['id'], kim, firma=self._firma(c, d['firma'])); return s['no'], {'ileti': s['no'] + ' için servis firması seçildi.'}

    def _servis(self, c, d, *durum):
        s = self._satir(c, 'filo_servis', d['id'], 'Servis kaydı', d['s'])
        if s['durum'] not in durum: raise Conflict(f"{s['no']} şu anda \"{s['durum']}\" durumunda; bu işlem yapılamaz")
        return s

    def _servisOnayla(self, c, kim, d):
        s = self._servis(c, d, 'Açıldı'); self._guncelle(c, 'filo_servis', s['id'], kim, durum='Onaylandı', onay=today(), onaylayan=kim.sub); self._bildir(c, {s['acan'], *ayar(c)['sorumlular']} - {kim.sub}, s['no'] + '-onay', s['no'] + ' servis talebi onaylandı.', '/filo#servis-' + s['no']); return s['no'], {'ileti': s['no'] + ' onaylandı.'}

    def _servisIptal(self, c, kim, d):
        s = self._servis(c, d, 'Açıldı', 'Onaylandı'); n = K.uzun(d['neden'], 500, True, 'İptal nedeni'); self._guncelle(c, 'filo_servis', s['id'], kim, durum='İptal', iptal_neden=n); self._bildir(c, {s['acan']} - {kim.sub}, s['no'] + '-iptal', f"{s['no']} servis talebi iptal edildi: {n}", '/filo#servis-' + s['no']); return s['no'], {'ileti': s['no'] + ' iptal edildi.'}

    def _servisGonder(self, c, kim, d):
        s = self._servis(c, d, 'Onaylandı'); a = self._arac(c, s['arac']); t = K.gun(d['tarih']); self._gorevde(c, a['id'])
        if s['firma'] is None: raise Conflict('Önce servis firmasını seçin')
        if t < s['onay']: raise Invalid('Teslim tarihi onay tarihinden önce olamaz')
        self._ilk_km(c, a, t); self._km(c, a, d['km'], t, 'servis_giris', kim, s['id'])
        self._guncelle(c, 'filo_servis', s['id'], kim, durum='Serviste', giris=t, gkm=d['km'], yakit=K.secim(d['yakit'], K.YAKIT_SEVIYE, 'Yakıt seviyesi'), anahtar=K.tam(d['anahtar'], 0, 9, 'Anahtar'), ekipman=K.secimler(d['ekip'], K.EKIPMAN, 'Araçla verilenler'), sinir=K.secim(d['sinir'], K.SINIR, 'Talimat'), hasar=K.uzun(d['hasar'], 1000))
        return s['no'], {'ileti': a['plaka'] + ' servise teslim edildi.', 'dosya': {'v': a['id'], 'bag': s['no']}}

    @staticmethod
    def _toplam(parca, d):
        u = {x: K.para(d[x] or 0, ad, True) for x, ad in (('iscilik', 'İşçilik'), ('diger', 'Diğer gider'), ('kdv', 'KDV'))}; return u, sum(parca, u['iscilik'] + u['diger'] + u['kdv'])

    @staticmethod
    def _fatura(d, zorunlu):
        no, t = text(d['fatura'], 60, False), K.gun(d['ftar']) if d['ftar'] else None
        if zorunlu and not (no and t): raise Invalid('Ödenen iş için fatura no ve fatura tarihi gerekir')
        if bool(no) != bool(t): raise Invalid('Fatura no ve fatura tarihini birlikte yazın')
        return no, t

    def _servisAl(self, c, kim, d):
        s = self._servis(c, d, 'Serviste'); a = self._arac(c, s['arac']); t = K.gun(d['tarih']); K.km(d['km'])
        if t < s['giris']: raise Invalid('Çıkış tarihi giriş tarihinden önce olamaz')
        if not isinstance(d['islem'], list) or not 1 <= len(d['islem']) <= 60: raise Invalid('Yapılan en az bir işi yazın')
        if not isinstance(d['parca'], list) or len(d['parca']) > 100: raise Invalid('Geçersiz parça listesi')
        IS = [{'tur': self._tanim(c, 'is', shape(x, ('tur', 'ac'))['tur']), 'ac': text(x['ac'], 300)} for x in d['islem']]; PR = []
        for x in d['parca']:
            shape(x, ('ad', 'adet', 'tur', 'tutar')); adet = K.para(x['adet'], 'Parça adedi')
            if adet > 9999: raise Invalid('Parça adedi geçersiz')
            PR.append(dict(ad=text(x['ad'], 160), adet=adet, tur=self._tanim(c, 'parca', x['tur']), tutar=K.para(x['tutar'] or 0, sifir=True)))
        kontrol = K.secimler(d['kontrol'], K.KONTROL, 'Teslim kontrolü')
        if 'Kontrol edildi' not in kontrol: raise Invalid('Aracı teslim almadan önce "Kontrol edildi" kutusunu işaretleyin')
        odeme = K.secim(d['odeme'], ('Ödendi', 'Ödenecek', 'Ücretsiz'), 'Ödeme'); u, toplam = self._toplam([x['tutar'] for x in PR], d); no, ft = self._fatura(d, odeme == 'Ödendi'); snt = K.ileri(d['snt'], False); snk = K.km(d['snk']) if d['snk'] else None
        if odeme == 'Ücretsiz' and toplam: raise Invalid('Ücretsiz işte tutar yazılmaz. Tutarları silin veya ödeme seçimini değiştirin')
        if odeme != 'Ücretsiz' and not toplam: raise Invalid('Tutar yazın. Para ödenmediyse "Ücretsiz" seçin')
        if snk and snk <= d['km']: raise Invalid('Sonraki bakım kilometresi çıkış kilometresinden büyük olmalı')
        if snt and snt <= t: raise Invalid('Sonraki bakım tarihi çıkış tarihinden sonra olmalı')
        self._km(c, a, d['km'], t, 'servis_cikis', kim, s['id'])
        self._guncelle(c, 'filo_servis', s['id'], kim, durum='Tamamlandı', cikis=t, ckm=d['km'], islem=Jsonb(IS), **u, toplam=toplam, fatura=no, fatura_tarihi=ft, odeme=odeme, ucretsiz_neden=K.secim(d['uneden'], K.UCRETSIZ, 'Ücretsiz nedeni') if odeme == 'Ücretsiz' else '', kontrol=kontrol, sonraki_tarih=snt, sonraki_km=snk, kalan=K.uzun(d['kalan'], 1000))
        for x in PR: self._ekle(c, 'filo_parca', servis=s['id'], **x)
        if snt or any(x['tur'] == 'Periyodik bakım' for x in IS):
            b = tek(c, f"SELECT * FROM {S}filo_tarih WHERE arac=%s AND tur='Yıllık bakım'", a['id']); y = dict(bitis=snt or K.yil_ekle(t, 1), km=snk)
            if b: self._guncelle(c, 'filo_tarih', b['id'], kim, **y, yapildi=None)
            else: self._ekle(c, 'filo_tarih', arac=a['id'], tur='Yıllık bakım', **y, updated_by=kim.sub)
        return s['no'], {'ileti': a['plaka'] + ' teslim alındı.' + (' Tutar giderlere eklendi.' if toplam else ''), 'dosya': {'v': a['id'], 'bag': s['no']}}

    def _servisOde(self, c, kim, d):
        s = self._servis(c, d, 'Tamamlandı')
        if s['odeme'] != 'Ödenecek': raise Conflict('Bu kaydın bekleyen ödemesi yok')
        no, ft = self._fatura(d, True); self._guncelle(c, 'filo_servis', s['id'], kim, fatura=no, fatura_tarihi=ft, odeme='Ödendi'); return s['no'], {'ileti': s['no'] + ' ödendi olarak kaydedildi.'}

    def _faturaDuzelt(self, c, kim, d):
        s = self._servis(c, d, 'Tamamlandı'); neden = K.uzun(d['neden'], 500, True, 'Düzeltme nedeni')
        if s['odeme'] == 'Ücretsiz': raise Conflict('Ücretsiz işin faturası yoktur')
        P = c.execute(f'SELECT id FROM {S}filo_parca WHERE servis=%s ORDER BY id', (s['id'],)).fetchall()
        if not isinstance(d['parca'], list) or len(d['parca']) != len(P): raise Invalid('Parça tutarları eksik')
        T = [K.para(x or 0, sifir=True) for x in d['parca']]; u, toplam = self._toplam(T, d); no, ft = self._fatura(d, s['odeme'] == 'Ödendi')
        if not toplam: raise Invalid('Toplam sıfır olamaz')
        self._ekle(c, 'filo_iptal', tablo='servis', kayit=s['id'], arac=s['arac'], ozet=f"{s['no']}, eski fatura {s['fatura'] or 'yok'}, yeni toplam {K.tl(toplam)}", tarih=s['cikis'], tutar=s['toplam'], neden=neden, kim=kim.sub)
        for p, t in zip(P, T): c.execute(f'UPDATE {S}filo_parca SET tutar=%s WHERE id=%s', (t, p['id']))
        self._guncelle(c, 'filo_servis', s['id'], kim, **u, toplam=toplam, fatura=no, fatura_tarihi=ft); return s['no'], {'ileti': s['no'] + ' faturası düzeltildi.'}

    # ---- kaza ve hasar
    def _hasarYaz(self, c, kim, d):
        a = self._arac(c, d['v']); z = K.zaman_ya_simdi(d['tarih'], d['saat']); no = self._no(c, 'filo_hasar', 'HSR'); s = kim.sub if kim.surucu else self._kullanan(c, a['id'], z)
        self._ekle(c, 'filo_hasar', no=no, arac=a['id'], zaman=z, yer=text(d['yer'], 200), kullanan=s, tur=self._tanim(c, 'hasar', d['tur']), aciklama=K.uzun(d['ac'], 2000, True), **self._sigorta(d), bildiren=kim.sub, updated_by=kim.sub)
        self._bildir(c, ayar(c)['sorumlular'], no, f"{a['plaka']} için {no} kaza veya hasar bildirimi yapıldı.", '/filo#hasar-' + no); return no, {'ileti': no + ' kaydedildi, filo sorumlusuna bildirildi.', 'git': 'hasar-' + no, 'dosya': {'v': a['id'], 'bag': no}}

    @staticmethod
    def _sigorta(d): return dict(karsi=text(d['karsi'], 40, False), tutanak=K.secim(d['tutanak'], K.TUTANAK, 'Tutanak'), sigorta=text(d['sigorta'], 160, False), dosya=text(d['dosya'], 60, False))

    def _hasarGuncelle(self, c, kim, d):
        h = self._satir(c, 'filo_hasar', d['id'], 'Hasar kaydı', d['s']); durum = K.secim(d['durum'], K.HASAR, 'Durum'); sonuc = K.uzun(d['sonuc'], 1000); srv = None
        if h['durum'] == 'Kapandı': raise Conflict('Kapanmış kayıt değiştirilemez')
        if durum == 'Kapandı' and not sonuc: raise Invalid('Kaydı kapatmak için sonucu yazın')
        if d['srv']:
            srv = tek(c, f'SELECT id FROM {S}filo_servis WHERE no=%s AND arac=%s', d['srv'] if isinstance(d['srv'], str) else '', h['arac'])
            if not srv: raise Invalid('Servis kaydı bu araca ait değil')
        self._guncelle(c, 'filo_hasar', h['id'], kim, durum=durum, servis=srv and srv['id'], sonuc=sonuc, **self._sigorta(d)); return h['no'], {'ileti': h['no'] + ' güncellendi.'}

    # ---- lastik
    def _hareket(self, c, kim, tur, arac, ac, tarih=None, demirbas=None): self._ekle(c, 'filo_hareket', tur=tur, arac=arac, demirbas=demirbas, tarih=tarih or today(), aciklama=ac[:500], kim=kim.sub)

    def _lastikYaz(self, c, kim, d):
        marka = text(d['marka'], 120)
        def yz(x): return x['no'] + (', sembol yok' if x['sem'] == 'Yok' else ', ' + x['sem'])
        if d['id'] is not None:
            l = self._satir(c, 'filo_lastik', d['id'], 'Lastik takımı', d['s']); t = K.lastikler(d['t'], l['ad']); eski = {x['k']: x for x in l['lastikler']}; yeni = {x['k']: x for x in t}
            for k, x in yeni.items():
                o = eski.get(k)
                if not o or (o['no'], o['sem']) != (x['no'], x['sem']): self._hareket(c, kim, 'lastik', l['arac'], f"{l['ad']}, {K.kucuk(k)}: " + (f'{yz(o)} yerine {yz(x)}' if o else yz(x) + ' kaydedildi'))
            for k in eski.keys() - yeni.keys(): self._hareket(c, kim, 'lastik', l['arac'], f"{l['ad']}, {K.kucuk(k)}: {eski[k]['no']} çıkarıldı")
            self._guncelle(c, 'filo_lastik', l['id'], kim, marka=marka, lastikler=Jsonb(t)); return str(l['arac']), {'ileti': 'Lastik bilgileri kaydedildi.'}
        a = self._arac(c, d['v']); ad = K.secim(d['ad'], (*K.LASTIK, 'Stepne'), 'Lastik türü'); t = K.lastikler(d['t'], ad); tak = 2 if ad == 'Stepne' else K.tam(d['tak'], 0, 1, 'Yeri'); yer = text(d['yer'], 160, False); es = tek(c, f'SELECT * FROM {S}filo_lastik WHERE arac=%s AND yer_tur=%s', a['id'], tak) if tak else None
        if tak == 2 and es: raise Conflict('Bu aracın stepnesi zaten kayıtlı')
        if tak == 0 and not yer: raise Invalid('Saklama yerini yazın')
        if tak == 1 and es:
            if not yer: raise Invalid(f"Sökülen {es['ad']} nerede saklanacak? Saklama yerini yazın")
            self._guncelle(c, 'filo_lastik', es['id'], kim, yer_tur=0, yer=yer, tarih=today())
        self._ekle(c, 'filo_lastik', arac=a['id'], ad=ad, yer_tur=tak, yer='' if tak else yer, tarih=today(), marka=marka, lastikler=Jsonb(t), updated_by=kim.sub)
        self._hareket(c, kim, 'lastik', a['id'], (es['ad'] + ' söküldü, ' if tak == 1 and es else '') + ad + (' takıldı' if tak == 1 else ' eklendi')); return str(a['id']), {'ileti': ad + ' kaydedildi.'}

    def _lastikTak(self, c, kim, d):
        l = self._satir(c, 'filo_lastik', d['id'], 'Lastik takımı', d['s']); es = tek(c, f'SELECT * FROM {S}filo_lastik WHERE arac=%s AND yer_tur=1', l['arac'])
        if l['yer_tur'] != 0: raise Conflict('Bu takım zaten araçta')
        if es: self._guncelle(c, 'filo_lastik', es['id'], kim, yer_tur=0, yer=text(d['yer'], 160), tarih=today())
        self._guncelle(c, 'filo_lastik', l['id'], kim, yer_tur=1, yer='', tarih=today()); self._hareket(c, kim, 'lastik', l['arac'], (es['ad'] + ' söküldü, ' if es else '') + l['ad'] + ' takıldı'); return str(l['arac']), {'ileti': l['ad'] + ' takılı olarak kaydedildi.'}

    # ---- demirbaş: kayıt İnsan Kaynakları Zimmet Paneli'ndedir, kuralları da oradadır (hr_records.zimmet)
    @staticmethod
    def _demirbas_say(c, arac): return tek(c, f"SELECT count(*) AS n FROM {S}hr_record WHERE kind='zdemirbas' AND data->>'arac'=%s", str(arac))['n']

    def _demirbas_oku(self, c, ident, surum=None):
        c.execute('SELECT pg_advisory_xact_lock(%s)', (ZIMMET_KILIDI,))
        r = tek(c, f"SELECT z.id::text AS id,z.subject,z.sort,z.version,z.data,k.data->>'ad' AS ad FROM {S}hr_record z JOIN {S}hr_record k ON k.id=(z.data->>'k')::uuid WHERE z.kind='zdemirbas' AND z.id=%s", uuid(ident))
        if not r: raise Missing('Demirbaş bulunamadı')
        if surum is not None and r['version'] != version(surum): raise Conflict('Bu demirbaş başka biri tarafından değiştirildi; ekran yenilendi')
        return r

    def _demirbas_yaz(self, c, kim, z, ozet, **alan):
        """Zimmet Paneli'nin kendi kaydetme yolu; sürüm artar, bu yüzden sonraki adım için z güncellenir."""
        yeni = {**z['data'], 'arac': None, 'aracDurum': None, **alan}
        self.hr.kaydet(c, kim.sub, 'zimmet', ARAC_KONU, ozet[:300], [('zdemirbas', z['id'], z['version'], {'id': z['id'], 'kind': 'zdemirbas', 'subject': None, 'sort': z['sort'], 'data': yeni})]); z.update(version=z['version'] + 1, subject=None, data=yeni)

    def _demirbas_araca(self, c, kim, z, a, tarih, ac, ozet):
        self._demirbas_yaz(c, kim, z, ozet, st=ZIMMETTE, used=True, d=tarih.isoformat(), tut='İmza bekliyor', arac=a['id'], aracDurum='Sağlam', yen=None, tpl=None); self._hareket(c, kim, 'demirbas', a['id'], ac, tarih, z['id'])

    @staticmethod
    def _dgun(z, v):
        t = K.gun(v)
        if t.isoformat() < z['data']['d']: raise Invalid('Tarih, demirbaşın son hareketinden (' + '.'.join(reversed(z['data']['d'].split('-'))) + ') önce olamaz')
        return t

    def _demirbasVer(self, c, kim, d):
        a = self._arac(c, d['v']); z = self._demirbas_oku(c, d['id'], d['s']); t = self._dgun(z, d['tarih']); es = None
        if z['data'].get('arac'): raise Conflict('Demirbaş zaten bir araçta; "Aktar" kullanın')
        if z['data']['st'] not in (DEPODA, ZIMMETTE): raise Conflict('Demirbaş şu anda verilemez: ' + z['data']['st'])
        if z['subject']:
            es = tek(c, f'SELECT {ADLI} AS ad FROM {S}person p WHERE subject=%s', z['subject'])['ad']; self._demirbas_yaz(c, kim, z, f"ZMT-{z['data']['no']} iade alındı: {es}", st=DEPODA, d=t.isoformat(), tut='—', yen=None)
        self._demirbas_araca(c, kim, z, a, t, (es + ' üzerinden iade alındı, araca zimmetlendi') if es else 'Araca zimmetlendi', f"ZMT-{z['data']['no']} {a['plaka']} aracına zimmetlendi"); return str(a['id']), {'ileti': f"{z['ad']} {a['plaka']} aracına zimmetlendi."}

    def _demirbas_arac(self, c, d):
        z = self._demirbas_oku(c, d['id'], d['s'])
        if not z['data'].get('arac'): raise Conflict('Demirbaş bir araçta değil')
        return z, self._arac(c, z['data']['arac'], aktif=False)

    def _demirbasAktar(self, c, kim, d):
        z, es = self._demirbas_arac(c, d); a = self._arac(c, d['v']); t = self._dgun(z, d['tarih'])
        if a['id'] == es['id']: raise Invalid('Başka bir araç seçin')
        no = f"ZMT-{z['data']['no']}"; self._demirbas_yaz(c, kim, z, f"{no} {es['plaka']} aracından alındı", st=DEPODA, d=t.isoformat(), tut='—'); self._hareket(c, kim, 'demirbas', es['id'], a['plaka'] + ' aracına aktarıldı', t, z['id'])
        self._demirbas_araca(c, kim, z, a, t, es['plaka'] + ' aracından geldi', f"{no} {a['plaka']} aracına aktarıldı"); return str(a['id']), {'ileti': f"{z['ad']} {a['plaka']} aracına aktarıldı."}

    def _demirbasIade(self, c, kim, d):
        z, a = self._demirbas_arac(c, d); t = self._dgun(z, d['tarih']); dur = K.secim(d['dur'], ('Sağlam', 'Hasarlı'), 'Durum'); n = K.uzun(d['not'], 300).replace('\n', ' ')
        if dur == 'Hasarlı' and not n: raise Invalid('Hasarı açıklamaya yazın')
        ac = 'Depoya iade alındı, ' + K.kucuk(dur) + (': ' + n if n else ''); self._demirbas_yaz(c, kim, z, f"ZMT-{z['data']['no']} {a['plaka']} aracından iade alındı, {K.kucuk(dur)}" + (': ' + n if n else ''), st=DEPODA, d=t.isoformat(), tut='—'); self._hareket(c, kim, 'demirbas', a['id'], ac, t, z['id']); return str(a['id']), {'ileti': z['ad'] + ' depoya alındı.'}

    # ---- araç zimmeti
    def _malzeme_tanimla(self, c, L):
        for x in L:
            if not tek(c, f'SELECT 1 FROM {S}filo_malzeme WHERE lower(ad)=lower(%s)', x['ad']): self._ekle(c, 'filo_malzeme', ad=x['ad'], adet=x['adet'])

    def _zimmetVer(self, c, kim, d):
        a = self._arac(c, d['v']); p = self._kisi(c, d['kisi'], yetkili=True); t = K.gun(d['tarih']); mal = K.malzemeler(d['mal']); s = self._servis_acik(c, a['id']); self._gorevde(c, a['id'])
        if tek(c, f'SELECT 1 FROM {S}filo_zimmet WHERE arac=%s AND iade IS NULL', a['id']): raise Conflict('Araç zaten birinde; önce iade alın')
        if s and s['durum'] == 'Serviste': raise Conflict('Araç serviste')
        self._ilk_km(c, a, t, 'Veriliş tarihi')
        if not isinstance(d['dem'], list) or len(d['dem']) > 60: raise Invalid('Geçersiz demirbaş listesi')
        no = self._no(c, 'filo_zimmet', 'AZM'); self._malzeme_tanimla(c, mal); K.km(d['km']); i = self._ekle(c, 'filo_zimmet', no=no, arac=a['id'], kisi=p['subject'], veris=t, vkm=d['km'], malzeme=Jsonb(mal), updated_by=kim.sub); self._km(c, a, d['km'], t, 'zimmet', kim, i)
        for x in d['dem']:
            z = self._demirbas_oku(c, x)
            if z['data']['st'] != DEPODA: raise Conflict(z['ad'] + ' artık depoda değil')
            self._demirbas_araca(c, kim, z, a, self._dgun(z, d['tarih']), no + ' ile araca eklendi', f"ZMT-{z['data']['no']} {no} ile {a['plaka']} aracına eklendi")
        self._bildir(c, [p['subject']], no, f"{a['plaka']} aracı üzerinize zimmetlendi ({no}).", '/filo#zimmet-' + no); return no, {'ileti': f"{a['plaka']} {p['ad']} kişisine zimmetlendi. Tutanak imza bekliyor.", 'git': 'zimmet-' + no, 'dosya': {'v': a['id'], 'bag': no}}

    def _zimmet_acik(self, c, d):
        z = self._satir(c, 'filo_zimmet', d['id'], 'Zimmet', d['s'])
        if z['iade']: raise Conflict('Bu zimmet iade alınmış')
        return z

    def _zimmetMalzeme(self, c, kim, d):
        z = self._zimmet_acik(c, d); mal = K.malzemeler(d['mal']); self._malzeme_tanimla(c, mal); self._guncelle(c, 'filo_zimmet', z['id'], kim, malzeme=Jsonb(mal), tutanak='İmza bekliyor'); return z['no'], {'ileti': 'Malzemeler güncellendi. Tutanak yeniden imzalanmalı.'}

    def _zimmetImza(self, c, kim, d):
        z = self._satir(c, 'filo_zimmet', d['id'], 'Zimmet', d['s']); self._guncelle(c, 'filo_zimmet', z['id'], kim, tutanak='İmzalı')
        if not z['iade']:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (ZIMMET_KILIDI,))
            for r in c.execute(f"SELECT id FROM {S}hr_record WHERE kind='zdemirbas' AND data->>'arac'=%s AND data->>'tut'<>'İmzalı'", (str(z['arac']),)).fetchall():
                x = self._demirbas_oku(c, r['id']); self._demirbas_yaz(c, kim, x, f"ZMT-{x['data']['no']} tutanağı {z['no']} ile imzalandı", tut='İmzalı', arac=x['data']['arac'], aracDurum=x['data'].get('aracDurum'))
        return z['no'], {'ileti': 'Tutanak imzalı olarak kaydedildi.', 'dosya': {'v': z['arac'], 'bag': z['no']}}

    def _iadeAl(self, c, kim, d):
        """mal: geri gelen malzemelerin sırası; dem: araçta görülen demirbaşların kimliği. İşaretlenmeyen eksik yazılır."""
        z = self._zimmet_acik(c, d); a = self._arac(c, z['arac'], aktif=False); self._gorevde(c, a['id']); t = K.gun(d['tarih'])
        if t < z['veris']: raise Invalid('İade tarihi verilişten önce olamaz')
        if not isinstance(d['mal'], list) or any(type(x) is not int or not 0 <= x < len(z['malzeme']) for x in d['mal']) or not isinstance(d['dem'], list) or any(not isinstance(x, str) for x in d['dem']): raise Invalid('Geçersiz iade listesi')
        self._ilk_km(c, a, t, 'İade tarihi'); self._km(c, a, d['km'], t, 'iade', kim, z['id'])
        eksik = [f"{m['ad']} ({m['adet']})" for i, m in enumerate(z['malzeme']) if i not in d['mal']]; c.execute('SELECT pg_advisory_xact_lock(%s)', (ZIMMET_KILIDI,))
        for r in c.execute(f"SELECT id::text AS id FROM {S}hr_record WHERE kind='zdemirbas' AND data->>'arac'=%s ORDER BY (data->>'no')::int", (str(a['id']),)).fetchall():
            x = self._demirbas_oku(c, r['id']); var, dur = r['id'] in d['dem'], x['data'].get('aracDurum') or 'Sağlam'; yeni = ('Sağlam' if dur == 'Eksik' else dur) if var else 'Eksik'
            if not var: eksik.append(f"ZMT-{x['data']['no']} {x['ad']}")
            if yeni != dur:
                self._demirbas_yaz(c, kim, x, f"ZMT-{x['data']['no']} " + ('araçta bulundu' if var else f'{a["plaka"]} iade edilirken eksik çıktı'), arac=a['id'], aracDurum=yeni)
                self._hareket(c, kim, 'demirbas', a['id'], 'Araçta bulundu' if var else 'Araç iade edilirken eksik çıktı', t, r['id'])
        self._guncelle(c, 'filo_zimmet', z['id'], kim, iade=t, ikm=d['km'], eksik=Jsonb(eksik)); return z['no'], {'ileti': a['plaka'] + ' iade alındı.' + (' Eksik: ' + ', '.join(eksik) if eksik else ''), 'dosya': {'v': a['id'], 'bag': z['no']}}

    # ---- tanımlar
    def _firmaEkle(self, c, kim, d):
        ad = text(d['ad'], 160)
        if any(K.kucuk(r['ad']) == K.kucuk(ad) for r in c.execute(f'SELECT ad FROM {S}filo_firma').fetchall()): raise Conflict('Bu firma zaten listede')
        self._ekle(c, 'filo_firma', ad=ad, tel=text(d['tel'], 40, False), yaptigi=text(d['is'], 160, False)); return 'firma', {'ileti': 'Firma eklendi.'}

    KULLANIM = {'arac': 'filo_arac WHERE tip=%s', 'yakit': 'filo_arac WHERE yakit=%s', 'cins': 'filo_yakit WHERE cins=%s', 'gorev': 'filo_gorev WHERE amac=%s', 'gider': 'filo_gider WHERE tur=%s', 'neden': 'filo_servis WHERE %s=ANY(neden)', 'is': "filo_servis WHERE islem @> jsonb_build_array(jsonb_build_object('tur',%s::text))", 'parca': 'filo_parca WHERE tur=%s', 'hasar': 'filo_hasar WHERE tur=%s', 'belge': 'filo_dosya WHERE tur=%s'}

    def _tanimYaz(self, c, kim, d):
        l = K.secim(d['liste'], K.LISTE, 'Liste'); ad = text(d['ad'], 80); oto = boolean(d['oto']) and l == 'arac'; L = c.execute(f'SELECT * FROM {S}filo_tanim WHERE liste=%s FOR UPDATE', (l,)).fetchall(); x = None
        if d['id'] is not None:
            x = next((r for r in L if r['id'] == d['id']), None)
            if not x: raise Missing('Tanım bulunamadı')
            if x['version'] != version(d['s']): raise Conflict('Bu kayıt başka biri tarafından değiştirildi; ekran yenilendi')
            if x['ad'] in K.KILITLI.get(l, ()): raise Conflict('Bu adı sistem kullanıyor; değiştirilemez')
        if any(r is not x and K.kucuk(r['ad']) == K.kucuk(ad) for r in L): raise Conflict('Bu ad listede zaten var')
        if not x: self._ekle(c, 'filo_tanim', liste=l, ad=ad, oto=oto); return 'tanim', {'ileti': ad + ' kaydedildi.'}
        on = boolean(d['on'])
        if ad != x['ad'] and tek(c, f'SELECT 1 FROM {S}' + self.KULLANIM[l] + ' LIMIT 1', x['ad']): raise Conflict('Kullanılmış adı değiştiremezsiniz. Pasife alıp yenisini ekleyin')
        if not on and not any(r is not x and r['aktif'] for r in L): raise Conflict('Listede en az bir kullanımda ad kalmalı')
        c.execute(f'UPDATE {S}filo_tanim SET ad=%s,aktif=%s,oto=%s,version=version+1 WHERE id=%s', (ad, on, oto, x['id'])); return 'tanim', {'ileti': ad + ' kaydedildi.'}

    def _malzemeYaz(self, c, kim, d):
        y = dict(ad=text(d['ad'], 80), adet=K.tam(d['adet'], 1, 999, 'Adet'), zorunlu=boolean(d['zor']), aktif=boolean(d['on'])); L = c.execute(f'SELECT * FROM {S}filo_malzeme').fetchall()
        if any(r['id'] != d['id'] and K.kucuk(r['ad']) == K.kucuk(y['ad']) for r in L): raise Conflict('Bu malzeme zaten tanımlı')
        if d['id'] is None: self._ekle(c, 'filo_malzeme', **y)
        else: m = self._satir(c, 'filo_malzeme', d['id'], 'Malzeme', d['s']); c.execute(f'UPDATE {S}filo_malzeme SET ad=%s,adet=%s,zorunlu=%s,aktif=%s,version=version+1 WHERE id=%s', (*y.values(), m['id']))
        return 'malzeme', {'ileti': 'Malzeme kaydedildi.'}

    def _ayar(self, c, kim, d):
        r = ayar(c)
        if r['version'] != version(d['s']): raise Conflict('Ayarlar başka biri tarafından değiştirildi; ekran yenilendi')
        if not isinstance(d['gun'], list) or not d['gun'] or any(type(x) is not int or x not in K.GUNLER for x in d['gun']) or len(set(d['gun'])) != len(d['gun']): raise Invalid('En az bir gün seçin')
        kime = K.secimler(d['kisi'], K.KIME, 'Alıcı', 1)
        def kisiler(L):
            if not isinstance(L, list) or len(L) > 10: raise Invalid('En çok 10 kişi seçilebilir')
            return [self._kisi(c, x)['subject'] for x in dict.fromkeys(L)]
        if d['mail'] not in (1, 2, 3, 7): raise Invalid('E-posta günü listeden seçilmeli')
        so, on = kisiler(d['sorumlular']), kisiler(d['onaycilar'])
        c.execute(f'UPDATE {S}filo_ayar SET gun=%s,eposta_gun=%s,km=%s,kime=%s,sorumlular=%s,onaycilar=%s,version=version+1,updated_by=%s', (sorted(d['gun'], reverse=True), d['mail'], K.tam(d['km'], 1, 100000, 'Kilometre'), kime, so, on, kim.sub))
        return 'ayar', {'ileti': 'Hatırlatma ayarları kaydedildi.'}

    # ---- belge ve fotoğraf
    def dosya_ekle(self, sub, roller, k, ident, d):
        ident = uuid(ident); shape(d, ('v', 'bag', 'tur', 'ad', 'icerik')); bicim, icerik = belge_coz(d['icerik']); bag = text(d['bag'], 60, False)
        with self.store.tx() as c:
            kim = self._kim(c, sub, roller, k); a = self._arac(c, d['v'], aktif=False)
            if kim.neden and not surucu(c, sub): raise Forbidden(kim.neden)
            var = tek(c, f'SELECT ekleyen FROM {S}filo_dosya WHERE id=%s', ident)
            if var:
                if var['ekleyen'] != sub: raise Conflict('Bu dosya numarası kullanılmış')
                return {'id': str(ident)}
            if not kim.filo and not self._bagim(c, kim, a['id'], bag) and not self._arizasi(c, sub, a['id'], bag) and (not self._benim(c, kim, a['id']) or (a['id'], bag) in baskasinin(c, sub)): raise Forbidden('Bu araca dosya ekleyemezsiniz')
            if bag and not self._bag_var(c, a['id'], bag): raise Invalid('Dosyanın ekleneceği kayıt bu araçta bulunamadı')
            tur = text(d['tur'], 80)
            if tur not in SABIT_BELGE: self._tanim(c, 'belge', tur)
            if tek(c, f'SELECT count(*) AS n FROM {S}filo_dosya WHERE arac=%s', a['id'])['n'] >= 1000: raise Conflict('Bu araca en çok 1.000 dosya eklenebilir')
            no, veri = self.dosya.sifrele(c, 'veri:' + str(ident), icerik); ano, ad = self.dosya.sifrele(c, 'ad:' + str(ident), belge_adi(d['ad'], bicim).encode())
            c.execute(f'INSERT INTO {S}filo_dosya(id,arac,bag,tur,bicim,boyut,anahtar_no,veri,ad_anahtar_no,ad,ekleyen) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', (ident, a['id'], bag, tur, bicim, len(icerik), no, veri, ano, ad, sub)); self.store.audit(c, sub, 'filo:%d' % a['id'], 'filo.dosya')
        return {'id': str(ident)}

    @staticmethod
    def _bagim(c, kim, arac, bag):
        """Kendi görev formuna, kendi hasar bildirimine ya da kendi zimmetine dosya ekleyebilir ve onların dosyasını görebilir."""
        return bool(bag) and tek(c, f"""SELECT 1 FROM {S}filo_gorev WHERE no=%s AND arac=%s AND kisi=%s UNION ALL SELECT 1 FROM {S}filo_hasar WHERE no=%s AND arac=%s AND %s IN (bildiren,kullanan)
          UNION ALL SELECT 1 FROM {S}filo_zimmet WHERE no=%s AND arac=%s AND kisi=%s UNION ALL SELECT 1 FROM {S}filo_yakit WHERE 'YKT-'||id=%s AND arac=%s AND kim=%s LIMIT 1""", *(bag, arac, kim.sub) * 4) is not None

    @staticmethod
    def _arizasi(c, sub, arac, bag):
        """Kendi bildirdiği arızanın servis kaydına fotoğraf ekleyebilir; kaydın öteki belgelerini (fatura gibi) görmez."""
        return tek(c, f"SELECT 1 FROM {S}filo_gecmis WHERE kim=%s AND islem='arizaBildir' AND yanit->'dosya'->>'bag'=%s AND yanit->'dosya'->>'v'=%s LIMIT 1", sub, bag, str(arac)) is not None

    @staticmethod
    def _bag_var(c, arac, bag):
        no = ' UNION ALL '.join(f'SELECT 1 FROM {S}filo_{t} WHERE {a}=%s AND arac=%s' for t, a in (('servis', 'no'), ('zimmet', 'no'), ('gorev', 'no'), ('hasar', 'no'), ('islem', 'no'), ('ceza', 'tutanak_no'), ('yakit', "'YKT-'||id"), ('gider', "'GDR-'||id")))
        return tek(c, no + ' LIMIT 1', *(bag, arac) * 8) is not None

    def dosya_indir(self, sub, roller, k, ident):
        with self.store.tx() as c:
            kim = self._kim(c, sub, roller, k); f = tek(c, f'SELECT * FROM {S}filo_dosya WHERE id=%s', uuid(ident))
            if not f or (kim.surucu and f['ekleyen'] != sub and not self._bagim(c, kim, f['arac'], f['bag']) and (not self._benim(c, kim, f['arac']) or (f['arac'], f['bag']) in baskasinin(c, sub))): raise Missing('Dosya bulunamadı')
        return self.dosya.ad(f), f['bicim'], self.dosya.veri(f)


SABIT_BELGE = ('Zimmet fotoğrafı', 'İade fotoğrafı', 'Görev fotoğrafı', 'Ceza tutanağı', 'Hasar fotoğrafı', 'Servis fotoğrafı', 'İşlem belgesi', 'Gider belgesi', 'Yakıt fişi', 'İmzalı zimmet tutanağı')  # işlem pencerelerinin kendi yazdığı türler
TEKIL = {'filo_arac_plaka': 'Bu plaka zaten kayıtlı', 'filo_arac_sasi': 'Bu şasi numarası başka araçta kayıtlı', 'filo_servis_acik': 'Bu aracın zaten açık bir servis kaydı var', 'filo_gorev_arac_acik': 'Araç şu anda görevde', 'filo_gorev_kisi_acik': 'Açık bir göreviniz var', 'filo_ceza_no': 'Bu tutanak numarası zaten kayıtlı'}
SIG = ('karsi', 'tutanak', 'sigorta', 'dosya')
# işlem: (kimin yapabileceği, gövde alanları). herkes: sürücü yalnız kendi aracı ve kendi işi için; denetim işlemin içindedir.
ISLEMLER = {
    'aracYaz': ('filo', ('id', 's', 'plaka', 'ad', 'tip', 'yil', 'yakit', 'birim', 'km', 'aktif', 'sasi', 'motor', 'tescil', 'sahip', 'sahipAd', 'dn', 'not', 'muayene', 'sigorta', 'bakim')),
    'kmYaz': ('herkes', ('v', 'tarih', 'km')), 'yakit': ('herkes', ('v', 'tarih', 'km', 'cins', 'lt', 'tutar', 'dolu', 'ist')), 'gider': ('herkes', ('v', 'tur', 'tarih', 'tutar', 'not')),
    'tarihEkle': ('filo', ('v', 'tur', 'bitis', 'pol', 'sir', 'km')), 'tarihYenile': ('filo', ('id', 's', 'bitis', 'pol', 'sir', 'km', 'tutar')), 'sorumluAta': ('filo', ('id', 's', 'kisi', 'not')), 'sorumluYapti': ('herkes', ('id',)),
    'cezaYaz': ('filo', ('v', 'no', 'tarih', 'saat', 'ihlal', 'yer', 'tutar', 'odeme')), 'cezaOde': ('filo', ('id',)), 'kayitIptal': ('filo', ('k', 'id', 'neden')),
    'gorevBasla': ('herkes', ('v', 'km', 'tarih', 'saat', 'amac')), 'gorevBitir': ('herkes', ('id', 'km', 'tarih', 'saat', 'amac', 'not')),
    'islemYaz': ('herkes', ('v', 'tarih', 'b', 'ac')), 'telefonOnayla': ('filo', ('id', 's', 'kisi')), 'telefonKapat': ('filo', ('id', 's')),
    'servisAc': ('herkes', ('v', 'firma', 'neden', 'sikayet')), 'arizaBildir': ('herkes', ('v', 'yer', 'ac', 'durdu')), 'servisFirma': ('filo', ('id', 's', 'firma')), 'servisOnayla': ('onay', ('id', 's')), 'servisIptal': ('yonetim', ('id', 's', 'neden')), 'servisGonder': ('filo', ('id', 's', 'tarih', 'km', 'yakit', 'anahtar', 'ekip', 'sinir', 'hasar')),
    'servisAl': ('filo', ('id', 's', 'tarih', 'km', 'islem', 'parca', 'iscilik', 'diger', 'kdv', 'fatura', 'ftar', 'odeme', 'uneden', 'kontrol', 'snt', 'snk', 'kalan')), 'servisOde': ('filo', ('id', 's', 'fatura', 'ftar')), 'faturaDuzelt': ('filo', ('id', 's', 'fatura', 'ftar', 'parca', 'iscilik', 'diger', 'kdv', 'neden')),
    'hasarYaz': ('herkes', ('v', 'tur', 'tarih', 'saat', 'yer', 'ac', *SIG)), 'hasarGuncelle': ('filo', ('id', 's', 'durum', 'srv', 'sonuc', *SIG)), 'lastikYaz': ('filo', ('id', 's', 'v', 'ad', 'marka', 'tak', 'yer', 't')), 'lastikTak': ('filo', ('id', 's', 'yer')),
    'demirbasVer': ('filo', ('id', 's', 'v', 'tarih')), 'demirbasAktar': ('filo', ('id', 's', 'v', 'tarih')), 'demirbasIade': ('filo', ('id', 's', 'tarih', 'dur', 'not')),
    'zimmetVer': ('filo', ('v', 'kisi', 'tarih', 'km', 'mal', 'dem')), 'zimmetMalzeme': ('filo', ('id', 's', 'mal')), 'zimmetImza': ('filo', ('id', 's')), 'iadeAl': ('filo', ('id', 's', 'tarih', 'km', 'mal', 'dem')),
    'firmaEkle': ('filo', ('ad', 'tel', 'is')), 'tanimYaz': ('filo', ('liste', 'id', 's', 'ad', 'on', 'oto')), 'malzemeYaz': ('filo', ('id', 's', 'ad', 'adet', 'zor', 'on')), 'ayar': ('filo', ('s', 'gun', 'mail', 'km', 'kisi', 'sorumlular', 'onaycilar')),
}
