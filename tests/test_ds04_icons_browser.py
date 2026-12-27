"""EXA-61 / DS-04 tarayıcı testi: ortak icon() bileşeni, 20 varsayılan simge kaydı ve tek sprite doğruluğu.

Yalnız sentetik route/fixture (portal_v10_fixture); gerçek HTTP/Keycloak/Postgres yok.
1) V10 icon() her anahtar için EXA-61 öncesi çizimi üretir (tests/fixtures/ds04_v10_icon_baseline.json).
2) EXA-70 (20.12.2026): varsayılan 'file' kaydı kalmadı; her katalog kaydı kendi çizimini (doğrudan veya takma ad) gösterir;
   diğer katalog kayıtları kendi çizimini gösterir; simgeler aria-hidden, erişilebilir ad düğme/bağlantıdadır.
3) Sprite'taki her ui sembolü satır içi icon() ile, her art sembolü özgün dosyayla piksel olarak aynı çizilir.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402

ROOT = fx.ROOT
BASE = json.loads((ROOT / 'tests/fixtures/ds04_v10_icon_baseline.json').read_text(encoding='utf-8'))
CAT = json.loads((ROOT / 'shared/design-system/icons/dist/icon-catalog.json').read_text(encoding='utf-8'))
DICT = json.loads((ROOT / 'shared/design-system/icons/dist/icon-dictionary.json').read_text(encoding='utf-8'))
SPRITE = (ROOT / 'shared/design-system/icons/dist/aidexa-icons.svg').read_text(encoding='utf-8')
# Çalışma zamanı sözlüğü (temel 43 + 3 yeni simge); temel anahtarların birebir aynılığı test_ds04_icons.py'de doğrulanır.
_JS = (ROOT / 'portal/portal.js').read_text(encoding='utf-8')
P = dict(re.findall(r"'([^']+)':'([^']*)'", re.search(r'const paths=\{(.*?)\};\n', _JS).group(1)))
A = BASE['aliases']
CUR_A = json.loads((ROOT / 'shared/design-system/icons/src/ui/aliases.json').read_text(encoding='utf-8'))
# EXA-70: güncel çalışma zamanı eşlemesi (16 eksik anahtar artık takma ad/yeni çizim ile çözülüyor).
cur = lambda k: P.get(k) or P.get(CUR_A.get(k)) or P['file']
FALLBACK = {r['id'] for r in CAT['default_fallbacks']}
FILE = P['file']


def svg_of(page, sel):
    return page.eval_on_selector(sel, "e=>{const s=e.querySelector('svg');const r=s.getBoundingClientRect();"
                                      "return {html:s.innerHTML,w:r.width,h:r.height,hidden:s.getAttribute('aria-hidden')}}")


def portal_checks(b):
    grants = [a['slug'] for g in fx.CATALOG for a in g['apps']]
    ctx = fx.make_context(grants, admin=True)
    page = b.new_page(viewport={'width': 1600, 'height': 1000})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route(fx.BASE + '/**', fx.make_handler(ctx, []))
    page.goto(fx.BASE + '/panel')
    page.wait_for_selector('#nav .navbutton')

    # 1) icon() birebir: tüm eski anahtarlar, katalog anahtarları ve bilinmeyen anahtar.
    keys = sorted(set(P) | set(A) | {g['icon'] for g in fx.CATALOG} | {a['icon'] for g in fx.CATALOG for a in g['apps']} | {'yok-boyle-simge'})
    got = page.evaluate('ks=>ks.map(k=>icon(k))', keys)
    for k, html in zip(keys, got):
        assert html == BASE['frame'] + cur(k) + '</svg>', k
    assert page.evaluate('ICON_VERSION') == DICT['version']

    # 2) 20 varsayılan kayıt ve diğer kayıtlar: menü, flyout ve kart (beklenen çizim tarayıcı serileştirmesiyle).
    ser = page.evaluate("ms=>ms.map(m=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.innerHTML=m;return s.innerHTML})", list(P.values()))
    canon = dict(zip(P.values(), ser))
    cur_c = lambda k: canon[cur(k)]
    file_c = canon[FILE]
    results = []
    page.hover('.mrk'); page.click('#toggle')  # KAR-031: A-16 flyout daraltilmis menude acilir
    for g in fx.CATALOG:
        if g.get('menu') is False:  # EXA-118: menuden kalkan modul menude yok; kartlarinin simgesi asagida modul sayfasinda denetlenir
            assert page.locator(f'[data-group="{g["id"]}"]').count() == 0, g['id']
            continue
        expect_g = file_c if g['id'] in FALLBACK else cur_c(g['icon'])
        menu = svg_of(page, f'[data-group="{g["id"]}"]')
        assert menu['html'] == expect_g and (menu['w'], menu['h']) == (18, 18) and menu['hidden'] == 'true', (g['id'], menu)
        assert page.get_attribute(f'[data-group="{g["id"]}"]', 'title') == g['title']
        page.hover(f'[data-group="{g["id"]}"]')
        head = svg_of(page, '#moduleFlyout .fly-head')
        assert head['html'] == expect_g and head['hidden'] == 'true', (g['id'], head)
        if g['id'] in FALLBACK:
            results.append((g['id'], 'menü+flyout', menu['w'], menu['h']))
        if g.get('single'):  # EXA-118: tek uygulamali modulde bolumler dogrudan listelenir (tablo simgesi)
            for i, sec in enumerate(g['apps'][0]['workspace']['sections']):
                fly = svg_of(page, f'#moduleFlyout .fly-app[data-fly-section="{i}"]')
                assert fly['html'] == cur_c('table') and fly['hidden'] == 'true', (g['id'], sec['path'], fly)
                assert page.get_attribute(f'#moduleFlyout .fly-app[data-fly-section="{i}"]', 'title') == sec['title']
        for a in [] if g.get('single') else g['apps']:
            expect_a = file_c if a['id'] in FALLBACK else cur_c(a['icon'])
            fly = svg_of(page, f'#moduleFlyout .fly-app[href="/{a.get("path", a["id"])}"]')
            assert fly['html'] == expect_a and fly['hidden'] == 'true', (a['id'], fly)
            assert page.get_attribute(f'#moduleFlyout .fly-app[href="/{a.get("path", a["id"])}"]', 'title') == a['title']
        page.keyboard.press('Escape')
        assert not page.locator('#moduleFlyout').is_visible()
    sizes = {}
    for g in fx.CATALOG:
        page.goto(fx.BASE + ('/panel' if g.get('single') else '/' + g['path']))  # EXA-118: tek uygulamali modulun karti ana sayfadadir
        page.wait_for_selector('.apptile')
        for a in g['apps']:
            expect_a = file_c if a['id'] in FALLBACK else cur_c(a['icon'])
            tile = svg_of(page, f'.apptile[href="/{a.get("path", a["id"])}"]')
            assert tile['html'] == expect_a and tile['hidden'] == 'true', (a['id'], tile)
            sizes.setdefault((tile['w'], tile['h']), []).append(a['id'])
            if a['id'] in FALLBACK:
                results.append((a['id'], 'flyout+kart', tile['w'], tile['h']))
    assert len(sizes) == 1, sizes  # varsayılan ve özel çizimli kartlar aynı ölçüde
    assert FALLBACK == set() and results == [], results
    assert not errors, errors
    page.close()
    return results


def sprite_checks(b):
    page = b.new_page(viewport={'width': 400, 'height': 300}, device_scale_factor=2)
    css = '<style>body{margin:0;background:#fff;color:#3c6da8}i{display:inline-block;width:24px;height:24px;padding:3px}svg{width:24px;height:24px;display:block}</style>'
    ui = [e['key'] for e in DICT['entries'] if e['set'] == 'ui' and 'alias_of' not in e]
    frame = BASE['frame'].replace(' aria-hidden="true"', '')
    sprite_hidden = SPRITE.replace('<svg ', '<svg width="0" height="0" style="position:absolute" aria-hidden="true" ', 1)
    for k in ui:  # aynı konumda önce satır içi, sonra sprite <use> çizilir
        page.set_content(css + sprite_hidden + f'<i id="a">{frame}{P[k]}</svg></i>')
        inline = page.locator('#a').screenshot()
        page.set_content(css + sprite_hidden + f'<i id="a"><svg><use href="#aidx-ui-{k}"/></svg></i>')
        assert inline == page.locator('#a').screenshot(), k
    art = [e for e in DICT['entries'] if e['set'] == 'art' and 'same_drawing_as' not in e]
    acss = '<style>body{margin:0;background:#fff}i{display:inline-block;width:96px;height:100px}svg{width:96px;height:100px;display:block}</style>'
    for e in art:
        original = (ROOT / e['source']).read_text(encoding='utf-8')
        page.set_content(acss + f'<i id="a">{original}</i>')
        a = page.locator('#a').screenshot()
        page.set_content(acss + sprite_hidden + f'<i id="a"><svg viewBox="{e["viewBox"]}"><use href="#{e["symbol"]}"/></svg></i>')
        assert a == page.locator('#a').screenshot(), e['id']
    page.close()
    return len(ui), len(art)


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        results = portal_checks(b)
        n_ui, n_art = sprite_checks(b)
        b.close()
    for r in sorted(results):
        print('varsayılan-korundu', *r)
    print(f'ds04-icons-browser OK ({len(results)} varsayılan kayıt, {n_ui} ui + {n_art} art sprite sembolü)')


if __name__ == '__main__':
    main()
