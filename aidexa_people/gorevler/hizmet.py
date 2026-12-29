"""Görevler işlemleri: oturum sahibinin adıyla çalışır, her kural burada (sunucuda) denetlenir.

Dış dünya kapi üzerinden gelir (aidexa.py): islem(), kisiyi_kilitle(), kimlik(), iz(), bildir(), bag_kilitle(), bag_degisti(), takvim_kilitle(), takvim_degisti(), dosya_oku(), dosya_adi(), sifrele(), ac(), dosya_kapali().
"""
import re
from datetime import timedelta
from uuid import uuid4

from . import kurallar as K, rapor as R
from .temel import TZ, Conflict, Forbidden, Invalid, Missing, boolean, shape, simdi, text, today, uuid, version
from .veri import SUTUN, Veri, VeriHatasi, anahtar

LISTE_SINIR = 1000
RAPOR_SINIR = 20000  # bir raporda okunan görev
ACIK_SINIR = 200  # bir kişinin verdiği açık görev sayısı
DEGISTI = 'Görev siz açtıktan sonra değişti. Liste yenilendi, tekrar deneyin.'
BEKLIYOR = 'Kabul ve onay bitmeden görev başlatılamaz ve tamamlanamaz.'
VERI_HATASI, TOPLU_HATA = 'Görev şu anda işlenemedi; biraz sonra yeniden deneyin.', 3
RENK = re.compile(r'#[0-9a-f]{6}')
# işlem: zorunlu ek alanlar
ISLEM = {'durum': ('durum',), 'duzenle': ('alanlar',), 'ata': ('kime',), 'kabul': (), 'kabul_ret': ('gerekce',), 'amir_onay': (), 'amir_ret': ('gerekce',), 'onayla': (), 'geri_gonder': ('gerekce',),
         'cop': (), 'geri_al': (), 'arsiv': (), 'arsivden': (), 'acil': ('acil',), 'asamalar': ('asamalar',), 'asama': ('asama', 'bitti'), 'izleyenler': ('izleyenler',), 'donus_kapat': ()}


class Gorevler:
    def __init__(self, kapi, moduller): self.kapi, self.moduller = kapi, dict(moduller)

    # Okuma
    def _ben(self, v, ben):
        p = v.kisi(ben)
        if not p: raise Forbidden('Bu işlem için personel kaydı gerekli')
        return p
    def liste(self, ben, gorunum='acik'):
        if gorunum not in ('acik', 'biten', 'arsiv', 'cop'): raise Invalid('Geçersiz görünüm')
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); ayar = v.ayar(); r = v.gorevler(ben, p['unit_id'], ayar, gorunum, LISTE_SINIR + 1)
            return {'items': self._disa(v, ben, p, ayar, r[:LISTE_SINIR]), 'devami': len(r) > LISTE_SINIR, 'okunmamis': self._okunmamis(v, ben, ayar)}
    def ozet(self, ben):
        with self.kapi.islem() as c: v = Veri(c); p = self._ben(v, ben); return {'items': v.ozet(ben, p['unit_id'], v.ayar(), today())}
    def _okunmamis(self, v, ben, ayar): v.bildirim_turet(ben, today()); return v.okunmamis(ben, today(), ayar['kapali_bildirim'])
    def tek(self, ben, ident):
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); ayar = v.ayar(); return self._disa(v, ben, p, ayar, [self._bul(v, ben, p, ayar, uuid(ident))])[0]
    def secenekler(self, ben):
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); tercih = v.tercih(ben)
            if tercih is None: v.ilk_gruplar(ben, K.ILK_GRUPLAR)
            ayar = v.ayar(); ekipler = [e for e in v.ekipler() if e['aktif']]; uyeler = v.ekip_uyeleri([e['id'] for e in ekipler]); benim = {u['ekip'] for u in uyeler if u['kisi'] == ben}
            return {'ben': anahtar(ben), 'kisiler': [{'key': anahtar(r['subject']), 'ad': r['ad'], 'unvan': r['unvan'] or '', 'birim': r['unit_id'], 'birim_ad': r['birim'] or ''} for r in v.personel()],
                    'birimler': v.birimler(), 'moduller': [{'id': k, 'ad': a} for k, a in self.moduller.items()],
                    'ekipler': [{'id': e['id'], 'ad': e['ad'], 'birim': e['birim'], 'uyeler': [{'key': anahtar(u['kisi']), 'rol': u['rol']} for u in uyeler if u['ekip'] == e['id'] and e['id'] in benim]} for e in ekipler],
                    'hedefler': [{'id': x['id'], 'ad': x['ad']} for x in v.hedefler(ben, p['unit_id'], ayar)], 'gruplar': v.gruplar(ben), 'tercih': tercih or {}, 'sablonlar': self._sablonlar(v), 'renkler': {'moduller': ayar['modul_renk'], 'yuzde': ayar['yuzde_renk']}, 'ayar': {k: ayar[k] for k in ('ekip_amir', 'kabul', 'kritik_onay', 'tam_onay', 'son_tarih', 'bitti_oto', 'gorunurluk_kapsam')}}
    def gecmis(self, ben, ident):
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); ayar = v.ayar(); g = self._bul(v, ben, p, ayar, uuid(ident)); satir = v.gecmis(g['id'])
            if not v.ilgili(ben, g['id']): satir = K.acik_gecmis(satir)  # özel dönemin kayıtlarını, görev sonradan çalışmaya açılsa da yalnız ilgililer görür
            deger = lambda alan: {x for s in satir if isinstance(s['degisen'].get(alan), list) for x in s['degisen'][alan] if x}
            adlar = v.adlar({s['kim'] for s in satir if s['kim']} | deger('assignee') | deger('atayan') | {k for s in satir for l in s['degisen'].get('izleyenler', ()) for k in l}); birim = v.birim_adlari(deger('birim') | deger('kaynak')); ekip = v.ekip_adlari(deger('ekip')); hedef = v.hedef_adlari(ben, p['unit_id'], ayar, deger('hedef'))
            sozluk = {'assignee': adlar, 'atayan': adlar, 'birim': birim, 'kaynak': birim, 'ekip': ekip, 'hedef': hedef}
            def degisen(d):  # kişi kimliği tarayıcıya verilmez; ayrılan kişi ya da kapanan kayıt "Kayıt yok" görünür
                return {k: [[adlar.get(y, 'Kayıt yok') for y in l] for l in x] if k == 'izleyenler' else [None if y is None else sozluk[k].get(y, 'Görme yetkiniz olmayan bir hedef' if k == 'hedef' else 'Kayıt yok') for y in x] if k in sozluk else True if k == 'once_bitmeli' else x for k, x in d.items()}
            return {'items': [{'id': s['id'], 'kim': adlar.get(s['kim'], 'Kayıt yok') if s['kim'] else 'AIDEXA', 'olay': s['olay'], 'degisen': degisen(s['degisen']), 'aciklama': s['aciklama'], 'at': s['at']} for s in satir]}
    def _bul(self, v, ben, p, ayar, ident, kilit=False):
        g = v.gorev(ben, p['unit_id'], ayar, ident, kilit)
        if not g: raise Missing('Görev bulunamadı')
        return self._yetki(v, ben, ayar, g)
    def _onaylayanlar(self, v, g):
        """Tamamlama onayı verenin; kaydı kalmamış ya da ayrılmışsa sorumlunun ekip amirlerinin."""
        return [g['atayan']] if g['atayan'] and v.kisi(g['atayan']) else v.amirleri(g['assignee'])
    def _yetki(self, v, ben, ayar, g):
        if g['amir_onay'] == 'bekliyor' and not v.amirleri(g['assignee']): g['amir_onay'] = ''  # ekip kapandıysa ya da amir ayrıldıysa görev kilitli kalmaz
        g['onaylayan'] = g['status'] == 'review' and ben in self._onaylayanlar(v, g); g['yapabilir'] = K.yapabilir(ben, g, ayar); return g
    def _disa(self, v, ben, p, ayar, satirlar):
        idler = [g['id'] for g in satirlar]; asama, izleyen = {}, {}
        for a in v.asamalar(idler): asama.setdefault(a['gorev'], []).append(a)
        for i in v.izleyenler(idler): izleyen.setdefault(i['gorev'], []).append(i['kisi'])
        once = v.gorunen_basliklar(ben, p['unit_id'], ayar, {g['once_bitmeli'] for g in satirlar if g['once_bitmeli']})
        adlar = v.adlar({k for g in satirlar for k in (g['assignee'], g['atayan'], g['creator'], g['donus_kim']) if k} | {k for l in izleyen.values() for k in l} | {k for l in asama.values() for a in l for k in (a['sorumlu'], a['bitiren']) if k})
        kisi = lambda s: {'key': anahtar(s), 'ad': adlar.get(s, '')} if s else None; out = []; now = today()
        for g in satirlar:
            if 'yapabilir' not in g: self._yetki(v, ben, ayar, g)
            a = asama.get(g['id'], []); sira = next((x for x in a if not x['bitti_at']), None); o = once.get(g['once_bitmeli'])
            out.append({'id': g['id'], 'version': g['version'], **{k: g[s] for k, s in SUTUN.items() if k not in ('once', 'saat', 'bitis', 'hedef')}, 'hedef': {'id': g['hedef'], 'ad': g['hedef_ad']} if g['hedef_ad'] else None, 'saat': g['saat'] and g['saat'].strftime('%H:%M'), 'bitis': g['bitis_saati'] and g['bitis_saati'].strftime('%H:%M'),
                        'durum': g['status'], 'acil': g['acil_is'], 'arsivde': g['arsiv'], 'not': g['note'], 'kalan': (g['due'] - now).days if g['due'] else None, 'sorumlu': kisi(g['assignee']), 'veren': kisi(g['atayan']), 'benim': g['assignee'] == ben, 'amirim': bool(g['amirim']),
                        'kabul': g['kabul'], 'amir_onay': g['amir_onay'], 'disaridan': g['disaridan'], 'donus': {'tur': g['donus'], 'kim': kisi(g['donus_kim']), 'gerekce': g['donus_gerekce']} if g['donus'] else None,
                        'once': {'id': o['id'], 'baslik': o['title'], 'bitti': o['status'] == 'done'} if o else {'id': None, 'baslik': 'Görme yetkiniz olmayan bir görev', 'bitti': None} if g['once_bitmeli'] else None,
                        'asamalar': [{'id': x['id'], 'ad': x['ad'], 'sorumlu': kisi(x['sorumlu']), 'bitti': bool(x['bitti_at']), 'bitti_at': x['bitti_at'], 'bitiren': kisi(x['bitiren'])} for x in a],
                        'sira_bende': bool(sira and (sira['sorumlu'] or g['assignee']) == ben), 'izleyenler': [kisi(k) for k in izleyen.get(g['id'], [])],
                        'kisisel': {'sabit': bool(g['sabit']), 'bugun': g['bugun_gunu'] == now, 'plan': g['plan'] or '', 'grup': g['grup'], 'hatirlatici': g['hatirlatici'] and g['hatirlatici'].astimezone(TZ).strftime('%Y-%m-%dT%H:%M')},
                        'ise_baslatma': g['bagli'], 'olusturma': g['created_at'], 'degisme': g['updated_at'], 'tamamlanma': g['tamamlandi_at'], 'yapabilir': sorted(g['yapabilir'])})
        return out

    # Yazma
    def _coz(self, v, anahtarlar, hata='Seçilen personel bulunamadı'):
        s = v.cozumle(set(anahtarlar))
        if len(s) != len(set(anahtarlar)): raise Missing(hata)
        return s
    def _bildir(self, v, ayar, kimlere, gorev, tur, olay, kim, etkinlik=None, son=None):
        if tur in ayar['kapali_bildirim']: return
        for k in dict.fromkeys(kimlere):
            if k and k != kim: self.kapi.bildir(v, k, gorev, tur, olay, kim, etkinlik, son)
    def _iliski_denetle(self, v, ben, p, ayar, d, ident):
        for k, ad in (('birim', 'Birimi'), ('kaynak', 'Kaynağı')):
            if d.get(k) and not v.birim_var(d[k]): raise Invalid(ad + ' listeden seçin')
        if d.get('once') and (d['once'] == ident or not v.gorunen_basliklar(ben, p['unit_id'], ayar, [d['once']])): raise Invalid('Önce bitmesi gereken görevi listeden seçin')
        if d.get('hedef') and not v.hedef(ben, p['unit_id'], ayar, d['hedef']): raise Invalid('Hedefi listeden seçin')
    def _atama(self, v, ayar, veren, sorumlu, oncelik):
        a, b = v.kisi(veren), v.kisi(sorumlu); return K.atama(ayar, veren, a and a['unit_id'], sorumlu, b and b['unit_id'], oncelik, bool(v.amirleri(sorumlu)))
    def _atama_bildir(self, v, ayar, gorev, sorumlu, durum, ben):
        self._bildir(v, ayar, [sorumlu], gorev, 'atama', 'kabul_bekliyor' if durum['kabul'] else 'atandi', ben)
        if durum['amir_onay'] == 'bekliyor': self._bildir(v, ayar, v.amirleri(sorumlu), gorev, 'onay', 'amir_onayi_bekliyor', ben)
    def olustur(self, ben, ident, d):
        ident = uuid(ident)
        with self.kapi.islem() as c:
            self.kapi.kisiyi_kilitle(c, ben); v = Veri(c); p = self._ben(v, ben); ayar = v.ayar(); x, kime, acil, izleyen, asama, notu = K.yeni(d, self.moduller, today(), ayar)
            s = self._coz(v, [k for k in (kime, *izleyen, *(a[2] for a in asama)) if k]); sorumlu = s[kime] if kime else ben
            self._iliski_denetle(v, ben, p, ayar, x, ident)
            if x['ekip']: K.ekip_denetle(ayar, ben, sorumlu, v.ekip_rolleri(x['ekip']))
            if v.acik_verdigi(ben) >= ACIK_SINIR: raise Conflict('Çok sayıda açık göreviniz var; önce birkaçını tamamlayın')
            durum, n2 = self._atama(v, ayar, ben, sorumlu, x['oncelik'])
            self.kapi.kimlik(c, ben, 'olusturuldu', '. '.join(filter(None, (notu, n2))))
            v.ekle(ident, ben, {'assignee': sorumlu, 'acil_is': acil, **{SUTUN[k]: y for k, y in x.items()}, **durum})
            v.asamalari_yaz(ident, [(None, ad, s[k] if k else None) for _, ad, k in asama]); v.izleyenleri_yaz(ident, [s[k] for k in izleyen])
            v.ilk_gruba(ident, sorumlu); self._atama_bildir(v, ayar, ident, sorumlu, durum, ben); self.kapi.iz(c, ben, sorumlu, 'olustur'); self._otomasyon(c, v, ben, ayar, ident, 'olustur')
            return {'id': ident, 'version': v.gorev(ben, p['unit_id'], ayar, ident)['version']}
    def islem(self, ben, ident, d):
        ad = d.get('islem') if isinstance(d, dict) else None
        if not isinstance(ad, str) or ad not in ISLEM: raise Invalid('Geçersiz işlem')
        shape(d, ('version', 'islem', *ISLEM[ad]), ('not',) if ad == 'durum' else ()); surum = version(d['version']); ident = uuid(ident)
        with self.kapi.islem() as c:
            self.kapi.kisiyi_kilitle(c, ben); bag = self.kapi.bag_kilitle(c, ident); v = Veri(c); p = self._ben(v, ben); ayar = v.ayar(); g = self._bul(v, ben, p, ayar, ident, kilit=True)
            if g['version'] != surum: raise Conflict(DEGISTI)
            # Aşamayı, düzenleme yetkisi olmasa da aşamanın kendi sorumlusu bitirir.
            asamam = ad == 'asama' and not K.bekliyor(g) and not g['arsiv'] and g['status'] != 'cancelled' and any(str(a['id']) == str(d['asama']) and a['sorumlu'] == ben for a in v.asamalar([ident]))
            if ad not in g['yapabilir'] and not asamam: raise self._neden(ad, g)
            self.kapi.kimlik(c, ben, ad); alan = getattr(self, '_' + ad)(c, v, ben, p, ayar, g, d) or {}; yeni = v.yaz(ident, alan); self.kapi.kimlik(c, ben)
            tekrar = None
            if g['status'] != alan.get('status', g['status']):
                if ayar['bitti_oto'] and 'done' in (g['status'], alan['status']): v.bitti_grubu(ident, g['assignee'], alan['status'] == 'done')
                self.kapi.bag_degisti(c, ben, bag, alan['status'])
                if alan['status'] == 'done' and ad in ('durum', 'onayla'): tekrar = self._tekrar(c, v, ben, ayar, {**g, **alan})
                if ad in ('durum', 'onayla', 'geri_gonder'): self._otomasyon(c, v, ben, ayar, ident, 'durum', alan['status'])
            self.kapi.iz(c, ben, g['assignee'], ad); son = v.gorev(ben, p['unit_id'], ayar, ident)
            # Devredilen görev artık görünmüyorsa yalnız sonuç döner.
            sonuc = self._disa(v, ben, p, ayar, [son])[0] if son else {'id': ident, 'version': yeni, 'gorunmuyor': True}
            if tekrar and (t := v.gorev(ben, p['unit_id'], ayar, tekrar)): sonuc['tekrar'] = self._disa(v, ben, p, ayar, [t])[0]
            return sonuc
    # Otomasyon: yalnız ekrandan yapılan durum değişikliği ve görev oluşturma tetikler; kuralın yaptığı değişiklik başka kuralı çalıştırmaz.
    def _otomasyon(self, c, v, ben, ayar, ident, tetik, durum=None):
        """Kural, kuranın kendi yetkisiyle çalışır: görevi göremiyor ya da değiştiremiyorsa atlanır; kullanıcının işlemi bundan etkilenmez."""
        for k in v.calisacaklar(tetik, durum, K.OTO_CALISMA_SINIR):
            g = v.gorev(k['kuran'], k['kuran_birim'], ayar, ident)
            if not g: continue
            self._yetki(v, k['kuran'], ayar, g); islem = k['dogru'] if K.kosul_tutar(k, g) else k['yanlis']
            # Dönen yazı görevin geçmişine düşer; görevin kendi satırını değiştiren işlem geçmişini kendisi yazar.
            notu = islem and getattr(self, '_oto_' + islem)(c, v, ben, ayar, g, k)
            if notu: v.olay(ident, None, 'otomasyon', K.oto_not(k, notu))
        self.kapi.kimlik(c, ben)
    def _oto_haber(self, v, ben, ayar, g, k, kimlere):
        """İşlemi yapana ayrıca haber gitmez. Dönüş: bildirilenler."""
        l = [x for x in kimlere if x != ben and v.kisi(x)] if 'otomasyon' not in ayar['kapali_bildirim'] else []
        self._bildir(v, ayar, l, g['id'], 'otomasyon', 'oto_' + (k['durum'] or 'yeni'), ben); return l
    def _oto_bildir(self, c, v, ben, ayar, g, k):
        l = self._oto_haber(v, ben, ayar, g, k, [g['assignee']]); return l and v.adlar(l)[l[0]] + ' bilgilendirildi'
    def _oto_izleyen(self, c, v, ben, ayar, g, k):
        l = self._oto_haber(v, ben, ayar, g, k, [i['kisi'] for i in v.izleyenler([g['id']])]); return l and f'izleyenler bilgilendirildi ({len(l)} kişi)'
    def _oto_yaz(self, c, v, g, k, alan, notu): self.kapi.kimlik(c, '', 'otomasyon', K.oto_not(k, notu)); v.yaz(g['id'], alan)
    def _oto_kritik(self, c, v, ben, ayar, g, k):
        if 'duzenle' in g['yapabilir'] and g['priority'] != 'critical': self._oto_yaz(c, v, g, k, self._duzenle(c, v, k['kuran'], None, ayar, g, {'alanlar': {'oncelik': 'critical'}}), 'öncelik Kritik yapıldı')
    def _oto_acil(self, c, v, ben, ayar, g, k):
        if 'acil' in g['yapabilir'] and not g['acil_is']: self._oto_yaz(c, v, g, k, {'acil_is': True}, "Acil İşler'e eklendi")
    def _oto_bugun(self, c, v, ben, ayar, g, k):
        if 'duzenle' not in g['yapabilir'] or v.bugun_mu(g['id'], g['assignee'], today()): return ''
        v.kisisel_yaz(g['id'], g['assignee'], {'bugun': today()}); return 'sorumlunun Bugün listesine eklendi'
    def _oto_takip(self, c, v, ben, ayar, g, k):
        """Takip görevini, işlemi yapan kişi adına aynı sorumluya açar; atama kuralları aynen geçerlidir. Takip görevinden yeni takip doğmaz."""
        if 'duzenle' not in g['yapabilir'] or g['otomasyon'] or v.takibi_var(k['id'], g['id']) or not v.kisi(g['assignee']) or v.acik_verdigi(ben) >= ACIK_SINIR: return ''
        durum, notu = self._atama(v, ayar, ben, g['assignee'], 'normal'); yeni = uuid4(); self.kapi.kimlik(c, '', 'olusturuldu', '. '.join(filter(None, ('Otomasyon açtı', notu))))
        v.ekle(yeni, ben, {'title': ('Takip: ' + g['title'])[:160], 'assignee': g['assignee'], 'birim': g['birim'], 'modul': g['modul'], 'gorunurluk': g['gorunurluk'], 'due': today() + timedelta(days=1), 'otomasyon': k['id'], 'otomasyon_kaynagi': g['id'], **durum})
        v.ilk_gruba(yeni, g['assignee']); self._atama_bildir(v, ayar, yeni, g['assignee'], durum, ben); return 'takip görevi oluşturuldu'
    def _tekrar(self, c, v, ben, ayar, g):
        """Yinelenen görev tamamlanınca sıradaki kopyası başlatılmamış olarak açılır. Kabul ve amir onayı seri boyunca geçerlidir; hatırlatıcı ve tamamlama notu taşınmaz."""
        if not g['yineleme'] or not g['due'] or g['bagli'] or v.tekrari_var(g['id']): return None
        if not v.kisi(g['assignee']): return self._tekrar_yok(v, ayar, g)
        gun = g['yineleme_gun'] or g['due'].day
        try: son = K.sonraki(g['yineleme'], g['due'], today(), gun)
        except (OverflowError, ValueError): return None  # takvimin son yılı
        yeni = uuid4(); self.kapi.kimlik(c, ben, 'olusturuldu', 'Yinelenen görevin sıradaki kopyası')
        v.ekle(yeni, g['creator'], {**{s: g[s] for s in SUTUN.values()}, **{k: g[k] for k in ('assignee', 'atayan', 'acil_is', 'kabul', 'amir_onay', 'disaridan')}, 'due': son, 'baslangic': g['baslangic'] and son - (g['due'] - g['baslangic']), 'yineleme_gun': gun, 'tekrar_kaynagi': g['id']})
        v.asamalari_yaz(yeni, [(None, a['ad'], a['sorumlu']) for a in v.asamalar([g['id']])]); v.izleyenleri_yaz(yeni, [i['kisi'] for i in v.izleyenler([g['id']])]); v.ilk_gruba(yeni, g['assignee']); v.onceki_verenler_yaz(yeni, v.onceki_verenler(g['id']))
        for x in v.dosyalar(g['id']): self._dosya_tasi(c, v, ben, g['id'], yeni, x['id'])
        self.kapi.iz(c, ben, g['assignee'], 'tekrar'); return yeni
    def _tekrar_yok(self, v, ayar, g):
        """Sorumlu ayrıldıysa kopya açılmaz: geçmişe yazılır ve bir kez görevi verene (o da ayrıldıysa sorumlunun ekip amirlerine) bildirilir. Veren görevi kendisi tamamlasa da haberi alır."""
        if v.olay_var(g['id'], 'tekrar_acilamadi'): return
        v.olay(g['id'], None, 'tekrar_acilamadi'); self._bildir(v, ayar, self._onaylayanlar(v, g), g['id'], 'onay', 'tekrar_acilamadi', None)
    def _dosya_tasi(self, c, v, ben, gorev, yeni, i):
        x, n = v.dosya(gorev, i), uuid4(); alan = {'id': n, 'gorev': yeni, 'ekleyen': x['ekleyen'], 'baglanti': x['baglanti'], 'bicim': x['bicim'], 'boyut': x['boyut']}
        try:
            for k, no, ad in () if x['baglanti'] else (('veri', 'anahtar_no', 'veri:'), ('ad', 'ad_anahtar_no', 'ad:')): alan[no], alan[k] = self.kapi.sifrele(c, ad + str(n), self.kapi.ac(x[no], x[k], ad + str(i)))
        except self.kapi.Kapali: return v.olay(yeni, ben, 'dosya_kopyalanamadi')
        v.dosya_ekle(alan)
    def _neden(self, ad, g):
        if g['status'] == 'cancelled' or g['arsiv']: return Conflict('Görev çöp kutusunda ya da arşivde; önce geri alın.')
        if ad in ('durum', 'asama') and K.bekliyor(g): return Conflict(BEKLIYOR)
        if (ad in ('kabul', 'kabul_ret') and g['kabul'] != 'bekliyor') or (ad in ('amir_onay', 'amir_ret') and g['amir_onay'] != 'bekliyor') or (ad in ('onayla', 'geri_gonder') and g['status'] != 'review'): return Conflict('Bu görevde bekleyen onay yok.')
        if g['bagli']: return Forbidden('Bu görev İşe Başlatma planına bağlı; değişiklik plan ekranından yapılır.')
        if ad == 'kabul' or ad == 'kabul_ret': return Forbidden('Görevi yalnız sorumlusu kabul edebilir ya da geri çevirebilir.')
        if ad == 'amir_onay' or ad == 'amir_ret': return Forbidden('Bu onayı yalnız sorumlunun ekip amiri verebilir.')
        if ad == 'onayla' or ad == 'geri_gonder': return Forbidden('Tamamlama onayını yalnız görevi veren verebilir.')
        return Forbidden('Bu görevde bu işlemi yapma yetkiniz yok.')
    def _gerekce(self, d):
        if not isinstance(d['gerekce'], str) or not d['gerekce'].strip(): raise Invalid('Gerekçeyi yazın')
        return text(d['gerekce'], 500)
    def _durum(self, c, v, ben, p, ayar, g, d):
        yeni = K.secim(d['durum'], K.SECILEN_DURUM, 'Durumu seçin'); s = g['status']; notu = text(d['not'], 500) if d.get('not') else None
        if notu is not None and yeni != 'done': raise Invalid('Not yalnız görevi tamamlarken yazılır')
        if yeni == s or (yeni == 'done' and s == 'review'): raise Conflict('Görev zaten bu durumda')
        if g['bagli'] and (yeni == 'blocked' or (yeni == 'new') or (s == 'done' and yeni != 'doing')): raise Invalid('İşe Başlatma görevi yalnız başlatılır, tamamlanır ya da yeniden açılır')
        if yeni == 'done' and ayar['tam_onay'] and ben == g['atayan'] != g['assignee'] and any(x['veren'] != ben for x in v.onceki_verenler(g['id'])):
            raise Conflict('Bu görevi size veren başkası var. Görevi alan kişi tamamlasın, siz onaylayın; ya da görevi geri alıp kendiniz tamamlayın.')
        if yeni == 'blocked': self._bildir(v, ayar, [g['assignee'], g['atayan']], g['id'], 'takili', 'takildi', ben)
        if yeni != 'done': return {'status': yeni, **(self._kritik(v, ayar, g, ben) if s in ('done', 'review') else {})}
        alan = {'status': 'done', **({'note': notu} if notu else {})}; onay = self._onaylayanlar(v, g)
        if not g['bagli'] and K.onay_gerekir(ayar, ben, g['atayan'], g['assignee'], onay):
            self.kapi.kimlik(c, ben, 'onaya_gonderildi'); self._bildir(v, ayar, onay, g['id'], 'onay', 'tamamlama_onayi_bekliyor', ben); return {**alan, 'status': 'review', 'donus': '', 'donus_kim': None, 'donus_gerekce': ''}
        if ayar['tam_onay'] and not onay and g['atayan'] != g['assignee'] and not g['bagli']: self.kapi.kimlik(c, ben, 'durum', 'Görevi veren ve ekip amiri olmadığı için tamamlama onayı uygulanmadı')
        self._bildir(v, ayar, [g['atayan']], g['id'], 'onay', 'tamamlandi', ben); return {**alan, 'donus': '', 'donus_kim': None, 'donus_gerekce': ''}
    def _onayla(self, c, v, ben, p, ayar, g, d):
        self._bildir(v, ayar, [g['assignee']], g['id'], 'onay', 'tamamlama_onaylandi', ben); return {'status': 'done'}
    def _geri_gonder(self, c, v, ben, p, ayar, g, d):
        r = self._gerekce(d); self.kapi.kimlik(c, ben, 'geri_gonder', r); self._bildir(v, ayar, [g['assignee']], g['id'], 'onay', 'geri_gonderildi', ben)
        return {**self._kritik(v, ayar, g, ben), 'status': 'doing', 'donus': 'tamamlama', 'donus_kim': ben, 'donus_gerekce': r}
    def _kabul(self, c, v, ben, p, ayar, g, d):
        self._bildir(v, ayar, [g['atayan']], g['id'], 'onay', 'kabul_edildi', ben); return {'kabul': 'kabul'}
    def _amir_onay(self, c, v, ben, p, ayar, g, d):
        self._bildir(v, ayar, [g['assignee'], g['atayan']], g['id'], 'onay', 'amir_onayladi', ben); return {'amir_onay': 'onay'}
    def _geri_don(self, c, v, ben, ayar, g, d, tur):
        r = self._gerekce(d)
        if not g['atayan'] or not v.kisi(g['atayan']): raise Conflict('Görevi veren kişinin kaydı etkin değil; görev geri dönemez. Ekip amirinizden görevi yeniden vermesini isteyin.')
        self.kapi.kimlik(c, ben, 'kabul_ret' if tur == 'kabul' else 'amir_ret', r); self._bildir(v, ayar, [g['atayan'], g['assignee']], g['id'], 'onay', 'geri_cevrildi' if tur == 'kabul' else 'amir_onaylamadi', ben)
        return {**self._devir(v, ayar, g, ben, g['atayan'], True)[0], 'assignee': g['atayan'], 'status': 'new' if g['status'] == 'review' else g['status'], 'donus': tur, 'donus_kim': ben, 'donus_gerekce': r}
    def _kabul_ret(self, c, v, ben, p, ayar, g, d): return self._geri_don(c, v, ben, ayar, g, d, 'kabul')
    def _amir_ret(self, c, v, ben, p, ayar, g, d): return self._geri_don(c, v, ben, ayar, g, d, 'amir')
    def _ata(self, c, v, ben, p, ayar, g, d):
        k = K.kisi_anahtari(d['kime'], 'Görevin verileceği kişiyi seçin'); yeni = self._coz(v, [k])[k]
        if yeni == g['assignee']: raise Conflict('Görev zaten bu kişide')
        if g['status'] in ('done', 'review'): raise Conflict('Tamamlanan ya da onay bekleyen görev başkasına verilemez; önce yeniden açın.')
        if not g['due'] and K.son_tarih_zorunlu(ayar, yeni == ben): raise Invalid('Görevi vermeden önce son tarihi seçin')
        if g['ekip']: K.ekip_denetle(ayar, ben, yeni, v.ekip_rolleri(g['ekip']))
        durum, notu = self._devir(v, ayar, g, ben, yeni); self.kapi.kimlik(c, ben, 'ata', notu); v.ilk_gruba(g['id'], yeni); self._atama_bildir(v, ayar, g['id'], yeni, durum, ben)
        return {'assignee': yeni, **durum, 'donus': '', 'donus_kim': None, 'donus_gerekce': ''}
    def _devir(self, v, ayar, g, ben, yeni, geri=False):
        """Görev el değiştirirken veren, kabul ve amir onayı; önceki verenler kaydını da yazar. Dönüş: (alanlar, geçmiş notu).

        Başka birime verilen görevin vereni, veren kişidir. Görev daha önce geçtiği birine dönünce o günkü veren geri gelir: kimse başkasının verdiği işi dolaştırıp kendi onaylayamaz."""
        l = [*v.onceki_verenler(g['id']), {'veren': g['atayan'], 'sorumlu': g['assignee'], 'kabul': g['kabul'], 'amir_onay': g['amir_onay'], 'disaridan': g['disaridan']}]
        birim = lambda k: (p := v.kisi(k)) and p['unit_id']; notu = ''; donen = True
        if (n := next((i for i, x in enumerate(l) if x['sorumlu'] == yeni), None)) is not None: x = l[n]; l = l[:n]; d = {'atayan': x['veren'], **{k: x[k] for k in ('kabul', 'amir_onay', 'disaridan')}}; d['amir_onay'] = g['amir_onay'] if g['amir_onay'] and x['veren'] == g['atayan'] else d['amir_onay']  # aynı verenin işi: bu arada verilen onay geçerli
        elif (n := next((i for i, x in enumerate(l) if x['veren'] == yeni), None)) is not None:  # görevi vermiş ama hiç üstlenmemiş kişi: ona da veren biri varsa o, yoksa görev kendisinindir
            l = l[:n]; veren = l[-1]['veren'] if l else yeni; d = {'atayan': veren, 'kabul': '', 'amir_onay': '', 'disaridan': veren != yeni and K.disaridan(birim(veren), birim(yeni))}
        else:
            donen = False; d, notu = self._atama(v, ayar, ben, yeni, g['priority'])
            if d['disaridan']: d['atayan'] = ben
            else:  # birim içinde devir: dışarıdan gelmiş görevin amir onayı korunur, bekleyen kabul yeni kişiden istenir; üstlenen kişi kabul etmiş sayılır
                if not g['atayan'] and yeni != ben: d['atayan'] = ben
                if g['disaridan']:
                    if g['amir_onay'] == 'bekliyor' and not v.amirleri(yeni) and not (g['amirim'] and yeni == ben): raise Conflict('Bu görevde amir onayı bekleniyor. Ekip amiri olmayan birine vermeden önce onayın tamamlanmasını bekleyin.')
                    d.update(disaridan=True, amir_onay=g['amir_onay'], kabul='' if g['kabul'] != 'bekliyor' else 'kabul' if yeni == ben else 'bekliyor')
        if donen and not geri: d.update(self._kritik(v, ayar, {**g, **d, 'assignee': yeni}, ben, False))
        v.onceki_verenler_yaz(g['id'], l); return d, notu
    def _kritik(self, v, ayar, g, ben, haber=True):
        """Başka birimden gelmiş Kritik görevde amir onayı hiç istenmemişse ister (öncelik görev bitmişken yükseltilmiş ya da görev geri dönmüş olabilir)."""
        if not (g['priority'] == 'critical' and g['disaridan'] and g['amir_onay'] == '' and ayar['kritik_onay'] and not g['bagli'] and (a := v.amirleri(g['assignee']))): return {}
        if haber: self._bildir(v, ayar, a, g['id'], 'onay', 'amir_onayi_bekliyor', ben)
        return {'amir_onay': 'bekliyor'}
    def _duzenle(self, c, v, ben, p, ayar, g, d):
        shape(d['alanlar'], (), K.ALANLAR); x = K.alanlar(d['alanlar'], self.moduller)
        if not x: raise Invalid('Değişen alan yok')
        eski = {k: g[SUTUN[k]] for k in ('son', 'baslangic')} | {k: g[SUTUN[k]] and g[SUTUN[k]].strftime('%H:%M') for k in ('saat', 'bitis')}; son = 'son' in x and x['son'] != eski['son']
        if son and x['son'] is None and K.son_tarih_zorunlu(ayar, g['assignee'] == g['atayan']): raise Invalid('Son tarih zorunlu; kaldırılamaz')
        K.sira_denetle({**eski, **{k: x[k] for k in eski if k in x}}, today(), son); self._iliski_denetle(v, ben, p, ayar, {k: y for k, y in x.items() if k in ('birim', 'kaynak', 'once', 'hedef') and y != g[SUTUN[k]]}, g['id'])
        if x.get('ekip') and x['ekip'] != g['ekip']: K.ekip_denetle(ayar, ben, g['assignee'], v.ekip_rolleri(x['ekip']))
        if 'gorunurluk' in x and x['gorunurluk'] != g['gorunurluk'] and ben not in (g['assignee'], g['atayan'], g['creator']): raise Forbidden('Görünürlüğü yalnız sorumlu ve görevi veren değiştirebilir.')
        alan = {SUTUN[k]: y for k, y in x.items()}
        if son or ('yineleme' in x and x['yineleme'] != g['yineleme']): alan['yineleme_gun'] = None  # asıl gün yeni son tarihten sayılır
        # Kritik onayı, görev verildikten sonra öncelik yükseltilerek aşılamaz.
        if x.get('oncelik') == 'critical' != g['priority'] and g['disaridan'] and g['amir_onay'] == '' and ayar['kritik_onay'] and g['status'] not in ('done', 'review') and not g['amirim'] and (a := v.amirleri(g['assignee'])):
            alan['amir_onay'] = 'bekliyor'; self._bildir(v, ayar, a, g['id'], 'onay', 'amir_onayi_bekliyor', ben)
        return alan
    def _donus_kapat(self, c, v, ben, p, ayar, g, d): return {'donus': '', 'donus_kim': None, 'donus_gerekce': ''}
    def _acil(self, c, v, ben, p, ayar, g, d): return {'acil_is': boolean(d['acil'])}
    def _cop(self, c, v, ben, p, ayar, g, d): return {'status': 'cancelled'}
    def _geri_al(self, c, v, ben, p, ayar, g, d): return {'status': g['onceki_durum'] or 'new'}
    def _arsiv(self, c, v, ben, p, ayar, g, d): return {'arsiv': True}
    def _arsivden(self, c, v, ben, p, ayar, g, d): return {'arsiv': False}
    def _asamalar(self, c, v, ben, p, ayar, g, d):
        yeni = K.asamalar(d['asamalar']); eski = {a['id']: a for a in v.asamalar([g['id']])}
        if any(i and i not in eski for i, _, _ in yeni): raise Conflict(DEGISTI)
        s = self._coz(v, [k for i, _, k in yeni if k and not (i and eski[i]['sorumlu'] and anahtar(eski[i]['sorumlu']) == k)])
        for a in eski.values():  # ayrılmış aşama sorumlusu, dokunulmadıkça kalır
            if a['sorumlu']: s.setdefault(anahtar(a['sorumlu']), a['sorumlu'])
        v.asamalari_yaz(g['id'], [(i, ad, s[k] if k else None) for i, ad, k in yeni])
        v.olay(g['id'], ben, 'asamalar', degisen={'asamalar': [[a['ad'] for a in eski.values()], [ad for _, ad, _ in yeni]]})
    def _asama(self, c, v, ben, p, ayar, g, d):
        i = uuid(d['asama']); bitti = boolean(d['bitti']); a = v.asamalar([g['id']]); x = next((y for y in a if y['id'] == i), None)
        if not x: raise Missing('Aşama bulunamadı')
        if bool(x['bitti_at']) == bitti: raise Conflict('Aşama zaten bu durumda')
        if g['status'] in ('done', 'review'): raise Conflict('Tamamlanan görevin aşaması değiştirilemez; önce yeniden açın.')
        v.asama_bitir(i, ben, bitti); v.olay(g['id'], ben, 'asama_bitti' if bitti else 'asama_acildi', x['ad'])
        if bitti:
            sonra = next((y for y in a if not y['bitti_at'] and y['id'] != i), None)
            self._bildir(v, ayar, [(sonra['sorumlu'] or g['assignee']) if sonra else g['assignee']], g['id'], 'asama', 'sira_sizde' if sonra else 'asamalar_bitti', ben)
    def _izleyenler(self, c, v, ben, p, ayar, g, d):
        yeni = K.izleyenler(d['izleyenler']); eski = {i['kisi'] for i in v.izleyenler([g['id']])}; s = {anahtar(k): k for k in eski}; s.update(self._coz(v, [k for k in yeni if k not in s])); kisiler = {s[k] for k in yeni}
        v.izleyenleri_yaz(g['id'], sorted(kisiler))
        v.olay(g['id'], ben, 'izleyenler', degisen={'izleyenler': [sorted(eski), sorted(kisiler)]}); self._bildir(v, ayar, sorted(kisiler - eski), g['id'], 'atama', 'izleyen_eklendi', ben)

    # Toplu işlem: her görev ayrı işlenir; biri kurala takılırsa ötekiler etkilenmez
    def toplu(self, ben, d):
        ad, ek, kayitlar = K.toplu(d); tamam, kalan, hata = [], [], 0
        for i, surum in kayitlar:
            if hata == TOPLU_HATA: kalan.append({'id': i, 'neden': VERI_HATASI}); continue  # veritabanı yanıt vermiyorsa kalanlar için ayrı ayrı beklenmez
            try: tamam.append(self.kisisel(ben, i, ek) if ad == 'grup' else self.islem(ben, i, {'version': surum, 'islem': ad, **ek}))
            except (Conflict, Forbidden, Invalid, Missing) as e: kalan.append({'id': i, 'neden': str(e)})
            except VeriHatasi: hata += 1; kalan.append({'id': i, 'neden': VERI_HATASI})
        return {'items': tamam, 'kalan': kalan}

    # Dosyalar: görevi gören indirir, düzenleyebilen ekler ve listeden kaldırır; dosya silinmez
    def dosyalar(self, ben, ident):
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); g = self._bul(v, ben, p, v.ayar(), uuid(ident)); r = v.dosyalar(g['id']); adlar = v.adlar({x['ekleyen'] for x in r if x['ekleyen']})
            return {'kapali': self.kapi.dosya_kapali(), 'items': [{'id': x['id'], 'baglanti': x['baglanti'], 'ad': x['baglanti'] or self._dosya_ad(x), 'boyut': x['boyut'], 'bicim': x['bicim'], 'ekleyen': adlar.get(x['ekleyen'], ''), 'at': x['created_at']} for x in r]}
    def _dosya_ad(self, x):
        try: return self.kapi.ac(x['ad_anahtar_no'], x['ad'], 'ad:' + str(x['id'])).decode()
        except self.kapi.Kapali: return 'Adı okunamayan dosya'
    def _dosya_gorev(self, c, ben, ident):
        self.kapi.kisiyi_kilitle(c, ben); v = Veri(c); p = self._ben(v, ben); g = self._bul(v, ben, p, v.ayar(), uuid(ident), kilit=True)
        if 'duzenle' not in g['yapabilir']: raise self._neden('duzenle', g)
        return v, g
    def dosya_ekle(self, ben, ident, dosya, d):
        dosya = uuid(dosya)
        if isinstance(d, dict) and 'baglanti' in d: shape(d, ('baglanti',)); alan, icerik = {'baglanti': K.baglanti(d['baglanti'])}, None
        else: shape(d, ('ad', 'icerik')); bicim, icerik = self.kapi.dosya_oku(d['icerik']); ad = self.kapi.dosya_adi(d['ad'], bicim); alan = {'bicim': bicim, 'boyut': len(icerik)}
        with self.kapi.islem() as c:
            v, g = self._dosya_gorev(c, ben, ident)
            if len(v.dosyalar(g['id'])) >= K.DOSYA_SINIR: raise Conflict(f'Bir göreve en çok {K.DOSYA_SINIR} dosya eklenebilir')
            if v.dosya_toplam(g['id']) >= K.DOSYA_TOPLAM: raise Conflict(f'Bu göreve bugüne kadar {K.DOSYA_TOPLAM} dosya eklendi (kaldırılanlar dahil); yeni dosya için yeni bir görev açın.')
            if icerik is not None: (alan['anahtar_no'], alan['veri']), (alan['ad_anahtar_no'], alan['ad']) = self.kapi.sifrele(c, 'veri:' + str(dosya), icerik), self.kapi.sifrele(c, 'ad:' + str(dosya), ad.encode())
            if not v.dosya_ekle({'id': dosya, 'gorev': g['id'], 'ekleyen': ben, **alan}): raise Conflict('Bu dosya zaten eklendi')
            return self._dosya_bitir(c, v, ben, g, 'dosya_eklendi')
    def dosya_kaldir(self, ben, ident, dosya):
        with self.kapi.islem() as c:
            v, g = self._dosya_gorev(c, ben, ident); x = v.dosya(g['id'], uuid(dosya))
            if not x: raise Missing('Dosya bulunamadı')
            v.dosya_kaldir(x['id'], ben); return self._dosya_bitir(c, v, ben, g, 'dosya_kaldirildi')
    def _dosya_bitir(self, c, v, ben, g, olay): v.olay(g['id'], ben, olay); self.kapi.iz(c, ben, g['assignee'], olay); return {'id': g['id'], 'version': v.yaz(g['id'], {})}
    def dosya_indir(self, ben, ident, dosya):
        """(ad, biçim, içerik). Önce kayıt yazılır; yazılamazsa dosya verilmez."""
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); g = self._bul(v, ben, p, v.ayar(), uuid(ident)); x = v.dosya(g['id'], uuid(dosya))
            if not x or x['baglanti']: raise Missing('Dosya bulunamadı')
            self.kapi.iz(c, ben, g['assignee'], 'dosya_indir'); return self.kapi.ac(x['ad_anahtar_no'], x['ad'], 'ad:' + str(x['id'])).decode(), x['bicim'], self.kapi.ac(x['anahtar_no'], x['veri'], 'veri:' + str(x['id']))

    # Ekip görevleri: kişi yalnız üyesi olduğu açık ekipleri ve görebildiği görevlerin sayısını görür. Kişi başına iş yükü ekip amirine, öteki üyeye yalnız kendi satırı.
    def ekip_gorevleri(self, ben):
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); ayar = v.ayar(); now = today(); bas = now.replace(day=1); son = (bas + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            acik = [e for e in v.ekipler() if e['aktif']]; uyeler = {}
            for u in v.ekip_uyeleri([e['id'] for e in acik]): uyeler.setdefault(u['ekip'], []).append(u)
            benim = [e for e in acik if any(u['kisi'] == ben for u in uyeler.get(e['id'], ()))]; kisiler = {ben} | {u['kisi'] for e in benim for u in uyeler[e['id']]}
            s = v.ekip_sayilari(ben, p['unit_id'], ayar, now, kisiler, bas, son); adlar = v.adlar(kisiler); al = lambda k, l: {a: s[k][a] if k in s else 0 for a in l}
            say = lambda k: al(k, ('acik', 'baslamadi', 'suruyor', 'tamam', 'gecikmis')); yuk = lambda k: al(k, ('atanan', 'biten', 'donem_acik', 'gecikmis', 'zamaninda')); out = []
            for e in benim:
                l = sorted(uyeler[e['id']], key=lambda u: (adlar[u['kisi']], u['kisi'])); amir = any(u['kisi'] == ben and u['rol'] == 'sahip' for u in l)
                out.append({'id': e['id'], 'ad': e['ad'], 'birim': e['birim'], 'amir': amir, 'uyeler': [{'key': anahtar(u['kisi']), 'ad': adlar[u['kisi']], 'rol': u['rol'], 'sayi': say(u['kisi']), 'yuk': yuk(u['kisi']) if amir or u['kisi'] == ben else None} for u in l]})
            return {'ben': say(ben), 'bas': bas, 'ekipler': out}

    # Raporlar: süre ve oranlar silinmeyen geçmişten, yalnız kişinin görebildiği görevlerden hesaplanır. Kişi satırları ekip amirine ekibi, ötekilere yalnız kendisi. Odak ve alışkanlık rapora girmez.
    def rapor(self, ben, bas, son, kutu='', kisi=''):
        bas, son = R.aralik(K.day(bas), K.day(son)); sec = None
        if kutu:
            b, _, m = kutu.partition('/'); sec = (uuid(b) if b else None, text(m, 60, False))
        if kisi: K.kisi_anahtari(kisi)
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); ayar = v.ayar(); ekibim = v.ekibim(ben); adlar = v.adlar({ben} | ekibim); kimler = [ben, *sorted(ekibim - {ben}, key=lambda k: (adlar[k], k))]; secili = None
            if kisi and not (secili := next((k for k in kimler if anahtar(k) == kisi), None)): raise Forbidden('Bu kişinin raporunu yalnız ekip amiri görebilir.')
            g, gecmis = v.rapor(ben, p['unit_id'], ayar, RAPOR_SINIR + 1, sec, secili); l = R.hazirla(g[:RAPOR_SINIR], gecmis, today()); o = R.onceki(bas, son); gec = [x for x in l if x['gecikme']]
            bek, biten = R.onaylar(l, bas, son, simdi()); liste = R.faaliyet(l, bas, son); goster = {x['g']['id'] for x in liste[:LISTE_SINIR]}; satir = [x for x in l if x['g']['id'] in goster or x['gecikme']]
            amirler = {k: v.amirleri(k) for k in {b['x']['g']['assignee'] for b in bek if b['adim'] == 'amir'}}; onaylayan = {b['x']['g']['id']: self._onaylayanlar(v, b['x']['g']) for b in bek if b['adim'] == 'tamamlama'}
            kimde = lambda b: {'kabul': lambda t: [t['assignee']], 'amir': lambda t: amirler[t['assignee']], 'tamamlama': lambda t: onaylayan[t['id']]}[b['adim']](b['x']['g'])
            bek = [b for b in bek if kimde(b)]; adlar.update(v.adlar({x['g']['assignee'] for x in satir} | {k for b in bek for k in (*kimde(b), b['x']['g']['atayan']) if k})); ad = lambda k: adlar.get(k, 'Kayıt yok')
            return {'bas': bas, 'son': son, 'amir': bool(ekibim), 'devami': len(g) > RAPOR_SINIR, 'kutular': v.rapor_kutulari(ben, p['unit_id'], ayar), 'kisiler': [{'key': anahtar(k), 'ad': ad(k)} for k in kimler],
                    'olcum': {**R.olc(l, bas, son), 'geciken': len(gec), 'gecikme': int(sum(x['gecikme'] for x in gec) / len(gec) + .5) if gec else 0}, 'onceki': R.olc(l, *o), 'haftalar': R.haftalar(l, bas, son), 'moduller': R.moduller(l, bas, son),
                    'yuk': [{**x, 'kim': {'key': anahtar(x['kim']), 'ad': ad(x['kim'])}} for x in R.kisiler(l, bas, son, [secili] if secili else kimler)], 'kaynaklar': R.kaynaklar(l), 'faaliyet': len(liste),
                    'gorevler': [{'id': x['g']['id'], 'baslik': x['g']['title'], 'birim': x['g']['birim'], 'modul': x['g']['modul'], 'sorumlu': ad(x['g']['assignee']), 'durum': x['g']['status'], 'oncelik': x['g']['priority'], 'acildi': x['acildi'], 'son': x['g']['due'], 'bitti': x['bitti'], 'gecikme': x['gecikme'], 'faaliyet': x['g']['id'] in goster} for x in satir],
                    'bekleyen': [{'id': b['x']['g']['id'], 'baslik': b['x']['g']['title'], 'adim': b['adim'], 'kimde': ', '.join(map(ad, kimde(b))), 'veren': ad(b['x']['g']['atayan']), 'saat': b['saat']} for b in bek], 'onaylar': biten}

    # Hedefler: ilerleme her kişi için görebildiği bağlı görevlerden hesaplanır
    def hedefler(self, ben):
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); ayar = v.ayar(); now = today(); l = v.hedefler(ben, p['unit_id'], ayar); adlar = v.adlar({h['sahip'] for h in l}); bagli = {}
            for t in v.hedef_gorevleri(ben, p['unit_id'], ayar, [h['id'] for h in l]): bagli.setdefault(t['hedef'], []).append(t)
            def disa(h):
                gs = bagli.get(h['id'], []); biten = sum(t['status'] == 'done' for t in gs); riskli = any(t['status'] == 'blocked' or (t['status'] != 'done' and t['due'] and t['due'] < now) for t in gs)
                return {'id': h['id'], 'ad': h['ad'], 'bitis': h['bitis'], 'sahip': {'key': anahtar(h['sahip']), 'ad': adlar.get(h['sahip'], '')}, 'silebilir': ben in (h['sahip'], h['ekleyen']), 'durum': K.hedef_durum(h['bitis'], now, len(gs), biten, riskli), 'toplam': len(gs), 'biten': biten,
                        'gorevler': [{'id': t['id'], 'baslik': t['title'], 'durum': t['status'], 'son': t['due']} for t in gs[:100]]}
            return {'items': [disa(h) for h in l]}
    def hedef_ekle(self, ben, ident, d):
        ident = uuid(ident); ad, bitis, kim = K.hedef(d)
        with self.kapi.islem() as c:
            self.kapi.kisiyi_kilitle(c, ben); v = Veri(c); self._ben(v, ben); sahip = self._coz(v, [kim])[kim] if kim else ben
            if sahip != ben and sahip not in v.ekip_arkadaslari(ben): raise Forbidden('Hedefin sahibi siz ya da ekibinizden biri olabilir.')
            if bitis < today(): raise Invalid('Bitiş tarihi geçmişte olamaz')
            if v.hedef_sayisi(ben) >= K.HEDEF_SINIR: raise Conflict(f'En çok {K.HEDEF_SINIR} hedef eklenebilir; bitenleri silin')
            if not v.hedef_ekle(ident, ad, bitis, sahip, ben): raise Conflict('Bu hedef zaten eklendi')
            self.kapi.iz(c, ben, sahip, 'hedef_ekle'); return {'id': ident}
    def hedef_sil(self, ben, ident):
        ident = uuid(ident)
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); h = v.hedef(ben, p['unit_id'], v.ayar(), ident, kilit=True)
            if not h: raise Missing('Hedef bulunamadı')
            if ben not in (h['sahip'], h['ekleyen']): raise Forbidden('Hedefi yalnız sahibi ya da ekleyen silebilir.')
            v.hedef_kapat(ident); self.kapi.iz(c, ben, h['sahip'], 'hedef_sil'); return {'id': ident, 'deleted': True}

    # Etkinlik ve davetler: etkinlik Benim Sayfam takviminin kaydıdır, yanıtlar burada tutulur. Yalnız düzenleyen ve davetliler görür.
    def _etkinlik_disa(self, v, ben, l):
        kisiler = {}; adlar = v.adlar({e['created_by'] for e in l}); s = lambda t: t and t.strftime('%H:%M')
        for d in v.davetliler([e['id'] for e in l]): kisiler.setdefault(d['etkinlik'], []).append({'key': anahtar(d['kisi']), 'ad': d['ad'], 'yanit': d['yanit']})
        return [{'id': e['id'], 'version': e['version'], 'baslik': e['title'], 'gun': e['starts'], 'saat': s(e['start_time']), 'bitis': s(e['end_time']), 'yer': e['place'], 'aciklama': e['note'], 'duzenleyen': {'key': anahtar(e['created_by']), 'ad': adlar.get(e['created_by'], '')},
                 'benim': e['created_by'] == ben, 'yanitim': e['yanitim'], 'davetliler': kisiler.get(e['id'], [])} for e in l]
    def etkinlikler(self, ben, bas=None, son=None):
        b = today(); bas = K.day(bas) if bas else b - timedelta(days=60); son = K.day(son) if son else b + timedelta(days=400)
        if not 0 <= (son - bas).days <= 800: raise Invalid('Geçersiz tarih aralığı')
        with self.kapi.islem() as c: v = Veri(c); self._ben(v, ben); return {'items': self._etkinlik_disa(v, ben, v.etkinlikler(ben, bas, son))}
    def _etkinlik_kilitle(self, c, v, ben, ident, surum=None):
        self.kapi.kisiyi_kilitle(c, ben); self.kapi.takvim_kilitle(c); self._ben(v, ben); e = v.etkinlik(ben, ident, kilit=True)
        if e and surum is not None:
            if e['created_by'] != ben: raise Forbidden('Etkinliği yalnız düzenleyen değiştirebilir.')
            if e['version'] != version(surum): raise Conflict('Etkinlik siz açtıktan sonra değişti. Güncel hâli yüklendi, tekrar deneyin.')
        return e
    def etkinlik_yaz(self, ben, ident, d):
        ident = uuid(ident); x, kim = K.etkinlik(d)
        with self.kapi.islem() as c:
            v = Veri(c); e = self._etkinlik_kilitle(c, v, ben, ident, d['version']); ayar = v.ayar(); davet = set(self._coz(v, kim).values()) - {ben}; zaman = False
            if (d['version'] is None) != (e is None): raise Conflict('Bu etkinlik zaten eklendi') if e else Missing('Etkinlik bulunamadı')
            if x['gun'] < today(): raise Invalid('Etkinlik günü geçmişte olamaz')
            if e:
                if e['starts'] < today(): raise Conflict('Geçmiş etkinlik değiştirilemez')
                zaman = (e['starts'], *(t and t.strftime('%H:%M') for t in (e['start_time'], e['end_time']))) != (x['gun'], x['saat'], x['bitis'])
                v.etkinlik_yaz(ident, x)
                if zaman or e['title'] != x['baslik']: self.kapi.takvim_degisti(c, e)
            else:
                if v.etkinlik_sayisi(ben, today()) >= K.ETKINLIK_SINIR: raise Conflict(f'En çok {K.ETKINLIK_SINIR} gelecek etkinlik düzenlenebilir')
                if not v.etkinlik_ekle(ident, ben, x): raise Conflict('Bu etkinlik zaten eklendi')
            onceki = {k['kisi'] for k in v.davetliler([ident])}; v.davet_cikar(ident, onceki - davet)
            for k in sorted(davet - onceki): v.davet_ekle(ident, k)
            if zaman: v.davet_yanit(ident, 'bekliyor')  # yeni zaman için yeniden yanıt istenir
            v.etkinlik_gorenler(ident)
            bildir = lambda kimlere, olay, son=None: self._bildir(v, ayar, sorted(kimlere), None, 'davet', olay, ben, ident, son); bildir(davet - onceki, 'davet'); bildir(onceki - davet, 'davet_cikarildi', e)
            if zaman or (e and e['place'] != x['yer']): bildir(davet & onceki, 'davet_zaman' if zaman else 'davet_yer')
            self.kapi.iz(c, ben, str(ident), 'etkinlik_duzenle' if e else 'etkinlik_ekle'); return self._etkinlik_disa(v, ben, [v.etkinlik(ben, ident)])[0]
    def etkinlik_yanit(self, ben, ident, d):
        ident = uuid(ident); shape(d, ('yanit',)); yanit = K.secim(d['yanit'], K.YANIT, 'Yanıtı listeden seçin')
        with self.kapi.islem() as c:
            v = Veri(c); e = self._etkinlik_kilitle(c, v, ben, ident)
            if not e: raise Missing('Etkinlik bulunamadı')
            if not e['yanitim']: raise Forbidden('Bu etkinliğe davetli değilsiniz.')
            if e['starts'] < today(): raise Conflict('Geçmiş etkinliğe yanıt verilemez')
            v.davet_yanit(ident, yanit, ben); v.etkinlik_gorenler(ident); return self._etkinlik_disa(v, ben, [v.etkinlik(ben, ident)])[0]
    def etkinlik_sil(self, ben, ident, d):
        ident = uuid(ident); shape(d, ('version',))
        with self.kapi.islem() as c:
            v = Veri(c); e = self._etkinlik_kilitle(c, v, ben, ident, version(d['version']))
            if not e: raise Missing('Etkinlik bulunamadı')
            v.etkinlik_kapat(ident); self.kapi.takvim_degisti(c, e)
            if e['starts'] >= today(): self._bildir(v, v.ayar(), [k['kisi'] for k in v.davetliler([ident])], None, 'davet', 'davet_iptal', ben, ident, e)
            self.kapi.iz(c, ben, str(ident), 'etkinlik_sil'); return {'id': ident, 'deleted': True}
    def bos_saatler(self, ben, d):
        shape(d, ('gun', 'kim', 'haric')); gun = K.day(d['gun']); kim = [K.kisi_anahtari(k) for k in K.liste(d['kim'], K.DAVET_SINIR, 'Çok fazla kişi seçildi')]; haric = None if d['haric'] is None else uuid(d['haric'])
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); kisiler = {ben, *self._coz(v, kim).values()}
            return {'saatler': K.bos_saatler([(r['a'], r['b']) for r in v.dolu_saatler(ben, p['unit_id'], v.ayar(), kisiler, gun, haric)])}

    # Odak ve alışkanlık: yalnız sahibine açık. Bilerek işlem kaydı, görev geçmişi ve bildirim yazılmaz (KVKK).
    def odak(self, ben):
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); b = today(); l = v.odak_kayitlari(ben, 50); baslik = v.gorunen_basliklar(ben, p['unit_id'], v.ayar(), {x['gorev'] for x in l if x['gorev']})
            return {**v.odak_ozeti(ben, b), 'kayit': [{'id': x['id'], 'dk': x['dk'], 'at': x['created_at'], 'gorev': x['gorev'] if x['gorev'] in baslik else None, 'baslik': baslik[x['gorev']]['title'] if x['gorev'] in baslik else ''} for x in l],
                    'aliskanlik': [{'id': a['id'], 'ad': a['ad'], 'gunler': [g for g in a['gunler'] if (b - g).days < 7], 'seri': K.seri(set(a['gunler']), b)} for a in v.aliskanliklar(ben)], 'geri': v.geri_sayimlar(ben)}
    def odak_ekle(self, ben, ident, d):
        ident = uuid(ident); dk, gorev = K.odak(d)
        with self.kapi.islem() as c:
            self.kapi.kisiyi_kilitle(c, ben); v = Veri(c); p = self._ben(v, ben)
            if gorev and not v.gorunen_basliklar(ben, p['unit_id'], v.ayar(), [gorev]): raise Invalid('Görevi listeden seçin')
            if v.odak_ozeti(ben, today())['bugun'] >= K.ODAK_GUN_SINIR: raise Conflict('Bugün için odak kaydı sınırına ulaşıldı')
            if not v.odak_ekle(ident, ben, gorev, dk): raise Conflict('Bu odak kaydı zaten var')
            return {'id': ident}
    def _kisisel_ekle(self, ben, ident, liste, ekle, ad):
        ident = uuid(ident)
        with self.kapi.islem() as c:
            self.kapi.kisiyi_kilitle(c, ben); v = Veri(c); self._ben(v, ben)
            if len(liste(v)) >= K.KISISEL_SINIR: raise Conflict(f'En çok {K.KISISEL_SINIR} {ad} eklenebilir')
            if not ekle(v, ident): raise Conflict(f'Bu {ad} zaten eklendi')
            return {'id': ident}
    def _kisisel_sil(self, ben, ident, sil):
        ident = uuid(ident)
        with self.kapi.islem() as c:
            v = Veri(c); self._ben(v, ben)
            if not sil(v, ident): raise Missing('Kayıt bulunamadı')
            return {'id': ident, 'deleted': True}
    def aliskanlik_ekle(self, ben, ident, d): shape(d, ('ad',)); ad = text(d['ad']); return self._kisisel_ekle(ben, ident, lambda v: v.aliskanliklar(ben), lambda v, i: v.aliskanlik_ekle(i, ben, ad), 'alışkanlık')
    def aliskanlik_gun(self, ben, ident, d):
        ident = uuid(ident); gun, yapildi = K.aliskanlik_gunu(d, today())
        with self.kapi.islem() as c:
            v = Veri(c); self._ben(v, ben)
            if not v.aliskanlik_var(ident, ben): raise Missing('Kayıt bulunamadı')
            v.aliskanlik_gun(ident, gun, yapildi); return {'id': ident}
    def aliskanlik_sil(self, ben, ident): return self._kisisel_sil(ben, ident, lambda v, i: v.aliskanlik_sil(i, ben))
    def geri_sayim_ekle(self, ben, ident, d): shape(d, ('ad', 'tarih')); ad, tarih = text(d['ad']), K.day(d['tarih']); return self._kisisel_ekle(ben, ident, lambda v: v.geri_sayimlar(ben), lambda v, i: v.geri_sayim_ekle(i, ben, ad, tarih), 'geri sayım')
    def geri_sayim_sil(self, ben, ident): return self._kisisel_sil(ben, ident, lambda v, i: v.geri_sayim_sil(i, ben))

    # Kişisel düzen
    def tercih_yaz(self, ben, d):
        x = K.tercih(d)
        with self.kapi.islem() as c: v = Veri(c); self._ben(v, ben); v.tercih_yaz(ben, x); return {'tamam': True}
    def kisisel(self, ben, ident, d):
        shape(d, (), ('sabit', 'bugun', 'plan', 'grup', 'hatirlatici')); ident = uuid(ident)
        if not d: raise Invalid('Değişen alan yok')
        with self.kapi.islem() as c:
            self.kapi.kisiyi_kilitle(c, ben); v = Veri(c); p = self._ben(v, ben); self._bul(v, ben, p, v.ayar(), ident); alan = {}
            if 'sabit' in d: alan['sabit'] = boolean(d['sabit'])
            if 'bugun' in d: alan['bugun'] = today() if boolean(d['bugun']) else None
            if 'plan' in d: alan['plan'] = K.secim(d['plan'], K.PLAN, 'Plan bölümünü seçin')
            if 'hatirlatici' in d: alan['hatirlatici'] = K.hatirlatici(d['hatirlatici'], simdi())
            if 'grup' in d:
                alan['grup'] = None if d['grup'] is None else uuid(d['grup'])
                if alan['grup'] and alan['grup'] not in {x['id'] for x in v.gruplar(ben)}: raise Missing('Grup bulunamadı')
            v.kisisel_yaz(ident, ben, alan); return {'id': ident, **d}
    def grup_yaz(self, ben, ident, d):
        shape(d, ('ad', 'renk', 'sira', 'bitti')); ident = uuid(ident)
        if not isinstance(d['renk'], str) or not RENK.fullmatch(d['renk']): raise Invalid('Grup rengini seçin')
        if type(d['sira']) is not int or not 0 <= d['sira'] <= 1000: raise Invalid('Geçersiz sıra')
        ad, bitti = text(d['ad'], 60), boolean(d['bitti'])
        with self.kapi.islem() as c:
            self.kapi.kisiyi_kilitle(c, ben); v = Veri(c); self._ben(v, ben); var = {g['id'] for g in v.gruplar(ben)}
            if ident not in var and len(var) >= 50: raise Conflict('En çok 50 grup açılabilir')
            if not v.grup_yaz(ident, ben, ad, d['renk'], d['sira'], bitti): raise Missing('Grup bulunamadı')
            return {'id': ident}
    def grup_sil(self, ben, ident):
        with self.kapi.islem() as c:
            v = Veri(c); self._ben(v, ben)
            if not v.grup_sil(uuid(ident), ben): raise Missing('Grup bulunamadı')
            return {'id': ident, 'deleted': True}
    def bildirimler(self, ben):
        with self.kapi.islem() as c:
            v = Veri(c); p = self._ben(v, ben); ayar = v.ayar(); n = self._okunmamis(v, ben, ayar); r = v.bildirimler(ben, today(), ayar['kapali_bildirim'], 100); baslik = v.gorunen_basliklar(ben, p['unit_id'], ayar, {x['gorev'] for x in r}); adlar = v.adlar({x['kim'] for x in r if x['kim']})
            # Görme yetkisi kalmayan görevin başlığı bildirimde de görünmez.
            return {'okunmamis': n, 'items': [{'id': x['id'], 'gun': x['gun'], 'tur': x['tur'], 'olay': x['olay'], 'kim': adlar.get(x['kim'], ''), 'gorev': x['gorev'] if x['gorev'] in baslik else None, 'baslik': baslik[x['gorev']]['title'] if x['gorev'] in baslik else '', 'at': x['created_at'], 'okundu': bool(x['okundu_at']),
                                                    **({'baslik': x['etkinlik_ad'] or 'Etkinlik', 'etkinlik': None if x['olay'] in ('davet_iptal', 'davet_cikarildi') else x['etkinlik'], 'gun': x['etkinlik_gun'], 'saat': x['etkinlik_saat'] and x['etkinlik_saat'].strftime('%H:%M')} if x['tur'] == 'davet' else {})} for x in r]}
    def okundu(self, ben, d):
        shape(d, ('idler',), ('okundu',)); okundu = boolean(d.get('okundu', True)); idler = None if d['idler'] is None else [uuid(x) for x in K.liste(d['idler'], 100, 'Geçersiz liste')]
        if idler is None and not okundu: raise Invalid('Okunmadı yapılacak bildirimi seçin')
        with self.kapi.islem() as c: v = Veri(c); self._ben(v, ben); v.okundu(ben, idler, okundu); return {'okunmamis': self._okunmamis(v, ben, v.ayar())}

    # Kurum ayarları ve ekipler: çağıran yetkiyi (Tanımlar ve ayarlar) denetlemiş olmalıdır
    def tanimlar(self):
        with self.kapi.islem() as c:
            v = Veri(c); ekipler = v.ekipler(); uyeler = v.ekip_uyeleri([e['id'] for e in ekipler]); oto = v.otomasyonlar(); adlar = v.adlar({u['kisi'] for u in uyeler} | {o['kuran'] for o in oto if o['kuran']}); ayar = v.ayar(); ayar.pop('tek')
            return {'ayar': ayar, 'sablonlar': self._sablonlar(v), 'otomasyon': [{**o, 'kuran': adlar.get(o['kuran']), 'deger': anahtar(o['deger']) if o['kosul'] == 'sorumlu' else o['deger']} for o in oto], 'ekipler': [{**e, 'uyeler': [{'key': anahtar(u['kisi']), 'ad': adlar[u['kisi']], 'rol': u['rol'], 'duzenle': u['duzenle']} for u in uyeler if u['ekip'] == e['id']]} for e in ekipler]}
    def ayar_yaz(self, ben, d):
        x = K.ayarlar(d)
        with self.kapi.islem() as c:
            v = Veri(c); eski = v.ayar(kilit=True)
            if eski['version'] != version(d['version']): raise Conflict('Ayarlar siz açtıktan sonra değişti. Güncel ayarlar yüklendi, tekrar deneyin.')
            v.ayar_yaz(x); v.tanim_gecmisi('ayar', None, ben, {k: eski[k] for k in x}, x); self.kapi.iz(c, ben, ben, 'ayar'); return {'version': eski['version'] + 1}
    def renk_yaz(self, ben, d):
        moduller, yuzde = K.renkler(d, self.moduller)
        with self.kapi.islem() as c:
            v = Veri(c); eski = v.ayar(kilit=True)
            if eski['version'] != version(d['version']): raise Conflict('Ayarlar siz açtıktan sonra değişti. Güncel ayarlar yüklendi, tekrar deneyin.')
            v.renk_yaz(moduller, yuzde); v.tanim_gecmisi('renk', None, ben, {'moduller': eski['modul_renk'], 'yuzde': eski['yuzde_renk']}, {'moduller': moduller, 'yuzde': yuzde}); self.kapi.iz(c, ben, ben, 'renk'); return {'version': eski['version'] + 1}
    def _sablonlar(self, v):
        """Ayrılan sorumlunun yeri boş döner: aşamayı görevin sorumlusu yapar."""
        l = v.sablonlar(); etkin = {r['subject'] for r in v.personel()} if any(a['kim'] for s in l for a in s['adimlar']) else ()
        return [{**s, 'adimlar': [{'ad': a['ad'], 'kim': anahtar(a['kim']) if a['kim'] in etkin else None} for a in s['adimlar']]} for s in l]
    def sablon_yaz(self, ben, ident, d):
        ident = uuid(ident); ad, l = K.sablon(d)
        with self.kapi.islem() as c:
            v = Veri(c); v.ayar(kilit=True); eski = v.sablon(ident)
            if (eski and (not eski['aktif'] or eski['version'] != d['version'])) or (not eski and d['version'] is not None): raise Conflict('Şablon siz açtıktan sonra değişti. Güncel şablon yüklendi, tekrar deneyin.')
            if not eski and len(v.sablonlar()) >= K.SABLON_SINIR: raise Conflict(f'En çok {K.SABLON_SINIR} şablon eklenebilir')
            s = self._coz(v, [k for _, k in l if k]); adimlar = [{'ad': a, 'kim': s[k] if k else None} for a, k in l]
            v.sablon_yaz(ident, ad, adimlar); v.tanim_gecmisi('sablon', ident, ben, eski and {'ad': eski['ad'], 'adimlar': eski['adimlar']}, {'ad': ad, 'adimlar': adimlar}); self.kapi.iz(c, ben, ben, 'sablon'); return {'id': ident, 'version': eski['version'] + 1 if eski else 1}
    def sablon_sil(self, ben, ident, d):
        ident = uuid(ident); shape(d, ('version',))
        with self.kapi.islem() as c:
            v = Veri(c); eski = v.sablon(ident)
            if not eski or not eski['aktif']: raise Missing('Şablon bulunamadı')
            if eski['version'] != version(d['version']): raise Conflict('Şablon siz açtıktan sonra değişti. Güncel şablon yüklendi, tekrar deneyin.')
            v.sablon_kapat(ident); v.tanim_gecmisi('sablon', ident, ben, {'ad': eski['ad'], 'aktif': True}, {'aktif': False}); self.kapi.iz(c, ben, ben, 'sablon_sil'); return {'id': ident, 'deleted': True}
    def otomasyon_ekle(self, ben, ident, d):
        ident = uuid(ident); x = K.otomasyon(d, self.moduller)
        with self.kapi.islem() as c:
            v = Veri(c); self._ben(v, ben); v.ayar(kilit=True); var = v.otomasyonlar()
            if len(var) >= K.OTO_KURAL_SINIR: raise Conflict(f'En çok {K.OTO_KURAL_SINIR} kural eklenebilir')
            if x['tur'] == 'kural' and any(o['tur'] == 'kural' and (o['durum'], o['dogru'], o['kuran']) == (x['durum'], x['dogru'], ben) for o in var): raise Conflict('Bu kural zaten var')
            if x['kosul'] == 'sorumlu': x['deger'] = self._coz(v, [x['deger']])[x['deger']]
            if not v.otomasyon_ekle(ident, ben, x): raise Conflict('Bu kural zaten var')
            v.tanim_gecmisi('otomasyon', ident, ben, None, x); self.kapi.iz(c, ben, ben, 'otomasyon'); return {'id': ident, 'version': 1}
    def _otomasyon_al(self, v, ident, surum):
        o = v.otomasyon(ident)
        if not o: raise Missing('Kural bulunamadı')
        if o['version'] != version(surum): raise Conflict('Kural siz açtıktan sonra değişti. Güncel hâli yüklendi, tekrar deneyin.')
        return o
    def otomasyon_ac(self, ben, ident, d):
        """Yalnız açar ve kapatır; kural değişmez, başkası açsa da kuranın yetkisiyle çalışır."""
        ident = uuid(ident); shape(d, ('version', 'aktif')); aktif = boolean(d['aktif'])
        with self.kapi.islem() as c:
            v = Veri(c); o = self._otomasyon_al(v, ident, d['version']); v.otomasyon_ac(ident, aktif); v.tanim_gecmisi('otomasyon', ident, ben, {'aktif': o['aktif']}, {'aktif': aktif}); self.kapi.iz(c, ben, ben, 'otomasyon'); return {'id': ident, 'version': o['version'] + 1}
    def otomasyon_sil(self, ben, ident, d):
        ident = uuid(ident); shape(d, ('version',))
        with self.kapi.islem() as c:
            v = Veri(c); self._otomasyon_al(v, ident, d['version']); v.otomasyon_kapat(ident); v.tanim_gecmisi('otomasyon', ident, ben, {'silindi': False}, {'silindi': True}); self.kapi.iz(c, ben, ben, 'otomasyon_sil'); return {'id': ident, 'deleted': True}
    def ekip_yaz(self, ben, ident, d):
        ident = uuid(ident); ad, birim, aktif, uyeler = K.ekip(d)
        with self.kapi.islem() as c:
            v = Veri(c); eski = v.ekip(ident, kilit=True)
            if (eski and eski['version'] != d['version']) or (not eski and d['version'] is not None): raise Conflict('Ekip siz açtıktan sonra değişti. Güncel ekip yüklendi, tekrar deneyin.')
            if birim and not v.birim_var(birim): raise Invalid('Birimi listeden seçin')
            s = self._coz(v, uyeler); once = {**eski, 'uyeler': {u['kisi']: u['rol'] for u in v.ekip_uyeleri([ident])}} if eski else None
            v.ekip_yaz(ident, ad, birim, aktif, {s[k]: u for k, u in uyeler.items()}); v.tanim_gecmisi('ekip', ident, ben, once, {'ad': ad, 'birim': birim, 'aktif': aktif, 'uyeler': {s[k]: u[0] for k, u in uyeler.items()}})
            self.kapi.iz(c, ben, ben, 'ekip'); return {'id': ident, 'version': eski['version'] + 1 if eski else 1}
