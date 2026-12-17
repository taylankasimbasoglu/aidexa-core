"""DS-02 isolated browser check; selected-source mode is not full CSS regression."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / 'shared/design-system/factory-tokens.css'
BRIDGE = ROOT / 'shared/design-system/portal-preview-bridge.css'
HTML = '''<div class="shell"><aside class="sidebar"><button class="navbutton active">Menü</button></aside><main><div class="panel glass">Örnek panel</div><button class="btn">Ekle</button><div class="module-flyout">Alt menü</div></main></div>'''
V10 = '--bg --card --line --text --sub --blue --light --nav --gold'.split()
PORTAL = '--bg --surface --side --side2 --ink --muted --accent --accent2 --line --shadow --radius --card --focus'.split()


def snapshot(page, names):
    return page.evaluate('''names => {
      const root=getComputedStyle(document.documentElement);
      const vars=Object.fromEntries(names.map(n=>[n,root.getPropertyValue(n).trim()]));
      const styles=Object.fromEntries(['body','.shell','.sidebar','.navbutton','.panel','.btn','.module-flyout'].map(s=>{
        const c=getComputedStyle(document.querySelector(s));
        return [s,[c.color,c.backgroundColor,c.backgroundImage,c.borderTopColor,c.borderRadius,c.boxShadow,c.gridTemplateColumns,c.zIndex,c.position,c.transitionDuration]];
      })); return {vars,styles};
    }''', names)


def run(selected=False):
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox'])
        count=0
        page=browser.new_page(reduced_motion="reduce")
        try:
            for scope,theme,names,file in [('v10',None,V10,'v10'),('portal-blue',None,PORTAL,'ui'),('portal-blue','blue',PORTAL,'ui'),('portal-fluent-gray','slate',PORTAL,'ui'),('portal-night','night',PORTAL,'ui'),('portal-violet','violet',PORTAL,'ui')]:
                for width in (1280,1024,390):
                    page.set_viewport_size({'width':width,'height':900})
                    page.set_content('<!doctype html><html lang="tr"><body>'+HTML+'</body></html>')
                    if theme: page.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
                    source=(ROOT/'tests/fixtures/design-system'/(file+'-selected.css')) if selected else (ROOT/'portal'/(file+'.css'))
                    for path in (source,TOKENS,BRIDGE):page.add_style_tag(content=path.read_text(encoding='utf-8'))
                    page.wait_for_timeout(250)
                    before=snapshot(page,names)
                    page.evaluate('(s)=>document.documentElement.dataset.aidxTokenScope=s',scope)
                    assert snapshot(page,names)==before,(scope,width,'token only')
                    mode='v10' if file=='v10' else 'portal'
                    page.evaluate('(m)=>document.documentElement.dataset.aidxPreview=m',mode)
                    assert snapshot(page,names)==before,(scope,width,'factory parity')
                    if file=='v10':
                        shell=page.locator('.shell')
                        for cls,nav in [('shell',248 if width>1150 else 220 if width>760 else 64),('shell collapsed',72 if width>760 else 64)]+([('shell mobileExpanded',218),('shell mobileExpanded collapsed',218)] if width<=760 else []):
                            shell.evaluate('(e,c)=>e.className=c',cls)
                            assert shell.evaluate("e=>getComputedStyle(e).getPropertyValue('--nav').trim()") == f'{nav}px'
                        assert page.locator('.module-flyout').evaluate('e=>getComputedStyle(e).zIndex')=='1050'
                        assert page.locator('.module-flyout').evaluate('e=>getComputedStyle(e).transitionDuration')=='0s'
                    page.evaluate("()=>document.documentElement.style.setProperty('--aidx-page-bg','#112233')")
                    assert page.locator('body').evaluate('e=>getComputedStyle(e).backgroundColor')=='rgb(17, 34, 51)'
                    if file=='ui':
                        page.evaluate("()=>document.documentElement.dataset.theme='unknown'")
                        assert page.locator('body').evaluate('e=>getComputedStyle(e).backgroundColor')!='rgb(17, 34, 51)'
                    page.evaluate("()=>delete document.documentElement.dataset.aidxPreview")
                    assert page.locator('body').evaluate('e=>getComputedStyle(e).backgroundColor')!='rgb(17, 34, 51)'
                    print('PASS',scope,theme,width)
                    count+=1
        finally: browser.close()
        print(f'{count}/18 scenarios passed; selected-source={selected}')


def test_portal_token_preview():
    run()


if __name__=='__main__':
    run(selected=os.getenv('AIDEXA_SELECTED_FIXTURE')=='1')
