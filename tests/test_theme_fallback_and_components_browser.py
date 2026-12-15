"""DS-02 synthetic regression; selected portal CSS, original table/notice CSS."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from test_portal_token_preview_browser import HTML, V10, PORTAL, snapshot

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / 'shared/design-system'
FIXTURES = ROOT / 'tests/fixtures/design-system'


def load(page, path):
    return page.add_style_tag(content=path.read_text(encoding='utf-8'))


def test_fallback_and_components():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox'])
        try:
            page = browser.new_page(viewport={'width': 1280, 'height': 900}, reduced_motion='reduce')
            for scope, theme, names, file in [('v10', None, V10, 'v10'), ('portal-blue', None, PORTAL, 'ui'), ('portal-blue', 'blue', PORTAL, 'ui'), ('portal-fluent-gray', 'slate', PORTAL, 'ui'), ('portal-night', 'night', PORTAL, 'ui'), ('portal-violet', 'violet', PORTAL, 'ui')]:
                page.set_content('<!doctype html><html lang="tr"><body>' + HTML + '</body></html>')
                if theme:
                    page.evaluate('(t)=>document.documentElement.dataset.theme=t', theme)
                load(page, FIXTURES / (file + '-selected.css'))
                page.wait_for_timeout(200)
                before = snapshot(page, names)
                load(page, SHARED / 'portal-preview-bridge.css')
                page.evaluate('([s,m])=>{document.documentElement.dataset.aidxTokenScope=s;document.documentElement.dataset.aidxPreview=m}', [scope, 'v10' if file == 'v10' else 'portal'])
                assert snapshot(page, names) == before, (scope, 'missing stylesheet')
                token_style = load(page, SHARED / 'factory-tokens.css')
                assert snapshot(page, names) == before, (scope, 'loaded stylesheet')
                token_style.evaluate('e=>e.remove()')
                assert snapshot(page, names) == before, (scope, 'stylesheet removed')
                print('PASS missing/reloaded/removed stylesheet', scope, theme, flush=True)
            for width in (1280, 390):
                page.set_viewport_size({'width': width, 'height': 900})
                page.set_content('''<!doctype html><html lang="tr"><body><main>
<table id="table"><tr><th>Durum</th></tr><tr><td>Örnek</td></tr></table>
<table id="other-table"><tr><th>Diğer</th></tr></table>
<aside class="un-box" id="notice"><h3 class="un-title">Güncelleme</h3><p class="un-sub">Açıklama</p><p class="un-more">Diğer</p><a class="un-link" href="#table">Bilgi</a><button class="un-btn">Kapat</button><button class="un-btn un-primary">Tamam</button><button class="un-btn un-primary" disabled>Bekle</button><p class="un-warn" hidden>Uyarı</p></aside>
<aside class="un-box" id="other-notice" style="display:none"><h3 class="un-title">Diğer</h3></aside></main></body></html>''')
                load(page, ROOT / 'aidexa_people/static/management.css')
                load(page, ROOT / 'aidexa_people/static/update-notice.css')
                load(page, SHARED / 'table-notice-preview-bridge.css')
                selectors = ['#table th','#table td','#other-table th','#notice','#notice .un-title','#notice .un-sub','#notice .un-more','#notice .un-link','#notice .un-btn','#notice .un-primary','#notice .un-primary:disabled','#notice .un-warn','#other-notice']
                def styles():
                    return page.evaluate('''ss=>Object.fromEntries(ss.map(s=>{const c=getComputedStyle(document.querySelector(s));return [s,[c.color,c.backgroundColor,c.borderBottomColor,c.borderBottomWidth,c.padding,c.fontSize,c.borderRadius,c.position,c.zIndex,c.display,c.opacity]]}))''', selectors)
                before = styles()
                page.evaluate('''()=>{for(const [id,s] of [['table','people-table'],['notice','update-notice']]){const e=document.getElementById(id);e.dataset.aidxTokenScope=s;e.dataset.aidxPreview=s}}''')
                assert styles() == before, (width, 'missing component tokens')
                load(page, SHARED / 'factory-tokens.css')
                assert styles() == before, (width, 'factory components')
                page.evaluate('''()=>{document.querySelector('#table').style.setProperty('--aidx-table-header-color','#112233');document.querySelector('#notice').style.setProperty('--aidx-notice-bg','#abcdef')}''')
                after = styles()
                assert after['#table th'][0] == 'rgb(17, 34, 51)'
                assert after['#notice'][1] == 'rgb(171, 205, 239)'
                assert after['#other-table th'] == before['#other-table th']
                assert after['#other-notice'] == before['#other-notice']
                assert after['#notice .un-warn'][9] == 'none'
                assert page.locator('#notice .un-primary:disabled').is_disabled()
                page.locator('#notice .un-primary').first.hover()
                assert page.locator('#notice .un-primary').first.evaluate('e=>getComputedStyle(e).backgroundColor') == 'rgb(27, 38, 53)'
                print('PASS table and notice isolation/fallback/hover', width, flush=True)
        finally:
            browser.close()


if __name__ == '__main__':
    test_fallback_and_components()
