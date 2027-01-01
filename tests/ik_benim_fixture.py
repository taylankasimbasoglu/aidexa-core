"""EXA-121 (53) · Benim Sayfam ekranı için bellekte çalışan sentetik sunucu (ik_gercek_fixture.Api üzerine /me uçları).

Kişiler ve kayıtlar uydurmadır. Her yazma gövdesi önce sunucunun gerçek doğrulayıcısından geçer.
"""
import json
from datetime import timedelta
from hashlib import md5

import ik_gercek_fixture as gf
from ik_gercek_fixture import DogrulayanStore, dogrula, today

from aidexa_people import benim, feedback, social, support
from aidexa_people.sayfam import OwnPage, event_values
from aidexa_people.document_requests import DocumentRequests
from aidexa_people.domain import prefs, text
from aidexa_people.contact_requests import ALANLAR as ILETISIM, ContactRequests, denetle
from aidexa_people.family_requests import FamilyRequests
from aidexa_people.leave import LeaveWorkflow, check_kind, check_start, manager_transition, manager_values, request_values

DEGISTI = (409, {'error': 'Kayıt değişti. Güncel bilgiyi yeniden alın.'})
AN = '2026-12-05T08:30:00+03:00'


def gun(n):
    return (today() + timedelta(days=n)).isoformat()


def kunye(x):
    return md5(x.encode(), usedforsecurity=False).hexdigest()


class BenimApi(gf.Api):
    def __init__(self, dolu=True):
        super().__init__(gf.KISILER)
        self.ben, self.rev, self.ayar = 'kisi-1', 7, {}
        self.destek, self.geri, self.haberim, self.ailem, self.ogren, self.arac = [], [], [], [], [], {'applies': False}
        self.izin_bakiye, self.eksik, self.unvansiz = None, set(), False
        self.sosyal = dict(dates=[], news=[], recognition=[], notifications=[], unread=0, openTasks=0)
        self.kutu, self.takvim = [], dict(holidays=[], events=[], variableDatesVerified=True, notice='', reminders=[])
        self.icerik = dict(daily=None, news=[], prices=[], status=[])
        self.sehir = dict(selected=None, cities=[dict(code='istanbul', name='İstanbul'), dict(code='ankara', name='Ankara')], images=[], weather=None, weatherStatus='none', interval=9)
        self.kutlama, self.gorseller, self.onay = [], [], []
        self.kartlar, self.hiz, self.notlar = dict(hidden=[], locked=[]), None, {}
        self.zimmetler, self.kkdler, self.vekil_izin = [], [], {}
        self.kurallar, self.isg_istek, self.belge_kapali, self.acilan, self.onayli, self.teblig = [], [], '', [], [], {}
        self.sayfam = dict(deputyOf=[], leaves=[], units=[], total=0, contact=dict(work_email='', extension='', corporate_line='', mobile=''), rules=[], events=dict(units=[], own=[]))
        self.konular += [dict(id=gf.kimlik('konu', a), type=t, name=a, unitId=None, active=True, version=1) for t, a in (('feedback', 'Memnuniyet'), ('support', 'Teknik destek'))]
        if dolu:
            self.doldur()

    def doldur(self):
        self.izin_bakiye = dict(carry=2, earned=20, used=6.5, pending=0, asOf=gun(-20), source='İK', reserved=3, workflowPending=0)
        self.ailem = [dict(id=gf.kimlik('a', '1'), name='Hana', kind='Çocuk doğum günü', kindCode='child', event='birth', year=2016, month=3, day=5, source='hr', nextDate=gun(60), remainingDays=60),
                      dict(id=gf.kimlik('a', '2'), name='Yıl dönümümüz', kind='Evlilik yıl dönümü', kindCode='marriage', event='marriage', year=None, month=6, day=9, source='self', nextDate=gun(120), remainingDays=120)]
        self.talep('kisi-1', 'annual', 40, 3, amir='approved', st='approved', charged=3, deputy='kisi-3')
        self.talep('kisi-1', 'unpaid', 70, 2, amir='pending')
        self.talep('kisi-1', 'annual', -60, 5, amir='rejected', st='rejected', manager_note='Birim yoğunluğu')
        self.talep('kisi-3', 'annual', 12, 2)
        self.belge('kisi-1', 'salary', institution='Kurgu Bankası')
        self.belge('kisi-1', 'payslip', status='delivered', period='2026-10', delivery='pdf')
        self.belge('kisi-3', 'sgk')
        self.ogren = [dict(id=gf.kimlik('o', '1'), title='Etkili İletişim', provider='Kurum Akademisi', status='planned', started=None, completed=None, minutes=90, certificate_ref=None, expires=None),
                      dict(id=gf.kimlik('o', '2'), title='İlk Yardım', provider='Sentetik Merkez', status='completed', started='2026-02-02', completed='2026-02-03', minutes=960, certificate_ref='S-1', expires=None)]
        self.arac = dict(applies=True, status='suresi_yaklasiyor', manual=False, reason=None, classes=['B'], src=[], documents=[
            dict(kind='license', required=True, until=gun(20), daysLeft=20, state='yaklasiyor'), dict(kind='src', required=False, until=None, daysLeft=None, state='gerekmez'), dict(kind='psycho', required=True, until=gun(300), daysLeft=300, state='gecerli')])
        self.sosyal = dict(dates=[dict(name='Sora Mori', kind='self', date=gun(4), remainingDays=4), dict(name='Mei Kimura', kind='service', date=gun(9), remainingDays=9)],
                           news=[dict(id=gf.kimlik('n', '1'), category='support', title='Geçmiş olsun', message='Küçük bir ameliyat geçirdi.', starts=gun(-1), ends=gun(4), first_name='Sora', last_name='Mori', own=False, reacted=None)],
                           recognition=[dict(id=gf.kimlik('t', '1'), title='Teşekkür belgesi', message='Arşiv düzenlemesi için.', created_at=AN)],
                           notifications=[dict(key='rec:1', text='Yeni takdir kaydınız var', date=AN, read=False), dict(key='rec:2', text='Haberiniz yayımlandı', date='2026-11-02T10:00:00+03:00', read=True)], unread=1, openTasks=0)
        self.kutu = [dict(key=kunye('c1') * 2, title='Bahar Dönemi Toplantısı', kind='event', starts=gun(15), created_at=AN, read_at=None)]
        self.takvim.update(holidays=[dict(title='Yılbaşı', starts='2030-01-01', ends='2030-01-01', half_day=False, kind='statutory', source='Kanun')],
                           events=[dict(title='Bahar Dönemi Toplantısı', starts=gun(15), ends=gun(16), half_day=False, kind='event')])
        self.icerik.update(daily=dict(text='İyilik paylaştıkça çoğalır.', category='Hadis', source='Sentetik kaynak', url='https://kaynak.example/1'),
                           news=[dict(date='2026-11-20', title='Yetim buluşması yapıldı', body='Sentetik özet.', url='https://www.denizfeneri.org.tr/haberler/1', image=None),
                                 dict(date='2026-11-19', title='Sahte adresli haber', body='x', url='https://kotu.example/1', image=None)],
                           prices=[dict(title='Katarakt ameliyatı', region='Afrika', unit='Adet', kind='listed', amount=2500, currency='TRY', url='https://www.denizfeneri.org.tr/bagis/1', stale=False, origin='site', verifiedAt=AN)],
                           status=[dict(kind='news', successful=AN, attempted_at=AN)])
        self.zimmetler = [dict(id=gf.kimlik('z', str(n)), no=n, name=ad, brand=m, model='S1', category=k, serial='SR-%d' % n, given=gun(-90), state='Zimmette', receipt=t)
                          for n, ad, m, k, t in ((1001, 'Dizüstü bilgisayar', 'Kurgu', 'Bilgisayar', 'İmzalı'), (1002, 'Giriş kartı', '', 'Giriş kartı', 'İmza bekliyor'))]
        self.kkdler = [dict(id=gf.kimlik('k', '1'), name='Baret', standard='EN 397', given=gun(-300), renew=gun(10), receipt='İmzalı')]
        self.kurallar = [dict(id=gf.kimlik('r', n), ad=ad, ozet='', tur=t, surum=s, yayin=gun(g), kapsam=k, onay=o, son=gun(5) if o else None, onaylandi=None, kategori='Politikalar' if t == 'belge' else None, klasor=None)
                         for n, ad, t, s, g, k, o in (('1', 'Kurumsal iletişim kuralı', 'kural', '1.2', -40, 'tum', True), ('2', 'Arşiv kullanım talimatı', 'ozel', '2.0', -9, 'secili', False),
                                                      ('3', 'Bilgi güvenliği politikası', 'belge', '1.0', -20, 'secili', False))]
        self.isg_istek = [dict(id=gf.kimlik('isgt', '1'), set='Yüksekte çalışma', tests=['Göz muayenesi'], requested=gun(-3), due=gun(12), status='Bekliyor', note='Aç gelinmeli')]
        self.sayfam.update(deputyOf=[dict(name='Aiko Tanaka', starts=gun(5), ends=gun(7), pending=True)], leaves=[dict(name='Haruto Sato', title='Genel Müdür', starts=gun(3), ends=gun(4), days=2)],
                           units=[dict(name='İnsan Kaynakları', count=3), dict(name='Yetim Birimi', count=2)], total=5, contact=dict(work_email='ren@kurum.example', extension='1204', corporate_line='', mobile='0500 000 00 00'),
                           rules=[dict(id=gf.kimlik('r', '1'), kind='kural', name='Kurumsal iletişim kuralı', version='1.2', published=gun(-40), all=True), dict(id=gf.kimlik('r', '2'), kind='ozel', name='Arşiv kullanım talimatı', version='2.0', published=gun(-9), all=False)],
                           events=dict(units=[dict(id=gf.kimlik('b', 'IKM'), name='İnsan Kaynakları')], own=[]))
        self.sehir.update(selected='İstanbul', weather=dict(temperature=11.4, code=2, is_day=True, label='Parçalı bulutlu', stale=False), weatherStatus='ok',
                          images=[dict(city='istanbul', slot=i, version=1, title='Manzara %d' % i, note='', attribution='Fotoğraf: Ren Mori · Wikimedia Commons · CC BY-SA 3.0 · küçültüldü', credit=dict(author='Ren Mori', license='CC BY-SA 3.0', licenseUrl='https://creativecommons.org/licenses/by-sa/3.0/', change='Küçültüldü', detail='', source='https://commons.wikimedia.org/wiki/File:Ornek.jpg')) for i in (1, 2, 3)])

    def me(self, yol):
        j = super().me(yol)
        if yol != '/me' or j['status'] != 'linked':
            return j
        i = self.izin_bakiye
        if i:
            i = dict(i, balance=i['carry'] + i['earned'] - i['used'] - i['pending'], available=i['carry'] + i['earned'] - i['used'] - i['pending'] - i['reserved'])
        j['profile'].update(start='2019-04-15')
        j.update(revision=self.rev, leave=i, prefs=dict(self.ayar), family=self.ailem, familyRequests=[r for r in self.aile_talep if r['subject'] == self.ben and r['status'] != 'withdrawn'],
                 celebrations=self.kutlama, social=self.sosyal, calendarInbox=self.kutu, calendarUnread=0, calendar=self.takvim, content=self.icerik, city=self.sehir)
        j['page'] = dict(cards=self.kartlar, texts={k: v for g, d in benim.TEXTS.items() for k, v in {**d, **self.metin.get(g, ({},))[0]}.items()}, speed=self.hiz,
                         topics={t: [dict(id=x['id'], name=x['name']) for x in self.konular if x['type'] == t and x['active']] for t in ('feedback', 'support')})
        j['contactRequest'] = next((r for r in reversed(self.iletisim_talep) if r['subject'] == self.ben and r['status'] != 'withdrawn'), None)
        for k in self.eksik:  # sunucuda alınamayan bölüm yanıtta hiç yer almaz ya da boş gelir
            j[k] = None
        return j

    def handler(self, sonraki):
        asil = super().handler(sonraki)

        def handle(route):
            if gf.KOK + '/city-image/' in route.request.url:
                self.gorseller.append(route.request.url.split(gf.KOK)[1])
                return route.fulfill(status=200, content_type='image/svg+xml', body='<svg xmlns="http://www.w3.org/2000/svg" width="8" height="5"><rect width="8" height="5" fill="#6d8fb3"/></svg>')
            if (gf.KOK + '/me/documents/' in route.request.url or gf.KOK + '/me/approvals/' in route.request.url) and route.request.method == 'GET':
                self.acilan.append(route.request.url.split(gf.KOK)[1])
                if self.belge_kapali:
                    return route.fulfill(status=503, content_type='application/json', body=json.dumps({'error': self.belge_kapali}))
                return route.fulfill(status=200, content_type='application/pdf', body=b'%PDF-1.4 sentetik')
            return asil(route)
        return handle

    def izin_satir(self, r):
        a = {p['subject']: p for p in self.kisiler}
        m, d = a.get(r['manager']), a.get(r['deputy'])
        return dict(r, hasManager=bool(m), hasDeputy=bool(d), manager_first=m and m['first_name'], manager_last=m and m['last_name'], manager_title=m and ', '.join(m['unvan']),
                    deputy_first=d and d['first_name'], deputy_last=d and d['last_name'], deputy_title=None, uses_balance=r['kind'] == 'annual', fixed_days=None)

    def oku(self, yol):
        k = [p for p in self.kisiler if p['subject'] != self.ben and p['birim'] == 'IKM']
        ad = lambda p: p['first_name'] + ' ' + p['last_name']  # noqa: E731
        if yol == '/me/leave-requests':
            return {'items': [self.izin_satir(r) for r in self.talepler if r['subject'] == self.ben]}
        if yol == '/me/leave-approvals':
            return {'items': self.onay, 'manager': {'name': 'Ren Kobayashi', 'title': ''}}
        if yol == '/me/leave-types':
            alan = ('code', 'name', 'paid', 'uses_balance', 'fixed_days', 'backdate_days', 'yearly_days', 'legal_ref', 'hint')
            return {'items': [dict(zip(alan, t)) for t in gf.IZIN_TURLERI]}
        if yol.split('?')[0] == '/me/leave-deputies':  # A-287: vekil_izin = {kişi: (ilk, son)}
            q = dict(x.split('=') for x in yol.split('?')[1].split('&')) if '?' in yol else None
            yok = lambda s: bool(q and s in self.vekil_izin and self.vekil_izin[s][0] <= q['end'] and self.vekil_izin[s][1] >= q['start'])  # noqa: E731
            return {'items': [dict(izinli=yok(p['subject']), ref=kunye(p['subject']), name=ad(p), title=', '.join(p['unvan'])) for p in k]}
        if yol == '/me/document-requests':
            return {'items': [{a: v for a, v in r.items() if a not in ('subject', 'first_name', 'last_name', 'unit')} for r in self.belge_talep if r['subject'] == self.ben]}
        if yol == '/me/team':
            return dict(manager=dict(name='Aiko Tanaka', title='İnsan Kaynakları ve İdari İşler Müdürü', unit='İnsan Kaynakları'), functional=None, line=['Aiko Tanaka', 'Haruto Sato'],
                        team=[dict(name='Mei Kimura', title='Yetim Birimi Yöneticisi', unit='Yetim Birimi')], teamCount=1)
        if yol == '/me/page':
            return dict(self.sayfam, leaveNotes=self.notlar)
        if yol == '/me/documents':
            return dict(today=gun(0), kapali=self.belge_kapali, items=self.kurallar)
        if yol == '/me/approvals':
            return dict(kapali='', items=self.onayli)
        if yol.startswith('/me/notices/'):
            return self.teblig[yol.split('/')[3]]
        if yol == '/me/safety-requests':
            return dict(kapali='', items=self.isg_istek)
        if yol == '/me/assets':
            return dict(items=self.zimmetler, gear=self.kkdler, today=gun(0))
        if yol == '/me/vehicle':
            return self.arac
        if yol == '/me/development/learning':
            return {'items': self.ogren}
        if yol.startswith('/me/support?page='):
            s = int(yol.split('=')[1])
            return dict(items=[{a: v for a, v in x.items() if a != 'description'} for x in self.destek[(s - 1) * 50:s * 50]], page=s, hasMore=len(self.destek) > s * 50)
        if yol.startswith('/me/support/'):
            return next((x for x in self.destek if x['id'] == yol.split('/')[3]), (404, {'error': 'Talep bulunamadı'}))
        if yol == '/me/feedback':
            return dict(items=self.geri, page=1, hasMore=False)
        if yol == '/me/life-news':
            return {'items': self.haberim}
        return super().oku(yol)

    def yaz(self, yontem, yol, d):
        st, bol = DogrulayanStore(), yol.split('/')
        if bol[1] != 'me' or bol[2] == 'tasks':
            return super().yaz(yontem, yol, d)
        uc, ident = bol[2], bol[3] if len(bol) > 3 else None
        if bol[-1] == 'note':
            dogrula(OwnPage(st).put_leave_note, self.ben, ident, d)
            o = self.notlar.get(ident)
            assert next(r for r in self.talepler if r['id'] == ident)['subject'] == self.ben
            if (o['version'] if o else None) != d['version']:
                return DEGISTI
            self.notlar[ident] = dict(note=text(d['note'], 500), version=(d['version'] or 0) + 1)
            return 200, {'version': self.notlar[ident]['version']}
        if 'version' in d and uc in ('settings', 'family', 'family-requests', 'contact-request') or uc == 'leave-requests' and yontem == 'PUT':
            if d['version'] != self.rev:
                return DEGISTI
        sonuc = getattr(self, '_' + uc.replace('-', '_'))(yontem, ident, d, st, bol)
        if sonuc[0] == 200:
            self.rev += 1
        return sonuc

    def _documents(self, yontem, ident, d, st, bol):
        assert (yontem, bol[-1], d) == ('PUT', 'ack', {})
        k = next((x for x in self.kurallar if x['id'] == ident and x['onay']), None)
        if not k:
            return 404, {'error': 'Belge bulunamadı'}
        k['onaylandi'] = AN
        return 200, {'id': ident}

    def _settings(self, yontem, ident, d, st, bol):
        assert yontem == 'PATCH' and set(d) == {'version', 'settings'}
        self.ayar.update(prefs(d['settings']))
        if self.ayar.get('cityName'):
            self.sehir['selected'] = self.ayar['cityName']
        return 200, {'version': self.rev + 1}

    def _family(self, yontem, ident, d, st, bol):
        f = FamilyRequests(st)
        dogrula(f.propose if yontem == 'PUT' else f.propose_delete, self.ben, ident, d)
        o = next((x for x in self.ailem if x['id'] == ident), None)
        if o and o['source'] == 'hr':
            return 403, {'error': 'İK kaydı personel tarafından değiştirilemez'}
        r = d.get('record')
        r = dict(r, **dict(zip(('year', 'month', 'day'), map(int, r['date'].split('-'))))) if r else dict(name=o['name'], kind=o['kindCode'], event=o['event'], year=o['year'], month=o['month'], day=o['day'])
        self.aile(self.ben, 'delete' if yontem == 'DELETE' else 'update' if o else 'add', family_id=ident, name=r['name'], kind=r['kind'], event=r['event'], year=r['year'], month=r['month'], day=r['day'])
        return 200, {'version': self.rev + 1}

    def _family_requests(self, yontem, ident, d, st, bol):
        dogrula(FamilyRequests(st).withdraw, self.ben, ident, d)
        next(r for r in self.aile_talep if r['id'] == ident)['status'] = 'withdrawn'
        return 200, {'version': self.rev + 1}

    def _contact_request(self, yontem, ident, d, st, bol):
        if yontem == 'DELETE':
            dogrula(ContactRequests(st).withdraw, self.ben, ident, d)
            next(r for r in self.iletisim_talep if r['id'] == ident)['status'] = 'withdrawn'
            return 200, {'version': self.rev + 1}
        dogrula(ContactRequests(st).propose, self.ben, d)
        kart = self.sayfam['contact']
        yeni = {k: None if d['contact'][k] == kart[k] else denetle(k, d['contact'][k]) for k in ILETISIM}
        assert any(v is not None for v in yeni.values())
        for r in self.iletisim_talep:
            if r['status'] == 'pending':
                r['status'] = 'withdrawn'
        self.iletisim(self.ben, kart, reason=d['reason'] or '', **yeni)
        return 200, {'version': self.rev + 1}

    def _leave_approvals(self, yontem, ident, d, st, bol):
        assert yontem == 'PATCH'
        v, islem, _ = manager_values(d)
        r = next(x for x in self.onay if x['id'] == ident)
        if v != r['version']:
            return DEGISTI
        manager_transition(r['status'], 'pending', islem)
        self.onay.remove(r)
        return 200, {'id': ident}

    def _leave_requests(self, yontem, ident, d, st, bol):
        if yontem == 'PATCH':
            dogrula(LeaveWorkflow(st).decide, self.ben, self.ben, ident, d, True)
            r = next(x for x in self.talepler if x['id'] == ident and x['subject'] == self.ben)
            if r['version'] != d['version'] or r['status'] != 'pending':
                return DEGISTI
            r.update(status='cancelled', version=r['version'] + 1)
            return 200, {'id': ident, 'status': 'cancelled'}
        _, a, b, n, kind, ret, dep = request_values(d)
        dogrula(LeaveWorkflow(st).create, self.ben, ident, d)
        alan = ('code', 'name', 'paid', 'uses_balance', 'fixed_days', 'backdate_days', 'yearly_days', 'legal_ref', 'hint')
        t = dict(zip(alan, next(x for x in gf.IZIN_TURLERI if x[0] == kind)), active=True)
        check_kind(t, a, b, n)
        check_start(t, a)
        self.talep(self.ben, kind, a, (b - a).days + 1, amir='pending', id=ident, requested=float(n), return_date=ret, deputy=next((p['subject'] for p in self.kisiler if kunye(p['subject']) == dep), None))
        return 200, {'id': ident, 'version': 1}

    def _events(self, yontem, ident, d, st, bol):
        E, own = OwnPage(st), self.sayfam['events']['own']
        o = next((x for x in own if x['id'] == ident), None)
        if (o['version'] if o else None) != d['version']:
            return DEGISTI
        if o:
            own.remove(o)
            self.takvim['events'] = [x for x in self.takvim['events'] if x.get('id') != ident]
        if yontem == 'DELETE':
            dogrula(E.delete_event, self.ben, ident, d)
            return 200, {'removed': True}
        ad, g, a, b, yer, kat, birim, hat, ac = event_values(d)
        dogrula(E.put_event, self.ben, ident, d)
        own.append(dict(id=ident, version=(d['version'] or 0) + 1, units=birim))
        self.takvim['events'].append(dict(id=ident, title=ad, starts=g.isoformat(), ends=g.isoformat(), half_day=False, kind='event', source='Birim etkinliği', start_time=a and a.isoformat(), end_time=b and b.isoformat(), place=yer, category=kat, remind=hat, note=ac))
        return 200, {'id': ident}

    def _document_requests(self, yontem, ident, d, st, bol):
        D = DocumentRequests(st)
        dogrula(D.create if yontem == 'PUT' else D.cancel, self.ben, ident, d)
        if yontem == 'PUT':
            if any(r['subject'] == self.ben and r['kind'] == d['kind'] and r['period'] == d['period'] and r['status'] in ('received', 'preparing') for r in self.belge_talep):
                return 409, {'error': 'Bu belge için açık talebiniz var'}
            self.belge(self.ben, d['kind'], id=ident, period=d['period'], institution=d['institution'] or '', reason=d['reason'])
        else:
            r = next(x for x in self.belge_talep if x['id'] == ident and x['subject'] == self.ben)
            if r['version'] != d['version'] or r['status'] != 'received':
                return 409, {'error': 'Talep artık iptal edilemez'}
            r.update(status='cancelled', version=2)
        return 200, {'id': ident}

    def _konu(self, d):
        return next(x['name'] for x in self.konular if x['id'] == d['topicId']) if d.get('topicId') else None

    def _support(self, yontem, ident, d, st, bol):
        S = support.Support(st)
        if yontem == 'PUT':
            c, p, t, a = support.new_values(d)
            dogrula(S.create, self.ben, ident, d)
            if any(x['id'] == ident for x in self.destek):
                return 409, {'error': 'Kayıt zaten var'}
            self.destek.insert(0, dict(id=ident, category=c, priority=p, title=t, description=a, topic=self._konu(d), status='open', version=1, created_at=AN, updated_at=AN, resolved_at=None, unit_id=None, unit=None))
            return 200, {'id': ident, 'version': 1, 'status': 'open'}
        dogrula(S.change, self.ben, ident, d)
        x = next(x for x in self.destek if x['id'] == ident)
        support.command(d, x['status'], False)
        if x['version'] != d['version']:
            return DEGISTI
        x.update(status='cancelled', version=x['version'] + 1)
        return 200, {'id': ident, 'status': 'cancelled', 'version': x['version']}

    def _feedback(self, yontem, ident, d, st, bol):
        dogrula(feedback.Feedback(st).create, self.ben, d)
        self.geri.insert(0, dict(id=gf.kimlik('g', str(len(self.geri))), category=d['category'], title=d['title'], message=d['message'], topic=self._konu(d), status='new', action_note='', version=1, created_on=gun(0)))
        return 200, {'ok': True}

    def _life_news(self, yontem, ident, d, st, bol):
        S = social.Social(st)
        if len(bol) > 4:
            dogrula(S.react, self.ben, ident, d)
            n = next(x for x in self.sosyal['news'] if x['id'] == ident)
            if d['kind'] != social.reaction_for(n['category']):
                raise gf.Invalid('Bu haber için mesaj türü geçersiz')
            n['reacted'], n['mesaj'] = d['kind'], d.get('message')
        elif yontem == 'PUT':
            dogrula(S.create, self.ben, self.ben, ident, d, True)
            self.haberim.insert(0, dict(d, id=ident, status='pending', version=1, decision_note='', created_at=AN))
        else:
            dogrula(S.decide, self.ben, ident, d, True)
            n = next(x for x in self.haberim if x['id'] == ident)
            if n['version'] != d['version']:
                return DEGISTI
            n.update(status=social.transition(n['status'], d['action'], True), version=n['version'] + 1)
        return 200, {'ok': True}

    def _social_read(self, yontem, ident, d, st, bol):
        assert set(d) == {'key'}
        next(n for n in self.sosyal['notifications'] if n['key'] == text(d['key'], 100))['read'] = True
        return 200, {'ok': True}

    def _calendar_read(self, yontem, ident, d, st, bol):
        assert set(d) == {'key'} and len(d['key']) == 64
        next(n for n in self.kutu if n['key'] == d['key'])['read_at'] = AN
        return 200, {'ok': True}
