"""EXA-105: Benim Sayfam'da hata nedeni ve amir kartının yenilenmesi (sentetik fetch).
İK izin ekranının denetimi yeni ekrandadır: tests/test_ik_izin_takvimi_gercek_browser.py (EXA-121)."""
from pathlib import Path
from playwright.sync_api import sync_playwright

S = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
read = lambda n: (S / n).read_text(encoding='utf-8')
ME = '''()=>{window.fail='İzin tarihleri veya gün sayısı geçersiz';window.apps=[];window.testData={status:'linked',profile:{type:'staff',first:'Ali',last:'Amir',title:'Müdür',unit:'Birim',start:'2020-12-10'},revision:5,orgRevision:0,prefs:{},family:[],familyRequests:[],leave:null,tenure:null};
window.fetch=async(u,o={})=>{u=String(u);if(o.method&&o.method!=='GET')return {ok:false,status:400,json:async()=>({error:fail})};let j={items:[]};if(u.endsWith('/context'))j={csrf:'test-csrf-token-1234'};else if(u.endsWith('/people-v1/me'))j=testData;else if(u.endsWith('/leave-approvals'))j={items:apps,manager:{name:'Ali Amir',title:'Müdür'}};return {ok:true,status:200,json:async()=>structuredClone(j)}}}'''


def page(b, path):
    p = b.new_page(viewport={'width': 1440, 'height': 900}); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))
    p.route('https://portal.test/*', lambda r: r.fulfill(status=200, content_type='text/html', body='<html></html>')); p.goto('https://portal.test' + path); return p, errors


def me(b):
    p, errors = page(b, '/benim-sayfam'); p.set_content(read('live-home.html')); p.evaluate(ME); p.add_script_tag(content=read('aidx-icons.js')); p.add_script_tag(content=read('ui-kit.js'))
    p.add_script_tag(content=read('live-home.js').replace("import {startPeopleSync} from './live-sync.js';", read('live-sync.js').replace('export function', 'function')))
    p.wait_for_function("document.querySelector('#bs-panel-izin .lvCard')"); assert p.locator('.lvApprovals').count() == 0
    p.evaluate("()=>{apps.push({id:'x',version:1,kind:'annual',kind_name:'Yıllık izin',starts:'2027-01-04',ends:'2027-01-05',requested:2,first_name:'Ayşe',last_name:'Yıldız'})}"); p.evaluate('refreshApprovals()')
    p.wait_for_function("document.querySelector('.lvApprovals')"); assert 'Ayşe Yıldız' in p.locator('.lvApprovals').text_content()
    assert p.evaluate("write('/me/leave-requests/x','PUT',{})") is False and p.locator('#saveHint').text_content() == 'İzin tarihleri veya gün sayısı geçersiz'
    p.evaluate("fail=null"); p.evaluate("write('/me/leave-requests/x','PUT',{})"); assert p.locator('#saveHint').text_content() == 'İşlem kaydedilemedi (400)'
    assert not errors, errors; p.close()


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); me(b); b.close()
    print('PASS: EXA-105 hata nedeni, amir kartı yenileme')


if __name__ == '__main__': main()
