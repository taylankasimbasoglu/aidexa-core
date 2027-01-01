"""A-28/A-31 portal yonetim merkezi: Yeni kullanici (Ekle) ve Duzenle dugme standardi, kullanici formunda alan yardimi (modal dialog icinde)."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture
root=Path(__file__).resolve().parents[1];portal=root/'portal';static=root/'aidexa_people/static'
CTX="{csrf:'csrf-test-token-0123456789abcdef',links:[{title:'Tasarım Yönetimi',href:'/tasarim-yonetimi',icon:'palette'},{title:'Yenilikler',href:'/yenilikler/yonetim',icon:'sparkles'}],name:'Yönetici',users:[{id:'1',username:'ayse',firstName:'Ayşe',lastName:'Yılmaz',email:'a@ornek.test',enabled:true}],apps:[{slug:'x',title:'Uygulama',group:'G',state:'unpublished'}],roles:[],mfa:{stepup_enabled:true,roles:{}}}"
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        p=b.new_page(viewport={'width':1440,'height':900});p.on('pageerror',lambda e:errors.append(str(e)))
        files={'/admin':(portal/'admin.html','text/html'),'/portal-admin-v128/admin.js':(portal/'admin.js','text/javascript'),'/portal-admin-v128/admin.css':(portal/'admin.css','text/css'),'/portal-v127/ui.css':(portal/'ui.css','text/css')}
        for n,t in (('aidx-icons.js','text/javascript'),('ui-kit.css','text/css'),('ui-kit.js','text/javascript'),('field-help-texts.js','text/javascript')):files['/portal-admin-v128/'+n]=(static/n,t)
        def handler(route):
            u=urlparse(route.request.url).path
            if u in files:f,t=files[u];return route.fulfill(status=200,content_type=t,headers={'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'"},body=f.read_text())
            if u.endswith('/api/context'):return route.fulfill(status=200,content_type='application/json',body='{}')
            if marka_fixture.sun(route): return
            route.fulfill(status=404,body='')
        p.route('https://portal.test/**',handler)
        p.add_init_script("window.fetch=async()=>({ok:true,status:200,json:async()=>(%s)})"%CTX)
        p.goto('https://portal.test/admin')
        add=p.get_by_role('button',name='Yeni kullanıcı',exact=True);add.wait_for()
        assert 'btn-add' in add.get_attribute('class') and add.locator('svg.ui-ico').count()==1
        assert add.evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(29, 99, 237)'
        assert p.locator('#adminNav a.nav').evaluate_all("x=>x.map(a=>[a.getAttribute('href'),a.textContent])")==[['/tasarim-yonetimi',' Tasarım Yönetimi'],['/yenilikler/yonetim',' Yenilikler']] and p.locator('#adminNav a.nav span[aria-hidden] svg').count()==2
        p.locator('#reload').click();p.wait_for_function("document.querySelectorAll('#adminNav a.nav').length===2")  # Yenile menuyu cogaltmaz
        ed=p.get_by_role('button',name='Düzenle',exact=True);assert 'btn-edit' in ed.get_attribute('class') and ed.locator('svg.ui-ico').count()==1
        add.click();dlg=p.locator('#admDialog');assert dlg.evaluate('d=>d.open')
        h=p.locator('#admDialog button.fh-btn[aria-label="Kullanıcı adı hakkında yardım"]');h.wait_for();h.click()
        pop=p.locator('#'+h.get_attribute('aria-controls'));assert pop.is_visible() and dlg.locator('.fh-pop').count()>=1
        assert pop.evaluate("e=>e.closest('dialog')!==null") and p.locator('#admDialog form button.fh-btn').count()==4
        p.keyboard.press('Escape');assert pop.is_hidden() and dlg.evaluate('d=>d.open')  # Esc yalniz yardimi kapatir
        # A-262: İK yöneticisi yalnız modül açıkken listede; verirken onay sorulur, vazgeçilirse istek gitmez.
        def yetkiler(hr):
            q=b.new_page(viewport={'width':1440,'height':900});q.on('pageerror',lambda e:errors.append(str(e)));q.route('https://portal.test/**',handler)
            ctx=CTX.replace('roles:[],',"roles:['access-x','portal-access'],hr_role:%s,"%("'access-human-resources'" if hr else 'null'),1)
            q.add_init_script("window.__posts=[];window.fetch=async(u,o)=>{if(o&&o.method==='POST'){window.__posts.push([u,JSON.parse(o.body)]);return {ok:true,status:200,json:async()=>({})}}return {ok:true,status:200,json:async()=>u.includes('/roles?')?['portal-access']:(%s)}}"%ctx)
            q.goto('https://portal.test/admin');q.locator('[data-tab="roles"]').click();q.get_by_label('Yönetilen kullanıcı').select_option('1');q.locator('.adm-role').first.wait_for();return q
        q=yetkiler(False);assert q.locator('.adm-role').all_inner_texts()==['Uygulama','Portala giriş'];q.close()
        q=yetkiler(True);assert q.locator('.adm-role').all_inner_texts()==['İK yöneticisi','Uygulama','Portala giriş']
        ik=q.get_by_label('İK yöneticisi',exact=True);q.once('dialog',lambda d:d.dismiss());ik.click();assert not ik.is_checked() and q.evaluate('window.__posts')==[]
        q.once('dialog',lambda d:d.accept());ik.click();q.wait_for_function('window.__posts.length===1')
        assert ik.is_checked() and q.evaluate('window.__posts[0]')==['/portal-admin-v128/api/role',{'id':'1','role':'access-human-resources','grant':True}]
        assert not errors,errors;b.close()
    print('PASS: portal yönetim merkezi Ekle/Düzenle düğmeleri ve kullanıcı formu yardımı (dialog içinde)')
main()
