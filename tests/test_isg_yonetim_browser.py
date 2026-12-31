"""EXA-117 (İSG-K11): İSG Yönetimi kişi ve birimi İnsan Kaynakları'ndan alır, kayıtları saklar.

Sayfa kendi güvenlik kuralıyla (CSP) açılır; uçlar tests/isg_fixture.py'den, kurallar gerçek modülden çalışır. İSG ve Uyum ekranı aynı bellekteki
kayıtları kullanır: orada girilen kaza ve KKD burada, burada seçilen NACE orada görünür. Kişiler uydurmadır. --gorsel DİZİN: ekran görüntüleri.
"""
import re
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'portal')]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import isg_fixture  # noqa: E402
import isg_modulu  # noqa: E402
import marka_fixture  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

YOL, UYUM = '/idari-isler/isg', '/insan-kaynaklari/isg-ve-uyum'
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else None
UYARI = '#isg-uyari'


def gun(n): return (today() + timedelta(days=n)).isoformat()


class Dizi:
    def __init__(self, b): self.b, self.hata = b, []

    def ac(self, a, sunucu, yol=YOL, w=1440, h=1000):
        c = self.b.new_context(timezone_id='Europe/Istanbul', viewport={'width': w, 'height': h}, device_scale_factor=2 if GORSEL else 1)
        kalan = a.handler(fx.handler(fx.make_app(fx.YONETICI)))

        def sun(route):
            u = route.request.url[len(fx.BASE):] if route.request.url.startswith(fx.BASE) else ''
            if u == YOL: route.fulfill(body=isg_modulu.SAYFA, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': isg_modulu.CSP})
            elif u == gf.KOK + '/context' or u.startswith(gf.KOK + '/isg/'): assert sunucu.sun(route, u), u
            elif u.startswith('/portal-v127/marka/') and marka_fixture.sun(route, u.split('?')[0]): pass
            else: kalan(route)
        c.route('**/*', sun); p = c.new_page()
        p.on('pageerror', lambda x: self.hata.append((yol, str(x)[:300])))
        p.on('console', lambda m: self.hata.append((yol, m.text[:300])) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        p.goto(fx.BASE + yol)
        if yol == YOL: hazir(p)
        else: p.wait_for_selector('main h1, .sh-ttl')
        return p


def yokla(p, js, ms=30000):
    """Koşul doğru olana kadar bekler. Sayfanın CSP'sinde 'unsafe-eval' yok; wait_for_function koşul ilk bakışta doğru değilse EvalError verir."""
    for _ in range(ms // 25):
        if p.evaluate(js): return
        p.wait_for_timeout(25)
    raise AssertionError('zaman aşımı: ' + js)


def hazir(p): yokla(p, "window.isgKayit&&typeof S!=='undefined'&&Array.isArray(S.kkd)&&!/Kayıtlar açılıyor/.test(document.body.innerText)")


def bolum(p, v): p.evaluate('v=>go(v)', v); g = p.locator('#v-' + v); assert g.is_visible(), v; return g


def cek(p, ad):
    if GORSEL: p.wait_for_timeout(200); p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=True)


def bekle(p, s, n):
    """n yazma isteği sunucuya ulaşana kadar bekler."""
    for _ in range(100):
        if len([1 for y, u in s.istek if y == 'PUT']) >= n: p.wait_for_timeout(60); return
        p.wait_for_timeout(30)
    raise AssertionError((n, s.istek))


def yenile(p): p.reload(); hazir(p)


def kur():
    a = gf.Api(gf.KISILER + [('Yui', 'Nakamura', 'IKM', ['İnsan Kaynakları Uzmanı'])]); return a, isg_fixture.Sunucu(a)


def kayitlar(t):
    a, s = kur(); p = t.ac(a, s); y = 0
    assert not p.locator('.kayit-uyari').count() and 'saklanm' not in p.inner_text('main')
    # Açılış ve gezinme hiçbir şey yazmaz.
    for v in p.evaluate("[...document.querySelectorAll('section[id^=v-]')].map(s=>s.id.slice(2))"):
        g = bolum(p, v); m = g.inner_text(); assert not re.search(r'undefined|NaN|\[object|Invalid', m), (v, m[:300])
    assert not [x for x in s.istek if x[0] == 'PUT'], s.istek
    # Personel: kaynak İnsan Kaynakları; ekleme ve silme yok, süzme çalışır.
    g = bolum(p, 'personel')
    assert 'Kaynak: İnsan Kaynakları' in g.inner_text() and not g.locator('form').count() and not g.get_by_role('button', name='Sil').count()
    ad = 'Yui Nakamura (P0034004)'; assert ad in g.inner_text() and 'Yui Nakamura (P0034008)' in g.inner_text()  # aynı adlılar sicil no ile ayrılır
    satir = g.locator('tbody tr:visible'); n = satir.count(); assert n == 8 and p.evaluate('window.__xss') is None
    g.get_by_label('Kişi ara').fill('satın'); assert satir.count() == 1 and ad in satir.inner_text()
    g.get_by_label('Kişi ara').fill('yok böyle'); assert satir.count() == 0 and g.get_by_text('Bu filtreye uyan personel yok.').is_visible()
    g.get_by_label('Kişi ara').fill(''); b = g.locator('[data-perf=birim]'); b.select_option(index=1); assert 0 < satir.count() < n
    b.select_option(index=0); g.locator('[data-perf=lok]').select_option(index=1); assert 0 < satir.count() <= n
    g.locator('[data-perf=lok]').select_option(index=0); cek(p, 'yeni_personel')
    # Yönetim: resmî sınıf ve NACE bir kez seçilir, İSG ve Uyum'daki işyeri kaydına yazılır.
    g = bolum(p, 'yonetim'); g.locator('[data-ytab="1"]').click(); m = g.inner_text()
    for x in ('Personel ekle', 'Alt birim ekle'): assert not g.get_by_role('button', name=x).count(), x
    r = g.locator('tbody tr').filter(has=p.get_by_role('button', name='Sınıfı düzenle')).filter(has_text='Genel Müdürlük').first
    r.get_by_role('button', name='Sınıfı düzenle').click(); f = g.locator('form[data-form=isyeri]')
    f.get_by_label('Faaliyet (NACE)').fill('88.99.08'); f.get_by_label('Resmî tehlike sınıfı').select_option('tehlikeli'); f.get_by_role('button', name='Kaydet').click()
    f.wait_for(state='detached'); y += 1; bekle(p, s, y)
    k = [x for x in a.defter['isg'].values() if x['kind'] == 'isyeri']; assert [(x['data']['nace'], x['data']['resmi']) for x in k] == [('88.99.08', 'Tehlikeli')]
    assert '88.99.08' in r.inner_text() and 'Hesapta kullanılan: belirlenmedi' in r.inner_text(); cek(p, 'yeni_yonetim')
    # Kurum, faaliyet, risk (sorumlu listeden), temsilci, ekipman, DÖF: kaydedilir ve yenileyince durur.
    p.evaluate("go('profil')"); f = p.locator('#v-profil form[data-form=kurum]'); assert f.locator('[name=calisan]').get_attribute('readonly') is not None and f.locator('[name=calisan]').input_value() == '8'
    p.evaluate("()=>{S.faaliyet.push({kod:'88.99.08',tanim:'Sosyal hizmet',sinif:'az',asil:true},{kod:'85.59.16',tanim:'Kurs',sinif:'az',asil:false});save();render()}"); y += 1; bekle(p, s, y)
    f = bolum(p, 'risk').locator('form[data-form=risk]'); f.get_by_label('Tehlike').first.fill('Kaygan zemin'); f.locator('[name=fa]').select_option('1'); assert f.locator('[name=sorumlu]').evaluate('e=>e.tagName') == 'SELECT'
    f.locator('[name=sorumlu]').select_option(label=ad); f.locator('[type=submit]').click(); y += 1; bekle(p, s, y)
    k = next(x for x in a.defter['isgyon'].values() if x['kind'] == 'iyrisk'); assert k['subject'] == 'kisi-3' and 'Yui' not in str(k['data'])  # yalnız kimlik saklanır
    bolum(p, 'ekip')
    f = p.locator('form[data-form=temsilci]:visible').first; f.locator('[name=personelId]').select_option('kisi-1'); f.locator('[type=submit]').click(); y += 1; bekle(p, s, y)
    bolum(p, 'ekipman')
    f = p.locator('form[data-form=ekipman]:visible').first; f.locator('[name=ad]').fill('Yangın tüpü'); f.locator('[name=periyot]').fill('12'); f.locator('[type=submit]').click(); y += 1; bekle(p, s, y)
    assert not p.locator(UYARI).count(), p.inner_text(UYARI)
    yenile(p)
    assert p.evaluate("[S.faaliyet.length,S.risk.map(r=>[r.tehlike,r.fa,r.sorumlu]),S.temsilci.map(t=>t.personelId),S.ekipman.map(e=>e.ad)]") == [2, [['Kaygan zemin', 1, ad]], ['kisi-1'], ['Yangın tüpü']]
    assert ad in bolum(p, 'risk').inner_text()
    # Kullanılan faaliyet silinmez; silinince riskin faaliyeti kaymaz.
    p.evaluate("()=>{const b=document.createElement('button');b.dataset.del='faaliyet';b.dataset.i=1;document.querySelector('main').append(b);b.click();b.dataset.i=0;b.click();b.remove()}")
    assert 'risk değerlendirmesinde kullanılıyor' in p.inner_text(UYARI); y += 1; bekle(p, s, y)
    yenile(p); assert p.evaluate("[S.faaliyet.map(f=>f.kod),S.risk[0].fa]") == [['85.59.16'], 0]
    # Ad İnsan Kaynakları'nda değişince burada da değişir; ayrılan kişi listeden düşer, eski kaydında adı kalır.
    a.kisiler[3]['last_name'] = 'Fujita'; a.kisiler[1]['active'] = False; a.birimler[0]['name'] = 'Yeni Kurul Adı'; yenile(p)
    assert 'Yui Fujita' in bolum(p, 'risk').inner_text()
    assert 'Ren Kobayashi' not in bolum(p, 'personel').inner_text()
    g = bolum(p, 'yonetim'); g.locator('[data-ytab="1"]').click(); assert 'Yeni Kurul Adı' in g.inner_text()
    assert 'Ren Kobayashi (ayrıldı)' in bolum(p, 'ekip').inner_text()
    p.evaluate("()=>{S.risk[0].onlem='Paspas';save()}"); y += 1; bekle(p, s, y); assert not p.locator(UYARI).count()


def ortak(t):
    """Kaza, KKD, eğitim, muayene ve test: İSG ve Uyum'da girilir, burada aynı kayıt görünür; burada form yoktur."""
    a, s = kur(); a.birimler[0]['hazard'] = 'az'
    a.egitimler = [dict(id='e1', subject='kisi-1', training_id=gf.TEMEL_ISG, completed=gun(-30), expires=gun(12))]
    kk = a.kayit('isg', 'kk', dict(ad='Baret', kat='Baş koruma', std='EN 397', ay=24, aktif=True))
    u = t.ac(a, s, UYUM); sekme = lambda ad: u.locator('[aria-label="İSG bölümleri"] [role=tab]').filter(has_text=ad).click()
    sekme('Kaza'); u.get_by_role('button', name='Olay kaydı ekle').click(); d = u.get_by_label('Olay kaydı formu')
    d.get_by_label('Olay türü').select_option(label='Meslek hastalığı şüphesi'); d.get_by_label('Olay tarihi').fill(max(gun(-1), gun(0)[:4] + '-01-01'))  # "Bu yıl" sayacı: 1 Ocak'ta dün geçen yıldır
    d.get_by_label('Kısa olay tanımı').fill('Gürültülü ortam bildirimi')
    d.get_by_label('Kolluğa bildirim').select_option(label='Bildirilmedi'); d.get_by_label('DÖF durumu').select_option(label='DÖF açılmadı'); d.locator('[type=submit]').click()
    u.wait_for_selector('.tt:has-text("Olay kaydı eklendi")'); m = u.inner_text('main'); assert 'SGK bildirimi bekliyor' in m and 'Kolluğa bildirilmedi' in m and '1 meslek hastalığı şüphesi' in m
    k = next(x for x in a.defter['isg'].values() if x['kind'] == 'olay'); assert k['data']['tur'] == 'Meslek hastalığı şüphesi' and k['data']['kolluk'] is False and k['data']['sgk'] is None
    # KKD: tek tıkla teslim sürer; ayrıntı isteğe bağlı eklenir.
    a.kayit('isg', 'gr', dict(ad='Saha', hedef='all', risk='Düşen cisim', items=[kk], per=[]), ad='gr1'); u.reload(); u.wait_for_selector('main h1, .sh-ttl'); sekme('KKD')
    u.get_by_role('button', name='Teslim et').first.click(); u.wait_for_selector('.tt:has-text("teslim edildi")')
    u.get_by_role('button', name=re.compile('teslim ayrıntısı')).first.click(); d = u.get_by_label('KKD teslim ayrıntısı formu')
    d.get_by_label('Adet').fill('0'); d.locator('[type=submit]').click(); assert d.count() == 1 and not a.yazmalar[-1][2]['changes'][0]['data'].get('adet')
    d.get_by_label('Adet').fill('2'); d.get_by_label('Beden veya model').fill('L beden'); d.get_by_label('Kullanım eğitimi').select_option(label='Verildi'); d.locator('[type=submit]').click()
    u.wait_for_selector('.tt:has-text("KKD teslim ayrıntısı güncellendi")'); assert '2 adet · L beden · eğitim verildi' in u.inner_text('main'); cek(u, 'yeni_uyum_kkd')
    k = next(x for x in a.defter['isg'].values() if x['kind'] == 'kkt'); assert (k['data']['adet'], k['data']['model'], k['data']['egitim']) == (2, 'L beden', True)
    alan = next(x['data']['ad'] for x in a.defter['isg'].values() if x['kind'] == 'mturu' and x['data']['kay'] == 'sinif'); mt = next(x['id'] for x in a.defter['isg'].values() if x['kind'] == 'mturu' and x['data']['ad'] == alan)
    ts = a.kayit('isg', 'testset', dict(ad='Gıda seti', testler=['Portör'], aktif=True))
    a.saglik = [dict(id='m1', subject='kisi-1', tur='muayene', version=1, data=dict(tip=mt, taken=gun(-40), renew=gun(20), sonuc='Uygun', ozel='yok')), dict(id='t1', subject='kisi-2', tur='talep', version=1, data=dict(tsid=ts, ist=gun(-2), son=gun(5), durum='Bekliyor', **{'not': 'gizli not'}))]
    p = t.ac(a, s)
    g = bolum(p, 'kaza'); m = g.inner_text(); assert 'Gürültülü ortam bildirimi' in m and 'Meslek hastalığı şüphesi' in m and 'Yapılmadı' in m and 'Bekliyor, son gün' in m and not g.locator('form').count() and 'Çalışan' not in m; cek(p, 'yeni_kaza')
    g = bolum(p, 'kkd'); m = g.inner_text(); assert 'Baret' in m and 'L beden' in m and not g.locator('form').count() and not g.get_by_role('button', name='Sil').count(); cek(p, 'yeni_kkd')
    g = bolum(p, 'egitim'); m = g.inner_text(); assert '12 gün kaldı' in m and '.'.join(reversed(gun(12).split('-'))) in m and not g.locator('form[data-form=egitim]').count(); cek(p, 'yeni_egitim')
    # Sağlık verisi yalnız ilgili ekran açılınca istenir; sonuç ve not hiç gelmez.
    assert ('GET', '/isg/saglik') not in s.istek; bolum(p, 'dash'); assert ('GET', '/isg/saglik') not in s.istek
    g = bolum(p, 'saglik'); yokla(p, "S.saglikDurum==='hazir'"); m = g.inner_text(); assert 'Ren Kobayashi' in m and '.'.join(reversed(gun(20).split('-'))) in m and not g.locator('form').count(); cek(p, 'yeni_saglik')
    assert s.istek.count(('GET', '/isg/saglik')) == 1 and 'gizli not' not in p.evaluate('JSON.stringify(S)') and 'Uygun' not in p.evaluate('JSON.stringify(S.muayene)')
    g = bolum(p, 'takip'); assert 'Gıda seti' in g.inner_text() and g.locator('form[data-form=takip]').count() == 1 and not g.locator('tr:has-text("Gıda seti") button').count(); cek(p, 'yeni_takip')
    v = p.evaluate("[...document.querySelectorAll('section[id^=v-]')].map(s=>s.id.slice(2)).find(x=>/issag/i.test(x))"); g = bolum(p, v); assert not g.locator('form').count(); cek(p, 'yeni_issagligi')
    p.evaluate("()=>{S.takip.unshift({personel:'Haruto Sato',tur:'evrak',ad:'Diploma',istenme:'%s',son:'',teslim:''});save();render()}" % gun(-1)); bekle(p, s, 1)
    assert [x['kind'] for x in a.defter['isgyon'].values()] == ['iytakip'] and len(a.saglik) == 2  # test satırı geri yazılmaz
    # Düğme o ekranı açar; burada seçilen NACE orada, orada seçilen burada görünür.
    p.evaluate('isgKayit.isyeri(S.birimler.find(b=>b.ad==="Genel Müdürlük").id,"94.99.01","az")'); bekle(p, s, 2)
    bolum(p, 'kaza').get_by_role('button', name='Kaza kaydı ekle').click(); p.wait_for_url('**' + UYUM); p.wait_for_selector('main h1, .sh-ttl')
    p.locator('[aria-label="İSG bölümleri"] [role=tab]').filter(has_text='Ayarlar').click(); p.get_by_role('button', name='Tehlike sınıfı').first.click(); assert '94.99.01' in p.inner_text('main')
    # Sağlık yetkisi yoksa nedeni yazar.
    a.saglik_kapali = 'Sağlık bilgisi için ayrıca sağlık yetkisi gerekli'; p = t.ac(a, s); g = bolum(p, 'saglik'); g.get_by_text(a.saglik_kapali).first.wait_for(); assert 'Ren Kobayashi' not in g.inner_text()


def izinli(t):
    """A-286: bugün izinli sorumlu ve vekili; düğme vekili seçer, seçim engellenmez."""
    a, s = kur(); iz = lambda k, v=None: dict(subject=k, starts=today(), ends=today(), vekil=v)  # noqa: E731
    a.izinli = [iz('kisi-0', 'kisi-1'), iz('kisi-2'), dict(iz('kisi-4', 'kisi-1'), starts=today() + timedelta(days=1), ends=today() + timedelta(days=3))]
    p = t.ac(a, s); ad = p.evaluate("Object.fromEntries(S.personel.map(x=>[x.id,x.ad]))")
    p.evaluate("()=>{S.faaliyet.push({kod:'88.99.08',tanim:'Sosyal hizmet',sinif:'az',asil:true});const d=k=>({tespit:'%s',kaynak:'denetim',aciklama:'Çıkış kapalı',kok:'',faaliyet:'Açılacak',sorumlu:k,termin:'',kapanis:''});S.dof=[d('kisi-0'),{...d('kisi-0'),kapanis:'%s'},d('kisi-4')];save();render()}" % (gun(-1), gun(0))); bekle(p, s, 1)
    for v, form, deger in (('dof', 'dof', 'id'), ('risk', 'risk', 'ad'), ('ekip', 'ekip', 'id')):
        g = bolum(p, v); f = g.locator('form[data-form=%s]' % form); q = f.locator('[name=sorumlu]'); z = f.locator('.iz-serit'); k = lambda i: i if deger == 'id' else ad[i]  # noqa: E731
        assert sorted(q.locator('option', has_text='bugün izinli').evaluate_all('L=>L.map(o=>o.value)')) == sorted([k('kisi-0'), k('kisi-2')]), v
        q.select_option(k('kisi-4')); assert not z.count()
        q.select_option(k('kisi-2')); assert 'Vekil seçilmemiş.' in z.inner_text() and not z.locator('button').count()
        q.select_option(k('kisi-0')); assert z.count() == 1 and z.inner_text().startswith(ad['kisi-0'] + ' bugün izinli. Vekili: ' + ad['kisi-1'] + '.'); cek(p, 'yeni_izinli_' + v)
        z.get_by_role('button', name='Vekiline ver').click(); assert q.input_value() == k('kisi-1') and not z.count()
        q.select_option(k('kisi-0'))
    g = bolum(p, 'dof'); L = g.locator('tbody tr'); assert L.count() == 3 and L.filter(has_text='Bugün izinli · Vekili: ' + ad['kisi-1']).count() == 1 and 'izinli' not in L.filter(has_text='Kapandı').inner_text()
    f = g.locator('form'); f.locator('[name=tespit]').fill(gun(0)); f.locator('[name=aciklama]').fill('X uygunsuzluk'); f.locator('[name=faaliyet]').fill('X giderilecek'); f.locator('[name=sorumlu]').select_option('kisi-0'); f.locator('[type=submit]').click(); bekle(p, s, 2)
    assert [x['subject'] for x in a.defter['isgyon'].values() if x['kind'] == 'iydof' and x['data']['aciklama'] == 'X uygunsuzluk'] == ['kisi-0'] and 'izinli' not in str(a.defter['isgyon'])  # izin bilgisi kayda yazılmaz
    p = t.ac(a, s, w=390, h=844); g = bolum(p, 'risk'); g.locator('[name=sorumlu]').select_option(ad['kisi-0']); assert g.locator('.iz-serit').is_visible() and p.evaluate('document.documentElement.scrollWidth') <= 390


def ret(t):
    """Yazılamayan değişiklik sessiz kalmaz."""
    a, s = kur(); p = t.ac(a, s); ekle = "ad=>{S.ekipman.push({ad,grup:Object.values(EKP_GRUP)[0][0],kod:'',son:'',periyot:12,kontrolor:''});save();render()}"
    p.evaluate(ekle, 'Kompresör'); bekle(p, s, 1); next(iter(a.defter['isgyon'].values()))['version'] = 7  # başka biri değiştirdi
    p.evaluate("()=>{S.ekipman[0].kod='K1';save();render()}"); p.wait_for_selector(UYARI + ':has-text("Son değişiklik kaydedilmedi")'); assert p.evaluate('S.ekipman[0].kod') == '' and p.evaluate('S.ekipman.length') == 1
    p.evaluate("()=>{S.ekipman[0].kod='K2';save()}"); bekle(p, s, 3); yenile(p); assert p.evaluate('S.ekipman[0].kod') == 'K2'
    s.kes = True; p.evaluate(ekle, 'Asansör'); p.wait_for_selector(UYARI + ':has-text("Bağlantı kurulamadı")'); assert p.evaluate('S.ekipman.length') == 2  # yazılan ekranda durur
    s.kes = False; p.locator(UYARI).get_by_role('button', name='Yeniden dene').click(); p.wait_for_selector(UYARI, state='detached'); bekle(p, s, 4); yenile(p); assert p.evaluate('S.ekipman.map(e=>e.ad)') == ['Kompresör', 'Asansör']
    s.y.oku = (lambda f: lambda *x, **k: {**f(*x, **k), 'yaz': False, 'neden': 'Yalnız görüntüleme yetkiniz var.'})(s.y.oku); p = t.ac(a, s); assert 'Yalnız görüntüleme' in p.inner_text(UYARI)
    n = len(s.istek); p.evaluate(ekle, 'Vinç'); p.wait_for_selector(UYARI + ':has-text("kaydedilmedi")'); assert p.evaluate('S.ekipman.length') == 2 and not [x for x in s.istek[n:] if x[0] == 'PUT']


def dar(t):
    a, s = kur(); p = t.ac(a, s, w=390, h=844)
    for v in ('personel', 'kaza', 'kkd', 'egitim', 'yonetim'): bolum(p, v); g = p.evaluate('document.documentElement.scrollWidth'); assert g <= 390, (v, g)
    p.locator('[data-ytab="1"]').click(); cek(p, 'yeni_mobil_yonetim')


if __name__ == '__main__':
    with sync_playwright() as w:
        b = w.chromium.launch(); t = Dizi(b); hepsi = (kayitlar, ortak, izinli, ret, dar)
        for f in [f for f in hepsi if f.__name__ in sys.argv] or hepsi: f(t); assert not t.hata, (f.__name__, t.hata); print(f.__name__, 'tamam')
        b.close()
    print('PASS')
