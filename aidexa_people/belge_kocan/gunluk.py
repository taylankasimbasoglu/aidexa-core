"""EXA-114: saatlik zamanlayıcının Belge Koçan işi: çelişki taraması, dönemlik iade günü ve geciken onaylar (K-30, K-35, K-80).

Modül kapalıyken hiçbir şey yapmaz. Aynı bildirim aynı gün ikinci kez gitmez; kişi kimliği ve metin günlüğe yazılmaz."""
import os
from datetime import datetime, timedelta

from ..domain import TZ, today
from . import kurallar as K
from .aidexa import acik
from .akis import adaylar, haber, onaycilar, sirada, transfer_ekran
from .hizmet import Oturum
from .kayit import celiski_tara, donem, iade_alanlar
from .veri import Depo

T = 'aidexa_people.bky_'


class Sistem(Oturum):
    """İstek yapan kişi yoktur; yalnız tanımları okur ve bildirim yazar."""
    kim = 'Sistem'

    def __init__(self, c, store):
        self.v, self.c, self.store, self.sub, self.bugun = Depo(c), c, store, '', today(); self.birimler, self.merkez = self.v.birimler(); self.kisiler = self.v.kisiler(); self.ayar = self.v.ayarlar()
        self.turler = {t['id']: t for t in self.v.liste('tur')}; self.depolar = {t['id']: t for t in self.v.liste('depo')}; self.atamalar = self.v.liste('rol'); self.gorev = self.rol = self.birim = self.yapi = None; self.islem = f'gun:{self.bugun}'


def zamanla(store, an=None):
    if not acik(): return {}
    an = an or datetime.now(TZ); out = {'documentControlConflicts': 0, 'documentControlLate': 0}
    with store.tx() as c:
        o = Sistem(c, store); o.v.kilit(); g = K.genel(o.ayar.get('genel'))
        if g['tarama'] and an.hour >= g['tarama_saat']:
            celiski_tara(o, [r['kocan'] for r in o.v.hepsi('SELECT DISTINCT kocan FROM ' + T + "kullanim WHERE onay='onay'")])
            L = o.v.hepsi('SELECT c.id,u.birim,u.kisi,u.zimmet FROM ' + T + 'celiski c JOIN ' + T + 'kullanim u ON u.id=c.kullanim WHERE c.duzeldi_at IS NULL AND c.bildirim_at IS NULL')
            if L:
                haber(o, 'celiski', [x for r in L for x in (r['zimmet'], r['kisi'], *(a['kisi'] for a in adaylar(o, 'by', r['birim'])))], 'celiski', 'Çelişki raporu almalısınız', 'Belge numarası yazımı ya da tarih sırası uyuşmayan kayıtlar var', 'rapor-celiski')
                o.v.c.execute('UPDATE ' + T + 'celiski SET bildirim_at=clock_timestamp() WHERE id=ANY(%s)', ([r['id'] for r in L],)); out['documentControlConflicts'] = len(L)
        if an.hour >= 9: _iade_gunu(o, g); out['documentControlLate'] = _geciken(o, g, an)
    return out


def _iade_gunu(o, g):
    """Geçen ayın ve daha eskinin Genel Merkez'e dönmeyen yaprakları: son günden önce hatırlatma, sonra gecikme."""
    b = o.bugun; bu = f'{b:%Y-%m}'; gun = g['iade_son_gun'] - b.day; yer = {}
    for x in donem(o):
        if x['ay'] < bu: yer[x['yer']] = yer.get(x['yer'], 0) + x['n']
    for y, n in yer.items():
        if gun < 0: haber(o, 'iade_donem', adaylar(o, 'by', y) + adaylar(o, 'mud', y), f'donem:{y}', 'Dönemlik iade gecikti', f"{o.bad(y)} · {n} yaprak Genel Merkez’e gönderilmedi", 'iade-islemleri')
        elif gun <= g['iade_uyari_gun']: haber(o, 'iade_donem', adaylar(o, 'by', y), f'donem:{y}', 'Dönemlik iade günü yaklaşıyor', f"{o.bad(y)} · {n} yaprak · son gün {g['iade_son_gun']:02d}.{b:%m.%Y}", 'iade-islemleri')


def _geciken(o, g, an):
    """Bekleme süresi dolan işler sıradaki kişiye günde bir kez hatırlatılır."""
    sinir = an - timedelta(hours=g['gecikme_saat']); n = 0
    def yaz(olay, L, no, ekran, anahtar):
        nonlocal n; n += 1; haber(o, olay, L, anahtar, 'Bekleyen işiniz gecikti', f"{no} · {g['gecikme_saat']} saatten uzun süredir sizi bekliyor", ekran)
    for r in o.v.satirlar('talep', "durum='onay' AND son_at<%s", sinir): yaz('talep', onaycilar(o, r), r['no'], 'gelen-talepler', f"gec:t{r['id']}")
    for r in o.v.satirlar('transfer', "durum IN ('onay','yolda','sayildi') AND son_at<%s", sinir):
        giden = r['durum'] == 'onay'; L = onaycilar(o, r) if r['durum'] != 'yolda' else [r['alan_kisi']] if r['tur'] == 'ic' else adaylar(o, 'by', r['alan']); yaz('transfer', L, r['no'], transfer_ekran(o, o.depolar[r['depo']]['birim'] if giden else r['alan'], 'giden' if giden else 'gelen'), f"gec:s{r['id']}")
    for r in o.v.satirlar('iade', "durum IN ('onay','yolda','sayildi') AND son_at<%s", sinir): yaz('iade', iade_alanlar(o, r['alan'], r['kisi']) if r['durum'] == 'yolda' else onaycilar(o, r), r['no'], 'iade-islemleri', f"gec:i{r['id']}")
    grup = {}
    for r in o.v.hepsi('SELECT id,adimlar,kisi,kocan FROM ' + T + "kullanim WHERE onay='bekle' AND at<%s", sinir):
        s = sirada(o, r)
        for a in onaycilar(o, r) if s else []: grup[a['kisi']] = grup.get(a['kisi'], 0) + 1
    for k, x in grup.items(): yaz('kayit', [k], f'{x} kullanım kaydı', 'kullanimlar', 'gec:k')
    return n
