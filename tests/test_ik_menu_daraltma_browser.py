"""KAR-039 (kullanıcı kararı, 26.12.2026): sol menünün köşeli kalp daraltma düğmesi, portalın güvenlik kuralı altında. Sentetik veri."""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_benim_fixture as bf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import insan_kaynaklari as ik  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402


def main():
    api = bf.BenimApi()
    handle = api.handler(fx.handler(fx.make_app(fx.YONETICI)))
    hata = []
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        ctx = b.new_context(timezone_id='Europe/Istanbul', viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
        ctx.route('**/*', handle)
        p = ctx.new_page()
        p.on('pageerror', lambda x: hata.append(str(x)))
        p.on('console', lambda m: hata.append(m.text) if m.type == 'error' else None)

        def ac(ekran):
            p.goto(fx.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES[ekran])
            p.wait_for_selector('.sh-mi')

        def gorunur():
            p.wait_for_timeout(250)
            return p.locator('#menu-dar').evaluate('e => getComputedStyle(e).opacity') == '1'

        def genislik():
            return round(p.locator('.sh-side').bounding_box()['width'])
        d = p.locator('#menu-dar')
        ac('PersonelListesi')
        p.mouse.move(900, 600)
        assert not gorunur() and genislik() == 248
        p.mouse.move(120, 400)
        assert gorunur(), 'fare menüdeyken düğme çıkar'
        k = d.bounding_box()
        assert p.locator('main h1').first.bounding_box()['x'] >= k['x'] + k['width'], 'düğme başlığa değmez'
        p.mouse.move(k['x'] + 34, k['y'] + 18)
        assert gorunur(), 'fare düğmenin üstündeyken kaybolmaz'
        p.mouse.click(k['x'] + 34, k['y'] + 18)
        p.mouse.move(900, 600)
        assert gorunur() and genislik() == 68, 'dar menüde düğme hep görünür'
        assert d.get_attribute('aria-label') == 'Menüyü aç' and d.get_attribute('aria-expanded') == 'false'
        m = p.get_by_role('link', name='İzin Takvimi').first
        m.hover()
        assert m.get_attribute('title') == 'İzin Takvimi'
        if '--gorsel' in sys.argv: p.screenshot(path=sys.argv[-1] + '/dar.png')
        ac('BenimSayfam')
        assert genislik() == 68, 'tercih diğer ekranda hatırlanır'
        d.focus()
        p.keyboard.press('Enter')
        p.mouse.move(900, 600)
        assert genislik() == 248 and gorunur(), 'klavye odağındayken görünür'
        d.evaluate('e => e.blur()')
        assert not gorunur()
        if '--gorsel' in sys.argv:
            p.mouse.move(120, 400); p.wait_for_timeout(300); p.screenshot(path=sys.argv[-1] + '/acik.png')
        d.focus(); p.keyboard.press('Enter')
        p.set_viewport_size({'width': 390, 'height': 800})
        assert not d.is_visible() and genislik() > 300, 'telefonda menü kendi düğmesiyle açılır'
        b.close()
    assert not hata, hata
    print('PASS')


if __name__ == '__main__':
    main()
