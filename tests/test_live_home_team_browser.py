"""EXA-110: Benim Sayfam "Amirim / Ekibim" kartı. Sentetik fetch; gerçek HTTP/Keycloak/Postgres yok."""
from pathlib import Path
from playwright.sync_api import sync_playwright
static = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
DATA = '''()=>{const k=(n)=>({name:n,title:'Uzman',unit:'Birim'});
window.testData={status:'linked',profile:{type:'staff',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:1,orgRevision:0,prefs:{},family:[],leave:null,development:null};
window.team={manager:k('<b>Deneme</b> Amir'),functional:k('Mesleki Amir'),line:['Deneme Amir','Üst Amir'],team:Array.from({length:8},(_,i)=>k('Kişi '+(i+1))),teamCount:8};window.teamCalls=0;window.teamOk=true;
window.fetch=async(u)=>{if(u.endsWith('/me/team')){teamCalls++;return {ok:teamOk,status:teamOk?200:503,json:async()=>structuredClone(team)}}
 if(u.endsWith('/me/leave-requests'))return {ok:true,status:200,json:async()=>({items:[]})};
 return {ok:true,status:200,json:async()=>structuredClone(testData)}}}'''


def main():
    html = (static / 'live-home.html').read_text()
    js = (static / 'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';", (static / 'live-sync.js').read_text().replace('export function', 'function'))
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        p = b.new_page(viewport={'width': 1440, 'height': 900}); errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.set_content(html); p.evaluate(DATA); p.add_script_tag(content=js)
        card = p.locator('#bs-panel-ozet > #teamCard'); card.wait_for()
        text = card.inner_text()
        assert '<b>Deneme</b> Amir' in text and card.locator('b b').count() == 0  # metin güvenli
        assert 'Mesleki amirim' in text and 'Deneme Amir › Üst Amir' in text and 'Ekibim · 8 kişi' in text
        assert card.locator('.tmRow').count() == 2 + 6 and p.evaluate('teamCalls') == 1
        # Tümünü göster / daha az göster: durum ve odak korunur.
        p.click('#teamMore'); assert card.locator('.tmRow').count() == 10
        assert p.get_attribute('#teamMore', 'aria-expanded') == 'true' and p.evaluate('document.activeElement.id') == 'teamMore'
        # Telefon genişliğinde yatay kaydırma olmaz.
        p.set_viewport_size({'width': 390, 'height': 844})
        assert card.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        # Sunucu yanıt vermezse eldeki bilgi kalır; kayıt yoksa boş durum yazılır.
        p.evaluate("team={manager:null,functional:null,line:[],team:[],teamCount:0};testData.revision=2")
        p.wait_for_function("document.getElementById('teamCard').innerText.includes('Tanımlı amiriniz bulunmuyor.')", timeout=7000)
        assert 'Ekibinizde kimse yok.' in card.inner_text() and card.locator('.tmRow').count() == 0
        # Personel olmayan hesapta kart kalkar.
        p.evaluate("testData.profile.type='review';testData.revision=3")
        p.wait_for_function("!document.getElementById('teamCard')", timeout=7000)
        assert not errors, errors
        b.close()
    print('PASS: EXA-110 Amirim / Ekibim: amir, mesleki amir, zincir, ekip, tümünü göster, boş durum, telefon ve gizleme.')


if __name__ == '__main__':
    main()
