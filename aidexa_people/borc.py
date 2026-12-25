"""EXA-121: Personel Borçları. Taksitli borç planları, tek seferlik borç ve alacak kalemleri, mahsup, borç türleri.

Aylar ay_no (yıl*12+ay) olarak saklanır. Taksitin durumu: acik | kesildi (bordro) | elle | mah. Kapanan kayıt silinmez.
Vadesi geçen açık taksit, bordro hazırlanana ya da elle ödenene kadar sıradaki aya aittir; ödenmiş sayılmaz.
"""
from .domain import Conflict, Invalid
from .para import DEGISTI, UST, dogru, govde, kimlik, kucuk, metin, secim, tahmini_net, tam, tl, tutar, yuvarla

BELGELER = ('Avans talep formu', 'Zimmet teslim tutanağı', 'Harcama fişi/faturası', 'Banka dekontu', 'Fazla mesai onay formu', 'Yazı / görevlendirme')
MRANK = {'oto': 0, 'onay': 1, 'yok': 2}
ACIK_AVANS = ' için açık avans var; açık avansı olan personele yeni avans verilmez.'
KAYNAKLI = 'Bu kalem Harcama ve Avans ekranından geldi; tutarı ve açıklaması burada değiştirilemez, silinemez.'
GERI = ('Elle ödendi', 'Erken kapatıldı', 'Ödendi', 'Tahsil edildi')


# ---------- Plan hesabı
def taksitler(toplam, n, ilk):
    ay = yuvarla(toplam, n)
    if ay * (n - 1) >= toplam: ay = toplam // n
    return [{'ay': ilk + k, 't': ay if k < n - 1 else toplam - ay * (n - 1), 'd': 'acik', 'mah': 0} for k in range(n)]


def acik(v): return [t for t in v['taksit'] if t['d'] == 'acik']
def kalan(v): return sum(t['t'] for t in acik(v))
def vadeli(v, ay): return [t for t in acik(v) if t['ay'] <= ay]


def kapat(d, r, sekil, cls, **ek): r['veri']['kapali'] = dict(sekil=sekil, cls=cls, tarih=d.bugun.isoformat(), **ek); r['acik'] = False


def turler(d): return {r['id']: r['veri'] for r in d.tanimlar('borc', 'tur')}
def genel(d): return d.tanim('bordro', 'par', 'genel')['veri']['kes']


def net(d, sub):
    b = d.ucret(sub)
    if b is None: raise Conflict(d.ad(sub) + ' için brüt ücret kayıtlı değil; kesinti sınırı hesaplanamadı. Önce ücreti kaydedin (Bordro ve Puantaj › Tanımlar).')
    return tahmini_net(b)


def acik_avans(d, sub, haric=None): return any(r['veri']['tur'] == 'avans' and r['acik'] and r['id'] != haric for r in d.kayitlar('plan', sub=sub))


def plan_ac(d, sub, tur, toplam, n, ilk, gerekce, belge='', kaynak=None):
    return d.ekle('plan', sub, {'tur': tur, 'toplam': toplam, 'n': n, 'mode': 'bordro', 'et': False, 'erte': 0, 'gerekce': gerekce, 'belge': belge, 'kaynak': kaynak, 'taksit': taksitler(toplam, n, ilk), 'kapali': None})


def kalem_ac(d, sub, tur, t, src, belge='', kaynak=None):
    return d.ekle('kalem', sub, {'tur': tur, 'tutar': t, 'src': src, 'belge': belge, 'kaynak': kaynak, 'kapali': None})


# ---------- Ekran
class Borc:
    def __init__(self, para): self.para = para

    def liste(self, actor):
        with self.para.ac(actor, yaz=False) as d:
            neden = d.neden(); ay = d.bu_ay()
            out = {'acik': not neden, 'neden': neden, 'bugun': d.bugun, 'ay': ay, 'genel': genel(d), 'kurum': not neden and d.kurum(), 'turler': d.tanimlar('borc', 'tur'), 'log': d.loglar('borc') if not neden else [],
                   'kisiler': [s for s, p in d.kisiler().items() if p['calisiyor'] and not neden and d.izin(s, 'yaz')], 'plan': [], 'kalem': []}
            if neden: return out
            L = [r for r in d.kayitlar('plan', 'kalem') if d.izin(r['subject'])]
            for r in L: out[r['tur']].append({**r['veri'], 'id': r['id'], 'subject': r['subject'], 'ad': d.ad(r['subject']), 'acik': r['acik'], 'version': r['version'], 'yaz': d.izin(r['subject'], 'yaz'), 'onay': d.izin(r['subject'], 'onay'), 'sil': d.izin(r['subject'], 'sil')})
            d.goruldu([r['subject'] for r in L], 'borc')
        return out

    def sinir(self, actor, sub):
        """Yeni kayıt penceresindeki ipucu: tahmini net ücret. Görüntüleme kaydına yazılır."""
        with self.para.ac(actor, yaz=False) as d:
            d.ister(sub); b = d.ucret(sub)
            if b is not None: d.goruldu([sub], 'ucret_brut')
        return {'net': tahmini_net(b) if b is not None else None}

    def yaz(self, actor, d_):
        f = getattr(self, '_' + d_['islem'].replace('-', '_')) if isinstance(d_, dict) and isinstance(d_.get('islem'), str) and d_['islem'] in ISLEMLER else None
        if not f: raise Invalid('Geçersiz işlem')
        with self.para.ac(actor) as d: return f(d, d_) or {}

    # ---- yeni kayıt
    def _kayit_ekle(self, d, b):
        govde(b, 'subject', 'tur', 'tutar', 'taksit', 'gerekce', 'belge'); sub = d.calisan(b['subject']); d.ister(sub)
        t = turler(d).get(b['tur'] if isinstance(b['tur'], str) else '')
        if not t or not t['aktif']: raise Invalid('Tür seçin.')
        x = tutar(b['tutar'])
        if x > t['limit']: raise Invalid(t['ad'] + ' için azami tutar ' + tl(t['limit']) + '.')
        n = tam(b['taksit'], 1, t['maxT'], 'Taksit sayısı 1 ile %d arasında tam sayı olmalı.' % t['maxT'])
        g = metin(b['gerekce'], 5, 'Gerekçe en az 5 karakter olmalı.', 300); belge = secim(b['belge'], ('',) + BELGELER)
        if t['belge'] and not belge: raise Invalid(t['ad'] + ' için belge seçilmeli.')
        if b['tur'] == 'avans' and acik_avans(d, sub): raise Conflict(d.ad(sub) + ACIK_AVANS)
        if t['yon'] == 'borc' and t['yontem'] == 'bordro':
            L = taksitler(x, n, d.bu_ay() + 1); en = max(q['t'] for q in L); oran = min(t['azami'], genel(d)); sinir = net(d, sub) * oran // 100
            if min(q['t'] for q in L) < 1: raise Invalid('Tutar bu taksit sayısına bölünemez.')
            if en > sinir: raise Invalid("Aylık kesinti %s, net ücretin %%%d'ini (%s) aşıyor. Taksit sayısını artırın ya da tutarı düşürün." % (tl(en), oran, tl(sinir)))
            i = plan_ac(d, sub, b['tur'], x, n, d.bu_ay() + 1, g, belge)
        else:
            if n != 1: raise Invalid('Bu tür tek seferde işlenir.')
            i = kalem_ac(d, sub, b['tur'], x, t['ad'] + ' · ' + g, belge)
        d.log('borc', 'Yeni ' + kucuk(t['ad']) + ' kaydı', sub, 'ekle'); return {'id': i}

    # ---- kalem
    def _kalem(self, d, b, islem='yaz'):
        r = d.kayit(b['id'], b['version'], 'kalem'); d.ister(r['subject'], islem)
        if not r['acik']: raise Conflict(DEGISTI)
        return r, turler(d).get(r['veri']['tur'], {'ad': r['veri']['tur'], 'yon': 'borc', 'limit': UST})

    def _kalem_yaz(self, d, b):
        govde(b, 'id', 'version', 'tutar', 'gerekce'); r, t = self._kalem(d, b)
        if r['veri']['kaynak']: raise Conflict(KAYNAKLI)
        x = tutar(b['tutar'])
        if x > t['limit']: raise Invalid(t['ad'] + ' için azami tutar ' + tl(t['limit']) + '.')
        r['veri'].update(tutar=x, src=metin(b['gerekce'], 5, 'Açıklama en az 5 karakter olmalı.', 400)); d.yaz(r); d.log('borc', 'Kayıt düzenlendi', r['subject'], 'kalem')

    def _kalem_kapat(self, d, b):
        govde(b, 'id', 'version'); r, t = self._kalem(d, b); al = t['yon'] == 'alacak'
        if r['veri']['kaynak']:
            h = d.kayit(r['veri']['kaynak'], None, 'harcama'); kapat(d, r, 'Ödendi', 'g', once=h['veri']['durum'])
            h['veri'].update(durum='odendi', od=d.bugun.isoformat()); h['acik'] = False; d.yaz(h)
        else: kapat(d, r, 'Ödendi' if al else 'Tahsil edildi', 'g')
        d.yaz(r); d.log('borc', 'Alacak ödendi' if al else 'Borç tahsil edildi', r['subject'], 'kapat')

    def _kalem_sil(self, d, b):
        govde(b, 'id', 'version'); r, _ = self._kalem(d, b, 'sil')
        if r['veri']['kaynak']: raise Conflict(KAYNAKLI)
        d.sil(r); d.log('borc', 'Kayıt silindi', r['subject'], 'sil')

    # ---- plan
    def _plan(self, d, b, islem='yaz', *ek):
        govde(b, 'id', 'version', *ek); r = d.kayit(b['id'], b['version'], 'plan'); d.ister(r['subject'], islem)
        if not r['acik']: raise Conflict(DEGISTI)
        return r, r['veri']

    def _plan_mod(self, d, b):
        r, v = self._plan(d, b, 'yaz', 'mode'); v['mode'] = secim(b['mode'], ('bordro', 'elle')); d.yaz(r)
        d.log('borc', 'Taksit yeniden bordro kesintisine alındı' if v['mode'] == 'bordro' else 'Taksit bordrodan çıkarıldı', r['subject'], 'mod')

    def _erte_iste(self, d, b):
        r, v = self._plan(d, b)
        if v['erte'] >= 3: raise Conflict(d.ad(r['subject']) + ' planı en çok 3 ay ertelenebilir; sınır doldu.')
        if v['et']: raise Conflict('Bu plan için onay bekleyen bir erteleme talebi var.')
        v['et'] = True; d.yaz(r); d.log('borc', 'Erteleme talebi açıldı', r['subject'], 'erte')

    def _erte_karar(self, d, b):
        r, v = self._plan(d, b, 'onay', 'onay'); ok = dogru(b['onay'])
        if not v['et']: raise Conflict(DEGISTI)
        v['et'] = False
        if ok:
            v['erte'] += 1; ay = d.bu_ay()
            for t in acik(v): t['ay'] = max(t['ay'], ay) + 1 if t['ay'] <= ay else t['ay'] + 1
        d.yaz(r); d.log('borc', 'Erteleme onaylandı' if ok else 'Erteleme reddedildi', r['subject'], 'erte')

    def _taksit_elle(self, d, b):
        r, v = self._plan(d, b); L = vadeli(v, d.bu_ay())
        if v['mode'] != 'elle' or not L: raise Conflict('Bu ay elle ödenecek taksit yok.')
        L[0].update(d='elle', sira=1 + max([t.get('sira', 0) for t in v['taksit']], default=0)); bitti = not kalan(v)
        if bitti: kapat(d, r, 'Elle ödendi', 'g')
        d.yaz(r); d.log('borc', 'Son taksit elle ödendi, borç kapandı' if bitti else 'Taksit elle ödendi', r['subject'], 'odeme')

    def _plan_kapat(self, d, b):
        r, v = self._plan(d, b); kapat(d, r, 'Erken kapatıldı', 'a'); v['et'] = False; d.yaz(r); d.log('borc', 'Borç erken kapatıldı', r['subject'], 'kapat')

    def _geri_al(self, d, b):
        govde(b, 'id', 'version'); r = d.kayit(b['id'], b['version'], 'plan', 'kalem'); d.ister(r['subject']); v = r['veri']
        if r['acik'] or v['kapali']['sekil'] not in GERI: raise Conflict('Bu kapanış geri alınamaz.')
        if v['tur'] == 'avans' and r['tur'] == 'plan' and acik_avans(d, r['subject']): raise Conflict(d.ad(r['subject']) + ACIK_AVANS)
        if v['kapali']['sekil'] == 'Elle ödendi': max((t for t in v['taksit'] if t['d'] == 'elle'), key=lambda t: t.get('sira', 0))['d'] = 'acik'
        if r['tur'] == 'kalem' and v['kaynak']:
            h = d.kayit(v['kaynak'], None, 'harcama'); h['veri'].update(durum=v['kapali'].get('once', 'odenecek'), od=None); h['acik'] = True; d.yaz(h)
        v['kapali'] = None; r['acik'] = True; d.yaz(r); d.log('borc', 'Kapanış geri alındı', r['subject'], 'geri')

    def _mahsup(self, d, b):
        """Alacak borçtan düşülür: önce tek seferlik borçlar, sonra planların son taksitleri. toplam: ekranda görülen tutar."""
        govde(b, 'subject', 'toplam'); sub = b['subject'] if isinstance(b['subject'], str) else ''; d.ister(sub); T = turler(d)
        K = [r for r in d.kayitlar('kalem', sub=sub) if r['acik']]; P = [r for r in d.kayitlar('plan', sub=sub) if r['acik']]
        al = [r for r in K if T.get(r['veri']['tur'], {}).get('yon') == 'alacak']; bo = [r for r in K if r not in al]; borc = sum(r['veri']['tutar'] for r in bo)
        x = min(sum(r['veri']['tutar'] for r in al), borc + sum(kalan(r['veri']) for r in P))
        if x <= 0: raise Conflict('Mahsup edilecek borç ve alacak birlikte bulunmuyor.')
        rank = max(MRANK[T[r['veri']['tur']]['mahsup']] for r in K + P if r['veri']['tur'] in T)
        if rank == 2: raise Conflict('Bu kayıtların türünde mahsup yapılmaz.')
        if rank == 1: d.ister(sub, 'onay')
        if x != b['toplam']: raise Conflict(DEGISTI)

        def dus(L, t):
            for r in L:
                q = min(r['veri']['tutar'], t); t -= q
                if q <= 0: continue
                v = r['veri']
                if q == v['tutar']: kapat(d, r, 'Mahsup edildi', 'i')
                else:
                    v['tutar'] -= q
                    d.ekle('kalem', sub, {**v, 'tutar': q, 'kaynak': None, 'kapali': {'sekil': 'Mahsup edildi', 'cls': 'i', 'tarih': d.bugun.isoformat()}}, acik=False)
                d.yaz(r)
                if v['kaynak']:
                    h = d.kayit(v['kaynak'], None, 'harcama'); h['veri']['mahsup'] = h['veri'].get('mahsup', 0) + q
                    if not r['acik']: h['veri'].update(durum='odendi', od=d.bugun.isoformat()); h['acik'] = False
                    d.yaz(h)
        dus(al, x); dus(bo, min(x, borc)); t = x - min(x, borc)
        for r in P:
            if t <= 0: break
            v = r['veri']
            for k in reversed(acik(v)):
                q = min(k['t'], t); t -= q; k['t'] -= q; k['mah'] += q
                if not k['t']: k['d'] = 'mah'
            if not kalan(v): kapat(d, r, 'Mahsup edildi', 'i')
            d.yaz(r)
        d.log('borc', 'Mahsup edildi', sub, 'mahsup'); return {'toplam': x}

    # ---- tür tanımları
    def _tur_yaz(self, d, b):
        govde(b, 'id', 'version', 'veri'); d.kurum_ister(); v = b['veri']
        if not isinstance(v, dict) or set(v) != {'ad', 'yon', 'yontem', 'azami', 'limit', 'maxT', 'mahsup', 'belge'}: raise Invalid('Eksik veya fazla alan')
        r = d.tanim('borc', 'tur', b['id'], b['version'], 'Tür bulunamadı') if b['id'] is not None else None
        ad = metin(v['ad'], 3, 'Tür adı en az 3 karakter olmalı.', 60); al = secim(v['yon'], ('borc', 'alacak')) == 'alacak'
        if any(x['id'] != (r and r['id']) and kucuk(x['veri']['ad']) == kucuk(ad) for x in d.tanimlar('borc', 'tur')): raise Conflict('Aynı adla başka bir tür var.')
        azami, n = None, 1
        if not al:
            g = genel(d); azami = tam(v['azami'], 1, 100, 'Azami kesinti oranı için tam sayı girin (%).')
            if azami > g: raise Invalid('Azami kesinti oranı genel kesinti sınırını (%%%d) aşamaz.' % g)
            n = tam(v['maxT'], 1, 12, 'Azami taksit sayısı 1 ile 12 arasında tam sayı olmalı.')
        yeni = {'ad': ad, 'yon': v['yon'], 'yontem': secim(v['yontem'], ('bordro', 'elle')), 'azami': azami, 'limit': tutar(v['limit'], 'Azami tutar için sıfırdan büyük bir değer girin.', ust_ileti='Azami tutar en çok ₺1.000.000 olabilir (örnek üst sınır).'),
                'maxT': n, 'mahsup': secim(v['mahsup'], tuple(MRANK)), 'belge': dogru(v['belge'])}
        if r:
            if r['veri']['yon'] != v['yon']:
                if r['veri']['sistem']: raise Conflict('Sistem türünün yönü değiştirilemez.')
                if self._kullanan(d, r['id']): raise Conflict('Tür kullanımda; yönü değiştirilemez.')
            d.tanim_yaz('borc', r, {**r['veri'], **yeni}); i = r['id']
        else: i = d.tanim_ekle('borc', 'tur', {**yeni, 'aktif': True, 'sistem': False})
        d.log('borc', ('Borç türü güncellendi: ' if r else 'Borç türü eklendi: ') + ad, kod='tur'); return {'id': i}

    def _kullanan(self, d, ident): return sum(r['veri']['tur'] == ident for r in d.kayitlar('plan', 'kalem', hepsi=True))

    def _tur_aktif(self, d, b):
        govde(b, 'id', 'version'); d.kurum_ister(); r = d.tanim('borc', 'tur', b['id'], b['version'], 'Tür bulunamadı'); a = r['veri']['aktif']
        if a and sum(x['aktif'] for x in turler(d).values()) <= 1: raise Conflict('En az bir aktif tür kalmalı.')
        d.tanim_yaz('borc', r, {**r['veri'], 'aktif': not a}); d.log('borc', ('Tür pasife alındı: ' if a else 'Tür etkinleştirildi: ') + r['veri']['ad'], kod='tur')

    def _tur_sira(self, d, b):
        govde(b, 'id', 'yon'); d.kurum_ister(); d.log('borc', 'Tür sırası değişti: ' + d.tanim_tasi('borc', 'tur', b['id'], b['yon'])['ad'], kod='tur')

    def _tur_sil(self, d, b):
        govde(b, 'id', 'version'); d.kurum_ister('sil'); r = d.tanim('borc', 'tur', kimlik(b['id']), b['version'], 'Tür bulunamadı'); ad = r['veri']['ad']
        if r['veri']['sistem']: raise Conflict('"' + ad + '" sistem türüdür; silinemez. Gerekirse pasife alın.')
        n = self._kullanan(d, r['id'])
        if n: raise Conflict('"%s" kullanımda (%d kayıt); silinemez. Pasife alarak yeni kayıtlarda kapatabilirsiniz.' % (ad, n))
        d.tanim_sil('borc', r); d.log('borc', 'Borç türü silindi: ' + ad, kod='tur')


ISLEMLER = ('kayit-ekle', 'kalem-yaz', 'kalem-kapat', 'kalem-sil', 'plan-mod', 'erte-iste', 'erte-karar', 'taksit-elle', 'plan-kapat', 'geri-al', 'mahsup', 'tur-yaz', 'tur-aktif', 'tur-sira', 'tur-sil')
