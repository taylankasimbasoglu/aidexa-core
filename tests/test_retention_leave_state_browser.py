"""DS-01 isolated UI behavior. Original HTML/primary JS, mocked fetch only.
No real server, personal data, CSS/JS shared-helper integration or database.
Run directly: python tests/test_retention_leave_state_browser.py
"""
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

STATIC = Path(__file__).resolve().parents[1] / 'aidexa_people/static'

MOCK = r'''(kind) => {
    window.calls=[];
    window.mode='ok';
    window.policy={enabled:true,readDays:90,unreadDays:180};
    window.person={status:'linked',profile:{type:'staff'},revision:1,
      leave:{carry:4,earned:20,used:8,reserved:0,workflowPending:2,available:16,asOf:'2026-12-10'}};
    window.items=[{id:'synthetic-1',starts:'2027-01-05',ends:'2027-01-06',requested:2,status:'pending',version:1}];
    window.fetch=async (url,opt={})=>{
      const path=url.replace('/panel/people-v1',''), method=opt.method||'GET';
      const body=opt.body?JSON.parse(opt.body):null;
      calls.push({path,method,body,csrf:opt.headers?.['X-CSRF-Token']||null});
      const reply=(data,status=200)=>({ok:status<400,status,json:async()=>structuredClone(data)});
      if(path.endsWith('/context'))return mode==='context-denied'?reply({error:'Erişim reddedildi'},403):reply({csrf:'synthetic-csrf'});
      if(path==='/admin/retention')return reply(policy);
      if(path==='/admin/retention-preview'&&method==='POST'){
        if(opt.headers['X-CSRF-Token']!=='synthetic-csrf')throw Error('CSRF absent');
        if(mode==='preview-error')return reply({error:'Önizleme başarısız'},500);
        return reply({eligibleInBatch:7,batch:500});
      }
      if(path==='/me')return mode==='revoked'?reply({error:'Erişim reddedildi'},403):reply(person);
      if(path==='/me/leave-requests'&&method==='GET')return reply({items});
      if(path==='/me/leave-requests/synthetic-1'&&method==='PATCH'){
        if(mode==='conflict')return reply({error:'Kayıt güncellendi; yeniden deneyin'},409);
      }
      throw Error('Unexpected synthetic request: '+method+' '+path);
    };
}'''


def page_for(browser, name, setup=None):
    page=browser.new_page(viewport={'width':1280,'height':900})
    page.route('**/*',lambda route:route.abort())
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    html=(STATIC/(name+'.html')).read_text(encoding='utf-8')
    html=re.sub(r'<script\b[^>]*>.*?</script>|<link\b[^>]*>', '', html, flags=re.S|re.I)
    page.set_content(html)
    page.evaluate(MOCK,name)
    if setup: page.evaluate(setup)
    page.add_script_tag(content=(STATIC/(name+'.js')).read_text(encoding='utf-8'))
    return page,errors


def clean(page,errors):
    assert not errors, errors
    page.close()


def run(browser):
    p,e=page_for(browser,'retention')
    expect(p.locator('#submit')).to_be_enabled()
    expect(p.locator('#read')).to_have_value('90')
    expect(p.locator('#unread')).to_have_value('180')
    p.locator('#read').fill('30')
    p.locator('#submit').click()
    assert not p.locator('#read').evaluate('x=>x.validity.valid')
    assert p.evaluate('calls.filter(c=>c.method!=="GET").length')==0
    print('PASS retention native range and no request')
    p.locator('#read').fill('90')
    p.locator('#submit').click()
    expect(p.locator('#result')).to_contain_text('7 uygun kayıt (sınır 500). Veri silinmedi.')
    assert p.evaluate('calls.filter(c=>c.method!=="GET")')==[{'path':'/admin/retention-preview','method':'POST','body':{'readDays':90,'unreadDays':180},'csrf':'synthetic-csrf'}]
    print('PASS retention preview contract and CSRF')
    p.evaluate("()=>window.mode='preview-error'")
    p.locator('#submit').click()
    expect(p.locator('#result')).to_have_text('Önizleme başarısız')
    expect(p.locator('#submit')).to_be_enabled()
    p.evaluate("()=>window.mode='ok'")
    p.locator('#submit').click()
    expect(p.locator('#result')).to_contain_text('Veri silinmedi.')
    assert p.evaluate('calls.every(c=>c.method==="GET"||c.path==="/admin/retention-preview")')
    print('PASS retention error and retry')
    clean(p,e)
    p,e=page_for(browser,'retention',"()=>window.mode='context-denied'")
    expect(p.locator('#status')).to_have_text('Erişim reddedildi')
    expect(p.locator('#submit')).to_be_disabled()
    assert p.evaluate('calls.length')==1
    print('PASS retention initial authorization denial')
    clean(p,e)
    p,e=page_for(browser,'retention',"()=>window.policy={enabled:false}")
    expect(p.locator('#status')).to_have_text('Otomatik imha kapalı')
    expect(p.locator('#submit')).to_be_enabled()
    expect(p.locator('#read')).to_have_value('')
    print('PASS retention disabled policy allows preview only')
    clean(p,e)
    p,e=page_for(browser,'self-leave',"()=>window.person.leave=null")
    expect(p.locator('#notice')).to_contain_text('Henüz doğrulanmış izin bakiyesi')
    expect(p.locator('#send')).to_be_disabled()
    print('PASS leave missing verified balance')
    clean(p,e)
    p,e=page_for(browser,'self-leave',"()=>window.person.profile.type='external'")
    expect(p.locator('#notice')).to_have_text('Aktif personel kaydı gerekli.')
    expect(p.locator('#send')).to_be_disabled()
    assert p.evaluate('!calls.some(c=>c.path==="/me/leave-requests")')
    print('PASS leave nonstaff rejection')
    clean(p,e)
    p,e=page_for(browser,'self-leave')
    expect(p.locator('#send')).to_be_enabled()
    expect(p.locator('#records')).to_contain_text('2027-01-05')
    p.evaluate("()=>window.mode='revoked'")
    p.locator('#refresh').click()
    expect(p.locator('#notice')).to_have_text('Erişim reddedildi')
    expect(p.locator('#send')).to_be_disabled()
    expect(p.locator('#records')).not_to_contain_text('2027-01-05')
    expect(p.locator('#metrics strong').last).to_have_text('—')
    print('PASS leave access loss clears previous data')
    clean(p,e)
    p,e=page_for(browser,'self-leave')
    expect(p.locator('#send')).to_be_enabled()
    p.evaluate("()=>window.mode='conflict'")
    p.get_by_role('button',name='İptal et').click()
    expect(p.locator('#notice')).to_have_text('Kayıt güncellendi; yeniden deneyin')
    expect(p.locator('#records')).to_contain_text('Onay bekliyor')
    expect(p.locator('#send')).to_be_enabled()
    assert p.evaluate('calls.filter(c=>c.method==="PATCH")')==[{'path':'/me/leave-requests/synthetic-1','method':'PATCH','body':{'version':1,'action':'cancel'},'csrf':'synthetic-csrf'}]
    print('PASS leave conflict recovery and version/CSRF')
    clean(p,e)


if __name__=='__main__':
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
        try:
            run(b)
        finally:
            b.close()
