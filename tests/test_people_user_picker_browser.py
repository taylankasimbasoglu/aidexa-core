"""A-23 mock HTTP contract: 'Kullanıcı seç' select fills hidden subject and names; linked users hidden; empty/error states."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
MOCK='''(mode)=>{window.writes=[];window.fetch=async(url,opt={})=>{const path=String(url);let j={items:[]},ok=true,status=200;
if(opt.method&&opt.method!=='GET'){writes.push([path,JSON.parse(opt.body),opt.headers['X-CSRF-Token']]);j={ok:true}}
else if(path.endsWith('/context'))j={csrf:'test-admin-csrf-1234'};
else if(path.endsWith('/admin/people'))j={items:[{subject:'kc-linked',first_name:'Kayıtlı',last_name:'Kişi',active:true,account_type:'staff',version:1,unit:null}]};
else if(path.endsWith('/admin/directory-users')){
 if(mode==='empty')j={items:[{id:'kc-linked',username:'kayitli',firstName:'Kayıtlı',lastName:'Kişi',linked:true}]};
 else if(mode==='down'){ok=false;status=503;j={error:'Yönetim dizini bağlı değil'}}
 else j={items:[{id:'kc-linked',username:'kayitli',firstName:'Kayıtlı',lastName:'Kişi',linked:true},{id:'kc-new-1',username:'ayse.test',firstName:'Ayşe',lastName:'Örnek',linked:false},{id:'kc-new-2',username:'mehmet.test',firstName:'Mehmet',lastName:'Deneme',linked:false}]}}
return {ok,status,json:async()=>structuredClone(j)}}}'''
def page(b,mode):
    p=b.new_page(viewport={'width':1440,'height':900});errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.set_content((s/'management.html').read_text());p.add_style_tag(content=(s/'management.css').read_text());p.evaluate(MOCK,mode);p.add_script_tag(content=(s/'aidx-icons.js').read_text());p.add_script_tag(content=(s/'management.js').read_text())
    p.get_by_role('button',name='Yeni personel',exact=True).click();return p,errors
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        p,errors=page(b,'ok');sel=p.locator('select[name=directoryUser]');sel.wait_for();p.wait_for_function("!document.querySelector('select[name=directoryUser]').disabled")
        assert p.get_by_label('Kullanıcı seç').count()==1
        texts=sel.locator('option').all_inner_texts();assert texts==['Kullanıcı seçiniz','ayse.test — Ayşe Örnek','mehmet.test — Mehmet Deneme'],texts
        assert not any('@' in t for t in texts) and not any('Kayıtlı' in t for t in texts)
        assert p.locator('input[name=subject]').get_attribute('type')=='hidden' and not p.locator('input[name=subject]').is_visible()
        assert p.get_by_label('Keycloak subject').count()==0
        sel.focus();p.keyboard.press('ArrowDown');p.keyboard.press('ArrowDown')
        assert sel.input_value()=='kc-new-2'
        sel.select_option('kc-new-1')
        assert p.locator('input[name=subject]').input_value()=='kc-new-1'
        assert p.locator('input[name=first]').input_value()=='Ayşe' and p.locator('input[name=last]').input_value()=='Örnek'
        p.locator('input[name=last]').fill('Düzenlendi');p.locator('input[name=registry]').fill('P0034001')
        p.get_by_role('button',name='Kaydet',exact=True).click();p.wait_for_function("writes.length===1")
        path,data,csrf=p.evaluate('writes[0]');assert path.endswith('/admin/people/kc-new-1'),path
        assert data['first']=='Ayşe' and data['last']=='Düzenlendi' and data['version'] is None and csrf=='test-admin-csrf-1234'
        assert 'subject' not in data
        # ekran goruntusu (sentetik veri)
        p.get_by_role('button',name='Yeni personel',exact=True).click();p.wait_for_function("!document.querySelector('select[name=directoryUser]').disabled");p.locator('select[name=directoryUser]').select_option('kc-new-2')
        shot=os.environ.get('A23_SHOT')
        if shot:Path(shot).parent.mkdir(parents=True,exist_ok=True);p.screenshot(path=shot)
        assert not errors,errors;p.close()
        p,errors=page(b,'empty');p.locator('p[role=status]',has_text='Henüz kartı olmayan kullanıcı yok').wait_for()
        assert p.locator('select[name=directoryUser]').is_disabled() and p.locator('input[name=subject]').input_value()==''
        p.locator('input[name=first]').fill('A');p.locator('input[name=last]').fill('B');p.locator('input[name=registry]').fill('P0034002');p.get_by_role('button',name='Kaydet',exact=True).click();p.get_by_text('Önce bir kullanıcı seçin.').wait_for();assert p.evaluate('writes.length')==0
        assert not errors,errors;p.close()
        p,errors=page(b,'down');p.locator('p[role=status]',has_text='Yönetim dizini bağlı değil').wait_for();assert p.locator('select[name=directoryUser]').is_disabled()
        assert not errors,errors;p.close();b.close()
    print('PASS: Kullanıcı seç select, gizli subject, ad/soyad doldurma, boş ve hata durumları (mock fetch)')
main()
