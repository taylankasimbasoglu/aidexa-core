"""EXA-121 · Personel ekranları için bellekte çalışan sentetik sunucu (ik_gercek_fixture.Api üzerine kişi uçları).

Kişiler uydurmadır. Her yazma gövdesi önce sunucunun gerçek doğrulayıcısından (Store / Personnel / Vehicle) geçer.
"""
from datetime import date

import ik_gercek_fixture as gf
import insan_kaynaklari_fixture as fx

from aidexa_people import hassas, ik_erisim, para
from aidexa_people.personel_ek import PersonelEk
from aidexa_people.personnel import FIELDS, Personnel
from aidexa_people.vehicle import Vehicle

DEGISTI = (409, {'error': 'Kayıt değişti. Güncel bilgiyi yeniden alın.'})
DIZIN = [('yeni-1', 'hana.sato', 'Hana', 'Sato'), ('yeni-2', 'emi.ito', 'Emi', 'Ito'), ('kisi-0', 'aiko.tanaka', 'Aiko', 'Tanaka')]


class PersonelApi(gf.Api):
    def __init__(self, kisiler=(), kendi='kisi-0'):
        super().__init__(kisiler)
        self.kendi, self.dizin, self.sonra = kendi, list(DIZIN), {}
        self.hassas, self.hk, self.goruntuleme = None, {}, []  # hassas: None = görev yetkisi yok; sözlük = Hassas.yetkiler() sonucu
        for p in self.kisiler:
            self._yeni(p, start='2020-01-06')

    def _yeni(self, p, **ek):
        p.update(dict(start=None, hazard=None, vehicle=None, detay=None, foto=None, amir=None, arac=None, den={}, aile={}, hareket=[], istek=[], disiplin={}), **ek)
        return p

    def kisi(self, sub):
        return next((p for p in self.kisiler if p['subject'] == sub), None)

    def adlar(self, ids):
        ad = {t['id']: t['name'] for t in self.unvanlar}
        return [ad[i] for i in ids]

    def hassas_oku(self, sub, kalan):
        if self.hassas is None:
            return 403, {'error': hassas.YETKI_YOK}
        if isinstance(self.hassas, str):
            return 503, {'error': self.hassas}
        kisi, gor = self.hk.setdefault(sub, {'alan': {}, 'belge': {}}), lambda s: self.hassas['saglik' if s else 'gor']
        if not kalan:
            return {'yetki': self.hassas, 'enCokBayt': hassas.BELGE_BAYT, 'turler': [{'tur': b['kod'], 'ad': b['ad'], 'zorunlu': b['zorunlu'], 'kosul': b['kosul'], 'saglik': b['saglik']} for b in (r['data'] for r in sorted(self.defter['kart'].values(), key=lambda r: r['sort']) if r['kind'] == 'kbelge') if b['aktif'] and gor(b['saglik'])],
                    'alanlar': {k: {'maske': hassas.ALANLAR[k][2](v['deger']), 'version': v['version'], 'updated_at': '2026-12-20T09:00:00'} for k, v in kisi['alan'].items() if gor(hassas.ALANLAR[k][3])},
                    'belgeler': [{k: b[k] for k in ('id', 'tur', 'bicim', 'boyut', 'created_at', 'ad')} for b in kisi['belge'].values() if gor(self.belge_saglik(b['tur']))]}
        a = kisi['alan'].get(kalan[0])
        if not a:
            return 404, {'error': 'Bu bilgi girilmemiş'}
        self.goruntuleme.append((sub, kalan[0]))
        ek = {'net': '%.2f' % (para.tahmini_net(round(float(a['deger']) * 100)) / 100)} if kalan[0] == 'ucret_brut' else {}  # api.hassas_goster
        return {'alan': kalan[0], 'deger': a['deger'], 'version': a['version'], **ek}

    def belge_saglik(self, kod):
        return next(r['data']['saglik'] for r in self.defter['kart'].values() if r['kind'] == 'kbelge' and r['data']['kod'] == kod)

    def disiplin_oku(self, p, kalan):  # personel_ek.PersonelEk.disiplin_listesi / disiplin_ac
        if not isinstance(self.hassas, dict) or not self.hassas['gor']:
            return 403, {'error': hassas.YETKI_YOK}
        if not kalan:
            return {'items': [{'id': i, 'tur': v['tur'], 'tarih': v['tarih'], 'konu': v['konu']} for i, v in p['disiplin'].items()], 'yaz': self.hassas['yaz'], 'enCokBayt': hassas.BELGE_BAYT}
        self.goruntuleme.append((p['subject'], 'disiplin:' + kalan[0]))
        v = p['disiplin'][kalan[0]]
        return dict(v, id=kalan[0], ek=v['ek'] and v['ek']['ad'], ekVar=bool(v['ek']), kim='Aiko Tanaka', at='2026-12-21T09:00:00')

    def hassas_yaz(self, yontem, sub, kalan, d):
        kisi = self.hk.setdefault(sub, {'alan': {}, 'belge': {}})
        if not isinstance(self.hassas, dict) or not self.kisi(sub):
            return 403, {'error': hassas.YETKI_YOK}
        if kalan[0] == 'belge':
            if yontem == 'DELETE':
                return (200, {'silindi': True}) if kisi['belge'].pop(kalan[1], None) else (404, {'error': 'Belge bulunamadı'})
            assert set(d) == {'tur', 'ad', 'icerik'}
            sonuc = []
            sonuc.extend(hassas.belge_coz(d['icerik']))
            kisi['belge'][kalan[1]] = dict(id=kalan[1], tur=d['tur'], bicim=sonuc[0], boyut=len(sonuc[1]), created_at='2026-12-21T09:00:00', ad=hassas.belge_adi(d['ad'], sonuc[0]), veri=sonuc[1])
            return 200, {'id': kalan[1]}
        assert set(d) == {'version', 'deger'}
        eski, sonuc = kisi['alan'].get(kalan[0]), []
        if (eski['version'] if eski else None) != d['version']:
            return 409, {'error': 'Bilgi değişti. Güncel kaydı yeniden alın.'}
        if d['deger'] is None:
            del kisi['alan'][kalan[0]]
            return 200, {'version': None}
        sonuc.append(hassas.ALANLAR[kalan[0]][1](d['deger']))
        kisi['alan'][kalan[0]] = {'deger': sonuc[0], 'version': (d['version'] or 0) + 1}
        return 200, {'version': kisi['alan'][kalan[0]]['version']}

    def oku(self, yol):
        b = yol.split('/')
        if yol == '/admin/hr/hassas/yeni':
            return self.hassas_oku('', [])
        if yol.startswith('/admin/hr/people/') and len(b) > 5 and b[5] == 'hassas' and self.kisi(b[4]):
            return self.hassas_oku(b[4], b[6:])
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
                x.update(start_date=p['start'], version=p['version'], hazard_class=p['hazard'], vehicle_use=p['vehicle'], unit_hazard_class=u and u['hazard'], gender=d.get('gender'), contract_type=d.get('contract_type'),
                         probation_end=d.get('probation_end'), leave_date=d.get('leave_date'), photo=p['foto'], manager=self.amir(p))
            return j
        if yol.startswith('/admin/people/') and yol.endswith('/family'):
            if not self.kisi(b[3]):
                return (404, {'error': 'Personel kartı bulunamadı'})
            return {'items': [dict(v, id=k, source='hr') for k, v in self.kisi(b[3])['aile'].items()]}
        if yol == '/admin/para/bordro':  # kıdem hesabı yalnız dönem tavanlarını okur (para bordro tanımları)
            return {'tanimlar': [{'id': gf.kimlik('tanim', 'tav'), 'tur': 'tav', 'version': 1, 'veri': {'ad': 'Kıdem tavanı', 'bas': '2020-01-01', 'bit': '2099-12-31', 'tutar': 4000000}}]}
        if yol.startswith('/admin/hr/people/'):
            p = self.kisi(b[4])
            if not p:
                return (404, {'error': 'Personel kartı bulunamadı'})
            if len(b) > 5 and b[5] == 'discipline':
                return self.disiplin_oku(p, b[6:])
            if len(b) > 5 and b[5] == 'movement-requests':
                return {'items': p['istek'], 'today': gf.today().isoformat(), 'changes': [x for x in self.degisiklik if x['kisi'] == p['first_name'] + ' ' + p['last_name']][:10]}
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
        if b[1] == 'me' or b[2] not in ('people', 'hr') or b[3] != 'people' and b[2] == 'hr':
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
        if b[2] == 'people' and yontem == 'DELETE':
            assert d == {}
            return (200, {'deleted': True}) if p['aile'].pop(b[5], None) else (404, {'error': 'Kayıt bulunamadı'})
        if b[2] == 'people':
            gf.dogrula(st.put_family_hr, 'yonetici', sub, b[5], d)
            r = d['record']
            p['aile'][b[5]] = dict(name=r['name'], kind=r['kind'], event=r['event'], **dict(zip(('year', 'month', 'day'), map(int, r['date'].split('-')))))
            return 200, {'id': b[5]}
        if b[5] == 'hassas':
            return self.hassas_yaz(yontem, sub, b[6:], d)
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
        if uc == 'discipline':
            o = PersonelEk(st, None, None)._disiplin(d, date.fromisoformat(p['start']) if p['start'] else None)
            assert set(d) == {*PersonelEk.DALAN, 'ek'} and b[6] not in p['disiplin']
            if d['ek']:
                hassas.belge_coz(d['ek']['icerik'])
            p['disiplin'][b[6]] = dict(o, ek=d['ek'])
            return 200, {'id': b[6]}
        if uc == 'movement-requests':
            return self.hareket_istegi(yontem, p, b[6], d)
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
            self.degisiklik.insert(0, {'kim': 'Aiko Tanaka', 'islem': 'İş deneyimi satırı silindi', 'kisi': p['first_name'] + ' ' + p['last_name'], 'at': '2026-12-21T09:00:00+03:00'})  # sunucunun denetim kaydı
            return 200, {'deleted': True}
        p['den'][b[6]] = dict({k: d[k] for k in ('title', 'company', 'sector', 'starts', 'ends')}, version=(d['version'] or 0) + 1)
        return 200, {'id': b[6]}

    def hareket_istegi(self, yontem, p, ident, d):  # personel_ek.PersonelEk.hareket_ac / hareket_karar
        t = gf.today()
        if yontem == 'PUT':
            assert set(d) == {'version', 'kind', 'effective', 'titleIds', 'unitId', 'reason', 'documentNo', 'mode'} and d['mode'] in ('isle', 'akis')
            if d['version'] != p['version']:
                return DEGISTI
            assert d['mode'] == 'akis' or date.fromisoformat(d['effective']) > t
            if any(x['status'] in ('pending', 'planned') for x in p['istek']):
                return 409, {'error': 'Bu personelin bekleyen veya planlı bir hareketi var; önce sonuçlandırın'}
            u, e = self.bid(d['unitId']), self.b(p['birim'])
            p['istek'].insert(0, dict(id=ident, kind=d['kind'], effective=d['effective'], title_ids=d['titleIds'], unit_id=d['unitId'], old_title=', '.join(p['unvan']), new_title=', '.join(self.adlar(d['titleIds'])), old_unit=e and e['name'], new_unit=u and u['name'],
                                      reason=d['reason'], document_no=d['documentNo'], status='pending' if d['mode'] == 'akis' else 'planned', steps=[{'rol': r, 'kisi': k, 'ok': False, 'at': None} for r, k in (('Doğrudan amir', 'Aiko Tanaka'), ('İnsan Kaynakları', ''))] if d['mode'] == 'akis' else [],
                                      note='', version=1, created_at='2026-12-21T09:00:00'))
            return 200, {'id': ident, 'version': 1, 'status': p['istek'][0]['status']}
        x = next(x for x in p['istek'] if x['id'] == ident)
        assert set(d) == {'version', 'action', 'note'} and d['version'] == x['version']
        if d['action'] == 'approve':
            next(s for s in x['steps'] if not s['ok']).update(ok=True, at=t.isoformat())
            if all(s['ok'] for s in x['steps']):
                x['status'] = 'planned' if x['effective'] > t.isoformat() else 'applied'
        else:
            x.update(status='rejected' if d['action'] == 'reject' else 'cancelled', note=d['note'])
        x['version'] += 1
        return 200, {'id': ident, 'status': x['status']}

    def handler(self, sonraki):
        asil = super().handler(sonraki)

        def handle(route):
            r = route.request
            yol = r.url[len(fx.BASE + gf.KOK):] if r.url.startswith(fx.BASE + gf.KOK) else ''
            if '/photo?v=' in yol:
                return route.fulfill(status=200, content_type='image/jpeg', body=FOTO)
            if r.method == 'GET' and '/hassas/belge/' in yol:
                sub, ident = yol.split('/')[4], yol.split('/')[-1]
                b = self.hk[sub]['belge'][ident]
                self.goruntuleme.append((sub, 'belge:' + b['tur']))
                return route.fulfill(status=200, content_type=b['bicim'], headers={'Content-Disposition': 'attachment'}, body=b['veri'])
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
