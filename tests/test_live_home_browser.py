"""Browser test with synthetic fetch only; not actual HTTP/Keycloak/Postgres."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];static=root/'aidexa_people/static'
def a16_toggle(p):
    # A-16: daraltma dugmesi menunun ustunde, ilk baslik ("CALISMA ALANIM") satirinda ve saga hizali; ikon daralinca degisir.
    box=lambda sel:p.locator(sel).bounding_box()
    cap,tog,nav,first=box('.navHead .navCaption'),box('#sideToggle'),box('#mainNav'),box('#mainNav nav .navItem.active')
    assert p.locator('.navHead #sideToggle').count()==1 and p.locator('.navHead .navCaption').inner_text()=='ÇALIŞMA ALANIM'
    assert tog['y']<cap['y']+cap['height'] and tog['y']+tog['height']>cap['y'],(tog,cap)
    assert tog['x']>=cap['x']+cap['width']-1 and tog['x']+tog['width']<=nav['x']+nav['width'] and tog['y']+tog['height']<=first['y'],(tog,cap,nav)
    fold=p.inner_html('#sideToggle');assert 'M8 9l-3 3 3 3' in fold and p.get_attribute('#sideToggle','aria-label')=='Menüyü daralt' and p.get_attribute('#sideToggle','aria-expanded')=='true'
    p.click('#sideToggle');assert 'navCollapsed' in p.get_attribute('#layout','class')
    unfold=p.inner_html('#sideToggle');assert unfold!=fold and 'M4 9l3 3-3 3' in unfold and p.get_attribute('#sideToggle','aria-label')=='Menüyü genişlet' and p.get_attribute('#sideToggle','aria-expanded')=='false'
    tog,nav,first=box('#sideToggle'),box('#mainNav'),box('#mainNav nav .navItem.active')
    assert p.locator('#sideToggle').is_visible() and nav['x']<=tog['x'] and tog['x']+tog['width']<=nav['x']+nav['width'] and tog['y']+tog['height']<=first['y'],(tog,nav,first)
    p.click('#sideToggle');assert 'navCollapsed' not in p.get_attribute('#layout','class') and p.inner_html('#sideToggle')==fold
def a20_menu_bottom(p):
    # A-20: V8 menusunde Ayarlar altta (profil blogunun ustunde); ust ogeler Benim Sayfam, Calisma Sayfam, Bildirimler.
    box=lambda sel:p.locator(sel).bounding_box()
    assert p.eval_on_selector_all('#mainNav nav .navItem','bs=>bs.map(b=>b.getAttribute("aria-label"))')==['Benim Sayfam','Görevler','Çalışma Sayfam','Bildirimler','Yenilikler']
    assert p.eval_on_selector_all('#mainNav .navBottom .navItem','bs=>bs.map(b=>b.getAttribute("aria-label"))')==['Ayarlar'] and p.locator('#mainNav nav [data-open=settings]').count()==0
    last,st,foot=box('#mainNav nav .navItem:last-child'),box('#mainNav .navBottom [data-open=settings]'),box('#mainNav .navFoot')
    assert st['y']>last['y']+last['height'] and st['y']+st['height']<=foot['y'],(last,st,foot)
def main():
    html=(static/'live-home.html').read_text(); js=(static/'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';",(static/'live-sync.js').read_text().replace('export function','function'))
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); p=b.new_page(viewport={'width':1440,'height':900}); errors=[]; p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_content(html);p.evaluate('''()=>{window.testData={status:'linked',profile:{type:'staff',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:1,orgRevision:0,prefs:{},family:[{id:'a',name:'<script>test</script>',kind:'Çocuğumun doğum günü',kindCode:'child',event:'birth',month:12,day:10,nextDate:'2026-12-10',remainingDays:0}],leave:{available:12,carry:4,earned:20,used:8,reserved:4,workflowPending:1},tenure:{years:6,values:[6,0,0,12,0],remainingDays:0,badges:[{years:5,label:'Kurumsal Birikim',earned:true,date:'2025-12-10'},{years:10,label:'Kurumsal Kıdem',earned:false,date:'2030-12-10'}]},celebrations:[{id:'service',age:0,text:'Test kutlama'}]};window.fetch=async()=>window.fail?{ok:false,status:403}:{ok:true,json:async()=>structuredClone(testData)}}''');p.add_script_tag(content=js);p.locator('#specialDialog[open]').wait_for();assert 'Test kutlama' in p.locator('#specialMessages').inner_text();p.locator('#celebrationContinue').click();assert 'Sentetik Test' in p.locator('#greeting').inner_text();assert p.locator('#leaveBalance').inner_text()=='12';assert p.locator('#familyRows script').count()==0;assert '<script>test</script>' in p.locator('#familyRows').inner_text();p.evaluate('testData.profile.first="Güncel";testData.revision=2;testData.leave=null');p.wait_for_function("document.querySelector('#greeting').textContent.includes('Güncel')",timeout=7000);assert p.locator('#leaveBalance').inner_text()=='—';p.screenshot(path=str(root/'live-home-test.png'));p.evaluate('window.fail=true');p.wait_for_function("document.querySelector('#liveStatus').textContent.includes('yetkisi')",timeout=7000);assert p.locator('#familyRows').inner_text()=='';assert p.locator('#greeting').inner_text()=='Benim Sayfam';a16_toggle(p);a20_menu_bottom(p);assert not errors,errors;b.close();print('PASS: private data render, celebration modal, XSS text, polling update, missing leave and authorization clear (mock fetch)')
if __name__=='__main__':main()
