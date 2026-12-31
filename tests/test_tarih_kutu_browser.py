"""KAR-042 (kullanıcı kararı, 27.12.2026): İnsan Kaynakları ve Benim Sayfam ekranlarındaki tarih kutuları AIDEXA tarih seçiciyi kullanır. Sentetik veri."""
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'portal')]
import ik_benim_fixture as bf  # noqa: E402
import insan_kaynaklari as ik  # noqa: E402
import insan_kaynaklari_fixture as ix  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

CEKIM = sys.argv[sys.argv.index('--gorsel') + 1] if '--gorsel' in sys.argv else None
EKRANLAR = Path(ik.ROOT) / 'ekranlar'


def kaynak_denetimi():
    for f in EKRANLAR.glob('*.dc.html'):
        t = re.findall(r'data-aralik="(bas|bit)"', f.read_text(encoding='utf-8'))
        assert len(t) % 2 == 0 and t == ['bas', 'bit'] * (len(t) // 2), (f.name, 'başlangıç ve bitiş yan yana yazılmalı', t)


def main():
    kaynak_denetimi()
    hata = []
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=ix.CHROME if Path(ix.CHROME).exists() else None, args=['--no-sandbox'])

        def ac(ekran, g=1440, y=900):
            api = bf.BenimApi()
            ctx = b.new_context(timezone_id='Europe/Istanbul', locale='en-US', viewport={'width': g, 'height': y})
            ctx.route('**/*', api.handler(ix.handler(ix.make_app(ix.YONETICI))))
            p = ctx.new_page()
            p.on('pageerror', lambda x: hata.append(str(x)))
            p.on('console', lambda m: hata.append(m.text) if 'Content Security Policy' in m.text else None)
            p.goto(ix.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES[ekran])
            return p

        def cek(p, ad):
            if CEKIM:
                p.wait_for_timeout(200)
                p.screenshot(path=f'{CEKIM}/tarih-{ad}.png')

        yazi = lambda e: e.evaluate("e => Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').get.call(e)")
        iso = lambda e: e.evaluate('e => e.value')  # ekranın okuduğu değer (Playwright input_value() görünen yazıyı verir)

        def bekle(p, e, deger):
            for _ in range(40):
                if iso(e) == deger:
                    return
                p.wait_for_timeout(50)
            raise AssertionError((iso(e), deger))

        def simge(p, e):
            k = e.bounding_box()
            p.mouse.click(k['x'] + k['width'] - 18, k['y'] + k['height'] / 2)

        # Aralık: iki kutu tek takvimden; İngilizce tarayıcıda da gün.ay.yıl.
        p = ac('Raporlar')
        bas, bit = p.locator('input[data-aralik=bas]'), p.locator('input[data-aralik=bit]')
        bas.wait_for()
        assert p.locator('input[type=date]').count() == 0 and bas.get_attribute('placeholder') == 'gg.aa.yyyy', (yazi(bas), iso(bas))
        bas.fill('2026-12-07')
        assert yazi(bas) == '07.12.2026' and iso(bas) == '2026-12-07'
        simge(p, bas)
        pen = p.locator('.tarih-yuzen .tarih-pencere')
        assert pen.is_visible() and bas.get_attribute('aria-expanded') == 'true' and pen.locator('.tarih-bas').first.inner_text().startswith('Aralık 2026')
        k = pen.bounding_box()
        assert k['x'] >= 8 and k['x'] + k['width'] <= 1432 and k['y'] + k['height'] <= 892, k
        pen.locator('[data-t="2026-12-14"]').click()
        pen.locator('[data-t="2026-12-18"]').hover()
        cek(p, 'aralik')
        pen.locator('[data-t="2026-12-18"]').click()
        bekle(p, bit, '2026-12-18')
        assert iso(bas) == '2026-12-14' and p.locator('.tarih-yuzen').count() == 0 and p.evaluate("document.activeElement.dataset.aralik") == 'bas'
        # Vazgeçme: Esc değişiklik bırakmaz. Simgeye ikinci basış kapatır.
        simge(p, bit)
        pen.locator('[data-t="2026-12-21"]').click()
        p.keyboard.press('Escape')
        assert p.locator('.tarih-yuzen').count() == 0 and (iso(bas), iso(bit)) == ('2026-12-14', '2026-12-18')
        simge(p, bas)
        simge(p, bas)
        assert p.locator('.tarih-yuzen').count() == 0
        # Yazarak giriş: noktalar gelir, eksik tarih ekrana gitmez, olmayan tarih uyarır.
        bas.click(position={'x': 20, 'y': 10})
        assert p.locator('.tarih-yuzen').count() == 0
        p.keyboard.press('Control+A')
        p.keyboard.type('0212')
        assert yazi(bas) == '02.12.' and iso(bas) == ''
        p.keyboard.type('2026')
        assert yazi(bas) == '02.12.2026' and iso(bas) == '2026-12-02'
        for yazilan in ('05.03.2027', '5.3.2027', '05032027'):  # noktayı elle yazan da aynı tarihi girer
            p.keyboard.press('Control+A')
            p.keyboard.type(yazilan)
            assert iso(bas) == '2027-03-05', (yazilan, yazi(bas))
        p.keyboard.press('Control+A')
        p.keyboard.type('31022026')
        p.keyboard.press('Tab')
        p.locator('.tarih-uyari').wait_for()
        assert iso(bas) == '' and 'gün.ay.yıl' in p.locator('.tarih-uyari').inner_text()
        cek(p, 'uyari')
        bas.fill('2026-12-02')
        assert p.locator('.tarih-uyari').count() == 0
        # Klavye: aşağı ok açar, oklar gezer, Enter seçer.
        bas.focus()
        p.keyboard.press('ArrowDown')
        assert pen.is_visible()
        p.keyboard.press('ArrowRight')
        p.keyboard.press('Enter')
        p.keyboard.press('ArrowRight')
        p.keyboard.press('Enter')
        bekle(p, bit, '2026-12-04')
        assert iso(bas) == '2026-12-03'
        p.context.close()

        # Her bağlı ekranda kutu bozulmadan durur; dar ekranda takvim sığar.
        p = ac('Raporlar', 390, 800)
        bas = p.locator('input[data-aralik=bas]')
        bas.wait_for()
        bas.scroll_into_view_if_needed()
        simge(p, bas)
        k = p.locator('.tarih-pencere').bounding_box()
        assert k['x'] >= 0 and k['x'] + k['width'] <= 390 and k['y'] >= 0 and k['y'] + k['height'] <= 800 and p.evaluate('document.documentElement.scrollWidth') <= 391, k
        cek(p, '390')
        p.context.close()

        # Benim Sayfam izin penceresi: hafta sonu ve sabit tatil işaretli.
        p = ac('BenimSayfam')
        p.locator('.v8 [data-open="leave"]:visible').last.click()
        p.locator('#drawer [data-izintalep]').click()
        p.locator('[role=dialog]:visible:has-text("İzin")').last.locator('button:has-text("Yıllık izin")').first.click()
        bas = p.locator('input[data-aralik=bas]')
        bas.wait_for()
        simge(p, bas)
        p.locator('.tarih-gun.hafta-sonu').first.wait_for()
        cek(p, 'izin')
        p.keyboard.press('Escape')
        assert bas.is_visible(), 'Esc yalnız takvimi kapatır, izin penceresi açık kalır'
        p.context.close()
        b.close()
    assert not hata, hata
    print('PASS')


if __name__ == '__main__':
    main()
