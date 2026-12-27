"""Browser contract test with simulated fetch API, not a database acceptance test."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json
root=Path(__file__).resolve().parents[1]; static=root/'aidexa_people/static'
with sync_playwright() as w:
    b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); p=b.new_page(viewport={'width':1440,'height':900}); errors=[]; p.on('pageerror',lambda e:errors.append(str(e)))
    # Ornek ailede 28 Aralik dogum gunu var: kutlama penceresi o gun acilir ve dugmenin ustunu orter. Gun sabitlenir, pencere ayrica denenir.
    v10=(root/'ui/AIDEXA-V10-Logo-Birlesik-Prototip.html').read_text()
    k=b.new_page();k.on('pageerror',lambda e:errors.append(str(e)));k.clock.set_fixed_time('2026-12-28T09:00:00Z');k.set_content(v10);k.locator('#specialDialog[open]').wait_for();assert 'Deniz' in k.locator('#specialMessages').inner_text();k.locator('#celebrationContinue').click();k.locator('#specialDialog').wait_for(state='hidden');k.close()
    p.clock.set_fixed_time('2026-12-10T09:00:00Z')
    p.set_content(v10);assert not p.locator('#specialDialog').is_visible();p.locator('header.top .brand img').wait_for();assert p.locator('header.top .brand img').evaluate('(x)=>x.complete&&x.naturalWidth===256');p.locator('#goWork').click(); logo=p.frame_locator('#workFrame').locator('.brandmark img');logo.wait_for();assert logo.evaluate('(x)=>x.complete&&x.naturalWidth===256')
    print('PASS: original PNG decoded in both pages')
    p=b.new_page(viewport={'width':1440,'height':900});p.on('pageerror',lambda e:errors.append(str(e)))
    # Localhost navigation is blocked by this environment. Test DOM + fetch contract via set_content.
    html=(static/'self-leave.html').read_text().replace('<link rel="stylesheet" href="/panel/people-v1/self-assets/self-leave.css">','<style>'+(static/'self-leave.css').read_text()+'</style>').replace('<script defer src="/panel/people-v1/self-assets/self-leave.js"></script>','')
    p.set_content(html)
    p.evaluate("""()=>{window.testRequests=[];window.testItems=[];window.testData={status:'linked',profile:{type:'staff'},revision:1,leave:{carry:4,earned:20,used:8,reserved:0,workflowPending:0,available:16,asOf:'2026-12-10'}};Object.defineProperty(crypto,'randomUUID',{value:()=> 'e7e1e3ed-3bf2-4e22-8351-4c1c3fbf8888'});window.fetch=async (url,opt)=>{const path=url.replace('/panel/people-v1','');let out;if(path==='/context')out={csrf:'test-csrf-not-a-real-secret'};else if(path==='/me')out=testData;else if(path==='/me/leave-requests')out={items:testItems};else{if(opt.headers['X-CSRF-Token']!=='test-csrf-not-a-real-secret')throw Error('CSRF absent');let d=JSON.parse(opt.body);testRequests.push([opt.method,d]);if(opt.method==='PUT'){if(d.version!==testData.revision)throw Error('stale');testItems.push({id:path.split('/').pop(),starts:d.start,ends:d.end,requested:d.days,charged:null,status:'pending',version:1});testData.leave.workflowPending=d.days}else{if(d.version!==1||d.action!=='cancel')throw Error('bad cancel');testItems[0].status='cancelled';testData.leave.workflowPending=0}testData.revision++;out={version:testData.revision}}return {ok:true,json:async()=>structuredClone(out)}}}""")
    p.add_script_tag(content=(static/'self-leave.js').read_text());p.locator('#send:enabled').wait_for();assert '16' in p.locator('#metrics').inner_text();p.locator('#start').fill('2027-01-05');p.locator('#end').fill('2027-01-06');p.locator('#days').fill('2');p.locator('#send').click();p.get_by_role('button',name='İptal et').wait_for();p.get_by_role('button',name='İptal et').click();p.get_by_text('İptal edildi',exact=True).wait_for();assert p.evaluate('testRequests.length')==2;assert not errors,errors
    p.screenshot(path=str(root/'self-leave-test.png'));b.close();print('PASS: staff leave request/cancel + CSRF/version with simulated fetch, not HTTP/DB')
