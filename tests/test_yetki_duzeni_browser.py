"""A-263 / A-264 / A-265: Admin › Roller ve yetkiler. Ekranlar ve öneriler gerçek modülden, kişiler sentetik."""
import json, os, sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aidexa_people import yetki_oneri as oneri
from aidexa_people.yetki import birlestir, ekran_listesi

root = Path(__file__).resolve().parents[1]; portal = root / 'portal'; static = root / 'aidexa_people/static'; P = '/panel/people-v1/admin/'
EK = ekran_listesi(json.loads((portal / 'catalog.json').read_text(encoding='utf-8'))); KEY = [e['key'] for e in EK]
CTX = {'csrf': 'csrf-test-token-0123456789abcdef', 'links': [], 'name': 'Yönetici', 'users': [{'id': i, 'username': n, 'firstName': '', 'lastName': '', 'email': '', 'enabled': True} for i, n in (('s-temsilci', 'haruto'), ('s-mudur', 'yuki'), ('s-dis', 'Disaridan'), ('s-yon', 'yonetici'))], 'apps': [], 'roles': [], 'mfa': {'stepup_enabled': True, 'roles': {}}}
BUGUN = [{'id': 's-temsilci', 'roles': ['portal-access', 'access-fleet-management']}, {'id': 's-mudur', 'roles': ['portal-access', 'access-human-resources', 'access-fleet-management']}, {'id': 's-dis', 'roles': ['portal-access']}, {'id': 's-yon', 'roles': ['portal-access', 'portal-admin']}]


def rol(kod, r, **k): return {'code': kod, 'active': True, 'version': 1, 'titles': 0, 'people': 0, 'locked': False, **r, 'screens': oneri.ekranlar(r, set(KEY)), **k}


class Sahte:
    def __init__(self):
        self.yazma = []; self.hata = None; self.ek = []; self.durum = 'hazirlik'; self.vek = {'given': [], 'version': None}
        self.roller = [{'code': 'ik', 'name': 'İnsan Kaynakları', 'description': '', 'scope': 'kurum', 'active': True, 'all': False, 'tour': False, 'version': 1, 'titles': 0, 'people': 1, 'screens': {}, 'sensitive': [], 'locked': True}]
        self.unvan = [{'id': '00000000-0000-4000-8000-%012d' % i, 'name': n, 'group': 'Yönetici', 'role': None, 'people': 1, 'suggested': oneri.unvan_rolu(n)} for i, n in enumerate(('İç Denetçi', 'Muhasebe Uzmanı', 'Müdür', 'Temsilci'))]
        self.kisi = [{'subject': 's-temsilci', 'name': 'Haruto Tanaka', 'title': 'Temsilci', 'unit': 'Ankara Temsilciliği'}, {'subject': 's-mudur', 'name': 'Yuki Mori', 'title': 'Müdür', 'unit': None}]

    def liste(self):
        kod = {r['code'] for r in self.roller}
        for r in self.roller: r['titles'] = sum(t['role'] == r['code'] for t in self.unvan)
        return {'state': self.durum, 'stateVersion': 1, 'today': '2026-12-27', 'screens': EK, 'roles': sorted(self.roller, key=lambda r: r['name']), 'suggestedRoles': [rol(k, r) for k, r in oneri.ROLLER.items() if k not in kod],
                'titles': self.unvan, 'people': self.kisi, 'units': [{'id': 'u1', 'name': 'Ankara Temsilciliği'}], 'assignments': self.ek}

    def cevap(self, yontem, yol, g):
        if yontem == 'GET' and yol == P + 'yetki': return 200, self.liste()
        if yontem == 'GET' and yol == P + 'yetki/karsilastir':
            R = {r['code']: r for r in self.roller}; out = []
            for p in self.kisi:
                u = next(t for t in self.unvan if t['name'] == p['title']); K = [({'role': R[u['role']]['name']}, R[u['role']])] if u['role'] else []; e, h = birlestir(K, KEY)
                out.append({**p, 'roles': [k['role'] for k, _ in K], 'screens': {a: x['level'] for a, x in e.items()}, 'sensitive': sorted(h), 'readOnly': False})
            return 200, {'state': self.durum, 'stateVersion': 1, 'people': out}
        V = {'source': 'leave', 'id': 'v1', 'principal': 's-temsilci', 'deputy': 's-mudur', 'reason': 'leave', 'starts': '2026-12-20', 'ends': '2027-01-05', 'principal_name': 'Haruto Tanaka', 'principal_title': 'Temsilci', 'deputy_name': 'Yuki Mori', 'deputy_title': 'Müdür'}
        T = [e for e in EK if e['key'] in ('ik/izin-takvimi', 'ik/personel-listesi', 'ik/giris-cikis') or e['key'].startswith('app/fleet-management/')]
        O = [{'key': e['key'], 'name': e['name'], 'module': e['module'], 'level': 3 if e['key'] == 'ik/izin-takvimi' else 1, 'from': [{'kind': 'unvan', 'name': 'Temsilci', 'role': 'Temsilci'}], 'given': e['key'] in self.vek['given']} for e in T] + [{'key': 'hassas/ucret', 'name': 'ucret', 'module': '', 'level': 1, 'from': [{'kind': 'unvan', 'name': 'Temsilci', 'role': 'Temsilci'}], 'given': 'hassas/ucret' in self.vek['given']}, {'key': 'gorev/ik', 'name': 'İnsan Kaynakları', 'module': 'Görev yetkisi', 'level': 2, 'from': [{'kind': 'ek', 'name': '', 'role': 'İnsan Kaynakları'}], 'given': 'gorev/ik' in self.vek['given']}]
        if yontem == 'GET' and yol == P + 'yetki/vekalet': return 200, {'today': '2026-12-27', 'items': [{**V, 'decided': self.vek['version'] is not None, 'given': len(self.vek['given']), 'total': len(O)}]}
        if yontem == 'GET' and yol == P + 'yetki/vekalet/leave/v1': return 200, {**V, 'lockedDuties': [], 'decided': self.vek['version'] is not None, 'version': self.vek['version'], 'items': O}
        if yontem == 'GET':
            s = yol.rsplit('/', 1)[-1]; R = {r['code']: r for r in self.roller}; u = next(t for t in self.unvan if t['name'] == next(p for p in self.kisi if p['subject'] == s)['title'])
            K = ([({'kind': 'unvan', 'name': u['name']}, R[u['role']])] if u['role'] else []) + [({'kind': 'ek', 'name': '', 'ends': a['ends']}, R[a['role']]) for a in self.ek if a['subject'] == s]
            ekran, hassas = birlestir([({**k, 'role': r['name']}, r) for k, r in K], KEY)
            return 200, {'subject': s, 'roles': [{**k, 'role': r['name'], 'code': r['code'], 'scope': r['scope']} for k, r in K], 'screens': ekran, 'sensitive': hassas, 'titlesWithoutRole': [] if u['role'] else [u['name']]}
        self.yazma.append((yontem, yol, g))
        if self.hata: h, self.hata = self.hata, None; return h
        if '/yetki/vekalet/' in yol: self.vek = {'given': g['items'], 'version': (g['version'] or 0) + 1}; return 200, {}
        if yol == P + 'yetki/oneri':
            v = self.liste()['suggestedRoles']; self.roller += v; n = 0
            for t in self.unvan:
                if t['id'] in g['titleIds'] and not t['role'] and t['suggested']: t['role'] = t['suggested']; n += 1
            return 200, {'roles': len(v), 'titles': n}
        if yol == P + 'yetki/durum': self.durum = g['state']; return 200, {'state': g['state'], 'stateVersion': 2}
        if yol == P + 'yetki/unvanlar':
            for x in g['items']: next(t for t in self.unvan if t['id'] == x['titleId'])['role'] = x['role']
            return 200, {'changed': len(g['items'])}
        if '/yetki/rol/' in yol:
            k = yol.rsplit('/', 1)[-1]; self.roller = [r for r in self.roller if r['code'] != k] + [{**g, 'code': k, 'version': (g['version'] or 0) + 1, 'titles': 0, 'people': 0, 'locked': False}]; return 200, {}
        if yontem == 'PUT': p = next(x for x in self.kisi if x['subject'] == g['subject']); self.ek.append({'id': yol.rsplit('/', 1)[-1], 'subject': g['subject'], 'role': g['dutyCode'], 'starts': g['starts'], 'ends': g['ends'], 'reason': g['reason'], 'version': 1, 'unit': None, 'name': p['name'], 'title': p['title']}); return 200, {}
        self.ek = [a for a in self.ek if a['id'] != yol.rsplit('/', 1)[-1]]; return 200, {}


def main():
    cek = os.environ.get('YETKI_CEKIM')
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); hatalar = []; a = Sahte()
        D = {'/admin': (portal / 'admin.html', 'text/html'), '/portal-v127/ui.css': (portal / 'ui.css', 'text/css'), **{'/portal-admin-v128/' + n: (portal / n, t) for n, t in (('admin.js', 'text/javascript'), ('yetki.js', 'text/javascript'), ('admin.css', 'text/css'))},
             **{'/portal-admin-v128/' + n: (static / n, 'text/css' if n.endswith('css') else 'text/javascript') for n in ('ui-kit.css', 'ui-kit.js', 'field-help-texts.js', 'searchable-select.js', 'aidx-icons.js')}}

        def yanit(r):
            u = urlparse(r.request.url).path
            if u in D: return r.fulfill(status=200, content_type=D[u][1], headers={'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'"}, body=D[u][0].read_text(encoding='utf-8'))
            if u.endswith('/api/context'): return r.fulfill(status=200, content_type='application/json', body=json.dumps(CTX))
            if u.endswith('/api/access'):
                ilk = r.request.url.endswith('start=0'); return r.fulfill(status=200, content_type='application/json', body=json.dumps({'items': BUGUN[:2] if ilk else BUGUN[2:], 'next': 25 if ilk else None}))
            if u.startswith(P):
                if r.request.method != 'GET': assert r.request.headers.get('x-csrf-token') == CTX['csrf']
                k, g = a.cevap(r.request.method, u, r.request.post_data_json if r.request.method != 'GET' else None); return r.fulfill(status=k, content_type='application/json', body=json.dumps(g, default=str))
            if marka_fixture.sun(r): return
            r.fulfill(status=404, body='')
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=2 if cek else 1); p = ctx.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: hatalar.append(str(e))); p.route('https://portal.test/**', yanit)
        resim = lambda ad: cek and p.screenshot(path='%s/%s.png' % (cek, ad))
        p.goto('https://portal.test/admin'); p.get_by_role('button', name='Roller ve yetkiler').click(); p.get_by_text('Hazırlık aşaması').wait_for()
        sekme = lambda ad: p.get_by_role('tab', name=ad, exact=True).click()
        G = p.locator('.yet-govde'); dlg = p.locator('#admDialog')
        # 1) Öneriler: pencere açılınca hiçbir şey yazılmaz; işareti kaldırılan unvana rol verilmez
        p.get_by_role('button', name='Önerileri incele').click(); dlg.get_by_text('Öneri yapılmayan 1 unvan: Müdür').wait_for(); assert a.yazma == []; resim('oneriler')
        dlg.get_by_label('Muhasebe Uzmanı', exact=True).uncheck(); dlg.get_by_role('button', name='Önerileri uygula').click(); p.get_by_text('rol hazırlandı, 2 unvana rol verildi.').wait_for()
        assert {t['name']: t['role'] for t in a.unvan} == {'İç Denetçi': 'denetci', 'Muhasebe Uzmanı': None, 'Müdür': None, 'Temsilci': 'temsilci'}
        t = G.locator('tr', has_text='Denetçi').first.inner_text(); assert 'Bütün ekranlar, salt okunur' in t and 'Kapalı' in t, t
        t = G.locator('tr', has=p.get_by_text('Temsilci', exact=True)).inner_text(); assert 'Kendi birimi ve altı' in t and 'Ücret' in t, t
        assert G.locator('tr', has_text='İnsan Kaynakları hassas bilgi görevi').get_by_role('button').count() == 0; resim('roller')
        # 2) Yeni rol: ekran ekran düzey, hassas bilgi, kapsam; hata pencerede kalır, yazılan kaybolmaz
        p.get_by_role('button', name='Yeni rol').click(); dlg.get_by_label('Rol adı').fill('Şube Bütçe Görevlisi'); dlg.get_by_label('Kapsam', exact=True).select_option('kendi_birim'); dlg.get_by_label('IBAN', exact=True).check()
        ara = dlg.get_by_label('Modül veya ekran ara'); ara.fill('filo'); assert dlg.locator('details:visible').count() == 1; dlg.locator('details:visible summary').click(); dlg.get_by_label('bütün ekranlar').locator('visible=true').select_option('2'); ara.fill('')
        m = dlg.locator('details', has_text='İnsan Kaynakları Yönetimi').first; m.locator('summary').click(); m.get_by_label('İnsan Kaynakları Yönetimi: İK Bütçesi').select_option('3'); resim('yeni-rol')
        a.hata = (409, {'error': 'Bu adla başka bir rol var'}); dlg.get_by_role('button', name='Kaydet').click(); dlg.get_by_text('Bu adla başka bir rol var').wait_for(); assert dlg.get_by_label('Rol adı').input_value() == 'Şube Bütçe Görevlisi'
        dlg.get_by_role('button', name='Kaydet').click(); p.get_by_text('Rol kaydedildi.').wait_for(); y = a.yazma[-1]
        assert y[1] == P + 'yetki/rol/sube_butce_gorevlisi' and y[2]['version'] is None and y[2]['scope'] == 'kendi_birim' and y[2]['sensitive'] == ['iban'] and y[2]['screens'] == {**{k: 2 for k in KEY if k.startswith('app/fleet-management/')}, 'ik/ik-butcesi': 3}, y
        # Tanıtım rolünde ekran listesi kapanır
        G.locator('tr', has_text='Yeni personel içindir').get_by_role('button', name='Düzenle').click(); assert dlg.get_by_label('Rolün türü').input_value() == 'tanitim' and dlg.get_by_label('Modül veya ekran ara').is_hidden(); dlg.get_by_role('button', name='Kaydet').click(); p.get_by_text('Rol kaydedildi.').wait_for(); assert (a.yazma[-1][2]['tour'], a.yazma[-1][2]['screens']) == (True, {})
        # 3) Unvanlar: toplu rol verme, eski değer gönderilir
        sekme('Unvanlar'); assert G.get_by_text('Rolü seçilmemiş', exact=True).count() == 2; resim('unvanlar'); G.get_by_label('Yalnız rolü seçilmemiş olanlar').check(); assert G.locator('tbody tr').count() == 2
        G.get_by_label('Müdür seç', exact=True).check(); G.locator('select[aria-label="Verilecek rol"]').select_option('genel_personel', force=True); G.get_by_role('button', name='Seçilenlere ver').click(); p.get_by_text('1 unvanın rolü kaydedildi.').wait_for()
        assert a.yazma[-1][2] == {'items': [{'titleId': a.unvan[2]['id'], 'role': 'genel_personel', 'from': None}]}
        # 4) Ek rol: bitiş tarihli Tanıtım
        sekme('Kişiler ve ek roller'); p.get_by_role('button', name='Ek rol ver').click(); dlg.locator('select[aria-label="Personel"]').select_option('s-mudur', force=True); dlg.locator('select[aria-label="Ek rol"]').select_option('tanitim', force=True); assert dlg.get_by_label('Birim', exact=True).is_hidden()
        dlg.get_by_label('Bitiş (boşsa süresiz)').fill('2027-01-31'); dlg.get_by_label('Neden veriliyor?').fill('İşe yeni başladı'); resim('ek-rol'); dlg.get_by_role('button', name='Kaydet').click(); p.get_by_text('Ek rol verildi.').wait_for()
        assert a.yazma[-1][2]['dutyCode'] == 'tanitim' and a.yazma[-1][2]['ends'] == '2027-01-31' and '31.01.2027' in G.inner_text()
        # 5) Kim neyi görür?: rol, unvan, kişi ve ekran bakışları
        sekme('Kim neyi görür?'); assert 'Bütün modüller (salt okunur)' in G.locator('tr', has_text='Denetçi').first.inner_text(); resim('kim-rol')
        G.locator('select[aria-label="Bakış"]').select_option('unvan', force=True); G.get_by_text('Rolü seçilmemiş').wait_for(); G.locator('tr', has_text='Temsilci').get_by_role('button', name='Ekranları göster').click(); G.get_by_text('İzin Takvimi').wait_for(); assert 'Hassas bilgi: Ücret' in G.inner_text(); resim('kim-unvan')
        G.locator('select[aria-label="Bakış"]').select_option('kisi', force=True); G.locator('select[aria-label="Personel"]').select_option('s-mudur', force=True); G.get_by_text('Ek rol: Tanıtım, 31.01.2027 tarihine kadar').first.wait_for(); assert 'Unvan (Müdür): Genel Personel' in G.inner_text(); assert G.locator('tbody tr').count() == len([e for e in EK if not e.get('noReadOnly')]); resim('kim-kisi')
        G.locator('select[aria-label="Bakış"]').select_option('ekran', force=True); G.get_by_text('Gören roller').wait_for(); assert 'Temsilci (onaylar)' in G.locator('tr', has_text='İzin Takvimi').inner_text(); resim('kim-ekran')
        sekme('Kişiler ve ek roller'); p.once('dialog', lambda d: d.accept()); G.get_by_role('button', name='Bitir').click(); p.get_by_text('Ek rol bitirildi.').wait_for(); assert a.ek == [] and a.yazma[-1][0] == 'PATCH'
        # 6) Karşılaştırma ve geçiş: bugünkü yetkiyle yan yana, onay kutusu işaretlenmeden geçilmez, geri dönülür
        sekme('Karşılaştırma ve geçiş'); G.get_by_text('Portala girebilen 3 hesap').wait_for(); t = G.locator('tr', has_text='Haruto Tanaka').inner_text()
        assert 'Kapanacak: ' in t and 'Filo' in t and 'Açılacak: İnsan Kaynakları Yönetimi (' in t and 'Ücret' in t, t; assert 'Portal yöneticilerinin (1 hesap)' in G.inner_text() and G.get_by_text('yonetici', exact=True).count() == 0
        t = G.locator('tr', has_text='Yuki Mori').inner_text(); assert 'Kapanacak: İnsan Kaynakları Yönetimi, ' in t and 'Açılacak' not in t, t; assert G.locator('tbody tr').count() == 2; resim('gecis')
        G.locator('select[aria-label="Göster"]').select_option('rolsuz', force=True); assert G.locator('tbody tr').count() == 1 and 'Personel kaydı yok' in G.inner_text()
        BUGUN[0]['roles'].append('access-human-resources'); sekme('Karşılaştırma ve geçiş'); G.locator('select[aria-label="Göster"]').select_option('daralan', force=True); assert 'Azalacak: İnsan Kaynakları Yönetimi (' in G.locator('tr', has_text='Haruto Tanaka').inner_text()
        n = len(a.yazma); G.get_by_role('button', name='Geçişi başlat').click(); son = dlg.get_by_role('button', name='Geçişi onayla'); assert son.is_disabled() and len(a.yazma) == n; resim('gecis-onay'); dlg.get_by_label('Karşılaştırmayı inceledim, geçişi onaylıyorum').check(); son.click(); p.get_by_text('Yeni yetki düzeni açıldı.').wait_for()
        assert a.yazma[-1] == ('PUT', P + 'yetki/durum', {'state': 'etkin', 'version': 1, 'reviewed': True}); p.get_by_text('Yeni yetki düzeni açık').wait_for()
        G.get_by_role('button', name='Önceki düzene dön').click(); dlg.get_by_label('Önceki düzene dönülmesini onaylıyorum').check(); dlg.get_by_role('button', name='Önceki düzene dön').click(); p.get_by_text('Önceki düzene dönüldü.').wait_for(); assert a.durum == 'hazirlik'
        # 7) Vekalet: yetkiler tek tek seçilir; süzgeç, sıralama ve toplu seçim; hata pencerede kalır
        sekme('Vekalet'); t = G.locator('tbody tr').inner_text(); assert 'Haruto Tanaka' in t and 'Henüz seçilmedi' in t and '20.12.2026 – 05.01.2027' in t, t; resim('vekalet'); G.get_by_role('button', name='Yetkileri belirle').click(); dlg.get_by_text('Haruto Tanaka yetkilerinden hangileri Yuki Mori').wait_for()
        D_ = dlg.locator('[role=switch]'); n = D_.count(); assert n > 5 and dlg.locator('[role=switch][aria-checked=true]').count() == 0 and dlg.get_by_text('%d yetkinin 0 tanesi verilecek' % n).is_visible()
        izin = dlg.get_by_role('switch', name='İnsan Kaynakları Yönetimi: İzin Takvimi'); izin.click(); dlg.get_by_text('%d yetkinin 1 tanesi verilecek' % n).wait_for(); assert dlg.locator('.ui-switch-row', has_text='İzin Takvimi').get_by_text('Değişti').is_visible()
        dlg.get_by_label('Yetki ara').fill('filo'); assert 0 < D_.count() < n; f_ = D_.count(); dlg.get_by_role('button', name='Listelenenleri seç').click(); dlg.get_by_text('%d yetkinin %d tanesi verilecek' % (n, f_ + 1)).wait_for(); dlg.get_by_role('button', name='Listelenenleri kaldır').click(); dlg.get_by_label('Yetki ara').fill('')
        dlg.locator('select[aria-label="Durum"]').select_option('verilen', force=True); assert D_.count() == 1; dlg.locator('select[aria-label="Durum"]').select_option('', force=True)
        dlg.locator('select[aria-label="Sırala"]').select_option('duzey', force=True); assert 'İzin Takvimi' in dlg.locator('.ui-switch-row').first.inner_text() and 'İnsan Kaynakları Yönetimi · Onaylar' in dlg.locator('.ui-switch-row').first.inner_text(); dlg.locator('select[aria-label="Sırala"]').select_option('modul', force=True)
        dlg.get_by_role('switch', name='Hassas bilgiler: Ücret').click(); resim('vekalet-yetkiler'); a.hata = (409, {'error': 'Seçim değişti. Güncel bilgiyi yeniden alın.'}); dlg.get_by_role('button', name='Kaydet').click(); dlg.get_by_text('Seçim değişti.').wait_for(); assert izin.get_attribute('aria-checked') == 'true'
        dlg.get_by_role('button', name='Kaydet').click(); p.get_by_text('Vekile 2 yetki verildi.').wait_for(); assert a.yazma[-1] == ('PUT', P + 'yetki/vekalet/leave/v1', {'items': ['ik/izin-takvimi', 'hassas/ucret'], 'version': None}), a.yazma[-1]; assert '%d yetkinin 2 tanesi' % n in G.inner_text()
        G.get_by_role('button', name='Yetkileri belirle').click(); dlg.get_by_role('button', name='Tümünü seç').click(); dlg.get_by_text('%d yetkinin %d tanesi verilecek' % (n, n)).wait_for(); dlg.get_by_role('button', name='Tümünü kaldır').click(); dlg.get_by_role('button', name='Kaydet').click(); p.get_by_text('Vekile hiçbir yetki verilmedi.').wait_for(); assert a.yazma[-1][2] == {'items': [], 'version': 1}
        # Dar ekranda sayfa taşmaz
        p.set_viewport_size({'width': 390, 'height': 844}); G.get_by_role('button', name='Yetkileri belirle').click(); D_.first.wait_for(); assert dlg.evaluate('d => Math.max(...[...d.querySelectorAll("*")].map(x => x.getBoundingClientRect().right))') <= 390, dlg.evaluate('d => [...d.querySelectorAll("*")].filter(x => x.getBoundingClientRect().right > 390).map(x => x.tagName + "." + x.className + " " + x.getBoundingClientRect().right).slice(0, 12)'); resim('vekalet-dar'); dlg.get_by_role('button', name='İptal').or_(dlg.get_by_role('button', name='Vazgeç')).first.click()
        p.set_viewport_size({'width': 390, 'height': 844}); sekme('Unvanlar'); assert p.evaluate('document.documentElement.scrollWidth') <= 390, p.evaluate('document.documentElement.scrollWidth'); resim('dar')
        assert not hatalar, hatalar; b.close()
    print('PASS: Roller ve yetkiler')


main()
