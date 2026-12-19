"""A-24 mock HTTP sozlesmesi: sicil alani (ilk alan, zorunlu), birim secince oneri, uyari, liste sutunu/arama/filtre."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
WARN='Sicil numarası önerilemedi: bağlı olduğu Genel Müdürlük / Temsilcilik / Şube biriminin kodu 4 haneli olmalı.'
MOCK='''(warn)=>{window.writes=[];window.asked=[];if(!crypto.randomUUID)crypto.randomUUID=()=>'00000000-0000-4000-8000-000000000001';window.fetch=async(url,opt={})=>{const path=String(url);let j={items:[]},ok=true,status=200;
if(opt.method&&opt.method!=='GET'){writes.push([path,JSON.parse(opt.body)]);j={ok:true}}
else if(path.endsWith('/context'))j={csrf:'test-admin-csrf-1234'};
else if(path.endsWith('/admin/people'))j={items:[{subject:'kc-1',registry_no:'P3407001',first_name:'Ayşe',last_name:'Yıldız',active:true,account_type:'staff',version:1,unit:'Akdeniz'},{subject:'kc-2',registry_no:null,first_name:'Can',last_name:'Eski',active:true,account_type:'staff',version:1,unit:null}]};
else if(path.endsWith('/admin/directory-users'))j={items:[{id:'kc-new',username:'yeni',firstName:'Yeni',lastName:'Kişi',linked:false}]};
else if(path.includes('/admin/registry-no/suggest')){asked.push(path);const u=new URL(path,'http://x').searchParams.get('unit_id');j=u==='u-gm'?{suggestion:'P0034005',placeCode:'0034',warning:null}:{suggestion:null,placeCode:null,warning:warn}}
else if(path.endsWith('/admin/unit-types'))j={items:[{id:'t-gm',code:'GENEL_MUDURLUK',name:'Genel Müdürlük',default_manager_title:'Genel Müdür',sort_order:30,active:true,version:1,unit_count:1},{id:'t-sb',code:'SUBE',name:'Şube',default_manager_title:'Şube Başkanı',sort_order:100,active:true,version:1,unit_count:1}]};
else if(path.endsWith('/admin/units'))j={items:[{id:'u-gm',code:'0034',name:'Genel Müdürlük',parent_id:null,active:true,version:1,unit_type_id:'t-gm'},{id:'u-sb',code:'SB',name:'Test Şube',parent_id:null,active:true,version:1,unit_type_id:'t-sb'}]};
return {ok,status,json:async()=>structuredClone(j)}}}'''
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_content((s/'management.html').read_text());p.add_style_tag(content=(s/'management.css').read_text());p.evaluate(MOCK,WARN);p.add_script_tag(content=(s/'aidx-icons.js').read_text());p.add_script_tag(content=(s/'management.js').read_text())
        p.get_by_role('button',name='Personel kartları',exact=True).wait_for()
        assert p.locator('table').first.locator('th').all_inner_texts()==['Sicil No','Personel','Birim / görev','Durum','İşlem']
        assert p.locator('table').first.locator('tbody tr').count()==2
        p.get_by_label('Ara (ad, sicil no, birim)').fill('p3407');assert p.locator('table').first.locator('tbody tr').count()==1
        p.get_by_label('Ara (ad, sicil no, birim)').fill('');p.get_by_label('Sicil durumu').select_option('none');assert p.locator('table').first.locator('tbody tr').count()==1 and 'Can Eski' in p.locator('table').first.inner_text()
        p.get_by_label('Sicil durumu').select_option('')
        p.get_by_role('button',name='Yeni personel',exact=True).click();p.locator('select[name=directoryUser]').wait_for();p.wait_for_function("!document.querySelector('select[name=directoryUser]').disabled")
        labels=p.locator('form label').all_inner_texts();assert labels[0].startswith('Kullanıcı seç') and labels[1].startswith('Personel Sicil Numarası') and labels[2].startswith('Ad'),labels
        r=p.locator('input[name=registry]');assert r.get_attribute('required') is not None and r.input_value()==''
        assert p.locator('input[name=subject]').get_attribute('type')=='hidden'
        p.locator('select[name=directoryUser]').select_option('kc-new')
        p.locator('select[name=unit_step_0]').select_option('t-sb');p.locator('select[name=unit_step_1]').select_option('u-sb');p.get_by_text(WARN).wait_for();assert r.input_value()==''
        p.locator('select[name=unit_step_0]').select_option('t-gm');p.wait_for_function("document.querySelector('input[name=registry]').value==='P0034005'")
        r.fill('P0034099');p.locator('select[name=unit_step_0]').select_option('t-sb');p.locator('select[name=unit_step_0]').select_option('t-gm');p.wait_for_timeout(300);assert r.input_value()=='P0034099'  # elle duzenlenen deger ezilmez
        p.get_by_role('button',name='Kaydet',exact=True).click();p.wait_for_function("writes.length===1")
        path,data=p.evaluate('writes[0]');assert data['registryNo']=='P0034099' and path.endswith('/admin/people/kc-new'),data
        # sicilsiz eski kart: goruntulenir, kaydetmek icin zorunlu
        p.locator('table').first.get_by_role('button',name='Düzenle').nth(1).click();assert p.locator('input[name=registry]').input_value()=='' and p.get_by_text('Bu kartta sicil numarası yok').count()==1
        p.get_by_role('button',name='Kaydet',exact=True).click();p.wait_for_timeout(300);assert p.evaluate('writes.length')==1
        assert not errors,errors;b.close()
    print('PASS: sicil alanı sırası/zorunluluk, öneri ve uyarı, liste sütunu-arama-filtre (mock fetch)')
main()
