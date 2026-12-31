"""EXA-130: Giyim Performans ekranları, portalın genel güvenlik kuralıyla (CSP) tarayıcıda. Doğrulama gerçek modülden, satırlar bellektedir; sayılar uydurmadır.
--gorsel DİZİN: ekran görüntüleri."""
import json, re, sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT), str(ROOT / 'portal')]
import giyim_performans as sayfa, insan_kaynaklari_fixture as fx, marka_fixture  # noqa: E402
from aidexa_people import giyim_performans as gp  # noqa: E402
from aidexa_people.domain import Invalid  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

B, UC, CSRF = 'https://portal.test', '/panel/people-v1/giyim-performans', 'test-csrf-0123456789'
TUR = {'.png': 'image/png', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml'}
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if '--gorsel' in sys.argv else None


class Sunucu:
    def __init__(self, yaz=True, bos=False):
        self.yazar, self.durum, self.istek, self.renk = yaz, 200, [], dict(hedef='#1d63ed', verilen='#c2410c', version=1)
        self.y = {} if bos else {2027: dict(yil=2027, hedef=9, arefe=True, ramazan='2027-03-09', kurban='2027-05-16', resmi=None, kapali=[], version=1, giris={})}

    def yanit(self, m, yol, d):
        if self.durum != 200: return self.durum, {'error': 'Veri servisi işlemi tamamlanamadı'}
        if m == 'GET': return 200, {'yaz': self.yazar, 'neden': '' if self.yazar else 'Rolünüz salt okunur; bu işlemi yapamazsınız.', 'renk': dict(self.renk), 'yillar': [self.y[k] for k in sorted(self.y)]}
        self.istek.append((m, yol, d)); p = yol.split('/')
        try:
            if p[1] == 'renk':
                if d['version'] != self.renk['version']: return 409, {'error': 'Renkler başka biri tarafından değiştirildi'}
                self.renk = {**gp.renkler(d), 'version': d['version'] + 1}; return 200, {'version': self.renk['version']}
            if p[1] == 'hafta':
                h = gp.hafta_kodu(p[2]).isoformat(); g = self.y[int(h[:4])]['giris']
                if g.get(h) != d['eski'] and g.get(h) != d['adet']: return 409, {'error': 'Bu haftanın sayısı başka biri tarafından değiştirildi'}
                if d['adet'] is None: g.pop(h, None)
                else: g[h] = d['adet']
                return 200, {'adet': d['adet']}
            yil = int(p[2])
            if m == 'PUT' and len(p) == 3: self.y[yil] = dict(yil=yil, **{k: v if isinstance(v, (bool, int)) else v.isoformat() for k, v in gp.ayar(d, yil).items()}, resmi=None, kapali=[], version=1, giris={}); return 200, {'version': 1}
            y = self.y[yil]
            if y['version'] != d['version']: return 409, {'error': 'Bu yılın kaydı başka biri tarafından değiştirildi'}
            y.update({'resmi': d['resmi'] and gp.tatiller(d['resmi'], yil, True), 'kapali': gp.tatiller(d['kapali'], yil, False)} if len(p) == 4 else {'hedef': d['hedef'], 'arefe': d['arefe']}); y['version'] += 1
            return 200, {'version': y['version']}
        except Invalid as e: return 400, {'error': str(e)}

    def sun(self, route):
        q = route.request; u = urlparse(q.url); yol = u.path
        if yol == '/giyim-performans' or yol.startswith('/giyim-performans/'): route.fulfill(body=sayfa.SAYFA, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': fx.CSP})
        elif yol.startswith(sayfa.VARLIK):
            ad = yol[len(sayfa.VARLIK):]; d = sayfa.klasor(ad); assert d, yol; route.fulfill(body=(d / ad).read_bytes(), content_type=TUR[Path(ad).suffix])
        elif yol == '/portal-v127/context': route.fulfill(json={'csrf': CSRF, 'name': 'Deneme'})
        elif yol == UC or yol.startswith(UC + '/'):
            if q.method != 'GET': assert q.headers.get('x-csrf-token') == CSRF
            kod, r = self.yanit(q.method, yol[len(UC):], json.loads(q.post_data) if q.post_data else None); route.fulfill(status=kod, json=r)
        elif not marka_fixture.sun(route, yol): route.fulfill(status=404)


def ac(b, s, yol='/giyim-performans', w=1280, hata=None):
    c = b.new_context(timezone_id='Europe/Istanbul', viewport={'width': w, 'height': 900}, device_scale_factor=2 if GORSEL else 1); c.route('**/*', s.sun); p = c.new_page(); p.set_default_timeout(8000)
    p.clock.set_fixed_time('2027-06-15T09:00:00+03:00')
    if hata is not None:
        p.on('pageerror', lambda e: hata.append(str(e))); p.on('console', lambda m: hata.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    p.goto(B + yol); p.wait_for_selector('#icerik[aria-busy=false]'); return p


def git(p, k): p.click(f'#menu [data-sayfa={k}]')
def cek(p, ad):
    if GORSEL: p.wait_for_timeout(250); p.screenshot(path=f'{GORSEL}/{ad}.png', full_page=True)
def bekle(p, ifade, arg=None):
    """Güvenlik kuralı metinden kod çalıştırmayı engellediği için wait_for_function yerine."""
    for _ in range(160):
        if p.evaluate(ifade, arg): return
        p.wait_for_timeout(50)
    raise AssertionError((ifade, arg, p.inner_text('#bildirim'), p.inner_text('#icerik')[:400]))
def toplam(p, n): bekle(p, 'n=>document.querySelector(".girisler tfoot").textContent.includes(n)', n)
def ileti(p, m): bekle(p, 'm=>{const e=document.getElementById("bildirim");return !e.hidden&&e.textContent.includes(m)}', m)
def kpi(p, i): return p.locator('.kpi b').nth(i).inner_text()


def hesap(p):
    """Hesap kuralları (GYP tasarım dokümanı, bölüm 2); beklenen gün sayıları burada takvimden ayrıca bulunur."""
    import calendar, datetime
    TATIL = {(1, 1), (3, 9), (3, 10), (3, 11), (4, 23), (5, 1), (5, 16), (5, 17), (5, 18), (5, 19), (7, 15), (8, 30), (10, 29)}
    gun = [sum(datetime.date(2027, a, g).weekday() != 6 and (a, g) not in TATIL for g in range(1, calendar.monthrange(2027, a)[1] + 1)) for a in range(1, 13)]
    r = p.evaluate('''async () => { const M = await import('/portal-v127/giyim-performans/motor.js'), y = (o={}) => ({yil:2027,hedef:9,arefe:true,ramazan:'2027-03-09',kurban:'2027-05-16',manuel:[],giris:{},...o}), H = o => M.hesapla(y(o)), h = H(), L = M.tatilListesi(y()), g = {};
      h.aylar[0].haftalar.forEach(w => g[w.kod] = w.hedef - 2); const e = H({giris:g}), t = (tarih, yarim) => [...L, {t:tarih, ad:'x', yarim}];
      const tas = H({resmi: L.map(k => k.t === '2027-08-30' ? {...k, t:'2027-09-01'} : k)});
      return {gun:h.aylar.map(a=>a.acik), hedef:h.aylar.map(a=>a.hedef), hafta:h.aylar.map(a=>a.haftalar.reduce((s,w)=>s+w.hedef,0)), kod:h.aylar.flatMap(a=>a.haftalar.map(w=>w.kod)), yil:[h.acik,h.hedef],
        manuel:H({manuel:[{t:'2027-01-04',ad:'x'},{t:'2027-01-04',ad:'x'}]}).acik, bos:H({manuel:[{t:'2027-01-03',ad:'x'},{t:'2027-01-01',ad:'x'}]}).acik, arefeKapali:H({manuel:[{t:'2027-03-08',ad:'x'}]}).acik, arefe:H({arefe:false}).acik,
        n:h.aylar[0].haftalar.length, kum:e.kum, kota:e.aylar[1].kota-h.aylar[1].hedef, sonraki:e.sonrakiKota===e.aylar[1].kota, ayni:H({resmi:L}).acik, silinen:H({resmi:L.filter(k=>k.t!=='2027-08-30')}).acik,
        tam:H({resmi:t('2027-05-20',false)}).acik, yarim:H({resmi:t('2027-05-20',true)}).acik, tas:[tas.aylar[7].acik-h.aylar[7].acik, tas.aylar[8].acik-h.aylar[8].acik], birlesik:M.tatiller(y({yil:2029,ramazan:'2029-02-14',kurban:'2029-04-24'}))['2029-04-23'].yarim} }''')
    assert r['gun'] == gun and r['hedef'] == [g * 9 for g in gun] == r['hafta'], r
    assert r['yil'] == [301, 2709] and r['manuel'] == 300 and r['bos'] == 301 and r['arefeKapali'] == 300 and r['arefe'] == 298, r
    assert r['kum'] == -2 * r['n'] and r['kota'] == 2 * r['n'] and r['sonraki'], r
    assert r['ayni'] == 301 and r['silinen'] == 302 and r['tam'] == 300 and r['yarim'] == 301 and r['tas'] == [1, -1] and r['birlesik'] is False, r
    for k in r['kod']: gp.hafta_kodu(k)  # ekranın bütün hafta kodlarını sunucu da kabul eder


with sync_playwright() as pw:
    b = pw.chromium.launch(); hata = []; s = Sunucu(); p = ac(b, s, hata=hata); hesap(p)
    assert (kpi(p, 0), kpi(p, 1), p.inner_text('#baslik')) == ('2.709', '0', 'Yönetim Paneli') and not s.istek
    assert p.locator('.sh-side .mrk-don').is_visible() and p.locator('.sh-top [data-us=kilavuz]').is_visible() and 'örnek' not in p.inner_text('main').replace('Örneğin', '').lower()

    # Bilgi girişi: hızlı yazım kaybolmaz, kayıt kalıcıdır, boşaltınca silinir
    git(p, 'giris'); p.click('#a-0'); assert p.evaluate('[...document.querySelectorAll(".aysecim button")].every(e=>{const r=e.getBoundingClientRect();return Math.abs(r.width-r.height)<1&&e.scrollWidth<=e.clientWidth})'); kod = p.locator('[data-hafta]').evaluate_all('l=>l.map(e=>e.dataset.hafta)'); assert kod[0] == '2027-01-01'
    p.focus('#g-' + kod[0]); p.keyboard.type('9'); p.keyboard.press('Enter'); p.keyboard.type('50'); p.keyboard.press('Enter'); p.keyboard.type('5')
    toplam(p, '59'); assert p.input_value('#g-' + kod[2]) == '5' and p.evaluate('document.activeElement.id') == 'g-' + kod[2]
    p.keyboard.type('0'); p.keyboard.press('Enter'); toplam(p, '109')
    assert s.y[2027]['giris'] == {kod[0]: 9, kod[1]: 50, kod[2]: 50}
    p.fill('#g-' + kod[0], 'abc'); p.press('#g-' + kod[0], 'Enter'); ileti(p, 'Yalnız tam sayı'); assert p.get_attribute('#g-' + kod[0], 'aria-invalid') == 'true' and s.y[2027]['giris'][kod[0]] == 9
    p.fill('#g-' + kod[0], ''); p.press('#g-' + kod[0], 'Enter'); toplam(p, '100'); assert kod[0] not in s.y[2027]['giris']; cek(p, 'giris')
    # Başkası değiştirdiyse üzerine yazılmaz; servis yanıt vermezse yazılan sayı ekranda kalır
    s.y[2027]['giris'][kod[1]] = 41; p.fill('#g-' + kod[1], '60'); p.press('#g-' + kod[1], 'Enter'); ileti(p, 'başka biri'); assert p.input_value('#g-' + kod[1]) == '41' and s.y[2027]['giris'][kod[1]] == 41
    s.durum = 503; p.fill('#g-' + kod[1], '61'); p.press('#g-' + kod[1], 'Enter'); ileti(p, 'Kaydedilemedi'); assert p.input_value('#g-' + kod[1]) == '61' and p.get_attribute('#g-' + kod[1], 'aria-invalid') == 'true'
    s.durum = 200; p.fill('#g-' + kod[1], '40'); p.press('#g-' + kod[1], 'Enter'); toplam(p, '90')
    p.reload(); p.wait_for_selector('#icerik[aria-busy=false]'); assert p.inner_text('#baslik') == 'Bilgi Girişi'; p.click('#a-0'); assert p.input_value('#g-' + kod[1]) == '40'

    # Haftalık hareketler: yalnız seçilen ay; sıralama ve süzme
    git(p, 'hafta'); p.select_option('#ay', '0'); assert 'Ocak 2027' in p.inner_text('#icerik h3') and p.locator('#icerik tbody tr').count() == len(kod)
    p.click('#s-hafta-4'); p.click('#s-hafta-4'); assert p.locator('th[aria-sort=descending]').count() == 1 and '50' in p.locator('#icerik tbody tr').first.inner_text()
    p.click('#f-hafta-4'); p.check('#pencere details[open] label:has-text("Girilmedi") input'); p.click('#pencere .ana'); bekle(p, 'n=>document.querySelectorAll("#icerik tbody tr").length===n', len(kod) - 2); p.click('.suzbilgi button'); assert p.locator('#icerik tbody tr').count() == len(kod); cek(p, 'hafta')

    # Tatiller: ekle, değiştir, sil, ilk listeye dön; metin HTML olarak yorumlanmaz; takvim açılan yılda başlar
    git(p, 'tatil'); k = p.locator('#resmi-t').bounding_box(); p.mouse.click(k['x'] + k['width'] - 18, k['y'] + k['height'] / 2); p.click('.tarih-gun:text-is("14")'); assert p.input_value('#resmi-t') and '2027' in p.input_value('#resmi-t')
    p.fill('#resmi-a', '<b>ek</b>'); p.click('#resmiform button.ax-dugme'); ileti(p, 'eklendi'); assert p.locator('tr:has-text("<b>ek</b>")').count() == 1 and len(s.y[2027]['resmi']) == 18, s.y[2027]['resmi']
    p.click('tr[data-t="2027-08-30"] .islem button >> nth=0'); p.fill('#da', 'Zafer Bayramı (taşındı)'); p.click('#dt'); p.keyboard.press('Control+a'); p.keyboard.type('31082027'); cek(p, 'tatil'); p.click('#dk'); ileti(p, 'değişti'); assert any(x['t'] == '2027-08-31' for x in s.y[2027]['resmi'])
    p.click('tr[data-t="2027-08-31"] .islem .sil'); p.click('#pencere button:has-text("Vazgeç")'); assert p.locator('tr[data-t="2027-08-31"]').count() == 1
    p.click('tr[data-t="2027-08-31"] .islem .sil'); p.click('#pencere .sil'); ileti(p, 'silindi'); assert not any(x['t'] == '2027-08-31' for x in s.y[2027]['resmi'])
    p.fill('#kapali-a', 'İdari izin'); p.click('#kapali-t'); p.keyboard.type('05052027'); p.click('#kapaliform button.ax-dugme'); ileti(p, 'eklendi'); assert s.y[2027]['kapali'] == [{'t': '2027-05-05', 'ad': 'İdari izin'}] and '1 gün düşülür' in p.locator('tr[data-t="2027-05-05"]').inner_text()
    p.click('#resmisifir'); p.click('#pencere .sil'); ileti(p, 'İlk tatil'); assert s.y[2027]['resmi'] is None
    p.click('tr[data-t="2027-03-08"] .islem button >> nth=0'); s.y[2027]['version'] += 1; p.click('#dk'); ileti(p, 'başka biri'); assert s.y[2027]['resmi'] is None

    # Kayıt sürerken panele geçilirse toplam kayıt bitince yenilenir; ay kutuları tablette de karedir
    git(p, 'giris'); p.click('#a-1'); k2 = p.locator('[data-hafta]').first.get_attribute('data-hafta'); p.evaluate("()=>{const f=window.fetch;window.fetch=async(...a)=>{if(a[1]&&a[1].method&&a[1].method!=='GET')await new Promise(r=>setTimeout(r,500));return f(...a)}}")
    p.fill('#g-' + k2, '7'); git(p, 'panel'); assert kpi(p, 1) == '90'; bekle(p, '()=>document.querySelectorAll(".kpi b")[1].textContent==="97"'); assert s.y[2027]['giris'][k2] == 7
    git(p, 'giris'); p.fill('#g-' + k2, '8'); git(p, 'yillar'); p.fill('#yh-2027', '12'); bekle(p, '()=>document.querySelector(".yil").textContent.includes("98")'); assert p.input_value('#yh-2027') == '12'; p.press('#yh-2027', 'Enter'); ileti(p, 'ayarı kaydedildi'); assert s.y[2027]['hedef'] == 12 and s.y[2027]['giris'].pop(k2) == 8; s.y[2027]['hedef'] = 9
    p.set_viewport_size({'width': 900, 'height': 900}); git(p, 'giris'); assert p.evaluate('[...document.querySelectorAll(".aysecim button")].every(e=>{const r=e.getBoundingClientRect();return Math.abs(r.width-r.height)<1&&e.scrollWidth<=e.clientWidth})'); p.set_viewport_size({'width': 1280, 'height': 900}); p.reload(); p.wait_for_selector('#icerik[aria-busy=false]')

    # Deniz Feneri logosu ekranda yalnız giriş formunda, yazdırılan çıktıda her ekranda (GYP-K14)
    gorunen = '()=>[...document.querySelectorAll("img[src$=\\"/giyim-performans/logo.png\\"]")].filter(e=>e.offsetParent&&e.naturalWidth>0).map(e=>e.closest(".formbas")?"form":"cikti")'
    for k in ('panel', 'giris', 'hafta', 'tatil', 'yillar', 'ayarlar'):
        git(p, k); bekle(p, '()=>[...document.images].every(e=>e.complete)'); assert p.evaluate(gorunen) == (['form'] if k == 'giris' else []), k
        p.emulate_media(media='print'); assert p.evaluate(gorunen) == ['cikti'] and not p.locator('.sh-top').is_visible() and p.inner_text('#yazalt').startswith({'panel': 'Yönetim Paneli · 2027', 'giris': 'Bilgi Girişi · ', 'hafta': 'Haftalık Hareketler · ', 'tatil': 'Tatiller · 2027', 'yillar': 'Takip Yılları · 2027', 'ayarlar': 'Ayarlar'}[k]), k
        p.emulate_media(media='screen')
    p.evaluate('()=>{window.print=()=>{window.yazdi=(window.yazdi||0)+1}}'); p.click('#yazdir'); bekle(p, '()=>window.yazdi===1')
    # Yazdır süren kaydı bekler; kayıt başarısızsa kaydedilmemiş sayı çıktıya girmez
    git(p, 'yillar'); p.emulate_media(media='print'); assert not p.locator('#yilform').is_visible() and 'Yeni takip yılı aç' not in p.inner_text('#icerik'); p.emulate_media(media='screen')
    p.evaluate('()=>{const f=window.fetch;window.fetch=async(...a)=>{await new Promise(r=>setTimeout(r,300));return f(...a)};window.print=()=>{window.cikti=document.querySelector("#icerik").innerText}}')
    p.fill('[data-yh="2027"]', '12'); p.click('#yazdir'); bekle(p, '()=>window.cikti'); assert '3.600' in p.evaluate('window.cikti')
    p.fill('[data-yh="2027"]', '9'); p.press('[data-yh="2027"]', 'Enter'); bekle(p, '()=>document.querySelector("#icerik").innerText.includes("2.700")')
    git(p, 'giris'); p.click('#a-0'); p.evaluate('()=>{window.cikti=null}'); s.durum = 503; p.fill('#g-' + kod[1], '44'); p.click('#yazdir'); ileti(p, 'Yazdırılmadı'); assert p.evaluate('window.cikti') is None and 'Kaydedilemedi' in p.inner_text('#bildirim')
    s.durum = 200; p.fill('#g-' + kod[1], '40'); p.click('#yazdir'); bekle(p, '()=>window.cikti'); toplam(p, '90')

    # Yönetim paneli ve arama
    git(p, 'panel'); assert (kpi(p, 0), kpi(p, 1)) == ('2.700', '90') and p.locator('.halka').count() == 2 and p.locator('.ay').count() == 12; cek(p, 'panel')
    assert p.evaluate('[...document.querySelectorAll(".sutun i.h")].every(e=>e.getBoundingClientRect().height>50)')  # sütun boyu güvenlik kuralına takılmaz
    p.click('#d-suruyor'); assert p.locator('.ay').count() == 1; p.click('#d-')
    p.keyboard.press('Control+k'); p.keyboard.type('MAYIS 2'); p.keyboard.press('ArrowDown'); p.keyboard.press('Enter'); assert p.inner_text('#baslik') == 'Bilgi Girişi' and 'Mayıs 2027' in p.inner_text('#icerik h3')
    p.keyboard.press('Control+k'); assert 'MAYIS 2' in p.inner_text('#arapanel'); p.keyboard.press('Escape'); assert p.evaluate('document.activeElement.id') == 'aradugme'
    p.go_back(); bekle(p, '()=>document.getElementById("baslik").textContent==="Yönetim Paneli"')

    # Yeni takip yılı: önceki yıl değişmez, açığı yeni yıla devretmez (GYP-K08)
    git(p, 'yillar'); once = json.dumps(s.y[2027]); assert p.input_value('#yr') == '26.02.2028'; cek(p, 'yillar'); p.click('#yilform button.ana'); ileti(p, '2028 takip yılı'); assert p.input_value('#yil') == '2028' and json.dumps(s.y[2027]) == once
    ek = p.evaluate("async()=>{const T=await import('/portal-v127/giyim-performans/temel.js');return [T.H(2027).ek,T.H(2028).aylar[0].kota-T.H(2028).aylar[0].hedef]}"); assert ek[0] > 0 and ek[1] == 0, ek
    git(p, 'yillar'); p.fill('#yh-2028', '10'); p.press('#yh-2028', 'Tab'); ileti(p, 'ayarı kaydedildi'); p.select_option('#ya-2028', '0'); bekle(p, '()=>!document.querySelector("#ya-2028").disabled'); assert (s.y[2028]['hedef'], s.y[2028]['arefe'], s.y[2027]['hedef']) == (10, False, 9)

    # Fark sütunu hizalı: başlık, satırlar ve toplam aynı sağ kenarda biter
    git(p, 'yillar'); p.click('.yil:has(#yh-2027) button'); git(p, 'giris'); p.click('#a-0')
    assert p.evaluate('''()=>{const r=e=>{const g=document.createRange();g.selectNodeContents(e);return Math.round(g.getBoundingClientRect().right)};return new Set([...document.querySelectorAll('.girisler .sag')].filter(e=>e.textContent).map(r)).size}''') == 1

    # Ayarlar: grafik renkleri değişir, kalıcıdır, iki sütun aynı renkte olamaz
    git(p, 'ayarlar'); assert p.is_disabled('#r-verilen-1d63ed') and not p.locator('#renkilk').count(); p.check('#r-hedef-6d28d9', force=True); ileti(p, 'rengi kaydedildi'); assert s.renk['hedef'] == '#6d28d9'; cek(p, 'ayarlar')
    p.reload(); p.wait_for_selector('#icerik[aria-busy=false]'); git(p, 'panel'); assert p.evaluate('getComputedStyle(document.querySelector(".sutun i.h")).backgroundColor') == 'rgb(109, 40, 217)'
    git(p, 'ayarlar'); s.renk['version'] += 1; p.click('#renkilk'); ileti(p, 'başka biri'); p.click('#renkilk'); bekle(p, '()=>!document.querySelector("#renkilk")'); assert (s.renk['hedef'], s.renk['verilen']) == ('#1d63ed', '#c2410c')

    # Her düğmede simge, dar ekranda taşma yok
    for w in (1280, 375):
        p.set_viewport_size({'width': w, 'height': 900})
        for k in ('panel', 'giris', 'hafta', 'tatil', 'yillar', 'ayarlar'):
            git(p, k); assert p.evaluate('document.documentElement.scrollWidth') <= w, (w, k, p.evaluate('document.documentElement.scrollWidth'))
            assert not p.evaluate('[...document.querySelectorAll("button")].filter(b=>b.offsetParent&&!b.querySelector("svg")&&!b.matches(".ay,.grafik button,.mrk-anlam")).map(b=>b.textContent)'), k
            if w == 375: cek(p, 'dar-' + k)

    # Alt menü adresleri, yalnız görüntüleme, boş ve hata durumları
    for yol, ad in (('hedefler', 'Bilgi Girişi'), ('gerceklesme', 'Haftalık Hareketler'), ('performans', 'Yönetim Paneli')): assert ac(b, s, '/giyim-performans/' + yol, hata=hata).inner_text('#baslik') == ad
    p = ac(b, Sunucu(yaz=False), hata=hata); assert 'salt okunur' in p.inner_text('#salt'); git(p, 'giris'); assert p.locator('[data-hafta]:not([disabled])').count() == 0
    git(p, 'tatil'); assert not p.locator('form.satir,.islem').count(); git(p, 'yillar'); assert not p.locator('#yilform').count(); git(p, 'ayarlar'); assert p.is_disabled('#r-hedef-6d28d9')
    s = Sunucu(bos=True); p = ac(b, s, hata=hata); assert p.inner_text('#baslik') == 'Takip Yılları'; p.click('#yilform button.ana'); ileti(p, '2027 takip yılı'); assert 2027 in s.y
    s = Sunucu(); s.durum = 503; p = ac(b, s, hata=hata); assert 'Kayıtlar açılamadı' in p.inner_text('#icerik'); s.durum = 200; p.click('#icerik button'); p.wait_for_selector('.kpiler')
    s.durum = 403; p = ac(b, s, hata=hata); assert not p.locator('#icerik button').count()
    assert not hata, hata[:5]; b.close(); print('Giyim Performans: hesap, giriş, tatil, yıl, arama, yetki ve dar ekran tamam')
