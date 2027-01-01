"""DS-05 / EXA-62 ilk dilim: bileşen kataloğu (design-catalog.html/js) gerçek ui-kit.css ve ui-kit.js ile çalışır.
Sentetik veri kullanır; HTTP/DB yok. Sayfa CSP altında yüklenir; ağ çağrısı yoktur."""
import os
import re
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture

root = Path(__file__).resolve().parents[1]
static = root / 'aidexa_people/static'
P = '/panel/people-v1/ui'
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
PAGE = P + '/design-catalog.html'


def serve(route, requests):
    u = urlparse(route.request.url).path
    requests.append(u)
    h = {'Content-Security-Policy': CSP}
    if u == PAGE:
        return route.fulfill(status=200, content_type='text/html; charset=utf-8', headers=h,
                             body=(static / 'design-catalog.html').read_text(encoding='utf-8'))
    name = u[len(P) + 1:] if u.startswith(P + '/') else ''
    if name in ('ui-kit.css', 'ui-kit.js', 'design-catalog.js', 'design-catalog.css', 'aidx-icons.js', 'tarih-secici.js', 'tarih-secici.css', 'bilesenler.js', 'bilesenler.css') and (static / name).is_file():
        ctype = 'text/css' if name.endswith('.css') else 'text/javascript'
        return route.fulfill(status=200, content_type=ctype, headers=h, body=(static / name).read_text(encoding='utf-8'))
    if marka_fixture.sun(route): return
    route.fulfill(status=404, body='')


def tarih_calisir(b):
    """KAR-042: yazma, yıl listesi, sınır, aralık, klavye; dar ekranda taşma yok."""
    hata = []
    c = b.new_context(viewport={'width': 1280, 'height': 900}, timezone_id='Europe/Istanbul')
    p = c.new_page()
    p.on('pageerror', lambda e: hata.append(str(e)))
    p.on('console', lambda m: hata.append(m.text) if m.type == 'error' else None)
    p.route('https://portal.test/**', lambda r: serve(r, []))
    p.clock.set_fixed_time('2026-12-26T12:00:00+03:00')
    p.goto('https://portal.test' + PAGE)
    tek, dogum, ara = p.locator('#ornek-tarih'), p.locator('#ornek-dogum'), p.locator('#ornek-aralik')
    k = tek.locator('input')
    k.click()
    p.keyboard.type('25122026')
    assert k.input_value() == '25.12.2026' and tek.locator('.tarih-not').inner_text() == '25 Aralık 2026, Cuma'
    p.locator('#st', has_text='2026-12-25').wait_for()
    k.fill('31.02.2026')
    k.press('Tab')
    assert 'gün.ay.yıl' in tek.locator('.tarih-not').inner_text() and k.get_attribute('aria-invalid') == 'true'
    k.fill('25.12.2026')
    tek.locator('.tarih-ac').click()
    assert tek.locator('.bugun').inner_text() == '26' and tek.locator('.tarih-gun.secili').inner_text() == '25'
    assert tek.locator('.tarih-pencere .ui-btn').count() == 0  # ortak düğme biçimi seçicinin düğmelerine karışmaz
    p.keyboard.press('PageDown')
    assert '1 Ocak: Yılbaşı' in tek.locator('.tarih-bilgi').inner_text()
    tek.get_by_text('Bugüne git').click()
    p.keyboard.press('ArrowRight')
    p.keyboard.press('Enter')
    assert k.input_value() == '27.12.2026' and tek.locator('.tarih-pencere').is_hidden()
    dogum.locator('.tarih-ac').click()
    dogum.locator('.tarih-yillar').get_by_text('1985').click()
    dogum.locator('.tarih-aylar').get_by_text('Haz').click()
    dogum.locator('[data-t="1985-06-14"]').click()
    assert dogum.locator('input').input_value() == '14.06.1985'
    dogum.locator('input').fill('27.12.2026')
    dogum.locator('input').press('Tab')
    assert 'En son 26.12.2026' in dogum.locator('.tarih-not').inner_text()
    ara.locator('.tarih-ac').first.click()
    ara.locator('[data-ok="Sonraki ay"]').click()
    ara.locator('[data-t="2027-01-11"]').click()
    ara.locator('[data-t="2027-01-20"]').hover()
    assert ara.locator('.arada').count() == 8
    ara.locator('[data-t="2027-01-20"]').click()
    assert ara.locator('input').nth(1).input_value() == '20.01.2027' and ara.locator('.tarih-not').inner_text() == '10 takvim günü'
    ara.locator('.tarih-ac').last.click()
    q = ara.locator('.tarih-pencere').bounding_box()
    assert q['x'] >= 0 and q['x'] + q['width'] <= 1280, q
    p.keyboard.press('Escape')
    p.set_viewport_size({'width': 390, 'height': 900})
    tek.locator('.tarih-ac').click()
    assert p.evaluate('document.documentElement.scrollWidth') == 390 and not hata, hata
    if os.getenv('AIDEXA_EKRAN_TARIH'): p.screenshot(path=os.environ['AIDEXA_EKRAN_TARIH'])
    # Kopyalanacak kod boş sayfada çalışır.
    kod = p.locator('#sec-tarih code').text_content()
    q = c.new_page()
    q.on('pageerror', lambda e: hata.append(str(e)))
    q.route('https://kod.test/**', lambda r: r.fulfill(status=200, content_type='text/html; charset=utf-8', body='<!doctype html><meta charset="utf-8">' + kod))
    q.goto('https://kod.test/')
    q.locator('#izin .tarih-ac').first.click()
    assert q.locator('#izin .tarih-gun').count() >= 28 and not hata, hata
    c.close()


def kod_calisir(b, kodlar):
    """Kopyalanacak iki kod boş bir sayfaya birlikte yapıştırılınca çalışır."""
    kalp, ok = kodlar[:2]
    i = ok.index('<div class="menu-satir">')
    menu = ok[i:ok.index('<!-- Menüden sonra')]
    sayfa = '<!doctype html><meta charset="utf-8"><body style="margin:0;display:flex">' + kalp.replace('</nav>', menu + '</nav>') + ok[:i] + ok[ok.index('<!-- Menüden sonra'):]
    hata = []
    c = b.new_context(viewport={'width': 1000, 'height': 700})
    q = c.new_page()
    q.on('pageerror', lambda e: hata.append(str(e)))
    q.route('https://kod.test/**', lambda r: r.fulfill(status=200, content_type='text/html; charset=utf-8', body=sayfa))
    q.goto('https://kod.test/')
    d, o, alt = q.locator('#menu-dar'), q.locator('.ac-kapat'), q.locator('.alt-menu')
    gor = lambda: q.wait_for_timeout(300) or d.evaluate('e=>getComputedStyle(e).opacity')
    q.mouse.move(900, 600)
    assert gor() == '0'
    q.mouse.move(100, 300)
    assert gor() == '1' and alt.is_visible()
    o.click()
    assert alt.is_hidden() and o.get_attribute('aria-expanded') == 'false'
    q.reload()
    assert alt.is_hidden()
    o.click()
    q.mouse.move(100, 300)
    d.click()
    q.mouse.move(900, 600)
    assert gor() == '1' and q.locator('.aidexa-menu').bounding_box()['width'] == 68 and o.is_hidden() and alt.is_hidden()
    q.reload()
    assert gor() == '1' and q.locator('.aidexa-menu').bounding_box()['width'] == 68
    d.click()
    q.wait_for_timeout(300)
    assert o.is_visible() and alt.is_visible() and not hata, hata
    c.close()


# KAR-050: katalogdaki bileşen -> canlı ekranlardaki (HarcamaAvans) karşılığı.
CANLI = [('.ax-dugme.ana', 'button', 'b bp'), ('.ax-dugme:not(.ana,.sil,.kucuk)', 'button', 'b bs'), ('.ax-dugme.sil', 'button', 'b bd'), ('.ax-dugme.kucuk', 'button', 'b bs bsm'),
         ('.ax-sekme[aria-selected=true]', 'button', 'tab on'), ('.ax-sekme[aria-selected=false]', 'button', 'tab'),
         ('.ax-rozet.tamam', 'span', 'ch g'), ('.ax-rozet.bekleyen', 'span', 'ch a'), ('.ax-rozet.ret', 'span', 'ch r'), ('.ax-rozet.yeni', 'span', 'ch i'), ('.ax-rozet:not(.tamam,.bekleyen,.ret,.yeni)', 'span', 'ch n'),
         ('.ax-suz[aria-pressed=true]', 'button', 'pk on'), ('.ax-suz[aria-pressed=false]', 'button', 'pk'), ('input.ax-kutu', 'input', 'inp'), ('.ax-etiket', 'span', 'lbl'),
         ('.ax-kart', 'section', 'card'), ('.ax-avatar', 'span', 'av'), ('.ax-pencere', 'div', 'mdl')]
OLCU = ['color', 'backgroundColor', 'fontSize', 'fontWeight', 'borderTopWidth', 'borderTopColor', 'borderBottomWidth', 'borderBottomColor', 'borderTopLeftRadius', 'paddingTop', 'paddingLeft', 'minHeight', 'boxShadow', 'columnGap']


def ik_bilesenleri(b, p):
    """KAR-050: örnekler canlı ekranlarla aynı ölçü ve renkte; kopyalanan her kod boş sayfada çalışır; dar ekranda taşma yok."""
    olc = 'e => { const s = getComputedStyle(e); return %s.map(k => s[k] === "auto" ? "0px" : s[k]) }' % OLCU
    canli = (root / 'portal/insan_kaynaklari/ekranlar/HarcamaAvans.dc.html').read_text(encoding='utf-8')
    stil = re.search(r'<style[^>]*>(.*?)</style>', canli, re.S)[1]
    hata = []
    c = b.new_context(viewport={'width': 1000, 'height': 700})
    q = c.new_page()
    q.on('pageerror', lambda e: hata.append(str(e)))
    q.set_content('<!doctype html><style>' + stil + 'body{font-size:14px;color:#0b0f14}</style>' + ''.join(f'<{t} class="{s}" data-i="{i}"></{t}>' for i, (_, t, s) in enumerate(CANLI)))
    for i, (secici, _, sinif) in enumerate(CANLI):
        yeni, eski = (dict(zip(OLCU, x.evaluate(olc))) for x in (p.locator('.ax-ornek ' + secici).first, q.locator(f'[data-i="{i}"]')))
        assert yeni == eski, (secici, sinif, {k: (yeni[k], eski[k]) for k in OLCU if yeni[k] != eski[k]})
    kod = {s: p.locator(f'#sec-ik-{s} .dugme-kod code').text_content() for s in ('dugme', 'sekme', 'rozet', 'suzme', 'form', 'kart', 'tablo', 'pencere')}
    kod['excel'] = p.locator('#sec-excel-aktar .dugme-kod code').text_content()
    kod['grafik'] = p.locator('#sec-canli-grafik .dugme-kod code').text_content()
    ac = lambda s: q.set_content('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">' + kod[s])
    q.set_viewport_size({'width': 320, 'height': 640})
    for s in kod:
        ac(s)
        assert q.evaluate('document.documentElement.scrollWidth <= innerWidth'), s
    ac('sekme')
    q.locator('#s1').press('ArrowLeft')
    assert q.evaluate('document.activeElement.id') == 's3' and q.locator('#b3').is_visible() and q.locator('#b1').is_hidden()
    q.locator('#s2').click()
    assert q.locator('#b2').is_visible() and q.locator('[aria-selected=true]').count() == 1
    ac('form')  # KAR-065: açılır kutunun oku SVG'dir, tarayıcının oku gizlidir; oka basınca da kutu açılır
    assert q.evaluate('getComputedStyle(document.querySelector(".ax-acilir select")).appearance') == 'none' and q.locator('.ax-acilir svg').bounding_box()['width'] == 18 and q.evaluate('(() => { const r = document.querySelector(".ax-acilir svg").getBoundingClientRect(); return document.elementFromPoint(r.x + 9, r.y + 9).tagName })()') == 'SELECT'
    ac('suzme')
    q.evaluate("document.addEventListener('ax-suz', e => { window.secilen = e.detail })")
    q.locator('.ax-suz').nth(1).click()
    assert q.evaluate('window.secilen') == 'bekleyen' and q.locator('[aria-pressed=true]').count() == 1
    ac('excel')  # KAR-058: liste seçimi, üç düğmenin olayı ve dosya seçimi
    q.evaluate("window.o = []; document.querySelector('.ax-aktar').addEventListener('ax-aktar', e => o.push([e.detail.is, e.detail.liste, e.detail.dosya ? e.detail.dosya.name : '']))")
    gor = q.locator('[data-aktar-liste]:visible')
    gor.get_by_text('Şablonu indir', exact=True).click()
    q.get_by_text('Bağışlar', exact=True).click()
    assert gor.count() == 1 and 'Bağışçı' in gor.inner_text() and q.locator('[aria-pressed=true]').inner_text() == 'Bağışlar'
    gor.get_by_text('Örnek listeyle dene').click()
    gor.locator('input[type=file]').set_input_files({'name': 'dolu.xlsx', 'mimeType': 'application/octet-stream', 'buffer': b'PK'})
    assert q.evaluate('o') == [['indir', 'aktar-2', ''], ['ornek', 'aktar-1', ''], ['sec', 'aktar-1', 'dolu.xlsx']], q.evaluate('o')
    ac('pencere')
    pn = q.locator('dialog')
    for kapat in (lambda: q.keyboard.press('Escape'), lambda: q.locator('.ax-kapat').click(), lambda: q.get_by_text('Vazgeç').click(), lambda: q.get_by_text('Onayla', exact=True).click()):
        q.locator('[data-pencere]').click()
        assert pn.is_visible()
        kapat()
        assert pn.is_hidden() and q.evaluate("document.activeElement.hasAttribute('data-pencere')")
    assert pn.evaluate('e=>e.returnValue') == 'onay' and not hata, hata
    c.close()


def main():
    # Kaynak denetimi: sentetik sayfa ağ çağrısı yapmaz.
    src = (static / 'design-catalog.js').read_text(encoding='utf-8')
    for forbidden in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'eval(', 'innerHTML'):
        assert forbidden not in src, forbidden

    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or '/usr/bin/chromium', args=['--no-sandbox'])
        errors, requests = [], []
        ctx = b.new_context(viewport={'width': 1280, 'height': 900})
        p = ctx.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        p.route('https://portal.test/**', lambda r: serve(r, requests))
        p.goto('https://portal.test' + PAGE)
        p.locator('#eylemler button').first.wait_for()
        p.wait_for_timeout(200)

        # 0) Gövde tipografisi V10 ile aynı: portal/v10.css gövde kuralı (font:14px/20px 'Segoe UI',Arial,sans-serif).
        v10 = (root / 'portal/v10.css').read_text(encoding='utf-8')
        v10_body = re.search(r'body\{[^}]*font:([^;}]+)', v10).group(1).strip()
        cat_css = (static / 'design-catalog.css').read_text(encoding='utf-8')
        cat_body = re.search(r'body\{[^}]*font:([^;}]+)', cat_css).group(1).strip()
        assert cat_body == v10_body, (cat_body, v10_body)
        body = p.evaluate("(()=>{const s=getComputedStyle(document.body);return [s.fontFamily,s.fontSize,s.lineHeight]})()")
        assert 'Segoe UI' in body[0] and body[1] == '14px' and body[2] == '20px', body

        # 1) Eylem düğmeleri: 8 adet, her birinde simge var.
        acts = p.locator('#eylemler button')
        assert acts.count() == 8, acts.count()
        for i in range(acts.count()):
            assert acts.nth(i).locator('svg.ui-ico').count() == 1, i

        # 1b) EXA-120 bölünmüş düğme: iki parça, ana işlem menüyü açmaz; klavye ve fare davranışı, dar ekranda taşma yok.
        # KAR-040: aç/kapat düğmesi: açıkken aşağı, kapalıyken sağa; çerçeve yalnız odaktaki düğmede; klavyeyle çalışır.
        ak = p.locator('#ac-kapat-alani .ui-toggle')
        assert ak.count() == 2
        ilk = ak.first
        alt = p.locator('#' + ilk.get_attribute('aria-controls'))
        cerceve = lambda d: d.evaluate("e => { e.getAnimations().forEach(a => a.finish()); return getComputedStyle(e).boxShadow }")
        aci = lambda d: d.evaluate("e => { e.getAnimations().forEach(a => a.finish()); const m = new DOMMatrix(getComputedStyle(e).transform); return Math.round(Math.atan2(m.b, m.a) * 180 / Math.PI) }")
        assert ilk.get_attribute('aria-expanded') == 'true' and alt.is_visible() and aci(ilk) == 0 and cerceve(ilk) == 'none'
        assert ilk.get_attribute('aria-label') == 'Personel: alt listeyi kapat'
        ilk.click()
        assert ilk.get_attribute('aria-expanded') == 'false' and alt.is_hidden() and aci(ilk) == -90
        assert 'rgb(21, 82, 208)' in cerceve(ilk) and cerceve(ak.last) == 'none'
        assert ilk.get_attribute('aria-label') == 'Personel: alt listeyi aç'
        ilk.press('Enter')
        assert ilk.get_attribute('aria-expanded') == 'true' and alt.is_visible()
        # Düğme satırın sağ ucunda; alt menüsü olmayan satırda yok; ada basınca alt menü değişmez; seçim yenilenince kalır.
        satir = p.locator('#ac-kapat-alani > .ui-toggle-row')
        assert satir.count() == 3 and satir.nth(0).locator('button').count() == 0
        assert aci(ilk) == 0  # dönüş biter, sonra ölçülür
        sb, tb, ad = satir.nth(1).bounding_box(), ilk.bounding_box(), satir.nth(1).locator('a').bounding_box()
        assert tb['x'] >= ad['x'] + ad['width'] and round(sb['x'] + sb['width'] - tb['x'] - tb['width']) == 6, (sb, tb, ad)
        satir.nth(1).locator('a').click()
        p.locator('#st', has_text='Örnek sayfa açılır: Personel').wait_for()
        assert alt.is_visible()
        ilk.click()
        p.reload()
        p.locator('#ac-kapat-alani .ui-toggle').first.wait_for()
        assert ak.first.get_attribute('aria-expanded') == 'false' and ak.last.get_attribute('aria-expanded') == 'true'
        ak.first.click()
        p.evaluate('document.activeElement.blur()')

        # KAR-043: ayar aç/kapat düğmesi: basınca değişir, "Değişti" ve "Geri al" çıkar, geri alınca kaybolur; kapalı düğme basılmaz.
        satirlar = p.locator('#ayar-dugmesi-alani .ui-switch-row')
        assert satirlar.count() == 3
        bir = satirlar.first; dg, gd, dm = bir.locator('[role=switch]'), bir.locator('.ui-switch-undo'), bir.locator('.ui-switch-mark')
        renk = lambda d: d.evaluate("e => { e.getAnimations({subtree: true}).forEach(a => a.finish()); return getComputedStyle(e, '::after').backgroundColor }")
        assert dg.get_attribute('aria-checked') == 'true' and renk(dg) == 'rgb(29, 99, 237)' and gd.is_hidden() and dm.is_hidden()
        dg.click()
        assert dg.get_attribute('aria-checked') == 'false' and renk(dg) == 'rgb(220, 38, 38)' and gd.is_visible() and dm.inner_text() == 'Değişti'
        p.locator('#st', has_text='Bildirimler açık olsun: kapalı').wait_for()
        gd.click()
        assert dg.get_attribute('aria-checked') == 'true' and gd.is_hidden() and p.evaluate("document.activeElement.getAttribute('role')") == 'switch'
        dg.press('Space'); dg.press('Enter')
        assert dg.get_attribute('aria-checked') == 'true' and gd.is_hidden()
        assert satirlar.last.locator('[role=switch]').is_disabled()
        k = dg.bounding_box(); assert (k['width'], k['height']) == (44, 28), k
        p.evaluate('document.activeElement.blur()')

        # KAR-062: ortak bildirim zili örneği çalışır; üç hâli yan yana görünür, sunucuya istek gitmez.
        zil = p.locator('#ornek-zil'); dz = zil.locator('.zl').first
        assert dz.get_attribute('aria-label') == 'Bildirimler, 4 okunmamış' and p.locator('#ornek-zil-haller .zl').count() == 3
        dz.click(); pen = zil.locator('.zl-pen'); pen.get_by_text('Hemen bakılacaklar').wait_for()
        pen.get_by_role('button', name='Tümünü okundu say').click(); pen.get_by_text('Bildirimler okundu').wait_for()
        assert dz.get_attribute('aria-label') == 'Bildirimler, hepsi okundu'
        dz.click(); pen.wait_for(state='hidden')

        # KAR-041: her düğme bölümünde Özellikler ve Nasıl çalışır vardır.
        dugmeler = p.locator('section[data-dugme]')
        for i in range(dugmeler.count()):
            for c, baslik in (('ozellik', 'Özellikler'), ('calisma', 'Nasıl çalışır')):
                k = dugmeler.nth(i).locator('.dugme-' + c)
                assert k.is_visible() and k.locator('h3').inner_text() == baslik and k.locator('li').count() >= 3
        kodlar = [p.locator(f'#sec-{s} .dugme-kod code').text_content() for s in ('menu-dar', 'ac-kapat')]
        ik_bilesenleri(b, p)
        p.locator('.dugme-kod summary').first.click()
        p.locator('.dugme-kod button').first.click()
        p.locator('#st', has_text='Kod').wait_for()
        p.locator('.dugme-kod summary').first.click()
        kod_calisir(b, kodlar)
        tarih_calisir(b)

        sp = p.locator('#bolunmus-alani .ui-split')
        ana, ok, mn = sp.locator('.ui-split-main'), sp.locator('.ui-split-arrow'), sp.locator('[role=menu]')
        assert ana.inner_text().strip() == 'Talep' and ok.get_attribute('aria-label') == 'Diğer talep türleri'
        ab, kb = ana.bounding_box(), ok.bounding_box()
        assert ab['height'] == kb['height'] == 38 and round(kb['x'] - ab['x'] - ab['width']) == 2, (ab, kb)
        assert ana.evaluate("e=>getComputedStyle(e).borderRadius") == '19px 4px 4px 19px'
        ana.click()
        p.locator('#st', has_text='Örnek seçim: Talep').wait_for()
        assert mn.is_hidden()
        p.locator('.ui-split-arrow:not(:disabled)').wait_for()
        ok.focus()
        p.keyboard.press('ArrowDown')
        assert mn.is_visible() and ok.get_attribute('aria-expanded') == 'true'
        focus = "document.activeElement.textContent"
        assert p.evaluate(focus) == 'Zimmet talebi'
        p.keyboard.press('End')
        assert p.evaluate(focus) == 'Diğer talep'
        p.keyboard.press('ArrowDown')
        assert p.evaluate(focus) == 'Zimmet talebi'
        p.keyboard.press('Escape')
        assert mn.is_hidden() and ok.evaluate('e=>e===document.activeElement')
        ok.click()
        p.locator('#h-eylem').click()
        assert mn.is_hidden() and ok.get_attribute('aria-expanded') == 'false'
        # Sağ kenardaki düğmede menü ekran dışına taşmaz (sağa yaslanır).
        sp.evaluate("e=>{e.style.position='fixed';e.style.right='8px';e.style.top='100px'}")
        ok.click()
        box = mn.bounding_box()
        assert box['x'] + box['width'] <= 1280 and round(box['x'] + box['width']) == 1272, box
        p.keyboard.press('Escape')
        sp.evaluate("e=>e.removeAttribute('style')")
        p.set_viewport_size({'width': 390, 'height': 800})
        ok.click()
        box = mn.bounding_box()
        assert box['x'] >= 0 and box['x'] + box['width'] <= 390, box
        mn.locator('button', has_text='Bordro talebi').click()
        p.locator('#st', has_text='Örnek seçim: Bordro talebi').wait_for()
        assert mn.is_hidden()
        p.set_viewport_size({'width': 1280, 'height': 900})
        if os.getenv('AIDEXA_EKRAN'):
            p.locator('.ui-split-arrow:not(:disabled)').wait_for()
            ok.click()
            p.locator('#sec-bolunmus').scroll_into_view_if_needed()
            p.screenshot(path=os.environ['AIDEXA_EKRAN'])
            p.keyboard.press('Escape')

        # 2) Sil: onay penceresi açılır, Esc kapatır ve odak düğmeye döner.
        p.locator('#eylemler button', has_text='Sil').first.click()
        dlg = p.locator('dialog[open]')
        dlg.wait_for()
        assert 'Kayıt silinsin mi?' in dlg.inner_text()
        assert 'Bu işlem geri alınamaz.' in dlg.inner_text()
        p.keyboard.press('Escape')
        assert p.locator('dialog[open]').count() == 0

        # 3) Durum: Hata düğmesi alert ve "Tekrar dene" gösterir.
        p.locator('#durum-kontrol button', has_text='Hata').click()
        assert p.locator('#durum-alani[role="alert"]').count() == 1
        assert p.locator('#durum-alani button', has_text='Tekrar dene').count() == 1

        # 4) Tablo: örnek başlık, 3 satır, tutar sütunu sayısal; sıralama aria-sort günceller.
        assert p.locator('#tablo-alani caption').inner_text().strip() == 'Örnek kayıt listesi'
        assert p.locator('#tablo-alani tbody tr').count() == 3
        p.locator('#tablo-alani th button', has_text='Tutar').click()
        assert p.locator('#tablo-alani th[aria-sort]').count() == 1

        # 5) Form: boş zorunlu alan gönderilmez, alanın yanında hata görünür.
        p.locator('#ornek-form button[type="submit"]').click()
        assert p.locator('#f-ad').evaluate('e => e.getAttribute("aria-invalid")') == 'true'
        assert 'Bu alan zorunludur.' in p.locator('#ornek-form').inner_text()
        p.locator('#f-ad').fill('Örnek Kişi Z')
        p.locator('#ornek-form button[type="submit"]').click()
        p.locator('#st', has_text='gönderildi').wait_for()

        # 6) Sayfalama: Sonraki sayfayı artırır.
        p.locator('#sayfalama-alani button', has_text='Sonraki').click()
        p.locator('#sayfalama-alani .ui-pager-info', has_text='3').wait_for()

        # 6b) Görünür her düğmede SVG simge var (durum, sıralama, sayfalama dahil).
        visible = p.locator('main button:not([role=switch]):visible')  # aç/kapat düğmesi (KAR-043) yazısız ve simgesizdir
        assert visible.count() >= 15, visible.count()
        for i in range(visible.count()):
            btn = visible.nth(i)
            assert btn.locator('svg').count() >= 1, btn.inner_text()

        # 6c) EXA-100 (KAR-031): durum düğmeleri ui-kit stilinde, simgeleri çizilir (boyutu sıfır değil);
        # Tasarım Yönetimi üst çubuğu kenar boşluklu ve beyaz, sayfa zemini #fafafa; geri bağlantısı simgeli.
        st_btns = p.locator('#durum-kontrol button')
        assert st_btns.count() == 4, st_btns.count()
        for i in range(st_btns.count()):
            cls = st_btns.nth(i).get_attribute('class') or ''
            assert 'ui-btn' in cls.split() and 'btn-secondary' in cls.split(), cls
            box = st_btns.nth(i).locator('svg').bounding_box()
            assert box and box['width'] >= 12 and box['height'] >= 12, box
        top = p.evaluate("(()=>{const h=document.querySelector('header.cat-top'),s=getComputedStyle(h);return [s.paddingLeft,s.backgroundColor,s.borderBottomColor,getComputedStyle(document.body).backgroundColor]})()")
        assert top == ['20px', 'rgb(255, 255, 255)', 'rgb(224, 224, 224)', 'rgb(250, 250, 250)'], top
        back = p.locator('header.cat-top a.cat-link').first
        assert back.get_attribute('href') == '/tasarim-yonetimi'
        assert back.locator('svg[aria-hidden="true"]').count() == 1
        assert p.locator('header.cat-top a.cat-link').nth(1).get_attribute('href') == P + '/kurallar-kitabi.html'  # KAR-060

        # 6d) KAR-032: sıralama düğmelerinde tek SVG simge (ui-kit), metin ok yok.
        for i in range(p.locator('#tablo-alani th button').count()):
            sb = p.locator('#tablo-alani th button').nth(i)
            assert sb.locator('svg').count() == 1, sb.inner_text()
            assert p.evaluate("(b)=>getComputedStyle(b.querySelector('.ui-sort-ico'),'::after').content", sb.element_handle()) in ('none', 'normal')

        # 7) Yalnız sentetik sayfa kaynakları yüklenir; hata yok.
        assert all(u.startswith(P + '/') or u == PAGE or u.startswith('/portal-v127/marka/') for u in requests), requests
        assert not errors, errors
        b.close()
    print('PASS: DS-05 ilk dilim: 8 eylem düğmesi (simge), onay penceresi (Esc), durumlar, tablo sıralama, form hatası, sayfalama; sentetik veri, ağ çağrısı yok.')


if __name__ == '__main__':
    main()
