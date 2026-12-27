"""A-32: Unvanlar yonetim ekrani. Personel formundaki birim ve coklu unvan secimi yeni ekranda denetlenir: tests/test_ik_personel_gercek_browser.py (EXA-121).
Gercek HTML/JS/CSS ve yonetim CSP'si; API sentetik fetch ile taklit edilir (HTTP/DB degil)."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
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
        if u=='/organizasyon-yonetimi':return route.fulfill(status=200,content_type='text/html; charset=utf-8',headers={'Content-Security-Policy':CSP},body=(s/'management.html').read_text())
        name=u.rsplit('/',1)[-1]
        if u.startswith(P+'/ui/') and (s/name).is_file():return route.fulfill(status=200,content_type='text/css' if name.endswith('.css') else 'text/javascript',headers={'Content-Security-Policy':CSP},body=(s/name).read_text())
        if marka_fixture.sun(route): return
        route.fulfill(status=404,body='')
    p.route('https://portal.test/**',handler);p.add_init_script('('+MOCK+')()');p.goto('https://portal.test/organizasyon-yonetimi');return p
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        p=open_page(b,errors)
        # --- Unvanlar ekrani ---
        p.get_by_role('button',name='Unvanlar',exact=True).click();p.get_by_role('heading',name='Unvanlar',exact=True).wait_for()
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
    print('PASS: Unvanlar ekranı')
main()
