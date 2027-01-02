"""EXA-114: kullanım, iptal, zayi kaydı, çelişki, zimmet iadesi ve klasör (K-15…K-22, K-34, K-35, K-52…K-54, K-64…K-68, K-97)."""
from ..arsiv.hizmet import dizi, gunu, iso, metin, sec, tam
from ..bordro import buyuk
from ..domain import Conflict, Forbidden, Invalid, Missing
from . import kurallar as K
from .akis import adaylar, adim_kur, adim_yaz, damga, depocu, gorev_ad, gorevde, haber, karar, koc_ad, onaycilar, onaylar_mi, simdi, sirada, _benim

TOPLU = 5000
T = 'aidexa_people.bky_'


def zimmetlim(o, k): return k['zimmet_birim'] is not None and (k['zimmet_kisi'] == o.sub or k['zimmet_kisi'] is None and k['zimmet_birim'] == o.birim)
def kayit_girer(o, k): return k['zimmet_birim'] is not None and o.rol not in K.KURUM and (zimmetlim(o, k) or gorevde(o, 'by', k['zimmet_birim']) or gorevde(o, 'mud', k['zimmet_birim']))


def kullanim_adim(o, k, t):
    """K-49: önce birimin kendi onayı, belge başka müdürlüğünse sahibi olan müdürlüğün onayı. Belge Yöneticisi olmayan müdürlükte ilk adım atlanır."""
    u = k['zimmet_birim']; gm = o.birimler[u]['yapi'] == 'gm'; bys = gm and not adaylar(o, 'by', u); A = adim_kur(o, 'kullanim', {'birim': u}, atla=('birim.by',) if bys else ())
    if gm and t['sahip'] and t['sahip'] not in o.ustler(u): A += adim_kur(o, 'kullanim_sahip', {'sahip': t['sahip']})
    if not A: A = adim_kur(o, 'kullanim_sahip', {'sahip': u}) if gm else []
    if not A: raise Invalid('Bu kaydı onaylayacak ikinci bir kişi yok. Rolleri Admin verir.')
    return A


def celiski_tara(o, kocanlar):
    """Onaylı kayıtlarda yazım ve tarih sırası çelişkisini yeniden bulur; kalkan çelişki kapanır, yenisi açılır. Yeni açılan sayısını döndürür."""
    yeni = 0; R = {}
    for u in o.v.hepsi('SELECT u.id,u.kocan,u.no,u.tarih,u.yazim,k.seri,k.hane FROM ' + T + 'kullanim u JOIN ' + T + "kocan k ON k.id=u.kocan WHERE u.kocan=ANY(%s) AND u.onay='onay' ORDER BY u.no", list(kocanlar)): R.setdefault(u['kocan'], []).append(u)
    for L in R.values():
        ol = {}; g = lambda x: f'{x:%d.%m.%Y}'
        for u in L:
            d = K.numara(u['seri'], u['no'], u['hane'])
            if u['yazim'] != d: ol[u['id'], 'yazım'] = (u['yazim'], d, 'Belge numarası stoktaki yazımdan farklı')
        S = K.sira_disi([(u['no'], u['tarih']) for u in L])
        for u in L:
            if u['no'] in S:
                a, b = S[u['no']]; ol[u['id'], 'tarih'] = (g(u['tarih']), g(a) + ' – ' + g(b) if a and b and a != b else g(a or b), 'Kullanım tarihi numara sırasına uymuyor')
        acik = {(x['kullanim'], x['tur']): x for x in o.v.hepsi('SELECT id,kullanim,tur,yazilan,dogru FROM ' + T + 'celiski WHERE duzeldi_at IS NULL AND kullanim=ANY(%s)', [u['id'] for u in L])}
        for a, x in acik.items():
            if a not in ol or ol[a][:2] != (x['yazilan'], x['dogru']): o.v.c.execute('UPDATE ' + T + 'celiski SET duzeldi_at=clock_timestamp(),duzelten=%s WHERE id=%s', (o.kim, x['id'])); acik[a] = None
        for a, v in ol.items():
            if not acik.get(a): o.v.c.execute('INSERT INTO ' + T + 'celiski(kullanim,tur,yazilan,dogru,aciklama) VALUES(%s,%s,%s,%s,%s)', (*a, *v)); yeni += a not in acik
    return yeni


class Kayitlar:
    # ---- kullanım, iptal, zayi
    def kullanim(self, o, d):
        o.iste('kullanimlar'); ids = tam(d, 'kocan', 'Koçan ya da paketi seçin'); k = o.v.kocan_sec([ids]).get(ids)
        if not k or not kayit_girer(o, k): raise Missing('Koçan bulunamadı ya da size zimmetli değil')
        t = o.turler[k['tur']]; ilk, son = metin(d, 'ilk', 40, 'Belge no girilmedi'), metin(d, 'son', 40)
        try: a = K.yaprak(t, k, ilk)[0]; b = K.yaprak(t, k, son)[0] if son else a
        except ValueError as e: raise Invalid(str(e)) from None
        if b < a: raise Invalid('Son belge no ilk belge nodan küçük olamaz')
        n = self._kaydet(o, k, t, [(x, ilk if x == a else son if x == b else K.numara(k['seri'], x, k['hane'])) for x in range(a, b + 1)], *self._tur(o, d), 'Manuel')
        self._haber(o, k, t, n); return f'{n} kayıt onaya gönderildi', [n]

    def _tur(self, o, d):
        tur = sec(d, 'kayit', K.KAYIT_TUR, 'Kullanıldı, İptal edildi ya da Zayi edildi seçin'); tarih = gunu(d, 'tarih', 'Tarih GG.AA.YYYY biçiminde olmalı'); e = metin(d, 'etiket', 40)
        if tarih > o.bugun: raise Invalid('Tarih bugünden sonra olamaz')
        if e and not any(x['ad'] == e and x['tur'] == tur for x in o.ayar.get('durum') or []): raise Invalid('Durum tanımlarda yok')
        return tur, e, tarih, metin(d, 'aciklama', 1000, None if tur == 'Kullanım' else f'{tur} için açıklama zorunlu')
    def _kaydet(self, o, k, t, L, tur, etiket, tarih, aciklama, kaynak):
        if k['durum'] != 'Aktif' or k['iade']: raise Conflict(koc_ad(k) + ' kullanımda değil')
        # devirle gelen koçanın asıl zimmet tarihi bilinmez; eski tarihli kayıt girilebilir
        if k['zimmet_tarih'] and tarih < k['zimmet_tarih'] and not o.v.bir('SELECT g.devir FROM ' + T + 'kocan k JOIN ' + T + 'giris g ON g.id=k.giris WHERE k.id=%s', k['id'])['devir']: raise Invalid(f"Tarih, zimmet tarihinden ({k['zimmet_tarih']:%d.%m.%Y}) önce olamaz")
        dolu = o.v.dolu(k['id']); c = next((n for n, _ in L if n in dolu), None)
        if c: raise Conflict(K.numara(k['seri'], c, k['hane']) + ' için kayıt zaten var')
        if len(L) > k['kalan'] - self._bekleyen(o, k['id']): raise Conflict(koc_ad(k) + ': kalan yapraktan fazla kayıt girildi')
        A = kullanim_adim(o, k, t); o.v.yaprak_ekle([(k['id'], n, tur, etiket, tarih, aciklama, kaynak, y, k['zimmet_birim'], k['zimmet_kisi'], A, o.kim, o.sub) for n, y in L])
        o.iz('Kullanım', koc_ad(k), f"{K.KAYIT_TUR[tur]} · {len(L)} yaprak · {K.numara(k['seri'], L[0][0], k['hane'])}" + (f" – {K.numara(k['seri'], L[-1][0], k['hane'])}" if len(L) > 1 else '') + f' · {kaynak}', k['zimmet_birim']); return len(L)
    def _bekleyen(self, o, i): return o.v.bir('SELECT count(*) AS n FROM ' + T + "kullanim WHERE kocan=%s AND onay='bekle'", i)['n']
    def _haber(self, o, k, t, n): haber(o, 'kayit', onaycilar(o, {'adimlar': kullanim_adim(o, k, t), 'kisi': o.sub}), f"kayit:{k['id']}", 'Kullanım kayıtları onayınızı bekliyor', f"{t['ad']} · {koc_ad(k)} · {n} yaprak", 'kullanimlar')

    def kullanim_aktar(self, o, d):
        """Excel satırları; biri bile hatalıysa hiçbiri yazılmaz."""
        L = self._aktar(o, d); h = [(n, m) for n, _, m in L if m]
        if h: raise Invalid(f'{len(h)} satırda hata var; hiçbir satır aktarılmadı. {h[0][0] + 1}. satır: {h[0][1]}')
        grup = {}
        for _, r, _ in L: grup.setdefault((r['k']['id'], r['tur'], r['tarih'], r['aciklama']), []).append(r)
        n, say = 0, {}
        for (_, tur, tarih, ac), R in grup.items(): k = R[0]['k']; x = self._kaydet(o, k, o.turler[k['tur']], sorted((r['no'], r['yazim']) for r in R), tur, '', tarih, ac, 'Excel'); n += x; say[k['id']] = (k, say.get(k['id'], (k, 0))[1] + x)
        for k, x in say.values(): self._haber(o, k, o.turler[k['tur']], x)
        return f'{n} kayıt aktarıldı ve onaya gönderildi', [n]
    def _aktar(self, o, d):
        o.iste('kullanimlar'); out, gorulen = [], set(); turler = {t['ad_anahtar']: t for t in o.turler.values()}; tur_ad = {K.sade(v): k for k, v in K.KAYIT_TUR.items()} | {K.sade(k): k for k in K.KAYIT_TUR}
        KL = [k for k in o.v.hepsi('SELECT id,tur,seri,ilk,son,hane,depo,durum,kalan,zimmet_birim,zimmet_kisi,zimmet_tarih,zincir,yolda,iade,dip FROM ' + T + "kocan WHERE durum='Aktif'") if kayit_girer(o, k)]
        for n, x in enumerate(dizi(d, 'satirlar', 1000), 1):
            r, hata = None, ''
            try:
                if not isinstance(x, dict): raise Invalid('Satır geçersiz')
                t = turler.get(K.sade(metin(x, 'belge', 120, 'Belge türü boş')))
                if not t: raise Invalid('Belge türü tanımlarda yok')
                y = metin(x, 'no', 40, 'Belge no boş'); tur = tur_ad.get(K.sade(metin(x, 'durum', 40) or 'Kullanıldı')); tarih = gunu(x, 'tarih', 'Tarih GG.AA.YYYY biçiminde olmalı')
                if not tur: raise Invalid('Durum Kullanıldı, İptal edildi ya da Zayi edildi olmalı')
                if tarih > o.bugun: raise Invalid('Tarih bugünden sonra olamaz')
                bul = []
                for k in KL:
                    if k['tur'] == t['id']:
                        try: bul.append((k, K.yaprak(t, k, y)[0]))
                        except ValueError: pass
                if not bul: raise Invalid('Bu numara size ya da biriminize zimmetli koçanlarda yok')
                if len(bul) > 1: raise Invalid('Numara birden çok seride var; seriyi de yazın')
                k, no = bul[0]
                if (k['id'], no) in gorulen: raise Invalid('Bu numara listede ikinci kez var')
                gorulen.add((k['id'], no))
                if no in k.setdefault('_dolu', o.v.dolu(k['id'])): raise Invalid('Bu numara için kayıt zaten var')
                r = {'k': k, 'no': no, 'yazim': y, 'tur': tur, 'tarih': tarih, 'aciklama': metin(x, 'aciklama', 1000, None if tur == 'Kullanım' else f'{tur} için açıklama zorunlu')}
            except (Invalid, Conflict) as e: hata = str(e)
            out.append((n, r, hata))
        return out

    def _sec(self, o, d):
        ids = dizi(d, 'ids', TOPLU)
        if any(type(x) is not int for x in ids) or len(set(ids)) != len(ids): raise Invalid('Kayıt seçimi geçersiz')
        L = o.v.hepsi('SELECT id,kocan,no,tur,onay,adimlar,kisi,kim,zimmet,birim FROM ' + T + 'kullanim WHERE id=ANY(%s) ORDER BY id', ids)
        if len(L) != len(ids): raise Missing('Kayıt bulunamadı')
        for r in L:
            if r['onay'] != 'bekle' or not onaylar_mi(o, r): raise Conflict('Seçilen kayıtlardan biri onayınızı beklemiyor; listeyi yenileyin')
        return L
    def kullanim_onay(self, o, d):
        o.iste('kullanimlar'); L = self._sec(o, d); biten, bekle = [], []
        for r in L: karar(o, r); (bekle if sirada(o, r) else biten).append(r)
        o.v.yaprak_onay([(r['id'], r['adimlar'], 'bekle' if sirada(o, r) else 'onay', '') for r in L]); say = {}
        for r in biten: say[r['kocan']] = say.get(r['kocan'], 0) + 1
        KL = o.v.kocan_sec(list(say)) if say else {}
        for i, n in say.items():
            k = KL[i]; kal = k['kalan'] - n; durum = k['durum']
            if not kal:
                # devirle gelen koçanda eski yaprakların kaydı yoktur; bütün yaprakların kaydı iptal ya da zayi ise koçan da öyle kapanır
                x = {y['tur']: y['n'] for y in o.v.hepsi('SELECT tur,count(*) AS n FROM ' + T + "kullanim WHERE kocan=%s AND onay='onay' GROUP BY 1", i)}; durum = next((v for v in ('İptal', 'Zayi') if x.get(v) == k['son'] - k['ilk'] + 1), 'Pasif')
            o.v.c.execute('UPDATE ' + T + 'kocan SET kalan=%s,durum=%s WHERE id=%s', (kal, durum, i))
            o.iz('Kullanım', koc_ad(k), f'{n} yaprak onaylandı · kalan {kal}' + ('' if kal else f' · koçan {durum}'), k['zimmet_birim'])
        if say and celiski_tara(o, list(say)): self._celiski_haber(o, KL.values())
        if bekle:
            g = {}
            for r in bekle: g.setdefault((r['kocan'], r['kisi']), []).append(r)
            for (i, _), R in g.items(): haber(o, 'kayit', onaycilar(o, R[0]), f'kayit:{i}', 'Kullanım kayıtları onayınızı bekliyor', f'{len(R)} yaprak', 'kullanimlar')
        return f'{len(L)} kayıt onaylandı' + (' · sıradaki onaya gönderildi' if bekle else '')
    def kullanim_red(self, o, d):
        o.iste('kullanimlar'); L = self._sec(o, d); s = metin(d, 'sebep', 1000, 'Red sebebi zorunlu')
        for r in L: karar(o, r, 'red')
        o.v.yaprak_onay([(r['id'], r['adimlar'], 'red', s) for r in L]); o.iz('Kullanım', L[0]['id'], f'{len(L)} kayıt reddedildi · {s}', L[0]['birim'])
        for x in {r['kisi'] for r in L}: haber(o, 'kayit_sonuc', [x], f'kred:{x}', 'Kullanım kaydınız reddedildi', f"{sum(r['kisi'] == x for r in L)} kayıt · {s}", 'kullanimlar')
        return f'{len(L)} kayıt reddedildi'

    # ---- çelişki
    def _celiski_haber(self, o, KL):
        L = []
        for k in KL: L += [k['zimmet_kisi']] + adaylar(o, 'by', k['zimmet_birim'])
        haber(o, 'celiski', L, 'celiski', 'Çelişki raporu almalısınız', 'Belge numarası yazımı ya da tarih sırası uyuşmayan kayıtlar var', 'rapor-celiski')
    def celiski_ara(self, o, d):
        o.iste('kullanimlar'); kosul, a = o.kosul(); KL = o.v.hepsi('SELECT k.id,k.zimmet_birim,k.zimmet_kisi FROM ' + T + 'kocan k JOIN ' + T + 'depo d ON d.id=k.depo WHERE k.zimmet_birim IS NOT NULL AND ' + kosul, *a); n = celiski_tara(o, [k['id'] for k in KL])
        t = o.v.bir('SELECT count(*) AS n FROM ' + T + 'celiski c JOIN ' + T + 'kullanim u ON u.id=c.kullanim WHERE c.duzeldi_at IS NULL AND u.kocan=ANY(%s)', [k['id'] for k in KL])['n']; o.iz('Çelişki', 'tarama', f'{t} açık çelişki, {n} yeni', o.birim)
        return f'{t} çelişki bulundu' if t else 'Çelişki bulunmadı'
    def celiski_duzelt(self, o, d):
        o.iste('kullanimlar'); i = tam(d, 'id', 'Çelişki seçin'); c = o.v.bir('SELECT c.id,c.tur,c.duzeldi_at,u.id AS u,u.kocan,u.no,u.kisi,u.birim,u.tarih FROM ' + T + 'celiski c JOIN ' + T + 'kullanim u ON u.id=c.kullanim WHERE c.id=%s', i)
        k = c and o.v.kocan_sec([c['kocan']])[c['kocan']]
        if not c or not (c['kisi'] == o.sub or kayit_girer(o, k)): raise Missing('Çelişki bulunamadı')
        if c['duzeldi_at']: raise Conflict('Bu çelişki zaten düzeltilmiş')
        if c['tur'] == 'yazım': y = K.numara(k['seri'], c['no'], k['hane']); o.v.c.execute('UPDATE ' + T + 'kullanim SET yazim=%s WHERE id=%s', (y, c['u']))
        else:
            g = gunu(d, 'tarih', 'Doğru tarihi GG.AA.YYYY biçiminde girin')
            if g > o.bugun: raise Invalid('Tarih bugünden sonra olamaz')
            o.v.c.execute('UPDATE ' + T + 'kullanim SET tarih=%s WHERE id=%s', (g, c['u'])); y = f'{g:%d.%m.%Y}'
        celiski_tara(o, [k['id']]); o.iz('Çelişki', K.numara(k['seri'], c['no'], k['hane']), f"Düzeltildi · {c['tur']} · {y}", c['birim'])
        return 'Kayıt düzeltildi' if not o.v.bir('SELECT 1 AS v FROM ' + T + 'celiski WHERE kullanim=%s AND tur=%s AND duzeldi_at IS NULL', c['u'], c['tur']) else 'Kayıt değişti ama tarih sırası hâlâ uyuşmuyor'

    # ---- zimmet iadesi
    def iade(self, o, d):
        o.iste('iade-islemleri'); A = {(x['c'], x['i']): x for x in iade_adaylari(o)}; grup = {}
        for c in ('yaprak', 'kocan', 'bos'):
            for i in dizi(d, c, TOPLU, True) if c in d else []:
                x = A.get((c, i)) if type(i) is int else None
                if not x: raise Conflict('Seçilen kayıtlardan biri iade edilebilir durumda değil; listeyi yenileyin')
                if x in grup.setdefault((x['kimden'], x['alan']), []): raise Invalid('Kayıt iki kez seçildi')
                grup[x['kimden'], x['alan']].append(x)
        if not grup: raise Invalid('İade edilecek kayıt seçilmedi')
        yeni = []
        for (kimden, alan), L in grup.items():
            dis = kimden is not None; A_ = adim_kur(o, 'iade_dis', {'gonderen': o.depolar[kimden]['birim']}) if dis else []; no = o.yeni_no('İ')
            if not iade_alanlar(o, alan, o.sub): raise Invalid(f"{o.depolar[alan]['ad']}: iadeyi teslim alacak kişi tanımlı değil")
            i = o.v.ekle('iade', no=no, birim=o.depolar[kimden]['birim'] if dis else o.birim, depo=kimden, alan=alan, durum='onay' if A_ else 'yolda', adimlar=A_, tarih=o.bugun, gonderim=None if A_ else o.bugun, kim=o.kim, kisi=o.sub)
            with o.v.c.cursor() as u: u.executemany('INSERT INTO ' + T + 'iade_kalem(iade,tur,kocan,kullanim) VALUES(%s,%s,%s,%s)', [(i, x['c'], x['kocan'], x['i'] if x['c'] == 'yaprak' else None) for x in L])
            o.v.c.execute('UPDATE ' + T + 'kullanim SET iade=%s WHERE id=ANY(%s)', (i, [x['i'] for x in L if x['c'] == 'yaprak'])); o.v.c.execute('UPDATE ' + T + 'kocan SET iade=%s WHERE id=ANY(%s)', (i, [x['i'] for x in L if x['c'] != 'yaprak']))
            r = self._iade(o, i); o.iz('İade', no, f"Hazırlandı · {o.depolar[alan]['ad']} · {len(L)} kalem", r['birim']); yeni.append(no)
            if A_: haber(o, 'iade', onaycilar(o, r), f'iade:{i}', 'İade onayınızı bekliyor', no, 'iade-islemleri')
            else: self._yolda(o, r)
        return f"{len(yeni)} iade {'onaya' if any(k for k, _ in grup) else 'teslim almaya'} gönderildi", yeni
    def _iade(self, o, i, *durum):
        r = next(iter(o.v.satirlar('iade', 'id=%s', i)), None) if type(i) is int else None
        if not r or not iade_gorur(o, r): raise Missing('İade bulunamadı')
        if durum and r['durum'] not in durum: raise Conflict('Bu iadenin durumu değişmiş; ekran yenilendi')
        return r
    def _yolda(self, o, r): haber(o, 'iade', iade_alanlar(o, r['alan'], r['kisi']), f"iadeal:{r['id']}", 'Teslim almanız gereken iade var', r['no'] + ' · ' + o.bad(r['birim']), 'iade-islemleri')
    def _coz(self, o, r): o.v.c.execute('UPDATE ' + T + 'kullanim SET iade=NULL WHERE iade=%s', (r['id'],)); o.v.c.execute('UPDATE ' + T + 'kocan SET iade=NULL WHERE iade=%s', (r['id'],))
    def iade_onay(self, o, d):
        o.iste('iade-islemleri'); r = self._iade(o, d.get('id'), 'onay', 'sayildi')
        if not onaylar_mi(o, r): raise Forbidden('Bu iadenin onay sırası sizde değil')
        A = karar(o, r); o.v.degis('iade', r['id'], adimlar=A, son_at=simdi())
        if r['durum'] == 'sayildi': return self._bitir(o, r)
        if not sirada(o, r): o.v.degis('iade', r['id'], durum='yolda', gonderim=o.bugun); self._yolda(o, r)
        o.iz('İade', r['no'], 'Gönderim onaylandı', r['birim']); return r['no'] + ' onaylandı · gönderildi'
    def iade_red(self, o, d):
        """Gönderim onayında ret düzeltmeye, teslim onayında ret yeniden sayıma döner (K-65)."""
        o.iste('iade-islemleri'); r = self._iade(o, d.get('id'), 'onay', 'sayildi'); s = metin(d, 'sebep', 1000, 'Sebep zorunlu')
        if not onaylar_mi(o, r): raise Forbidden('Bu iadenin onay sırası sizde değil')
        if r['durum'] == 'sayildi': kisi = r['adimlar'][-2]['kisi']; o.v.degis('iade', r['id'], durum='yolda', adimlar=r['adimlar'][:-2], red=s, son_at=simdi())
        else: kisi = r['kisi']; o.v.degis('iade', r['id'], durum='duzelt', adimlar=karar(o, r, 'red'), red=s, son_at=simdi())
        o.iz('İade', r['no'], 'Geri çevrildi · ' + s, r['birim']); haber(o, 'iade_sonuc', [kisi], f"ired:{r['id']}", 'İade geri çevrildi', f"{r['no']} · {s}", 'iade-islemleri'); return r['no'] + ' geri çevrildi'
    def iade_gonder(self, o, d):
        o.iste('iade-islemleri'); r = self._iade(o, d.get('id'), 'duzelt')
        if r['kisi'] != o.sub: raise Forbidden('İadeyi hazırlayan yeniden gönderir')
        A = adim_kur(o, 'iade_dis', {'gonderen': r['birim']}); r['adimlar'] = A; o.v.degis('iade', r['id'], durum='onay' if A else 'yolda', adimlar=A, red='', son_at=simdi()); o.iz('İade', r['no'], 'Yeniden gönderildi', r['birim'])
        haber(o, 'iade', onaycilar(o, r), f"iade:{r['id']}", 'İade onayınızı bekliyor', r['no'], 'iade-islemleri') if A else self._yolda(o, r); return r['no'] + ' onaya gönderildi'
    def iade_iptal(self, o, d):
        o.iste('iade-islemleri'); r = self._iade(o, d.get('id'), 'onay', 'duzelt', 'yolda')
        if r['kisi'] != o.sub: raise Forbidden('İadeyi yalnız hazırlayan geri alır')
        if r['durum'] == 'yolda' and r['depo']: raise Conflict('Gönderilen iade geri alınmaz; alan birim eksik geldiğini bildirir')
        self._coz(o, r); o.v.degis('iade', r['id'], durum='iptal', son_at=simdi()); o.iz('İade', r['no'], 'Geri alındı', r['birim']); return r['no'] + ' geri alındı'
    def iade_say(self, o, d):
        o.iste('iade-islemleri'); r = self._iade(o, d.get('id'), 'yolda')
        if not iade_alir(o, r): raise Forbidden('Bu iadeyi teslim alma sırası sizde değil')
        L = o.v.iade_kalem([r['id']])[r['id']]; gelen = dizi(d, 'gelen', TOPLU, True); hep = {x['id'] for x in L}
        if any(type(x) is not int for x in gelen) or not set(gelen) <= hep: raise Invalid('Gelen kayıt seçimi geçersiz')
        tam_ = set(gelen) == hep; eksik = metin(d, 'eksik', 1000, None if tam_ else 'Eksik gelen kayıtlar için açıklama zorunlu')
        o.v.c.execute('UPDATE ' + T + 'iade_kalem SET geldi=id=ANY(%s) WHERE iade=%s', (gelen, r['id'])); r |= {'kismi': not tam_, 'eksik': '' if tam_ else eksik}; kay = {'kismi': r['kismi'], 'eksik': r['eksik'], 'son_at': simdi()}
        o.iz('İade', r['no'], f'Sayıldı · {len(set(gelen))} / {len(hep)}' + ('' if tam_ else ' · ' + eksik), o.depolar[r['alan']]['birim'])
        b = str(o.depolar[r['alan']]['birim']); A = r['adimlar'] + [{'gorev': 'by', 'birim': b, 'karar': 'onay', 'kim': o.kim, 'kisi': o.sub, 'at': damga()}]
        if r['depo'] is None: o.v.degis('iade', r['id'], adimlar=A, **kay); return self._bitir(o, r)
        A.append({'gorev': 'mud', 'birim': b}); r['adimlar'] = A; o.v.degis('iade', r['id'], durum='sayildi', adimlar=A, **kay)
        haber(o, 'iade', onaycilar(o, r), f"iade2:{r['id']}", 'İade teslim onayınızı bekliyor', r['no'], 'iade-islemleri'); return r['no'] + ' sayıldı, müdür onayına gönderildi'
    def _bitir(self, o, r):
        L = [x for x in o.v.iade_kalem([r['id']])[r['id']] if x['geldi']]; self._coz(o, r)
        if not L: o.v.degis('iade', r['id'], durum='iptal', son_at=simdi()); haber(o, 'iade_sonuc', [r['kisi']], f"iyok:{r['id']}", 'İadenin hiçbiri ulaşmadı', f"{r['no']} · {r['eksik']}", 'iade-islemleri'); return r['no'] + ' kapatıldı; kayıtlar gönderende görünüyor'
        z = o.yeni_no('İZ'); o.v.degis('iade', r['id'], durum='tamam', teslim=o.bugun, tutanak=z, son_at=simdi()); g = lambda c, a: [x[a] for x in L if x['cesit'] == c]
        o.v.c.execute('UPDATE ' + T + 'kullanim SET depo=%s WHERE id=ANY(%s)', (r['alan'], g('yaprak', 'kullanim'))); o.v.c.execute('UPDATE ' + T + 'kocan SET dip=%s WHERE id=ANY(%s)', (r['alan'], g('kocan', 'kocan')))
        o.v.c.execute('UPDATE ' + T + "kocan SET durum='Stokta',zimmet_birim=NULL,zimmet_kisi=NULL,zimmet_tarih=NULL WHERE id=ANY(%s)", (g('bos', 'kocan'),)); o.iz('İade', r['no'], f'Teslim alındı · {len(L)} kalem · tutanak {z}', r['birim'])
        haber(o, 'iade_sonuc', [r['kisi']], f"ibitti:{r['id']}", 'İade eksik teslim alındı' if r['kismi'] else 'İade teslim alındı', f"{r['no']} · {z}" + (f" · {r['eksik']}" if r['kismi'] else ''), 'iade-islemleri'); return f"{r['no']} teslim alındı · tutanak {z}", [z]

    # ---- klasör
    def _klasor_birim(self, o, b):
        if not (gorevde(o, 'by', b) or o.rol == 'gm.adm'): raise Forbidden('Bu birimin klasörlerini siz düzenleyemezsiniz')
    def sirtlik(self, o, d):
        o.iste('klasor-islemleri'); i = tam(d, 'id', 'Sırtlık geçersiz', bos=True); L = o.v.liste('sirtlik'); e = next((x for x in L if x['id'] == i), None)
        if i is not None and not e: raise Missing('Sırtlık bulunamadı')
        b = e['birim'] if e else o.birim_sec(d)['id']; self._klasor_birim(o, b); ad = metin(d, 'ad', 120, 'Sırtlık adı zorunlu'); kisa = buyuk(metin(d, 'kisa', 12)) or buyuk(''.join(x[0] for x in ad.split() if x[0].isalnum()))[:12]
        if not kisa.isalnum(): raise Invalid('Kısa ad yalnız harf ve rakamdan oluşur')
        for x in L:
            if x['id'] != i and x['birim'] == b and (x['ad_anahtar'] == K.sade(ad) or x['kisa'] == kisa): raise Conflict('Bu birimde aynı adla ya da kısa adla bir sırtlık var')
        if e: o.v.degis('sirtlik', i, ad=ad, ad_anahtar=K.sade(ad), kisa=kisa)
        else: i = o.v.ekle('sirtlik', birim=b, ad=ad, ad_anahtar=K.sade(ad), kisa=kisa)
        o.iz('Klasör', kisa, f"Sırtlık {'düzenlendi' if e else 'eklendi'} · {ad}", b); return ad + ' kaydedildi', [i]
    def klasor(self, o, d):
        """Satırlar aynı klasörü gösterebilir: bir klasörde tek belge türü, birden çok aralık olur."""
        o.iste('klasor-islemleri'); sinir = K.genel(o.ayar.get('genel'))['klasor_sinir']; yeni = []
        for x in dizi(d, 'satirlar', 100):
            if not isinstance(x, dict): raise Invalid('Satır geçersiz')
            s = next((y for y in o.v.liste('sirtlik') if y['id'] == x.get('sirtlik')), None)
            if not s: raise Invalid('Sırtlık seçin')
            b = s['birim']
            if not gorevde(o, 'by', b): raise Forbidden('Klasöre belgeyi yalnız o birimin depo sorumlusu takar')
            t = o.tanim(o.turler, x, 'belge', 'Belge türü seçin'); no = tam(x, 'no', 'Klasör no 1 ya da daha büyük bir tam sayı olmalı', 1, 99999); seri = buyuk(metin(x, 'seri', 10)); ilk, son = tam(x, 'ilk', 'İlk belge no girilmedi'), tam(x, 'son', 'Son belge no girilmedi')
            if son < ilk: raise Invalid('Son belge no ilk belge nodan küçük olamaz')
            KL = o.v.hepsi('SELECT ilk,son,hane FROM ' + T + 'kocan WHERE tur=%s AND seri=%s AND ilk<=%s AND son>=%s', t['id'], seri, son, ilk)
            if sum(min(son, k['son']) - max(ilk, k['ilk']) + 1 for k in KL) != son - ilk + 1: raise Invalid(f"{t['ad']}: {seri}{x['ilk']} – {seri}{x['son']} aralığının tamamı stok kayıtlarında yok")
            c = o.v.bir('SELECT s.kisa,k.no FROM ' + T + 'klasor_aralik a JOIN ' + T + 'klasor k ON k.id=a.klasor JOIN ' + T + 'sirtlik s ON s.id=k.sirtlik WHERE s.birim=%s AND k.tur=%s AND a.seri=%s AND a.ilk<=%s AND a.son>=%s LIMIT 1', b, t['id'], seri, son, ilk)
            if c: raise Conflict(f"Bu aralıktaki belgeler {c['kisa']}-{c['no']} klasöründe zaten var")
            k = o.v.bir('SELECT id,tur FROM ' + T + 'klasor WHERE sirtlik=%s AND no=%s', s['id'], no)
            if k and k['tur'] != t['id']: raise Conflict(f"{s['kisa']}-{no} klasöründe {o.turler[k['tur']]['ad']} var; bir klasöre tek belge türü takılır")
            kid = k['id'] if k else o.v.ekle('klasor', sirtlik=s['id'], no=no, tur=t['id']); n = o.v.bir('SELECT coalesce(sum(son-ilk+1),0) AS n FROM ' + T + 'klasor_aralik WHERE klasor=%s', kid)['n'] + son - ilk + 1
            if n > sinir and d.get('sinir') is not True: raise Conflict(f"{s['kisa']}-{no} klasöründe {n} yaprak olur; sınır {sinir}. Yine de takmak için onaylayın.")
            o.v.ekle('klasor_aralik', klasor=kid, seri=seri, ilk=ilk, son=son, hane=KL[0]['hane']); ad = f"{s['kisa']}-{no}"; o.iz('Klasör', ad, f"{t['ad']} · {K.numara(seri, ilk, KL[0]['hane'])} – {K.numara(seri, son, KL[0]['hane'])}", b); yeni.append(ad)
        return ', '.join(dict.fromkeys(yeni)) + ' kaydedildi', yeni
    def klasor_sil(self, o, d):
        o.iste('klasor-islemleri'); i = tam(d, 'id', 'Kayıt seçin'); r = o.v.bir('SELECT a.id,a.klasor,s.birim,s.kisa,k.no FROM ' + T + 'klasor_aralik a JOIN ' + T + 'klasor k ON k.id=a.klasor JOIN ' + T + 'sirtlik s ON s.id=k.sirtlik WHERE a.id=%s', i)
        if not r: raise Missing('Kayıt bulunamadı')
        if not gorevde(o, 'by', r['birim']): raise Forbidden('Bu birimin klasörlerini siz düzenleyemezsiniz')
        o.v.sil('klasor_aralik', i)
        if not o.v.bir('SELECT 1 AS v FROM ' + T + 'klasor_aralik WHERE klasor=%s LIMIT 1', r['klasor']): o.v.sil('klasor', r['klasor'])
        o.iz('Klasör', f"{r['kisa']}-{r['no']}", 'Aralık çıkarıldı', r['birim']); return f"{r['kisa']}-{r['no']}: aralık çıkarıldı"
    def dogrula(self, o, d):
        """Klasöre takılan yaprağın yerinde olduğu tek tek ya da topluca doğrulanır (K-64)."""
        o.iste('klasor-islemleri'); ids = dizi(d, 'ids', TOPLU)
        if any(type(x) is not int for x in ids): raise Invalid('Kayıt seçin')
        L = o.v.hepsi('SELECT DISTINCT ON(u.id) u.id,s.birim FROM ' + T + 'kullanim u JOIN ' + T + 'kocan c ON c.id=u.kocan JOIN ' + T + 'klasor k ON k.tur=c.tur JOIN ' + T + 'klasor_aralik a ON a.klasor=k.id AND a.seri=c.seri AND u.no BETWEEN a.ilk AND a.son JOIN ' + T + "sirtlik s ON s.id=k.sirtlik WHERE u.id=ANY(%s) AND u.onay='onay' AND s.birim=ANY(%s)", ids, [b for b in o.birimler if gorevde(o, 'by', b)])
        if len(L) != len(set(ids)): raise Conflict('Seçilen belgelerden biri klasörlerinizde değil')
        o.v.c.execute('UPDATE ' + T + 'kullanim SET dogru_at=clock_timestamp(),dogru_kim=%s WHERE id=ANY(%s) AND dogru_at IS NULL', (o.kim, ids)); o.iz('Klasör', 'dogrulama', f'{len(L)} belgenin klasörde olduğu doğrulandı', L[0]['birim']); return f'{len(L)} belge doğrulandı'


# ---- iade: kime, ne
def iade_alanlar(o, depo, kisi):
    b = o.depolar[depo]['birim']; L = [a for a in adaylar(o, 'by', b) if a['kisi'] != kisi]; return L or [a for a in adaylar(o, 'mud', b) if a['kisi'] != kisi]
def iade_alir(o, r): return bool(o.rol) and r['kisi'] != o.sub and (any(a['id'] == o.gorev['id'] for a in iade_alanlar(o, r['alan'], r['kisi'])) or depocu(o, o.depolar[r['alan']]['birim']))
def iade_gorur(o, r): return o.rol in K.KURUM or r['kisi'] == o.sub or _benim(o, r['birim'], o.depolar[r['alan']]['birim']) or onaylar_mi(o, r)


def ust_depo(o, k, depo):
    """Kâğıdın bir sonraki durağı: koçanın geldiği yol geriye izlenir; yol bittiyse belgenin sahibi olan müdürlüğün deposu (K-35)."""
    if o.birimler[o.depolar[depo]['birim']]['yapi'] == 'gm': return None
    Z = [*k['zincir'], k['depo']]; i = max((n for n, x in enumerate(Z) if x == depo), default=0)
    if i: return Z[i - 1]
    s = o.turler[k['tur']]['sahip']; p = s and o.depo_of(s); return p and p['id']


def iade_adaylari(o):
    """Görevin iade edebileceği yaprak ve koçanlar. kimden: iade bir deponun adına yapılıyorsa o depo, kişinin kendi zimmetiyse None."""
    if not o.rol or o.rol in K.KURUM: return []
    KO = 'k.id AS kocan,k.tur,k.seri,k.ilk,k.son,k.hane,k.depo,k.zincir'; out = []; y = o.birimler[o.birim]['yer']
    p = o.depo_of(y) if o.yapi != 'gm' and o.rol in K.DEPOCU else None
    zim, za = '(k.zimmet_kisi=%s OR k.zimmet_kisi IS NULL AND k.zimmet_birim=%s)', (o.sub, o.birim); ek = lambda r, c, i, kimden, alan, **x: out.append({'c': c, 'i': i, 'kocan': r['kocan'], 'tur': r['tur'], 'seri': r['seri'], 'ilk': r['ilk'], 'son': r['son'], 'hane': r['hane'], 'kimden': kimden, 'alan': alan, **x})
    Y = 'SELECT u.id,u.no,u.tur AS kayit,u.tarih,u.depo AS yer,' + KO + ' FROM ' + T + 'kullanim u JOIN ' + T + "kocan k ON k.id=u.kocan WHERE u.onay='onay' AND u.tur<>'Zayi' AND u.iade IS NULL AND "; C = 'SELECT k.dip,k.durum,k.kalan,' + KO + ' FROM ' + T + 'kocan k WHERE k.iade IS NULL AND '
    for r in o.v.hepsi(Y + 'u.depo IS NULL AND ' + zim + ' ORDER BY k.tur,k.seri,u.no LIMIT 5000', *za): ek(r, 'yaprak', r['id'], None, r['depo'], no=r['no'], kayit=r['kayit'], tarih=iso(r['tarih']))
    for r in o.v.hepsi(C + "k.durum IN ('Pasif','İptal') AND k.dip IS NULL AND " + zim, *za): ek(r, 'kocan', r['kocan'], None, r['depo'])
    if K.genel(o.ayar.get('genel'))['bos_iade']:
        for r in o.v.hepsi(C + "k.durum='Aktif' AND k.kalan=k.son-k.ilk+1 AND NOT EXISTS(SELECT 1 FROM " + T + "kullanim u WHERE u.kocan=k.id AND u.onay<>'red') AND " + zim, *za): ek(r, 'bos', r['kocan'], None, r['depo'])
    gm = [t['id'] for t in o.turler.values() if t['iade'] == 'gm']
    if p:
        for r in o.v.hepsi(Y + 'u.depo=%s AND k.tur=ANY(%s) ORDER BY k.tur,k.seri,u.no LIMIT 5000', p['id'], gm):
            a = ust_depo(o, r, p['id'])
            if a: ek(r, 'yaprak', r['id'], p['id'], a, no=r['no'], kayit=r['kayit'], tarih=iso(r['tarih']))
        for r in o.v.hepsi(C + 'k.dip=%s AND k.tur=ANY(%s)', p['id'], gm):
            a = ust_depo(o, r, p['id'])
            if a: ek(r, 'kocan', r['kocan'], p['id'], a)
    return out


def donem(o):
    """Genel Merkez'e dönmesi gereken, henüz dönmemiş yapraklar: yapı, ay ve belge türüne göre sayı (K-35)."""
    L = o.v.hepsi("SELECT to_char(u.tarih,'YYYY-MM') AS ay,k.tur,u.birim,count(*) AS n FROM " + T + 'kullanim u JOIN ' + T + 'kocan k ON k.id=u.kocan JOIN ' + T + 'tur t ON t.id=k.tur LEFT JOIN ' + T + "depo p ON p.id=u.depo WHERE u.onay='onay' AND u.tur<>'Zayi' AND t.iade='gm' AND (p.id IS NULL OR NOT p.birim=ANY(%s)) GROUP BY 1,2,3", [b['id'] for b in o.birimler.values() if b['yapi'] == 'gm']); out = {}
    for r in L:
        b = o.birimler.get(r['birim'])
        if b and b['yapi'] != 'gm': a = (r['ay'], b['yer'], r['tur']); out[a] = out.get(a, 0) + r['n']
    return [{'ay': a, 'yer': y, 'tur': t, 'n': n} for (a, y, t), n in sorted(out.items(), key=lambda x: (x[0][0], str(x[0][1]), x[0][2]), reverse=True)]


YAPRAK_ALAN = 'id kocan no kayit tarih birim zimmet_ad kaynak yazim kim aciklama onay red etiket'.split()
def yaprak_yaz(o, r):
    return [r['id'], r['kocan'], r['no'], r['kayit'], iso(r['tarih']), str(r['birim']), r['zimmet_ad'], r['kaynak'], r['yazim'], r['kim'], r['aciklama'], r['tur'], r['seri'], r['hane'], r['ilk'], r['son'], r['depo'], bool(r['dogru_at']), r['etiket'], r['onay'], r['red'], r['iade']]


def kayit_durum(o, gun=400):
    """Onay bekleyen kayıtlar, çelişkiler, iadeler ve klasörler. Onaylı kayıtlar döneme göre ayrı istenir."""
    s = lambda x: str(x) if x else None; kosul, a = o.kosul(); yaz = lambda e: o.duzey(e) == 'i' and not o.z.red; d = {}
    L = {r['id']: r for r in o.v.yapraklar("u.onay='bekle' AND (u.kisi=%s OR " + kosul + ')', o.sub, *a)}
    if o.rol not in (*K.ALT, *K.KURUM):
        for r in o.v.yapraklar("u.onay='bekle'"):
            if r['id'] not in L and onaylar_mi(o, r): L[r['id']] = r
    d['bekleyen'] = [yaprak_yaz(o, r) + [[sirada(o, r)['gorev'], sirada(o, r)['birim'], gorev_ad(o, sirada(o, r)['gorev'], next(b for b in o.birimler if str(b) == sirada(o, r)['birim']))], yaz('kullanimlar') and onaylar_mi(o, r), r['at'].isoformat()] for r in L.values()]
    d['reddedilen'] = [yaprak_yaz(o, r) for r in o.v.yapraklar("u.onay='red' AND u.kisi=%s AND u.at>clock_timestamp()-interval '60 days'", o.sub)]
    d['celiskiler'] = [{'id': r['id'], 'tur': r['tur'], 'yazilan': r['yazilan'], 'dogru': r['dogru'], 'aciklama': r['aciklama'], 'at': iso(r['at']), 'bildirim': iso(r['bildirim_at']), 'duzeldi': iso(r['duzeldi_at']), 'duzelten': r['duzelten'], 'no': K.numara(r['seri'], r['no'], r['hane']), 'belge': r['belge'], 'birim': s(r['birim']), 'kim': r['kim'], 'tarih': iso(r['tarih']), 'duzelt': not r['duzeldi_at'] and yaz('kullanimlar') and (r['kisi'] == o.sub or kayit_girer(o, r))}
                       for r in o.v.hepsi('SELECT c.*,u.no,u.birim,u.kim,u.kisi,u.tarih,k.tur AS belge,k.seri,k.hane,k.zimmet_birim,k.zimmet_kisi FROM ' + T + 'celiski c JOIN ' + T + 'kullanim u ON u.id=c.kullanim JOIN ' + T + 'kocan k ON k.id=u.kocan JOIN ' + T + 'depo d ON d.id=k.depo WHERE (c.duzeldi_at IS NULL OR c.at>=%s::date-%s::int) AND (u.kisi=%s OR ' + kosul + ') ORDER BY c.duzeldi_at IS NOT NULL,c.id DESC LIMIT 2000', o.bugun, gun, o.sub, *a)]
    R = [r for r in o.v.satirlar('iade', "durum NOT IN ('tamam','iptal') OR tarih>=%s::date-%s::int", o.bugun, gun) if iade_gorur(o, r)]; kal = o.v.iade_kalem([r['id'] for r in R])
    d['iadeler'] = [{'id': r['id'], 'no': r['no'], 'birim': s(r['birim']), 'dis': r['depo'] is not None, 'alan': r['alan'], 'durum': r['durum'], 'kismi': r['kismi'], 'eksik': r['eksik'], 'red': r['red'], 'tarih': iso(r['tarih']), 'gonderim': iso(r['gonderim']), 'teslim': iso(r['teslim']), 'tutanak': r['tutanak'], 'kim': r['kim'], 'at': r['son_at'].isoformat(), 'adimlar': adim_yaz(o, r['adimlar']), 'ben': r['kisi'] == o.sub,
                     'kalemler': [[x['id'], x['cesit'], x['tur'], x['seri'], x['ilk'], x['son'], x['hane'], x['no'], x['kayit'], iso(x['tarih']), x['geldi']] for x in kal.get(r['id'], [])], 'onay': r['durum'] in ('onay', 'sayildi') and yaz('iade-islemleri') and onaylar_mi(o, r), 'say': r['durum'] == 'yolda' and yaz('iade-islemleri') and iade_alir(o, r)} for r in R]
    d['iadeAday'] = iade_adaylari(o) if yaz('iade-islemleri') else []
    d['donem'] = [{**x, 'yer': s(x['yer'])} for x in donem(o) if o.rol in K.KURUM or o.yapi == 'gm' and o.tur_gorur(o.turler[x['tur']]) or o.yapi != 'gm' and x['yer'] == o.birimler[o.birim]['yer']] if o.rol not in K.ALT else []
    SL = [x for x in o.v.liste('sirtlik') if o.rol in K.KURUM or _benim(o, x['birim'])]; kim = {x['id'] for x in SL}; KL = [x for x in o.v.liste('klasor') if x['sirtlik'] in kim]; AR = {}
    for x in o.v.liste('klasor_aralik'): AR.setdefault(x['klasor'], []).append([x['id'], x['seri'], x['ilk'], x['son'], x['hane']])
    d['sirtliklar'] = [{'id': x['id'], 'birim': s(x['birim']), 'ad': x['ad'], 'kisa': x['kisa'], 'yaz': yaz('klasor-islemleri') and gorevde(o, 'by', x['birim'])} for x in SL]; d['klasorler'] = [{'id': x['id'], 'sirtlik': x['sirtlik'], 'no': x['no'], 'tur': x['tur'], 'aralik': AR.get(x['id'], [])} for x in KL]
    d['klasorBirim'] = [s(b) for b in o.birimler if o.birimler[b]['aktif'] and b != o.merkez and (gorevde(o, 'by', b) or o.rol == 'gm.adm')] if yaz('klasor-islemleri') else []
    return d
