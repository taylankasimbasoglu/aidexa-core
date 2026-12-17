"""EXA-60 / KAR-021: Şehir yönetiminde "Fotoğrafı kaldır" artık tarayıcının yerel onay kutusu yerine ortak AidexaUI onay penceresini açar.
Vazgeç sunucuya yazmaz; Kaldır yazar. Sentetik veri, HTTP/DB yok."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];static=root/'aidexa_people/static'
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or '/usr/bin/chromium',args=['--no-sandbox'])
        p=b.new_page(viewport={'width':1440,'height':900});errors=[];native=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:(native.append(d.message),d.dismiss()))
        p.set_content((static/'city.html').read_text())
        p.add_style_tag(content=(static/'management.css').read_text()+(static/'city.css').read_text()+(static/'ui-kit.css').read_text())
        p.evaluate('''()=>{window.data={cities:[{code:'antalya',name:'Antalya',latitude:36.89,longitude:30.7,active:true,interval_seconds:7,version:1}],images:[1,2,3].map(slot=>({city_code:'antalya',slot,title:'Örnek',note:'',attribution:'Sentetik',active:slot===1,version:1,uploaded:slot===1})),default:{version:1,active:false,uploaded:false}}
window.puts=[]
window.fetch=async(url,opt)=>{if(opt&&opt.method==='PUT'){const body=JSON.parse(opt.body);puts.push(body);const slot=Number(url.split('/').at(-1));Object.assign(data.images.find(x=>x.slot===slot),{active:false,uploaded:false,version:2})}
return {ok:true,json:async()=>url.endsWith('/context')?{csrf:'example-only-token'}:structuredClone(data)}}}''')
        p.add_script_tag(content=(static/'ui-kit.js').read_text())
        p.add_script_tag(content=(static/'city.js').read_text())
        first=p.locator('.cityphotos article').first;first.wait_for()
        dlg=p.locator('dialog.ui-dialog')
        first.get_by_role('button',name='Fotoğrafı kaldır').click();dlg.wait_for()
        assert dlg.get_by_role('heading').inner_text()=='Fotoğraf kaldırılsın mı?'
        assert 'Bu işlem geri alınamaz.' in dlg.inner_text()
        names=[x.inner_text() for x in dlg.get_by_role('button').all()]
        assert names==['Vazgeç','Kaldır'],names
        assert p.evaluate("document.activeElement.textContent")=='Vazgeç'
        dlg.get_by_role('button',name='Vazgeç').click();p.wait_for_timeout(200)
        assert p.evaluate('puts.length')==0
        first.get_by_role('button',name='Fotoğrafı kaldır').click();dlg.wait_for()
        p.keyboard.press('Escape');p.wait_for_timeout(200)
        assert p.evaluate('puts.length')==0
        first.get_by_role('button',name='Fotoğrafı kaldır').click();dlg.wait_for()
        dlg.get_by_role('button',name='Kaldır').click()
        p.wait_for_function('puts.length===1')
        assert p.evaluate('puts[0].remove===true && puts[0].active===false')
        p.get_by_text('Fotoğraf kaldırıldı.',exact=True).wait_for()
        assert native==[],native
        assert not errors,errors
        b.close()
    print('PASS: ortak onay penceresi (Vazgeç/Esc yazmaz, Kaldır yazar, yerel confirm yok)')
if __name__=='__main__':main()
