"""EXA-133 (A-43): Personelin tebliği okuması ve onayı, ekler, kısa sınav, imzalı belge, sorular, hatırlatma ve gecikme (migrations/095).

Kişi yalnız muhatabı olduğu yayındaki tebliği görür. Onay kutusu, belge sonuna kadar kaydırılmadan ve en az okuma süresi dolmadan açılmaz: süreyi
sunucu belgenin ilk açılışından ölçer, sona gelindiğini ekran bildirir. İzinli ya da raporlu geçen süre son tarihi işe dönüşe göre uzatır.
Dosya 700 KB'lik parçalarla yüklenir ve parça parça şifrelenir; toplam sınır ayardan gelir, boşsa sınır yoktur.
"""
import base64
import binascii
from datetime import timedelta
from .bildirim_metni import metin as bildirim
from .db import uuid
from .domain import Conflict, Invalid, Missing, shape, text, today, version
from .hassas import Kapali, belge_adi, belge_coz
from .ik_rapor import IK_LISTE, bildir
from .okundu import Kadro
from .personnel import Personnel
from .teblig_duzen import rev_yaz

S = 'aidexa_people.'
PARCA = 700 * 1024
BEYAN = 'Okudum, anladım, kabul ediyorum'
HATIRLAT = (30, 7, 0)
AYAR = {'ana_sn': (0, 3600), 'bilgi_sn': (0, 3600), 'onay_sn': (0, 3600), 'dosya_mb': (1, 100000), 'amir_gun': (1, 365), 'ik_gun': (1, 365), 'izin_gun': (0, 60), 'gozden_ay': (1, 120)}
BOS = ('dosya_mb', 'gozden_ay')  # boş bırakılabilen ayarlar


def ayar(c): return c.execute('SELECT ana_sn,bilgi_sn,onay_sn,dosya_mb,amir_gun,ik_gun,izin_gun,gozden_ay,version FROM ' + S + 'teblig_ayar').fetchone()


def sinav_oku(L):
    """En çok üç soru; her soruda iki ile dört seçenek ve bir doğru yanıt."""
    if not isinstance(L, list) or len(L) > 3: raise Invalid('Kısa sınavda en çok üç soru olabilir')
    o = []
    for q in L:
        shape(q, ('s', 'o', 'd'))
        if not isinstance(q['o'], list) or not 2 <= len(q['o']) <= 4: raise Invalid('Her soruda iki ile dört seçenek olabilir')
        if type(q['d']) is not int or not 0 <= q['d'] < len(q['o']): raise Invalid('Doğru yanıtı işaretleyin')
        o.append({'s': text(q['s'], 300, False), 'o': [text(x, 200, False) for x in q['o']], 'd': q['d']})
    return o


def sinav_tam(L):
    if any(not q['s'] or not all(q['o']) for q in L): raise Invalid('Sınav sorularını ve seçeneklerini doldurun')
    if any(len(set(q['o'])) != len(q['o']) for q in L): raise Invalid('Bir sorunun seçenekleri birbirinden farklı olmalı')


def ekler(c, ids):
    """Tebliğ kimliği -> ekleri."""
    o = {i: [] for i in ids}
    for r in c.execute('SELECT e.teblig,e.dosya,e.tip,e.kime,d.ad,d.bicim,d.boyut,u.name AS kime_ad FROM ' + S + 'teblig_ek e JOIN ' + S + 'teblig_dosya d ON d.id=e.dosya LEFT JOIN ' + S + 'units u ON u.id=e.kime WHERE e.teblig=ANY(%s) ORDER BY e.teblig,e.sira', (list(ids),)).fetchall():
        o[r['teblig']].append({'dosya': str(r['dosya']), 'ad': r['ad'], 'bicim': r['bicim'], 'boyut': r['boyut'], 'tip': r['tip'], 'kime': str(r['kime']) if r['kime'] else None, 'kimeAd': (r['kime_ad'] or 'Silinmiş birim') if r['kime'] else 'Herkese'})
    return o


def belge_bilgisi(c, dosya):
    """kaynak: belge Doküman Yönetimi'ndeki bir dokümana bağlıysa onun numarası ve sürümü."""
    r = c.execute('SELECT t.id,t.ad,t.bicim,t.boyut,d.surum,n.no FROM ' + S + 'teblig_dosya t LEFT JOIN ' + S + 'dokuman_dosya d ON d.id=t.kaynak LEFT JOIN ' + S + 'talimat_no n ON n.talimat=d.hedef WHERE t.id=%s', (dosya,)).fetchone() if dosya else None
    return {'dosya': str(r['id']), 'ad': r['ad'], 'bicim': r['bicim'], 'boyut': r['boyut'], 'kaynak': {'no': r['no'] or '', 'surum': r['surum']} if r['surum'] else None} if r else None


def _uygun(c, actor, D, T):
    """Bağlanabilecek dosyalar: kişinin kendi yükledikleri ve bu tebliğde ya da önceki sürümünde duranlar."""
    return {r['id'] for r in c.execute('SELECT d.id FROM ' + S + "teblig_dosya d WHERE d.id=ANY(%s) AND d.hazir AND d.tur='ek' AND (d.created_by=%s OR EXISTS(SELECT 1 FROM " + S + 'teblig_ek e WHERE e.dosya=d.id AND e.teblig=ANY(%s)) OR EXISTS(SELECT 1 FROM ' + S + 'teblig t WHERE t.belge=d.id AND t.id=ANY(%s))) FOR SHARE OF d', (D, actor, T, T)).fetchall()}


def belge_denetle(c, actor, tid, belge, L, onceki=None):
    """Dışarıda hazırlanan ana belge; aynı dosya ek olarak da konamaz."""
    if belge is None: return
    if isinstance(L, list) and any(isinstance(e, dict) and str(e.get('dosya')) == str(belge) for e in L): raise Invalid('Aynı dosya iki kez eklenemez')
    if not _uygun(c, actor, [belge], [x for x in (tid, onceki) if x]): raise Invalid('Hazır belge bulunamadı ya da yüklemesi bitmedi')


def ek_yaz(c, actor, tid, L, onceki=None):
    """Taslağın ek listesini yazar. Kişi yalnız kendi yüklediği ya da bu tebliğde veya önceki sürümünde duran dosyayı bağlayabilir."""
    if not isinstance(L, list) or len(L) > 20: raise Invalid('Bir tebliğe en çok 20 ek konabilir')
    V = []
    for e in L:
        shape(e, ('dosya', 'tip', 'kime'))
        if e['tip'] not in ('bilgi', 'onay'): raise Invalid('Ek türünü seçin')
        V.append((uuid(e['dosya']), e['tip'], uuid(e['kime']) if e['kime'] is not None else None))
    D = [v[0] for v in V]
    if len(set(D)) != len(D): raise Invalid('Aynı dosya iki kez eklenemez')
    uygun = _uygun(c, actor, D, [x for x in (tid, onceki) if x])
    if uygun != set(D): raise Invalid('Eklenen dosya bulunamadı ya da yüklemesi bitmedi')
    K = {v[2] for v in V if v[2]}
    if K and c.execute('SELECT count(*) AS n FROM ' + S + 'units WHERE id=ANY(%s) AND active', (list(K),)).fetchone()['n'] != len(K): raise Invalid('Ekin gideceği birim bulunamadı')
    c.execute('DELETE FROM ' + S + 'teblig_ek WHERE teblig=%s', (tid,))
    for i, (d, tip, kime) in enumerate(V): c.execute('INSERT INTO ' + S + 'teblig_ek(teblig,dosya,sira,tip,kime) VALUES(%s,%s,%s,%s,%s)', (tid, d, i, tip, kime))


def ek_kisileri(K, kime, M): return {s for s in M if K.kisi.get(s) and str(kime) in {str(x) for x in K.zincir[K.kisi[s]]}}


def ek_denetle(c, K, tid, M):
    for e in ekler(c, [tid])[tid]:
        if e['kime'] and not ek_kisileri(K, e['kime'], M): raise Invalid('“%s” ekinin gideceği birimde muhatap yok' % e['ad'])


def ek_dondur(c, K, tid, M):
    """Yayın anında birime özel ekin kişileri yazılır. Planlı yayında birim boşaldıysa ek kimseye gitmez."""
    for e in ekler(c, [tid])[tid]:
        if e['kime']:
            for s in sorted(ek_kisileri(K, e['kime'], M)): c.execute('INSERT INTO ' + S + 'teblig_ek_kisi(teblig,dosya,subject) VALUES(%s,%s,%s)', (tid, e['dosya'], s))


# ---------- kişinin son tarihi
def _is_gunu(g):
    while g.weekday() > 4: g += timedelta(days=1)
    return g


def izinler(c, L, bas):
    """Kişi -> onaylı izin ve raporları, eskiden yeniye."""
    o = {}
    for r in c.execute('SELECT subject,starts,ends FROM ' + S + "leave_request WHERE subject=ANY(%s) AND status IN ('approved','completed') AND ends>=%s ORDER BY starts,ends", (sorted(L), bas)).fetchall(): o.setdefault(r['subject'], []).append((r['starts'], r['ends']))
    return o


def son_gun(son, izin, ek):
    """Süre içinde izne ayrılan kişinin süresi döndüğü gün başlar; bitişik izinler tek izin sayılır."""
    for bas, bit in izin:
        if bas <= son: son = max(son, _is_gunu(bit + timedelta(days=1)) + timedelta(days=ek))
    return son


def durumlar(c, T, a=None):
    """Tebliğ kimliği -> {kişi: durum satırı}. T yayımlanmış tebliğlerdir."""
    a = a or ayar(c); ids = [t['id'] for t in T]; o = {i: {} for i in ids}; g = today()
    if not ids: return o
    for r in c.execute('SELECT m.teblig,m.subject,(SELECT min(k.acildi_at) FROM ' + S + 'teblig_okuma k WHERE k.teblig=m.teblig AND k.subject=m.subject) AS acildi,y.at AS onay,i.at AS imza,i.dosya FROM ' + S + 'teblig_muhatap m LEFT JOIN ' + S + 'teblig_onay y ON y.teblig=m.teblig AND y.subject=m.subject '
                       'LEFT JOIN LATERAL (SELECT at,dosya FROM ' + S + 'teblig_imza x WHERE x.teblig=m.teblig AND x.subject=m.subject ORDER BY at DESC LIMIT 1) i ON true WHERE m.teblig=ANY(%s)', (ids,)).fetchall(): o[r['teblig']][r['subject']] = r
    acik = {s for t in T for s in o[t['id']] if t['durum'] == 'yayinda'}; I = izinler(c, acik, min((t['yayin_at'].date() for t in T))) if acik else {}
    for t in T:
        for s, r in o[t['id']].items():
            bit = bool(r['onay'] and (r['imza'] or not t['imza'])); L = [x for x in I.get(s, []) if x[1] >= t['yayin_at'].date()]; son = son_gun(t['son_tarih'], L, a['izin_gun']) if t['durum'] == 'yayinda' else t['son_tarih']; izinli = any(b <= g <= e for b, e in L)
            gec = t['durum'] == 'yayinda' and not bit and not izinli and son < g
            o[t['id']][s] = {'acildi': r['acildi'], 'onay': r['onay'], 'imza': r['imza'], 'dosya': str(r['dosya']) if r['dosya'] else None, 'son': son, 'bitti': bit, 'gecikti': gec, 'izinli': izinli,
                             'durum': 'tamam' if bit else 'kapandi' if t['durum'] != 'yayinda' else 'gecikti' if gec else 'izinli' if izinli else 'imza' if r['onay'] else 'okunuyor' if r['acildi'] else 'yeni'}
    return o


class TebligOkuma:
    def __init__(self, store, hassas): self.store, self.h = store, hassas

    # ---------- kişinin kendi tebliğleri
    SEC = 'SELECT t.*,btrim(concat(h.first_name,\' \',h.last_name)) AS hazirlayan_ad FROM ' + S + 'teblig t JOIN ' + S + 'teblig_muhatap m ON m.teblig=t.id AND m.subject=%s LEFT JOIN ' + S + 'person h ON h.subject=t.hazirlayan WHERE t.yayin_at IS NOT NULL '

    @staticmethod
    def _ozet(t, k): return {**{a: t[a] for a in ('no', 'revizyon', 'konu', 'tur', 'oncelik', 'imza', 'yururluk')}, 'rev': rev_yaz((t['tasarim'] or {}).get('rev') or 'R', t['revizyon']), 'id': str(t['id']), 'hazirlayanAd': t['hazirlayan_ad'] or '', 'yayinAt': t['yayin_at'], 'yayinDurumu': t['durum'], **k}

    def benim(self, actor):
        """Yayındakilerin tamamı; geri çekilen ya da yenilenenlerden yalnız kişinin onayladıkları."""
        with self.store.tx() as c:
            T = c.execute(self.SEC + 'ORDER BY t.yayin_at DESC LIMIT 1000', (actor,)).fetchall(); D = durumlar(c, T)
            L = [self._ozet(t, D[t['id']][actor]) for t in T if t['durum'] == 'yayinda' or D[t['id']][actor]['onay']]
        return {'today': today(), 'items': L}

    def _benim(self, c, actor, ident, kilit=False):
        """Kişinin yayındaki tebliği. Yazmada muhatap satırı kilitlenir; aynı anda iki onay ya da geri çekme yarışmaz."""
        ident = uuid(ident)
        if kilit: c.execute('SELECT 1 FROM ' + S + 'teblig WHERE id=%s FOR SHARE', (ident,)); c.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))', ('teblig:%s:%s' % (ident, actor),))
        t = c.execute(self.SEC + 'AND t.id=%s', (actor, ident)).fetchone()
        if not t: raise Missing('Tebliğ bulunamadı')
        k = durumlar(c, [t])[t['id']][actor]
        if t['durum'] != 'yayinda' and (kilit or not k['onay']): raise (Conflict('Bu tebliğ yayından kalktı') if kilit else Missing('Tebliğ bulunamadı'))
        return t, k

    @staticmethod
    def _belgeler(c, t, actor, a):
        """Kişinin okuyacağı belgeler: ana metin ya da hazır belge ve kendisine açık ekler."""
        h = belge_bilgisi(c, t['belge']); ana = {'belge': h['dosya'], 'ad': h['ad'], 'tip': 'ana', 'bicim': h['bicim'], 'boyut': h['boyut']} if h else {'belge': str(t['id']), 'ad': 'Tebliğ metni', 'tip': 'ana', 'bicim': None, 'boyut': None}
        ozel = {str(r['dosya']) for r in c.execute('SELECT dosya FROM ' + S + 'teblig_ek_kisi WHERE teblig=%s AND subject=%s', (t['id'], actor)).fetchall()}
        B = [ana] + [{'belge': e['dosya'], 'ad': e['ad'], 'tip': e['tip'], 'bicim': e['bicim'], 'boyut': e['boyut']} for e in ekler(c, [t['id']])[t['id']] if not e['kime'] or e['dosya'] in ozel]
        O = {str(r['belge']): r for r in c.execute('SELECT belge,acildi_at,okundu_at,extract(epoch FROM clock_timestamp()-acildi_at)::float8 AS sn FROM ' + S + 'teblig_okuma WHERE teblig=%s AND subject=%s', (t['id'], actor)).fetchall()}
        for b in B: r = O.get(b['belge']); lim = a[b['tip'] + '_sn']; b.update(okundu=r['okundu_at'] if r else None, kalan=0 if r and r['okundu_at'] else max(0, int(-(-(lim - r['sn']) // 1))) if r else lim, acildi=bool(r))
        return B

    def oku(self, actor, ident):
        with self.store.tx() as c:
            t, k = self._benim(c, actor, ident); a = ayar(c)
            Q = c.execute('SELECT id,soru,at,yanit,yanit_at FROM ' + S + 'teblig_soru WHERE teblig=%s AND subject=%s ORDER BY at', (t['id'], actor)).fetchall()
            return {**self._ozet(t, k), 'metin': t['metin'], 'belgeler': self._belgeler(c, t, actor, a), 'sinav': [{'s': q['s'], 'o': q['o']} for q in t['sinav']], 'sorular': [dict(q, id=str(q['id'])) for q in Q], 'dosyaMb': a['dosya_mb'], 'beyan': BEYAN}

    def _belge(self, c, t, actor, belge):
        b = next((b for b in self._belgeler(c, t, actor, ayar(c)) if b['belge'] == str(uuid(belge))), None)
        if not b: raise Missing('Belge bulunamadı')
        return b

    def ac(self, actor, ident, d):
        """Belge ekranda açıldı: okuma süresi ilk açılışta başlar."""
        shape(d, ('belge',))
        with self.store.tx() as c:
            t, k = self._benim(c, actor, ident, True); b = self._belge(c, t, actor, d['belge'])
            if not b['acildi']: c.execute('INSERT INTO ' + S + 'teblig_okuma(teblig,subject,belge) VALUES(%s,%s,%s)', (t['id'], actor, b['belge']))
        return {'kalan': b['kalan']}

    def onayla(self, actor, ident, d):
        """Belgenin okundu onayı. Son belgede kısa sınav da istenir; hepsi tamamsa tebliğ onayı aynı işlemde yazılır."""
        shape(d, ('belge', 'sona', 'yanitlar'))
        with self.store.tx() as c:
            t, k = self._benim(c, actor, ident, True)
            if k['onay']: raise Conflict('Bu tebliği daha önce onayladınız')
            b = self._belge(c, t, actor, d['belge'])
            if not b['okundu']:
                if not b['acildi']: raise Conflict('Önce belgeyi açın')
                if d['sona'] is not True: raise Conflict('Belge sonuna kadar okunmadan onaylanamaz')
                if b['kalan']: raise Conflict('En az okuma süresi dolmadı; %d saniye kaldı' % b['kalan'])
                c.execute('UPDATE ' + S + 'teblig_okuma SET okundu_at=clock_timestamp() WHERE teblig=%s AND subject=%s AND belge=%s', (t['id'], actor, b['belge']))
            kalan = [x for x in self._belgeler(c, t, actor, ayar(c)) if not x['okundu']]
            if kalan: return {'onay': False, 'kalan': len(kalan)}
            Q = t['sinav']
            if Q and d['yanitlar'] is None: return {'onay': False, 'kalan': 0, 'sinav': True}
            if Q:
                Y = d['yanitlar']
                if not isinstance(Y, list) or len(Y) != len(Q) or any(type(y) is not int for y in Y): raise Invalid('Bütün soruları yanıtlayın')
                n = sum(y != q['d'] for y, q in zip(Y, Q))
                if n: return {'onay': False, 'kalan': 0, 'sinav': True, 'yanlis': n}
            at = c.execute('INSERT INTO ' + S + 'teblig_onay(teblig,subject,beyan) VALUES(%s,%s,%s) RETURNING at', (t['id'], actor, BEYAN)).fetchone()['at']; self.store.audit(c, actor, str(t['id']), 'teblig.okudum')
        return {'onay': True, 'at': at, 'imza': t['imza']}

    def sor(self, actor, ident, soru, d):
        """'Sorum var': soru hazırlayana gider, tebliğin kaydında kalır."""
        shape(d, ('soru',)); soru = uuid(soru); m = _satirlar(d['soru'], 1000, 'Sorunuzu yazın')
        with self.store.tx() as c:
            t, k = self._benim(c, actor, ident, True)
            if c.execute('SELECT 1 FROM ' + S + 'teblig_soru WHERE id=%s', (soru,)).fetchone(): raise Conflict('Bu soru zaten kayıtlı')
            if c.execute('SELECT count(*) AS n FROM ' + S + 'teblig_soru WHERE teblig=%s AND subject=%s AND yanit IS NULL', (t['id'], actor)).fetchone()['n'] >= 3: raise Conflict('Yanıt bekleyen üç sorunuz var; yanıtlanınca yenisini sorabilirsiniz')
            c.execute('INSERT INTO ' + S + 'teblig_soru(id,teblig,subject,soru) VALUES(%s,%s,%s,%s)', (soru, t['id'], actor, m)); self.store.audit(c, actor, str(t['id']), 'teblig.soru')
            ad = c.execute("SELECT btrim(concat(first_name,' ',last_name)) AS ad FROM " + S + 'person WHERE subject=%s', (actor,)).fetchone()
            bildir(c, {t['hazirlayan']}, 'teblig:soru:%s' % soru, bildirim(c, 'notice_question', konu=t['konu'], kisi=ad['ad'] if ad else ''), today())
        return {'id': str(soru)}

    # ---------- dosya
    def baslat(self, actor, dosya, d, tur, teblig=None):
        """Yükleme kaydı. İmzalı belgenin adı kişinin dosyasından alınmaz."""
        shape(d, ('ad', 'boyut')); dosya = uuid(dosya); n = d['boyut']
        if type(n) is not int or n < 1: raise Invalid('Dosya boş')
        if n > PARCA * (2 ** 31 - 1): raise Invalid('Dosya boyutu geçersiz')  # parça sayısı integer sütununa sığar
        with self.store.tx() as c:
            mb = ayar(c)['dosya_mb']
            if mb and n > mb * 1048576: raise Invalid('Dosya en çok %d MB olabilir' % mb)
            if tur == 'imza':
                t, k = self._benim(c, actor, teblig, True)
                if not t['imza']: raise Conflict('Bu tebliğde imzalı belge istenmiyor')
                if not k['onay']: raise Conflict('Önce tebliği okuyup onaylayın')
                ad = 'imzali-' + t['no'].replace('/', '-')
            else: ad = d['ad']
            if not isinstance(ad, str): raise Invalid('Dosya adı geçersiz')
            if c.execute('SELECT count(*) AS n FROM ' + S + 'teblig_dosya WHERE created_by=%s AND NOT hazir', (actor,)).fetchone()['n'] >= 40: raise Conflict('Yarım kalan çok sayıda yüklemeniz var. Yarın yeniden deneyin.')
            if c.execute('SELECT 1 FROM ' + S + 'teblig_dosya WHERE id=%s', (dosya,)).fetchone(): raise Conflict('Bu yükleme zaten başlatıldı')
            parca = -(-n // PARCA); c.execute('INSERT INTO ' + S + 'teblig_dosya(id,tur,ad,boyut,parca,created_by) VALUES(%s,%s,%s,%s,%s,%s)', (dosya, tur, belge_adi(ad, 'application/pdf')[:-4], n, parca, actor))
        return {'parca': parca, 'parcaBoyu': PARCA}

    def parca(self, actor, dosya, sira, d, tur, teblig=None):
        """Bir parçayı yazar; son parçada dosya bütünüyle denetlenir ve kullanıma açılır."""
        shape(d, ('icerik',)); dosya = uuid(dosya)
        if not isinstance(d['icerik'], str) or len(d['icerik']) > PARCA * 4 // 3 + 4: raise Invalid('Dosya parçası geçersiz')
        try: b = base64.b64decode(d['icerik'], validate=True)
        except (binascii.Error, ValueError): raise Invalid('Dosya okunamadı') from None
        with self.store.tx() as c:
            r = c.execute('SELECT * FROM ' + S + 'teblig_dosya WHERE id=%s AND created_by=%s AND tur=%s FOR UPDATE', (dosya, actor, tur)).fetchone()
            if not r: raise Missing('Yükleme bulunamadı')
            if tur == 'imza': t, k = self._benim(c, actor, teblig, True)
            if r['hazir']: return {'hazir': True}
            n = c.execute('SELECT count(*) AS n FROM ' + S + 'teblig_dosya_parca WHERE dosya=%s', (dosya,)).fetchone()['n']
            if sira < n: return {'hazir': False}  # yanıtı kaybolan parça yeniden gönderilebilir
            if sira != n or len(b) != (PARCA if sira < r['parca'] - 1 else r['boyut'] - PARCA * (r['parca'] - 1)): raise Invalid('Dosya parçası eksik ya da sırası yanlış')
            if sira == 0 and not (b[:5] == b'%PDF-' or b[:3] == b'\xff\xd8\xff' or b[:8] == b'\x89PNG\r\n\x1a\n'): raise Invalid('Yalnız PDF, JPEG ve PNG dosyası yüklenebilir. Word ve Excel dosyasını önce PDF olarak kaydedin.')
            no, paket = self.h.sifrele(c, 'teblig_dosya', 'veri:%s:%d' % (dosya, sira), 'kurum', b)
            c.execute('INSERT INTO ' + S + 'teblig_dosya_parca(dosya,sira,anahtar_no,veri) VALUES(%s,%s,%s,%s)', (dosya, sira, no, paket))
            if sira < r['parca'] - 1: return {'hazir': False}
            bicim = self._bicim(c, dosya, r['parca'], b); c.execute('UPDATE ' + S + 'teblig_dosya SET bicim=%s,hazir=true WHERE id=%s', (bicim, dosya))
            if tur == 'imza':
                if not k['onay'] or not t['imza']: raise Conflict('Önce tebliği okuyup onaylayın')
                c.execute('INSERT INTO ' + S + 'teblig_imza(dosya,teblig,subject) VALUES(%s,%s,%s)', (dosya, t['id'], actor)); self.store.audit(c, actor, str(t['id']), 'teblig.imzali_belge')
            else: self.store.audit(c, actor, str(dosya), 'teblig.ek_yukle')
        return {'hazir': True, 'bicim': bicim}

    def _ac(self, r, dosya): return self.h.kasa.ac(r['anahtar_no'], r['veri'], 'teblig_dosya', 'veri:%s:%d' % (dosya, r['sira']), 'kurum')

    def _bicim(self, c, dosya, parca, son):
        """Biçim içerikten bulunur. PDF'te baş ve son denetlenir; resim bütünüyle açılır."""
        P = c.execute('SELECT sira,anahtar_no,veri FROM ' + S + 'teblig_dosya_parca WHERE dosya=%s AND (sira=0 OR sira>=%s) ORDER BY sira', (dosya, parca - 2)).fetchall(); bas = self._ac(P[0], dosya)
        if bas[:5] == b'%PDF-':
            if b'%%EOF' not in b''.join(self._ac(r, dosya) for r in P[-2:])[-2048:]: raise Invalid('PDF dosyası eksik ya da bozuk')
            return 'application/pdf'
        if parca == 1: return belge_coz(base64.b64encode(bas).decode())[0]
        import io
        from PIL import Image
        if parca > 60: raise Invalid('Resim dosyası çok büyük; PDF olarak yükleyin')
        veri = b''.join(self._ac(r, dosya) for r in c.execute('SELECT sira,anahtar_no,veri FROM ' + S + 'teblig_dosya_parca WHERE dosya=%s ORDER BY sira', (dosya,)).fetchall()); b = 'PNG' if bas[:4] == b'\x89PNG' else 'JPEG'
        try:
            img = Image.open(io.BytesIO(veri), formats=[b])
            if img.size[0] * img.size[1] > 60_000_000: raise ValueError
            img.verify()
        except Exception: raise Invalid('Görüntü dosyası okunamadı') from None
        return 'image/' + b.lower()

    def _akis(self, r):
        """(ad, biçim, boyut, parça üreteci). Büyük dosya belleğe bütünüyle alınmaz."""
        ad = r['ad'] + {'application/pdf': '.pdf', 'image/jpeg': '.jpg', 'image/png': '.png'}[r['bicim']]
        if r['kaynak']:
            from .teblig_kaynak import kaynak_akis
            return ad, r['bicim'], r['boyut'], kaynak_akis(self, r)

        def uret():
            for i in range(r['parca']):
                with self.store.tx() as c: p = c.execute('SELECT sira,anahtar_no,veri FROM ' + S + 'teblig_dosya_parca WHERE dosya=%s AND sira=%s', (r['id'], i)).fetchone()
                yield self._ac(p, r['id'])
        if not {x['anahtar_no'] for x in r['anahtar']} <= {no for no, _ in self.h.kasa.anahtarlar()}: raise Kapali('Dosya açılamadı: şifreleme anahtarı sunucuda eksik')
        return ad, r['bicim'], r['boyut'], uret()

    @staticmethod
    def _dosya(c, dosya):
        r = c.execute('SELECT id,tur,ad,bicim,boyut,parca,kaynak,created_by FROM ' + S + 'teblig_dosya WHERE id=%s AND hazir', (dosya,)).fetchone()
        if not r: raise Missing('Belge bulunamadı')
        return dict(r, anahtar=c.execute('SELECT DISTINCT anahtar_no FROM ' + S + 'teblig_dosya_parca WHERE dosya=%s', (dosya,)).fetchall())

    def dosyam(self, actor, ident, dosya):
        """Kişinin tebliğindeki ek ya da kendi imzalı belgesi."""
        dosya = uuid(dosya)
        with self.store.tx() as c:
            t, k = self._benim(c, actor, ident)
            if not c.execute('SELECT 1 FROM ' + S + 'teblig_imza WHERE dosya=%s AND teblig=%s AND subject=%s', (dosya, t['id'], actor)).fetchone(): self._belge(c, t, actor, dosya)
            r = self._dosya(c, dosya)
        return self._akis(r)

    def yonetim_dosyasi(self, teblig, actor, ident, dosya, yonetici=False):
        """Ek: tebliği görebilen; imzalı belge: o kişinin satırını görebilen açar. Taslağa yeni yüklenen eki yükleyen açar."""
        dosya = uuid(dosya); d = teblig.detay(actor, ident, yonetici); izinli = {e['dosya'] for e in d['ekler']} | ({d['belge']['dosya']} if d['belge'] else set()) | {k['dosya'] for k in d['kisiler'] if k.get('dosya')}
        if str(dosya) not in izinli: raise Missing('Belge bulunamadı')
        with self.store.tx() as c:
            r = self._dosya(c, dosya)
            if r['tur'] == 'imza': self.store.audit(c, actor, str(ident), 'teblig.imzali_belge_ac')
        return self._akis(r)

    # ---------- ayar
    def ayarla(self, actor, d):
        shape(d, tuple(AYAR) + ('version',))
        for k, (a, b) in AYAR.items():
            if not (k in BOS and d[k] is None) and (type(d[k]) is not int or not a <= d[k] <= b): raise Invalid('Ayar değeri %d ile %d arasında olmalı' % (a, b))
        if d['ik_gun'] < d['amir_gun']: raise Invalid('İK’ya bildirim, yöneticiye bildirimden önce olamaz')
        with self.store.tx() as c:
            r = c.execute('UPDATE ' + S + 'teblig_ayar SET ' + ','.join(k + '=%s' for k in AYAR) + ',version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE version=%s RETURNING version', (*(d[k] for k in AYAR), actor, version(d['version']))).fetchone()
            if not r: raise Conflict('Ayar değişti. Güncel bilgiyi yeniden alın.')
            self.store.audit(c, actor, 'teblig_ayar', 'teblig.ayar')
        return {'version': r['version']}

    # ---------- zamanlayıcı
    def zamanla(self):
        """Günlük: son güne 30, 7 ve 0 gün kala kişiye; gecikince amire, sonra İK'ya; bağlanmayan dosyaların temizliği. İzinli kişiye bildirim gitmez."""
        out = {'reminded': 0, 'escalated': 0, 'noticeFailed': 0}
        with self.store.tx() as c: ids = [r['id'] for r in c.execute('SELECT id FROM ' + S + "teblig WHERE durum='yayinda' ORDER BY yayin_at LIMIT 5000").fetchall()]
        for i in ids:
            try:
                with self.store.tx() as c: self._gunluk(c, i, out)
            except Exception: out['noticeFailed'] += 1
        with self.store.tx() as c: c.execute('DELETE FROM ' + S + "teblig_dosya d WHERE d.created_at<clock_timestamp()-interval '2 days' AND (NOT d.hazir OR d.tur='ek' AND NOT EXISTS(SELECT 1 FROM " + S + 'teblig_ek e WHERE e.dosya=d.id) AND NOT EXISTS(SELECT 1 FROM ' + S + 'teblig t WHERE t.belge=d.id))')
        return out

    def _gunluk(self, c, i, out):
        t = c.execute('SELECT * FROM ' + S + "teblig WHERE id=%s AND durum='yayinda' FOR SHARE", (i,)).fetchone()
        if not t: return
        a, g = ayar(c), today(); D = {s: k for s, k in durumlar(c, [t], a)[i].items() if not k['bitti'] and not k['izinli']}
        for s, k in D.items():
            n = (k['son'] - g).days; esik = next((h for h in sorted(HATIRLAT) if 0 <= n <= h), None)
            # Eşik, yayın gününde zaten geçilmişse yayın bildirimi yeter; son gün hatırlatması her durumda gider.
            if esik is not None and (esik == 0 or (k['son'] - t['yayin_at'].date()).days > esik): out['reminded'] += bildir(c, {s}, 'teblig:%s:hat:%s:%d' % (i, k['son'], esik), bildirim(c, 'notice_reminder', konu=t['konu'], tarih=k['son'].strftime('%d.%m.%Y')), g)
        gec = {s: (g - k['son']).days for s, k in D.items() if k['gecikti']}
        if not gec: return
        calisan = set(Kadro(c).kisi); bag = Personnel(self.store)._graph(c)[3]; kume = {}
        for tur, gun in (('amir', a['amir_gun']), ('ik', a['ik_gun'])):
            for s in sorted(x for x, n in gec.items() if n >= gun and x in calisan):
                m = bag.get(s, {}).get('manager') if tur == 'amir' else 'ik'
                if m and c.execute('INSERT INTO ' + S + 'teblig_uyari(teblig,subject,tur) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING RETURNING subject', (i, s, tur)).fetchone(): kume.setdefault((tur, m), []).append(s)
        for (tur, m), L in kume.items():
            kime = {m} if tur == 'amir' else {r['subject'] for r in c.execute(IK_LISTE, (g, g, g)).fetchall()}
            out['escalated'] += bildir(c, kime, 'teblig:%s:gec:%s:%s:%s' % (i, tur, m, g), bildirim(c, 'notice_late', konu=t['konu'], sayi=len(L)), g)


def _satirlar(v, en_cok, bos):
    from .teblig import uzun
    v = uzun(v, en_cok=en_cok)
    if not v: raise Invalid(bos)
    return v
