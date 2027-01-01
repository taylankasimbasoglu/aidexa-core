"""Ana sayfadaki bildirimler (GRV-K25–K28): Görevler, Takvim, Sosyal ve Yönetim bildirimlerini tek listede gruplar.

Kendi kaydı yoktur; her bildirim kendi yerinde durur ve orada okundu sayılır. "Görevlere ekle" ile açılan görevin numarası
kişiden ve bildirimden üretilir; böylece aynı bildirim iki kez göreve dönüşmez ve ayrıca kayıt tutmak gerekmez.
"""
import logging
import re
from uuid import UUID, uuid5
import psycopg
from .domain import Conflict, Invalid, Missing, shape
from .gorevler import aidexa as gorevler
from .gorevler import kurallar as K
from .hassas import Kapali

AD_ALANI = UUID('6f0c5f0e-3f0b-5c55-9d0a-0b7f3c1e2a68')
GRUP = {'gorevler': 'Görevler', 'takvim': 'Takvim', 'sosyal': 'Sosyal', 'arsiv': 'Arşiv Yönetimi', 'yonetim': 'Yönetim'}
ADRES = '/benim-sayfam?ekran=gorevler'
SINIR, DENEME, ACIKLAMA = 100, 5, 'Bildirimden eklendi: '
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


class Merkez:
    def __init__(self, store, takvim, kutu, hatirlat, sosyal, anahtar, gorev=None, arsiv=None):
        """gorev: yeni Görevler hizmeti; kapalıysa None (o zaman eski görev bildirimleri gösterilir, "Görevlere ekle" çıkmaz). arsiv: Arşiv Yönetimi bildirimleri; modül kapalıysa None."""
        self.store, self.takvim, self.kutu, self.hatirlat, self.sosyal, self.anahtar, self.gorev, self.arsiv = store, takvim, kutu, hatirlat, sosyal, anahtar, gorev, arsiv

    @staticmethod
    def kimlikler(sub, grup, anahtar): return [uuid5(AD_ALANI, '\n'.join((sub, grup, anahtar, str(n)))) for n in range(DENEME)]

    def _gorevler(self, sub):
        """Yeni Görevler'in bildirimleri; modül kapalıysa ya da tabloları henüz kurulmadıysa None."""
        if not self.gorev: return None
        try: r = self.gorev.bildirimler(sub)
        except gorevler.HazirDegil: return None
        return {'okunmamis': r['okunmamis'], 'satirlar': [{'anahtar': str(b['id']), 'metin': gorev_metni(b), 'baslik': b['baslik'] or gorev_metni(b), 'tur': K.BILDIRIM[b['tur']], 'simge': b['tur'], 'zaman': b['at'], 'okundu': b['okundu'],
                                                          'gorev_no': b['gorev'], 'adres': ADRES + '#gorev-' + str(b['gorev']) if b['gorev'] else ADRES, 'son': b['gun'] if b['tur'] == 'davet' else None} for b in r['items']]}

    def _satirlar(self, sub, yonetici):
        kisi = self.store.snapshot(sub); personel = kisi.get('status') == 'linked' and (kisi.get('profile') or {}).get('type') == 'staff'; out, acik, yeni = {}, None, None
        if personel:
            s = self.sosyal.snapshot(sub); acik = s['openTasks']; yeni = self._gorevler(sub); eski = [n for n in s['notifications'] if n['key'].startswith('task:')]
            satir = lambda n, tur, simge: {'anahtar': n['key'], 'metin': n['text'], 'baslik': n['text'], 'ek': ' · '.join(filter(None, (n.get('sender'), n.get('body')))), 'tur': tur, 'simge': simge, 'zaman': n['date'], 'okundu': n['read']}
            out['gorevler'] = yeni or {'okunmamis': sum(not n['read'] for n in eski), 'satirlar': [{**satir(n, 'Görev', 'atama'), 'adres': ADRES} for n in eski]}
            t, n = self.kutu.sync(sub, lambda: self.hatirlat(self.takvim.snapshot(sub=sub), kisi.get('prefs', {})), with_count=True)
            out['takvim'] = {'okunmamis': n, 'satirlar': [{'anahtar': r['key'], 'metin': f"{r['title']} · {tr(r['starts'])}", 'baslik': r['title'], 'tur': 'Takvim', 'simge': 'takvim', 'zaman': r['created_at'], 'okundu': bool(r['read_at']), 'son': r['starts']} for r in t]}
            diger = [n for n in s['notifications'] if not n['key'].startswith('task:')]
            out['sosyal'] = {'okunmamis': sum(not n['read'] for n in diger), 'satirlar': [satir(n, 'Duyuru' if n['key'].startswith('announcement:') else 'Sosyal', 'sosyal') for n in diger]}
            if self.arsiv: out['arsiv'] = self.arsiv.liste(sub)
        if yonetici:
            with self.store.tx() as c: y = self.anahtar.bildirimler(c, sub)
            out['yonetim'] = {'okunmamis': len(y), 'satirlar': [{'anahtar': str(r['id']), 'metin': r['message'], 'baslik': r['message'], 'tur': 'Şifreli bilgiler', 'simge': 'yonetim', 'zaman': r['created_at'], 'okundu': False, 'adres': '/admin#sifreli'} for r in y]}
        return out, acik, yeni is not None

    def _durumlar(self, sub, out):
        """Her satır için: 'eklendi' (bu bildirimden açılmış görevi var), 'gorevim' (zaten kendi görevi) ya da 'yok'."""
        no = {(g, s['anahtar']): self.kimlikler(sub, g, s['anahtar']) for g, x in out.items() for s in x['satirlar']}
        aranan = [i for l in no.values() for i in l] + [s['gorev_no'] for s in out['gorevler']['satirlar'] if s.get('gorev_no')]
        with self.store.tx() as c: benim = {r['id'] for r in c.execute("SELECT id FROM aidexa_people.staff_task WHERE id=ANY(%s) AND assignee=%s AND status<>'cancelled'", (aranan, sub)).fetchall()}
        for g, x in out.items():
            for s in x['satirlar']: s['gorev'] = 'eklendi' if benim & set(no[g, s['anahtar']]) else 'gorevim' if s.get('gorev_no') in benim else 'yok'

    def liste(self, sub, yonetici=False):
        out, acik, ekle = self._satirlar(sub, yonetici)
        for x in out.values(): x['satirlar'] = sorted(x['satirlar'], key=lambda s: (s['okundu'], -s['zaman'].timestamp()))[:SINIR]
        if ekle: self._durumlar(sub, out)
        for x in out.values():
            for s in x['satirlar']: s.pop('gorev_no', None)
        return {'okunmamis': sum(x['okunmamis'] for x in out.values()), 'acikGorev': acik, 'gorevlereEkle': ekle, 'gruplar': [{'id': g, 'ad': GRUP[g], **out[g]} for g in GRUP if g in out]}

    def _bul(self, sub, yonetici, grup, anahtar):
        if grup not in GRUP or not isinstance(anahtar, str) or len(anahtar) > 100: raise Invalid('Geçersiz bildirim')
        out, _, ekle = self._satirlar(sub, yonetici); s = next((s for s in out.get(grup, {'satirlar': ()})['satirlar'] if s['anahtar'] == anahtar), None)
        if not s: raise Missing('Bildirim bulunamadı; liste yenilenince tekrar deneyin')
        return s, ekle

    def _okundu(self, sub, grup, anahtar, yeni):
        if grup == 'gorevler' and yeni: self.gorev.okundu(sub, {'idler': None if anahtar is None else [anahtar]})
        elif grup == 'takvim': self.kutu.mark_all_read(sub, {}) if anahtar is None else self.kutu.mark_read(sub, {'key': anahtar})
        elif grup == 'arsiv' and self.arsiv: self.arsiv.okundu(sub, anahtar)
        elif grup == 'yonetim': raise Invalid('Bu bildirim Şifreli bilgiler ekranından kapatılır')
        else:
            l = [n['key'] for n in self.sosyal.snapshot(sub)['notifications'] if n['key'].startswith('task:') == (grup == 'gorevler') and not n['read'] and anahtar in (None, n['key'])]
            with self.store.tx() as c:
                self.store.lock(c, sub, staff=True); c.execute('INSERT INTO aidexa_people.social_read(subject,item_key) SELECT %s,unnest(%s::text[]) ON CONFLICT DO NOTHING', (sub, l))

    def okundu(self, sub, yonetici, d):
        """anahtar None: gruptaki bütün bildirimler."""
        shape(d, ('grup', 'anahtar')); grup, a = d['grup'], d['anahtar']
        if a is None:
            if grup not in GRUP: raise Invalid('Geçersiz grup')
            yeni = grup == 'gorevler' and self._gorevler(sub) is not None
        else: yeni = self._bul(sub, yonetici, grup, a)[1]
        self._okundu(sub, grup, a, yeni); return self.liste(sub, yonetici)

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
