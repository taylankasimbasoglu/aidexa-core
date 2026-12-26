"""EXA-121 · Personel Borçları, Harcama ve Avans, Bordro ve Puantaj, İK Bütçesi için sentetik sunucu.

Kuralların tamamı gerçek modüllerden (borc, harcama, bordro, butce) çalışır; burada yalnız veritabanı katmanı (para.Defter)
bellekte karşılanır. Tanımlar 060 migration'ından okunur. Gün sabittir: 16 Aralık 2026 Çarşamba. Kişiler ve tutarlar uydurmadır.
"""
import copy
import json
import re
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

import hassas_ornek as ho
import insan_kaynaklari_fixture as fx
from ik_ise_fixture import IseApi

from aidexa_people import para as P
from aidexa_people.bordro import Bordro
from aidexa_people.borc import Borc
from aidexa_people.butce import Butce
from aidexa_people.calendar_service import fixed
from aidexa_people.db import uuid
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, version
from aidexa_people.harcama import Harcama
from aidexa_people.hassas import Kapali, belge_adi, belge_coz

BUGUN = date(2026, 12, 16)
TAM = {k: True for k in ('gor', 'yaz', 'onay', 'kapat', 'sil')}
KOK = '/admin/para/'


def tanimlar():
    sql = (fx.ROOT / 'migrations/060_para_bordro.sql').read_text(encoding='utf-8')
    L = [dict(ekran=e, tur=t, id=i, sira=int(s), veri=json.loads(v), version=1) for e, t, i, s, v in re.findall(r"\('(borc|harcama|bordro)','(\w+)','([\w-]+)',(\d+),'(\{.*?\})'\)", sql)]
    assert {(x['ekran'], x['tur']) for x in L} == {('borc', 'tur'), ('harcama', 'kategori'), ('harcama', 'cfg'), ('bordro', 'kalem'), ('bordro', 'kod'), ('bordro', 'kat'), ('bordro', 'par')}, {(x['ekran'], x['tur']) for x in L}
    return L


class BellekDefter(P.Defter):
    """para.Defter ile aynı arayüz; her değer kopya döner, yazma ancak ilgili yazma işleviyle kalır."""
    def __init__(self, api, actor):
        self.a, self.s, self.actor, self.bugun = api, api.para, actor, BUGUN
        self._kisi = None

    def _an(self):
        self.a.an += timedelta(seconds=1)
        return self.a.an

    def kapsam(self): return self.a.para_yetki

    def akislar(self): return getattr(self.a, 'akis_tanim', {})  # ik_ayar.akislar

    def vardiyalar(self): return lambda birim, gun: None  # vardiya ataması yok: hafta içi çalışılır

    def neden(self): return P.YETKI_YOK if not self.kapsam()['gor'] else self.a.para_kapali

    def kisiler(self):
        if self._kisi is None:
            gun = lambda x: date.fromisoformat(x) if isinstance(x, str) else x  # noqa: E731
            self._kisi = {p['subject']: dict(subject=p['subject'], ad=p['first_name'] + ' ' + p['last_name'], unvan=', '.join(p['unvan']), birim=self.a.b(p['birim'])['id'], giris=gun(p.get('start')), cikis=gun(self.a.cikis.get(p['subject'])),
                                             calisiyor=p['active'] and not self.a.cikis.get(p['subject']), active=p['active']) for p in self.a.kisiler}
        return self._kisi

    # ---- tanımlar
    def _t(self, ekran, tur, ident): return next((x for x in self.s['tanim'] if (x['ekran'], x['tur'], x['id']) == (ekran, tur, ident)), None)
    def tanimlar(self, ekran, tur=None): return copy.deepcopy(sorted((x for x in self.s['tanim'] if x['ekran'] == ekran and tur in (None, x['tur'])), key=lambda x: (x['tur'], x['sira'], x['id'])))

    def tanim(self, ekran, tur, ident, ver=None, ileti='Tanım bulunamadı'):
        r = self._t(ekran, tur, P.kimlik(ident))
        if not r: raise Missing(ileti)
        if ver is not None and r['version'] != version(ver): raise Conflict(P.DEGISTI)
        return copy.deepcopy(r)

    def tanim_ekle(self, ekran, tur, veri, ident=None):
        ident = ident or uuid4().hex[:12]
        self.s['tanim'].append(dict(ekran=ekran, tur=tur, id=ident, sira=max([x['sira'] for x in self.tanimlar(ekran, tur)], default=0) + 1, veri=copy.deepcopy(veri), version=1))
        return ident

    def tanim_yaz(self, ekran, r, veri=None, sira=None):
        x = self._t(ekran, r['tur'], r['id'])
        x.update(veri=copy.deepcopy(r['veri'] if veri is None else veri), sira=r['sira'] if sira is None else sira, version=x['version'] + 1)

    def tanim_sil(self, ekran, r): self.s['tanim'].remove(self._t(ekran, r['tur'], r['id']))

    # ---- kişi kayıtları
    def kayitlar(self, *turler, sub=None, donem=None, hepsi=False):
        return copy.deepcopy([r for r in reversed(self.s['kayit']) if r['tur'] in turler and sub in (None, r['subject']) and donem in (None, r['donem'])])

    def kayit(self, ident, ver, *turler):
        r = next((x for x in self.s['kayit'] if str(x['id']) == str(uuid(ident)) and x['tur'] in turler), None)
        if not r: raise Missing('Kayıt bulunamadı')
        if ver is not None and r['version'] != version(ver): raise Conflict(P.DEGISTI)
        return copy.deepcopy(r)

    def ekle(self, tur, sub, veri, donem=None, baslar=None, acik=True, ident=None):
        ident, an = ident or uuid4(), self._an()
        self.s['kayit'].append(dict(id=ident, subject=sub, tur=tur, acik=acik, donem=donem, baslar=baslar, veri=json.loads(json.dumps(veri)), version=1, created_by=self.actor, created_at=an, updated_at=an))
        return ident

    def yaz(self, r):
        x = next(k for k in self.s['kayit'] if k['id'] == r['id'])
        r['version'] = x['version'] + 1
        x.update(acik=r['acik'], veri=json.loads(json.dumps(r['veri'])), version=r['version'], updated_at=self._an())

    def sil(self, r): self.s['kayit'] = [k for k in self.s['kayit'] if k['id'] != r['id']]

    # ---- ücret
    def ucret(self, sub): return self.s['ucret'].get(sub)
    def ucretler(self): return dict(self.s['ucret'])
    def ibanli(self): return set(self.a.para_iban)
    def ucret_yaz(self, sub, kr): self.s['ucret'][sub] = kr

    def ucret_gecmisi(self, sub=None):
        out = {}
        for r in sorted(self.kayitlar('ucret', sub=sub), key=lambda r: r['baslar']):
            out.setdefault(r['subject'], []).append(dict(tarih=r['baslar'], brut=r['veri']['brut'], gerekce=r['veri']['gerekce'], kim=r['created_by'], id=r['id']))
        for s, b in self.s['ucret'].items():
            if s not in out and sub in (None, s): out[s] = [dict(tarih=date(2026, 7, 1), brut=b, gerekce='Personel Kartı kaydı', kim=self.a.kendi, id=None)]
        return out

    # ---- puantaj
    def izinler(self, bas, bit): return [r for r in self.a.para_izin if r['starts'] <= bit and r['ends'] >= bas]
    def mesailer(self, bas, bit): return [r for r in self.a.para_mesai if bas <= r['day'] <= bit]
    def bekleyenler(self, bas, bit): return self.a.para_bekleyen
    def tatiller(self, bas, bit): return {h['starts'] for y in range(bas.year, bit.year + 1) for h in fixed(y) if bas <= h['starts'] <= bit and not h['half_day']}
    def gunler(self, bas, bit): return [dict(subject=s, gun=g, kod=k, dakika=n) for (s, g), (k, n) in self.s['gun'].items() if bas <= g <= bit]
    def kod_kullanimi(self, kod): return sum(k == kod for k, _ in self.s['gun'].values())

    def gun_yaz(self, sub, gun, kod, dakika):
        self.s['gun'].pop((sub, gun), None)
        if kod is not None: self.s['gun'][sub, gun] = (kod, dakika)

    def onaylar(self, k): return {s: t for (d, s), t in self.s['onay'].items() if d == k}

    def onay_yaz(self, k, sub, ver=True):
        self.s['onay'].pop((k, sub), None)
        if ver: self.s['onay'][k, sub] = self._an()

    # ---- belge ve izler
    def belge_ekle(self, sub, tur, d):
        if not isinstance(d, dict) or set(d) != {'ad', 'icerik'}: raise Invalid('Dosya okunamadı')
        ident, (bicim, veri) = str(uuid4()), belge_coz(d['icerik'])
        self.s['belge'][ident] = (sub, tur, belge_adi(d['ad'], bicim), bicim, veri)
        return dict(id=ident, ad=self.s['belge'][ident][2], bicim=bicim)

    def belge(self, sub, tur, ident):
        x = self.s['belge'].get(ident)
        if not x or x[:2] != (sub, tur): raise Missing('Belge bulunamadı')
        return x[2:]

    def goruldu(self, subs, alan, kayit=None): self.a.para_gor += [(s, alan) for s in sorted(set(subs))]
    def denetim(self, hedef, islem): pass
    def log(self, ekran, islem, sub=None, kod=''): self.s['log'].append(dict(ekran=ekran, actor=self.actor, subject=sub, islem=islem[:300], at=self._an()))
    def loglar(self, ekran, n=12): return [dict(actor=r['actor'], subject=r['subject'], islem=r['islem'], at=r['at'], kisi=self.ad(r['subject']) if r['subject'] else None, kim=self.ad(r['actor'])) for r in reversed(self.s['log']) if r['ekran'] == ekran and (not r['subject'] or self.izin(r['subject']))][:n]

    # ---- bütçe
    def planlar(self): return copy.deepcopy(self.s['plan'])
    def plan_yaz(self, yil, durum, veri): self.s['plan'][yil] = dict(yil=yil, durum=durum, veri=json.loads(json.dumps(veri)), version=self.s['plan'].get(yil, {'version': 0})['version'] + 1)
    def revizyonlar(self): return copy.deepcopy(self.s['rev'][::-1])

    def revizyon_yaz(self, r):
        if r['version'] is None: self.s['rev'].append(dict(copy.deepcopy(r), version=1, created_by=self.actor, created_at=self._an()))
        else: next(x for x in self.s['rev'] if (x['yil'], x['sira']) == (r['yil'], r['sira'])).update(durum=r['durum'], veri=copy.deepcopy(r['veri']), version=r['version'] + 1)

    def birimler(self):
        tur, kod = {t['code']: t['name'] for t in self.a.turler}, {u['code']: u['id'] for u in self.a.birimler}
        return [dict(id=UUID(u['id']), ad=u['name'], ust=UUID(kod[u['parent']]) if u['parent'] else None, amir=u['yon'], tur=tur.get(u['tur'])) for u in sorted(self.a.birimler, key=lambda u: u['ord']) if u['active']]

    def acik_kadro(self):
        out = {}
        for p in self.a.pozisyon:
            if p['status'] == 'open': out[UUID(p['unit_id'])] = out.get(UUID(p['unit_id']), 0) + p['quantity']
        return out


class BellekPara:
    def __init__(self, api): self.api = api

    @contextmanager
    def ac(self, actor, yaz=True):
        """Hata olursa hiçbir değişiklik kalmaz (veritabanı işlemi gibi)."""
        once = copy.deepcopy(self.api.para)
        try: yield BellekDefter(self.api, actor)
        except Exception:
            self.api.para = once
            raise


class ButceDefteri(Butce):
    """Kişi satırlarındaki birim metin, ağaçtaki UUID'dir; gerçek sunucuda ikisi de UUID gelir."""
    def _kadro(self, d):
        d._kisi = {s: dict(p, birim=UUID(p['birim'])) for s, p in d.kisiler().items()}
        return super()._kadro(d)


class ParaApi(IseApi):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.para = dict(tanim=tanimlar(), kayit=[], ucret={}, gun={}, onay={}, belge={}, log=[], plan={}, rev=[])
        self.para_yetki, self.para_kapali, self.para_gor, self.para_iban, self.cikis = dict(TAM), '', [], set(), {}
        self.para_izin, self.para_mesai, self.para_bekleyen = [], [], []
        self.an = datetime(2026, 12, 16, 6, 0, tzinfo=timezone.utc)
        p = BellekPara(self)
        self.modul = dict(borc=Borc(p), harcama=Harcama(p), bordro=Bordro(p), butce=ButceDefteri(p))

    def ucretli(self, **kisi):
        """Verilmeyen herkese 60.000 lira brüt."""
        self.para['ucret'] = {p['subject']: 6_000_000 for p in self.kisiler if p['active']}
        self.para['ucret'].update({k.replace('_', '-'): v for k, v in kisi.items()})
        return self

    def is_(self, ekran, islem, actor='kisi-0', **ek): return self.modul[ekran].yaz(actor, dict(ek, islem=islem))
    def bak(self, ekran, *ek): return self.modul[ekran].liste(self.kendi, *ek)

    def _bekleyen(self): return [x['subject'] for x in self.bak('bordro')['satirlar'] if x['pend']]

    def donem(self, ay='2026-12', son=31): return self.is_('bordro', 'donem-yaz', id=None, version=None, veri=dict(ay=ay, bas=ay + '-01', bit='%s-%02d' % (ay, son), kap=3))

    def oku(self, yol):
        if not yol.startswith(KOK): return super().oku(yol)
        u = urlsplit(yol[len(KOK):])
        dn = parse_qs(u.query).get('donem', [None])[0]
        try:
            if u.path.startswith('borc/sinir/'): return self.modul['borc'].sinir(self.kendi, u.path.split('/')[2])
            if u.path == 'bordro/tutar': return self.modul['bordro'].tutar(self.kendi, dn)
            return self.modul['bordro'].liste(self.kendi, dn) if u.path == 'bordro' else self.modul[u.path].liste(self.kendi)
        except HATALAR as e: return kod(e), {'error': str(e)}

    def yaz(self, yontem, yol, d):
        if not yol.startswith(KOK): return super().yaz(yontem, yol, d)
        assert yontem == 'PATCH'
        try: return 200, self.modul[yol[len(KOK):]].yaz(self.kendi, d)
        except HATALAR as e: return kod(e), {'error': str(e)}

    def handler(self, sonraki):
        esas = super().handler(sonraki)

        def handle(route):
            m = re.search('/people-v1' + KOK + r'harcama/([^/]+)/belge/(\w+)$', route.request.url)
            if not m: return esas(route)
            _, bicim, veri = self.modul['harcama'].belge(self.kendi, m[1], m[2])
            route.fulfill(status=200, content_type=bicim, body=veri)
        return handle


HATALAR = (Invalid, Conflict, Forbidden, Missing, Kapali)


def kod(e): return next(k for t, k in ((Kapali, 503), (Conflict, 409), (Forbidden, 403), (Missing, 404), (Invalid, 400)) if isinstance(e, t))


FIS = dict(ad='fis.png', icerik=ho.b64(ho.png()))
