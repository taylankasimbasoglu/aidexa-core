"""EXA-121: Organizasyon Tanımları ve Şeması'nın kayıtları: lokasyon, birim sırası ve silme, norm kadro, geçmiş tarihli yapı, şemada gizlenenler, son değişiklikler.

Birim, tür ve unvan kaydının kendisi db.py ve titles.py'dedir; onlar da değişikliği buradaki gunluk() ile "Son değişiklikler" listesine yazar.
Geçmiş, migration 064'teki tetikleyicilerin tuttuğu org_history günlüğünden okunur; bu modül oraya yazmaz.
"""
import re
from datetime import datetime, time, timedelta
from .db import uuid, code_or_none, unit_row
from .domain import Invalid, Conflict, Missing, TZ, shape, text, boolean, version, day, today

TURLER = {'merkez': 'Genel Merkez', 'sube': 'Şube', 'temsilcilik': 'Temsilcilik'}
KILIT = 'SELECT pg_advisory_xact_lock(8216001)'  # birim yazan bütün işlemlerin ortak kilidi (db.put_unit)
NORM_EN_COK = 999
GIZLI_RE = re.compile(r'k:[A-Za-z0-9_-]{1,128}|b:[0-9a-f-]{36}:(?:[0-9a-f-]{36}|m):[0-9]{1,3}')
# Birim silinirken bakılmayan yerler: birimin kendi satırı, kendiliğinden tutulan günlükler ve ayrıca sayılan bağlar.
BAKILMAZ = ('units', 'org_history', 'org_log', 'unit_titles', 'person', 'org_chart_hidden')


def gunluk(c, actor, tab, target, name, op):
    c.execute('INSERT INTO aidexa_people.org_log(tab,target,name,op,actor) VALUES(%s,%s,%s,%s,%s)', (tab, target, str(name)[:200], op[:300], actor))


def degisen(eski, yeni, adlar):
    """Güncellendi: ad, tür · yalnız gerçekten değişen alanların adı; hiçbiri değişmediyse 'Kaydedildi'."""
    l = [ad for k, ad in adlar if eski.get(k) != yeni.get(k)]
    return 'Güncellendi: ' + ', '.join(l) if l else 'Kaydedildi'


def etkin_islem(eski, yeni, op):
    """Aktif/pasif değişikliği tek başına yapıldıysa işlem adı odur."""
    if eski['active'] == yeni['active']: return op
    ad = 'Aktife alındı' if yeni['active'] else 'Pasife alındı'
    return ad if op == 'Kaydedildi' else op + ' · ' + ad.lower()


class Organizasyon:
    def __init__(self, store): self.store = store

    # ---- lokasyon ----
    def lokasyonlar(self):
        from .titles import tr_sort_key
        with self.store.tx() as c:
            rows = c.execute('SELECT l.id,l.name,l.kind,l.city_code,y.name AS city,l.address,l.parent_id,l.active,l.version FROM aidexa_people.location l LEFT JOIN aidexa_people.city y ON y.code=l.city_code LIMIT 1000').fetchall()
        sira = list(TURLER)
        return {'items': sorted(rows, key=lambda r: (sira.index(r['kind']), tr_sort_key(r['name'])))}

    def lokasyon_yaz(self, actor, ident, d):
        from .titles import title_key
        shape(d, ('name', 'kind', 'cityCode', 'address', 'parentId', 'active', 'version'))
        name = re.sub(r'\s+', ' ', text(d['name'], 120)); kind = d['kind']; city = code_or_none(d['cityCode']); address = text(d['address'], 300, False)
        if not isinstance(kind, str) or kind not in TURLER: raise Invalid('Lokasyon türünü seçin')
        if city is None: raise Invalid('Şehir seçin')
        parent = uuid(d['parentId']) if d['parentId'] is not None else None; active = boolean(d['active']); ident = uuid(ident)
        if parent == ident: raise Invalid('Lokasyon kendisine bağlanamaz')
        with self.store.tx() as c:
            c.execute(KILIT)
            hepsi = {r['id']: r for r in c.execute('SELECT * FROM aidexa_people.location').fetchall()}; old = hepsi.get(ident)
            if old and old['version'] != version(d['version']): raise Conflict('Lokasyon değişti. Güncel bilgiyi yeniden alın.')
            if not old and d['version'] is not None: raise Conflict('Lokasyon bulunamadı. Güncel bilgiyi yeniden alın.')
            if any(k != ident and title_key(r['name']) == title_key(name) for k, r in hepsi.items()): raise Conflict('Bu adla bir lokasyon zaten var')
            if not c.execute('SELECT 1 FROM aidexa_people.city WHERE code=%s', (city,)).fetchone(): raise Invalid('Şehir bulunamadı')
            if parent is not None:
                if parent not in hepsi or (not hepsi[parent]['active'] and (not old or old['parent_id'] != parent)): raise Invalid('Bağlı olduğu yer için aktif lokasyon seçin')
                x, n = parent, 0
                while x is not None and n < 1000:
                    if x == ident: raise Invalid('Lokasyonlar birbirine döngü oluşturacak biçimde bağlanamaz')
                    x = hepsi[x]['parent_id']; n += 1
            yeni = dict(name=name, kind=kind, city_code=city, address=address, parent_id=parent, active=active); vals = tuple(yeni.values())
            if old:
                r = c.execute('UPDATE aidexa_people.location SET name=%s,kind=%s,city_code=%s,address=%s,parent_id=%s,active=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING id,version', (*vals, ident)).fetchone()
                if old['city_code'] != city:  # birimin şehri (hava durumu) lokasyonuyla birlikte değişir
                    c.execute('UPDATE aidexa_people.units SET city_code=%s,version=version+1 WHERE location_id=%s AND city_code IS NOT DISTINCT FROM %s', (city, ident, old['city_code']))
                op = etkin_islem(old, yeni, degisen(old, yeni, (('name', 'ad'), ('kind', 'tür'), ('city_code', 'şehir'), ('address', 'adres'), ('parent_id', 'bağlı olduğu yer'))))
            else:
                r = c.execute('INSERT INTO aidexa_people.location(name,kind,city_code,address,parent_id,active,id) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id,version', (*vals, ident)).fetchone(); op = 'Lokasyon eklendi'
            gunluk(c, actor, 'lok', ident, name, op); self.store.audit(c, actor, str(ident), 'location.upsert'); return r

    # ---- birim sırası ve silme ----
    def birim_tasi(self, actor, ident, d):
        """Birimi aynı üst birimdeki kardeşleri arasında bir yukarı ya da aşağı alır."""
        from .titles import tr_sort_key
        shape(d, ('direction', 'version')); yon = d['direction']; ident = uuid(ident)
        if yon not in ('up', 'down'): raise Invalid('Yön seçin')
        with self.store.tx() as c:
            c.execute(KILIT)
            u = c.execute('SELECT id,name,parent_id,version FROM aidexa_people.units WHERE id=%s', (ident,)).fetchone()
            if not u: raise Missing('Birim bulunamadı')
            if u['version'] != version(d['version']): raise Conflict('Birim değişti')
            k = c.execute('SELECT id,name,sort_order FROM aidexa_people.units WHERE parent_id IS NOT DISTINCT FROM %s FOR UPDATE', (u['parent_id'],)).fetchall()
            k.sort(key=lambda r: (r['sort_order'], tr_sort_key(r['name']), str(r['id'])))
            i = next(i for i, r in enumerate(k) if r['id'] == ident); j = i + (-1 if yon == 'up' else 1)
            if not 0 <= j < len(k): raise Conflict('Birim zaten ' + ('ilk' if yon == 'up' else 'son') + ' sırada')
            sira = [r['sort_order'] for r in k]
            if len(set(sira)) < len(k): adim = max(1, min(10, 9999 // len(k))); sira = [min(9999, (n + 1) * adim) for n in range(len(k))]
            k[i], k[j] = k[j], k[i]
            for r, s in zip(k, sira):
                if r['sort_order'] != s: c.execute('UPDATE aidexa_people.units SET sort_order=%s,version=version+1 WHERE id=%s', (s, r['id']))
            gunluk(c, actor, 'birim', ident, u['name'], 'Sıra değiştirildi (' + ('yukarı' if yon == 'up' else 'aşağı') + ')')
            c.execute('UPDATE aidexa_people.org_revision SET revision=revision+1 WHERE id=1'); self.store.audit(c, actor, str(ident), 'unit.move')
            return {'ok': True}

    def _diger_baglar(self, c, ident):
        """Birim kimliğinin geçtiği bütün uuid, uuid[] ve jsonb sütunları; yeni tablo eklendiğinde de kendiliğinden bakılır."""
        from psycopg import sql
        rows = c.execute("""SELECT k.table_name AS t,k.column_name AS s,k.udt_name AS b FROM information_schema.columns k JOIN information_schema.tables v ON v.table_schema=k.table_schema AND v.table_name=k.table_name
            WHERE k.table_schema='aidexa_people' AND v.table_type='BASE TABLE' AND k.udt_name IN ('uuid','_uuid','jsonb') AND NOT k.table_name=ANY(%s)
             AND has_column_privilege(format('%%I.%%I',k.table_schema,k.table_name)::regclass,k.column_name,'SELECT') ORDER BY 1,2""", (list(BAKILMAZ),)).fetchall()
        for r in rows:
            kosul = {'uuid': '{}=%s::uuid', '_uuid': '%s::uuid=ANY({})', 'jsonb': 'position(%s in {}::text)>0'}[r['b']]
            if c.execute(sql.SQL('SELECT 1 FROM aidexa_people.{} WHERE ' + kosul + ' LIMIT 1').format(sql.Identifier(r['t']), sql.Identifier(r['s'])), (str(ident),)).fetchone(): return True
        return False

    def birim_sil(self, actor, ident, d):
        """Yalnız hiçbir kayda bağlı olmayan birim silinir; değilse bütün nedenler tek yanıtta yazılır."""
        from psycopg.errors import ForeignKeyViolation
        shape(d, ('version',)); ident = uuid(ident)
        with self.store.tx() as c:
            c.execute(KILIT)
            u = c.execute('SELECT name,version FROM aidexa_people.units WHERE id=%s FOR UPDATE', (ident,)).fetchone()
            if not u: raise Missing('Birim bulunamadı')
            if u['version'] != version(d['version']): raise Conflict('Birim değişti')
            say = lambda q, *p: c.execute('SELECT count(*) AS n FROM aidexa_people.' + q, p).fetchone()['n']
            alt, kisi, kadro = say('units WHERE parent_id=%s', ident), say('person WHERE unit_id=%s', ident), say('unit_titles WHERE unit_id=%s', ident); neden = []
            if alt: neden.append(f'{alt} alt birim bu birime bağlı')
            if kisi: neden.append(f'{kisi} personel bu birime bağlı')
            if kadro: neden.append(f'{kadro} unvan kadrosu tanımlı')
            if say('units WHERE functional_unit_id=%s', ident): neden.append('başka birimler fonksiyonel olarak bu birime bağlı')
            if say("org_history WHERE kind='kisi' AND data->>'unit_id'=%s", str(ident)) or say('career_movement WHERE %s IN (old_unit,new_unit)', u['name']): neden.append('geçmişte bu birimde çalışmış personel var')
            if self._diger_baglar(c, ident): neden.append('başka ekranlarda bu birime bağlı kayıt var')
            if neden: raise Conflict('Birim silinemez: ' + '; '.join(neden) + '. Birimi pasife alabilirsiniz.')
            try: c.execute('DELETE FROM aidexa_people.units WHERE id=%s', (ident,))
            except ForeignKeyViolation: raise Conflict('Birim silinemez: başka ekranlarda bu birime bağlı kayıt var. Birimi pasife alabilirsiniz.') from None
            gunluk(c, actor, 'birim', ident, u['name'], 'Birim silindi')
            c.execute('UPDATE aidexa_people.org_revision SET revision=revision+1 WHERE id=1'); self.store.audit(c, actor, str(ident), 'unit.delete')
            return {'deleted': True}

    # ---- norm kadro ----
    def kadro_yaz(self, actor, ident, title, d):
        """Birimdeki bir unvanın norm kadro sayısı. Satır yoksa açılır (unvan birime bağlanır); 0, unvanın birimdeki kadrosunu kaldırır."""
        shape(d, ('norm', 'version')); n = d['norm']; ident, title = uuid(ident), uuid(title)
        if type(n) is not int or not 0 <= n <= NORM_EN_COK: raise Invalid(f'Norm kadro sayısı 0 ile {NORM_EN_COK} arasında tam sayı olmalı')
        with self.store.tx() as c:
            c.execute(KILIT)
            u = c.execute('SELECT name,active FROM aidexa_people.units WHERE id=%s', (ident,)).fetchone()
            t = c.execute('SELECT id,name,active,merged_into FROM aidexa_people.titles WHERE id=%s', (title,)).fetchone()
            if not u or not t: raise Missing('Birim ya da unvan bulunamadı')
            old = c.execute('SELECT norm,version FROM aidexa_people.unit_titles WHERE unit_id=%s AND title_id=%s FOR UPDATE', (ident, title)).fetchone()
            if (old['version'] if old else None) != (version(d['version']) if d['version'] is not None else None): raise Conflict('Kadro değişti. Güncel bilgiyi yeniden alın.')
            if not old:
                if n == 0: raise Invalid('Kadro sayısı en az 1 olmalı')
                if not u['active']: raise Invalid('Kapalı birime kadro eklenemez; önce birimi aktife alın')
                if not t['active']: raise Invalid('Aktif unvan seçin')
            dolu = c.execute('SELECT count(*) AS n FROM aidexa_people.person p JOIN aidexa_people.person_titles pt ON pt.person_subject=p.subject WHERE p.active AND p.unit_id=%s AND pt.title_id=%s', (ident, title)).fetchone()['n']
            if n < dolu: raise Conflict(f'Dolu kadro azaltılamaz: bu unvanda {dolu} kişi var; önce kişiyi başka kadroya taşıyın')
            if n == 0: c.execute('DELETE FROM aidexa_people.unit_titles WHERE unit_id=%s AND title_id=%s', (ident, title)); v = None; op = 'Kadro kaldırıldı: ' + t['name']
            elif old:
                v = c.execute('UPDATE aidexa_people.unit_titles SET norm=%s,version=version+1 WHERE unit_id=%s AND title_id=%s RETURNING version', (n, ident, title)).fetchone()['version']
                op = f"Kadro: {t['name']} {'—' if old['norm'] is None else old['norm']} → {n}"
            else:
                v = c.execute('INSERT INTO aidexa_people.unit_titles(unit_id,title_id,norm,sort_order) SELECT %s,%s,%s,LEAST(9999,COALESCE(max(sort_order),0)+10) FROM aidexa_people.unit_titles WHERE unit_id=%s RETURNING version', (ident, title, n, ident)).fetchone()['version']
                op = f"Kadro eklendi: {t['name']} ({n})"
            # Eskiden bu unvana birleştirilmiş unvanın birimde kalan satırı artık ayrıca durmaz
            c.execute('DELETE FROM aidexa_people.unit_titles WHERE unit_id=%s AND title_id IN (SELECT id FROM aidexa_people.titles WHERE merged_into=%s)', (ident, title))
            gunluk(c, actor, 'kadro', ident, u['name'], op)
            c.execute('UPDATE aidexa_people.org_revision SET revision=revision+1 WHERE id=1'); self.store.audit(c, actor, str(ident), 'unit.title')
            return {'norm': n or None, 'version': v}

    # ---- son değişiklikler ----
    def degisiklikler(self):
        with self.store.tx() as c:
            rows = c.execute("""SELECT q.id,q.tab,q.target,q.name,q.op,q.created_at,q.actor,p.first_name,p.last_name FROM (SELECT l.*,row_number() OVER (PARTITION BY l.tab ORDER BY l.id DESC) AS n FROM aidexa_people.org_log l) q
                LEFT JOIN aidexa_people.person p ON p.subject=q.actor WHERE q.n<=200 ORDER BY q.id DESC""").fetchall()
        return {'items': [{'id': r['id'], 'tab': r['tab'], 'target': r['target'], 'name': r['name'], 'op': r['op'], 'at': r['created_at'], 'subject': r['actor'] if r['first_name'] is not None else None,
                           'by': ' '.join(filter(None, (r['first_name'], r['last_name']))) or None} for r in rows]}

    # ---- şemada gizlenenler ----
    def gizliler(self):
        with self.store.tx() as c: return c.execute('SELECT items,version FROM aidexa_people.org_chart_hidden WHERE id=1').fetchone()

    def gizli_yaz(self, actor, d):
        from psycopg.types.json import Jsonb
        shape(d, ('items', 'version')); l = d['items']
        if not isinstance(l, list) or len(l) > 500 or any(not isinstance(x, str) or not GIZLI_RE.fullmatch(x) for x in l) or len(set(l)) != len(l): raise Invalid('Gizlenecek pozisyon seçimi geçersiz')
        with self.store.tx() as c:
            r = c.execute('UPDATE aidexa_people.org_chart_hidden SET items=%s,version=version+1 WHERE id=1 AND version=%s RETURNING items,version', (Jsonb(l), version(d['version']))).fetchone()
            if not r: raise Conflict('Gizlenenler listesi değişti. Güncel liste yüklendi; işlemi yeniden yapın.')
            self.store.audit(c, actor, 'org-chart', 'org.hidden'); return r

    # ---- geçmiş tarihli yapı ----
    def gecmis_gunleri(self):
        """Yapının değiştiği günler (bugün hariç, en yeni 120). Kayıt migration 064'ün çalıştığı günden başlar."""
        with self.store.tx() as c:
            r = c.execute("SELECT DISTINCT (at AT TIME ZONE 'Europe/Istanbul')::date AS g FROM aidexa_people.org_history ORDER BY g DESC LIMIT 121").fetchall()
            ilk = c.execute("SELECT (min(at) AT TIME ZONE 'Europe/Istanbul')::date AS g FROM aidexa_people.org_history").fetchone()['g']
        return {'since': ilk, 'days': [x['g'] for x in r if x['g'] < today()][:120]}

    def gecmis(self, gun):
        """O günün sonundaki birimler, kadrolar ve kişi yerleşimi; units biçimi /admin/units ile aynıdır. Birim adı o gününküdür; tür, unvan ve kişi adları bugünküdür."""
        from .personnel import managers
        gun = day(gun)
        if gun >= today(): raise Invalid('Geçmiş bir tarih seçin')
        son = datetime.combine(gun + timedelta(days=1), time(), TZ)
        with self.store.tx() as c:
            durum = {}
            for r in c.execute('SELECT DISTINCT ON (kind,key) kind,key,data FROM aidexa_people.org_history WHERE at<%s ORDER BY kind,key,id DESC', (son,)).fetchall():
                if r['data'] is not None: durum.setdefault(r['kind'], {})[r['key']] = r['data']
            tur = {str(r['id']): r for r in c.execute('SELECT id,name,active,default_manager_title FROM aidexa_people.unit_types').fetchall()}
            unvan = {str(r['id']): r['name'] for r in c.execute('SELECT id,name FROM aidexa_people.titles').fetchall()}
            kisi = {r['subject']: r for r in c.execute('SELECT subject,first_name,last_name FROM aidexa_people.person').fetchall()}
        B = durum.get('birim')
        if not B: raise Missing('Bu tarih için yapı kaydı yok')
        kadro = {}
        for k, x in sorted(durum.get('kadro', {}).items(), key=lambda q: (q[1]['sort_order'], unvan.get(q[0][37:], ''))):
            if k[37:] in unvan: kadro.setdefault(k[:36], []).append({'id': k[37:], 'name': unvan[k[37:]], 'norm': x['norm'], 'version': None})
        units = []
        for i, u in B.items():
            t, f, m = tur.get(u['unit_type_id'] or ''), B.get(u['functional_unit_id'] or ''), kisi.get(u['manager_subject'] or '')
            units.append(unit_row(dict(u, id=i, version=0, manager_title_raw=u['manager_title'], hazard_class=None, type_name=t and t['name'], type_active=t and t['active'], type_default_title=t and t['default_manager_title'],
                                       manager_first=m and m['first_name'], manager_last=m and m['last_name'], functional_code=f and f['code'], functional_name=f and f['name'], titles=kadro.get(i))))
        unv = {}
        for k in durum.get('unvan', {}):
            s, t = k.rsplit(':', 1)
            if t in unvan: unv.setdefault(s, []).append({'id': t, 'name': unvan[t]})
        people = [dict(subject=s, unit_id=x['unit_id'], active=x['active'], titles=sorted(unv.get(s, []), key=lambda q: q['name'])) for s, x in durum.get('kisi', {}).items() if s in kisi]
        elle = {s: {'manager_subject': x['manager_subject'], 'starts': day(x['starts'])} for s, x in durum.get('amir', {}).items()}
        amir = managers(people, {u['id']: u for u in units}, elle, gun)
        for p in people: p['manager'] = amir[p['subject']]['manager']
        return {'day': gun, 'units': units, 'people': people}


def yollar(app, prefix, store, actor, body, wrap):
    """Uçlar: hepsi yönetici + taze MFA (actor(True)); yazmalar Origin + CSRF (body())."""
    from flask import request
    o = Organizasyon(store)

    def org_lokasyonlar(): actor(True); return o.lokasyonlar()
    def org_lokasyon_yaz(ident): return o.lokasyon_yaz(actor(True), ident, body())
    def org_birim_tasi(ident): return o.birim_tasi(actor(True), ident, body())
    def org_birim_sil(ident): return o.birim_sil(actor(True), ident, body())
    def org_kadro_yaz(ident, title): return o.kadro_yaz(actor(True), ident, title, body())
    def org_degisiklikler(): actor(True); return o.degisiklikler()
    def org_gizliler(): actor(True); return o.gizliler()
    def org_gizli_yaz(): return o.gizli_yaz(actor(True), body())
    def org_gecmis_gunleri(): actor(True); return o.gecmis_gunleri()
    def org_gecmis(gun): actor(True); return o.gecmis(gun)
    for method, path, fn in [('GET', '/admin/locations', org_lokasyonlar), ('PUT', '/admin/locations/<ident>', org_lokasyon_yaz),
                             ('POST', '/admin/units/<ident>/move', org_birim_tasi), ('DELETE', '/admin/units/<ident>', org_birim_sil), ('PUT', '/admin/units/<ident>/titles/<title>', org_kadro_yaz),
                             ('GET', '/admin/org/changes', org_degisiklikler), ('GET', '/admin/org/hidden', org_gizliler), ('PUT', '/admin/org/hidden', org_gizli_yaz),
                             ('GET', '/admin/org/history', org_gecmis_gunleri), ('GET', '/admin/org/history/<gun>', org_gecmis)]:
        app.add_url_rule(prefix + path, 'people_v1_' + fn.__name__, wrap(fn), methods=[method])
