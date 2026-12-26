"""EXA-121: İK Bütçesi. Yıllık plan, kalemler, lokasyon ve müdürlük payları, revizyon talepleri.

Tutarlar tam liradır ve kişisel veri değildir. Gerçekleşen yalnız bordrosu hazırlanmış aylardan (ücret ve fazla mesai) okunur;
diğer kalemlerin gerçekleşeni bu sistemde tutulmaz ve gösterilmez. Norm kadro = çalışan personel + İşe Alım'daki açık pozisyon.
"""
import re
from .domain import Conflict, Forbidden, Invalid, Missing, version
from .para import DEGISTI, donem_no, dogru, govde, kucuk, metin, secim, tam

TURLER = ('Ücret', 'Fazla mesai', 'Eğitim', 'İSG', 'İşe alım', 'Yan haklar', 'Diğer')
AKIS = (('Bütçe revizyonu · İK Müdürü → Mali İşler ve Finans Müdürü', ('İK Müdürü', 'Mali İşler ve Finans Müdürü')),
        ('Bütçe revizyonu (yüksek tutar) · İK Müdürü → Mali İşler ve Finans Müdürü → Genel Müdür', ('İK Müdürü', 'Mali İşler ve Finans Müdürü', 'Genel Müdür')))
ESIK = 10  # yüzde; prototipteki örnek eşik. Adım adları ve eşik Sistem Ayarları › Onay Akışları'ndan değişebilir (ik_ayar.akislar).
AKIS_KOD = ('butce', 'butce_yuksek')
UST = 100_000_000_000


def akis_oku(d):
    """(adımlar, eşik): kayıtlı akış, yoksa varsayılan."""
    K = d.akislar()
    return [list(K[k]['steps']) if k in K else list(AKIS[i][1]) for i, k in enumerate(AKIS_KOD)], K['butce_yuksek']['limit'] if 'butce_yuksek' in K else ESIK


KENDI = 'Kendi revizyon talebinizi sonuçlandıramazsınız; işlemi başka bir yetkili yapmalıdır'


def tl(n): return ('−' if n < 0 else '') + '₺' + f'{abs(n):,}'.replace(',', '.')
def no(r): return 'REV-%d-%02d' % (r['yil'], r['sira'])


def bolumler(birim, kisi, acik):
    """Müdürlük satırları: kişi en yakın müdürlüğüne, temsilcilik personeli temsilciliklerin bağlı olduğu birime, diğerleri en üst birimine sayılır."""
    B = {b['id']: b for b in birim}; out = {}

    def bul(k):
        yol = []
        while k in B and k not in yol: yol.append(k); k = B[k]['ust']
        for i, x in enumerate(yol):
            t = kucuk(B[x]['tur'] or '')
            if 'müdürlük' in t and 'genel' not in t: return x
            if 'temsilcilik' in t and i + 1 < len(yol): return yol[i + 1]
        for i, x in enumerate(yol):
            if i + 1 == len(yol) or 'genel müdürlük' in kucuk(B[yol[i + 1]]['tur'] or '') or 'kurul' in kucuk(B[yol[i + 1]]['tur'] or ''): return x
        return None
    for k, n, alan in [(k, n, 'mevcut') for k, n in kisi.items()] + [(k, n, 'acik') for k, n in acik.items()]:
        x = bul(k)
        if x: out.setdefault(x, {'id': str(x), 'ad': B[x]['ad'], 'amir': B[x]['amir'], 'mevcut': 0, 'acik': 0})[alan] += n
    return [out[b['id']] for b in birim if b['id'] in out]


def yillik(k, norm, acik):
    """Kadroya bağlı kalemde plan onaylanınca kadro sayısı kalemde donar (kadro)."""
    return k['yillik'] if k['baz'] == 'sabit' else k['kisi'] * (k['kadro'] if k.get('kadro') is not None else norm if k['baz'] == 'norm' else acik)


class Butce:
    def __init__(self, para): self.para = para

    def _kadro(self, d):
        kisi = {}
        for p in d.kisiler().values():
            if p['calisiyor'] and p['birim']: kisi[p['birim']] = kisi.get(p['birim'], 0) + 1
        acik = d.acik_kadro(); L = bolumler(d.birimler(), kisi, acik)
        return L, sum(x['mevcut'] + x['acik'] for x in L), sum(x['acik'] for x in L)

    def _yillar(self, d): return [d.bugun.year + 1, d.bugun.year, d.bugun.year - 1]
    def _durum(self, d, yil, p): return 'Kapalı' if yil < d.bugun.year else 'Onaylı' if p and p['durum'] == 'onayli' else 'Taslak'

    def liste(self, actor):
        with self.para.ac(actor, yaz=False) as d:
            L, norm, acik = self._kadro(d); P = d.planlar(); G = {}; neden = d.neden() or ('' if d.kurum('gor') else 'Gerçekleşen tutarlar yalnız kurum genelinde İK görev yetkisi olan kişiye gösterilir.')
            if not neden:
                for r in d.kayitlar('bordro', hepsi=True):
                    i = donem_no(r['donem']); m = G.setdefault(str(i // 12), {}).setdefault(str(i % 12), {'ucret': 0, 'mesai': 0, 'kisi': 0}); m['ucret'] += r['veri']['brut']; m['mesai'] += r['veri']['mesai']; m['kisi'] += 1
            planlar = [{'yil': y, 'durum': self._durum(d, y, P.get(y)), 'version': P[y]['version'] if y in P else None, 'kalemler': [{**k, 'tutar': yillik(k, norm, acik)} for k in P[y]['veri']['kalemler']] if y in P else [], 'pay': P[y]['veri']['pay'] if y in P else None} for y in self._yillar(d)]
            adim, esik = akis_oku(d)
            return {'bugun': d.bugun, 'akislar': adim, 'esik': esik, 'yaz': d.kurum(), 'onay': d.kurum('onay'), 'neden': neden, 'bolumler': L, 'norm': norm, 'acikKadro': acik, 'planlar': planlar, 'gercek': {y: {m: {'ucret': v['ucret'] / 100, 'mesai': v['mesai'] / 100, 'kisi': v['kisi']} for m, v in M.items()} for y, M in G.items()},
                    'revizyonlar': [{**r['veri'], 'adimlar': r['veri'].get('adimlar') or AKIS[r['veri']['akis']][1], 'no': no(r), 'yil': r['yil'], 'sira': r['sira'], 'durum': r['durum'], 'version': r['version'], 'kim': d.ad(r['created_by']), 'benim': r['created_by'] == d.actor, 'at': r['created_at']} for r in d.revizyonlar()], 'log': d.loglar('butce')}

    def yaz(self, actor, b):
        f = getattr(self, '_' + b['islem'].replace('-', '_')) if isinstance(b, dict) and isinstance(b.get('islem'), str) and b['islem'] in ISLEMLER else None
        if not f: raise Invalid('Geçersiz işlem')
        with self.para.ac(actor) as d: return f(d, b) or {}

    def _plan(self, d, b, *ek, taslak=True, islem='yaz'):
        govde(b, 'yil', 'version', *ek); d.kurum_ister(islem); y = b['yil']
        if type(y) is not int or y not in self._yillar(d): raise Missing('Plan yılı bulunamadı')
        p = d.planlar().get(y)
        if (p['version'] if p else None) != (version(b['version']) if b['version'] is not None else None): raise Conflict(DEGISTI)
        durum = self._durum(d, y, p)
        if durum == 'Kapalı' or taslak and durum != 'Taslak': raise Conflict('%d planı %s; bu değişiklik yapılamaz.' % (y, 'kapalı' if durum == 'Kapalı' else 'onaylı'))
        return y, p or {'durum': 'taslak', 'veri': {'kalemler': [], 'pay': None}}

    @staticmethod
    def _kalem(p, ident):
        k = next((x for x in p['veri']['kalemler'] if x['id'] == ident), None)
        if not k: raise Missing('Kalem bulunamadı')
        return k

    def _kalem_yaz(self, d, b):
        y, p = self._plan(d, b, 'id', 'veri'); K = p['veri']['kalemler']; v = b['veri']; eski = self._kalem(p, b['id']) if b['id'] is not None else None
        if not isinstance(v, dict) or set(v) != {'ad', 'tur', 'baz', 'yillik', 'kisi', 'dagit', 'w', 'aktif', 'not'}: raise Invalid('Eksik veya fazla alan')
        ad = metin(v['ad'], 1, 'Kalem adını yazın.', 80)
        if any(x is not eski and kucuk(x['ad']) == kucuk(ad) for x in K): raise Conflict('Bu planda aynı adla başka bir kalem var.')
        if len(K) >= 60 and not eski: raise Invalid('Bir planda en çok 60 kalem olabilir.')
        sabit = secim(v['baz'], ('sabit', 'norm', 'acik')) == 'sabit'
        a = tam(v['yillik'], 1, UST, 'Yıllık tutarı girin (sıfırdan büyük).') if sabit else 0; kisi = 0 if sabit else tam(v['kisi'], 1, UST // 1000, 'Kadro başına tutarı girin (sıfırdan büyük).')
        if secim(v['dagit'], ('esit', 'elle')) == 'esit': w = [100 / 12] * 12
        else:
            w = v['w']
            if not isinstance(w, list) or len(w) != 12 or any(type(x) not in (int, float) or not 0 <= x <= 100 for x in w): raise Invalid('Aylık yüzdeler sıfır ya da büyük olmalı.')
            if abs(sum(w) - 100) > .0501: raise Invalid('Aylık yüzdelerin toplamı 100 olmalı (şu an ' + ('%g' % round(sum(w), 1)).replace('.', ',') + ').')
        aktif = dogru(v['aktif'])
        if eski and eski['aktif'] and not aktif: self._son_aktif(K)
        yeni = {'id': eski['id'] if eski else 'k%d' % (max([int(x['id'][1:]) for x in K], default=0) + 1), 'ad': ad, 'tur': secim(v['tur'], TURLER), 'baz': v['baz'], 'yillik': a, 'kisi': kisi, 'dagit': v['dagit'], 'w': w, 'aktif': aktif, 'not': metin(v['not'], 0, '', 300)}
        if eski: K[K.index(eski)] = yeni
        else: K.append(yeni)
        _, norm, acik = self._kadro(d); d.plan_yaz(y, p['durum'], p['veri']); d.log('butce', '%d planı: kalem %s · %s %s' % (y, 'düzenlendi' if eski else 'eklendi', ad, tl(yillik(yeni, norm, acik))), kod='kalem'); return {'id': yeni['id']}

    @staticmethod
    def _son_aktif(K):
        if sum(x['aktif'] for x in K) <= 1: raise Conflict('En az bir aktif kalem kalmalıdır.')

    def _kalem_aktif(self, d, b):
        y, p = self._plan(d, b, 'id'); k = self._kalem(p, b['id'])
        if k['aktif']: self._son_aktif(p['veri']['kalemler'])
        k['aktif'] = not k['aktif']; d.plan_yaz(y, p['durum'], p['veri']); d.log('butce', '%d planı: %s %s' % (y, k['ad'], 'etkinleştirildi' if k['aktif'] else 'pasife alındı'), kod='kalem')

    def _kalem_sira(self, d, b):
        y, p = self._plan(d, b, 'id', 'yon'); K = p['veri']['kalemler']; k = self._kalem(p, b['id']); i = K.index(k)
        if b['yon'] not in (-1, 1) or type(b['yon']) is not int or not 0 <= i + b['yon'] < len(K): raise Invalid('Satır daha fazla taşınamaz.')
        K[i], K[i + b['yon']] = K[i + b['yon']], K[i]; d.plan_yaz(y, p['durum'], p['veri']); d.log('butce', '%d planı: %s %s alındı' % (y, k['ad'], 'yukarı' if b['yon'] < 0 else 'aşağı'), kod='kalem')

    def _kalem_sil(self, d, b):
        y, p = self._plan(d, b, 'id'); k = self._kalem(p, b['id'])
        if any(r['yil'] == y and r['veri']['kalem'] == k['id'] for r in d.revizyonlar()): raise Conflict(k['ad'] + ' revizyon kaydı olduğu için silinemez. Pasife alabilirsiniz; kayıtlar korunur.')
        if k['aktif'] and len(p['veri']['kalemler']) > 1: self._son_aktif(p['veri']['kalemler'])
        p['veri']['kalemler'].remove(k); d.plan_yaz(y, p['durum'], p['veri']); d.log('butce', '%d planı: kalem silindi · %s' % (y, k['ad']), kod='kalem')

    def _kopya(self, d, b):
        y, p = self._plan(d, b); kaynak = d.planlar().get(y - 1)
        if not kaynak or not kaynak['veri']['kalemler']: raise Conflict('%d planında kopyalanacak kalem yok.' % (y - 1))
        p['veri']['kalemler'] = [{k: v for k, v in x.items() if k != 'kadro'} for x in kaynak['veri']['kalemler']]; d.plan_yaz(y, p['durum'], p['veri']); d.log('butce', '%d planı %d planından kopyalandı' % (y, y - 1), kod='plan')

    def _onayla(self, d, b):
        y, p = self._plan(d, b, islem='onay'); _, norm, acik = self._kadro(d); K = p['veri']['kalemler']
        for k in K:
            if k['baz'] != 'sabit': k['kadro'] = norm if k['baz'] == 'norm' else acik
        t = sum(yillik(k, norm, acik) for k in K if k['aktif'])
        if t <= 0: raise Conflict('Onay için en az bir aktif kalem ve sıfırdan büyük toplam gerekir.')
        d.plan_yaz(y, 'onayli', p['veri']); d.log('butce', '%d planı onaylandı · toplam %s' % (y, tl(t)), kod='plan')

    def _pay_yaz(self, d, b):
        y, p = self._plan(d, b, 'pay', taslak=False)
        if not isinstance(b['pay'], dict) or set(b['pay']) != {'loc', 'dir'}: raise Invalid('Eksik veya fazla alan')
        for alan, ad in (('loc', 'Lokasyon'), ('dir', 'Direktörlük')):
            P = b['pay'][alan]
            if not isinstance(P, dict) or not 1 <= len(P) <= 100 or any(not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', k) for k in P): raise Invalid('Geçersiz pay listesi')
            if any(type(v) not in (int, float) or not .1 <= v <= 100 for v in P.values()): raise Invalid(ad + ' paylarının her biri en az 0,1 olmalı.')
            if abs(sum(P.values()) - 100) > .0501: raise Invalid(ad + ' paylarının toplamı 100 olmalı (şu an ' + ('%g' % round(sum(P.values()), 1)).replace('.', ',') + ').')
        p['veri']['pay'] = b['pay']; d.plan_yaz(y, p['durum'], p['veri']); d.log('butce', '%d planı: lokasyon ve direktörlük payları güncellendi' % y, kod='pay')

    # ---- revizyon
    def _rev_ekle(self, d, b):
        govde(b, 'yil', 'kalem', 'eski', 'yeni', 'gerekce', 'akis'); d.kurum_ister(); y = b['yil']; p = d.planlar().get(y) if type(y) is int else None
        if not p or self._durum(d, y, p) != 'Onaylı': raise Conflict('Revizyon yalnız onaylı planlar için istenir.')
        k = next((x for x in p['veri']['kalemler'] if x['id'] == b['kalem'] and x['aktif']), None)
        if not k: raise Invalid('Revizyon kalemini seçin.')
        eski = yillik(k, 0, 0); yeni = tam(b['yeni'], 1, UST, 'Yeni tutarı girin (sıfırdan büyük).')
        if eski != b['eski']: raise Conflict(DEGISTI)
        if yeni == eski: raise Invalid('Yeni tutar eski tutardan farklı olmalı.')
        if k['baz'] != 'sabit' and not k['kadro']: raise Conflict('Bu kalemin bağlı olduğu kadro sayısı sıfır; tutarı değiştirilemez.')
        g = metin(b['gerekce'], 20, 'Gerekçe en az 20 karakter olmalı.', 500); a = tam(b['akis'], 0, 1, 'Onay akışını seçin.'); R = [r for r in d.revizyonlar() if r['yil'] == y]
        if any(r['durum'] == 'bekliyor' and r['veri']['kalem'] == k['id'] for r in R): raise Conflict('Bu kalem için onay bekleyen bir revizyon var; önce o sonuçlanmalı.')
        adim, esik = akis_oku(d)
        if a == 0 and (not eski or abs(yeni - eski) * 100 > esik * eski): raise Invalid('Fark %%%d üzerinde: “yüksek tutar” onay akışını seçin.' % esik)
        r = {'yil': y, 'sira': max([x['sira'] for x in R], default=0) + 1, 'durum': 'bekliyor', 'version': None, 'veri': {'kalem': k['id'], 'kalemAd': k['ad'], 'eski': eski, 'yeni': yeni, 'gerek': g, 'akis': a, 'adimlar': adim[a], 'adim': 0, 'not': ''}}
        d.revizyon_yaz(r); d.log('butce', '%s revizyon talebi: %s %s → %s' % (no(r), k['ad'], tl(eski), tl(yeni)), kod='revizyon'); return {'no': no(r)}

    def _rev(self, d, b, *ek):
        govde(b, 'yil', 'sira', 'version', *ek); r = next((x for x in d.revizyonlar() if (x['yil'], x['sira']) == (b['yil'], b['sira'])), None)
        if not r: raise Missing('Revizyon bulunamadı')
        if r['version'] != version(b['version']) or r['durum'] != 'bekliyor': raise Conflict(DEGISTI)
        return r, r['veri'], r['veri'].get('adimlar') or AKIS[r['veri']['akis']][1]  # talep açıldığı akışla sonuçlanır

    def _rev_onay(self, d, b):
        d.kurum_ister('onay'); r, v, adimlar = self._rev(d, b)
        if r['created_by'] == d.actor: raise Forbidden(KENDI)
        kim = adimlar[v['adim']]
        if v['adim'] + 1 < len(adimlar): v['adim'] += 1; d.revizyon_yaz(r); d.log('butce', '%s %s adımı onaylandı' % (no(r), kim), kod='revizyon'); return {'sonraki': adimlar[v['adim']]}
        p = d.planlar()[r['yil']]; k = self._kalem(p, v['kalem'])
        if self._durum(d, r['yil'], p) != 'Onaylı': raise Conflict('Plan artık onaylı değil; revizyon işlenemez.')
        if k['baz'] == 'sabit': k['yillik'] = v['yeni']
        else: k.update(kisi=round(v['yeni'] / k['kadro']))
        d.plan_yaz(r['yil'], p['durum'], p['veri']); r['durum'] = 'onaylandi'; v['not'] = 'Plana işlendi'; d.revizyon_yaz(r)
        d.log('butce', '%s onaylandı ve %d planına işlendi: %s %s → %s' % (no(r), r['yil'], v['kalemAd'], tl(v['eski']), tl(v['yeni'])), kod='revizyon'); return {'sonraki': None}

    def _rev_red(self, d, b):
        d.kurum_ister('onay'); r, v, adimlar = self._rev(d, b, 'gerekce')
        if r['created_by'] == d.actor: raise Forbidden(KENDI)
        g = metin(b['gerekce'], 5, 'Red gerekçesini yazın (en az 5 karakter).', 200); r['durum'] = 'reddedildi'; v['not'] = adimlar[v['adim']] + ' adımında reddedildi: ' + g; d.revizyon_yaz(r); d.log('butce', no(r) + ' reddedildi: ' + g, kod='revizyon')

    def _rev_geri(self, d, b):
        r, v, _ = self._rev(d, b)
        if r['created_by'] != d.actor: raise Forbidden('Talebi yalnız açan kişi geri çekebilir.')
        r['durum'] = 'geri'; v['not'] = 'Talep eden geri çekti'; d.revizyon_yaz(r); d.log('butce', no(r) + ' geri çekildi', kod='revizyon')


ISLEMLER = ('kalem-yaz', 'kalem-aktif', 'kalem-sira', 'kalem-sil', 'kopya', 'onayla', 'pay-yaz', 'rev-ekle', 'rev-onay', 'rev-red', 'rev-geri')
