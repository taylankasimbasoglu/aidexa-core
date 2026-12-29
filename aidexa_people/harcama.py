"""EXA-121: Harcama ve Avans. Talep, fiş ve ek belge, onay ve ret, istisna, ödeme takibi, kategori ve kurallar.

Durum: bekliyor | istisna | onay | odenecek | odendi | red. Onaylanan avans aynı işlemde Personel Borçları'nda plan, onaylanan
harcama alacak kalemi olur; ödenince kalem kapanır. Bankaya talimat gönderilmez: 'ödendi' İK'nın elle verdiği bilgidir.
"""
import re
from .borc import acik_avans, kalem_ac, kapat, plan_ac
from .domain import Conflict, Invalid, Missing, day
from .hassas import BELGE_BAYT
from .para import DEGISTI, dogru, govde, kucuk, metin, secim, tahmini_net, tam, tl, tutar

LTUR = ('Kişi başı günlük', 'Gecelik', 'Etkinlik başı', 'İşlem başı', 'Limitsiz')
EKLER = ('', 'Fatura', 'Teklif ya da fatura', 'Davetli listesi', 'Görev emri', 'Yol güzergâhı')
HAKIS = ('Harcama · birim amiri → Muhasebe', 'Harcama · birim amiri → İK → Muhasebe')
AAKIS = ('Avans · birim amiri → İK → Muhasebe', 'Avans · birim amiri → Muhasebe')
ALAN = {'fis': 'harcama_fis', 'ek': 'harcama_ek'}


def doldur(s, **k): return re.sub(r'\{(\w+)\}', lambda m: str(k.get(m[1], m[0])), s)
def fis_gerek(k, t): return k['fis'] == 0 or t > k['fis']


def engel(k, v):
    """Onayı durduran eksik; yoksa ''."""
    if not k: return ''
    if not v['fis'] and fis_gerek(k, v['tutar']): return 'Fiş olmadan onaylanamaz.'
    if k['bk'] and not v['bk']: return 'Bütçe kodu gerekir.'
    if k['ek'] and not v['ek']: return 'Ek belge (' + k['ek'] + ') gerekir.'
    return ''


class Harcama:
    def __init__(self, para): self.para = para

    def _cfg(self, d): return d.tanim('harcama', 'cfg', 'genel')
    def _kat(self, d): return {r['id']: r['veri'] for r in d.tanimlar('harcama', 'kategori')}

    # None: brüt ücret kayıtlı değil, sınır denetlenemez; talep istisna onayı ister
    def _net_asim(self, d, ucretler, sub, v, oran):
        b = ucretler.get(sub)
        return None if b is None else v['tutar'] * 100 > tahmini_net(b) * oran * v['tk']

    def liste(self, actor):
        with self.para.ac(actor, yaz=False) as d:
            neden = d.neden(); cfg = self._cfg(d)
            out = {'acik': not neden, 'neden': neden, 'bugun': d.bugun, 'ay': d.bu_ay(), 'kurum': not neden and d.kurum(), 'cfg': cfg['veri'], 'cfgSurum': cfg['version'], 'kategoriler': d.tanimlar('harcama', 'kategori'),
                   'log': d.loglar('harcama') if not neden else [], 'kisiler': [], 'acikAvans': [], 'items': [], 'enCokBayt': BELGE_BAYT}
            if neden: return out
            hepsi = d.kayitlar('harcama', 'avans', hepsi=True)
            for k in out['kategoriler']: k['n'] = sum(r['tur'] == 'harcama' and r['veri']['kat'] == k['id'] for r in hepsi)
            out['kisiler'] = [s for s, p in d.kisiler().items() if p['calisiyor'] and (d.izin(s, 'yaz') or s == d.actor and d.kapsam()['yaz'])]
            out['acikAvans'] = sorted({r['subject'] for r in d.kayitlar('plan') if r['acik'] and r['veri']['tur'] == 'avans' and d.izin(r['subject'])})
            L = [r for r in d.kayitlar('harcama', 'avans') if d.izin(r['subject'])]; U = d.ucretler(); iban = d.ibanli()
            for r in L:
                v = r['veri']
                out['items'].append({**v, 'id': r['id'], 'tur': r['tur'], 'subject': r['subject'], 'ad': d.ad(r['subject']), 'version': r['version'], 'at': r['created_at'], 'iban': r['subject'] in iban, 'yaz': d.izin(r['subject'], 'yaz'), 'onay': d.izin(r['subject'], 'onay'),
                                     **({'netAsim': self._net_asim(d, U, r['subject'], v, cfg['veri']['kesintiOran'])} if r['tur'] == 'avans' and v['durum'] == 'bekliyor' else {})})
            d.goruldu([r['subject'] for r in L], 'harcama')
        return out

    def belge(self, actor, ident, alan):
        if alan not in ALAN: raise Missing('Belge bulunamadı')
        with self.para.ac(actor, yaz=False) as d:
            r = d.kayit(ident, None, 'harcama')
            if not d.izin(r['subject']): d.ister(r['subject'], 'gor')
            f = r['veri'][alan]
            if not f: raise Missing('Belge bulunamadı')
            x = d.belge(r['subject'], ALAN[alan], f['id']); d.goruldu([r['subject']], 'belge:' + ALAN[alan], f['id'])
        return x

    def yaz(self, actor, b):
        f = getattr(self, '_' + b['islem'].replace('-', '_')) if isinstance(b, dict) and isinstance(b.get('islem'), str) and b['islem'] in ISLEMLER else None
        if not f: raise Invalid('Geçersiz işlem')
        with self.para.ac(actor) as d: return f(d, b) or {}

    # ---- harcama talebi
    def _harcama_ekle(self, d, b):
        govde(b, 'subject', 'kat', 'birim', 'tarih', 'tutar', 'ack', 'bk', 'fis', 'ek'); sub = d.calisan(b['subject']); d.ister(sub, kendi=True); c = self._cfg(d)['veri']
        k = self._kat(d).get(b['kat'] if isinstance(b['kat'], str) else '')
        if not k or not k['aktif']: raise Invalid('Kategori seçin.')
        t = tutar(b['tutar'], 'Tutarı girin (sıfırdan büyük).'); tarih = day(b['tarih'])
        if tarih > d.bugun: raise Invalid('Harcama tarihi bugün ya da daha önce olmalı.')
        u = next((x for x in d.birimler() if str(x['id']) == b['birim']), None)  # A-283: birim elle yazılmaz, İnsan Kaynakları'ndaki kayıttan gelir
        if b['birim'] and not u: raise Invalid('Birimi listeden seçin. Liste değiştiyse sayfayı yenileyin.')
        ack, bk, asim = metin(b['ack'], 0, '', 300), metin(b['bk'], 0, '', 40), bool(k['limit'] and t > k['limit'])
        deg = dict(limit=tl(k['limit'] or 0), min=c['minAsim'], kategori=k['ad'], esik=tl(k['fis']) if k['fis'] else 'Her tutarda')
        if k['kural'] == 'her' and not ack: raise Invalid('Açıklama yazın.')
        if k['kural'] == 'asim' and asim and not ack: raise Invalid('Limit aşımında açıklama zorunludur.')
        if not b['fis'] and fis_gerek(k, t): raise Invalid(doldur(c['fisUyari'], **deg))
        if k['bk'] and not bk: raise Invalid('Bu kategoride bütçe kodu gerekir.')
        if k['ek'] and not b['ek']: raise Invalid('Ek belge gerekir: ' + k['ek'] + '.')
        if asim and k['kural'] != 'ops' and len(ack) < c['minAsim']: raise Invalid(doldur(c['asimUyari'], **deg))
        F = {a: d.belge_ekle(sub, ALAN[a], b[a]) if b[a] else None for a in ALAN}
        i = d.ekle('harcama', sub, {'kat': b['kat'], 'katAd': k['ad'], 'birim': u['ad'] if u else '', 'birimId': str(u['id']) if u else None, 'tarih': tarih.isoformat(), 'tutar': t, 'ack': ack or '—', 'bk': bk, **F, 'durum': 'bekliyor', 'not': '', 'od': None, 'mahsup': 0})
        d.log('harcama', 'Harcama gönderildi: ' + k['ad'], sub, 'ekle'); return {'id': i}

    def _belge_ekle(self, d, b):
        govde(b, 'id', 'version', 'alan', 'dosya'); r = d.kayit(b['id'], b['version'], 'harcama'); d.ister(r['subject'], kendi=True); a = secim(b['alan'], tuple(ALAN))
        if r['veri']['durum'] != 'bekliyor' or r['veri'][a]: raise Conflict(DEGISTI)
        r['veri'][a] = d.belge_ekle(r['subject'], ALAN[a], b['dosya']); d.yaz(r); d.log('harcama', 'Harcamaya fiş eklendi' if a == 'fis' else 'Harcamaya ek belge eklendi', r['subject'], 'belge')

    # ---- avans talebi
    def _avans_ekle(self, d, b):
        b = dict(b); ack = metin(b.pop('ack', ''), 0, '', 200); govde(b, 'subject', 'tutar', 'taksit'); sub = d.calisan(b['subject']); d.ister(sub, kendi=True); t = tutar(b['tutar'], 'Avans tutarını girin.'); n = tam(b['taksit'], 1, 12, 'Taksit sayısı 1 ile 12 arasında tam sayı olmalı.')
        if t < n * 100: raise Invalid('Tutar bu taksit sayısına bölünemez.')
        if any(r['acik'] and r['veri']['durum'] in ('bekliyor', 'istisna') for r in d.kayitlar('avans', sub=sub)): raise Conflict(d.ad(sub) + ' için sonuçlanmamış bir avans talebi var; önce o sonuçlanmalı.')
        i = d.ekle('avans', sub, {**({'ack': ack} if ack else {}), 'tutar': t, 'tk': n, 'tarih': d.bugun.isoformat(), 'durum': 'bekliyor', 'not': '', 'od': None}); d.log('harcama', 'Avans talebi gönderildi', sub, 'ekle'); return {'id': i}

    def _kural_disi(self, d, r, c):
        v = r['veri']
        return v['tutar'] > c['maxTutar'] or v['tk'] > c['maxTaksit'] or v['tutar'] > c['maxAylik'] * v['tk'] or bool(c['acikAvans'] and acik_avans(d, r['subject'])) or self._net_asim(d, {r['subject']: d.ucret(r['subject'])}, r['subject'], v, c['kesintiOran']) is not False

    # ---- karar
    def _karar(self, d, b, durumlar, *ek):
        govde(b, 'id', 'version', *ek); r = d.kayit(b['id'], b['version'], 'harcama', 'avans'); d.ister(r['subject'], 'onay')
        if r['veri']['durum'] not in durumlar: raise Conflict(DEGISTI)
        return r, r['veri']

    def _onayla(self, d, b):
        r, v = self._karar(d, b, ('bekliyor', 'istisna')); sub = r['subject']
        if r['tur'] == 'harcama':
            k = self._kat(d).get(v['kat']); e = engel(k, v)
            if e: raise Conflict(e)
            kalem_ac(d, sub, 'harcama', v['tutar'], (k['ad'] if k else v['katAd']) + ' iadesi (Harcama ve Avans)', 'Harcama fişi/faturası' if v['fis'] else '', str(r['id']))
            d.log('harcama', 'Harcama onaylandı', sub, 'onay')
        else:
            c = self._cfg(d)['veri']; ist = v['durum'] == 'istisna'
            if not ist and self._kural_disi(d, r, c): raise Conflict('Talep kural dışı; önce istisna onayı istenmeli.')
            plan_ac(d, sub, 'avans', v['tutar'], v['tk'], d.bu_ay() + c['ilkAy'], 'Harcama ve Avans talebi', 'Avans talep formu', str(r['id']))
            if ist: v['not'] = 'İstisna onayı verildi'
            d.log('harcama', 'Avans istisna onayıyla onaylandı' if ist else 'Avans onaylandı', sub, 'onay'); d.log('borc', 'Harcama ve Avans ekranından plan açıldı', sub, 'ekle')
        v['durum'] = 'onay'; d.yaz(r)

    def _istisna(self, d, b):
        r, v = self._karar(d, b, ('bekliyor',))
        if r['tur'] != 'avans' or not self._kural_disi(d, r, self._cfg(d)['veri']): raise Conflict('Talep kural içinde; istisna onayı gerekmez.')
        v['durum'] = 'istisna'; d.yaz(r); d.log('harcama', 'İstisna onayı istendi', r['subject'], 'istisna')

    def _reddet(self, d, b):
        r, v = self._karar(d, b, ('bekliyor', 'istisna'), 'gerekce'); v['not'] = metin(b['gerekce'], 5, 'Red gerekçesini yazın (en az 5 karakter).', 300)
        v['durum'] = 'red'; r['acik'] = False; d.yaz(r); d.log('harcama', 'Harcama reddedildi' if r['tur'] == 'harcama' else 'Avans talebi reddedildi', r['subject'], 'red')

    # ---- ödeme takibi
    def _odeme(self, d, b):
        govde(b, 'kayitlar', 'durum'); hedef = secim(b['durum'], ('odenecek', 'odendi')); once = 'onay' if hedef == 'odenecek' else 'odenecek'; L = b['kayitlar']
        if not isinstance(L, list) or not 1 <= len(L) <= 300 or any(not isinstance(x, dict) or set(x) != {'id', 'version'} for x in L): raise Invalid('Kayıt seçin.')
        for x in L:
            r = d.kayit(x['id'], x['version'], 'harcama', 'avans'); v = r['veri']; d.ister(r['subject'])
            if v['durum'] != once: raise Conflict(DEGISTI)
            v['durum'] = hedef
            if hedef == 'odendi':
                v['od'] = d.bugun.isoformat(); r['acik'] = False
                if r['tur'] == 'harcama':
                    for k in d.kayitlar('kalem', sub=r['subject']):
                        if k['acik'] and k['veri']['kaynak'] == str(r['id']): kapat(d, k, 'Ödendi', 'g', once=once); d.yaz(k)
            d.yaz(r); d.log('harcama', 'Ödemeye alındı' if hedef == 'odenecek' else 'Ödendi olarak işaretlendi', r['subject'], 'odeme')

    # ---- kategori ve kurallar
    def _kategori(self, d, b, *ek):
        govde(b, 'id', 'version', *ek); return d.tanim('harcama', 'kategori', b['id'], b['version'], 'Kategori bulunamadı')

    def _kategori_yaz(self, d, b):
        govde(b, 'id', 'version', 'veri'); d.kurum_ister(); v = b['veri']
        if not isinstance(v, dict) or set(v) != {'ad', 'limit', 'ltur', 'fis', 'kural', 'bk', 'ek', 'aktif'}: raise Invalid('Eksik veya fazla alan')
        r = d.tanim('harcama', 'kategori', b['id'], b['version'], 'Kategori bulunamadı') if b['id'] is not None else None; K = d.tanimlar('harcama', 'kategori')
        ad = metin(v['ad'], 1, 'Kategori adını yazın.', 60)
        if any(x['id'] != (r and r['id']) and kucuk(x['veri']['ad']) == kucuk(ad) for x in K): raise Conflict('Bu adla başka bir kategori var.')
        ltur = secim(v['ltur'], LTUR); lim = None if ltur == 'Limitsiz' else tutar(v['limit'], 'Limit tutarını girin (sıfırdan büyük) ya da limit türünü “Limitsiz” seçin.')
        yeni = {'ad': ad, 'limit': lim, 'ltur': ltur, 'fis': tutar(v['fis'], 'Fiş zorunluluk eşiğini girin (0 = her tutarda fiş).', sifir=True), 'kural': secim(v['kural'], ('her', 'asim', 'ops')), 'bk': dogru(v['bk']), 'ek': secim(v['ek'], EKLER), 'aktif': dogru(v['aktif'])}
        if r and r['veri']['aktif'] and not yeni['aktif'] and sum(x['veri']['aktif'] for x in K) <= 1: raise Conflict('En az bir aktif kategori kalmalıdır.')
        if r: d.tanim_yaz('harcama', r, yeni); i = r['id']; eski = r['veri']['ad']; d.log('harcama', 'Kategori düzenlendi: ' + ad + (' (önceki ad: ' + eski + ')' if eski != ad else ''), kod='kategori')
        else: i = d.tanim_ekle('harcama', 'kategori', yeni); d.log('harcama', 'Kategori eklendi: ' + ad, kod='kategori')
        return {'id': i}

    def _kategori_aktif(self, d, b):
        d.kurum_ister(); r = self._kategori(d, b); a = r['veri']['aktif']
        if a and sum(x['aktif'] for x in self._kat(d).values()) <= 1: raise Conflict('En az bir aktif kategori kalmalıdır.')
        d.tanim_yaz('harcama', r, {**r['veri'], 'aktif': not a}); d.log('harcama', ('Kategori pasife alındı: ' if a else 'Kategori etkinleştirildi: ') + r['veri']['ad'], kod='kategori')

    def _kategori_sira(self, d, b):
        govde(b, 'id', 'yon'); d.kurum_ister(); ad = d.tanim_tasi('harcama', 'kategori', b['id'], b['yon'])['ad']
        d.log('harcama', 'Kategori sırası değişti: ' + ad + (' yukarı alındı' if b['yon'] < 0 else ' aşağı alındı'), kod='kategori')

    def _kategori_sil(self, d, b):
        d.kurum_ister('sil'); r = self._kategori(d, b); n = sum(x['veri']['kat'] == r['id'] for x in d.kayitlar('harcama', hepsi=True))
        if n: raise Conflict('Kategori kullanımda (%d kayıt); silinemez.' % n)
        if r['veri']['aktif'] and sum(x['aktif'] for x in self._kat(d).values()) <= 1: raise Conflict('En az bir aktif kategori kalmalıdır.')
        d.tanim_sil('harcama', r); d.log('harcama', 'Kategori silindi: ' + r['veri']['ad'], kod='kategori')

    def _cfg_yaz(self, d, b):
        govde(b, 'bolum', 'version', 'veri'); d.kurum_ister(); r = d.tanim('harcama', 'cfg', 'genel', b['version']); v = b['veri']; B = secim(b['bolum'], tuple(BOLUM))
        if not isinstance(v, dict) or set(v) != set(BOLUM[B]): raise Invalid('Eksik veya fazla alan')
        if B == 'avans':
            mt = tutar(v['maxTutar'], 'Azami avans tutarı sıfırdan büyük olmalı.'); tam(v['maxTaksit'], 1, 12, 'Azami taksit 1 ile 12 arasında tam sayı olmalı.')
            tutar(v['maxAylik'], (e := 'Aylık kesinti azami tutarı sıfırdan büyük ve azami avans tutarını aşmayan bir değer olmalı.'), mt, e)
            tam(v['kesintiOran'], 1, 100, 'Kesinti oranı 1 ile 100 arasında olmalı. (Örnek değer: %25)'); tam(v['ilkAy'], 1, 3, 'İlk kesinti ayını seçin.'); dogru(v['acikAvans'])
            v = {**v, 'istisna': metin(v['istisna'], 1, 'İstisna koşulunu yazın.', 200)}; op = 'Avans kuralları güncellendi: azami %s, %d taksit' % (tl(mt), v['maxTaksit'])
        elif B == 'uyari':
            tam(v['minAsim'], 5, 200, 'Açıklama en az karakter sayısı 5 ile 200 arasında tam sayı olmalı.'); v = {**v, **{k: metin(v[k], 1, 'İki uyarı metni de dolu olmalı.', 300) for k in ('asimUyari', 'fisUyari')}}
            kotu = [x for x in re.findall(r'\{\w+\}', v['asimUyari'] + ' ' + v['fisUyari']) if x not in ('{limit}', '{min}', '{esik}', '{kategori}')]
            if kotu: raise Invalid('Tanımsız değişken: ' + kotu[0] + '. Kullanılabilir: {limit}, {min}, {esik}, {kategori}.')
            op = 'Uyarı metinleri güncellendi (aşım açıklaması en az %d karakter)' % v['minAsim']
        else: secim(v['hAkis'], HAKIS); secim(v['aAkis'], AAKIS); op = 'Onay akışı seçildi: ' + v['hAkis'] + ' / ' + v['aAkis']
        d.tanim_yaz('harcama', r, {**r['veri'], **v}); d.log('harcama', op, kod='kural')


BOLUM = {'avans': ('maxTutar', 'maxTaksit', 'maxAylik', 'kesintiOran', 'ilkAy', 'acikAvans', 'istisna'), 'uyari': ('minAsim', 'fisUyari', 'asimUyari'), 'akis': ('hAkis', 'aAkis')}
ISLEMLER = ('harcama-ekle', 'belge-ekle', 'avans-ekle', 'onayla', 'istisna', 'reddet', 'odeme', 'kategori-yaz', 'kategori-aktif', 'kategori-sira', 'kategori-sil', 'cfg-yaz')
