"""KAR-055: veri girilen her pencerede Taşı, Sola/Sağa yasla, Küçült, Büyüt, Kapat. Gerçek Performans ekranı ve ortak dosyadan başka kodu olmayan sayfa."""
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import marka_fixture  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402

DUGMELER = ['Taşı: tutup sürükleyin', 'Sola yasla', 'Sağa yasla', 'Küçült', 'Büyüt', 'Kapat']
BOS = """<!doctype html><html lang="tr"><meta charset="utf-8"><script defer src="/portal-v127/marka/marka.js"></script><body><main><button id="ac">Aç</button><button id="arka">Arka</button><select id="ay" aria-label="Ay"><option>Ocak</option><option>Şubat</option></select><a id="git" href="/baska">Git</a>
<dialog id="d" aria-labelledby="b"><h2 id="b">Yeni kayıt</h2><label>Ad <input id="ad"></label><p style="height:900px">Uzun içerik</p><div id="satir"><input value="1"><input value="2"></div><button id="sil" type="button">Satırı sil</button><button id="vaz" type="button">Vazgeç</button></dialog>
<div id="soru" role="alertdialog" aria-modal="true" hidden>Silinsin mi?</div><div id="kart" role="dialog" aria-modal="true" aria-label="Kart" hidden><input><button id="kk" data-pd-kapat type="button" aria-label="Kartı kapat"></button></div>
<dialog id="onay"><h2>Silinsin mi?</h2><button>Evet</button></dialog><div id="kutu" role="dialog" aria-label="Süzgeç"><input></div></main></body></html>"""


def b(p, ad):
    return p.locator('.pd-cubuk').get_by_role('button', name=ad, exact=True)


def yer(p):
    k = p.locator('.pd-kutu').bounding_box()
    return tuple(round(k[x]) for x in ('x', 'y', 'width', 'height'))


def ik(t):
    p = t.ac(gf.Api(gf.KISILER), '/insan-kaynaklari/performans')
    p.set_default_timeout(5000)
    p.get_by_role('tab', name='Tanımlar', exact=True).click()
    p.get_by_role('button', name='Dönem ekle').click()
    assert p.locator('.pd-cubuk button').evaluate_all('l=>l.map(x=>x.getAttribute("aria-label"))') == DUGMELER
    assert p.locator('.pd-cubuk button svg').count() == 6 and p.locator('.pd-ad').inner_text() == 'Yeni dönem'
    ilk, ad = yer(p), p.get_by_role('dialog').get_by_label('Dönem adı')
    ad.fill('Yıl sonu')
    for d, x in (('Sola yasla', 0), ('Sağa yasla', 880)):
        b(p, d).click()
        assert yer(p) == (x, 0, 560, 1000) and p.get_by_role('dialog').get_attribute('aria-modal') == 'false', (d, yer(p))
        assert p.evaluate("(()=>{const s=document.querySelector('.pd-cubuk').getBoundingClientRect(),l=document.querySelector('.pd-kutu input').getBoundingClientRect();return s.top===0&&l.top>s.bottom})()"), d
    b(p, 'Eski yerine al').click()
    assert yer(p) == ilk
    b(p, 'Büyüt').click()
    assert yer(p) == (0, 0, 1440, 1000)
    p.locator('.pd-ad').dblclick()
    assert yer(p) == ilk
    b(p, DUGMELER[0]).focus()
    p.keyboard.press('ArrowRight')
    p.keyboard.press('ArrowDown')
    assert yer(p) == (ilk[0] + 30, ilk[1] + 30) + ilk[2:]
    k = b(p, DUGMELER[0]).bounding_box()
    p.mouse.move(k['x'] + 10, k['y'] + 10)
    p.mouse.down()
    p.mouse.move(k['x'] - 90, k['y'] + 60, steps=4)
    p.mouse.up()
    assert yer(p)[:2] == (ilk[0] - 70, ilk[1] + 80)
    # Küçük hâlde yazılan durur; arkadaki sekme önce sorar.
    b(p, 'Küçült').click()
    assert yer(p)[2:] == (360, 54)
    p.get_by_role('tab', name='Hedefler', exact=True).click()
    p.locator('.pd-soru', has_text='kaydedilmemiş bilgi').wait_for()
    assert ad.input_value() == 'Yıl sonu' and p.get_by_role('tab', name='Tanımlar', exact=True).get_attribute('aria-selected') == 'true'
    p.get_by_role('button', name='Yazmaya devam et').click()
    assert len(tek_carpi(p)) == 1
    # Kapat ve Esc yazılmış bilgi varken sorar.
    for iste in (lambda: b(p, 'Kapat').click(), lambda: (ad.focus(), p.keyboard.press('Escape'))):
        iste()
        p.locator('.pd-soru', has_text='Pencere kapatılsın mı?').wait_for()
        p.get_by_role('button', name='Yazmaya devam et').click()
        assert ad.input_value() == 'Yıl sonu'
    b(p, 'Kapat').click()
    p.get_by_role('button', name='Kaydetmeden kapat').click()
    p.get_by_role('dialog').wait_for(state='detached')
    # Yazılmadıysa sormadan kapanır; telefonda tam ekran, yalnız Küçült ve Kapat.
    p.set_viewport_size({'width': 390, 'height': 844})
    p.get_by_role('button', name='Dönem ekle').click()
    assert yer(p) == (0, 0, 390, 844) and p.locator('.pd-cubuk button:visible').evaluate_all('l=>l.map(x=>x.getAttribute("aria-label"))') == ['Küçült', 'Kapat']
    assert p.evaluate('document.documentElement.scrollWidth') <= 390
    b(p, 'Kapat').click()
    p.get_by_role('dialog').wait_for(state='detached')


def yeni_form(t):
    """Sonradan yapılan sayfa: yalnız marka.js yükler, pencere kodu yazmaz."""
    c = t.b.new_context(viewport={'width': 1200, 'height': 700}, reduced_motion='reduce')
    c.route('**/*', lambda r: None if marka_fixture.sun(r) else r.fulfill(content_type='text/html', body=BOS) if urlparse(r.request.url).path == '/yeni' else r.fulfill(status=404))
    p = c.new_page()
    p.set_default_timeout(5000)
    p.on('pageerror', lambda x: t.hata.append(('yeni', str(x))))
    p.goto('https://portal.test/yeni')
    p.wait_for_function('window.AidexaPencere')
    p.evaluate("window.kapandi=0;d.addEventListener('close',()=>kapandi++);vaz.onclick=()=>d.close();arka.onclick=()=>window.basildi=(window.basildi||0)+1;ac.onclick=()=>d.showModal();onay.showModal()")
    p.wait_for_timeout(50)
    assert not p.locator('.pd-cubuk').count(), 'soru penceresi ve açılır kutu düğme almaz'
    p.evaluate('onay.close()')
    p.click('#ac')
    p.locator('.pd-cubuk').wait_for()
    b(p, 'Sağa yasla').click()
    assert p.evaluate("!d.matches(':modal')&&d.open&&kapandi===0")
    p.click('#arka')
    assert p.evaluate('basildi') == 1, 'yazılmamışsa sayfa sorulmadan kullanılır'
    p.fill('#ad', 'x')
    p.click('#arka')
    assert p.evaluate('basildi') == 1
    p.get_by_role('button', name='Yine de işlemi yap').click()
    assert p.evaluate('basildi') == 2 and p.input_value('#ad') == 'x'
    # Arkadaki listede vazgeçilirse liste eski değerinde kalır ve sayfa yeni değeri hiç duymaz.
    p.evaluate("ay.addEventListener('change',()=>window.ayDegisti=ay.value)")
    p.select_option('#ay', 'Şubat')
    p.get_by_role('button', name='Yazmaya devam et').click()
    assert p.input_value('#ay') == 'Ocak' and p.evaluate('window.ayDegisti') is None
    # Sayfadan çıkış da yazılmış bilgi varken sorar.
    sorulan = []
    p.once('dialog', lambda x: (sorulan.append(x.type), x.dismiss()))
    p.click('#git', no_wait_after=True)
    p.wait_for_timeout(200)
    assert sorulan == ['beforeunload'] and p.url.endswith('/yeni')
    # Silme sorusu açıkken Esc alttaki pencereye gitmez.
    p.evaluate('soru.hidden=false')
    p.locator('#ad').focus()
    p.keyboard.press('Escape')
    assert p.evaluate('d.open') and not p.locator('.pd-soru').count()
    p.evaluate('soru.hidden=true')
    p.locator('#arka').focus()
    p.keyboard.press('Escape')
    assert p.evaluate('d.open'), 'arkadayken Esc pencereyi kapatmaz'
    p.fill('#ad', '')
    b(p, 'Kapat').click()
    p.wait_for_function('!d.open&&kapandi===1')
    assert not p.locator('.pd-cubuk,.pd-kutu').count()
    # Düğmeyle silinen satır da kaydedilmemiş bilgidir.
    p.evaluate("sil.onclick=()=>satir.lastElementChild.remove()")
    p.click('#ac')
    p.click('#sil')
    p.wait_for_timeout(120)
    b(p, 'Kapat').click()
    p.get_by_role('button', name='Kaydetmeden kapat').click()
    p.wait_for_function('!d.open')
    # Sayfa yaslı pencereyi yeniden açarsa pencere baştan, kilitli açılır.
    p.click('#ac')
    b(p, 'Sola yasla').click()
    p.evaluate('d.close();d.showModal()')
    p.wait_for_function("d.matches(':modal')&&d.matches('.pd-orta')")
    p.evaluate('d.close()')
    # Kapatma düğmesinin adı farklıysa şeritteki Kapat onu çalıştırır; hiç yoksa görünmez.
    p.evaluate("kart.hidden=false;kk.onclick=()=>kart.remove();document.body.append(document.createElement('i'))")
    b(p, 'Kapat').click()
    assert not p.locator('#kart').count()


def tek_carpi(p):
    """Açık pencerede şeritteki Kapat'tan başka çarpı görünmez."""
    return p.locator('.pd-kutu').last.locator('button:visible').evaluate_all("l=>l.filter(x=>!x.textContent.trim()&&/kapat$/i.test(x.getAttribute('aria-label')||x.title||'')).map(x=>x.className)")


def her_pencere_kapanir():
    """İçinde bilgi girilen her İK penceresinde şeridin Kapat düğmesinin çalıştıracağı bir düğme bulunur."""
    kok = Path(__file__).resolve().parents[1] / 'portal/insan_kaynaklari/ekranlar'
    eksik = []
    for f in kok.glob('*.dc.html'):
        s = f.read_text(encoding='utf-8')
        for m in re.finditer(r'<(\w+)[^>]*role="dialog" aria-modal[^>]*>', s):
            i, n = m.end(), 1
            for t in re.finditer(r'<(/?)%s\b[^>]*>' % m[1], s[i:]):
                n += -1 if t[1] else 1
                if not n:
                    break
            g = s[i:i + t.end()]
            if 'data-pd="yok"' not in m[0] and re.search(r'<(input|select|textarea)\b', g) and not re.search(r'data-pd-kapat|aria-label="(Kapat|Pencereyi kapat|Vazgeç)"|>\s*(Kapat|Vazgeç)\s*</button>', g):
                eksik.append((f.name, s.count('\n', 0, i) + 1))
    assert not eksik, eksik


def main():
    her_pencere_kapanir()
    with sync_playwright() as w:
        br = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(br)
        ik(t)
        yeni_form(t)
        br.close()
        assert not t.hata, t.hata
    print('PASS pencere düğmeleri')


if __name__ == '__main__':
    main()
