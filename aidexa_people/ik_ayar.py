"""EXA-121: hr_definition içindeki rapor, hatırlatma ve kurum ayarı türleri: doğrulama, görünürlük ve kayıtlar arası kurallar.

hr_definitions.py bu türleri buradan çağırır; kayıt, sürüm, denetim ve değişiklik günlüğü oradaki ortak yoldadır.
Kişiler yalnız kullanıcı kimliğiyle tutulur. E-posta kanalı yoktur: bildirim yalnız portal gelen kutusuna gider.
"""
import re
from .db import uuid
from .domain import Conflict, Forbidden, Invalid, boolean, shape, subject, text

ALANLAR = {
    'personel': ('ad', 'sicil', 'unvan', 'birim', 'lokasyon', 'giris', 'calisanturu'),
    'izin': ('ad', 'birim', 'hak', 'kullanilan', 'ileri', 'kalan', 'tarih'),
    'mesai': ('ad', 'birim', 'gun', 'vardiya', 'sablon', 'giris', 'cikis', 'net', 'gec', 'fazla', 'kaynak'),
    'kidem': ('ad', 'birim', 'giris', 'yil', 'grup'),
    'lokasyon': ('lokasyon', 'birim', 'personel', 'unvan', 'bos'),
    'isg': ('ad', 'birim', 'egitim', 'tarih', 'bitis', 'kalan', 'durum'),
    'akademi': ('ad', 'lokasyon', 'donem', 'egitim', 'puan', 'sonuc'),
    'harcama': ('ad', 'birim', 'tur', 'tarih', 'tutar', 'durum'),
    'zimmet': ('ad', 'birim', 'kalem', 'teslim', 'iade', 'durum'),
    'isealim': ('pozisyon', 'birim', 'lokasyon', 'aday', 'asama', 'acilis'),
    'puantaj': ('ad', 'birim', 'calisilan', 'normal', 'fazla', 'izin', 'devamsizlik'),
}
KAYNAK_AD = {'personel': 'Personel listesi', 'izin': 'İzin bakiye', 'mesai': 'Mesai', 'kidem': 'Kıdem', 'lokasyon': 'Lokasyon dağılımı', 'isg': 'İSG eğitim geçerlilikleri',
             'akademi': 'Eğitim Akademisi başarı', 'harcama': 'Harcama ve avans', 'zimmet': 'Zimmet', 'isealim': 'İşe alım', 'puantaj': 'Puantaj raporu'}
DONEM = ('bu_ay', 'gecen_ay', 'son_30', 'yil', 'sor')
CALISAN = ('hepsi', 'deneme', 'kadrolu')
BICIM = ('Excel', 'PDF', 'CSV', 'PNG')
YETKI = ('self', 'hr', 'managers', 'all', 'timekeeper')
# olay -> (ad, eşiğin üst sınırı, birim)
OLAY = {'first_aid': ('İlkyardım belgesi süresi doluyor', 365, 'gün önce'), 'probation': ('Deneme süresi bitişi', 365, 'gün önce'), 'anniversary': ('Çalışma yılı dönümü', 365, 'gün önce'),
        'leave_low': ('Kalan izin bakiyesi eşik altında', 60, 'gün kaldığında'), 'missing_out': ('Eksik çıkış kaydı', 100, 'kişi'), 'asset_return': ('Zimmet iade tarihi yaklaşıyor', 365, 'gün önce'),
        'training': ('Eğitim geçerlilik bitişi', 365, 'gün önce')}
TURLER = ('report_template', 'report_rule', 'timekeeper', 'quiet_hours', 'org_setting')
# Kurum geneli açık/kapalı ayarlar; kayıt yoksa kapalıdır.
KURUM_AYARI = ('unit_manager_shift',)


def ayar(c, ad):
    r = c.execute("SELECT data FROM aidexa_people.hr_definition WHERE kind='org_setting' AND key=%s AND active", (ad,)).fetchone()
    return bool(r and r['data']['on'])


def sec(v, izinli, ileti):
    if not isinstance(v, str) or v not in izinli: raise Invalid(ileti)
    return v


def tam(v, a, b, ad):
    if type(v) is not int or not a <= v <= b: raise Invalid(f'{ad} {a} ile {b} arasında tam sayı olmalı')
    return v


def saat(v):
    if not isinstance(v, str) or not re.fullmatch(r'([01][0-9]|2[0-3]):[0-5][0-9]', v): raise Invalid('Saati ss:dd biçiminde girin')
    return v


def alici(v):
    """ik: etkin İK görev yetkisi olanlar · yonetici: kaydın kişisinin amiri · birim:<kimlik> · kisi:<kullanıcı>."""
    if v in ('ik', 'yonetici'): return v
    if isinstance(v, str) and v.startswith('birim:'): return 'birim:' + str(uuid(v[6:]))
    if isinstance(v, str) and v.startswith('kisi:'): return 'kisi:' + subject(v[5:])
    raise Invalid('Alıcı geçersiz')


def alicilar(v, en_az):
    if not isinstance(v, list) or len(v) > 40: raise Invalid('Alıcı listesi geçersiz')
    v = list(dict.fromkeys(alici(x) for x in v))
    if len(v) < en_az: raise Invalid('En az bir alıcı seçin')
    return v


def _ad(v, a, b):
    v = text(v, b)
    if len(v) < a: raise Invalid(f'Ad en az {a} karakter olmalı')
    return v


def katla(v): return ' '.join(v.replace('İ', 'i').replace('I', 'ı').lower().split())


def zaman(d):
    if not isinstance(d, dict): raise Invalid('Zamanlama geçersiz')
    t = sec(d.get('type'), ('elle', 'gunluk', 'haftalik', 'aylik'), 'Zamanlamayı seçin')
    shape(d, ('type',) + (() if t == 'elle' else ('time',)) + (('weekday',) if t == 'haftalik' else ('monthday',) if t == 'aylik' else ()))
    o = {'type': t}
    if t != 'elle': o['time'] = saat(d['time'])
    if t == 'haftalik': o['weekday'] = tam(d['weekday'], 0, 6, 'Gün')
    if t == 'aylik': o['monthday'] = 'son' if d['monthday'] == 'son' else tam(d['monthday'], 1, 28, 'Ayın günü')
    return o


def degerler(kind, d):
    """(benzersiz anahtar, temizlenmiş kayıt)."""
    if kind == 'report_template':
        shape(d, ('name', 'source', 'fields', 'city', 'unitId', 'worker', 'period', 'format', 'schedule', 'recipients', 'access', 'owner'))
        ad, k = _ad(d['name'], 3, 60), sec(d['source'], ALANLAR, 'Veri kaynağı seçin'); L, z = d['fields'], zaman(d['schedule'])
        if not isinstance(L, list) or not L: raise Invalid('En az bir alan seçin')
        if any(not isinstance(x, str) or x not in ALANLAR[k] for x in L): raise Invalid('Bu veri kaynağında olmayan alan seçildi')
        if z['type'] != 'elle' and d['period'] == 'sor': raise Invalid('Zamanlı şablonda dönem seçilmelidir')
        y = sec(d['access'], YETKI, 'Yetki seçin'); A = alicilar(d['recipients'], z['type'] != 'elle')
        if (k == 'puantaj') != (y == 'timekeeper'): raise Invalid('Puantaj raporu yalnız puantörlere açılır')
        if k == 'puantaj' and any(not x.startswith('kisi:') for x in A): raise Invalid('Puantaj raporunun alıcıları puantör olmalı')
        return katla(ad), {'name': ad, 'source': k, 'fields': [x for x in ALANLAR[k] if x in L], 'city': text(d['city'], 60) if d['city'] is not None else None, 'unitId': str(uuid(d['unitId'])) if d['unitId'] is not None else None,
                           'worker': sec(d['worker'], CALISAN, 'Çalışan türünü seçin'), 'period': sec(d['period'], DONEM, 'Dönem seçin'), 'format': sec(d['format'], BICIM, 'Biçim seçin'),
                           'schedule': z, 'recipients': A, 'access': y, 'owner': subject(d['owner'])}
    if kind == 'report_rule':
        shape(d, ('event', 'threshold', 'recipients')); o = sec(d['event'], OLAY, 'Olay seçin'); n = tam(d['threshold'], 1, OLAY[o][1], 'Eşik')
        return f'{o}:{n}', {'event': o, 'threshold': n, 'recipients': alicilar(d['recipients'], 1)}
    if kind == 'timekeeper':
        shape(d, ('subject',)); s = subject(d['subject'])
        return s, {'subject': s}
    if kind == 'quiet_hours':
        shape(d, ('on', 'start', 'end')); a, b = saat(d['start']), saat(d['end'])
        if a == b: raise Invalid('Başlangıç ve bitiş saati aynı olamaz')
        return 'org', {'on': boolean(d['on']), 'start': a, 'end': b}
    if kind == 'org_setting':
        shape(d, ('name', 'on')); n = sec(d['name'], KURUM_AYARI, 'Ayar bulunamadı')
        return n, {'name': n, 'on': boolean(d['on'])}
    return None


# ---- kayıtlar arası kurallar (hr_definitions kilidi altında)
def puantorler(c): return {r['s'] for r in c.execute("SELECT data->>'subject' AS s FROM aidexa_people.hr_definition WHERE kind='timekeeper' AND active").fetchall()}


def _calisan(c, subs):
    from .personnel import WORKING
    from .domain import today
    if subs and len(c.execute("SELECT p.subject FROM aidexa_people.person p WHERE p.account_type='staff' AND p.subject=ANY(%s) AND " + WORKING, (sorted(subs), today())).fetchall()) != len(subs): raise Invalid('Seçilen kişi çalışan personel değil')


def denetle(c, actor, kind, data, active, old, siliniyor=False):
    if kind == 'report_template':
        P = puantorler(c)
        for x in (old or {}).get('data'), data:
            if x and x['access'] == 'self' and x['owner'] != actor: raise Forbidden('Bu şablonu yalnız oluşturan kişi değiştirebilir')
            if x and x['source'] == 'puantaj' and actor not in P: raise Forbidden('Puantaj raporu şablonunu yalnız puantör değiştirebilir')
        if siliniyor:
            if active and data['schedule']['type'] != 'elle': raise Conflict('Bu şablonun zamanlaması etkin. Önce şablonu pasife alın ya da zamanlamayı "Elle" yapın')
            return
        if data['owner'] != (old['data']['owner'] if old else actor): raise Invalid('Şablon sahibi değiştirilemez')
        kisi = {x[5:] for x in data['recipients'] if x.startswith('kisi:')}
        if active: _calisan(c, kisi)
        if data['source'] == 'puantaj' and kisi - P: raise Invalid('Puantaj raporunun alıcıları puantör olmalı')
        B = [x[6:] for x in data['recipients'] if x.startswith('birim:')]
        if B and len(c.execute('SELECT id FROM aidexa_people.units WHERE active AND id=ANY(%s::uuid[])', (B,)).fetchall()) != len(B): raise Invalid('Aktif birim seçin')
    elif kind == 'report_rule' and not siliniyor:
        if active: _calisan(c, {x[5:] for x in data['recipients'] if x.startswith('kisi:')})
    elif kind == 'timekeeper':
        s = data['subject']
        if active and not siliniyor:
            _calisan(c, {s})
            return
        if old and old['active']:
            if not puantorler(c) - {s}: raise Conflict('En az bir puantör kalmalı')
            r = c.execute("SELECT data->>'name' AS ad FROM aidexa_people.hr_definition WHERE kind='report_template' AND data->>'source'='puantaj' AND data->'recipients' ? %s LIMIT 1", ('kisi:' + s,)).fetchone()
            if r: raise Conflict('Bu kişi "' + r['ad'] + '" şablonunun alıcısı; önce şablondan çıkarın')


def gorunur(j, actor):
    """Kişisel şablon yalnız sahibine, puantaj şablonu yalnız puantöre döner; değişiklik günlüğündeki kayıtları da öyle."""
    P = {r['data']['subject'] for r in j['items'] if r['kind'] == 'timekeeper' and r['active']}

    def acik(kind, d): return kind != 'report_template' or not d or (d['access'] != 'self' or d['owner'] == actor) and (d['source'] != 'puantaj' or actor in P)
    return dict(j, items=[r for r in j['items'] if acik(r['kind'], r['data'])], log=[l for l in j['log'] if acik(l['kind'], l['old']) and acik(l['kind'], l['new'])])
