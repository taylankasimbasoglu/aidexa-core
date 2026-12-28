"""EXA-109: yeni Görevler ekranı (gerçek ekran dosyaları ve güvenlik başlığı, gerçek yetki kuralları, taklit veri)."""
import json, os, re, sys
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from aidexa_people.domain import today
from aidexa_people.gorevler import aidexa, kurallar as K

P = '/panel/people-v1'; O = 'https://portal.test'; SAYFA = O + '/benim-sayfam?ekran=gorevler'; TUR = {'.css': 'text/css', '.js': 'text/javascript'}
gun = lambda n: (today() + timedelta(days=n)).isoformat()
AD = {'a' * 64: 'Aoi Sato', 'b' * 64: 'Ren Tanaka', 'c' * 64: 'Mei Nakamura'}; BEN, REN, MEI = AD; A, B = str(uuid4()), str(uuid4()); IK = 'insan-kaynaklari'
AYAR = dict(ekip_amir=True, kabul=True, kritik_onay=True, tam_onay=True, son_tarih='hepsi', bitti_oto=True, gorunurluk_kapsam='birim')
db, bildirim, gonderilen, hatalar = {}, [], [], []; ariza = {}


def kisi(k): return {'key': k, 'ad': AD[k]} if k else None
def g(baslik, kim=BEN, veren=BEN, **k):
    x = dict(id=str(uuid4()), version=1, baslik=baslik, aciklama='', birim=A, modul=IK, ekip=None, oncelik='normal', baslangic=None, son=gun(3), saat=None, bitis=None, etiketler=[], kaynak=None, kayit='', gorunurluk='calisma', panoda=False,
             durum='new', acil=False, arsivde=False, kabul='', amir_onay='', disaridan=False, donus=None, once=None, asamalar=[], izleyenler=[], kisisel=dict(sabit=False, bugun=False, plan='', grup=None), ise_baslatma=False, olusturma='2026-12-01T08:00:00Z', degisme='2026-12-01T08:00:00Z', tamamlanma=None)
    x.update(kim=kim, ver=veren, onceki='', **k); x['not'] = ''; db[x['id']] = x; return x['id']
def asama(ad, bitti=False): return {'id': str(uuid4()), 'ad': ad, 'sorumlu': None, 'bitti': bitti, 'bitti_at': '2026-12-02T08:00:00Z' if bitti else None, 'bitiren': kisi(BEN) if bitti else None}
def disa(x):
    yap = K.yapabilir(BEN, dict(assignee=x['kim'], atayan=x['ver'], creator=x['ver'], status=x['durum'], kabul=x['kabul'], amir_onay=x['amir_onay'], arsiv=x['arsivde'], bagli=False, amirim=False, rol=None, duzenle=False, donus=x['donus'], onaylayan=x['durum'] == 'review' and x['ver'] == BEN), AYAR)
    return {**{k: v for k, v in x.items() if k not in ('kim', 'ver', 'onceki')}, 'sorumlu': kisi(x['kim']), 'veren': kisi(x['ver']), 'benim': x['kim'] == BEN, 'amirim': False, 'kalan': None, 'sira_bende': False, 'yapabilir': sorted(yap)}


def islem(x, d):
    ad = d['islem']
    if ad not in disa(x)['yapabilir']: return 403, {'error': 'Bu görevde bu işlemi yapma yetkiniz yok.'}
    if d['version'] != x['version']: return 409, {'error': 'Görev başka bir yerde değişti.'}
    if ad == 'durum': x['durum'] = 'review' if d['durum'] == 'done' and x['ver'] != BEN else d['durum']
    elif ad == 'duzenle': x.update(d['alanlar'])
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
    x['version'] += 1; return 200, disa(x)


def sunucu(r):
    u = urlsplit(r.request.url); m = r.request.method; p = u.path; d = r.request.post_data_json if r.request.post_data else None
    js = lambda s, v: r.fulfill(status=s, content_type='application/json', body=json.dumps(v))
    if p == '/benim-sayfam': return r.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': aidexa.CSP}, body=(aidexa.EKRAN / 'gorevler.html').read_text('utf-8') if 'ekran=gorevler' in u.query else '<title>Benim Sayfam</title>')
    if '/gorevler/dosya/' in p:
        ad = p.rsplit('/', 1)[1]; assert ad in (*aidexa.MODUL, *aidexa.ORTAK), ad
        return r.fulfill(status=200, content_type=TUR[Path(ad).suffix] + '; charset=utf-8', headers={'Content-Security-Policy': aidexa.CSP}, body=((aidexa.EKRAN.parent.parent / 'static' if ad in aidexa.ORTAK else aidexa.EKRAN) / ad).read_text('utf-8'))
    if d is not None: gonderilen.append((m, p.replace(P + '/gorevler', ''), d)); assert r.request.headers.get('x-csrf-token') == 'c' * 32
    for k, v in ariza.items():
        if re.search(k, f'{m} {p}'): return js(*v)
    if p == P + '/context': return js(200, {'csrf': 'c' * 32})
    okunmamis = sum(not b['okundu'] for b in bildirim)
    if p == P + '/gorevler/secenekler': return js(200, dict(ben=BEN, kisiler=[dict(key=k, ad=a, unvan='', birim=B if k == MEI else A, birim_ad='Arşiv Birimi' if k == MEI else 'Deneme Temsilciliği') for k, a in AD.items()], birimler=[dict(id=A, ad='Deneme Temsilciliği', ust=None, tur='Temsilcilik'), dict(id=B, ad='Arşiv Birimi', ust=None, tur='Genel Merkez')],
                                                          moduller=[dict(id=IK, ad='İnsan Kaynakları Yönetimi'), dict(id='isg-yonetimi', ad='İSG Yönetimi')], ekipler=[dict(id=str(uuid4()), ad='Arşiv Ekibi', birim=None, uyeler=[])], gruplar=[], ayar=AYAR))
    if p == P + '/gorevler/bildirimler':
        if m == 'PUT':
            for b in bildirim:
                if d['idler'] is None or b['id'] in d['idler']: b['okundu'] = d.get('okundu', True)
            return js(200, {'okunmamis': sum(not b['okundu'] for b in bildirim)})
        return js(200, {'okunmamis': okunmamis, 'items': bildirim})
    if p == P + '/gorevler':
        s = parse_qs(u.query)['gorunum'][0]; uy = {'acik': lambda x: not x['arsivde'] and x['durum'] not in ('done', 'cancelled'), 'biten': lambda x: not x['arsivde'] and x['durum'] == 'done', 'arsiv': lambda x: x['arsivde'] and x['durum'] != 'cancelled', 'cop': lambda x: x['durum'] == 'cancelled'}[s]
        return js(200, {'items': [disa(x) for x in db.values() if uy(x)], 'devami': False, 'okunmamis': okunmamis})
    y = p.replace(P + '/gorevler/kayit/', '').split('/'); x = db.get(y[0])
    if m == 'PUT':
        g(d['baslik'], d['kime'] or BEN); x = db[list(db)[-1]]; del db[x['id']]; x['id'] = y[0]; db[y[0]] = x; x.update({k: v for k, v in d.items() if k in K.ALANLAR}, asamalar=[asama(a['ad']) for a in d.get('asamalar', [])]); return js(200, {'id': y[0], 'version': 1})
    if not x: return js(404, {'error': 'Görev bulunamadı'})
    if y[1:] == ['gecmis']: return js(200, {'items': [{'id': 1, 'kim': 'Aoi Sato', 'olay': 'olusturuldu', 'degisen': {'due': [None, x['son']]}, 'aciklama': '', 'at': '2026-12-01T08:00:00Z'}]})
    if y[1:] == ['kisisel']: x['kisisel'].update(d); return js(200, {'id': x['id'], **d})
    return js(200, disa(x)) if m == 'GET' else js(*islem(x, d))


def tohum():
    db.clear(); bildirim.clear(); gonderilen.clear(); ariza.clear()
    i = dict(dosya=g('Personel dosyalarını düzenle', son=gun(-2), oncelik='critical'), tur=g('Saha turunu planla', modul='isg-yonetimi', son=gun(0), etiketler=['Saha'], asamalar=[asama('Rotayı çiz', True), asama('Ekibi bildir')], panoda=True),
             kabul=g('Arşiv kutularını say', veren=MEI, kabul='bekliyor', disaridan=True, kaynak=B), onay=g('Tutanakları tara', kim=REN, durum='review'), biten=g('Koçan sayımı', durum='done'), html=g('<b>Kalın</b> başlık', son=None, durum='doing'))
    for n, (tur, olay, h) in enumerate([('atama', 'kabul_bekliyor', 'kabul'), ('onay', 'tamamlama_onayi_bekliyor', 'onay'), ('gecikme', 'gecikme', 'dosya')]): bildirim.append(dict(id=str(uuid4()), tur=tur, olay=olay, kim='Mei Nakamura', gorev=i[h], baslik=db[i[h]]['baslik'], gun=gun(-2) if tur == 'gecikme' else None, at='2026-12-20T08:00:00Z', okundu=False))
    return i


with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH', '/usr/bin/chromium'), args=['--no-sandbox'])
    def yeni(en=1280, boy=900, **k):
        c = b.new_context(viewport={'width': en, 'height': boy}, locale='tr-TR', timezone_id='Europe/Istanbul', **k); p = c.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: hatalar.append(str(e)))
        p.on('console', lambda m: hatalar.append(m.text) if 'Content Security Policy' in m.text else None); p.route('**/*', sunucu); return p
    def ac(p, ek=''): p.goto(SAYFA + ek); p.locator('h1').first.wait_for()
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
    m = p.inner_text('#menu'); sira = [m.index(x) for x in ('Görev oluştur', 'Bugün', 'Tüm görevler', 'Acil İşler', 'Süresi geçmiş', 'Gelen görevler', 'Yanıt bekleyenler', 'Akıllı listeler', 'Birimler', 'Arşiv', 'Çöp kutusu')]; assert sira == sorted(sira), sira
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
    kutu = p.get_by_role('checkbox', name='Personel dosyalarını düzenle'); kutu.click(); p.get_by_text('Harika, görev tamamlandı!').wait_for(); assert db[i['dosya']]['durum'] == 'done' and p.locator('.efekt i').count() == 12 and kutu.get_attribute('aria-checked') == 'true'
    kutu.click(); bekle(p, "document.querySelectorAll('.tk[aria-checked=true]').length===1"); assert db[i['dosya']]['durum'] == 'new'
    p.get_by_role('checkbox', name='Arşiv kutularını say').click(); haber(p, 'Görev kabul ve onaydan geçmeden tamamlanamaz')

    # Pano: tutamakla sürükleme, klavyeyle taşıma; kartın kendisinden sürüklenmez
    p.get_by_role('tab', name='Pano').click(); assert p.locator('.kol').count() == 5
    kart = lambda ad: p.locator('.pk', has_text=ad); hedef = p.locator('[data-birak=blocked]').bounding_box(); kart('Saha turunu').hover()
    def surukle(yer): k = yer.bounding_box(); p.mouse.move(k['x'] + 8, k['y'] + 8); p.mouse.down(); p.mouse.move(hedef['x'] + 60, hedef['y'] + 60, steps=6); p.mouse.up()
    n = len(gonderilen); surukle(kart('Saha turunu').locator('.pk-alt').first); assert len(gonderilen) == n
    surukle(kart('Saha turunu').locator('.tutamak')); p.locator('[data-birak=blocked] .pk', has_text='Saha turunu').wait_for(); assert db[i['tur']]['durum'] == 'blocked' and p.locator('.golge').count() == 0
    kart('Saha turunu').locator('.tutamak').focus(); p.keyboard.press('Enter'); p.get_by_role('menuitemradio', name='Devam ediyor').press('Enter'); p.locator('[data-birak=doing] .pk', has_text='Saha turunu').wait_for()
    assert 'Rotayı çiz' in kart('Saha turunu').inner_text()

    # Oluşturma penceresi (K16)
    dugme(p, 'Oluştur').click(); f = p.locator('dialog.form'); assert p.evaluate('document.activeElement.id') == 'f-baslik'
    f.get_by_role('button', name='Kaydet').click(); assert f.locator('[role=alert]').inner_text() == 'Görev başlığı zorunlu.'
    p.fill('#f-baslik', 'Yeni liste hazırla'); f.get_by_role('button', name='Kaydet').click(); assert f.locator('[role=alert]').inner_text() == 'Kategori seçin.'
    p.select_option('#f-modul', IK); p.locator('#f-kime').select_option(MEI, force=True); p.select_option('#f-oncelik', 'critical'); assert 'Mei Nakamura başka birimden. Görev “Kabul bekliyor” olarak gider; Kritik olduğu için ekip amirinin onayı da istenir.' in f.inner_text()
    p.locator('#f-kime').select_option(BEN, force=True); assert 'başka birimden' not in f.inner_text(); f.get_by_role('button', name='Kaydet').click(); assert 'Son tarih zorunlu.' == f.locator('[role=alert]').inner_text()
    p.fill('#f-son-0', '.'.join(reversed(gun(5).split('-')))); p.fill('#f-yeni', 'İlk adım'); p.keyboard.press('Enter'); ariza['PUT .*kayit'] = (503, {}); f.get_by_role('button', name='Kaydet').click(); bekle(p, "document.querySelector('dialog.form [role=alert]').textContent.startsWith('İşlem tamamlanamadı')"); assert p.input_value('#f-baslik') == 'Yeni liste hazırla'
    ariza.clear(); f.get_by_role('button', name='Kaydet').click(); haber(p, 'Görev eklendi'); d = gonderilen[-1][2]; assert (d['baslik'], d['kime'], d['son'], d['oncelik'], d['asamalar']) == ('Yeni liste hazırla', None, gun(5), 'critical', [{'ad': 'İlk adım'}]), d
    p.locator('.pk', has_text='Yeni liste hazırla').wait_for(); assert p.locator('dialog.form').count() == 0

    # Detay ve ilerleme şeridi (K19), aşamalar, geçmiş; yazılan alan başka kayıtla silinmez
    kart('Saha turunu').locator('.gorev-ad').click(); t = p.locator('dialog.detay'); assert '#gorev-' + i['tur'] in p.url and '%50' in t.inner_text() and '1/2 aşama tamamlandı' in t.inner_text(); t.get_by_text('görevi oluşturdu').wait_for()
    t.get_by_role('button', name='Görevi tamamla').click(); assert '1 aşama bitmedi. Yine de tamamlansın mı?' in t.inner_text(); dugme(t, 'Vazgeç').click()
    t.get_by_label('Notlar').fill('Yarım kalan yazı'); t.get_by_role('checkbox', name='Ekibi bildir tamamlandı').click(); t.get_by_text('Tüm aşamalar tamamlandı.').wait_for(); assert t.get_by_label('Notlar').input_value() == 'Yarım kalan yazı'
    p.keyboard.press('Tab'); p.wait_for_timeout(300); t.get_by_label('Yeni öğe').fill('Son adım'); p.keyboard.press('Enter'); bekle(p, "document.querySelectorAll('.det .kl-r').length===3"); assert [a['ad'] for a in db[i['tur']]['asamalar']] == ['Rotayı çiz', 'Ekibi bildir', 'Son adım'] and db[i['tur']]['asamalar'][0]['bitti']
    dugme(t, 'Son adım: yukarı taşı').click(); bekle(p, "document.querySelectorAll('.det .kl-n')[1].value==='Son adım'"); t.get_by_label('Öncelik').select_option('low'); p.wait_for_timeout(200); assert db[i['tur']]['oncelik'] == 'low'
    dugme(t, 'Sabitle').click(); dugme(t, 'Sabitlendi').wait_for(); p.keyboard.press('Escape'); assert p.locator('dialog.detay').count() == 0 and '#gorev' not in p.url and p.locator('#m-sabit').get_by_role('button', name='Saha turunu planla').count() == 1 and p.evaluate("document.activeElement.className") == 'gorev-ad'

    # Kabul ve onay: gerekçesiz geri çevrilemez
    menu(p, 'Kabul ve onay').click(); assert [x.split('\n')[0].strip() for x in p.locator('main h2').all_inner_texts()] == ['Tamamlama onayımı bekleyenler 1', 'Onaya gönderdiklerim 0', 'Kabulümü bekleyenler 1', 'Amir onayımı bekleyenler 0', 'Ekibime başka birimden gelenler 0', 'Verdiğim, yanıt bekleyenler 0', 'Geri çevrilenler 0']
    dugme(p, 'Geri gönder').click(); q = p.locator('dialog.ui-dialog'); dugme(q, 'Gönder').click(); p.get_by_text('Gerekçe yazmadan gönderilemez.').wait_for(); p.locator('dialog.ui-dialog textarea').fill('İmza eksik'); dugme(p.locator('dialog.ui-dialog'), 'Gönder').click(); haber(p, 'Görev Ren Tanaka kişisine geri gönderildi'); assert db[i['onay']]['donus']['gerekce'] == 'İmza eksik'
    dugme(p, 'Kabul et').click(); haber(p, 'Görev kabul edildi'); assert db[i['kabul']]['kabul'] == 'kabul' and menu(p, 'Kabul ve onay').locator('em').inner_text() == '0'

    # Zil ve bildirimler
    p.locator('#zil').click(); z = p.locator('.zil-kutu'); z.get_by_text('Tüm bildirimleri gör').wait_for(); assert z.locator('.b-satir').count() == 3 and 'Mei Nakamura size “Arşiv kutularını say” görevini verdi · kabulünüz bekleniyor' in z.inner_text() and '2 gün önce' in z.inner_text()
    z.get_by_text('Tüm bildirimleri gör').click(); p.get_by_text('3 okunmamış bildirim.').wait_for(); p.get_by_role('button', name='Süresi geçti').click(); assert p.locator('main .b-satir').count() == 1; dugme(p, 'Okundu say').click(); p.get_by_text('2 okunmamış bildirim.').wait_for(); dugme(p, 'Okunmadı yap').click(); p.get_by_text('3 okunmamış bildirim.').wait_for()
    dugme(p, 'Tümünü okundu say').click(); p.get_by_text('0 okunmamış bildirim.').wait_for(); assert p.locator('.rozet-say').count() == 0

    # Arşiv ve çöp kutusu: yalnız geri alma, kalıcı silme yok
    menu(p, 'Tüm görevler').click(); kart('Koçan sayımı').locator('.gorev-ad').click(); dugme(p, 'Arşivle').click(); haber(p, 'Görev arşivlendi'); dugme(p, 'Arşivden çıkar').wait_for(); p.keyboard.press('Escape'); assert kart('Koçan sayımı').count() == 0
    menu(p, 'Arşiv').click(); kart('Koçan sayımı').wait_for(); menu(p, 'Tüm görevler').click(); dugme(p, 'Yeni liste hazırla: görev seçenekleri').click(); p.get_by_role('menuitem', name='Sil').click(); dugme(p.locator('dialog'), 'Sil').click(); haber(p, 'Çöp kutusuna taşındı')
    menu(p, 'Çöp kutusu').click(); p.get_by_text('1 görev. Geri alabilirsiniz.').wait_for(); assert 'Kalıcı' not in p.inner_text('body') and 'boşalt' not in p.inner_text('main'); p.get_by_role('button', name='geri al').click(); p.get_by_text('Çöp kutusu boş').wait_for()

    # Bugün: selamlama, hızlı satır, öneri
    menu(p, 'Bugün').click(); assert 'görev tamamlandı' in p.inner_text('.bugun'); p.fill('#bugun-yeni', 'Çay molası planı'); p.keyboard.press('Enter'); haber(p, 'Görev Bugün listesine eklendi'); assert gonderilen[-1][2]['son'] == gun(0) and p.input_value('#bugun-yeni') == ''; dugme(p, "Bugün'e ekle").first.click(); haber(p, 'Bugün listesine eklendi'); assert db[i['dosya']]['kisisel']['bugun']

    # Başka yerde değişen kayıt: uyarı ve güncel hâl
    menu(p, 'Tüm görevler').click(); p.get_by_role('tab', name='Liste').click(); db[i['html']].update(version=9, baslik='Değişen başlık'); p.get_by_role('checkbox', name='Kalın').click(); haber(p, 'başka bir yerde değişti'); p.locator('.tablo .gorev-ad', has_text='Değişen başlık').wait_for()

    # Boş, hata, yetkisiz ve doğrudan bağlantı
    db.clear(); p.evaluate('localStorage.clear()'); ac(p); p.get_by_text('Bu listede görev yok').wait_for()
    ariza['GET .*/gorevler$'] = (503, {'error': 'x'}); ac_ = p.goto(SAYFA); p.get_by_text('Görevler yüklenemedi').wait_for(); ariza.clear(); dugme(p, 'Tekrar dene').click(); p.get_by_text('Bu listede görev yok').wait_for()
    ariza['secenekler'] = (403, {'error': 'Bu işlem için personel kaydı gerekli'}); p.goto(SAYFA); p.get_by_text('Bu işlem için personel kaydı gerekli. Gerekliyse sistem yöneticinize başvurun.').wait_for(); assert p.get_by_role('link', name='Benim Sayfam').count() == 2
    ariza.clear(); ariza['context'] = (401, {}); p.goto(SAYFA); p.get_by_role('link', name='Giriş yap').wait_for(); ariza.clear(); i = tohum(); p.goto('about:blank'); ac(p, '#gorev-' + i['tur']); p.locator('dialog.detay').wait_for(); p.goto('about:blank'); p.goto(SAYFA + '&yeni=1'); p.locator('dialog.form').wait_for(); assert 'yeni=1' not in p.url

    # Dar ekran, dokunma ve az hareket
    n = yeni(390, 844, has_touch=True, reduced_motion='reduce'); ac(n); tas = lambda: n.evaluate('document.documentElement.scrollWidth'); assert tas() <= 390 and not n.locator('#menu').is_visible()
    dugme(n, 'Menüyü aç').click(); n.locator('#menu').wait_for(); n.keyboard.press('Escape'); n.locator('#menu').wait_for(state='hidden'); dugme(n, 'Menüyü aç').click(); menu(n, 'Kabul ve onay').click(); n.locator('#menu').wait_for(state='hidden'); assert tas() <= 390
    dugme(n, 'Menüyü aç').click(); menu(n, 'Tüm görevler').click(); n.get_by_role('tab', name='Pano').click(); assert tas() <= 390; n.locator('.pk', has_text='Saha turunu').locator('.gorev-ad').click(); assert n.locator('.det').evaluate('e=>e.scrollWidth<=390'); n.keyboard.press('Escape'); dugme(n, 'Oluştur').click(); assert n.locator('dialog.form').evaluate('e=>e.scrollWidth<=e.clientWidth')
    n.keyboard.press('Escape'); n.get_by_role('checkbox', name='Personel dosyalarını düzenle').click(); n.locator('.ef-b').wait_for(); assert n.locator('.efekt i').count() == 0
    assert not hatalar, hatalar; b.close(); print('PASS: yeni Görevler ekranı')
