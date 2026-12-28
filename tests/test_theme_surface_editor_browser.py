"""DS-07 / EXA-64 tarayici testi: /tasarim-yonetimi degrade ve golge duzenleyicisi.
Sayfa diskten sunulur; API yanitlari sentetik (veritabani, oturum ve gercek veri yok). Test gevsetilmez; pytest gerekmez."""
import json
import pathlib
import re

from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture

ROOT = pathlib.Path(__file__).resolve().parents[1]
STATIC = ROOT / 'aidexa_people' / 'static'
BASE = '/panel/people-v1'
GRAD_CSS = 'linear-gradient(145deg,#ffffff 0%,#e7f2ff 100%)'

FACTORY = {'portal-blue': {'text': '#1f2a3a', 'text-muted': '#5b6b82'}, 'v10': {'text': '#1f2a3a'}}
EDITABLE = {'portal-blue': ['text', 'text-muted'], 'v10': ['text']}
SURFACE = {'portal-blue': {'card-bg': {'type': 'gradient', 'text_on': ['text', 'text-muted']}, 'panel-shadow': {'type': 'shadow'}}, 'v10': {}}
LIMITS = {'gradient': {'angle_deg': [0, 360], 'stops': [2, 4], 'position_pct': [0, 100]}, 'shadow': {'layers': [1, 3]}}


def luminance(hex_color):
    vals = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    vals = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def ratio(a, b):
    la, lb = sorted([luminance(a), luminance(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def server_catalog():
    return {'catalog': {'factory': {'color': FACTORY}, 'editable': {'color': EDITABLE}, 'surface': SURFACE, 'surfaceLimits': LIMITS,
                        'limits': {}}, 'active': [], 'items': []}


def serve(route, request, state):
    path = request.url.split('?')[0].replace('http://aidexa.test', '')
    if path.startswith(BASE + '/ui/'):
        name = path[len(BASE + '/ui/'):]
        ctype = 'text/css' if name.endswith('.css') else 'text/javascript' if name.endswith(('.js', '.mjs')) else 'text/html'
        return route.fulfill(status=200, body=(STATIC / name).read_bytes(), content_type=ctype + '; charset=utf-8')
    if path == BASE + '/admin/context':
        return route.fulfill(status=200, body=json.dumps({'csrf': 'test-csrf'}), content_type='application/json')
    if path == BASE + '/admin/theme':
        return route.fulfill(status=200, body=json.dumps(server_catalog()), content_type='application/json')
    if path == BASE + '/admin/theme/logo':
        return route.fulfill(status=200, body=json.dumps({'active': None, 'items': []}), content_type='application/json')
    if path == BASE + '/me/theme':
        if marka_fixture.sun(route): return
        return route.fulfill(status=404, body='{}', content_type='application/json')
    if path == BASE + '/admin/theme/preview':
        state['previews'].append(json.loads(request.post_data or '{}'))
        if state.get('forbid'):
            return route.fulfill(status=403, body=json.dumps({'error': 'yetkisiz'}), content_type='application/json')
        body = {'report': {'ok': True, 'errors': [], 'checks': [{'foreground': '#1f2a3a', 'background': '#ffffff', 'ratio': 13.1, 'pass': True}],
                           'typedChecks': [{'key': 'card-bg', 'foreground': 'text', 'background': '#ffffff', 'ratio': 13.1, 'pass': True, 'meetsTarget': True}],
                           'typed': {'card-bg': {'value': {}, 'css': GRAD_CSS}}, 'colors': {'text': '#1f2a3a', 'text-muted': '#5b6b82'}}}
        return route.fulfill(status=200, body=json.dumps(body), content_type='application/json')
    if path.startswith(BASE + '/admin/theme/revisions'):
        return route.fulfill(status=200, body=json.dumps({'id': 'r1', 'version': 1}), content_type='application/json')
    if marka_fixture.sun(route): return
    return route.fulfill(status=404, body='{}', content_type='application/json')


def open_page(browser):
    ctx = browser.new_context(viewport={'width': 1150, 'height': 900}, locale='tr-TR')
    page = ctx.new_page()
    state = {'previews': []}
    page.route(re.compile(r'.*/panel/people-v1/.*'), lambda route, request: serve(route, request, state))
    page.goto('http://aidexa.test' + BASE + '/ui/theme-admin.html')
    page.wait_for_selector('.tp-surface fieldset[data-key="card-bg"]')
    # Kayitli degeri olmayan alan once 'Düzenle' ile acilir; duzenleyici ancak o zaman gorunur.
    page.locator('fieldset[data-key="card-bg"]').get_by_role('button', name='Düzenle').click()
    page.wait_for_selector('fieldset[data-key="card-bg"] input[data-field="angle"]')
    return ctx, page, state


def test_editor_renders_typed_fields_with_svg_icons_and_primary_button(browser):
    ctx, page, _ = open_page(browser)
    try:
        assert page.locator('.tp-surface fieldset[data-key="panel-shadow"]').count() == 1
        for btn in page.locator('.tp-surface button').all():
            assert btn.locator('svg').count() == 1, btn.text_content()
        save = page.locator('.tp-surface button.btn-primary', has_text='Kaydet')
        bg = save.evaluate("el => getComputedStyle(el).backgroundColor")
        assert bg == 'rgb(29, 99, 237)', bg  # #1d63ed
        assert ratio('#ffffff', '#1d63ed') >= 4.5
    finally:
        ctx.close()


def test_preview_css_comes_from_server_and_contrast_is_listed(browser):
    ctx, page, _ = open_page(browser)
    try:
        page.locator('.tp-surface').get_by_role('button', name='Önizle').click()
        page.wait_for_function("() => document.querySelector('[data-preview=\"card-bg\"]').style.backgroundImage.includes('linear-gradient')")
        assert page.locator('ul[aria-label="Degrade kontrast raporu"] li').first.get_attribute('class') == 'tp-good'
    finally:
        ctx.close()


def test_out_of_range_angle_is_refused_with_message_and_not_sent(browser):
    ctx, page, state = open_page(browser)
    try:
        page.wait_for_timeout(600)  # 'Düzenle' ile tetiklenen onizleme debounce bitmeden sayilmaz
        before = len(state['previews'])
        angle = page.locator('fieldset[data-key="card-bg"] input[data-field="angle"]')
        angle.fill('400')
        angle.dispatch_event('change')
        page.wait_for_function("() => document.querySelector('[aria-live]').textContent.includes('Degrade değeri geçersiz')")
        page.wait_for_timeout(500)
        assert len(state['previews']) == before, 'gecersiz deger onizlemeye gitmemeli'
    finally:
        ctx.close()


def test_valid_change_is_previewed_with_typed_override(browser):
    ctx, page, state = open_page(browser)
    try:
        angle = page.locator('fieldset[data-key="card-bg"] input[data-field="angle"]')
        angle.fill('90')
        angle.dispatch_event('change')
        page.wait_for_timeout(700)  # onizleme 300 ms gecikmeli (debounce)
        last = state['previews'][-1]
        assert last['overrides']['card-bg']['angle'] == 90 and last['scope'] == 'portal-blue'
    finally:
        ctx.close()


def test_forbidden_preview_shows_authorization_message(browser):
    ctx, page, state = open_page(browser)
    try:
        state['forbid'] = True
        angle = page.locator('fieldset[data-key="card-bg"] input[data-field="angle"]')
        angle.fill('30')
        angle.dispatch_event('change')
        page.wait_for_function("() => document.querySelector('[aria-live]').textContent.includes('yetkiniz yok')", timeout=5000)
    finally:
        ctx.close()


def test_scope_without_typed_fields_shows_empty_state(browser):
    ctx, page, _ = open_page(browser)
    try:
        page.select_option('select[aria-label="Tema kapsamı"]', 'v10')
        page.wait_for_function("() => document.querySelector('.tp-surface').textContent.includes('alanı yok')")
        assert page.locator('.tp-surface fieldset').count() == 0
    finally:
        ctx.close()


TESTS = [test_editor_renders_typed_fields_with_svg_icons_and_primary_button, test_preview_css_comes_from_server_and_contrast_is_listed,
         test_out_of_range_angle_is_refused_with_message_and_not_sent, test_valid_change_is_previewed_with_typed_override,
         test_forbidden_preview_shows_authorization_message, test_scope_without_typed_fields_shows_empty_state]

if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for t in TESTS:
                t(browser)
                print(f'PASS {t.__name__}')
        finally:
            browser.close()
