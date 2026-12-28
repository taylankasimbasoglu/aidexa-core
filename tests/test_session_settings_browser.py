"""Yonetim paneli > Yonetici guvenligi > 'Oturum ve guvenlik': iki sure alani (dakika), sinir dogrulamasi, Kaydet dugmesi
(SVG ikon, birincil renk #1d63ed, hover/pressed/odak gorunur) ve kayit istegi. Sunucu yok: fetch taklit edilir."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture
root=Path(__file__).resolve().parents[1];portal=root/'portal';static=root/'aidexa_people/static'
SESS="{portal_session_idle_minutes:{minutes:120,default:120,min:15,max:480,version:0},admin_reverify_idle_minutes:{minutes:120,default:120,min:15,max:480,version:3}}"
CTX="{csrf:'csrf-test-token-0123456789abcdef',name:'Yönetici',users:[],apps:[],roles:[],mfa:{stepup_enabled:true,roles:{}},session:%s}"%SESS
INIT="window.__calls=[];window.fetch=async(u,o)=>{if(o&&o.method==='POST'){window.__calls.push({url:String(u),body:o.body,csrf:o.headers['X-CSRF-Token']});return{ok:true,status:200,json:async()=>({result:null})}}return{ok:true,status:200,json:async()=>(%s)}}"%CTX
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        p=b.new_page(viewport={'width':1440,'height':900});p.on('pageerror',lambda e:errors.append(str(e)))
        files={'/admin':(portal/'admin.html','text/html'),'/portal-admin-v128/admin.js':(portal/'admin.js','text/javascript'),'/portal-admin-v128/admin.css':(portal/'admin.css','text/css'),'/portal-v127/ui.css':(portal/'ui.css','text/css')}
        for n,t in (('ui-kit.css','text/css'),('ui-kit.js','text/javascript'),('field-help-texts.js','text/javascript')):files['/portal-admin-v128/'+n]=(static/n,t)
        def handler(route):
            u=urlparse(route.request.url).path
            if u in files:f,t=files[u];return route.fulfill(status=200,content_type=t,headers={'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'"},body=f.read_text())
            if marka_fixture.sun(route): return
            route.fulfill(status=404,body='')
        p.route('https://portal.test/**',handler)
        p.add_init_script(INIT)
        dialogs=[];p.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
        p.goto('https://portal.test/admin')
        p.locator('[data-tab=security]').click()
        sec=p.locator('section.adm-sess');sec.wait_for()
        assert 'Oturum ve güvenlik' in sec.inner_text()
        pi=p.locator('#sess-portal_session_idle_minutes');ai=p.locator('#sess-admin_reverify_idle_minutes')
        for i,v in ((pi,'120'),(ai,'120')):
            assert i.input_value()==v and i.get_attribute('min')=='15' and i.get_attribute('max')=='480' and i.get_attribute('type')=='number'
        assert p.get_by_label('Portal oturum süresi').count()==1 and p.get_by_label('Yönetici ekranı MFA tekrar doğrulama süresi').count()==1
        assert 'Varsayılan: 120 dk' in sec.inner_text() and '15–480 dk' in sec.inner_text()
        save=p.locator('#saveSession')
        assert save.locator('svg.adm-ico').count()==1 and save.inner_text().strip()=='Kaydet'
        bg=lambda:save.evaluate("e=>getComputedStyle(e).backgroundColor")
        assert bg()=='rgb(29, 99, 237)',bg()  # #1d63ed, siyah degil
        save.hover();p.wait_for_timeout(250);assert bg()=='rgb(21, 82, 208)',bg()
        p.mouse.down();p.wait_for_timeout(250);assert bg()=='rgb(17, 71, 184)',bg();p.mouse.up();p.mouse.move(5,5)
        ai.focus();p.keyboard.press('Tab');assert save.evaluate("e=>document.activeElement===e")
        assert save.evaluate("e=>getComputedStyle(e).outlineStyle")=='solid' and save.evaluate("e=>parseFloat(getComputedStyle(e).outlineWidth)")>=3
        # degisiklik yok
        save.click();assert 'Değişiklik yok' in p.locator('#admMessage').inner_text() and not p.evaluate('window.__calls.length')
        # sinir disi: istek gitmez
        for bad in ('14','481',''):
            pi.fill(bad);save.click();p.wait_for_timeout(100)
            assert '15 ile 480' in p.locator('#admMessage').inner_text(),bad
            assert p.evaluate('window.__calls.length')==0
        pi.fill('14.5');save.click();p.wait_for_timeout(100);assert p.evaluate('window.__calls.length')==0
        # gecerli degisiklik: onay penceresi + tek istek (yalniz degisen alanlar, surum ile)
        pi.fill('90');save.click();p.wait_for_timeout(200)
        assert dialogs and '120 → 90' in dialogs[-1],dialogs
        calls=p.evaluate('window.__calls');assert len(calls)==1,calls
        c=calls[0];assert c['url'].endswith('/portal-admin-v128/api/session_settings') and c['csrf']=='csrf-test-token-0123456789abcdef'
        import json;assert json.loads(c['body'])=={'changes':[{'key':'portal_session_idle_minutes','minutes':90,'version':0}]},c['body']
        # iki alan birlikte
        p.locator('#sess-portal_session_idle_minutes').fill('480');p.locator('#sess-admin_reverify_idle_minutes').fill('15');p.locator('#saveSession').click();p.wait_for_timeout(200)
        calls=p.evaluate('window.__calls');assert len(calls)==2
        assert json.loads(calls[1]['body'])['changes']==[{'key':'portal_session_idle_minutes','minutes':480,'version':0},{'key':'admin_reverify_idle_minutes','minutes':15,'version':3}],calls[1]['body']
        assert not errors,errors;b.close()
    print('PASS: yönetim paneli Oturum ve güvenlik bölümü (süre alanları, sınırlar, Kaydet düğmesi)')
main()
