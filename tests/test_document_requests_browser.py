"""EXA-104: belge talebi; Benim Sayfam "Belgelerim" ve İK "Belge talepleri" (sentetik fetch, gerçek HTTP/Keycloak/Postgres yok)."""
from pathlib import Path
from playwright.sync_api import sync_playwright

S = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
read = lambda n: (S / n).read_text(encoding='utf-8')
ITEMS = '''window.writes=[];const R=(id,status,o={})=>({id,kind:'employment',period:null,institution:'',reason:'<b>Vize</b> başvurusu',status,delivery:null,note:'',version:1,created_at:'2026-12-20T09:00:00+03:00',updated_at:'2026-12-21T09:00:00+03:00',subject:'kc-1',first_name:'Ayşe',last_name:'Yıldız',unit:'Birim',...o});
window.docs=[R('d1','received'),R('d2','preparing',{kind:'payslip',period:'2026-10'}),R('d3','delivered',{kind:'salary',institution:'Banka',delivery:'signed',note:'Danışmada'})];'''
STAFF = '()=>{' + ITEMS + '''window.testData={status:'linked',profile:{type:'staff',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:5,orgRevision:0,prefs:{},family:[],leave:null,development:null};
window.fetch=async(u,o={})=>{u=String(u);let j=testData;if(o.method&&o.method!=='GET'){writes.push([o.method,u,JSON.parse(o.body)]);j={}}else if(u.endsWith('/context'))j={csrf:'test-staff-token'};else if(u.endsWith('/me/document-requests'))j={items:docs};else if(!u.endsWith('/me'))j={items:[]};return {ok:true,status:200,json:async()=>structuredClone(j)}}}'''
HR = '()=>{' + ITEMS + '''window.fetch=async(u,o={})=>{u=String(u);let j={items:[]};if(o.method&&o.method!=='GET'){writes.push([o.method,u,JSON.parse(o.body)]);docs=docs.filter(x=>!u.endsWith(x.id));j={}}else if(u.endsWith('/context'))j={csrf:'test-admin-token'};else if(u.endsWith('/admin/document-requests'))j={items:docs};return {ok:true,status:200,json:async()=>structuredClone(j)}}}'''


def page(b, url):
    p = b.new_page(viewport={'width': 1440, 'height': 900}); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))
    p.route('https://portal.test/*', lambda r: r.fulfill(status=200, content_type='text/html', body='<html></html>')); p.goto('https://portal.test' + url); return p, errors


def staff(b):
    p, errors = page(b, '/benim-sayfam'); p.set_content(read('live-home.html')); p.evaluate(STAFF)
    p.add_script_tag(content=read('aidx-icons.js')); p.add_script_tag(content=read('ui-kit.js'))
    p.add_script_tag(content=read('live-home.js').replace("import {startPeopleSync} from './live-sync.js';", read('live-sync.js').replace('export function', 'function')))
    p.locator('#bs-tab-belge').click(); panel = p.locator('#bs-panel-belge'); panel.locator('.lgRow').nth(2).wait_for(); text = panel.inner_text()
    for t in ('Çalışma belgesi', 'Bordro pusulası · Ekim 2026', 'Maaş yazısı · Banka', '<b>Vize</b> başvurusu', 'Teslim şekli: Islak imzalı', 'İK notu: Danışmada', 'Hazırlanıyor'): assert t in text, (t, text)
    assert panel.get_by_role('button', name='İptal et').count() == 1  # yalnız henüz işleme alınmamış talep
    panel.get_by_role('button', name='İptal et').click(); p.get_by_role('button', name='Talebi iptal et').click(); p.wait_for_function('writes.length===1')
    assert p.evaluate('writes[0]') == ['PATCH', '/panel/people-v1/me/document-requests/d1', {'version': 1}]
    p.wait_for_timeout(200); panel.get_by_role('button', name='Belge talep et').click(); d = p.locator('#drawer'); sel = d.locator('select')
    assert sel.nth(1).is_hidden() and d.locator('input[type=text]').is_hidden()
    send = d.get_by_role('button', name="Talebi İK'ya gönder")
    sel.nth(0).select_option('employment'); d.locator('textarea').fill('kısa'); send.click(); assert 'Aynı belge için açık bir talebiniz var' in d.inner_text() or 'en az 10 karakter' in d.inner_text()
    sel.nth(0).select_option('salary'); assert d.locator('input[type=text]').is_visible() and sel.nth(1).is_hidden()
    d.locator('input[type=text]').fill('Yeni banka'); d.locator('textarea').fill('Kredi başvurusu için gerekli'); send.click(); p.wait_for_function('writes.length===2')
    w = p.evaluate('writes[1]'); assert w[0] == 'PUT' and w[2] == {'kind': 'salary', 'period': None, 'institution': 'Yeni banka', 'reason': 'Kredi başvurusu için gerekli'}, w
    panel.get_by_text('Belge talebiniz gönderildi').wait_for(); p.wait_for_timeout(200)
    panel.get_by_role('button', name='Belge talep et').click(); sel.nth(0).select_option('payslip'); assert sel.nth(1).is_visible()
    now = p.evaluate("new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Istanbul',year:'numeric',month:'2-digit'}).format(new Date())"); assert now not in sel.nth(1).locator('option').evaluate_all('x=>x.map(o=>o.value)')
    p.keyboard.press('Escape'); p.set_viewport_size({'width': 390, 'height': 844}); assert panel.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
    assert not errors, errors; p.close()


def hr(b):
    p, errors = page(b, '/personel?ekran=izin'); p.set_content(read('management.html')); p.add_style_tag(content=read('management.css')); p.evaluate(HR)
    for n in ('aidx-icons.js', 'ui-kit.js', 'management.js'): p.add_script_tag(content=read(n))
    p.get_by_role('button', name='Belge talepleri', exact=True).click(); rows = p.locator('#view tbody tr'); p.wait_for_function("document.querySelectorAll('#view tbody tr').length===3")
    text = p.locator('#view').inner_text()
    for t in ('Ayşe Yıldız · Birim', 'Bordro pusulası · 10/2026', '<b>Vize</b> başvurusu', 'Teslim edildi'): assert t in text, (t, text)
    assert rows.nth(2).get_by_role('button').count() == 0 and rows.nth(1).get_by_role('button', name='Hazırlamaya başla').count() == 0
    rows.nth(0).get_by_role('button', name='Teslim edildi').click(); rows.nth(0).get_by_role('button', name='Reddet').click(); assert p.evaluate('writes.length') == 0  # eksik bilgiyle yazılmaz
    rows.nth(0).get_by_role('button', name='Hazırlamaya başla').click(); p.wait_for_function("document.querySelectorAll('#view tbody tr').length===2")
    rows.nth(0).locator('select').select_option('pdf'); rows.nth(0).locator('input').fill('E-posta ile'); rows.nth(0).get_by_role('button', name='Teslim edildi').click(); p.wait_for_function("document.querySelectorAll('#view tbody tr').length===1")
    assert p.evaluate('writes.map(x=>[x[1].split("/").pop(),x[2]])') == [['d1', {'version': 1, 'action': 'prepare', 'delivery': None, 'note': None}], ['d2', {'version': 1, 'action': 'deliver', 'delivery': 'pdf', 'note': 'E-posta ile'}]]
    assert not errors, errors; p.close()


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); staff(b); hr(b); b.close()
    print('PASS')


if __name__ == '__main__': main()
