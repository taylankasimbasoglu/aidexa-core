"""EXA-112: Benim Sayfam "Kurum aracı" sekmesi. Sentetik fetch; gerçek HTTP/Keycloak/Postgres yok."""
from pathlib import Path
from playwright.sync_api import sync_playwright
S = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
DATA = '''()=>{window.testData={status:'linked',profile:{type:'staff',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:1,orgRevision:0,prefs:{},family:[],leave:null,development:null};
window.veh={applies:false};window.fetch=async(u)=>{u=String(u);return {ok:true,status:200,json:async()=>structuredClone(u.endsWith('/me/vehicle')?veh:u.endsWith('/me')?testData:{items:[]})}}}'''


def main():
    js = (S / 'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';", (S / 'live-sync.js').read_text().replace('export function', 'function'))
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); p = b.new_page(viewport={'width': 1440, 'height': 900}); errors = []
        p.on('pageerror', lambda e: errors.append(str(e))); p.set_content((S / 'live-home.html').read_text()); p.evaluate(DATA); p.add_script_tag(content=js)
        p.locator('#bs-tab-belge').wait_for(); p.wait_for_timeout(150); assert p.locator('#bs-tab-arac').count() == 0  # araç kullanmayanda sekme yok
        p.evaluate('''veh={applies:true,status:'pasif',manual:false,reason:null,classes:['B','C'],src:[],documents:[{kind:'license',required:true,until:'2030-01-01',daysLeft:1000,state:'gecerli'},{kind:'src',required:true,until:null,daysLeft:null,state:'pasif'},{kind:'psycho',required:false,until:null,daysLeft:null,state:'gerekmez'}]};testData.revision=2''')
        p.locator('#bs-tab-arac').click(timeout=7000); text = p.locator('#bs-panel-arac').inner_text()
        for t in ('Durum: Pasif', 'Ehliyet · B, C', '1000 gün kaldı', 'Eksik veya süresi dolmuş: SRC belgesi', 'Geçerli kayıt yok', 'Gerekli değil'): assert t in text, (t, text)
        p.set_viewport_size({'width': 390, 'height': 844}); assert p.locator('#bs-panel-arac').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        p.evaluate("veh={...veh,status:'aktif',manual:true,reason:'<i>Geçici</i> görev'};testData.revision=3"); p.get_by_text('İK açıklaması: <i>Geçici</i> görev').wait_for(timeout=7000)
        p.evaluate('veh={applies:false};testData.revision=4'); p.wait_for_function("!document.getElementById('bs-tab-arac')", timeout=7000); assert p.locator('section.dashboard').is_visible() and not errors, errors
        b.close()
    print('PASS: EXA-112 Kurum aracı sekmesi: durum, belgeler, eksik uyarısı, İK açıklaması, güvenli metin, telefon ve gizleme.')


if __name__ == '__main__': main()
