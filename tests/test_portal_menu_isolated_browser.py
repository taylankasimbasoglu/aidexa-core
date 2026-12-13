"""DS-01: original portal JS excerpts, isolated DOM fixture (not full portal acceptance).
Run directly from repository. AIDEXA_EXCERPT_DIR optionally points to verified source excerpts.
No real server, credentials, navigation, production writes or real application data.
"""
import hashlib
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {'search': (944, 0x04116d59), 'key': (220, 0xcf654444), 'menu': (9601, 0x142b55cc)}
SOURCE_BLOB = 'a8c5154e3e8844eda4eedab88d40b903433c0bd7'


def source_fragments():
    folder = os.getenv('AIDEXA_EXCERPT_DIR')
    if folder:
        parts = {k: (Path(folder) / (k+'-excerpt.js')).read_text(encoding='utf-8').rstrip('\n') for k in EXPECTED}
    else:
        raw = (ROOT / 'portal/portal.js').read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == SOURCE_BLOB, 'Source changed; review excerpt boundaries before updating baseline'
        lines = raw.decode('utf-8').split('\n')
        parts = {'search': lines[90], 'key': lines[104], 'menu': '\n'.join(lines[105:141])}
    for key, s in parts.items():
        b=s.encode('utf-16-le'); h=2166136261
        for i in range(0,len(b),2): h=((h ^ (b[i]+256*b[i+1]))*16777619)&0xffffffff
        assert (len(b)//2,h)==EXPECTED[key], (key,'excerpt mismatch')
    return '\n'.join(parts.values())

HTML = '''<!doctype html><html lang="tr"><style>
[hidden]{display:none!important} .sidebar{position:fixed;left:0;top:0;width:220px;height:100vh;background:#eee}
#shell.collapsed .sidebar{width:64px} #nav button{display:block;margin:10px} #moduleFlyout,#profileMenu{position:fixed;background:white;border:1px solid #666;padding:8px;z-index:5} .fly-app{display:inline-block} .fly-item{margin:6px} #profileMenu button{display:block} main{margin-left:245px} #profileBtn{position:fixed;right:10px;top:10px} #outside{position:fixed;right:10px;bottom:10px}
@media(max-width:760px){.sidebar{width:64px} #shell.mobileExpanded .sidebar{width:218px} main{margin-left:80px}}
</style><body><div id="shell"><aside class="sidebar"><button id="toggle">Menü</button><div class="navscroll"><nav id="nav"><button data-group="a" aria-expanded="false">A</button><button data-group="b" aria-expanded="false">B</button></nav><nav id="navBottom"><button>Alt</button></nav></div></aside><main><button id="profileBtn" data-profile>Profil</button><button id="outside">Dış alan</button><div id="searchFixture"></div></main></div><div id="moduleFlyout" hidden></div><div id="profileMenu" hidden><button id="menuPersonal">Benim sayfam</button><button id="menuAdmin">Yönetim</button><button id="menuLogout">Çıkış</button></div><dialog id="logoutDialog"><button id="logoutCancel">Vazgeç</button></dialog></body></html>'''
# Context, catalog, icon, modal, storage and routing adapters are synthetic. Original
# search normalization and escape helper definitions copied from portal.js lines 2 and 8.
PRELUDE = '''const $=id=>document.getElementById(id),esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const tr=s=>String(s??'').toLocaleLowerCase('tr-TR');
const CATALOG=[{id:'a',title:'İnsan Kaynakları',icon:'a',apps:[{id:'a1',title:'İzinler',short:'İzin',icon:'x',workspace:{sections:[{title:'İzin talepleri'},{title:'İzin özeti'}]}}]},{id:'b',title:'Lojistik',icon:'b',apps:[{id:'b1',title:'Depo',short:'Depo',icon:'y',workspace:{sections:[{title:'Stok'}]}}]}];
const PERSONEL=null,all=CATALOG.flatMap(g=>g.apps),route={kind:'group',group:{id:'a'}},section=0,personalAvailable=false,PERSONAL='/synthetic-personel',context={admin_available:false};
const groupById=id=>CATALOG.find(x=>x.id===id)||(PERSONEL&&PERSONEL.id===id?PERSONEL:undefined);
const storage={set:(k,v)=>{window.saved=[k,v]}}, icon=()=>'', go=()=>{}, act=()=>{};
function modal(title,body){$('searchFixture').innerHTML=body}
window.opened=[];window.open=(url,name)=>{opened.push([url,name]);return{focus(){}}};
'''


def run(browser, width):
    page=browser.new_page(viewport={'width':width,'height':850}, has_touch=width<760)
    page.set_default_timeout(4000); errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.route('**/*',lambda r:r.abort())
    page.set_content(HTML)
    page.add_script_tag(content=PRELUDE+'\n'+source_fragments()+'\n$("toggle").onclick=toggle;$("nav").onclick=e=>{const b=e.target.closest("[data-group]");if(b)toggleFlyout(b.dataset.group,b)};')
    a=page.locator('[data-group=a]');b=page.locator('[data-group=b]');fly=page.locator('#moduleFlyout')
    # Use explicit PointerEvent to test hover logic independent of cursor geometry.
    a.dispatch_event('pointerover',{'pointerType':'mouse'});expect(fly).to_be_visible();expect(a).to_have_attribute('aria-expanded','true')
    b.dispatch_event('pointerover',{'pointerType':'mouse'});expect(a).to_have_attribute('aria-expanded','false');expect(b).to_have_attribute('aria-expanded','true');expect(fly).to_contain_text('Lojistik')
    page.locator('#navBottom button').dispatch_event('pointerover',{'pointerType':'mouse'});expect(fly).to_be_hidden()
    print(f'PASS {width}: hover, single flyout and bottom-menu close',flush=True)
    page.evaluate("()=>toggleFlyout('a',document.querySelector('[data-group=a]'))")
    expect(fly.locator('.fly-app')).to_be_focused();page.keyboard.press('Home');expect(fly.locator('.fly-title')).to_be_focused();page.keyboard.press('End');expect(fly.locator('.fly-expand')).to_be_focused()
    page.keyboard.press('Escape');expect(fly).to_be_hidden();expect(a).to_be_focused()
    page.evaluate("()=>toggleFlyout('a',document.querySelector('[data-group=a]'))")
    fly.locator('[data-fly-expand]').click();expect(fly.locator('[data-fly-section]')).to_have_count(2);expect(fly.locator('[data-fly-expand]')).to_have_attribute('aria-expanded','true')
    fly.locator('[data-fly-section="1"]').click();expect(fly).to_be_hidden();assert page.evaluate('opened')==[['/a1#s1','aidexa-mod-a']]
    print(f'PASS {width}: flyout keyboard, expand, named module navigation',flush=True)
    page.evaluate("()=>toggleFlyout('a',document.querySelector('[data-group=a]'))")
    page.locator('#outside').click();expect(fly).to_be_hidden()
    page.locator('#toggle').click();expect(page.locator('#shell')).to_have_class('mobileExpanded' if width<760 else 'collapsed');expect(page.locator('#toggle')).to_have_attribute('aria-expanded','true' if width<760 else 'false')
    page.locator('#toggle').click();expect(page.locator('#shell')).to_have_class('');print(f'PASS {width}: outside dismissal, responsive sidebar toggle',flush=True)
    p=page.locator('#profileBtn');p.click();expect(p).to_have_attribute('aria-expanded','true');expect(page.locator('#menuAdmin')).to_have_count(0);expect(page.locator('#menuPersonal')).to_have_count(0);expect(page.locator('#menuLogout')).to_be_focused();page.keyboard.press('ArrowDown');expect(page.locator('#menuLogout')).to_be_focused();page.keyboard.press('Escape');expect(p).to_be_focused();expect(page.locator('#profileMenu')).to_be_hidden()
    p.click();page.locator('#menuLogout').click();expect(page.locator('#logoutDialog')).to_be_visible();expect(page.locator('#logoutCancel')).to_be_focused();page.locator('#logoutCancel').click();expect(page.locator('#logoutDialog')).to_be_hidden()
    print(f'PASS {width}: profile menu, unavailable options, keyboard, logout cancel',flush=True)
    page.keyboard.press('Control+k');q=page.locator('#searchInput');expect(q).to_be_focused();q.fill('İZİN');expect(page.locator('#searchResults button')).to_have_count(3);q.fill('DEPO');expect(page.locator('#searchResults button')).to_have_count(2)
    q.fill('bulunmayan');expect(page.locator('#searchResults')).to_contain_text('Sonuç yok.')
    assert not errors,errors
    print(f'PASS {width}: Ctrl+K, Turkish case search, empty result',flush=True);page.close()


if __name__=='__main__':
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
        try:
            for width in (1280,390):run(b,width)
        finally:b.close()
