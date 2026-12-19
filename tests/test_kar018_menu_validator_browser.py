"""KAR-018 K2/K3/K4 tarayıcı denetimi: gerçek portal/v10.css menü genişlikleri ve doğrulayıcı."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
V10 = (ROOT / 'portal/v10.css').read_text(encoding='utf-8')
VALIDATOR = (ROOT / 'shared/design-system/theme-color-validator.mjs').read_text(encoding='utf-8')
FACTORY = (ROOT / 'shared/design-system/factory-tokens.json').read_text(encoding='utf-8')
POLICY = (ROOT / 'shared/design-system/typography-menu-policy.json').read_text(encoding='utf-8')
HTML = '<div class="shell"><aside class="sidebar"><button class="navbutton">Menü</button></aside><main>İçerik</main></div>'
MENU = json.loads(POLICY)['menu']['factory_px']


def expected(width, cls):
    if 'mobileExpanded' in cls and width <= 760:
        return MENU['mobile_expanded_max_760']
    if width <= 760:
        return MENU['compact_max_760']
    if 'collapsed' in cls:
        return MENU['collapsed_desktop']
    return MENU['expanded'] if width > 1150 else MENU['expanded_max_1150']


def run():
    count = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox'])
        try:
            page = browser.new_page(reduced_motion='reduce')
            page.set_content('<!doctype html><html lang="tr"><body>' + HTML + '</body></html>')
            page.add_style_tag(content=V10)
            shell = page.locator('.shell')
            for width in (1280, 1000, 760, 390):
                page.set_viewport_size({'width': width, 'height': 800})
                for cls in ('shell', 'shell collapsed', 'shell mobileExpanded', 'shell mobileExpanded collapsed'):
                    shell.evaluate('(e,c)=>e.className=c', cls)
                    nav = shell.evaluate("e=>getComputedStyle(e).getPropertyValue('--nav').trim()")
                    side = page.locator('.sidebar').evaluate('e=>Math.round(e.getBoundingClientRect().width)')
                    want = expected(width, cls)
                    assert nav == f'{want}px' and side == want, (width, cls, nav, side)
                    count += 1
            # K3 (18.12.2026 kullanıcı kararı): V10 gövde 14px / 20px; önceki 13px/1,45 ve 'ilk yayında görünür değişiklik yok' hükmü değişti.
            font = page.locator('body').evaluate('e=>{const c=getComputedStyle(e);return [c.fontSize,c.lineHeight]}')
            assert font == ['14px', '20px'], font
            # K2/K3: doğrulayıcı modülü tarayıcıda.
            result = page.evaluate('''async ([src,factory,policy])=>{
              const url=URL.createObjectURL(new Blob([src],{type:'text/javascript'}));
              const m=await import(url);const f=JSON.parse(factory),p=JSON.parse(policy);
              const kit=m.validateCandidate(f,'ui-kit',{"button-primary":"#315f97","button-primary-hover":"#315f97","focus":"#3c6da8"});
              const low=m.validateCandidate(f,'ui-kit',{"button-primary":"#ffffff"});
              const t0=m.validateTypography(p,{});
              const t11=m.validateTypography(p,{base_size_px:11});
              const t12=m.validateTypography(p,{base_size_px:12});
              const bad=m.validateTypography(p,{font_family:"x;}body{color:red"});
              const nope=m.validateTypography(p,{letter_spacing:1});
              const nan=m.validateTypography(p,{line_height:NaN});
              return {kitOk:kit.ok,kitWarn:kit.warnings.map(w=>w.code),kitPublish:kit.eligibleForPublish,
                lowOk:low.ok,lowErr:low.errors[0].code,
                t0:[t0.ok,t0.values.base_size_px,t0.values.line_height,t0.eligibleForPublish],
                t11:[t11.ok,t11.errors[0]?.code],t12:t12.ok,bad:bad.errors[0].code,nope:nope.errors[0].code,nan:nan.errors[0].code,
                min:m.CONTRAST_MINIMUM,target:m.CONTRAST_TARGET};
            }''', [VALIDATOR, FACTORY, POLICY])
            assert result['kitOk'] and 'BELOW_TARGET' in result['kitWarn'] and result['kitPublish'] is False, result
            assert not result['lowOk'] and result['lowErr'] == 'LOW_CONTRAST', result
            assert result['t0'] == [True, 14, 1.4286, False], result
            assert result['t11'] == [False, 'BELOW_MIN_FONT_SIZE'] and result['t12'], result
            assert result['bad'] == 'INVALID_FONT_FAMILY' and result['nope'] == 'FIELD_NOT_EDITABLE' and result['nan'] == 'INVALID_NUMBER', result
            assert (result['min'], result['target']) == (4.5, 7), result
            count += 1
        finally:
            browser.close()
    print(f'{count}/17 KAR-018 senaryosu geçti')
    assert count == 17


if __name__ == '__main__':
    run()
