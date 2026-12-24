"""EXA-101 PR2 (A-97, A-107; prototip A): Benim Sayfam İzin sekmesi. Sentetik fetch; gerçek HTTP/Keycloak/Postgres yok.
İzin Bilgileri kartı İK onaylı bakiyeyi gösterir; son talepler durum simgeli; satır menüsü klavyeyle çalışır;
"İzin talep et" formu yalnız gerçek alanları gönderir; talep geri çekme onay ister.
EXA-105 (A-107 ek): izin türleri, sabit sürede kendiliğinden dolan dönüş, hafta içi ilk gün önerilen işe başlama, isteğe bağlı vekil,
avatarlı ve tikli onay zinciri (A-95), amirin "Onayımı bekleyen izinler" kartı (ret gerekçesi zorunlu)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
static = root / 'aidexa_people/static'
DATA = '''()=>{if(!crypto.randomUUID)crypto.randomUUID=()=>'44444444-4444-4444-8444-44444444444'+String(Math.floor(Math.random()*10));window.calls=[];window.testData={status:'linked',profile:{type:'staff',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:1,orgRevision:0,prefs:{},family:[],leave:{available:12,carry:4,earned:20,used:8,reserved:4,workflowPending:1},tenure:{years:6,values:[6,0,0,12,0],remainingDays:0,badges:[]},celebrations:[]};
window.items=[{id:'11111111-1111-4111-8111-111111111111',starts:'2027-01-12',ends:'2027-01-14',requested:3,charged:null,status:'pending',version:1,kind:'annual',kind_name:'Yıllık izin',return_date:'2027-01-15',hasManager:true,manager_first:'Amir',manager_last:'Kişi',manager_title:'Birim Müdürü',manager_status:'pending',deputy_first:'Vekil',deputy_last:'Kişi',deputy_title:'Uzman',manager_note:''},{id:'22222222-2222-4222-8222-222222222222',starts:'2026-11-02',ends:'2026-11-03',requested:2,charged:2,status:'approved',version:2},{id:'33333333-3333-4333-8333-333333333333',starts:'2026-10-05',ends:'2026-10-05',requested:1,charged:null,status:'rejected',version:2}];
window.approvals=[{id:'55555555-5555-4555-8555-555555555555',version:1,kind:'marriage',kind_name:'Evlilik izni',starts:'2027-03-01',ends:'2027-03-03',return_date:'2027-03-04',requested:3,first_name:'Ekip',last_name:'Üyesi',title:'Uzman',unit:'Birim',deputy_first:null,deputy_last:null},{id:'66666666-6666-4666-8666-666666666666',version:1,kind:'unpaid',kind_name:'Ücretsiz izin',starts:'2027-04-01',ends:'2027-04-02',return_date:'2027-04-05',requested:2,first_name:'Diğer',last_name:'Üye',title:'Uzman',unit:'Birim'}];
window.fetch=async(u,o={})=>{const m=(o.method||'GET');if(m!=='GET')calls.push([m,u,JSON.parse(o.body)]);
 if(u.endsWith('/context'))return {ok:true,status:200,json:async()=>({csrf:'x'})};
 if(u.endsWith('/me/leave-requests'))return {ok:true,status:200,json:async()=>({items:structuredClone(items)})};
 if(u.endsWith('/me/leave-types'))return {ok:true,status:200,json:async()=>({items:[{code:'annual',name:'Yıllık izin',uses_balance:true,fixed_days:null,hint:'Yıllık izin bakiyenizden düşer.'},{code:'marriage',name:'Evlilik izni',uses_balance:false,fixed_days:3,hint:'3 gün ücretli izin.'},{code:'unpaid',name:'Ücretsiz izin',uses_balance:false,fixed_days:null,hint:'Süreyi İK onaylar.'},{code:'sick',name:'Hastalık / rapor izni',uses_balance:false,fixed_days:null,backdate_days:30,hint:'Rapor tarihlerini giriniz.'},{code:'child_care',name:'Çocuk tedavi izni',uses_balance:false,fixed_days:null,yearly_days:10,hint:'Raporla.'}]})};
 if(u.endsWith('/me/leave-deputies'))return {ok:true,status:200,json:async()=>({items:[{ref:'a'.repeat(32),name:'Vekil Kişi',title:'Uzman'}]})};
 if(u.endsWith('/me/leave-approvals'))return {ok:true,status:200,json:async()=>({items:structuredClone(approvals),manager:{name:'Sentetik Test',title:'Görev'}})};
 if(m==='PATCH'&&u.includes('/me/leave-approvals/')){approvals.shift();testData.revision++;return {ok:true,status:200,json:async()=>({})}}
 if(m==='PUT'){items.unshift({id:u.split('/').pop(),kind:JSON.parse(o.body).kind,kind_name:JSON.parse(o.body).kind==='marriage'?'Evlilik izni':'Yıllık izin',hasManager:true,manager_status:'pending',starts:JSON.parse(o.body).start,ends:JSON.parse(o.body).end,requested:JSON.parse(o.body).days,charged:null,status:'pending',version:1});testData.revision++;return {ok:true,status:200,json:async()=>({})}}
 if(m==='PATCH'){items[1].status='cancelled';testData.revision++;return {ok:true,status:200,json:async()=>({})}}
 return {ok:true,status:200,json:async()=>structuredClone(testData)}}}'''


def main():
    html = (static / 'live-home.html').read_text()
    js = (static / 'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';", (static / 'live-sync.js').read_text().replace('export function', 'function'))
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        p = b.new_page(viewport={'width': 1440, 'height': 900})
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.set_content(html)
        p.add_style_tag(content=(static / 'ui-kit.css').read_text())
        p.evaluate(DATA)
        p.add_script_tag(content=(static / 'field-help-texts.js').read_text())
        p.add_script_tag(content=(static / 'ui-kit.js').read_text())
        p.add_script_tag(content=js)
        p.locator('#bs-tab-izin').wait_for()

        # 1) Personel: İzin sekmesi ve "İzin talep et" düğmesi (SVG) görünür; V8 Benim Sayfam sekmesinde aynen.
        assert p.locator('#bsTabs').is_visible() and p.locator('#bsTabs [role=tab]').count() == 3
        act = p.locator('#bsAct button')
        assert act.count() == 1 and act.inner_text().strip() == 'İzin talep et' and act.locator('svg').count() == 1
        assert p.locator('section.dashboard').is_visible()

        # 2) İzin sekmesi: bakiye, üç parçalı çubuk ve açıklama; son talepler durum simgeli.
        p.click('#bs-tab-izin')
        p.locator('#bs-panel-izin .lvCard:not(.lvApprovals) .lvRow').first.wait_for()
        assert p.locator('section.dashboard').is_hidden()
        assert p.locator('#bs-panel-izin .lvBig').inner_text() == '12 gün'
        assert p.locator('#bs-panel-izin .lvBar span').count() == 3
        assert p.locator('#bs-panel-izin .lvBar').get_attribute('aria-label') == 'Kullanılabilir 12, ileri tarihli 4, kullanılan 8 gün'
        legend = p.locator('#bs-panel-izin .lvLegend').inner_text()
        assert 'Kullanılabilir' in legend and 'İleri Tarihli' in legend and 'Kullanılan' in legend
        rows = p.locator('#bs-panel-izin .lvCard:not(.lvApprovals) .lvRow')
        assert rows.count() == 3
        assert 'Bekliyor' in rows.nth(0).inner_text() and rows.nth(1).locator('.lvSt-ok').count() == 1 and rows.nth(2).locator('.lvSt-no').count() == 1
        assert p.locator('#bs-panel-izin button:visible:not(:has(svg))').count() == 0  # her düğmede SVG

        # 3) Satır menüsü: bekleyen talepte iki seçenek; ok tuşları gezinir; Escape kapatır ve odak düğmeye döner.
        more = rows.nth(0).locator('.lvMore')
        more.click()
        menu = p.locator('#bs-panel-izin [role=menu]')
        assert menu.locator('[role=menuitem]').count() == 2 and more.get_attribute('aria-expanded') == 'true'
        assert p.evaluate('document.activeElement.textContent') == 'Talep kartını aç'
        p.keyboard.press('ArrowDown')
        assert p.evaluate('document.activeElement.textContent') == 'Talebi geri çek'
        p.keyboard.press('Escape')
        assert menu.count() == 0 and p.evaluate("document.activeElement.classList.contains('lvMore')")
        rows.nth(1).locator('.lvMore').click()
        assert p.locator('#bs-panel-izin [role=menuitem]').count() == 1
        p.keyboard.press('Escape')

        # 4a) Bekleyen talep kartı (EXA-105): tür başlığı, işe başlama, vekil ve yatay onay zinciri (avatar, unvan, rol · durum).
        rows.nth(0).locator('.lvOpen').click()
        p.locator('#drawer[open]').wait_for()
        assert p.locator('#dialogTitle').inner_text() == 'Yıllık izin talebi'
        body = p.locator('#dialogBody').inner_text()
        assert 'İşe başlama' in body and 'Vekil Kişi · Uzman' in body, body
        steps = p.locator('#dialogBody .lvChain .lvStep')
        assert steps.count() == 3
        assert 'Sentetik Test' in steps.nth(0).inner_text() and 'Talep etti' in steps.nth(0).inner_text() and steps.nth(0).locator('.lvSt-ok').count() == 1
        assert 'Birim Müdürü' in steps.nth(1).inner_text() and 'Amir · Bekliyor' in steps.nth(1).inner_text()
        assert 'Amir onayından sonra' in steps.nth(2).inner_text()
        box = [steps.nth(i).bounding_box() for i in range(3)]
        assert abs(box[0]['y'] - box[2]['y']) < 2 and box[0]['x'] < box[1]['x'] < box[2]['x']  # A-95: yan yana
        assert 'Bekliyor · Amir onayında' in rows.nth(0).inner_text()
        p.click('#closeBottom')

        # 4) Talep kartı: gerçek alanlar; onaylı talepte geri çekme yok.
        rows.nth(1).locator('.lvOpen').click()
        p.locator('#drawer[open]').wait_for()
        body = p.locator('#dialogBody').inner_text()
        assert 'Sentetik Test' in body and 'İK onaylı gün' in body and 'Onaylandı' in body and 'Talebi geri çek' not in body
        p.click('#closeBottom')

        # 5) İzin talep formu: İK tanımlı türler; boş gönderimde alan hatası; gün aralığı denetimi; geçerli talepte PUT.
        act.click()
        p.locator('#drawer[open] form').wait_for()
        assert p.locator('#dialogTitle').inner_text() == 'İzin talebi'
        assert p.locator('#dialogBody select').nth(0).locator('option').all_inner_texts() == ['Yıllık izin', 'Evlilik izni', 'Ücretsiz izin', 'Hastalık / rapor izni', 'Çocuk tedavi izni']
        assert p.locator('#dialogBody select').nth(1).locator('option').all_inner_texts() == ['Vekil seçilmedi', 'Vekil Kişi · Uzman']
        assert 'Kullanılabilir bakiye: 12 gün' in p.locator('#dialogBody .lvTypeHint').inner_text()
        p.locator('#dialogBody button[type=submit]').click()
        assert p.locator('#dialogBody [aria-invalid=true]').count() >= 1 and not [c for c in p.evaluate('calls') if c[0] == 'PUT']
        inputs = p.locator('#dialogBody input')
        inputs.nth(0).fill('2027-02-01')
        inputs.nth(1).fill('2027-02-03')
        inputs.nth(2).fill('2027-02-04')  # İşe başlama: dönüş Çarşamba → Perşembe
        inputs.nth(3).fill('5')
        p.locator('#dialogBody button[type=submit]').click()
        assert 'arasında olmalı' in p.locator('#dialogBody').inner_text() and not [c for c in p.evaluate('calls') if c[0] == 'PUT']
        inputs.nth(3).fill('3')
        p.locator('#dialogBody button[type=submit]').click()
        p.locator('#bs-panel-izin .lvNotice:visible').wait_for()
        put = [c for c in p.evaluate('calls') if c[0] == 'PUT']
        assert len(put) == 1 and put[0][2] == {'version': 1, 'kind': 'annual', 'start': '2027-02-01', 'end': '2027-02-03', 'days': 3, 'returnDate': '2027-02-04'}, put
        assert '/me/leave-requests/' in put[0][1]
        p.wait_for_function("document.querySelector('#bs-panel-izin .lvNotice').textContent.includes('Amir onayı bekleniyor')", timeout=5000)
        p.wait_for_function("document.querySelectorAll('#bs-panel-izin .lvCard:not(.lvApprovals) .lvRow').length===4", timeout=5000)

        # 5b) Sabit süreli tür: bitiş ve gün kendiliğinden dolar (salt okunur); Cuma dönüşte işe başlama Pazartesi önerilir; vekil gönderilir.
        p.locator('#bs-panel-izin .lvPrimary').first.click()
        p.locator('#drawer[open] form').wait_for()
        # Rapor izni en çok 30 gün geriye girilebilir; diğer türlerde başlangıç bugünden önce olamaz.
        gap = "()=>{const f=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Istanbul'});return Math.round((Date.parse(f.format(new Date()))-Date.parse(document.querySelector('#dialogBody input[type=date]').min))/864e5)}"
        assert p.evaluate(gap) == 0
        p.locator('#dialogBody select').nth(0).select_option('sick')
        assert p.evaluate(gap) == 30 and 'en çok 30 gün geriye' in p.locator('.lvTypeHint').inner_text()
        p.locator('#dialogBody select').nth(0).select_option('child_care')
        assert 'Yılda en çok 10 gün' in p.locator('.lvTypeHint').inner_text() and p.evaluate(gap) == 0
        p.locator('#dialogBody select').nth(0).select_option('marriage')
        inputs = p.locator('#dialogBody input')
        inputs.nth(0).fill('2027-02-10'); inputs.nth(0).dispatch_event('change')
        assert inputs.nth(1).input_value() == '2027-02-12' and inputs.nth(1).get_attribute('readonly') is not None
        assert inputs.nth(3).input_value() == '3' and inputs.nth(2).input_value() == '2027-02-15'
        assert 'kendiliğinden dolar' in p.locator('#dialogBody .lvTypeHint').inner_text()
        p.locator('#dialogBody select').nth(1).select_option('a' * 32)
        p.locator('#dialogBody button[type=submit]').click()
        p.wait_for_function("calls.filter(c=>c[0]==='PUT').length===2", timeout=5000)
        put = [c for c in p.evaluate('calls') if c[0] == 'PUT'][1]
        assert put[2] == {'version': 2, 'kind': 'marriage', 'start': '2027-02-10', 'end': '2027-02-12', 'days': 3, 'returnDate': '2027-02-15', 'deputy': 'a' * 32}, put
        p.wait_for_function("document.querySelectorAll('#bs-panel-izin .lvCard:not(.lvApprovals) .lvRow').length===5", timeout=5000)

        # 5c) Amir: "Onayımı bekleyen izinler" kartı; "Yeni İzin Talebi" penceresinde zincir; ret gerekçesiz gönderilmez; onay PATCH.
        appr = p.locator('#bs-panel-izin .lvApprovals')
        assert appr.is_visible() and appr.locator('.lvRow').count() == 2 and '2 yeni izin talebi' in appr.inner_text()
        appr.locator('.lvOpen').first.click()
        p.locator('#drawer[open]').wait_for()
        assert p.locator('#dialogTitle').inner_text() == 'Yeni İzin Talebi'
        body = p.locator('#dialogBody').inner_text()
        assert 'Ekip Üyesi' in body and 'Evlilik izni' in body and 'Onayınızı bekliyor' in body
        p.locator('#dialogBody .lvActs button', has_text='Reddet').click()
        assert 'Ret gerekçesi yazınız' in p.locator('#dialogBody').inner_text() and not [c for c in p.evaluate('calls') if '/me/leave-approvals/' in c[1]]
        p.locator('#dialogBody .lvActs button', has_text='Onayla').click()
        p.wait_for_function("calls.some(c=>c[1].includes('/me/leave-approvals/'))", timeout=5000)
        ap = [c for c in p.evaluate('calls') if '/me/leave-approvals/' in c[1]][0]
        assert ap[0] == 'PATCH' and ap[2] == {'version': 1, 'action': 'approve'} and '55555555-5555-4555-8555-555555555555' in ap[1], ap
        p.wait_for_function("document.querySelectorAll('#bs-panel-izin .lvApprovals .lvRow').length===1", timeout=5000)
        assert 'İK onayına gönderildi' in p.locator('#bs-panel-izin .lvNotice').inner_text()

        # 6) Geri çekme: onay penceresi; onaylanınca PATCH {version, action: cancel}.
        p.locator('#bs-panel-izin .lvCard:not(.lvApprovals) .lvRow').nth(2).locator('.lvMore').click()
        p.locator('#bs-panel-izin [role=menuitem]', has_text='Talebi geri çek').click()
        dlg = p.locator('dialog.ui-dialog[open]')
        dlg.wait_for()
        assert 'İzin talebi geri çekilsin mi?' in dlg.inner_text()
        dlg.locator('button', has_text='Talebi geri çek').click()
        p.wait_for_function("calls.some(c=>c[0]==='PATCH'&&c[2].action==='cancel')", timeout=5000)
        patch = [c for c in p.evaluate('calls') if c[0] == 'PATCH' and c[2]['action'] == 'cancel'][0]
        assert patch[2] == {'version': 1, 'action': 'cancel'} and '11111111-1111-4111-8111-111111111111' in patch[1], patch

        # 7) Bağlı personel değilse İzin sekmesi ve düğme gizlenir; Benim Sayfam sekmesine dönülür.
        p.evaluate("testData={status:'unlinked'};testData.revision=99")
        p.wait_for_function("document.getElementById('bsTabs').hidden", timeout=7000)
        assert p.locator('#bsAct').is_hidden() and p.locator('#bs-panel-izin').is_hidden()
        assert not errors, errors
        b.close()
    print('PASS: EXA-101/EXA-105 İzin sekmesi: bakiye kartı, durum simgeli talepler, satır menüsü (klavye), türlü talep formu (sabit süre, işe başlama, vekil) ve PUT, yatay onay zinciri, amir onay kartı, geri çekme onayı ve PATCH, bağlı değilken gizleme.')


if __name__ == '__main__':
    main()
