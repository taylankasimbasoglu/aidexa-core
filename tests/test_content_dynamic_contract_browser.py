"""EXA-58: full content editor scripts/styles with synthetic API (no live writes)."""
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

STATIC = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
MOCK = r"""() => {
  window.writes=[];
  if(!crypto.randomUUID) crypto.randomUUID=()=>'00000000-0000-4000-8000-000000000001';
  window.fetch=async(url,opt={})=>{
    let path=url.replace('/panel/people-v1',''),method=opt.method||'GET';
    if(method!=='GET') writes.push({path,method,csrf:opt.headers['X-CSRF-Token'],body:JSON.parse(opt.body)});
    let data=path==='/admin/context'?{csrf:'synthetic-csrf'}:{items:[]};
    return {ok:true,status:200,json:async()=>structuredClone(data)};
  };
}"""


def run(browser, width):
    p=browser.new_page(viewport={'width':width,'height':900})
    p.set_default_timeout(5000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.route('**/*',lambda r:r.abort())
    html=(STATIC/'content.html').read_text(encoding='utf-8')
    p.set_content(re.sub(r'<script\b[^>]*>.*?</script>|<link\b[^>]*>','',html,flags=re.S|re.I))
    p.evaluate(MOCK)
    for name in ('management.css','ui-kit.css'):
        p.add_style_tag(content=(STATIC/name).read_text(encoding='utf-8'))
    for name in ('field-help-texts.js','ui-kit.js','content.js','searchable-select.js'):
        p.add_script_tag(content=(STATIC/name).read_text(encoding='utf-8'))

    def new(tab,kind):
        p.get_by_role('button',name=tab,exact=True).click()
        p.get_by_role('button',name='Yeni kayıt',exact=True).click()
        f=p.locator('form[data-help-form="content-'+kind+'"]')
        expect(f).to_have_count(1)
        return f

    def field(f,key):
        return f.locator('[name="'+key+'"]')

    def verify(f,spec):
        for key,(required,limit) in spec.items():
            x=field(f,key)
            assert x.evaluate('e=>e.required')==required,key
            if limit is not None: expect(x).to_have_attribute('maxlength',str(limit))
            btn=x.locator('xpath=ancestor::label').locator('.fh-btn')
            expect(btn).to_have_count(1)
            pop=p.locator('#'+btn.get_attribute('aria-controls'))
            expect(pop.locator('.fh-what')).not_to_be_empty()
            expect(pop.locator('.fh-req')).to_have_text('Zorunlu' if required else 'İsteğe bağlı')

    f=new('Dernek haberleri','news')
    verify(f,{'title':(True,180),'body':(True,600),'date':(True,None),'url':(True,1000),'image':(False,1000)})
    field(f,'date').fill('2100-01-01')
    assert field(f,'date').evaluate('e=>e.validity.rangeOverflow')
    print('PASS',width,'news field help, limits and future date',flush=True)

    f=new('Bugünün mesajı','daily')
    verify(f,{'category':(True,None),'text':(True,1200),'source':(True,200),'url':(False,1000),'date':(False,None),'reviewed':(False,None)})
    print('PASS',width,'daily field help and limits',flush=True)

    f=new('Yardım bedelleri','price')
    verify(f,{'title':(True,180),'region':(True,100),'unit':(True,100),'kind':(True,None),'amount':(True,None),'currency':(True,None),'url':(True,1000)})
    amount=field(f,'amount')
    expect(amount).to_have_attribute('min','0.01')
    expect(amount).to_have_attribute('max','1000000000')
    expect(amount).to_have_attribute('step','0.01')
    for value,valid in (('',False),('0',False),('0.01',True),('1.001',False),('1000000000',True),('1000000000.01',False)):
        amount.fill(value)
        assert amount.evaluate('e=>e.validity.valid')==valid,value
    for key,value in {'title':'Test proje','region':'Test bölge','unit':'Adet','url':'https://denizfeneri.org.tr/test'}.items():
        field(f,key).fill(value)
    amount.fill('42.25')
    badge=p.locator('#'+amount.locator('xpath=ancestor::label').locator('.fh-btn').get_attribute('aria-controls')+' .fh-req')
    field(f,'kind').select_option('free')
    expect(amount).to_be_disabled()
    expect(badge).to_have_text('Bu işlemde kullanılmaz')
    field(f,'kind').select_option('listed')
    expect(amount).to_be_enabled()
    expect(amount).to_have_value('42.25')
    expect(badge).to_have_text('Zorunlu')
    f.locator('button[type=submit]').click()
    expect(p.locator('#notice')).to_have_text('Kayıt güncellendi.')
    expect(f).to_have_count(0)
    first=p.evaluate('writes.at(-1)')
    assert first['method']=='PUT' and first['csrf']=='synthetic-csrf'
    assert first['body']['payload']['kind']=='listed' and first['body']['payload']['amount']=='42.25'
    f=new('Yardım bedelleri','price')
    for key,value in {'title':'Test proje','region':'Test bölge','unit':'Adet','url':'https://denizfeneri.org.tr/test'}.items():
        field(f,key).fill(value)
    field(f,'amount').fill('11.25')
    field(f,'kind').select_option('free')
    f.locator('button[type=submit]').click()
    expect(f).to_have_count(0)
    last=p.evaluate('writes.at(-1)')
    assert last['body']['payload']['kind']=='free' and last['body']['payload']['amount'] is None
    assert p.evaluate('writes.length')==2
    print('PASS',width,'price conditional help, bounds and listed/free payload',flush=True)
    assert not errors,errors
    p.close()


if __name__=='__main__':
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
        try:
            for width in (1280,390): run(b,width)
        finally: b.close()
