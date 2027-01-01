"""EXA-121 · Gerçek veriye bağlı İnsan Kaynakları ekranları için bellekte çalışan sentetik yönetici API'si.

Birim ağacı ve unvanlar deploy migration'larından (036, 038) okunur; kişiler uydurmadır (Japon adları). Her yazma isteği
önce sunucunun gerçek doğrulayıcısından (Store / Titles) geçirilir: veritabanına ulaşmadan reddedilen gövde testi düşürür.
Gerçek HTTP/Keycloak/Postgres/canlı DSN yoktur.
"""
import json
import re
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qsl
from uuid import NAMESPACE_URL, uuid5

import insan_kaynaklari_fixture as fx
import marka_fixture

from aidexa_people.calendar_service import fixed
from aidexa_people.db import Invalid, Store, unit_row
from aidexa_people.document_requests import FROM, TO, DocumentRequests
from aidexa_people.domain import Conflict, today
from aidexa_people.duties import FLAGS, Duties
from aidexa_people.contact_requests import ALANLAR as ILETISIM, ContactRequests
from aidexa_people.family_requests import FamilyRequests
from aidexa_people.leave import LeaveWorkflow, decision_values, transition
from aidexa_people.leave_admin import LeaveAdmin, carry_due, entitlement, type_code, type_values
from aidexa_people import benim, bildirim, bildirim_metni, hassas, hr_records, isg_saglik, onboarding, tasks
from aidexa_people.denetim import MODUL
from aidexa_people.delegations import Delegations
from aidexa_people.hr_definitions import RULE, HrDefinitions, values
from aidexa_people.ik_rapor import IkRapor, aralik
from aidexa_people.organizasyon import Organizasyon
from aidexa_people.titles import Titles, title_key

KOK = '/panel/people-v1'
CSRF = 'csrf-test-token-0123456789abcdef'
PORTAL = '/portal-admin-v128/api/'
TURLER = [('KURUL', 'Kurul', 'Başkan', 10), ('GENEL_MUDURLUK', 'Genel Müdürlük', 'Genel Müdür', 30), ('KOORDINATORLUK', 'Koordinatörlük', 'Koordinatör', 40),
          ('DIREKTORLUK', 'Direktörlük', 'Direktör', 50), ('MUDURLUK', 'Müdürlük', 'Müdür', 60), ('MERKEZ', 'Merkez', 'Merkez Müdürü', 70),
          ('BIRIM', 'Birim', 'Birim Sorumlusu', 80), ('TEMSILCILIK', 'Temsilcilik', 'Temsilci', 90), ('SUBE', 'Şube', 'Şube Başkanı', 100)]
# aidexa_people.leave_type satırlarının sentetik karşılığı: kod, ad, ücretli, bakiyeden düşer, sabit gün, geriye gün, yıllık gün, dayanak, açıklama
IZIN_TURLERI = [('annual', 'Yıllık izin', True, True, None, 0, None, '4857 sayılı Kanun md. 53', 'Bakiyeden düşer.'),
                ('marriage', 'Evlilik izni', True, False, 3, 0, None, '4857 sayılı Kanun ek md. 2', 'Üç gün.'),
                ('unpaid', 'Ücretsiz izin', False, False, None, 0, None, None, 'Kurum onayıyla.'),
                ('sick', 'Rapor izni', True, False, None, 30, None, None, 'Rapor tarihleri girilir.')]
IZIN_BOS = dict(paid=True, uses_balance=False, fixed_days=None, backdate_days=0, yearly_days=None, legal_ref=None, hint='', max_days=None, max_run=0, notice_days=0, document_name='', approval='manager_hr',
                duration_kind='request', sgk=False, locked=False, active=True, version=1)


def izin_turleri():
    k = ('code', 'name', 'paid', 'uses_balance', 'fixed_days', 'backdate_days', 'yearly_days', 'legal_ref', 'hint')
    sure = {'annual': 'tenure', 'marriage': 'fixed', 'sick': 'report'}
    return [dict(IZIN_BOS, **dict(zip(k, t)), duration_kind=sure.get(t[0], 'request'), locked=t[0] in sure) for t in IZIN_TURLERI]


SEHIRLER = ['Ankara', 'Antalya', 'Erzurum', 'Gaziantep', 'İstanbul', 'İzmir', 'Kastamonu', 'Kocaeli']


def kimlik(*p):
    return str(uuid5(NAMESPACE_URL, 'ik-test/' + '/'.join(p)))


class Ulasti(Exception):
    """Gövde bütün biçim denetimlerini geçti ve veritabanı adımına ulaştı."""


class DogrulayanStore(Store):
    def __init__(self):
        super().__init__('')

    @contextmanager
    def tx(self):
        raise Ulasti
        yield


def dogrula(fn, *args):
    """Gerçek yazma işlevini veritabanısız çalıştırır: Invalid = gövde sunucuda reddedilir."""
    try:
        fn(*args)
    except Ulasti:
        return
    raise AssertionError('doğrulayıcı veritabanı adımına ulaşmadı')


TEMEL_ISG = str(uuid5(NAMESPACE_URL, 'katalog/temel-isg'))
KOKDIZIN = Path(__file__).resolve().parents[1]


class Api:
    """Sentetik sunucu. bos=True: hiç birim yok. zorla[yol] = durum kodu, 'kes' ya da (kod, metin): o istek öyle yanıtlanır."""

    def __init__(self, kisiler=(), bos=False):
        self.isg_izin = []
        self.yazmalar, self.zorla, self.sayac = [], {}, 0
        self.fotolar = {}  # subject -> fotoğraf sürümü
        self.talepler, self.bakiye, self.talep_toplam = [], {}, None
        self.izin_turleri, self.izin_ayar = izin_turleri(), {}
        self.ben, self.gorevler = 'kisi-0', []  # /me uçlarının oturum sahibi ve görevler (staff_task)
        self.verilen = {}  # vekalet kimliği -> Admin'de verilen yetki adları (yoksa seçilmemiş)
        self.yetkiler, self.atamalar = [], []  # görev yetkisi tanımları ve atamaları (/admin/duties)
        # hr_records: tohum kayıtları migrations/053 ile aynı; kurallar gerçek modülden (coz, uygula) çalışır
        self.defter = {a: {} for a in hr_records.ALANLAR}
        self.defter_gunluk = {a: [] for a in hr_records.ALANLAR}
        self.saglik, self.saglik_kapali, self.hatirlatilan = [], '', set()  # İSG sağlık gözetimi; günde bir giden hatırlatmalar
        self.degisiklik = []
        self.kart_tohum()
        self.zimmet_planlari = []  # işe başlatma planlarının zimmet adımı
        # migrations/057: yasal ve kilitli İSG tanımları; eğitim adı katalogdadır (katalog: ad -> kimlik)
        self.katalog, self.egitimler = {'İş Sağlığı ve Güvenliği Temel Eğitimi': TEMEL_ISG}, []
        self.kayit('isg', 'egturu', dict(kid=TEMEL_ISG, ad='İş Sağlığı ve Güvenliği Temel Eğitimi', per='sinif', ay=0, zor=True, hedef='all', aktif=True))
        for i, (tur, d) in enumerate(re.findall(r"'(mturu|uyari)',\d,'(\{.*?\})'", (KOKDIZIN / 'migrations' / '059_isg_egitim.sql').read_text(encoding='utf-8'))):
            self.kayit('isg', tur, json.loads(d), sort=i, ad=str(i))
        for i, (ad, t) in enumerate((('Tüm çalışanlar', 'all'), ('Lokasyon', 'yer'), ('Birim', 'birim'))):
            self.kayit('performans', 'hkategori', dict(ad=ad, tur=t, aktif=True), sort=i)
        self.tanim_okunan, self.denetim = 0, []  # tanım değişikliğinde okunan son kayıt; /admin/hr/audit satırları
        self.rapor_aday, self.raporlar, self.hatirlat, self.rapor_veri = [], [], {}, {}  # /admin/hr/reports: puantör adayları, çalıştırmalar, olay -> [{date,text}], kaynak -> satırlar
        self.metin, self.duyurular, self.silinen, self.sayfa_gunluk = {}, [], [], []  # Benim Sayfam Yönetimi (iş 85)
        self.konular = [dict(id=kimlik('konu', a), type=t, name=a, unitId=None, active=True, version=1) for t, a in (('feedback', 'Öneri'), ('feedback', 'Sorun'), ('support', 'İdari işler'))]
        self.okunan, self.tercih, self.hedefler = set(), None, []
        self.iletisim_talep = []
        self.aile_talep, self.belge_talep, self.ozet = [], [], {}  # aile ve belge talepleri; ozet: /admin/hr/summary ek alanları
        self.tanim, self.gunluk, self.vekalet = [], [], []  # İK tanımları, günlükleri ve izin dışı vekaletler
        self.turler = [dict(id=kimlik('tur', k), code=k, name=a, default_manager_title=m, sort_order=o, active=True, version=1) for k, a, m, o in TURLER]
        sql = '\n'.join((fx.ROOT / 'migrations' / f).read_text(encoding='utf-8') for f in ('036_org_yapisi_a82.sql', '038_a82_uc_mudurluk.sql'))
        self.gruplar = [dict(id=kimlik('grup', g), name=g, sort_order=i * 10, active=True) for i, g in enumerate(('Üst Yönetim', 'Yönetici', 'Uzman Kadrosu', 'Destek ve Operasyon'))]
        self.unvanlar = []
        for ad, g in re.findall(r"^ \('([^']+)'::text,'([^']+)'::text\)", sql, re.M):
            self.unvan(ad, g)
        self.birimler = []
        if not bos:
            satir = re.findall(r"\((\d+),'([^']+)','([^']+)','([^']+)',(NULL|'[^']+'),(NULL|'[^']+'),(NULL|'[^']+')\)", sql)
            duz = [(int(o), k, a, t, p, m, c) for o, k, a, t, p, m, c in satir]
            duz += [(int(o), k, a, 'MUDURLUK', p, m, "'istanbul'") for k, a, p, m, o in re.findall(r"\('(AKM|KGM|BTM)','([^']+)','([^']+)','([^']+)',(\d+)\)", sql)]
            for o, k, a, t, p, m, c in duz:
                self.birimler.append(dict(id=kimlik('birim', k), code=k, name=a, parent=p.strip("'") if p != 'NULL' else None, tur=t, active=True, version=1,
                                          mt=None if m == 'NULL' else m.strip("'"), yon=None, fb=None, city=None if c == 'NULL' else c.strip("'"), hazard=None, ord=o, titles=[]))
            for k, u, _ in dict.fromkeys(re.findall(r"\('([A-Z0-9-]+)','([^']+)',(\d+)\)", sql)):
                b = self.b(k)
                if b and u not in b['titles']:
                    b['titles'].append(self.unvan(u)['name'])
        # migrations/063: lokasyonlar birim ağacındaki Genel Müdürlük, şube ve temsilciliklerden gelir; norm: (birim kodu, unvan) -> [sayı, sürüm]
        self.norm, self.org_log, self.gizli, self.gecmis = {}, [], {'items': [], 'version': 1}, {}
        self.lokasyonlar = [dict(id=kimlik('lok', b['code']), name='Genel Merkez' if b['code'] == '0034' else b['name'], kind={'GENEL_MUDURLUK': 'merkez', 'SUBE': 'sube'}.get(b['tur'], 'temsilcilik'), city_code=b['city'],
                                 address='', parent_id=kimlik('lok', '0034') if b['tur'] == 'TEMSILCILIK' else None, active=True, version=1) for b in self.birimler if b['tur'] in ('GENEL_MUDURLUK', 'SUBE', 'TEMSILCILIK')]
        for b in self.birimler:
            u = b
            while u and u['tur'] not in ('GENEL_MUDURLUK', 'SUBE', 'TEMSILCILIK'):
                u = self.b(u['parent']) if u['parent'] else None
            b['yer'] = kimlik('lok', u['code']) if u else None
        self.kisiler = []
        for i, (ad, soyad, birim, unvan) in enumerate(kisiler):
            s = 'kisi-%d' % i
            self.kisiler.append(dict(subject=s, registry_no='P0034%03d' % (i + 1), first_name=ad, last_name=soyad, birim=birim, unvan=unvan, active=True, version=1))
            for u in unvan:
                self.unvan(u)
            b = self.b(birim)
            if b and unvan and unvan[0] == b['mt']:
                b['yon'] = s

    def kayit(self, alan, tur, data, kisi=None, sort=0, ad=None):
        i = kimlik(tur, ad or str(len(self.defter[alan])))
        self.defter[alan][i] = dict(id=i, kind=tur, subject=kisi, sort=sort, data=data, version=1, created_at='2026-12-01T09:00:00+03:00', updated_at='2026-12-01T09:00:00+03:00')
        return i

    def zimmet_islendi(self, sub, ident, ad, seri, verildi):
        p = next((p for p in self.zimmet_planlari if p['subject'] == sub), None)
        if p and onboarding.apply_asset(p['steps'], ident, ad, seri, verildi):
            for a in p['steps']:
                a['bit'] = today().isoformat() if all(z['v'] for z in a['istek']) else ''

    def kayit_yaz(self, alan, d):
        dogrula(hr_records.HrRecords(DogrulayanStore()).save, 'kisi-0', alan, d)
        konu, ozet, istek = hr_records.coz(alan, json.loads(json.dumps(d)))
        eski = json.loads(json.dumps(self.defter[alan]))
        try:
            degisen = hr_records.uygula(alan, eski, istek, 'kisi-0')
        except Conflict as e:
            return 409, {'error': str(e)}
        with mock.patch.object(onboarding, 'asset_changed', lambda c, s, a, *l: self.zimmet_islendi(*l)):
            hr_records.HrRecords(None)._ise_baslatma(None, 'kisi-0', degisen, eski)
        for tur, ident, e, y in degisen:
            if y is None:
                del self.defter[alan][ident]
            else:
                if tur in hr_records.KATALOG:  # Catalog.ata: ada uyan öğe kullanılır, yoksa eklenir; ad değişikliği aynı öğeye işlenir
                    kid = y['data']['kid'] or self.katalog.get(y['data']['ad']) or kimlik('katalog', y['data']['ad'])
                    self.katalog = {**{a: k for a, k in self.katalog.items() if k != kid}, y['data']['ad']: kid}
                    y['data']['kid'] = kid
                if tur == 'tehlike':
                    next(p for p in self.kisiler if p['subject'] == y['subject'])['hazard_class'] = y['data']['sinif']
                self.defter[alan][ident] = dict(y, version=e['version'] + 1 if e else 1, created_at=e['created_at'] if e else '2026-12-20T09:00:00+03:00', updated_at='2026-12-20T09:00:00+03:00')
        if ozet:
            self.defter_gunluk[alan].insert(0, dict(topic=konu, summary=ozet, actor='kisi-0', created_at='2026-12-20T09:00:00+03:00'))
        return 200, {'saved': len(degisen)}

    def yonetici_degis(self, eski, yeni):
        l = [b for b in self.birimler if b['mt'] == eski]
        for b in l:
            b.update(mt=yeni, version=b['version'] + 1)
        for t in self.turler:
            if t['default_manager_title'] == eski:
                t.update(default_manager_title=yeni, version=t['version'] + 1)
        return len(l)

    def b(self, kod):
        return next((x for x in self.birimler if x['code'] == kod), None)

    def bid(self, ident):
        return next((x for x in self.birimler if x['id'] == ident), None)

    def unvan(self, ad, grup='Yönetici'):
        t = next((x for x in self.unvanlar if title_key(x['name']) == title_key(ad)), None)
        if not t:
            t = dict(id=kimlik('unvan', ad), name=ad, group_id=kimlik('grup', grup), active=True, merged_into=None, version=1, vehicle_use=False)
            self.unvanlar.append(t)
        return t

    def talep(self, kisi, kind, bas, gun, amir='none', st='pending', charged=None, **ek):
        """Sentetik izin talebi. bas: bugüne göre gün farkı (ya da date)."""
        a = bas if isinstance(bas, date) else today() + timedelta(days=bas)
        i, p = len(self.talepler), next(x for x in self.kisiler if x['subject'] == kisi)
        r = dict(id=kimlik('talep', str(i)), subject=kisi, starts=a, ends=a + timedelta(days=gun - 1), requested=gun, charged=charged, status=st, kind=kind,
                 kind_name=next(t['name'] for t in self.izin_turleri if t['code'] == kind), return_date=a + timedelta(days=gun), deputy=None, manager=self.amir(p) if amir != 'none' else None,
                 manager_status=amir, manager_at=None if amir in ('none', 'pending') else '2026-12-01T09:00:00+03:00', manager_note=None, version=1,
                 approval='manager_hr', entered_by=None, document_ref='', deputy_by=None, deputy_at=None,
                 created_at='2026-12-01T08:%02d:00+03:00' % i, updated_at='2026-12-01T10:%02d:00+03:00' % i)
        r.update(ek)
        self.talepler.append(r)
        return r

    def gorev(self, yapan, veren, baslik, gun=None, oncelik='normal', durum='new', **ek):
        g = dict(id=kimlik('gorev', str(len(self.gorevler))), assignee=yapan, creator=veren, title=baslik, description='', due=None if gun is None else today() + timedelta(days=gun),
                 priority=oncelik, status=durum, note='', version=1, created_at='2026-12-01T09:00:00+03:00')
        g.update(ek)
        self.gorevler.append(g)
        return g

    def me(self, yol):
        """Herkese açık /me uçları; yönetici yetkisi aranmaz."""
        p = next((x for x in self.kisiler if x['subject'] == self.ben), None)
        if yol == '/context':
            return {'subject': self.ben, 'csrf': CSRF}
        if yol == '/me':
            if not p:
                return {'status': 'unlinked', 'profile': None, 'family': [], 'leave': None, 'tenure': None, 'prefs': {}, 'revision': None, 'orgRevision': 1}
            b = self.b(p['birim'])
            return {'status': 'linked', 'profile': dict(photo=None, first=p['first_name'], last=p['last_name'], title=', '.join(p['unvan']), unit=b['name'] if b else '', start=None, type='staff'),
                    'family': [], 'leave': None, 'tenure': None, 'prefs': {}, 'revision': 1, 'orgRevision': 1}
        if not p:
            return 404, {'error': 'Personel kaydı bulunamadı'}
        ad = {x['subject']: x['first_name'] + ' ' + x['last_name'] for x in self.kisiler}
        if yol == '/me/goals':
            return {'items': [dict(h) for h in self.hedefler], 'period': '2026 yıl sonu'}
        if yol == '/me/task-people':
            return {'items': [dict(key=tasks.key(x['subject']), name=ad[x['subject']], unit=(self.b(x['birim']) or {'name': ''})['name']) for x in self.kisiler if x['active'] and x is not p]}
        out = lambda g, kim: dict({k: g[k] for k in ('id', 'title', 'description', 'due', 'priority', 'status', 'note', 'version')}, daysLeft=(g['due'] - today()).days if g['due'] else None,  # noqa: E731
                                  created=g['created_at'], own=g['creator'] == g['assignee'], person=ad.get(g[kim], ''))
        acik = [g for g in self.gorevler if g['status'] != 'cancelled']
        return {'mine': [out(g, 'creator') for g in acik if g['assignee'] == self.ben], 'given': [out(g, 'assignee') for g in acik if g['creator'] == self.ben != g['assignee']]}

    def gorev_yaz(self, yontem, ident, d):
        t = tasks.Tasks(DogrulayanStore())
        if yontem == 'PUT':
            dogrula(t.create, self.ben, ident, d)
            to, title, description, due, priority = tasks.new_values(d)
            yapan = self.ben if to is None else next(x['subject'] for x in self.kisiler if tasks.key(x['subject']) == to)
            self.gorev(yapan, self.ben, title, oncelik=priority, id=ident, description=description, due=due)
            return 200, {'id': ident, 'version': 1}
        dogrula(t.act, self.ben, ident, d)
        kim, izinli, yeni = tasks.ACTIONS[d['action']]
        g = next((x for x in self.gorevler if x['id'] == ident and x[kim] == self.ben), None)
        if not g:
            return 404, {'error': 'Görev bulunamadı'}
        if g['version'] != d['version'] or g['status'] not in izinli:
            return 409, {'error': 'Görev güncellendi. Liste yenilendi, tekrar deneyin.'}
        g.update(status=yeni, note=tasks.text(d['note'], 500) if d['note'] else '', version=g['version'] + 1)
        return 200, {'id': ident, 'status': yeni, 'version': g['version']}

    def aile(self, kisi, action='add', eski=None, **ek):
        """Bekleyen aile bilgisi talebi; eski: bugünkü kayıt (ad, yakınlık, gün, ay, gün türü, yıl)."""
        i, p, e = len(self.aile_talep), next(x for x in self.kisiler if x['subject'] == kisi), eski or (None,) * 6
        r = dict(id=kimlik('aile', str(i)), family_id=kimlik('aile-kayit', str(i)), action=action, name='Hana', kind='child', kindName='Çocuk doğum günü', event='birth', year=2016, month=3, day=5, status='pending', note='', version=1,
                 created_at='2026-12-03T08:%02d:00+03:00' % i, decided_at=None, subject=kisi, first_name=p['first_name'], last_name=p['last_name'], registry_no=p['registry_no'], old_name=e[0], old_kind=e[1], old_day=e[2], old_month=e[3], old_event=e[4], old_year=e[5])
        r.update(ek)
        self.aile_talep.append(r)
        return r

    def iletisim(self, kisi, eski=None, **ek):
        """Bekleyen iletişim bilgisi talebi; yalnız verilen alanlar değişir. eski: karttaki bugünkü bilgiler."""
        i, p = len(self.iletisim_talep), next(x for x in self.kisiler if x['subject'] == kisi)
        r = dict({k: None for k in ILETISIM}, **{'old_' + k: (eski or {}).get(k, '') for k in ILETISIM}, id=kimlik('iletisim', str(i)), reason='', status='pending', note='', version=1, created_at='2026-12-05T08:%02d:00+03:00' % i,
                 decided_at=None, subject=kisi, first_name=p['first_name'], last_name=p['last_name'], registry_no=p['registry_no'])
        r.update(ek)
        self.iletisim_talep.append(r)
        return r

    def belge(self, kisi, kind='employment', status='received', **ek):
        i, p = len(self.belge_talep), next(x for x in self.kisiler if x['subject'] == kisi)
        r = dict(id=kimlik('belge', str(i)), kind=kind, period=None, institution='', reason='Banka kredi başvurusu için', status=status, delivery=None, note='', version=1, created_at='2026-12-04T08:%02d:00+03:00' % i,
                 updated_at='2026-12-04T09:%02d:00+03:00' % i, subject=kisi, first_name=p['first_name'], last_name=p['last_name'], unit=(self.b(p['birim']) or {}).get('name'))
        r.update(ek)
        self.belge_talep.append(r)
        return r

    def yetki(self, kod, ad, scope='kurum', **ek):
        r = dict({k: True for k in FLAGS.values()}, code=kod, name=ad, description='', scope=scope, health=kod in ('ik', 'isg'), core=False, version=1)
        r.update(ek)
        self.yetkiler.append(r)
        return r

    def yetki_yaz(self, yontem, tur, ident, d):
        D = Duties(DogrulayanStore())
        if tur == 'duties':
            dogrula(D.put, 'yonetici', ident, d)
            o = next((x for x in self.yetkiler if x['code'] == ident), None)
            if (o['version'] if o else None) != d['version']:
                return 409, {'error': 'Yetki tanımı değişti'}
            if o and o['core'] and not d['active']:
                raise Invalid('Çekirdek yetki pasife alınamaz')
            if o and any(a['duty_code'] == ident and not a['ended_at'] for a in self.atamalar) and (o['scope'] != d['scope'] or not d['active']):
                return 409, {'error': 'Atanmış yetkinin kapsamı değişmez ve pasife alınmaz; önce atamaları bitirin'}
            o = o or self.yetki(ident, d['name'], version=0)
            o.update({v: d[k] for k, v in FLAGS.items()}, name=d['name'], description=d['description'], scope=d['scope'], version=o['version'] + 1)
            return 200, {'code': ident}
        if yontem == 'PATCH':
            dogrula(D.end, 'yonetici', ident, d)
            o = next(a for a in self.atamalar if a['id'] == ident)
            if o['ended_at'] or o['version'] != d['version']:
                return 409, {'error': 'Atama değişti'}
            o.update(ended_at='2026-12-20T09:00:00+03:00', version=o['version'] + 1)
            return 200, {'ended': True}
        dogrula(D.assign, 'yonetici', ident, d)
        y = next(x for x in self.yetkiler if x['code'] == d['dutyCode'])
        if (y['scope'] == 'birim') != (d['unitId'] is not None):
            raise Invalid('Bu yetki için birim seçin')
        self.atamalar.append(dict(id=ident, subject=d['subject'], duty_code=d['dutyCode'], unit_id=d['unitId'], starts=d['starts'], ends=d['ends'], reason=d['reason'], ended_at=None, version=1))
        return 200, {'id': ident}

    def yetki_liste(self):
        t, kisi = today().isoformat(), {p['subject']: p for p in self.kisiler}
        sat = [dict(a, first_name=kisi[a['subject']]['first_name'], last_name=kisi[a['subject']]['last_name'], title=', '.join(kisi[a['subject']]['unvan']), unit=a['unit_id'] and self.bid(a['unit_id'])['name'],
                    status='bitti' if a['ended_at'] or (a['ends'] and a['ends'] < t) else 'planli' if a['starts'] > t else 'etkin') for a in self.atamalar]
        return {'duties': [dict(y, people=sum(a['duty_code'] == y['code'] and a['status'] == 'etkin' for a in sat)) for y in self.yetkiler], 'assignments': sat}

    def kart_tohum(self):  # migration 067 ile gelen tanımlar
        for i, (kod, ad, den, bel) in enumerate((('kadrolu', 'Kadrolu', False, False), ('deneme', 'Deneme süreli', True, False), ('sozlesmeli', 'Sözleşmeli', False, True))):
            self.kayit('kart', 'kturu', dict(kod=kod, ad=ad, ack='', deneme=den, belirli=bel, aktif=True), sort=i, ad=kod)
        for i, (kod, (ad, saglik)) in enumerate(hassas.BELGELER.items()):
            self.kayit('kart', 'kbelge', dict(kod=kod, ad=ad, zorunlu=True, kosul='tum', saglik=saglik, aktif=True), sort=i, ad=kod)
        self.kayit('kart', 'kdeneme', dict(varsayilan=2, azami=2, hatirlat='30, 7, 0', bitis='ik'), ad='kural')

    def oku(self, yol):
        if yol == '/admin/hr/hassas/yeni':  # yetkili oturum; yetkisiz hâl ik_personel_fixture ile denenir
            return {'yetki': dict.fromkeys(('gor', 'yaz', 'sil', 'saglik', 'saglik_yaz', 'saglik_sil'), True), 'enCokBayt': 716800, 'turler': [], 'alanlar': {}, 'belgeler': []}
        if yol == '/admin/onboarding':  # plan yok; dolu hâl ik_ise_fixture ile denenir
            return {'today': today(), 'removed': [], 'items': []}
        if yol == '/admin/hr/safety/health':
            return {'items': [] if self.saglik_kapali else self.saglik, 'kapali': self.saglik_kapali, 'yaz': True, 'sil': True}
        if yol == '/admin/hr/changes':
            return {'items': self.degisiklik, 'belgeler': {}}
        if yol == '/admin/hr/learning':
            return {'items': self.egitimler}
        if yol == '/admin/duties':
            return self.yetki_liste()
        if yol.startswith('/admin/hr/records/'):
            a = yol.split('/')[-1]
            l = sorted(self.defter[a].values(), key=lambda r: (r['kind'], r['sort']))
            ek = hr_records.zimmet_ek(l, [x for x in map(onboarding.asset_want, self.zimmet_planlari) if x]) if a == 'zimmet' else {}
            if a == 'zimmet': ek.update(getattr(self, 'zimmet_arac', {}))  # EXA-144
            if a == 'dokuman': ek = {'yetkiler': [], 'yaz': True, 'kapali': '', 'dosyalar': [], 'onaylar': {}, 'numaralar': {}, 'gozden': {}}  # dosyalı hâl ik_dokuman_fixture ile denenir
            if a == 'isg': ek = {'izin': self.isg_izin}  # A-287: bugün izinli olan ve vekili
            return {'items': l, 'log': self.defter_gunluk[a], 'today': today(), **ek}
        if yol in ('/context', '/me', '/me/tasks', '/me/task-people', '/me/goals'):
            return self.me(yol)
        if yol == '/admin/family-requests':
            return {'items': [r for r in self.aile_talep if r['status'] == 'pending']}
        if yol == '/admin/contact-requests':
            return {'items': [r for r in self.iletisim_talep if r['status'] == 'pending']}
        if yol == '/admin/document-requests':
            return {'items': self.belge_talep}
        if yol == '/admin/hr/reports':
            ad, pu = {p['subject']: p for p in self.kisiler}, [r['data']['subject'] for r in self.tanim if r['kind'] == 'timekeeper' and r['active']]
            return {'today': today(), 'actor': 'kisi-0', 'timekeeper': 'kisi-0' in pu, 'candidates': [dict(subject=s, name=ad[s]['first_name'] + ' ' + ad[s]['last_name'], title=', '.join(ad[s]['unvan'])) for s in dict.fromkeys(self.rapor_aday + pu)],
                    'reminders': {r['id']: self.hatirlat.get(r['data']['event'], []) for r in self.tanim if r['kind'] == 'report_rule' and r['active']}, 'runs': self.raporlar[::-1][:20], 'lastRuns': {r['template_id']: r['created_at'] for r in self.raporlar if r['template_id']}}
        if yol.startswith('/admin/hr/reports/data/'):
            k, q = yol.split('/')[-1].split('?')
            a, b = (x.split('=')[1] for x in q.split('&'))
            aralik(a, b)
            return {'from': a, 'to': b, 'items': [r for r in self.rapor_veri.get(k, []) if a <= r.get('day', a) <= b]}
        if yol == '/admin/hr/definitions':
            return {'today': today(), 'rule': RULE, 'items': [{k: r[k] for k in ('id', 'kind', 'data', 'active', 'version', 'updated_at')} for r in self.tanim], 'log': self.gunluk[::-1], 'notices': bildirim_metni.liste(), 'seen': self.tanim_okunan}
        if yol.startswith('/admin/hr/definitions/') and yol.endswith('/log'):
            return {'items': [r for r in self.gunluk[::-1] if r['kind'] == yol.split('/')[4]]}
        if yol.split('?')[0] == '/admin/hr/audit':
            q = dict(parse_qsl(yol.partition('?')[2])); L = [r for r in self.denetim if q.get('module', r['module']) == r['module'] and q.get('q', '') in r['by'] and r['at'] < q.get('before', '9')]
            return {'modules': [{'code': k, 'name': v} for k, v in MODUL.items()], 'more': len(L) > 2, 'items': L[:2]}
        if yol == '/admin/hr/delegations':
            izin = [dict({k: r[k] for k in ('id', 'deputy', 'starts', 'ends', 'status', 'manager_status', 'created_at', 'updated_at')}, principal=r['subject'], source='leave') for r in self.talepler if r['deputy']]
            return {'today': today(), 'items': [dict(r, permissions=self.verilen.get(r['id'])) for r in self.vekalet + izin]}
        if yol == '/admin/hr/page':
            t = {g: dict(values={**v, **self.metin.get(g, ({}, None))[0]}, version=self.metin.get(g, ({}, None))[1]) for g, v in benim.TEXTS.items()}
            return {'today': today(), 'texts': t, 'topics': self.konular, 'announcements': [d for d in self.duyurular if {'kind': 'announcement', 'id': d['id']} not in self.silinen], 'removed': self.silinen, 'log': self.sayfa_gunluk[::-1]}
        if yol == '/me/notices': return {'today': today(), 'items': []}
        if yol == '/admin/hr/notices':  # boş liste; tebliğ akışının sahte deposu test_ik_teblig_gercek_browser içindedir
            return dict(today=str(today()), hazirlar=True, kurum=True, birimler=None, items=[], ayar=dict(ana_sn=60, bilgi_sn=60, onay_sn=90, dosya_mb=None, amir_gun=1, ik_gun=3, izin_gun=3, gozden_ay=12, version=1), turler=[], gruplar=[], yerler=[], hazir=[], duzen=dict(kisaltma='DFD', ayrac='-', rev='R', talimatSeri='', kurum='Kurum', logoYer='sol', logo=None, renk='#1147b8', alanlar=[], alt='', version=1), seriler=[], unvanlar=None, unvanEtkin=True, numarasiz=0)
        if yol == '/admin/hr/notice-archive': return dict(items=[])
        if yol == '/admin/hr/reminders':
            return self.hatirlatma()
        if yol == '/admin/hr/summary':
            t = today()
            return dict({'today': t, 'onLeave': [{k: r[k] for k in ('subject', 'starts', 'ends')} for r in self.talepler if r['status'] in ('approved', 'completed') and r['starts'] <= t <= r['ends']],
                         'delegations': {'n': 2, 'now': 1}, 'waiting': {'advance': 1, 'expense': 2, 'overtime': 3}, 'pending': [], 'averageAge': None, 'ageKnown': 0, 'birthdays': []}, **self.ozet)
        if yol == '/admin/leave-requests':
            ad = {p['subject']: p for p in self.kisiler}
            return {'items': [dict(r, first_name=ad[r['subject']]['first_name'], last_name=ad[r['subject']]['last_name'], manager_first=r['manager'] and ad[r['manager']]['first_name'],
                                   manager_last=r['manager'] and ad[r['manager']]['last_name'], entered_first=r['entered_by'] and ad[r['entered_by']]['first_name'],
                                   entered_last=r['entered_by'] and ad[r['entered_by']]['last_name']) for r in sorted(self.talepler, key=lambda r: r['status'] != 'pending')]}
        if yol == '/admin/leave-overview':
            now, people = today(), []
            for p in self.kisiler:
                if p['active']:
                    b, t = self.bakiye.get(p['subject'], {}), [r for r in self.talepler if r['subject'] == p['subject'] and r['kind'] == 'annual']
                    people.append(dict(subject=p['subject'], version=p['version'], **{k: b.get(k) for k in ('carry', 'earned', 'used', 'pending', 'as_of', 'reference')},
                                       reserved=sum(r['charged'] for r in t if r['status'] == 'approved'), requested=sum(r['requested'] for r in t if r['status'] == 'pending')))
                    people[-1].update(entitled=entitlement(date.fromisoformat(str(p['start_date'])[:10]) if p.get('start_date') else None, None, (self.izin_ayar.get('tenure') or {'data': {'b1': 0, 'b2': 0, 'b3': 0}})['data'], now),
                                      carry_due=carry_due((self.izin_ayar.get('carry') or {'data': None})['data'], dict(b, as_of=b.get('as_of')), None, now))
            return {'today': now, 'types': [t for t in self.izin_turleri if t['active']], 'settings': self.izin_ayar,
                    'allTypes': [dict(t, used=sum(r['kind'] == t['code'] for r in self.talepler)) for t in self.izin_turleri], 'notice': '', 'people': people, 'total': len(self.talepler) if self.talep_toplam is None else self.talep_toplam,
                    'holidays': [{x: h[x] for x in ('title', 'starts', 'ends', 'half_day')} for y in (now.year - 1, now.year, now.year + 1) for h in fixed(y)]}
        tur = {t['code']: t for t in self.turler}
        if yol == '/admin/context':
            return {'subject': 'kisi-0', 'csrf': CSRF}
        if yol == '/admin/cities':
            return {'cities': [dict(code=a.lower().replace('i̇', 'i'), name=a, active=True, version=1) for a in SEHIRLER], 'images': [], 'default': {}}
        if yol == '/admin/unit-types':
            return {'items': [dict(t, unit_count=sum(u['tur'] == t['code'] for u in self.birimler)) for t in self.turler]}
        if yol == '/admin/titles?all=1':
            g = {x['id']: x['name'] for x in self.gruplar}
            return {'groups': self.gruplar, 'items': [dict(t, group_name=g[t['group_id']], used_count=sum(t['name'] in p['unvan'] for p in self.kisiler)) for t in self.unvanlar]}
        if yol == '/admin/units':
            ad = {p['subject']: p for p in self.kisiler}
            out = []
            for u in self.birimler:
                t, f, y = tur.get(u['tur']), self.bid(u['fb']), ad.get(u['yon'])
                p = self.b(u['parent']) if u['parent'] else None
                out.append(unit_row(dict(id=u['id'], code=u['code'], name=u['name'], parent_id=p['id'] if p else None, active=u['active'], version=u['version'],
                                         unit_type_id=t['id'] if t else None, type_name=t and t['name'], type_active=t and t['active'], type_default_title=t and t['default_manager_title'],
                                         manager_title_raw=u['mt'], manager_subject=u['yon'], manager_first=y and y['first_name'], manager_last=y and y['last_name'],
                                         functional_unit_id=u['fb'], functional_code=f and f['code'], functional_name=f and f['name'], city_code=u['city'], location_id=u.get('yer'), hazard_class=u['hazard'],
                                         sort_order=u['ord'], titles=[dict(id=self.unvan(x)['id'], name=x, **dict(zip(('norm', 'version'), self.norm.get((u['code'], x), (None, 1))))) for x in u['titles']])))
            return {'items': out}
        if yol == '/admin/locations':
            return {'items': [dict(x, city=next((a for a in SEHIRLER if a.lower().replace('i̇', 'i') == x['city_code']), None)) for x in self.lokasyonlar]}
        if yol == '/admin/org/changes':
            return {'items': self.org_log[::-1]}
        if yol == '/admin/org/hidden':
            return self.gizli
        if yol == '/admin/org/history':
            return {'since': min(self.gecmis) if self.gecmis else today().isoformat(), 'days': sorted(self.gecmis, reverse=True)}
        if yol.startswith('/admin/org/history/'):
            return self.gecmis.get(yol.split('/')[-1]) or (404, {'error': 'Bu tarih için yapı kaydı yok'})
        if yol == '/admin/directory-users':
            return {'items': []}
        if yol == '/admin/hr/people':
            out = []
            for p in self.kisiler:
                b = self.b(p['birim'])
                out.append(dict(subject=p['subject'], registry_no=p['registry_no'], first_name=p['first_name'], last_name=p['last_name'], title=', '.join(p['unvan']),
                                unit_id=b['id'] if b else None, unit=b['name'] if b else None, start_date=p.get('basla', '2020-01-06'), account_type='staff', active=p['active'], version=1,
                                **{k: p.get(k) for k in ('gender', 'probation_end', 'leave_date', 'hazard_class', 'vehicle_use')},
                                titles=[{'id': self.unvan(x)['id'], 'name': x, 'vehicle_use': self.unvan(x).get('vehicle_use', False)} for x in p['unvan']], manager=self.amir(p), photo=self.fotolar.get(p['subject']), **({'past': p['past']} if p.get('past') else {})))
            return {'items': out}
        return None

    def amir(self, p):
        b = self.b(p['birim'])
        while b:
            if b['yon'] and b['yon'] != p['subject']:
                return b['yon']
            b = self.b(b['parent']) if b['parent'] else None
        return None

    def izin_yonet(self, yontem, bol, d):
        """İzin tanımları, İK adına giriş ve vekil; gövde leave_admin.py'nin gerçek doğrulayıcısından geçer."""
        m, k, eski = LeaveAdmin(DogrulayanStore()), bol[3] if len(bol) > 3 else None, (409, {'error': 'Kayıt değişti. Güncel bilgiyi yeniden alın.'})
        if bol[2] == 'leave-settings':
            dogrula(m.put_setting, 'yonetici', k, d)
            o = self.izin_ayar.get(k)
            if (o['version'] if o else None) != d['version']:
                return eski
            if d['data'] is None:
                del self.izin_ayar[k]
            else:
                self.izin_ayar[k] = {'data': d['data'], 'version': (o['version'] if o else 0) + 1}
            return 200, {'key': k}
        if bol[2] == 'leave-type-order':
            dogrula(m.order, 'yonetici', d)
            if d['previous'] != [t['code'] for t in self.izin_turleri]:
                return eski
            self.izin_turleri.sort(key=lambda t: d['codes'].index(t['code']))
            return 200, {'codes': d['codes']}
        if bol[2] == 'leave-types':
            o = next((t for t in self.izin_turleri if t['code'] == k), None)
            if yontem == 'PUT':
                if d['version'] is None:
                    v = type_values(d)
                    self.izin_turleri.append(dict(IZIN_BOS, **v, code=type_code(k)))
                    return 200, {'code': type_code(k), 'version': 1}
                if o['version'] != d['version']:
                    return eski
                o.update(type_values(d, o), version=o['version'] + 1)
                return 200, {'code': k, 'version': o['version']}
            dogrula(m.set_active if yontem == 'PATCH' else m.delete_type, 'yonetici', k, d)
            if o['version'] != d['version']:
                return eski
            assert not o['locked']
            if yontem == 'PATCH':
                o.update(active=d['active'], version=o['version'] + 1)
            else:
                assert not any(r['kind'] == k for r in self.talepler)
                self.izin_turleri.remove(o)
            return 200, {'code': k}
        sub, ident, p = bol[3], bol[4], next(x for x in self.kisiler if x['subject'] == bol[3])
        if yontem == 'PUT':
            dogrula(m.enter, 'yonetici', sub, ident, d)
            if p['version'] != d['version']:
                return eski
            r = self.talep(sub, d['kind'], date.fromisoformat(d['start']), (date.fromisoformat(d['end']) - date.fromisoformat(d['start'])).days + 1, entered_by='kisi-0', document_ref=d['document'], id=ident,
                           return_date=date.fromisoformat(d['returnDate']))
            r['requested'] = float(d['days'])
            return 200, {'id': ident, 'status': 'pending', 'version': 1}
        dogrula(m.deputy, 'yonetici', sub, ident, d)
        o = next(r for r in self.talepler if r['id'] == ident)
        if o['version'] != d['version']:
            return eski
        o.update(deputy=d['deputy'], deputy_by='kisi-0', version=o['version'] + 1)
        return 200, {'id': ident, 'version': o['version']}

    def yaz(self, yontem, yol, d):
        st, bol = DogrulayanStore(), yol.split('/')
        ident = bol[3] if len(bol) > 3 else None
        if yol.startswith('/me/goals/'):
            h = next(x for x in self.hedefler if x['id'] == yol.split('/')[3])
            dogrula(bildirim.Goals(DogrulayanStore()).update, self.ben, h['id'], d)
            if d['version'] != h['version']:
                return 409, {'error': 'Hedef ilerlemesi değişti. Güncel bilgiyi yeniden alın'}
            h.update(progress=d['progress'], note=d['note'], version=(h['version'] or 0) + 1, updatedAt=today().isoformat())
            return 200, {'version': h['version']}
        if bol[2:4] == ['hr', 'records']:
            return self.kayit_yaz(bol[4], d)
        if yol in ('/admin/hr/performance/remind', '/admin/hr/safety/program/notify') or yol.endswith('/remind'):  # günde bir kez
            ilk, self.hatirlatilan = (yol, str(d)) not in self.hatirlatilan, self.hatirlatilan | {(yol, str(d))}
            return 200, {'sent': int(ilk), 'managers': 0, 'waiting': 1}
        if bol[2:5] == ['hr', 'safety', 'health']:
            return self.saglik_yaz(yontem, bol[5], d)
        if bol[2:4] == ['hr', 'people'] and bol[5] == 'learning':
            hr_records.shape(d, ('trainingId', 'completed', 'expires'))
            assert d['trainingId'] in {x['data']['kid'] for x in self.defter['isg'].values() if x['kind'] == 'egturu'} and d['expires'] > d['completed'] <= today().isoformat()
            self.egitimler = [e for e in self.egitimler if (e['subject'], e['training_id']) != (bol[4], d['trainingId'])] + [dict(id=bol[6], subject=bol[4], training_id=d['trainingId'], completed=d['completed'], expires=d['expires'])]
            return 200, {'id': bol[6]}
        if bol[1:3] == ['me', 'tasks']:
            return self.gorev_yaz(yontem, ident, d)
        if bol[2] in ('duties', 'duty-assignments'):
            return self.yetki_yaz(yontem, bol[2], ident, d)
        surum = lambda o: (409, {'error': 'Kayıt değişti. Güncel bilgiyi yeniden alın.'}) if (o['version'] if o else None) != d['version'] else None  # noqa: E731
        if bol[2:4] == ['hr', 'reports']:
            dogrula(IkRapor(st, None).calisti, 'kisi-0', bol[5], d)
            self.raporlar.append(dict(id=bol[5], template_id=d['templateId'], origin='elle', by='Aiko Tanaka', title='', created_at='2026-12-07T09:%02d:00+03:00' % len(self.raporlar), **{k: d[k] for k in ('name', 'source', 'format', 'params', 'rows')}))
            return 200, {'id': bol[5]}
        if bol[2:] == ['hr', 'definitions', 'seen']:
            self.tanim_okunan = max(self.tanim_okunan, d['logId'])
            return 200, {'seen': self.tanim_okunan}
        if bol[2:4] in (['hr', 'page'], ['hr', 'announcements']):
            return self.sayfa_yaz(yontem, bol, d)
        if bol[2:4] == ['hr', 'reminders']:
            R = bildirim.Reminders(DogrulayanStore())
            if bol[4] == 'read':
                dogrula(R.mark, self.ben, d)
                self.okunan = self.okunan | set(d['keys']) if d['read'] else self.okunan - set(d['keys'])
                return 200, {'ok': True}
            dogrula(R.put_preferences, self.ben, d)
            if (self.tercih or (0, None))[1] != d['version']:
                return 409, {'error': 'Tercihler başka bir oturumda değişti. Güncel bilgiyi yeniden alın'}
            self.tercih = (bildirim.preference_values(d), (d['version'] or 0) + 1)
            return 200, {'version': self.tercih[1]}
        if bol[2:4] == ['hr', 'definitions']:
            return self.tanim_yaz(yontem, bol[4], bol[5], d)
        if bol[2:4] == ['hr', 'delegations']:
            return self.vekalet_yaz(yontem, bol[4], d)
        if bol[2] in ('leave-types', 'leave-type-order', 'leave-settings') or bol[2] == 'leave-requests' and (yontem == 'PUT' or bol[-1] == 'deputy'):
            return self.izin_yonet(yontem, bol, d)
        if bol[2] == 'leave-requests':
            dogrula(LeaveWorkflow(st).decide, 'yonetici', ident, bol[4], d)
            o = next(r for r in self.talepler if r['id'] == bol[4] and r['subject'] == ident)
            _, islem, n = decision_values(d)
            if surum(o):
                return surum(o)
            if islem == 'approve' and o['manager_status'] == 'pending':
                return 409, {'error': 'Amir onayı bekleniyor; İK onayı amir onayından sonra açılır'}
            try:
                yeni = transition(o['status'], islem)
            except Conflict as e:
                return 409, {'error': str(e)}
            if islem == 'complete' and o['kind'] == 'annual':
                self.bakiye[ident]['used'] += o['charged']
            o.update(status=yeni, version=o['version'] + 1, updated_at='2026-12-02T10:00:00+03:00')
            if n is not None:
                o['charged'] = float(n)
            return 200, {'id': o['id'], 'status': yeni, 'version': o['version']}
        if bol[2] == 'contact-requests':
            dogrula(ContactRequests(st).decide, 'yonetici', ident, d)
            o = next(r for r in self.iletisim_talep if r['id'] == ident)
            if o['version'] != d['version'] or o['status'] != 'pending':
                return 409, {'error': 'Talep güncellendi'}
            o.update(status={'approve': 'approved', 'reject': 'rejected'}[d['action']], version=o['version'] + 1, note=d['note'] or '')
            return 200, {'id': ident, 'status': o['status']}
        if bol[2] in ('family-requests', 'document-requests'):
            aile = bol[2] == 'family-requests'
            dogrula((FamilyRequests if aile else DocumentRequests)(st).decide, 'yonetici', ident, d)
            o = next(r for r in (self.aile_talep if aile else self.belge_talep) if r['id'] == ident)
            if o['version'] != d['version'] or o['status'] not in (('pending',) if aile else FROM[d['action']]):
                return 409, {'error': 'Talep güncellendi'}
            o.update(status={'approve': 'approved', 'reject': 'rejected'}[d['action']] if aile else TO[d['action']], version=o['version'] + 1, note=d['note'] or '')
            if not aile:
                o['delivery'] = d['delivery']
            return 200, {'id': ident, 'status': o['status']}
        if bol[2] == 'leave':
            dogrula(st.put_leave, 'yonetici', ident, d)
            o = next(p for p in self.kisiler if p['subject'] == ident)
            if surum(o):
                return surum(o)
            self.bakiye[ident] = dict({k: float(d[k]) for k in ('carry', 'earned', 'used', 'pending')}, as_of=d['asOf'], reference=d['reference'])
            o['version'] += 1
            return 200, {'version': o['version']}
        if bol[2] == 'locations' or bol[2] == 'org' or bol[2] == 'units' and (len(bol) > 4 or yontem == 'DELETE'):
            return self.org_yaz(yontem, bol, d)
        if bol[2] == 'units':
            dogrula(st.put_unit, 'yonetici', ident, d)
            o = self.bid(ident)
            if surum(o):
                return surum(o)
            if not o:
                o = dict(id=ident, version=0, tur=None, mt=None, yon=None, fb=None, city=None, hazard=None, ord=0, titles=[])
                self.birimler.append(o)
            p = self.bid(d['parentId'])
            o.update(code=d['code'], name=d['name'], parent=p['code'] if p else None, active=d['active'], version=o['version'] + 1)
            if 'typeId' in d:
                o['tur'] = next((t['code'] for t in self.turler if t['id'] == d['typeId']), None)
            for a, k in (('managerTitle', 'mt'), ('functionalUnitId', 'fb'), ('cityCode', 'city'), ('hazardClass', 'hazard'), ('locationId', 'yer')):
                if a in d:
                    o[k] = d[a]
            if d.get('locationId'):
                o['city'] = next(x['city_code'] for x in self.lokasyonlar if x['id'] == d['locationId'])
            self.org_kayit('birim', ident, o['name'], 'Birim eklendi' if o['version'] == 1 else 'Güncellendi: ad')
            return 200, {'id': ident, 'version': o['version']}
        if bol[2] == 'unit-types':
            o = next((t for t in self.turler if t['id'] == ident), None)
            dogrula(st.delete_unit_type if yontem == 'DELETE' else st.put_unit_type, 'yonetici', ident, d)
            if surum(o):
                return surum(o)
            if yontem == 'DELETE':
                self.turler.remove(o)
                return 200, {'deleted': True}
            if not o:
                o = dict(id=ident, version=0)
                self.turler.append(o)
            o.update(code=d['code'], name=d['name'], default_manager_title=d['defaultManagerTitle'], sort_order=d['sortOrder'], active=d['active'], version=o['version'] + 1)
            return 200, {'id': ident, 'version': o['version']}
        un = Titles(st)
        if ident is None:
            dogrula(un.add, 'yonetici', d)
            t = dict(id=kimlik('unvan', d['name']), name=d['name'], group_id=d['groupId'], active=True, merged_into=None, version=1, vehicle_use=False)
            self.unvanlar.append(t)
            return 200, {'created': True, 'id': t['id'], 'name': t['name'], 'groupId': t['group_id']}
        t = next(x for x in self.unvanlar if x['id'] == ident)
        if yol.endswith('/merge'):
            dogrula(un.merge, 'yonetici', ident, d)
            if surum(t):
                return surum(t)
            h = next(x for x in self.unvanlar if x['id'] == d['targetId'])
            n = 0
            for p in self.kisiler:
                if t['name'] in p['unvan']:
                    p['unvan'] = [h['name'] if x == t['name'] else x for x in p['unvan']]
                    n += 1
            t.update(active=False, merged_into=h['id'], version=t['version'] + 1)
            return 200, {'moved': n, 'targetId': h['id'], 'units': self.yonetici_degis(t['name'], h['name'])}
        dogrula(un.update, 'yonetici', ident, d)
        if surum(t):
            return surum(t)
        if t['active'] and d.get('active') is False and any(b['mt'] == t['name'] for b in self.birimler):
            return 409, {'error': 'Bu unvan yönetici unvanı olarak kullanılıyor: ' + next(b['name'] for b in self.birimler if b['mt'] == t['name'])}
        n = self.yonetici_degis(t['name'], d['name']) if d.get('name', t['name']) != t['name'] else 0
        t.update(name=d.get('name', t['name']), group_id=d.get('groupId', t['group_id']), active=d.get('active', t['active']), version=t['version'] + 1)
        return 200, {'id': ident, 'version': t['version'], 'units': n}

    def saglik_yaz(self, yontem, ident, d):
        """Şifresiz bellek kaydı; alan kuralı isg_saglik.py'den (şifreleme, yetki ve kayıt PostgreSQL testinde)."""
        o = next((x for x in self.saglik if x['id'] == ident), None)
        if (o['version'] if o else None) != d['version']:
            return 409, {'error': isg_saglik.DEGISTI}
        if yontem == 'DELETE':
            self.saglik = [x for x in self.saglik if x is not o]
            return 200, {'silindi': True}
        v = isg_saglik.muayene(d['data']) if d['tur'] == 'muayene' else isg_saglik.talep(d['data'], o and o['data'])
        self.saglik = [x for x in self.saglik if x is not o] + [{'id': ident, 'subject': d['subject'], 'tur': d['tur'], 'version': (d['version'] or 0) + 1, 'data': v}]
        return 200, {'id': ident, 'version': (d['version'] or 0) + 1, 'sent': int(d['tur'] == 'talep')}
    def hatirlatma(self):
        s, v = (self.tercih or (bildirim.DEFAULT, None))
        l, ad = [], {p['subject']: p['first_name'] + ' ' + p['last_name'] for p in self.kisiler}
        if s['portal']['completed']:
            l += [dict(key='completed:' + r['id'], kind='completed', ref=r['id'], subject=r['subject'], name=ad[r['subject']], title=r['kind_name'], starts=r['starts'], date=r['ends'], left=(r['ends'] - today()).days)
                  for r in self.talepler if r['status'] == 'approved' and r['ends'] < today()]
        for tur, alan in (('probation', 'probation_end'), ('contract', 'contract_end')):
            for p in self.kisiler:
                g = p.get(alan) and (date.fromisoformat(str(p[alan])) - today()).days
                k = bildirim.stage(s['lead'][tur], g) if g is not None and s['portal'][tur] else None
                if k is not None:
                    l.append(dict(key='%s:%s:%s:%d' % (tur, p['subject'], p[alan], k), kind=tur, ref=p['subject'], subject=p['subject'], name=ad[p['subject']], title='', date=p[alan], left=g))
        for i in l:
            i['read'] = i['key'] in self.okunan
        return {'items': l, 'unread': sum(not i['read'] for i in l), 'quietNow': False, 'preferences': dict(s, version=v), 'defaults': bildirim.DEFAULT, 'linked': self.ben in ad}

    def sayfa_yaz(self, yontem, bol, d):
        """Benim Sayfam Yönetimi yazmaları; gövde sunucunun gerçek doğrulayıcısından geçer."""
        P, ayni = benim.Page(DogrulayanStore()), (409, {'error': benim.CHANGED})
        gunluk = lambda kind, act, old, new: self.sayfa_gunluk.append(dict(id=1000 + len(self.sayfa_gunluk), kind=kind, action=act, old=old, new=new, by='Aiko Tanaka', at='2026-12-06T10:%02d:00+03:00' % len(self.sayfa_gunluk)))  # noqa: E731
        if bol[3] == 'announcements':
            o = next((x for x in self.duyurular if x['id'] == bol[4]), None)
            dogrula(P.put_announcement, 'a', bol[4], d) if yontem == 'PUT' else dogrula(P.remove, 'a', 'announcement', bol[4], d)
            if (o['version'] if o else None) != d['version']:
                return ayni
            if yontem == 'DELETE':
                self.silinen.append({'kind': 'announcement', 'id': bol[4]})
                gunluk('announcement', 'delete', {'title': o['payload']['title'], 'active': o['active']}, None)
                return 200, {'removed': True}
            y = dict(id=bol[4], payload=benim.announcement_values(d['payload']), active=d['active'], version=(o['version'] if o else 0) + 1)
            gunluk('announcement', 'update' if o else 'add', o and {'title': o['payload']['title'], 'active': o['active']}, {'title': y['payload']['title'], 'active': y['active']})
            self.duyurular = [y] + [x for x in self.duyurular if x is not o]
            return 200, {'id': bol[4]}
        if bol[4] == 'reset':
            dogrula(P.reset, 'a', d)
            self.metin, self.tanim = {}, [r for r in self.tanim if r['kind'] != 'component']
            return 200, {'reset': 1}
        if bol[4] == 'texts':
            dogrula(P.put_text, 'a', bol[5], d)
            if self.metin.get(bol[5], (0, None))[1] != d['version']:
                return ayni
            self.metin[bol[5]] = (benim.text_values(bol[5], d['values']), (d['version'] or 0) + 1)
            gunluk('page_text', 'update', None, dict(d['values'], active=True))
            return 200, {'version': self.metin[bol[5]][1]}
        o = next((x for x in self.konular if x['id'] == bol[5]), None)
        dogrula(P.put_topic if yontem == 'PUT' else P.delete_topic, 'a', bol[5], d)
        if (o['version'] if o else None) != d['version']:
            return ayni
        if yontem == 'DELETE':
            self.konular.remove(o)
        else:
            _, ad, birim, aktif = benim.topic_values(d)
            y = dict(id=bol[5], type=d['type'], name=ad, unitId=birim, active=aktif, version=(d['version'] or 0) + 1)
            self.konular = [y if x is o else x for x in self.konular] + ([] if o else [y])
        return 200, {'id': bol[5]}

    def tanim_ekle(self, kind, data, active=True):
        key, data = values(kind, data)
        r = dict(id=kimlik('tanim', str(len(self.gunluk))), kind=kind, key=key, data=data, active=active, version=1, updated_at='2026-12-05T09:00:00+03:00')
        self.tanim.append(r)
        self.gunluk.append(dict(id=len(self.gunluk) + 1, kind=kind, action='add', old=None, new=dict(data, active=active), by='Aiko Tanaka', at='2026-12-05T09:%02d:00+03:00' % (len(self.gunluk) % 60)))
        return r

    def tanim_yaz(self, yontem, kind, ident, d):
        h, o = HrDefinitions(DogrulayanStore()), next((r for r in self.tanim if r['id'] == ident), None)
        dogrula(h.put if yontem == 'PUT' else h.delete, 'kisi-0', kind, ident, d)
        if (o['version'] if o else None) != d['version']:
            return 409, {'error': 'Kayıt değişti. Güncel bilgiyi yeniden alın'}
        if kind == 'timekeeper' and o and not d.get('active') and sum(r['kind'] == kind and r['active'] for r in self.tanim) == 1:
            return 409, {'error': 'En az bir puantör kalmalı'}
        eski = dict(o['data'], active=o['active']) if o else None
        if yontem == 'DELETE':
            self.tanim.remove(o)
            yeni, kod = None, {'deleted': True}
        else:
            if any(r['kind'] == kind and r['key'] == values(kind, d['data'])[0] and r is not o for r in self.tanim):
                return 409, {'error': 'Bu kayıt zaten var'}
            if kind == 'worktime' and d['data']['default']:
                for r in self.tanim:
                    if r['kind'] == kind and r is not o and r['data']['default']:
                        r.update(data=dict(r['data'], default=False), version=r['version'] + 1)
            if kind == 'worktime' and not any(r['kind'] == kind and r['data']['default'] and r is not o for r in self.tanim):
                d = dict(d, data=dict(d['data'], default=True))  # ilk şablon varsayılan olur
            y = self.tanim_ekle(kind, d['data'], d['active'])
            self.gunluk.pop()
            if o:
                self.tanim.remove(y)
                o.update(key=y['key'], data=y['data'], active=y['active'], version=o['version'] + 1)
            else:
                y['id'] = ident
            yeni, kod = dict(y['data'], active=y['active']), {'id': ident, 'version': (o or y)['version']}
        self.gunluk.append(dict(id=len(self.gunluk) + 1, kind=kind, action='delete' if yeni is None else 'update' if o else 'add', old=eski, new=yeni, by='Aiko Tanaka', at='2026-12-06T09:%02d:00+03:00' % (len(self.gunluk) % 60)))
        return 200, kod

    def vekalet_yaz(self, yontem, ident, d):
        v = Delegations(DogrulayanStore())
        dogrula(v.create if yontem == 'PUT' else v.cancel, 'kisi-0', ident, d)
        if yontem == 'PUT':
            a, b = date.fromisoformat(d['starts']), date.fromisoformat(d['ends'])
            if any(r['principal'] == d['principal'] and r['status'] == 'active' and r['starts'] <= b and r['ends'] >= a for r in self.vekalet):
                return 409, {'error': 'Bu kişinin seçilen tarihlerde başka vekili var'}
            self.vekalet.append(dict(d, id=ident, starts=a, ends=b, status='active', cancel_reason='', version=1, source='manual', by_first='Aiko', by_last='Tanaka', created_at='2026-12-06T10:00:00+03:00', updated_at='2026-12-06T10:00:00+03:00'))
            return 200, {'id': ident, 'version': 1}
        o = next(r for r in self.vekalet if r['id'] == ident)
        if o['version'] != d['version'] or o['status'] != 'active':
            return 409, {'error': 'Kayıt değişti. Güncel bilgiyi yeniden alın'}
        o.update(status='cancelled', cancel_reason=d['reason'], version=o['version'] + 1, updated_at='2026-12-07T10:00:00+03:00')
        return 200, {'id': ident, 'status': 'cancelled'}

    def org_kayit(self, tab, ident, ad, op):
        self.org_log.append(dict(id=len(self.org_log) + 1, tab=tab, target=ident, name=ad, op=op, at='2026-12-20T09:%02d:00+03:00' % (len(self.org_log) % 60), subject='kisi-0', by='Aiko Tanaka'))

    def org_yaz(self, yontem, bol, d):
        """organizasyon.py'nin yazmaları: gövde gerçek doğrulayıcıdan geçer, sonuç bellekte tutulur."""
        o, ident = Organizasyon(DogrulayanStore()), bol[3]
        if bol[2] == 'org':
            dogrula(o.gizli_yaz, 'yonetici', d)
            if d['version'] != self.gizli['version']:
                return 409, {'error': 'Gizlenenler listesi değişti. Güncel liste yüklendi; işlemi yeniden yapın.'}
            self.gizli = {'items': d['items'], 'version': d['version'] + 1}
            return 200, self.gizli
        if bol[2] == 'locations':
            dogrula(o.lokasyon_yaz, 'yonetici', ident, d)
            x = next((x for x in self.lokasyonlar if x['id'] == ident), None)
            if (x['version'] if x else None) != d['version']:
                return 409, {'error': 'Lokasyon değişti. Güncel bilgiyi yeniden alın.'}
            yeni = dict(name=d['name'], kind=d['kind'], city_code=d['cityCode'], address=d['address'], parent_id=d['parentId'], active=d['active'])
            if x:
                x.update(yeni, version=x['version'] + 1)
            else:
                x = dict(yeni, id=ident, version=1)
                self.lokasyonlar.append(x)
            self.org_kayit('lok', ident, d['name'], 'Lokasyon eklendi' if x['version'] == 1 else 'Güncellendi: adres')
            return 200, {'id': ident, 'version': x['version']}
        b = self.bid(ident)
        if len(bol) > 4 and bol[4] == 'titles':
            dogrula(o.kadro_yaz, 'yonetici', ident, bol[5], d)
            ad = next(t['name'] for t in self.unvanlar if t['id'] == bol[5])
            eski = self.norm.get((b['code'], ad), [None, 1]) if ad in b['titles'] else [None, None]
            if eski[1] != d['version']:
                return 409, {'error': 'Kadro değişti. Güncel bilgiyi yeniden alın.'}
            if ad not in b['titles']:
                b['titles'].append(ad)
            self.norm[b['code'], ad] = [d['norm'], (eski[1] or 0) + 1]
            if d['norm'] == 0:
                b['titles'].remove(ad)
                del self.norm[b['code'], ad]
            self.org_kayit('kadro', ident, b['name'], 'Kadro: %s %s → %s' % (ad, '—' if eski[0] is None else eski[0], d['norm']))
            return 200, {'norm': d['norm'] or None, 'version': (eski[1] or 0) + 1}
        dogrula(o.birim_sil if yontem == 'DELETE' else o.birim_tasi, 'yonetici', ident, d)
        if b['version'] != d['version']:
            return 409, {'error': 'Birim değişti'}
        if yontem == 'DELETE':
            if b['titles']:
                return 409, {'error': 'Birim silinemez: %d unvan kadrosu tanımlı. Birimi pasife alabilirsiniz.' % len(b['titles'])}
            self.birimler.remove(b)
            self.org_kayit('birim', ident, b['name'], 'Birim silindi')
            return 200, {'deleted': True}
        k = sorted((x for x in self.birimler if x['parent'] == b['parent']), key=lambda x: x['ord'])
        i = k.index(b)
        e = k[i + (-1 if d['direction'] == 'up' else 1)]
        b['ord'], e['ord'] = e['ord'], b['ord']
        for x in (b, e):
            x['version'] += 1
        self.org_kayit('birim', ident, b['name'], 'Sıra değiştirildi (%s)' % ('yukarı' if d['direction'] == 'up' else 'aşağı'))
        return 200, {'ok': True}

    def portal(self, yontem, islem, d):
        """Portal Yönetimi API'si (Sistem Ayarları): (durum, yanıt); kayıtsız başlangıç durumu."""
        return {('GET', 'session_view'): (200, {'session': {k: {'minutes': 120, 'default': 120, 'min': 15, 'max': 480, 'version': 0} for k in ('portal_session_idle_minutes', 'admin_reverify_idle_minutes')}}),
                ('GET', 'audit'): (200, [])}[yontem, islem]

    def handler(self, sonraki):
        """Playwright yönlendirmesi: yönetici API'si burada, kalan her şey sonraki(route) ile Flask test uygulamasında."""
        def handle(route):
            r = route.request
            yol = r.url[len(fx.BASE):]
            if r.url.startswith(fx.BASE + PORTAL):
                assert r.method == 'GET' or r.headers.get('x-csrf-token') == CSRF
                kod, j = self.portal(r.method, r.url[len(fx.BASE + PORTAL):], json.loads(r.post_data) if r.method != 'GET' else None)
                if kod == 'kes':
                    return route.abort()
                return route.fulfill(status=kod, content_type='text/html' if kod == 403 else 'application/json', body='<!doctype html><title>x</title>' if kod == 403 else json.dumps(j))
            if not r.url.startswith(fx.BASE + KOK):
                return sonraki(route)
            yol = yol[len(KOK):]
            if r.method == 'GET' and ('/photo?v=' in yol or '/admin/city-image/' in yol):
                return route.fulfill(status=200, content_type='image/png', body=(fx.ROOT / 'portal/insan_kaynaklari/gorsel/kisiler.png').read_bytes())
            z = self.zorla.get((r.method, yol)) or self.zorla.get(yol)
            if z == 'kes':
                return route.abort()
            if z in (401, 403):  # sunucu bu iki durumda JSON değil sayfa döndürür
                return route.fulfill(status=z, content_type='text/html', body='<!doctype html><title>x</title>')
            if z:
                kod, metin = z if isinstance(z, tuple) else (z, 'Servis hazır değil')
                return route.fulfill(status=kod, content_type='application/json', body=json.dumps({'error': metin}))
            if yol == '/me/bildirimler':  # KAR-062: ortak zil
                return marka_fixture.sun(route)
            if yol == '/me/releases/status':  # KAR-052: ortak üst şerit okunmamış yenilik sayısını sorar
                return route.fulfill(json={'unread': 0, 'running': '1', 'update': None, 'key': 'k'})
            if r.method == 'GET':
                self.sayac += 1
                j = self.oku(yol)
                assert j is not None, yol
                kod, j = j if isinstance(j, tuple) else (200, j)
                return route.fulfill(status=kod, content_type='application/json', body=json.dumps(j, default=str))
            assert r.headers.get('x-csrf-token') == CSRF and r.headers['content-type'] == 'application/json'
            d = json.loads(r.post_data)
            self.yazmalar.append((r.method, yol, d))
            try:
                kod, j = self.yaz(r.method, yol, d)
            except Invalid as e:
                kod, j = 400, {'error': str(e)}
                self.yazmalar[-1] += ('RED',)
            return route.fulfill(status=kod, content_type='application/json', body=json.dumps(j, default=str))
        return handle


KISILER = [('Aiko', 'Tanaka', 'IKM', ['İnsan Kaynakları ve İdari İşler Müdürü']), ('Ren', 'Kobayashi', 'IKM', ['İnsan Kaynakları Yöneticisi']),
           ('Haruto', 'Sato', '0034', ['Genel Müdür']), ('Yui', 'Nakamura', 'IDM', ['Satın Alma Uzmanı', 'Kalite Yönetim Sistemi Uzmanı']),
           ('Sora', 'Mori', '3435', ['Temsilci']), ('Mei', 'Kimura', '0006-YT', ['Yetim Birimi Yöneticisi']),
           ('<img src=x onerror=window.__xss=1>', 'Ito', 'BTM', ['Bilgi Teknolojileri Uzmanı'])]
