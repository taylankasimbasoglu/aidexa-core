"""A-28 kapsam: yonetim ve self-servis formlarindaki her etiketli alanin yardim (?) dugmesi vardir (gercek HTML/JS + CSP, sentetik API)."""
import json
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
P='/panel/people-v1'
PAGES={P+'/admin/ui':'management.html',P+'/admin/content-ui':'content.html',P+'/admin/city-ui':'city.html',P+'/admin/calendar-ui':'calendar.html',P+'/admin/support-ui':'support.html',P+'/admin/feedback-ui':'feedback.html',P+'/admin/development-ui':'development.html',P+'/admin/retention-ui':'retention.html',P+'/me/support-ui':'support.html',P+'/me/feedback-ui':'feedback.html',P+'/me/leave-ui':'self-leave.html'}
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
 else if(path.endsWith('/admin/support/t1'))j={id:'t1',title:'Sentetik destek',description:'Test',status:'open',category:'hr',priority:'normal',version:1,history:[],updated_at:'2026-12-10T10:00:00Z'};
 else if(path.endsWith('/admin/support'))j={items:[{id:'t1',title:'Sentetik destek',status:'open',category:'hr',priority:'normal',updated_at:'2026-12-10T10:00:00Z'}],page:1,hasMore:false};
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

MISSING_JS="sel=>[...document.querySelectorAll(sel+' label')].filter(l=>l.querySelectorAll('input:not([type=hidden]),select,textarea').length===1&&(l.querySelector('[name],[id]'))&&!l.querySelector('.fh-btn')).map(l=>l.textContent.trim())"
def check(p,sel,expect_min):
    p.wait_for_timeout(200)
    miss=p.evaluate(MISSING_JS,sel);assert not miss,(sel,miss)
    n=p.locator(sel+' button.fh-btn').count();assert n>=expect_min,(sel,n)
def badge(p,scope,key,value):
    x=p.locator(scope+' [name="'+key+'"]');btn=x.locator('xpath=ancestor::label').locator('.fh-btn')
    expect(btn).to_have_count(1);expect(p.locator('#'+btn.get_attribute('aria-controls')+' .fh-req')).to_have_text(value)

def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        p=open_page(b,P+'/admin/content-ui',errors);p.get_by_role('button',name='Yeni kayıt',exact=True).click()
        for tab,n in (('Dernek haberleri',6),('Yardım bedelleri',8),('Bugünün mesajı',7)):
            p.get_by_role('button',name=tab,exact=True).click();p.get_by_role('button',name='Yeni kayıt',exact=True).click();check(p,'#editor',n)
        p.context.close()
        p=open_page(b,P+'/admin/city-ui',errors);p.locator('#cities button').first.click();p.locator('.cityfields').wait_for();check(p,'.cityfields',6)
        p.get_by_role('button',name='Yeni görsel alanı').click();photo='[data-new-slot]';check(p,photo,7)
        for key in ('title','attribution','file'):badge(p,photo,key,'İsteğe bağlı')
        p.locator(photo+' [name=active]').check()
        for key in ('title','attribution','file'):
            badge(p,photo,key,'Zorunlu');assert p.locator(photo+' [name='+key+']').evaluate('e=>e.required')
        p.locator(photo+' [name=active]').uncheck()
        for key in ('title','attribution','file'):badge(p,photo,key,'İsteğe bağlı')
        p.context.close()
        p=open_page(b,P+'/admin/retention-ui',errors);p.locator('button.fh-btn').first.wait_for();check(p,'#preview',2);p.context.close()
        p=open_page(b,P+'/me/support-ui',errors);p.locator('#workspace').wait_for(state='visible');p.locator('#new').click();check(p,'#editor',4)
        assert 'btn-add' in p.locator('#new').get_attribute('class') and p.locator('#new').inner_text().strip()=='Yeni talep';p.context.close()
        p=open_page(b,P+'/admin/support-ui',errors);p.locator('#workspace').wait_for(state='visible');check(p,'.toolbar',3)
        p.get_by_role('button',name='Ayrıntı').click();scope='#detail';badge(p,scope,'message','Zorunlu')
        p.locator(scope+' [name=action]').select_option('route');badge(p,scope,'message','İsteğe bağlı');badge(p,scope,'category','Zorunlu');badge(p,scope,'priority','Zorunlu');badge(p,scope,'unitId','İsteğe bağlı')
        p.locator(scope+' [name=action]').select_option('start');badge(p,scope,'category','Bu işlemde kullanılmaz');badge(p,scope,'message','İsteğe bağlı')
        p.context.close()
        p=open_page(b,P+'/admin/feedback-ui',errors);p.locator('#workspace').wait_for(state='visible');check(p,'.toolbar',3);p.context.close()
        p=open_page(b,P+'/me/feedback-ui',errors);p.locator('#workspace').wait_for(state='visible');p.locator('#new').click();p.locator('#editor form').wait_for();check(p,'#editor',4);p.context.close()
        p=open_page(b,P+'/admin/feedback-ui',errors);p.locator('#workspace').wait_for(state='visible');p.locator('#surveyTab').click();p.locator('#new').click();p.locator('#editor form').wait_for();check(p,'#editor',4);p.context.close()
        p=open_page(b,P+'/admin/development-ui',errors);p.locator('#new').wait_for(state='visible');p.locator('#new').click();p.locator('#editor form').wait_for();check(p,'#editor',9)
        p.locator('#editor [name=status]').select_option('planned');badge(p,'#editor','completed','Bu işlemde kullanılmaz');badge(p,'#editor','minutes','Bu işlemde kullanılmaz');badge(p,'#editor','evidence','İsteğe bağlı')
        p.locator('#editor [name=status]').select_option('completed');badge(p,'#editor','completed','Zorunlu');badge(p,'#editor','minutes','Zorunlu');badge(p,'#editor','evidence','Zorunlu')
        p.locator('#editor [name=status]').select_option('cancelled');badge(p,'#editor','evidence','İsteğe bağlı');badge(p,'#editor','certificate_ref','Bu işlemde kullanılmaz')
        assert 'btn-add' in p.locator('#new').get_attribute('class');p.locator('#skill').click();p.locator('#new').click();check(p,'#editor',5);p.context.close()
        p=open_page(b,P+'/me/leave-ui',errors);p.locator('#requestForm').wait_for();check(p,'#requestForm',3);p.context.close()
        errors[:]=[e for e in errors if 'status of 404' not in e]
        assert not errors,errors;b.close()
    print('PASS: içerik, şehir, saklama, destek ve geri bildirim formlarında tüm etiketli alanlarda "?" yardımı var')
main()
