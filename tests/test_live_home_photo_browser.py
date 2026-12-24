"""EXA-101: Benim Sayfam'da personelin kendi fotoğrafı. Sentetik veri; gerçek HTTP/Keycloak/Postgres yok."""
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright
S = Path(__file__).resolve().parents[1] / 'aidexa_people/static'; O = 'https://portal.test'
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
DATA = '''()=>{window.testData={status:'linked',profile:{type:'staff',photo:null,first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:1,orgRevision:0,prefs:{},family:[],leave:null,development:null};
window.fetch=async(u)=>({ok:true,status:200,json:async()=>structuredClone(String(u).endsWith('/me')?testData:{items:[]})})}'''


def main():
    js = (S / 'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';", (S / 'live-sync.js').read_text().replace('export function', 'function')); asked = []
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); p = b.new_page(viewport={'width': 1440, 'height': 900}); errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        def handle(route):
            u = route.request.url
            if '/me/photo' in u: asked.append(u); return route.fulfill(status=404, body='') if u.endswith('v=9') else route.fulfill(status=200, content_type='image/png', body=PNG)
            if not u.endswith('/x'): return route.fulfill(status=200, content_type='text/javascript', body='')
            return route.fulfill(status=200, content_type='text/html; charset=utf-8', body=(S / 'live-home.html').read_text())
        p.route(O + '/**', handle); p.goto(O + '/x'); p.evaluate(DATA); p.add_script_tag(content=js); img = p.locator('#myPhoto')
        p.get_by_text('Hoş Geldiniz, Sentetik Test!').wait_for(); assert img.is_hidden() and not asked  # fotoğraf yoksa istek de yok
        # Çalışma süresi kartı: onaylanan cümle; iki satır aynı boyda
        assert p.locator('#together').inner_text() == 'Bu kadar süredir İyilik Hareketinde birlikte çalışıyoruz.'
        assert p.evaluate("new Set(['#together','#tenureMessage b'].map(q=>getComputedStyle(document.querySelector(q)).fontSize)).size") == 1
        p.evaluate('testData.profile.photo=3;testData.revision=2'); img.wait_for(timeout=7000); assert asked == [O + '/panel/people-v1/me/photo?v=3'], asked
        p.set_viewport_size({'width': 390, 'height': 844}); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        p.evaluate('testData.revision=3'); p.wait_for_timeout(3300); assert len(asked) == 1  # aynı sürüm yeniden istenmez
        p.evaluate('testData.profile.photo=9;testData.revision=4'); img.wait_for(state='hidden', timeout=7000); assert not errors, errors
        b.close()
    print('PASS: EXA-101 kendi fotoğrafım: görünme, sürüm, fotoğraf yok, açılmayan fotoğraf ve telefon.')


if __name__ == '__main__': main()
