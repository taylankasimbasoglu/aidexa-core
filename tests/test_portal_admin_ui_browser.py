"""A-28/A-31 portal yonetim merkezi: Yeni kullanici (Ekle) ve Duzenle dugme standardi, kullanici formunda alan yardimi (modal dialog icinde)."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];portal=root/'portal';static=root/'aidexa_people/static'
CTX="{csrf:'csrf-test-token-0123456789abcdef',name:'Yönetici',users:[{id:'1',username:'ayse',firstName:'Ayşe',lastName:'Yılmaz',email:'a@ornek.test',enabled:true},{id:'2',username:'test',firstName:'Test',lastName:'Hesap',email:'test@ornek.test',enabled:false}],apps:[{slug:'x',title:'Uygulama',group:'G',state:'unpublished'}],roles:['portal-access','access-x'],mfa:{stepup_enabled:true,roles:{}}}"
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        p=b.new_page(viewport={'width':1440,'height':900});p.on('pageerror',lambda e:errors.append(str(e)))
        files={'/admin':(portal/'admin.html','text/html'),'/portal-admin-v128/admin.js':(portal/'admin.js','text/javascript'),'/portal-admin-v128/admin.css':(portal/'admin.css','text/css'),'/portal-v127/ui.css':(portal/'ui.css','text/css')}
        for n,t in (('ui-kit.css','text/css'),('ui-kit.js','text/javascript'),('field-help-texts.js','text/javascript')):files['/portal-admin-v128/'+n]=(static/n,t)
        def handler(route):
            u=urlparse(route.request.url).path
            if u in files:f,t=files[u];return route.fulfill(status=200,content_type=t,headers={'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'"},body=f.read_text())
            if u.endswith('/api/context'):return route.fulfill(status=200,content_type='application/json',body='{}')
            route.fulfill(status=404,body='')
        p.route('https://portal.test/**',handler)
        p.add_init_script("window.writes=[];window.fetch=async(url,opt={})=>{if(opt.method==='POST')writes.push({path:url,body:JSON.parse(opt.body),csrf:opt.headers['X-CSRF-Token']});return {ok:true,status:200,json:async()=>(%s)}}"%CTX)
        p.goto('https://portal.test/admin')
        add=p.get_by_role('button',name='Yeni kullanıcı',exact=True);add.wait_for()
        assert 'btn-add' in add.get_attribute('class') and add.locator('svg.ui-ico').count()==1
        assert add.evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(62, 111, 169)'
        ed=p.get_by_role('button',name='Düzenle',exact=True).first;assert 'btn-edit' in ed.get_attribute('class') and ed.locator('svg.ui-ico').count()==1
        add.click();dlg=p.locator('#admDialog');assert dlg.evaluate('d=>d.open')
        h=p.locator('#admDialog button.fh-btn[aria-label="Kullanıcı adı hakkında yardım"]');h.wait_for();h.click()
        pop=p.locator('#'+h.get_attribute('aria-controls'));assert pop.is_visible() and dlg.locator('.fh-pop').count()>=1
        assert pop.evaluate("e=>e.closest('dialog')!==null") and p.locator('#admDialog form button.fh-btn').count()==4
        p.keyboard.press('Escape');assert pop.is_hidden() and dlg.evaluate('d=>d.open')  # Esc yalniz yardimi kapatir
        user=dlg.locator('[name=username]');assert user.get_attribute('maxlength')=='64' and user.get_attribute('minlength')=='3'
        for value,valid in (('ab',False),('abc',True),('a.b-c_1',True),('a b',False),('şube',False)):
            user.fill(value);assert user.evaluate('e=>e.validity.valid')==valid,(value,valid)
        user.fill('test.user');dlg.locator('[name=firstName]').fill('   ');dlg.locator('[name=lastName]').fill('Test');dlg.locator('[name=email]').fill('test@localhost')
        assert not dlg.locator('[name=firstName]').evaluate('e=>e.validity.valid')
        assert not dlg.locator('[name=email]').evaluate('e=>e.validity.valid')
        dlg.get_by_role('button',name='Kaydet').click();assert p.evaluate('writes.length')==0
        dlg.locator('[name=firstName]').fill(' Yeni ');dlg.locator('[name=email]').fill('yeni@ornek.test')
        assert dlg.get_by_text('İzin verilen uygulamalar (1)',exact=True).count()==1
        dlg.locator('[name=apps]').check();dlg.get_by_role('button',name='Kaydet').click()
        p.wait_for_function("()=>writes.length===1")
        assert p.evaluate('writes[0]')=={'path':'/portal-admin-v128/api/create','body':{'username':'test.user','firstName':'Yeni','lastName':'Test','email':'yeni@ornek.test','apps':['x']},'csrf':'csrf-test-token-0123456789abcdef'}
        ed.click();assert dlg.locator('[name=username]').count()==0
        dlg.locator('[name=firstName]').fill('Güncel');dlg.get_by_role('button',name='Kaydet').click();p.wait_for_function("()=>writes.length===2")
        assert p.evaluate('writes[1].body.id')=='1' and p.evaluate("()=>!('username' in writes[1].body)")
        p.get_by_role('button',name='Etkinleştir',exact=True).click()
        pw=dlg.locator('[name=password]');assert pw.get_attribute('minlength')=='16' and pw.get_attribute('maxlength')=='128'
        pw.fill('a'*15);assert not pw.evaluate('e=>e.validity.valid')
        dlg.get_by_role('button',name='Etkinleştir',exact=True).click();assert p.evaluate('writes.length')==2
        pw.fill('a'*16);assert pw.evaluate('e=>e.validity.valid')
        # synthetic password only; no actual account is activated
        dlg.get_by_role('button',name='Etkinleştir',exact=True).click();p.wait_for_function("()=>writes.length===3")
        assert p.evaluate("()=>writes[2].body.id==='2'&&writes[2].body.password.length===16&&writes[2].csrf==='csrf-test-token-0123456789abcdef'")
        p.locator('[data-tab=roles]').click();assert p.get_by_text('Yalnızca 2 tanımlı doğrudan erişim rolü atanabilir. Yönetici rolleri kapsam dışıdır.',exact=True).count()==1
        assert not errors,errors;b.close()
    print('PASS: portal yönetim merkezi Ekle/Düzenle düğmeleri ve kullanıcı formu yardımı (dialog içinde)')
main()
