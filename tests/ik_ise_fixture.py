"""EXA-121 · İşe Alım, İşe Başlatma ve Oryantasyon Takibi için sentetik sunucu.

Tanımlar 051 migration'ından okunur. Her yazma gövdesi önce sunucunun gerçek doğrulayıcısından geçer; işe başlatmada adım
birleştirme ve bildirim akışı da sunucunun kendi işlevleridir (onboarding.merge, onboarding.Flow). Kişiler uydurmadır.
"""
import json
import re
from datetime import timedelta

import ik_gercek_fixture as gf
import ik_personel_fixture as pf
import insan_kaynaklari_fixture as fx

from aidexa_people import hassas
from aidexa_people import onboarding as ob
from aidexa_people import recruitment as rc
from aidexa_people.domain import today

AN = '2026-12-20T09:00:00+03:00'
KISILER = gf.KISILER[:6] + [('Hina', 'Abe', 'BTM', ['Bilgi Teknolojileri Uzmanı'])] + gf.KISILER[6:]


def tanimlar():
    sql = (fx.ROOT / 'migrations/051_ise_alim.sql').read_text(encoding='utf-8')
    L = []

    def ekle(kind, ad, **ek):
        L.append(dict(dict(id=gf.kimlik('ise', kind, ad), kind=kind, name=ad, stage_type=None, body='', owner='', due_days=None, mentor=False, link='', link_label='', active=True, version=1), **ek))
    for ad, t in re.findall(r"\(\d,'([^']+)','(normal|interview|offer|hired)'\)", sql):
        ekle('stage', ad, stage_type=t)
    for k, ad in re.findall(r"\(\d,'(reason|source)','([^']+)'\)", sql):
        ekle(k, ad)
    for ad, b in re.findall(r"\(\d,'([^']+)','([^']*\{unvan\}[^']+)'\)", sql):
        ekle('template', ad, body=b)
    for ad, w, g, m, ln, t in re.findall(r"\(\d,'([^']+)','([^']+)',(\d+),(true|false),'([^']*)','([^']*)'\)", sql):
        ekle('task', ad, owner=w, due_days=int(g), mentor=m == 'true', link=ln, link_label=t)
    assert [sum(x['kind'] == k for x in L) for k in rc.KINDS] == [5, 7, 4, 3, 8]
    return L


class IseApi(pf.PersonelApi):
    def __init__(self, kisiler=KISILER, kendi='kisi-1'):
        super().__init__(kisiler, kendi)
        self.alim_tanim, self.pozisyon, self.adaylar, self.kayit = tanimlar(), [], [], []
        self.cv = {}
        self.izin = []  # izinli.izinler satırları (A-286)
        self.planlar, self.silinen, self.gorevli = {}, [], []  # gorevli: açılan görevler (adım, kişi, oturum mu, durum)

    # ---- hazır veri
    def t(self, kind, ad):
        return next(x for x in self.alim_tanim if x['kind'] == kind and x['name'] == ad)

    def poz(self, birim, unvan, status='open', sahip='kisi-0', gun=10, **ek):
        n = len(self.pozisyon) + 1
        p = dict(id=gf.kimlik('poz', str(n)), unit_id=self.b(birim)['id'], title_id=self.unvan(unvan)['id'], title=unvan, quantity=1, owner=sahip, template_id=None, advert='İlan metni burada yazılıdır.', reason='', status=status,
                 step=3 if status == 'open' else 0, reject_note='', opened_on=(today() - timedelta(days=gun)).isoformat() if status == 'open' else None, version=1, no='PT-2026-%03d' % n,
                 approvals=[dict(step=i, decision='approved', decided_at=AN) for i in range(3 if status == 'open' else 0)])
        p.update(ek)
        self.pozisyon.append(p)
        return p

    def ada(self, ad, poz, asama='Başvuru', **ek):
        a = dict(id=gf.kimlik('aday', ad), position_id=poz['id'], full_name=ad, email='aday@example.org', phone='0500 000 00 00', source_id=self.t('source', 'Referans')['id'], education='Sosyoloji lisans', experience='Dernekte saha görevlisi', years=4,
                 stage_id=self.t('stage', asama)['id'], score=None, reject_reason=None, reject_note='', start_date=None, mentor=None, version=1, notes=[], done=[])
        a.update(ek)
        self.adaylar.append(a)
        return a

    def oryantasyon(self, sub):
        """Kaydedilmiş, henüz bildirilmemiş tek oturumlu plan."""
        g = today().isoformat()
        o = dict(id='o1', bolum='İnsan Kaynakları', anlatan=self.kendi, tarih=g, saat='11:00', sure=1, konu='Kurum tanıtımı', d='', gsure=0, puan=0, onayE=False, onayP=False, **{'not': ''})
        a = dict(id='a5', tip='ory', ad='Oryantasyon programı', sor=self.kendi, son=g, yazi='', yaziE=False, bekle=False, bit=False, prog=[o])
        kod, _ = self.plan_yaz('PUT', sub, dict(version=None, start=g, hazard='low', vehicle=False, steps=[a], send=None))
        assert kod == 200
        return self

    def ad(self, sub):
        p = self.kisi(sub)
        return p['first_name'] + ' ' + p['last_name'] if p else ''

    # ---- okuma
    def oku(self, yol):
        if yol == '/admin/recruitment':
            P = [dict(p, owner_name=self.ad(p['owner']), owner_title=', '.join(self.kisi(p['owner'])['unvan']) if p['owner'] else '') for p in self.pozisyon]
            A, Q = {a['id']: a['full_name'] for a in self.adaylar}, {p['id']: p['no'] + ' · ' + p['title'] for p in self.pozisyon}
            return {'today': today(), 'definitions': self.alim_tanim, 'positions': P, 'candidates': self.adaylar,
                    'log': [dict(action=a, detail=d, at=AN, by=self.ad(self.kendi), candidate=A.get(o), position=Q.get(o)) for a, o, d in reversed(self.kayit)][:40]}
        if yol == '/admin/onboarding':
            return {'today': today(), 'izin': self.izin, 'removed': self.silinen, 'items': [dict(p['kayit'], notices=list(reversed(p['bildirim']))) for p in self.planlar.values()]}
        return super().oku(yol)

    # ---- yazma
    def yaz(self, yontem, yol, d):
        bol = yol.split('/')
        if bol[2] == 'recruitment':
            if bol[5:] == ['cv']:
                return self.cv_yaz(bol[4], d)
            return self.ise_yaz(yontem, bol[3], bol[4], d)
        if bol[2] == 'onboarding':
            return self.plan_yaz(yontem, bol[3], d)
        return super().yaz(yontem, yol, d)

    def cv_yaz(self, ident, d):  # personel_ek.PersonelEk.cv_yaz
        assert set(d) == {'ad', 'icerik'}
        o = next(x for x in self.adaylar if x['id'] == ident)
        if d['icerik'] is None:
            o['cv'] = None
            return 200, {'cv': None}
        bicim, ham = hassas.belge_coz(d['icerik'])
        hassas.belge_adi(d['ad'], bicim)
        self.cv[ident], o['cv'] = ham, {'bicim': bicim, 'boyut': len(ham)}
        return 200, {'cv': o['cv']}

    def handler(self, sonraki):
        asil = super().handler(sonraki)

        def handle(route):
            r = route.request
            if r.method == 'GET' and r.url.endswith('/cv'):
                o = next(x for x in self.adaylar if x['id'] == r.url.split('/')[-2])
                return route.fulfill(status=200, content_type=o['cv']['bicim'], headers={'Content-Disposition': 'attachment'}, body=self.cv[o['id']])
            return asil(route)
        return handle

    def ise_yaz(self, yontem, tur, ident, d):
        R = rc.Recruitment(gf.DogrulayanStore())
        L = {'definitions': self.alim_tanim, 'positions': self.pozisyon, 'candidates': self.adaylar}[tur]
        tek = {'definitions': 'definition', 'positions': 'position', 'candidates': 'candidate'}[tur]
        gf.dogrula(getattr(R, {'PUT': 'put_', 'PATCH': 'act_', 'DELETE': 'delete_'}[yontem] + tek), self.kendi, ident, d)
        o = next((x for x in L if x['id'] == ident), None)
        if (o['version'] if o else None) != d['version']:
            return 409, {'error': 'Kayıt siz açtıktan sonra değişti. Liste yenilendi, tekrar deneyin.'}
        onek = o['kind'] if tek == 'definition' and o else d.get('kind', '') if tek == 'definition' else tek
        islem = d['action'] if yontem == 'PATCH' else 'delete' if yontem == 'DELETE' else 'update' if o else 'create'
        ayrinti = ''
        if yontem == 'DELETE':
            L.remove(o)
            ayrinti = o.get('name', '')
        elif tek == 'definition':
            if yontem == 'PUT':
                v = rc.definition_values(d)
                v.pop('version')
                if o:
                    o.update(v)
                else:
                    o = dict(dict(id=ident, mentor=False, link='', link_label='', active=True, version=0), **v)
                    son = next(i for i, x in enumerate(L) if x['stage_type'] == 'hired') if v['kind'] == 'stage' else len(L)
                    L.insert(son, o)
            elif islem in ('up', 'down'):
                K = [i for i, x in enumerate(L) if x['kind'] == o['kind']]
                i = K.index(L.index(o))
                j = K[i + (1 if islem == 'down' else -1)]
                L[K[i]], L[j] = L[j], L[K[i]]
            else:
                o['active'] = islem == 'activate'
            ayrinti = o['name']
        elif tek == 'position':
            if yontem == 'PUT':
                v, gonder, _ = rc.position_values(d)
                v = {k: str(x) if k.endswith('_id') and x else x for k, x in v.items()}
                if not o:
                    o = self.poz('IKM', 'Temsilci', 'draft', id=ident, version=0)
                o.update(v, title=next(t['name'] for t in self.unvanlar if t['id'] == v['title_id']), status='pending' if gonder else 'draft')
                islem = 'submit' if gonder else 'draft'
            else:
                if o['status'] not in rc.POSITION_ACTIONS[islem]:
                    return 409, {'error': 'Talebin durumu değişti'}
                ayrinti = str(o['step']) if islem in ('approve', 'reject') else ''
                if ayrinti:
                    o['approvals'].append(dict(step=o['step'], decision='approved' if islem == 'approve' else 'rejected', decided_at=AN))
                if islem == 'approve':
                    o['step'] += 1
                    if o['step'] == rc.STEPS:
                        o.update(status='open', opened_on=today().isoformat())
                else:
                    o.update(status={'cancel': 'cancelled', 'close': 'closed', 'reject': 'rejected'}[islem], reject_note=d['note'] or '')
        elif yontem == 'PUT':
            v = {k: str(x) if k.endswith('_id') else x for k, x in rc.candidate_values(d)[0].items()}
            if not o:
                o = self.ada(v['full_name'], self.pozisyon[0], id=ident, version=0)
            o.update(v)
        else:
            S = [x['id'] for x in self.alim_tanim if x['kind'] == 'stage']
            i = S.index(o['stage_id'])
            if islem in ('next', 'back'):
                o['stage_id'] = S[i + (1 if islem == 'next' else -1)]
                ayrinti = next(x['name'] for x in self.alim_tanim if x['id'] == o['stage_id'])
            elif islem == 'reject':
                o.update(reject_reason=d['reasonId'], reject_note=d['note'])
                ayrinti = next(x['name'] for x in self.alim_tanim if x['id'] == d['reasonId'])
            elif islem == 'restore':
                o.update(reject_reason=None, reject_note='')
            elif islem == 'score':
                o['score'] = d['score']
                ayrinti = str(d['score'])
            elif islem == 'start':
                o['start_date'] = ayrinti = d['startDate']
            elif islem == 'note':
                o['notes'].append(dict(id=d['noteId'], text=d['text'], by=self.ad(self.kendi), at=AN))
            else:
                T = [d['taskId']] if islem == 'task' else [x['id'] for x in self.alim_tanim if x['mentor']]
                var = d['done'] if islem == 'task' else d['mentor'] is not None
                o['done'] = [x for x in o['done'] if x not in T] + (T if var else [])
                if islem == 'mentor':
                    o['mentor'] = d['mentor']
        if yontem != 'DELETE':
            o['version'] += 1
        self.kayit.append((onek + '.' + islem, ident, ayrinti))
        return 200, {'id': ident, 'version': o['version'], 'no': o.get('no')}

    # Bildirim çıkışı: veritabanı yerine bellekteki liste
    def notify(self, a, kind, who, title, body, session):
        self._p['bildirim'].append(dict(id=gf.kimlik('bil', self._p['kayit']['subject'], str(len(self._p['bildirim']))), kind=kind, to=self.ad(who), title=title, body=body, at=AN))
        self._n += 1
        self.gorevli = [g for g in self.gorevli if g[:3] != (a['id'], who, session)] + ([] if kind == 'cancelled' else [(a['id'], who, session, 'new')])

    def active(self, who):
        return self.kisi(who)['active']

    def state(self, a, who, done, session):
        self.gorevli = [(*g[:3], 'done' if done else 'new') if g[:3] == (a['id'], who, session) else g for g in self.gorevli]

    def plan_yaz(self, yontem, sub, d):
        O = ob.Onboarding(gf.DogrulayanStore())
        gf.dogrula(O.put if yontem == 'PUT' else O.delete, self.kendi, sub, d)
        p = self.planlar.get(sub)
        if (p['kayit']['version'] if p else None) != d['version']:
            return 409, {'error': 'Plan siz açtıktan sonra değişti. Güncel plan yüklendi, tekrar deneyin.'}
        if yontem == 'DELETE':
            self.planlar.pop(sub, None)
            self.silinen.append(sub)
            return 200, {'subject': sub, 'deleted': True}
        o, eski, now = ob.plan_values(d), p['kayit'] if p else None, today()
        gonderildi = eski['sent'] if eski else None
        onceki = json.loads(json.dumps(eski['steps'])) if eski else []
        adimlar = ob.merge(onceki, o['steps'], now, bool(gonderildi), o['send'] == 'all')
        hata = [e for a in adimlar for e in ob.step_errors(a)]
        if o['send'] == 'all' and hata:
            return 400, {'error': 'Şu alanları tamamlayın: ' + ' '.join(hata)}
        p = p or dict(bildirim=[], kayit=dict(subject=sub, by=self.ad(self.kendi), byTitle='İnsan Kaynakları Yöneticisi', version=0))
        self._p, self._n = p, 0
        plan = dict(subject=sub, steps=adimlar, sent_on=gonderildi)
        F = ob.Flow(plan, {x['subject']: self.ad(x['subject']) for x in self.kisiler}, now, self)
        for a in onceki:
            if a['id'] not in {x['id'] for x in adimlar}:
                F.removed(a)
        for a in adimlar:
            if o['send'] in ('all', a['id']):
                F.update(a)
        if o['send'] == 'all' and not plan['sent_on']:
            plan['sent_on'] = now.isoformat()
        p['kayit'].update(start=d['start'], hazard=d['hazard'], vehicle=d['vehicle'], sent=plan['sent_on'], steps=adimlar, version=p['kayit']['version'] + 1)
        F.advance()
        self.planlar[sub] = p
        return 200, {'subject': sub, 'version': p['kayit']['version'], 'notified': self._n, 'waiting': sum(1 for a in adimlar if not a['g'] and not a['bit'])}
