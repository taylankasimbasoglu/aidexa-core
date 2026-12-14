"""EXA-58: isolated dynamic management forms using the actual HTML/JS/help/UI kit.
Synthetic API only. Actual management and UI Kit styles and searchable select included.
No live service, real user, SSO, database or visual acceptance.
Run: python tests/test_management_dynamic_contract_browser.py
"""
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

STATIC = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
MOCK = r"""() => {
  window.writes = [];
  const people = [{subject:'p1',first_name:'Test',last_name:'Personel',account_type:'staff',active:true,
    registry_no:'P3407001',unit_id:'u1',unit:'Test birim',version:3,titles:[]}];
  const units = [{id:'u1',code:'3407',name:'Test konum',active:true,unit_type_id:'t1',version:2}];
  const types = [{id:'t1',code:'TEMSILCILIK',name:'Temsilcilik',default_manager_title:'Yönetici',
    active:true,sort_order:10,version:2,unit_count:1}];
  const requests = [{id:'r1',subject:'p1',first_name:'Test',last_name:'Personel',
    starts:'2027-01-01',ends:'2027-01-02',requested:2,status:'pending',version:4}];
  window.fetch = async (url,opt={}) => {
    const path = url.replace('/panel/people-v1',''), method=opt.method||'GET';
    let data;
    if(method!=='GET'){
      writes.push({path,method,body:JSON.parse(opt.body),csrf:opt.headers['X-CSRF-Token']});
      data={ok:true};
    } else if(path==='/admin/context') data={csrf:'synthetic-csrf'};
    else if(path==='/admin/people') data={items:people};
    else if(path==='/admin/units') data={items:units};
    else if(path==='/admin/cities') data={cities:[{code:'antalya',name:'Antalya'}]};
    else if(path==='/admin/people/p1/family') data={items:[]};
    else if(path==='/admin/unit-types') data={items:types};
    else if(path==='/admin/titles'||path==='/admin/titles?all=1') data={groups:[],items:[]};
    else if(path==='/admin/directory-users') data={items:[{id:'p2',username:'test',firstName:'Yeni',lastName:'Personel'}]};
    else if(path.startsWith('/admin/registry-no/suggest?')) data={suggestion:'P3407002'};
    else if(path==='/admin/leave/p1') data={version:7,leave:{carry:4,earned:14,used:2,pending:0,as_of:'2026-12-10',reference:'TEST-1'}};
    else if(path==='/admin/leave-requests') data={items:requests};
    else if(path==='/admin/life-news'||path==='/admin/recognition') data={items:[]};
    else throw Error('Unexpected synthetic GET: '+path);
    return {ok:true,status:200,json:async()=>structuredClone(data)};
  };
}"""


def open_page(browser):
    page=browser.new_page(viewport={'width':1280,'height':900})
    page.set_default_timeout(5000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.route('**/*',lambda r:r.abort())
    html=(STATIC/'management.html').read_text(encoding='utf-8')
    html=re.sub(r'<script\b[^>]*>.*?</script>|<link\b[^>]*>', '',html,flags=re.S|re.I)
    page.set_content(html)
    page.evaluate(MOCK)
    for name in ('management.css','ui-kit.css'):
        page.add_style_tag(content=(STATIC/name).read_text(encoding='utf-8'))
    for name in ('field-help-texts.js','ui-kit.js','management.js','searchable-select.js'):
        page.add_script_tag(content=(STATIC/name).read_text(encoding='utf-8'))
    return page,errors


def field(p, form, name):
    x=p.locator('form[data-help-form="'+form+'"] [name="'+name+'"]')
    expect(x).to_have_count(1)
    return x


def help_text(p, form, name, fragment):
    x=field(p,form,name)
    btn=x.locator('xpath=ancestor::label').locator('.fh-btn')
    expect(btn).to_have_count(1)
    pop_id=btn.get_attribute('aria-controls')
    expect(p.locator('#'+pop_id+' .fh-what')).to_contain_text(fragment)


def tab(p, key):
    p.locator('#tabs [data-page="'+key+'"]').click()


def text_limit(p,form,name,limit):
    x=field(p,form,name)
    expect(x).to_have_attribute('maxlength',str(limit))
    assert x.evaluate('e=>e.required')
    x.fill('')
    x.press_sequentially('a'*(limit+1))
    assert len(x.input_value())==limit


def numeric(p,form,name,minimum,maximum):
    x=field(p,form,name)
    expect(x).to_have_attribute('min',minimum)
    expect(x).to_have_attribute('max',maximum)
    expect(x).to_have_attribute('step','0.01')
    for value,valid in ((minimum,True),(maximum,True),('100000',False),('1.001',False),('-1',False)):
        x.fill(value)
        assert x.evaluate('e=>e.validity.valid')==valid,(form,name,value)


def run(browser):
    p,errors=open_page(browser)
    for name in ('first','last'):
        text_limit(p,'person',name,100)
        help_text(p,'person',name,'100 karakter')
    help_text(p,'person','titles','en fazla 5 unvan')
    help_text(p,'person','start','01.01.1900')
    start=field(p,'person','start')
    expect(start).to_have_attribute('min','1900-01-01')
    start.fill('1899-12-31');assert start.evaluate('e=>e.validity.rangeUnderflow')
    start.fill('9999-12-31');assert start.evaluate('e=>e.validity.rangeOverflow')
    start.fill('')
    p.locator('form[data-help-form=person] [name=directoryUser]').select_option('p2')
    expect(field(p,'person','first')).to_have_value('Yeni')
    expect(field(p,'person','last')).to_have_value('Personel')
    print('PASS person text limits, help and directory autofill')
    registry=field(p,'person','registry')
    registry.fill('P3407002')
    kind=field(p,'person','type')
    kind.select_option('review')
    for name in ('registry','titles','start'):
        x=field(p,'person',name)
        expect(x).to_be_disabled()
        expect(x).to_be_hidden()
    assert not registry.evaluate('e=>e.required')
    expect(field(p,'person','titles').locator('xpath=ancestor::label')).to_be_hidden()
    kind.select_option('staff')
    expect(field(p,'person','titles').locator('xpath=ancestor::label')).to_be_visible()
    expect(registry).to_have_value('P3407002')
    assert registry.evaluate('e=>e.required')
    kind.select_option('review')
    p.locator('form[data-help-form=person] button[type=submit]').click()
    expect(p.locator('#notice')).to_contain_text('Kayıt sunucuda güncellendi')
    assert p.evaluate('writes.at(-1)')=={'path':'/admin/people/p2','method':'PUT','body':{'registryNo':None,'first':'Yeni','last':'Personel','title':'','titleIds':[],'unitId':None,'start':None,'type':'review','active':True,'hazardClass':None,'vehicleUse':None,'version':None},'csrf':'synthetic-csrf'}
    expect(field(p,'person','first')).to_have_value('')
    p.get_by_role('button',name='Düzenle',exact=True).click()
    expect(field(p,'person','type')).to_be_disabled()
    expect(field(p,'person','hazard')).to_have_count(1)
    expect(field(p,'person','vehicle')).to_have_count(1)
    expect(field(p,'family-hr','fname')).to_have_count(1)
    p.evaluate('writes.length=0')
    print('PASS review account payload and immutable existing account type')

    tab(p,'units')
    text_limit(p,'unit','code',40)
    text_limit(p,'unit','name',200)
    help_text(p,'unit','code','40 karakter')
    help_text(p,'unit','name','200 karakter')
    expect(field(p,'unit','managerTitle')).to_have_attribute('maxlength','100')
    expect(field(p,'unit','city').locator('option[value=antalya]')).to_have_count(1)
    expect(field(p,'unit','hazard')).to_have_count(1)
    print('PASS unit limits, city/hazard fields and help')

    tab(p,'types')
    text_limit(p,'unit-type','name',100)
    text_limit(p,'unit-type','title',100)
    help_text(p,'unit-type','name','100 karakter')
    help_text(p,'unit-type','title','100 karakter')
    expect(field(p,'unit-type','code')).to_have_attribute('pattern','[A-Z0-9_]+')
    print('PASS unit-type limits and help')

    tab(p,'balances')
    p.get_by_role('button',name='Bakiyeyi düzenle').click()
    for name in ('carry','earned','used','pending'):
        numeric(p,'balance',name,'0','99999')
        help_text(p,'balance',name,'99999')
    as_of=field(p,'balance','asOf')
    as_of.fill('9999-12-31');assert as_of.evaluate('e=>e.validity.rangeOverflow')
    as_of.fill('2026-12-10')
    text_limit(p,'balance','reference',200)
    help_text(p,'balance','reference','200 karakter')
    assert p.evaluate('writes.length')==0
    print('PASS balance bounds, precision and help; no writes')

    tab(p,'requests')
    p.get_by_role('button',name='Ayrıntı').click()
    charged=field(p,'leave-decision','charged')
    numeric(p,'leave-decision','charged','0.01','99999')
    help_text(p,'leave-decision','charged','Yalnızca onay işleminde zorunludur')
    badge=p.locator('#'+charged.locator('..').locator('.fh-btn').get_attribute('aria-controls')+' .fh-req')
    expect(badge).to_have_text('Zorunlu')
    action=field(p,'leave-decision','action')
    action.select_option('reject')
    expect(charged).to_be_disabled()
    assert not charged.evaluate('e=>e.required')
    expect(badge).to_have_text('Bu işlemde kullanılmaz')
    action.select_option('approve')
    expect(charged).to_be_enabled()
    assert charged.evaluate('e=>e.required')
    expect(badge).to_have_text('Zorunlu')
    charged.fill('2.25')
    p.locator('form[data-help-form=leave-decision] button[type=submit]').click()
    expect(p.locator('#notice')).to_contain_text('Kayıt sunucuda güncellendi')
    assert p.evaluate('writes')==[{'path':'/admin/leave-requests/p1/r1','method':'PATCH',
      'body':{'version':4,'action':'approve','charged':'2.25'},'csrf':'synthetic-csrf'}]
    expect(p.locator('form[data-help-form=leave-decision]')).to_have_count(0)
    p.get_by_role('button',name='Ayrıntı').click()
    field(p,'leave-decision','action').select_option('reject')
    p.locator('form[data-help-form=leave-decision] button[type=submit]').click()
    expect(p.locator('form[data-help-form=leave-decision]')).to_have_count(0)
    expect(p.locator('#notice')).to_contain_text('Kayıt sunucuda güncellendi')
    assert p.evaluate('writes.at(-1)')=={'path':'/admin/leave-requests/p1/r1','method':'PATCH',
      'body':{'version':4,'action':'reject'},'csrf':'synthetic-csrf'}
    print('PASS conditional charged state, approve/reject payload, CSRF and version')
    assert not errors,errors
    p.close()


if __name__=='__main__':
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
        try: run(b)
        finally: b.close()
