"""Ana sayfadaki bildirimler (GRV-K25–K28): Görevler, Takvim, Sosyal ve Yönetim bildirimlerini tek listede gruplar.

Kendi kaydı yoktur; her bildirim kendi yerinde durur ve orada okundu sayılır. "Görevlere ekle" ile açılan görevin numarası
kişiden ve bildirimden üretilir; böylece aynı bildirim iki kez göreve dönüşmez ve ayrıca kayıt tutmak gerekmez.

KAR-062: aynı liste bütün modüllerdeki ortak zili besler (portal/marka/zil.js). Kişinin ayarı (susturma, kapalı gruplar, haber kartı) ve
"Sonra hatırlat" kayıtları bildirim_ayar ve bildirim_ertele tablolarındadır. Onay bekleyen ve geciken işler ("acil") kapatılamaz.
Yeni bir modül bildirimini `ekler` ile verir: grup, ad, liste(sub) -> {okunmamis, satirlar} ve okundu(sub, anahtar ya da None, okundu).
"""
import hashlib
import logging
import re
from datetime import datetime, timedelta
from uuid import UUID, uuid5
import psycopg
from .domain import Conflict, Invalid, Missing, TZ, boolean, shape
from .gorevler import aidexa as gorevler
from .gorevler import kurallar as K
from .hassas import Kapali

AD_ALANI = UUID('6f0c5f0e-3f0b-5c55-9d0a-0b7f3c1e2a68')
GRUP = {'gorevler': 'Görevler', 'takvim': 'Takvim', 'sosyal': 'Sosyal', 'yonetim': 'Yönetim'}
ADRES = '/benim-sayfam?ekran=gorevler'
SINIR, DENEME, ACIKLAMA = 100, 5, 'Bildirimden eklendi: '
ACIL_OLAY = frozenset({'kabul_bekliyor', 'amir_onayi_bekliyor', 'tamamlama_onayi_bekliyor', 'gecikme'})
ACIL_TAKVIM = frozenset({'leave_manager', 'notice_approval', 'document', 'notice_reminder', 'notice_late'})
IK_TAKVIM = frozenset({'leave_manager', 'leave_deputy', 'hr_reminder', 'hr_report', 'performance', 'document', 'instruction_review'})
IK_TALEP = (('izin', 'izin talebi', 'leave_request', "status='pending' AND manager_status IS DISTINCT FROM 'pending'"), ('aile', 'aile bilgisi değişikliği', 'family_request', "status='pending'"),
            ('belge', 'belge talebi', 'document_request', "status IN ('received','preparing')"), ('iletisim', 'iletişim bilgisi değişikliği', 'contact_request', "status='pending'"))
SUS = ('saat', 'bugun', 'yarin')
tr = lambda g: g.strftime('%d.%m.%Y') if g else ''


GIZLI = 'Görme yetkiniz olmayan bir görev'


def gorev_metni(b):
    """Adı görülemeyen görevde "görev görevini" yerine "bir görevi" yazılır."""
    m = re.sub(GIZLI + ' görevi(nin|nde|ni|ne|)', lambda e: GIZLI + {'ni': 'i', 'nde': 'de', 'nin': 'in', 'ne': 'e', '': ''}[e[1]], _metin(b))
    return m[:1] + m[1:].replace('Görme yetkiniz', 'görme yetkiniz')


def _metin(b):
    """gorevler/ekran/onay.js içindeki metinlerin ana sayfadaki kısa karşılığı; olaylar aynıdır (test denetler)."""
    k, x = b['kim'] or 'Kayıt yok', f"“{b['baslik']}”" if b['gorev'] or b['tur'] == 'davet' else GIZLI
    z = ' '.join(filter(None, (tr(b['gun']), b.get('saat'))))
    if b['olay'].startswith('oto_') and b['olay'][4:] in K.DURUM: return f'{x} “{K.DURUM[b["olay"][4:]]}” durumuna geçti' 
    return {
        'davet': f'{k} sizi {x} etkinliğine davet etti · {z}', 'davet_zaman': f'{x} etkinliğinin zamanı değişti: {z} · yanıtınız yeniden bekleniyor', 'davet_yer': f'{x} etkinliğinin yeri değişti · {z}',
        'davet_iptal': f'{x} etkinliği iptal edildi ({k})', 'davet_cikarildi': f'{x} etkinliğinin katılımcı listesinden çıkarıldınız ({k})',
        'kabul_bekliyor': f'{k} size {x} görevini verdi · kabulünüz bekleniyor', 'atandi': f'{k} size {x} görevini verdi', 'amir_onayi_bekliyor': f'{x} Kritik görevi size bağlı birine geldi · amir onayınız bekleniyor',
        'tamamlama_onayi_bekliyor': f'{k} {x} görevini tamamladı · onayınız bekleniyor', 'tamamlandi': f'{k} {x} görevini tamamladı', 'tamamlama_onaylandi': f'{x} tamamlama onayı verildi, görev kapandı', 'verdigin_kapandi': f'Verdiğiniz {x} görevi tamamlandı',
        'geri_gonderildi': f'{x} onaylanmadı, geri gönderildi', 'kabul_edildi': f'{k} {x} görevini kabul etti', 'amir_onayladi': f'{x} için amir onayı verildi', 'geri_cevrildi': f'{x} geri çevrildi ({k})', 'amir_onaylamadi': f'{x} için amir onayı verilmedi ({k})',
        'tekrar_acilamadi': f'{x} yinelenen görevinin sıradaki kopyası açılamadı: sorumlusu artık çalışmıyor', 'sira_sizde': f'{x} görevinde aşama sırası sizde', 'asamalar_bitti': f'{x} görevinin tüm aşamaları tamamlandı',
        'izleyen_eklendi': f'{k} sizi {x} görevine izleyen olarak ekledi', 'oto_yeni': f'{x} görevi oluşturuldu', 'yaklasan': f'{x} görevinin son tarihi yarın ({tr(b["gun"])})', 'gecikme': f'{x} görevinin süresi doldu (son tarih {tr(b["gun"])})',
        'takildi': f'{x} Takılı durumda', 'hatirlatici': f"Hatırlatıcı: {b['baslik'] or x}",
    }.get(b['olay'], f'{x} görevinde değişiklik var')


def takvim_modul(k): return 'İnsan Kaynakları' if k in IK_TAKVIM or k.startswith('notice_') else 'İş Sağlığı ve Güvenliği' if k.startswith('isg') else 'Takvim'


def an(): return datetime.now(TZ)


def bitis(tur, simdi=None):
    """'saat': bir saat sonra · 'bugun': günün sonu · 'yarin': yarın 08.00 (İstanbul saati)."""
    s = simdi or an()
    if tur == 'saat': return s + timedelta(hours=1)
    return (s + timedelta(days=1)).replace(hour=8 if tur == 'yarin' else 0, minute=0, second=0, microsecond=0)


class Merkez:
    def __init__(self, store, takvim, kutu, hatirlat, sosyal, anahtar, gorev=None, ekler=(), ik=False):
        """gorev: yeni Görevler hizmeti; kapalıysa None (o zaman eski görev bildirimleri gösterilir, "Görevlere ekle" çıkmaz)."""
        self.store, self.takvim, self.kutu, self.hatirlat, self.sosyal, self.anahtar, self.gorev = store, takvim, kutu, hatirlat, sosyal, anahtar, gorev; self.ik = ik
        self.ekler = {e.grup: e for e in ekler}; self.grup = {**{g: a for g, a in GRUP.items() if g != 'yonetim'}, **{g: e.ad for g, e in self.ekler.items()}, 'yonetim': GRUP['yonetim']}

    @staticmethod
    def kimlikler(sub, grup, anahtar): return [uuid5(AD_ALANI, '\n'.join((sub, grup, anahtar, str(n)))) for n in range(DENEME)]

    def _gorevler(self, sub):
        """Yeni Görevler'in bildirimleri; modül kapalıysa ya da tabloları henüz kurulmadıysa None."""
        if not self.gorev: return None
        try: r = self.gorev.bildirimler(sub)
        except gorevler.HazirDegil: return None
        return {'okunmamis': r['okunmamis'], 'satirlar': [{'anahtar': str(b['id']), 'metin': gorev_metni(b), 'baslik': b['baslik'] or gorev_metni(b), 'tur': K.BILDIRIM[b['tur']], 'simge': b['tur'], 'zaman': b['at'], 'okundu': b['okundu'], 'acil': b['olay'] in ACIL_OLAY, 'modul': 'Görevler',
                                                          'gorev_no': b['gorev'], 'adres': ADRES + '#gorev-' + str(b['gorev']) if b['gorev'] else ADRES, 'son': b['gun'] if b['tur'] == 'davet' else None} for b in r['items']]}

    def _satirlar(self, sub, yonetici):
        kisi = self.store.snapshot(sub); personel = kisi.get('status') == 'linked' and (kisi.get('profile') or {}).get('type') == 'staff'; out, acik, yeni = {}, None, None
        if personel:
            s = self.sosyal.snapshot(sub); acik = s['openTasks']; yeni = self._gorevler(sub); eski = [n for n in s['notifications'] if n['key'].startswith('task:')]
            satir = lambda n, tur, simge: {'anahtar': n['key'], 'metin': n['text'], 'baslik': n['text'], 'ek': ' · '.join(filter(None, (n.get('sender'), n.get('body')))), 'tur': tur, 'simge': simge, 'zaman': n['date'], 'okundu': n['read'], 'acil': n['text'].startswith('Onayınızı bekleyen'), 'modul': 'Görevler' if simge == 'atama' else 'Benim Sayfam'}
            out['gorevler'] = yeni or {'okunmamis': sum(not n['read'] for n in eski), 'satirlar': [{**satir(n, 'Görev', 'atama'), 'adres': ADRES} for n in eski]}
            t, n = self.kutu.sync(sub, lambda: self.hatirlat(self.takvim.snapshot(sub=sub), kisi.get('prefs', {})), with_count=True)
            out['takvim'] = {'okunmamis': n, 'satirlar': [{'anahtar': r['key'], 'metin': f"{r['title']} · {tr(r['starts'])}", 'baslik': r['title'], 'tur': 'Takvim', 'simge': 'takvim', 'zaman': r['created_at'], 'okundu': bool(r['read_at']), 'son': r['starts'], 'acil': r['kind'] in ACIL_TAKVIM, 'modul': takvim_modul(r['kind'])} for r in t]}
            diger = [n for n in s['notifications'] if not n['key'].startswith('task:')]
            out['sosyal'] = {'okunmamis': sum(not n['read'] for n in diger), 'satirlar': [satir(n, 'Duyuru' if n['key'].startswith('announcement:') else 'Sosyal', 'sosyal') for n in diger]}
            for g, e in self.ekler.items():
                x = e.liste(sub); out[g] = {'okunmamis': x['okunmamis'], 'satirlar': [{'acil': False, 'modul': e.ad, 'baslik': s['metin'], 'tur': e.ad, 'simge': g, **s} for s in x['satirlar']]}
        if yonetici:
            with self.store.tx() as c: y = self.anahtar.bildirimler(c, sub); ik = self._ik_bekleyen(c) if self.ik else []
            out['yonetim'] = {'okunmamis': len(y) + len(ik), 'satirlar': ik + [{'anahtar': str(r['id']), 'metin': r['message'], 'baslik': r['message'], 'tur': 'Şifreli bilgiler', 'simge': 'yonetim', 'zaman': r['created_at'], 'okundu': False, 'adres': '/admin#sifreli', 'acil': False, 'modul': 'Yönetim'} for r in y]}
        return out, acik, yeni is not None

    @staticmethod
    def _ik_bekleyen(c):
        """İK'nın sırasındaki talepler, tür başına tek satır; talep sonuçlanınca satır kendiliğinden kalkar. Kişi adı ve talebin içeriği yazılmaz."""
        out = []
        for k, ad, tablo, kosul in IK_TALEP:
            r = c.execute(f'SELECT count(*) AS n,max(created_at) AS zaman,(array_agg(id ORDER BY created_at DESC,id))[1] AS son FROM aidexa_people.{tablo} WHERE {kosul}').fetchone()
            if r['n']: m = f"{r['n']} {ad} İK onayı bekliyor"; out.append({'anahtar': f"ik-{k}:{r['son']}", 'metin': m, 'baslik': m, 'tur': 'Onay kutusu', 'simge': 'onay', 'zaman': r['zaman'], 'okundu': False, 'adres': '/insan-kaynaklari/bildirimler', 'acil': True, 'modul': 'İnsan Kaynakları'})
        return out

    def ayar(self, sub):
        with self.store.tx() as c: return self._ayar(c, sub)

    @staticmethod
    def _ayar(c, sub):
        r = c.execute('SELECT sus,sus_tur,kapali,kart FROM aidexa_people.bildirim_ayar WHERE subject=%s', (sub,)).fetchone() or {'sus': None, 'sus_tur': None, 'kapali': [], 'kart': True}
        suruyor = bool(r['sus'] and r['sus'] > an()); return {'sus': r['sus'] if suruyor else None, 'susTur': r['sus_tur'] if suruyor else None, 'kapali': list(r['kapali']), 'kart': r['kart']}

    def _duzen(self, sub, out):
        """Kapatılan grupların acil olmayan satırlarını ve ertelenenleri çıkarır; süresi dolan erteleme, okunmamışsa o saatte yeniden gelmiş sayılır."""
        with self.store.tx() as c:
            ayar = self._ayar(c, sub); ertele = {(r['grup'], r['anahtar']): r['bitis'] for r in c.execute('SELECT grup,anahtar,bitis FROM aidexa_people.bildirim_ertele WHERE subject=%s', (sub,)).fetchall()}
        simdi = an(); gun = simdi.date()
        for g, x in out.items():
            kalan, gizli = [], 0
            for s in x['satirlar']:
                b = ertele.get((g, s['anahtar']))
                if b and b > simdi and not s['okundu'] or g in ayar['kapali'] and not s['acil']: gizli += not s['okundu']; continue
                if b and not s['okundu'] and b <= simdi: s['zaman'] = b
                s['acil'] = s['acil'] and (not s['okundu'] or s['zaman'].astimezone(TZ).date() == gun); kalan.append(s)
            x['satirlar'] = kalan; x['okunmamis'] = sum(not s['okundu'] for s in kalan) if g in ayar['kapali'] else max(0, x['okunmamis'] - gizli)
        ayar['kapali'] = [g for g in ayar['kapali'] if g in self.grup]; return ayar

    def _durumlar(self, sub, out):
        """Her satır için: 'eklendi' (bu bildirimden açılmış görevi var), 'gorevim' (zaten kendi görevi) ya da 'yok'."""
        no = {(g, s['anahtar']): self.kimlikler(sub, g, s['anahtar']) for g, x in out.items() for s in x['satirlar']}
        aranan = [i for l in no.values() for i in l] + [s['gorev_no'] for s in out['gorevler']['satirlar'] if s.get('gorev_no')]
        with self.store.tx() as c: benim = {r['id'] for r in c.execute("SELECT id FROM aidexa_people.staff_task WHERE id=ANY(%s) AND assignee=%s AND status<>'cancelled'", (aranan, sub)).fetchall()}
        for g, x in out.items():
            for s in x['satirlar']: s['gorev'] = 'eklendi' if benim & set(no[g, s['anahtar']]) else 'gorevim' if s.get('gorev_no') in benim else 'yok'

    def liste(self, sub, yonetici=False):
        out, acik, ekle = self._satirlar(sub, yonetici); ayar = self._duzen(sub, out)
        for x in out.values(): x['satirlar'] = sorted(x['satirlar'], key=lambda s: (s['okundu'], -s['zaman'].timestamp()))[:SINIR]
        if ekle: self._durumlar(sub, out)
        for x in out.values():
            for s in x['satirlar']: s.pop('gorev_no', None)
        return {'okunmamis': sum(x['okunmamis'] for x in out.values()), 'acikGorev': acik, 'gorevlereEkle': ekle, 'ayar': ayar, 'kisi': hashlib.sha256(sub.encode()).hexdigest()[:16], 'gruplar': [{'id': g, 'ad': a, **out[g]} for g, a in self.grup.items() if g in out]}

    def _bul(self, sub, yonetici, grup, anahtar):
        if grup not in self.grup or not isinstance(anahtar, str) or len(anahtar) > 100: raise Invalid('Geçersiz bildirim')
        out, _, ekle = self._satirlar(sub, yonetici); s = next((s for s in out.get(grup, {'satirlar': ()})['satirlar'] if s['anahtar'] == anahtar), None)
        if not s: raise Missing('Bildirim bulunamadı; liste yenilenince tekrar deneyin')
        return s, ekle

    def _okundu(self, sub, grup, anahtar, yeni, okundu=True):
        if grup == 'gorevler' and yeni: self.gorev.okundu(sub, {'idler': None if anahtar is None else [anahtar], 'okundu': okundu})
        elif grup == 'takvim': self.kutu.mark_unread(sub, anahtar) if not okundu else self.kutu.mark_all_read(sub, {}) if anahtar is None else self.kutu.mark_read(sub, {'key': anahtar})
        elif grup == 'yonetim': raise Invalid('Bu bildirim, ilgili ekranda işlem yapılınca kalkar')
        elif grup in self.ekler: self.ekler[grup].okundu(sub, anahtar, okundu)
        elif not okundu:
            with self.store.tx() as c: self.store.lock(c, sub, staff=True); c.execute('DELETE FROM aidexa_people.social_read WHERE subject=%s AND item_key=%s', (sub, anahtar))
        else:
            l = [n['key'] for n in self.sosyal.snapshot(sub)['notifications'] if n['key'].startswith('task:') == (grup == 'gorevler') and not n['read'] and anahtar in (None, n['key'])]
            with self.store.tx() as c:
                self.store.lock(c, sub, staff=True); c.execute('INSERT INTO aidexa_people.social_read(subject,item_key) SELECT %s,unnest(%s::text[]) ON CONFLICT DO NOTHING', (sub, l))

    def okundu(self, sub, yonetici, d):
        """anahtar None: gruptaki bütün bildirimler; grup da None ise bütün gruplar. okundu False: tek bildirim yeniden okunmadı olur."""
        shape(d, ('grup', 'anahtar'), ('okundu',)); grup, a, okundu = d['grup'], d['anahtar'], boolean(d.get('okundu', True))
        if a is None:
            if grup is not None and grup not in self.grup: raise Invalid('Geçersiz grup')
            if not okundu: raise Invalid('Okunmadı yapılacak bildirimi seçin')
            out, _, yeni = self._satirlar(sub, yonetici); ertelenen = self._ertelenen(sub)
            for g in [g for g in out if g != 'yonetim'] if grup is None else [grup]:
                # Ertelenen bildirim "tümünü okundu say" ile kaybolmaz; zamanı gelince yine gelir.
                gizli = [s['anahtar'] for s in out.get(g, {'satirlar': ()})['satirlar'] if not s['okundu'] and (g, s['anahtar']) in ertelenen]
                self._okundu(sub, g, None, yeni)
                for k in gizli: self._okundu(sub, g, k, yeni, False)
        else: self._okundu(sub, grup, a, self._bul(sub, yonetici, grup, a)[1], okundu)
        return self.liste(sub, yonetici)

    def _ertelenen(self, sub):
        with self.store.tx() as c: return {(r['grup'], r['anahtar']) for r in c.execute('SELECT grup,anahtar FROM aidexa_people.bildirim_ertele WHERE subject=%s AND bitis>now()', (sub,)).fetchall()}

    def ertele(self, sub, yonetici, d):
        """sure 'saat' ya da 'yarin'; None erteleneni geri getirir."""
        shape(d, ('grup', 'anahtar', 'sure')); s, _ = self._bul(sub, yonetici, d['grup'], d['anahtar']); k = (sub, d['grup'], d['anahtar'])
        if d['sure'] not in (None, 'saat', 'yarin'): raise Invalid('Hatırlatma zamanını seçin')
        if d['sure'] and s['okundu']: raise Conflict('Okunmuş bildirim ertelenmez; önce okunmadı yapın')
        with self.store.tx() as c:
            if d['sure'] is None: c.execute('DELETE FROM aidexa_people.bildirim_ertele WHERE subject=%s AND grup=%s AND anahtar=%s', k)
            else: c.execute('INSERT INTO aidexa_people.bildirim_ertele(subject,grup,anahtar,bitis) VALUES(%s,%s,%s,%s) ON CONFLICT(subject,grup,anahtar) DO UPDATE SET bitis=excluded.bitis', (*k, bitis(d['sure'])))
            c.execute("DELETE FROM aidexa_people.bildirim_ertele WHERE subject=%s AND bitis<now()-interval '90 days'", (sub,))
        return self.liste(sub, yonetici)

    def ayar_yaz(self, sub, yonetici, d):
        """Yalnız gönderilen ayar değişir. Yönetim bildirimleri ile onay bekleyen ve geciken işler kapatılamaz."""
        shape(d, (), ('sus', 'kapali', 'kart'))
        if not d: raise Invalid('Değiştirilecek ayarı seçin')
        if d.get('sus') not in (None, *SUS): raise Invalid('Susturma süresini seçin')
        kapali = d.get('kapali', [])
        if not isinstance(kapali, list) or not all(isinstance(g, str) and g in self.grup and g != 'yonetim' for g in kapali): raise Invalid('Geçersiz bildirim grubu')
        if 'kart' in d: boolean(d['kart'])
        with self.store.tx() as c:
            c.execute('INSERT INTO aidexa_people.bildirim_ayar(subject) VALUES(%s) ON CONFLICT DO NOTHING', (sub,))
            if 'sus' in d: c.execute('UPDATE aidexa_people.bildirim_ayar SET sus=%s,sus_tur=%s,updated_at=clock_timestamp() WHERE subject=%s', (bitis(d['sus']) if d['sus'] else None, d['sus'], sub))
            if 'kapali' in d: c.execute('UPDATE aidexa_people.bildirim_ayar SET kapali=%s,updated_at=clock_timestamp() WHERE subject=%s', (sorted(set(kapali)), sub))
            if 'kart' in d: c.execute('UPDATE aidexa_people.bildirim_ayar SET kart=%s,updated_at=clock_timestamp() WHERE subject=%s', (d['kart'], sub))
        return self.liste(sub, yonetici)

    def goreve_ekle(self, sub, yonetici, d):
        """Kişi görevi kendine açar. Bildirim kişisel olabileceği için görev özeldir: yalnız kendisi görür, isterse Görevler'de açar."""
        shape(d, ('grup', 'anahtar', 'baslik', 'son', 'oncelik')); s, ekle = self._bul(sub, yonetici, d['grup'], d['anahtar'])
        if not ekle: raise Kapali('Görevler şu anda kapalı; bildirim göreve eklenemedi')
        # Dolu numaralar durumdan önce okunur: arada başka bir istek eklediyse ya durum "eklendi" çıkar ya da numara çakışır; ikinci görev açılamaz.
        with self.store.tx() as c: dolu = {r['id'] for r in c.execute('SELECT id FROM aidexa_people.staff_task WHERE id=ANY(%s)', (self.kimlikler(sub, d['grup'], d['anahtar']),)).fetchall()}
        out = {'gorevler': {'satirlar': []}, d['grup']: {'satirlar': [s]}}; self._durumlar(sub, out)
        if s['gorev'] != 'yok': raise Conflict('Bu bildirim zaten görevlerinizde')
        bos = next((i for i in self.kimlikler(sub, d['grup'], d['anahtar']) if i not in dolu), None)
        if not bos: raise Conflict('Bu bildirimden açtığınız görevler çöp kutusunda; oradan geri alabilirsiniz')
        self.gorev.olustur(sub, str(bos), {'baslik': d['baslik'], 'kime': None, 'son': d['son'], 'oncelik': d['oncelik'], 'gorunurluk': 'ozel', 'aciklama': (ACIKLAMA + s['metin'])[:1000]})
        if d['grup'] != 'yonetim' and not s['okundu']:
            try: self._okundu(sub, d['grup'], d['anahtar'], ekle)
            except (Missing, Conflict, psycopg.Error): logging.getLogger(__name__).warning('Görev açıldı; bildirim okundu işaretlenemedi')
        return {'id': str(bos), 'adres': ADRES + '#gorev-' + str(bos), **self.liste(sub, yonetici)}
