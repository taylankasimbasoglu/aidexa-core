"""A-33 tarayici testi (sentetik route; gercek HTTP/Keycloak/Postgres yok): guncelleme kutusu (surum eslesmesi sunucuda; kutu, 'Sonra' erteleme, kaydedilmemis form onayi,
yoklama), Yenilikler sayfasi (personel + yonetici, '?' yardimi, Ekle dugmesi, ekmek kirintisi), V10 ve V8 menu ogesi + okunmamis nokta, CSP uyumu."""
import json, sys
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
import portal_v10_fixture as fx

root = Path(__file__).resolve().parents[1]; S = root / 'aidexa_people/static'; P = '/panel/people-v1'; BASE = 'https://portal.test'
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
UPDATE = {'id': '11111111-1111-4111-8111-111111111111', 'appVersion': '2a7075e', 'title': 'Personel yenilikleri', 'publishedAt': '2026-12-13T10:00:00+03:00', 'more': 2,
          'items': [{'kind': 'yeni', 'kindLabel': 'Yeni', 'text': 'Birinci madde'}, {'kind': 'guncellendi', 'kindLabel': 'Güncellendi', 'text': 'İkinci madde'}, {'kind': 'duzeltildi', 'kindLabel': 'Düzeltildi', 'text': 'Üçüncü madde'}]}
NOTES = [{'id': 'n1', 'appVersion': '2a7075e', 'title': 'Okunmamış not', 'publishedAt': '2026-12-13T10:00:00+03:00', 'read': False, 'items': [{'kind': 'yeni', 'kindLabel': 'Yeni', 'text': 'Genel madde', 'module': 'genel', 'moduleTitle': 'Genel'}, {'kind': 'duzeltildi', 'kindLabel': 'Düzeltildi', 'text': 'Modül maddesi', 'module': 'x', 'moduleTitle': 'Giyim Yardımı'}]},
         {'id': 'n0', 'appVersion': '1111111', 'title': 'Eski not', 'publishedAt': '2026-12-01T10:00:00+03:00', 'read': True, 'items': [{'kind': 'yeni', 'kindLabel': 'Yeni', 'text': 'Eski madde', 'module': 'genel', 'moduleTitle': 'Genel'}]}]
ADMIN = {'items': [{'id': 'a1', 'app_version': '2a7075e', 'title': 'Taslak not', 'status': 'draft', 'effective_status': 'draft', 'scheduled_at': None, 'published_at': None, 'version': 1, 'items': [{'id': 'i1', 'kind': 'yeni', 'text': 'Madde bir', 'module': 'genel'}]},
                   {'id': 'a2', 'app_version': 'ab12cd3', 'title': 'Yayında not', 'status': 'published', 'effective_status': 'published', 'scheduled_at': None, 'published_at': '2026-12-10T10:00:00+03:00', 'version': 3, 'items': [{'id': 'i2', 'kind': 'duzeltildi', 'text': 'Madde iki', 'module': 'personel'}]},
                   {'id': 'a3', 'app_version': 'ab12cd4', 'title': 'Zamanlı not', 'status': 'scheduled', 'effective_status': 'scheduled', 'scheduled_at': '2099-01-01T10:00:00+03:00', 'published_at': None, 'version': 2, 'items': [{'id': 'i3', 'kind': 'yeni', 'text': 'Madde üç', 'module': 'genel'}]}],
         'running': '2a7075e', 'kinds': [{'key': 'yeni', 'title': 'Yeni'}, {'key': 'guncellendi', 'title': 'Güncellendi'}, {'key': 'duzeltildi', 'title': 'Düzeltildi'}],
         'modules': [{'key': 'genel', 'title': 'Genel (herkes görür)', 'group': ''}, {'key': 'personel', 'title': 'Personel ve Organizasyon (yalnız yöneticiler)', 'group': ''}, {'key': 'g1', 'title': 'Modül (tüm modül)', 'group': 'Modül'}, {'key': 'app1', 'title': 'Uygulama', 'group': 'Modül'}]}


class Site:
    def __init__(self, update=UPDATE, unread=1): self.update = update; self.unread = unread; self.calls = []; self.reloads = 0
    def handler(self, route):
        req = route.request; path = urlparse(req.url).path; self.calls.append((req.method, path, req.post_data, req.headers.get('x-csrf-token')))
        j = lambda d, st=200: route.fulfill(status=st, content_type='application/json', body=json.dumps(d))
        pages = {'/shell': ('<!doctype html><meta charset=utf-8><body><form id="f"><label>Ad<input id="name" value="Eski"></label><label>Not<textarea id="memo"></textarea></label><label>Tür<select id="kind"><option>A</option><option>B</option></select></label></form><input type="search" id="q"><div id="late"></div></body>', {})}
        if path in pages: return route.fulfill(status=200, content_type='text/html', body=pages[path][0])
        name = path.rsplit('/', 1)[-1]
        if path in (P + '/me/releases-ui', P + '/admin/releases-ui'): return route.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': CSP}, body=(S / 'releases.html').read_text())
        if path.startswith(P) and (S / name).is_file() and ('assets' in path or '/ui/' in path):
            return route.fulfill(status=200, content_type='text/css' if name.endswith('.css') else 'text/javascript', headers={'Content-Security-Policy': CSP}, body=(S / name).read_text())
        if path.endswith('/context'): return j({'csrf': 'csrf-test-token-123456'})
        if path == P + '/me/releases/status': return j({'unread': self.unread, 'running': '2a7075e', 'update': self.update, 'key': 'abcdef012345'})
        if path == P + '/me/releases': return j({'items': NOTES, 'unread': 1, 'running': '2a7075e'})
        if path == P + '/admin/releases': return j(ADMIN)
        if req.method != 'GET': return j({'ok': True})
        return route.fulfill(status=404, body='')


def new_page(b, site, manual=True, init=''):
    ctx = b.new_context(viewport={'width': 1440, 'height': 900}); p = ctx.new_page(); errors = []
    p.on('pageerror', lambda e: errors.append(str(e))); p.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    p.route(BASE + '/**', site.handler)
    p.add_init_script(('window.AIDEXA_UPDATE_NOTICE_MANUAL=true;' if manual else '') + init)
    return p, errors


def shell(b, site, manual=True, init=''):
    p, errors = new_page(b, site, manual, init); p.goto(BASE + '/shell'); p.add_script_tag(url=BASE + P + '/home-assets/update-notice.js')
    p.wait_for_function('!!window.AidexaUpdateNotice'); p.evaluate("()=>{window.AidexaUpdateNotice.reload=()=>{window.__reloads=(window.__reloads||0)+1}}"); return p, errors


def count(site, path): return sum(1 for c in site.calls if c[1] == path)


def test_notice_box(b):
    site = Site(); p, errors = shell(b, site); events = p.evaluate("()=>{window.ev=[];window.addEventListener('aidexa:release-status',e=>ev.push(e.detail.unread));return 1}")
    p.evaluate('()=>AidexaUpdateNotice.check()'); box = p.locator('.un-box'); box.wait_for()
    assert box.get_attribute('role') == 'status' and 'Yeni güncelleme yayınlandı' in box.inner_text(), box.inner_text()
    assert box.locator('li').count() == 3 and '+ 2 madde daha' in box.inner_text()
    assert box.locator('a', has_text='Tümünü gör').get_attribute('href') == P + '/me/releases-ui'
    names = [x.inner_text() for x in box.locator('button').all() if x.is_visible()]; assert names == ['Sonra', 'Şimdi yenile'], names
    pos = box.bounding_box(); assert pos['x'] + pos['width'] > 1440 - 40 and pos['y'] + pos['height'] > 900 - 40, pos  # sag alt
    assert p.evaluate('ev') == [1]; assert p.evaluate('document.querySelectorAll(".un-box").length') == 1
    p.evaluate('()=>AidexaUpdateNotice.check()'); assert p.locator('.un-box').count() == 1  # tekrar yoklama kutuyu cogaltmaz
    # kaydedilmemis form yok: dogrudan bildirimi yanitla ve yenile
    box.get_by_role('button', name='Şimdi yenile').click(); p.wait_for_function('window.__reloads===1')
    posted = [c for c in site.calls if c[1] == P + '/me/releases/read']; assert len(posted) == 1 and json.loads(posted[0][2]) == {'scope': 'notice', 'ids': [UPDATE['id']]} and posted[0][3] == 'csrf-test-token-123456', posted
    assert errors == [], errors; p.context.close()


def test_snooze(b):
    site = Site(); p, errors = shell(b, site); p.evaluate('()=>AidexaUpdateNotice.check()'); p.locator('.un-box').wait_for()
    p.get_by_role('button', name='Sonra').click(); assert p.locator('.un-box').count() == 0
    saved = json.loads(p.evaluate("()=>localStorage.getItem('aidexa-update-snooze-abcdef012345')")); assert saved['id'] == UPDATE['id'] and 3500000 < saved['until'] - p.evaluate('Date.now()') <= 3600000, saved
    p.evaluate('()=>AidexaUpdateNotice.check()'); assert p.locator('.un-box').count() == 0  # 1 saat dolmadi
    p.evaluate("()=>localStorage.setItem('aidexa-update-snooze-abcdef012345',JSON.stringify({id:'11111111-1111-4111-8111-111111111111',until:Date.now()-1000}))")
    p.evaluate('()=>AidexaUpdateNotice.check()'); p.locator('.un-box').wait_for()  # sure doldu -> yeniden gosterilir
    p.evaluate("()=>localStorage.setItem('aidexa-update-snooze-abcdef012345',JSON.stringify({id:'baska-not',until:Date.now()+3000000}))")
    p.evaluate('()=>AidexaUpdateNotice.check()'); p.locator('.un-box').wait_for()  # baska nota ait erteleme bu notu gizlemez
    p.evaluate("()=>localStorage.setItem('aidexa-update-snooze-abcdef012345',JSON.stringify({id:'11111111-1111-4111-8111-111111111111',until:Date.now()+99999999999}))")
    p.evaluate('()=>AidexaUpdateNotice.check()'); p.locator('.un-box').wait_for()  # 1 saatten uzun (bozuk/manipule) kayit gecersiz
    p.evaluate("()=>localStorage.setItem('aidexa-update-snooze-abcdef012345','{bozuk')"); p.evaluate('()=>AidexaUpdateNotice.check()'); p.locator('.un-box').wait_for()
    assert errors == [], errors; p.context.close()


def test_snooze_survives_blocked_storage(b):
    site = Site(); p, errors = shell(b, site, init="Object.defineProperty(window,'localStorage',{get(){throw new DOMException('blocked','SecurityError')}});")
    p.evaluate('()=>AidexaUpdateNotice.check()'); p.locator('.un-box').wait_for(); p.get_by_role('button', name='Sonra').click()
    p.evaluate('()=>AidexaUpdateNotice.check()'); assert p.locator('.un-box').count() == 0  # bellek yedegi
    assert errors == [], errors; p.context.close()


def test_unsaved_form_confirm(b):
    site = Site(); p, errors = shell(b, site); p.evaluate('()=>AidexaUpdateNotice.check()'); p.locator('.un-box').wait_for()
    assert p.evaluate('AidexaUpdateNotice.hasUnsaved()') is False
    p.locator('#name').focus(); p.locator('#name').fill('Degisti'); assert p.evaluate('AidexaUpdateNotice.hasUnsaved()') is True
    p.get_by_role('button', name='Şimdi yenile').click()
    warn = p.locator('.un-warn'); assert warn.is_visible() and 'Kaydedilmemiş değişiklikleriniz var' in warn.inner_text()
    assert (p.evaluate('window.__reloads||0')) == 0 and count(site, P + '/me/releases/read') == 0
    assert [x.inner_text() for x in p.locator('.un-box button').all() if x.is_visible()] == ['Vazgeç', 'Yine de yenile']
    p.get_by_role('button', name='Vazgeç').click(); assert not warn.is_visible() and (p.evaluate('window.__reloads||0')) == 0
    assert [x.inner_text() for x in p.locator('.un-box button').all() if x.is_visible()] == ['Sonra', 'Şimdi yenile']
    p.get_by_role('button', name='Şimdi yenile').click(); p.get_by_role('button', name='Yine de yenile').click(); p.wait_for_function('window.__reloads===1')
    assert count(site, P + '/me/releases/read') == 1
    assert errors == [], errors; p.context.close()


def test_dirty_detection_rules(b):
    site = Site(); p, errors = shell(b, site)
    for sel, act in (('#memo', lambda: p.fill('#memo', 'yazi')), ('#kind', lambda: p.select_option('#kind', 'B'))):
        p.reload(); p.add_script_tag(url=BASE + P + '/home-assets/update-notice.js'); p.wait_for_function('!!window.AidexaUpdateNotice')
        p.focus(sel); assert p.evaluate('AidexaUpdateNotice.hasUnsaved()') is False; act(); assert p.evaluate('AidexaUpdateNotice.hasUnsaved()') is True, sel
    p.fill('#name', 'Eski'); p.focus('#q'); p.fill('#q', 'arama'); p.evaluate("()=>document.getElementById('f').reset()"); assert p.evaluate('AidexaUpdateNotice.hasUnsaved()') is False  # reset: temiz; arama kutusu sayilmaz
    p.focus('#name'); p.fill('#name', 'X'); assert p.evaluate('AidexaUpdateNotice.hasUnsaved()') is True
    p.evaluate("()=>document.getElementById('f').style.display='none'"); assert p.evaluate('AidexaUpdateNotice.hasUnsaved()') is False  # gorunmeyen form sayilmaz
    p.evaluate("()=>{document.getElementById('f').style.display='';AidexaUpdateNotice.registerDirty(()=>true)}"); assert p.evaluate('AidexaUpdateNotice.hasUnsaved()') is True  # sayfa kendi kontrolunu kaydedebilir
    assert errors == [], errors; p.context.close()


def test_polling_and_no_update_cases(b):
    site = Site(); p, errors = new_page(b, site, manual=False); p.clock.install(); p.goto(BASE + '/shell'); p.add_script_tag(url=BASE + P + '/home-assets/update-notice.js')
    p.clock.run_for(1500); p.locator('.un-box').wait_for(); assert count(site, P + '/me/releases/status') == 1
    p.clock.run_for(297000); p.wait_for_timeout(50); assert count(site, P + '/me/releases/status') == 1  # henuz 5 dk dolmadi
    p.clock.run_for(2000); p.wait_for_function('()=>true'); p.wait_for_timeout(100); assert count(site, P + '/me/releases/status') == 2, count(site, P + '/me/releases/status')
    site.update = None; p.clock.run_for(301000); p.wait_for_timeout(100); assert p.locator('.un-box').count() == 0  # bildirim kalkarsa kutu kapanir
    site.update = UPDATE; p.clock.run_for(301000); p.wait_for_timeout(100); assert p.locator('.un-box').count() == 1
    assert errors == [], errors; p.context.close()
    for update in (None,):  # surum uyusmazsa sunucu update=None doner: kutu hic acilmaz
        s2 = Site(update=update); q, e2 = shell(b, s2); q.evaluate('()=>AidexaUpdateNotice.check()'); q.wait_for_timeout(100); assert q.locator('.un-box').count() == 0 and e2 == []; q.context.close()
    s3 = Site(); s3.handler_old = s3.handler
    q, e3 = shell(b, s3); q.route(BASE + P + '/me/releases/status', lambda r: r.fulfill(status=500, body='')); q.evaluate('()=>AidexaUpdateNotice.check()'); q.wait_for_timeout(100); assert q.locator('.un-box').count() == 0; q.context.close()


def test_staff_page(b):
    site = Site(); p, errors = new_page(b, site); p.goto(BASE + P + '/me/releases-ui'); p.wait_for_selector('#notes article')
    cards = p.locator('#notes article'); assert cards.count() == 2
    assert cards.nth(0).locator('h2').inner_text() == 'Okunmamış not' and cards.nth(0).locator('.badge-new').count() == 1 and cards.nth(1).locator('.badge-new').count() == 0
    assert 'Sürüm 2a7075e' in cards.nth(0).inner_text() and cards.nth(0).locator('li .kind').all_inner_texts() == ['Yeni', 'Düzeltildi'] and cards.nth(0).locator('.mod').all_inner_texts() == ['Giyim Yardımı']
    p.wait_for_function('()=>true'); p.wait_for_timeout(100)
    r = [c for c in site.calls if c[1] == P + '/me/releases/read']; assert len(r) == 1 and json.loads(r[0][2]) == {'scope': 'list'} and r[0][3] == 'csrf-test-token-123456'  # liste acilinca okundu
    assert p.locator('#adminView').is_visible() is False and p.locator('#back').is_visible() and p.locator('nav.ui-crumb').count() == 0
    assert errors == [], errors; p.context.close()


def test_admin_page(b):
    site = Site(); p, errors = new_page(b, site); p.goto(BASE + P + '/admin/releases-ui'); p.wait_for_selector('#rows tr')
    assert p.locator('nav.ui-crumb li').all_inner_texts() == ['AIDEXA Core', 'Yönetim', 'Yenilikler'], p.locator('nav.ui-crumb li').all_inner_texts()
    assert p.locator('nav.ui-crumb li a').nth(1).get_attribute('href') == '/admin' and p.locator('a.ui-back').get_attribute('href') == '/admin'
    rows = p.locator('#rows tr'); assert rows.count() == 3
    st = [rows.nth(i).locator('.state').inner_text() for i in range(3)]; assert st[0] == 'Taslak' and st[1] == 'Yayında' and st[2].startswith('Zamanlandı'), st
    acts = [rows.nth(i).locator('button').all_inner_texts() for i in range(3)]
    assert acts[0] == ['Düzenle', 'Şimdi yayınla', 'Sonra yayınla', 'Sil'] and acts[1] == ['Düzenle'] and acts[2] == ['Düzenle', 'Şimdi yayınla', 'Sonra yayınla', 'Zamanlamayı iptal et'], acts
    assert 'Çalışan sürüm: 2a7075e' in p.inner_text('#adminRun')
    # ekle dugme standardi
    assert 'btn-add' in p.locator('#new').get_attribute('class') and 'btn-edit' in rows.nth(0).get_by_role('button', name='Düzenle').get_attribute('class')
    # yeni not + "?" yardimi
    p.locator('#new').click(); ed = p.locator('#editor'); ed.wait_for()
    assert p.get_by_label('Sürüm', exact=True).input_value() == '2a7075e'  # calisan surum onerilir
    for lab in ('Sürüm', 'Başlık', 'Tür', 'Modül', 'Açıklama'): assert p.locator('#editor label', has_text=lab).first.locator('button.fh-btn').count() == 1, lab
    assert 'btn-add' in p.get_by_role('button', name='Madde ekle').get_attribute('class')
    ver=p.get_by_label('Sürüm',exact=True)
    for value,valid in (('v1.2-rc_1',True),('-gecersiz',False),('v 1',False),('v/1',False),('a'*64,True)):
        ver.fill(value);assert ver.evaluate('e=>e.validity.valid')==valid,(value,valid)
    ver.fill('v/1');p.get_by_label('Başlık',exact=True).fill('Geçersiz sürüm');p.locator('#editor [name=text]').first.fill('Test');p.get_by_role('button',name='Kaydet').click();assert not [c for c in site.calls if c[0]=='PUT']
    p.get_by_role('button',name='Çalışan sürümü kullan').click();assert ver.input_value()=='2a7075e' and ver.evaluate('e=>e.validity.valid')
    add=p.get_by_role('button',name='Madde ekle');p.evaluate("()=>{const b=[...document.querySelectorAll('#editor button')].find(e=>e.textContent.trim()==='Madde ekle');for(let i=0;i<41;i++)b.click()}")
    assert p.locator('#editor [data-row]').count()==40 and add.is_disabled() and '40 / 40 madde' in ed.inner_text()
    p.locator('#editor [data-row]').last.get_by_role('button',name='Kaldır').click();assert p.locator('#editor [data-row]').count()==39 and add.is_enabled()
    p.evaluate("()=>{while(document.querySelectorAll('#editor [data-row]').length>1)document.querySelector('#editor [data-row]:last-child button:last-child').click()}")
    assert p.locator('#editor [data-row]').count()==1
    p.get_by_label('Başlık', exact=True).fill('Yeni yenilik'); p.locator('#editor [name=text]').first.fill('İlk madde'); p.get_by_role('button', name='Madde ekle').click(); assert p.locator('#editor [data-row]').count() == 2
    row2 = p.locator('#editor [data-row]').nth(1); row2.locator('[name=kind]').select_option('duzeltildi'); row2.locator('[name=module]').select_option('app1'); row2.locator('[name=text]').fill('İkinci madde')
    p.get_by_role('button', name='Kaydet').click(); p.wait_for_function('()=>true'); p.wait_for_timeout(150)
    w = [c for c in site.calls if c[0] == 'PUT']; assert len(w) == 1 and w[0][1].startswith(P + '/admin/releases/') and w[0][3] == 'csrf-test-token-123456'
    body = json.loads(w[0][2]); assert body['appVersion'] == '2a7075e' and body['title'] == 'Yeni yenilik' and body['version'] is None and body['items'] == [{'kind': 'yeni', 'module': 'genel', 'text': 'İlk madde'}, {'kind': 'duzeltildi', 'module': 'app1', 'text': 'İkinci madde'}], body
    # duzenleme: surum kilidi
    rows.nth(0).get_by_role('button', name='Düzenle').click(); p.get_by_label('Başlık', exact=True).fill('Taslak not 2'); p.get_by_role('button', name='Kaydet').click(); p.wait_for_timeout(150)
    assert json.loads([c for c in site.calls if c[0] == 'PUT'][1][2])['version'] == 1
    # simdi yayinla: onay paneli, yalniz duyurur
    rows.nth(0).get_by_role('button', name='Şimdi yayınla').click(); pn = p.locator('#panel'); assert 'yalnız duyurur' in pn.inner_text() and not [c for c in site.calls if c[1].endswith('/publish')]
    pn.get_by_role('button', name='Yayınla', exact=True).click(); p.wait_for_timeout(150)
    pub = [c for c in site.calls if c[1].endswith('/publish')]; assert len(pub) == 1 and json.loads(pub[0][2]) == {'mode': 'now', 'version': 1} and pub[0][1] == P + '/admin/releases/a1/publish'
    # sonra yayinla: tarih-saat secici
    rows.nth(0).get_by_role('button', name='Sonra yayınla').click(); assert p.get_by_label('Yayın zamanı',exact=True).evaluate('e=>{const delta=new Date(e.min).getTime()-Date.now();return delta>-1000&&delta<=60000}')
    p.get_by_label('Yayın zamanı', exact=True).fill('2020-01-01T10:00'); p.get_by_role('button', name='Zamanla', exact=True).click()
    assert 'gelecekte olmalı' in p.inner_text('#notice') and len([c for c in site.calls if c[1].endswith('/publish')]) == 1  # gecmis zaman gonderilmez
    p.get_by_label('Yayın zamanı', exact=True).fill('2099-05-06T09:30'); assert p.locator('#panel button.fh-btn').count() == 1; p.get_by_role('button', name='Zamanla', exact=True).click(); p.wait_for_timeout(150)
    sch = json.loads([c for c in site.calls if c[1].endswith('/publish')][1][2]); assert sch['mode'] == 'schedule' and sch['version'] == 1 and sch['at'].startswith('2099-05-06T') and sch['at'].endswith('Z'), sch
    # zamanlamayi iptal, sil
    rows.nth(2).get_by_role('button', name='Zamanlamayı iptal et').click(); p.wait_for_timeout(150); assert json.loads([c for c in site.calls if c[1].endswith('/publish')][2][2]) == {'mode': 'draft', 'version': 2}
    rows.nth(0).get_by_role('button', name='Sil').click(); p.locator('#panel').get_by_role('button', name='Sil').click(); p.wait_for_timeout(150)
    d = [c for c in site.calls if c[0] == 'DELETE']; assert len(d) == 1 and d[0][1] == P + '/admin/releases/a1' and json.loads(d[0][2]) == {'version': 1}
    assert errors == [], errors; p.context.close()


def test_v10_menu_and_dot(b):
    grants = fx.default_grants(); site = Site(unread=3)
    def serve(path):
        return lambda route: route.fulfill(status=200, content_type='text/css' if path.endswith('.css') else 'text/javascript', body=(S / path.rsplit('/', 1)[-1]).read_text())
    status = lambda route: route.fulfill(status=200, content_type='application/json', body=json.dumps({'unread': 3, 'running': '2a7075e', 'update': UPDATE, 'key': 'abcdef012345'}))
    for kw, admin_item in ((dict(admin=True), True), (dict(admin=False, is_admin=False), False), (dict(admin=False, is_admin=True, personal=False), False)):
        p = b.new_page(viewport={'width': 1600, 'height': 1000}); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))
        extra = {P + '/home-assets/update-notice.js': serve('update-notice.js'), P + '/home-assets/update-notice.css': serve('update-notice.css'), P + '/me/releases/status': status}
        p.route(fx.BASE + '/**', fx.make_handler(fx.make_context(grants, **kw), [], None, extra)); p.goto(fx.BASE + '/panel'); p.wait_for_selector('#nav .navbutton')
        personal = kw.get('personal', True)
        top = p.locator('#nav #navReleases'); assert top.count() == (1 if personal else 0), kw
        if personal:
            assert top.get_attribute('data-go') == P + '/me/releases-ui' and 'Yenilikler' in top.inner_text()
            idx = p.eval_on_selector_all('#nav > *', 'bs=>bs.map(b=>b.textContent.trim())'); assert idx.index('Yenilikler') == idx.index('Bildirimler') + 1, idx
            p.wait_for_selector('#navReleasesDot:not([hidden])', timeout=5000); assert p.locator('.un-box').count() == 1  # nokta ve bildirim kutusu
            p.get_by_role('button', name='Sonra').click()
            p.click('#toggle'); assert p.locator('#navReleasesDot').is_visible()  # daraltilmis menude de nokta gorunur
            p.click('#toggle')
        adm = p.locator('#navBottom [data-go$="/admin/releases-ui"]'); assert adm.count() == (1 if admin_item else 0), kw
        if admin_item: assert adm.get_attribute('data-go') == P + '/admin/releases-ui' and p.locator('#navBottom .navlabel').inner_text() == 'YÖNETİM'
        assert errors == [], (kw, errors); p.close()


def test_v8_menu_and_dot(b):
    site = Site(unread=2); p, errors = new_page(b, site)
    html = (S / 'live-home.html').read_text(); js = (S / 'live-home.js').read_text()
    assert 'update-notice.js' in html and 'navReleasesDot' in html
    items = p.evaluate("h=>{const d=new DOMParser().parseFromString(h,'text/html');return [...d.querySelectorAll('#mainNav nav .navItem')].map(b=>[b.getAttribute('aria-label'),b.dataset.open||b.dataset.page])}", html)
    assert items == [['Benim Sayfam', 'personal'], ['Çalışma Sayfam', 'work'], ['Bildirimler', 'notifications'], ['Yenilikler', 'releases']], items
    assert "location.assign('/panel/people-v1/me/releases-ui')" in js and "aidexa:release-status" in js
    p.goto(BASE + '/shell'); p.set_content(html)
    p.evaluate("()=>{window.dispatchEvent(new CustomEvent('aidexa:release-status',{detail:{unread:0}}))}")
    p.add_script_tag(content="window.addEventListener('aidexa:release-status',ev=>{const d=document.getElementById('navReleasesDot');if(d)d.hidden=!(Number(ev.detail?.unread)>0)});")
    p.evaluate("()=>window.dispatchEvent(new CustomEvent('aidexa:release-status',{detail:{unread:2}}))"); assert p.locator('#navReleasesDot').is_visible()
    p.evaluate("()=>window.dispatchEvent(new CustomEvent('aidexa:release-status',{detail:{unread:0}}))"); assert not p.locator('#navReleasesDot').is_visible()
    p.context.close()


def test_csp_compat():
    """Betikler satir ici betik/stil ve eval kullanmaz; V10 ve V8 CSP'leri script-src 'self'."""
    for f in ('update-notice.js', 'releases.js'):
        t = (S / f).read_text(); assert 'eval(' not in t and 'new Function' not in t and 'innerHTML' not in t and '.style.cssText' not in t and "setAttribute('style'" not in t, f
    assert 'style=' not in (S / 'releases.html').read_text() and '<script>' not in (S / 'releases.html').read_text() and 'onclick=' not in (S / 'releases.html').read_text()


def main():
    test_csp_compat()
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for t in (test_notice_box, test_snooze, test_snooze_survives_blocked_storage, test_unsaved_form_confirm, test_dirty_detection_rules, test_polling_and_no_update_cases, test_staff_page, test_admin_page, test_v10_menu_and_dot, test_v8_menu_and_dot):
            t(b); print('ok', t.__name__)
        b.close()
    print('releases-browser OK')


if __name__ == '__main__': main()
