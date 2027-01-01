"""EXA-109: yeni Görevler ekranı (gerçek ekran dosyaları ve güvenlik başlığı, gerçek yetki kuralları, taklit veri)."""
import json, os, re, sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from aidexa_people.domain import today
from marka_fixture import BILDIRIM_YOK, sun
from aidexa_people.gorevler import aidexa, kurallar as K

P = '/panel/people-v1'; O = 'https://portal.test'; SAYFA = O + '/benim-sayfam?ekran=gorevler'; TUR = {'.css': 'text/css', '.js': 'text/javascript'}
gun = lambda n: (today() + timedelta(days=n)).isoformat()
AD = {'a' * 64: 'Aoi Sato', 'b' * 64: 'Ren Tanaka', 'c' * 64: 'Mei Nakamura'}; BEN, REN, MEI = AD; A, B = str(uuid4()), str(uuid4()); IK = 'insan-kaynaklari'
AYAR = dict(ekip_amir=True, kabul=True, kritik_onay=True, tam_onay=True, son_tarih='hepsi', bitti_oto=True, gorunurluk_kapsam='birim')
db, bildirim, gonderilen, hatalar = {}, [], [], []; ariza = {}; hesap = {}; yinelenen = {}; ozet, devami = [], []; gruplar, dosyalar = [], {}; hedefler, ekipler = [], []; etkinlikler = []; raporlar = []; ozel = {}; YUZDE = ['#4caf50', '#26c6da', '#7e57c2', '#ef5b3a', '#f2b33d']; tanim = {}; EKIP = str(uuid4())
IKD = Path(__file__).resolve().parents[1] / 'portal' / 'insan_kaynaklari'


def kisi(k): return {'key': k, 'ad': AD[k]} if k else None
def g(baslik, kim=BEN, veren=BEN, **k):
    x = dict(id=str(uuid4()), version=1, baslik=baslik, aciklama='', birim=A, modul=IK, ekip=None, oncelik='normal', baslangic=None, son=gun(3), saat=None, bitis=None, etiketler=[], kaynak=None, kayit='', gorunurluk='calisma', panoda=False, yineleme='', renk='',
             durum='new', acil=False, arsivde=False, kabul='', amir_onay='', disaridan=False, donus=None, once=None, hedef=None, asamalar=[], izleyenler=[], kisisel=dict(sabit=False, bugun=False, plan='', grup=None, hatirlatici=None), ise_baslatma=False, olusturma='2026-12-01T08:00:00Z', degisme='2026-12-01T08:00:00Z', tamamlanma=None)
    x.update(kim=kim, ver=veren, onceki='', **k); x['not'] = ''; db[x['id']] = x; return x['id']
def asama(ad, bitti=False): return {'id': str(uuid4()), 'ad': ad, 'sorumlu': None, 'bitti': bitti, 'bitti_at': '2026-12-02T08:00:00Z' if bitti else None, 'bitiren': kisi(BEN) if bitti else None}
def disa(x):
    yap = K.yapabilir(BEN, dict(assignee=x['kim'], atayan=x['ver'], creator=x['ver'], status=x['durum'], kabul=x['kabul'], amir_onay=x['amir_onay'], arsiv=x['arsivde'], bagli=False, amirim=False, onayim=False, rol=None, duzenle=False, donus=x['donus'], onaylayan=x['durum'] == 'review' and x['ver'] == BEN), AYAR)
    return {**{k: v for k, v in x.items() if k not in ('kim', 'ver', 'onceki')}, 'sorumlu': kisi(x['kim']), 'veren': kisi(x['ver']), 'benim': x['kim'] == BEN, 'amirim': False, 'kalan': None, 'sira_bende': False, 'yapabilir': sorted(yap)}


def etk(baslik, gun_, saat=None, bitis=None, yer='', duzenleyen=BEN, davet=None, **k):
    x = dict(id=str(uuid4()), version=1, baslik=baslik, gun=gun_, saat=saat, bitis=bitis, yer=yer, aciklama='', duzenleyen=kisi(duzenleyen), benim=duzenleyen == BEN, yanitim=(davet or {}).get(BEN), davetliler=[{**kisi(a), 'yanit': y} for a, y in (davet or {}).items()]); x.update(k); etkinlikler.append(x); return x
def say(k): l = [x for x in db.values() if x['kim'] == k and x['durum'] != 'cancelled']; n = lambda f: sum(map(f, l)); return dict(acik=n(lambda x: x['durum'] != 'done'), baslamadi=n(lambda x: x['durum'] == 'new'), suruyor=n(lambda x: x['durum'] == 'doing'), tamam=n(lambda x: x['durum'] == 'done'), gecikmis=n(lambda x: x['durum'] != 'done' and (x['son'] or '9') < gun(0)))
def islem(x, d):
    ad = d['islem']
    if ad not in disa(x)['yapabilir']: return 403, {'error': 'Bu görevde bu işlemi yapma yetkiniz yok.'}
    if d['version'] != x['version']: return 409, {'error': 'Görev başka bir yerde değişti.'}
    if ad == 'durum': x['durum'] = 'review' if d['durum'] == 'done' and x['ver'] != BEN else d['durum']; x['kisisel']['grup'] = next((o['id'] for o in gruplar if o['bitti'] == (x['durum'] == 'done')), x['kisisel']['grup'])
    elif ad == 'duzenle':
        a = dict(d['alanlar'])
        if 'notlar' in a: a['notlar'], a['aciklama'] = K.notlar(a['notlar'])
        if 'hedef' in a: a['hedef'] = next(({'id': h['id'], 'ad': h['ad']} for h in hedefler if h['id'] == a['hedef']), None)
        x.update(a)
    elif ad == 'ata': x['kim'] = d['kime']
    elif ad == 'kabul': x['kabul'] = 'kabul'
    elif ad == 'kabul_ret': x.update(kim=x['ver'], kabul='', donus={'tur': 'kabul', 'kim': kisi(BEN), 'gerekce': d['gerekce']})
    elif ad == 'onayla': x['durum'] = 'done'
    elif ad == 'geri_gonder': x.update(durum='doing', donus={'tur': 'tamamlama', 'kim': kisi(BEN), 'gerekce': d['gerekce']})
    elif ad == 'cop': x.update(onceki=x['durum'], durum='cancelled')
    elif ad == 'geri_al': x['durum'] = x['onceki']
    elif ad in ('arsiv', 'arsivden'): x['arsivde'] = ad == 'arsiv'
    elif ad == 'acil': x['acil'] = d['acil']
    elif ad == 'asamalar': eski = {a['id']: a for a in x['asamalar']}; x['asamalar'] = [{**(eski.get(a.get('id')) or asama(a['ad'])), 'ad': a['ad'], 'sorumlu': kisi(a.get('kim'))} for a in d['asamalar']]
    elif ad == 'asama': a = next(a for a in x['asamalar'] if a['id'] == d['asama']); a.update(asama(a['ad'], d['bitti']), id=a['id'])
    elif ad == 'izleyenler': x['izleyenler'] = [kisi(k) for k in d['izleyenler']]
    x['version'] += 1; v = disa(x)
    if x['durum'] == 'done' and yinelenen.pop('id', None) == x['id']: y = g(x['baslik'], modul=x['modul'], son=gun(30), yineleme=x['yineleme']); v['tekrar'] = disa(db[y])
    return 200, v


izinli = {}  # A-284: bugün izinli olan -> vekili
def tanim_sifirla(): tanim.clear(); tanim.update(yonetici=False, sablonlar=[], otomasyon=[], ekipler=[], ayar={**AYAR, 'kapali_bildirim': [], 'modul_renk': {}, 'yuzde_renk': YUZDE, 'version': 1})
def tanim_yaz(m, yol, d):
    tur, _, k = yol.partition('/')
    if tur in ('ayarlar', 'renkler'):
        assert d.pop('version') == tanim['ayar']['version'], 'eski sürüm'; tanim['ayar'].update(d if tur == 'ayarlar' else {'modul_renk': d['moduller'], 'yuzde_renk': d['yuzde']}); tanim['ayar']['version'] += 1; return {}
    l = tanim[tur]; x = next((y for y in l if y['id'] == k), None)
    if x and tur != 'ekipler' or d.get('version') is not None: assert d['version'] == x['version'], 'eski sürüm'
    if m == 'DELETE': l.remove(x); return {}
    if tur == 'ekipler': d['uyeler'] = [dict(key=u['kim'], ad=AD[u['kim']], rol=u['rol'], duzenle=u.get('duzenle', False)) for u in d['uyeler']]
    if tur == 'otomasyon' and m == 'PUT': assert set(d) == {'tur', 'ad', 'tetik', 'durum', 'kosul', 'deger', 'dogru', 'yanlis'}, d; d.update(aktif=True, kuran=AD[BEN])
    if x: x.update(d, version=x['version'] + 1)
    else: l.append({**d, 'id': k, 'version': 1})
    return {}


def sunucu(r):
    u = urlsplit(r.request.url); m = r.request.method; p = u.path; d = r.request.post_data_json if r.request.post_data else None
    js = lambda s, v: r.fulfill(status=s, content_type='application/json', body=json.dumps(v))
    if p == '/benim-sayfam': return r.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': aidexa.CSP}, body=(aidexa.EKRAN / 'gorevler.html').read_text('utf-8') if 'ekran=gorevler' in u.query else '<title>Benim Sayfam</title>')
    if p != P + '/me/bildirimler' and sun(r, p): return None
    assert '/portal-v127/insan-kaynaklari/' not in p, p  # İnsan Kaynakları kapalıyken de açılır
    if '/gorevler/dosya/' in p:
        ad = p.rsplit('/', 1)[1]; assert ad in (*aidexa.MODUL, *aidexa.ORTAK, *aidexa.KABUK), ad
        return r.fulfill(status=200, content_type=TUR[Path(ad).suffix] + '; charset=utf-8', headers={'Content-Security-Policy': aidexa.CSP}, body=((IKD if ad in aidexa.KABUK else aidexa.EKRAN.parent.parent / 'static' if ad in aidexa.ORTAK else aidexa.EKRAN) / aidexa.KABUK.get(ad, ad)).read_text('utf-8'))
    if d is not None: gonderilen.append((m, p.replace(P + '/gorevler', ''), d)); assert r.request.headers.get('x-csrf-token') == 'c' * 32
    for k, v in ariza.items():
        if re.search(k, f'{m} {p}'): return js(*v)
    if p == P + '/context': return js(200, {'csrf': 'c' * 32})
    okunmamis = sum(not b['okundu'] for b in bildirim)
    if p == P + '/gorevler/secenekler': return js(200, dict(ben=BEN, kisiler=[dict(key=k, ad=a, unvan='', birim=B if k == MEI else A, birim_ad='Arşiv Birimi' if k == MEI else 'Deneme Temsilciliği', **({'izinli': {'vekil': izinli[k]}} if k in izinli else {})) for k, a in AD.items()], birimler=[dict(id=A, ad='Deneme Temsilciliği', ust=None, tur='Temsilcilik'), dict(id=B, ad='Arşiv Birimi', ust=None, tur='Genel Merkez')],
                                                          moduller=[dict(id=IK, ad='İnsan Kaynakları Yönetimi'), dict(id='isg-yonetimi', ad='İSG Yönetimi')], ekipler=[dict(id=x['id'], ad=x['ad'], birim=None, uyeler=[dict(key=y['key'], rol=y['rol']) for y in x['uyeler']]) for x in ekipler] or [dict(id=str(uuid4()), ad='Arşiv Ekibi', birim=None, uyeler=[])], hedefler=[dict(id=x['id'], ad=x['ad']) for x in hedefler], gruplar=gruplar, tercih=hesap, ayar=AYAR, yonetici=tanim['yonetici'], sablonlar=tanim['sablonlar'], renkler=dict(moduller=tanim['ayar']['modul_renk'], yuzde=tanim['ayar']['yuzde_renk'])))
    if p.startswith(P + '/admin/gorevler/'):
        assert tanim['yonetici'], 'yetkisiz kişi yönetici adresini çağırmamalı'; yol = p.split('/admin/gorevler/')[1]; return js(200, {k: tanim[k] for k in ('ayar', 'sablonlar', 'otomasyon', 'ekipler')} if yol == 'tanimlar' else tanim_yaz(m, yol, d))
    if p == P + '/gorevler/odak': return js(200, dict(bugun=len(ozel['kayit']), toplam=sum(x['dk'] for x in ozel['kayit']), kayit=ozel['kayit'], aliskanlik=[dict(id=k, ad=x['ad'], gunler=sorted(x['gunler']), seri=len(x['gunler'])) for k, x in ozel['aliskanlik'].items()], geri=sorted(ozel['geri'], key=lambda x: x['tarih'])))
    if re.search('/gorevler/(odak|aliskanlik|geri-sayim)/', p):
        tur, k = p.split('/')[-2:]
        if tur == 'odak': K.odak(d); ozel['kayit'].insert(0, dict(id=k, dk=d['dk'], gorev=d['gorev'], baslik=db[d['gorev']]['baslik'] if d['gorev'] else '', at='2026-12-28T08:00:00Z'))
        elif tur == 'geri-sayim': ozel['geri'][:] = [x for x in ozel['geri'] if x['id'] != k] + ([{'id': k, **d}] if m == 'PUT' else [])
        elif m == 'PUT': ozel['aliskanlik'][k] = dict(ad=d['ad'], gunler=set())
        elif m == 'DELETE': del ozel['aliskanlik'][k]
        else: K.aliskanlik_gunu(d, today()); getattr(ozel['aliskanlik'][k]['gunler'], 'add' if d['yapildi'] else 'discard')(d['gun'])
        return js(200, {'id': k})
    if p == P + '/gorevler/bos-saat': return js(200, {'saatler': K.bos_saatler([(x['saat'], x['bitis']) for x in etkinlikler if x['gun'] == d['gun'] and x['saat'] and x['id'] != d['haric']])})
    if p.startswith(P + '/gorevler/etkinlikler'):
        k = p.rsplit('/', 1)[1]; x = next((x for x in etkinlikler if x['id'] == k), None)
        if m == 'PUT':
            v, kim = K.etkinlik(d); assert d['version'] == (x['version'] if x else None); eski = {y['key']: y['yanit'] for y in x['davetliler']} if x else {}
            y = etk(v['baslik'], v['gun'].isoformat(), v['saat'], v['bitis'], v['yer'], davet={a: eski.get(a, 'bekliyor') for a in kim}, id=k, aciklama=v['aciklama'], version=(d['version'] or 0) + 1)
            if x: etkinlikler.remove(x)
            return js(200, y)
        if m == 'PATCH': x['yanitim'] = d['yanit']; next(y for y in x['davetliler'] if y['key'] == BEN)['yanit'] = d['yanit']; return js(200, x)
        if m == 'DELETE': assert d['version'] == x['version']; etkinlikler.remove(x); return js(200, {'id': k})
        return js(200, {'items': sorted(etkinlikler, key=lambda x: (x['gun'], x['saat'] or ''))})
    if p == P + '/gorevler/ekip': return js(200, {'ben': say(BEN), 'bas': gun(0)[:8] + '01', 'ekipler': [{**x, 'uyeler': [{**y, 'sayi': say(y['key'])} for y in x['uyeler']]} for x in ekipler]})
    if p.startswith(P + '/gorevler/hedefler'):
        k = p.rsplit('/', 1)[1]
        if m == 'PUT': hedefler.append(dict(id=k, ad=d['ad'], bitis=d['bitis'], sahip=kisi(d['kim'] or BEN)))
        if m == 'DELETE': hedefler[:] = [x for x in hedefler if x['id'] != k]
        if m != 'GET': return js(200, {'id': k})
        def hedef(x): l = [y for y in db.values() if (y.get('hedef') or {}).get('id') == x['id']]; n = sum(y['durum'] == 'done' for y in l); return {**x, 'silebilir': True, 'durum': K.hedef_durum(today(), today(), len(l), n, any(y['son'] < gun(0) for y in l)), 'toplam': len(l), 'biten': n, 'gorevler': [{x: y[x] for x in ('id', 'baslik', 'durum', 'son')} for y in l]}
        return js(200, {'items': [hedef(x) for x in hedefler]})
    if p == P + '/gorevler/rapor':
        q = {k: v[0] for k, v in parse_qs(u.query).items()}; raporlar.append(q); l = [x for x in db.values() if x['durum'] != 'cancelled' and (not q.get('kutu') or q['kutu'] == f"{x['birim']}/{x['modul']}")]; gec = lambda x: (today() - date.fromisoformat(x['son'])).days if x['son'] and x['durum'] != 'done' and x['son'] < gun(0) else 0
        return js(200, dict(bas=q['bas'], son=q['son'], amir=True, devami=False, kutular=[dict(birim=A, modul=IK), dict(birim=A, modul='isg-yonetimi')], kisiler=[kisi(BEN), kisi(REN)], olcum=dict(acilan=len(l), tamam=1, zamaninda=100, sure=2.5, geciken=1, gecikme=2), onceki=dict(acilan=len(l) + 2, tamam=1, zamaninda=None, sure=None), haftalar=[dict(bas=gun(-7), acilan=3, tamam=0), dict(bas=gun(0), acilan=3, tamam=1)],
                            moduller=[dict(birim=A, modul=IK, gorev=5, biten=4, geciken=1, p=80)], yuk=[dict(kim=kisi(k), atanan=4, biten=2, acik=2, geciken=n, zamaninda=50 if n else None) for n, k in enumerate((BEN, REN))], kaynaklar=[dict(kaynak=B, acik=1, toplam=1)], faaliyet=len(l), onaylar=[dict(adim='kabul', sayi=2, red=1, ort=30.5, enuzun=49.0)],
                            gorevler=[dict(id=x['id'], baslik=x['baslik'], birim=x['birim'], modul=x['modul'], sorumlu=AD[x['kim']], durum=x['durum'], oncelik=x['oncelik'], acildi='2026-12-01', son=x['son'], bitti=gun(0) if x['durum'] == 'done' else None, gecikme=gec(x), faaliyet=True) for x in l], bekleyen=[dict(id=x['id'], baslik=x['baslik'], adim='kabul', kimde=AD[x['kim']], veren=AD[x['ver']], saat=52.0) for x in l if x['kabul'] == 'bekliyor']))
    if p == P + '/gorevler/ozet': return js(200, {'items': ozet})
    if p == P + '/gorevler/tercih': K.tercih(d); hesap.update(d); return js(200, {'tamam': True})
    if p.startswith(P + '/gorevler/gruplar/'):
        k = p.rsplit('/', 1)[1]; gruplar[:] = [x for x in gruplar if x['id'] != k] + ([{'id': k, **d}] if m == 'PUT' else []); return js(200, {'id': k})
    if p == P + '/gorevler/toplu':
        ad, ek, l = K.toplu(d); tamam, kalan = [], []
        for k, surum in l:
            x = db[str(k)]
            if ad == 'grup': x['kisisel']['grup'] = ek['grup']; tamam.append({'id': str(k), **ek}); continue
            s, v = islem(x, {'version': surum, 'islem': ad, **ek}); tamam.append(v) if s == 200 else kalan.append({'id': str(k), 'neden': v['error']})
        return js(200, {'items': tamam, 'kalan': kalan})
    if p == P + '/me/bildirimler':  # KAR-062: ortak zil aynı görev bildirimlerini gösterir
        if m == 'PUT':
            for b in bildirim:
                if d['anahtar'] in (None, b['id']): b['okundu'] = d.get('okundu', True)
        L = [{'anahtar': b['id'], 'metin': ('Mei Nakamura size “' + b['baslik'] + '” görevini verdi · kabulünüz bekleniyor' if b['tur'] == 'atama' else b['baslik']), 'baslik': b['baslik'], 'tur': 'Görev', 'simge': 'onay', 'zaman': b['at'], 'okundu': b['okundu'], 'acil': False, 'modul': 'Görevler', 'gorev': 'gorevim'} for b in bildirim]; n = sum(not b['okundu'] for b in bildirim)
        return js(200, {**BILDIRIM_YOK, 'okunmamis': n, 'gruplar': [{'id': 'gorevler', 'ad': 'Görevler', 'okunmamis': n, 'satirlar': L}]})
    if p == P + '/gorevler/bildirimler':
        if m == 'PUT':
            for b in bildirim:
                if d['idler'] is None or b['id'] in d['idler']: b['okundu'] = d.get('okundu', True)
            return js(200, {'okunmamis': sum(not b['okundu'] for b in bildirim)})
        return js(200, {'okunmamis': okunmamis, 'items': bildirim})
    if p == P + '/gorevler':
        s = parse_qs(u.query)['gorunum'][0]; uy = {'acik': lambda x: not x['arsivde'] and x['durum'] not in ('done', 'cancelled'), 'biten': lambda x: not x['arsivde'] and x['durum'] == 'done', 'arsiv': lambda x: x['arsivde'] and x['durum'] != 'cancelled', 'cop': lambda x: x['durum'] == 'cancelled'}[s]
        return js(200, {'items': [disa(x) for x in db.values() if uy(x)], 'devami': s in devami, 'okunmamis': okunmamis})
    y = p.replace(P + '/gorevler/kayit/', '').split('/'); x = db.get(y[0])
    if m == 'PUT' and len(y) == 1:
        g(d['baslik'], d['kime'] or BEN); x = db[list(db)[-1]]; del db[x['id']]; x['id'] = y[0]; db[y[0]] = x; x.update({k: v for k, v in d.items() if k in K.ALANLAR}, asamalar=[asama(a['ad']) for a in d.get('asamalar', [])]); return js(200, {'id': y[0], 'version': 1})
    if not x: return js(404, {'error': 'Görev bulunamadı'})
    if y[1:] == ['gecmis']: return js(200, {'items': [{'id': 1, 'kim': 'Aoi Sato', 'olay': 'olusturuldu', 'degisen': {'due': [None, x['son']]}, 'aciklama': '', 'at': '2026-12-01T08:00:00Z'}]})
    if y[1:2] == ['dosyalar']:
        l = dosyalar.setdefault(y[0], [])
        if m == 'PUT': l.append({'id': y[2], 'baglanti': d.get('baglanti'), 'ad': d.get('baglanti') or d['ad'], 'boyut': None if 'baglanti' in d else len(d['icerik']) * 3 // 4, 'bicim': None, 'ekleyen': 'Aoi Sato', 'at': '2026-12-20T08:00:00Z'})
        if m == 'DELETE': l[:] = [k for k in l if k['id'] != y[2]]
        if m == 'GET': return js(200, {'kapali': '', 'items': l})
        x['version'] += 1; return js(200, {'id': y[0], 'version': x['version']})
    if y[1:] == ['kisisel']:
        if d.get('hatirlatici', '9') and d.get('hatirlatici', '9') < '2026': return js(400, {'error': 'Hatırlatıcı geçmiş bir zamana kurulamaz'})
        x['kisisel'].update(d); return js(200, {'id': x['id'], **d})
    return js(200, disa(x)) if m == 'GET' else js(*islem(x, d))


def tohum():
    tanim_sifirla()
    db.clear(); bildirim.clear(); gonderilen.clear(); ariza.clear(); hesap.clear(); gruplar.clear(); dosyalar.clear(); hedefler.clear(); ekipler.clear(); etkinlikler.clear(); ozel.update(kayit=[], aliskanlik={}, geri=[])
    i = dict(dosya=g('Personel dosyalarını düzenle', son=gun(-2), oncelik='critical'), tur=g('Saha turunu planla', modul='isg-yonetimi', son=gun(0), etiketler=['Saha'], asamalar=[asama('Rotayı çiz', True), asama('Ekibi bildir')], panoda=True),
             kabul=g('Arşiv kutularını say', veren=MEI, kabul='bekliyor', disaridan=True, kaynak=B), onay=g('Tutanakları tara', kim=REN, durum='review'), biten=g('Koçan sayımı', durum='done'), html=g('<b>Kalın</b> başlık', son=None, durum='doing'))
    for n, (tur, olay, h) in enumerate([('atama', 'kabul_bekliyor', 'kabul'), ('onay', 'tamamlama_onayi_bekliyor', 'onay'), ('gecikme', 'gecikme', 'dosya')]): bildirim.append(dict(id=str(uuid4()), tur=tur, olay=olay, kim='Mei Nakamura', gorev=i[h], baslik=db[i[h]]['baslik'], gun=gun(-2) if tur == 'gecikme' else None, at='2026-12-20T08:00:00Z', okundu=False))
    return i


OLAY_CSP, yapistirma = 'Executing inline event handler violates the following Content Security Policy directive', []


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH', '/usr/bin/chromium'), args=['--no-sandbox'])
        def yeni(en=1280, boy=900, **k):
            c = b.new_context(viewport={'width': en, 'height': boy}, locale='tr-TR', timezone_id='Europe/Istanbul', **k); p = c.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: hatalar.append(str(e)))
            p.on('console', lambda m: hatalar.append(m.text) if 'Content Security Policy' in m.text and not (yapistirma and m.text.startswith(OLAY_CSP)) else None); p.route('**/*', sunucu); return p
        def ac(p, ek=''): p.goto(SAYFA + ek); p.locator('h1').first.wait_for(); p.locator('[data-odak=m-hepsi]').dispatch_event('click')  # ekran Panel ile açılır; buradaki adımlar listeden başlar
        menu = lambda p, ad: p.locator('#menu').get_by_role('button', name=ad).first
        dugme = lambda p, ad: p.get_by_role('button', name=ad, exact=True)
        haber = lambda p, m: p.locator('#bildirim-serit', has_text=m).wait_for()
        def bekle(p, ifade):  # güvenlik başlığı sayfada metinden betik çalıştırmayı kapattığı için dışarıdan yoklanır
            for _ in range(80):
                if p.evaluate(ifade): return
                p.wait_for_timeout(100)
            raise AssertionError(ifade)
        i = tohum(); p = yeni(); ac(p)

        # K05 menü sırası, sayılar; başlık metni HTML olarak yorumlanmaz, "düzenle" sözcüğü başlığı düğmeye çevirmez
        m = p.inner_text('#menu'); sira = [m.index(x) for x in ('Görev oluştur', 'Panel', 'Görev takvimi', 'Öncelik matrisi', 'Odak ve alışkanlık', 'Bugün', 'Tüm görevler', 'Acil İşler', 'Süresi geçmiş', 'Gelen görevler', 'Ekip ve planlama', 'Ekip görevleri', 'Hedefler', 'Yanıt bekleyenler', 'Bildirimler', 'Kabul ve onay', 'Davetler', 'Akıllı listeler', 'Birimler', 'Raporlar', 'Arşiv', 'Çöp kutusu', 'Yönetim')]; assert sira == sorted(sira), sira
        assert 'Sabitlenenler' not in m and menu(p, 'Tüm görevler').locator('em').inner_text() == '5' and menu(p, 'Genel Merkez').locator('em').inner_text() == '1' and menu(p, 'Kabul ve onay').locator('em').inner_text() == '2'
        assert p.locator('.tablo .gorev-ad', has_text='<b>Kalın</b> başlık').count() == 1 and p.locator('.tablo .gorev-ad.ui-btn').count() == 0
        assert [x.inner_text().strip() for x in p.locator('[aria-label="Liste sekmeleri"] button').all()] == ['Tüm görevler', 'Son kullanılanlar', 'Benimle paylaşılan', 'Kişisel']
        ana = p.locator('.ust-arac .btn-primary').evaluate('e=>getComputedStyle(e).backgroundColor'); assert ana == 'rgb(29, 99, 237)', ana

        # Arama, süzgeç, sütun, sıralama, gruplama; yazarken odak kaybolmaz
        p.locator('#ara-tablo').press_sequentially('saha'); assert p.locator('.tablo .gorev-ad').count() == 1 and p.evaluate('document.activeElement.id') == 'ara-tablo' and p.input_value('#ara-ust') == 'saha'; p.fill('#ara-tablo', '')
        p.locator('.ust-arac').get_by_role('button', name='Filtrele').click(); p.get_by_role('dialog').get_by_role('button', name='Öncelik').click(); p.get_by_label('Kritik', exact=True).check(); p.keyboard.press('Escape'); assert p.locator('.tablo .gorev-ad').count() == 1
        dugme(p, 'Kritik ölçütünü kaldır').click(); assert p.locator('.tablo .gorev-ad').count() == 6
        dugme(p, 'Sütunlar').click(); p.get_by_role('menuitemcheckbox', name='Atayan').click(); p.get_by_role('menuitemcheckbox', name='Etiketler').click(); p.keyboard.press('Escape'); bas = p.inner_text('.tablo thead'); assert 'Atayan' in bas and 'Etiketler' not in bas and p.evaluate("document.activeElement.dataset.odak") == 'st'
        dugme(p, 'Görev adı: artan sırala').click(); assert p.locator('th.k-baslik').get_attribute('aria-sort') == 'ascending'
        p.get_by_label('Grupla').select_option('modul'); assert p.locator('.tablo .grup').count() == 2; p.get_by_label('Grupla').select_option('durum')
        p.get_by_role('switch').click(); assert p.locator('.birim-bas').count() == 1 and p.locator('.grup').count() == 2; p.get_by_role('switch').click()
        dugme(p, 'Listeyi sabitle').click(); assert p.locator('#m-sabit').get_by_role('button', name='Tüm görevler').count() == 1; dugme(p, 'Sabitlendi').click()

        # Satır içi düzenleme ve durum; K14 kutusu, K13 efekti ve geri alma
        p.locator('.tablo tr', has_text='Saha turunu').locator('select.durum-sec').select_option('doing'); haber(p, 'Durum güncellendi'); assert db[i['tur']]['durum'] == 'doing'
        kutu = p.get_by_role('checkbox', name='Personel dosyalarını düzenle:'); kutu.click(); p.get_by_text('Harika, görev tamamlandı!').wait_for(); assert db[i['dosya']]['durum'] == 'done' and p.locator('.efekt i').count() == 12 and kutu.get_attribute('aria-checked') == 'true'
        kutu.click(); bekle(p, "document.querySelectorAll('.tk[aria-checked=true]').length===1"); assert db[i['dosya']]['durum'] == 'new'
        p.get_by_role('checkbox', name='Arşiv kutularını say:').click(); haber(p, 'Görev kabul ve onaydan geçmeden tamamlanamaz')

        # KAR-055: detay yana yaslıyken listeden başka göreve geçilir; eklenmemiş öğe habersiz silinmez, pencerede tek Kapat görünür
        gorevAc = lambda ad: p.locator('.tablo .gorev-ad', has_text=ad).click(); gorevAc('Saha turunu'); detay = p.locator('dialog.detay'); dugme(detay, 'Sağa yasla').click(); assert detay.locator('[aria-label=Kapat]:visible').count() == 1
        p.fill('[data-odak=as-yeni]', 'Taslak öğe'); gorevAc('Arşiv kutularını'); p.get_by_text('Yazdığınız öğe silinsin mi?').wait_for(); dugme(p, 'Vazgeç').last.click(); assert p.input_value('[data-odak=d-baslik]').startswith('Saha') and p.input_value('[data-odak=as-yeni]') == 'Taslak öğe'
        p.fill('[data-odak=as-yeni]', ''); gorevAc('Arşiv kutularını'); bekle(p, "document.querySelector('[data-odak=d-baslik]').value.startsWith('Arşiv')"); assert dugme(detay, 'Eski yerine al').count() == 1; dugme(detay, 'Kapat').click(); detay.wait_for(state='detached')

        # Pano: tutamakla sürükleme, klavyeyle taşıma; kartın kendisinden sürüklenmez
        p.get_by_role('tab', name='Pano').click(); assert p.locator('.kol').count() == 5
        kart = lambda ad: p.locator('.pk', has_text=ad); kart('Saha turunu').hover(); hedef = p.locator('[data-birak=blocked]').bounding_box()
        def surukle(yer): k = yer.bounding_box(); p.mouse.move(k['x'] + 8, k['y'] + 8); p.mouse.down(); p.mouse.move(hedef['x'] + 60, hedef['y'] + 60, steps=6); p.mouse.up()
        n = len(gonderilen); surukle(kart('Saha turunu').locator('.pk-alt').first); assert len(gonderilen) == n
        surukle(kart('Saha turunu').locator('.tutamak')); p.locator('[data-birak=blocked] .pk', has_text='Saha turunu').wait_for(); assert db[i['tur']]['durum'] == 'blocked' and p.locator('.golge').count() == 0
        kart('Saha turunu').locator('.tutamak').focus(); p.keyboard.press('Enter'); p.get_by_role('menuitemradio', name='Devam ediyor').press('Enter'); p.locator('[data-birak=doing] .pk', has_text='Saha turunu').wait_for()
        assert 'Rotayı çiz' in kart('Saha turunu').inner_text()

        # Oluşturma penceresi (K16)
        dugme(p.locator('#ana'), 'Oluştur').click(); p.get_by_role('menuitem', name='Görev', exact=True).click(); f = p.locator('dialog.form'); assert p.evaluate('document.activeElement.id') == 'f-baslik'
        f.get_by_role('button', name='Kaydet').click(); assert f.locator('[role=alert]').inner_text() == 'Görev başlığı zorunlu.'
        # KAR-055: yana yaslanınca ya da küçülünce arkadaki liste kullanılır, yazılan durur; ikinci form açılmaz, ilki öne gelir
        p.fill('#f-baslik', 'Yeni liste'); dugme(f, 'Sağa yasla').click(); assert p.evaluate("!document.querySelector('dialog.form').matches(':modal')"); dugme(f, 'Küçült').click(); assert f.bounding_box()['height'] < 60
        dugme(p.locator('#ana'), 'Oluştur').click(); p.get_by_role('menuitem', name='Görev', exact=True).click(); assert p.locator('dialog.form').count() == 1 and p.input_value('#f-baslik') == 'Yeni liste' and f.bounding_box()['height'] > 400
        dugme(f, 'Kapat').click(); p.get_by_text('Yazdıklarınız silinsin mi?').wait_for(); dugme(p, 'Vazgeç').last.click(); p.once('dialog', lambda x: (olay.append(x.type), x.dismiss())); olay = []; p.locator('.mk-ana, a[href="/panel"]').first.dispatch_event('click'); p.wait_for_timeout(200); assert olay == ['beforeunload'], olay; dugme(f, 'Eski yerine al').click(); assert p.evaluate("document.querySelector('dialog.form').matches(':modal')")
        p.fill('#f-baslik', 'Yeni liste hazırla'); f.get_by_role('button', name='Kaydet').click(); assert f.locator('[role=alert]').inner_text() == 'Kategori seçin.'
        p.select_option('#f-modul', IK); p.locator('#f-kime').select_option(MEI, force=True); p.select_option('#f-oncelik', 'critical'); assert 'Mei Nakamura başka birimden. Görev “Kabul bekliyor” olarak gider; Kritik olduğu için ekip amirinin, ekibi yoksa birim yöneticisinin onayı da istenir.' in f.inner_text()
        p.locator('#f-kime').select_option(BEN, force=True); assert 'başka birimden' not in f.inner_text(); f.get_by_role('button', name='Kaydet').click(); assert 'Son tarih zorunlu.' == f.locator('[role=alert]').inner_text()
        p.fill('#f-son-0', '.'.join(reversed(gun(5).split('-')))); p.fill('#f-yeni', 'İlk adım'); p.keyboard.press('Enter'); ariza['PUT .*kayit'] = (503, {}); f.get_by_role('button', name='Kaydet').click(); bekle(p, "document.querySelector('dialog.form [role=alert]').textContent.startsWith('İşlem tamamlanamadı')"); assert p.input_value('#f-baslik') == 'Yeni liste hazırla'
        ariza.clear(); f.get_by_role('button', name='Kaydet').click(); haber(p, 'Görev eklendi'); d = gonderilen[-1][2]; assert (d['baslik'], d['kime'], d['son'], d['oncelik'], d['asamalar']) == ('Yeni liste hazırla', None, gun(5), 'critical', [{'ad': 'İlk adım'}]), d
        p.locator('.pk', has_text='Yeni liste hazırla').wait_for(); assert p.locator('dialog.form').count() == 0

        # Detay ve ilerleme şeridi (K19), aşamalar, geçmiş; yazılan alan başka kayıtla silinmez
        kart('Saha turunu').locator('.gorev-ad').click(); t = p.locator('dialog.detay'); assert '#gorev-' + i['tur'] in p.url and '%50' in t.inner_text() and '1/2 aşama tamamlandı' in t.inner_text(); t.get_by_text('görevi oluşturdu').wait_for()
        t.get_by_role('button', name='Görevi tamamla').click(); assert '1 aşama bitmedi. Yine de tamamlansın mı?' in t.inner_text(); dugme(t, 'Vazgeç').click()
        nt = t.get_by_role('textbox', name='Notlar'); nt.fill('Yarım kalan yazı'); t.get_by_role('checkbox', name='Ekibi bildir tamamlandı').click(); t.get_by_text('Tüm aşamalar tamamlandı.').wait_for(); assert nt.inner_text() == 'Yarım kalan yazı'
        p.keyboard.press('Tab'); p.wait_for_timeout(300); t.get_by_label('Yeni öğe').fill('Son adım'); p.keyboard.press('Enter'); bekle(p, "document.querySelectorAll('.det .kl-r').length===3"); assert [a['ad'] for a in db[i['tur']]['asamalar']] == ['Rotayı çiz', 'Ekibi bildir', 'Son adım'] and db[i['tur']]['asamalar'][0]['bitti']
        dugme(t, 'Son adım: yukarı taşı').click(); bekle(p, "document.querySelectorAll('.det .kl-n')[1].value==='Son adım'"); t.get_by_label('Öncelik').select_option('low'); p.wait_for_timeout(200); assert db[i['tur']]['oncelik'] == 'low'
        dugme(t, 'Sabitle').click(); dugme(t, 'Sabitlendi').wait_for(); p.keyboard.press('Escape'); assert p.locator('dialog.detay').count() == 0 and '#gorev' not in p.url and p.locator('#m-sabit').get_by_role('button', name='Saha turunu planla').count() == 1 and p.evaluate("document.activeElement.className") == 'gorev-ad'

        # Kabul ve onay: gerekçesiz geri çevrilemez
        menu(p, 'Kabul ve onay').click(); assert [x.split('\n')[0].strip() for x in p.locator('main h2').all_inner_texts()] == ['Tamamlama onayımı bekleyenler 1', 'Onaya gönderdiklerim 0', 'Kabulümü bekleyenler 1', 'Amir onayımı bekleyenler 0', 'Ekibime başka birimden gelenler 0', 'Verdiğim, yanıt bekleyenler 0', 'Geri çevrilenler 0']
        dugme(p, 'Geri gönder').click(); q = p.locator('dialog.ui-dialog'); dugme(q, 'Gönder').click(); p.get_by_text('Gerekçe yazmadan gönderilemez.').wait_for(); p.locator('dialog.ui-dialog textarea').fill('İmza eksik'); dugme(p.locator('dialog.ui-dialog'), 'Gönder').click(); haber(p, 'Görev Ren Tanaka kişisine geri gönderildi'); assert db[i['onay']]['donus']['gerekce'] == 'İmza eksik'
        dugme(p, 'Kabul et').click(); haber(p, 'Görev kabul edildi'); assert db[i['kabul']]['kabul'] == 'kabul' and menu(p, 'Kabul ve onay').locator('em').inner_text() == '0'

        # Zil ve bildirimler
        p.locator('#ust .zl').click(); z = p.locator('.zl-pen'); z.get_by_text('Mei Nakamura size “Arşiv kutularını say” görevini verdi · kabulünüz bekleniyor').wait_for(); assert z.locator('.zl-sat').count() == 3 and p.locator('#zil,.zil-kutu').count() == 0 and z.get_by_role('switch', name='Yalnız bu modül').count() == 1
        z.locator('.zl-nok').first.click(); p.locator('#ust .zl-say', has_text='2').wait_for(); p.wait_for_timeout(300); assert menu(p, 'Bildirimler').locator('em').inner_text() == '2'; z.locator('.zl-nok').first.click(); p.locator('#ust .zl-say', has_text='3').wait_for(); p.keyboard.press('Escape'); z.wait_for(state='detached')
        menu(p, 'Bildirimler').click(); p.get_by_text('3 okunmamış bildirim.').wait_for(); p.get_by_role('button', name='Süresi geçti').click(); assert p.locator('main .b-satir').count() == 1; dugme(p, 'Okundu say').click(); p.get_by_text('2 okunmamış bildirim.').wait_for(); dugme(p, 'Okunmadı yap').click(); p.get_by_text('3 okunmamış bildirim.').wait_for()
        dugme(p, 'Tümünü okundu say').click(); p.get_by_text('0 okunmamış bildirim.').wait_for(); p.locator('#ust .zl-tik').wait_for()

        # Arşiv ve çöp kutusu: yalnız geri alma, kalıcı silme yok
        menu(p, 'Tüm görevler').click(); kart('Koçan sayımı').locator('.gorev-ad').click(); dugme(p, 'Arşivle').click(); haber(p, 'Görev arşivlendi'); dugme(p, 'Arşivden çıkar').wait_for(); p.keyboard.press('Escape'); assert kart('Koçan sayımı').count() == 0
        menu(p, 'Arşiv').click(); kart('Koçan sayımı').wait_for(); menu(p, 'Tüm görevler').click(); dugme(p, 'Yeni liste hazırla: görev seçenekleri').click(); p.get_by_role('menuitem', name='Sil').click(); dugme(p.locator('dialog'), 'Sil').click(); haber(p, 'Çöp kutusuna taşındı')
        menu(p, 'Çöp kutusu').click(); p.get_by_text('1 görev. Geri alabilirsiniz.').wait_for(); assert 'Kalıcı' not in p.inner_text('body') and 'boşalt' not in p.inner_text('main'); p.get_by_role('button', name='geri al').click(); p.get_by_text('Çöp kutusu boş').wait_for()

        # Bugün: selamlama, hızlı satır, öneri
        menu(p, 'Bugün').click(); assert 'görev tamamlandı' in p.inner_text('.bugun'); p.fill('#bugun-yeni', 'Çay molası planı'); p.keyboard.press('Enter'); haber(p, 'Eklendi: Çay molası planı'); assert gonderilen[-1][2]['son'] == gun(0) and p.input_value('#bugun-yeni') == ''; dugme(p, "Bugün'e ekle").first.click(); haber(p, 'Bugün listesine eklendi'); assert db[i['dosya']]['kisisel']['bugun']

        # Başka yerde değişen kayıt: uyarı ve güncel hâl
        menu(p, 'Tüm görevler').click(); p.get_by_role('tab', name='Liste').click(); db[i['html']].update(version=9, baslik='Değişen başlık'); p.get_by_role('checkbox', name='başlık:').click(); haber(p, 'başka bir yerde değişti'); p.locator('.tablo .gorev-ad', has_text='Değişen başlık').wait_for()

        # Boş, hata, yetkisiz ve doğrudan bağlantı
        db.clear(); hesap.clear(); ac(p); p.get_by_text('Bu listede görev yok').wait_for()
        ariza['GET .*/gorevler$'] = (503, {'error': 'x'}); ac_ = p.goto(SAYFA); p.get_by_text('Görevler yüklenemedi').wait_for(); ariza.clear(); dugme(p, 'Tekrar dene').click(); p.get_by_text('Yaklaşan görevler').wait_for(); assert p.locator('#ana').get_by_text('Açık görev yok.').count() == 2
        ariza['secenekler'] = (403, {'error': 'Bu işlem için personel kaydı gerekli'}); p.goto(SAYFA); p.get_by_text('Bu işlem için personel kaydı gerekli. Gerekliyse sistem yöneticinize başvurun.').wait_for(); assert p.get_by_role('link', name='Benim Sayfam').count() == 2
        ariza.clear(); ariza['context'] = (401, {}); p.goto(SAYFA); p.get_by_role('link', name='Giriş yap').wait_for(); ariza.clear(); i = tohum(); p.goto('about:blank'); ac(p, '#gorev-' + i['tur']); p.locator('dialog.detay').wait_for(); p.goto('about:blank'); p.goto(SAYFA + '&yeni=1'); p.locator('dialog.form').wait_for(); assert 'yeni=1' not in p.url

        # GRV-K29: ana menüdeki bölüm bağlantıları doğru ekranı açar, adresten silinir; bilinmeyen bölüm Panel'de kalır
        for bl, odak in (('bugun', 'm-bugun'), ('hepsi', 'm-hepsi'), ('takvim', 'm-tak'), ('gelen', 'm-gelen'), ('ekip', 'm-ekip'), ('onay', 'm-onay'), ('rapor', 'm-rapor'), ('yok', 'm-panel'), ('constructor', 'm-panel')):
            p.goto('about:blank'); p.goto(SAYFA + '#bolum-' + bl); p.locator(f'[data-odak={odak}][aria-current]').wait_for(state='attached'); assert '#' not in p.url, p.url
        p.evaluate("location.hash='#bolum-ekip'"); p.locator('[data-odak=m-ekip][aria-current]').wait_for(state='attached')

        # Ortak kabuk: KAR-051 logo, KAR-052 üst şerit (zil en sağda), KAR-039 kalp düğmesi
        i = tohum(); p.goto('about:blank'); ac(p); p.locator('.mrk-alt').wait_for(); assert p.locator('#menu .brand').get_attribute('aria-label') == 'AIDEXA CORE: ana sayfaya git' and dugme(p, 'Logomuzun anlamı').is_visible() and p.get_by_role('link', name='Ana Sayfaya dön').is_visible() and p.get_by_role('link', name='Benim Sayfam').is_visible()
        dugme(p, 'Kullanım kılavuzu').wait_for(); x = [e.bounding_box()['x'] for e in (p.locator('[data-us=yenilik]'), p.locator('[data-us=kilavuz]'), p.locator('#ust .zl'))]; assert x == sorted(x) and p.locator('#ust .zl').bounding_box()['x'] > 1180, x; p.locator('[data-us=kilavuz]').hover(); assert p.inner_text('.us-ad') == 'Kullanım kılavuzu'
        p.locator('[data-us=gorev]').click(); p.locator('dialog.form').wait_for(); p.keyboard.press('Escape'); p.locator('#menu').hover(); dugme(p, 'Menüyü daralt').click(); bekle(p, "document.querySelector('#menu').offsetWidth===68&&document.querySelector('.govde').getBoundingClientRect().left===68"); assert menu(p, 'Acil İşler').get_attribute('title') == 'Acil İşler' and p.locator('#menu').evaluate('e=>e.scrollWidth<=e.clientWidth'); menu(p, 'Acil İşler').click(); assert p.inner_text('h1').startswith('Acil İşler')
        dugme(p, 'Menüyü aç').last.click(); bekle(p, "document.querySelector('#menu').offsetWidth===260"); menu(p, 'Tüm görevler').click()

        # Hızlı ekleme: sözcükler alanlara dönüşür, belirsiz kişi sessizce geçilmez
        coz = lambda s, bugun='2026-12-28': p.evaluate("async ([s,b])=>(await import('/panel/people-v1/gorevler/dosya/hizli.js')).coz(s,b)", [s, bugun])
        for s, baslik, tarih, saat, onc, et, kim in [('yarın 10:00 rapor hazırla #Rapor acil', 'Rapor hazırla', '2026-12-29', '10:00', 'urgent', ['Rapor'], None), ('kritik sayım 05.01 saat 9.30 @ren', 'Sayım', '2027-01-05', '09:30', 'critical', [], REN), ('PAZARTESİ günü İlan as #a #b', 'İlan as', '2027-01-04', '', 'normal', ['a', 'b'], None),
                                                       ("mei nakamura'ya öbür gün evrak ver düşük", 'Evrak ver', '2026-12-30', '', 'low', [], MEI), ('ay sonu 31.02 raporu', '31.02 raporu', '2026-12-31', '', 'normal', [], None), ('haftaya bugünkü liste', 'Bugünkü liste', '2027-01-04', '', 'normal', [], None), ('Ren için not', 'Ren için not', '', '', 'normal', [], None)]:
            r = coz(s); assert (r['baslik'], r['tarih'], r['saat'], r['oncelik'], r['etiket'], (r['kisi'] or {}).get('key')) == (baslik, tarih, saat, onc, et, kim), r
        assert 'bulunamadı' in coz('@yok iş')['hata'] and 'birden çok' in p.evaluate("async()=>(await import('/panel/people-v1/gorevler/dosya/hizli.js')).coz('@ren iş','2026-12-28',[{key:'1',ad:'Ren Sato'},{key:'2',ad:'Ren Mori'}])")['hata']
        p.locator('#hz').press_sequentially('yarın 14:00 <i>dolap</i> say #Depo @ren kritik'); on = p.inner_text('#hz-on'); assert all(k in on for k in ('<i>dolap</i> say', '14:00', 'Kritik', 'Ren Tanaka', 'Depo')) and p.locator('#hz-on i').count() == 0; p.keyboard.press('Enter'); haber(p, 'Eklendi: <i>dolap</i> say')
        v = gonderilen[-1][2]; assert (v['kime'], v['son'], v['saat'], v['oncelik'], v['etiketler'], v['hizli']) == (REN, gun(1), '14:00', 'critical', ['Depo'], True) and p.input_value('#hz') == '' and p.evaluate('document.activeElement.id') == 'hz'; k = len(gonderilen); p.fill('#hz', 'acil'); p.keyboard.press('Enter'); haber(p, 'Görev adı yazın'); assert len(gonderilen) == k; p.fill('#hz', '')

        # Kendi grupları: ekleme, satırdan görev, taşıma, Bitti grubu, silme
        p.get_by_label('Grupla').select_option('ozel'); dugme(p, 'Yeni grup ekle').click(); p.keyboard.press('Enter'); haber(p, 'Grup adı girin'); p.fill('#yg-ad', 'Bu ay'); p.keyboard.press('Enter'); haber(p, 'Grup eklendi'); gruplar.append(dict(id=str(uuid4()), ad='Bitti', renk='#2e9e5b', sira=9, bitti=True)); p.wait_for_timeout(700); ac(p); assert p.get_by_label('Grupla').input_value() == 'ozel'  # seçim hesaptan geldi
        e = p.get_by_label('Bu ay grubuna görev ekle'); e.fill('Raf etiketi bas'); e.press('Enter'); haber(p, 'Görev eklendi: Raf etiketi bas'); raf = next(x for x in db.values() if x['baslik'] == 'Raf etiketi bas'); assert raf['kisisel']['grup'] == gruplar[0]['id'] and p.evaluate("document.activeElement.className") == 'sat-ekle'
        dugme(p, 'Raf etiketi bas: görev seçenekleri').click(); p.get_by_role('menuitemradio', name='Bitti').click(); p.get_by_text('Harika, görev tamamlandı!').wait_for(); assert raf['durum'] == 'done' and raf['kisisel']['grup'] == gruplar[1]['id']
        p.locator('.gorev-ad', has_text='Raf etiketi bas').click(); t = p.locator('dialog.detay'); t.locator('[data-odak=d-grup]').select_option(''); haber(p, 'Görev taşındı'); assert raf['durum'] == 'new' and raf['kisisel']['grup'] is None; p.keyboard.press('Escape')
        dugme(p, 'Bu ay grubunu sil').click(); dugme(p.locator('dialog'), 'Sil').click(); haber(p, 'Grup silindi'); assert [x['ad'] for x in gruplar] == ['Bitti']; p.get_by_label('Grupla').select_option('durum')

        # K12 toplu seçim: kare kutu yuvarlaktan ayrı; kurala takılan görev neden değişmediği yazılır
        kare = lambda ad: p.get_by_role('checkbox', name='Toplu işlem için seç: ' + ad); s = kare('Saha turunu planla'); assert s.evaluate("e=>getComputedStyle(e).borderRadius") != '50%' and p.locator('.toplu').count() == 0; s.check(); kare('Arşiv kutularını say').check(); assert '2 görev seçili' in p.inner_text('.toplu') and db[i['tur']]['durum'] == 'new'
        p.locator('.toplu').get_by_label('Durum').select_option('doing'); haber(p, '1 görev güncellendi (durum: Devam ediyor) · 1 görev değişmedi'); assert db[i['tur']]['durum'] == 'doing' and db[i['kabul']]['durum'] == 'new'
        p.locator('.toplu').get_by_label('Öncelik').select_option('low'); bekle(p, "document.querySelector('#bildirim-serit').textContent.includes('öncelik: Düşük')"); dugme(p, 'Görünenlerin tümünü seç').click(); assert f"{p.locator('.tablo .gorev-ad').count()} görev seçili" in p.inner_text('.toplu'); dugme(p, 'Seçimi temizle').click(); assert p.locator('.toplu').count() == 0
        kare('Raf etiketi bas').check(); dugme(p, 'Çöpe taşı').click(); dugme(p.locator('dialog'), 'Çöpe taşı').click(); haber(p, 'çöp kutusuna taşındı'); assert raf['durum'] == 'cancelled' and p.locator('.toplu').count() == 0; kare('Saha turunu planla').check(); menu(p, 'Acil İşler').click(); assert p.locator('.toplu').count() == 0; menu(p, 'Tüm görevler').click()

        # Biçimli not: yapıştırılan ve kayıtlı içerik temizlenir; dosya ve bağlantı
        # Yapıştırılan HTML yalnız DOMParser'ın canlı olmayan belgesinde ayrıştırılır (not.js). Bazı Chromium sürümleri o belgedeki onclick/onerror için de aşağıdaki iletiyi yazar; yalnız bu adımda beklenir.
        p.locator('.gorev-ad', has_text='Saha turunu').click(); nt = t.get_by_role('textbox', name='Notlar'); nt.click(); dugme(t, 'Kalın').click(); p.keyboard.type('Önemli'); dugme(t, 'Kalın').click(); p.keyboard.type(' not')
        yapistirma.append(1); p.evaluate('''()=>{const d=new DataTransfer();d.setData('text/html','<p onclick="x()">Metin <img src=x onerror="window.kotu=1"><script>window.kotu=1</script><a href="javascript:alert(1)">kötü</a> <a href="https://ornek.test/a">iyi</a></p>');document.activeElement.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true}))}''')
        p.keyboard.press('Tab'); bekle(p, "document.querySelector('.det .ned-alan a')!==null"); p.wait_for_timeout(300); v = json.dumps(db[i['tur']]['notlar'], ensure_ascii=False); assert '"e": "b"' in v and 'https://ornek.test/a' in v and 'javascript' not in v and 'img' not in v and 'kotu' not in v, v; yapistirma.clear(); assert p.evaluate('window.kotu') is None and nt.locator('img,script,[onclick],[onerror]').count() == 0; assert 'Önemli not' in db[i['tur']]['aciklama']
        nt.click(); p.keyboard.press('Control+A'); dugme(t, 'Vurgula').click(); assert nt.locator('mark').count() == 1; p.keyboard.press('Escape'); p.locator('dialog.detay').wait_for(state='detached'); assert '"mark"' in json.dumps(db[i['tur']]['notlar'])
        db[i['tur']].update(version=50, notlar=[{'e': 'script', 'c': ['window.kotu=1']}, {'e': 'a', 'h': 'javascript:alert(1)', 'c': ['bağ']}, {'e': 'b', 'c': ['<img src=x onerror=x>']}]); ac(p); p.locator('.gorev-ad', has_text='Saha turunu').click(); nt.wait_for(); assert nt.locator('a,img,script').count() == 0 and '<img src=x' in nt.inner_text() and p.evaluate('window.kotu') is None
        t.get_by_text('Dosya eklenmedi').wait_for(); t.get_by_label('Dosya bağlantısı').fill('javascript:x'); dugme(t, 'Bağlantı ekle').last.click(); haber(p, 'Bağlantı https:// ile başlamalı'); t.get_by_label('Dosya bağlantısı').fill('https://ornek.test/b'); dugme(t, 'Bağlantı ekle').last.click(); a = t.get_by_role('link', name='https://ornek.test/b'); a.wait_for(); assert a.get_attribute('rel') == 'noopener noreferrer'
        f = t.locator('input[type=file]'); f.set_input_files({'name': 'a.html', 'mimeType': 'text/html', 'buffer': b'x'}); haber(p, 'Yalnız PDF, JPEG ve PNG'); f.set_input_files({'name': 'b.pdf', 'mimeType': 'application/pdf', 'buffer': b'0' * 716801}); haber(p, 'en çok 700 KB'); f.set_input_files({'name': 'Tutanak.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4'}); t.get_by_role('link', name='Tutanak.pdf').wait_for(); assert gonderilen[-1][2] == {'ad': 'Tutanak.pdf', 'icerik': 'JVBERi0xLjQ='}
        dugme(t, 'Tutanak.pdf: dosyayı kaldır').click(); dugme(p.locator('dialog.ui-dialog'), 'Kaldır').click(); haber(p, 'Dosya kaldırıldı'); assert len(dosyalar[i['tur']]) == 1; p.keyboard.press('Escape')

        # Seçimler hesapta saklanır, tarayıcıya yazılmaz
        p.get_by_role('tab', name='Pano').click(); p.locator('#menu').get_by_role('button', name='Akıllı listeler: alt listeyi kapat').click(); bekle(p, 'true'); p.wait_for_timeout(700); assert hesap['gorunum'] == 'pano' and hesap['menu'] == {'m-akilli': False} and hesap['son'][0] == i['tur']; ac(p); assert p.locator('.pano').count() == 1 and not p.locator('#m-akilli').is_visible() and p.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('aidexa-gorevler')).length") == 0
        tohum()

        # Görev takvimi: görünümler, sürükleme, tutamak menüsü, birlikte taşıma, tarihsizler, renk; seçimler hesapta
        i = tohum(); uc = g('Üç günlük eğitim', baslangic=gun(8), son=gun(10)); saatli = g('Saatli toplantı', son=gun(0), saat='09:00', bitis='10:30'); p.goto('about:blank'); ac(p)
        alt = p.get_by_role('navigation', name='Takvim görünümleri'); gorunum = lambda ad: dugme(alt, ad).click(); hucre = lambda n: p.locator(f'[data-birak="{gun(n)}"]').first; cip = lambda ad, yer='.tv-ana': p.locator(yer + ' .tv-t', has_text=ad).first
        kutu_ = alt.bounding_box(); assert kutu_['x'] >= 260 and abs(kutu_['x'] + kutu_['width'] / 2 - 770) < 2, kutu_
        def tasi(kaynak, hedef):
            kaynak.scroll_into_view_if_needed(); kaynak.hover(); s = kaynak.locator('.tv-tut').first.bounding_box(); p.mouse.move(s['x'] + s['width'] / 2, s['y'] + s['height'] / 2); p.mouse.down(); p.mouse.move(s['x'] + 20, s['y'] + 20, steps=3)
            for _ in range(60):  # hedef ekranda değilse kenara yaklaşınca sayfa kayar
                k = hedef.bounding_box()
                if 70 < k['y'] + 12 < 830: break
                p.mouse.move(400, 895 if k['y'] > 0 else 5); p.wait_for_timeout(15); p.mouse.move(402, 896 if k['y'] > 0 else 4)
            p.mouse.move(k['x'] + k['width'] / 2, k['y'] + 12, steps=4); assert hedef.evaluate("e=>e.classList.contains('uzerinde')"); p.mouse.up(); p.locator('.golge').wait_for(state='detached')
        menu(p, 'Görev takvimi').click(); p.locator('.tv-ay').wait_for(); assert menu(p, 'Görev takvimi').get_attribute('aria-current') == 'page' and dugme(alt, 'Ay').get_attribute('aria-current') == 'page'
        gorunum('Çok haftalık'); assert p.locator('.tv-c:not(.tv-on)').count() == 14 and p.locator('.tv-c.bu-gun').count() == 1; bekle(p, 'true'); p.wait_for_timeout(600); assert hesap['takvim'] == 'cokhafta'
        dugme(p, 'Sonraki').click(); assert p.locator('.tv-c.bu-gun').count() == 0; p.locator('[data-odak=tv-bg]').click(); assert p.locator('.tv-c.bu-gun').count() == 1
        gorunum('Çok günlü'); assert p.locator('.tv-gun').count() == 4; tasi(cip('Saha turunu'), p.locator(f'[data-birak="{gun(2)}T11:00"]')); haber(p, 'olarak değişti'); assert (db[i['tur']]['son'], db[i['tur']]['saat']) == (gun(2), '11:00')
        tasi(cip('Saatli toplantı'), p.locator(f'[data-birak="{gun(1)}T14:00"]')); bekle(p, "document.querySelectorAll('.tv-b').length===2&&document.querySelector('.tv-ana').innerText.includes('14:00–15:30')"); s = db[saatli]; assert (s['son'], s['saat'], s['bitis']) == (gun(1), '14:00', '15:30') and '14:00–15:30' in cip('Saatli toplantı').inner_text()
        n = len(gonderilen); k = cip('Saatli toplantı'); k.hover(); s = k.locator('.tv-tut').bounding_box(); p.mouse.move(s['x'] + 5, s['y'] + 5); p.mouse.down(); p.mouse.move(s['x'] + 60, s['y'] + 60, steps=4); p.keyboard.press('Escape'); p.mouse.up(); assert p.locator('.golge').count() == 0 and len(gonderilen) == n
        k.locator('.tv-tut').focus(); p.keyboard.press('Enter'); p.get_by_role('menuitem', name='1 hafta ileri al').press('Enter'); haber(p, 'olarak değişti'); assert db[saatli]['son'] == gun(8)
        cip('Saha turunu').locator('.tv-ad').click(modifiers=['Control'])
        assert '1 görev seçili' in p.inner_text('.tv-sec') and p.locator('dialog').count() == 0; cip('Saha turunu').locator('.tv-ad').click(modifiers=['Control']); assert p.locator('.tv-sec').count() == 0
        b_ = dugme(p, 'Tarihsiz (1)'); b_.click(); tasi(p.locator('.tv-ts', has_text='<b>Kalın</b>'), p.locator(f'.tv-tum[data-birak="{gun(3)}"]')); haber(p, 'olarak değişti'); assert db[i['html']]['son'] == gun(3) and p.locator('.acilir').count() == 0
        cip('<b>Kalın</b>').locator('.tv-ad').click(modifiers=['Control']); cip('Saha turunu').locator('.tv-ad').click(modifiers=['Control']); assert '2 görev seçili' in p.inner_text('.tv-sec'); tasi(cip('Saha turunu'), p.locator(f'.tv-tum[data-birak="{gun(1)}"]')); haber(p, '2 görev '); assert db[i['html']]['son'] == db[i['tur']]['son'] == gun(1)
        tasi(cip('<b>Kalın</b>'), p.locator('[data-birak=yok] h2').locator('..')); haber(p, 'Tarih kaldırıldı'); assert db[i['html']]['son'] is None
        gorunum('Gün'); assert p.locator('.tv-gun').count() == 1; gorunum('Hafta'); assert p.locator('.tv-gun').count() == 7; gorunum('Yıl'); assert p.locator('.tv-yil .kart').count() == 12; p.locator('.tv-yil .kart').nth(1).click(); assert p.inner_text('.tv-ust h1').startswith('Şubat ')
        gorunum('Gündem'); p.get_by_text('Gösterilecek görev yok.').wait_for(); p.locator('[data-odak=tv-bg]').click(); gorunum('Çok haftalık'); dugme(p, 'Diğer seçenekler').click(); p.get_by_role('menuitemradio', name='Duruma göre').click(); assert cip('Saha turunu').evaluate("e=>getComputedStyle(e).getPropertyValue('--c').trim()") == '#e4d9ff'
        n = p.locator('.tv-s').count(); p.locator('[data-odak=tv-so]').click(); assert n + p.locator('.tv-s').count() == 3; p.locator('[data-odak=tv-bg]').click(); assert p.locator('.tv-dn').count() == 2 and 'Devam ediyor: 1' in p.locator('.tv-dn svg').first.get_attribute('aria-label')
        dugme(p, '.'.join(reversed(gun(1).split('-'))) + ' için görev ekle').click(); assert p.input_value('#f-son-0') == '.'.join(reversed(gun(1).split('-'))); p.keyboard.press('Escape')

        # Detay: takvim rengi, yineleme, hatırlatıcı; yinelenen görevin kopyası listeye gelir
        cip('Saha turunu').locator('.tv-ad').click(); t = p.locator('dialog.detay'); dugme(t, 'Takvim rengi: Yeşil').click(); bekle(p, "document.querySelector('[data-odak=d-renk-bbf7d0]').getAttribute('aria-pressed')==='true'"); assert db[i['tur']]['renk'] == '#bbf7d0'
        y = t.locator('[data-odak=d-yineleme]'); y.select_option('haftaici'); t.get_by_text('Pazartesi–Cuma her gün').wait_for(); y.select_option('ozel'); s = t.get_by_label('Yineleme aralığı'); s.fill('3'); s.press('Tab'); p.wait_for_timeout(300); t.get_by_label('Yineleme birimi').select_option('ay'); p.wait_for_timeout(300); assert db[i['tur']]['yineleme'] == 'ozel:3:ay'
        s = t.get_by_label('Hatırlatıcı'); s.fill('2020-01-01T10:00'); s.press('Tab'); s.evaluate('e=>e.blur()'); haber(p, 'Hatırlatıcı geçmiş bir zamana kurulamaz'); s.fill(gun(1) + 'T08:30'); s.evaluate('e=>e.blur()'); haber(p, 'Hatırlatıcı kuruldu'); assert db[i['tur']]['kisisel']['hatirlatici'] == gun(1) + 'T08:30'
        yinelenen['id'] = i['tur']; p.keyboard.press('Escape'); p.locator('dialog.detay').wait_for(state='detached'); p.get_by_role('checkbox', name='Saha turunu planla:').first.click(); bekle(p, "[...document.querySelectorAll('.tv-kart')].filter(e=>e.textContent.includes('Saha turunu')).length===1")

        # Öncelik matrisi: kutular, sürükleme ve klavye, hazır alanlı ekleme, sekme ve sıralama hesapta
        i = tohum(); p.goto('about:blank'); ac(p); dugme(alt, 'Matris').click(); mx = lambda n: p.locator('.mx-q').nth(n); assert [x.inner_text() for x in p.locator('.mx-q h2').all()] == ['Hemen yap', 'Planla', 'Devret', 'Sonraya bırak'] and 'Personel dosyalarını' in mx(0).inner_text() and 'Koçan' not in p.inner_text('.mx')
        kart = lambda ad: p.locator('.mx-k', has_text=ad); tasi(kart('Saha turunu'), mx(1)); haber(p, '→ Planla · öncelik Acil · son tarih'); assert (db[i['tur']]['oncelik'], db[i['tur']]['son']) == ('urgent', gun(14)); mx(1).locator('.mx-k', has_text='Saha turunu').wait_for()
        kart('Saha turunu').locator('.tv-tut').focus(); p.keyboard.press('Enter'); p.get_by_role('menuitemradio', name='Devret').press('Enter'); haber(p, '→ Devret'); assert (db[i['tur']]['oncelik'], db[i['tur']]['son']) == ('normal', gun(3))
        dugme(p, 'Planla kutusuna görev ekle').click(); assert p.input_value('#f-oncelik') == 'urgent' and p.input_value('#f-son-0') == '.'.join(reversed(gun(14).split('-'))); p.keyboard.press('Escape')
        dugme(p, 'Hemen yap görevlerini son tarihe göre sırala').click(); p.locator('[aria-label="Matris birim sekmeleri"] button').nth(1).click(); p.wait_for_timeout(700); assert hesap['matSira'] == {'0': 'artan'} and hesap['matSekme'].startswith(A); mx(3).locator('summary').click(); assert 'Boş zamanınızda bakın' in mx(3).inner_text()
        dugme(p, 'Hızlı görünümleri kapat').click(); assert p.evaluate('document.activeElement.textContent') == 'Görünümler' and alt.count() == 0; p.wait_for_timeout(700); ac(p); dugme(p, 'Hızlı görünümleri aç').click(); alt.wait_for()

        # Panel: ekran bununla açılır; kutular, birim kartı, kart seçimi ve sırası hesapta
        i = tohum(); p.goto('about:blank'); p.goto(SAYFA); p.locator('.pn-stat').first.wait_for(); ana = p.locator('#ana'); assert p.inner_text('h1') == 'Panel' and menu(p, 'Panel').get_attribute('aria-current') == 'page'
        kutular = lambda: [x.inner_text() for x in p.locator('.pn-stat b').all()]; assert kutular() == ['5', '1', '1', '1'], kutular(); bas = lambda: [x.inner_text() for x in ana.locator('.pn-k h2').all()]
        assert bas() == ['Birimlere göre tamamlanma', 'Yaklaşan görevler', 'Zamana göre tamamlanma (son 30 gün)', 'Modüle göre açık görevler', 'Ekibime başka birimden gelen görevler'], bas()
        kutu = p.locator('.pn-birim .pn-kutu'); assert kutu.locator('.soluk').all_inner_texts() == ['1/5 tamam · 4 açık · 1 gecikmiş · 1 acil', '0/1 tamam · 1 açık'] and p.locator('.cember.h96').text_content() == '%17'
        p.locator('[aria-label="Panel birim sekmeleri"] button').nth(2).click(); ana.get_by_text('Paneldeki tüm kartlar yalnız').wait_for(); assert kutular() == ['1', '0', '0', '0']
        p.locator('.pn-stat').first.click(); assert p.inner_text('h1').startswith('Tamamlanmamış') and p.locator('.tablo .gorev-ad').all_inner_texts() == ['Saha turunu planla']; menu(p, 'Panel').click(); p.locator('[aria-label="Panel birim sekmeleri"] button').first.click()
        p.locator('.pn-stat').nth(3).click(); assert p.locator('.tablo .gorev-ad').all_inner_texts() == ['Koçan sayımı']; menu(p, 'Panel').click(); kutu.nth(1).click(); assert p.inner_text('h1').startswith('İSG') and p.locator('.tablo .gorev-ad').all_inner_texts() == ['Saha turunu planla']; menu(p, 'Panel').click()
        dugme(p, 'Kartlar').click(); d = p.locator('dialog.ui-dialog'); assert d.locator('.pn-kutu').count() == 13 and d.locator('[aria-pressed=true]').count() == 7; d.get_by_role('button', name='Bana atanan görevler').click(); d.get_by_role('button', name='İstatistikler').click(); d.get_by_role('button', name='Durum dağılımı').press('Enter'); assert d.locator('[aria-pressed=true]').count() == 8; dugme(d, 'Tamam').click()
        assert p.evaluate("document.activeElement.dataset.odak") == 'pn-kartlar' and p.locator('.pn-stat').count() == 0 and 'Bana atanan görevler' in bas() and ana.get_by_role('img', name='Başlatılmadı: 3, Devam ediyor: 1, Takılı: 0, Onay bekliyor: 1, Tamamlandı: 1').count() == 1
        p.locator('.pn-tut[data-odak=pt-yak]').focus(); p.keyboard.press('Enter'); p.get_by_role('menuitem', name='Yukarı taşı').press('Enter'); assert bas()[:2] == ['Yaklaşan görevler', 'Birimlere göre tamamlanma']; ana.locator('.pn-bb .ui-toggle').first.click(); p.wait_for_timeout(700)
        assert hesap['panelSira'][:3] == ['stat', 'yuzde', 'yak'] and 'stat' not in hesap['panelKart'] and hesap['panelKapali'] == [A] and hesap['panelSekme'] == ''; p.goto('about:blank'); p.goto(SAYFA); p.locator('.pn-k').first.wait_for(); assert bas()[0] == 'Yaklaşan görevler' and not kutu.first.is_visible()
        # 1000 kaydı aşan listede kutular sunucunun tam sayılarını gösterir
        hesap.clear(); devami.append('biten'); ozet.append(dict(birim=A, modul=IK, acik=4, acil=1, gecikmis=1, tamam=2400)); p.goto('about:blank'); p.goto(SAYFA); p.locator('.pn-stat').first.wait_for(); assert kutular() == ['4', '1', '1', '2400'] and 'ilk 1000' in p.inner_text('.not-serit'); devami.clear(); ozet.clear()
        # Veritabanı hazır değil: ayrı durum, eski ekrana dokunulmaz
        ariza['secenekler'] = (503, {'error': 'Görevler bu sunucuda henüz hazır değil', 'code': 'hazir_degil'}); p.goto('about:blank'); p.goto(SAYFA); p.get_by_role('heading', name='Görevler henüz hazır değil').wait_for(); assert dugme(p, 'Tekrar dene').count() == 1 and p.get_by_role('link', name='Benim Sayfam').count() >= 1; ariza.clear(); dugme(p, 'Tekrar dene').click(); p.locator('.pn-stat').first.wait_for()

        # Grafikler ve Zaman çizelgesi: listenin süzgecine uyar, seçilen görünüm hesapta
        db[i['tur']].update(baslangic=gun(-4)); db[i['dosya']]['once'] = {'id': i['tur'], 'baslik': 'Saha turunu planla', 'bitti': False}; ac(p); assert [x.inner_text().strip() for x in p.locator('[aria-label="Görünüm"] button').all()] == ['Pano', 'Liste', 'Grafikler', 'Zaman çizelgesi']; p.get_by_role('tab', name='Grafikler').click()
        kart = lambda ad: p.get_by_role('region', name=ad, exact=True).inner_text(); assert 'Kalan görev' in p.locator('.gr-h').inner_html() and 'Başlatılmadı: 3' in kart('Durum') and 'Aoi Sato' in kart('Personel (açık görevler)') and 'Mei' not in kart('Personel (açık görevler)')
        p.fill('#ara-ust', 'saha'); assert 'Başlatılmadı: 1' in kart('Durum'); p.fill('#ara-ust', ''); p.get_by_role('tab', name='Zaman çizelgesi').click(); assert p.locator('.zc-k').count() == 5 and '1 tarihsiz görev çizelgede gösterilmez.' in ana.inner_text() and p.locator('.zc-o').count() == 2
        en = lambda k: float(p.locator(f'[data-odak="zc-{k}"] rect').get_attribute('width')); assert (en(i['tur']), en(i['dosya'])) == (4 * 26 + 22, 22); p.locator(f'[data-odak="zc-{i["tur"]}"]').focus(); p.keyboard.press('Enter'); p.locator('dialog.detay').wait_for(); p.keyboard.press('Escape'); p.wait_for_timeout(700); assert hesap['gorunum'] == 'cizelge'
        db[i['onay']]['son'] = gun(900); dugme(p, 'Yenile').click(); ana.get_by_text('bir yıl öncesi ve sonrasıyla sınırlıdır').wait_for(); p.fill('#ara-ust', 'yok böyle'); p.get_by_text('Zaman çizelgesinde gösterilecek görev yok').wait_for(); p.fill('#ara-ust', ''); p.get_by_role('tab', name='Liste', exact=True).click(); p.wait_for_timeout(700); hesap.clear()

        # Arama kutusunda tek çerçeve: vurgu dış kutudadır, içteki alan ikinci çerçeve çizmez
        i = tohum(); p.goto('about:blank'); ac(p); p.locator('#ara-ust').click(); assert p.locator('#ara-ust').evaluate("e=>[getComputedStyle(e).outlineStyle,getComputedStyle(e.closest('.arama')).boxShadow!=='none']") == ['none', True]

        # A-284: bugün izinli olan kişi ve vekili; "Vekiline ver" sorumluyu vekile çevirir, vekil yoksa düğme çıkmaz
        i = tohum(); izin_g = g('Depo sayımını hazırla', kim=REN); izinli[REN] = MEI; p.goto('about:blank'); ac(p); dugme(p, 'Görev oluştur').click(); serit = p.locator('dialog.form .not-serit.izinli'); assert serit.count() == 0 and p.locator('#f-kime option', has_text='Ren Tanaka · bugün izinli').count() == 1
        p.fill('#f-baslik', 'İzinli kişi denemesi'); p.locator('#f-kime').select_option(REN, force=True); serit.wait_for(); assert 'Ren Tanaka bugün izinli. Vekili: Mei Nakamura.' in serit.inner_text(); dugme(p, 'Vekiline ver').click(); assert p.input_value('#f-kime') == MEI and serit.count() == 0
        p.keyboard.press('Escape'); dugme(p, 'Kaydetmeden kapat').click(); p.locator('.tablo .gorev-ad', has_text='Depo sayımını').click(); p.locator('dialog.detay').get_by_text('Vekili: Mei Nakamura', exact=True).wait_for(); p.keyboard.press('Escape')
        izinli[REN] = None; p.goto('about:blank'); ac(p); dugme(p, 'Görev oluştur').click(); p.fill('#f-baslik', 'x'); p.locator('#f-kime').select_option(REN, force=True); serit.wait_for(); assert 'Vekil seçilmemiş' in serit.inner_text() and serit.locator('button').count() == 0; p.keyboard.press('Escape'); dugme(p, 'Kaydetmeden kapat').click(); izinli.clear()

        # Ekip görevleri: ekip yokken boş durum; üye kartları, sıralama, durum değişince sayı; iş yükünde yalnız gelen satırlar
        i = tohum(); p.goto('about:blank'); ac(p); menu(p, 'Ekip görevleri').click(); p.get_by_role('heading', name='Henüz ekip yok').wait_for(); assert 'Bana verilenler' in ana.inner_text() and 'Açık 4' in ana.locator('.ek-say').first.inner_text()
        yuk = dict(atanan=5, biten=2, donem_acik=3, gecikmis=1, zamaninda=1); ekipler.append(dict(id=EKIP, ad='Saha Ekibi', birim=A, amir=False, uyeler=[dict(key=BEN, ad='Aoi Sato', rol='icerik', yuk=yuk), dict(key=REN, ad='Ren Tanaka', rol='sahip', yuk=None)]))
        p.goto('about:blank'); ac(p); menu(p, 'Ekip görevleri').click(); p.locator('.ek-izgara li').nth(1).wait_for(); assert 'Deneme Temsilciliği · Saha Ekibi: üyelere verilen görevler' in ana.inner_text() and 'Sahip' in p.locator('.ek-izgara li').nth(1).inner_text()
        s = p.get_by_role('region', name='Kişi başına iş yükü'); assert s.locator('tbody tr').count() == 1 and 'Yalnız kendi satırınızı' in s.inner_text() and s.locator('td').all_inner_texts() == ['5', '2', '3', '1', '%50']
        t = p.get_by_role('region', name='Aoi Sato: verilen görevler'); assert t.locator('tbody tr').count() == 4 and t.locator('.gorev-ad').first.inner_text() == 'Personel dosyalarını düzenle' and 'Son tarih geçti' in t.inner_text(); dugme(t, 'Görev adı: artan sırala').click(); assert t.locator('.gorev-ad').first.inner_text() == '<b>Kalın</b> başlık'
        dugme(t, 'Görev adı: azalan sırala').press('Enter'); assert t.locator('.gorev-ad').first.inner_text() == 'Saha turunu planla' and t.locator('th').first.get_attribute('aria-sort') == 'descending'; t.get_by_label('Saha turunu planla: durum').select_option('done'); bekle(p, "document.querySelector('.ek-izgara li').innerText.includes('Tamamlandı 2')"); assert t.locator('tbody tr').count() == 3

        # Hedefler: boş durum, zorunlu alanlar, ekleme, görevi bağlama, ilerleme, silme
        menu(p, 'Hedefler').click(); p.get_by_role('heading', name='Henüz hedef yok').wait_for(); dugme(p, 'Hedef ekle').click(); haber(p, 'Hedef adı girin'); p.keyboard.type('Arşivi tamamla'); dugme(p, 'Hedef ekle').click(); haber(p, 'Bitiş tarihi seçin'); assert p.evaluate("document.activeElement.id") == 'hd-bitis-0'; p.fill('#hd-bitis-0', '.'.join(reversed(gun(30).split('-'))))
        dugme(p, 'Hedef ekle').click(); haber(p, 'Hedef eklendi'); assert hedefler[0]['ad'] == 'Arşivi tamamla' and menu(p, 'Hedefler').locator('em').inner_text() == '1' and 'Bağlı görev yok.' in p.inner_text('.hd-k') and p.input_value('#hd-ad') == ''
        menu(p, 'Tüm görevler').click(); p.locator('.gorev-ad', has_text='Koçan sayımı').click(); p.locator('[data-odak=d-hedef]').select_option(label='Arşivi tamamla'); haber(p, 'Görev hedefe bağlandı'); p.keyboard.press('Escape'); db[i['dosya']]['hedef'] = {'id': hedefler[0]['id'], 'ad': 'Arşivi tamamla'}
        menu(p, 'Hedefler').click(); k = p.locator('.hd-k'); k.wait_for(); assert '1/2 görev tamamlandı' in k.inner_text() and 'Risk altında' in k.inner_text() and k.get_by_role('progressbar').get_attribute('aria-valuenow') == '50' and k.locator('li.bitti').count() == 1
        dugme(p, 'Arşivi tamamla: hedefi sil').click(); p.locator('dialog.ui-dialog').get_by_role('button', name='Sil').click(); haber(p, 'Hedef silindi'); assert not hedefler and i['biten'] in db

        # Etkinlik: Oluştur menüsü, zorunlu alanlar, katılımcı, ortak boş saat, takvimde görünüm, ayrıntı, düzenleme, silme
        i = tohum(); etk('Eğitim toplantısı', gun(1), '09:00', '10:00', 'Eğitim salonu', duzenleyen=MEI, davet={BEN: 'bekliyor', REN: 'kabul'}); p.goto('about:blank'); ac(p); assert menu(p, 'Davetler').locator('em').inner_text() == '1'; gorunum('Çok haftalık')
        o = p.locator('[data-odak=tv-olustur]'); o.click(); assert p.get_by_role('menuitem').all_inner_texts() == ['Görev', 'Etkinlik']; p.keyboard.press('Escape'); assert p.evaluate('document.activeElement.dataset.odak') == 'tv-olustur'; p.keyboard.press('Enter'); p.get_by_role('menuitem', name='Etkinlik').press('Enter')
        f = p.locator('dialog.form'); f.get_by_text('Önce etkinlik gününü seçin.').wait_for(); dugme(f, 'Kaydet').click(); f.get_by_text('Etkinlik adı zorunlu.').wait_for(); p.fill('#e-baslik', '<i>Saha</i> toplantısı'); dugme(f, 'Kaydet').click(); f.get_by_text('Etkinlik gününü seçin.', exact=True).wait_for(); p.fill('#e-gun-0', '.'.join(reversed(gun(1).split('-'))))
        dugme(f, '08:00–09:00').wait_for(); assert dugme(f, '09:00–10:00').count() == 0; dugme(f, '11:00–12:00').click(); assert (p.input_value('#e-saat'), p.input_value('#e-bitis')) == ('11:00', '12:00'); p.locator('#e-kisi').select_option(REN, force=True); f.locator('.cip.etiketli', has_text='Ren Tanaka').wait_for(); p.fill('#e-yer', 'Toplantı salonu')
        p.keyboard.press('Escape'); p.get_by_role('button', name='Vazgeç').last.click(); assert p.input_value('#e-yer') == 'Toplantı salonu'; dugme(f, 'Kaydet').click(); haber(p, 'davetler gönderildi'); s = etkinlikler[-1]; assert (s['baslik'], s['gun'], s['saat'], [x['ad'] for x in s['davetliler']]) == ('<i>Saha</i> toplantısı', gun(1), '11:00', ['Ren Tanaka'])
        assert p.locator('.tv-e').count() == 2 and p.locator('.tv-e i').count() == 0 and 'Yanıt bekleniyor' in p.locator('.tv-e', has_text='Eğitim').inner_text(); p.fill('#ara-takvim', 'eğitim'); assert p.locator('.tv-e').count() == 1; p.fill('#ara-takvim', '')
        for x, y in (('Çok günlü', '.tv-b.tv-e'), ('Yıl', '.tv-yil .tv-e'), ('Gündem', '.tv-ge'), ('Çok haftalık', '.tv-c .tv-e')): gorunum(x); ileri = (x == 'Gündem' and gun(1)[:7] != gun(0)[:7]) or (x == 'Yıl' and gun(1)[:4] != gun(0)[:4]); (ileri and p.locator('[data-odak=tv-so]').click()); assert p.locator(y).count() == 2, x; (ileri and dugme(p.locator('.tv-ust'), 'Bugün').click())
        p.locator('.tv-e', has_text='<i>Saha</i>').first.click(); assert f.locator('.et-k li').count() == 2 and '· düzenleyen' in f.inner_text() and 'Yanıtınız' not in f.inner_text(); p.locator('#e-davet').select_option(MEI, force=True); haber(p, 'Davet gönderildi'); assert f.locator('.et-k li').count() == 3
        dugme(f, 'Düzenle').click(); assert p.input_value('#e-saat') == '11:00'; p.fill('#e-bitis', '10:00'); dugme(f, 'Kaydet').click(); f.get_by_text('Bitiş saati başlangıç saatinden sonra olmalı.').wait_for(); p.fill('#e-bitis', '13:00'); dugme(f, 'Kaydet').click(); haber(p, 'Etkinlik güncellendi'); assert etkinlikler[-1]['bitis'] == '13:00' and len(etkinlikler[-1]['davetliler']) == 2
        p.locator('.tv-e', has_text='<i>Saha</i>').first.click(); dugme(f, 'Sil').click(); p.locator('dialog.ui-dialog').get_by_role('button', name='Sil').click(); haber(p, 'Etkinlik silindi'); assert p.locator('.tv-e').count() == 1

        # Davetler ve davet bildirimi
        menu(p, 'Davetler').click(); s = p.locator('.onay-satir'); s.wait_for(); assert 'Düzenleyen: Mei Nakamura' in s.inner_text() and 'Yanıt bekleniyor' in s.inner_text(); dugme(s, 'Katılıyorum').click(); haber(p, 'Yanıtınız: Katılıyor'); assert etkinlikler[0]['yanitim'] == 'kabul' and menu(p, 'Davetler').locator('em').inner_text() == '0' and dugme(s, 'Katılıyorum').get_attribute('aria-pressed') == 'true'
        bildirim.insert(0, dict(id=str(uuid4()), tur='davet', olay='davet', kim='Mei Nakamura', gorev=None, baslik='Eğitim toplantısı', etkinlik=etkinlikler[0]['id'], gun=gun(1), saat='09:00', at='2026-12-28T08:00:00Z', okundu=False)); menu(p, 'Bildirimler').click(); p.get_by_text('Mei Nakamura sizi “Eğitim toplantısı” etkinliğine davet etti').wait_for(); dugme(p, 'Etkinliği aç').click(); dugme(f, 'Katılmıyorum').click(); haber(p, 'Yanıtınız: Katılmıyor'); assert etkinlikler[0]['yanitim'] == 'ret'; dugme(f, 'Kapat').click()
        etkinlikler.clear(); menu(p, 'Davetler').click(); p.get_by_role('heading', name='Davet yok').wait_for()

        # Odak: sayaç başka ekranda da sürer, bitince kayıt yazılır ve mola başlar; yazılamazsa kaybolmaz
        s = yeni(); s.clock.install(); ac(s); od = lambda: menu(s, 'Odak ve alışkanlık').click(); od(); s.get_by_text('Yalnız size özel.').wait_for(); assert s.inner_text('#od-sure') == '25:00' and 'Henüz odak kaydınız yok' in s.inner_text('#ana'); s.locator('[data-odak=od-dk]').select_option('15'); s.locator('[data-odak=od-gorev]').select_option(i['tur']); dugme(s, 'Başlat').click(); assert s.locator('[data-odak=od-dk]').is_disabled()
        s.clock.run_for(61000); assert s.inner_text('#od-sure') in ('13:59', '13:58', '14:00'); dugme(s, 'Duraklat').click(); k = s.inner_text('#od-sure'); s.clock.run_for(60000); assert s.inner_text('#od-sure') == k; dugme(s, 'Başlat').click(); menu(s, 'Tüm görevler').click(); ariza['PUT .*odak'] = (503, {}); s.clock.run_for(850000); s.wait_for_timeout(300); assert not ozel['kayit']
        od(); s.get_by_text('1 odak kaydı henüz yazılamadı.').wait_for(); assert s.inner_text('.od-pomo h2') == 'Mola'; ariza.clear(); dugme(s, 'Tekrar dene').click(); s.locator('.gorev-ad', has_text='Saha turunu planla').wait_for(); assert [x['dk'] for x in ozel['kayit']] == [15] and s.locator('.od-stat b').all_inner_texts() == ['1', '15 dk']; s.clock.run_for(310000); assert s.inner_text('.od-pomo h2') == 'Odaklanma' and s.inner_text('#od-sure') == '15:00'; s.close()
        # Alışkanlık ve geri sayım
        menu(p, 'Odak ve alışkanlık').click(); p.get_by_role('tab', name='Alışkanlık').click(); dugme(p, 'Ekle').click(); haber(p, 'Alışkanlık adı girin'); p.fill('#al-ad', 'Su iç'); p.keyboard.press('Enter'); haber(p, 'Alışkanlık eklendi'); k = p.locator('.od-k').last; k.focus(); p.keyboard.press('Space'); bekle(p, "document.querySelectorAll('.od-k.on').length===1"); assert p.locator('.od-k').count() == 7 and p.inner_text('.od-seri') == '1 gün' and p.evaluate("document.activeElement.getAttribute('aria-checked')") == 'true'
        dugme(p, 'Su iç alışkanlığını sil').click(); p.locator('dialog.ui-dialog').get_by_role('button', name='Sil').click(); p.get_by_text('Alışkanlık yok.').wait_for(); p.get_by_role('tab', name='Geri sayım').click(); p.get_by_text('Geri sayım yok.').wait_for(); dugme(p, 'Ekle').click(); haber(p, 'Etkinlik adı girin'); p.fill('#gs-ad', 'Tören'); dugme(p, 'Ekle').click(); haber(p, 'Tarih seçin'); p.fill('#gs-tarih-0', '.'.join(reversed(gun(12).split('-')))); dugme(p, 'Ekle').click(); haber(p, 'Geri sayım eklendi'); assert p.inner_text('.od-gun') == '12 gün' and 'kaldı' in p.inner_text('.od-gs')

        # Raporlar: dönem ve birim sunucudan okunur; hazır raporlar, tablolar, CSV (formül koruması) ve basım
        i = tohum(); g('=1+1;"x"', son=gun(1)); p.goto('about:blank'); ac(p); menu(p, 'Raporlar').click(); p.get_by_role('heading', name='Raporlar', exact=True).wait_for(); assert raporlar[-1]['bas'] == gun(0)[:8] + '01' and p.locator('.rp-kart>b').all_inner_texts() == ['7', '1', '%100', '2,5 gün', '1'], p.locator('.rp-kart>b').all_inner_texts()
        assert '2 önceki döneme göre' in p.locator('.rp-kart').nth(0).inner_text() and p.locator('.rp-kart').nth(0).locator('svg path[d="M12 5v14M6 13l6 6 6-6"]').count() == 1 and 'önceki dönemle aynı' in p.locator('.rp-kart').nth(1).inner_text() and 'kıyas yok' in p.locator('.rp-kart').nth(2).inner_text() and p.locator('.rp-mod .cubuk.y3').count() == 1
        with p.expect_download() as inen: dugme(p, 'CSV indir').click()
        metin = Path(inen.value.path()).read_bytes().decode('utf-8'); assert metin.startswith('\ufeff"Görev";"Birim"') and '"\'=1+1;""x"""' in metin and inen.value.suggested_filename.startswith('faaliyet_raporu_'), metin[:400]
        p.get_by_role('tab', name='Geciken işler').click(); assert p.locator('.rp-govde tbody tr').count() == 1 and '2 gün' in p.inner_text('.rp-govde'); p.get_by_role('tab', name='Kabul ve onay süreleri').click(); s = p.inner_text('.rp-govde'); assert 'Arşiv kutularını say' in s and '2,2 gün' in s and '30 saat' not in s and '1,3 gün' in s, s
        p.get_by_role('tab', name='Gelen görevler (kaynağa göre)').click(); assert 'Arşiv Birimi (Genel Merkez)' in p.inner_text('.rp-govde'); p.get_by_role('tab', name='Kişi başına iş yükü').click(); assert 'tablosu aşağıda' in p.inner_text('.rp-govde') and 'Ekip amiri olarak ekibinizi görüyorsunuz' in p.inner_text('#ana')
        n = len(raporlar); p.locator('#rp-donem').select_option('hafta'); bekle(p, 'document.getElementById("rp-aralik")!==null'); p.wait_for_timeout(200); assert len(raporlar) == n + 1 and raporlar[-1]['son'] > raporlar[-1]['bas']; p.locator('#rp-kutu').select_option(f'{A}/isg-yonetimi', force=True); p.wait_for_timeout(200); assert raporlar[-1]['kutu'] == f'{A}/isg-yonetimi' and p.locator('.rp-kart>b').first.inner_text() == '1'
        p.locator('#rp-donem').select_option('ozel'); p.locator('#rp-bas-0').fill('01.11.2026'); p.locator('#rp-bas-0').press('Tab'); p.locator('#rp-son-0').fill('30.11.2026'); p.locator('#rp-son-0').press('Tab'); p.wait_for_timeout(300); assert (raporlar[-1]['bas'], raporlar[-1]['son']) == ('2026-11-01', '2026-11-30'), raporlar[-1]
        p.emulate_media(media='print'); assert not p.locator('#rp-donem').is_visible() and p.locator('.rp-basim').first.is_visible(); p.emulate_media(media='screen'); p.get_by_role('tab', name='Aylık faaliyet raporu').click(); p.locator('.rp-govde .gorev-ad').first.click(); p.locator('.det').wait_for(); p.keyboard.press('Escape'); i = tohum()

        # Yönetim: yetkisiz kişi yalnız gizlilik kurallarını ve kılavuzu görür, yönetici adresi çağrılmaz
        onay = lambda ad='Sil': p.locator('dialog.ui-dialog').get_by_role('button', name=ad, exact=True).click(); m = p.locator('#menu'); assert not menu(p, 'Kullanım kılavuzu').is_visible(); m.get_by_role('button', name='Yönetim').click(); p.wait_for_timeout(700); assert hesap['menu'] == {'m-yonetim': True} and m.get_by_role('button', name='Ayarlar ve Tanımlar').count() == 0 and m.get_by_role('button', name='Otomasyon akışları').count() == 0
        menu(p, 'Gizlilik ve KVKK').click(); p.get_by_role('heading', name='Gizlilik ve KVKK').wait_for(); assert p.locator('.ta-kvkk tbody tr').count() == 4 and p.locator('.ta-k').count() == 0; menu(p, 'Ekip görevleri').click(); p.get_by_role('heading', name='Ekip görevleri').wait_for(); assert dugme(p, 'Ekipleri yönet').count() == 0

        # Tanımlar: doğrulama süresi dolduysa açıklama; ekip, şablon, kurallar, renkler
        tanim['yonetici'] = True; ariza['GET .*/admin/gorevler/tanimlar'] = (403, {'error': 'Yeniden doğrulama gerekli'}); p.goto('about:blank'); ac(p); menu(p, 'Ekip görevleri').click(); dugme(p, 'Ekipleri yönet').click(); p.get_by_role('heading', name='Yönetici doğrulaması gerekiyor').wait_for(); assert p.get_by_role('link', name='Doğrulamayı aç').get_attribute('href') == '/organizasyon-yonetimi'
        ariza.clear(); dugme(p, 'Tekrar dene').click(); p.get_by_role('heading', name='Ekipler ve roller').wait_for(); assert p.locator('.ta-k').count() == 11 and p.get_by_text('Ekip yok.').count() == 1; dugme(p, 'Ekip oluştur').click(); haber(p, 'Ekip adı girin'); p.fill('#ta-ekip-ad', 'Saha Ekibi'); dugme(p, 'Ekip oluştur').click(); haber(p, 'Ekip oluşturuldu')
        e = lambda: tanim['ekipler'][0]; assert e()['ad'] == 'Saha Ekibi' and e()['uyeler'] == []; dugme(p, 'Üye ekle').click(); haber(p, 'Üye seçin'); p.locator('#ta-u-' + e()['id']).select_option(REN, force=True); dugme(p, 'Üye ekle').click(); haber(p, 'Üye eklendi'); assert e()['uyeler'][0]['rol'] == 'salt'
        r = f"#ta-r-{e()['id']}-{REN[:12]}"; p.locator(r).select_option('ozel'); haber(p, 'Rol kaydedildi'); p.get_by_label('Düzenleyebilir').check(); haber(p, 'İzin kaydedildi'); assert e()['uyeler'][0]['duzenle'] is True; dugme(p, 'Ren Tanaka: üyeyi çıkar').click(); haber(p, 'Üye çıkarıldı'); assert e()['uyeler'] == []
        dugme(p, 'Saha Ekibi ekibini sil').click(); onay(); haber(p, 'Ekip silindi'); assert e()['aktif'] is False and p.get_by_text('Ekip yok.').count() == 1
        kutu = lambda ad: p.locator('.ta-k', has_text=ad).click(); kutu('Aşama şablonları'); dugme(p, 'Şablon ekle').click(); haber(p, 'Şablon adı girin'); p.fill('#ta-sb-ad', 'Sayım'); dugme(p, 'Şablon ekle').click(); haber(p, 'En az bir aşama girin'); p.fill('#ta-sb-as', 'Say\n\n Kontrol et '); dugme(p, 'Şablon ekle').click(); haber(p, 'Şablon eklendi')
        sb = tanim['sablonlar'][0]; assert [x['ad'] for x in sb['adimlar']] == ['Say', 'Kontrol et']; p.locator(f"#ta-s-{sb['id']}-1").select_option(REN, force=True); haber(p, 'Aşama sorumlusu kaydedildi: Ren Tanaka'); assert sb['adimlar'] == [dict(ad='Say', kim=None), dict(ad='Kontrol et', kim=REN)]
        # Yeni görevde şablon seçilince aşamalar ve sorumluları gelir
        dugme(p, 'Görev oluştur').click(); p.locator('#f-sablon').select_option(sb['id'], force=True); assert p.locator('dialog.form .kl-n').evaluate_all('l=>l.map(x=>x.value)') == ['Say', 'Kontrol et'] and p.locator('#f-ak-1').input_value() == REN; p.locator('#f-modul').select_option(IK, force=True); p.locator('#f-kime').select_option(BEN, force=True)
        p.fill('#f-baslik', 'Şablonlu görev'); p.fill('#f-son-0', '30.12.2030'); dugme(p, 'Kaydet').click(); p.locator('dialog.form').wait_for(state='detached'); assert next(x[2] for x in reversed(gonderilen) if x[2].get('baslik') == 'Şablonlu görev')['asamalar'] == [dict(ad='Say'), dict(ad='Kontrol et', kim=REN)]
        dugme(p, 'Sayım şablonunu sil').click(); onay(); haber(p, 'Şablon silindi'); assert not tanim['sablonlar']
        # Art arda iki değişiklik birbirinin sürümünü görür
        kutu('Görev atama kuralları'); p.evaluate("()=>{document.querySelector('#ta-kabul').click();document.querySelector('#ta-tam_onay').click()}"); p.locator('.ta-k', has_text='2 kural açık').wait_for(); assert tanim['ayar']['kabul'] is False and tanim['ayar']['tam_onay'] is False and tanim['ayar']['ekip_amir'] is True; p.locator('#ta-son').select_option('istege'); haber(p, 'Son tarih kuralı: İsteğe bağlı'); assert '2 kural açık' in p.locator('.ta-k', has_text='Görev atama').inner_text()
        kutu('Bildirimler'); p.locator('#ta-b-otomasyon').uncheck(); haber(p, 'Otomasyon: kapatıldı'); assert tanim['ayar']['kapali_bildirim'] == ['otomasyon']; kutu('Bitti grubu'); p.locator('#ta-bitti').uncheck(); haber(p, 'Kural kaydedildi'); assert 'Kapalı' in p.locator('.ta-k', has_text='Bitti grubu').inner_text()
        kutu('Yüzde renkleri'); p.fill('#ta-k-y0', 'yeşil'); p.keyboard.press('Tab'); haber(p, 'Renk #RRGGBB biçiminde olmalı'); assert p.input_value('#ta-k-y0') == '#4caf50'; p.fill('#ta-k-y0', '#112233'); p.keyboard.press('Tab'); haber(p, '%100 rengi değişti'); assert p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--y5')") == '#112233' and tanim['ayar']['yuzde_renk'] == ['#112233', *YUZDE[1:]]
        kutu('Modül renkleri'); p.fill('#ta-k-m0', '#eeee00'); p.keyboard.press('Tab'); haber(p, 'İnsan Kaynakları Yönetimi rengi değişti'); assert tanim['ayar']['modul_renk'] == {IK: '#eeee00'} and 'Düşük kontrast 1,2:1' in p.inner_text('#ta-detay'); dugme(p, 'Tümünü varsayılana döndür').click(); onay('Varsayılana döndür'); haber(p, 'Modül renkleri varsayılana döndü'); assert tanim['ayar']['modul_renk'] == {}
        p.fill('#ta-ara', 'şablon'); assert p.locator('.ta-k').count() == 1; p.fill('#ta-ara', 'zzz'); p.get_by_text('Aradığınız ayar bulunamadı.').wait_for(); p.fill('#ta-ara', '')

        # Otomasyon: kural ve akış ekleme, aynı kural, aç/kapat, silme
        menu(p, 'Otomasyon akışları').click(); p.get_by_role('heading', name='Otomasyon kuralları').wait_for(); dugme(p, 'Kural ekle').click(); haber(p, 'Kural eklendi'); assert 'Durum Takılı olunca → Sorumluya bildirim gönder' in p.inner_text('.ta-liste') and tanim['otomasyon'][0]['tur'] == 'kural'; dugme(p, 'Kural ekle').click(); haber(p, 'Bu kural zaten var'); assert len(tanim['otomasyon']) == 1
        p.locator('.ta-liste').get_by_role('switch').click(); haber(p, 'Kapatıldı'); assert tanim['otomasyon'][0]['aktif'] is False; dugme(p, 'Kuralı sil').click(); onay(); p.get_by_text('Kural yok.').wait_for()
        dugme(p, 'Akışı kaydet').click(); p.get_by_text('Akış adı girin').wait_for(); p.fill('#ot-ad', 'Kritik takip'); p.locator('#ot-ka').select_option('oncelik'); dugme(p, 'Akışı kaydet').click(); p.get_by_text('Koşul değerini seçin').wait_for(); p.locator('#ot-kd').select_option('critical'); p.locator('#ot-d').select_option('takip'); p.locator('#ot-y').select_option('bildir'); dugme(p, 'Akışı kaydet').click(); haber(p, 'Akış kaydedildi')
        a = p.inner_text('.ot-kart'); assert all(x in a for x in ('Durum değiştiğinde: Tamamlandı', 'Eğer Öncelik = Kritik', 'Takip görevi oluştur', 'Sorumluya bildir', 'Kuran: Aoi Sato')), a; assert tanim['otomasyon'][0]['deger'] == 'critical'; dugme(p, 'Kritik takip akışını sil').click(); onay(); p.get_by_text('Akış yok.').wait_for()
        bildirim.insert(0, dict(id=str(uuid4()), tur='otomasyon', olay='oto_blocked', kim=None, gorev=i['dosya'], baslik='Personel dosyalarını düzenle', gun=None, at='2026-12-28T08:00:00Z', okundu=False)); menu(p, 'Bildirimler').click(); p.get_by_text('“Personel dosyalarını düzenle” “Takılı” durumuna geçti').wait_for(); bildirim.pop(0)

        # Kılavuz: ekranın soru düğmesi ve üst şeritteki ortak düğme ilgili bölümü açar; arama; metin HTML olarak yorumlanmaz
        menu(p, 'Raporlar').click(); p.get_by_role('heading', name='Raporlar', exact=True).wait_for(); dugme(p, 'Bu ekranın kılavuzu').click(); p.get_by_role('heading', name='Kullanım kılavuzu').wait_for(); assert p.inner_text('.klv-ic h2') == 'Raporlar' and dugme(p, 'Bu ekranın kılavuzu').count() == 0 and '**' not in p.inner_text('#ana')
        menu(p, 'Görev takvimi').click(); p.locator('.tv-ust').wait_for(); p.locator('#ust [data-us=kilavuz]').click(); p.locator('.klv-ic h2', has_text='Görev takvimi').wait_for(); n = p.locator('.klv-yan .mo').count(); assert n == 21; bas = []
        for x in range(n): p.locator('.klv-yan .mo').nth(x).click(); bas.append(p.inner_text('.klv-ic h2')); assert '**' not in p.inner_text('.klv-ic'), bas[-1]
        assert len(set(bas)) == n; p.locator('.klv-ic summary').first.click(); assert p.locator('.klv-ic details').first.get_attribute('open') is not None; p.fill('#klv-ara', 'pomodoro'); assert p.locator('.klv-yan .mo').count() == 1; p.fill('#klv-ara', 'zzz'); p.get_by_text('“zzz” için sonuç bulunamadı.').wait_for()

        # Zamanı gelen hatırlatıcı ekran açıkken haber verir (iki dakika sonrası: dakika dönerken açılan ekranda süre geçmiş olmasın)
        s = yeni(); s.clock.install(); db[i['dosya']]['kisisel']['hatirlatici'] = s.evaluate("new Date(Date.now()+120000).toLocaleString('sv-SE',{timeZone:'Europe/Istanbul'}).slice(0,16).replace(' ','T')"); ac(s); bildirim.insert(0, dict(id=str(uuid4()), tur='hatirlatici', olay='hatirlatici', kim='', gorev=i['dosya'], baslik='Personel dosyalarını düzenle', gun=None, at='2026-12-28T08:00:00Z', okundu=False)); s.clock.fast_forward(140000); haber(s, 'Hatırlatıcı: Personel dosyalarını düzenle'); s.locator('#ust .zl-say', has_text='4').wait_for(); s.close()

        # Toplu çubuk menüyü örtmez: açık, daraltılmış
        menu(p, 'Tüm görevler').click(); kare('Saha turunu planla').check(); yer = lambda: p.locator('.toplu').bounding_box(); assert yer()['x'] >= 270, yer(); p.set_viewport_size({'width': 920, 'height': 800}); assert yer()['x'] >= 270 and yer()['x'] + yer()['width'] <= 915, yer(); p.set_viewport_size({'width': 1280, 'height': 900}); dugme(p, 'Seçimi temizle').click()
        tohum()

        # Dar ekran, dokunma ve az hareket
        tanim['yonetici'] = True; hesap['menu'] = {'m-yonetim': True}
        n = yeni(390, 844, has_touch=True, reduced_motion='reduce'); ac(n); tas = lambda: n.evaluate('document.documentElement.scrollWidth'); assert tas() <= 390 and not n.locator('#menu').is_visible()
        dugme(n, 'Menüyü aç').click(); n.locator('#menu').wait_for(); n.keyboard.press('Escape'); n.locator('#menu').wait_for(state='hidden'); dugme(n, 'Menüyü aç').click(); menu(n, 'Kabul ve onay').click(); n.locator('#menu').wait_for(state='hidden'); assert tas() <= 390
        dugme(n.locator('#alt-cubuk'), 'Ay').click(); assert n.locator('.tv-c.bu-gun').bounding_box()['y'] < 844  # geçen boş günler yer kaplamaz
        for ad in ('Ay', 'Hafta', 'Gündem', 'Yıl', 'Çok haftalık', 'Matris'): dugme(n.locator('#alt-cubuk'), ad).click(); assert tas() <= 390, ad
        for ad in ('Grafikler', 'Zaman çizelgesi'): dugme(n, 'Menüyü aç').click(); menu(n, 'Tüm görevler').click(); n.get_by_role('tab', name=ad).click(); assert tas() <= 390, ad
        dugme(n, 'Menüyü aç').click(); menu(n, 'Panel').click(); assert tas() <= 390
        for ad in ('Ekip görevleri', 'Hedefler', 'Davetler', 'Odak ve alışkanlık', 'Raporlar', 'Kullanım kılavuzu', 'Ayarlar ve Tanımlar'): dugme(n, 'Menüyü aç').click(); menu(n, ad).click(); n.get_by_role('heading', name=ad, exact=True).wait_for(); assert tas() <= 390, ad
        dugme(n, 'Menüyü aç').click(); menu(n, 'Tüm görevler').click(); n.get_by_role('tab', name='Pano').click(); assert tas() <= 390; n.locator('.pk', has_text='Saha turunu').locator('.gorev-ad').click(); assert n.locator('.det').evaluate('e=>e.scrollWidth<=390'); n.keyboard.press('Escape'); dugme(n.locator('#ana'), 'Oluştur').click(); n.get_by_role('menuitem', name='Etkinlik').click(); n.locator('#e-baslik').wait_for(); assert n.locator('dialog.form').evaluate('e=>e.scrollWidth<=e.clientWidth'); n.keyboard.press('Escape'); dugme(n.locator('#ana'), 'Oluştur').click(); n.get_by_role('menuitem', name='Görev', exact=True).click(); assert n.locator('dialog.form').evaluate('e=>e.scrollWidth<=e.clientWidth')
        n.keyboard.press('Escape'); n.get_by_role('checkbox', name='Personel dosyalarını düzenle:').click(); n.locator('.ef-b').wait_for(); assert n.locator('.efekt i').count() == 0
        assert not hatalar, hatalar; b.close(); print('PASS: yeni Görevler ekranı')


if __name__ == '__main__': main()
