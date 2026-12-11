"""Synthetic browser contract; no external network or real DB."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]; static=root/'aidexa_people/static'
def main():
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=b.new_page();p.route('**/*',lambda r:r.abort());errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  p.set_content((static/'live-home.html').read_text());p.evaluate('''()=>{window.fetch=async()=>({ok:true,json:async()=>({status:'linked',profile:{type:'staff',first:'Test',last:'Personel'},prefs:{},family:[],content:{news:[{title:'Haber <script>',body:'Özet',date:'2026-12-10',url:'https://www.denizfeneri.org.tr/'}],prices:[{title:'Katarakt',region:'Test',unit:'1 adet',kind:'listed',amount:'4200.00',currency:'TRY',stale:true,url:'https://www.denizfeneri.org.tr/'}],daily:{text:'Test mesaj',category:'Özgün iyilik sözü',source:'Test'},status:[]}})})}''');js=(static/'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';",(static/'live-sync.js').read_text().replace('export function','function'));p.add_script_tag(content=js);p.wait_for_function("document.querySelector('#officialNewsCards').textContent.includes('Haber')");assert 'Doğrulama gerekli' in p.locator('#aidPriceCards').inner_text();assert 'Test mesaj' in p.locator('#extra-inspiration').inner_text();assert p.locator('#officialNewsCards script').count()==0;assert not errors,errors;b.close();print('PASS: content cards, stale price warning and safe text (mock fetch)')
if __name__=='__main__':main()
