from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    root=Path(__file__).resolve().parents[1]/'aidexa_people/static'
    js=(root/'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';",(root/'live-sync.js').read_text().replace('export function','function'))
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=b.new_page();p.set_content((root/'live-home.html').read_text())
        p.evaluate('''()=>{window.fetch=async(url)=>{if(url.includes('calendar-inbox')){const q=new URL(url,'https://test.invalid').searchParams;const offset=Number(q.get('offset'));return {ok:true,json:async()=>({rows:[{title:q.get('status')+' '+offset,starts:'2026-12-10',key:'a',read_at:'2026-12-10'}],nextOffset:offset===0?20:null})}}return {ok:true,json:async()=>({status:'linked',profile:{type:'staff',first:'Test'},revision:1,social:{notifications:[]},prefs:{}})}}}''')
        p.add_script_tag(content=js);p.wait_for_function("document.querySelector('#greeting').textContent.includes('Test')");p.evaluate("socialDialog('notifications')");p.get_by_text('all 0 ·',exact=False).wait_for();p.get_by_role('button',name='Sonraki sayfa').click();p.get_by_text('all 20 ·',exact=False).wait_for();assert p.get_by_role('button',name='Sonraki sayfa').is_disabled();p.get_by_label('Takvim bildirim filtresi').select_option('unread');p.get_by_text('unread 0 ·',exact=False).wait_for();assert p.get_by_role('button',name='Önceki sayfa').is_disabled();p.evaluate("()=>{window.fetch=async(url)=>url.includes('calendar-inbox')?{ok:true,json:async()=>({rows:[],nextOffset:null})}:{ok:true,json:async()=>({status:'linked',profile:{type:'staff',first:'Test'},revision:1,orgRevision:2,calendarUnread:0,social:{notifications:[]},prefs:{}})}}");p.evaluate("draw({...snapshot,orgRevision:2,calendarUnread:0})");p.get_by_text('Bu filtrede bildirim yok.').wait_for(timeout=10000);assert not p.get_by_text('unread 0 ·',exact=False).count();b.close();print('PASS: inbox filter, next page, boundary controls (mock fetch)')
if __name__=='__main__':main()
