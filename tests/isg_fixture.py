"""EXA-117: İSG Yönetimi sayfasının tarayıcı testlerinde kullandığı uçlar. Kurallar ve çeviri gerçek modülden (isg_yonetim, hr_records) çalışır; yalnız satırlar bellektedir."""
import json
from contextlib import nullcontext
from types import SimpleNamespace
from aidexa_people import isg_yonetim as iy, hr_records
from aidexa_people.api import jsonable
from aidexa_people.domain import Conflict, Forbidden, Invalid
import ik_gercek_fixture as gf

ROL = {'portal-access', 'access-occupational-safety'}


class Yonetim(iy.IsgYonetim):
    """gf.Api defterlerini okuyan ve yazan İSG Yönetimi."""
    def __init__(self, api):
        self.a = api; api.defter.setdefault(iy.ALAN, {}); api.defter_gunluk.setdefault(iy.ALAN, [])
        super().__init__(SimpleNamespace(tx=lambda: nullcontext(None)), SimpleNamespace(_oku=self._oku, save=self._save), SimpleNamespace(listele=lambda actor: {'items': [] if api.saglik_kapali else api.saglik, 'kapali': api.saglik_kapali}))
        self.egitim = SimpleNamespace(listing=lambda: {'items': api.egitimler})

    def _oku(self, c, turler, kilit=False, en_cok=0): return [json.loads(json.dumps(r)) for alan in self.a.defter.values() for r in alan.values() if r['kind'] in turler]

    def _save(self, actor, alan, d, sinir=None):
        kod, r = self.a.kayit_yaz(alan, d)
        if kod != 200: raise Conflict(r['error'])
        return r

    def birim_satir(self, c):
        L = {x['id']: x for x in self.a.lokasyonlar}; B = {b['code']: b['id'] for b in self.a.birimler}
        def yer(b): return L.get(b['yer']) if b['tur'] in ('GENEL_MUDURLUK', 'SUBE', 'TEMSILCILIK') else None
        return [{'id': b['id'], 'code': b['code'], 'name': b['name'], 'parent_id': B.get(b['parent']), 'active': b['active'], 'hazard_class': b['hazard'], 'location_id': y and y['id'], 'lok': y and y['name'], 'kind': y and y['kind'], 'address': y and y['address'], 'sehir': None} for b in self.a.birimler for y in (yer(b),)]

    def kisi_satir(self, c):
        return [{'subject': p['subject'], 'registry_no': p['registry_no'], 'ad': p['first_name'] + ' ' + p['last_name'], 'title': (p['unvan'] or [''])[0], 'unit_id': (self.a.b(p['birim']) or {}).get('id'), 'start_date': None, 'hazard_class': p.get('hazard_class'), 'calisan': p['active']} for p in self.a.kisiler]

    def izin_satir(self, c): return getattr(self.a, 'izinli', [])

    def test_seti(self, c): return {r['id']: r['data']['ad'] for r in self.a.defter['isg'].values() if r['kind'] == 'testset'}


class Sunucu:
    """route.fulfill ile yanıtlar. karar: yetki düzeni kararı (None: eski düzen). kes: bağlantı kopuk."""
    def __init__(self, api, karar=None): self.y, self.karar, self.kes, self.istek = Yonetim(api), karar, False, []

    def sun(self, route, yol):
        q = route.request
        if not yol.startswith(gf.KOK): return False
        self.istek.append((q.method, yol[len(gf.KOK):]))
        if self.kes: route.abort(); return True
        u = yol[len(gf.KOK):]; kod = 200
        try:
            if u == '/context': r = {'subject': 'kisi-0', 'csrf': gf.CSRF}
            elif u == '/isg/saglik': r = self.y.saglik_oku('kisi-0', ROL, self.karar)
            elif u == '/isg/kayitlar' and q.method == 'GET': r = self.y.oku(ROL, self.karar)
            elif u == '/isg/kayitlar':
                assert q.headers.get('x-csrf-token') == gf.CSRF; r = self.y.yaz('kisi-0', ROL, self.karar, json.loads(q.post_data))
            else: return False
        except Invalid as e: kod, r = 400, {'error': str(e)}
        except Conflict as e: kod, r = 409, {'error': str(e)}
        except Forbidden as e: kod, r = 403, {'error': str(e)}
        route.fulfill(status=kod, content_type='application/json', body=json.dumps(jsonable(r), ensure_ascii=False)); return True
