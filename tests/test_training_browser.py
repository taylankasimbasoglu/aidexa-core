"""A-30/A-37: Eğitim ve Yetkinlik Yönetimi ekranı — gerçek HTML/JS/CSS ve yönetim CSP'si; API sentetik fetch ile taklit edilir (HTTP/DB değil).
Kapsam: katalog gruplu aranabilir seçim + listede yoksa ekle (grup zorunlu, Türkçe sıralı), 3 yolla katılımcı ekleme, toplu Katıldı, aktarım özeti, kayıt yükü, yardım (?) kapsamı, katalog yönetimi (birleştir/sil/düzenle)."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
P='/panel/people-v1'
MOCK='''()=>{window.writes=[];window.reqs=[];if(!crypto.randomUUID)crypto.randomUUID=()=>'00000000-0000-4000-8000-000000000001';
const G=[{id:'g1',name:'Afet ve Acil Durum Yönetimi',sort_order:0,active:true},{id:'g2',name:'İnsan Kaynakları',sort_order:0,active:true},{id:'g9',name:'Aktarılan',sort_order:90,active:true}];
const I=(id,name,g,used,active=true,merged=null)=>({id,name,group_id:g,group_name:G.find(x=>x.id===g).name,active,merged_into:merged,version:1,used_count:used});
window.TR=[I('t2','Afet Psikolojisi','g1',0),I('t1','Deprem Farkındalığı','g1',3),I('t3','Özlük İşlemleri','g2',1),I('t4','Eski Eğitim','g2',0,false)];
window.CO=[I('c1','Bilgi Güvenliği','g1',2)];
const PEOPLE=[{subject:'k1',registry_no:'P3407001',first_name:'Ayşe',last_name:'Yılmaz',active:true,account_type:'staff',unit:'Yardım Hizmetleri',unit_id:'u2'},{subject:'k2',registry_no:'P3407002',first_name:'Can',last_name:'Demir',active:true,account_type:'staff',unit:'Yardım Hizmetleri',unit_id:'u2'},{subject:'k3',registry_no:'P0034001',first_name:'Eda',last_name:'Şen',active:true,account_type:'staff',unit:'Genel Müdürlük',unit_id:'u1'}];
const U=(id,name,p)=>({id,code:id,name,parent_id:p,active:true,version:1,unit_type:null});
const UNITS=[U('u1','Genel Müdürlük',null),U('u2','Yardım Hizmetleri','u3'),U('u3','Antalya Temsilciliği',null)];
let n=0;
window.fetch=async(url,opt={})=>{const full=String(url),path=full.split('?')[0];let j={items:[]};reqs.push([opt.method||'GET',full]);
 if(opt.method&&opt.method!=='GET'){const body=JSON.parse(opt.body);writes.push([path,opt.method,body]);
  if(path.endsWith('/admin/trainings')&&opt.method==='POST'){j={created:true,id:'t9'+(n++),name:body.name,groupId:body.groupId};TR.push(I(j.id,body.name,body.groupId,0))}
  else if(path.endsWith('/training-lookup/registry'))j={matched:[{subject:'k1',registry_no:'P3407001',first_name:'Ayşe',last_name:'Yılmaz',unit:'Yardım Hizmetleri'}],inactive:[{registryNo:'P1111111',name:'Pasif Kişi',reason:'x'}],notFound:[{registryNo:'P9999999',reason:'Bulunamadı'}],duplicatesIgnored:1};
  else if(path.includes('/training-sessions/'))j={id:'s1',ref:'EG-2026-0001',version:1,created:2,updated:0,absent:1,removed:0};
  else if(path.endsWith('/merge'))j={moved:3,deactivatedDuplicates:0,targetId:body.targetId};
  else j={ok:true}}
 else if(path.endsWith('/context'))j={csrf:'test-admin-csrf-1234'};
 else if(path.endsWith('/admin/people'))j={items:PEOPLE};
 else if(path.endsWith('/admin/units'))j={items:UNITS};
 else if(path.endsWith('/admin/trainings'))j=full.includes('all=1')?{groups:G,items:TR}:{groups:G,items:TR.filter(t=>t.active)};
 else if(path.endsWith('/admin/competencies'))j=full.includes('all=1')?{groups:G,items:CO}:{groups:G,items:CO};
 else if(path.endsWith('/training-lookup/unit'))j={items:[PEOPLE[0],PEOPLE[1]].map(x=>({...x}))};
 else if(path.endsWith('/training-sessions/s1'))j={id:'s1',ref:'EG-2026-0001',version:2,training_id:'t1',started:'2026-11-02',ended:'2026-11-03',hours:8,trainer:'AFAD',venue_type:'online',venue:'',certificate_given:true,validity_months:24,description:'',participants:[{subject:'k1',attendance:'attended',hours:8,cert_no:'',score:null,first_name:'Ayşe',last_name:'Yılmaz',registry_no:'P3407001',unit:'YH'}]};
 else if(path.endsWith('/training-sessions'))j={items:[{id:'s1',ref:'EG-2026-0001',training_name:'Deprem Farkındalığı',group_name:'Afet ve Acil Durum Yönetimi',started:'2026-11-02',ended:'2026-11-03',hours:8,trainer:'AFAD',attended:2,partial:0,absent:1}],page:1,hasMore:false};
 else if(path.endsWith('/training-report'))j={truncated:false,items:[{name:'Ayşe Yılmaz',registry_no:'P3407001',unit:'Yardım Hizmetleri',training_name:'=Deprem',group_name:'g',started:'2026-11-02',ended:'2026-11-03',ref:'EG-2026-0001',attendance:'attended',hours:8,cert_no:'',score:null}],personTotals:[{subject:'k1',name:'Ayşe Yılmaz',registryNo:'P3407001',unit:'Yardım Hizmetleri',hours:8,sessions:1,absent:0}],unitTotals:[{unitId:'u2',unit:'Yardım Hizmetleri',hours:8,people:1,sessions:1}]};
 return {ok:true,status:200,json:async()=>structuredClone(j)}}}'''
def open_page(b,errors):
    ctx=b.new_context(viewport={'width':1440,'height':1000},accept_downloads=True);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    def handler(route):
        u=urlparse(route.request.url).path
        if u==P+'/admin/training-ui':return route.fulfill(status=200,content_type='text/html; charset=utf-8',headers={'Content-Security-Policy':CSP},body=(s/'training.html').read_text())
        name=u.rsplit('/',1)[-1]
        if u.startswith(P+'/ui/') and (s/name).is_file():return route.fulfill(status=200,content_type='text/css' if name.endswith('.css') else 'text/javascript',headers={'Content-Security-Policy':CSP},body=(s/name).read_text())
        route.fulfill(status=404,body='')
    p.route('https://portal.test/**',handler);p.add_init_script('('+MOCK+')()');p.goto('https://portal.test'+P+'/admin/training-ui');p.locator('#tabs button').first.wait_for();return p
def ss(p,name):return p.locator('.ss:has(select[name=%s])'%name)
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        p=open_page(b,errors);p.locator('form select[name=training]').wait_for(state='attached')
        assert p.locator('#tabs button').all_inner_texts()==['Eğitim girişi','Oturumlar ve rapor','Eğitimler','Yetkinlikler'] and 'Ayarlar ve Tanımlar' in p.locator('#tabs').inner_text()
        assert p.locator('nav.ui-crumb').count()==1 and p.locator('a.ui-back').count()==1  # geri düğmesi + ekmek kırıntısı
        # --- yardım (?) kapsamı: etiketli her alan ---
        miss=p.evaluate("()=>[...document.querySelectorAll('label')].filter(l=>l.querySelectorAll('input:not([type=hidden]),select,textarea').length===1&&l.querySelector('[name],[id]')&&!l.querySelector('.fh-btn')).map(l=>l.textContent.trim())");assert not miss,miss
        # --- katalog seçimi: gruplu, aranabilir, Türkçe sıralı; listede yoksa ekle (grup zorunlu) ---
        t=ss(p,'training');t.locator('button.ss-trigger').click();pop=t.locator('.ss-pop')
        assert pop.locator('li.ss-group').all_inner_texts()==['Afet ve Acil Durum Yönetimi','İnsan Kaynakları'],pop.locator('li.ss-group').all_inner_texts()  # Aktarılan boş: gizli
        assert pop.locator('li.ss-opt').all_inner_texts()[1:4]==['Afet Psikolojisi','Deprem Farkındalığı','Özlük İşlemleri']
        pop.locator('input.ss-search').fill('Zeka Eğitimi');pop.locator('li.ss-add').click()
        assert 'eğitim grubunu seçin' in pop.locator('.ss-addpanel').inner_text()
        pop.locator('.ss-addok').click();assert 'zorunludur' in pop.locator('.ss-err').inner_text()  # grup seçmeden eklenemez
        pop.locator('select.ss-addgroup').select_option('İnsan Kaynakları');pop.locator('.ss-addok').click()
        assert p.locator('select[name=training] option:checked').inner_text()=='Zeka Eğitimi' and p.evaluate("writes.at(-1)[2]")=={'name':'Zeka Eğitimi','groupId':'g2'}
        opts=p.locator('select[name=training] optgroup[label="İnsan Kaynakları"] option').all_inner_texts();assert opts==['Özlük İşlemleri','Zeka Eğitimi'],opts  # alfabetik konuma yerleşti
        t.locator('button.ss-trigger').click();pop.locator('input.ss-search').fill('deprem');pop.locator('li.ss-opt').first.click()
        assert p.locator('select[name=training]').input_value()=='t1'
        # --- oturum alanları ---
        p.fill('input[name=started]','2026-11-02');p.fill('input[name=ended]','2026-11-03');p.fill('input[name=hours]','8');p.fill('input[name=trainer]','AFAD Antalya')
        def badge(name):
            b=p.locator('[name='+name+']').locator('xpath=ancestor::label').locator('.fh-btn')
            return p.locator('#'+b.get_attribute('aria-controls')+' .fh-req').inner_text()
        assert p.locator('input[name=validityMonths]').is_disabled() and badge('validityMonths')=='Bu işlemde kullanılmaz'
        assert badge('venue')=='Zorunlu'
        p.check('input[name=certificateGiven]');assert p.locator('input[name=validityMonths]').is_enabled() and badge('validityMonths')=='İsteğe bağlı';p.fill('input[name=validityMonths]','24')
        p.select_option('select[name=venueType]','online');assert not p.locator('input[name=venue]').evaluate('e=>e.required') and badge('venue')=='İsteğe bağlı'
        # --- katılımcı: 1) tek tek ---
        pk=ss(p,'personPick');pk.locator('button.ss-trigger').click();pk.locator('input.ss-search').fill('P0034001');pk.locator('li.ss-opt').first.click()
        assert p.locator('tbody tr').count()==1 and 'Eda Şen' in p.locator('tbody').inner_text()
        pk.locator('button.ss-trigger').click();pk.locator('input.ss-search').fill('P0034001');pk.locator('li.ss-opt').first.click();assert p.locator('tbody tr').count()==1 and 'zaten listede' in p.locator('#notice').inner_text()  # tekrar yok
        # 2) birimden (alt birimler dahil)
        us=ss(p,'unitPick');us.locator('button.ss-trigger').click();us.locator('input.ss-search').fill('Antalya');us.locator('li.ss-opt').first.click()
        assert p.locator('select[name=unitPick] option:checked').inner_text()=='Antalya Temsilciliği';assert p.locator('input[name=unitSub]').is_checked()
        p.get_by_role('button',name='Birimdekileri ekle').click();p.wait_for_function("document.querySelectorAll('tbody tr').length==3")
        assert any('unit_id=u3&sub=1' in r[1] for r in p.evaluate('reqs'))
        # 3) sicil yapıştır: eşleşen zaten listede; pasif ve bulunamayan ayrı gösterilir
        p.fill('textarea[name=registryPaste]','P3407001 P1111111\nP9999999');p.get_by_role('button',name='Eşleştir ve ekle').click();p.locator('.lookup .error').first.wait_for()
        txt=p.locator('.lookup').inner_text();assert '0 kişi eklendi (1 zaten' in txt and 'P1111111' in txt and 'P9999999' in txt and p.locator('tbody tr').count()==3
        # sütun yardımı + toplu katılım
        assert p.locator('thead .fh-btn').count()==4
        p.get_by_role('button',name='Tümü Katıldı').click();assert p.locator('tbody select').evaluate_all("l=>l.map(x=>x.value)")==['attended']*3
        # kişi bazlı: biri katılmadı, biri kısmen (süre zorunlu), sertifika no
        rows=p.locator('tbody tr');rows.nth(0).locator('select').select_option('absent');assert rows.nth(0).locator('input').first.is_disabled()
        rows.nth(1).locator('select').select_option('partial');p.get_by_role('button',name='Kaydet ve dosyalara aktar').click();assert rows.nth(1).locator('input').first.evaluate('e=>!e.validity.valid')  # kısmen: süre zorunlu, tarayıcı gönderimi durdurur
        assert p.locator('.preview').count()==0
        duration=rows.nth(1).locator('input').first
        duration.fill('0.30');assert duration.evaluate('e=>e.validity.stepMismatch')
        p.get_by_role('button',name='Kaydet ve dosyalara aktar').click();assert p.locator('.preview').count()==0
        duration.fill('0.25');assert duration.evaluate('e=>e.validity.valid')
        duration.fill('3.5')
        hours=p.locator('input[name=hours]');hours.fill('8.10');assert hours.evaluate('e=>e.validity.stepMismatch')
        p.get_by_role('button',name='Kaydet ve dosyalara aktar').click();assert p.locator('.preview').count()==0
        assert p.evaluate("writes.filter(w=>w[0].includes('training-sessions')).length")==0
        hours.fill('8');assert hours.evaluate('e=>e.validity.valid')
        rows.nth(2).locator('input').nth(1).fill('SRT-1');rows.nth(2).locator('input').nth(2).fill('90')
        p.get_by_role('button',name='Kaydet ve dosyalara aktar').click();prev=p.locator('.preview').inner_text();assert '2 kişiye aktarılacak, 1 kişi katılmadı' in prev and '1 kişi için sertifika numarası girilmedi' in prev,prev
        assert p.evaluate("writes.filter(w=>w[0].includes('training-sessions')).length")==0  # onay öncesi yazma yok
        p.get_by_role('button',name='Onayla ve dosyalara aktar').click();p.wait_for_function("writes.some(w=>w[0].includes('training-sessions'))")
        body=p.evaluate("writes.find(w=>w[0].includes('training-sessions'))[2]")
        assert body['trainingId']=='t1' and body['hours']==8 and body['validityMonths']==24 and body['certificateGiven'] is True and body['version'] is None and body['venueType']=='online'
        assert sorted(x['attendance'] for x in body['participants'])==['absent','attended','partial'] and sum(1 for x in body['participants'] if x.get('certNo')=='SRT-1' and x.get('score')==90)==1 and sum(1 for x in body['participants'] if x.get('hours')==3.5)==1
        assert all('certNo' not in x and 'score' not in x for x in body['participants'] if x['attendance']=='absent')
        assert 'EG-2026-0001' in p.locator('#notice').inner_text() and 'düzenle' in p.locator('h2').first.inner_text()  # kayıttan sonra oturum düzenleme modunda açılır
        # --- oturumlar ve rapor ---
        p.get_by_role('button',name='Oturumlar ve rapor').click();p.locator('table').first.wait_for();assert 'EG-2026-0001' in p.locator('tbody').first.inner_text()
        p.get_by_role('button',name='Önizle').click();p.locator('h3',has_text='Kişi başına').wait_for();assert p.locator('table').count()>=4
        with p.expect_download() as d:p.get_by_role('button',name='Excel').click()
        path=d.value.path();data=Path(path).read_text(encoding='utf-8');assert data.startswith('﻿"Kim hangi eğitime katıldı"') and '"\'=Deprem"' in data and 'Birim başına toplam saat' in data  # BOM, ; ayraç, formül enjeksiyonu önlenir
        # --- katalog yönetimi ---
        p.get_by_role('button',name='Eğitimler',exact=True).click();p.locator('h2',has_text='Ayarlar ve Tanımlar › Eğitimler').wait_for()
        rows=p.locator('tbody tr').all_inner_texts();assert len(rows)>=4 and any('Eski Eğitim' in r and 'Pasif' in r for r in rows)
        p.fill('input[name=catQuery]','özlük');assert p.locator('tbody tr').count()==1
        p.fill('input[name=catQuery]','');p.select_option('select[name=catGroupFilter]','g2')
        assert not any('Deprem' in r for r in p.locator('tbody tr').all_inner_texts())
        p.select_option('select[name=catGroupFilter]','')
        # kullanılan öğede Sil yok, kullanılmayanda var
        r=p.locator('tbody tr',has_text='Deprem Farkındalığı');assert r.get_by_role('button',name='Sil').count()==0 and r.get_by_role('button',name='Birleştir').count()==1
        assert p.locator('tbody tr',has_text='Afet Psikolojisi').get_by_role('button',name='Sil').count()==1
        r.get_by_role('button',name='Birleştir').click();p.locator('form select[name=target]').wait_for(state='attached');p.select_option('select[name=target]','t2')
        p.on('dialog',lambda d:d.accept());p.get_by_role('button',name='Birleştir',exact=True).last.click();p.wait_for_function("writes.some(w=>w[0].endsWith('/t1/merge'))")
        assert p.evaluate("writes.at(-1)[2]")=={'targetId':'t2','version':1} and '3 kayıt hedefe taşındı' in p.locator('#notice').inner_text()
        p.get_by_role('button',name='Yeni eğitim').click();p.fill('input[name=name]','Yeni Katalog Eğitimi');p.select_option('select[name=group]','g1');p.get_by_role('button',name='Kaydet',exact=True).click()
        p.wait_for_function("writes.some(w=>w[2].name==='Yeni Katalog Eğitimi')");assert p.evaluate("writes.at(-1)")[2]=={'name':'Yeni Katalog Eğitimi','groupId':'g1'}
        p.get_by_role('button',name='Yetkinlikler',exact=True).click();p.locator('h2',has_text='Yetkinlikler').first.wait_for();assert 'Bilgi Güvenliği' in p.locator('tbody').inner_text()
        assert not errors,errors;b.close();print('PASS: eğitim girişi (3 yol, toplu, özet, yük), oturum listesi/rapor/Excel, katalog yönetimi, gruplu aranabilir seçim + ekle, yardım kapsamı')
if __name__=='__main__':main()
