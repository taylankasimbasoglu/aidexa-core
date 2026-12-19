"""DS-07 / EXA-64: yonetici kontrollu merkezi tema surumleri (sunucu temeli).

Model (KAR-018): taslak -> dogrulandi -> onaylandi -> yayinda; geri alma ve fabrika varsayilanina donus.
- Fabrika temalari degismez; her surum fabrika (veya baska bir surumun kopyasi) uzerine yalniz tipli override seti tasir.
- Taslak olusturma/guncelleme, dogrulama, onay ve onizleme aktif temayi DEGISTIRMEZ. Yalniz acik 'yayinla' ve 'geri al'
  islemleri kurum geneli aktif isaretcisini (theme_active) tek islemde (atomik) degistirir.
- Es zamanlilik: surum satirinda 'version', aktif isaretcide 'version' (activeVersion) beklenen degerle karsilastirilir.
- Icerik degisirse dogrulama ve onay gecersizlesir (durum taslaga doner). Yayin aninda dogrulama yeniden calisir.
- Kisisel secim (KAR-019): kullanici yalniz yayindaki renk surumlerinden secer; secim gecersiz/yayindan kalkmissa kurum
  varsayilanina, o da yoksa fabrika varsayilanina dusulur. Oncelik: kisisel > kurum > fabrika. Modul/temsilcilik istisnasi yok.
- Dort goz (KAR-020): onay, yayin, geri alma ve yayindan kaldirma yalniz onay yetkilisi rolune (THEME_APPROVER_ROLE) sahip
  kullanicilarca yapilir; surumu olusturan/guncelleyen (authors) kendi surumunu onaylayamaz ve yayinlayamaz. Sunucuda zorunlu,
  veritabaninda CHECK ile de korunur; reddedilen girisimler ayri islemle denetim kaydina yazilir.
- Tipografi (KAR-020): font_family, base_size_px, line_height ve 10 rol orani; sinir disi deger kaydedilmez.
- Her yazma theme_audit'e kim/ne zaman/eski-yeni/surum/kapsam olarak yazilir."""
import hashlib
import json
from uuid import uuid4
from .domain import Invalid, Conflict, Missing, Forbidden, text, shape, version
from .db import uuid
from . import theme_validation as tv

LOCK = 8216039
# Keycloak realm rolu; platform sahibi verir (bu kod rol olusturmaz). Onay/yayin icin portal-admin + taze MFA'ya EK olarak gerekir.
THEME_APPROVER_ROLE = 'portal-theme-approver'
AREAS = ('color', 'typography', 'menu')
PERSONAL_AREAS = ('color',)
SINGLE_SCOPE = 'web'
EDITABLE = ('draft', 'validated', 'approved')
# Taslakta tutulabilen (yayini engelleyen ama tip hatasi olmayan) dogrulama sonuclari.
# Tipografi ve menude sinir disi deger hic kaydedilmez (KAR-020).
DRAFT_TOLERATED = {'LOW_CONTRAST', 'LOW_FOCUS_CONTRAST'}
REV_COLS = ('id,area,scope,name,base_revision_id,overrides,status,validation,content_sha256,version,authors,created_by,created_at,updated_by,updated_at,'
            'validated_by,validated_at,approved_by,approved_at,published_by,published_at,withdrawn_by,withdrawn_at')
AUDIT_LIMIT = 200


def content_hash(area, scope, overrides):
    raw = json.dumps({'area': area, 'scope': scope, 'overrides': overrides}, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
    return hashlib.sha256(raw.encode('ascii')).hexdigest()


class _Denied(Exception):
    def __init__(self, action, area, scope, rev, reason):
        super().__init__(reason); self.action = action; self.area = area; self.scope = scope; self.rev = rev; self.reason = reason


def _jsonb(v):
    from psycopg.types.json import Jsonb
    return None if v is None else Jsonb(v)


class Theme:
    def __init__(self, store, rules=None, factory=None):
        self.store = store; self._rules = rules; self._factory = factory

    # ---------------- kurallar ----------------
    def rules(self):
        if self._rules is None: self._rules = tv.load_rules()
        return self._rules

    def focus_rules(self):
        if getattr(self, '_focus_rules', None) is None: self._focus_rules = tv.load_focus_rules()
        return self._focus_rules

    def factory(self):
        if self._factory is None: self._factory = tv.load_factory()
        return self._factory

    def scopes(self, area):
        if area == 'color': return tuple(self.rules())
        if area in ('typography', 'menu'): return (SINGLE_SCOPE,)
        raise Invalid('Geçersiz tema alanı')

    def area_scope(self, area, scope):
        if not isinstance(area, str) or area not in AREAS: raise Invalid('Geçersiz tema alanı')
        if not isinstance(scope, str) or scope not in self.scopes(area): raise Invalid('Geçersiz tema kapsamı')
        return area, scope

    def check(self, area, scope, overrides):
        """Saf dogrulama raporu (kaydetmez, aktif temayi degistirmez)."""
        if area == 'color': return tv.validate_candidate(self.factory(), scope, overrides, self.rules(), focus_rules=self.focus_rules())
        if area == 'typography': return tv.validate_typography_profile(overrides)
        return tv.validate_menu(overrides)

    def clean_overrides(self, area, scope, overrides):
        """Kaydetmeden once: yalniz izinli alan ve tipli deger; normalize edilmis override seti doner.
        Kontrast/12px gibi yayin engelleri taslakta tutulabilir, ama tip/alan hatasi asla kaydedilmez."""
        r = self.check(area, scope, overrides)
        codes = {e['code'] for e in r['errors']}
        if not r['ok'] and (not codes <= DRAFT_TOLERATED or (area == 'color' and r['colors'] is None) or (area != 'color' and r['values'] is None)):
            raise Invalid('Geçersiz tema değeri: ' + ','.join(sorted(codes)))
        if area == 'color': return {k: tv.opaque_hex(overrides[k]) for k in tv.own_keys(overrides)}
        return {k: (dict(overrides[k]) if isinstance(overrides[k], dict) else overrides[k]) for k in tv.own_keys(overrides)}

    def preview(self, d):
        """Onizleme: kaydetmez, aktif temayi degistirmez. Gorsel onizleme ekrani DS-05 sonrasi."""
        shape(d, ('area', 'scope', 'overrides'))
        area, scope = self.area_scope(d['area'], d['scope'])
        r = self.check(area, scope, d['overrides'])
        return {'area': area, 'scope': scope, 'report': r, 'publishable': bool(r['ok'])}

    def catalog(self):
        rules = self.rules()
        return {'areas': list(AREAS), 'personalAreas': list(PERSONAL_AREAS),
                'editable': {'color': tv.editable_color_fields(rules), 'typography': {SINGLE_SCOPE: list(tv.TYPOGRAPHY_PROFILE_FIELDS)}, 'typographyRoles': list(tv.TYPOGRAPHY_ROLES_FACTORY_PX), 'menu': {SINGLE_SCOPE: list(tv.MENU_FACTORY)}},
                'factory': {'typography': {**tv.TYPOGRAPHY_POLICY['typography']['factory'], 'role_ratios': tv.factory_role_ratios(), 'role_sizes_px': dict(tv.TYPOGRAPHY_ROLES_FACTORY_PX)}, 'menu': dict(tv.MENU_FACTORY),
                            'color': {s: {k: tv.opaque_hex((self.factory()['scopes'].get(s) or {}).get(k, {}).get('value'), True) for k in r['editable']} for s, r in rules.items()}},
                'approverRole': THEME_APPROVER_ROLE,
                'limits': {'contrastMinimum': tv.CONTRAST_MINIMUM, 'contrastTarget': tv.CONTRAST_TARGET, 'bodyMinPx': tv.BODY_MIN_PX, 'roleMaxPx': tv.ROLE_MAX_PX, 'roleFloorPx': tv.ROLE_FLOOR_PX,
                           'menuMinPx': tv.MENU_MIN_PX, 'menuMaxPx': tv.MENU_MAX_PX}}

    # ---------------- yardimcilar ----------------
    def audit(self, c, actor, action, area, scope, rev=None, ver=None, old=None, new=None):
        c.execute('INSERT INTO aidexa_people.theme_audit(actor,action,area,scope,revision_id,revision_version,old_value,new_value) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',
                  (actor, action, area, scope, rev, ver, _jsonb(old), _jsonb(new)))

    def _lock_rev(self, c, ident, ver):
        r = c.execute('SELECT ' + REV_COLS + ' FROM aidexa_people.theme_revision WHERE id=%s FOR UPDATE', (ident,)).fetchone()
        if not r: raise Missing('Tema sürümü bulunamadı')
        if r['version'] != version(ver): raise Conflict('Tema sürümü değişti. Güncel bilgiyi yeniden alın.')
        return r

    def _active(self, c, area, scope, lock=False):
        return c.execute('SELECT area,scope,revision_id,version,updated_by,updated_at FROM aidexa_people.theme_active WHERE area=%s AND scope=%s' + (' FOR UPDATE' if lock else ''), (area, scope)).fetchone()

    def _expect_active(self, cur, expected):
        if type(expected) is not int or expected < 0: raise Invalid('Geçersiz aktif sürüm')
        if (cur['version'] if cur else 0) != expected: raise Conflict('Aktif tema değişti. Güncel bilgiyi yeniden alın.')

    def _set_active(self, c, actor, area, scope, rev):
        c.execute('INSERT INTO aidexa_people.theme_active(area,scope,revision_id,updated_by) VALUES(%s,%s,%s,%s) '
                  'ON CONFLICT (area,scope) DO UPDATE SET revision_id=EXCLUDED.revision_id,version=aidexa_people.theme_active.version+1,updated_by=EXCLUDED.updated_by,updated_at=clock_timestamp() RETURNING version',
                  (area, scope, rev, actor))
        return self._active(c, area, scope)['version']

    def _require_publishable(self, r):
        rep = self.check(r['area'], r['scope'], r['overrides'])
        if not rep['ok']: raise Conflict('Doğrulama geçmiyor; yayın engellendi')
        if content_hash(r['area'], r['scope'], r['overrides']) != r['content_sha256']: raise Conflict('İçerik doğrulanan içerikle aynı değil')
        return rep

    @staticmethod
    def _four_eyes(action, actor, r, approver):
        """KAR-020: onay yetkilisi rolu zorunlu; surumun yazari (olusturan/guncelleyen) onaylayamaz/yayinlayamaz."""
        if not approver: raise _Denied(action, r['area'], r['scope'], r['id'], 'approver_role_required')
        if actor in (r['authors'] or ()): raise _Denied(action, r['area'], r['scope'], r['id'], 'author_cannot_approve')

    def _guarded(self, actor, fn):
        """Islemi calistirir; dort goz reddi olursa ana islem geri alinir, ret ayri islemle denetime yazilir."""
        try: return fn()
        except _Denied as e:
            with self.store.tx() as c:
                self.audit(c, actor, e.action + '_denied', e.area, e.scope, e.rev, None, None, {'reason': e.reason})
            raise Forbidden('Bu işlem için ayrı onay yetkilisi gerekir; sürümü hazırlayan veya güncelleyen kişi onaylayamaz ve yayınlayamaz.') from None

    @staticmethod
    def _public(r):
        return {k: r[k] for k in ('id', 'area', 'scope', 'name', 'base_revision_id', 'overrides', 'status', 'validation', 'version', 'authors', 'created_by', 'created_at', 'updated_by', 'updated_at',
                                  'validated_by', 'validated_at', 'approved_by', 'approved_at', 'published_by', 'published_at', 'withdrawn_by', 'withdrawn_at')}

    # ---------------- yonetici: okuma ----------------
    def admin_list(self, area=None):
        if area is not None and area not in AREAS: raise Invalid('Geçersiz tema alanı')
        with self.store.tx() as c:
            revs = c.execute('SELECT ' + REV_COLS + ' FROM aidexa_people.theme_revision' + (' WHERE area=%s' if area else '') + ' ORDER BY area,scope,updated_at DESC,id LIMIT 2000', (area,) if area else ()).fetchall()
            act = c.execute('SELECT area,scope,revision_id,version,updated_by,updated_at FROM aidexa_people.theme_active ORDER BY area,scope').fetchall()
        return {'items': [self._public(r) for r in revs], 'active': act, 'catalog': self.catalog()}

    def admin_get(self, ident):
        ident = uuid(ident)
        with self.store.tx() as c:
            r = c.execute('SELECT ' + REV_COLS + ' FROM aidexa_people.theme_revision WHERE id=%s', (ident,)).fetchone()
            if not r: raise Missing('Tema sürümü bulunamadı')
            hist = c.execute('SELECT id,actor,action,area,scope,revision_id,revision_version,old_value,new_value,created_at FROM aidexa_people.theme_audit WHERE revision_id=%s ORDER BY id DESC LIMIT %s', (ident, AUDIT_LIMIT)).fetchall()
        return {**self._public(r), 'history': hist}

    def audit_list(self, area=None, scope=None):
        if area is not None: self.area_scope(area, scope)
        with self.store.tx() as c:
            rows = c.execute('SELECT id,actor,action,area,scope,revision_id,revision_version,old_value,new_value,created_at FROM aidexa_people.theme_audit' +
                             (' WHERE area=%s AND scope=%s' if area else '') + ' ORDER BY id DESC LIMIT %s', ((area, scope, AUDIT_LIMIT) if area else (AUDIT_LIMIT,))).fetchall()
        return {'items': rows}

    # ---------------- yonetici: taslak ----------------
    def create(self, actor, d):
        """Yeni taslak: fabrika uzerine (from='factory' veya yok) ya da var olan bir surumun kopyasi. Aktif tema degismez."""
        shape(d, ('area', 'scope', 'name'), ('from', 'overrides'))
        area, scope = self.area_scope(d['area'], d['scope']); name = text(d['name'], 80)
        src = d.get('from', 'factory')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (LOCK,))
            base = None; overrides = {}
            if src != 'factory':
                base = c.execute('SELECT id,area,scope,overrides FROM aidexa_people.theme_revision WHERE id=%s', (uuid(src),)).fetchone()
                if not base: raise Missing('Kaynak tema sürümü bulunamadı')
                if (base['area'], base['scope']) != (area, scope): raise Invalid('Kaynak sürüm aynı alan ve kapsamda olmalı')
                overrides = dict(base['overrides'])
            if 'overrides' in d: overrides = d['overrides']
            overrides = self.clean_overrides(area, scope, overrides)
            ident = uuid4()
            c.execute('INSERT INTO aidexa_people.theme_revision(id,area,scope,name,base_revision_id,overrides,authors,created_by,updated_by) VALUES(%s,%s,%s,%s,%s,%s,ARRAY[%s]::varchar(128)[],%s,%s)',
                      (ident, area, scope, name, base['id'] if base else None, _jsonb(overrides), actor, actor, actor))
            self.audit(c, actor, 'theme.create', area, scope, ident, 1, {'from': str(base['id']) if base else 'factory'}, {'name': name, 'overrides': overrides})
            return {'id': ident, 'version': 1, 'status': 'draft'}

    def update(self, actor, ident, d):
        """Taslak/dogrulanmis/onayli surumu gunceller; dogrulama ve onay gecersizlesir (taslaga doner). Yayinlanmis surum degismez."""
        shape(d, ('version',), ('name', 'overrides'))
        if 'name' not in d and 'overrides' not in d: raise Invalid('Değişiklik yok')
        ident = uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (LOCK,))
            r = self._lock_rev(c, ident, d['version'])
            if r['status'] not in EDITABLE: raise Conflict('Yayınlanmış sürüm değiştirilemez; kopyalayarak yeni taslak açın')
            name = text(d['name'], 80) if 'name' in d else r['name']
            overrides = self.clean_overrides(r['area'], r['scope'], d['overrides']) if 'overrides' in d else r['overrides']
            c.execute("UPDATE aidexa_people.theme_revision SET name=%s,overrides=%s,status='draft',validation=NULL,content_sha256=NULL,validated_by=NULL,validated_at=NULL,"
                      'approved_by=NULL,approved_at=NULL,authors=CASE WHEN %s=ANY(authors) THEN authors ELSE array_append(authors,%s::varchar(128)) END,'
                      'version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (name, _jsonb(overrides), actor, actor, actor, ident))
            self.audit(c, actor, 'theme.update', r['area'], r['scope'], ident, r['version'] + 1, {'name': r['name'], 'overrides': r['overrides'], 'status': r['status']}, {'name': name, 'overrides': overrides, 'status': 'draft'})
            return {'id': ident, 'version': r['version'] + 1, 'status': 'draft'}

    def validate(self, actor, ident, d):
        """Sunucu dogrulamasi. Gecerse durum 'validated' (icerik ozeti saklanir); gecmezse taslak kalir ve rapor saklanir."""
        shape(d, ('version',)); ident = uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (LOCK,))
            r = self._lock_rev(c, ident, d['version'])
            if r['status'] not in ('draft', 'validated'): raise Conflict('Bu durumdaki sürüm yeniden doğrulanamaz')
            rep = self.check(r['area'], r['scope'], r['overrides'])
            stored = {'ok': rep['ok'], 'errors': rep['errors'], 'warnings': rep.get('warnings', [])}
            if rep['ok']:
                c.execute("UPDATE aidexa_people.theme_revision SET status='validated',validation=%s,content_sha256=%s,validated_by=%s,validated_at=clock_timestamp(),"
                          'version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (_jsonb(stored), content_hash(r['area'], r['scope'], r['overrides']), actor, actor, ident))
                status = 'validated'
            else:
                c.execute("UPDATE aidexa_people.theme_revision SET status='draft',validation=%s,content_sha256=NULL,validated_by=NULL,validated_at=NULL,"
                          'version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (_jsonb(stored), actor, ident))
                status = 'draft'
            self.audit(c, actor, 'theme.validate' if rep['ok'] else 'theme.validate_failed', r['area'], r['scope'], ident, r['version'] + 1, {'status': r['status']}, {'status': status, 'report': stored})
            return {'id': ident, 'version': r['version'] + 1, 'status': status, 'report': rep}

    def approve(self, actor, ident, d, approver=False):
        shape(d, ('version',)); ident = uuid(ident)
        return self._guarded(actor, lambda: self._approve(actor, ident, d, approver))

    def _approve(self, actor, ident, d, approver):
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (LOCK,))
            r = self._lock_rev(c, ident, d['version'])
            self._four_eyes('theme.approve', actor, r, approver)
            if r['status'] != 'validated': raise Conflict('Yalnız doğrulanmış sürüm onaylanabilir')
            self._require_publishable(r)
            c.execute("UPDATE aidexa_people.theme_revision SET status='approved',approved_by=%s,approved_at=clock_timestamp(),version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s", (actor, actor, ident))
            self.audit(c, actor, 'theme.approve', r['area'], r['scope'], ident, r['version'] + 1, {'status': 'validated'}, {'status': 'approved', 'authors': list(r['authors'])})
            return {'id': ident, 'version': r['version'] + 1, 'status': 'approved'}

    # ---------------- yonetici: yayin ve geri alma (atomik) ----------------
    def publish(self, actor, ident, d, approver=False):
        """Onayli surumu yayinlar ve kurum geneli aktif surum yapar (tek islem). Dogrulama yeniden calisir. Dort goz zorunlu."""
        shape(d, ('version', 'activeVersion')); ident = uuid(ident)
        return self._guarded(actor, lambda: self._publish(actor, ident, d, approver))

    def _publish(self, actor, ident, d, approver):
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (LOCK,))
            r = self._lock_rev(c, ident, d['version'])
            self._four_eyes('theme.publish', actor, r, approver)
            if r['status'] != 'approved': raise Conflict('Yalnız onaylanmış sürüm yayınlanabilir')
            cur = self._active(c, r['area'], r['scope'], lock=True)
            self._expect_active(cur, d['activeVersion'])
            self._require_publishable(r)
            c.execute("UPDATE aidexa_people.theme_revision SET status='published',published_by=%s,published_at=clock_timestamp(),version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s", (actor, actor, ident))
            av = self._set_active(c, actor, r['area'], r['scope'], ident)
            old = cur['revision_id'] if cur else None
            self.audit(c, actor, 'theme.publish', r['area'], r['scope'], ident, r['version'] + 1, {'activeRevision': str(old) if old else 'factory'}, {'activeRevision': str(ident), 'overrides': r['overrides']})
            return {'id': ident, 'version': r['version'] + 1, 'status': 'published', 'activeVersion': av}

    def rollback(self, actor, area, scope, d, approver=False):
        """Kurum geneli aktif surumu daha once yayinlanmis bir surume ya da fabrika varsayilanina ('factory') dondurur.
        Birakilan surum yayindan kaldirilir (withdrawn; kisisel secimler kurum varsayilanina duser). Geri yuklenen surum yeniden dogrulanir."""
        shape(d, ('activeVersion', 'to'))
        area, scope = self.area_scope(area, scope)
        to = d['to']
        target = None if to == 'factory' else uuid(to)
        return self._guarded(actor, lambda: self._rollback(actor, area, scope, d, target, approver))

    def _rollback(self, actor, area, scope, d, target, approver):
        if not approver: raise _Denied('theme.rollback', area, scope, target, 'approver_role_required')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (LOCK,))
            cur = self._active(c, area, scope, lock=True)
            self._expect_active(cur, d['activeVersion'])
            old = cur['revision_id'] if cur else None
            if old == target: raise Conflict('Seçilen sürüm zaten aktif')
            if target is not None:
                t = c.execute('SELECT ' + REV_COLS + ' FROM aidexa_people.theme_revision WHERE id=%s FOR UPDATE', (target,)).fetchone()
                if not t: raise Missing('Tema sürümü bulunamadı')
                if (t['area'], t['scope']) != (area, scope) or t['published_at'] is None: raise Invalid('Yalnız aynı kapsamda daha önce yayınlanmış sürüm geri yüklenebilir')
                self._four_eyes('theme.rollback', actor, t, approver)  # geri yukleme de bir yayindir
                self._require_publishable(t)
                if t['status'] == 'withdrawn':
                    c.execute("UPDATE aidexa_people.theme_revision SET status='published',withdrawn_by=NULL,withdrawn_at=NULL,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s", (actor, target))
            if old is not None:
                c.execute("UPDATE aidexa_people.theme_revision SET status='withdrawn',withdrawn_by=%s,withdrawn_at=clock_timestamp(),version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s AND status='published'", (actor, actor, old))
            av = self._set_active(c, actor, area, scope, target)
            self.audit(c, actor, 'theme.factory_reset' if target is None else 'theme.rollback', area, scope, target or old, None,
                       {'activeRevision': str(old) if old else 'factory'}, {'activeRevision': str(target) if target else 'factory', 'withdrawn': str(old) if old else None})
            return {'area': area, 'scope': scope, 'activeRevision': target, 'activeVersion': av}

    def withdraw(self, actor, ident, d, approver=False):
        """Aktif olmayan yayindaki surumu yayindan kaldirir (kisisel secim listesinden cikar). Aktif surum icin geri alma kullanilir."""
        shape(d, ('version',)); ident = uuid(ident)
        return self._guarded(actor, lambda: self._withdraw(actor, ident, d, approver))

    def _withdraw(self, actor, ident, d, approver):
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (LOCK,))
            r = self._lock_rev(c, ident, d['version'])
            if not approver: raise _Denied('theme.withdraw', r['area'], r['scope'], ident, 'approver_role_required')
            if r['status'] != 'published': raise Conflict('Yalnız yayındaki sürüm yayından kaldırılabilir')
            cur = self._active(c, r['area'], r['scope'], lock=True)
            if cur and cur['revision_id'] == ident: raise Conflict('Aktif sürüm yayından kaldırılamaz; önce geri alın')
            c.execute("UPDATE aidexa_people.theme_revision SET status='withdrawn',withdrawn_by=%s,withdrawn_at=clock_timestamp(),version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s", (actor, actor, ident))
            self.audit(c, actor, 'theme.withdraw', r['area'], r['scope'], ident, r['version'] + 1, {'status': 'published'}, {'status': 'withdrawn'})
            return {'id': ident, 'version': r['version'] + 1, 'status': 'withdrawn'}

    # ---------------- kisisel (KAR-019) ----------------
    def resolve(self, c, sub):
        """Etkin tema: alan+kapsam basina kisisel (gecerli ve yayinda) > kurum (yayinda) > fabrika."""
        org = {(r['area'], r['scope']): r for r in c.execute(
            "SELECT a.area,a.scope,a.revision_id,a.version,r.name,r.overrides,r.status FROM aidexa_people.theme_active a LEFT JOIN aidexa_people.theme_revision r ON r.id=a.revision_id").fetchall()}
        mine = {(r['area'], r['scope']): r for r in c.execute(
            'SELECT u.area,u.scope,u.revision_id,r.name,r.overrides,r.status,r.area AS rarea,r.scope AS rscope FROM aidexa_people.theme_user_choice u JOIN aidexa_people.theme_revision r ON r.id=u.revision_id WHERE u.subject=%s', (sub,)).fetchall()}
        out = []
        for area in AREAS:
            for scope in self.scopes(area):
                p = mine.get((area, scope)); o = org.get((area, scope))
                if p and p['status'] == 'published' and (p['rarea'], p['rscope']) == (area, scope):
                    e = {'source': 'personal', 'revisionId': p['revision_id'], 'name': p['name'], 'overrides': p['overrides']}
                elif o and o['revision_id'] and o['status'] == 'published':
                    e = {'source': 'org', 'revisionId': o['revision_id'], 'name': o['name'], 'overrides': o['overrides']}
                else:
                    e = {'source': 'factory', 'revisionId': None, 'name': None, 'overrides': {}}
                out.append({'area': area, 'scope': scope, **e, 'personalChoice': p['revision_id'] if p else None})
        return out

    def me(self, sub):
        with self.store.tx() as c:
            eff = self.resolve(c, sub)
            opts = c.execute("SELECT id,area,scope,name,published_at FROM aidexa_people.theme_revision WHERE status='published' AND area=ANY(%s) ORDER BY area,scope,published_at DESC,id", (list(PERSONAL_AREAS),)).fetchall()
        return {'effective': eff, 'options': opts}

    def choose(self, sub, d):
        """Kullanici yalniz KENDI secimini yazar (subject oturumdan gelir). revisionId=None secimi kaldirir (kurum varsayilani)."""
        shape(d, ('area', 'scope', 'revisionId'))
        area, scope = self.area_scope(d['area'], d['scope'])
        if area not in PERSONAL_AREAS: raise Invalid('Bu alan için kişisel seçim yapılamaz')
        rid = None if d['revisionId'] is None else uuid(d['revisionId'])
        with self.store.tx() as c:
            old = c.execute('SELECT revision_id FROM aidexa_people.theme_user_choice WHERE subject=%s AND area=%s AND scope=%s FOR UPDATE', (sub, area, scope)).fetchone()
            old = old['revision_id'] if old else None
            if rid is None:
                c.execute('DELETE FROM aidexa_people.theme_user_choice WHERE subject=%s AND area=%s AND scope=%s', (sub, area, scope))
            else:
                r = c.execute('SELECT area,scope,status FROM aidexa_people.theme_revision WHERE id=%s FOR SHARE', (rid,)).fetchone()
                if not r or r['status'] != 'published' or (r['area'], r['scope']) != (area, scope): raise Invalid('Yalnız yayındaki temalardan seçim yapılabilir')
                c.execute('INSERT INTO aidexa_people.theme_user_choice(subject,area,scope,revision_id) VALUES(%s,%s,%s,%s) ON CONFLICT (subject,area,scope) DO UPDATE SET revision_id=EXCLUDED.revision_id,updated_at=clock_timestamp()', (sub, area, scope, rid))
            self.audit(c, sub, 'theme.personal.clear' if rid is None else 'theme.personal.select', area, scope, rid or old, None,
                       {'revision': str(old) if old else None}, {'revision': str(rid) if rid else None})
        return {'area': area, 'scope': scope, 'revisionId': rid}
