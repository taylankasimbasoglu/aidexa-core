"""EXA-121 · İşe Alım, İşe Başlatma ve Oryantasyon Takibi gerçek veriyle (sentetik sunucu, gerçek CSP).

İşe Alım: pozisyon talebi ve onay, aday hattı, not, puan, ret, işe başlatma, mentor, silme, tanımlar, 409, kapalı alanlar.
İşe Başlatma: önerilen plan, kendiliğinden kayıt, eksik alan, gönderme, sıradaki adım, silme. Oryantasyon: katılım, erteleme, ekleme.
Hepsinde tarayıcı deposu, zararlı metin ve 390 piksel. Gövdeler sunucunun gerçek doğrulayıcılarından geçer.
"""
import re
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from ik_ise_fixture import IseApi  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import ESKI, ORNEK, Dizi  # noqa: E402

ALIM, BASLATMA, ORYANTASYON, YENI = ('/insan-kaynaklari/' + a for a in ('ise-alim', 'ise-baslatma', 'oryantasyon-takibi', 'yeni-personel'))
KAPALI = 'Henüz sunucuya kaydedilmiyor'
CV = b'%PDF-1.4\n% kurgu\n%%EOF\n'
GORSEL = sys.argv[2] if __name__ == '__main__' and '--gorsel' in sys.argv else ''
ZEHIR = ESKI + "for (const k of ['isealim-v1','isebaslatma-v1','gorevler-v1','aday-aktar-v1','personel-v1']) localStorage.setItem('aidexa-prototip-'+k, JSON.stringify({s:{log:[{who:'Sahte',op:'Sahte kayıt',when:''}]},p:[{id:'x',kisi:{ad:'Sahte Kişi'},adimlar:[],log:[]}],ek:[]}));"


# Yavaş sunucu: yazma yanıtı geç gelir. Kayıt sürerken basılan düğme sessizce kaybolmamalı.
YAVAS = "(() => { const f = window.fetch; window.fetch = async (u, o) => { const r = await f(u, o); if (o && o.method && o.method !== 'GET') await new Promise((t) => setTimeout(t, 600)); return r; }; })();"


def cek(p, ad, tam=True):
    if GORSEL:
        p.wait_for_timeout(200)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=tam)


def gun(n):
    return (today() + timedelta(days=n)).isoformat()


def isgunu(n):
    d = today() + timedelta(days=n)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d.isoformat()


def depo_bos(p):
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0


def temiz(p):
    m = p.inner_text('body')
    assert not [x for x in ORNEK + ('Sahte', 'bu tarayıcıda', 'Mei Ota') if x in m], [x for x in ORNEK + ('Sahte', 'bu tarayıcıda', 'Mei Ota') if x in m]
    assert not p.locator('.bky-ornek-veri').count() and not p.evaluate('window.__xss')


def tasma_yok(p):
    assert p.evaluate('document.documentElement.scrollWidth') <= 390, p.evaluate('document.documentElement.scrollWidth')


def tost(p, metin):
    p.wait_for_selector('.tt:has-text("%s")' % metin)


def bol(p, ad):
    return p.locator('section[aria-label="%s"]' % ad)


def al(k, etiket):
    """Etiketi bu metinle başlayan alan (seçim kutusunun etiketi seçenek adlarını da içerir)."""
    return k.locator('label.fl', has_text=re.compile(r'^\s*' + re.escape(etiket))).locator('input,select,textarea')


def pen(p, ad):
    return p.get_by_role('dialog', name=ad, exact=True)


def alim_dolu():
    a = IseApi()
    a.b('IKM')['city'] = 'istanbul'
    a.unvan('İnsan Kaynakları Uzmanı')
    p = a.poz('IKM', 'İnsan Kaynakları Yöneticisi')
    a.ada('Emi Hayashi', p, 'Mülakat', score=88)
    a.ada('Kaito Ueda', p, 'İşe başladı')
    a.ada('<b>Riku</b> Mori', p)
    return a, p


def alim_akisi(t):
    a, poz = alim_dolu()
    # Norm sayısı girilmişse açık yer hesaplanır; açık yer yoksa gerekçe zorunludur.
    a.norm['IKM', 'İnsan Kaynakları Uzmanı'] = [0, 1]
    if 'İnsan Kaynakları Uzmanı' not in a.b('IKM')['titles']:
        a.b('IKM')['titles'].append('İnsan Kaynakları Uzmanı')
    p = t.ac(a, ALIM)
    p.get_by_role('button', name='Pozisyon aç').first.click()
    f = pen(p, 'Pozisyon aç')
    al(f, 'Lokasyon').select_option(label='İstanbul')
    al(f, 'Birim').select_option(a.b('IKM')['id'])
    al(f, 'Unvan').select_option(a.unvan('İnsan Kaynakları Uzmanı')['id'])
    al(f, 'İlan şablonu').select_option(label='Standart uzman ilanı')
    f.get_by_role('button', name=re.compile('gönder')).click()
    assert 'Norm kadroda açık yer yok' in f.locator('[role=alert]').last.inner_text() and not a.yazmalar
    a.norm.clear()
    p = t.ac(a, ALIM, once=ZEHIR)
    p.wait_for_selector('text=Emi Hayashi')
    temiz(p)
    assert 'Kaynak: AIDEXA sunucusu' in p.inner_text('main') and 'Ren Kobayashi' in p.inner_text('header') and '<b>Riku</b> Mori' in p.inner_text('main')
    cek(p, '01-ise-alim')
    p = t.ac(a, ALIM)
    # Pozisyon talebi: lokasyon, birim ve unvan Organizasyon Tanımları'ndan; talep sahibi birim yöneticisi önerilir.
    p.get_by_role('button', name='Pozisyon aç').first.click()
    f = pen(p, 'Pozisyon aç')
    f.get_by_role('button', name=re.compile('gönder')).click()
    assert 'Lokasyon seçin.' in f.locator('[role=alert]').inner_text() and not a.yazmalar
    al(f, 'Lokasyon').select_option(label='İstanbul')
    al(f, 'Birim').select_option(a.b('IKM')['id'])
    al(f, 'Unvan').select_option(a.unvan('İnsan Kaynakları Uzmanı')['id'])
    assert al(f, 'Talep sahibi').input_value() == 'kisi-0'
    al(f, 'İlan şablonu').select_option(label='Standart uzman ilanı')
    assert 'İnsan Kaynakları Uzmanı aranıyor.' in al(f, 'İlan metni').input_value() and 'İstanbul' in al(f, 'İlan metni').input_value()
    assert KAPALI not in f.inner_text() and 'Norm kadro sayısı girilmemiş' in f.inner_text() and 'Aiko Tanaka' in f.inner_text()
    cek(p, '02-pozisyon-ac', False)
    f.get_by_role('button', name=re.compile('gönder')).click()
    tost(p, 'PT-2026-002 onaya gönderildi')
    q = a.pozisyon[1]
    assert (q['status'], q['owner'], q['quantity']) == ('pending', 'kisi-0', 1)
    satir = p.locator('tbody tr', has_text='PT-2026-002')
    for _ in range(3):
        satir.get_by_role('button', name=re.compile('Onayla')).click()
        p.wait_for_timeout(250)
    assert q['status'] == 'open' and q['step'] == 3
    cek(p, '03-talepler')
    # Aday ekle
    p.get_by_role('tab', name='Aday hattı').click()
    p.get_by_role('button', name='Aday ekle').first.click()
    f = pen(p, 'Aday ekle')
    al(f, 'Ad soyad').fill('Nao Endo')
    al(f, 'E-posta').fill('nao@example.org')
    al(f, 'Telefon').fill('0500 000 00 00')
    al(f, 'Kaynak').select_option(label='Referans')
    al(f, 'Başvurulan pozisyon').select_option(q['id'])
    assert KAPALI not in f.inner_text()
    f.locator('input[type=file]').set_input_files({'name': 'cv.docx', 'mimeType': 'application/msword', 'buffer': b'PK'})
    f.locator('[role=alert]:has-text("Yalnız PDF, JPEG ve PNG")').wait_for()
    f.locator('input[type=file]').set_input_files({'name': 'nao-cv.pdf', 'mimeType': 'application/pdf', 'buffer': CV})
    f.locator('text=nao-cv.pdf').wait_for()
    cek(p, '04-aday-ekle', False)
    f.get_by_role('button', name='Adayı ekle').click()
    tost(p, 'Nao Endo adayı')
    y = a.adaylar[-1]
    assert a.yazmalar[-1][:2] == ('PUT', '/admin/recruitment/candidates/%s/cv' % y['id']) and a.cv[y['id']] == CV
    p.get_by_role('button', name='Nao Endo aday kartını aç').click()
    with p.expect_download() as d:
        pen(p, 'Aday kartı').get_by_role('button', name=re.compile('^PDF')).click()
    assert Path(d.value.path()).read_bytes() == CV and d.value.suggested_filename == 'CV_Nao_Endo.pdf'
    pen(p, 'Aday kartı').get_by_role('button', name=re.compile('^Kapat')).first.click()
    assert y['full_name'] == 'Nao Endo' and set(a.yazmalar[-2][2]) == {'name', 'email', 'phone', 'sourceId', 'positionId', 'education', 'experience', 'years', 'version'}
    # Kart: not, puan, ileri, geri; kapalı alanlar yerinde
    p.get_by_role('button', name='Emi Hayashi aday kartını aç').click()
    k = pen(p, 'Aday kartı')
    assert KAPALI not in k.inner_text() and 'Yüklenmedi' in k.inner_text()
    al(k, 'Not ekle').fill('Görüşme olumlu.\nİkinci görüşme istendi.')
    k.get_by_role('button', name='Notu kaydet').click()
    tost(p, 'Not aday kartına eklendi')
    al(k, 'Aday puanı (0–100)').fill('101')
    k.get_by_role('button', name='Puanı kaydet').click()
    tost(p, 'Puan 0 ile 100')
    al(k, 'Aday puanı (0–100)').fill('91')
    k.get_by_role('button', name='Puanı kaydet').click()
    tost(p, '91 olarak kaydedildi')
    k.get_by_role('button', name='İleri taşı').click()
    tost(p, 'Teklif aşamasına taşındı')
    e = a.adaylar[0]
    assert e['score'] == 91 and e['notes'][0]['text'].endswith('istendi.') and 'Ren Kobayashi' in k.inner_text()
    cek(p, '05-aday-karti', False)
    # Başkası değiştirdiyse: sessizce üzerine yazılmaz
    e['version'] += 1
    k.get_by_role('button', name='Bir önceki aşamaya al' if k.get_by_role('button', name='Bir önceki aşamaya al').count() else re.compile('Geri')).click()
    tost(p, 'siz açtıktan sonra değişti')
    k.get_by_role('button', name='Kapat').first.click()
    # Ret ve geri alma
    p.get_by_role('button', name='<b>Riku</b> Mori aday kartını aç').click()
    p.get_by_role('button', name='Adayı reddet').click()
    d = p.get_by_role('alertdialog')
    d.get_by_role('button', name='Adayı reddet').click()
    assert 'Reddetme nedeni seçin.' in d.inner_text()
    al(d, 'Reddetme nedeni').select_option(label='Başka aday tercih edildi')
    d.get_by_role('button', name='Adayı reddet').click()
    tost(p, 'adayı reddedildi')
    bol(p, 'Reddedilen adaylar').get_by_role('button', name='Geri al').click()
    tost(p, 'yeniden aday hattında')
    # İşe başlatma, kontrol listesi, mentor
    p.get_by_role('button', name='Kaito Ueda aday kartını aç').click()
    p.get_by_role('button', name='Yeni personel oluştur').last.click()
    f = pen(p, 'Yeni personel oluştur')
    al(f, 'İşe başlama tarihi').fill(gun(3))
    f.locator('button[type=submit]').click()
    p.wait_for_selector('text=Sıradaki adım: personel kaydı')
    u = a.adaylar[1]
    assert u['start_date'] == gun(3) and p.get_by_role('link', name='Yeni Personel ekranına git').get_attribute('href').endswith('#aday=' + u['id'])
    p.get_by_role('dialog', name='Sıradaki adım').get_by_role('button').first.click()
    o = bol(p, 'Yeni personel oryantasyonu')
    o.get_by_role('checkbox').first.click()
    p.wait_for_selector('text=1 / 8')
    o.get_by_label('Başka mentor seç').select_option('kisi-3')
    tost(p, 'için mentor: Yui Nakamura')
    assert u['mentor'] == 'kisi-3' and len(u['done']) == 2
    assert 'Yui Nakamura' in o.inner_text() and 'Personel kaydı bekleniyor' in o.inner_text()
    cek(p, '06-ise-alim-dolu')
    with p.expect_download() as f:
        p.get_by_role('button', name='Görünen listeyi indir (CSV)').click()
    assert 'Kaito Ueda' in Path(f.value.path()).read_text(encoding='utf-8')
    # Yeni Personel formu adaydan dolar; ad adreste yer almaz
    p2 = t.ac(a, YENI + '#aday=' + u['id'])
    p2.wait_for_selector('text=İşe Alım kaydından dolduruldu')
    assert 'Kaito' in p2.evaluate("[...document.querySelectorAll('input')].map(e=>e.value).join('|')")
    cek(p2, '07-yeni-personel-aday', False)
    # Silme gerçektir; kayıtta ad kalmaz
    p.get_by_role('button', name='Nao Endo aday kartını aç').click()
    p.get_by_role('button', name=re.compile('Adayı sil|Sil')).last.click()
    p.get_by_role('alertdialog').get_by_role('button', name='Adayı sil').click()
    tost(p, 'aday kaydı silindi')
    p.wait_for_timeout(3800)
    assert len(a.adaylar) == 3 and 'Nao Endo' not in p.inner_text('body') and 'Silinmiş aday' in p.inner_text('body')
    assert not [x for x in a.yazmalar if len(x) > 3]
    depo_bos(p)
    p = t.ac(a, ALIM, w=390, h=844)
    p.wait_for_selector('text=Emi Hayashi')
    tasma_yok(p)
    cek(p, '08-ise-alim-390')


def alim_tanimlari(t):
    a, _ = alim_dolu()
    p = t.ac(a, ALIM)
    p.get_by_role('tab', name='Tanımlar').click()
    p.get_by_role('button', name='Aşama ekle').click()
    f = pen(p, 'Tanım düzenle')
    al(f, 'Aşama adı').fill('mülakat')
    f.locator('button[type=submit]').click()
    assert 'Bu ad zaten tanımlı' in f.inner_text()
    al(f, 'Aşama adı').fill('Vaka çalışması')
    al(f, 'Aşama türü').select_option('mulakat')
    f.locator('button[type=submit]').click()
    tost(p, 'Aşama eklendi')
    ad = lambda k: [x['name'] for x in a.alim_tanim if x['kind'] == k]  # noqa: E731
    assert ad('stage')[-2:] == ['Vaka çalışması', 'İşe başladı']
    p.get_by_role('button', name='Yukarı taşı: Vaka çalışması').click()
    p.wait_for_selector('tbody tr:nth-child(4):has-text("Vaka")')
    assert ad('stage')[3] == 'Vaka çalışması'
    p.get_by_role('button', name='Sil: Mülakat').click()
    tost(p, 'Silinemez')
    p.get_by_role('button', name='Sil: Vaka çalışması').click()
    p.get_by_role('alertdialog').locator('button[type=submit]').click()
    tost(p, 'Tanım silindi')
    cek(p, '09-tanimlar')
    p.get_by_role('button', name='Aday kaynakları').click()
    p.get_by_role('button', name='Pasife al: Referans').click()
    tost(p, 'pasife alındı')
    p.get_by_role('button', name='Oryantasyon şablonu').click()
    p.get_by_role('button', name='Düzenle: Zimmet teslimi (telefon, bilgisayar)').click()
    f = pen(p, 'Tanım düzenle')
    al(f, 'Süre (işe başlamadan sonra gün)').fill('4')
    f.locator('button[type=submit]').click()
    tost(p, 'Oryantasyon maddesi güncellendi')
    z = a.t('task', 'Zimmet teslimi (telefon, bilgisayar)')
    assert z['due_days'] == 4 and z['link'] == 'ZimmetPaneli' and not a.t('source', 'Referans')['active']
    assert not [x for x in a.yazmalar if len(x) > 3]


def durumlar(t):
    for yol, uc in ((ALIM, '/admin/recruitment'), (BASLATMA, '/admin/onboarding'), (ORYANTASYON, '/admin/onboarding')):
        a = IseApi()
        a.zorla = {uc: 503}
        p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
        a.zorla = {}
        p.get_by_role('button', name='Yeniden dene').click()
        p.wait_for_selector('#bky-durum', state='detached')
        a.zorla = {uc: 403}
        p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
        assert p.get_by_role('link', name='Yeniden doğrula').get_attribute('href').endswith(yol.replace('/', '%2F'))
        a = IseApi()
        p = t.ac(a, yol, once=ZEHIR, bekle='h1, h2')
        p.wait_for_timeout(300)
        temiz(p)
    # Kayıt yanıtı gelmezse form açık kalır ve nedeni yazar
    a, _ = alim_dolu()
    p = t.ac(a, ALIM)
    p.get_by_role('button', name='Emi Hayashi aday kartını aç').click()
    a.zorla = {('PATCH', '/admin/recruitment/candidates/' + a.adaylar[0]['id']): (403, 'Yetkiniz yok')}
    al(pen(p, 'Aday kartı'), 'Not ekle').fill('Korunacak not')
    p.get_by_role('button', name='Notu kaydet').click()
    p.wait_for_selector('.tt')
    assert al(pen(p, 'Aday kartı'), 'Not ekle').input_value() == 'Korunacak not' and not a.adaylar[0]['notes']


def baslatma_api():
    a = IseApi()
    a.kisi('kisi-3').update(start=gun(5))
    return a


def doldur(p, a):
    """Boş gelen sorumluları seçer."""
    for i, (ad, sor) in enumerate((('Bilgi Teknolojileri hesabı', 'kisi-6'), ('Zimmet teslimi', 'kisi-2'), ('İSG işe başlama eğitimi', 'kisi-2'), ('Oryantasyon programı', 'kisi-1'))):
        k = p.locator('article[aria-label="%s"]' % ad)
        if not al(k, 'Sorumlu').count():
            k.get_by_role('button', name='Aç').last.click() if k.get_by_role('button', name='Aç', exact=True).count() else k.locator('button.cl').click()
        al(k, 'Sorumlu').select_option(sor)
        if i == 0:
            al(k, 'E-posta adresi').fill('yui.nakamura@example.org')
        if i == 3:
            for n in range(al(k, 'Anlatan').count()):
                al(k, 'Anlatan').nth(n).select_option('kisi-1' if n % 2 else 'kisi-4')


def baslatma_yavas(t):
    """İki adım arka arkaya bitirilir: kayıt sürerken düğme kilitlidir, ikinci tıklama kaybolmaz."""
    a = baslatma_api()
    p = t.ac(a, BASLATMA, once=YAVAS)
    p.wait_for_selector('article[aria-label="Zimmet teslimi"]')
    doldur(p, a)
    p.wait_for_timeout(2200)
    adlar = ('SGK işe giriş bildirgesi ve sözleşme', 'Bilgi Teknolojileri hesabı')
    for ad in adlar:
        p.locator('article[aria-label="%s"]' % ad).get_by_role('button', name='Tamamlandı').click()
    for ad in adlar:
        p.wait_for_selector('article[aria-label="%s"] >> text=Geri al' % ad, timeout=6000)
    p.wait_for_timeout(1500)
    assert [bool(x['bit']) for x in a.planlar['kisi-3']['kayit']['steps'][:2]] == [True, True]
    assert p.get_by_role('button', name='Kaydet ve bildirimleri gönder').is_enabled()


GEC_LISTE = "(() => { const f = window.fetch; window.fetch = async (u, o) => { const r = await f(u, o); if (window.__gec && (!o || !o.method || o.method === 'GET')) await new Promise((t) => setTimeout(t, 2500)); return r; }; })();"


def baslatma_gec_liste(t):
    """İşlemden sonraki yenileme yavaşken eklenen adım kaybolmaz: geç gelen eski liste yeni kaydın yerine geçmez."""
    a = baslatma_api()
    p = t.ac(a, BASLATMA, once=GEC_LISTE)
    p.wait_for_selector('article[aria-label="Zimmet teslimi"]')
    doldur(p, a)
    p.wait_for_timeout(1500)
    p.evaluate('window.__gec = true')
    p.locator('article[aria-label="SGK işe giriş bildirgesi ve sözleşme"]').get_by_role('button', name='Tamamlandı').click()
    p.wait_for_timeout(300)
    p.get_by_role('button', name='Özel adım ekle').click()
    al(p, 'Adım adı').fill('Kartvizit basımı')
    p.wait_for_timeout(7000)
    assert a.planlar['kisi-3']['kayit']['steps'][-1]['ad'] == 'Kartvizit basımı'
    p.evaluate('window.__gec = false')
    al(p.locator('article[aria-label="Kartvizit basımı"]'), 'Sorumlu').select_option('kisi-5', timeout=3000)
    p.wait_for_timeout(1500)
    s = a.planlar['kisi-3']['kayit']['steps']
    assert (s[-1]['ad'], s[-1]['sor'], bool(s[0]['bit'])) == ('Kartvizit basımı', 'kisi-5', True)


def baslatma_akisi(t):
    a = baslatma_api()
    p = t.ac(a, BASLATMA, once=ZEHIR)
    p.wait_for_selector('article[aria-label="Zimmet teslimi"]')
    temiz(p)
    assert 'Yui Nakamura' in bol(p, 'Personel bilgisi').inner_text() and not a.yazmalar  # öneri; kaydedilene kadar yalnız ekranda
    cek(p, '10-baslatma-oneri')
    p.get_by_role('button', name='Kaydet ve bildirimleri gönder').click()
    p.wait_for_selector('text=Şu alanları tamamlayın')
    assert not a.yazmalar
    doldur(p, a)
    p.wait_for_timeout(1300)
    k = a.planlar['kisi-3']['kayit']
    assert k['sent'] is None and k['steps'][1]['sor'] == 'kisi-6' and not a.gorevli and all(x[2]['send'] is None for x in a.yazmalar)
    p.get_by_role('button', name='Kaydet ve bildirimleri gönder').click()
    p.wait_for_selector('text=bildirim gönderildi')
    assert a.planlar['kisi-3']['kayit']['sent'] and {(g[0], g[1]) for g in a.gorevli if not g[2]} == {('a1', 'kisi-1'), ('a2', 'kisi-6'), ('a4', 'kisi-2'), ('a5', 'kisi-1')}  # zimmet ve 30. gün sırada
    assert {g[1] for g in a.gorevli if g[2]} == {'kisi-1', 'kisi-4'}
    m = p.inner_text('main')
    assert 'adım sırada' in m and 'Bilgi Teknolojileri hesabı · Yui Nakamura' in m and 'Kullanıcı adı: yui.nakamura' in a.planlar['kisi-3']['bildirim'][1]['body']
    cek(p, '11-baslatma-gonderildi')
    # Adım bitince sıradaki bildirilir
    for ad in ('SGK işe giriş bildirgesi ve sözleşme', 'Bilgi Teknolojileri hesabı'):
        p.locator('article[aria-label="%s"]' % ad).get_by_role('button', name='Tamamlandı').click()
        p.wait_for_selector('article[aria-label="%s"] >> text=Geri al' % ad)
    assert ('a3', 'kisi-2', False, 'new') in a.gorevli and ('a1', 'kisi-1', False, 'done') in a.gorevli
    # Özel adım, değişen sorumlu, metin penceresi
    p.get_by_role('button', name='Özel adım ekle').click()
    al(p, 'Adım adı').fill('Kartvizit basımı')
    z = p.locator('article[aria-label="Kartvizit basımı"]')
    al(z, 'Sorumlu').select_option('kisi-5')
    p.wait_for_timeout(1200)
    assert a.planlar['kisi-3']['kayit']['steps'][-1]['ad'] == 'Kartvizit basımı'
    p.get_by_role('button', name='Kaydet ve bildirimleri gönder').click()
    p.wait_for_selector('text=1 bildirim gönderildi')
    assert any(g[1] == 'kisi-5' for g in a.gorevli)
    bol(p, 'Bildirim kaydı').get_by_role('button', name=re.compile('metnini aç')).first.click()
    assert today().strftime('%d.%m.%Y') in p.get_by_role('dialog').inner_text()
    p.get_by_role('dialog').get_by_role('button', name='Kapat').click()
    # Başka pencerede değişti: üstüne yazılmaz
    a.planlar['kisi-3']['kayit']['version'] += 1
    p.locator('article[aria-label="Kartvizit basımı"]').get_by_role('button', name='Tamamlandı').click()
    p.wait_for_selector('text=Plan siz açtıktan sonra değişti')
    # Plan ekle ve sil
    p.get_by_role('button', name=re.compile('plan ekle', re.I)).first.click()
    e = bol(p, 'Plan ekle')
    al(e, 'Personel').select_option('kisi-4')
    al(e, 'İşe giriş tarihi').fill(gun(8))
    e.get_by_role('button', name='Planı oluştur').click()
    tost(p, 'Sora Mori için plan oluşturuldu')
    assert set(a.planlar) == {'kisi-3', 'kisi-4'}
    # Zimmet Paneli'ndeki "Planı aç" listedeki ilk planı değil, o kişinin planını açar.
    for k, ad in (('kisi-3', 'Yui Nakamura'), ('kisi-4', 'Sora Mori')):
        q = t.ac(a, BASLATMA + '#plan=' + k)
        q.wait_for_selector('.plk.on:has-text("%s")' % ad)
        assert q.locator('.plk.on').count() == 1
    p.get_by_role('button', name='Planı sil').click()
    cek(p, '12-baslatma-sil', False)
    p.get_by_role('button', name='Evet, planı sil').click()
    tost(p, 'Plan silindi')
    assert set(a.planlar) == {'kisi-3'} and a.silinen == ['kisi-4']
    assert not [x for x in a.yazmalar if len(x) > 3]
    p = t.ac(a, BASLATMA, w=390, h=844)
    depo_bos(p)
    p.wait_for_selector('article[aria-label="Zimmet teslimi"]')
    tasma_yok(p)
    cek(p, '13-baslatma-390')


def plan_karttan(t):
    """A-288: tehlike sınıfı (kişi, yoksa birim) ve araç bilgisi (kart, yoksa unvan) karttan dolu gelir; formdaki değişiklik yalnız plana yazılır."""
    a = baslatma_api()
    kisi = {k['subject']: k for k in a.kisiler}
    kisi['kisi-3'].update(hazard='tehlikeli', vehicle=True)  # yeni giren: planı kendiliğinden açılır
    kisi['kisi-1'].update(hazard='tehlikeli', vehicle=False)
    kisi['kisi-4'].update(hazard=None, vehicle=None)
    a.unvan(kisi['kisi-4']['unvan'][0])['vehicle_use'] = True
    next(x for x in a.birimler if a.b(kisi['kisi-4']['birim'])['id'] == x['id'])['hazard'] = 'tehlikeli'
    once = {k: dict(v) for k, v in kisi.items()}
    p = t.ac(a, BASLATMA)
    p.get_by_role('button', name=re.compile('plan ekle', re.I)).first.click()
    e = bol(p, 'Plan ekle')
    teh, arac, not_ = al(e, 'Tehlike sınıfı'), e.locator('input[type=checkbox]'), e.locator('[role=status]')
    assert not not_.count()
    al(e, 'Personel').select_option('kisi-1')
    not_.wait_for()
    assert teh.input_value() == 'Tehlikeli' and not arac.is_checked() and not_.inner_text() == 'Personel kartından geldi: Tehlikeli · araç kullanmayacak. İsterseniz buradan değiştirebilirsiniz.'
    cek(p, 'plan-karttan')
    teh.select_option('Çok tehlikeli')
    arac.check()
    u = 'Kartta: Tehlikeli · araç kullanmayacak. Buradaki seçiminiz yalnız bu plan için geçerlidir; personel kartı değişmez.'
    assert not_.inner_text() == u
    cek(p, 'plan-degisti')
    # Kişi değişince seçim yeni kişinin kartından yeniden dolar: sınıf birimden, araç unvandan.
    al(e, 'Personel').select_option('kisi-4')
    assert teh.input_value() == 'Tehlikeli' and arac.is_checked() and 'Personel kartından geldi: Tehlikeli · araç kullanacak.' in not_.inner_text()
    al(e, 'Personel').select_option('kisi-6')
    assert teh.input_value() == 'Az tehlikeli' and 'Personel kartında tehlike sınıfı seçilmemiş; buradan seçin.' in not_.inner_text()
    al(e, 'Personel').select_option('kisi-1')
    teh.select_option('Çok tehlikeli')
    arac.check()
    al(e, 'İşe giriş tarihi').fill(gun(3))
    e.get_by_role('button', name='Planı oluştur').click()
    tost(p, 'için plan oluşturuldu')
    k = a.planlar['kisi-1']['kayit']
    assert (k['hazard'], k['vehicle']) == ('high', True)
    zm = lambda k: {z['m'] for x in k['steps'] if x['tip'] == 'zimmet' for z in x['istek']}  # noqa: E731
    assert {'M5', 'M6'} <= zm(k)
    # Kendiliğinden açılan plan da karttan okur.
    p.locator('button.plk', has_text='Yui Nakamura').click()
    p.wait_for_selector('article[aria-label="Zimmet teslimi"]')
    doldur(p, a)
    p.wait_for_timeout(1300)
    k = a.planlar['kisi-3']['kayit']
    assert (k['hazard'], k['vehicle']) == ('medium', True) and {'M5', 'M6'} <= zm(k)
    assert {k: dict(v) for k, v in kisi.items()} == once
    temiz(p)
    p.close()


def oryantasyon_akisi(t):
    a = baslatma_api()
    p = t.ac(a, BASLATMA)
    doldur(p, a)
    p.get_by_role('button', name='Kaydet ve bildirimleri gönder').click()
    p.wait_for_selector('text=bildirim gönderildi')
    p = t.ac(a, ORYANTASYON, bekle='text=Kişi bazlı ilerleme', once=ZEHIR)
    temiz(p)
    cek(p, '14-oryantasyon')
    prog = lambda: next(x for x in a.planlar['kisi-3']['kayit']['steps'] if x['tip'] == 'ory')['prog']  # noqa: E731
    ilk = p.locator('tbody tr').first
    assert 'Sora Mori' in ilk.inner_text()
    ilk.locator('button').first.click()
    f = p.get_by_role('dialog')
    f.get_by_role('button', name='Katıldı', exact=True).click()
    f.get_by_role('button', name='Kaydet').click()
    assert f.locator('[role=alert]').count()
    f.get_by_role('group', name='Değerlendirme').get_by_role('button').nth(3).click()
    for x in f.locator('input[type=checkbox]').all():
        x.check()
    cek(p, '15-oturum-kaydi', False)
    f.get_by_role('button', name='Kaydet').click()
    tost(p, 'Oturum kaydedildi')
    assert [(o['d'], o['puan'], o['onayE']) for o in prog() if o['d']] == [('katildi', 4, True)]
    p.locator('tbody tr').nth(1).locator('button').first.click()
    f.get_by_role('button', name='Ertelendi', exact=True).click()
    al(f, 'Yeni tarih').fill(isgunu(20))
    f.get_by_role('button', name='Kaydet').click()
    tost(p, 'Oturum kaydedildi')
    assert any(o['d'] == 'ertelendi' and o['tarih'] == isgunu(20) for o in prog())
    p.get_by_role('button', name='Bölüm ekle').first.click()
    al(f, 'Bölüm').select_option('Kurumsal Gelişim')
    al(f, 'Anlatan').select_option('kisi-0')
    al(f, 'Tarih').fill(isgunu(12))
    f.get_by_role('button', name='Bölümü ekle').click()
    tost(p, 'programa eklendi')
    assert len(prog()) == 9 and ('a5', 'kisi-0', True, 'new') in a.gorevli
    with p.expect_download() as d:
        p.get_by_role('button', name='Listeyi indir').click()
    assert 'Kurumsal Gelişim' in Path(d.value.path()).read_text(encoding='utf-8')
    assert not [x for x in a.yazmalar if len(x) > 3]
    p = t.ac(a, ORYANTASYON, w=390, h=844, bekle='text=Kişi bazlı ilerleme')
    depo_bos(p)
    tasma_yok(p)
    cek(p, '16-oryantasyon-390')
    # Eğitim Akademisi henüz bağlı değil: gömülü bölüm örnek göstermez, ekranı bozmaz.
    p = t.ac(a, '/insan-kaynaklari/egitim-akademisi#oryantasyon')
    p.wait_for_timeout(500)
    assert 'Uydurma' not in p.inner_text('body')


def izinli_ve_vekil(t):
    """A-286: sorumluda bugüne, oryantasyonda oturum gününe bakılır; "Vekiline ver" vekili seçer; izinli kişi de seçilebilir."""
    a = baslatma_api()
    iz = lambda k, b, s, v=None: dict(subject=k, starts=gun(b), ends=gun(s), vekil=v)  # noqa: E731
    p = t.ac(a, BASLATMA)
    doldur(p, a)
    p.get_by_role('button', name='Kaydet ve bildirimleri gönder').click()
    p.wait_for_selector('text=bildirim gönderildi')
    prog = lambda: next(x for x in a.planlar['kisi-3']['kayit']['steps'] if x['tip'] == 'ory')['prog']  # noqa: E731
    adim = lambda tip: next(x for x in a.planlar['kisi-3']['kayit']['steps'] if x['tip'] == tip)  # noqa: E731
    g = next(o['tarih'] for o in prog() if o['anlatan'] == 'kisi-4')
    assert g > gun(0) and prog()[0]['anlatan'] == 'kisi-4'
    gd = '.'.join(reversed(g.split('-')))
    # kisi-2 bugün izinli (vekil kisi-5); kisi-6 bugün izinli, vekilsiz; kisi-4 yalnız ilk oturum günü; kisi-1 geçmişte
    a.izin = [iz('kisi-2', -1, 1), iz('kisi-2', 0, 0, 'kisi-5'), iz('kisi-6', 0, 0), dict(iz('kisi-4', 0, 0, 'kisi-0'), starts=g, ends=g), iz('kisi-1', -9, -2, 'kisi-5')]
    ad = {k['subject']: k['first_name'] + ' ' + k['last_name'] for k in a.kisiler}
    p = t.ac(a, BASLATMA)
    z = p.locator('article[aria-label="Zimmet teslimi"]')
    z.wait_for()
    assert 'Bugün izinli · Vekili: ' + ad['kisi-5'] in z.inner_text()
    bt = p.locator('article[aria-label="Bilgi Teknolojileri hesabı"]')
    assert 'Bugün izinli · Vekil seçilmemiş' in bt.inner_text()
    assert 'izinli' not in p.locator('article[aria-label="Oryantasyon programı"]').get_by_role('button', name='Oryantasyon programı').first.inner_text()  # kisi-1'in izni bitmiş
    ac = lambda k: k.get_by_role('button', name='Aç' if k.get_by_role('button', name='Aç', exact=True).count() else 'Düzenle', exact=True).click()  # noqa: E731
    if not al(bt, 'Sorumlu').count():
        ac(bt)
    assert 'bugün izinli. Vekil seçilmemiş.' in bt.locator('[role=status]').inner_text() and not bt.get_by_role('button', name='Vekiline ver').count()
    ac(z)
    serit = z.locator('[role=status]')
    assert serit.inner_text().startswith(ad['kisi-2'] + ' bugün izinli. Vekili: ' + ad['kisi-5'] + '.')
    assert {o.get_attribute('value') for o in al(z, 'Sorumlu').locator('option').all() if 'bugün izinli' in o.inner_text()} == {'kisi-2', 'kisi-6'}
    cek(p, '17-izinli-baslatma')
    serit.get_by_role('button', name='Vekiline ver').click()
    assert al(z, 'Sorumlu').input_value() == 'kisi-5' and not serit.count() and 'izinli' not in z.locator('button.cl').inner_text()
    p.wait_for_timeout(1300)
    assert adim('zimmet')['sor'] == 'kisi-5'
    al(z, 'Sorumlu').select_option('kisi-2')  # engellenmez
    p.wait_for_timeout(1300)
    assert adim('zimmet')['sor'] == 'kisi-2' and serit.count() == 1
    # İşe Başlatma'daki oturumlar: oturum günü
    o = p.locator('article[aria-label="Oryantasyon programı"]')
    ac(o)
    n = [x['anlatan'] == 'kisi-4' and x['tarih'] == g for x in prog()].count(True)
    assert o.locator('[role=status]').count() == n and ad['kisi-4'] + ' ' + gd + ' günü izinli. Vekili: ' + ad['kisi-0'] in o.locator('[role=status]').first.inner_text()
    o.get_by_role('button', name='Vekiline ver').first.click()
    p.wait_for_timeout(1300)
    assert prog()[0]['anlatan'] == 'kisi-0' and o.locator('[role=status]').count() == n - 1
    al(o, 'Anlatan').first.select_option('kisi-4')
    p.wait_for_timeout(1300)
    # Oryantasyon Takibi
    p = t.ac(a, ORYANTASYON, bekle='text=Kişi bazlı ilerleme')
    satir = p.locator('tbody tr')
    assert 'O gün izinli · Vekili: ' + ad['kisi-0'] in satir.first.locator('td').nth(3).inner_text()
    assert satir.filter(has_text='O gün izinli').count() == n and satir.count() > n
    cek(p, '18-izinli-oryantasyon')
    f = p.get_by_role('dialog')
    p.get_by_role('button', name='Bölüm ekle').first.click()
    al(f, 'Anlatan').select_option('kisi-4')
    al(f, 'Tarih').fill(isgunu(25))
    assert not f.locator('[role=status]').count()
    al(f, 'Tarih').fill(g)
    assert gd + ' günü izinli' in f.locator('[role=status]').inner_text() and al(f, 'Anlatan').locator('option', has_text='o gün izinli').count() == 1
    cek(p, '19-izinli-bolum-ekle', False)
    f.get_by_role('button', name='Vekiline ver').click()
    assert al(f, 'Anlatan').input_value() == 'kisi-0' and not f.locator('[role=status]').count()
    f.get_by_role('button', name='Kapat').click()
    # Erteleme: yeni gün izinliyse vekile verilebilir
    yeni = isgunu(20)
    a.izin.append(dict(iz('kisi-4', 0, 0, 'kisi-5'), starts=yeni, ends=yeni))
    p = t.ac(a, ORYANTASYON, bekle='text=Kişi bazlı ilerleme')
    ilk = prog()[0]['id']
    p.locator('tbody tr').first.locator('button').first.click()
    f = p.get_by_role('dialog')
    f.get_by_role('button', name='Ertelendi', exact=True).click()
    al(f, 'Yeni tarih').fill(yeni)
    f.get_by_role('button', name='Vekiline ver').click()
    assert 'anlatan ' + ad['kisi-5'] in f.inner_text()
    f.get_by_role('button', name='Kaydet').click()
    tost(p, 'Oturum kaydedildi')
    assert [(x['d'], x['tarih'], x['anlatan']) for x in prog() if x['id'] == ilk] == [('ertelendi', yeni, 'kisi-5')]
    for yol, b in ((BASLATMA, 'article[aria-label="Zimmet teslimi"]'), (ORYANTASYON, 'text=Kişi bazlı ilerleme')):
        p = t.ac(a, yol, w=390, h=844, bekle=b)
        tasma_yok(p)
    assert not [x for x in a.yazmalar if len(x) > 3]


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        secim = [x for x in sys.argv[1:] if x in globals()]
        for f in (alim_akisi, alim_tanimlari, durumlar, baslatma_yavas, baslatma_gec_liste, baslatma_akisi, plan_karttan, oryantasyon_akisi, izinli_ve_vekil):
            if not secim or f.__name__ in secim:
                f(t)
        assert not t.hata, t.hata
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
