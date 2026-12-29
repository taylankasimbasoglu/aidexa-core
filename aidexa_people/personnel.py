"""EXA-97 Paket 1: Personel Listesi, Calisan Karnesi, Personel Karti ve Panel verisi.

Yetki API katmanindadir (portal-admin + taze MFA). TC kimlik, IBAN, ucret ve saglik bilgisi burada tutulmaz (sifreli: hassas.py).
Amir kurali (A-102): elle atanmis dogrudan amir > birim basi > ust birim basi. Mesleki amir (A-78): fonksiyonel bagli birimin basi.
"""
import base64
import binascii
import hashlib
import io
import json
import re
from datetime import date
from decimal import Decimal
from .domain import Invalid, Conflict, Missing, day, next_day, shape, subject, text, today, version
from .db import uuid

PHOTO_BYTES = 512 * 1024
PHOTO_ENCODED = 700 * 1024
PHOTO_MIN = (600, 720)
KINDS = {'terfi': 'Terfi', 'unvan': 'Unvan değişikliği', 'nakil': 'Birim / lokasyon değişikliği', 'duzeltme': 'Kayıt düzeltme'}
CHOICES = {'gender': ('kadin', 'erkek'), 'marital_status': ('bekar', 'evli'), 'contract_type': ('belirsiz', 'belirli'), 'work_mode': ('tam', 'kismi'), 'work_place': ('ofis', 'saha', 'karma'),
           'military_status': ('yapildi', 'tecilli', 'muaf', 'yukumlu_degil'), 'insurance_type': ('4a', 'sgdp', 'stajyer'), 'clothing_size': ('XS', 'S', 'M', 'L', 'XL', 'XXL', '3XL'),
           'education_level': ('ilkokul', 'ortaokul', 'lise', 'on_lisans', 'lisans', 'yuksek_lisans', 'doktora'), 'field_suitability': ('uygun', 'uygun_degil')}
TEXTS = {'birth_place': 100, 'nationality': 60, 'work_email': 200, 'extension': 10, 'corporate_line': 20, 'mobile': 20, 'address': 400,
         'leave_reason': 200, 'sgk_code': 60, 'shoe_size': 10, 'school': 200, 'rescue_team': 120}
DATES = ('birth_date', 'contract_end', 'probation_end', 'group_start', 'leave_date', 'work_permit_until')
LISTS = ('languages', 'trainings', 'emergency_contacts')
CONTACTS = 5
LEVELS = ('A1', 'A2', 'B1', 'B2', 'C1', 'C2', 'Ana dil')
FIELDS = tuple(CHOICES) + tuple(TEXTS) + DATES + LISTS + ('weekly_hours',)
# Calisan: aktif kart ve ayrilis tarihi gecmemis. Tek parametre: bugun.
WORKING = '(p.active AND NOT EXISTS(SELECT 1 FROM aidexa_people.person_detail x WHERE x.subject=p.subject AND x.leave_date<%s))'
PHONES = ('extension', 'corporate_line', 'mobile')
PHONE_RE = re.compile(r'\+?[0-9 ()-]{2,20}')


def upcoming_birthdays(rows, now, days=30):
    """EXA-121: İK Paneli'nin yaklaşan doğum günleri. Yalnız kişi ve gün döner; doğum yılı ve yaş dönmez."""
    out = [{'subject': r['subject'], 'on': next_day(r['birth_date'].month, r['birth_date'].day, now)} for r in rows]
    return sorted((x for x in out if (x['on'] - now).days <= days), key=lambda x: (x['on'], x['subject']))


def clean_languages(v):
    if not isinstance(v, list) or len(v) > 20: raise Invalid('Yabancı dil listesi geçersiz')
    out = []
    for r in v:
        shape(r, ('name', 'level', 'document'))
        if r['level'] not in LEVELS: raise Invalid('Yabancı dil seviyesini seçin')
        out.append({'name': text(r['name'], 60), 'level': r['level'], 'document': text(r['document'], 120, False)})
    names = [r['name'].casefold() for r in out if r['name'] != 'Diğer']
    if len(set(names)) != len(names): raise Invalid('Aynı yabancı dil iki kez eklenemez')
    return out


def clean_trainings(v):
    if not isinstance(v, list) or len(v) > 50: raise Invalid('Eğitim listesi geçersiz')
    out = []
    for r in v:
        shape(r, ('name', 'provider', 'taken', 'until')); a = day(r['taken']); b = day(r['until']) if r['until'] not in (None, '') else None
        if a > today(): raise Invalid('Eğitim tarihi bugünden ileri olamaz')
        if b and b <= a: raise Invalid('Eğitim geçerliliği alış tarihinden sonra olmalı')
        out.append({'name': text(r['name'], 200), 'provider': text(r['provider'], 200, False), 'taken': a.isoformat(), 'until': b.isoformat() if b else None})
    return out


def clean_contacts(v):
    if not isinstance(v, list) or len(v) > CONTACTS: raise Invalid('En çok 5 acil durum kişisi eklenebilir')
    out = []
    for r in v:
        shape(r, ('name', 'relation', 'phone', 'city')); n = text(r['phone'], 20, False)
        if n and not PHONE_RE.fullmatch(n): raise Invalid('Telefon alanlarına yalnız rakam yazın')
        out.append({'name': text(r['name'], 120), 'relation': text(r['relation'], 60, False), 'phone': n, 'city': text(r['city'], 100, False)})
    return out


def weekly_hours(v):
    if v in (None, ''): return None
    if isinstance(v, bool) or not re.fullmatch(r'[0-9]{1,2}(\.[0-9]{1,2})?', str(v)) or not 1 <= Decimal(str(v)) <= 45: raise Invalid('Haftalık süre 1–45 saat olmalıdır')
    return Decimal(str(v))


def clean_detail(d):
    """Kart ayrintisi: bilinmeyen alan reddedilir, bos secim ve bos tarih NULL olur."""
    shape(d, FIELDS)
    out = {}
    for k, allowed in CHOICES.items():
        v = d[k]
        if v in (None, ''): out[k] = None
        elif isinstance(v, str) and v in allowed: out[k] = v
        else: raise Invalid('Geçersiz seçim')
    for k, limit in TEXTS.items(): out[k] = text(d[k] if d[k] is not None else '', limit, False)
    for k in DATES: out[k] = day(d[k]) if d[k] not in (None, '') else None
    out['languages'], out['trainings'], out['weekly_hours'] = clean_languages(d['languages'] or []), clean_trainings(d['trainings'] or []), weekly_hours(d['weekly_hours'])
    out['emergency_contacts'] = clean_contacts(d['emergency_contacts'] or [])
    for k in PHONES:
        if out[k] and not PHONE_RE.fullmatch(out[k]): raise Invalid('Telefon alanlarına yalnız rakam yazın')
    if out['work_email'] and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', out['work_email']): raise Invalid('Kurumsal e-posta adresi geçersiz')
    if out['birth_date'] and not date(1900, 1, 1) <= out['birth_date'] < today(): raise Invalid('Doğum tarihi geçersiz')
    if out['contract_type'] != 'belirli' and out['contract_end']: raise Invalid('Sözleşme bitişi yalnız belirli süreli sözleşmede girilir')
    if out['leave_reason'] and not out['leave_date']: raise Invalid('Ayrılış nedeni için ayrılış tarihi girin')
    return out


def check_photo(value):
    """base64 JPEG -> bayt. Tur icerikten dogrulanir; oran 5:6, en az 600x720 piksel, en cok 512 KB."""
    if not isinstance(value, str) or not value or len(value) > PHOTO_ENCODED: raise Invalid('Fotoğraf boş veya çok büyük')
    try: data = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError): raise Invalid('Fotoğraf okunamadı') from None
    if len(data) > PHOTO_BYTES: raise Invalid('Fotoğraf en çok 512 KB olabilir')
    if data[:3] != b'\xff\xd8\xff': raise Invalid('Fotoğraf JPEG biçiminde olmalı')
    from PIL import Image
    try:
        img = Image.open(io.BytesIO(data)); w, h = img.size
        if img.format != 'JPEG' or w * h > 12_000_000: raise ValueError
        img.load()
    except Exception: raise Invalid('Fotoğraf okunamadı') from None
    if w < PHOTO_MIN[0] or h < PHOTO_MIN[1]: raise Invalid('Fotoğraf en az 600×720 piksel olmalı')
    if abs(w * 6 - h * 5) > 12: raise Invalid('Fotoğraf 5:6 oranında olmalı')
    # Konum ve cihaz bilgisi (EXIF) saklanmaz: goruntu yeniden kodlanir.
    out = io.BytesIO(); img.convert('RGB').save(out, 'JPEG', quality=88)
    clean = out.getvalue()
    if len(clean) > PHOTO_BYTES: raise Invalid('Fotoğraf en çok 512 KB olabilir')
    return clean


def unit_chain(unit_id, units):
    out, seen = [], set()
    while unit_id is not None and unit_id in units and unit_id not in seen:
        seen.add(unit_id); out.append(units[unit_id]); unit_id = units[unit_id]['parent_id']
    return out


def managers(people, units, overrides, now=None):
    """{subject: {'manager','source','functional'}}; yalniz aktif kisiler amir olur."""
    now = now or today(); active = {p['subject'] for p in people if p['active']}; out = {}
    for p in people:
        sub = p['subject']; chain = unit_chain(p['unit_id'], units); manual = overrides.get(sub)
        m, source = None, None
        if manual and manual['starts'] <= now and manual['manager_subject'] in active: m, source = manual['manager_subject'], 'elle'
        else:
            for u in chain:
                h = u['manager_subject']
                if h and h != sub and h in active: m, source = h, 'birim'; break
        f = None
        for u in chain:
            other = units.get(u['functional_unit_id'])
            if other:
                h = other['manager_subject']; f = h if h and h != sub and h in active else None
                break
        out[sub] = {'manager': m, 'source': source, 'functional': f}
    return out


def manager_line(sub, links):
    out, seen = [], {sub}; cur = links.get(sub, {}).get('manager')
    while cur and cur not in seen and len(out) < 20:
        seen.add(cur); out.append(cur); cur = links.get(cur, {}).get('manager')
    return out


def _isaret(k): return '%s::jsonb' if k in LISTS else '%s'
from .o_gunku import onceki


class Personnel:
    def __init__(self, store): self.store = store

    def _graph(self, c):
        people = c.execute('SELECT p.subject,p.first_name,p.last_name,p.title,p.unit_id,' + WORKING + ' AS active,p.account_type FROM aidexa_people.person p LIMIT 5000', (today(),)).fetchall()
        units = {u['id']: u for u in c.execute('SELECT id,name,parent_id,manager_subject,functional_unit_id FROM aidexa_people.units LIMIT 5000').fetchall()}
        over = {r['subject']: r for r in c.execute('SELECT subject,manager_subject,starts,reason,created_by,created_at FROM aidexa_people.person_manager LIMIT 5000').fetchall()}
        return people, units, over, managers(people, units, over)

    def _person(self, c, sub, lock=False):
        p = c.execute('SELECT * FROM aidexa_people.person WHERE subject=%s' + (' FOR UPDATE' if lock else ''), (sub,)).fetchone()
        if not p: raise Missing('Personel kaydı bulunamadı')
        if p['account_type'] != 'staff': raise Invalid('Bu işlem yalnız personel hesapları içindir')
        return p

    def directory(self):
        """Liste ve Panel: kimlik/iletisim ayrintisi donmez; yalniz filtre ve ozet icin gereken alanlar."""
        rows = [r for r in self.store.list_people() if r['account_type'] == 'staff']
        with self.store.tx() as c:
            _, _, _, links = self._graph(c)
            extra = {r['subject']: r for r in c.execute('SELECT d.subject,d.gender,d.contract_type,d.probation_end,d.leave_date FROM aidexa_people.person_detail d LIMIT 5000').fetchall()}
            photos = {r['subject']: r['version'] for r in c.execute('SELECT subject,version FROM aidexa_people.person_photo LIMIT 5000').fetchall()}
            eski = onceki(c, rows)
        for r in rows:
            if r['subject'] in eski: r['past'] = eski[r['subject']]
            d = extra.get(r['subject'], {})
            r.update(gender=d.get('gender'), contract_type=d.get('contract_type'), probation_end=d.get('probation_end'), leave_date=d.get('leave_date'), photo=photos.get(r['subject']), manager=links.get(r['subject'], {}).get('manager'))
        return {'items': rows}

    def summary(self, sinir=None):
        """sinir: kapsami sinirli rolde gorulebilen personel; None butun kurum."""
        S = None if sinir is None else list(sinir); K = '(%s::text[] IS NULL OR '
        with self.store.tx() as c:
            now = today()
            leave = c.execute("SELECT r.subject,r.starts,r.ends FROM aidexa_people.leave_request r JOIN aidexa_people.person p ON p.subject=r.subject WHERE p.active AND r.status IN ('approved','completed') AND %s BETWEEN r.starts AND r.ends AND " + K + 'r.subject=ANY(%s)) ORDER BY r.ends LIMIT 200', (now, S, S)).fetchall()
            pending = c.execute("SELECT r.id,r.subject,r.starts,r.ends,r.requested,r.created_at,r.manager_status,t.name AS kind_name FROM aidexa_people.leave_request r JOIN aidexa_people.leave_type t ON t.code=r.kind WHERE r.status='pending' AND " + K + 'r.subject=ANY(%s)) ORDER BY r.created_at LIMIT 200', (S, S)).fetchall()
            ages = c.execute('SELECT avg(extract(year FROM age(%s::date,d.birth_date)))::numeric(5,1) AS age,count(d.birth_date) AS n FROM aidexa_people.person_detail d JOIN aidexa_people.person p ON p.subject=d.subject WHERE ' + WORKING + ' AND ' + K + 'd.subject=ANY(%s))', (now, now, S, S)).fetchone()
            births = c.execute("SELECT d.subject,d.birth_date FROM aidexa_people.person_detail d JOIN aidexa_people.person p ON p.subject=d.subject WHERE d.birth_date IS NOT NULL AND p.account_type='staff' AND " + WORKING + ' AND ' + K + 'd.subject=ANY(%s)) LIMIT 5000', (now, S, S)).fetchall()
            dv = c.execute("""SELECT count(*) AS n,count(*) FILTER (WHERE starts<=%s) AS now FROM (SELECT starts,ends FROM aidexa_people.staff_delegation WHERE status='active' AND """ + K + """principal=ANY(%s)) UNION ALL
                SELECT starts,ends FROM aidexa_people.leave_request WHERE deputy IS NOT NULL AND status='approved' AND """ + K + """subject=ANY(%s))) x WHERE ends>=%s""", (now, S, S, S, S, now)).fetchone()
            # yalnız sayı: para kayıtlarının içeriği açılmaz, görüntüleme günlüğüne satır düşmez
            wait = c.execute("""SELECT (SELECT count(*) FROM aidexa_people.para_kayit WHERE tur='avans' AND acik AND """ + K + """subject=ANY(%s))) AS advance,(SELECT count(*) FROM aidexa_people.para_kayit WHERE tur='harcama' AND acik AND """ + K + """subject=ANY(%s))) AS expense,
                (SELECT count(*) FROM aidexa_people.overtime_request WHERE status='pending' AND """ + K + """subject=ANY(%s))) AS overtime""", (S,) * 6).fetchone()
        return {'today': now, 'delegations': dv, 'waiting': wait, 'onLeave': leave, 'pending': pending, 'averageAge': ages['age'], 'ageKnown': ages['n'], 'birthdays': upcoming_birthdays(births, now)}

    def card(self, sub):
        with self.store.tx() as c:
            p = self._person(c, sub)
            people, _, over, links = self._graph(c); working = {x['subject'] for x in people if x['active']}
            titles = c.execute('SELECT t.id,t.name FROM aidexa_people.person_titles pt JOIN aidexa_people.titles t ON t.id=pt.title_id WHERE pt.person_subject=%s ORDER BY t.name', (sub,)).fetchall()
            detail = c.execute('SELECT * FROM aidexa_people.person_detail WHERE subject=%s', (sub,)).fetchone()
            photo = c.execute('SELECT version FROM aidexa_people.person_photo WHERE subject=%s', (sub,)).fetchone()
            moves = c.execute('SELECT id,kind,effective,old_title,new_title,old_unit,new_unit,reason,document_no,created_at FROM aidexa_people.career_movement WHERE subject=%s ORDER BY effective DESC,created_at DESC LIMIT 200', (sub,)).fetchall()
            exp = c.execute('SELECT id,title,company,sector,starts,ends,version FROM aidexa_people.external_experience WHERE subject=%s ORDER BY starts DESC,id LIMIT 100', (sub,)).fetchall()
            leave = c.execute('SELECT carry,earned,used,pending,as_of FROM aidexa_people.leave_balance WHERE subject=%s', (sub,)).fetchone()
            duties = c.execute('SELECT d.name,a.starts,a.ends FROM aidexa_people.duty_assignment a JOIN aidexa_people.duty d ON d.code=a.duty_code WHERE a.subject=%s AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s) ORDER BY d.name LIMIT 50', (sub, today(), today())).fetchall()
        link = links.get(sub, {})
        return {'subject': sub, 'version': p['version'], 'unitId': p['unit_id'], 'titles': titles, 'detail': detail, 'photo': photo['version'] if photo else None, 'movements': moves, 'experience': exp, 'leave': leave, 'duties': duties,
                'manager': link.get('manager'), 'managerSource': link.get('source'), 'functionalManager': link.get('functional'), 'manual': over.get(sub),
                'managerLine': manager_line(sub, links), 'team': sorted(s for s, l in links.items() if l['manager'] == sub and s in working)}

    def my_team(self, sub):
        """EXA-110: personelin kendi amiri, amir zinciri ve ekibi. Yalniz ad, unvan ve birim doner; kimlik, sicil ve atama nedeni donmez."""
        with self.store.tx() as c: people, units, _, links = self._graph(c)
        by = {p['subject']: p for p in people if p['active']}; me = by.get(sub)
        if not me or me['account_type'] != 'staff': raise Missing('Aktif personel kaydı bulunamadı')
        def row(s):
            p = by.get(s)
            return p and {'name': (p['first_name'] + ' ' + p['last_name']).strip(), 'title': p['title'] or '', 'unit': (units.get(p['unit_id']) or {}).get('name') or ''}
        link = links.get(sub, {})
        team = sorted((row(s) for s, l in links.items() if l['manager'] == sub and s in by), key=lambda x: (x['name'].casefold(), x['title']))
        return {'manager': row(link.get('manager')), 'functional': row(link.get('functional')),
                'line': [x['name'] for x in map(row, manager_line(sub, links)) if x], 'team': team[:200], 'teamCount': len(team)}

    def put_detail(self, actor, sub, d):
        shape(d, ('version', 'detail')); v = clean_detail(d['detail'])
        ilk = (v['emergency_contacts'] or [{'name': '', 'relation': '', 'phone': ''}])[0]  # eski tek kişilik sütunlar ilk kişiyi tutar
        for k in LISTS: v[k] = json.dumps(v[k], ensure_ascii=False)
        with self.store.tx() as c:
            p = self._person(c, sub, lock=True)
            if v['leave_date'] and p['start_date'] and v['leave_date'] < p['start_date']: raise Invalid('Ayrılış tarihi işe girişten önce olamaz')
            old = c.execute('SELECT version,' + ','.join(LISTS) + ' FROM aidexa_people.person_detail WHERE subject=%s FOR UPDATE', (sub,)).fetchone()
            if (old is None) != (d['version'] is None) or (old and old['version'] != version(d['version'])): raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın.')
            from .personel_ek import arsivle, silinen_satirlar
            silinen = {k: silinen_satirlar(old[k] or [], json.loads(v[k])) for k in LISTS} if old else {}
            if any(silinen.values()):  # yumusak silme: listeden cikarilan satirlarin son hali saklanir
                for k, l in silinen.items():
                    for r in l: arsivle(c, actor, sub, k, '', r)
                self.store.audit(c, actor, sub, 'person.row_delete')
            # Sutun adlari sabit FIELDS listesinden gelir; degerler parametredir.
            if old: c.execute('UPDATE aidexa_people.person_detail SET ' + ','.join(k + '=' + _isaret(k) for k in FIELDS) + ',emergency_name=%s,emergency_relation=%s,emergency_phone=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE subject=%s', (*[v[k] for k in FIELDS], ilk['name'], ilk['relation'], ilk['phone'], actor, sub))
            else: c.execute('INSERT INTO aidexa_people.person_detail(' + ','.join(FIELDS) + ',emergency_name,emergency_relation,emergency_phone,updated_by,subject) VALUES(' + ','.join([_isaret(k) for k in FIELDS] + ['%s'] * 5) + ')', (*[v[k] for k in FIELDS], ilk['name'], ilk['relation'], ilk['phone'], actor, sub))
            self.store.audit(c, actor, sub, 'person.detail'); return {'version': old['version'] + 1 if old else 1}

    def put_photo(self, actor, sub, d):
        shape(d, ('content',)); data = check_photo(d['content'])
        with self.store.tx() as c:
            self._person(c, sub, lock=True)
            r = c.execute('INSERT INTO aidexa_people.person_photo(subject,content,sha256,updated_by) VALUES(%s,%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET content=EXCLUDED.content,sha256=EXCLUDED.sha256,updated_by=EXCLUDED.updated_by,updated_at=clock_timestamp(),version=aidexa_people.person_photo.version+1 RETURNING version', (sub, data, hashlib.sha256(data).hexdigest(), actor)).fetchone()
            self.store.audit(c, actor, sub, 'person.photo'); self.store.bump(c, sub); return r

    def photo(self, sub):
        with self.store.tx() as c: r = c.execute('SELECT content FROM aidexa_people.person_photo WHERE subject=%s', (sub,)).fetchone()
        if not r: raise Missing('Fotoğraf yok')
        return bytes(r['content'])

    def hareket_denetle(self, c, sub, d):
        """Kariyer hareketinin bütün kuralları; bir şey yazmaz. Kişinin satırı kilitlenir."""
        shape(d, ('version', 'kind', 'effective', 'titleIds', 'unitId', 'reason', 'documentNo'))
        if not isinstance(d['kind'], str) or d['kind'] not in KINDS: raise Invalid('Hareket türü seçin')
        when = day(d['effective']); reason = text(d['reason'], 300); doc = text(d['documentNo'], 80, False); unit = uuid(d['unitId']) if d['unitId'] is not None else None
        from .personel_ek import ayrilis_acik
        p = self._person(c, sub, lock=True)
        if p['version'] != version(d['version']): raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın.')
        if not p['active']: raise Invalid('Pasif personel için hareket girilemez')
        if ayrilis_acik(c, sub): raise Conflict('İşten ayrılış süreci açıkken kariyer hareketi girilemez')
        if p['start_date'] and when < p['start_date']: raise Invalid('Geçerlilik tarihi işe girişten önce olamaz')
        last = c.execute('SELECT max(effective) AS d FROM aidexa_people.career_movement WHERE subject=%s', (sub,)).fetchone()['d']
        if last and when < last: raise Invalid('Geçerlilik tarihi son hareketten (%s) önce olamaz' % last.strftime('%d.%m.%Y'))
        name = lambda i: (c.execute('SELECT name FROM aidexa_people.units WHERE id=%s', (i,)).fetchone() or {}).get('name', '') if i else ''
        if unit and unit != p['unit_id'] and not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active', (unit,)).fetchone(): raise Invalid('Aktif birim seçin')
        old_ids = {str(r['title_id']) for r in c.execute('SELECT title_id FROM aidexa_people.person_titles WHERE person_subject=%s', (sub,)).fetchall()}
        if not isinstance(d['titleIds'], list): raise Invalid('Unvan seçin')
        ids = [uuid(x) for x in d['titleIds']]; same_title, same_unit = {str(x) for x in ids} == old_ids, unit == p['unit_id']
        if same_title and same_unit: raise Invalid('Unvan veya birim değişmedi')
        if d['kind'] in ('terfi', 'unvan') and same_title: raise Invalid('Bu hareket türünde unvan değişmeli')
        if d['kind'] == 'unvan' and not same_unit: raise Invalid('Unvan değişikliğinde birim aynı kalır')
        if d['kind'] == 'nakil' and same_unit: raise Invalid('Bu hareket türünde birim değişmeli')
        yeni = [x for x in ids if str(x) not in old_ids]
        if yeni and c.execute('SELECT count(*) AS n FROM aidexa_people.titles WHERE id=ANY(%s) AND active AND merged_into IS NULL', (yeni,)).fetchone()['n'] != len(set(yeni)): raise Invalid('Pasif veya geçersiz unvan seçilemez')
        return {'p': p, 'when': when, 'reason': reason, 'doc': doc, 'unit': unit, 'ids': ids, 'same_title': same_title, 'same_unit': same_unit, 'eski_birim': name(p['unit_id']), 'yeni_birim': name(unit)}

    def hareket_isle(self, c, actor, sub, ident, kind, x):
        from .titles import Titles
        p = x['p']
        if not x['same_title']: Titles(self.store).set_person_titles(c, actor, sub, x['ids'])
        c.execute('UPDATE aidexa_people.person SET unit_id=%s,version=version+1,updated_at=clock_timestamp() WHERE subject=%s', (x['unit'], sub))
        new = c.execute('SELECT title,version FROM aidexa_people.person WHERE subject=%s', (sub,)).fetchone()
        c.execute('INSERT INTO aidexa_people.career_movement(id,subject,kind,effective,old_title,new_title,old_unit,new_unit,reason,document_no,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', (ident, sub, kind, x['when'], p['title'], new['title'], x['eski_birim'], x['yeni_birim'], x['reason'], x['doc'], actor))
        self.store.audit(c, actor, sub, 'person.movement'); return {'version': new['version']}

    def move(self, actor, sub, ident, d):
        """Kariyer hareketi: karti (unvan, birim) ve gecmisi ayni islemde gunceller. Ileri tarihli hareket ve onay akisi: personel_ek.py."""
        ident = uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            x = self.hareket_denetle(c, sub, d)
            if x['when'] > today(): raise Invalid('Geçerlilik tarihi bugünden ileri olamaz')
            if c.execute("SELECT 1 FROM aidexa_people.movement_request WHERE subject=%s AND status IN ('pending','planned')", (sub,)).fetchone(): raise Conflict('Bu personelin bekleyen veya planlı bir hareketi var; önce sonuçlandırın')
            return self.hareket_isle(c, actor, sub, ident, d['kind'], x)

    def put_experience(self, actor, sub, ident, d):
        shape(d, ('version', 'title', 'company', 'sector', 'starts', 'ends')); ident = uuid(ident)
        vals = (text(d['title'], 200), text(d['company'], 200), text(d['sector'], 120, False), day(d['starts']), day(d['ends']))
        if vals[3] < date(1940, 1, 1) or vals[4] > today() or vals[4] < vals[3]: raise Invalid('Başlangıç ve bitiş tarihini kontrol edin')
        with self.store.tx() as c:
            self._person(c, sub, lock=True)
            old = c.execute('SELECT subject,version FROM aidexa_people.external_experience WHERE id=%s FOR UPDATE', (ident,)).fetchone()
            if old and old['subject'] != sub: raise Missing('Deneyim kaydı bulunamadı')
            if (old is None) != (d['version'] is None) or (old and old['version'] != version(d['version'])): raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın.')
            if old: c.execute('UPDATE aidexa_people.external_experience SET title=%s,company=%s,sector=%s,starts=%s,ends=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (*vals, actor, ident))
            else: c.execute('INSERT INTO aidexa_people.external_experience(title,company,sector,starts,ends,updated_by,id,subject) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)', (*vals, actor, ident, sub))
            self.store.audit(c, actor, sub, 'person.experience'); return {'id': ident}

    def delete_experience(self, actor, sub, ident, d):
        shape(d, ('version',)); ident = uuid(ident)
        with self.store.tx() as c:
            r = c.execute('SELECT id,title,company,sector,starts,ends,version FROM aidexa_people.external_experience WHERE id=%s AND subject=%s FOR UPDATE', (ident, sub)).fetchone()
            if not r: raise Missing('Deneyim kaydı bulunamadı')
            if r['version'] != version(d['version']): raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın.')
            from .personel_ek import arsivle
            arsivle(c, actor, sub, 'external_experience', ident, r)
            c.execute('DELETE FROM aidexa_people.external_experience WHERE id=%s', (ident,))
            self.store.audit(c, actor, sub, 'person.experience_delete'); return {'deleted': True}

    def put_manager(self, actor, sub, d):
        """managerSubject=None: elle atama kaldirilir, amir yeniden birim agacindan hesaplanir."""
        shape(d, ('managerSubject', 'starts', 'reason'))
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            self._person(c, sub, lock=True)
            if d['managerSubject'] is None:
                if not c.execute('DELETE FROM aidexa_people.person_manager WHERE subject=%s RETURNING subject', (sub,)).fetchone(): raise Missing('Elle atanmış amir yok')
                self.store.audit(c, actor, sub, 'person.manager_clear'); return {'manager': None}
            m = subject(d['managerSubject']); starts = day(d['starts']); reason = text(d['reason'], 300)
            if m == sub: raise Invalid('Kişi kendi amiri olamaz')
            if not self._person(c, m)['active']: raise Invalid('Aktif bir amir seçin')
            people, units, over, _ = self._graph(c)
            over[sub] = {'manager_subject': m, 'starts': min(starts, today())}
            if sub in manager_line(m, managers(people, units, over)): raise Invalid('Bu seçim amir zincirinde döngü oluşturur')
            c.execute('INSERT INTO aidexa_people.person_manager(subject,manager_subject,starts,reason,created_by) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET manager_subject=EXCLUDED.manager_subject,starts=EXCLUDED.starts,reason=EXCLUDED.reason,created_by=EXCLUDED.created_by,created_at=clock_timestamp()', (sub, m, starts, reason, actor))
            self.store.audit(c, actor, sub, 'person.manager'); return {'manager': m}
