"""A-28 Benim Sayfam (V8) formlari: kisisel ayarlar, ozel gunler ve yasam haberi formlarinda "?" yardimi; V8 duzeni ve dugmeleri degismez (dugme standardi kapali)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];static=root/'aidexa_people/static'
def main():
    html=(static/'live-home.html').read_text();js=(static/'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';",(static/'live-sync.js').read_text().replace('export function','function'))
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_content(html);p.evaluate('''()=>{window.testData={status:'linked',profile:{type:'staff',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:1,orgRevision:0,prefs:{},family:[{id:'a',name:'Ayşe',kind:'Çocuk',kindCode:'child',month:12,day:10,nextDate:'2026-12-10',remainingDays:3}],leave:null,tenure:null,celebrations:[],social:{dates:[],news:[],recognition:[],notifications:[],unread:0}};window.fetch=async()=>({ok:true,json:async()=>structuredClone(testData)})}''')
        p.add_script_tag(content=js);p.add_script_tag(content=(static/'field-help-texts.js').read_text());p.add_script_tag(content=(static/'ui-kit.js').read_text())
        p.locator('#greeting').wait_for()
        for opener,form,n in (('settings','home-settings',20),('family','home-family',4)):
            p.evaluate("o=>document.querySelector('[data-open='+o+']').click()",opener)
            p.locator('#drawer[open] form[data-help-form=%s]'%form).wait_for(timeout=5000)
            labels=p.locator('#drawer form[data-help-form=%s] label'%form).count();helps=p.locator('#drawer form[data-help-form=%s] button.fh-btn'%form).count()
            assert labels==helps and helps>=min(n,4),(form,labels,helps)
            if form=='home-family':
                month=p.get_by_label('Ay',exact=True);day=p.get_by_label('Gün',exact=True)
                month.fill('4');day.fill('31');assert day.get_attribute('max')=='30' and day.evaluate('e=>e.validity.rangeOverflow')
                month.fill('2');day.fill('29');assert day.get_attribute('max')=='29' and day.evaluate('e=>e.validity.valid')
                day.fill('30');assert day.evaluate('e=>e.validity.rangeOverflow')
                month.fill('1');day.fill('31');assert day.get_attribute('max')=='31' and day.evaluate('e=>e.validity.valid')
                p.locator('#drawer .rowitem button',has_text='Düzenle').click();assert month.input_value()=='12' and day.input_value()=='10' and day.get_attribute('max')=='31'
            first=p.locator('#drawer form[data-help-form=%s] button.fh-btn'%form).first;first.click()
            pop=p.locator('#'+first.get_attribute('aria-controls'));assert pop.is_visible() and pop.evaluate("e=>e.closest('dialog')!==null")
            p.keyboard.press('Escape');assert pop.is_hidden() and p.evaluate("document.querySelector('#drawer').open")
            p.evaluate("document.querySelector('#drawer').close()")
        # V8 dugmeleri degismez
        assert p.locator('button.ui-btn').count()==0
        assert not errors,errors;b.close()
    print('PASS: Benim Sayfam formlarında alan yardımı (dialog içinde), V8 düğmeleri değişmedi')
main()
