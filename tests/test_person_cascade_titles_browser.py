"""A-32: personel formunda Konum turu > Konum > Birim > Alt birim kademesi, coklu unvan secimi (aranabilir, eklenebilir) ve Unvanlar yonetim ekrani.
Gercek HTML/JS/CSS ve yonetim CSP'si; API sentetik fetch ile taklit edilir (HTTP/DB degil)."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
P='/panel/people-v1'
MOCK='''()=>{window.writes=[];window.nextAdd=null;if(!crypto.randomUUID)crypto.randomUUID=()=>'00000000-0000-4000-8000-000000000001';
const T=(id,code,name)=>({id,code,name,default_manager_title:'X',sort_order:10,active:true,version:1,unit_count:1});
const TYPES=[T('t-gm','GENEL_MUDURLUK','Genel Müdürlük'),T('t-sb','SUBE','Şube'),T('t-tm','TEMSILCILIK','Temsilcilik'),T('t-dir','DIREKTORLUK','Direktörlük'),T('t-mud','MUDURLUK','Müdürlük'),T('t-bir','BIRIM','Birim')];
const U=(id,code,name,parent,type)=>({id,code,name,parent_id:parent,active:true,version:1,unit_type_id:type,unit_type:{id:type,name:type,active:true},manager_title:null,manager_title_raw:null,manager_subject:null,manager_person:null,functional_unit_id:null,functional_unit:null});
const UNITS=[U('u-gm','0034','Genel Müdürlük',null,'t-gm'),U('u-yhd','YHD','Yönetim Hizmetleri Direktörlüğü','u-gm','t-dir'),U('u-ik','IKM','İnsan Kaynakları Müdürlüğü','u-yhd','t-mud'),U('u-iky','IKY','İnsan Kaynakları Yöneticisi','u-ik','t-bir'),
 U('u-ist','3401','İstanbul Temsilciliği',null,'t-tm'),U('u-ant','3407','Antalya Temsilciliği',null,'t-tm'),U('u-yh','YH','Yardım Hizmetleri','u-ant','t-bir'),U('u-alt','DE','Dağıtım Ekibi','u-yh','t-bir'),U('u-sb','4200','Konya Şubesi',null,'t-sb')];
const PEOPLE=[{subject:'kc-1',registry_no:'P0034001',first_name:'Ayşe',last_name:'Yılmaz',active:true,account_type:'staff',version:1,unit:'İnsan Kaynakları Yöneticisi',unit_id:'u-iky',title:'Müdür',titles:[{id:'t1',name:'Müdür'}]},
 {subject:'kc-2',registry_no:'P3407001',first_name:'Can',last_name:'Demir',active:true,account_type:'staff',version:3,unit:'Dağıtım Ekibi',unit_id:'u-alt',title:'',titles:[]}];
const G=[{id:'g1',name:'Yönetici',sort_order:20,active:true},{id:'g2',name:'Uzman Kadrosu',sort_order:30,active:true}];
const I=(id,name,g,used,active=true,merged=null)=>({id,name,group_id:g,group_name:G.find(x=>x.id===g).name,active,merged_into:merged,version:1,used_count:used});
window.TITLES=[I('t1','Müdür','g1',1),I('t2','Direktör','g1',0),I('t3','Uzman','g2',2),I('t4','Çalışma Uzmanı','g2',0),I('t5','Eski Unvan','g2',0,false)];
window.fetch=async(url,opt={})=>{const full=String(url),path=full.split('?')[0];let j={items:[]};
 if(opt.method&&opt.method!=='GET'){const body=JSON.parse(opt.body);writes.push([path,opt.method,body]);j=path.endsWith('/admin/titles')&&opt.method==='POST'?(nextAdd||{created:true,id:'t9',name:body.name,groupId:body.groupId}):{ok:true}}
 else if(path.endsWith('/context'))j={csrf:'test-admin-csrf-1234'};
 else if(path.endsWith('/admin/people'))j={items:PEOPLE};
 else if(path.endsWith('/admin/units'))j={items:UNITS};
 else if(path.endsWith('/admin/unit-types'))j={items:TYPES};
 else if(path.endsWith('/admin/titles'))j=full.includes('all=1')?{groups:G,items:TITLES}:{groups:G,items:TITLES.filter(t=>t.active)};
 else if(path.endsWith('/admin/directory-users'))j={items:[{id:'kc-new',username:'yeni',firstName:'Yeni',lastName:'Kişi',linked:false}]};
 else if(path.includes('/registry-no/suggest'))j={suggestion:'P0034005',placeCode:'0034',warning:null};
 return {ok:true,status:200,json:async()=>structuredClone(j)}}}'''
def open_page(b,errors):
    ctx=b.new_context(viewport={'width':1440,'height':1000});p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    def handler(route):
        u=urlparse(route.request.url).path
        if u in ('/personel','/personel/organizasyon-yonetimi','/personel/kaynak-yonetimi'):return route.fulfill(status=200,content_type='text/html; charset=utf-8',headers={'Content-Security-Policy':CSP},body=(s/'management.html').read_text())
        name=u.rsplit('/',1)[-1]
        if u.startswith(P+'/ui/') and (s/name).is_file():return route.fulfill(status=200,content_type='text/css' if name.endswith('.css') else 'text/javascript',headers={'Content-Security-Policy':CSP},body=(s/name).read_text())
        route.fulfill(status=404,body='')
    p.route('https://portal.test/**',handler);p.add_init_script('('+MOCK+')()');p.goto('https://portal.test'+'/personel');return p
def steps(p):return p.locator('.cascade label').evaluate_all("ls=>ls.map(l=>l.querySelector('.fh-text')?l.querySelector('.fh-text').textContent.trim():l.firstChild.textContent.trim())")
def opts(p,name):return p.locator('select[name=%s] option'%name).all_inner_texts()
def unit(p):return p.locator('input[name=unit]').input_value()
def titles_selected(p):return p.locator('select[name=titles]').evaluate("e=>[...e.selectedOptions].map(o=>o.value)")
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        p=open_page(b,errors);p.get_by_role('button',name='Yeni personel',exact=True).click();p.wait_for_function("!document.querySelector('select[name=directoryUser]').disabled")
        assert p.locator('select[name=unit]').count()==0 and p.locator('input[name=unit]').get_attribute('type')=='hidden'
        # --- Temsilcilik > Birim > Alt birim ---
        assert steps(p)==['Konum türü'] and opts(p,'unit_step_0')==['Konum türü seçilmedi','Genel Merkez','Şube','Temsilcilik']
        p.select_option('select[name=unit_step_0]','t-tm');assert steps(p)==['Konum türü','Konum'] and opts(p,'unit_step_1')==['Konum seçilmedi','Antalya Temsilciliği','İstanbul Temsilciliği']  # Turkce alfabetik
        p.select_option('select[name=unit_step_1]','u-ist');assert steps(p)==['Konum türü','Konum'] and unit(p)=='u-ist'     # alt birimi yoksa yeni adim yok
        p.select_option('select[name=unit_step_1]','u-ant');assert steps(p)==['Konum türü','Konum','Birim'] and opts(p,'unit_step_2')==['Birim seçilmedi','Yardım Hizmetleri'] and unit(p)=='u-ant'
        p.select_option('select[name=unit_step_2]','u-yh');assert steps(p)==['Konum türü','Konum','Birim','Alt birim'] and unit(p)=='u-yh'
        p.select_option('select[name=unit_step_3]','u-alt');assert steps(p)==['Konum türü','Konum','Birim','Alt birim'] and unit(p)=='u-alt'  # u-alt cocuksuz
        # ust adimi degistirmek alt adimlari temizler
        p.select_option('select[name=unit_step_1]','u-ist');assert steps(p)==['Konum türü','Konum'] and unit(p)=='u-ist' and p.locator('select[name=unit_step_2]').count()==0
        p.select_option('select[name=unit_step_0]','t-sb');assert steps(p)==['Konum türü','Konum'] and p.locator('select[name=unit_step_1]').input_value()=='' and unit(p)==''
        p.select_option('select[name=unit_step_0]','');assert steps(p)==['Konum türü'] and unit(p)==''
        # --- Genel Merkez: tek konum otomatik, daha derin duzeyler ---
        p.select_option('select[name=unit_step_0]','t-gm');assert p.locator('select[name=unit_step_1]').input_value()=='u-gm' and unit(p)=='u-gm'
        assert steps(p)==['Konum türü','Konum','Birim'] and opts(p,'unit_step_2')==['Birim seçilmedi','Yönetim Hizmetleri Direktörlüğü']
        p.select_option('select[name=unit_step_2]','u-yhd');p.select_option('select[name=unit_step_3]','u-ik');assert steps(p)==['Konum türü','Konum','Birim','Alt birim','Alt birim (2. düzey)']
        p.select_option('select[name=unit_step_4]','u-iky');assert unit(p)=='u-iky' and steps(p)[-1]=='Alt birim (2. düzey)'
        # sicil onerisi secilen en derin birimden istenir (A-24)
        assert p.locator('p[data-registry-msg]').inner_text().startswith('Önerilen sicil numarası: P0034005')
        # yardim metinleri kademelerde de var
        for k in ('Konum türü','Konum','Birim','Alt birim'):p.locator('button.fh-btn[aria-label="%s hakkında yardım"]'%k).first.wait_for()
        # --- Unvan: aranabilir coklu secim ---
        p.locator('select[name=directoryUser]').select_option('kc-new')
        tf=p.locator('.ss:has(select[name=titles])');trig=tf.locator('button.ss-trigger');assert trig.get_attribute('aria-label')=='Unvan'
        assert p.locator('select[name=titles] optgroup').evaluate_all("gs=>gs.map(g=>g.label)")==['Yönetici','Uzman Kadrosu']
        assert p.locator('select[name=titles] optgroup').nth(1).locator('option').all_inner_texts()==['Çalışma Uzmanı','Uzman']  # Turkce alfabetik; pasif listelenmez
        trig.click();srch=tf.locator('input.ss-search');srch.fill('uzm');got=tf.locator('li[role=option]').all_inner_texts();assert got==['Çalışma Uzmanı','Uzman','“uzm” listede yoksa ekle'],got
        p.keyboard.press('Enter');srch.fill('MÜD');p.keyboard.press('Enter');assert sorted(titles_selected(p))==['t1','t4']
        # yeni unvan: grup zorunlu, API cagrisi, secili gelir
        srch.fill('Yeni Unvan');tf.locator('li.ss-add').click();tf.get_by_role('button',name='Ekle',exact=True).click();assert tf.locator('.ss-err').inner_text()=='Grup seçmek zorunludur.' and p.evaluate('writes.length')==0
        tf.locator('select.ss-addgroup').select_option('Uzman Kadrosu');tf.get_by_role('button',name='Ekle',exact=True).click();p.wait_for_function('writes.length===1')
        path,method,data=p.evaluate('writes[0]');assert path.endswith('/admin/titles') and method=='POST' and data=={'name':'Yeni Unvan','groupId':'g2'},data
        assert 't9' in titles_selected(p) and tf.locator('.ss-chip').count()==3
        # mukerrer: sunucu mevcut kaydi dondurur -> ayni kayit secilir, yeni secenek acilmaz
        p.evaluate("window.nextAdd={created:false,id:'t2',name:'Direktör',groupId:'g1'}");before=p.locator('select[name=titles] option').count()
        srch.fill('Direktor');tf.locator('li.ss-add').click();tf.locator('select.ss-addgroup').select_option('Yönetici');tf.get_by_role('button',name='Ekle',exact=True).click();p.wait_for_function("document.querySelectorAll('select[name=titles] option:checked').length===4")
        assert p.locator('select[name=titles] option').count()==before and 't2' in titles_selected(p)
        p.keyboard.press('Escape')
        p.locator('input[name=registry]').fill('P0034099');p.locator('input[name=first]').fill('Yeni');p.locator('input[name=last]').fill('Kişi')
        p.evaluate('writes.length=0');p.get_by_role('button',name='Kaydet',exact=True).click();p.wait_for_function('writes.length===1')
        path,method,data=p.evaluate('writes[0]');assert path.endswith('/admin/people/kc-new') and data['unitId']=='u-iky' and sorted(data['titleIds'])==['t1','t2','t4','t9'],data
        assert data['title']=='Çalışma Uzmanı, Direktör, Müdür, Yeni Unvan',data['title']
        assert not errors,errors;p.context.close()
        # --- duzenleme: basamaklar mevcut birimden yukari yurunerek dolar ---
        p=open_page(b,errors);p.get_by_role('button',name='Düzenle').first.wait_for()
        rows=p.locator('table').first.locator('tbody tr');assert rows.count()==2 and 'Müdür' in rows.nth(0).inner_text()
        rows.nth(0).get_by_role('button',name='Düzenle').click()
        assert steps(p)==['Konum türü','Konum','Birim','Alt birim','Alt birim (2. düzey)']
        assert [p.locator('select[name=unit_step_%d]'%i).input_value() for i in range(5)]==['t-gm','u-gm','u-yhd','u-ik','u-iky'] and unit(p)=='u-iky'
        assert titles_selected(p)==['t1'] and p.locator('.ss:has(select[name=titles]) .ss-chip').all_inner_texts()[0].startswith('Müdür')
        rows.nth(1).get_by_role('button',name='Düzenle').click()
        assert [p.locator('select[name=unit_step_%d]'%i).input_value() for i in range(4)]==['t-tm','u-ant','u-yh','u-alt'] and unit(p)=='u-alt'
        p.select_option('select[name=unit_step_2]','');assert steps(p)==['Konum türü','Konum','Birim'] and unit(p)=='u-ant'  # alt adimlar temizlenir, kalan en derin secim gecerli
        p.evaluate('writes.length=0');p.locator('input[name=registry]').fill('P3407001');p.get_by_role('button',name='Kaydet',exact=True).click();p.wait_for_function('writes.length===1')
        path,method,data=p.evaluate('writes[0]');assert data['unitId']=='u-ant' and data['titleIds']==[] and data['title']=='',data
        # --- Unvanlar ekrani ---
        p.goto('https://portal.test/personel/organizasyon-yonetimi');p.get_by_role('button',name='Unvanlar',exact=True).click();p.get_by_role('heading',name='Unvanlar',exact=True).wait_for()
        t=p.locator('table').first;assert t.locator('th').all_inner_texts()==['Unvan','Grup','Kullanım','Durum','İşlem']
        names=[r.locator('td').first.inner_text() for r in t.locator('tbody tr').all()];assert names==['Çalışma Uzmanı','Direktör','Eski Unvan','Müdür','Uzman'],names  # Turkce alfabetik
        row=lambda n:t.locator('tbody tr',has=p.get_by_text(n,exact=True))
        assert row('Müdür').get_by_role('button',name='Sil').count()==0 and row('Uzman').get_by_role('button',name='Sil').count()==0  # kullanilan silinemez
        assert row('Direktör').get_by_role('button',name='Sil').count()==1 and row('Eski Unvan').get_by_role('button',name='Birleştir').count()==0
        p.locator('input[name=titleQuery]').fill('UZM');assert t.locator('tbody tr').all_inner_texts()[0].startswith('Çalışma Uzmanı') and t.locator('tbody tr').count()==3;p.locator('input[name=titleQuery]').fill('')
        # yeniden adlandir / grup degistir / pasiflestir
        p.evaluate('writes.length=0');row('Direktör').get_by_role('button',name='Düzenle').click();p.locator('input[name=name]').fill('Direktör Yardımcısı');p.locator('select[name=group]').select_option('g2');p.locator('input[name=active]').uncheck();p.get_by_role('button',name='Kaydet',exact=True).click();p.wait_for_function('writes.length===1')
        path,method,data=p.evaluate('writes[0]');assert path.endswith('/admin/titles/t2') and method=='PUT' and data=={'name':'Direktör Yardımcısı','groupId':'g2','active':False,'version':1},data
        # birlestir
        p.evaluate('writes.length=0');row('Uzman').get_by_role('button',name='Birleştir').click();p.once('dialog',lambda d:d.accept())
        tgt=p.locator('select[name=target]');tgt.select_option('t1');p.get_by_role('button',name='Birleştir',exact=True).last.click();p.wait_for_function('writes.length===1')
        path,method,data=p.evaluate('writes[0]');assert path.endswith('/admin/titles/t3/merge') and method=='POST' and data=={'targetId':'t1','version':1},data
        # silme (kullanilmayan)
        # KAR-021: ortak onay penceresi; Vazgeç yazmaz, Sil yazar
        p.evaluate('writes.length=0');dlg=p.locator('dialog.ui-dialog');row('Çalışma Uzmanı').get_by_role('button',name='Sil').click();dlg.wait_for()
        assert dlg.get_by_role('heading').inner_text()=='Unvan silinsin mi?' and 'Bu işlem geri alınamaz.' in dlg.inner_text()
        assert [x.inner_text() for x in dlg.get_by_role('button').all()]==['Vazgeç','Sil']
        dlg.get_by_role('button',name='Vazgeç').click();p.wait_for_timeout(200);assert p.evaluate('writes.length')==0
        row('Çalışma Uzmanı').get_by_role('button',name='Sil').click();dlg.wait_for();dlg.get_by_role('button',name='Sil').click();p.wait_for_function('writes.length===1')
        path,method,data=p.evaluate('writes[0]');assert path.endswith('/admin/titles/t4') and method=='DELETE' and data=={'version':1}
        # yeni unvan: ayni ad mevcutsa uyari, kayit acilmaz
        p.evaluate("window.nextAdd={created:false,id:'t1',name:'Müdür',groupId:'g1'};writes.length=0");p.get_by_role('button',name='Yeni unvan',exact=True).click();p.locator('input[name=name]').fill('MÜDÜR');p.locator('select[name=group]').select_option('g1');p.get_by_role('button',name='Kaydet',exact=True).click()
        p.get_by_text('Bu unvan zaten var').wait_for()
        assert not errors,errors;b.close()
    print('PASS: Konum türü › Konum › Birim › Alt birim kademesi (temizleme, Genel Merkez, önceden doldurma), çoklu unvan, yeni unvan ekleme, Unvanlar ekranı')
main()
