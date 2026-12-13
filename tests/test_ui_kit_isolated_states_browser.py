"""DS-01 original UI Kit, synthetic isolated fixture; no real application or network."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

STATIC = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
HTML = '''<!doctype html><html lang="tr"><head><meta charset="utf-8">
</head>
<body data-crumb="Örnek ekran" data-crumb-module="Yönetim" data-crumb-module-url="/admin">
<header><div><small>Örnek</small><h1>Örnek ekran</h1></div><a id="back" href="/panel">Geri</a></header>
<main><form data-help-form="demo"><label>Ad<input name="name" required></label>
<label>Not<input name="note"></label><button type="button" id="add">+ Yeni kayıt</button>
<button type="button" id="edit">Düzenle</button><button type="button" id="outside">Kapat</button>
</form><dialog id="dlg"><form data-help-form="demo"><label>Not<textarea name="note"></textarea></label></form></dialog></main>
</body></html>'''
HELP = '''window.AIDEXA_FIELD_HELP={demo:{name:{t:'Örnek ad bilgisi',e:'Örnek',r:true},note:{t:'Örnek not bilgisi',r:false}}};'''


def run(browser, width):
    p = browser.new_page(viewport={'width': width, 'height': 900})
    p.set_default_timeout(4000)
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.route('**/*', lambda r: r.abort())
    p.set_content(HTML)
    p.add_style_tag(content=(STATIC / 'ui-kit.css').read_text(encoding='utf-8'))
    p.add_style_tag(content="main > form > label {display:block; margin-bottom:130px} main > form > button {margin:4px}")
    p.add_script_tag(content=HELP)
    p.add_script_tag(content=(STATIC / 'ui-kit.js').read_text(encoding='utf-8'))
    first = p.locator('main > form .fh-btn').nth(0)
    second = p.locator('main > form .fh-btn').nth(1)
    expect(first).to_have_attribute('aria-expanded', 'false')
    pop = p.locator('#' + first.get_attribute('aria-controls'))
    first.click()
    expect(pop).to_be_visible()
    expect(pop).to_have_attribute('role', 'tooltip')
    expect(pop).to_contain_text('Örnek ad bilgisi')
    expect(pop).to_contain_text('Zorunlu')
    expect(p.get_by_role('textbox', name='Ad', exact=True)).to_have_attribute('aria-describedby', pop.get_attribute('id'))
    second.click()
    expect(pop).to_be_hidden()
    other = p.locator('#' + second.get_attribute('aria-controls'))
    expect(other).to_be_visible()
    expect(other).to_contain_text('İsteğe bağlı')
    p.keyboard.press('Escape')
    expect(other).to_be_hidden()
    expect(second).to_be_focused()
    first.click()
    p.locator('#outside').click()
    expect(pop).to_be_hidden()
    print(f'PASS {width}: help content, ARIA, single popup, Escape focus and outside click', flush=True)
    expect(p.locator('.ui-back')).to_have_attribute('href', '/admin')
    expect(p.locator('.ui-crumb [aria-current=page]')).to_have_text('Örnek ekran')
    expect(p.locator('#back')).to_be_hidden()
    for selector, cls in [('#add', 'btn-add'), ('#edit', 'btn-edit')]:
        expect(p.locator(selector)).to_have_class('ui-btn ' + cls)
        expect(p.locator(selector + ' > svg.ui-ico')).to_have_count(1)
    p.evaluate('()=>{AidexaUI.enhance();AidexaUI.enhance()}')
    expect(p.locator('#add > svg.ui-ico')).to_have_count(1)
    p.evaluate("()=>{const f=document.querySelector('main > form');const l=document.createElement('label');l.id='dynamic';l.textContent='Not';const x=document.createElement('input');x.name='note';l.append(x);f.append(l)}")
    dynamic = p.locator('#dynamic .fh-btn')
    expect(dynamic).to_have_count(1)
    dynamic.click()
    dp = p.locator('#' + dynamic.get_attribute('aria-controls'))
    expect(dp).to_be_visible()
    p.evaluate("()=>document.querySelector('#dynamic').remove()")
    expect(dp).to_have_count(0)
    print(f'PASS {width}: breadcrumb, back, button icons, idempotence and dynamic cleanup', flush=True)
    p.evaluate("()=>document.querySelector('#dlg').showModal()")
    modal_help = p.locator('#dlg .fh-btn')
    modal_help.click()
    expect(p.locator('#dlg .fh-pop')).to_be_visible()
    p.keyboard.press('Escape')
    expect(p.locator('#dlg .fh-pop')).to_be_hidden()
    expect(p.locator('#dlg')).to_be_visible()
    expect(modal_help).to_be_focused()
    assert not errors, errors
    print(f'PASS {width}: modal tooltip containment and Escape', flush=True)
    p.close()


if __name__ == '__main__':
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH', '/usr/bin/chromium'), args=['--no-sandbox'])
        try:
            for width in (1280, 390):
                run(b, width)
        finally:
            b.close()
