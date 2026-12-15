"""Synthetic DS-02 browser regression; no application login, network or DB."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["aidexa_people/static/management.css", "aidexa_people/static/ui-kit.css",
           "aidexa_people/static/update-notice.css"]
TOKENS = "shared/design-system/factory-tokens.css"
BRIDGE = "shared/design-system/component-preview-bridge.css"
HTML = '''<main><section class="card" id="card"><h2>Sentetik personel formu</h2>
<div id="kit"><button id="add" class="ui-btn btn-add"><svg class="ui-ico" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>Ekle</button>
<button id="edit" class="ui-btn btn-edit">Düzenle</button><button id="disabled" class="ui-btn btn-add" disabled>Bekliyor</button>
<a id="back" class="ui-back" href="#card">Geri</a><button id="help" class="fh-btn" aria-label="Yardım" aria-expanded="false">?</button>
<div id="help-pop" class="fh-pop" hidden>Yardım metni</div><button id="select" class="ss-trigger">Birim seçiniz</button>
<button id="select-add" class="ss-addok">Onayla</button></div>
<label>Ad<input id="input" value="Örnek"></label><label>Not<textarea id="area">Sentetik</textarea></label>
<table><thead><tr><th id="th">Durum</th></tr></thead><tbody><tr><td id="td">Bekliyor</td></tr></tbody></table></section>
<button id="outside" class="ui-btn btn-add">Dış alan</button><aside id="notice-box" class="un-box"><h3 class="un-title">Güncelleme</h3><button id="notice-btn" class="un-btn un-primary">Kapat</button></aside></main>'''
SELECTORS = ["html", "#card", "#add", "#add svg", "#edit", "#disabled", "#back", "#help", "#help-pop", "#select", "#select-add", "#input", "#area", "#th", "#td", "#outside", "#notice-box", "#notice-btn"]
PROPS = ["color", "backgroundColor", "borderTopColor", "borderRadius", "padding", "gap", "fontFamily", "fontSize", "boxShadow", "width", "height", "strokeWidth", "outlineColor", "outlineWidth", "cursor", "opacity", "display", "transitionDuration"]
# Ayni sayfanin iki cizimi arasinda kenar yumusatma degerleri 1 birim oynayabiliyor (GPU/paralel raster).
# Bu bayraklar cizimi tek is parcacikli ve yazilimsal yapar; karsilastirma esigi gevsetilmez.
DETERMINISTIC_RENDER = ["--disable-gpu", "--disable-gpu-rasterization", "--disable-partial-raster", "--num-raster-threads=1",
                        "--disable-lcd-text", "--font-render-hinting=none", "--force-color-profile=srgb"]


def snapshot(page):
    return page.evaluate("""([selectors, props]) => Object.fromEntries(selectors.map(sel => {
      const s = getComputedStyle(document.querySelector(sel)); return [sel, Object.fromEntries(props.map(p => [p, s[p]]))];
    }))""", [SELECTORS, PROPS])


def prepare(page, mode):
    page.set_content('<!doctype html><html lang="tr"><body>' + HTML + '</body></html>')
    for path in SOURCES + [TOKENS, BRIDGE]:
        page.add_style_tag(content=(ROOT / path).read_text(encoding="utf-8"))
    if mode != "off":
        page.evaluate("""() => { document.documentElement.dataset.aidxTokenScope='people-management';
            document.querySelector('#kit').dataset.aidxTokenScope='ui-kit'; }""")
    if mode == "on":
        page.evaluate("""() => { document.documentElement.dataset.aidxPreview='people-management';
            document.querySelector('#kit').dataset.aidxPreview='ui-kit'; }""")
    page.mouse.move(0, 0)
    page.wait_for_timeout(200)


def test_preview_bridge():
    with sync_playwright() as p:
        # Piksel karsilastirmasi bayt bayt kalir; yalniz cizim belirleyici yapilir (kenar yumusatma +/-1 oynamasi).
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None, args=["--no-sandbox", *DETERMINISTIC_RENDER])
        try:
            for width in (1280, 390):
                page = browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
                prepare(page, "off")
                before = snapshot(page)
                image_before = page.screenshot(animations="disabled")
                prepare(page, "tokens-only")
                assert snapshot(page) == before, (width, "tokens-only")
                prepare(page, "on")
                after = snapshot(page)
                assert after == before, (width, {k: (before[k], after[k]) for k in before if before[k] != after[k]})
                assert page.screenshot(animations="disabled") == image_before, (width, "pixel comparison")
                assert page.locator("#add").evaluate("e => getComputedStyle(e).transitionDuration") == "0s"
                assert page.locator("#disabled").is_disabled()
                page.locator("#add").hover()
                assert page.locator("#add").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(52, 93, 143)"
                page.keyboard.press("Tab")
                assert page.locator("#add").evaluate("e => getComputedStyle(e).outlineWidth") == "3px"
                page.mouse.move(0, 0)
                page.evaluate("""() => { const e=document.querySelector('#kit');
                  e.style.setProperty('--aidx-button-primary','#112233');
                  e.style.setProperty('--aidx-button-primary-hover','#223344'); }""")
                assert page.locator("#add").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(17, 34, 51)"
                assert page.locator("#outside").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(62, 111, 169)"
                assert page.locator("#notice-btn").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(36, 51, 72)"
                page.locator("#add").hover()
                assert page.locator("#add").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(34, 51, 68)"
                page.close()
                print(f"PASS {width}px: default parity, pixel parity, hover, focus, disabled, reduced motion, isolated token override")
        finally:
            browser.close()


if __name__ == "__main__":
    test_preview_bridge()
