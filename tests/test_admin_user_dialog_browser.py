"""KAR-034 / EXA-115: /admin Yeni kullanıcı ve Düzenle penceresi. Sentetik fetch; gerçek Keycloak yok.
Ekrana sığan geniş pencere, Tam ekran ↔ Küçült, dört alan tek sırada, uygulama listesi kendi kaydırıcısıyla,
Türkçe uygulama araması, Tümünü seç / Tümünü temizle (aramadan bağımsız, tanımlı uygulamaların tümü; 35 uygulamayla),
her düğmede SVG, Kaydet gönderiminde seçilen uygulamalar."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture
root = Path(__file__).resolve().parents[1]
portal = root / 'portal'
static = root / 'aidexa_people/static'
GROUPS = ['Sosyal Yardım', 'Mali İşler', 'İnsan Kaynakları', 'Lojistik', 'Kurumsal İletişim']
APPS = ','.join("{slug:'a%d',title:'%s',group:'%s',state:'unpublished'}" % (i, ('Kumbara Takip' if i == 3 else 'İzin Planı' if i == 7 else 'Uygulama %d' % i), GROUPS[i % 5]) for i in range(35))
CTX = ("{csrf:'csrf-test-token-0123456789abcdef',links:[],name:'Yönetici',users:[{id:'1',username:'ayse',firstName:'Ayşe',lastName:'Yılmaz',email:'a@ornek.test',enabled:true}],apps:[%s],roles:[],mfa:{stepup_enabled:true,roles:{}}}" % APPS)


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        errors = []
        p = b.new_page(viewport={'width': 1366, 'height': 768})
        p.on('pageerror', lambda e: errors.append(str(e)))
        files = {'/admin': (portal / 'admin.html', 'text/html'), '/portal-admin-v128/admin.js': (portal / 'admin.js', 'text/javascript'),
                 '/portal-admin-v128/admin.css': (portal / 'admin.css', 'text/css'), '/portal-v127/ui.css': (portal / 'ui.css', 'text/css')}
        for n, t in (('ui-kit.css', 'text/css'), ('ui-kit.js', 'text/javascript'), ('field-help-texts.js', 'text/javascript'), ('aidx-icons.js', 'text/javascript')):
            files['/portal-admin-v128/' + n] = (static / n, t)

        def handler(route):
            u = urlparse(route.request.url).path
            if u in files:
                f, t = files[u]
                return route.fulfill(status=200, content_type=t, headers={'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'"}, body=f.read_text())
            if marka_fixture.sun(route): return
            route.fulfill(status=404, body='')
        p.route('https://portal.test/**', handler)
        p.add_init_script("window.calls=[];window.fetch=async(u,o={})=>{if(o.method==='POST')calls.push([u,JSON.parse(o.body)]);return {ok:true,status:200,json:async()=>(%s)}}" % CTX)
        p.goto('https://portal.test/admin')
        add = p.get_by_role('button', name='Yeni kullanıcı', exact=True)
        add.wait_for()
        add.click()
        dlg = p.locator('#admDialog')
        assert dlg.evaluate('d=>d.open') and 'adm-wide' in dlg.get_attribute('class')

        # 1) Ekrana sığan geniş pencere; dört alan tek sırada; alt çubuk görünür.
        box = dlg.bounding_box()
        assert box['x'] >= 0 and box['y'] >= 0 and box['x'] + box['width'] <= 1366 and box['y'] + box['height'] <= 768, box
        assert box['width'] > 1000, box
        tops = p.locator('#admDialog .adm-fields label').evaluate_all('ls=>ls.map(l=>Math.round(l.getBoundingClientRect().top))')
        assert len(tops) == 4 and len(set(tops)) == 1, tops
        assert p.locator('#admDialog .adm-dlg-foot button').evaluate_all('bs=>bs.map(b=>b.textContent.trim())') == ['Vazgeç', 'Kaydet']
        assert p.locator('#admDialog .adm-dlg-foot').is_visible() and p.locator('#closeDialog').is_hidden()

        # 2) Uygulama başlığı tanımlı sayıyı gösterir (sabit 29 değil); liste kendi kaydırıcısıyla.
        assert p.locator('#admDialog .adm-apps-legend').inner_text().startswith('İzin verilen uygulamalar (35)')
        lst = p.locator('#admDialog .adm-apps-list')
        assert lst.evaluate("e=>getComputedStyle(e).overflowY") == 'scroll' and lst.evaluate('e=>e.scrollHeight>e.clientHeight')
        assert p.locator('#admDialog input[name=apps]').count() == 35

        # 3) Her görünür düğmede SVG simge.
        no_svg = p.locator('#admDialog button:visible').evaluate_all("bs=>bs.filter(b=>!b.querySelector('svg')&&!b.classList.contains('fh-btn')).map(b=>b.textContent.trim())")
        assert no_svg == [], no_svg

        # 4) Türkçe arama: 'KUMBARA' ve 'izin' bulunur; uymayan grup başlıkları gizlenir; sonuç yoksa ileti.
        q = p.get_by_role('searchbox', name='Uygulama ara')
        q.fill('KUMBARA')
        assert p.locator('#admDialog .adm-apps-list label.adm-role:visible').all_inner_texts() == ['Kumbara Takip']
        assert p.locator('#admDialog .adm-apps-group:visible').count() == 1
        q.fill('İZİN')
        assert p.locator('#admDialog .adm-apps-list label.adm-role:visible').all_inner_texts() == ['İzin Planı']
        q.fill('yokboyle')
        assert p.locator('#admDialog .adm-apps-none').is_visible()

        # 5) Tümünü seç / Tümünü temizle arama açıkken de tanımlı uygulamaların tümüne uygulanır.
        q.fill('kumbara')
        p.locator('#admDialog button', has_text='Tümünü seç').click()
        assert p.locator('#admDialog input[name=apps]:checked').count() == 35
        assert p.locator('#admDialog .adm-apps-count').inner_text() == '35 seçili'
        p.locator('#admDialog button', has_text='Tümünü temizle').click()
        assert p.locator('#admDialog input[name=apps]:checked').count() == 0 and p.locator('#admDialog .adm-apps-count').inner_text() == '0 seçili'
        q.fill('')
        assert p.locator('#admDialog .adm-apps-list label.adm-role:visible').count() == 35

        # 6) Tam ekran ↔ Küçült.
        size = p.locator('#admDialog .adm-size')
        size.click()
        assert 'adm-max' in dlg.get_attribute('class') and size.inner_text().strip() == 'Küçült' and size.get_attribute('aria-pressed') == 'true'
        mb = dlg.bounding_box()
        assert round(mb['width']) == 1366 and round(mb['height']) == 768, mb
        size.click()
        assert 'adm-max' not in dlg.get_attribute('class') and size.inner_text().strip() == 'Tam ekran'

        # 7) Kaydet: seçilen uygulamalar gönderilir.
        for name, val in (('username', 'yeni.kisi'), ('firstName', 'Yeni'), ('lastName', 'Kişi'), ('email', 'yeni@ornek.test')):
            p.fill('#admDialog input[name=%s]' % name, val)
        p.locator('#admDialog input[value=a3]').check()
        p.locator('#admDialog input[value=a7]').check()
        assert p.locator('#admDialog .adm-apps-count').inner_text() == '2 seçili'
        p.locator('#admDialog .adm-dlg-foot button', has_text='Kaydet').click()
        p.wait_for_function("calls.some(c=>c[0].endsWith('/api/create'))")
        body = [c for c in p.evaluate('calls') if c[0].endswith('/api/create')][0][1]
        assert body['username'] == 'yeni.kisi' and sorted(body['apps']) == ['a3', 'a7'], body

        # 8) Düzenle: aynı geniş düzen, üç alan, uygulama listesi yok, Tam ekran düğmesi var.
        p.wait_for_function("!document.getElementById('admDialog').open")
        p.get_by_role('button', name='Düzenle', exact=True).click()
        assert dlg.evaluate('d=>d.open') and 'adm-wide' in dlg.get_attribute('class')
        assert p.locator('#admDialog .adm-fields label').count() == 3 and p.locator('#admDialog .adm-apps').count() == 0
        assert p.locator('#admDialog .adm-size').is_visible()
        p.keyboard.press('Escape')
        assert not dlg.evaluate('d=>d.open')
        assert not errors, errors
        b.close()
    print('PASS: KAR-034 Yeni kullanıcı/Düzenle penceresi: ekrana sığar, tek sıra alanlar, Tam ekran ↔ Küçült, kaydırıcılı liste (35), Türkçe arama, Tümünü seç/temizle tüm uygulamalar, SVG düğmeler, gönderim.')


if __name__ == '__main__':
    main()
