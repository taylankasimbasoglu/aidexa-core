"""EXA-61: telefon genişliğinde açık menü içeriği daraltmaz (çekmece). Yalnız sentetik fixture (portal_v10_fixture)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402

MEASURE = """()=>{const r=s=>document.querySelector(s).getBoundingClientRect();
const bar=r('.topbar'),kids=[...document.querySelectorAll('.topbar *')].map(e=>e.getBoundingClientRect()).filter(b=>b.height);
return {mainX:r('.main').x,mainW:r('.main').width,side:r('.sidebar').width,barBottom:bar.bottom,
inner:Math.max(...kids.map(b=>b.bottom)),head:r('#content h1').top,scroll:document.documentElement.scrollWidth,
top:!!document.elementFromPoint(150,300).closest('.sidebar')}}"""


def run():
    ctx = fx.make_context(fx.default_grants(), admin=False)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=None, args=['--no-sandbox'])
        try:
            for width in (390, 760):
                for collapsed in (False, True):
                    page = browser.new_page(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
                    page.route(fx.BASE + '/**', fx.make_handler(ctx, []))
                    page.goto(fx.BASE + '/panel')
                    page.wait_for_selector('#nav .navbutton')
                    if collapsed:  # masaüstünden kalan daraltma tercihi
                        page.evaluate("()=>document.getElementById('shell').classList.add('collapsed')")
                    closed = page.evaluate(MEASURE)
                    page.hover('.mrk'); page.click('#toggle')
                    opened = page.evaluate(MEASURE)
                    assert opened['side'] == 218, opened
                    assert (opened['mainX'], opened['mainW']) == (closed['mainX'], closed['mainW']) == (64, width - 64), (closed, opened)
                    assert opened['top'], 'menü içeriğin üstünde değil'
                    assert opened['barBottom'] <= opened['head'] and opened['inner'] <= opened['head'], opened
                    assert opened['inner'] == closed['inner'], (closed, opened)
                    assert opened['scroll'] <= width, opened
                    page.hover('.mrk'); page.click('#toggle')
                    assert page.evaluate(MEASURE)['side'] == 64
                    page.close()
                    print(f'PASS mobil-cekmece {width} collapsed={collapsed}')
            # EXA-109: üst çubuk hiçbir genişlikte yana veya alta taşmaz.
            page = browser.new_page()
            page.route(fx.BASE + '/**', fx.make_handler(ctx, []))
            for width in (320, 390, 760, 768, 900, 1024, 1440):
                page.set_viewport_size({'width': width, 'height': 900})
                page.goto(fx.BASE + '/panel')
                page.wait_for_selector('#nav .navbutton')
                got = page.evaluate(MEASURE)
                assert got['scroll'] <= width and got['inner'] <= got['barBottom'], (width, got)
            print('PASS ust-cubuk tasmasi yok')
        finally:
            browser.close()


if __name__ == '__main__':
    run()
