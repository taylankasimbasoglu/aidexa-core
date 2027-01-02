"""EXA-114: Belge Koçan işlemleri. Ekrandan tek istek biçimi gelir: {islem, tur, rol, …}; her işlem yetkisini, kapsamını ve kuralını burada denetler.

Kişi birden çok birimde görevli olabilir (K-79); `rol` hangi göreviyle çalıştığını söyler ve yalnız kendi görevleri arasından kabul edilir.
Bütün yazmalar tek kilitle sıraya girer. Aynı `islem` kimliği ikinci kez gelirse yeniden yapılmaz, ilk sonuç döner.
"""
import base64

from ..arsiv.hizmet import dizi, evet, gunu, iso, metin, sec, tam
from ..bordro import buyuk
from ..db import uuid, vekaleten
from ..domain import Conflict, Forbidden, Invalid, Missing, today
from ..isg_yonetim import yetki
from ..yetki_kapi import KURUM
from . import kurallar as K
from .akis import Talepler, akis_durum
from .ayar import Ayarlar, ayar_durum
from .kayit import Kayitlar, kayit_durum, kayit_girer, yaprak_yaz, zimmetlim
from .veri import Depo

UYGULAMA = 'serial-document-control'  # katalogdaki uygulama; sayfayı açan yetkiyle aynıdır
SAYFA = '/belge-kocan'
YETKI_YOK = 'Bu işlem için belge koçan rolünüzün yetkisi yok'
ROL_YOK = 'Size Belge Koçan Yönetimi’nde bir rol verilmemiş. Rolü Admin, Tanımlar › Roller ve kişiler bölümünden verir.'
SATIR, KOCAN_SINIR = 1000, 20000


class Oturum:
    """Tek isteğin okuduğu tanımlar, kişinin görevi ve ortak denetimler."""
    def __init__(self, c, store, sub, roller, k, rol=None):
        self.v, self.c, self.store, self.sub, self.bugun = Depo(c), c, store, sub, today()
        _, self.salt, self.kapsam, self.z = yetki(roller, k, UYGULAMA)
        self.birimler, self.merkez = self.v.birimler(); self.kisiler = self.v.kisiler(); self.ayar = self.v.ayarlar()
        self.turler = {t['id']: t for t in self.v.liste('tur')}; self.depolar = {t['id']: t for t in self.v.liste('depo')}; self.atamalar = self.v.liste('rol')
        self.tablo = K.tablo(self.ayar.get('yetki')); self.ad = (self.kisiler.get(sub) or {}).get('ad') or self.v.adi(sub) or 'Yönetici'
        L = [{'id': a['id'], 'rol': a['rol'], 'birim': a['birim']} for a in self.atamalar if a['kisi'] == sub and sub in self.kisiler]
        if 'portal-admin' in roller and not any(a['rol'] == 'gm.adm' for a in L): L.insert(0, {'id': 0, 'rol': 'gm.adm', 'birim': self.merkez})
        L.sort(key=lambda a: list(K.ROL).index(a['rol']) if a['rol'] != 'gm.adm' else -1)
        self.gorevler = [a for a in L if self._kapsamda(a)]
        if L and not self.gorevler: raise Forbidden(KURUM)
        if rol is not None and not any(a['id'] == rol for a in self.gorevler): raise Forbidden('Bu görev size ait değil ya da kaldırılmış')
        g = next((a for a in self.gorevler if a['id'] == rol), None) or next(iter(self.gorevler), None)
        self.gorev = g; self.rol = g and g['rol']; self.birim = g and g['birim']; self.yapi = self.rol and self.rol.split('.')[0]

    def _kapsamda(self, a):
        """Portal yetki düzeni kişiyi belirli birimlerle sınırlıyorsa modüldeki görevi o sınırı aşamaz."""
        return self.kapsam is None or a['rol'] not in (*K.KURUM, 'gm.by', 'gm.mud') and a['birim'] in self.kapsam

    # ---- yetki
    def duzey(self, ekran): return self.tablo[ekran][self.rol] if self.rol else ''
    def iste(self, ekran):
        if self.z.red: raise Forbidden(self.z.red)
        if self.duzey(ekran) != 'i': raise Forbidden(YETKI_YOK)
    def gorur(self, *ekranlar):
        if not any(self.duzey(e) for e in ekranlar): raise Forbidden(YETKI_YOK)
    @property
    def kim(self): return K.ROL[self.rol] + ' · ' + self.ad if self.rol else self.ad

    def sahip_mi(self, t):
        """K-48: müdürlüğün Belge Yöneticisi ve müdürü yalnız kendi müdürlüğünün belgelerini yönetir; üst birimdeki görev alttakileri kapsar."""
        x, n = t['sahip'], 0
        while x and n < 50:
            if x == self.birim: return True
            x, n = self.birimler[x]['ust'] if x in self.birimler else None, n + 1
        return False
    def tur_gorur(self, t): return self.rol not in ('gm.by', 'gm.mud') or self.sahip_mi(t)

    def kosul(self):
        """Görülebilen koçanlar (K-06): SQL koşulu ve değerleri."""
        if self.rol in K.KURUM: return 'true', ()
        if self.rol in K.ALT: return '(k.zimmet_kisi=%s OR k.zimmet_kisi IS NULL AND k.zimmet_birim=%s)', (self.sub, self.birim)
        if self.yapi == 'gm': return '(k.tur=ANY(%s) OR k.zimmet_kisi=%s)', ([t['id'] for t in self.turler.values() if self.sahip_mi(t)], self.sub)
        y = self.birimler[self.birim]['yer']; L = [b['id'] for b in self.birimler.values() if b['yer'] == y]
        return '(k.zimmet_birim=ANY(%s) OR k.zimmet_birim IS NULL AND d.birim=ANY(%s))', (L, L)

    # ---- kişi, birim, depo
    def bad(self, b): return self.birimler[b]['ad'] if b in self.birimler else '—'
    def birim_sec(self, d, ad='birim', mesaj='Birim seçin'):
        v = d.get(ad)
        try: v = uuid(v)
        except (Invalid, TypeError, ValueError, AttributeError): raise Invalid(mesaj) from None
        b = self.birimler.get(v)
        if not b or not b['aktif']: raise Invalid('Birim bulunamadı ya da kapalı')
        return b
    def kisi_sec(self, d, ad, bos=True):
        v = d.get(ad)
        if not v and bos: return None
        if not isinstance(v, str) or v not in self.kisiler: raise Invalid('Kişi, İnsan Kaynakları’ndaki çalışanlar arasından seçilir')
        return v
    def tanim(self, L, d, ad, mesaj):
        v = d.get(ad)
        if type(v) is not int or v not in L: raise Invalid(mesaj)
        return L[v]
    def depo_of(self, birim): return next((p for p in self.depolar.values() if p['aktif'] and p['birim'] == birim), None)
    def harf(self, kod): return self.ayar.get('harf', {}).get(kod, kod)
    def yeni_no(self, kod): return K.belge_no(self.harf(kod), self.bugun, self.v.sira(kod, self.bugun.year))

    # ---- iz ve bildirim
    def iz(self, tur, kayit, islem, birim=None): self.v.hareket(tur, kayit, islem, birim, self.kim, self.sub)
    def bildir(self, roller, birimler, anahtar, baslik, metin_, ekran):
        L = {a['kisi'] for a in self.atamalar if a['rol'] in roller and a['birim'] in birimler and a['kisi'] in self.kisiler}; L.discard(self.sub)
        self.v.bildir(L, anahtar, baslik, metin_, ekran)
    def ustler(self, b):
        out = []
        while b and len(out) < 50: out.append(b); b = self.birimler[b]['ust'] if b in self.birimler else None
        return out


def _numara(d, ad, mesaj):
    """Sıra no yazıldığı gibi gelir; baştaki sıfırlar numaranın parçasıdır."""
    v = d.get(ad)
    if type(v) is int: v = str(v)
    if not isinstance(v, str) or not v.strip().isascii() or not v.strip().isdigit() or not 0 < len(v.strip()) <= 15 or int(v) < 1: raise Invalid(mesaj)
    return v.strip()


def _satir(o, d, t, gorulen):
    """Bir satırdaki aralığı denetler; (seri, hane, koçanlar) döndürür. gorulen: aynı istekte daha önce gelen aralıklar."""
    s = K.sayim(t); seri = buyuk(metin(d, 'seri', 10)); son_seri = d.get('son_seri')
    if not K.SERI.fullmatch(seri): raise Invalid(f"{t['ad']}: seri yalnız harflerden oluşur, en çok 10 harf")
    if son_seri is not None and buyuk(metin(d, 'son_seri', 10)) != seri: raise Invalid(f"{t['ad']}: ilk ve son {s} aynı seride olmalı. Seri değişiyorsa ayrı satırda girin.")
    a, b = _numara(d, 'ilk', f"{t['ad']}: ilk {s} sıra no girilmedi"), _numara(d, 'son', f"{t['ad']}: son {s} sıra no girilmedi"); ilk, son = int(a), int(b)
    try: n = K.aralik(t, ilk, son)
    except ValueError as e: raise Invalid(f"{t['ad']}: {e}") from None
    if n > KOCAN_SINIR: raise Invalid(f"{t['ad']}: bir seferde en çok {KOCAN_SINIR} {s} girilir")
    hane = len(a) if a[0] == '0' else len(b) if b[0] == '0' else max(len(a), 1)
    c = next((x for x in gorulen if x[0] == t['id'] and x[1] == seri and x[2] <= son and x[3] >= ilk), None)
    if c: raise Invalid(f"{t['ad']}: {K.numara(seri, ilk, hane)} – {K.numara(seri, son, hane)} aralığı listede ikinci kez var")
    c = o.v.cakis(t['id'], seri, ilk, son)
    if c: raise Conflict(f"{t['ad']}: {K.numara(c['seri'], c['ilk'], c['hane'])} – {K.numara(c['seri'], c['son'], c['hane'])} stoklarda zaten kayıtlı")
    gorulen.append((t['id'], seri, ilk, son)); return seri, hane, K.parcala(t, ilk, son)


class Islemler(Talepler, Kayitlar, Ayarlar):
    # ---- stok girişi (K-05, K-06)
    def giris(self, o, d):
        o.iste('stok-girisi'); karar, tarih = metin(d, 'karar_no', 60, 'Yön.Kur. Kararı girilmedi'), gunu(d, 'karar_tarih', 'Karar Tarihi GG.AA.YYYY biçiminde olmalı')
        if tarih > o.bugun: raise Invalid('Karar Tarihi bugünden sonra olamaz')
        yer = None if d.get('yer') is None else o.birim_sec(d, 'yer', 'Şube seçin')
        if yer and (yer['yapi'] != 'sube' or yer['yer'] != yer['id']): raise Invalid('Stok girişi Genel Merkez’e ya da bir şubeye yapılır')
        if o.yapi == 'sube' and (not yer or yer['id'] != o.birimler[o.birim]['yer']): raise Forbidden('Yalnız kendi şubenize stok girişi yapabilirsiniz')
        gorulen, grup = [], {}
        for x in dizi(d, 'satirlar', 100):
            if not isinstance(x, dict): raise Invalid('Satır geçersiz')
            t = o.tanim(o.turler, x, 'belge', 'Belge türü tanımlarda yok')
            if not t['aktif']: raise Invalid(t['ad'] + ' kullanımda değil')
            if not o.tur_gorur(t): raise Forbidden(f"{t['ad']} başka bir müdürlüğün belgesi")
            if not yer and not t['sahip']: raise Invalid(f"{t['ad']}: sahibi olan müdürlük Tanımlar › Belge türleri bölümünde seçilmedi")
            b = yer['id'] if yer else t['sahip']; p = o.depo_of(b)
            if not p: raise Invalid(f'{o.bad(b)} için depo tanımlı değil. Önce Tanımlar › Depolar bölümünde tanımlayın.')
            grup.setdefault(p['id'], []).append((t, *_satir(o, x, t, gorulen)))
        yeni, ozet = [], []
        for pid, L in grup.items():
            p = o.depolar[pid]; no = o.yeni_no('S'); g = o.v.ekle('giris', no=no, depo=pid, karar_no=karar, karar_tarih=tarih, devir=False, tarih=o.bugun, kim=o.kim, kisi=o.sub)
            o.v.kocan_ekle([(t['id'], seri, a, b, hane, g, pid, 'Stokta', b - a + 1, None, None, None) for t, seri, hane, K_ in L for a, b in K_])
            m = ', '.join(f"{t['ad']}: {len(K_)} {K.sayim(t)}" for t, _, _, K_ in L); o.iz('Stok girişi', no, f"{p['ad']} · {m} · Yön.Kur. Kararı {karar}", p['birim']); yeni.append(no); ozet.append(f"{p['ad']}: {no}")
            sube = yer is not None; o.bildir(('sube.sby', 'sube.bm', 'sube.sm') if sube else ('gm.by', 'gm.mud'), o.ustler(p['birim']) if not sube else [b['id'] for b in o.birimler.values() if b['yer'] == p['birim']],
                                             f'{o.islem}:giris:{pid}', f"Belgeler {'şube' if sube else 'GM'} stoğuna alındı", f'{no} · {m}', 'kocan-belge-listesi')
        return 'Belgeler stoklara eklendi · ' + ' · '.join(ozet), yeni

    def giris_iptal(self, o, d):
        """Yanlış girilen stok: yalnız Admin ve yalnız o girişin hiçbir koçanı hareket görmemişse. Numara silinmez, kayıt iptal olarak kalır."""
        o.iste('stok-girisi')
        if o.rol != 'gm.adm': raise Forbidden('Stok girişini yalnız Admin iptal eder')
        r = next(iter(o.v.satirlar('giris', 'no=%s', metin(d, 'no', 20, 'Giriş seçin'))), None); s = metin(d, 'sebep', 1000, 'İptal sebebi zorunlu')
        if not r or r['iptal']: raise Missing('Stok girişi bulunamadı ya da zaten iptal edilmiş')
        x = o.v.bir("SELECT count(*) FILTER(WHERE k.depo<>g.depo OR k.zincir<>'{}' OR k.yolda IS NOT NULL OR k.iade IS NOT NULL OR k.dip IS NOT NULL OR EXISTS(SELECT 1 FROM aidexa_people.bky_transfer_kocan t WHERE t.kocan=k.id) OR EXISTS(SELECT 1 FROM aidexa_people.bky_iade_kalem i WHERE i.kocan=k.id) OR EXISTS(SELECT 1 FROM aidexa_people.bky_kullanim u WHERE u.kocan=k.id)) AS n,count(*) AS hepsi FROM aidexa_people.bky_kocan k JOIN aidexa_people.bky_giris g ON g.id=k.giris WHERE k.giris=%s", r['id'])
        if x['n']: raise Conflict(f"Bu girişin {x['n']} koçanı transfer edilmiş ya da kullanılmış; giriş iptal edilemez")
        o.v.c.execute('DELETE FROM aidexa_people.bky_kocan WHERE giris=%s', (r['id'],)); o.v.degis('giris', r['id'], iptal=s, iptal_kim=o.kim); o.iz('Stok girişi', r['no'], f"İptal edildi · {x['hepsi']} koçan/paket stoktan çıkarıldı · {s}", o.depolar[r['depo']]['birim']); return r['no'] + ' iptal edildi'

    # ---- eldeki koçanların Excel'den bir kez aktarımı
    def devir(self, o, d):
        L = self._devir(o, d); h = [(n, m) for n, _, m in L if m]
        if h: raise Invalid(f"{len(h)} satırda hata var; hiçbir satır aktarılmadı. {h[0][0] + 1}. satır: {h[0][1]}")
        grup = {}
        for _, r, _ in L: grup.setdefault((r['depo'], r['karar_no'], r['karar_tarih']), []).append(r)
        yeni, n = [], 0
        for (pid, karar, tarih), R in grup.items():
            no = o.yeni_no('S'); g = o.v.ekle('giris', no=no, depo=pid, karar_no=karar, karar_tarih=tarih, devir=True, tarih=o.bugun, kim=o.kim, kisi=o.sub); yeni.append(no)
            for r in R:
                z = r['zimmet_birim']; o.v.kocan_ekle([(r['tur'], r['seri'], a, b, r['hane'], g, pid, 'Aktif' if z else 'Stokta', b - a + 1 if r['kalan'] is None else r['kalan'], z, r['zimmet_kisi'], o.bugun if z else None) for a, b in r['kocan']]); n += len(r['kocan'])
            o.iz('Devir', no, f"{o.depolar[pid]['ad']} · {len(R)} satır, {sum(len(r['kocan']) for r in R)} koçan/paket" + (f' · Yön.Kur. Kararı {karar}' if karar else ' · karar numarası yok'), o.depolar[pid]['birim'])
        return f'{n} koçan ve paket aktarıldı', yeni

    def _devir(self, o, d):
        """Her satır için (sıra, kayıt, hata)."""
        o.iste('tanimlar'); out, gorulen = [], []; turler = {t['ad_anahtar']: t for t in o.turler.values()}; depolar = {p['ad_anahtar']: p for p in o.depolar.values() if p['aktif']}
        sicil = {str(p['sicil']).upper(): p for p in o.kisiler.values() if p['sicil']}; adlar = {}
        for b in o.birimler.values():
            if b['aktif']: adlar.setdefault(K.sade(b['ad']), []).append(b); adlar.setdefault(K.sade(b['kod']), []).append(b)
        for n, x in enumerate(dizi(d, 'satirlar', SATIR), 1):
            r, hata = None, ''
            try:
                if not isinstance(x, dict): raise Invalid('Satır geçersiz')
                t = turler.get(K.sade(metin(x, 'belge', 120, 'Belge türü boş')))
                if not t: raise Invalid('Belge türü tanımlarda yok')
                p = depolar.get(K.sade(metin(x, 'depo', 120, 'Depo boş')))
                if not p: raise Invalid('Depo tanımlarda yok')
                karar = metin(x, 'karar_no', 60); tarih = gunu(x, 'karar_tarih', 'Karar tarihi GG.AA.YYYY biçiminde olmalı') if x.get('karar_tarih') else None
                if karar and not tarih: raise Invalid('Karar numarası yazılınca karar tarihi de yazılır')
                if tarih and tarih > o.bugun: raise Invalid('Karar tarihi bugünden sonra olamaz')
                zb, zk = metin(x, 'zimmet_birim', 200), metin(x, 'zimmet_sicil', 40).upper(); B = adlar.get(K.sade(zb), []) if zb else []; B = list({b['id']: b for b in B}.values())
                if zb and not B: raise Invalid('Zimmetli birim, İnsan Kaynakları’ndaki birimler arasında yok')
                if len(B) > 1: raise Invalid('Bu adda birden çok birim var; birim kodunu yazın')
                if zk and zk not in sicil: raise Invalid('Bu sicil numarasıyla çalışan yok')
                if zk and not zb: raise Invalid('Zimmetli kişi yazılınca zimmetli birim de yazılır')
                seri, hane, kocan = _satir(o, x, t, gorulen); kalan = x.get('kalan')
                if kalan is not None:
                    if not zb: raise Invalid('Kalan yaprak yalnız zimmetli koçan için yazılır')
                    if len(kocan) > 1: raise Invalid(f"Kullanılmaya başlanmış {K.sayim(t)} ayrı satıra yazılır")
                    kalan = tam(x, 'kalan', f"Kalan yaprak 1 ile {t['adet']} arasında olmalı", 1, t['adet'])
                r = {'tur': t['id'], 'depo': p['id'], 'karar_no': karar, 'karar_tarih': tarih, 'seri': seri, 'hane': hane, 'kocan': kocan, 'kalan': kalan, 'zimmet_birim': B[0]['id'] if B else None, 'zimmet_kisi': sicil[zk]['subject'] if zk else None}
            except (Invalid, Conflict) as e: hata = str(e)
            out.append((n, r, hata))
        return out

    # ---- belge türü (K-27, K-47)
    def belge_turu(self, o, d):
        o.iste('tanimlar'); i = tam(d, 'id', 'Belge türü geçersiz', bos=True); e = o.turler.get(i) if i is not None else None
        if i is not None and not e: raise Missing('Belge türü bulunamadı')
        ad = metin(d, 'ad', 120, 'Belge adı zorunlu'); b = o.birim_sec(d, 'sahip', 'Sahibi olan müdürlüğü seçin'); bicim = sec(d, 'bicim', K.NUSHA); nusha = sec(d, 'nusha', K.NUSHA[bicim], 'Nüsha, belgenin biçimine uymuyor'); adet = tam(d, 'adet', 'Adet 1 ile 10000 arasında bir tam sayı olmalı', 1, 10000)
        if b['yapi'] != 'gm' or b['id'] == o.merkez: raise Invalid('Belgenin sahibi bir Genel Merkez müdürlüğüdür')
        if any(t['id'] != i and t['ad_anahtar'] == K.sade(ad) for t in o.turler.values()): raise Conflict('Bu adla bir belge türü zaten var')
        r = {'ad': ad, 'ad_anahtar': K.sade(ad), 'sahip': b['id'], 'bicim': bicim, 'nusha': nusha, 'adet': adet, 'aktif': evet(d, 'aktif'), 'iade': sec(d, 'iade', ('gm', 'yapi')) if 'iade' in d else e['iade'] if e else 'yapi'}
        if e and o.v.turde_kocan(i):
            if (bicim, adet) != (e['bicim'], e['adet']): raise Conflict('Bu türde kayıtlı koçan var; biçim ve adet değişmez. Farklı koçan için yeni belge türü ekleyin.')
            if b['id'] != e['sahip'] and e['sahip']: raise Conflict('Bu türde kayıtlı koçan var; sahibi olan müdürlük değişmez')
        if e: o.v.degis('tur', i, **r)
        else: i = o.v.ekle('tur', **r)
        o.iz('Tanım', i, f"Belge türü {'düzenlendi' if e else 'eklendi'} · {ad} · {b['ad']} · {bicim} · {nusha} · {adet}", b['id']); return ad + ' kaydedildi'

    def kullanan(self, o, d):
        o.iste('tanimlar'); t = o.tanim(o.turler, d, 'id', 'Belge türü bulunamadı'); L = []
        for v in dizi(d, 'birimler', 500, True):
            b = o.birim_sec({'birim': v})
            if b['id'] not in L: L.append(b['id'])
        o.v.kullanan_yaz(t['id'], L); o.iz('Tanım', t['id'], f"{t['ad']} belgesini kullanan birimler: " + (', '.join(o.bad(b) for b in L) or 'yok')); return t['ad'] + ' için kullanan birimler kaydedildi'

    # ---- depo
    def depo(self, o, d):
        o.iste('tanimlar'); i = tam(d, 'id', 'Depo geçersiz', bos=True); e = o.depolar.get(i) if i is not None else None
        if i is not None and not e: raise Missing('Depo bulunamadı')
        b = o.birimler[e['birim']] if e else o.birim_sec(d); ad = metin(d, 'ad', 120, 'Depo adı zorunlu'); s, s2, aktif = o.kisi_sec(d, 'sorumlu'), o.kisi_sec(d, 'sorumlu2'), evet(d, 'aktif')
        if not e and (b['id'] == o.merkez or b['yapi'] != 'gm' and b['yer'] != b['id']): raise Invalid('Depo bir Genel Merkez müdürlüğüne, şubeye ya da temsilciliğe aittir')
        if s and s == s2: raise Invalid('Sorumlu ile alt sorumlu aynı kişi olamaz')
        if any(p['id'] != i and p['ad_anahtar'] == K.sade(ad) for p in o.depolar.values()): raise Conflict('Bu adla bir depo zaten var')
        if aktif and any(p['id'] != i and p['aktif'] and p['birim'] == b['id'] for p in o.depolar.values()): raise Conflict(b['ad'] + ' için açık bir depo zaten var')
        if e and e['aktif'] and not aktif and o.v.depoda_kocan(i): raise Conflict('Bu depoda zimmetlenmemiş koçan var; depo kapatılamaz')
        r = {'ad': ad, 'ad_anahtar': K.sade(ad), 'sorumlu': s, 'sorumlu2': s2, 'aktif': aktif}
        if e: o.v.degis('depo', i, **r)
        else: i = o.v.ekle('depo', birim=b['id'], **r)
        o.iz('Tanım', i, f"Depo {'düzenlendi' if e else 'eklendi'} · {ad}", b['id']); return ad + ' kaydedildi'

    # ---- roller ve kişiler (K-96)
    def rol_ver(self, o, d):
        o.iste('tanimlar'); s = o.kisi_sec(d, 'kisi', False); r = sec(d, 'verilen', K.ROL, 'Rol seçin')
        if r in K.KURUM: b = o.birimler[o.merkez] if o.merkez else None
        else: b = o.birim_sec(d)
        if not b: raise Invalid('Genel Merkez birimi İnsan Kaynakları’nda bulunamadı')
        y = r.split('.')[0]
        if b['yapi'] != y: raise Invalid(f'{K.ROL[r]} rolü {K.YAPI[y]} birimine verilir')
        if y == 'gm' and r not in K.KURUM and b['id'] == o.merkez: raise Invalid('Müdürlük ya da birim seçin')
        if r in K.YERLI and b['yer'] != b['id']: raise Invalid(f'{K.ROL[r]} rolü {K.YAPI[y].lower()} biriminin kendisine verilir')
        if any((a['kisi'], a['rol'], a['birim']) == (s, r, b['id']) for a in o.atamalar): raise Conflict('Bu kişide bu rol zaten var')
        o.v.ekle('rol', kisi=s, rol=r, birim=b['id'], updated_by=o.sub); ad = o.kisiler[s]['ad']; o.iz('Rol', s, f"{ad} · {K.YAPI[y]} {K.ROL[r]} · {b['ad']} · verildi", b['id']); return f'{ad}: {K.ROL[r]} rolü verildi'

    def rol_al(self, o, d):
        o.iste('tanimlar'); i = tam(d, 'id', 'Rol kaydı geçersiz'); a = next((x for x in o.atamalar if x['id'] == i), None)
        if not a: raise Missing('Rol kaydı bulunamadı')
        if a['kisi'] == o.sub and a['rol'] == 'gm.adm' and o.gorev['id'] == i: raise Conflict('Şu an kullandığınız Admin görevini kendiniz kaldıramazsınız')
        ad = (o.kisiler.get(a['kisi']) or {}).get('ad') or o.v.adi(a['kisi']) or '—'; o.v.rol_sil(i); o.iz('Rol', a['kisi'], f"{ad} · {K.ROL[a['rol']]} · {o.bad(a['birim'])} · kaldırıldı", a['birim']); return f"{ad}: {K.ROL[a['rol']]} rolü kaldırıldı"

    # ---- rol yetkileri ve ayarlar
    def yetkiler(self, o, d):
        o.iste('rol-yetkileri'); T = d.get('tablo')
        if not isinstance(T, dict) or set(T) != set(K.EKRAN) or any(not isinstance(T[e], dict) or set(T[e]) != set(K.ROL) for e in T): raise Invalid('Yetki tablosu eksik')
        fark = {}
        for e in K.EKRAN:
            for r in K.ROL:
                v = T[e][r]
                if v not in ('', 'g', 'i'): raise Invalid('Yetki değeri geçersiz')
                if v == K.varsayilan(e, r): continue
                if K.sabit(e, r): raise Invalid(f'{K.ROL[r]} rolünün bu ekrandaki yetkisi değişmez')
                if r == 'gm.den' and v == 'i': raise Invalid('Denetmen yalnız görür')
                fark.setdefault(e, {})[r] = v
        o.v.ayar_yaz('yetki', fark, o.sub); o.iz('Ayar', 'yetki', f'Rol yetkileri kaydedildi · varsayılandan farklı {sum(map(len, fark.values()))} hücre'); return 'Rol yetkileri kaydedildi'

    def asgari(self, o, d):
        o.iste('ayarlar'); b = o.birim_sec(d); D = d.get('degerler'); a = dict(o.ayar.get('asgari', {})); y = {}
        if not isinstance(D, dict) or not all(isinstance(k, str) and k.isdigit() and int(k) in o.turler for k in D): raise Invalid('Belge türü geçersiz')
        for k in D:
            n = tam(D, k, 'Asgari stok 0 ya da daha büyük bir tam sayı olmalı', 0, 100000, True)
            if n: y[k] = n
        a[str(b['id'])] = y
        if not y: a.pop(str(b['id']))
        o.v.ayar_yaz('asgari', a, o.sub); o.iz('Ayar', 'asgari', f"{b['ad']} asgari stok: " + (', '.join(f"{o.turler[int(k)]['ad']} {n}" for k, n in y.items()) or 'boş'), b['id']); return b['ad'] + ' için asgari stok kaydedildi'

    def numara(self, o, d):
        o.iste('ayarlar'); k = sec(d, 'kod', K.SAYAC); h = buyuk(metin(d, 'harf', 3, 'Harf zorunlu')); n = tam(d, 'sonraki', 'Sonraki numara 1 ile 9999 arasında olmalı', 1, 9999); yil = o.bugun.year; son = o.v.sayac(yil).get(k, 0)
        if not h.isalpha(): raise Invalid('Harf alanına yalnız harf yazılır')
        if any(o.harf(x) == h for x in K.SAYAC if x != k): raise Conflict(f'{h} harfi başka bir kayıtta kullanılıyor')
        if n <= son: raise Conflict(f'Bu yıl {son:04d} numarasına kadar verildi; sonraki numara bundan büyük olmalı')
        a = {**o.ayar.get('harf', {}), k: h}; o.v.ayar_yaz('harf', {x: v for x, v in a.items() if x != v}, o.sub)
        if n - 1 != son: o.v.sayac_yaz(k, yil, n - 1)
        o.iz('Ayar', 'numara', f'{K.SAYAC[k]}: harf {h}, sonraki numara {n:04d}'); return K.SAYAC[k] + ' kaydedildi'


ISLEM = {k: getattr(Islemler(), k) for k in dir(Islemler) if not k.startswith('_')}


def alicilar(o):
    """İç transferde teslim alabilecek kişiler; yalnız depodan sorumlu görevlere gönderilir."""
    if o.rol not in (*K.DEPOCU, 'gm.mud', 'gm.adm'): return []
    y = o.birimler[o.birim]['yer'] if o.birim in o.birimler and o.yapi != 'gm' else None
    return [{'kisi': a['kisi'], 'ad': o.kisiler[a['kisi']]['ad'], 'rol': K.ROL[a['rol']], 'birim': str(a['birim'])} for a in o.atamalar if a['kisi'] in o.kisiler and a['rol'] not in K.KURUM and a['rol'].split('.')[0] == o.yapi and (not y or o.birimler[a['birim']]['yer'] == y)]


def durum(o):
    """Ekranın ihtiyaç duyduğu her şey; yalnız kişinin görevinin görebildiği kayıtlar."""
    ben = {'ad': o.ad}; B = o.birimler
    gorev = [{'id': a['id'], 'rol': a['rol'], 'ad': K.ROL[a['rol']], 'yapi': K.YAPI[a['rol'].split('.')[0]], 'birim': str(a['birim']) if a['birim'] else None, 'birimAd': o.bad(a['birim'])} for a in o.gorevler]
    if not o.rol: return {'ben': ben, 'gorevler': [], 'gorev': None, 'neden': ROL_YOK}
    adm = o.rol == 'gm.adm'; kosul, a = o.kosul(); L = o.v.kocanlar(kosul, *a); say = o.v.sayilar(kosul, *a)
    if not any(o.duzey(e) for e in ('kocan-belge-listesi', 'genel-durum', 'giden-transferler', 'giden-transferler-temsilcilik', 'rapor-birim-bazli-stok')): L = [r for r in L if o.duzey('zimmetli' if r['zimmet_birim'] else 'zimmetsiz') or r['zimmet_kisi'] == o.sub]
    bir = lambda x: str(x) if x else None
    d = {'ben': ben, 'gorevler': gorev, 'gorev': o.gorev['id'], 'neden': o.z.red, 'bugun': iso(o.bugun), 'yetki': {e: o.tablo[e][o.rol] for e in K.EKRAN}, 'tablo': o.tablo, 'yapi': o.yapi, 'yer': bir(B[o.birim]['yer']) if o.birim in B else None,
         'turler': [{'id': t['id'], 'ad': t['ad'], 'sahip': bir(t['sahip']), 'bicim': t['bicim'], 'nusha': t['nusha'], 'adet': t['adet'], 'aktif': t['aktif'], 'iade': t['iade'], 'girer': o.tur_gorur(t)} for t in o.turler.values()],
         'depolar': [{'id': p['id'], 'ad': p['ad'], 'birim': bir(p['birim']), 'sorumlu': p['sorumlu'] if adm else None, 'sorumlu2': p['sorumlu2'] if adm else None, 'aktif': p['aktif']} for p in o.depolar.values()],
         'birimler': [{'id': str(b['id']), 'ad': b['ad'], 'kod': b['kod'], 'ust': bir(b['ust']), 'yapi': b['yapi'], 'yer': bir(b['yer']), 'aktif': b['aktif'], 'merkez': b['id'] == o.merkez} for b in B.values()],
         # tür, seri, ilk, son, hane, depo, durum, kalan, zimmet birimi, zimmetli kişi, zimmet tarihi, giriş tarihi, giriş no, kimlik, süren transfer, süren iade, dibin iade edildiği depo, (kullanılan, iptal, zayi, onay bekleyen), kişinin kendi zimmeti, kayıt girebilir
         'kocan': [[r['tur'], r['seri'], r['ilk'], r['son'], r['hane'], r['depo'], r['durum'], r['kalan'], bir(r['zimmet_birim']), r['zimmet_ad'], iso(r['zimmet_tarih']), iso(r['tarih']), r['no'], r['id'], r['yolda'], r['iade'], r['dip'], say.get(r['id'], (0, 0, 0, 0)), zimmetlim(o, r), r['durum'] == 'Aktif' and kayit_girer(o, r)] for r in L]}
    no = {r['no'] for r in L}; d['girisler'] = {r['no']: [iso(r['tarih']), r['karar_no'], iso(r['karar_tarih']), r['depo'], r['kim'], r['devir'], r['iptal'], r['iptal_kim']] for r in o.v.liste('giris') if r['no'] in no or adm and r['iptal']}
    d['asgari'] = o.ayar.get('asgari', {}) if o.rol not in K.ALT else {}
    d |= {'kullanan': {str(k): [str(x) for x in v] for k, v in o.v.kullanan().items()}, 'alicilar': alicilar(o)} | akis_durum(o) | kayit_durum(o) | ayar_durum(o)
    if adm:
        s = o.v.sayac(o.bugun.year)
        d |= {'kisiler': [{'id': p['subject'], 'ad': p['ad'], 'unvan': p['unvan'] or '', 'birim': bir(p['birim']), 'sicil': p['sicil'] or ''} for p in o.kisiler.values()],
              'atamalar': [{'id': x['id'], 'kisi': x['kisi'], 'ad': (o.kisiler.get(x['kisi']) or {}).get('ad') or o.v.adi(x['kisi']), 'rol': x['rol'], 'birim': bir(x['birim']), 'calisan': x['kisi'] in o.kisiler} for x in o.atamalar],
              'numaralar': [{'kod': k, 'ad': v, 'harf': o.harf(k), 'sonraki': s.get(k, 0) + 1} for k, v in K.SAYAC.items()],
              'varsayilan': K.tablo(), 'sabit': {e: [r for r in K.ROL if K.sabit(e, r)] for e in K.EKRAN}}
    return d


class BelgeKocan:
    def __init__(self, store): self.store = store

    @staticmethod
    def _gorev(v):
        if v in (None, ''): return None
        if isinstance(v, str) and v.isascii() and v.isdigit() and len(v) < 10: return int(v)
        if type(v) is int and 0 <= v < 2 ** 31: return v
        raise Invalid('Görev geçersiz')

    def oku(self, sub, roller, k, gorev=None):
        with self.store.tx() as c:
            try: return durum(Oturum(c, self.store, sub, roller, k, self._gorev(gorev)))
            except Forbidden as e:
                if gorev in (None, '') or 'size ait değil' not in str(e): raise
                return durum(Oturum(c, self.store, sub, roller, k))  # saklanan görev bu sırada kaldırılmış

    def islem(self, sub, roller, k, d):
        ident, ad, g = uuid(d.get('islem')), d.get('tur'), self._gorev(d.get('gorev'))
        if not isinstance(ad, str) or ad not in ISLEM: raise Invalid('İşlem tanınmıyor')
        with self.store.tx() as c:
            o = Oturum(c, self.store, sub, roller, k, g); o.v.kilit(); once = o.v.once(ident, sub)
            if once and once['ad'] != ad: raise Conflict('İşlem kimliği başka bir işlemde kullanılmış')
            if not once:
                if not o.rol: raise Forbidden(ROL_YOK)
                if o.z.red: raise Forbidden(o.z.red)
                if o.z.kaynak: vekaleten.set({'kisiler': o.z.vekaleten(None), 'n': 0})
                o = Oturum(c, self.store, sub, roller, k, g)  # tanımlar kilit alındıktan sonra yeniden okunur
                o.islem = ident; s = ISLEM[ad](o, d); m, yeni = s if isinstance(s, tuple) else (s, []); once = {'sonuc': {'mesaj': m, 'yeni': yeni}}
                o.v.bitti(ident, sub, ad, once['sonuc']); self.store.audit(c, sub, 'belge-kocan:' + str(ident), 'belge-kocan.' + ad)
                o = Oturum(c, self.store, sub, roller, k, g)
            return {**once['sonuc'], 'durum': durum(o)}

    def yapraklar(self, sub, roller, k, gorev, bas, son):
        """Dönemin onaylı kullanım, iptal ve zayi kayıtları; yalnız görevin gördüğü koçanlar."""
        with self.store.tx() as c:
            o = Oturum(c, self.store, sub, roller, k, self._gorev(gorev)); a, b = gunu({'t': bas}, 't', 'Başlangıç tarihi geçersiz'), gunu({'t': son}, 't', 'Bitiş tarihi geçersiz')
            if not o.rol: raise Forbidden(ROL_YOK)
            if b < a: raise Invalid('Bitiş tarihi başlangıçtan önce olamaz')
            kosul, x = o.kosul(); return {'satirlar': [yaprak_yaz(o, r) for r in o.v.yapraklar("u.onay='onay' AND u.tarih BETWEEN %s AND %s AND (u.kisi=%s OR " + kosul + ')', a, b, sub, *x)][:100000]}

    def logo(self, sub, roller, k, gorev=None):
        with self.store.tx() as c:
            o = Oturum(c, self.store, sub, roller, k, self._gorev(gorev)); v = o.ayar.get('logo')
            if not o.rol or not v: raise Missing('Kurum logosu yüklenmemiş')
            return base64.b64decode(v['veri']), v['tip']

    def cikti(self, sub, roller, k, d):
        """Yazdırılan, PDF ya da Excel olarak alınan çıktı denetim izine yazılır (K-76)."""
        with self.store.tx() as c:
            o = Oturum(c, self.store, sub, roller, k, self._gorev(d.get('gorev'))); ad, bicim = metin(d, 'ad', 200, 'Çıktı adı yok'), sec(d, 'bicim', ('Yazdır', 'PDF', 'Excel'))
            if not o.rol: raise Forbidden(ROL_YOK)
            o.iz('Çıktı', ad, bicim, o.birim); return {'tamam': True}

    def denetle(self, sub, roller, k, d):
        """Excel dosyasının satırları: kayıt yazmadan hatalarıyla."""
        ne = Islemler()._aktar if d.get('ne') == 'kullanim' else Islemler()._devir
        with self.store.tx() as c: return {'hatalar': [h for _, _, h in ne(Oturum(c, self.store, sub, roller, k, self._gorev(d.get('gorev'))), d)]}
