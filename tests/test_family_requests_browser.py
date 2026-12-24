"""EXA-101: aile bilgisi değişikliği İK onayından geçer; personel ve İK ekranı (sentetik fetch, gerçek HTTP/Keycloak/Postgres yok)."""
from pathlib import Path
from playwright.sync_api import sync_playwright

S = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
read = lambda n: (S / n).read_text(encoding='utf-8')
STAFF = '''()=>{window.writes=[];const day=(id,name,source)=>({id,name,source,kind:'Çocuk doğum günü',kindCode:'child',month:4,day:23,nextDate:'2027-04-23',remainingDays:120});
window.testData={status:'linked',profile:{type:'staff',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:5,orgRevision:0,prefs:{},family:[day('f1','Kendi kaydım','self'),day('f2','İK kaydım','hr')],
familyRequests:[{id:'r1',family_id:'f1',action:'update',name:'<b>Yeni ad</b>',kindName:'Çocuk doğum günü',month:4,day:24,status:'pending',note:'',version:1},{id:'r2',family_id:'f9',action:'add',name:'Eski istek',kindName:'Diğer özel gün',month:1,day:2,status:'rejected',note:'Belge eksik',version:2}],leave:null,tenure:null,celebrations:[]};
window.fetch=async(u,o={})=>{if(o.method&&o.method!=='GET'){writes.push([o.method,String(u),JSON.parse(o.body)]);return {ok:true,status:200,json:async()=>({})}}return {ok:true,status:200,json:async()=>String(u).endsWith('/context')?{csrf:'test-csrf-token-1234'}:structuredClone(testData)}}}'''
HR = '''()=>{window.writes=[];const R=(id,action,old)=>({id,action,subject:'kc-1',first_name:'Ayşe',last_name:'Yıldız',name:'<b>Elif</b>',kind:'child',month:4,day:23,status:'pending',version:3,...(old?{old_name:'Eski ad',old_kind:'child',old_month:4,old_day:22}:{old_name:null})});
let items=[R('q1','update',true),R('q2','add',false),R('q3','delete',true)];
window.fetch=async(u,o={})=>{u=String(u);let j={items:[]};if(o.method&&o.method!=='GET'){writes.push([o.method,u,JSON.parse(o.body)]);items=items.filter(x=>!u.endsWith(x.id));j={}}else if(u.endsWith('/context'))j={csrf:'test-admin-csrf-1234'};else if(u.endsWith('/admin/family-requests'))j={items};return {ok:true,status:200,json:async()=>structuredClone(j)}}}'''


def staff(b):
    p = b.new_page(viewport={'width': 1440, 'height': 900}); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))
    p.route('https://portal.test/*', lambda r: r.fulfill(status=200, content_type='text/html', body='<html></html>')); p.goto('https://portal.test/benim-sayfam')
    p.set_content(read('live-home.html')); p.evaluate(STAFF); p.add_script_tag(content=read('aidx-icons.js')); p.add_script_tag(content=read('ui-kit.js'))
    p.add_script_tag(content=read('live-home.js').replace("import {startPeopleSync} from './live-sync.js';", read('live-sync.js').replace('export function', 'function')))
    p.wait_for_selector('#familyRows *'); p.locator('.family .textbtn[data-open=family]').click(); d = p.locator('#drawer')
    text = d.inner_text()
    for t in ('Değişiklikler İK onayından sonra kayda işlenir.', 'Değişiklik · <b>Yeni ad</b>', 'İK onayı bekliyor', 'Reddedildi · Belge eksik', 'İK kaydı · değiştirilemez'): assert t in text, (t, text)
    assert d.get_by_role('button', name='Geri çek').count() == 1 and d.get_by_role('button', name='Düzenle').count() == 1
    d.get_by_role('button', name='Geri çek').click(); p.wait_for_function('writes.length===1')
    assert p.evaluate('writes[0]') == ['DELETE', '/panel/people-v1/me/family-requests/r1', {'version': 5}]
    p.wait_for_timeout(200); d.get_by_role('button', name='Düzenle').click(); d.locator('.liveForm input').first.fill('Yeni ad')
    d.get_by_role('button', name='İK onayına gönder').click(); p.wait_for_function('writes.length===2')
    w = p.evaluate('writes[1]'); assert w[:2] == ['PUT', '/panel/people-v1/me/family/f1'] and w[2]['record']['name'] == 'Yeni ad', w
    p.wait_for_timeout(200); d.get_by_role('button', name='Sil', exact=True).click(); p.get_by_text('Silme talebi İK onayına gönderilsin mi?').wait_for()
    p.get_by_role('button', name='Gönder', exact=True).click(); p.wait_for_function('writes.length===3')
    assert p.evaluate('writes[2]')[:2] == ['DELETE', '/panel/people-v1/me/family/f1'] and not errors, errors
    p.close()


def hr(b):
    p = b.new_page(viewport={'width': 1440, 'height': 900}); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))
    p.route('https://portal.test/*', lambda r: r.fulfill(status=200, content_type='text/html', body='<html></html>')); p.goto('https://portal.test/personel?ekran=izin')
    p.set_content(read('management.html')); p.add_style_tag(content=read('management.css')); p.evaluate(HR)
    for n in ('aidx-icons.js', 'ui-kit.js', 'management.js'): p.add_script_tag(content=read(n))
    p.get_by_role('button', name='Aile talepleri', exact=True).click(); rows = p.locator('#view tbody tr'); p.wait_for_function("document.querySelectorAll('#view tbody tr').length===3")
    text = p.locator('#view').inner_text()
    for t in ('Ayşe Yıldız', 'Değişiklik', 'Ekleme', 'Silme', '<b>Elif</b>', 'Eski ad', 'Kayıt silinsin'): assert t in text, (t, text)
    rows.nth(0).get_by_role('button', name='Onayla').click(); p.wait_for_function("document.querySelectorAll('#view tbody tr').length===2")
    rows.nth(0).locator('input').fill('Belge eksik'); rows.nth(0).get_by_role('button', name='Reddet').click(); p.wait_for_function("document.querySelectorAll('#view tbody tr').length===1")
    assert p.evaluate('writes') == [['PATCH', '/panel/people-v1/admin/family-requests/q1', {'version': 3, 'action': 'approve', 'note': None}], ['PATCH', '/panel/people-v1/admin/family-requests/q2', {'version': 3, 'action': 'reject', 'note': 'Belge eksik'}]]
    rows.nth(0).get_by_role('button', name='Onayla').click(); p.get_by_text('Bekleyen talep yok.').wait_for(); assert not errors, errors
    p.close()


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); staff(b); hr(b); b.close()
    print('PASS')


if __name__ == '__main__': main()
