from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);pg=b.new_page(viewport={'width':1600,'height':1000});errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.set_content((out/'AIDEXA-V10-Logo-Calisma-Sayfam.html').read_text());assert pg.locator('.apptile').count()==29;pg.screenshot(path=str(out/'AIDEXA-V10-Logo-Dashboard.png'))
 pg.locator('[data-app="sosyal-inceleme"]').first.click();assert pg.locator('[data-filter]').count()>=21;pg.screenshot(path=str(out/'AIDEXA-V10-Sosyal-Inceleme.png'),full_page=True)
 pg.locator('[data-filter="Dosya no"]').fill('0001');pg.locator('[data-action="apply"]').click();assert pg.locator('tbody tr').count()==1
 pg.locator('[data-action="clear"]').click();assert pg.locator('tbody tr').count()==10
 pg.locator('[data-action="new"]').click();pg.wait_for_timeout(350);assert pg.locator('#detailModal').is_visible();pg.screenshot(path=str(out/'AIDEXA-V10-Kayit-Penceresi.png'));pg.locator('#f0').fill('ÖR-TEST-0001');pg.locator('#modalSave').click();pg.wait_for_timeout(350);assert pg.locator('tbody tr').first.inner_text().find('ÖR-TEST-0001')>=0
 pg.locator('#toggle').click();assert 'collapsed' in pg.locator('#shell').get_attribute('class');pg.locator('#toggle').click()
 pg.locator('[data-action="search"]').click();pg.locator('#searchInput').fill('Kumbara');assert pg.locator('#searchResults button').count()>0;pg.locator('#detailModal .btn-close').click();pg.wait_for_timeout(350)
 n=pg.evaluate('(()=>{let n=0;for(const a of all){for(let i=0;i<a.workspace.sections.length;i++){openApp(a.id,i);if(document.querySelectorAll("tbody tr").length!==10)throw Error(a.id);n++}}return n})()');assert n==87
 pg2=b.new_page(viewport={'width':1600,'height':1000});pg2.on('pageerror',lambda e:errors.append(str(e)));pg2.set_content((out/'AIDEXA-V10-Logo-Birlesik-Prototip.html').read_text());assert pg2.locator('#welcome').is_visible();pg2.locator('#goWork').click();frame=pg2.frame_locator('#workFrame');frame.locator('.apptile').first.wait_for();assert frame.locator('.apptile').count()==29;assert not pg2.locator('#mainNav').is_visible();pg2.screenshot(path=str(out/'AIDEXA-V10-Birlesik-Calisma.png'));frame.locator('[data-action="personal"]').click();pg2.locator('#welcome').wait_for();assert pg2.locator('#mainNav').is_visible();assert not errors,errors
 print('PASS: 29 uygulama / 87 bölüm; 21+ E-SİYS filtre kontrolü; filtreleme, temizleme, yeni kayıt, menü, genel arama, V8-V9 geçişi; JS hatası yok. Chromium set_content ile (file:// ortam politikası engelli).')
 b.close()
