"""EXA-137: Şartlı Bağış ekranları, portalın genel güvenlik kuralıyla (CSP) tarayıcıda. Kurallar gerçek modülden, kayıtlar bellektedir; adlar uydurmadır.
--gorsel DİZİN: ekran görüntüleri."""
import copy, io, json, re, sys, zipfile
from pathlib import Path
from urllib.parse import quote, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT), str(ROOT / 'portal')]
import sartli_bagis as sayfa, insan_kaynaklari_fixture as fx, marka_fixture  # noqa: E402
from aidexa_people import sartli_bagis as sb  # noqa: E402
from aidexa_people.domain import Conflict, Invalid, Missing  # noqa: E402
from aidexa_people.yetki_kapi import Karar  # noqa: E402
from sartli_bagis_fixture import ROL, Servis, ornek  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

B, UC, CSRF = 'https://portal.test', '/panel/people-v1/sartli-bagis', 'test-csrf-0123456789'
TUR = {'.png': 'image/png', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml'}
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if '--gorsel' in sys.argv else None
SALT = Karar('u', [({'app/restricted-donation/tahsis': 1}, None, 'tam')])


class Sunucu:
    def __init__(self, s, yaz=True): self.s, self.k, self.durum, self.kopar, self.boy = s, None if yaz else SALT, 200, 0, 0

    def yanit(self, m, yol, d):
        s, (p, a) = self.s, (yol.strip('/').split('/'), (self.s.kim, ROL, self.k))
        if self.durum != 200: return self.durum, {'error': 'Veri servisi işlemi tamamlanamadı'}
        try:
            if m == 'GET' and p == ['']: return 200, s.oku(*a[1:])
            if m == 'GET' and p[0] == 'sablon': return 200, s.sablon(*a[1:], p[1])
            if m == 'GET': return 200, s.bagis_raporu(*a[1:], p[2], p[3])
            if p[0] == 'rapor': return 200, s.belge_raporu(*a[1:], d, p[2])
            if p[0] == 'aktar': return 200, (s.aktar_denetle if len(p) == 2 else s.aktar)(*a, d)
            if p[0] == 'geri-al': return 200, s.geri_al(*a, d)
            return 200, getattr(s, p[0] + ('_yaz' if m == 'PUT' else '_sil'))(*a, p[1], d)
        except Invalid as e: return 400, {'error': str(e), **({'code': e.code} if hasattr(e, 'code') else {})}
        except Missing as e: return 404, {'error': str(e)}
        except Conflict as e: return 409, {'error': str(e)}

    def sun(self, route):
        q = route.request; yol = urlparse(q.url).path
        if yol == '/sartli-bagis' or yol.startswith('/sartli-bagis/'): route.fulfill(body=sayfa.SAYFA, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': fx.CSP})
        elif yol.startswith(sayfa.VARLIK):
            ad = yol[len(sayfa.VARLIK):]; d = sayfa.klasor(ad); assert d, yol; route.fulfill(body=(d / ad).read_bytes(), content_type=TUR[Path(ad).suffix])
        elif yol == '/portal-v127/context': route.fulfill(json={'csrf': CSRF, 'name': 'Deneme'})
        elif yol == UC or yol.startswith(UC + '/'):
            if q.method != 'GET': assert q.headers.get('x-csrf-token') == CSRF; self.boy = len(q.post_data)
            kod, r = self.yanit(q.method, yol[len(UC):], json.loads(q.post_data) if q.post_data else None)
            if self.kopar and q.method != 'GET': self.kopar -= 1; route.abort()  # kayıt yapıldı, yanıt gelmedi
            elif isinstance(r, tuple): route.fulfill(body=r[2], content_type=r[1], headers={'Content-Disposition': "attachment; filename*=UTF-8''" + quote(r[0])})
            else: route.fulfill(status=kod, json=r)
        elif not marka_fixture.sun(route, yol): route.fulfill(status=404)


def ac(b, s, yol='/sartli-bagis', w=1280, hata=None):
    c = b.new_context(timezone_id='Europe/Istanbul', viewport={'width': w, 'height': 900}, accept_downloads=True); c.route('**/*', s.sun); p = c.new_page(); p.set_default_timeout(8000)
    p.clock.set_fixed_time('2026-12-31T09:00:00+03:00')
    if hata is not None:
        p.on('pageerror', lambda e: hata.append(str(e))); p.on('console', lambda m: hata.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    p.goto(B + yol); p.wait_for_selector('#icerik[aria-busy=false]'); return p


def git(p, k): p.click(f'#menu [data-sayfa={k}]')
def cek(p, ad):
    if GORSEL: p.evaluate("scrollTo(0,0)"); p.wait_for_timeout(150); p.screenshot(path=f'{GORSEL}/{ad}.png', full_page=True)
def bekle(p, metin, yer='#ileti'):
    try: p.locator(yer).get_by_text(metin).first.wait_for()
    except Exception: raise AssertionError((metin, p.inner_text('#ileti'), p.inner_text('#icerik')[:1500])) from None
def baslik(p, m): assert p.inner_text('#icerik h1').strip() == m, p.inner_text('#icerik h1')
def doldur(p, **d):
    for k in d:
        if k in ('ara', 'kara', 'b-ara') and not p.locator('#' + k).is_visible(): p.click(f'#{k}-d')
    for k, v in d.items(): (p.select_option if p.locator('#' + k).evaluate('e=>e.tagName') == 'SELECT' else p.fill)('#' + k, **({'label': v} if p.locator('#' + k).evaluate('e=>e.tagName') == 'SELECT' else {'value': v}))
def kaydet(p): p.click('#icerik form button[type=submit]')
def hata_metni(p, k, m): bekle(p, m, f'#{k}-h'); assert p.get_attribute('#' + k, 'aria-invalid') == 'true'
def indir(p, sec):
    with p.expect_download() as d: p.click(sec)
    return d.value.suggested_filename, Path(d.value.path()).read_bytes()
def satirlar(p): return p.locator('#icerik .ax-tablo tbody tr').count()


def yaz_xlsx(sablon, satir):
    """İndirilen şablonun ilk sayfasına satır ekler."""
    g, c = zipfile.ZipFile(io.BytesIO(sablon)), io.BytesIO()
    h = lambda v, i, r: f'<c r="{chr(65 + i)}{r}"' + (f'><v>{v}</v></c>' if isinstance(v, (int, float)) else f' t="inlineStr"><is><t>{v}</t></is></c>')
    x = ''.join(f'<row r="{r}">' + ''.join(h(v, i, r) for i, v in enumerate(s) if v != '') + '</row>' for r, s in enumerate(satir, 2))
    with zipfile.ZipFile(c, 'w', zipfile.ZIP_DEFLATED) as f:
        for n in g.namelist(): m = g.read(n); f.writestr(n, m.replace(b'</sheetData>', x.encode() + b'</sheetData>') if n.endswith('sheet1.xml') else m)
    return {'name': 'dolu.xlsx', 'mimeType': "application/octet-stream", 'buffer': c.getvalue()}


with sync_playwright() as pw:
    b = pw.chromium.launch(); hata = []

    # Boş başlangıç: önce şart tanımlanır, sonra bağış girilir, sonra aileye verilir
    s = Sunucu(Servis()); p = ac(b, s, hata=hata); baslik(p, 'Genel bakış'); assert 'Henüz bağış girilmedi' in p.inner_text('#icerik'); cek(p, 'bos')
    git(p, 'giris'); assert 'Önce Tanımlar ve ayarlar' in p.inner_text('#g-sart-h'); git(p, 'tanim'); kaydet(p); hata_metni(p, 'yeni-sart', 'Şartın adını yaz.')
    for x in ('Gıda', 'Kış yardımı'): doldur(p, **{'yeni-sart': x}); kaydet(p); bekle(p, x + ' eklendi')
    doldur(p, **{'yeni-sart': 'GIDA'}); kaydet(p); hata_metni(p, 'yeni-sart', 'zaten var')
    git(p, 'giris'); kaydet(p); hata_metni(p, 'g-no', 'Bu alanı doldur.'); hata_metni(p, 'g-tutar', 'Sıfırdan büyük'); assert p.evaluate('document.activeElement.id') == 'g-no'
    doldur(p, **{'g-tarih': '01.12.2026', 'g-no': 'ÖRN-001', 'g-bId': 'B-0001', 'g-bAd': 'Örnek Bağışçı 1', 'g-sart': 'Gıda'}); p.click('.secenek:has-text("Alışveriş kartı")'); doldur(p, **{'g-adet': '10', 'g-tutar': '2.500'}); assert '25.000 TL' in p.inner_text('.toplam')
    s.kopar = 1; kaydet(p); bekle(p, 'Bağış kaydedildi: ÖRN-001, 25.000 TL.'); baslik(p, 'Bağış raporu: ÖRN-001'); assert len(s.s.b.t['bagis']) == 1  # yanıt gelmese de tek kayıt
    p.click('.bas .ana'); doldur(p, **{'v-aId': 'A-0001', 'v-aAd': 'Örnek Aile 1', 'v-miktar': '11', 'v-tarih': '30.11.2026', 'v-makbuz': 'GM-1'}); assert 'Yetmiyor' in p.inner_text('.secili'); kaydet(p); hata_metni(p, 'v-miktar', 'en fazla 10 kart'); hata_metni(p, 'v-tarih', '01.12.2026 tarihinde alındı')
    doldur(p, **{'v-miktar': '4', 'v-tarih': '05.12.2026'}); assert '6 kart' in p.inner_text('.secili'); cek(p, 'ver'); kaydet(p); bekle(p, 'Örnek Aile 1 için 4 kart kaydedildi. Kalan 6 kart.'); assert 'Kısmen verildi' in p.inner_text('.bas')
    p.click('#ileti button'); bekle(p, 'geri alındı'); assert not s.s.b.t['cikis']

    # Dolu kayıtlarla: genel bakış, süzme, sıralama
    kayit, o = ornek(); s = Sunucu(kayit); p = ac(b, s, hata=hata); m = p.inner_text('#icerik'); assert '7.500,5 TL' in m and '0 kart' in m; cek(p, 'genel')
    p.click('.kutu.kismen'); baslik(p, 'Şartlı bağışlar'); assert satirlar(p) == 1; p.click('#durumlar button >> nth=0'); assert satirlar(p) == 3; cek(p, 'bagislar')
    doldur(p, ara='ÖRNEK BAĞIŞÇI 2'); assert satirlar(p) == 1; doldur(p, ara=''); doldur(p, tur='Nakit para'); assert satirlar(p) == 2; doldur(p, tur='Tümü'); ilk = lambda: p.inner_text('.ax-tablo tbody tr >> nth=0')
    p.click('#s-liste-no'); assert 'ÖRN-001' in ilk() and p.evaluate('document.activeElement.id') == 's-liste-no'; p.click('#s-liste-no'); assert 'ÖRN-003' in ilk() and p.locator('th[aria-sort=descending]').count() == 1

    # Bağışçılar: her bağışçı tek satır; ada ve verilmemiş sayısına basınca yalnız o kişinin bağışları
    git(p, 'bagiscilar'); baslik(p, 'Bağışçılar'); assert satirlar(p) == 2; x = p.inner_text('.ax-tablo tbody tr >> nth=0').split('\n'); x = ' '.join(x).replace('\t', ' '); assert 'B-0001' in x and '11.500,5 TL' in x and '7.500,5 TL' in x, x; cek(p, 'bagiscilar')
    # Nakit ve kart ayrı kutularda; kutuya basınca yalnız o tür, yeniden basınca hepsi
    bas = lambda: p.inner_text('.ax-tablo thead'); assert '7.500,5 TL' in p.inner_text('#ktur-nakit') and '0 kart' in p.inner_text('#ktur-kart') and p.locator('#ktur-kart').bounding_box()['height'] <= 66 and p.locator('#ktur svg').count() == 2
    p.click('#ktur-nakit'); assert satirlar(p) == 1 and 'Nakit kalan' in bas() and 'Kart' not in bas() and p.get_attribute('#ktur-nakit', 'aria-pressed') == 'true' and p.evaluate('document.activeElement.id') == 'ktur-nakit'; cek(p, 'bagiscilar-nakit')
    p.click('#ktur-kart'); assert satirlar(p) == 1 and 'B-0002' in ilk() and 'Nakit' not in bas(); p.click('[aria-label="Örnek Bağışçı 2 bağışlarını göster"]'); assert p.input_value('#tur') == 'kart' and satirlar(p) == 1; git(p, 'bagiscilar'); p.click('#ktur-kart'); assert satirlar(p) == 2 and 'Nakit' in bas() and 'Kart' in bas()
    p.click('#kdurum button >> nth=1'); assert satirlar(p) == 1 and 'Örnek Bağışçı 1' in p.inner_text('.ax-tablo tbody'); p.click('[aria-label="Örnek Bağışçı 1: verilmemiş 1 bağışı göster"]'); baslik(p, 'Şartlı bağışlar'); assert satirlar(p) == 1 and 'ÖRN-003' in ilk()
    p.click('#durumlar button >> nth=0'); assert satirlar(p) == 2; git(p, 'bagiscilar'); p.click('#kdurum button >> nth=0'); doldur(p, kara='bağışçı 2'); assert satirlar(p) == 1; doldur(p, kara='yok'); assert 'uyan bağışçı yok' in p.inner_text('#icerik'); doldur(p, kara=''); p.click('[aria-label="Örnek Bağışçı 2 bağışlarını göster"]'); assert satirlar(p) == 1 and 'ÖRN-002' in ilk()
    doldur(p, ara=''); assert satirlar(p) == 3

    # Arama (KAR-035): Ctrl + K, ok tuşları, Enter, Esc, son aramalar; sütundaki Filtrele de aramayı açar
    git(p, 'bagiscilar'); odak = lambda: p.evaluate('document.activeElement.id'); assert not p.locator('#kara').is_visible() and p.locator('#kara-d').bounding_box()['height'] == 36
    p.keyboard.press('Control+k'); assert odak() == 'kara' and 'Eşleşen sonuçlar' in p.inner_text('#kara-p') and '2 kayıt' in p.inner_text('#kara-p'); cek(p, 'bagiscilar-arama')
    p.keyboard.press('ArrowDown'); p.keyboard.press('ArrowDown'); p.keyboard.press('Enter'); assert satirlar(p) == 1 and 'B-0002' in ilk() and odak() == 'kara-d' and p.input_value('#kara') == 'B-0002' and p.locator('#kara').is_visible() and not p.locator('#kara-p').is_visible(); cek(p, 'bagiscilar-aranan')
    p.click('[aria-label="Aramayı temizle"]'); assert satirlar(p) == 2 and not p.locator('#kara').is_visible(); p.click('[aria-label="Bağışçı sütununu filtrele"]'); assert odak() == 'kara' and 'Son aramalar' in p.inner_text('#kara-p'); p.click('[aria-label="B-0002 aramasını sil"]'); assert 'Son aramalar' not in p.inner_text('#kara-p')
    p.keyboard.type('olmayan'); assert 'Eşleşen sonuç bulunamadı' in p.inner_text('#kara-p'); p.keyboard.press('Escape'); assert odak() == 'kara-d'; p.click('[aria-label="Aramayı temizle"]'); p.keyboard.press('Control+k'); p.click('h1'); assert not p.locator('#kara-p').is_visible()
    # Panel, tabloyla aynı listeyi gösterir (durum süzgeci dahil); Tab ile çıkınca kapanır; bağışçı eski adıyla da bulunur
    p.click('#kdurum button >> nth=1'); p.keyboard.press('Control+k'); assert '1 kayıt' in p.inner_text('#kara-p'); p.keyboard.type('B-0002'); assert '0 kayıt' in p.inner_text('#kara-p') and 'uyan bağışçı yok' in p.inner_text('#icerik'); p.click('[aria-label="Aramayı temizle"]'); p.click('#kdurum button >> nth=0')
    p.keyboard.press('Control+k'); [p.keyboard.press('Tab') for _ in range(4)]; p.wait_for_selector('#kara-p', state='hidden'); git(p, 'bagislar'); p.click('#durumlar button:has-text("Verilmedi")'); n = satirlar(p); p.keyboard.press('Control+k'); assert f'{n} kayıt' in p.inner_text('#ara-p'); p.keyboard.press('Escape'); p.click('#durumlar button >> nth=0')
    k2, o2 = ornek(); k2.bagis(sart=o2['gida'], no='ÖRN-070', bId='B-0001', bAd='Yeni Adlı Bağışçı', tarih='2026-12-20'); p2 = ac(b, Sunucu(k2), hata=hata); git(p2, 'bagiscilar'); assert 'Yeni Adlı Bağışçı' in p2.inner_text('#icerik'); doldur(p2, kara='örnek bağışçı 1'); assert satirlar(p2) == 1 and 'Yeni Adlı Bağışçı' in p2.inner_text('.ax-tablo tbody')

    # Bağış düzeltme: verilmiş bağışın şartı uyarıyla değişir, geri alınır; başkası değiştirdiyse güncel hâli gelir
    p.click('[aria-label="ÖRN-001 numaralı bağışın raporunu aç"]'); cek(p, 'rapor'); p.click('#bagis-sil'); assert 'Önce aşağıdaki verilenleri sil' in p.inner_text('#icerik')
    p.click('button:has-text("Bağışı düzelt")'); assert p.input_value('#g-tutar') == '10.000' and p.locator('#g-adet').is_hidden(); cek(p, 'duzelt'); doldur(p, **{'g-tutar': '3000'}); kaydet(p); hata_metni(p, 'g-tutar', '4.000 TL verilmiş')
    doldur(p, **{'g-tutar': '10000', 'g-sart': 'Gıda'}); kaydet(p); assert 'Bu bağıştan ailelere 1 kez verilmiş' in p.inner_text('.dikkat'); assert kayit.b.t['bagis'] and p.inner_text('form button[type=submit]').strip() == 'Evet, şartı düzelt'; cek(p, 'sart-uyari'); kaydet(p); bekle(p, '1 verilen kaydının amacı da Gıda oldu.')
    p.click('#ileti button'); bekle(p, 'geri alındı'); p.click('[aria-label="ÖRN-003 numaralı bağışın raporunu aç"]'); p.click('button:has-text("Bağışı düzelt")'); kayit.bagis(o['bos'], version=1, sart=o['egitim'], no='ÖRN-003', tutar=2000); doldur(p, **{'g-tutar': '1.700'}); kaydet(p); bekle(p, 'başka biri tarafından değiştirildi'); assert p.input_value('#g-tutar') == '2.000'  # form güncel hâliyle gelir, ikinci Kaydet başkasının değişikliğini ezmez
    kaydet(p); bekle(p, 'Bağış düzeltildi'); assert not p.locator('#ileti button').count()  # değişiklik yoksa geri alma yoktur
    # Form açıkken bu bağıştan verildiyse şart değişikliği yine onayla geçer
    p.click('button:has-text("Bağışı düzelt")'); v, _ = kayit.cikis(amac=o['egitim'], bagis=o['bos'], miktar=1, makbuz='GM-ÖRN-50'); doldur(p, **{'g-sart': 'Gıda'}); kaydet(p); p.wait_for_selector('.dikkat'); kaydet(p); bekle(p, 'amacı da Gıda oldu'); p.click('#ileti button'); bekle(p, 'geri alındı'); kayit.yap('cikis_sil', v, version=1); p.reload(); p.wait_for_selector('#icerik[aria-busy=false]')

    # Verilenler: düzelt, sil
    git(p, 'verilenler'); assert satirlar(p) == 2; p.click('[aria-label="Örnek Aile 1, 05.12.2026 kaydını düzelt"]'); assert p.input_value('#v-miktar') == '4.000' and '10.000 TL' in p.inner_text('.secili'); doldur(p, **{'v-makbuz': 'GM-ÖRN-02'}); kaydet(p); hata_metni(p, 'v-makbuz', 'başka bir bağışa bağlı')
    doldur(p, **{'v-makbuz': 'GM-ÖRN-01', 'v-miktar': '5000,5'}); kaydet(p); bekle(p, '5.000,5 TL olarak düzeltildi'); git(p, 'verilenler'); p.click('[aria-label="Örnek Aile 2, 06.12.2026 kaydını sil"]'); assert 'Evet, sil' in p.inner_text('#icerik'); p.click('button:has-text("Evet, sil")'); bekle(p, '10 kart kaydı silindi'); assert satirlar(p) == 1; p.click('#ileti button'); bekle(p, 'geri alındı')

    # Aileye ver: yalnız amaca uyan bağışlar; kayıtlı aile adı kendiliğinden gelir
    git(p, 'ver'); assert p.is_disabled('#v-bagis'); doldur(p, **{'v-amac': 'Gıda'}); assert 'Başka şartlı bağıştan verilemez' in p.inner_text('#v-amac-h'); doldur(p, **{'v-amac': 'Eğitim', 'v-aId': 'a-0002'}); assert p.locator('#v-bagis option').count() == 2 and p.input_value('#v-aAd') == 'Örnek Aile 2'

    # Belge takibi ve gerçek dosyalar
    git(p, 'belge'); m = p.inner_text('#icerik'); assert 'Teslim edilmedi' in m and 'GM-ÖRN-02' in m; cek(p, 'belge'); doldur(p, **{'b-ara': 'gm-örn-02'}); assert satirlar(p) == 2; ad, v = indir(p, '.bas button:has-text("Excel")'); x = zipfile.ZipFile(io.BytesIO(v)).read('xl/worksheets/sheet1.xml').decode(); assert ad == 'sartli-bagis-belge-takibi.xlsx' and 'ÖRN-002' in x and 'ÖRN-001' not in x
    doldur(p, **{'b-ara': '', 'b-bas': '02.12.2026', 'b-son': '02.12.2026'}); assert satirlar(p) == 2; ad, v = indir(p, '.bas button:has-text("PDF")'); assert v.startswith(b'%PDF'); p.click('.ax-tablo tbody button >> nth=0'); ad, v = indir(p, '.bas button:has-text("PDF")'); assert ad == 'sartli-bagis-ÖRN-002.pdf' or ad.endswith('.pdf')

    # Şablonla aktarım
    git(p, 'aktar'); cek(p, 'aktar'); once = copy.deepcopy(kayit.b.t)
    for liste, sonuc in (('Bağışlar', 'Bu belge numarası daha önce girilmiş.'), ('Ailelere verilenler', 'Bu belge numarasıyla bağış yok.')):  # KAR-058: örnek liste yalnız gösterir
        p.click(f'.ax-aktar-liste button:has-text("{liste}")'); p.click('button:has-text("Örnek listeyle dene")'); bekle(p, 'hiçbiri kaydedilmez', '#icerik'); bekle(p, sonuc, '#icerik'); assert not p.locator('#icerik button:has-text("aktar")').count(); cek(p, 'aktar-ornek'); p.click('#icerik button:has-text("Geri dön")')
    assert kayit.b.t == once; p.click('.ax-aktar-liste button:has-text("Bağışlar")')
    ad, v = indir(p, 'button:has-text("Şablonu indir")'); assert ad == 'sartli-bagis-bagislar-sablonu.xlsx'; bekle(p, 'Şablon indirildi.', '#icerik')
    p.set_input_files('input[type=file]', {'name': 'x.xlsx', 'mimeType': 'x', 'buffer': b'x'}); bekle(p, 'Excel dosyası değil', '#icerik'); p.set_input_files('input[type=file]', yaz_xlsx(v, [])); bekle(p, 'doldurulmuş satır yok', '#icerik')
    p.set_input_files('input[type=file]', yaz_xlsx(v, [[46361, 'ÖRN-010', 'B-10', 'Örnek Bağışçı 10', 'Gıda', '', 2500], ['05.12.2026', 'ÖRN-011', 'B-11', 'Örnek Bağışçı 11', 'Eğitim', 4, '1.250,50'], ['', 'ÖRN-001', 'B', 'B', 'Yok', '', 1]])); bekle(p, '2 satır uygun', '#icerik'); assert '4 × 1.250,5 TL' in p.inner_text('#icerik') and 'Tarih boş' in p.inner_text('#icerik'); cek(p, 'aktar-sonuc')
    p.click('button:has-text("2 satırı aktar")'); bekle(p, '2 bağış aktarıldı. 1 hatalı satır aktarılmadı.'); assert satirlar(p) == 5; p.click('#ileti button'); bekle(p, 'geri alındı'); assert satirlar(p) == 3
    git(p, 'aktar'); p.click('.ax-aktar-liste button:has-text("Ailelere verilenler")'); p.set_input_files('input[type=file]', yaz_xlsx(v, [[46361]])); bekle(p, 'Bu, Bağışlar şablonu', '#icerik'); _, v2 = indir(p, 'button:has-text("Şablonu indir")')
    p.set_input_files('input[type=file]', yaz_xlsx(v2, [[46370, 'ÖRN-003', 'A-%04d' % i, 'Örnek Aile %d' % i, 'Eğitim', 0.5, 'GM-T'] for i in range(5000)])); bekle(p, '4.000 satır uygun', '#icerik'); assert s.boy < 900_000 and satirlar(p) == 200, s.boy  # 5.000 satır istek sınırına sığar
    p.click('button:has-text("4.000 satırı aktar")'); bekle(p, '4.000 verilen kaydı aktarıldı'); assert satirlar(p) == 200; p.click('.dahasi button'); assert satirlar(p) == 400; p.click('#ileti button'); bekle(p, 'geri alındı')

    # Başkasının yeni eklediği bağıştan aktarım: ekran bozulmaz
    kayit.bagis(sart=o['egitim'], no='ÖRN-060'); git(p, 'aktar'); p.click('.ax-aktar-liste button:has-text("Ailelere verilenler")'); p.set_input_files('input[type=file]', yaz_xlsx(v2, [[46370, 'ÖRN-060', 'A-60', 'Örnek Aile 60', 'Eğitim', 5, 'GM-60']])); p.click('button:has-text("1 satırı aktar")'); bekle(p, '1 verilen kaydı aktarıldı'); assert 'ÖRN-060' in p.inner_text('#icerik'); p.click('#ileti button'); bekle(p, 'geri alındı')

    # Tanımlar
    git(p, 'tanim'); p.click('[aria-label="Gıda adını değiştir"]'); doldur(p, **{'sart-ad': 'Gıda yardımı'}); p.click('.liste form button[type=submit]'); bekle(p, 'Gıda adı Gıda yardımı oldu.'); p.click('[aria-label="Eğitim şartını kullanımdan kaldır"]'); bekle(p, 'kullanımdan kaldırıldı'); cek(p, 'tanim'); git(p, 'giris'); assert 'Eğitim' not in p.inner_text('#g-sart'); p.go_back(); baslik(p, 'Tanımlar ve ayarlar')

    # Her menüde, düğmede ve başlıkta simge; dar ekranda taşma yok
    for w in (1280, 375):
        p.set_viewport_size({'width': w, 'height': 900})
        for k in ('genel', 'bagislar', 'bagiscilar', 'giris', 'ver', 'verilenler', 'belge', 'aktar', 'tanim'):
            git(p, k); assert p.evaluate('document.documentElement.scrollWidth') <= w, (w, k, p.evaluate('document.documentElement.scrollWidth'))
            assert not p.evaluate('[...document.querySelectorAll(".kabuk button,#icerik h1,#icerik h2,#icerik label")].filter(b=>b.offsetParent&&!b.querySelector("svg")&&!b.matches(".mrk-anlam,.tarih-ac")).map(b=>b.outerHTML.slice(0,120))'), k
            assert not p.evaluate('[...document.querySelectorAll("#icerik select")].filter(s=>getComputedStyle(s).appearance!=="none"||!s.parentNode.querySelector("svg")).length+[...document.querySelectorAll("#icerik input")].filter(i=>i.type==="date"&&!getComputedStyle(i).backgroundImage.includes(".svg")).length'), k
            if w == 375: cek(p, 'dar-' + k)
            if k == 'bagiscilar': p.evaluate('document.querySelector("#ktur-nakit b").textContent="12.345.678,90 TL"'); assert p.evaluate('[...document.querySelectorAll("#ktur button")].every(b=>b.scrollWidth<=b.clientWidth)') and p.evaluate('document.documentElement.scrollWidth') <= w, w; w == 375 and cek(p, 'dar-bagiscilar-buyuk')

    # Alt menü adresleri, yalnız görüntüleme ve hata durumları
    for yol, ad in (('bagis-amaci', 'Şartlı bağışlar'), ('tahsis', 'Aileye ver'), ('kontrol', 'Belge takibi')): baslik(ac(b, s, '/sartli-bagis/' + yol, hata=hata), ad)
    p = ac(b, Sunucu(kayit, yaz=False), hata=hata); assert p.inner_text('#salt').strip() and not p.locator('#menu [data-sayfa=giris],#menu [data-sayfa=ver],#menu [data-sayfa=aktar]').count()
    for k in ('genel', 'bagislar', 'bagiscilar', 'verilenler', 'tanim'): git(p, k); assert not re.search('Düzelt|Sil|Bağış girişi|Aileye ver|Ekle|Adını', ' '.join(p.locator('#icerik button').all_inner_texts())), k
    p.goto(B + '/sartli-bagis#giris'); p.reload(); p.wait_for_selector('#icerik[aria-busy=false]'); baslik(p, 'Genel bakış')
    s.durum = 503; p = ac(b, s, hata=hata); assert 'Kayıtlar açılamadı' in p.inner_text('#icerik'); s.durum = 200; p.click('#icerik button'); bekle(p, 'Genel bakış', '#icerik'); s.durum = 403; p = ac(b, s, hata=hata); assert not p.locator('#icerik button').count()
    assert not hata, hata[:5]; b.close(); print('Şartlı Bağış: giriş, verme, düzeltme, silme, geri alma, belge takibi, aktarım, yetki ve dar ekran tamam')
