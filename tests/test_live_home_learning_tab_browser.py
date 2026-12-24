"""EXA-101 PR3 (A-109 Eğitimlerim; kullanıcı kararı 23.12.2026): Benim Sayfam "Eğitim ve İSG" sekmesi.
Sentetik fetch; gerçek HTTP/Keycloak/Postgres yok. Yalnız İK doğrulamalı eğitim kayıtları gösterilir; sertifika dosyası yok
(numara ve geçerlilik). Kayıt yoksa boş durum yazılır. Kurum aracı ve Zimmet/KKD sekmesi bu aşamada yoktur."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
static = root / 'aidexa_people/static'
DATA = '''()=>{window.testData={status:'linked',profile:{type:'staff',first:'Sentetik',last:'Test',title:'Görev',unit:'Birim',start:'2020-12-10'},revision:1,orgRevision:0,prefs:{},family:[],leave:null,development:{completed:1,pending:2,minutes:90,assessed:0,target_met:0},tenure:{years:6,values:[6,0,0,12,0],remainingDays:0,badges:[]},celebrations:[]};
window.learn=[{id:'a',title:'<b>Temel İSG</b>',provider:'Kurum',status:'planned',started:'2027-01-10',completed:null,minutes:120,certificate_ref:'',expires:null},{id:'b',title:'Yangın eğitimi',provider:'',status:'ongoing',started:'2026-12-01',completed:null,minutes:null,certificate_ref:'',expires:null},{id:'c',title:'İlk yardım',provider:'Sağlık Kurumu',status:'completed',started:'2026-03-01',completed:'2026-03-02',minutes:90,certificate_ref:'IY-2026-17',expires:'2029-03-02'}];
window.fetch=async(u)=>{if(u.endsWith('/me/development/learning'))return {ok:true,status:200,json:async()=>({items:structuredClone(learn),page:1,hasMore:false})};
 if(u.endsWith('/me/leave-requests'))return {ok:true,status:200,json:async()=>({items:[]})};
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
        p.evaluate(DATA)
        p.add_script_tag(content=js)
        p.locator('#bs-tab-egitim').wait_for()

        # 1) Sekmeler: Benim Sayfam, İzin, Eğitim ve İSG; Zimmet ve KKD yok (EXA-112 / EXA-106).
        assert p.locator('#bsTabs [role=tab]').all_inner_texts() == ['Benim Sayfam', 'İzin', 'Belgelerim', 'Eğitim ve İSG']
        assert p.locator('#bs-tab-zimmet').count() == 0

        # 2) Eğitimlerim: planlanan/devam eden ve tamamlanan ayrımı, durum etiketleri, sertifika numarası ve geçerlilik.
        p.click('#bs-tab-egitim')
        panel = p.locator('#bs-panel-egitim')
        panel.locator('.lgRow').first.wait_for()
        assert panel.locator('.lgRow').count() == 3
        text = panel.inner_text()
        assert '<b>Temel İSG</b>' in text and panel.locator('.lgMain b b').count() == 0  # metin güvenli
        assert 'Planlandı' in text and 'Devam ediyor' in text and 'Tamamlandı' in text
        assert 'Sertifika: IY-2026-17 · 2 Mart 2029 tarihine kadar' in text
        assert 'Sağlayıcı belirtilmedi' in text and '120 dk' in text
        assert panel.locator('a[href="/benim-sayfam/gelisimim"] svg').count() == 1
        assert panel.locator('button, a').evaluate_all('xs=>xs.every(x=>x.querySelector("svg"))')

        # 3) Kayıt yoksa iki bölüm de boş durumla yazılır.
        p.evaluate("learn=[];testData.revision=2;testData.development={...testData.development,completed:0}")
        p.wait_for_function("document.querySelectorAll('#bs-panel-egitim .lgEmpty').length===2", timeout=7000)
        assert 'Planlanmış veya devam eden eğitiminiz yok.' in panel.inner_text()

        # 4) Gelişim özeti gelmezse (personel kaydı pasif) sekme gizlenir ve Benim Sayfam'a dönülür.
        p.evaluate("testData.development=null;testData.revision=3")
        p.wait_for_function("!document.getElementById('bs-tab-egitim')", timeout=7000)
        assert p.locator('#bs-panel-egitim').is_hidden() and p.locator('section.dashboard').is_visible()
        assert not errors, errors
        b.close()
    print('PASS: EXA-101 Eğitim ve İSG sekmesi: İK doğrulamalı eğitim kayıtları, durum etiketleri, sertifika numarası/geçerlilik, güvenli metin, boş durum ve gizleme.')


if __name__ == '__main__':
    main()
