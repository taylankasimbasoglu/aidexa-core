"""EXA-104 · Silinen kayıt, aynı adlı birim ve Türkiye günü.

Düzenlenen kayıt başka oturumda silindiyse pencere açık kalır ve bunu yazar; "güncellendi" denmez, sunucuya yeniden yazılmaz.
Aynı adlı iki birim yeriyle ayrılır. Bilgisayarın saat dilimi "bugün"ü değiştirmez.
"""
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_dokuman_fixture as df  # noqa: E402
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import test_ik_dokuman_gercek_browser as dt  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402

IK = '/insan-kaynaklari/'
SILINMIS = 'Bu kayıt silinmiş; değişiklik kaydedilemedi.'


def sekme(p, *adlar):
    for ad in adlar:
        p.locator('main').get_by_text(ad, exact=True).first.click()


def iki_kez(p, a, alan, kid, kaydet, uyari):
    """Kayıt pencere açıkken silinir. İlk kayıtta sunucu reddeder, ikincisinde ekran silindiğini yazar."""
    del a.defter[alan][kid]
    kaydet.click()
    expect(uyari).to_be_visible()
    n = len(a.yazmalar)
    kaydet.click()
    expect(uyari).to_contain_text(SILINMIS)
    assert len(a.yazmalar) == n and kid not in a.defter[alan], a.yazmalar[n:]
    assert 'güncellendi' not in p.inner_text('main').lower(), p.inner_text('main')


def silinen(t):
    a = gf.Api(gf.KISILER)
    k = a.kayit('zimmet', 'zkat', dict(ad='Bilgisayar', ac='', on=True))
    p = t.ac(a, IK + 'zimmet-paneli')
    p.get_by_role('button', name='Envanter').first.click()
    p.get_by_role('button', name='Kategoriler').first.click()
    p.locator('tr', has_text='Bilgisayar').get_by_role('button', name='Düzenle').click()
    d = p.get_by_role('dialog')
    d.get_by_label('Kategori adı').fill('Bilgisayar ve ekran')
    iki_kez(p, a, 'zimmet', k, d.locator('button[type=submit]'), d.get_by_role('alert'))

    k = a.kayit('egitim', 'egtalan', dict(ad='Hukuk', acik='', aktif=True))
    p = t.ac(a, IK + 'df-egitim-akademisi')
    p.get_by_role('tab', name='Kataloglar', exact=True).click()
    p.locator('[aria-label="Alanlar"] tr', has_text='Hukuk').get_by_role('button', name=re.compile('üzenle')).click()
    d = p.get_by_role('dialog')
    d.get_by_label('Alan adı').fill('Hukuk ve mevzuat')
    iki_kez(p, a, 'egitim', k, d.get_by_role('button', name='Kaydet'), d.get_by_role('alert'))

    a = df.DokumanApi()
    p = dt.ac(t, a)
    dt.sekme(p, 'Yapı')
    k = next(i for i, r in a.defter['dokuman'].items() if r['kind'] == 'dkategori' and r['data']['ad'] == 'Çalışma Kuralları')
    dt.satir(p, 'Çalışma Kuralları').get_by_role('button', name='Düzenle').click()
    d = p.get_by_role('dialog')
    dt.alan(p, 'Kategori adı').fill('Çalışma düzeni')
    iki_kez(p, a, 'dokuman', k, d.get_by_role('button', name='Kaydet'), d.get_by_role('alert'))


def performans(t):
    a = gf.Api(gf.KISILER)
    k = a.kayit('performans', 'hkategori', dict(ad='Proje', tur='all', aktif=True))
    tum = next(i for i, r in a.defter['performans'].items() if r['data'].get('tur') == 'all' and i != k)
    h = a.kayit('performans', 'hedef', dict(ad='Ulaşılan hane', acik='-', tip='Sayısal', kat=tum, birim=None, ag=40, il=0, gercek='0 / 500 hane'))
    p = t.ac(a, IK + 'performans')
    p.get_by_role('tab', name='Tanımlar', exact=True).click()
    sekme(p, 'Hedef kategorisi ve şablonu')
    p.get_by_label('Kategoriyi sil: Proje').locator('..').get_by_role('button', name='Düzenle').click()
    d = p.get_by_role('dialog')
    d.get_by_label('Kategori adı').fill('Projeler')
    iki_kez(p, a, 'performans', k, d.get_by_role('button', name='Kaydet'), d.get_by_role('alert'))
    # Gerçekleşme penceresi açıkken hedef silinirse pencere kapanır, neden sekmede yazar.
    p = t.ac(a, IK + 'performans')
    p.get_by_role('tab', name='Hedefler', exact=True).click()
    p.get_by_role('button', name=re.compile('Gerçekleşme gir')).first.click()
    d = p.get_by_role('dialog', name='Gerçekleşme gir')
    d.locator('input').fill('100')
    del a.defter['performans'][h]
    d.get_by_role('button', name='Kaydet').click()
    expect(d).to_have_count(0)
    expect(p.locator('main').get_by_text('başka bir oturumda').first).to_be_visible()


def ayni_birim(t):
    """İki yerde aynı adlı birim: kişi, amir ve hedef kendi biriminde kalır; listede yeri yazar."""
    a = gf.Api(gf.KISILER)
    b1, b2 = a.b('0006-YH'), a.b('0006-BI')
    b2['parent'] = '3407'
    K = {x['subject']: x for x in a.kisiler}
    for b, s in ((b1, 'kisi-1'), (b2, 'kisi-3')):
        b.update(name='Yardım Hizmetleri', yon=s)
        K[s]['birim'] = b['code']
    p = t.ac(a, IK + 'performans')
    l = p.evaluate("BKY_GERCEK.kadro().filter((k) => k.birimAd.startsWith('Yardım Hizmetleri')).map((k) => [k.sub, k.birim, k.birimAd])")
    assert len(l) == 2 and len({x[1] for x in l}) == 2 and len({x[2] for x in l}) == 2 and all(re.match(r'Yardım Hizmetleri \(.+\)$', x[2]) for x in l), l
    ad = {s: [b, n] for s, b, n in l}
    p.get_by_role('tab', name='Tanımlar', exact=True).click()
    p.get_by_text('360° amirleri', exact=True).first.click()
    for s in ('kisi-1', 'kisi-3'):
        assert K[s]['first_name'] + ' ' + K[s]['last_name'] in p.locator('tbody tr', has_text=ad[s][1]).inner_text(), p.inner_text('tbody')
    p.get_by_role('tab', name='Hedefler', exact=True).click()
    p.get_by_role('button', name='Birim', exact=True).click()
    p.locator('main select').filter(has=p.locator('option', has_text=ad['kisi-3'][1])).first.select_option(ad['kisi-3'][1])
    p.get_by_label('Hedefin adı').fill('Hane ziyareti')
    p.get_by_label('Hedefin ağırlığı (%)').fill('10')
    p.get_by_role('button', name='Oluştur', exact=True).click()
    p.wait_for_selector('main :text("Hane ziyareti")')
    assert a.yazmalar[-1][2]['changes'][0]['data']['birim'] == ad['kisi-3'][0], a.yazmalar[-1]


def gun(t):
    """UTC-11 ve UTC+14: ikisinden en az birinin takvim günü Türkiye'den farklıdır; ekran yine Türkiye gününü kullanır."""
    a = gf.Api(gf.KISILER)
    for z in ('Pacific/Pago_Pago', 'Pacific/Kiritimati'):
        c = t.b.new_context(timezone_id=z)
        c.route('**/*', a.handler(fx.handler(fx.make_app(fx.YONETICI))))
        p = c.new_page()
        p.goto(fx.BASE + IK + 'personel-listesi')
        p.wait_for_function("() => window.BKY_GERCEK && BKY_GERCEK.veri().kisi")
        assert p.evaluate('BKY_GERCEK.bugun()') == today().isoformat(), z
        c.close()
    kok = Path(__file__).resolve().parents[1] / 'portal/insan_kaynaklari/ekranlar'
    for f in kok.glob('*.dc.html'):
        for m in re.finditer(r'const bugun(?:Iso)? = [^\n]+', f.read_text(encoding='utf-8')):
            assert 'new Date()' not in m[0] or 'Europe/Istanbul' in m[0], (f.name, m[0][:120])


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        for f in [f for f in (silinen, performans, ayni_birim, gun) if f.__name__ in sys.argv] or (silinen, performans, ayni_birim, gun):
            f(t)
        b.close()
        assert not t.hata, t.hata
    print('PASS')


if __name__ == '__main__':
    main()
