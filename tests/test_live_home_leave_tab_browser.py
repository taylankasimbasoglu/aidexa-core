"""EXA-101 PR2 (A-97, A-107; prototip A): Benim Sayfam İzin sekmesi. Sentetik fetch; gerçek HTTP/Keycloak/Postgres yok.
İzin Bilgileri kartı İK onaylı bakiyeyi gösterir; son talepler durum simgeli; satır menüsü klavyeyle çalışır;
"İzin talep et" formu yalnız gerçek alanları gönderir (yıllık izin, başlangıç, bitiş, gün); talep geri çekme onay ister."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
static = root / 'aidexa_people/static'
DATA = '''()=>{if(!crypto.randomUUID)crypto.randomUUID=()=>'44444444-4444-4444-8444-44444444444'+String(Math.floor(Math.random()*10));window.calls=[];window.testData={status:'linked',profile:{type:'staff',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:1,orgRevision:0,prefs:{},family:[],leave:{available:12,carry:4,earned:20,used:8,reserved:4,workflowPending:1},tenure:{years:6,values:[6,0,0,12,0],remainingDays:0,badges:[]},celebrations:[]};
window.items=[{id:'11111111-1111-4111-8111-111111111111',starts:'2027-01-12',ends:'2027-01-14',requested:3,charged:null,status:'pending',version:1},{id:'22222222-2222-4222-8222-222222222222',starts:'2026-11-02',ends:'2026-11-03',requested:2,charged:2,status:'approved',version:2},{id:'33333333-3333-4333-8333-333333333333',starts:'2026-10-05',ends:'2026-10-05',requested:1,charged:null,status:'rejected',version:2}];
window.fetch=async(u,o={})=>{const m=(o.method||'GET');if(m!=='GET')calls.push([m,u,JSON.parse(o.body)]);
 if(u.endsWith('/context'))return {ok:true,status:200,json:async()=>({csrf:'x'})};
 if(u.endsWith('/me/leave-requests'))return {ok:true,status:200,json:async()=>({items:structuredClone(items)})};
 if(m==='PUT'){items.unshift({id:'44444444-4444-4444-8444-444444444444',starts:JSON.parse(o.body).start,ends:JSON.parse(o.body).end,requested:JSON.parse(o.body).days,charged:null,status:'pending',version:1});testData.revision++;return {ok:true,status:200,json:async()=>({})}}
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
        assert p.locator('#bsTabs').is_visible() and p.locator('#bsTabs [role=tab]').count() == 2
        act = p.locator('#bsAct button')
        assert act.count() == 1 and act.inner_text().strip() == 'İzin talep et' and act.locator('svg').count() == 1
        assert p.locator('section.dashboard').is_visible()

        # 2) İzin sekmesi: bakiye, üç parçalı çubuk ve açıklama; son talepler durum simgeli.
        p.click('#bs-tab-izin')
        p.locator('#bs-panel-izin .lvRow').first.wait_for()
        assert p.locator('section.dashboard').is_hidden()
        assert p.locator('#bs-panel-izin .lvBig').inner_text() == '12 gün'
        assert p.locator('#bs-panel-izin .lvBar span').count() == 3
        assert p.locator('#bs-panel-izin .lvBar').get_attribute('aria-label') == 'Kullanılabilir 12, ileri tarihli 4, kullanılan 8 gün'
        legend = p.locator('#bs-panel-izin .lvLegend').inner_text()
        assert 'Kullanılabilir' in legend and 'İleri Tarihli' in legend and 'Kullanılan' in legend
        rows = p.locator('#bs-panel-izin .lvRow')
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

        # 4) Talep kartı: gerçek alanlar; onaylı talepte geri çekme yok.
        rows.nth(1).locator('.lvOpen').click()
        p.locator('#drawer[open]').wait_for()
        body = p.locator('#dialogBody').inner_text()
        assert 'Sentetik Test' in body and 'İK onaylı gün' in body and 'Onaylandı' in body and 'Talebi geri çek' not in body
        p.click('#closeBottom')

        # 5) İzin talep formu: yalnız yıllık izin; boş gönderimde alan hatası; gün aralığı denetimi; geçerli talepte PUT.
        act.click()
        p.locator('#drawer[open] form').wait_for()
        assert p.locator('#dialogTitle').inner_text() == 'İzin talebi'
        assert p.locator('#dialogBody select option').all_inner_texts() == ['Yıllık izin']
        p.locator('#dialogBody button[type=submit]').click()
        assert p.locator('#dialogBody [aria-invalid=true]').count() >= 1 and not [c for c in p.evaluate('calls') if c[0] == 'PUT']
        inputs = p.locator('#dialogBody input')
        inputs.nth(0).fill('2027-02-01')
        inputs.nth(1).fill('2027-02-03')
        inputs.nth(2).fill('5')
        p.locator('#dialogBody button[type=submit]').click()
        assert 'arasında olmalı' in p.locator('#dialogBody').inner_text() and not [c for c in p.evaluate('calls') if c[0] == 'PUT']
        inputs.nth(2).fill('3')
        p.locator('#dialogBody button[type=submit]').click()
        p.locator('#bs-panel-izin .lvNotice:visible').wait_for()
        put = [c for c in p.evaluate('calls') if c[0] == 'PUT']
        assert len(put) == 1 and put[0][2] == {'version': 1, 'start': '2027-02-01', 'end': '2027-02-03', 'days': 3}, put
        assert '/me/leave-requests/' in put[0][1]
        assert 'Talep gönderildi' in p.locator('#bs-panel-izin .lvNotice').inner_text()
        p.wait_for_function("document.querySelectorAll('#bs-panel-izin .lvRow').length===4", timeout=5000)

        # 6) Geri çekme: onay penceresi; onaylanınca PATCH {version, action: cancel}.
        p.locator('#bs-panel-izin .lvRow').nth(1).locator('.lvMore').click()
        p.locator('#bs-panel-izin [role=menuitem]', has_text='Talebi geri çek').click()
        dlg = p.locator('dialog.ui-dialog[open]')
        dlg.wait_for()
        assert 'İzin talebi geri çekilsin mi?' in dlg.inner_text()
        dlg.locator('button', has_text='Talebi geri çek').click()
        p.wait_for_function("calls.some(c=>c[0]==='PATCH')", timeout=5000)
        patch = [c for c in p.evaluate('calls') if c[0] == 'PATCH'][0]
        assert patch[2] == {'version': 1, 'action': 'cancel'} and '11111111-1111-4111-8111-111111111111' in patch[1], patch

        # 7) Bağlı personel değilse İzin sekmesi ve düğme gizlenir; Benim Sayfam sekmesine dönülür.
        p.evaluate("testData={status:'unlinked'};testData.revision=99")
        p.wait_for_function("document.getElementById('bsTabs').hidden", timeout=7000)
        assert p.locator('#bsAct').is_hidden() and p.locator('#bs-panel-izin').is_hidden()
        assert not errors, errors
        b.close()
    print('PASS: EXA-101 İzin sekmesi: bakiye kartı, durum simgeli talepler, satır menüsü (klavye), talep formu doğrulaması ve PUT, geri çekme onayı ve PATCH, bağlı değilken gizleme.')


if __name__ == '__main__':
    main()
