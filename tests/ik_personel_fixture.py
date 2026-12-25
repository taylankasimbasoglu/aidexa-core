"""EXA-121 · Personel ekranları için bellekte çalışan sentetik sunucu (ik_gercek_fixture.Api üzerine kişi uçları).

Kişiler uydurmadır. Her yazma gövdesi önce sunucunun gerçek doğrulayıcısından (Store / Personnel / Vehicle) geçer.
"""
from datetime import date

import ik_gercek_fixture as gf
import insan_kaynaklari_fixture as fx

from aidexa_people import ik_erisim
from aidexa_people.personnel import FIELDS, Personnel
from aidexa_people.vehicle import Vehicle

DEGISTI = (409, {'error': 'Kayıt değişti. Güncel bilgiyi yeniden alın.'})
DIZIN = [('yeni-1', 'hana.sato', 'Hana', 'Sato'), ('yeni-2', 'emi.ito', 'Emi', 'Ito'), ('kisi-0', 'aiko.tanaka', 'Aiko', 'Tanaka')]


class PersonelApi(gf.Api):
    def __init__(self, kisiler=(), kendi='kisi-0'):
        super().__init__(kisiler)
        self.kendi, self.dizin, self.sonra = kendi, list(DIZIN), {}
        for p in self.kisiler:
            self._yeni(p, start='2020-01-06')

    def _yeni(self, p, **ek):
        p.update(dict(start=None, hazard=None, vehicle=None, detay=None, foto=None, amir=None, arac=None, den={}, aile={}, hareket=[]), **ek)
        return p

    def kisi(self, sub):
        return next((p for p in self.kisiler if p['subject'] == sub), None)

    def adlar(self, ids):
        ad = {t['id']: t['name'] for t in self.unvanlar}
        return [ad[i] for i in ids]

    def oku(self, yol):
        b = yol.split('/')
        if yol == '/admin/context':
            return {'subject': self.kendi, 'csrf': gf.CSRF}
        if yol == '/admin/directory-users':
            return {'items': [{'id': i, 'username': u, 'firstName': a, 'lastName': s, 'linked': bool(self.kisi(i))} for i, u, a, s in self.dizin]}
        if yol.startswith('/admin/registry-no/suggest?unit_id='):
            u = self.bid(yol.split('=')[1])
            while u and not (len(u['code']) == 4 and u['code'].isdigit()):
                u = self.b(u['parent']) if u['parent'] else None
            if not u:
                return {'suggestion': None, 'placeCode': None, 'warning': 'Sicil numarası önerilemedi: birim kodu 4 haneli olmalı.'}
            n = max([int(p['registry_no'][5:]) for p in self.kisiler if p['registry_no'] and p['registry_no'][1:5] == u['code']] or [0])
            return {'suggestion': 'P%s%03d' % (u['code'], n + 1), 'placeCode': u['code'], 'warning': None}
        if yol == '/admin/hr/people':
            j = super().oku(yol)
            for x in j['items']:
                p = self.kisi(x['subject'])
                d, u = p['detay'] or {}, self.b(p['birim'])
                x.update(start_date=p['start'], version=p['version'], hazard_class=p['hazard'], vehicle_use=p['vehicle'], unit_hazard_class=u and u['hazard'], gender=d.get('gender'),
                         probation_end=d.get('probation_end'), leave_date=d.get('leave_date'), photo=p['foto'], manager=self.amir(p))
            return j
        if yol.startswith('/admin/people/') and yol.endswith('/family'):
            if not self.kisi(b[3]):
                return (404, {'error': 'Personel kartı bulunamadı'})
            return {'items': [dict(v, id=k, source='hr') for k, v in self.kisi(b[3])['aile'].items()]}
        if yol.startswith('/admin/hr/people/'):
            p = self.kisi(b[4])
            if not p:
                return (404, {'error': 'Personel kartı bulunamadı'})
            if yol.endswith('/vehicle'):
                a = p['arac'] or dict(version=None, license=None, src=[], psycho=None, required=dict(license=True, src=True, psycho=True), manual=None)
                return dict(a, uses=bool(p['vehicle']), status='pasif' if not a['license'] else 'aktif', autoStatus='pasif', invalid=[] if a['license'] else ['ehliyet', 'src', 'psikoteknik'])
            u = self.b(p['birim'])
            return {'subject': p['subject'], 'version': p['version'], 'unitId': u and u['id'], 'titles': [{'id': self.unvan(x)['id'], 'name': x} for x in p['unvan']], 'detail': p['detay'], 'photo': p['foto'],
                    'movements': p['hareket'], 'experience': [dict(v, id=k) for k, v in p['den'].items()], 'leave': None, 'duties': [], 'manager': self.amir(p), 'managerSource': 'elle' if p['amir'] else 'birim' if self.amir(p) else None,
                    'functionalManager': None, 'manual': p['amir'], 'managerLine': [], 'team': [x['subject'] for x in self.kisiler if self.amir(x) == p['subject']]}
        return super().oku(yol)

    def amir(self, p):
        return p['amir']['manager_subject'] if p.get('amir') else super().amir(p)

    def yaz(self, yontem, yol, d):
        b = yol.split('/')
        if b[1] == 'me' or b[2] not in ('people', 'hr'):
            return super().yaz(yontem, yol, d)
        sub, st = b[3] if b[2] == 'people' else b[4], gf.DogrulayanStore()
        if sub == self.kendi:
            return 403, {'error': ik_erisim.KENDI_KAYDI}
        p, per = self.kisi(sub), Personnel(st)
        if b[2] == 'people' and len(b) == 4:
            gf.dogrula(lambda: st.put_person('yonetici', sub, d, require_registry_no=True))
            if any(x['registry_no'] == d['registryNo'] and x is not p for x in self.kisiler):
                return 409, {'error': 'Bu sicil numarası daha önce kullanıldı'}
            if (p['version'] if p else None) != d['version']:
                return 409, {'error': 'Kayıt değişti'}
            if not p:
                p = self._yeni(dict(subject=sub, version=0))
                self.kisiler.append(p)
            assert d['title'] == ', '.join(sorted(self.adlar(d['titleIds']))) or p['version']
            u = self.bid(d['unitId'])
            p.update(first_name=d['first'], last_name=d['last'], registry_no=d['registryNo'], birim=u and u['code'], unvan=self.adlar(d['titleIds']), start=d['start'], active=d['active'], hazard=d['hazardClass'], vehicle=d['vehicleUse'], version=p['version'] + 1)
            return 200, {'version': p['version']}
        if not p:
            return 404, {'error': 'Personel kartı bulunamadı'}
        if b[2] == 'people':
            gf.dogrula(st.put_family_hr, 'yonetici', sub, b[5], d)
            p['aile'][b[5]] = d['record']
            return 200, {'id': b[5]}
        uc, surum = b[5], lambda o: (o['version'] if o else None) != d['version']  # noqa: E731
        if uc == 'detail':
            gf.dogrula(per.put_detail, 'yonetici', sub, d)
            assert set(d['detail']) == set(FIELDS)
            if surum(p['detay']):
                return DEGISTI
            p['detay'] = dict(d['detail'], version=(d['version'] or 0) + 1)
            return 200, {'version': p['detay']['version']}
        if uc == 'photo':
            gf.dogrula(per.put_photo, 'yonetici', sub, d)
            p.update(foto=(p['foto'] or 0) + 1, version=p['version'] + 1)
            return 200, {'version': p['foto']}
        if uc == 'manager':
            if d['managerSubject'] is not None:
                gf.dogrula(per.put_manager, 'yonetici', sub, d)
                date.fromisoformat(d['starts'])
                assert d['reason'].strip()
            p['amir'] = d['managerSubject'] and dict(manager_subject=d['managerSubject'], starts=d['starts'], reason=d['reason'])
            return 200, {'manager': d['managerSubject']}
        if uc == 'vehicle':
            gf.dogrula(Vehicle(st).put, 'yonetici', sub, d)
            if not p['active']:
                return 404, {'error': 'Aktif personel kaydı bulunamadı'}
            if surum(p['arac']):
                return DEGISTI
            p.update(arac=dict(d, version=(d['version'] or 0) + 1), version=p['version'] + 1)
            return 200, {'version': p['arac']['version']}
        if uc == 'movements':
            gf.dogrula(per.move, 'yonetici', sub, b[6], d)
            if d['version'] != p['version']:
                return DEGISTI
            if not p['active']:
                return 400, {'error': 'Pasif personel için hareket girilemez'}
            u, eski = self.bid(d['unitId']), (p['unvan'], self.b(p['birim']))
            p.update(birim=u and u['code'], unvan=self.adlar(d['titleIds']), version=p['version'] + 1)
            p['hareket'].insert(0, dict(id=b[6], kind=d['kind'], effective=d['effective'], old_title=', '.join(eski[0]), new_title=', '.join(p['unvan']), old_unit=eski[1] and eski[1]['name'], new_unit=u and u['name'],
                                        reason=d['reason'], document_no=d['documentNo'], created_at='2026-12-01T10:00:00'))
            return 200, {'version': p['version']}
        gf.dogrula(per.delete_experience if yontem == 'DELETE' else per.put_experience, 'yonetici', sub, b[6], d)
        if surum(p['den'].get(b[6])):
            return DEGISTI
        if yontem == 'DELETE':
            del p['den'][b[6]]
            return 200, {'deleted': True}
        p['den'][b[6]] = dict({k: d[k] for k in ('title', 'company', 'sector', 'starts', 'ends')}, version=(d['version'] or 0) + 1)
        return 200, {'id': b[6]}

    def handler(self, sonraki):
        asil = super().handler(sonraki)

        def handle(route):
            r = route.request
            yol = r.url[len(fx.BASE + gf.KOK):] if r.url.startswith(fx.BASE + gf.KOK) else ''
            if '/photo?v=' in yol:
                return route.fulfill(status=200, content_type='image/jpeg', body=FOTO)
            if r.method == 'GET' and yol.startswith('/admin/hr/people/') and not self.zorla.get(yol) and isinstance(self.oku(yol), tuple):
                return route.fulfill(status=404, content_type='application/json', body='{"error":"Personel kartı bulunamadı"}')
            if self.sonra.get((r.method, yol)) == 'yaz-kes':  # sunucu yazar ama yanıt yolda kaybolur
                del self.sonra[(r.method, yol)]
                d = r.post_data_json
                self.yazmalar.append((r.method, yol, d))
                self.yaz(r.method, yol, d)
                return route.abort()
            return asil(route)
        return handle


def foto(w=900, h=1080):
    import io

    from PIL import Image, ImageDraw
    im = Image.new('RGB', (w, h), '#dfe7f0')
    c = ImageDraw.Draw(im)
    c.ellipse((w * .3, h * .2, w * .7, h * .62), fill='#e2b48f')
    c.rectangle((w * .18, h * .68, w * .82, h), fill='#315f97')
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=90)
    return b.getvalue()


FOTO = foto()
