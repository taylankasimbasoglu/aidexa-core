"""EXA-97 Paket 1 tarayici kabulu: bes ekran, filtre, form govdeleri, CSP ve telefon gorunumu (sentetik veri, taklit sunucu)."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
S = Path(__file__).resolve().parents[1] / 'aidexa_people/static'; O = 'https://portal.test'; A = '/panel/people-v1'
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
def u(i, n, t, parent=None, city=None): return dict(id=i, code=i, name=n, parent_id=parent, active=True, version=1, unit_type={'id': t, 'name': t, 'active': True}, city_code=city)
UNITS = [u('gm', 'Genel Müdürlük', 'Genel Müdürlük', city='istanbul'), u('d1', 'Destek Direktörlüğü', 'Direktörlük', 'gm'), u('m1', 'Lojistik Müdürlüğü', 'Müdürlük', 'd1'), u('a1', 'Depo Birimi', 'Birim', 'm1'), u('s1', 'Ankara Şubesi', 'Şube', 'gm', 'ankara')]
def p(s, f, l, unit, t, **k): return {**dict(subject=s, registry_no='P003400' + s[-1], first_name=f, last_name=l, title=t, titles=[{'id': 't-' + t, 'name': t}], unit_id=unit, start_date='2020-01-15', account_type='staff', active=True, version=3, hazard_class=None, vehicle_use=None, unit_hazard_class='az_tehlikeli', gender=None, probation_end=None, leave_date=None, photo=None, manager=None), **k}
PEOPLE = [p('u1', 'Deneme', 'Bir', 'a1', 'Uzman', gender='kadin', manager='u2'), p('u2', 'Deneme', 'İki', 'm1', 'Müdür', gender='erkek'), p('u3', 'Deneme', 'Üç', 's1', 'Uzman', active=False)]
CARD = dict(subject='u1', version=3, unitId='a1', titles=[{'id': 't-Uzman', 'name': 'Uzman'}], detail=None, photo=None, movements=[], experience=[], leave=None, duties=[], manager='u2', managerSource='birim', functionalManager=None, manual=None, managerLine=['u2'], team=[])
DUTY = dict(code='ik', name='İK', description='', core=False, scope='kurum', can_view=True, can_edit=True, can_approve=True, can_close=True, can_delete=True, delegable=True, health=False, active=True, version=1, people=0)
VEHICLE = dict(uses=True, version=None, status='pasif', autoStatus='pasif', invalid=['ehliyet', 'src', 'psikoteknik'], required=dict(license=True, src=True, psycho=True), license=None, src=[], psycho=None, manual=None)
GET = {'/admin/context': {'subject': 'x', 'csrf': 'c' * 32}, '/admin/hr/people': {'items': PEOPLE}, '/admin/units': {'items': UNITS}, '/admin/titles': {'groups': [], 'items': [{'id': 't-Uzman', 'name': 'Uzman', 'active': True, 'group_id': 'g'}, {'id': 't-Müdür', 'name': 'Müdür', 'active': True, 'group_id': 'g'}]},
       '/admin/hr/summary': {'today': '2026-12-22', 'onLeave': [], 'pending': [], 'averageAge': None, 'ageKnown': 0}, '/admin/hr/people/u1': CARD, '/admin/hr/people/u1/vehicle': VEHICLE, '/admin/duties': {'duties': [DUTY], 'assignments': []},
       '/admin/people': {'items': PEOPLE}, '/admin/unit-types': {'items': []},
       '/admin/directory-users': {'items': [{'id': 'yeni', 'username': 'yeni.kisi', 'firstName': 'Yeni', 'lastName': 'Kişi', 'linked': False}]}, '/admin/registry-no/suggest': {'suggestion': 'P0034009', 'warning': None}}


NOHELP = "[...document.querySelectorAll('main label,dialog label')].filter(l=>!l.hidden&&l.querySelectorAll('input:not([type=hidden]),select,textarea').length===1&&!l.querySelector('.fh-btn')).map(l=>l.textContent.trim())"
def helped(pg):
    pg.wait_for_timeout(200); miss = pg.evaluate(NOHELP); assert not miss, miss
    assert pg.locator('button.fh-btn').count()


def open_page(b, errors, writes, empty=False, size=(1440, 900)):
    pg = b.new_page(viewport={'width': size[0], 'height': size[1]}); pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    def handle(route):
        r = route.request; path = r.url[len(O):].split('?')[0].split('#')[0]
        if path == '/personel' and 'ekran=izin' in r.url: return route.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': CSP}, body=(S / 'management.html').read_text(encoding='utf-8'))
        if path.endswith('/suggest'): return route.fulfill(status=200, content_type='application/json', body=json.dumps({'suggestion': None, 'warning': 'Yer kodu yok; elle girin.'} if 'unit_id=m1' in r.url else {'suggestion': 'P3406001' if 'unit_id=s1' in r.url else 'P0034009', 'warning': None}))
        if path == '/personel': return route.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': CSP}, body=(S / 'personel.html').read_text(encoding='utf-8'))
        if path.startswith(A + '/ui/'): f = S / path.rsplit('/', 1)[1]; return route.fulfill(status=200, content_type='text/css' if f.suffix == '.css' else 'text/javascript', body=f.read_text(encoding='utf-8'))
        if r.method != 'GET': writes.append((r.method, path[len(A):], r.post_data_json, r.headers.get('x-csrf-token'))); return route.fulfill(status=200, content_type='application/json', body='{}')
        data = GET.get(path[len(A):]); data = {'items': []} if empty and path.endswith('/hr/people') else {'duties': [], 'assignments': []} if empty and path.endswith('/admin/duties') else data
        return route.fulfill(status=200 if data is not None else 404, content_type='application/json', body=json.dumps(data if data is not None else {}))
    pg.route(O + '/**', handle); pg.goto(O + '/personel'); pg.get_by_role('heading', name='Personel paneli').wait_for(); return pg


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); errors, writes = [], []
        pg = open_page(b, errors, writes); assert pg.locator('.kpi').first.inner_text().split('\n')[1] == '2'
        menu = pg.locator('#menu'); menu.get_by_role('link', name='Personel Listesi').click(); pg.locator('.row').first.wait_for(); assert pg.locator('.row').count() == 2
        helped(pg); assert menu.locator('[aria-current=page]').inner_text() == 'Personel Listesi'
        pg.locator('select[name=unit]').select_option(label='Lojistik Müdürlüğü (2)'); assert pg.locator('.row').count() == 2
        pg.locator('select[name=title]').select_option(label='Uzman (1)'); assert pg.locator('.row').count() == 1 and 'Deneme Bir' in pg.locator('.row').inner_text()
        pg.get_by_role('button', name='Filtreleri temizle').click(); pg.get_by_role('button', name='Ayrılan (1)').click(); assert 'Deneme Üç' in pg.locator('.row').inner_text()
        pg.get_by_role('button', name='Aktif (2)').click(); pg.locator('.row', has_text='Deneme Bir').click(); pg.locator('main').get_by_role('link', name='Çalışan Karnesi').click()
        pg.get_by_role('heading', name='Kurum Kariyer Hareketi').wait_for(); assert 'Birim ağacından hesaplanır.' in pg.inner_text('main')
        # Sayfa acildiktan sonra baskasi birimi ve unvani degistirdi; pasif unvan katalogda yok. Form guncel kaydi gosterir, pasif unvani silmez.
        CARD.update(version=4, unitId='m1', titles=[{'id': 't-Uzman', 'name': 'Uzman'}, {'id': 't-eski', 'name': 'Eski Unvan'}])
        pg.get_by_role('button', name='Yeni hareket').click(); d = pg.locator('dialog'); d.wait_for(); helped(pg); assert d.locator('select[name=unit]').input_value() == 'm1'; d.locator('select[name=kind]').select_option('nakil'); d.locator('select[name=unit]').evaluate("e=>{e.value='s1';e.dispatchEvent(new Event('change',{bubbles:true}))}"); d.locator('input[name=reason]').fill('Görev değişikliği'); d.get_by_role('button', name='Kaydet').click(); d.wait_for(state='hidden')
        m, path, body, csrf = writes[-1]; assert m == 'PUT' and path.startswith('/admin/hr/people/u1/movements/') and csrf == 'c' * 32 and body['unitId'] == 's1' and set(body['titleIds']) == {'t-Uzman', 't-eski'} and body['version'] == 4, writes[-1]
        pg.locator('main').get_by_role('link', name='Personel Kartı').click(); pg.get_by_role('heading', name='1. Kimlik').wait_for(); pg.get_by_role('button', name='Ayrıntıları düzenle').click(); d.wait_for(); helped(pg); d.locator('select[name=gender]').select_option('kadin'); d.get_by_role('button', name='Kaydet').click(); d.wait_for(state='hidden')
        assert writes[-1][1] == '/admin/hr/people/u1/detail' and writes[-1][2]['version'] is None and writes[-1][2]['detail']['gender'] == 'kadin' and writes[-1][2]['detail']['mobile'] is None
        # EXA-112: araç yetkisi; eksik satır ve gerekçesiz elle değişiklik gönderilmez.
        assert 'eksik veya süresi dolmuş: ehliyet, SRC, psikoteknik' in pg.inner_text('main'); n = len(writes)
        pg.get_by_role('button', name='Araç yetkisini düzenle').click(); d.wait_for(); helped(pg); g = d.locator('fieldset').first; save = d.get_by_role('button', name='Kaydet')
        d.locator('input[name=licenseUntil]').fill('2030-01-01'); g.get_by_role('button', name='Satır ekle').click(); save.click(); d.get_by_text('her satırda sınıf').wait_for()
        g.locator('select').select_option('B'); g.locator('input[type=date]').fill('2015-05-01'); d.locator('select[name=manual]').select_option('aktif'); save.click(); d.get_by_text('gerekçe yazın').wait_for(); assert len(writes) == n
        d.locator('input[name=reason]').fill('Deneme'); d.locator('input[name=needSrc]').uncheck(); save.click(); d.wait_for(state='hidden')
        assert writes[-1][:3] == ('PUT', '/admin/hr/people/u1/vehicle', dict(version=None, license=dict(until='2030-01-01', classes=[{'class': 'B', 'issued': '2015-05-01'}]), src=[], psycho=None, required=dict(license=True, src=False, psycho=True), manual=dict(status='aktif', reason='Deneme'))), writes[-1]
        menu.get_by_role('link', name='Sistem Ayarları').click(); pg.get_by_role('heading', name='Yetki tanımları').wait_for(); assert 'atama tek başına ekran erişimi vermez' in pg.inner_text('main')
        pg.get_by_role('button', name='Yeni yetki tanımı').click(); d.wait_for(); helped(pg); d.get_by_role('button', name='Vazgeç').click(); pg.get_by_role('button', name='Kişiye yetki ata').click(); d.wait_for(); helped(pg); d.locator('select[name=subject]').evaluate("e=>{e.value='u1';e.dispatchEvent(new Event('change',{bubbles:true}))}"); d.locator('select[name=duty]').select_option('ik'); d.locator('input[name=reason]').fill('Görev'); d.get_by_role('button', name='Ata', exact=True).click(); d.wait_for(state='hidden')
        assert writes[-1][2]['dutyCode'] == 'ik' and writes[-1][2]['unitId'] is None; assert pg.get_by_role('button', name='Denetim Kaydı').count() == 0
        menu.get_by_role('link', name='Panel', exact=True).click(); pg.get_by_role('button', name='Yeni personel').click(); d.locator('select[name=subject]').select_option('yeni'); assert d.locator('input[name=first]').input_value() == 'Yeni'; helped(pg)
        unit = lambda v: d.locator('select[name=unit]').evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}))}", v); reg = d.locator('input[name=registry]')
        for v, want in (('a1', 'P0034009'), ('s1', 'P3406001'), ('m1', '')): unit(v); pg.wait_for_timeout(200); assert reg.input_value() == want, (v, reg.input_value())
        assert 'Yer kodu yok' in d.inner_text(); reg.fill('P0034555'); unit('s1'); pg.wait_for_timeout(200); assert reg.input_value() == 'P0034555'; d.get_by_role('button', name='Kaydet').click(); d.wait_for(state='hidden')
        assert writes[-1][1] == '/admin/people/yeni' and writes[-1][2]['version'] is None and writes[-1][2]['type'] == 'staff'; pg.close()
        pg = open_page(b, errors, writes); pg.goto(O + '/personel#karne=u1'); d = pg.locator('dialog')
        for name in ('Doğrudan amir ata', 'Deneyim ekle', 'Fotoğraf yükle / değiştir'): pg.get_by_role('button', name=name).click(); d.wait_for(); helped(pg); d.get_by_role('button', name='Vazgeç').click(); d.wait_for(state='hidden')
        pg.locator('#menu').get_by_role('link', name='İzin, aile ve belge kayıtları').click(); pg.get_by_role('heading', name='İzin, aile ve belge kayıtları').wait_for(); pg.get_by_role('link', name='Personel ekranlarına dön').click(); pg.get_by_role('heading', name='Personel paneli').wait_for(); pg.close()
        pg = open_page(b, errors, writes, empty=True); pg.goto(O + '/personel#liste'); pg.get_by_text('Henüz personel kaydı yok. "Yeni personel" ile ilk kartı açın.').wait_for()
        pg.goto(O + '/personel#ayarlar'); pg.get_by_text('Henüz yetki tanımı yok. "Yeni yetki tanımı" ile ekleyin.').wait_for(); pg.close()
        pg = open_page(b, errors, writes, size=(390, 844))
        for h in ('panel', 'liste', 'karne=u1', 'kart=u1', 'ayarlar'):
            pg.evaluate('h=>{location.hash=h}', h); pg.wait_for_timeout(300); assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), h
        assert not errors, errors; b.close()
    print('PASS: Personel Paket 1 ekranları, formlar, CSP, boş durum ve telefon görünümü')


main()
