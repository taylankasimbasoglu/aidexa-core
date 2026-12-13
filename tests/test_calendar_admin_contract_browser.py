"""EXA-58 calendar admin form rules and help; actual scripts, synthetic API."""
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

STATIC=Path(__file__).resolve().parents[1]/'aidexa_people/static'
MOCK=r"""() => {
  window.writes=[];
  if(!crypto.randomUUID)crypto.randomUUID=()=>'00000000-0000-4000-8000-000000000001';
  window.fetch=async(url,opt={})=>{
    const path=url.replace('/panel/people-v1',''),method=opt.method||'GET';
    let data={items:[]};
    if(method!=='GET'){
      writes.push({path,method,body:JSON.parse(opt.body),csrf:opt.headers['X-CSRF-Token']});
      data=path==='/admin/calendar-audience-count'?{total:1}:{ok:true};
    }else if(path==='/admin/context')data={csrf:'synthetic-csrf'};
    else if(path==='/admin/people')data={items:[{subject:'p1',first_name:'Test',last_name:'Personel',active:true,account_type:'staff'}]};
    else if(path==='/admin/units')data={items:[{id:'00000000-0000-4000-8000-000000000002',name:'Test Birim',active:true}]};
    return {ok:true,status:200,json:async()=>structuredClone(data)};
  };
}"""


def run(browser,width):
    p=browser.new_page(viewport={'width':width,'height':900})
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.route('**/*',lambda r:r.abort())
    html=(STATIC/'calendar.html').read_text(encoding='utf-8')
    p.set_content(re.sub(r'<script\b[^>]*>.*?</script>|<link\b[^>]*>','',html,flags=re.S|re.I))
    p.evaluate(MOCK)
    for name in ('management.css','ui-kit.css'):
        p.add_style_tag(content=(STATIC/name).read_text(encoding='utf-8'))
    for name in ('field-help-texts.js','ui-kit.js','calendar.js','searchable-select.js'):
        p.add_script_tag(content=(STATIC/name).read_text(encoding='utf-8'))
    f=p.locator('form[data-help-form=calendar-entry]')
    expect(f).to_have_count(1)
    def x(key):return f.locator('[name="'+key+'"]')
    for key in ('multiPersonSearch','multiUnitSearch','starts','ends','include_descendants'):
        btn=x(key).locator('xpath=ancestor::label').locator('.fh-btn')
        expect(btn).to_have_count(1)
        expect(p.locator('#'+btn.get_attribute('aria-controls')+' .fh-what')).not_to_be_empty()
    print('PASS',width,'calendar field help',flush=True)
    for key in ('starts','ends'):
        expect(x(key)).to_have_attribute('min','2000-01-01')
        expect(x(key)).to_have_attribute('max','2100-12-31')
    x('kind').select_option('event')
    x('title').fill('Sentetik etkinlik')
    x('source').fill('Test kaynağı')
    x('starts').fill('2027-01-01')
    x('ends').fill('2027-02-02')
    preview=f.get_by_role('button',name='Toplam benzersiz personeli hesapla')
    save=f.locator('button[type=submit]')
    preview.click()
    expect(f.get_by_text('Geçersiz tarih aralığı:',exact=False)).to_be_visible()
    save.click()
    expect(p.locator('#notice')).to_contain_text('Geçersiz tarih aralığı')
    assert p.evaluate('writes.length')==0
    x('ends').fill('2027-02-01')
    x('half_day').check();preview.click()
    expect(f.get_by_text('Geçersiz tarih aralığı:',exact=False)).to_be_visible()
    x('half_day').uncheck()
    unit=f.locator('fieldset').get_by_label('Test Birim',exact=True)
    x('include_descendants').check();preview.click()
    expect(f.get_by_text('Alt birim seçimi için',exact=False)).to_be_visible()
    unit.check()
    x('audience_subject').select_option('p1')
    preview.click()
    expect(f.get_by_text('Tekil ve çoklu hedef birlikte kullanılamaz.',exact=True)).to_be_visible()
    x('audience_subject').select_option('')
    x('kind').select_option('religious_holiday');preview.click()
    expect(f.get_by_text('Bayramlar genel kapsamlıdır;',exact=False)).to_be_visible()
    assert p.evaluate('writes.length')==0
    x('kind').select_option('event')
    x('multiUnitSearch').fill('bulunmaz')
    expect(unit).to_have_count(0)
    x('multiUnitSearch').fill('Test')
    expect(unit).to_be_checked()
    preview.click()
    expect(f.get_by_text('Hesaplama anındaki benzersiz aktif personel: 1')).to_be_visible()
    save.click()
    expect(p.locator('#notice')).to_have_text('Takvim kaydı güncellendi.')
    writes=p.evaluate('writes')
    assert len(writes)==2 and writes[0]['body']==writes[1]['body']
    assert writes[0]['method']=='POST' and writes[1]['method']=='PUT'
    assert all(w['csrf']=='synthetic-csrf' for w in writes)
    assert writes[0]['body']['audience_units']==['00000000-0000-4000-8000-000000000002']
    assert writes[0]['body']['include_descendants'] is True
    assert writes[0]['body']['version'] is None
    print('PASS',width,'calendar date, audience, preview/save contract and retained selection',flush=True)
    assert not errors,errors
    p.close()


if __name__=='__main__':
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
        try:
            for width in (1280,390):run(b,width)
        finally:b.close()
