"""A-25/A-26/A-27 (+A-82 agac duzeni) mock HTTP sozlesmesi: birim formu alanlari, tur/yonetici sutunlari ve filtre, organizasyon agaci, Birim turleri ekrani."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
MOCK='''()=>{window.writes=[];if(!crypto.randomUUID)crypto.randomUUID=()=>'00000000-0000-4000-8000-'+String(Math.random()).slice(2,14).padEnd(12,'0');window.fetch=async(url,opt={})=>{const path=String(url);let j={items:[]};
const T=[{id:'t-kurul',code:'KURUL',name:'Kurul',default_manager_title:'Başkan',sort_order:10,active:true,version:1,unit_count:1},{id:'t-mud',code:'MUDURLUK',name:'Müdürlük',default_manager_title:'Müdür',sort_order:60,active:true,version:1,unit_count:1},{id:'t-eski',code:'ESKI',name:'Eski Tür',default_manager_title:'Eski',sort_order:70,active:false,version:2,unit_count:0}];
if(opt.method&&opt.method!=='GET'){writes.push([path,opt.method,JSON.parse(opt.body),opt.headers['X-CSRF-Token']]);j={ok:true}}
else if(path.endsWith('/context'))j={csrf:'test-admin-csrf-1234'};
else if(path.endsWith('/admin/people'))j={items:[{subject:'kc-1',first_name:'Ayşe',last_name:'Yönetici',active:true,account_type:'staff',version:1,unit:null}]};
else if(path.endsWith('/admin/unit-types'))j={items:T};
else if(path.endsWith('/admin/units'))j={items:[
 {id:'u-yk',code:'YK',name:'Yönetim Kurulu',parent_id:null,active:true,version:1,unit_type_id:'t-kurul',unit_type:{id:'t-kurul',name:'Kurul',active:true},manager_title:'Başkan',manager_title_raw:null,manager_subject:null,manager_person:null,functional_unit_id:null,functional_unit:null},
 {id:'u-gm',code:'0034',name:'Genel Müdürlük',parent_id:'u-yk',active:true,version:2,unit_type_id:'t-mud',unit_type:{id:'t-mud',name:'Müdürlük',active:true},manager_title:'Müdür',manager_title_raw:null,manager_subject:'kc-1',manager_person:{subject:'kc-1',name:'Ayşe Yönetici'},functional_unit_id:'u-yk',functional_unit:{id:'u-yk',code:'YK',name:'Yönetim Kurulu'}},
 {id:'u-x',code:'X1',name:'Türsüz Birim',parent_id:'u-gm',active:true,version:1,unit_type_id:null,unit_type:null,manager_title:null,manager_title_raw:null,manager_subject:null,manager_person:null,functional_unit_id:null,functional_unit:null}]}
return {ok:true,status:200,json:async()=>structuredClone(j)}}}'''
def page(b,hash='',scope='organizasyon-yonetimi'):
    p=b.new_page(viewport={'width':1440,'height':900});errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.set_content((s/'management.html').read_text());p.add_style_tag(content=(s/'management.css').read_text());p.evaluate(MOCK)
    p.evaluate("k=>{document.body.dataset.scope=k}",scope)
    if hash:p.evaluate("h=>{history.replaceState(null,'',h)}",hash)
    p.add_script_tag(content=(s/'ui-kit.js').read_text())  # management.html ui-kit.js'i yükler (ortak onay penceresi)
    p.add_script_tag(content=(s/'aidx-icons.js').read_text())  # management.html aidx-icons.js'i yükler (EXA-61 merkezi simge modülü)
    p.add_script_tag(content=(s/'management.js').read_text());return p,errors
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        p,errors=page(b);p.get_by_role('heading',name='Organizasyon birimleri').wait_for()
        heads=p.locator('table').first.locator('th').all_inner_texts();assert heads==['Kod','Birim','Tür','Yönetici','Durum','İşlem'],heads
        rows=p.locator('table').first.locator('tbody tr');assert rows.count()==3
        assert 'Ayşe Yönetici (Müdür)' in rows.nth(0).inner_text() or 'Ayşe Yönetici (Müdür)' in p.locator('table').first.inner_text()
        # filtre
        p.get_by_label('Türe göre filtrele').select_option('t-kurul');assert p.locator('table').first.locator('tbody tr').count()==1
        p.get_by_label('Türe göre filtrele').select_option('none');assert p.locator('table').first.locator('tbody tr').count()==1
        p.get_by_label('Türe göre filtrele').select_option('');assert p.locator('table').first.locator('tbody tr').count()==3
        # form alanlari
        for lab in ('Birim türü','Yönetici görevi','Birim yöneticisi','Fonksiyonel bağlı birim'):assert p.get_by_label(lab).count()==1,lab
        assert 'Eski Tür' not in p.get_by_label('Birim türü').inner_text()
        p.get_by_label('Birim türü').select_option('t-mud');assert p.get_by_label('Yönetici görevi').get_attribute('placeholder')=='Müdür'
        p.get_by_label('Birim kodu').fill('N1');p.get_by_label('Birim adı').fill('Yeni');p.get_by_label('Birim yöneticisi').select_option('kc-1');p.get_by_label('Fonksiyonel bağlı birim').select_option('u-gm')
        p.get_by_role('button',name='Kaydet',exact=True).click();p.wait_for_function("writes.length===1")
        path,method,data,csrf=p.evaluate('writes[0]');assert method=='PUT' and '/admin/units/' in path and csrf=='test-admin-csrf-1234'
        assert data['typeId']=='t-mud' and data['managerTitle'] is None and data['managerSubject']=='kc-1' and data['functionalUnitId']=='u-gm',data
        # duzenleme: kendisi fonksiyonel listede yok
        p.locator('table').first.get_by_role('button',name='Düzenle').nth(1).click()
        opts=p.get_by_label('Fonksiyonel bağlı birim').locator('option').all_inner_texts();assert not any('0034' in o for o in opts) and any('YK' in o for o in opts),opts
        assert p.get_by_label('Fonksiyonel bağlı birim').input_value()=='u-yk' and p.get_by_label('Birim yöneticisi').input_value()=='kc-1'
        # agac
        p.get_by_role('button',name='Organizasyon ağacı',exact=True).click();p.get_by_role('heading',name='Organizasyon ağacı').wait_for()
        tree=p.locator('.org-scroll').first;t=tree.inner_text();assert 'Yönetim Kurulu' in t and 'Genel Müdürlük' in t and 'Türsüz Birim' in t and tree.locator('.func',has_text='Yönetim Kurulu').locator('svg').count()==1,t
        # A-82 prototip duzeni: kok makam kutusu, en buyuk alt agac (0034) ortada, onun alt birimleri ikinci satirda
        root=p.locator('ul.org-top > li.org-li').first;assert 'org-mk' in root.locator(':scope > .org-box').get_attribute('class').split()
        assert root.locator(':scope > .org-box').inner_text().startswith('Başkan')  # yonetici gorevi baslik, birim adi alt satir
        hub=p.locator('li.org-hub');assert hub.count()==1 and 'Ayşe Yönetici' in hub.inner_text() and 'Genel Müdürlük' in hub.inner_text()
        assert p.locator('ul.org-row2 > li.org-li').count()==1
        assert 'org-p0' in p.locator('ul.org-row2 > li.org-li > .org-box').first.get_attribute('class').split()  # direktorluk rengi
        # birim turleri
        p.get_by_role('button',name='Birim türleri',exact=True).click();p.get_by_role('heading',name='Birim türleri').first.wait_for()
        tt=p.locator('table').first;assert tt.locator('th').all_inner_texts()==['Sıra','Kod','Tür','Varsayılan yönetici görevi','Kullanım','Durum','İşlem']
        assert tt.locator('tbody tr').count()==3
        eski=tt.locator('tbody tr').nth(2);assert eski.get_by_role('button',name='Sil').count()==1 and tt.locator('tbody tr').nth(0).get_by_role('button',name='Sil').count()==0
        # KAR-021: ortak onay penceresi (yerel confirm() değil); Vazgeç yazmaz, Sil yazar
        native=[];p.on('dialog',lambda d:(native.append(d.message),d.dismiss()));dlg=p.locator('dialog.ui-dialog')
        eski.get_by_role('button',name='Sil').click();dlg.wait_for()
        assert dlg.get_by_role('heading').inner_text()=='Birim türü silinsin mi?' and 'Bu işlem geri alınamaz.' in dlg.inner_text()
        assert [x.inner_text() for x in dlg.get_by_role('button').all()]==['Vazgeç','Sil']
        dlg.get_by_role('button',name='Vazgeç').click();p.wait_for_timeout(200);assert p.evaluate('writes.length')==1
        eski.get_by_role('button',name='Sil').click();dlg.wait_for();dlg.get_by_role('button',name='Sil').click();p.wait_for_function("writes.length===2");assert native==[],native
        path,method,data,csrf=p.evaluate('writes[1]');assert method=='DELETE' and path.endswith('/admin/unit-types/t-eski') and data=={'version':2},(path,method,data)
        p.locator('table').first.get_by_role('button',name='Düzenle').nth(1).click()
        assert p.get_by_label('Tür kodu').get_attribute('readonly') is not None and p.get_by_label('Tür kodu').input_value()=='MUDURLUK'
        p.get_by_label('Varsayılan yönetici görevi').fill('Müdür Yardımcısı');p.get_by_role('button',name='Kaydet',exact=True).click();p.wait_for_function("writes.length===3")
        path,method,data,csrf=p.evaluate('writes[2]');assert method=='PUT' and data=={'code':'MUDURLUK','name':'Müdürlük','defaultManagerTitle':'Müdür Yardımcısı','sortOrder':60,'active':True,'version':1},data
        assert not errors,errors;p.close()
        p,errors=page(b,'#birim-turleri');p.get_by_role('heading',name='Birim türleri').first.wait_for();assert not errors,errors;p.close()
        b.close()
    print('PASS: birim formu, tür/yönetici sütunları, filtre, ağaç, Birim türleri ekranı (mock fetch)')
main()
