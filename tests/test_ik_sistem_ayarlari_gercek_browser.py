"""EXA-121 · Sistem Ayarları gerçek veriyle: Görev Yetkileri tanımı ve ataması (eski /personel › Sistem Ayarları'ndan taşındı).

Boş durum, tanım, çift ad, çekirdek yetki, birim kapsamı, gerekçe zorunluluğu, planlı ve biten atama, 409, yetkisiz (403) oturum,
kesilen istek, kapalı sekmeler, tarayıcı deposu, zararlı metin, 390 piksel. Yazma gövdeleri sunucunun doğrulayıcılarından geçer.
"""
import json
import re
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import ESKI, ORNEK, Dizi  # noqa: E402

YOL = '/insan-kaynaklari/sistem-ayarlari'
KAPALI = 'Henüz sunucuya kaydedilmiyor'
BUGUN = gf.today().isoformat()
GORSEL = sys.argv[2] if __name__ == '__main__' and '--gorsel' in sys.argv else ''


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=True)


def ata(p, kisi, yetki, gerekce='', **ek):
    p.get_by_role('button', name='Kişiye yetki ata').click()
    d = p.get_by_role('dialog', name='Kişiye yetki ata')
    d.get_by_label(re.compile('^Kişi')).select_option(kisi)
    d.get_by_label(re.compile('^Yetki')).select_option(yetki)
    for k, v in ek.items():
        e = d.get_by_label({'birim': re.compile('^Birim'), 'bas': 'Başlangıç', 'bit': re.compile('^Bitiş')}[k])
        e.select_option(v) if k == 'birim' else e.fill(v)
    d.get_by_label('Gerekçe').fill(gerekce)
    return d


def tanim_ve_atama(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, YOL + '#yetki', once=ESKI)
    p.wait_for_selector('text=Henüz yetki tanımı yok. "Yeni yetki tanımı" ile ekleyin.')
    metin = p.inner_text('body')
    assert not any(x in metin for x in ORNEK) and not p.locator('.bky-ornek-veri').count() and 'Rol önizleme' not in metin and 'atama tek başına ekran erişimi vermez' in metin
    depo = p.evaluate('JSON.stringify(localStorage)')
    assert p.get_by_role('button', name='Kişiye yetki ata').is_disabled() and 'Henüz atama yok.' in metin
    cek(p, '20-gorev-yetkileri-bos')
    p.get_by_role('button', name='Yeni yetki tanımı').click()
    d = p.get_by_role('dialog', name='Yeni yetki tanımı')
    d.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('text=Yetki adını yazın.')
    assert d.get_by_label('Gör', exact=True).is_disabled() and d.get_by_label('Gör', exact=True).is_checked() and not a.yazmalar
    d.get_by_label('Yetki adı').fill('Eğitim Sorumlusu')
    d.get_by_label('Kapsam').select_option('birim')
    d.get_by_label('Açıklama').fill('<img src=x onerror=window.__xss=1>')
    d.get_by_label('Onayla', exact=True).check()
    cek(p, '21-yeni-yetki')
    d.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('text=Eğitim Sorumlusu eklendi.')
    assert a.yazmalar == [('PUT', '/admin/duties/egitim_sorumlusu', {'name': 'Eğitim Sorumlusu', 'description': '<img src=x onerror=window.__xss=1>', 'scope': 'birim', 'version': None, 'canView': True, 'canEdit': False,
                                                                       'canApprove': True, 'canClose': False, 'canDelete': False, 'delegable': True, 'active': True})], a.yazmalar
    assert p.evaluate('window.__xss') is None and '<img src=x' in p.inner_text('main')
    # Aynı ad ikinci kez tanımlanmaz.
    p.get_by_role('button', name='Yeni yetki tanımı').click()
    d.get_by_label('Yetki adı').fill('eğitim sorumlusu')
    d.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('text=Bu adla başka bir yetki tanımı var.')
    p.keyboard.press('Escape')
    p.get_by_role('button', name='Kaydetmeden kapat').click()
    assert not p.get_by_role('dialog').count() and len(a.yazmalar) == 1
    # Birim kapsamlı yetki birim ve gerekçe ister.
    d = ata(p, 'kisi-3', 'egitim_sorumlusu')
    dugme = d.get_by_role('button', name='Ata', exact=True)
    dugme.click()
    p.wait_for_selector('text=Bu yetki için birim seçin.')
    d.get_by_label(re.compile('^Birim')).select_option(a.b('IDM')['id'])
    dugme.click()
    p.wait_for_selector('text=Gerekçe yazın.')
    d.get_by_label('Gerekçe').fill('Görevlendirme')
    d.get_by_label(re.compile('^Bitiş')).fill((gf.today() - timedelta(days=3)).isoformat())
    dugme.click()
    p.wait_for_selector('text=Bitiş, başlangıçtan önce olamaz.')
    d.get_by_label(re.compile('^Bitiş')).fill('')
    assert len(a.yazmalar) == 1
    cek(p, '22-yetki-ata')
    dugme.click()
    p.wait_for_selector('text=Eğitim Sorumlusu yetkisi atandı.')
    y = a.yazmalar[1]
    assert re.fullmatch(r'/admin/duty-assignments/[0-9a-f-]{36}', y[1]) and y[2] == {'subject': 'kisi-3', 'dutyCode': 'egitim_sorumlusu', 'unitId': a.b('IDM')['id'], 'starts': BUGUN, 'ends': None, 'reason': 'Görevlendirme'}
    s = p.locator('section[aria-label="Atanmış kişiler"] tbody tr')
    assert s.count() == 1 and all(x in s.inner_text() for x in ('Yui Nakamura', 'İdari İşler Müdürlüğü', 'Süresiz', 'Etkin')) and '1 kişi' in p.locator('section[aria-label="Yetki tanımları"]').inner_text()
    # Atanmış yetkinin kapsamı değişmez: sunucunun nedeni görünür, pencere açık kalır.
    p.get_by_role('button', name='Eğitim Sorumlusu yetkisini düzenle').click()
    d = p.get_by_role('dialog', name='Yetki tanımını düzenle')
    d.get_by_label('Kapsam').select_option('kurum')
    d.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('text=önce atamaları bitirin')
    assert a.yazmalar[2][2]['version'] == 1 and d.is_visible()
    d.get_by_role('button', name='Vazgeç').click()
    # Bitirme ayrı onay ister; biten atama listede kalır ve yeniden bitirilemez.
    p.get_by_role('button', name='Yui Nakamura atamasını bitir').click()
    o = p.get_by_role('alertdialog')
    o.get_by_role('button', name='Vazgeç').click()
    assert len(a.yazmalar) == 3
    p.get_by_role('button', name='Yui Nakamura atamasını bitir').click()
    o.get_by_role('button', name='Atamayı bitir').click()
    p.wait_for_selector('text=Yui Nakamura ataması bitirildi.')
    assert a.yazmalar[3] == ('PATCH', y[1], {'version': 1}) and 'Bitti' in s.inner_text() and not p.get_by_role('button', name='Yui Nakamura atamasını bitir').count()
    assert p.evaluate('JSON.stringify(localStorage)') == depo and p.evaluate('sessionStorage.length') == 0


def cekirdek_ve_hatalar(t):
    a = gf.Api(gf.KISILER)
    a.yetki('ik', 'İnsan Kaynakları', core=True)
    a.yetki('eski', 'Eski Yetki', active=False)
    a.atamalar.append(dict(id=gf.kimlik('at', '1'), subject='kisi-1', duty_code='ik', unit_id=None, starts='2099-01-01', ends=None, reason='Planlı görev', ended_at=None, version=1))
    p = t.ac(a, YOL + '#yetki')
    p.wait_for_selector('text=Planlı görev')
    metin = p.inner_text('main')
    assert all(x in metin for x in ('Çekirdek', 'Erişir', 'Planlı', '1 Ocak 2099', 'Kurum geneli', 'Pasif'))
    cek(p, '23-gorev-yetkileri')
    p.get_by_role('button', name='İnsan Kaynakları yetkisini düzenle').click()
    assert p.get_by_role('dialog').get_by_label('Etkin').is_disabled()
    p.keyboard.press('Escape')
    p.get_by_role('button', name='Kişiye yetki ata').click()
    d = p.get_by_role('dialog')
    assert not d.locator('option[value=eski]').count() and not d.get_by_label(re.compile('^Birim')).count()
    p.keyboard.press('Escape')
    d = ata(p, 'kisi-2', 'ik', 'Vekalet')
    assert 'sağlık verisine erişir' in d.inner_text()
    # Bağlantı kesilirse yazılanlar formda kalır.
    a.zorla = {'/admin/duties': 503}
    d.get_by_role('button', name='Vazgeç').click()
    p.reload()
    p.wait_for_selector('text=Servis hazır değil')
    a.zorla = {}
    p.get_by_role('button', name='Yeniden dene').click()
    p.wait_for_selector('text=Planlı görev')
    d = ata(p, 'kisi-2', 'ik', 'Vekalet')
    d.get_by_label(re.compile('^Kişi')).wait_for()
    eski = a.yaz
    a.yaz = lambda *x: (409, {'error': 'Atama değişti'})
    d.get_by_role('button', name='Ata', exact=True).click()
    p.wait_for_selector('text=Atama değişti Pencereyi kapatıp güncel kaydı yeniden açın.')
    assert d.get_by_label('Gerekçe').input_value() == 'Vekalet'
    a.yaz = eski
    d.get_by_role('button', name='Ata', exact=True).click()
    p.wait_for_selector('text=İnsan Kaynakları yetkisi atandı.')
    assert a.yazmalar[-1][2]['unitId'] is None and a.yazmalar[-1][1] == a.yazmalar[-2][1]  # aynı kayıt kimliğiyle yeniden denenir
    p.get_by_label('Yetkiye göre süz').select_option('eski')
    assert 'Bu yetkiye atama yok.' in p.inner_text('main')
    # İK yöneticisi bu ucu kullanamaz (A-84): neden yazar, düğme çıkmaz.
    a.zorla = {'/admin/duties': 403}
    p = t.ac(a, YOL + '#yetki')
    p.wait_for_selector('text=yalnız Sistem Yöneticisi')
    assert not p.get_by_role('button', name='Yeni yetki tanımı').count() and 'Ren Kobayashi' not in p.inner_text('main')
    cek(p, '24-yetkisiz')


def sekmeler_ve_mobil(t):
    a = gf.Api(gf.KISILER)
    a.yetki('ik', 'İnsan Kaynakları', core=True)
    p = t.ac(a, YOL)
    p.get_by_role('tabpanel', name='Oturum süreleri').wait_for()
    cek(p, '25-oturum')
    # Kapalı kalan her düğme nedenini yazar; "kaydedilmiyor" diyen alan kalmadı (değiştirme akışları test_ik_rapor_ayar_gercek_browser içindedir).
    for ad in ('Onay Akışları', 'Bildirim Kuralları', 'Talep Tanımları'):
        p.get_by_role('tab', name=ad).click()
        x = p.get_by_role('tabpanel', name=ad)
        kapali = x.locator('button[disabled]')
        assert KAPALI.lower() not in x.inner_text().lower() and x.locator('button:not([disabled])').count() and kapali.count(), ad
        for i in range(kapali.count()):
            b = kapali.nth(i)
            assert len(b.get_attribute('title') or '') > 10 or b.inner_text() == 'Kaydet', (ad, b.inner_text())
    cek(p, '26-kapali-sekme')
    p.get_by_role('tab', name='Denetim Kaydı').click()
    assert 'henüz sunucuya kaydedilmiyor' not in p.get_by_role('tabpanel', name='Denetim Kaydı').inner_text().lower() and p.url.endswith('#denetim')
    p.get_by_role('tab', name='Görev Yetkileri').click()
    p.wait_for_selector('text=1 yetki')
    assert p.url.endswith('#yetki') and not a.yazmalar and p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0
    p = t.ac(a, YOL + '#yetki', 390, 844)
    p.wait_for_selector('text=1 yetki')
    assert p.evaluate('document.documentElement.scrollWidth') <= 391
    cek(p, '27-mobil-yetki')
    p.get_by_role('button', name='Kişiye yetki ata').click()
    k = p.get_by_role('dialog').bounding_box()
    assert k['x'] >= 0 and k['x'] + k['width'] <= 390
    cek(p, '28-mobil-ata')


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        for f in (tanim_ve_atama, cekirdek_ve_hatalar, sekmeler_ve_mobil):
            f(t)
            for c in b.contexts:
                c.close()
        b.close()
        assert not t.hata, json.dumps(t.hata, ensure_ascii=False)
    print('PASS')


if __name__ == '__main__':
    main()
