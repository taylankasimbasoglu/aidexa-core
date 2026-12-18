"""EXA-71 (18.12.2026 kullanıcı kararları): tek odak #3C6DA8, V10 gövde 14/20, portal-night metin değişkeni, K-4 58px üst çubuk."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = (ROOT / 'portal/vendor/bootstrap.min.css').read_text(encoding='utf-8')
V10 = (ROOT / 'portal/v10.css').read_text(encoding='utf-8')
UI = (ROOT / 'portal/ui.css').read_text(encoding='utf-8')
ADMIN = (ROOT / 'portal/admin.css').read_text(encoding='utf-8')
FOCUS = 'rgb(60, 109, 168)'
V10_HTML = ('<body><button class="btn btn-primary" id="b1">A</button><button class="btn btn-add" id="b2">B</button>'
            '<input class="form-control" id="i1"><select class="form-select" id="s1"><option>x</option></select>'
            '<input type="checkbox" class="form-check-input" id="c1"><a href="#" id="a1">l</a><button class="btn-close" id="x1"></button></body>')


def focus_style(page, sel):
    page.evaluate('(s)=>{document.activeElement&&document.activeElement.blur();document.querySelector(s).focus()}', sel)
    return page.evaluate('''(s)=>{const c=getComputedStyle(document.querySelector(s));return [c.outlineStyle,c.outlineWidth,c.outlineColor,c.boxShadow]}''', sel)


def run():
    count = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox'])
        try:
            page = browser.new_page(reduced_motion='reduce')
            # K-1: V10 gövde 14px / 20px
            page.set_content('<!doctype html><html lang="tr">' + V10_HTML + '</html>')
            page.add_style_tag(content=BOOTSTRAP); page.add_style_tag(content=V10)
            assert page.locator('body').evaluate('e=>{const c=getComputedStyle(e);return [c.fontSize,c.lineHeight]}') == ['14px', '20px']
            count += 1
            # Tek odak: klavye odağı, 3px solid #3C6DA8, Bootstrap gölgesi yok
            page.keyboard.press('Tab')
            for sel in ('#b1', '#b2', '#i1', '#s1', '#c1', '#a1', '#x1'):
                page.evaluate('(s)=>document.querySelector(s).focus()', sel)
                page.keyboard.press('Shift+Tab'); page.keyboard.press('Tab')   # klavye ile gelen odak :focus-visible olur
                style = page.evaluate('''(s)=>{const e=document.querySelector(s);const c=getComputedStyle(e);return [e.matches(':focus-visible'),c.outlineStyle,c.outlineWidth,c.outlineColor,c.boxShadow]}''', sel)
                assert style[0] and style[1:4] == ['solid', '3px', FOCUS] and style[4] == 'none', (sel, style)
                count += 1
            # Odak rengi açık zeminde #3C6DA8: beyaz ve #F3F5F7 üzerinde >= 3:1 (statik WCAG hesabı)
            def lum(h):
                c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
                c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
                return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
            for bg in ('#ffffff', '#f3f5f7'):
                a, b = sorted([lum('#3c6da8'), lum(bg)], reverse=True)
                assert (a + .05) / (b + .05) >= 3
            count += 1
            # portal-night: vurgu metni ayrı değişken, düğme zemini #1876D9 kalır
            page = browser.new_page(reduced_motion='reduce')
            for theme, text in (('night', 'rgb(69, 150, 234)'), ('blue', 'rgb(8, 101, 211)')):
                page.set_content('<!doctype html><html lang="tr" data-theme="' + theme + '"><body><span class="eyebrow">E</span><span class="app-notice-icon">!</span><button class="btn primary">K</button></body></html>')
                page.add_style_tag(content=UI)
                for sel in ('.eyebrow', '.app-notice-icon'):
                    assert page.locator(sel).evaluate('e=>getComputedStyle(e).color') == text, (theme, sel)
                var = page.evaluate("()=>getComputedStyle(document.documentElement).getPropertyValue('--portal-accent-text').trim()")
                assert var == ('#4596ea' if theme == 'night' else ''), (theme, var)
                if theme == 'night':
                    assert page.evaluate("()=>getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()") == '#1876d9'
                    assert page.locator('.btn.primary').evaluate('e=>getComputedStyle(e).backgroundImage').count('rgb(24, 118, 217)') == 1
                count += 1
            # K-4: yönetim üst çubuğu 58px; iki satırlı (dar) başlıkta en az 58px
            page.set_content('<!doctype html><html lang="tr"><body><div class="adm"><aside class="adm-side">m</aside><main class="adm-main"><header class="adm-top"><strong>Başlık</strong><span>sağ</span></header></main></div></body></html>')
            page.add_style_tag(content=ADMIN)
            page.set_viewport_size({'width': 1280, 'height': 800})
            assert page.locator('.adm-top').evaluate('e=>getComputedStyle(e).height') == '58px'
            page.set_viewport_size({'width': 390, 'height': 800})
            assert page.locator('.adm-top').evaluate('e=>getComputedStyle(e).minHeight') == '58px'
            assert page.locator('.adm-top').evaluate('e=>e.getBoundingClientRect().height') >= 58
            count += 1
        finally:
            browser.close()
    print(f'{count} DS karar senaryosu geçti')


def test_ds_focus_typography():
    run()


if __name__ == '__main__':
    run()
