"""DS-03 / EXA-60 ikinci dilim: ortak tablo (AidexaUI.table) ve form alani (AidexaUI.field) bilesenleri.
Tablo: caption, th scope=col, siralama (klavye, aria-sort, istemci ve sunucu tarafi), kaydirma sarmali (odak, erisilebilir ad), bos/yukleniyor/hata durumu.
Form alani: etiket for/id, zorunlu "*" + not, ipucu/hata aria-describedby, aria-invalid, gonderimde ilk gecersiz alana odak, sunucu alan hatasi,
cift gonderim korumasi, A-28 "?" yardimi ve AidexaSelect entegrasyonu. Yeni renk ciftlerinin kontrasti hesaplanir.
Gercek ui-kit.css/ui-kit.js/field-help-texts.js/searchable-select.js dosyalari CSP altinda yuklenir; sentetik sayfa, HTTP/DB yok.
Ayrica sinifsiz (eski) tablo ve etiketlerin etkilenmedigi dogrulanir."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
P='/panel/people-v1'
A=P+'/self-assets/'
HTML=f'''<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>DS-03 tablo ve form</title>
<link rel="stylesheet" href="{A}ui-kit.css"><script defer src="{A}field-help-texts.js"></script><script defer src="{A}ui-kit.js"></script><script defer src="{A}searchable-select.js"></script><script defer src="{A}ds03-tf-fixture.js"></script></head>
<body data-help-form="management"><header><div><h1>Tablo ve form sınaması</h1></div></header><main>
<table id="legacyTable"><tr><th>Eski</th><td>9</td></tr></table>
<label id="legacyLabel">Unvan ara <input name="titleQuery"></label>
<div id="t1"></div><div id="t2box" class="narrow"></div><div id="t3"></div><div id="t4"></div>
<form id="ff"><div id="fields"></div><button id="send" type="submit">Kaydet</button></form>
</main></body></html>'''
# Fixture: CSP satir ici betik/stile izin vermez; yardimcilar ve dar kutu stili harici dosyadan yuklenir.
CSS='.narrow{width:260px}'
FIXTURE='''window.log=[];window.gates={};
window.gate=name=>new Promise(r=>{gates[name]=r});
document.addEventListener('DOMContentLoaded',()=>{
 const U=window.AidexaUI;
 const people=[{id:1,name:'Şule',days:25,unit:'Muhasebe'},{id:2,name:'Ali',days:3,unit:'Bilgi İşlem'},{id:3,name:'İsmail',days:null,unit:'Satış'},{id:4,name:'Çağla',days:12,unit:'İnsan Kaynakları'},{id:5,name:'Yeni Personel',days:7,unit:'Satış'}];
 window.t1=U.table({caption:'Personel izin bakiyesi',rowKey:'id',rows:people,columns:[
  {key:'name',label:'Ad soyad',sortable:true},{key:'days',label:'Kalan gün',numeric:true,sortable:true},{key:'unit',label:'Birim'},
  {key:'ops',label:'İşlemler',actions:true,format:(v,r)=>U.button('delete',{label:'Sil',onClick:()=>log.push('del:'+r.id)})}]});
 document.getElementById('t1').append(t1);
 const wide=[];for(let i=0;i<9;i++)wide.push({key:'c'+i,label:'Uzun sütun başlığı '+(i+1)});
 window.t2=U.table({caption:'Geniş tablo',captionHidden:true,columns:wide,rows:[Object.fromEntries(wide.map(c=>[c.key,'değer '+c.key]))]});
 document.getElementById('t2box').append(t2);
 window.t3=U.table({caption:'Sunucu sıralı',columns:[{key:'name',label:'Ad',sortable:true},{key:'n',label:'Adet',numeric:true,sortable:true}],rows:[{name:'b',n:2},{name:'a',n:1}],sort:{key:'name',dir:'asc'},
  onSort:async s=>{log.push('sort:'+s.key+':'+s.dir);const r=await gate('sort');return r}});
 document.getElementById('t3').append(t3);
 window.t4=U.table({caption:'Eğitim kayıtları',columns:[{key:'a',label:'Eğitim'},{key:'b',label:'Tarih'}],rows:[],empty:'Henüz eğitim kaydı yok.'});
 document.getElementById('t4').append(t4);
 const f=document.getElementById('ff'),box=document.getElementById('fields');
 U.requiredNote(f);
 const titles=['Uzman','Müdür','Şef','Mühendis','Teknisyen','Analist','Danışman','Koordinatör','Sekreter','Stajyer'].map(x=>({value:x,label:x}));
 box.append(
  U.field({label:'Ad',name:'name',required:true,hint:'Kimlik kartındaki gibi yazın.'}),
  U.field({label:'E-posta',name:'email',type:'email'}),
  U.field({label:'Başlangıç tarihi',name:'start',type:'date',required:true}),
  U.field({label:'Gün sayısı',name:'count',type:'number',attrs:{min:0,max:30,inputmode:'numeric'}}),
  U.field({label:'Açıklama',name:'note',type:'textarea'}),
  U.field({label:'Birim',name:'unit',type:'select',required:true,placeholder:'Seçiniz',options:[['10','Muhasebe'],['20','Satış'],{value:'30',label:'Kapalı birim',disabled:true}]}),
  U.field({label:'Unvan',name:'title',type:'select',required:true,searchable:true,placeholder:'Seçiniz',options:titles}),
  U.field({label:'Bilgilerin doğru olduğunu onaylıyorum',name:'consent',type:'checkbox',required:true,value:'evet'}),
  U.field({label:'Personel ara',name:'q',type:'search',helpKey:'management.titleQuery'}),
  U.field({label:'Sicil numarası',name:'reg',error:'Sicil numarası başka bir kayıtta kullanılıyor.'})
 );
 U.bindForm(f,async fd=>{log.push('submit:'+fd.get('name'));await gate('form');if(fd.get('name')==='sunucu'){const e=new Error('');e.fields={email:'Bu e-posta başka bir kayıtta kullanılıyor.',count:'Gün sayısı bakiyeyi aşıyor.'};throw e}},{busyText:'Kaydediliyor…'});
 window.ready=true;
});'''
def lum(rgb):
    def ch(c):
        c=c/255;return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
    r,g,b=[ch(x) for x in rgb];return 0.2126*r+0.7152*g+0.0722*b
def ratio(a,b):
    x,y=sorted([lum(a),lum(b)],reverse=True);return (x+0.05)/(y+0.05)
def rgb(v):return tuple(int(x) for x in v[v.index('(')+1:v.index(')')].split(',')[:3])
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or '/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        ctx=b.new_context(viewport={'width':1280,'height':900},locale='tr-TR');p=ctx.new_page()
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        def handler(route):
            u=urlparse(route.request.url).path;h={'Content-Security-Policy':CSP}
            if u==P+'/admin/ds03-tf':return route.fulfill(status=200,content_type='text/html; charset=utf-8',headers=h,body=HTML)
            if u==A+'ds03-tf-fixture.js':return route.fulfill(status=200,content_type='text/javascript',headers=h,body=FIXTURE)
            name=u.rsplit('/',1)[-1]
            if u.startswith(A) and (s/name).is_file():
                body=(s/name).read_text()
                if name=='ui-kit.css':body+='\n'+CSS   # yalniz test kutusu genisligi
                return route.fulfill(status=200,content_type='text/css' if name.endswith('.css') else 'text/javascript',headers=h,body=body)
            if marka_fixture.sun(route): return
            route.fulfill(status=404,body='')
        p.route('https://portal.test/**',handler);p.goto('https://portal.test'+P+'/admin/ds03-tf');p.wait_for_function('window.ready');p.wait_for_timeout(200)
        css=lambda sel,prop:p.locator(sel).first.evaluate('(e,k)=>getComputedStyle(e)[k]',prop)
        ev=p.evaluate
        def until(js,ms=5000):   # CSP 'unsafe-eval' yok: wait_for_function yerine yoklama
            for _ in range(ms//25):
                if ev(js):return
                p.wait_for_timeout(25)
            raise AssertionError('zaman asimi: '+js)
        # ---- yeni merkezi degiskenler (fabrika degerleri) ----
        v=ev("['--ui-row-line','--ui-field-bg','--ui-field-text'].map(k=>getComputedStyle(document.documentElement).getPropertyValue(k).trim())")
        assert v==['#edf0f3','#fbfcfd','#25384d'],v
        # KAR-026 Fluent 2 olculeri (fontSizeBase200/300, lineHeightBase200/300, spacing, borderRadius, denetim yuksekligi, DataGrid satiri)
        fl=ev("['--ui-font-size-200','--ui-line-height-200','--ui-font-size-300','--ui-line-height-300','--ui-font-size-700','--ui-line-height-700','--ui-weight-semibold','--ui-space-xs','--ui-space-s','--ui-space-l','--ui-radius-m','--ui-radius-xl','--ui-control-m','--ui-row-height','--ui-shadow-4'].map(k=>getComputedStyle(document.documentElement).getPropertyValue(k).trim())")
        assert fl==['12px','16px','14px','20px','28px','36px','600','4px','8px','16px','4px','8px','32px','44px','0 0 2px #0000001f,0 2px 4px #00000024'],fl
        # ---- sinifsiz (eski) tablo ve etiket etkilenmez ----
        assert css('#legacyTable th','paddingTop')=='1px' and css('#legacyTable td','borderBottomStyle')=='none' and css('#legacyTable td','textAlign')=='start'
        assert p.locator('#legacyLabel .fh-btn').count()==1   # A-28 otomatik yardim eskisi gibi
        assert p.locator('#legacyLabel').get_attribute('for') is None and css('#legacyLabel','display')=='inline'
        # ================= TABLO =================
        t1=p.locator('#t1 .ui-table');tb=t1.locator('table')
        assert tb.locator('caption').inner_text()=='Personel izin bakiyesi' and tb.locator('caption').get_attribute('class') is None
        assert tb.locator('thead th[scope=col]').count()==4 and tb.locator('thead th').count()==4
        assert [x.strip() for x in tb.locator('thead th').all_inner_texts()]==['Ad soyad','Kalan gün','Birim','İşlemler']
        assert p.get_by_role('table',name='Personel izin bakiyesi').count()==1
        # DataGrid gorunumu: satir 44px, hucre 0 8px, 1px alt cizgi, govde 14/20, baslik 14/20 600
        th0,td0='#t1 thead th:first-child','#t1 tbody td:first-child'
        assert [css(td0,k) for k in ('height','paddingTop','paddingLeft','paddingRight','borderBottomWidth','fontSize','lineHeight','verticalAlign')]==['44px','0px','8px','8px','1px','14px','20px','middle']
        assert [css(th0,k) for k in ('height','fontSize','lineHeight','fontWeight')]==['44px','14px','20px','600'] and css('#t1 button.ui-sort','fontWeight')=='600'
        assert tb.locator('th[aria-sort]').count()==0 and tb.locator('thead button.ui-sort').count()==2
        sortName=tb.get_by_role('button',name='Ad soyad');sortDays=tb.get_by_role('button',name='Kalan gün')
        # A-31 metin taramasi dokunmaz (ui-btn yok); KAR-032: her siralama dugmesinde tek SVG, siralanmamista cift ok
        assert 'ui-btn' not in (sortName.get_attribute('class') or '') and sortName.locator('svg').count()==1
        icoPath=lambda b:b.locator('.ui-sort-ico svg path').get_attribute('d')
        assert icoPath(sortName)=='M8 9l4-4 4 4M8 15l4 4 4-4' and icoPath(sortDays)=='M8 9l4-4 4 4M8 15l4 4 4-4'
        assert ev("getComputedStyle(document.querySelector('#t1 .ui-sort-ico')).color")=='rgb(94, 107, 125)'
        assert tb.locator('.ui-sort-ico[aria-hidden=true]').count()==2
        names=lambda:[x.strip() for x in tb.locator('tbody tr td:first-child').all_inner_texts()]
        days=lambda:[x.strip() for x in tb.locator('tbody tr td:nth-child(2)').all_inner_texts()]
        assert names()==['Şule','Ali','İsmail','Çağla','Yeni Personel']   # baslangic sirasi korunur
        assert tb.locator('tbody tr').first.get_attribute('data-key')=='1'
        # sayisal sutun saga yasli, esit genislikli rakam; islem sutunu col-actions
        assert css('#t1 tbody tr td:nth-child(2)','textAlign')=='right' and css('#t1 tbody tr td:nth-child(2)','fontVariantNumeric')=='tabular-nums'
        assert css('#t1 thead th:nth-child(2)','textAlign')=='right'
        ops=tb.locator('tbody tr').first.locator('td').nth(3)
        assert ops.get_attribute('class')=='col-actions' and css('#t1 td.col-actions','whiteSpace')=='nowrap' and ops.locator('.actions button[data-ui=delete]').count()==1
        assert tb.locator('thead th').nth(3).get_attribute('class')=='col-actions'
        # klavye ile siralama: Tab ile odak, Enter artan, Space azalan
        sortName.focus();p.keyboard.press('Enter')
        assert tb.locator('thead th').first.get_attribute('aria-sort')=='ascending' and tb.locator('th[aria-sort]').count()==1
        assert names()==['Ali','Çağla','İsmail','Şule','Yeni Personel'],names()   # Turkce harf sirasi
        assert ev("document.activeElement.textContent.trim()")=='Ad soyad'   # odak dugmede kalir (baslik yeniden cizilmez)
        assert sortName.locator('svg').count()==1 and icoPath(sortName)=='M12 19V5M6 11l6-6 6 6' and icoPath(sortDays)=='M8 9l4-4 4 4M8 15l4 4 4-4'   # KAR-032: sirali sutunda yukari ok
        assert ev("getComputedStyle(document.querySelector('#t1 thead th:first-child .ui-sort-ico')).color")=='rgb(49, 95, 151)'
        p.keyboard.press('Space');assert tb.locator('thead th').first.get_attribute('aria-sort')=='descending' and names()==['Yeni Personel','Şule','İsmail','Çağla','Ali']
        assert icoPath(sortName)=='M12 5v14M6 13l6 6 6-6'   # KAR-032: azalan siralamada asagi ok
        p.keyboard.press('Tab');assert ev("document.activeElement.textContent.trim()")=='Kalan gün'
        p.keyboard.press('Enter');assert days()==['3','7','12','25',''] and tb.locator('thead th').first.get_attribute('aria-sort') is None and tb.locator('thead th').nth(1).get_attribute('aria-sort')=='ascending'
        p.keyboard.press('Enter');assert days()==['25','12','7','3',''],days()   # bos deger her yonde sonda
        assert css('#t1 button.ui-sort','backgroundColor') in ('rgba(0, 0, 0, 0)','transparent') and css('#t1 button.ui-sort','borderTopStyle')=='none'
        # satir icindeki islem dugmesi calisir
        tb.locator('tbody tr[data-key="2"] button[data-ui=delete]').click();dlg=p.locator('dialog.ui-dialog');dlg.wait_for();dlg.get_by_role('button',name='Sil').click();until("log.includes('del:2')")
        # genis tabloda tasma yok: sarmal sekme sirasina girmez
        assert t1.get_attribute('tabindex') is None and t1.get_attribute('role') is None
        # ---- kaydirma sarmali: tasinca odaklanabilir bolge, gizli caption ile adlandirilir ----
        t2=p.locator('#t2box .ui-table');until("document.querySelector('#t2box .ui-table').getAttribute('tabindex')==='0'")
        cap2=t2.locator('caption');assert cap2.get_attribute('class')=='ui-sr-only' and cap2.bounding_box()['width']<=1
        assert t2.get_attribute('role')=='region' and t2.get_attribute('aria-labelledby')==cap2.get_attribute('id')
        assert p.get_by_role('region',name='Geniş tablo').count()==1 and css('#t2box .ui-table','overflowX')=='auto'
        tb.locator('tbody tr:last-child button').focus();p.keyboard.press('Tab');assert ev("document.activeElement===document.querySelector('#t2box .ui-table')")   # klavyeyle sekme sirasinda
        assert css('#t2box .ui-table','outlineStyle')=='solid' and css('#t2box .ui-table','outlineWidth')=='3px' and css('#t2box .ui-table','outlineColor')=='rgb(60, 109, 168)'
        p.keyboard.press('ArrowRight');p.keyboard.press('ArrowRight');p.wait_for_timeout(400);assert ev("document.querySelector('#t2box .ui-table').scrollLeft")>0
        # sarmal genisleyince tasma biter ve sekme sirasindan cikar
        ev("document.getElementById('t2box').className=''");until("!document.querySelector('#t2box .ui-table').hasAttribute('tabindex')")
        ev("document.getElementById('t2box').className='narrow'");until("document.querySelector('#t2box .ui-table').getAttribute('tabindex')==='0'")
        # ---- sunucu tarafi siralama (onSort) ----
        t3=p.locator('#t3 .ui-table');assert t3.locator('thead th').first.get_attribute('aria-sort')=='ascending'
        assert [x.strip() for x in t3.locator('tbody td:first-child').all_inner_texts()]==['b','a']   # istemci siralamaz; sunucunun sirasi
        n3=t3.get_by_role('button',name='Ad',exact=True);n3.click();until("log.includes('sort:name:desc')")
        assert t3.get_attribute('aria-busy')=='true' and n3.is_disabled() and t3.get_by_role('button',name='Adet').is_disabled()
        n3.evaluate('e=>{e.disabled=false;e.click()}');p.wait_for_timeout(50)
        assert ev("log.filter(x=>x.startsWith('sort:')).length")==1   # cift tiklama yok sayilir
        ev("gates.sort([{name:'c',n:3},{name:'b',n:2},{name:'a',n:1}])");until("!document.querySelector('#t3 .ui-table').hasAttribute('aria-busy')")
        assert t3.locator('thead th').first.get_attribute('aria-sort')=='descending' and [x.strip() for x in t3.locator('tbody td:first-child').all_inner_texts()]==['c','b','a']
        assert not n3.is_disabled()
        t3.get_by_role('button',name='Adet').click();until("log.includes('sort:n:asc')");ev("gates.sort(false)")
        until("!document.querySelector('#t3 .ui-table').hasAttribute('aria-busy')")
        assert t3.locator('thead th').first.get_attribute('aria-sort')=='descending' and t3.locator('thead th').nth(1).get_attribute('aria-sort') is None   # false: degismez
        # ---- bos / yukleniyor / hata durumu (AidexaUI.state) ----
        t4=p.locator('#t4 .ui-table');sr=t4.locator('tbody tr.ui-table-state td')
        assert sr.count()==1 and sr.get_attribute('colspan')=='2' and sr.locator('.ui-state').inner_text()=='Henüz eğitim kaydı yok.' and sr.locator('.ui-state').get_attribute('role')=='status'
        assert css('#t4 .ui-state','color')=='rgb(102, 119, 138)'
        ev("t4.state('loading')");assert sr.locator('.ui-state').inner_text()=='Yükleniyor…' and t4.get_attribute('aria-busy')=='true'
        ev("t4.state('error',{onRetry:()=>log.push('retry4')})");st=t4.locator('.ui-state')
        assert st.get_attribute('role')=='alert' and st.inner_text().startswith('İşlem tamamlanamadı. Bağlantınızı kontrol edip tekrar deneyin.') and t4.get_attribute('aria-busy') is None and css('#t4 .ui-state','color')=='rgb(155, 67, 85)'
        st.get_by_role('button',name='Tekrar dene').click();until("log.includes('retry4')")
        ev("t4.update({rows:[{a:'İSG',b:'01.12.2026'}]})");assert t4.locator('tbody tr').count()==1 and t4.locator('tbody .ui-state').count()==0 and t4.locator('tbody td').first.inner_text()=='İSG'
        ev("t4.state('loading')");ev("t4.state('clear')");assert t4.locator('tbody td').first.inner_text()=='İSG' and t4.get_attribute('aria-busy') is None
        ev("t4.update({rows:[]})");assert t4.locator('tbody .ui-state').inner_text()=='Henüz eğitim kaydı yok.'
        tt=p.evaluate("(()=>{const t=AidexaUI.table({caption:'Boş',columns:[{key:'a',label:'A'}]});return t.querySelector('tbody .ui-state').textContent})()");assert tt=='Kayıt bulunamadı.'
        assert ev("(()=>{try{AidexaUI.table({columns:[]});return false}catch(e){return e.message}})()")=='Tablo başlığı (caption) zorunludur.'
        # ================= FORM ALANI =================
        f=p.locator('#ff')
        note=f.locator(':scope>.ui-required-note');assert note.inner_text()=='Yalnız * işaretli alanlar zorunludur.' and ev("document.getElementById('ff').firstElementChild.className")=='ui-required-note'
        assert ev("AidexaUI.TEXT.requiredNote")=='Yalnız * işaretli alanlar zorunludur.' and 'requiredNote' not in ev("AidexaUI.PENDING") and 'required' in ev("AidexaUI.PENDING")
        ev("AidexaUI.requiredNote(document.getElementById('ff'))");assert f.locator('.ui-required-note').count()==1   # tekrar eklenmez
        # etiket for/id baglantisi ve erisilebilir ad ("*" okunmaz)
        for lab,role,typ in [('Ad','textbox','text'),('E-posta','textbox','email'),('Gün sayısı','spinbutton','number'),('Personel ara','searchbox','search'),('Açıklama','textbox',None),('Birim','combobox',None),('Bilgilerin doğru olduğunu onaylıyorum','checkbox','checkbox')]:
            c=f.get_by_role(role,name=lab,exact=True);assert c.count()==1 and c.get_attribute('type')==typ,(lab,c.count())   # erisilebilir ad tam etiket metni
            assert c.evaluate("e=>e.labels.length===1&&e.labels[0].htmlFor===e.id")
        assert f.get_by_label('Başlangıç tarihi').get_attribute('type')=='date' and f.get_by_label('Başlangıç tarihi').evaluate("e=>e.labels[0].htmlFor===e.id")
        assert f.get_by_role('textbox',name='Açıklama').evaluate('e=>e.tagName')=='TEXTAREA' and f.get_by_role('combobox',name='Birim',exact=True).evaluate('e=>e.tagName')=='SELECT'
        cb=f.get_by_role('checkbox',name='Bilgilerin doğru olduğunu onaylıyorum',exact=True);assert cb.get_attribute('type')=='checkbox' and cb.get_attribute('value')=='evet'
        name=f.get_by_role('textbox',name='Ad',exact=True);nw=f.locator('.ui-field').first
        assert name.get_attribute('required')=='' and nw.locator('label .ui-req').inner_text()=='*' and nw.locator('label .ui-req').get_attribute('aria-hidden')=='true'
        assert f.locator('.ui-field:has(input[name=email]) .ui-req').count()==0 and f.locator('[name=email]').get_attribute('required') is None
        assert f.locator('[name=count]').get_attribute('min')=='0' and f.locator('[name=count]').get_attribute('inputmode')=='numeric'
        assert [o for o in f.locator('[name=unit]').locator('option').all_inner_texts()]==['Seçiniz','Muhasebe','Satış','Kapalı birim'] and f.locator('select[name=unit] option[value="30"]').is_disabled()
        # ipucu aria-describedby; renk ve kontrast
        # Fluent Field (orta): etiket ustte 14/20 400, 4px aralik; denetim 32px, kose 4px; ipucu/hata 12/16
        assert [css('#ff .ui-field>label',k) for k in ('fontSize','lineHeight','fontWeight')]==['14px','20px','400'] and css('#ff .ui-field','rowGap')=='4px'
        assert nw.evaluate("w=>w.querySelector('input').getBoundingClientRect().top-w.querySelector('label').getBoundingClientRect().bottom")==4
        for sel in ('input[name=name]','input[name=start]','input[name=count]','select[name=unit]'):assert css('#ff '+sel,'height')=='32px' and css('#ff '+sel,'borderTopLeftRadius')=='4px',sel
        assert css('#ff .ss-trigger','height')=='32px' and css('#ff .ss-trigger','borderTopLeftRadius')=='4px'
        # Fluent erisilebilir alt kenar (colorNeutralStrokeAccessible karsiligi, 3:1 ustu)
        for sel in ('input[name=name]','select[name=unit]','.ss-trigger'):assert css('#ff '+sel,'borderBottomColor')=='rgb(102, 119, 138)' and css('#ff '+sel,'borderTopColor')=='rgb(82, 103, 129)',sel
        assert [css('#ff .ui-hint',k) for k in ('fontSize','lineHeight')]==['12px','16px'] and [css('#ff .ui-required-note',k) for k in ('fontSize','lineHeight')]==['12px','16px']
        hint=nw.locator('.ui-hint');assert hint.inner_text()=='Kimlik kartındaki gibi yazın.' and name.get_attribute('aria-describedby')==hint.get_attribute('id')
        assert css('#ff .ui-hint','color')=='rgb(74, 93, 115)' and css('#ff .ui-req','color')=='rgb(155, 67, 85)'
        # baslangic hatasi (error secenegi)
        reg=f.get_by_role('textbox',name='Sicil numarası',exact=True);rw=f.locator('.ui-field:has(input[name=reg])')
        assert reg.get_attribute('aria-invalid')=='true' and rw.locator('.ui-field-error').inner_text()=='Sicil numarası başka bir kayıtta kullanılıyor.' and reg.get_attribute('aria-describedby')==rw.locator('.ui-field-error').get_attribute('id')
        reg.fill('P1');assert reg.get_attribute('aria-invalid') is None and reg.get_attribute('aria-describedby') is None and rw.locator('.ui-field-error').is_hidden()
        # ---- gonderim: bos zorunlu alanlar; tarayici balonu yerine alan hatasi, ilk gecersiz alana odak ----
        p.locator('#send').click();p.wait_for_timeout(50)
        assert not any(x.startswith('submit:') for x in ev('log'))
        assert ev("document.activeElement.name")=='name'
        err=nw.locator('.ui-field-error')
        assert err.inner_text()=='Bu alan zorunludur.' and err.is_visible() and name.get_attribute('aria-invalid')=='true'
        assert name.get_attribute('aria-describedby').split()==[hint.get_attribute('id'),err.get_attribute('id')]
        assert [css('#ff .ui-field-error:not([hidden])',k) for k in ('fontSize','lineHeight')]==['12px','16px']
        assert css('#ff .ui-field-error:not([hidden])','color')=='rgb(155, 67, 85)' and css('#ff input[name=name]','borderTopColor')=='rgb(155, 67, 85)'
        for n in ['start','unit','consent']:assert f.locator(f'[name={n}]').get_attribute('aria-invalid')=='true',n
        assert f.locator('[name=email]').get_attribute('aria-invalid') is None and f.locator('[name=note]').get_attribute('aria-invalid') is None
        # duzeltince hata kalkar
        name.fill('Ayşe');assert name.get_attribute('aria-invalid') is None and err.is_hidden() and name.get_attribute('aria-describedby')==hint.get_attribute('id')
        # bicim hatasi tarayicinin kendi iletisini kullanir (yeni metin yok)
        f.locator('[name=email]').fill('abc');p.locator('#send').click();p.wait_for_timeout(50)
        em=f.locator('.ui-field:has([name=email]) .ui-field-error');assert em.inner_text() not in ('','Bu alan zorunludur.') and ev("document.activeElement.name")=='email'
        f.locator('[name=email]').fill('ayse@ornek.test');assert em.is_hidden()
        p.fill('[name=start]','2026-12-20');f.locator('[name=unit]').select_option('20');cb.check()
        assert all(f.locator(f'[name={n}]').get_attribute('aria-invalid') is None for n in ['start','unit','consent'])
        # ---- AidexaSelect: aranabilir select etiketle adlandirilir; hata ve odak gorunur dugmeye gecer ----
        tw=f.locator('.ui-field:has(select[name=title])');trig=tw.locator('button.ss-trigger')
        assert trig.count()==1 and trig.get_attribute('aria-label')=='Unvan' and tw.locator('select').get_attribute('aria-hidden')=='true'
        p.locator('#send').click();p.wait_for_timeout(50)
        assert not any(x.startswith('submit:') for x in ev('log'))
        assert ev("document.activeElement.classList.contains('ss-trigger')") and trig.get_attribute('aria-invalid')=='true'
        assert tw.locator('.ui-field-error').inner_text()=='Bu alan zorunludur.' and tw.locator('.ui-field-error').get_attribute('id') in trig.get_attribute('aria-describedby').split()
        assert css('#ff .ss-trigger','borderTopColor')=='rgb(155, 67, 85)'
        p.keyboard.press('Enter');p.locator('.ss-search').fill('müh');p.keyboard.press('ArrowDown');p.keyboard.press('Enter')
        assert tw.locator('select').input_value()=='Mühendis' and trig.get_attribute('aria-invalid') is None and tw.locator('.ui-field-error').is_hidden()
        # ---- A-28 "?" yardimi (helpKey) ----
        qw=f.locator('.ui-field:has(input[name=q])');q=qw.locator('input');hb=qw.get_by_role('button',name='Personel ara hakkında yardım')
        assert hb.count()==1 and hb.get_attribute('aria-expanded')=='false' and q.get_attribute('aria-labelledby')==qw.locator('.fh-text').get_attribute('id')
        assert f.get_by_role('searchbox',name='Personel ara',exact=True).count()==1   # "?" adi kirletmez
        pid=hb.get_attribute('aria-controls');assert pid in q.get_attribute('aria-describedby').split()
        hb.click();pop=p.locator('#'+pid);assert pop.is_visible() and pop.locator('.fh-what').inner_text().startswith('Unvan listesini unvan adı') and pop.locator('.fh-req').inner_text()=='İsteğe bağlı'
        p.keyboard.press('Escape');assert pop.is_hidden() and ev("document.activeElement.className")=='fh-btn'
        # ---- gecerli gonderim: cift gonderim korumasi korunur ----
        p.locator('#send').click();until("log.includes('submit:Ayşe')")
        assert f.get_attribute('aria-busy')=='true' and p.locator('#send').is_disabled() and p.locator('#send').inner_text()=='Kaydediliyor…'
        name.press('Enter');p.wait_for_timeout(50);assert ev("log.filter(x=>x.startsWith('submit:')).length")==1
        ev("gates.form()");until("!document.getElementById('ff').hasAttribute('aria-busy')")
        assert p.locator('#send').inner_text()=='Kaydet' and f.locator('[aria-invalid=true]').count()==0
        # ---- sunucu alan hatalari: alanlara yazilir, belge sirasinda ilk hatali alan odak alir ----
        name.fill('sunucu');p.locator('#send').click();until("log.includes('submit:sunucu')");ev("gates.form()")
        until("document.querySelector('#ff [name=email]').getAttribute('aria-invalid')==='true'")
        assert ev("document.activeElement.name")=='email' and em.inner_text()=='Bu e-posta başka bir kayıtta kullanılıyor.'
        assert f.locator('[name=count]').get_attribute('aria-invalid')=='true' and f.locator('.ui-field:has([name=count]) .ui-field-error').inner_text()=='Gün sayısı bakiyeyi aşıyor.'
        assert f.locator(':scope>.ui-state[data-ui-form-error]').count()==0   # iletisiz alan hatasi genel "baglanti" hatasi gostermez
        f.locator('[name=email]').fill('ayse2@ornek.test');assert em.is_hidden()   # sunucu hatasi ilk degisiklikte kalkar
        # yeni gonderimde onceki sunucu hatalari temizlenir
        name.fill('Ali');p.locator('#send').click();until("log.includes('submit:Ali')");assert f.locator('[aria-invalid=true]').count()==0;ev("gates.form()")
        # ---- onay kutusu: etikete tiklama kutuyu degistirir ----
        cw=f.locator('.ui-field-check');assert cw.locator(':scope>input+label').count()==1
        cw.locator('label').click();assert not cb.is_checked();cw.locator('label').click();assert cb.is_checked()
        # ---- odak halkasi ----
        name.focus();assert css('#ff input[name=name]','outlineWidth')=='3px' and css('#ff input[name=name]','outlineColor')=='rgb(60, 109, 168)'
        # ---- hatali kullanim ----
        assert ev("(()=>{try{AidexaUI.field({label:'Renk',type:'color'});return false}catch(e){return e.message}})()")=='Desteklenmeyen alan türü: color'
        assert ev("(()=>{try{AidexaUI.field({});return false}catch(e){return e.message}})()")=='Alan etiketi zorunludur.'
        # ---- yeni renk ciftlerinin kontrasti (metin 4.5:1, sinir 3:1) ----
        white=(255,255,255)
        pairs={'ipucu':(css('#ff .ui-hint','color'),white,4.5),'zorunlu isareti':(css('#ff .ui-req','color'),white,4.5),'not':(css('#ff .ui-required-note','color'),white,4.5),
               'alan metni':(css('#ff input[name=name]','color'),css('#ff input[name=name]','backgroundColor'),4.5),'tablo basligi':(css('#t1 thead th','color'),css('#t1 .ui-table','backgroundColor'),4.5),
               'tablo hucresi':(css('#t1 tbody td','color'),css('#t1 .ui-table','backgroundColor'),4.5),'siralama simgesi':(css('#t1 .ui-sort-ico','color'),white,3),
               'alan alt siniri':(css('#ff input[name=name]','borderBottomColor'),css('#ff input[name=name]','backgroundColor'),3),'odak halkasi':(css('#ff input[name=name]','outlineColor'),white,3)}
        ev("AidexaUI.fieldError(document.querySelector('#ff [name=name]'),'Örnek hata')")
        pairs['hata metni']=(css('#ff .ui-field-error:not([hidden])','color'),white,4.5);pairs['hatali alan siniri']=(css('#ff input[name=name]','borderTopColor'),css('#ff input[name=name]','backgroundColor'),3)
        for k,(fg,bg,need) in pairs.items():
            r=ratio(rgb(fg),rgb(bg) if isinstance(bg,str) else bg);assert r>=need,(k,fg,bg,round(r,2))
        assert ev("AidexaUI.clearFieldError(document.querySelector('#ff [name=name]')).control.getAttribute('aria-invalid')") is None
        assert not errors,errors;b.close()
    print('PASS: DS-03 tablo + form alanı: caption/scope, Türkçe ve sayısal sıralama (klavye, aria-sort, sunucu tarafı, çift tıklama), kaydırma bölgesi (odak, ad), boş/yükleniyor/hata; etiket bağı, zorunlu * ve not, ipucu/hata aria-describedby, aria-invalid, ilk geçersiz alana odak, sunucu alan hataları, çift gönderim, A-28 yardım, AidexaSelect, kontrast; eski tablo/etiket değişmez')
main()
