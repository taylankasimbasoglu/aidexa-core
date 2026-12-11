from pathlib import Path
from playwright.sync_api import sync_playwright
p=Path(__file__).resolve().parent
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']); page=b.new_page(viewport={'width':1600,'height':950}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content((p/'AIDEXA-V10-Logo-Calisma-Sayfam.html').read_text());page.locator('[data-app="sosyal-inceleme"]').first.click();page.locator('[data-filter="Dosya no"]').fill('0001');page.locator('[data-action="apply"]').click();page.locator('#toggle').click()
 group=page.locator('[data-group="giyim-yardimi-ve-magaza-operasyonlari"]');before=page.evaluate('JSON.stringify({id:current.id,section,filter,draft,rows:document.querySelector("tbody").innerText})');page.evaluate('window.testFilterNode=document.querySelector("[data-filter]")');width=page.locator('.main').bounding_box()['width'];group.click();fly=page.locator('#moduleFlyout');assert fly.is_visible();assert page.evaluate('JSON.stringify({id:current.id,section,filter,draft,rows:document.querySelector("tbody").innerText})')==before and page.evaluate('window.testFilterNode===document.querySelector("[data-filter]")');assert page.locator('.main').bounding_box()['width']==width;assert fly.bounding_box()['x']>=page.locator('.sidebar').bounding_box()['width'];assert group.get_attribute('aria-expanded')=='true';page.screenshot(path='/mnt/data/AIDEXA-V10-Logo-Acilir-Modul-Menusu.png')
 fly.locator('[data-fly-expand]').first.click();assert fly.locator('.fly-section').count()>0;page.screenshot(path='/mnt/data/AIDEXA-V10-Logo-Alt-Menu.png');page.keyboard.press('Escape');assert not fly.is_visible();assert group.get_attribute('aria-expanded')=='false';
 assert page.evaluate('JSON.stringify({id:current.id,section,filter,draft,rows:document.querySelector("tbody").innerText})')==before and page.evaluate('window.testFilterNode===document.querySelector("[data-filter]")')
 group.click();group.click();assert not fly.is_visible();group.click();page.locator('#crumbTitle').click();assert not fly.is_visible();assert page.evaluate('JSON.stringify({id:current.id,section,filter,draft,rows:document.querySelector("tbody").innerText})')==before and page.evaluate('window.testFilterNode===document.querySelector("[data-filter]")')
 n=0
 for x in page.locator('[data-group]').all():
  x.click();assert fly.is_visible();assert fly.locator('.fly-app').count()>0;n+=1
 assert n==10
 page.keyboard.press('Escape');group.click();fly.locator('[data-fly-expand]').first.click();sec=fly.locator('.fly-section').last;title=sec.inner_text();sec.click();assert not fly.is_visible();assert 'collapsed' in page.locator('#shell').get_attribute('class');assert title in page.locator('#content').inner_text();
 page.locator('#toggle').click();assert 'collapsed' not in page.locator('#shell').get_attribute('class');group.click();assert not fly.is_visible()
 mobile=b.new_page(viewport={'width':390,'height':844});mobile.on('pageerror',lambda e:errors.append(str(e)));mobile.set_content((p/'AIDEXA-V10-Logo-Calisma-Sayfam.html').read_text());mobile.locator('[data-group="sosyal-yardim-hizmetleri"]').click();f=mobile.locator('#moduleFlyout');assert f.is_visible();r=f.bounding_box();assert r['x']+r['width']<=390 and r['y']+r['height']<=844;mobile.locator('#toggle').click();assert not f.is_visible()
 assert not errors,errors
 print('PASS: 10 modül flyout, içerik/filtre/genişlik korunumu, alt bölüm seçimi, aynı ikon/dış tıklama/Escape, mobil sınırlar, JS hatası yok.')
 b.close()
