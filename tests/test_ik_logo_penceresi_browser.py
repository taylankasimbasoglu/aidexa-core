"""EXA-121 (kullanıcı kararı, 27.12.2026): sol menüdeki logoya basınca "Logomuzun anlamı" penceresi, portalın güvenlik kuralı altında. Sentetik veri."""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_benim_fixture as bf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import insan_kaynaklari as ik  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

CORE = 'rgb(29, 99, 237)'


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
        istek = []
        p.on('request', lambda r: istek.append(r.url))

        def cek(ad):
            if '--gorsel' in sys.argv:
                p.wait_for_timeout(300)
                p.screenshot(path=sys.argv[-1] + '/' + ad + '.png')
        renk = lambda s: p.locator(s).first.evaluate('e => getComputedStyle(e).color')  # noqa: E731
        for ekran in ('PersonelListesi', 'BenimSayfam'):
            p.goto(fx.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES[ekran])
            p.wait_for_selector('.sh-mi')
            logo = p.locator('.sh-side .sh-brand')
            assert renk('.sh-brand b span') == CORE
            assert not any('logo-penceresi' in u for u in istek), 'pencere dosyaları ilk basışa kadar istenmez'
            logo.click()
            d = p.locator('#logo-pencere')
            d.wait_for(state='visible')
            assert d.get_by_role('tab', name='Logomuzun anlamı').get_attribute('aria-selected') == 'true'
            assert d.get_by_text('Âl-i İmrân Suresi, 134. ayet').is_visible() and renk('#logo-pencere .lp-slogan') == CORE
            assert 'Marka Kataloğu' not in d.inner_text()
            cek(ekran + '-anlam')
            p.keyboard.press('ArrowRight')
            assert d.get_by_text('OKUNUŞ ŞEMASI').is_visible() and not d.get_by_text('Nasıl okunur?').is_visible()
            assert p.evaluate("document.fonts.check('700 20px \"Logo Anlam\"', 'الله')")
            assert p.evaluate("[...document.querySelectorAll('#logo-pencere img')].every(i => i.complete && i.naturalWidth > 0)")
            cek(ekran + '-acilim')
            p.keyboard.press('Escape')
            assert not d.is_visible() and p.evaluate("document.activeElement.classList.contains('sh-brand')"), 'odak logoya döner'
            p.keyboard.press('Enter')
            d.wait_for(state='visible')
            d.get_by_role('button', name='Kapat').click()
            assert not d.is_visible()
            logo.click()
            p.mouse.click(5, 890)
            assert not d.is_visible(), 'pencerenin dışına basınca kapanır'
            # Kapanışta odak gecikmeli olarak logoya çekilmez: kullanıcı o anda başka düğmeye geçtiyse Enter pencereyi yeniden açardı.
            logo.click()
            assert p.evaluate('''() => new Promise(r => { const d = document.getElementById('logo-pencere'), m = document.getElementById('menu-dar');
                d.addEventListener('close', () => setTimeout(() => r(document.activeElement === m), 0), { once: true }); d.close(); m.focus(); })''')
            istek.clear()
        p.locator('#menu-dar').focus(); p.keyboard.press('Enter')
        logo.click()
        assert d.is_visible(), 'dar menüde de açılır'
        for g, y in ((1024, 768), (390, 800)):
            p.set_viewport_size({'width': g, 'height': y})
            for s in ('Logomuzun anlamı', 'Tasarımın açılımı'):
                d.get_by_role('tab', name=s).click()
                assert d.evaluate('e => e.scrollWidth <= e.clientWidth'), (g, s, 'yana taşma')
                cek(f'{g}-{s[:4]}')
        b.close()
    assert not hata, hata
    print('PASS')


if __name__ == '__main__':
    main()
