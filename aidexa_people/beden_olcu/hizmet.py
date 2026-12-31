"""Personel işlemleri. Her işlem tek veritabanı işlemidir; yetki, dağıtımın temsilciliğinden denetlenir (personel yalnız kendi temsilciliği, yönetici hepsi)."""
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json

from . import kurallar as K
from .aile import degistir, form_kaydet, form_oku, genel, secilen_noktalar
from .temel import Conflict, Forbidden, Invalid, Missing, boolean, shape, simdi, text, z
from .veri import Veri, coz, paketle

IS_AD = {'liste': 'Beden listesine ekleme', 'pdf': 'Dağıtım PDF', 'excel': 'Excel raporu', 'toplam': 'Beden toplam listesi', 'yeniden': 'Raporu yeniden oluşturma'}
KILAVUZ = json.loads((Path(__file__).parent / 'kilavuz.json').read_text(encoding='utf-8'))
ETIKET = {'ad': 'Ad Soyad', 'tel': 'Telefon', 'il': 'İl', 'ilce': 'İlçe', 'mah': 'Mahalle', 'nokta': 'Teslim Noktası'}
KANAL = {'': 'WhatsApp', 'SMS': 'SMS'}
KAPALI = 'Bu dağıtım kapalı. Değişiklik için önce yeniden açın.'
SILINDI = 'Bu dağıtımın aile bilgileri saklama süresi dolduğu için silindi. Yeni bir dağıtım açın.'


def yeni_anahtar(): return secrets.token_urlsafe(24)
def no_duz(no): return K.kck(' '.join(no.split()))
def ms(t): return int(t.timestamp() * 1000) if t else 0
def nokta_adi(n): return '%d · %s' % (n['no'], n['tr']) if n else ''


class Kim:
    """İşlemi yapan personel. birimler: görebildiği temsilcilikler [{id,name}]."""
    def __init__(self, sub, ad, yonetici, salt, birimler): self.sub, self.ad, self.yonetici, self.salt, self.birimler = sub, ad, yonetici, salt, birimler; self.ids = [b['id'] for b in birimler]


class Hizmet:
    def __init__(self, kapi, baslat=lambda ids: None): self.kapi, self.baslat = kapi, baslat

    def kim(self, v, sub, yonetici, salt=False):
        p = v.kisi(sub)
        if not p or not p['active'] or p['account_type'] != 'staff': raise Forbidden('Bu işlem için personel kaydı gerekli')
        if yonetici: b = v.yerler()
        else: y = v.yeri(p['unit_id']) if p['unit_id'] else None; b = [y] if y else []
        if not b: raise Forbidden('Personel kartınızda bir temsilcilik görünmüyor. Biriminiz tanımlanınca bu ekran açılır.')
        return Kim(sub, p['ad'], yonetici, salt, b)

    # ---------- okuma ----------
    def durum(self, sub, yonetici, dag=None, sonra=None, salt=False):
        """Ekranın kayıtları. dag: aileleri istenen dağıtım. sonra: yalnız bu andan sonra değişen aileler."""
        self.kapi.hazirla()
        with self.kapi.islem() as c: v = Veri(c); return self._durum(v, self.kim(v, sub, yonetici, salt), dag, sonra)

    def _durum(self, v, k, dag=None, sonra=None):
        su_an = datetime.now(timezone.utc); D = v.dagitimlar(k.ids); d = next((x for x in D if x['id'] == dag), None)
        if dag is not None and not d: raise Missing('Dağıtım bulunamadı')
        try: s = datetime.fromisoformat(sonra) if sonra else None
        except (TypeError, ValueError): raise Invalid('Geçersiz zaman') from None
        if s and not s.tzinfo: raise Invalid('Geçersiz zaman')
        A = v.aileler(dag, s and s - timedelta(seconds=15)) if d else []; G = v.gecmis([a['id'] for a in A])  # açık kalmış işlemlerin payı: 15 saniye
        return {'ben': {'ad': k.ad, 'yonetici': k.yonetici, 'salt': k.salt}, 'birimler': [{'id': str(b['id']), 'ad': b['name']} for b in k.birimler], 'an': su_an.isoformat(), 'tam': not s, 'dag': dag,
                'D': [self._dagitim(x) for x in D], 'A': [self._aile(a, G.get(a['id'], []), k.salt) for a in A], 'R': [self._rapor(r, not s or r['at'] >= s - timedelta(seconds=15)) for r in v.raporlar(dag)] if d else [],  # değişmeyen raporun listesi yeniden gönderilmez
                'N': [{**{x: n[x] for x in ('id', 'no', 'tr', 'ar', 'fa', 'so', 'il', 'ilce', 'adres', 'harita', 'aktif', 'sira')}, 'birim': str(n['birim'])} for n in v.noktalar(k.ids)],
                'J': [{'id': j['id'], 'tur': IS_AD[j['tur']], 'ilgili': j['ilgili'], 'durum': j['durum'], 'deneme': j['deneme'], 'zaman': z(j['updated_at']), 'sonuc': j['sonuc'], 'dosya': j['dosya_var']} for j in v.isler(k.ids)],
                'G': {str(b['id']): {**K.genel_varsayilan(b['name']), **(v.tanim('genel', b['id']) or {})} for b in k.birimler}, 'S': v.tanim('sozluk') or {}, 'B': v.tanim('beden') or K.beden_varsayilan(), 'K': (v.tanim('kilavuz') or {}).get('l') or KILAVUZ}

    @staticmethod
    def _dagitim(d):
        return {'id': d['id'], 'ad': d['ad'], 'birim': d['birim_ad'], 'birimId': str(d['birim']), 'tarih': z(d['created_at'])[:10], 'nokta': d['nokta_secen'], 'nk': d['noktalar'], 'ic': d['ic'], 'sure': str(d['sure']), 'durum': 'Açık' if d['acik'] else 'Kapalı',
                'kapanis': z(d['kapanis_at']), 'silinecek': z(d['silinecek_at'])[:10], 'silindi': z(d['silindi_at'])[:10], 'kapatan': d['kapatan_ad'] or '', 'mesaj': d['mesaj'], 'sms': d['sms'], 'hat': d['hatirlatma'], 'tesM': d['teslim_metni'], 'tes': d['teslim'], 'top': d['aktif'], 'gelen': d['gelen'], 'bek': d['bekleyen'], 'kon': d['kontrol']}

    def _aile(self, a, gecmis, salt=False):
        f = form_oku(self.kapi, a) or {'uyeler': []}
        return {'id': a['id'], 'dag': a['dagitim'], 'no': a['no'], 'ad': a['ad'], 'tel': a['tel'], 'il': a['il'], 'ilce': a['ilce'], 'mah': a['mah'], 'nokta': a['nokta'] or '', 'durum': a['durum'], 'uyeler': f['uyeler'], 'ek': {k: f.get(k, '') for k in ('uyruk', 'diger', 'altTel')}, 'riza': {'z': z(datetime.fromisoformat(f['riza']['at'])), 'metin': f['riza']['metin'], 'kim': f['riza']['kim']} if f.get('riza') else None,
                'kontrol': K.kontrol_adli(a['kontrol'], f['uyeler']), 'dil': a['dil'], 'elle': a['elle'], 'hazir': a['hazir'], 'mesaj': a['mesaj'], 'pdf': a['pdf'], 'acik': '%d gün' % a['acik_gun'] if a['acik_gun'] else '', 'yeniAdres': a['yeni_adres'], 'sab': a['metin'] or '',
                'bitis': ms(a['bitis']), 'gun': a['gun'] or 0, 'bagKapali': a['bag_kapali'], 'tk': '' if salt else a['anahtar'], 'hatN': a['hatirlatma'], 'tesH': a['teslim_hazir'], 'tesG': a['teslim_giden'],
                'gecmis': [{'z': z(g['at']), 'm': g['metin'], 'e': g['eski'], 'y': g['yeni'], 'kim': {'aile': 'Aile', 'sistem': 'Sistem'}.get(g['kaynak']) or g['ad'] or 'Personel'} for g in gecmis]}

    def _rapor(self, r, veri=True):
        return {'id': r['id'], 'dag': r['dagitim'], 'nokta': r['nokta'], 'z': z(r['at']), 'ids': r['ids'], 'kisi': r['kisi'], 'bozuk': r['bozuk'], **({'veri': self.rapor_verisi(r)['aileler']} if veri else {})}

    def rapor_verisi(self, r): return coz(self.kapi.coz(r['veri_anahtar'], r['veri'], 'beden_rapor', 'veri', str(r['dagitim'])))

    # ---------- işlemler ----------
    ISLEMLER = frozenset('dagitim_ekle dagitim_ayar dagitim_kapat dagitim_geri aile_ekle aile_yukle mesaj_hazirla mesaj_yenile mesaj_gonderildi toplu durum durum_yonetimi kontrol_tamam nokta_ata teslim_hazirla '
                         'yeniden_ac izin_kapat pdf_yap pdf_geri form elle_kaldir sifirla excel toplam ceviri is_yeniden kuyruk_kontrol nokta_yaz nokta_aktif beden_yaz sozluk_yaz genel_yaz kilavuz_yaz'.split())

    def islem(self, sub, yonetici, x, salt=False):
        """{islem, dag?, sonra?, veri} çalıştırır; ekranın güncel kayıtlarını ve işlemin sonucunu döndürür."""
        shape(x, ('islem', 'veri'), ('dag', 'sonra')); ad = x['islem']
        if not isinstance(ad, str) or ad not in self.ISLEMLER or not isinstance(x['veri'], dict): raise Invalid('Geçersiz işlem')
        if salt: raise Forbidden('Rolünüz salt okunur; bu işlemi yapamazsınız.')
        self.kapi.hazirla()
        with self.kapi.islem() as c:
            v = Veri(c); k = self.kim(v, sub, yonetici); ist = Istek(self.kapi, c, v, k); r = getattr(ist, ad)(x['veri']) or {}
            self.kapi.iz(c, sub, 'beden:' + str(r.get('dag') or x['veri'].get('dag') or '-'), ad)
            dag = r.get('dag') or x.get('dag'); out = {**self._durum(v, k, dag, None if r.get('dag') else x.get('sonra')), 'sonuc': r}
        self.baslat(ist.isler); return out

    # ---------- dosyalar ----------
    def is_dosyasi(self, sub, yonetici, i):
        with self.kapi.islem() as c:
            v = Veri(c); k = self.kim(v, sub, yonetici); j = v.is_(i)
            if not j or j['birim'] not in k.ids or j['dosya'] is None: raise Missing('Dosya bulunamadı ya da saklama süresi doldu')
            self.kapi.iz(c, sub, 'beden:%s' % (j['dagitim'] or '-'), 'dosya_indir'); return j['dosya_adi'], self.kapi.coz(j['dosya_anahtar'], j['dosya'], 'beden_is', 'dosya', str(j['id']))

    def rapor_dosyasi(self, sub, yonetici, i):
        from .pdf import rapor_pdf
        with self.kapi.islem() as c:
            v = Veri(c); k = self.kim(v, sub, yonetici); r = v.rapor(i); d = v.dagitim(r['dagitim']) if r else None
            if not d or d['birim'] not in k.ids: raise Missing('Rapor bulunamadı')
            x = self.rapor_verisi(r); self.kapi.iz(c, sub, 'beden:%d' % d['id'], 'rapor_indir')
        return rapor_adi(x['nokta'], r['at'], 'pdf'), rapor_pdf(x['aileler'], x['nokta'], z(r['at']), x['ic'], r['at'].year)


def rapor_adi(nokta, at, uzanti, on='GiyimRaporu'):
    return '%s_%s_%s.%s' % (on, re.sub(r'[^\w]+', '_', nokta).strip('_')[:60], at.astimezone(simdi().tzinfo).strftime('%Y%m%d_%H%M'), uzanti)


class Istek:
    """Tek isteğin işlemleri: v kayıtlar, k işlemi yapan, isler işlem bitince başlatılacak kuyruk işleri."""
    def __init__(self, kapi, c, v, k): self.kapi, self.c, self.v, self.k, self.isler = kapi, c, v, k, []

    def _birim(self, i):
        b = next((x for x in self.k.birimler if str(x['id']) == i), None)
        if not b: raise Forbidden('Bu temsilcilik için yetkiniz yok.')
        return b
    def _dag(self, x, kilit='SHARE', kapali=False):
        d = self.v.dagitim(x['dag'], kilit) if type(x.get('dag')) is int else None
        if not d or d['birim'] not in self.k.ids: raise Missing('Dağıtım bulunamadı')
        if d['silindi_at']: raise Conflict(SILINDI)
        if not d['acik'] and not kapali: raise Conflict(KAPALI)
        return d
    def _aileler(self, d, ids):
        if not isinstance(ids, list) or not 1 <= len(ids) <= 3000 or any(type(i) is not int for i in ids): raise Invalid('Aile seçiniz.')
        l = self.v.aile_kilitle(d['id'], ids)
        if len(l) != len(set(ids)): raise Missing('Aile bulunamadı')
        return l
    def _aile(self, x, *alan, **k): shape(x, ('dag', 'id', *alan)); d = self._dag(x, **k); return d, self._aileler(d, [x['id']])[0]
    def _yaz(self, a, alanlar, metin): degistir(self.v, a, alanlar, metin, 'personel', self.k.sub)
    def _is(self, d, tur, ilgili, veri): self.isler.append(self.v.is_ekle(d['birim'], d['id'], tur, ilgili, veri, self.k.sub))
    def _pdf_eskidi(self, a, nokta_degisti=False):
        """Hazır PDF'teki bilgi değişti: o PDF bu aile için geçersiz olur, aile sonraki PDF'e girer. Dağıtımdaki dosya yalnız noktası değişirse yeniden girer."""
        self.v.pdf_boz([a['id']]); return {'pdf': False} if nokta_degisti or a['durum'] not in K.KILIT else {}
    def _nk(self, nk, birim):
        N = [n for n in self.v.noktalar([birim]) if n['aktif']]
        if nk is None: return None
        if not isinstance(nk, list) or any(type(i) is not int for i in nk): raise Invalid('Geçersiz teslimat noktası')
        l = [n['id'] for n in N if n['id'] in nk]
        if not l: raise Invalid('En az bir teslimat noktası işaretleyiniz.')
        return None if len(l) == len(N) else l
    def _nokta(self, d, i):
        n = next((n for n in self.v.noktalar([d['birim']]) if n['id'] == i), None) if type(i) is int else None
        if not n: raise Invalid('Teslimat noktasını seçiniz.')
        return n

    # ---------- dağıtım ----------
    def dagitim_ekle(self, x):
        shape(x, ('ad', 'birim', 'nokta', 'nk', 'ic', 'sure')); b = self._birim(x['birim']); g = {**K.genel_varsayilan(b['name']), **(self.v.tanim('genel', b['id']) or {})}
        if not isinstance(x['ad'], str) or not x['ad'].strip(): raise Invalid('Dağıtımın adını yazınız.')
        if x['nokta'] not in ('aile', 'personel'): raise Invalid('Teslimat noktasını kimin belirleyeceğini seçiniz.')
        return {'dag': self.v.dagitim_ekle(dict(birim=b['id'], ad=text(x['ad'], 160), nokta_secen=x['nokta'], noktalar=self._nk(x['nk'], b['id']), ic=boolean(x['ic']), sure=K.tam(x['sure'], 1, 60),
                                                mesaj=g['mesaj'], sms=g['sms'], hatirlatma=g['hat'], teslim_metni=g['tes'], acan=self.k.sub))}
    def dagitim_ayar(self, x):
        shape(x, ('dag', 'nokta', 'nk', 'ic', 'sure', 'mesaj', 'sms', 'hat', 'tesM')); d = self._dag(x, 'UPDATE')
        if x['nokta'] not in ('aile', 'personel'): raise Invalid('Teslimat noktasını kimin belirleyeceğini seçiniz.')
        y = dict(nokta_secen=x['nokta'], noktalar=self._nk(x['nk'], d['birim'])); self._nokta_kalir({**d, **y})
        self.v.dagitim_yaz(d['id'], dict(**y, ic=boolean(x['ic']), sure=K.tam(x['sure'], 1, 60), mesaj=K.mesaj_metni('mesaj', x['mesaj']), sms=K.mesaj_metni('sms', x['sms']),
                                         hatirlatma=K.mesaj_metni('hat', x['hat']), teslim_metni=K.mesaj_metni('tes', x['tesM'])))
    def dagitim_kapat(self, x): shape(x, ('dag',)); d = self._dag(x, 'UPDATE'); self.v.dagitim_yaz(d['id'], dict(acik=False, kapanis_at=simdi(), kapatan=self.k.sub))
    def dagitim_geri(self, x): shape(x, ('dag',)); d = self._dag(x, 'UPDATE', True); self._nokta_kalir(d); self.v.dagitim_yaz(d['id'], dict(acik=True))

    # ---------- aile listesi ----------
    def _ekle(self, d, y, metin):
        i = self.v.aile_ekle(d['id'], y, no_duz(y['no']), yeni_anahtar())
        if i: self.v.gecmis_ekle(i, metin, '', 'Beklemede', 'personel', self.k.sub)
        return i
    def aile_ekle(self, x):
        shape(x, ('dag', 'no', 'ad', 'tel', 'il', 'ilce', 'mah')); d = self._dag(x)
        if not self._ekle(d, K.aile({k: x[k] for k in x if k != 'dag'}), 'Aile elle eklendi'): raise Conflict('Bu dosya no listede zaten var. Aynı aile ikinci kez eklenmez.')
    def aile_yukle(self, x):
        """Excel satırları. Ekran dosyayı okur ve farkları gösterir; burada her satır yeniden doğrulanır."""
        shape(x, ('dag', 'yeni', 'guncelle')); d = self._dag(x); s = {'eklenen': 0, 'guncellenen': 0, 'atlanan': 0}; N = {n['id']: n for n in secilen_noktalar(self.v, d)}
        if not all(isinstance(x[k], list) for k in ('yeni', 'guncelle')) or not 1 <= len(x['yeni']) + len(x['guncelle']) <= 1000: raise Invalid('Bir seferde en çok 1000 satır gönderilir.')
        def oku(r):
            y = K.aile(r); n = r.get('nokta')
            if n and d['nokta_secen'] == 'personel' and n in N: y['nokta'] = n
            return y
        for r in x['yeni']:
            try: i = self._ekle(d, oku(r), 'Aile listeye eklendi (Excel)')
            except Invalid: i = None
            s['eklenen' if i else 'atlanan'] += 1
        if x['guncelle']:
            if any(not isinstance(r, dict) or type(r.get('id')) is not int for r in x['guncelle']): raise Invalid('Geçersiz alanlar')
            A = {a['id']: a for a in self._aileler(d, [r['id'] for r in x['guncelle']])}
            for r in x['guncelle']:
                a = A[r['id']]
                try: y = oku({k: r[k] for k in r if k != 'id'})
                except Invalid: s['atlanan'] += 1; continue
                f = {k: y[k] for k in ETIKET if y.get(k) and y[k] != a[k]}
                if not f: s['atlanan'] += 1; continue
                ad = lambda k, b: nokta_adi(N.get(b)) or 'yok' if k == 'nokta' else b or 'boş'
                if a['pdf'] and f.keys() & {'ad', 'il', 'ilce', 'nokta'}: f.update(self._pdf_eskidi(a, 'nokta' in f))
                if 'ad' in f and a['kisi']:  # formdaki ilk kişi dosya sahibidir
                    u = form_oku(self.kapi, a); u['uyeler'][0]['ad'] = f['ad']; f['form_anahtar'], f['form'] = self.kapi.sifrele(self.c, 'beden_aile', 'form', str(a['id']), paketle(u))
                self._yaz(a, f, 'Bilgiler Excel ile güncellendi: ' + ', '.join('%s: %s → %s' % (ETIKET[k], ad(k, a[k]), ad(k, b)) for k, b in f.items() if k in ETIKET)); s['guncellenen'] += 1
        return s

    # ---------- mesajlar ----------
    def _nokta_var(self, d):
        """Noktayı ailenin seçtiği dağıtımda seçilecek nokta yoksa aile formu bitiremez; mesaj bu yüzden önceden durdurulur."""
        if d['nokta_secen'] == 'aile' and not secilen_noktalar(self.v, d): raise Conflict('Bu dağıtımda ailenin seçebileceği etkin teslimat noktası yok. Önce nokta ekleyin veya işaretleyin.')
    def _nokta_kalir(self, d):
        """Dağıtım değişirken formu bekleyen aile varsa seçilecek nokta da kalmalıdır."""
        if d['nokta_secen'] == 'aile' and self.v.form_bekleyen(d['id'], K.KILIT): self._nokta_var(d)
    def mesaj_hazirla(self, x):
        shape(x, ('dag', 'ids')); d = self._dag(x); l = [a for a in self._aileler(d, x['ids']) if not a['hazir'] and not a['mesaj'] and not a['kisi'] and a['durum'] != 'İptal']; self._nokta_var(d)
        for a in l: self._yaz(a, dict(hazir=True, metin=d['mesaj'], durum='Mesaj Hazırlandı' if a['durum'] == 'Beklemede' else a['durum']), 'Mesaj hazırlandı')
        return {'n': len(l)}
    def mesaj_yenile(self, x):
        shape(x, ('dag', 'ids')); d = self._dag(x); l = [a for a in self._aileler(d, x['ids']) if a['hazir'] and not a['mesaj'] and not a['kisi'] and a['durum'] != 'İptal' and a['metin'] != d['mesaj']]
        for a in l: self._yaz(a, dict(metin=d['mesaj']), 'Mesaj metni yenilendi')
        return {'n': len(l)}
    def mesaj_gonderildi(self, x):
        """Mesajı personel kendi telefonundan gönderir; burada yalnız gönderildi olarak işaretlenir."""
        d, a = self._aile(x, 'kanal', 'tip'); t = simdi(); kanal = KANAL.get(x['kanal']) if isinstance(x['kanal'], str) else None
        if not kanal or x['tip'] not in ('', 'hat', 'tes'): raise Invalid('Geçersiz işlem')
        if x['tip'] == 'tes':
            iz = K.teslim_izi(d['teslim'].get(str(a['nokta'])), next((n for n in self.v.noktalar([d['birim']]) if n['id'] == a['nokta']), None))
            if a['durum'] not in K.TESLIME_HAZIR or not iz or a['teslim_hazir'] != iz: raise Conflict('Teslim günü bilgisi değişti. Mesajı yeniden hazırlayın.')
            return self._yaz(a, dict(teslim_giden=iz), 'Teslim günü mesajı ' + kanal + ' ile gönderildi')
        if not K.gonderilir(a, t): raise Conflict('Bu ailenin formu gelmiş veya bağlantısı kapalı.')
        self._nokta_var(d)
        if x['tip'] == 'hat':
            if a['kisi'] or not a['mesaj']: raise Conflict('Bu aileye hatırlatma gönderilemez.')
            return self._yaz(a, dict(hatirlatma=a['hatirlatma'] + 1), 'Hatırlatma ' + kanal + ' ile gönderildi')
        self._yaz(a, dict(hazir=True, mesaj=True, metin=a['metin'] or d['mesaj'], bitis=a['bitis'] if a['bitis'] and not K.ilk_mesaj(a) else t + timedelta(days=a['gun'] or d['sure']), durum='Mesaj Gönderildi' if a['durum'] in ('Beklemede', 'Mesaj Hazırlandı') else a['durum']), 'Mesaj ' + kanal + ' ile gönderildi')

    # ---------- iptal, geri alma, bağlantı ----------
    def toplu(self, x):
        shape(x, ('dag', 'is', 'ids', 'neden'), ('gun',)); d = self._dag(x); nd = K.neden(x['neden']); t = simdi(); n = 0; tur = x['is']; gun = K.tam(x.get('gun'), 1, 60) if tur == 'ac' else 0
        if tur not in ('iptal', 'geri', 'kapa', 'ac'): raise Invalid('Geçersiz işlem')
        for a in self._aileler(d, x['ids']):
            if tur == 'iptal' and a['durum'] != 'İptal': self._yaz(a, dict(durum='İptal', acik_gun=None, pdf=False), 'İptal edildi: ' + nd); self.v.pdf_boz([a['id']])
            elif tur == 'geri' and a['durum'] == 'İptal':
                self._yaz(a, dict(durum=('Kontrol Gerekli' if a['kontrol'] else 'Form Alındı') if a['kisi'] else 'Mesaj Gönderildi' if a['mesaj'] else 'Mesaj Hazırlandı' if a['hazir'] else 'Beklemede'), 'İptal geri alındı: ' + nd)
                if a['durum'] == 'Form Alındı': self._is(d, 'liste', a['no'] + ' ' + a['ad'], {'aile': a['id']})
            elif tur == 'kapa' and K.bag_var(a) and not a['bag_kapali']: self._yaz(a, dict(bag_kapali=True), 'Form bağlantısı iptal edildi: ' + nd)
            elif tur == 'ac' and K.bag_var(a):  # iptal edilen bağlantı yeni anahtarla açılır, süresi dolan aynı anahtarla uzar
                y = dict(bag_kapali=False, gun=gun, bitis=t + timedelta(days=gun) if a['mesaj'] or a['acik_gun'] else None)
                if a['bag_kapali']: y['anahtar'] = yeni_anahtar()
                if a['bag_kapali'] and not a['acik_gun']: y.update(bitis=None, mesaj=False, durum='Mesaj Hazırlandı')
                self._yaz(a, y, 'Form bağlantısı %d gün açıldı: %s' % (gun, nd))
            else: continue
            n += 1
        if not n: raise Conflict('Seçilen dosyalar bu işleme uygun değil.')
        if tur == 'geri': self._nokta_kalir(d)
        return {'n': n}
    def yeniden_ac(self, x):
        d, a = self._aile(x, 'gun', 'neden'); gun = K.tam(x['gun'], 1, 60); nd = K.neden(x['neden'], 1)
        if not a['kisi'] or a['durum'] in K.KILIT: raise Conflict('Bu dosya "%s" durumunda olduğu için form yeniden açılamaz.' % a['durum'])
        self._nokta_var(d)
        y = dict(acik_gun=gun, hazir=True, bag_kapali=False, bitis=simdi() + timedelta(days=gun))
        if a['bag_kapali']: y['anahtar'] = yeni_anahtar()
        self._yaz(a, y, 'Form aileye %d gün yeniden açıldı: %s' % (gun, nd))
    def izin_kapat(self, x):
        d, a = self._aile(x)
        if not a['acik_gun']: raise Conflict('Form aileye açık değil.')
        self._yaz(a, dict(acik_gun=None), 'Düzenleme izni kapatıldı')

    # ---------- durum ve nokta ----------
    def _durum_ver(self, x, izinli):
        d = self._dag(x)
        if x['yeni'] not in izinli: raise Invalid('Geçersiz durum')
        l = [a for a in self._aileler(d, x['ids']) if K.durum_uygun(a, x['yeni'])]
        for a in l: self._yaz(a, dict(durum=x['yeni'], kontrol='', **({'acik_gun': None} if x['yeni'] in K.KILIT else {})), 'Durum: ' + x['yeni'])
        if not l: raise Conflict('Seçilen aileler bu duruma uygun değil.')
        return {'n': len(l)}
    def durum(self, x): shape(x, ('dag', 'ids', 'yeni')); return self._durum_ver(x, K.TOPLU_DURUM)
    def durum_yonetimi(self, x): shape(x, ('dag', 'ids', 'yeni')); return self._durum_ver(x, K.DUR[:12])
    def kontrol_tamam(self, x):
        d, a = self._aile(x)
        if a['durum'] != 'Kontrol Gerekli': raise Conflict('Bu dosya kontrol beklemiyor.')
        self._yaz(a, dict(durum='Form Dolduruldu', kontrol=''), 'Kontrol edildi')
    def nokta_ata(self, x):
        shape(x, ('dag', 'ids', 'nokta')); d = self._dag(x); n = self._nokta(d, x['nokta']) if x['nokta'] is not None else None; s = 0
        for a in self._aileler(d, x['ids']):
            if a['nokta'] == (n and n['id']): continue
            if a['pdf']: self.v.pdf_boz([a['id']])  # eski noktanın PDF'i artık bu aile için geçerli değil; aile yeni noktanın PDF'ine girebilir
            self._yaz(a, dict(nokta=n and n['id'], pdf=False), 'Teslimat noktası: ' + (nokta_adi(n) or 'belirlenmedi')); s += 1
        return {'n': s}
    def teslim_hazirla(self, x):
        shape(x, ('dag', 'nokta', 'gun', 'bas', 'bit')); d = self._dag(x, 'UPDATE'); n = self._nokta(d, x['nokta']); t = K.teslim(x['gun'], x['bas'], x['bit']); iz = K.teslim_izi(t, n)
        l = [a for a in self.v.aileler(d['id']) if a['nokta'] == n['id'] and a['durum'] in K.TESLIME_HAZIR and iz not in (a['teslim_hazir'], a['teslim_giden'])]
        if not l and d['teslim'].get(str(n['id'])) == t: raise Conflict('Hazırlanacak mesaj yok.')
        self.v.dagitim_yaz(d['id'], dict(teslim={**d['teslim'], str(n['id']): t}))
        for a in (self._aileler(d, [a['id'] for a in l]) if l else ()): self._yaz(a, dict(teslim_hazir=iz), 'Teslim günü mesajı hazırlandı: %s, %s - %s' % (K.uzun_gun(t['gun']), t['bas'], t['bit']))
        return {'n': len(l)}

    # ---------- form ----------
    def form(self, x):
        shape(x, ('dag', 'id', 'duzelt', 'neden', 'form')); d = self._dag(x); a = self._aileler(d, [x['id']])[0]; duz = boolean(x['duzelt'])
        if a['durum'] in K.KILIT: raise Conflict('Bu dosya "%s" durumunda olduğu için form düzeltilemez.' % a['durum'])
        if duz != bool(a['kisi']): raise Conflict('Bu ailenin formu az önce geldi. Kaydı yeniden açın.' if a['kisi'] else 'Düzeltilecek form yok.')
        self.isler.append(form_kaydet(self.kapi, self.c, self.v, d, a, x['form'], self.k.sub, K.neden(x['neden'], 1) if duz else False))
    def ceviri(self, x):
        """Ailenin kendi dilinde yazdığı açıklamanın Türkçesi; personel yazar."""
        d, a = self._aile(x, 'sira', 'metin'); f = form_oku(self.kapi, a)
        if not f or type(x['sira']) is not int or not 0 <= x['sira'] < len(f['uyeler']) or not f['uyeler'][x['sira']]['not']: raise Missing('Açıklama bulunamadı')
        f['uyeler'][x['sira']]['cev'] = text(x['metin'], 1000); no, ham = self.kapi.sifrele(self.c, 'beden_aile', 'form', str(a['id']), paketle(f))
        self._yaz(a, dict(form_anahtar=no, form=ham, **(self._pdf_eskidi(a) if a['pdf'] else {})), 'Açıklama Türkçeye çevrildi')
    def elle_kaldir(self, x):
        d, a = self._aile(x)
        if not a['elle']: raise Conflict('Bu dosya manuel giriş değil.')
        self._yaz(a, dict(elle=False), 'Manuel giriş işareti kaldırıldı')

    # ---------- raporlar ----------
    def pdf_yap(self, x):
        shape(x, ('dag', 'nokta')); d = self._dag(x, 'UPDATE'); n = self._nokta(d, x['nokta']); g = genel(self.v, d)
        ids = sorted(a['id'] for a in self.v.aileler(d['id']) if a['nokta'] == n['id'] and a['kisi'] and not a['pdf'] and a['durum'] not in ('Kontrol Gerekli', 'İptal'))[:g['pdf']]
        if not ids: raise Conflict("Bu noktada PDF'e girecek yeni form yok.")
        l = self._aileler(d, ids); veri = [{'id': a['id'], 'no': a['no'], 'ad': a['ad'], 'il': a['il'], 'ilce': a['ilce'], 'uyeler': form_oku(self.kapi, a)['uyeler']} for a in l]
        no, ham = self.kapi.sifrele(self.c, 'beden_rapor', 'veri', str(d['id']), paketle({'aileler': veri, 'nokta': '%s (%d)' % (n['tr'], n['no']), 'ic': d['ic']}))
        r = self.v.rapor_ekle(d['id'], n['id'], self.k.sub, sum(a['kisi'] for a in l), no, ham, ids)
        for a in l: self._yaz(a, dict(pdf=True, durum=a['durum'] if K.DUR.index(a['durum']) > 7 else 'Personele Aktarıldı'), "Dağıtım PDF'ine alındı")
        self._is(d, 'pdf', nokta_adi(n), {'rapor': r}); return {'n': len(l), 'rapor': r}
    def pdf_geri(self, x):
        d, a = self._aile(x, 'neden'); nd = K.neden(x['neden'])
        if not a['pdf'] or a['durum'] not in K.PDF_GERI: raise Conflict('Bu dosyanın PDF raporu geri alınamaz.')
        self._yaz(a, dict(durum='Form Alındı', pdf=False), 'PDF raporu geri alındı: ' + nd); self.v.pdf_boz([a['id']])
    def excel(self, x):
        shape(x, ('dag',), ('nokta',)); d = self._dag(x, kapali=True); n = self._nokta(d, x['nokta']) if x.get('nokta') is not None else None
        self._is(d, 'excel', nokta_adi(n) or d['ad'], {'nokta': n and n['id']})
    def toplam(self, x):
        shape(x, ('dag', 'cins', 'durum')); d = self._dag(x, kapali=True)
        if x['cins'] not in ('', 'FEMALE', 'MALE') or x['durum'] not in ('', 'kalan', 'hazir'): raise Invalid('Geçersiz seçim')
        self._is(d, 'toplam', d['ad'], {'cins': x['cins'], 'durum': x['durum']})
    def sifirla(self, x):
        shape(x, ('dag', 'kapsam')); d = self._dag(x)
        if x['kapsam'] not in ('yeni', 'hepsi'): raise Invalid('Geçersiz seçim')
        self._is(d, 'yeniden', d['ad'], {'kapsam': x['kapsam']})
    def is_yeniden(self, x):
        shape(x, ('id',)); j = self.v.is_(x['id']) if type(x['id']) is int else None
        if not j or j['birim'] not in self.k.ids: raise Missing('İş bulunamadı')
        if j['durum'] != 'Hata': raise Conflict('Bu iş yeniden başlatılamaz.')
        self.v.is_bitti(j['id'], 'Bekliyor', 'Yeniden deneniyor'); self.isler.append(j['id'])
    def kuyruk_kontrol(self, x): shape(x, ()); self.isler += [j['id'] for j in self.v.bekleyenler(K.genel_varsayilan()['deneme'], self.k.ids)]

    # ---------- tanımlar ----------
    def nokta_yaz(self, x):
        shape(x, ('id', 'birim', 'nokta')); o = K.nokta(x['nokta'])
        if x['id'] is None: return {'nokta': self.v.nokta_ekle(self._birim(x['birim'])['id'], o)}
        self.v.nokta_yaz(self._nokta_al(x['id'])['id'], o)
    def _nokta_al(self, i):
        n = self.v.nokta(i) if type(i) is int else None
        if not n or n['birim'] not in self.k.ids: raise Missing('Teslimat noktası bulunamadı')
        return n
    def nokta_aktif(self, x):
        shape(x, ('id', 'aktif')); n = self._nokta_al(x['id']); self.v.nokta_yaz(n['id'], dict(aktif=boolean(x['aktif'])))
        if n['aktif'] and not x['aktif']:  # açık dağıtımın son noktası kapatılırsa bağlantısı elinde olan aile formu gönderemez
            for d in self.v.dagitimlar([n['birim']]):
                if d['acik'] and d['nokta_secen'] == 'aile' and (d['noktalar'] is None or n['id'] in d['noktalar']) and not secilen_noktalar(self.v, d) and self.v.form_bekleyen(d['id'], K.KILIT): raise Conflict('"%s" dağıtımında ailelerin seçebileceği başka nokta yok. Önce başka bir nokta ekleyin veya dağıtımı kapatın.' % d['ad'])
    def genel_yaz(self, x): shape(x, ('birim', 'veri')); self.v.tanim_yaz('genel', self._birim(x['birim'])['id'], K.genel(x['veri']), self.k.sub)
    def beden_yaz(self, x):
        shape(x, ('liste', 'l')); self.v.tanim_kilitle(); b = self.v.tanim('beden') or K.beden_varsayilan(); y = K.beden_liste(x['liste'], x['l'])
        if {i['k'] for i in b[x['liste']]} - {i['k'] for i in y}: raise Invalid('Beden silinmez, pasif yapılır.')
        self.v.tanim_yaz('beden', None, {**b, x['liste']: y}, self.k.sub)
    def sozluk_yaz(self, x):
        shape(x, ('anahtar', *K.DILLER)); self.v.tanim_kilitle(); s = self.v.tanim('sozluk') or {}
        if not isinstance(x['anahtar'], str) or not re.fullmatch(r'[TYO]:[A-Za-z0-9_]{1,60}', x['anahtar'], re.A) or len(s) > 600: raise Invalid('Geçersiz yazı')
        self.v.tanim_yaz('sozluk', None, {**s, x['anahtar']: {k: K.cok_satir(x[k], 1500) for k in K.DILLER}}, self.k.sub)
    def kilavuz_yaz(self, x):
        shape(x, ('id', 'b', 'm')); self.v.tanim_kilitle(); l = (self.v.tanim('kilavuz') or {}).get('l') or KILAVUZ; y = {'b': text(x['b'], 160), 'm': K.cok_satir(x['m'], 4000)}
        if x['id'] is None: l = [*l, {'id': max((i['id'] for i in l), default=0) + 1, **y}]
        elif not any(i['id'] == x['id'] for i in l): raise Missing('Başlık bulunamadı')
        else: l = [{**i, **y} if i['id'] == x['id'] else i for i in l]
        self.v.tanim_yaz('kilavuz', None, {'l': l}, self.k.sub)
