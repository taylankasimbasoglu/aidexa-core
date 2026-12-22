"""A-28 alan yardimi (?), A-29 geri dugmesi + ekmek kirintisi, A-31 Ekle/Duzenle dugme standardi, eski UUID alanlarinin secime donusmesi.
Sayfalar gercek HTML/JS/CSS dosyalariyla ve yonetim sayfasi CSP'siyle yuklenir; API sentetik fetch ile taklit edilir (HTTP/DB degil)."""
import json
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
P='/panel/people-v1'
PAGES={'/personel':'management.html','/organizasyon-yonetimi':'management.html','/kurumsal-bilgi-yonetimi':'management.html','/kaynak-yonetimi':'resources-home.html','/personel/icerik':'content.html','/personel/sehir':'city.html','/personel/takvim':'calendar.html','/personel/destek':'support.html','/personel/geri-bildirim':'feedback.html','/personel/gelisim':'development.html','/personel/saklama':'retention.html','/benim-sayfam/destek':'support.html','/benim-sayfam/geri-bildirim':'feedback.html'}
MOCK='''()=>{window.writes=[];if(!crypto.randomUUID)crypto.randomUUID=()=>'00000000-0000-4000-8000-000000000001';
const U=[{id:'u-gm',code:'0034',name:'Genel Müdürlük',parent_id:null,active:true,version:2,unit_type_id:'t1',unit_type:{id:'t1',name:'Müdürlük',active:true},manager_title:'Müdür',manager_title_raw:null,manager_subject:null,manager_person:null,functional_unit_id:null,functional_unit:null},
 {id:'u-ant',code:'3407',name:'Antalya Temsilciliği',parent_id:'u-gm',active:true,version:1,unit_type_id:'t1',unit_type:{id:'t1',name:'Müdürlük',active:true},manager_title:'Müdür',manager_title_raw:null,manager_subject:null,manager_person:null,functional_unit_id:null,functional_unit:null}];
const PE=[{subject:'kc-1',registry_no:'P0034001',first_name:'Ayşe',last_name:'Yılmaz',active:true,account_type:'staff',version:1,unit:'Genel Müdürlük',unit_id:'u-gm',title:'Uzman'}];
window.fetch=async(url,opt={})=>{const path=String(url).split('?')[0];let j={items:[]};
 if(opt.method&&opt.method!=='GET'){writes.push([path,opt.method,JSON.parse(opt.body)]);j={ok:true}}
 else if(path.endsWith('/context'))j={csrf:'test-admin-csrf-1234'};
 else if(path.endsWith('/admin/people'))j={items:PE};
 else if(path.endsWith('/admin/units'))j={items:U};
 else if(path.endsWith('/admin/unit-types'))j={items:[{id:'t1',code:'MUDURLUK',name:'Müdürlük',default_manager_title:'Müdür',sort_order:60,active:true,version:1,unit_count:2}]};
 else if(path.endsWith('/admin/directory-users'))j={items:[{id:'kc-new-1',username:'ayse.test',firstName:'Ayşe',lastName:'Örnek',linked:false}]};
 else if(path.endsWith('/admin/calendar'))j={items:[]};
 else if(path.endsWith('/admin/calendar-reviews'))j={items:[]};
 else if(path.includes('/support'))j={items:[],page:1,hasMore:false};
 else if(path.endsWith('/admin/content/news'))j={items:[]};
 else if(path.endsWith('/admin/cities'))j={cities:[{code:'antalya',name:'Antalya',latitude:36.9,longitude:30.7,interval_seconds:7,active:true,version:1}],images:[],default:{}};
 return {ok:true,status:200,json:async()=>structuredClone(j)}}}'''
def open_page(b,path,errors,reduced=False):
    ctx=b.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce' if reduced else 'no-preference')
    p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    def handler(route):
        u=urlparse(route.request.url).path
        if u in PAGES:return route.fulfill(status=200,content_type='text/html; charset=utf-8',headers={'Content-Security-Policy':CSP},body=(s/PAGES[u]).read_text())
        name=u.rsplit('/',1)[-1]
        if (u.startswith(P+'/ui/') or u.startswith(P+'/self-assets/')) and (s/name).is_file():
            ct='text/css' if name.endswith('.css') else 'text/javascript'
            return route.fulfill(status=200,content_type=ct,headers={'Content-Security-Policy':CSP},body=(s/name).read_text())
        route.fulfill(status=404,body='')
    p.route('https://portal.test/**',handler);p.add_init_script('('+MOCK+')()')
    p.goto('https://portal.test'+path);return p
def popover(p,label_text):
    b=p.locator('button.fh-btn[aria-label="%s hakkında yardım"]'%label_text);b.wait_for();return b
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        # ---- A-28: yardim ac/kapat, tek acik, tam metin ----
        p=open_page(b,'/personel',errors)
        p.get_by_role('button',name='Yeni personel',exact=True).click()
        p.wait_for_function("!document.querySelector('select[name=directoryUser]').disabled")
        pick=popover(p,'Kullanıcı seç');assert pick.get_attribute('aria-expanded')=='false'
        pid=pick.get_attribute('aria-controls');pop=p.locator('#'+pid);assert pop.get_attribute('role')=='tooltip' and pop.is_hidden()
        pick.click();assert pop.is_visible() and pick.get_attribute('aria-expanded')=='true'
        assert pop.locator('.fh-what').inner_text()=='Yönetilen Keycloak grubundaki, henüz personel kartı olmayan bir kullanıcıyı seçin. Yeni giriş hesabı oluşturmaz.'
        assert pop.locator('.fh-req').inner_text()=='Zorunlu'
        assert pid in p.locator('select[name=directoryUser]').get_attribute('aria-describedby')
        # Esc kapatir ve odak dugmeye doner
        p.keyboard.press('Escape');assert pop.is_hidden() and pick.get_attribute('aria-expanded')=='false'
        assert p.evaluate("document.activeElement.classList.contains('fh-btn')")
        # klavye: Enter/Bosluk ile acilir
        p.keyboard.press('Enter');assert pop.is_visible();p.keyboard.press('Escape')
        p.keyboard.press('Space');assert pop.is_visible()
        # ayni anda yalniz biri acik
        reg=popover(p,'Personel Sicil Numarası');reg.click()
        regpop=p.locator('#'+reg.get_attribute('aria-controls'));assert regpop.is_visible() and pop.is_hidden()
        t=regpop.inner_text();assert 'P + 4 haneli yer kodu + 3 haneli sıra' in t and 'P3407001' in t and 'Zorunlu' in t and 'değiştirebilirsiniz' in t,t
        assert p.locator('.fh-pop:visible').count()==1
        # disariya tiklama kapatir
        p.locator('h1').click();assert regpop.is_hidden()
        # tum etiketli alanlarda ? var (kisi formu)
        miss=p.evaluate("[...document.querySelectorAll('#view form label')].filter(l=>l.querySelectorAll('input:not([type=hidden]),select,textarea').length===1&&!l.querySelector('.fh-btn')).map(l=>l.textContent)");assert not miss,miss
        # ---- birim formu / birim turu / organizasyon ----
        p.get_by_role('link',name='Organizasyon yönetimi',exact=True).click();p.get_by_role('heading',name='Organizasyon birimleri').wait_for()
        miss=p.evaluate("[...document.querySelectorAll('#view label')].filter(l=>l.querySelectorAll('input:not([type=hidden]),select,textarea').length===1&&!l.querySelector('.fh-btn')).map(l=>l.textContent)");assert not miss,miss
        # ---- A-31: dugmeler ----
        add=p.get_by_role('button',name='Yeni birim',exact=True);assert 'btn-add' in add.get_attribute('class') and add.locator('svg.ui-ico').count()==1
        add.evaluate("e=>Promise.all(e.getAnimations().map(a=>a.finished))")  # ui-kit geçişi (.15s) bitmeden renk okunmaz
        st=add.evaluate("e=>{const c=getComputedStyle(e);return [c.backgroundColor,c.borderTopColor,c.color,c.whiteSpace,c.transitionDuration]}")
        assert st[0]=='rgb(49, 95, 151)' and st[1]=='rgb(49, 95, 151)' and st[2]=='rgb(255, 255, 255)' and st[3]=='nowrap' and st[4].startswith('0.15s'),st
        add.hover();p.wait_for_timeout(250);assert add.evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(41, 80, 127)'
        ed=p.locator('table').first.get_by_role('button',name='Düzenle').first;assert 'btn-edit' in ed.get_attribute('class') and ed.locator('svg.ui-ico').count()==1
        st=ed.evaluate("e=>{const c=getComputedStyle(e);return [c.backgroundColor,c.borderTopColor,c.color,c.whiteSpace,getComputedStyle(e.querySelector('svg')).color]}")
        assert st==['rgb(255, 255, 255)','rgb(203, 212, 222)','rgb(52, 71, 93)','nowrap','rgb(49, 95, 151)'],st
        ed.hover();p.wait_for_timeout(250);assert ed.evaluate("e=>[getComputedStyle(e).backgroundColor,getComputedStyle(e).borderTopColor]")==['rgb(240, 245, 252)','rgb(122, 154, 194)']
        # metin sarilmaz: tek satir yuksekligi, sutun dar ekranda da yeterince genis
        for width in (1440,700):
            p.set_viewport_size({'width':width,'height':900});p.wait_for_timeout(100)
            h=ed.evaluate("e=>e.getBoundingClientRect().height");assert h<44,(width,h)
            ok=ed.evaluate("e=>{const td=e.closest('td');return td.classList.contains('col-actions')&&e.getBoundingClientRect().right<=td.getBoundingClientRect().right+1}");assert ok,width
        p.set_viewport_size({'width':1440,'height':900})
        # geri dugmesi yok: ana sayfada yalniz ekmek kirintisi
        assert p.locator('a.ui-back').count()==0
        crumbs=p.locator('nav.ui-crumb li');assert crumbs.all_inner_texts()==['AIDEXA Core','Personel ve Organizasyon']
        assert crumbs.nth(0).locator('a').get_attribute('href')=='/panel' and crumbs.nth(1).locator('a').count()==0 and crumbs.nth(1).locator('[aria-current=page]').count()==1
        assert not errors,errors;p.context.close()
        # ---- azaltilmis hareket ----
        p=open_page(b,'/personel',errors,reduced=True);p.get_by_role('button',name='Yeni personel',exact=True).wait_for()
        assert p.get_by_role('button',name='Yeni personel',exact=True).evaluate("e=>getComputedStyle(e).transitionDuration").startswith('0s');p.context.close()
        # ---- A-29: alt sayfalar ----
        for path,name,mod in [('/personel/icerik','İçerik yönetimi',0),('/personel/sehir','Şehir yönetimi',0),('/personel/takvim','Takvim yönetimi',0),('/personel/destek','Destek yönetimi',1),('/personel/geri-bildirim','Geri bildirim yönetimi',1),('/personel/gelisim','Gelişim yönetimi',1),('/personel/saklama','Saklama yönetimi',0)]:
            p=open_page(b,path,errors);back=p.locator('a.ui-back');back.wait_for()
            assert back.get_attribute('href')=='/personel' and back.inner_text().strip()=='Personel ve Organizasyon' and back.locator('svg').count()==1,path
            assert back.get_attribute('target') is None
            # basligin solunda
            assert p.evaluate("()=>{const b=document.querySelector('a.ui-back').getBoundingClientRect(),h=document.querySelector('header h1').getBoundingClientRect();return b.right<=h.left+1&&Math.abs((b.top+b.bottom)/2-(h.top+h.bottom)/2)<30}"),path
            li=p.locator('nav.ui-crumb li');assert li.all_inner_texts()==['AIDEXA Core','Personel ve Organizasyon',name],(path,li.all_inner_texts())
            assert li.nth(0).locator('a').get_attribute('href')=='/panel' and li.nth(1).locator('a').get_attribute('href')=='/personel'
            assert li.nth(2).locator('a').count()==0 and li.nth(2).locator('[aria-current=page]').count()==1
            assert 'PERSONEL HİZMETLERİ' not in p.locator('header').inner_text().upper().replace('İ','İ'),path
            # ayni sekmede gezinme
            if path=='/personel/destek':
                back.click();p.wait_for_url('**/personel');assert len(p.context.pages)==1
            p.context.close()
        # Benim Sayfam tarafindaki destek sayfasi degismez (yonetim yolu degil)
        p=open_page(b,'/benim-sayfam/destek',errors);p.locator('#back').wait_for();assert p.locator('a.ui-back').count()==0 and p.locator('nav.ui-crumb').count()==0 and p.locator('#back').is_visible();p.context.close()
        # ---- UUID alanlari secim oldu (takvim) ----
        p=open_page(b,'/personel/takvim',errors);p.get_by_label('Başlık',exact=True).wait_for()
        for old in ('Hedef birim UUID (isteğe bağlı)','Hedef personel kimliği (isteğe bağlı)'):assert p.get_by_label(old,exact=True).count()==0,old
        unit=p.locator('select[name=audience_unit]');person=p.locator('select[name=audience_subject]')
        assert unit.count()==1 and person.count()==1
        assert unit.locator('option').all_inner_texts()==['Birim seç','Genel Müdürlük','Antalya Temsilciliği'],unit.locator('option').all_inner_texts()
        assert person.locator('option').all_inner_texts()==['Personel seç','Ayşe Yılmaz']
        assert p.locator('label',has_text='Hedef birim (isteğe bağlı)').count()>=1 and 'u-ant' not in p.locator('#editor').inner_text()
        p.locator('input[name=title]').fill('Yeni etkinlik');p.locator('input[name=starts]').fill('2027-03-01');p.locator('input[name=ends]').fill('2027-03-01');p.locator('input[name=source]').fill('İK');unit.select_option('u-ant')
        p.get_by_role('button',name='Kaydet',exact=True).click();p.wait_for_function('writes.length===1')
        path,method,data=p.evaluate('writes[0]');assert method=='PUT' and data['audience_unit']=='u-ant' and data['audience_subject'] is None,data
        miss=p.evaluate("[...document.querySelectorAll('#editor label')].filter(l=>l.querySelectorAll('input:not([type=hidden]),select,textarea').length===1&&l.dataset.fhText&&!l.querySelector('.fh-btn')&&l.querySelector('[name]')).map(l=>l.textContent)");assert not miss,miss
        # sabit sayfa formlari (yillik paket, aday yili) da yardimli
        for lab in ('Ramazan başlangıç yılı','Diyanet kaynak adresi','Ramazan Bayramı ilk günü','Kurban Bayramı ilk günü','Yıl'):p.locator('button.fh-btn[aria-label^="%s"]'%lab).first.wait_for()
        assert p.get_by_role('button',name='Yeni kayıt',exact=True).get_attribute('class').count('btn-add')==1
        assert not errors,errors;p.context.close()
        # ---- destek / geri bildirim formlari ----
        p=open_page(b,'/personel/destek',errors);p.locator('#workspace').wait_for();p.wait_for_function("!document.querySelector('#workspace').hidden")
        for l in ('Durum','Kategori','Bu sayfada ara'):popover(p,l)
        assert not errors,errors;p.context.close();b.close()
    print('PASS: alan yardımı (aç/kapat/Esc/dış tık/tek açık/tam metin), UUID→seçim, geri düğmesi + ekmek kırıntısı, Ekle/Düzenle düğme standardı (CSP altında)')
main()
