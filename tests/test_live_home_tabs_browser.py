"""EXA-101 / A-109 (prototip A): Benim Sayfam sekme altyapısı. Sentetik fetch; gerçek HTTP/Keycloak/Postgres yok.
Tek sekmede (yalnız Benim Sayfam) çubuk gizli ve V8 görünümü aynen; ikinci sekme kaydedilince çubuk açılır,
sekmeler SVG simgeli, ARIA sekme düzeninde ve klavyeyle (sağ/sol ok, Home, End) çalışır."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
static = root / 'aidexa_people/static'
DATA = '''()=>{window.testData={status:'linked',profile:{type:'volunteer',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:1,orgRevision:0,prefs:{},family:[],leave:{available:12,carry:4,earned:20,used:8,reserved:4,workflowPending:1},tenure:{years:6,values:[6,0,0,12,0],remainingDays:0,badges:[]},celebrations:[]};window.fetch=async()=>({ok:true,json:async()=>structuredClone(testData)})}'''


def main():
    html = (static / 'live-home.html').read_text()
    js = (static / 'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';", (static / 'live-sync.js').read_text().replace('export function', 'function'))
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        p = b.new_page(viewport={'width': 1440, 'height': 900})
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.set_content(html)
        p.evaluate(DATA)
        p.add_script_tag(content=js)
        p.wait_for_function("document.querySelector('#greeting').textContent.includes('Sentetik')", timeout=7000)

        # 1) Personel olmayan hesapta (İzin sekmesi kaydedilmez) tek sekme: çubuk gizli, V8 (Bugünün Mesajı kartı ve pano) Benim Sayfam panelinde ve görünür.
        assert p.locator('#bsTabs').is_hidden()
        assert p.locator('#bs-panel-ozet[role=tabpanel] > section.dashboard').count() == 1
        assert p.locator('#bs-panel-ozet > article.dailyCard').count() == 1
        assert p.locator('section.dashboard').is_visible()

        # 2) İkinci ve üçüncü sekme kaydedilince çubuk açılır; her sekmede SVG simge; seçili sekme Benim Sayfam.
        p.evaluate("()=>{const a=aidxHomeTabs.register('t1','İzin','tabLeave');a.append(Object.assign(document.createElement('p'),{textContent:'İzin paneli'}));aidxHomeTabs.register('t2','Eğitim ve İSG','tabTraining')}")
        tabs = p.locator('#bsTabs [role=tab]')
        assert p.locator('#bsTabs').is_visible() and tabs.count() == 3
        assert [tabs.nth(i).inner_text().strip() for i in range(3)] == ['Benim Sayfam', 'İzin', 'Eğitim ve İSG']
        for i in range(3):
            assert tabs.nth(i).locator('svg[aria-hidden=true]').count() == 1
            assert tabs.nth(i).get_attribute('aria-controls') == 'bs-panel-' + ['ozet', 't1', 't2'][i]
        assert tabs.nth(0).get_attribute('aria-selected') == 'true' and tabs.nth(0).get_attribute('tabindex') == '0'
        assert tabs.nth(1).get_attribute('tabindex') == '-1'
        assert p.locator('#bs-panel-t1').is_hidden()

        # 3) Fareyle İzin: V8 gizlenir, İzin paneli görünür.
        p.click('#bs-tab-t1')
        assert p.locator('section.dashboard').is_hidden() and p.locator('#bs-panel-t1').is_visible()
        assert p.get_attribute('#bs-tab-t1', 'aria-selected') == 'true'

        # 4) Klavye: sağ ok sonraki sekmeyi seçer ve odaklar; sondan başa döner; Home ve End.
        p.focus('#bs-tab-t1')
        p.keyboard.press('ArrowRight')
        assert p.evaluate('document.activeElement.id') == 'bs-tab-t2' and p.get_attribute('#bs-tab-t2', 'aria-selected') == 'true'
        p.keyboard.press('ArrowRight')
        assert p.evaluate('document.activeElement.id') == 'bs-tab-ozet' and p.locator('section.dashboard').is_visible()
        p.keyboard.press('End')
        assert p.evaluate('document.activeElement.id') == 'bs-tab-t2'
        p.keyboard.press('Home')
        assert p.evaluate('document.activeElement.id') == 'bs-tab-ozet'
        p.keyboard.press('ArrowLeft')
        assert p.evaluate('document.activeElement.id') == 'bs-tab-t2'

        # 5) KAR-031 görünümü: beyaz çubuk, #e0e0e0 çerçeve; seçili sekmede #ebebeb zemin ve 3px #315f97 alt çizgi.
        bar = p.evaluate("(()=>{const s=getComputedStyle(document.getElementById('bsTabs'));return [s.backgroundColor,s.borderTopColor,s.borderTopLeftRadius]})()")
        assert bar == ['rgb(255, 255, 255)', 'rgb(224, 224, 224)', '8px'], bar
        sel = p.evaluate("(()=>{const s=getComputedStyle(document.getElementById('bs-tab-t2'));return [s.backgroundColor,s.borderBottomColor,s.borderBottomWidth,s.color]})()")
        assert sel == ['rgb(235, 235, 235)', 'rgb(49, 95, 151)', '3px', 'rgb(36, 51, 72)'], sel
        assert not errors, errors
        b.close()
    print('PASS: EXA-101 sekme altyapısı: tek sekmede çubuk gizli, V8 aynen; kayıtlı sekmeler SVG simgeli, ARIA ve klavye çalışır, KAR-031 görünümü.')


if __name__ == '__main__':
    main()
