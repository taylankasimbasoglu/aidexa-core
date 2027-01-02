"""EXA-114: onay akışı, talep ve transfer (K-08…K-14, K-36, K-49, K-57, K-61, K-82).

Onaylayacak kişi kayda yazılmaz; adım yalnız görevi ve birimi taşır, kişi her okumada roller tablosundan bulunur. Böylece görev değişince bekleyen işler de yeni kişiye geçer.
"""
from datetime import datetime, timezone

from ..arsiv.hizmet import dizi, iso, metin, tam
from ..domain import Conflict, Forbidden, Invalid, Missing
from . import kurallar as K

SEVK_SINIR = 2000


def simdi(): return datetime.now(timezone.utc)
def damga(): return simdi().isoformat(timespec='seconds')
def koc_ad(k): return K.numara(k['seri'], k['ilk'], k['hane']) + ' – ' + K.numara(k['seri'], k['son'], k['hane'])


# ---- kim onaylar
def adaylar(o, gorev, birim):
    """gorev: by (depodan sorumlu kişi) ya da mud (yönetici). Birim hangi yapıdaysa o yapının görevlileri döner."""
    o.onb = getattr(o, 'onb', {}); a = (gorev, birim)
    if a not in o.onb: o.onb[a] = _adaylar(o, gorev, birim)
    return o.onb[a]


def _adaylar(o, gorev, birim):
    b = o.birimler.get(birim)
    if not b: return []
    y, L = b['yapi'], [a for a in o.atamalar if a['kisi'] in o.kisiler]
    if y == 'gm': U = o.ustler(birim); return [a for a in L if a['rol'] == 'gm.' + gorev and a['birim'] in U]
    if y == 'tem': return [a for a in L if a['rol'] == ('tem.bs' if gorev == 'by' else 'tem.tm') and a['birim'] == b['yer']]
    if gorev == 'by': return [a for a in L if a['rol'] == 'sube.sby' and a['birim'] == b['yer']]
    U = o.ustler(birim); bm = [a for a in L if a['rol'] == 'sube.bm' and (a['birim'] in U or birim == b['yer'] and o.birimler.get(a['birim'], {}).get('yer') == b['yer'])]
    return bm or [a for a in L if a['rol'] == 'sube.sm' and a['birim'] == b['yer']]


def gorev_ad(o, gorev, birim):
    y = (o.birimler.get(birim) or {}).get('yapi', 'gm')
    if gorev == 'kisi': return 'Teslim alacak kişi'
    if y == 'gm': return K.ROL['gm.' + gorev]
    if y == 'tem': return K.ROL['tem.bs' if gorev == 'by' else 'tem.tm']
    if gorev == 'by': return K.ROL['sube.sby']
    L = adaylar(o, gorev, birim); return K.ROL[L[0]['rol'] if L else 'sube.sm']


def adim_kur(o, akis, taraf, kisi=None, atla=()):
    """Akışın adımları. Oluşturanın kendi görevinin adımı açılmaz; kimsenin bulunmadığı görev kayıt açılmadan söylenir."""
    out, kisi = [], kisi or o.sub
    for s in K.akis(akis, o.ayar.get('akis')):
        t, g = s.split('.'); b = taraf[t]
        if s in atla or o.gorev['id'] and any(a['id'] == o.gorev['id'] for a in adaylar(o, g, b)): continue
        if not any(a['kisi'] != kisi for a in adaylar(o, g, b)): raise Invalid(f"{o.bad(b)}: {gorev_ad(o, g, b)} rolü kimseye verilmemiş; onay verecek kişi yok. Admin, Tanımlar › Roller ve kişiler bölümünden verir.")
        out.append({'gorev': g, 'birim': str(b)})
    return out


def sirada(o, r):
    """Kaydın sıradaki adımı; karar verilmiş adımda 'karar' dolu olur."""
    return next((a for a in r['adimlar'] if not a.get('karar')), None)
def bir_(o, v): return next((b for b in o.birimler if str(b) == v), None)
def onaycilar(o, r):
    a = sirada(o, r); return [x for x in adaylar(o, a['gorev'], bir_(o, a['birim'])) if x['kisi'] != r['kisi']] if a else []
def onaylar_mi(o, r): return bool(o.rol) and any(x['id'] == o.gorev['id'] for x in onaycilar(o, r))
def karar(o, r, ne='onay'):
    a = sirada(o, r); a |= {'karar': ne, 'kim': o.kim, 'kisi': o.sub, 'at': damga()}; return r['adimlar']
def gorevde(o, gorev, birim): return bool(o.rol) and any(x['id'] == o.gorev['id'] for x in adaylar(o, gorev, birim))


def depocu(o, birim, yonetici=False):
    """Depodan işlem yapan: depo sorumlusu; şube ve temsilcilikte dış transferi yönetici de hazırlar. Genel Merkez deposunda Admin de yapar."""
    y = (o.birimler.get(birim) or {}).get('yapi')
    return gorevde(o, 'by', birim) or yonetici and gorevde(o, 'mud', birim) or y == 'gm' and o.rol == 'gm.adm'


def haber(o, olay, L, anahtar, baslik, metin_, ekran):
    """L: atamalar ya da kişi kimlikleri. Admin'in kapattığı bildirim gitmez."""
    if (o.ayar.get('bildirim') or {}).get(olay, True) is False: return
    K_ = {x['kisi'] if isinstance(x, dict) else x for x in L if x}; K_.discard(o.sub)
    o.v.bildir(K_ & set(o.kisiler), f'{o.islem}:{anahtar}', baslik, metin_, ekran)


def transfer_ekran(o, birim, yon='gelen'): return yon + '-transferler' + ('-temsilcilik' if (o.birimler.get(birim) or {}).get('yapi') == 'tem' else '')
def yap_iste(o, yon): o.iste(yon + '-transferler' + ('-temsilcilik' if o.yapi == 'tem' else ''))


def asgari_bak(o, depo):
    """Depodaki sayı asgariye indiyse depo sorumlusuna ve yöneticisine haber verir (K-81)."""
    b = o.depolar[depo]['birim']; A = (o.ayar.get('asgari') or {}).get(str(b)) or {}
    if not A: return
    say = o.v.depo_say(depo); L = [f"{o.turler[int(t)]['ad']}: {say.get(int(t), 0)} (asgari {n})" for t, n in A.items() if int(t) in o.turler and say.get(int(t), 0) <= n]
    if L: haber(o, 'asgari', adaylar(o, 'by', b) + adaylar(o, 'mud', b), f'asgari:{depo}', 'Stok asgari sayıya indi', f"{o.depolar[depo]['ad']} · " + ', '.join(L), 'genel-durum')


class Talepler:
    # ---- talep
    def talep(self, o, d):
        """Birden çok belge tek istekte gelir; her müdürlüğe ayrı numara verilir."""
        o.iste('yeni-talep'); taslak = d.get('taslak') is True; kendi = o.birim
        alan = o.birim_sec(d, 'alan', 'Talep eden birimi seçin'); L = o.ustler(alan['id'])
        if (alan['id'] != kendi) if o.rol in K.ALT else kendi not in L: raise Forbidden('Yalnız kendi biriminiz ve ona bağlı birimler için talep açabilirsiniz')
        nereden = d.get('nereden'); yer = None
        if nereden is not None:
            yer = o.birim_sec(d, 'nereden', 'Talebin nereden karşılanacağını seçin')
            if yer['yapi'] == 'gm' or yer['yer'] != yer['id']: raise Invalid('Talep bir şubeden, temsilcilikten ya da Genel Merkez’den karşılanır')
        if o.rol in K.ALT and o.yapi != 'gm' and (not yer or yer['id'] != o.birimler[kendi]['yer']): raise Forbidden('Talebiniz kendi yapınızın deposundan karşılanır; Genel Merkez’den talebi depo sorumlunuz açar')
        if yer and yer['yapi'] != o.yapi and o.rol in K.ALT: raise Forbidden('Başka yapıdan talebi yalnız depo sorumlusu açar')
        if yer and yer['id'] == (o.birimler[kendi]['yer']) and o.rol not in K.ALT and alan['id'] == yer['id']: raise Invalid('Kendi deponuz için kendi deponuzdan talep açılmaz')
        gerekce = metin(d, 'gerekce', 1000); kul = o.v.kullanan(); grup, gorulen = {}, set()
        for x in dizi(d, 'kalemler', 50):
            if not isinstance(x, dict): raise Invalid('Satır geçersiz')
            t = o.tanim(o.turler, x, 'belge', 'Belge türü tanımlarda yok'); n = tam(x, 'miktar', f"{t['ad']}: miktar 1 ya da daha büyük bir tam sayı olmalı", 1, 100000)
            if not t['aktif']: raise Invalid(t['ad'] + ' kullanımda değil')
            if t['id'] in gorulen: raise Invalid(f"{t['ad']} listede zaten var")
            gorulen.add(t['id'])
            if not any(alan['id'] in o.ustler(b) for b in kul.get(t['id'], [])) and not set(kul.get(t['id'], [])) & set(L): raise Invalid(f"{t['ad']} belgesini {alan['ad']} kullanmıyor. Kullanan birimler Tanımlar › Belge türleri bölümünde seçilir.")
            if not yer and not t['sahip']: raise Invalid(f"{t['ad']}: sahibi olan müdürlük seçilmemiş")
            veren = yer['id'] if yer else t['sahip']
            if not o.depo_of(veren): raise Invalid(f'{o.bad(veren)} için depo tanımlı değil')
            grup.setdefault(veren, []).append((t, n))
        yeni = []
        for veren, R in grup.items():
            no = o.yeni_no('R'); i = o.v.ekle('talep', no=no, tarih=o.bugun, isteyen=kendi, alan=alan['id'], veren=veren, gerekce=gerekce, durum='taslak', adimlar=[], kim=o.kim, kisi=o.sub)
            for t, n in R: o.v.ekle('talep_kalem', talep=i, tur=t['id'], miktar=n)
            o.iz('Talep', no, 'Taslak kaydedildi' if taslak else 'Talep açıldı', veren); yeni.append(no)
            if not taslak: self._talep_gonder(o, self._talep(o, i))
        if taslak: return f'{len(yeni)} taslak kaydedildi. Taleplerim ekranından onaya gönderebilirsiniz.', yeni
        return f'{len(yeni)} talep onaya gönderildi. Onay durumunu Taleplerim ekranından takip edebilirsiniz. Onaylar tamamlanınca transfer başlar.', yeni

    def _talep(self, o, i, *durum):
        r = next(iter(o.v.satirlar('talep', 'id=%s', i)), None) if type(i) is int else None
        if not r or not talep_gorur(o, r): raise Missing('Talep bulunamadı')
        if durum and r['durum'] not in durum: raise Conflict('Bu talebin durumu değişmiş; ekran yenilendi')
        return r
    def _talep_gonder(self, o, r):
        ic = r['veren'] in o.ustler(r['alan']) or o.birimler[r['veren']]['yapi'] != 'gm' and o.birimler[r['alan']]['yer'] == r['veren']
        A = adim_kur(o, 'talep_ic' if ic else 'talep_dis', {'isteyen': r['alan'], 'veren': r['veren']}); r['adimlar'] = A
        o.v.degis('talep', r['id'], durum='onay' if A else 'onayli', adimlar=A, son_at=simdi())
        if A: haber(o, 'talep', onaycilar(o, r), f"talep:{r['id']}", 'Talep onayınızı bekliyor', f"{r['no']} · {o.bad(r['alan'])}", 'gelen-talepler')
        else: self._kalem_onay(o, r, None); self._hazir(o, r)
    def talep_gonder(self, o, d):
        o.iste('yeni-talep'); r = self._talep(o, d.get('id'), 'taslak')
        if r['kisi'] != o.sub: raise Forbidden('Taslağı yalnız hazırlayan gönderir')
        self._talep_gonder(o, r); o.iz('Talep', r['no'], 'Onaya gönderildi', r['veren']); return r['no'] + ' onaya gönderildi', [r['no']]
    def talep_sil(self, o, d):
        r = self._talep(o, d.get('id'), 'taslak')
        if r['kisi'] != o.sub: raise Forbidden('Taslağı yalnız hazırlayan siler')
        o.v.sil('talep', r['id']); o.iz('Talep', r['no'], 'Taslak silindi', r['veren']); return 'Taslak silindi'
    def talep_geri(self, o, d):
        r = self._talep(o, d.get('id'), 'onay', 'onayli')
        if r['kisi'] != o.sub: raise Forbidden('Talebi yalnız açan kişi geri çeker')
        if o.v.gonderilen([r['id']]): raise Conflict('Bu talep için transfer hazırlanmış; geri çekilemez')
        o.v.degis('talep', r['id'], durum='kapali', sebep='Talep eden geri çekti', son_at=simdi()); o.iz('Talep', r['no'], 'Geri çekildi', r['veren']); return r['no'] + ' geri çekildi'

    def _kalem_onay(self, o, r, K_):
        L = o.v.satirlar('talep_kalem', 'talep=%s', r['id']); n = 0
        for x in L:
            v = x['onay'] if x['onay'] is not None else x['miktar']
            if K_ is not None:
                v = tam(K_, str(x['id']), f"{o.turler[x['tur']]['ad']}: onaylanan miktar 0 ya da daha büyük bir tam sayı olmalı", 0, 100000)
            o.v.degis('talep_kalem', x['id'], onay=v); n += v; x['onay'] = v
        if not n: raise Invalid('Bütün miktarlar 0. Talebi karşılamayacaksanız reddedin.')
        return L
    def _hazir(self, o, r):
        haber(o, 'transfer', adaylar(o, 'by', r['veren']), f"hazir:{r['id']}", 'Onaylanan talep transfer bekliyor', f"{r['no']} · {o.bad(r['alan'])}", transfer_ekran(o, r['veren'], 'giden'))
        haber(o, 'talep_sonuc', [r['kisi']], f"onayli:{r['id']}", 'Talebiniz onaylandı', r['no'] + ' · transfer hazırlanacak', 'taleplerim')
    def talep_onay(self, o, d):
        o.iste('gelen-talepler'); r = self._talep(o, d.get('id'), 'onay')
        if not onaylar_mi(o, r): raise Forbidden('Bu talebin onay sırası sizde değil')
        K_ = d.get('kalemler')
        if not isinstance(K_, dict): raise Invalid('Onaylanan miktarları girin')
        L = self._kalem_onay(o, r, K_); A = karar(o, r); son = not sirada(o, r); m = ', '.join(f"{o.turler[x['tur']]['ad']} {x['onay']}" for x in L)
        o.v.degis('talep', r['id'], adimlar=A, durum='onayli' if son else 'onay', son_at=simdi()); o.iz('Talep', r['no'], 'Onaylandı · ' + m, r['veren'])
        if son: self._hazir(o, r)
        else: haber(o, 'talep', onaycilar(o, r), f"talep:{r['id']}", 'Talep onayınızı bekliyor', f"{r['no']} · {o.bad(r['alan'])}", 'gelen-talepler')
        return f"{r['no']} onaylandı" + (' · transfer bekliyor' if son else '')
    def talep_red(self, o, d):
        o.iste('gelen-talepler'); r = self._talep(o, d.get('id'), 'onay'); s = metin(d, 'sebep', 1000, 'Red sebebi zorunlu')
        if not onaylar_mi(o, r): raise Forbidden('Bu talebin onay sırası sizde değil')
        o.v.degis('talep', r['id'], adimlar=karar(o, r, 'red'), durum='red', sebep=s, son_at=simdi()); o.iz('Talep', r['no'], 'Reddedildi · ' + s, r['veren'])
        haber(o, 'talep_sonuc', [r['kisi']], f"red:{r['id']}", 'Talebiniz reddedildi', f"{r['no']} · {s}", 'taleplerim'); return r['no'] + ' reddedildi'
    def talep_kapat(self, o, d):
        yap_iste(o, 'giden'); r = self._talep(o, d.get('id'), 'onayli', 'kismen', 'kabul'); s = metin(d, 'sebep', 1000, 'Kapatma sebebi zorunlu')
        if not depocu(o, r['veren'], True): raise Forbidden('Kalanı yalnız belgeyi veren birim kapatır')
        if o.v.satirlar('transfer', "talep=%s AND durum IN ('onay','yolda','sayildi')", r['id']): raise Conflict('Bu talebin süren bir transferi var; önce o tamamlanmalı')
        o.v.degis('talep', r['id'], durum='kapali', sebep=s, son_at=simdi()); o.iz('Talep', r['no'], 'Kalan kapatıldı · ' + s, r['veren'])
        haber(o, 'talep_sonuc', [r['kisi']], f"kapat:{r['id']}", 'Talebin kalanı kapatıldı', f"{r['no']} · {s}", 'taleplerim'); return r['no'] + ' kapatıldı'

    # ---- transfer
    def transfer(self, o, d):
        yap_iste(o, 'giden'); tl = self._talep(o, d['talep'], 'onayli', 'kismen', 'kabul') if d.get('talep') is not None else None
        if tl: veren, alan = tl['veren'], o.birimler[tl['alan']]; sebep = ''
        else:
            sebep = metin(d, 'sebep', 1000, 'Transfer sebebi zorunlu'); p = o.tanim(o.depolar, d, 'depo', 'Gönderen depoyu seçin'); veren, alan = p['birim'], o.birim_sec(d, 'alan', 'Transfer edilecek birimi seçin')
            if o.yapi != 'gm': raise Forbidden('Talepsiz transferi yalnız Genel Merkez yapar')
        yv = o.birimler[veren]; ic = alan['yapi'] == 'gm' if yv['yapi'] == 'gm' else alan['yer'] == yv['yer']
        if not depocu(o, veren, not ic or not tl and yv['yapi'] == 'gm'): raise Forbidden('Bu depodan transferi siz hazırlayamazsınız')
        p = o.depo_of(veren)
        if not p: raise Invalid(o.bad(veren) + ' için açık depo yok')
        hedef = kisi = None
        if ic:
            kisi = o.kisi_sec(d, 'kisi', False) if d.get('kisi') else None
            if not kisi: raise Invalid('Teslim alacak kişiyi seçin')
            if kisi not in teslim_alir(o, alan['id']): raise Invalid('Bu kişiye bu birimde Belge Koçan rolü verilmemiş; teslim alamaz. Rolü Admin verir.')
        else:
            hedef = o.depo_of(alan['yer'])
            if not hedef: raise Invalid(f"{o.bad(alan['yer'])} için depo tanımlı değil")
            if hedef['id'] == p['id']: raise Invalid('Gönderen ve alan depo aynı')
            for g in ('by', 'mud'):
                if not adaylar(o, g, alan['yer']): raise Invalid(f"{o.bad(alan['yer'])}: {gorev_ad(o, g, alan['yer'])} rolü kimseye verilmemiş; belgeyi teslim alacak kişi yok")
        ids = dizi(d, 'kocanlar', SEVK_SINIR)
        if any(type(x) is not int for x in ids) or len(set(ids)) != len(ids): raise Invalid('Koçan seçimi geçersiz')
        KL = o.v.kocan_sec(ids); say = {}
        for i in ids:
            k = KL.get(i)
            if not k or k['depo'] != p['id'] or k['durum'] != 'Stokta' or k['yolda']: raise Conflict((koc_ad(k) + ' ' if k else 'Seçilen koçan ') + 'bu depoda zimmetsiz durumda değil; listeyi yenileyin')
            if not tl and yv['yapi'] == 'gm' and not o.tur_gorur(o.turler[k['tur']]): raise Forbidden(o.turler[k['tur']]['ad'] + ' başka bir müdürlüğün belgesi')
            say[k['tur']] = say.get(k['tur'], 0) + 1
        if tl:
            kal = talep_kalan(o, [tl])[tl['id']]
            for t, n in say.items():
                if n > kal.get(t, 0): raise Invalid(f"{o.turler[t]['ad']}: en çok {kal.get(t, 0)} {K.sayim(o.turler[t])} gönderilebilir, {n} seçildi")
        A = [] if ic else adim_kur(o, 'transfer', {'gonderen': veren}); durum = 'onay' if A else 'yolda'; no = o.yeni_no('T')
        i = o.v.ekle('transfer', no=no, tur='ic' if ic else 'dis', talep=tl and tl['id'], sebep=sebep, depo=p['id'], alan=alan['id'], alan_depo=hedef and hedef['id'], alan_kisi=kisi, durum=durum, adimlar=A, tarih=o.bugun, gonderim=None if A else o.bugun, kim=o.kim, kisi=o.sub)
        o.v.sevk_ekle(i, ids); m = ', '.join(f"{o.turler[t]['ad']} {n} {K.sayim(o.turler[t])}" for t, n in say.items()); o.iz('Transfer', no, f"Hazırlandı · {p['ad']} · {o.bad(alan['id'])} · {m}" + (f' · {sebep}' if sebep else ''), veren)
        r = self._transfer(o, i)
        if tl: talep_durum(o, tl)
        if A: haber(o, 'transfer', onaycilar(o, r), f'sevk:{i}', 'Transfer onayınızı bekliyor', f'{no} · {m}', transfer_ekran(o, veren, 'giden'))
        else: self._sevk(o, r, m)
        asgari_bak(o, p['id']); return f'{no} ' + ('hazırlandı, yönetici onayına gönderildi' if A else 'gönderildi · teslim bekleniyor'), [no]

    def _transfer(self, o, i, *durum):
        r = next(iter(o.v.satirlar('transfer', 'id=%s', i)), None) if type(i) is int else None
        if not r or not transfer_gorur(o, r): raise Missing('Transfer bulunamadı')
        if durum and r['durum'] not in durum: raise Conflict('Bu transferin durumu değişmiş; ekran yenilendi')
        return r
    def _sevk(self, o, r, m=''):
        L = [r['alan_kisi']] if r['tur'] == 'ic' else adaylar(o, 'by', r['alan'])
        haber(o, 'transfer', L, f"teslim:{r['id']}", 'Teslim almanız gereken belgeler var', r['no'] + (' · ' + m if m else ''), transfer_ekran(o, r['alan']))
    def _birak(self, o, r, neden):
        o.v.c.execute('UPDATE aidexa_people.bky_kocan SET yolda=NULL WHERE yolda=%s', (r['id'],)); o.v.degis('transfer', r['id'], durum=neden, son_at=simdi())
        if r['talep']: talep_durum(o, o.v.satirlar('talep', 'id=%s', r['talep'])[0])
    def transfer_onay(self, o, d):
        yap_iste(o, 'giden'); r = self._transfer(o, d.get('id'), 'onay')
        if not onaylar_mi(o, r): raise Forbidden('Bu transferin onay sırası sizde değil')
        A = karar(o, r); son = not sirada(o, r); o.v.degis('transfer', r['id'], adimlar=A, son_at=simdi(), **({'durum': 'yolda', 'gonderim': o.bugun} if son else {})); o.iz('Transfer', r['no'], 'Gönderim onaylandı', o.depolar[r['depo']]['birim'])
        if son: self._sevk(o, r)
        return r['no'] + ' onaylandı' + (' · gönderildi' if son else '')
    def transfer_red(self, o, d):
        yap_iste(o, 'giden'); r = self._transfer(o, d.get('id'), 'onay'); s = metin(d, 'sebep', 1000, 'Red sebebi zorunlu')
        if not onaylar_mi(o, r): raise Forbidden('Bu transferin onay sırası sizde değil')
        o.v.degis('transfer', r['id'], adimlar=karar(o, r, 'red'), red=s); self._birak(o, r, 'red'); o.iz('Transfer', r['no'], 'Gönderim reddedildi · ' + s, o.depolar[r['depo']]['birim'])
        haber(o, 'transfer_sonuc', [r['kisi']], f"tred:{r['id']}", 'Transfer reddedildi', f"{r['no']} · {s}", transfer_ekran(o, o.depolar[r['depo']]['birim'], 'giden')); return r['no'] + ' reddedildi'
    def transfer_iptal(self, o, d):
        yap_iste(o, 'giden'); r = self._transfer(o, d.get('id'), 'onay', 'yolda')
        if r['kisi'] != o.sub and not depocu(o, o.depolar[r['depo']]['birim'], True): raise Forbidden('Transferi yalnız gönderen iptal eder')
        if r['durum'] == 'yolda' and r['tur'] == 'dis': raise Conflict('Gönderilen transfer iptal edilmez; alan birim eksik geldiğini bildirir')
        self._birak(o, r, 'iptal'); o.iz('Transfer', r['no'], 'İptal edildi', o.depolar[r['depo']]['birim']); return r['no'] + ' iptal edildi, belgeler depoda'

    def transfer_say(self, o, d):
        """Teslim alan sayar. İç transferde bununla biter; dış transferde yönetici ikinci onayı verir (K-13)."""
        yap_iste(o, 'gelen'); r = self._transfer(o, d.get('id'), 'yolda'); ic = r['tur'] == 'ic'
        if not (r['alan_kisi'] == o.sub if ic else gorevde(o, 'by', r['alan'])) or r['kisi'] == o.sub: raise Forbidden('Bu belgeleri teslim alma sırası sizde değil')
        gonderilen = [x['id'] for x in o.v.sevk([r['id']])[r['id']]]; gelen = dizi(d, 'gelen', SEVK_SINIR, True)
        if any(type(x) is not int for x in gelen) or not set(gelen) <= set(gonderilen): raise Invalid('Gelen koçan seçimi geçersiz')
        tam_ = len(set(gelen)) == len(gonderilen); eksik = metin(d, 'eksik', 1000, None if tam_ else 'Eksik gelen belgeler için açıklama zorunlu')
        o.v.sevk_say(r['id'], gelen); r |= {'eksik': '' if tam_ else eksik, 'kismi': not tam_}; kay = {'eksik': r['eksik'], 'kismi': r['kismi'], 'son_at': simdi()}
        o.iz('Transfer', r['no'], f'Sayıldı · {len(set(gelen))} / {len(gonderilen)}' + ('' if tam_ else ' · ' + eksik), r['alan'])
        if ic: o.v.degis('transfer', r['id'], **kay); return self._teslim(o, r)
        A = r['adimlar'] + [{'gorev': 'by', 'birim': str(r['alan']), 'karar': 'onay', 'kim': o.kim, 'kisi': o.sub, 'at': damga()}, {'gorev': 'mud', 'birim': str(o.birimler[r['alan']]['yer'])}]; o.v.degis('transfer', r['id'], durum='sayildi', adimlar=A, **kay); r['adimlar'] = A
        haber(o, 'transfer', onaycilar(o, r), f"teslim2:{r['id']}", 'Teslim alma onayınızı bekliyor', r['no'], transfer_ekran(o, r['alan'])); return r['no'] + ' sayıldı, yönetici onayına gönderildi'
    def teslim_onay(self, o, d):
        yap_iste(o, 'gelen'); r = self._transfer(o, d.get('id'), 'sayildi')
        if not onaylar_mi(o, r): raise Forbidden('Bu teslimin onay sırası sizde değil')
        o.v.degis('transfer', r['id'], adimlar=karar(o, r)); return self._teslim(o, r)
    def teslim_red(self, o, d):
        yap_iste(o, 'gelen'); r = self._transfer(o, d.get('id'), 'sayildi'); s = metin(d, 'sebep', 1000, 'Sebep zorunlu')
        if not onaylar_mi(o, r): raise Forbidden('Bu teslimin onay sırası sizde değil')
        sayan = r['adimlar'][-2]['kisi']; o.v.degis('transfer', r['id'], adimlar=r['adimlar'][:-2], durum='yolda', red=s, son_at=simdi()); o.iz('Transfer', r['no'], 'Yeniden sayılacak · ' + s, r['alan'])
        haber(o, 'transfer', [sayan], f"yeniden:{r['id']}", 'Teslim alınan belgeler yeniden sayılacak', f"{r['no']} · {s}", transfer_ekran(o, r['alan'])); return r['no'] + ' yeniden sayılmak üzere geri gönderildi'
    def _teslim(self, o, r):
        L = o.v.sevk([r['id']])[r['id']]; gelen = [x['id'] for x in L if x['geldi']]
        if not gelen:
            self._birak(o, r, 'iptal'); haber(o, 'transfer_sonuc', [r['kisi']], f"yok:{r['id']}", 'Gönderilen belgelerin hiçbiri ulaşmadı', f"{r['no']} · {r['eksik']}", transfer_ekran(o, o.depolar[r['depo']]['birim'], 'giden')); return r['no'] + ' kapatıldı; belgeler gönderenin deposunda görünüyor'
        z = o.yeni_no('Z'); o.v.degis('transfer', r['id'], durum='tamam', teslim=o.bugun, tutanak=z, son_at=simdi())
        if r['tur'] == 'ic': o.v.c.execute("UPDATE aidexa_people.bky_kocan SET yolda=NULL,durum='Aktif',zimmet_birim=%s,zimmet_kisi=%s,zimmet_tarih=%s WHERE id=ANY(%s)", (r['alan'], r['alan_kisi'], o.bugun, gelen))
        else: o.v.c.execute('UPDATE aidexa_people.bky_kocan SET yolda=NULL,zincir=array_append(zincir,depo),depo=%s WHERE id=ANY(%s)', (r['alan_depo'], gelen))
        o.v.c.execute('UPDATE aidexa_people.bky_kocan SET yolda=NULL WHERE yolda=%s', (r['id'],)); o.iz('Transfer', r['no'], f'Teslim alındı · {len(gelen)} / {len(L)} · tutanak {z}', r['alan'])
        if r['talep']: talep_durum(o, o.v.satirlar('talep', 'id=%s', r['talep'])[0])
        b = o.depolar[r['depo']]['birim']; haber(o, 'transfer_sonuc', [r['kisi'], *(a['kisi'] for a in adaylar(o, 'by', b))], f"bitti:{r['id']}", 'Transfer eksik teslim alındı' if r['kismi'] else 'Transfer teslim alındı', f"{r['no']} · {z}" + (f" · {r['eksik']}" if r['kismi'] else ''), transfer_ekran(o, b, 'giden'))
        return f"{r['no']} teslim alındı · tutanak {z}", [z]


def teslim_alir(o, birim):
    """İç transferde belgeyi teslim alabilecek kişiler: birimde ya da bağlı olduğu birimde görevi olanlar."""
    b = o.birimler[birim]; U = o.ustler(birim); return {a['kisi'] for a in o.atamalar if a['kisi'] in o.kisiler and a['rol'] not in K.KURUM and a['rol'].split('.')[0] == b['yapi'] and a['birim'] in U}


def talep_kalan(o, L):
    """Her talebin gönderilmeyi bekleyen miktarı."""
    ids = [t['id'] for t in L]; g = o.v.gonderilen(ids); out = {i: {} for i in ids}
    for x in o.v.satirlar('talep_kalem', 'talep=ANY(%s)', ids): out[x['talep']][x['tur']] = max(0, (x['onay'] or 0) - g.get((x['talep'], x['tur']), 0))
    return out


def talep_durum(o, tl):
    """Talebin durumu transferlerinden hesaplanır."""
    if tl['durum'] in ('kapali', 'red'): return
    kalan = sum(talep_kalan(o, [tl])[tl['id']].values()); T = o.v.satirlar('transfer', "talep=%s AND durum NOT IN ('red','iptal')", tl['id']); acik = any(t['durum'] != 'tamam' for t in T)
    d = 'onayli' if not T else 'tamam' if not kalan and not acik else 'kabul' if kalan and any(t['kismi'] for t in T) else 'kismen' if kalan else 'onayli'
    if d != tl['durum']: o.v.degis('talep', tl['id'], durum=d, son_at=simdi())


# ---- kim görür
def _benim(o, *birimler):
    """Kaydın taraflarından biri görevin yönettiği yapı ya da müdürlük mü?"""
    if not o.rol or o.rol in K.ALT: return False
    if o.yapi == 'gm': return any(o.birim in o.ustler(b) for b in birimler if b)
    y = o.birimler[o.birim]['yer']; return any(o.birimler[b]['yer'] == y for b in birimler if b in o.birimler)
def talep_gorur(o, r): return o.rol in K.KURUM and r['durum'] != 'taslak' or r['kisi'] == o.sub or r['durum'] != 'taslak' and (_benim(o, r['alan'], r['veren']) or onaylar_mi(o, r))
def transfer_gorur(o, r): return o.rol in K.KURUM or o.sub in (r['kisi'], r['alan_kisi']) or _benim(o, r['alan'], o.depolar[r['depo']]['birim']) or onaylar_mi(o, r)


def adim_yaz(o, A): return [{'ad': gorev_ad(o, a['gorev'], bir_(o, a['birim'])), 'birim': a['birim'], 'karar': a.get('karar'), 'kim': a.get('kim'), 'at': a.get('at')} for a in A]


def akis_durum(o, gun=400):
    """Talep ve transfer listeleri; düğmeler yalnız işlemi yapabilecek kişiye açılır."""
    s = lambda x: str(x) if x else None; g = {'yaz': lambda e: o.duzey(e) == 'i' and not o.z.red}
    T = [r for r in o.v.satirlar('talep', "durum IN ('taslak','onay','onayli','kismen','kabul') OR tarih>=%s::date-%s::int", o.bugun, gun) if talep_gorur(o, r)]; kalan = talep_kalan(o, T); kal = {}
    for x in o.v.satirlar('talep_kalem', 'talep=ANY(%s)', [t['id'] for t in T]): kal.setdefault(x['talep'], []).append([x['id'], x['tur'], x['miktar'], x['onay'], kalan[x['talep']].get(x['tur'], 0)])
    gi, ge = (y + '-transferler' + ('-temsilcilik' if o.yapi == 'tem' else '') for y in ('giden', 'gelen')); yaz = g['yaz']
    talepler = [{'id': r['id'], 'no': r['no'], 'tarih': iso(r['tarih']), 'isteyen': s(r['isteyen']), 'alan': s(r['alan']), 'veren': s(r['veren']), 'gerekce': r['gerekce'], 'durum': r['durum'], 'sebep': r['sebep'], 'kim': r['kim'], 'at': r['son_at'].isoformat(), 'adimlar': adim_yaz(o, r['adimlar']), 'kalemler': kal.get(r['id'], []),
                 'ben': r['kisi'] == o.sub, 'kisi': r['kisi'] if r['kisi'] in o.kisiler else None, 'onay': r['durum'] == 'onay' and yaz('gelen-talepler') and onaylar_mi(o, r),
                 'hazirla': r['durum'] in ('onayli', 'kismen', 'kabul') and yaz(gi) and sum(kalan[r['id']].values()) > 0 and depocu(o, r['veren'], o.birimler[r['veren']]['yapi'] != 'gm' and o.birimler[r['alan']]['yer'] != o.birimler[r['veren']]['yer'])} for r in T]
    R = [r for r in o.v.satirlar('transfer', "durum IN ('onay','yolda','sayildi') OR tarih>=%s::date-%s::int", o.bugun, gun) if transfer_gorur(o, r)]; sevk = o.v.sevk([r['id'] for r in R]); no = {r['id']: r['no'] for r in T}
    for i in {r['talep'] for r in R if r['talep'] and r['talep'] not in no}: no[i] = next((x['no'] for x in o.v.satirlar('talep', 'id=%s', i)), '')
    transferler = [{'id': r['id'], 'no': r['no'], 'tur': r['tur'], 'talep': no.get(r['talep']), 'talepId': r['talep'], 'sebep': r['sebep'], 'depo': r['depo'], 'veren': s(o.depolar[r['depo']]['birim']), 'alan': s(r['alan']), 'alanDepo': r['alan_depo'], 'kisi': (o.kisiler.get(r['alan_kisi']) or {}).get('ad'), 'durum': r['durum'], 'kismi': r['kismi'], 'eksik': r['eksik'], 'red': r['red'],
                    'tarih': iso(r['tarih']), 'gonderim': iso(r['gonderim']), 'teslim': iso(r['teslim']), 'tutanak': r['tutanak'], 'kim': r['kim'], 'at': r['son_at'].isoformat(), 'adimlar': adim_yaz(o, r['adimlar']), 'ben': r['kisi'] == o.sub, 'kocan': [[x['id'], x['tur'], x['seri'], x['ilk'], x['son'], x['hane'], x['geldi']] for x in sevk.get(r['id'], [])],
                    'onay': r['durum'] == 'onay' and yaz(gi) and onaylar_mi(o, r), 'say': r['durum'] == 'yolda' and yaz(ge) and r['kisi'] != o.sub and (r['alan_kisi'] == o.sub if r['tur'] == 'ic' else gorevde(o, 'by', r['alan'])), 'onay2': r['durum'] == 'sayildi' and yaz(ge) and onaylar_mi(o, r),
                    'iptal': yaz(gi) and (r['durum'] == 'onay' or r['durum'] == 'yolda' and r['tur'] == 'ic') and (r['kisi'] == o.sub or depocu(o, o.depolar[r['depo']]['birim'], True))} for r in R]
    return {'talepler': talepler, 'transferler': transferler}
