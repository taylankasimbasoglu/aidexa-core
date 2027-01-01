"""EXA-121 (53) · Benim Sayfam prototip ekranı kişinin kendi kayıtlarıyla (sentetik sunucu, gerçek CSP).

Okuma, kart tercihleri, aile onayı, destek, geri bildirim, yaşam haberi, duyuru, izin ve belge talebi, Talep menüsü,
409, eksik bölüm, 401/403/404/503, yanıtı kaybolan yazma, tarayıcı deposu, zararlı metin ve 390 piksel.
"""
import json
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_benim_fixture as bf  # noqa: E402
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import ESKI, ORNEK, Dizi  # noqa: E402

SAYFA = '/insan-kaynaklari/benim-sayfam'
KAPALI, DOSYA = 'Henüz sunucuya kaydedilmiyor', 'şifreleme anahtarı onaylanınca açılır'
SEKMELER = ('ozet', 'profil', 'belge', 'zimmet', 'egitim', 'isg', 'talimat', 'kurum', 'izin')
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else ''
ZEHIR = ESKI + ("for (const k of ['benim-sayfam-v1','izin-talepleri-v1','belge-talepleri-v1','talepler-v1','aile-v1','destek-v1','karsilama-v8','duyurular-v1'])"
                "{ localStorage.setItem('aidexa-prototip-'+k, JSON.stringify([{id:'x',ad:'Sahte Kayıt',title:'Sahte Kayıt'}])); localStorage.setItem(k, '{\"ad\":\"Sahte Kayıt\"}') }")


def kapat(p):
    """Bilgi girilen pencere şeritteki Kapat ile, yalnız okunan pencere kendi çarpısıyla kapanır; ikisi birlikte görünmez."""
    d = p.locator('#drawer .pd-kapat:visible, #close:visible')
    assert d.count() == 1
    d.click()


def cek(p, ad, tam=True):
    if GORSEL:
        p.wait_for_timeout(200)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=tam)


def ac(t, a, **k):
    p = t.ac(a, SAYFA, bekle='h1', **k)
    p.wait_for_selector('h1:has-text("Ren Kobayashi")')
    return p


def bekle(p, kosul):  # sayfanın CSP'si wait_for_function yoklamasına izin vermez
    for _ in range(60):
        if p.evaluate('() => ' + kosul):
            return
        p.wait_for_timeout(100)
    raise AssertionError(kosul)


def sekme(p, k):
    p.evaluate("k => { location.hash = k }", k)
    p.wait_for_timeout(120)


def kart(p, ad):
    return p.locator('section[aria-label="%s"]:visible' % ad)


def pencere(p, ad):
    return p.locator('[role=dialog][aria-label="%s"]' % ad)


def son(a):
    return a.yazmalar[-1]


def okuma(t):
    a = bf.BenimApi()
    p = ac(t, a, once=ZEHIR)
    bekle(p, "document.querySelector('#leaveBalance').textContent === '12,5'")
    m = p.inner_text('main')
    for x in ('İstanbul, Türkiye', '11,4 °C', 'Manzara 1', 'Yetim buluşması yapıldı', '₺2.500,00', 'Son kaynak kontrolü: 05.12.2026 08:30', 'Teşekkür belgesi', 'Geçmiş olsun', 'Aiko Tanaka',
              'İyilik paylaştıkça çoğalır.', '3 güncel duyuru', '15 Nisan 2019', 'Kurum aracı belgesi süresi', 'Okunmamış kurum duyurusu', '6,5 gün'):
        assert x in m, x
    assert 'Sahte adresli haber' not in m and any(g.startswith('/city-image/istanbul/1') for g in a.gorseller)
    assert p.locator('[data-card="announcements"]').get_attribute('data-okn') == '2'
    hepsi = m
    for k in SEKMELER:
        sekme(p, k)
        hepsi += p.inner_text('main')
        assert KAPALI not in p.inner_text('main'), k
        if k == 'belge':
            assert DOSYA in p.inner_text('main'), k
        cek(p, k)
    for x in tuple(ORNEK) + ('Sahte Kayıt', 'örnek', 'Örnek', 'rototip', 'Sakura', 'undefined', 'NaN', '[object', '{{'):
        assert x not in hepsi, x
    for x in ('ZMT-1001', 'Baret', 'Yenileme yaklaşıyor', 'Kurumsal iletişim kuralı', 'Arşiv kullanım talimatı', 'Bilgi güvenliği politikası', 'Onayınız bekleniyor', 'Yüksekte çalışma', 'Göz muayenesi · Aç gelinmeli', 'Haruto Sato', 'Onay bekliyor', '2 gün', 'Yui Nakamura', 'Maaş yazısı · Kurgu Bankası', 'Ekim 2026', 'Etkili İletişim', 'İlk Yardım'):
        assert x in hepsi, x
    assert 'SGK hizmet dökümü' not in p.inner_text('main')  # başkasının talebi
    assert p.evaluate("['aidexa-prototip-benim-sayfam-v1'].every(k => localStorage.getItem(k) !== null)")  # eski kayıt okunmaz, yazılmaz
    assert not a.yazmalar
    p = ac(t, bf.BenimApi())
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0
    # A-260: yalnız üstte tek sıra kutu; sayılar kutunun içinde, altta ikinci sıra yok
    k = [x.replace('\n', ' ') for x in p.locator('[role=tab]').all_inner_texts()]
    assert len(k) == 8 and p.locator('main button.tile').count() == 0, k
    assert '3 Zimmet ve KKD 3 bekleyen iş' in ' '.join(k[3].split()) and '12,5' in k[7] and 'Kalan izin (gün)' in k[7], k
    assert p.locator('#bs-tab-zimmet').get_attribute('aria-label') == 'Zimmet ve KKD: 3, 3 bekleyen iş'
    p.locator('#bs-tab-izin').click()
    p.locator('#bs-panel-izin').wait_for()
    assert p.locator('#bs-tab-izin').get_attribute('aria-selected') == 'true'
    # klavye ile sekmeler
    p.locator('#bs-tab-ozet').focus()
    p.keyboard.press('End')
    bekle(p, "document.activeElement.id === 'bs-tab-izin' && location.hash === '#izin'")
    p.keyboard.press('ArrowRight')
    bekle(p, "document.activeElement.id === 'bs-tab-ozet'")


def yonetici_ucu_yok(t):
    a, yollar = bf.BenimApi(), []
    asil = a.oku
    a.oku = lambda yol: (yollar.append(yol), asil(yol))[1]
    ac(t, a).wait_for_timeout(300)
    assert '/me' in yollar and not [y for y in yollar if y.startswith('/admin')], yollar


def bos_kayit(t):
    a = bf.BenimApi(dolu=False)
    p = ac(t, a)
    bekle(p, "document.querySelector('#leaveBalance').textContent === '—'")
    m = p.inner_text('main')
    for x in ('Yayımlanmış günlük mesaj bulunmuyor.', 'Güncel hava durumu alınamadı', 'Güncel duyuru yok', 'Yayımlanmış haber yok.', 'Kayıtlı aile bilgisi yok.'):
        assert x in m, x
    for k in SEKMELER:
        sekme(p, k)
        assert not any(x in p.inner_text('main') for x in ('undefined', 'NaN', 'alınamadı:')), k
    assert 'İzin talebiniz yok.' in p.inner_text('main') and 'henüz İK tarafından girilmedi' in p.inner_text('main')
    cek(p, 'bos-izin')


def tercihler(t):
    a = bf.BenimApi()
    p = ac(t, a)
    p.click('button:has-text("Kartlarımı seç")')
    p.locator('#drawer [data-pref="tenure"]').click()
    p.wait_for_selector('text=Tercihiniz kaydedildi')
    assert son(a) == ('PATCH', '/me/settings', {'version': 7, 'settings': {'tenure': False}})
    assert p.locator('[data-card="tenure"]').first.is_hidden()
    cek(p, 'tercihler', False)
    a.zorla[('PATCH', '/me/settings')] = (409, 'Kayıt değişti. Güncel bilgiyi yeniden alın.')
    p.locator('#drawer [data-pref="leave"]').click()
    p.wait_for_selector('text=Kayıt değişti. Güncel bilgiyi yeniden alın.')
    assert p.locator('#drawer [data-pref="leave"]').is_checked() and p.locator('[data-card="leave"]').first.is_visible()
    a.zorla.clear()
    kapat(p)
    p.locator('.v8 [data-open="city"]:visible').first.click()
    p.locator('#drawer select[name="city"]').select_option('Ankara')
    p.locator('#drawer form[data-form="cityPref"] button[type="submit"], #drawer form[data-form="cityPref"] button').last.click()
    p.wait_for_selector('#cityName:has-text("Ankara")')
    assert son(a)[2] == {'version': 8, 'settings': {'cityName': 'Ankara', 'cityMode': 'manual'}}
    # KAR-055: şeritteki Kapat varken pencerenin eski çarpısı görünmez.
    assert p.locator('#drawer .pd-cubuk .pd-kapat').is_visible() and p.locator('#close').is_hidden()
    cek(p, 'sehir', False)
    # KAR-053: herkes kendi slayt süresini seçer; yöneticinin süresi (9) başlangıç değeridir
    h = p.locator('#drawer select[name="speed"]')
    assert h.input_value() == '9' and h.locator('option').all_inner_texts() == ['5 saniye', '7 saniye', '9 saniye', '10 saniye', '15 saniye', '30 saniye', '60 saniye']
    h.select_option('30')
    p.locator('#drawer form[data-form="cityPref"] button[type="submit"]').click()
    p.locator('#drawer select[name="speed"] option:checked:has-text("30 saniye")').wait_for(state='attached')
    p.wait_for_selector('text=Tercihiniz kaydedildi')
    assert son(a)[2] == {'version': 9, 'settings': {'slideSeconds': 30}}
    p.locator('#drawer select[name="speed"] option[value="9"]').wait_for(state='detached')  # kayıttan sonra liste yeniden çizilir
    assert h.locator('option').count() == 6
    # KAR-043: aç/kapat düğmesi kütüphanedeki düğmedir
    g = p.locator('#drawer button[role="switch"][data-pref="clock"]')
    assert g.is_checked() and g.evaluate('e => [e.offsetWidth, getComputedStyle(e, "::after").backgroundColor]') == [44, 'rgb(29, 99, 237)']
    g.focus(); p.keyboard.press('Space')
    p.locator('#drawer button[data-pref="clock"][aria-checked="false"]').wait_for()
    p.wait_for_timeout(100)
    p.locator('#localClock').wait_for(state='hidden')  # düğme hemen döner; saat kayıt tamamlanınca gizlenir
    assert son(a)[2]['settings'] == {'clock': False} and p.locator('#localClock').is_hidden()
    assert p.locator('#drawer [data-pref="precise"]').is_disabled() and not p.locator('#drawer .switch, #drawer [data-pref][type=checkbox]').count()
    # Kaydedilen pencere sormadan kapanır; kaydedilmemiş seçim varken sorulur.
    kapat(p)
    p.locator('#drawer').wait_for(state='hidden')
    p.locator('.v8 [data-open="city"]:visible').first.click()
    h.select_option('10')
    kapat(p)
    p.locator('#drawer .pd-soru', has_text='kaydedilmedi').wait_for()
    p.get_by_role('button', name='Kaydetmeden kapat').click()
    p.locator('#drawer').wait_for(state='hidden')
    # Fotoğrafın altında yalnız sahibinin adı; lisans ve kaynak ada basınca açılır
    n = p.locator('#photoNote')
    assert n.inner_text() == 'Fotoğraf: Ren Mori' and p.locator('#weatherIcon.renkli svg').count() == 1
    n.locator('button').click()
    w = p.locator('#photoInfo')
    assert all(x in w.inner_text() for x in ('Ren Mori', 'CC BY-SA 3.0', 'Küçültüldü')) and w.locator('#photoInfoSource').get_attribute('href').startswith('https://commons.')
    k = w.bounding_box(); g = p.viewport_size
    assert k['height'] < 320 and abs(k['x'] + k['width'] / 2 - g['width'] / 2) < 12, k  # ortada küçük pencere
    cek(p, 'fotograf-bilgisi', False)
    p.locator('#photoInfoClose').click()
    assert w.is_hidden()
    # aile kayıtlarını gizle / göster
    sekme(p, 'profil')
    p.locator('text=Aile kayıtlarım Benim Sayfam').locator('visible=true').first.click()
    p.wait_for_selector('text=Aile kayıtları Benim Sayfam\'da gizlendi')
    assert son(a)[2]['settings'] == {'family': False} and 'Hana' not in p.inner_text('main')


def aile(t):
    a = bf.BenimApi()
    p = ac(t, a)
    p.locator('.v8 [data-open="family"]:visible').last.click()
    d = p.locator('#drawer')
    k = a.ailem[0]['id']  # İK kaydı: kilitli düğme yerine açıklama
    assert not d.locator('[data-family-edit="%s"], [data-family-del="%s"]' % (k, k)).count() and d.locator('text=Bu kaydı İK değiştirir').count() == 1
    assert d.locator('.rowicon.renkli svg').count() == 2
    assert d.locator('form[data-form="family"] .primary').evaluate('e => getComputedStyle(e).backgroundColor') == 'rgb(29, 99, 237)'
    f = d.locator('form[data-form="family"]')
    f.locator('[name=name]').fill('Mio')
    f.locator('[name=kind]').select_option('Vefat günü')
    f.locator('[name=date]').fill('2020-08-12')
    f.locator('button').last.click()
    p.wait_for_selector('text=Talebiniz İK onayına gönderildi')
    y, yol, g = son(a)
    assert y == 'PUT' and yol.startswith('/me/family/') and g == {'version': 7, 'record': {'name': 'Mio', 'kind': 'other', 'event': 'death', 'date': '2020-08-12'}}, g
    d.locator('text=İK incelemesinde').first.wait_for()
    assert len(a.ailem) == 2  # onaysız kayda işlenmez
    cek(p, 'aile', False)
    d.locator('[data-family-back]').click()
    p.wait_for_selector('text=Talep geri çekildi')
    assert son(a)[0] == 'DELETE' and son(a)[1].startswith('/me/family-requests/')
    p.once('dialog', lambda x: x.accept())
    d.locator('[data-family-del="%s"]' % a.ailem[1]['id']).click()
    p.wait_for_selector('text=Silme talebi İK onayına gönderildi')
    kapat(p)
    # Ailem kartından değişiklik talebi
    sekme(p, 'profil')
    p.locator('[aria-label="Hana kaydı için değişiklik talebi gönder"]:visible').click()
    w = p.locator('[role=dialog]:has-text("Aile kaydı için değişiklik talebi")').last
    w.locator('input').first.fill('İletişim')
    w.locator('textarea').fill('Telefon numarası değişti')
    cek(p, 'aile-talep', False)
    w.locator('button:has-text("Talebi İK")').click()
    p.wait_for_selector('text=Değişiklik talebi İK')
    y, yol, g = son(a)
    assert y == 'PUT' and yol.startswith('/me/support/') and g['category'] == 'hr' and g['title'] == 'Aile bilgisi değişikliği · Çocuk: Hana · İletişim', g


def iletisim(t):
    """Geri bildirim, destek, yaşam haberi, mesaj ve duyuru okundu işareti."""
    a = bf.BenimApi()
    p = ac(t, a)
    d = p.locator('#drawer')

    def form(k, ad):
        p.locator('.v8 [data-open="%s"]:visible' % k).last.click()
        return d.locator('form[data-form="%s"]' % ad)
    f = form('feedback', 'feedback')
    f.locator('[name=category]').select_option(label='Memnuniyet')
    f.locator('[name=title]').fill('Yemekhane')
    f.locator('[name=body]').fill('Yeni düzen\nçok iyi')
    f.locator('button').last.click()
    p.wait_for_selector('text=Geri bildiriminiz İK’ya iletildi')
    assert son(a) == ('POST', '/me/feedback', {'category': 'other', 'topicId': bf.gf.kimlik('konu', 'Memnuniyet'), 'title': 'Yemekhane', 'message': 'Yeni düzen çok iyi', 'anonymous': False})
    assert 'Yemekhane' in d.inner_text() and 'Memnuniyet' in d.inner_text()
    kapat(p)
    f = form('support', 'support')
    f.locator('[name=title]').fill('<img src=x onerror=window.__xss=1>')
    f.locator('[name=body]').fill('Ekran açılmıyor')
    f.locator('button').last.click()
    p.wait_for_selector('text=Destek talebiniz gönderildi')
    assert son(a)[2]['category'] == 'it' and son(a)[2]['topicId'] == bf.gf.kimlik('konu', 'Teknik destek') and '<img src=x' in d.inner_text() and not p.evaluate('window.__xss')
    kapat(p)
    p.locator('.v8 [data-open="myNews"]:visible').click()
    f = d.locator('form[data-form="lifeSubmit"]')
    f.locator('[name=event]').fill('2026-06-20')
    f.locator('[name=title]').fill('Yüksek lisans bitti')
    f.locator('[name=body]').fill('Mezun oldum')
    f.locator('button').last.click()
    p.wait_for_selector('text=Paylaşım onayı olmadan bu işlem yapılamaz.')
    f.locator('[name=approval]').check()
    f.locator('button').last.click()
    p.wait_for_selector('text=Haberiniz İK incelemesine alındı')
    y, yol, g = son(a)
    assert yol.startswith('/me/life-news/') and g['category'] == 'graduation' and g['consent'] is True and g['audience'] == 'all' and g['event'] == '2026-06-20', g
    d.locator('[data-news-revoke]').click()
    p.wait_for_selector('text=Paylaşım geri çekildi')
    assert son(a)[0] == 'PATCH' and son(a)[2] == {'version': 1, 'action': 'withdraw'}
    kapat(p)
    p.locator('[data-life-view]').first.click()
    d.locator('[data-life-reply]').click()
    d.locator('form[data-form="lifeReply"] textarea').fill('Çabuk iyileşin')
    d.locator('form[data-form="lifeReply"] button').last.click()
    p.wait_for_selector('text=Mesajınız iletildi')
    assert son(a)[1].endswith('/react') and son(a)[2] == {'kind': 'support', 'message': 'Çabuk iyileşin'}
    kapat(p)
    sekme(p, 'kurum')
    for ad, uc in (('Bahar Dönemi Toplantısı', '/me/calendar-read'), ('Yeni takdir kaydınız var', '/me/social-read')):
        p.locator('[aria-label="%s okundu işaretle"]' % ad).click()
        p.locator('[aria-label="%s okundu işaretle"]' % ad).wait_for(state='detached')
        assert son(a)[:2] == ('POST', uc)
    assert p.evaluate("document.querySelector('[data-card=\"announcements\"]').dataset.okn === undefined")
    # birim amirinin etkinliği: denetim, kayıt, düzenleme, silme
    n = len(a.yazmalar)
    p.locator('button:has-text("Etkinlik ekle"):visible').first.click()
    w = pencere(p, 'Etkinlik')
    kaydet = w.locator('button.bp').last
    kaydet.click()
    w.locator('text=Etkinlik adı en az 3 karakter olmalıdır.').wait_for()
    assert len(a.yazmalar) == n and 'Lokasyon ekle' not in w.inner_text()
    w.locator('input[type=text], input:not([type])').first.fill('Birim kahvaltısı')
    w.locator('input.tarih-g').fill(bf.gun(20))
    w.locator('input[type=time]').nth(0).fill('09:00')
    w.locator('input[type=time]').nth(1).fill('10:30')
    w.locator('label:has-text("Yer") input').first.fill('Toplantı salonu')
    w.locator('button:has-text("Sosyal")').click()
    w.locator('button:has-text("Ekle")').first.click()
    w.locator('text=1 gün önce').click()
    cek(p, 'etkinlik', False)
    kaydet.click()
    w.wait_for(state='detached')
    y, yol, g = son(a)
    birim = bf.gf.kimlik('b', 'IKM')
    assert y == 'PUT' and yol.startswith('/me/events/') and g == dict(version=None, title='Birim kahvaltısı', date=bf.gun(20), start='09:00', end='10:30', place='Toplantı salonu', category='sosyal', units=[birim], remind=['gun'], note=''), g
    m = p.inner_text('main')
    assert 'Birim kahvaltısı' in m and '09:00–10:30 · Toplantı salonu' in m and 'Hatırlatma: 1 gün önce' in m, m
    p.locator('[aria-label="Etkinliği düzenle"]').click()
    w = pencere(p, 'Etkinlik')
    w.locator('label:has-text("Yer") input').first.fill('Bahçe')
    w.locator('button.bp').last.click()
    w.wait_for(state='detached')
    assert son(a)[2]['version'] == 1 and son(a)[2]['place'] == 'Bahçe'
    p.locator('[aria-label="Etkinliği sil"]').first.click()
    p.locator('button:has-text("Etkinliği sil"):visible').last.click()
    p.wait_for_selector('text=Etkinlik silindi.')
    assert son(a)[0] == 'DELETE' and son(a)[2] == {'version': 2}


def pazartesi(n):
    g = gf.today() + timedelta(days=n)
    return g + timedelta(days=(7 - g.weekday()) % 7)


def izin(t):
    a = bf.BenimApi()
    p = ac(t, a)
    p.locator('.v8 [data-open="leave"]:visible').last.click()
    p.locator('#drawer [data-izintalep]').click()
    w = p.locator('[role=dialog]:visible:has-text("İzin")').last
    assert not p.evaluate("document.getElementById('drawer').open")
    w.locator('button:has-text("Yıllık izin")').first.click()
    b = pazartesi(200)
    s = b + timedelta(days=2)
    w.locator('input.tarih-g').nth(0).fill(b.isoformat())
    w.locator('input.tarih-g').nth(1).fill(s.isoformat())
    w.locator('select').first.select_option(label='Aiko Tanaka · İnsan Kaynakları ve İdari İşler Müdürü')
    w.locator('textarea').fill('Aile ziyareti')
    cek(p, 'izin-formu', False)
    gonder = w.locator('button.bp').last
    gonder.click()
    p.wait_for_selector('text=İzin talebiniz gönderildi')
    assert son(a)[1].endswith('/note') and son(a)[2] == {'version': None, 'note': 'Aile ziyareti'}
    y, yol, g = a.yazmalar[-2]
    assert y == 'PUT' and yol.startswith('/me/leave-requests/') and g == {'version': 7, 'kind': 'annual', 'start': b.isoformat(), 'end': s.isoformat(), 'days': 3,
                                                                          'returnDate': (b + timedelta(days=3)).isoformat(), 'deputy': bf.kunye('kisi-0')}, g
    sekme(p, 'izin')
    satir = p.locator('button[aria-label^="Yıllık izin, 3 gün"][aria-label*="Bekliyor"]')
    satir.click()
    k = p.locator('[role=dialog]:visible').last
    for x in ('Ren Kobayashi', 'Aiko Tanaka', 'Bekleniyor', 'Aile ziyareti'):
        assert x in k.inner_text(), x
    cek(p, 'izin-karti', False)
    k.locator('[aria-label="Açıklamayı düzenle"]').click()
    k.locator('textarea').fill('Aile ziyareti, Bursa')
    k.locator('[aria-label="Açıklamayı kaydet"]').click()
    p.wait_for_selector('text=Açıklama kaydedildi.')
    assert son(a)[2] == {'version': 1, 'note': 'Aile ziyareti, Bursa'}
    k.locator('button:has-text("geri çek")').first.click()
    p.locator('[role=alertdialog]:visible button, [role=dialog]:visible button').filter(has_text='geri çek').last.click()
    p.wait_for_selector('text=Talep geri çekildi.')
    assert son(a)[0] == 'PATCH' and son(a)[2] == {'version': 1, 'action': 'cancel'}
    # yetersiz bakiye sunucuya gitmez
    n = len(a.yazmalar)
    p.locator('button:has-text("Yeni İzin Talebi")').click()
    w = p.locator('[role=dialog]:visible').last
    w.locator('button:has-text("Yıllık izin")').first.click()
    w.locator('input.tarih-g').nth(0).fill(b.isoformat())
    w.locator('input.tarih-g').nth(1).fill((b + timedelta(days=25)).isoformat())
    w.locator('button.bp').last.click()
    p.wait_for_selector('text=Yıllık izin bakiyeniz yetersiz')
    # sabit süreli tür: bitiş kilitlenir
    w.locator('button:has-text("Evlilik")').first.click()
    assert w.locator('input.tarih-g').nth(1).evaluate('e => e.value') == (b + timedelta(days=2)).isoformat() and w.locator('input.tarih-g').nth(1).is_disabled()
    assert len(a.yazmalar) == n


def vekil_izinli(t):
    """A-287: seçilen tarihlerde izinli kişi vekil seçilemez; önceden seçildiyse uyarı çıkar ve talep gitmez. Tür ve neden yazmaz."""
    a = bf.BenimApi()
    b = pazartesi(200)
    a.vekil_izin = {'kisi-0': ((b + timedelta(days=7)).isoformat(), (b + timedelta(days=8)).isoformat())}
    p = ac(t, a)
    p.locator('.v8 [data-open="leave"]:visible').last.click()
    p.locator('#drawer [data-izintalep]').click()
    w = p.locator('[role=dialog]:visible:has-text("İzin")').last
    w.locator('button:has-text("Yıllık izin")').first.click()
    gir = lambda i, g: w.locator('input.tarih-g').nth(i).fill((b + timedelta(days=g)).isoformat())  # noqa: E731
    gir(0, 0), gir(1, 1)
    v = w.locator('select').first
    v.select_option(label='Aiko Tanaka · İnsan Kaynakları ve İdari İşler Müdürü')
    assert not w.locator('[role=status]:has-text("izinli")').count()
    gir(0, 7), gir(1, 8)
    u = 'Aiko Tanaka seçtiğiniz tarihlerde izinli. Başka bir vekil seçin veya vekilsiz gönderin.'
    w.locator('[role=status]', has_text=u).wait_for()
    o = v.locator('option', has_text='Aiko Tanaka')
    assert o.inner_text() == 'Aiko Tanaka · bu tarihlerde izinli' and o.evaluate('o => o.disabled')
    cek(p, 'izin-vekil-izinli', False)
    n = len(a.yazmalar)
    w.locator('button.bp').last.click()
    w.locator('[role=alert]', has_text=u).wait_for()
    assert len(a.yazmalar) == n
    v.select_option('')
    assert not w.locator('[role=status]:has-text("izinli")').count() and o.evaluate('o => o.disabled')
    cek(p, 'izin-vekil-soluk', False)
    # İzni olmayan günlere dönünce yeniden seçilebilir.
    gir(0, 0), gir(1, 1)
    w.locator('option:text-is("Aiko Tanaka · İnsan Kaynakları ve İdari İşler Müdürü")').wait_for(state='attached')
    assert not o.evaluate('o => o.disabled')
    gir(0, 7), gir(1, 8)
    w.locator('option:text-is("Aiko Tanaka · bu tarihlerde izinli")').wait_for(state='attached')
    w.locator('button.bp').last.click()
    p.wait_for_selector('text=İzin talebiniz gönderildi')
    assert 'deputy' not in son(a)[2], son(a)
    p.close()


def belge(t):
    a = bf.BenimApi()
    p = ac(t, a)
    sekme(p, 'belge')
    p.locator('button:has-text("Belge talebi"):visible').first.click()
    w = p.locator('[role=dialog]:visible').last
    w.locator('button:has-text("Maaş bordrosu")').first.click()
    w.locator('textarea').fill('Kira sözleşmesi için gerekli')
    don = w.locator('select').input_value()
    cek(p, 'belge-formu', False)
    w.locator('button.bp').last.click()
    p.wait_for_selector('text=Belge talebiniz kaydedildi')
    assert son(a)[2] == {'kind': 'payslip', 'period': don, 'institution': None, 'reason': 'Kira sözleşmesi için gerekli'} and don < gf.today().isoformat()[:7]
    p.locator('[aria-label="Belge talebini iptal et"]').first.click()
    p.locator('button:has-text("Talebi iptal et"):visible').last.click()
    p.wait_for_selector('text=Belge talebi iptal edildi.')
    assert son(a)[0] == 'PATCH' and son(a)[2] == {'version': 1}


def destek_ve_talep(t):
    a = bf.BenimApi()
    p = ac(t, a)
    sekme(p, 'profil')
    p.locator('button:has-text("Destek"):visible').first.click()
    p.locator('main textarea:visible').fill('kısa')
    p.locator('button:has-text("Gönder"):visible').first.click()
    p.wait_for_selector('text=en az 10 karakter')
    p.locator('main textarea:visible').fill('Parolam çalışmıyor, yardım eder misiniz?')
    p.locator('button:has-text("Gönder"):visible').first.click()
    p.wait_for_selector('text=Destek talebiniz gönderildi')
    assert son(a)[2] == {'category': 'it', 'priority': 'normal', 'title': 'Hesap ve erişim · Parolam çalışmıyor, yardım eder misiniz?', 'description': 'Parolam çalışmıyor, yardım eder misiniz?'}
    p.locator('button:has-text("Destek"):visible').first.click()
    p.wait_for_selector('text=DT-')
    cek(p, 'destek', False)
    # Talep menüsü: zimmet talebi, aynı talep, listede görünme ve iptal
    sekme(p, 'belge')

    def zimmet():
        p.locator('.tm .spl button').first.click()
        w = pencere(p, 'Yeni talep')
        w.locator('.g select').nth(0).select_option('Yeni zimmet')
        w.locator('.g select').nth(1).select_option('Monitör')
        w.locator('.g input.tarih-g').fill((gf.today() + timedelta(days=30)).isoformat())
        w.locator('textarea').fill('İkinci ekran gerekiyor')
        w.locator('button:has-text("Talebi gönder")').click()
        return w
    w = zimmet()
    w.wait_for(state='detached')
    g = son(a)[2]
    assert g['category'] == 'administration' and g['title'].startswith('Zimmet talebi · İstenen işlem: Yeni zimmet · Malzeme: Monitör') and g['description'].endswith('Açıklama: İkinci ekran gerekiyor'), g
    liste = p.locator('section[aria-label="Diğer taleplerim"]')
    liste.locator('text=İkinci ekran gerekiyor').wait_for()
    assert '1 bekleyen' in liste.inner_text() and 'Parolam' not in liste.inner_text()
    n = len(a.yazmalar)
    w = zimmet()
    w.locator('text=Aynı talep zaten onay bekliyor.').wait_for()
    assert len(a.yazmalar) == n
    cek(p, 'talep-menusu', False)
    w.get_by_role('button', name='Kapat', exact=True).click()
    w.get_by_role('button', name='Kaydetmeden kapat').click()
    liste.locator('button').first.click()
    liste.locator('text=İptal edildi').wait_for()
    assert son(a)[2] == {'action': 'cancel', 'version': 1, 'message': ''}


def kayip_yanit(t):
    """Yazma işlenir ama yanıt gelmezse: kayıt listede görünüyorsa tamam sayılır, ikinci kayıt açılmaz."""
    class Kayip(bf.BenimApi):
        def handler(self, sonraki):
            asil = super().handler(sonraki)

            def handle(route):
                r = route.request
                if r.method == 'PUT' and '/me/' in r.url:
                    d = json.loads(r.post_data)
                    self.yazmalar.append((r.method, r.url.split(gf.KOK)[1], d))
                    self.yaz(r.method, r.url.split(gf.KOK)[1], d)
                    return route.abort()
                return asil(route)
            return handle
    a = Kayip()
    p = ac(t, a)
    n = len(a.belge_talep)
    p.locator('button[aria-label="Belge talep et"], button:has-text("Belge talep et")').first.click()
    w = p.locator('[role=dialog]:visible').last
    w.locator('button:has-text("Çalışma belgesi")').first.click()
    w.locator('textarea').fill('Vize başvurusu için')
    w.locator('button.bp').last.click()
    p.wait_for_selector('text=Belge talebiniz kaydedildi')
    assert len(a.belge_talep) == n + 1 and len(a.yazmalar) == 1
    t.hata[:] = [x for x in t.hata if 'ERR_FAILED' not in x]


def durumlar(t):
    for kod, yazi in ((401, 'Oturumunuz sona ermiş'), (403, 'Sayfa açılamadı'), (404, 'Personel kaydınız yok'), (503, 'Kayıtlarınız alınamadı')):
        a = bf.BenimApi()
        a.zorla['/me'] = kod
        p = t.ac(a, SAYFA, bekle='h1')
        p.wait_for_selector('text=' + yazi)
        assert not p.locator('.v8:visible').count() and 'Ren Kobayashi' not in p.inner_text('main')
        if kod == 503:
            a.zorla.clear()
            p.click('text=Yeniden dene')
            p.wait_for_selector('h1:has-text("Ren Kobayashi")')
    a = bf.BenimApi()
    a.ben = 'yok'
    p = t.ac(a, SAYFA, bekle='h1')
    p.wait_for_selector('text=Personel kaydınız yok')
    cek(p, 'kayit-yok', False)
    # tek bölüm alınamazsa "kayıt yok" denmez, kalan sayfa durur
    a = bf.BenimApi()
    a.eksik = {'content', 'city', 'social', 'calendar'}
    for u in ('/me/leave-requests', '/me/document-requests', '/me/development/learning', '/me/vehicle', '/me/team', '/me/support?page=1'):
        a.zorla[u] = 503
    p = ac(t, a)
    p.wait_for_selector('text=Bazı bölümler alınamadı')
    m = p.inner_text('main')
    assert 'Duyurular alınamadı' in m and 'Şehir bilgisi alınamadı' in m and 'Kaynak kayıtları alınamadı' in m
    for k, yok in (('izin', 'İzin talebiniz yok.'), ('belge', 'Belge talebiniz yok.'), ('egitim', 'Henüz tamamlanmış eğitim kaydı yok.'), ('zimmet', 'Araç kullanım yetkiniz yok.'), ('kurum', 'Yaklaşan etkinlik yok.')):
        sekme(p, k)
        m = p.inner_text('main')
        assert yok not in m and 'alınamadı' in m, k
    cek(p, 'eksik-bolum')
    # açık sayfada oturum düşerse kişisel bilgi ekrandan silinir; sonra yeniden açılabilir
    a = bf.BenimApi()
    p = ac(t, a)
    a.zorla['/me'] = 401
    p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    p.wait_for_selector('text=Oturumunuz sona ermiş')
    # yazarken oturum düşerse form da kapanır
    b = bf.BenimApi()
    q = ac(t, b)
    q.locator('button:has-text("Belge talep et")').first.click()
    w = q.locator('[role=dialog]:visible').last
    w.locator('button:has-text("Çalışma belgesi")').first.click()
    w.locator('textarea').fill('Vize başvurusu için')
    b.zorla['/me'] = 401
    b.yaz = lambda *x: (_ for _ in ()).throw(gf.Invalid('Sentetik ret'))
    w.locator('button.bp').last.click()
    q.wait_for_selector('text=Oturumunuz sona ermiş')
    q.wait_for_timeout(300)
    assert not q.locator('[role=dialog]:visible').count()
    assert not any(x in p.inner_text('body') for x in ('Ren Kobayashi', 'Hana', 'Aiko Tanaka')) and p.evaluate("document.getElementById('dashHost').childNodes.length") == 0


def dar_ekran(t):
    a = bf.BenimApi()
    a.sosyal['notifications'][0]['text'] = '<img src=x onerror=window.__xss=1>' + 'uzun' * 20
    p = ac(t, a, w=390, h=844)
    for k in SEKMELER:
        sekme(p, k)
        g = p.evaluate('document.documentElement.scrollWidth')
        assert g <= 390, (k, g)
    assert not p.evaluate('window.__xss')
    sekme(p, 'ozet')
    cek(p, 'dar-ozet')


def yonetim_ayari(t):
    """Benim Sayfam Yönetimi'nde kaydedilen kart görünürlüğü, metin ve konu ekrana yansır."""
    a = bf.BenimApi()
    a.kartlar = dict(hidden=['family'], locked=['leave'])
    a.ayar = {'leave': False}
    a.metin['sayac'] = (dict(together='Nice birlikte yıllara.', tenure='Emeğinize teşekkürler.'), 1)
    p = ac(t, a)
    m = p.inner_text('main')
    assert 'Nice birlikte yıllara.' in m and p.locator('[data-card="family"]').first.is_hidden() and p.locator('[data-card="leave"]').first.is_visible()
    p.click('button:has-text("Kartlarımı seç")')
    assert not p.locator('#drawer [data-pref="family"]').count() and p.locator('#drawer [data-pref="leave"]').is_disabled()
    cek(p, 'yonetim-ayari', False)


def zimmet_ve_iletisim(t):
    """Zimmet iade ve arıza, KKD yenileme talepleri destek kaydı olur; satırda durumu görünür. İletişim bilgisi ayrı kutularda düzenlenir."""
    a = bf.BenimApi()
    p = ac(t, a)

    def gonder(dugme, kat, bas, deger=None):
        dugme.click()
        w = p.locator('[role=dialog]:visible').last
        if deger:
            w.locator('input').first.fill(deger)
        w.locator('textarea').fill('Gerekli açıklama metni')
        w.locator('button.bp').last.click()
        w.wait_for(state='detached')
        assert son(a)[2]['category'] == kat and son(a)[2]['title'].startswith(bas), son(a)
    sekme(p, 'zimmet')
    gonder(p.locator('div:has(> div:has-text("ZMT-1001")) button:has-text("rıza")').last, 'it', 'Zimmet arızası · Dizüstü bilgisayar · ZMT-1001')
    p.wait_for_selector('text=Arıza bildirildi')
    gonder(p.locator('[aria-label="Baret için yenileme talebi"]'), 'hr', 'KKD talebi · Baret')
    p.locator('text=Talep gönderildi').first.wait_for()
    cek(p, 'zimmet-talep', False)
    sekme(p, 'profil')
    ac_ = p.locator('button[title="İletişim bilgilerinizi düzenleyin"]')
    ac_.click()
    w = p.locator('[role=dialog]:visible').last
    kutu = lambda ad: w.get_by_label(ad)
    assert [kutu(x).input_value() for x in ('Cep telefonu', 'Kurumsal hat', 'Dahili', 'Kurumsal e-posta')] == ['0500 000 00 00', '', '1204', 'ren@kurum.example']
    assert not w.locator('span:text-is("*")').count() and 'isteğe bağlı' in w.inner_text()
    yolla, n = w.get_by_role('button', name="Talebi İK'ya gönder"), len(a.yazmalar)
    yolla.click()
    w.get_by_text('Değişen bir bilgi yok.').wait_for()
    kutu('Cep telefonu').fill('0500 11')
    kutu('Kurumsal e-posta').fill('ren@kurum')
    yolla.click()
    w.get_by_text('Cep telefonu en az 10 rakam olmalı.').wait_for()
    w.get_by_text('E-posta adresini kontrol edin.').wait_for()
    assert len(a.yazmalar) == n
    cek(p, 'iletisim-hata', False)
    kutu('Cep telefonu').fill('0500 111 11 11')
    kutu('Kurumsal e-posta').fill('ren@kurum.example')
    cek(p, 'iletisim', False)
    yolla.click()
    w.wait_for(state='detached')
    assert son(a)[:2] == ('PUT', '/me/contact-request') and son(a)[2]['contact'] == {'mobile': '0500 111 11 11', 'corporate_line': '', 'extension': '1204', 'work_email': 'ren@kurum.example'} and son(a)[2]['reason'] is None, son(a)
    r = a.iletisim_talep[-1]
    assert r['mobile'] == '0500 111 11 11' and r['extension'] is r['work_email'] is None
    # Bekleyen talep pencerede görünür ve geri çekilebilir; kutular karttaki bilgiye döner.
    ac_.click()
    w.get_by_text('İK onayı bekleyen talebiniz var').wait_for()
    assert kutu('Cep telefonu').input_value() == '0500 111 11 11' and 'Bugün: 0500 000 00 00' in w.inner_text()
    w.get_by_role('button', name='Talebi geri çek').click()
    w.wait_for(state='detached')
    assert son(a)[0] == 'DELETE' and son(a)[1] == '/me/contact-request/' + r['id'], son(a)
    a.iletisim(a.ben, mobile='0500 222 22 22', status='rejected', note='Numara eksik')
    p.reload()
    sekme(p, 'profil')
    ac_.click()
    w.get_by_text('Son talebiniz reddedildi. İK notu: Numara eksik').wait_for()
    assert kutu('Cep telefonu').input_value() == '0500 000 00 00'


def talimat_onayi(t):
    """Kural PDF'i sunucudan açılır; onay kutusu işaretlenmeden onay gitmez, onaydan sonra düğme kalkar ve saat görünür."""
    a = bf.BenimApi()
    p = ac(t, a)
    sekme(p, 'talimat')
    k = kart(p, 'Genel kurumsal kurallar')
    d = k.locator('button:has-text("Okudum, anladım")')
    assert d.is_disabled() and not a.yazmalar
    with p.context.expect_page() as yeni:
        k.locator('button[aria-label="Kurumsal iletişim kuralı PDF aç"]').click()
    bekle(p, 'true')
    for _ in range(40):
        if a.acilan:
            break
        p.wait_for_timeout(50)
    assert a.acilan == ['/me/documents/%s?islem=goruntule' % a.kurallar[0]['id']], a.acilan
    yeni.value.close()
    k.locator('input[type=checkbox], [role=checkbox]').first.click()
    cek(p, 'talimat-onay', False)
    d.click()
    d.wait_for(state='detached')
    assert son(a)[:2] == ('PUT', '/me/documents/%s/ack' % a.kurallar[0]['id']) and son(a)[2] == {}, son(a)
    assert 'Onaylandı' in k.inner_text()
    kb = kart(p, 'Kurum belgeleri')
    assert 'Bilgi güvenliği politikası' in kb.inner_text() and 'Politikalar' in kb.inner_text()
    a.belge_kapali = 'Belge dosyaları şifreleme anahtarı onaylanınca açılır'
    with p.context.expect_page() as yeni:
        kb.locator('button[aria-label="Bilgi güvenliği politikası PDF aç"]').click()
    p.locator('text=Bilgi güvenliği politikası açılamadı').wait_for()


def onayladiklarim(t):
    """Onaylanan sürümler listelenir; talimat yeni sekmede, tebliğ sayfada açılır. Satır durum değişince düşmez."""
    a, k = bf.BenimApi(), lambda n: gf.kimlik('ony', n)
    o = lambda n, c, ad, no, s, d: dict(id=k(n), cesit=c, ad=ad, no=no, surum=s, onay='2026-12-0%sT09:00:00+03:00' % n, durum=d)  # noqa: E731
    a.onayli = [o('4', 'teblig', 'Yıllık izin planlaması', 'DFD-TBL-2026-0021', 'R0', 'tamam'), o('3', 'talimat', 'Araç kullanımı', 'DFD-TLM-2026-0002', 'v1.0', 'yenilendi'),
                o('2', 'talimat', 'Depo sayımı', 'DFD-TLM-2026-0001', 'v2.0', 'gorev_disi'), o('1', 'belge', 'Bilgi güvenliği', '', 'v1.1', 'yururlukte')]
    a.teblig[k('4')] = dict(id=k('4'), no='DFD-TBL-2026-0021', rev='R0', revizyon=0, konu='Yıllık izin planlaması', tur='Duyuru', oncelik='Normal', yururluk='2026-12-01', son='2026-12-10', durum='tamam', bitti=True, acildi=a.onayli[0]['onay'], onay=a.onayli[0]['onay'],
                            imza=False, imzaAt=None, dosya=None, hazirlayanAd='Aiko Tanaka', yayinDurumu='yayinda', metin='İzin istekleri ay sonuna kadar girilir.', sinav=[], sorular=[], dosyaMb=None, beyan='Okudum, anladım, kabul ediyorum',
                            belgeler=[dict(belge=k('4'), tip='ana', ad='Tebliğ metni', bicim=None, boyut=None, okundu=a.onayli[0]['onay'], kalan=0, acildi=True)])
    for w in (1440, 390):
        a.acilan.clear()
        p = ac(t, a, w=w)
        sekme(p, 'belge')
        b = kart(p, 'Onayladıklarım')
        assert b.locator('tbody tr').count() == 4
        for x in ('Tamamlandı', 'Yerine yenisi geçti', 'Artık göreviniz dışında', 'Yürürlükte', '03.12.2026 09:00', 'DFD-TLM-2026-0002', 'v1.0'):
            assert x in b.inner_text(), x
        assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
        cek(p, 'onayladiklarim-%d' % w)
        b.locator('button:has-text("Tebliğler")').click()
        assert b.locator('tbody tr').count() == 1
        b.locator('button:has-text("Talimat ve prosedürler")').click()
        assert b.locator('tbody tr').count() == 3
        b.locator('input[type=search]').fill('ARAÇ')
        assert b.locator('tbody tr').count() == 1
        with p.context.expect_page() as yeni:
            b.locator('button:has-text("Araç kullanımı")').click()
        for _ in range(40):
            if a.acilan:
                break
            p.wait_for_timeout(50)
        assert a.acilan == ['/me/approvals/%s?islem=goruntule' % k('3')], a.acilan
        yeni.value.close()
        b.locator('input[type=search]').fill('yok böyle')
        assert 'Bu seçime uyan belge yok.' in b.inner_text()
        b.locator('input[type=search]').fill('')
        b.locator('button:has-text("Hepsi")').click()
        b.locator('button:has-text("Yıllık izin planlaması")').click()
        m = p.locator('#bs-panel-belge')
        m.locator('text=İzin istekleri ay sonuna kadar girilir.').wait_for()
        assert 'Onayınız: 04.12.2026' in m.inner_text() and not b.count() and not m.locator('input[type=checkbox]').count()
        cek(p, 'onayladiklarim-teblig-%d' % w)
        m.locator('button:has-text("Onayladıklarıma dön")').click()
        b.wait_for()
        assert b.locator('tbody tr').count() == 4
        p.context.close()
    a.onayli = []
    p = ac(t, a)
    sekme(p, 'belge')
    assert 'Henüz onayladığınız belge yok.' in kart(p, 'Onayladıklarım').inner_text()
    assert not a.yazmalar


SIRA = (okuma, talimat_onayi, onayladiklarim, yonetim_ayari, zimmet_ve_iletisim, yonetici_ucu_yok, bos_kayit, tercihler, aile, iletisim, izin, vekil_izinli, belge, destek_ve_talep, kayip_yanit, durumlar, dar_ekran)


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        secim = [x for x in sys.argv[1:] if x in globals()]
        for f in SIRA:
            if not secim or f.__name__ in secim:
                f(t)
        assert not t.hata, t.hata
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
