"""DS-03 / EXA-60 ortak bilesenler (ui-kit.js AidexaUI): eylem dugmeleri (kaydet/sil/vazgec/onayla/reddet/disa aktar/yenile/filtrele),
cift gonderim korumasi, onay penceresi (klavye, Esc, odak donusu), yetki (gizle/devre disi), yukleniyor/bos/hata durumu, sayfalama, KPI.
Gercek ui-kit.css/ui-kit.js dosyalari yonetim sayfasi CSP'siyle yuklenir; sentetik sayfa, HTTP/DB yok.
Ayrica merkezi --ui-* degiskenlerinin fabrika degerleri ve mevcut A-31 Ekle/Duzenle gorunumunun degismedigi dogrulanir."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
P='/panel/people-v1'
HTML='''<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>DS-03</title>
<link rel="stylesheet" href="/panel/people-v1/self-assets/ui-kit.css"><script defer src="/panel/people-v1/self-assets/ui-kit.js"></script><script defer src="/panel/people-v1/self-assets/ds03-fixture.js"></script></head>
<body><header><div><h1>Bileşen sınaması</h1></div></header><main>
<button id="legacyAdd">Yeni kayıt</button><button id="legacyEdit">Düzenle</button><button id="plain">Kapat</button><button id="marked" data-ui="export">Dışa aktar</button>
<div id="bar"></div><form id="f"><label>Ad <input name="name" required></label><button id="submit" type="submit">Kaydet</button></form>
<p id="st"></p><section id="region"></section><div id="pg"></div><div id="kpis" class="ui-kpis"></div></main></body></html>'''
# Fixture: CSP satir ici betige izin vermez; test yardimcilari harici dosyadan yuklenir.
FIXTURE='''window.log=[];window.gates={};
window.gate=name=>new Promise(r=>{gates[name]=r});
document.addEventListener('DOMContentLoaded',()=>{
 const U=window.AidexaUI,bar=document.getElementById('bar');
 for(const k of ['save','delete','cancel','approve','reject','export','refresh','filter'])bar.append(U.button(k,{onClick:async()=>{log.push(k);if(k==='save')await gate('save')}}));
 bar.append(U.button('delete',{label:'Kalıcı sil',allowed:false}));
 bar.append(U.button('delete',{label:'Unvanı sil',confirm:{item:'Unvan'},onClick:()=>log.push('delete-title')}));
 bar.append(U.button('approve',{label:'Yetkisiz onay',allowed:false,deniedMode:'disable',onClick:()=>log.push('denied-approve')}));
 bar.append(U.button('refresh',{label:'Hatalı yenile',onClick:()=>{throw new Error('Sunucu yanıt vermedi.')}}));
 document.addEventListener('aidexa-ui-error',e=>log.push('error:'+e.detail.message));
 U.bindForm(document.getElementById('f'),async fd=>{log.push('submit:'+fd.get('name'));await gate('form');if(fd.get('name')==='hata')throw new Error('Kayıt reddedildi.')},{busyText:'Kaydediliyor…'});
 window.pg=U.pager({page:1,hasMore:true,onChange:async p=>{log.push('page:'+p);await gate('page');return p<3?undefined:false}});document.getElementById('pg').append(pg);
 const k=document.getElementById('kpis');k.append(U.kpi({label:'Kalan izin',value:12,hint:'gün'}),U.kpi({label:'Bekleyen',value:null}));
});'''
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or '/usr/bin/chromium',args=['--no-sandbox']);errors=[]
        ctx=b.new_context(viewport={'width':1280,'height':900});p=ctx.new_page()
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        def handler(route):
            u=urlparse(route.request.url).path;h={'Content-Security-Policy':CSP}
            if u==P+'/admin/ds03':return route.fulfill(status=200,content_type='text/html; charset=utf-8',headers=h,body=HTML)
            if u==P+'/self-assets/ds03-fixture.js':return route.fulfill(status=200,content_type='text/javascript',headers=h,body=FIXTURE)
            name=u.rsplit('/',1)[-1]
            if u.startswith(P+'/self-assets/') and (s/name).is_file():return route.fulfill(status=200,content_type='text/css' if name.endswith('.css') else 'text/javascript',headers=h,body=(s/name).read_text())
            if marka_fixture.sun(route): return
            route.fulfill(status=404,body='')
        p.route('https://portal.test/**',handler);p.goto('https://portal.test'+P+'/admin/ds03');p.wait_for_function('window.pg');p.wait_for_timeout(300)  # .15s gecis animasyonu biter
        css=lambda sel,prop:p.locator(sel).first.evaluate('(e,k)=>getComputedStyle(e)[k]',prop)
        # ---- merkezi degiskenler: 18.12.2026 kararlari ; düğme renkleri KAR-054 (--ui-btn, --ui-sil) ----
        v=p.evaluate("['--ui-blue','--ui-blue-hover','--ui-line','--ui-text','--ui-focus','--ui-on-blue','--ui-surface','--ui-surface-hover','--ui-line-strong','--ui-muted','--ui-danger','--ui-danger-line','--ui-danger-bg','--ui-blue-pressed','--ui-radius-control'].map(k=>getComputedStyle(document.documentElement).getPropertyValue(k).trim())")
        assert v==['#315f97','#29507f','#cbd4de','#34475d','#3c6da8','#fff','#fff','#f0f5fc','#7a9ac2','#66778a','#dc2626','#e3b9c2','#fbf1f3','#23446d','8px'],v
        # ---- mevcut A-31 davranisi korunur; data-ui olmayan dugme etkilenmez ----
        assert 'btn-add' in p.locator('#legacyAdd').get_attribute('class') and css('#legacyAdd','backgroundColor')=='rgb(29, 99, 237)' and css('#legacyAdd','color')=='rgb(255, 255, 255)'
        assert 'btn-edit' in p.locator('#legacyEdit').get_attribute('class') and css('#legacyEdit','backgroundColor')=='rgb(255, 255, 255)' and css('#legacyEdit','borderTopColor')=='rgb(29, 99, 237)'
        assert p.locator('#plain').get_attribute('class') is None and p.locator('#plain svg').count()==0
        assert p.locator('#submit').get_attribute('class') is None   # "Kaydet" metni tek basina dugmeyi donusturmez (yalniz data-ui ile)
        # ---- eylem dugmeleri: Turkce metin, ikon, varyant renkleri ----
        bar=p.locator('#bar');names=bar.locator('button:visible').all_inner_texts()
        assert [n.strip() for n in names]==['Kaydet','Sil','Vazgeç','Onayla','Reddet','Dışa aktar','Yenile','Filtrele','Unvanı sil','Yetkisiz onay','Hatalı yenile'],names
        assert bar.locator('button:visible svg.ui-ico[aria-hidden=true]').count()==11
        assert 'btn-secondary' in p.locator('#marked').get_attribute('class') and p.locator('#marked svg.ui-ico').count()==1
        save=bar.get_by_role('button',name='Kaydet',exact=True);delete=bar.get_by_role('button',name='Sil',exact=True)
        assert css('#bar [data-ui=save]','backgroundColor')=='rgb(29, 99, 237)' and css('#bar [data-ui=save]','color')=='rgb(255, 255, 255)'
        assert css('#bar [data-ui=delete]','color')=='rgb(255, 255, 255)' and css('#bar [data-ui=delete]','backgroundColor')=='rgb(220, 38, 38)' and css('#bar [data-ui=delete]','borderTopColor')=='rgb(220, 38, 38)'
        assert css('#bar [data-ui=cancel]','backgroundColor')=='rgb(255, 255, 255)' and css('#bar [data-ui=cancel] svg','color')=='rgb(29, 99, 237)'
        # ---- cift gonderim korumasi ----
        save.click();p.wait_for_function("log.includes('save')")
        assert save.get_attribute('aria-busy')=='true' and save.is_disabled()
        save.evaluate('e=>{e.disabled=false;e.click();e.click()}')   # devre disi birakma atlatilsa bile ikinci calisma yok
        p.evaluate("gates.save()");p.wait_for_function("!document.querySelector('#bar [data-ui=save]').hasAttribute('aria-busy')")
        assert p.evaluate("log.filter(x=>x==='save').length")==1 and not save.is_disabled()
        # ---- onay penceresi: sil; Vazgec odakta, Esc iptal, odak geri doner ----
        delete.click();dlg=p.locator('dialog.ui-dialog');dlg.wait_for()
        assert p.evaluate("document.querySelector('dialog.ui-dialog').open") and dlg.get_by_role('heading').inner_text()=='Kayıt silinsin mi?'
        assert dlg.locator('.ui-dialog-body').inner_text()=='Bu işlem geri alınamaz.'   # KAR-021: soru başlık + "Bu işlem geri alınamaz."
        assert [x.strip() for x in dlg.locator('button').all_inner_texts()]==['Vazgeç','Sil'] and dlg.get_by_role('button',name='Tamam').count()==0
        assert p.evaluate("document.activeElement.textContent.trim()")=='Vazgeç'
        assert dlg.get_attribute('aria-labelledby') and dlg.get_attribute('aria-describedby')
        p.keyboard.press('Escape');assert dlg.count()==0 and 'delete' not in p.evaluate('log')
        p.wait_for_function("document.activeElement&&document.activeElement.dataset.ui==='delete'")
        # klavye: Tab ile Sil'e gec, Enter onaylar
        p.keyboard.press('Enter');dlg.wait_for();p.keyboard.press('Tab');assert p.evaluate("document.activeElement.textContent.trim()")=='Sil'
        p.keyboard.press('Enter');p.wait_for_function("log.includes('delete')");assert dlg.count()==0
        # Vazgec dugmesi iptal eder; reddet de onay ister
        bar.get_by_role('button',name='Reddet',exact=True).click();dlg.wait_for();assert dlg.get_by_role('heading').inner_text()=='Kayıt reddedilsin mi?' and dlg.get_attribute('aria-describedby') is None
        dlg.get_by_role('button',name='Vazgeç').click();assert dlg.count()==0 and 'reject' not in p.evaluate('log')
        # oge adli silme basligi: "[Oge] silinsin mi?"
        bar.get_by_role('button',name='Unvanı sil').click();dlg.wait_for();assert dlg.get_by_role('heading').inner_text()=='Unvan silinsin mi?'
        assert [x.strip() for x in dlg.locator('button').all_inner_texts()]==['Vazgeç','Unvanı sil'];dlg.get_by_role('button',name='Unvanı sil').click();p.wait_for_function("log.includes('delete-title')")
        # onay gerektirmeyen eylemler dogrudan calisir
        for n in ['Vazgeç','Onayla','Dışa aktar','Yenile','Filtrele']:bar.get_by_role('button',name=n,exact=True).click()
        p.wait_for_function("['cancel','approve','export','refresh','filter'].every(k=>log.includes(k))")
        # ---- yetki ----
        hidden=bar.locator('button',has_text='Kalıcı sil');assert hidden.count()==1 and hidden.is_hidden() and hidden.get_attribute('data-ui-denied')=='true'
        den=bar.get_by_role('button',name='Yetkisiz onay');assert den.is_disabled() and den.get_attribute('aria-disabled')=='true' and den.get_attribute('title')=='Bu işlem için yetkiniz yok.'
        den.evaluate('e=>{e.disabled=false;e.click()}');p.wait_for_timeout(50);assert 'denied-approve' not in p.evaluate('log')
        p.evaluate("AidexaUI.permit([...document.querySelectorAll('#bar button')].find(b=>b.textContent.includes('Yetkisiz')),true)")
        assert den.get_attribute('aria-disabled') is None and den.get_attribute('title') is None and den.get_attribute('data-ui-denied') is None
        den.click();p.wait_for_function("log.includes('denied-approve')")
        # ---- hata olayi: islenmemis hata yok, aidexa-ui-error yayinlanir ----
        bar.get_by_role('button',name='Hatalı yenile').click();p.wait_for_function("log.includes('error:Sunucu yanıt vermedi.')")
        # ---- form: dogrulama, cift gonderim, mesgul metni, hata alani ----
        p.locator('#submit').click();assert not any(x.startswith('submit:') for x in p.evaluate('log'))   # zorunlu alan bos: gonderilmez
        p.fill('input[name=name]','Ayşe');p.locator('#submit').click();p.wait_for_function("log.includes('submit:Ayşe')")
        assert p.locator('#f').get_attribute('aria-busy')=='true' and p.locator('#submit').is_disabled() and p.locator('#submit').inner_text()=='Kaydediliyor…'
        p.locator('input[name=name]').press('Enter');p.wait_for_timeout(50)
        assert p.evaluate("log.filter(x=>x.startsWith('submit:')).length")==1
        p.evaluate("gates.form()");p.wait_for_function("!document.getElementById('f').hasAttribute('aria-busy')")
        assert p.locator('#submit').inner_text()=='Kaydet' and not p.locator('#submit').is_disabled()
        p.fill('input[name=name]','hata');p.locator('#submit').click();p.wait_for_function("window.gates.form&&log.filter(x=>x==='submit:hata').length===1");p.evaluate("gates.form()")
        err=p.locator('#f .ui-state[data-ui-form-error]');err.wait_for();assert err.inner_text()=='Kayıt reddedildi.' and err.get_attribute('role')=='alert' and css('#f .ui-state','color')=='rgb(220, 38, 38)'
        p.fill('input[name=name]','Ali');p.locator('#submit').click();p.wait_for_function("log.includes('submit:Ali')");assert err.inner_text()=='';p.evaluate("gates.form()")
        # ---- durumlar ----
        p.evaluate("AidexaUI.state(document.getElementById('st'),'loading',{region:document.getElementById('region')})")
        st=p.locator('#st');assert st.inner_text()=='Yükleniyor…' and st.get_attribute('role')=='status' and p.locator('#region').get_attribute('aria-busy')=='true'
        p.evaluate("AidexaUI.state(document.getElementById('st'),'empty',{region:document.getElementById('region')})")
        assert st.inner_text()=='Kayıt bulunamadı.' and p.locator('#region').get_attribute('aria-busy') is None and st.get_attribute('data-ui-state')=='empty'
        p.evaluate("AidexaUI.state(document.getElementById('st'),'error',{onRetry:()=>log.push('retry')})")
        assert st.get_attribute('role')=='alert' and st.inner_text().startswith('İşlem tamamlanamadı. Bağlantınızı kontrol edip tekrar deneyin.') and css('#st','color')=='rgb(220, 38, 38)'
        st.get_by_role('button',name='Tekrar dene').click();p.wait_for_function("log.includes('retry')")
        p.evaluate("AidexaUI.state(document.getElementById('st'),'clear')");assert st.inner_text()=='' and st.get_attribute('data-ui-state') is None
        # ---- sayfalama ----
        pg=p.locator('#pg nav.pager.ui-pager');assert pg.get_attribute('aria-label')=='Sayfalama'
        prev=pg.get_by_role('button',name='Önceki');nxt=pg.get_by_role('button',name='Sonraki');info=pg.locator('.ui-pager-info')
        assert prev.locator('svg').count()==1 and nxt.locator('svg').count()==1  # EXA-62: pager okları simgeli (her düğmede SVG)
        assert info.inner_text()=='Sayfa 1' and prev.is_disabled() and not nxt.is_disabled() and info.get_attribute('aria-live')=='polite'
        nxt.click();p.wait_for_function("log.includes('page:2')");assert prev.is_disabled() and nxt.is_disabled() and pg.get_attribute('aria-busy')=='true'
        nxt.evaluate('e=>{e.disabled=false;e.click()}');p.evaluate("gates.page()");p.wait_for_function("!document.querySelector('#pg nav').hasAttribute('aria-busy')")
        assert info.inner_text()=='Sayfa 2' and p.evaluate("log.filter(x=>x.startsWith('page:')).length")==1 and not prev.is_disabled()
        nxt.click();p.wait_for_function("log.includes('page:3')");p.evaluate("gates.page()");p.wait_for_function("!document.querySelector('#pg nav').hasAttribute('aria-busy')")
        assert info.inner_text()=='Sayfa 2'   # onChange false dondururse sayfa degismez
        p.evaluate("pg.update({page:3,hasMore:false})");assert info.inner_text()=='Sayfa 3' and nxt.is_disabled()
        p.evaluate("pg.update({page:2,total:4})");assert info.inner_text()=='Sayfa 2 / 4' and not nxt.is_disabled()
        prev.focus();p.keyboard.press('Enter');p.wait_for_function("log.includes('page:1')");p.evaluate("gates.page()");p.wait_for_function("!document.querySelector('#pg nav').hasAttribute('aria-busy')")
        assert (info.inner_text(),p.evaluate("document.activeElement.textContent"))==('Sayfa 1 / 4','Sonraki'),(info.inner_text(),p.evaluate("document.activeElement.outerHTML"))   # devre disi kalan dugmeden odak kaybolmaz
        # ---- KPI ----
        k=p.locator('#kpis .ui-kpi');assert k.count()==2 and k.first.get_attribute('role')=='group' and k.first.get_attribute('aria-label')=='Kalan izin'
        assert k.first.locator('strong').inner_text()=='12' and k.nth(1).locator('strong').inner_text()=='—' and css('#kpis .ui-kpi strong','fontSize')=='28px'
        # ---- bilinmeyen eylem acik hata verir ----
        assert p.evaluate("(()=>{try{AidexaUI.button('yok');return false}catch(e){return e.message}})()")=='Bilinmeyen eylem: yok'
        assert not errors,errors;b.close()
    print('PASS: DS-03 ortak bileşenler: 8 eylem düğmesi (Türkçe, ikon, renk), çift gönderim, onay penceresi (Esc/Tab/Enter, odak), yetki gizle/devre dışı, form doğrulama + hata, durumlar, sayfalama, KPI; A-31 ve fabrika değişkenleri korunur')
main()
