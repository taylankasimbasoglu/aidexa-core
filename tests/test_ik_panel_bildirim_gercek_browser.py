"""EXA-121 · İK Paneli ve Bildirimler gerçek veriyle (sentetik yönetici API'si, gerçek CSP).

Boş, 401, 403, sunucu hatası; izin, aile ve belge taleplerinde onay ve ret (gövdeler sunucunun gerçek doğrulayıcısından geçer);
amir bekleyen, kendi talebi, 409, kesilen yanıt; panel sayıları; kök adresin yeniden doğrulama dönüşü; tarayıcı kaydının
etkisizliği; zararlı metin; 390 piksel. E-posta ve mobil bildirim gönderiliyormuş gibi gösterilmez.
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import mfa_policy  # noqa: E402
from aidexa_people import ik_erisim  # noqa: E402
from aidexa_people.attendance import clock, overtime_values  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from aidexa_people.leave import request_values  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402

PANEL, BILDIRIM = '/insan-kaynaklari/ik-paneli', '/insan-kaynaklari/bildirimler'
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else None
YASAK = ('Sakura', 'Kazuki', 'Prototip', 'Örnek veri', '(örnek)', 'undefined', 'NaN', '[object', '{{', 'null', 'Infinity', '16 Aralık 2026 tarihine')
ESKI = """for (const k of ['panel-v1','bildirimler-v1','talepler-v1','izin-vekalet-v1','gorevler-v1','personel-v1'])
localStorage.setItem('aidexa-prototip-'+k, JSON.stringify([{id:'x',ad:'Sahte Tarayıcı Kişisi',name:'Sahte Tarayıcı Kişisi'}]));"""


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=True)


def temiz(p):
    m = p.inner_text('body')
    for x in YASAK:
        assert x not in m, x
    assert p.evaluate('window.__xss') is None and not p.locator('.bky-ornek-veri').count()


def mesaj(p, metin, rol='status'):
    p.wait_for_selector('main [role=%s]:has-text("%s")' % (rol, metin))


def satir(p, ad, metin=''):
    return p.locator('main article', has_text=ad).filter(has_text=metin).first


def rozet(p):
    p.wait_for_timeout(100)
    assert p.locator('.sh-top .urz').count() == 0 and p.locator('.sh-top .zl').count() == 1  # KAR-062: üst şeritte yalnız ortak zil
    sol = p.locator('.sh-mi :is(.urz,.sh-badge)')
    return sol.inner_text() if sol.count() else ''


def sunucu():
    a, t = gf.Api(gf.KISILER), today()
    for i, p in enumerate(a.kisiler):
        p.update(gender=('kadin', 'erkek', 'erkek', 'kadin', None, 'kadin', 'erkek')[i], basla=(t - timedelta(days=(4000, 2000, 1500, 900, 200, 100, 30)[i])).isoformat())
    a.kisiler[6]['probation_end'] = t + timedelta(days=12)
    a.bakiye['kisi-1'] = dict(carry=4, earned=14, used=3, pending=0, as_of=t - timedelta(days=5), reference='İK-2026-01')
    a.bakiye['kisi-0'] = dict(carry=2, earned=20, used=5, pending=1, as_of=t - timedelta(days=5), reference='İK-2026-02')
    a.b('IKM')['yon'] = 'kisi-0'
    a.talep('kisi-1', 'annual', 5, 5, amir='approved', manager='kisi-0', manager_note='Uygundur', deputy='kisi-0')
    a.talep('kisi-3', 'marriage', 6, 3, amir='pending', manager='kisi-2')
    a.talep('kisi-0', 'unpaid', 7, 2)
    a.talep('kisi-5', 'unpaid', -1, 4, st='approved', charged=4)
    a.talep('kisi-4', 'annual', 8, 3, st='approved', charged=3)
    a.talep('kisi-6', 'unpaid', -9, 3, st='approved', charged=3)
    a.aile('kisi-1', 'update', ('Emi', 'child', 4, 2, 'birth', None), name='Emi Kobayashi', day=5, month=2)
    a.aile('kisi-3', 'delete', ('Daiki', 'spouse', 7, 8, 'marriage', 2011), event='marriage', year=2011, name='Daiki', kind='spouse', day=7, month=8)
    a.aile('kisi-6', name='<img src=x onerror=window.__xss=1>', kind='other')
    a.belge('kisi-3', 'payslip', period='2026-10', reason='<b>Vize</b> başvurusu')
    a.belge('kisi-4', 'salary', institution='Örnek Bankası', status='preparing', note='İmza bekliyor')
    a.belge('kisi-5')
    a.belge('kisi-1', 'sgk', status='delivered', delivery='pdf', updated_at=t.isoformat() + 'T09:00:00+03:00')
    a.ozet = dict(averageAge=38.4, ageKnown=5, birthdays=[{'subject': 'kisi-2', 'on': t + timedelta(days=3)}])
    return a


def durumlar(t):
    # Modül kökü Panel'i açar; yeniden doğrulama da Panel'e döner (Playwright yönlendirmeyi yakalayamadığı için sunucudan bakılır).
    r = fx.make_app(fx.YONETICI).test_client().get('/insan-kaynaklari', base_url=fx.BASE)
    assert (r.status_code, r.headers['Location']) == (302, PANEL) and mfa_policy.safe_admin_next(PANEL) == PANEL
    a = sunucu()
    for yol in (PANEL, BILDIRIM):
        for zorla, metin, href in (({'/admin/family-requests': 503}, 'Kayıtlar alınamadı', None), ({'/admin/document-requests': 'kes'}, 'Sunucuya ulaşılamadı', None),
                                   ({'/admin/context': 401}, '', '/giris'), ({'/admin/hr/summary': 403}, '', '/giris/yeniden-dogrula?next=' + yol.replace('/', '%2F'))):
            a.zorla = zorla
            p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
            assert p.url == fx.BASE + yol and metin in p.inner_text('#bky-durum') and 'Ren Kobayashi' not in p.inner_text('body')
            assert href is None or p.locator('#bky-durum a[href="%s"]' % href).count(), zorla
            temiz(p)
    # Canlıdaki bugünkü durum: birimler var, personel ve talep yok.
    p = t.ac(gf.Api(), PANEL)
    m = p.inner_text('main')
    for x in ('Bekleyen talep yok', 'Henüz aktif personel kaydı yok', 'Oturumunuzla eşleşen personel kaydı yok', 'Bugün izinde olan personel yok'):
        assert x in m, x
    assert p.url == fx.BASE + PANEL and rozet(p) == ''
    cek(p, '1-panel-bos')
    p.get_by_role('tab', name='İK Analitiği').click()
    assert 'Doğum tarihi girilmemiş' in p.inner_text('main')
    temiz(p)
    p = t.ac(gf.Api(), BILDIRIM)
    assert 'Bekleyen talep yok' in p.inner_text('main') and 'Hatırlatma yok' in p.inner_text('main')
    temiz(p)


def izin(t):
    a = sunucu()
    p = t.ac(a, BILDIRIM, once=ESKI)
    m = p.inner_text('main')
    assert '8 talep İK onayı bekliyor' in m and rozet(p) == '10' and 'Sahte Tarayıcı' not in p.inner_text('body')
    for x in ('Emi · Çocuk · Doğum günü · 4 Şubat', 'Emi Kobayashi · Çocuk · Doğum günü · 05.02.2016', 'Kayıt silinsin', 'Gönderilmiyor', '2 okunmamış hatırlatma', 'Sessiz saatler', 'Deneme süresi bitiyor', 'İzin tamamlanacak'):
        assert x in m, x
    cek(p, '2-bildirimler')
    temiz(p)
    # Amir bekleyen: onay kapalı, nedeni yazılı, ret açık.
    yui = satir(p, 'Yui Nakamura', 'Evlilik izni')
    assert yui.get_by_role('button', name='Onayla').is_disabled() and 'şimdi yalnız reddedebilirsiniz' in yui.inner_text()
    yui.get_by_role('button', name='Reddet').click()
    d = p.get_by_role('alertdialog')
    d.get_by_role('button', name='Vazgeç').click()
    assert not a.yazmalar
    yui.get_by_role('button', name='Reddet').click()
    assert not d.locator('textarea').count()  # sunucu izin reddinde not almaz
    d.get_by_role('button', name='Reddet').click()
    mesaj(p, 'talep reddedildi')
    assert a.yazmalar[-1][1:] == ('/admin/leave-requests/kisi-3/' + a.talepler[1]['id'], {'version': 1, 'action': 'reject'})
    # Ayrıntı: bakiye, zincir, gün; geçersiz gün gönderilmez.
    satir(p, 'Ren Kobayashi', 'Yıllık izin').get_by_role('button', name='Ayrıntı').click()
    k = p.get_by_role('dialog')
    for x in ('Bakiye yeterli', '10 gün kalır', 'Not: Uygundur', 'Aiko Tanaka', 'Sırada', '15 gün'):
        assert x in k.inner_text(), x
    cek(p, '3-izin-ayrinti')
    k.get_by_label('Onaylanan gün').fill('0')
    k.get_by_role('button', name='Onayla').click()
    p.wait_for_selector('aside [role=alert]:has-text("Onaylanan gün sayısını girin")')
    assert len(a.yazmalar) == 1
    k.get_by_label('Onaylanan gün').fill('4.5')
    k.get_by_role('button', name='Onayla').click()
    mesaj(p, 'talep onaylandı')
    assert a.yazmalar[-1][2] == {'version': 1, 'action': 'approve', 'charged': '4.5'} and a.talepler[0]['status'] == 'approved'
    # Kendi talebi: uyarı görünür; sunucunun 403 metni aynen yazılır, kayıt değişmez.
    kendi = satir(p, 'Aiko Tanaka', 'Ücretsiz izin')
    assert 'Bu sizin talebiniz' in kendi.inner_text()
    a.zorla[('PATCH', '/admin/leave-requests/kisi-0/' + a.talepler[2]['id'])] = (403, ik_erisim.KENDI_TALEBI)
    kendi.get_by_role('button', name='Onayla').click()
    mesaj(p, 'Kendi talebinizi sonuçlandıramazsınız', 'alert')
    a.zorla.clear()
    assert a.talepler[2]['status'] == 'pending' and '6 talep İK onayı bekliyor' not in p.inner_text('main h1 + span')
    a.talepler[2]['version'] = 4
    kendi.get_by_role('button', name='Onayla').click()
    mesaj(p, 'Liste yenilendi', 'alert')
    a.zorla[('PATCH', '/admin/leave-requests/kisi-0/' + a.talepler[2]['id'])] = 'kes'
    kendi.get_by_role('button', name='Onayla').click()
    mesaj(p, 'bilinmiyor', 'alert')
    assert not any('RED' in x for x in a.yazmalar) and p.evaluate('sessionStorage.length') == 0
    # Tarayıcıdaki eski deneme kayıtları okunmaz, silinmez, değiştirilmez.
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length') == 6 and 'Kobayashi' not in p.evaluate('JSON.stringify(localStorage)')


def tercih(t):
    a = sunucu()
    p = t.ac(a, BILDIRIM)
    k = p.locator('section[aria-label="Hatırlatmalar"]')
    assert k.locator('.rp').count() == 2 and k.get_by_role('button', name='Deneme süresi bitiyor: okundu say').count() == 1
    k.get_by_role('button', name='Deneme süresi bitiyor: okundu say').click()
    k.get_by_role('button', name='Deneme süresi bitiyor: okunmadı say').wait_for()
    assert a.yazmalar[-1][1:] == ('/admin/hr/reminders/read', {'keys': ['probation:kisi-6:%s:30' % a.kisiler[6]['probation_end']], 'read': True}), a.yazmalar[-1]
    assert '1 okunmamış hatırlatma' in p.inner_text('main') and rozet(p) == '9'
    p.get_by_role('button', name='Tümünü okundu say').click()
    p.wait_for_selector('main h1 + span:not(:has-text("okunmamış"))')
    assert p.get_by_role('button', name='Tümünü okundu say').is_disabled() and rozet(p) == '8'
    # Onay bildirimi kapatılamaz; hatırlatma kapatılınca listeden ve rozetten düşer, tercih kişiye yazılır.
    s = p.locator('#tercihler')
    assert s.get_by_role('switch', name='İzin talepleri: portal bildirimi').is_disabled()
    s.get_by_role('switch', name='Deneme süresi bitişi: portal bildirimi').click()
    s.get_by_label('Sözleşme bitişi: zamanlama').select_option('7-1')
    s.get_by_role('switch', name='Sessiz saatler').click()
    assert not a.tercih  # kaydedilene kadar yazılmaz
    s.get_by_role('button', name='Tercihleri kaydet').click()
    mesaj(p, 'Bildirim tercihleri kaydedildi')
    y = a.yazmalar[-1]
    assert y[:2] == ('PUT', '/admin/hr/reminders/preferences') and y[2]['version'] is None and y[2]['quiet'] is False and y[2]['portal']['probation'] is False and y[2]['lead']['contract'] == '7-1', y
    assert k.locator('.rp').count() == 1
    cek(p, '6-tercih')
    a.tercih = (a.tercih[0], 9)
    s.get_by_role('button', name='Varsayılana dön').click()
    mesaj(p, 'başka bir oturumda değişti')
    s.get_by_role('button', name='Varsayılana dön').click()
    mesaj(p, 'Bildirim tercihleri kaydedildi')
    assert a.tercih[0]['portal']['probation'] is True and k.locator('.rp').count() == 2
    temiz(p)


def aile(t):
    a = sunucu()
    p = t.ac(a, BILDIRIM)
    p.get_by_role('button', name='Aile bilgisi (3)').click()
    assert p.locator('main article').count() == 3
    satir(p, 'Ren Kobayashi').get_by_role('button', name='Ayrıntı').click()
    k = p.get_by_role('dialog')
    assert 'Bugünkü kayıt' in k.inner_text() and 'Emi · Çocuk · Doğum günü · 4 Şubat' in k.inner_text() and '05.02.2016' in k.inner_text()
    cek(p, '4-aile-ayrinti')
    k.get_by_role('button', name='Onayla').click()
    mesaj(p, 'kayda işlendi')
    assert a.yazmalar[-1] == ('PATCH', '/admin/family-requests/' + a.aile_talep[0]['id'], {'version': 1, 'action': 'approve', 'note': None}), a.yazmalar[-1]
    # Ret gerekçesi sunucuda isteğe bağlıdır.
    satir(p, 'Yui Nakamura').get_by_role('button', name='Reddet').click()
    d = p.get_by_role('alertdialog')
    assert 'isteğe bağlı' in d.inner_text()
    d.get_by_role('textbox').fill('Belgesi eksik')
    cek(p, '5-aile-ret')
    d.get_by_role('button', name='Reddet').click()
    mesaj(p, 'aile bilgisi talebi reddedildi')
    assert a.yazmalar[-1][2] == {'version': 1, 'action': 'reject', 'note': 'Belgesi eksik'}
    # Zararlı metin metin olarak kalır; başka oturum sonuçlandırmışsa 409 ve güncel liste.
    son = satir(p, '<img src=x')
    a.aile_talep[2]['status'] = 'approved'
    son.get_by_role('button', name='Onayla').click()
    mesaj(p, 'Talep güncellendi Liste yenilendi', 'alert')
    assert 'Bekleyen talep yok' in p.inner_text('main')
    # Gerekçesiz ret de sunucunun kabul ettiği gövdeyle gider; "İK kaydı oldu" yanıtı aynen görünür.
    r = a.aile('kisi-4')
    p.get_by_role('button', name='Yenile').click()
    p.wait_for_selector('main article:has-text("Sora Mori")')
    a.zorla[('PATCH', '/admin/family-requests/' + r['id'])] = (409, 'Bu kayıt artık İK kaydı; talep yalnız reddedilebilir')
    satir(p, 'Sora Mori').get_by_role('button', name='Onayla').click()
    mesaj(p, 'talep yalnız reddedilebilir', 'alert')
    a.zorla.clear()
    satir(p, 'Sora Mori').get_by_role('button', name='Reddet').click()
    d.get_by_role('button', name='Reddet').click()
    mesaj(p, 'aile bilgisi talebi reddedildi')
    assert a.yazmalar[-1][2] == {'version': 1, 'action': 'reject', 'note': None} and not any('RED' in x for x in a.yazmalar)
    temiz(p)


def belge(t):
    a = sunucu()
    p = t.ac(a, PANEL)
    kutu = p.locator('#gelen-belge-talepleri')
    assert '3 açık' in kutu.inner_text() and rozet(p) == '10'
    s = lambda ad: kutu.locator('article', has_text=ad).first  # noqa: E731
    assert 'Bordro pusulası · 10/2026' in s('Yui Nakamura').inner_text() and 'Örnek Bankası' in s('Sora Mori').inner_text()
    assert '<b>Vize</b> başvurusu' in s('Yui Nakamura').inner_text() and 'İdari İşler Müdürlüğü' in s('Yui Nakamura').inner_text()
    s('Yui Nakamura').get_by_role('button', name='Hazırlanıyor').click()
    mesaj(p, 'talep hazırlanıyor')
    assert a.yazmalar[-1] == ('PATCH', '/admin/document-requests/' + a.belge_talep[0]['id'], {'version': 1, 'action': 'prepare', 'delivery': None, 'note': None}), a.yazmalar[-1]
    assert not s('Yui Nakamura').get_by_role('button', name='Hazırlanıyor').count()
    # Teslim şekli seçilmeden gönderilmez.
    s('Yui Nakamura').get_by_role('button', name='Teslim et').click()
    mesaj(p, 'teslim şeklini seçin', 'alert')
    assert len(a.yazmalar) == 1
    s('Yui Nakamura').get_by_role('button', name='Islak imzalı').click()
    s('Yui Nakamura').get_by_label('Personele not').fill('Danışmadan alın')
    s('Yui Nakamura').get_by_role('button', name='Teslim et').click()
    mesaj(p, 'belge teslim edildi olarak işlendi')
    assert a.yazmalar[-1][2] == {'version': 2, 'action': 'deliver', 'delivery': 'signed', 'note': 'Danışmadan alın'}
    # Ret gerekçesi zorunludur; hazırlanırken yazılan not korunur.
    s('Mei Kimura').get_by_role('button', name='Reddet').click()
    d = p.get_by_role('alertdialog')
    d.get_by_role('button', name='Reddet').click()
    p.wait_for_selector('[role=alertdialog] [role=alert]:has-text("Ret nedenini yazın")')
    assert len(a.yazmalar) == 2
    d.get_by_role('textbox').fill('Kayıt bulunamadı')
    d.get_by_role('button', name='Reddet').click()
    mesaj(p, 'belge talebi reddedildi')
    assert a.yazmalar[-1][2] == {'version': 1, 'action': 'reject', 'delivery': None, 'note': 'Kayıt bulunamadı'}
    a.belge_talep[1]['version'] = 6
    assert s('Sora Mori').get_by_label('Personele not').input_value() == 'İmza bekliyor'
    s('Sora Mori').get_by_role('button', name='Posta ile').click()
    s('Sora Mori').get_by_role('button', name='Teslim et').click()
    mesaj(p, 'Liste yenilendi', 'alert')
    assert a.yazmalar[-1][2] == {'version': 1, 'action': 'deliver', 'delivery': 'post', 'note': 'İmza bekliyor'}
    assert a.belge_talep[1]['status'] == 'preparing' and rozet(p) == '8' and '1 açık' in kutu.inner_text()
    kutu.get_by_role('button', name='Son 30 günde sonuçlanan').click()
    kutu.locator('article', has_text='Ren Kobayashi').get_by_role('button', name='Ayrıntı').click()
    assert 'Elektronik (PDF)' in p.get_by_role('dialog').inner_text() and not p.get_by_role('dialog').get_by_role('button', name='Reddet').count()
    p.keyboard.press('Escape')
    assert not p.get_by_role('dialog').count() and not any('RED' in x for x in a.yazmalar)
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0
    temiz(p)


def iletisim(t):
    """Yalnız değişen alan eski ve yeni hâliyle görünür; onay ve ret kendi ucuna gider."""
    a = sunucu()
    r = a.iletisim('kisi-1', dict(mobile='0500 000 00 00', extension='1204'), mobile='0500 111 11 11', extension='', reason='<b>Yeni hat</b>')
    b = a.iletisim('kisi-3', work_email='yui@kurum.example')
    p = t.ac(a, BILDIRIM)
    p.get_by_role('button', name='İletişim bilgisi (2)').click()
    m = satir(p, 'Ren Kobayashi').inner_text()
    assert 'Cep telefonu: 0500 000 00 00 · Dahili: 1204' in m and 'Cep telefonu: 0500 111 11 11 · Dahili: silinsin' in m and '<b>Yeni hat</b>' in m and 'e-posta' not in m, m
    satir(p, 'Ren Kobayashi').get_by_role('button', name='Ayrıntı').click()
    k = p.get_by_role('dialog')
    assert '0500 000 00 00 → 0500 111 11 11' in k.inner_text()
    cek(p, '5-iletisim-ayrinti')
    k.get_by_role('button', name='Onayla').click()
    mesaj(p, 'karta işlendi')
    assert a.yazmalar[-1] == ('PATCH', '/admin/contact-requests/' + r['id'], {'version': 1, 'action': 'approve', 'note': None}), a.yazmalar[-1]
    satir(p, 'Yui Nakamura').get_by_role('button', name='Reddet').click()
    d = p.get_by_role('alertdialog')
    assert 'bugünkü kaydı değişmez' in d.inner_text()
    d.get_by_role('textbox').fill('Adres hatalı')
    d.get_by_role('button', name='Reddet').click()
    mesaj(p, 'iletişim bilgisi talebi reddedildi')
    assert a.yazmalar[-1] == ('PATCH', '/admin/contact-requests/' + b['id'], {'version': 1, 'action': 'reject', 'note': 'Adres hatalı'})
    temiz(p)


def panel(t):
    a, b = sunucu(), today()
    p = t.ac(a, PANEL, once=ESKI)
    m = p.inner_text('main')
    for x in ('Aiko', 'Aktif personel\n7', '1 kişi deneme süresinde', 'Bugün izinli\n1', 'Personelin yüzde 14,3', 'Onay bekleyen\n8', '2 izin · 3 aile · 3 belge (ayrıca 1 izin amir onayında)', 'Aylık brüt ücret\n—', 'Açık vekalet\n2', '1 tanesi bugün sürüyor', 'Sonuçlanmamış: 1 avans · 2 harcama', '3 fazla mesai',
              'Kadın · 3 kişi · %50', 'Erkek · 3 kişi · %50', '1 kişinin cinsiyet bilgisi girilmemiş', '16 gün', 'Doğum günü', 'Haruto Sato', 'Deneme süresi bitişi', 'İzin başlangıcı'):
        assert x in m, x
    assert 'Mei Kimura' in p.locator('section[aria-label="Bugün izinde"]').inner_text() and 'Sahte Tarayıcı' not in p.inner_text('body')
    assert 'Henüz sunucuya kaydedilmiyor' not in m
    cek(p, '6-panel')
    # Karar panelden de verilir; sayılar ve rozet sunucu yanıtından sonra değişir.
    satir(p, 'Ren Kobayashi', 'Yıllık izin').get_by_role('button', name='Onayla').click()
    mesaj(p, 'talep onaylandı')
    assert a.yazmalar[-1][2] == {'version': 1, 'action': 'approve', 'charged': '5'} and 'Onay bekleyen\n7' in p.inner_text('main') and rozet(p) == '9'
    temiz(p)
    p.get_by_role('tab', name='İK Analitiği').click()
    m = p.inner_text('main')
    for x in ('Ortalama yaş\n38,4', 'doğum tarihi girilen 5 kişi', 'Direktörlük dağılımı', 'Unvan grubu dağılımı', '3 kişi son 12 ayda işe başladı'):
        assert x in m, x
    cek(p, '7-analitik')
    p.get_by_role('button', name='Lokasyon dağılımı menüsü').click()
    with p.expect_download() as d:
        p.get_by_role('menuitem', name='Excel indir').click()
    assert d.value.suggested_filename == 'lokasyon-dagilimi-%s.xlsx' % b.isoformat()
    p.get_by_role('tab', name='Görev atama').click()
    assert p.get_by_role('link', name='Görevler sayfasını aç').get_attribute('href') == 'Gorevler.dc.html' and 'Henüz sunucuya kaydedilmiyor' not in p.inner_text('main')
    temiz(p)
    # Rozet listeleri kendisi almayan bağlı ekranda da gerçek sayıyı gösterir; alınamazsa sayı yazmaz.
    p = t.ac(a, '/insan-kaynaklari/organizasyon-tanimlari')
    p.wait_for_selector('.sh-mi .urz')
    assert rozet(p) == '9'
    a.zorla = {'/admin/family-requests': 503}
    p = t.ac(a, '/insan-kaynaklari/organizasyon-tanimlari')
    assert rozet(p) == ''


def adina_talep(t):
    """Personel adına talep: her tür kendi ucuna yazılır; gövde sunucunun gerçek doğrulayıcısından geçer."""
    a, b = sunucu(), today()
    asil = a.yaz

    def yaz(yontem, yol, d):
        if yontem == 'PUT' and yol.startswith('/admin/attendance/overtime/'):
            overtime_values(d, clock())
            return 200, {'id': yol.split('/')[-1], 'version': 1}
        if yol == '/admin/para/harcama':
            assert set(d) == {'islem', 'subject', 'tutar', 'taksit', 'ack'}
            return 200, {'id': 'x'}
        if yontem == 'PUT' and yol.startswith('/admin/leave-requests/'):
            request_values(d)
            return 200, {'id': yol.split('/')[-1]}
        if yol.startswith('/admin/leave-notes/'):
            return 200, {'version': 1}
        return asil(yontem, yol, d)
    a.yaz = yaz
    p = t.ac(a, PANEL)

    def form(tur, **k):
        p.get_by_role('button', name='Personel adına talep').click()
        w = p.locator('[role=dialog][aria-label="Personel adına talep"]')
        w.get_by_label('Personel', exact=True).select_option('kisi-2')
        w.get_by_label('Talep türü').select_option(tur)
        for ad, d in k.items():
            w.get_by_label({'s': 'Başlangıç ya da tarih', 'e': 'Bitiş', 'tutar': 'Tutar', 'saat': 'Süre', 'ac': 'Açıklama'}[ad], exact=True).fill(d)
        return w, w.get_by_role('button', name='Talebi ekle')
    pzt = b + timedelta(days=(7 - b.weekday()) % 7 + 210)
    w, k = form('ya', s=pzt.isoformat(), e=(pzt + timedelta(days=6)).isoformat(), ac='Kısa')
    k.click()
    w.get_by_text('en az 5 karakter').wait_for()
    w.get_by_label('Açıklama', exact=True).fill('Telefonla bildirdi')
    cek(p, '9-adina-talep')
    k.click()
    p.get_by_text('adına yıllık izin talebi eklendi.').wait_for()
    (y, yol, g), (_, yol2, n) = a.yazmalar[-2:]
    assert y == 'PUT' and yol.startswith('/admin/leave-requests/kisi-2/') and g['kind'] == 'annual' and float(g['days']) <= 5 and g['returnDate'] >= (pzt + timedelta(days=7)).isoformat(), g
    assert yol2 == '/admin/leave-notes/' + yol.split('/')[-1] and n == {'version': None, 'note': 'Telefonla bildirdi'}
    w, k = form('avans', tutar='3.500', ac='Taşınma gideri')
    k.click()
    p.get_by_text('adına avans talebi eklendi.').wait_for()
    assert a.yazmalar[-1][2] == {'islem': 'avans-ekle', 'subject': 'kisi-2', 'tutar': 350000, 'taksit': 1, 'ack': 'Taşınma gideri'}
    w, k = form('mesai', s=b.isoformat(), saat='9', ac='Yıl sonu sayımı')
    k.click()
    w.get_by_text('1 ile 8 saat').wait_for()
    w.get_by_label('Süre').fill('2')
    k.click()
    p.get_by_text('adına fazla mesai talebi eklendi.').wait_for()
    assert a.yazmalar[-1][2]['minutes'] == 120 and a.yazmalar[-1][2]['shift']['weekDays'] in range(1, 7)
    w, k = form('harcama')
    w.get_by_text('Harcama kategori ve fiş ister').wait_for()


def dar(t):
    for w in (390, 1024):
        for yol, ad in ((PANEL, 'panel'), (BILDIRIM, 'bildirimler')):
            p = t.ac(sunucu(), yol, w, 844)
            for s in ('Genel', 'İK Analitiği', 'Görev atama') if ad == 'panel' else ('',):
                if s:
                    p.get_by_role('tab', name=s).click()
                p.wait_for_timeout(80)
                g = p.evaluate('document.documentElement.scrollWidth')
                assert g <= w, (w, ad, s, g)
                cek(p, '8-%d-%s%s' % (w, ad, '-' + s.split()[-1] if s else ''))
            if ad == 'bildirimler':
                satir(p, 'Ren Kobayashi').get_by_role('button', name='Ayrıntı').click()
                k = p.get_by_role('dialog').bounding_box()
                assert k['x'] >= 0 and k['width'] <= w and p.evaluate("(e=>e.scrollWidth-e.clientWidth)(document.querySelector('aside.onk-kart'))") <= 0
                if GORSEL:
                    p.screenshot(path='%s/8-%d-ayrinti.png' % (GORSEL, w))


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        durumlar(t)
        izin(t)
        aile(t)
        iletisim(t)
        belge(t)
        panel(t)
        adina_talep(t)
        dar(t)
        b.close()
        assert not t.hata, t.hata
    print('PASS')


if __name__ == '__main__':
    main()
