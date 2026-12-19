"""DS-07 / EXA-64 opt-in kabul: gercek PostgreSQL (tek kullanimlik test veritabani; 039 dahil tum migration'lar).
Servis calisma rolu ile calisir (grant'ler de sinanir); denetim ve tetik kontrolleri migration (sahip) DSN'i ile okunur.
Kapsam: taslak/dogrulama/onay/yayin akisi, aktif temanin yalniz acik yayinla degismesi, es zamanlilik, geri alma ve fabrika
varsayilani, yayinlanmis surumun degismezligi, KAR-019 kisisel secim onceligi ve denetim kaydi."""
import os, pathlib, unittest
from uuid import uuid4
import psycopg
from aidexa_people.db import Store
from aidexa_people.theme import Theme
from aidexa_people.domain import Invalid, Conflict, Missing, Forbidden

ROOT = pathlib.Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class ThemePostgres(unittest.TestCase):
    def setUp(self):
        self.t = Theme(Store(os.environ['AIDEXA_PEOPLE_TEST_DSN'])); self.admin = 'test-admin-' + uuid4().hex[:6]; self.approver = 'test-approver-' + uuid4().hex[:6]

    def owner(self): return psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN'])

    def av(self, area, scope):
        return next((a['version'] for a in self.t.admin_list()['active'] if (a['area'], a['scope']) == (area, scope)), 0)

    def active(self, area, scope):
        return next((a['revision_id'] for a in self.t.admin_list()['active'] if (a['area'], a['scope']) == (area, scope)), None)

    def rev(self, i): return self.t.admin_get(i)

    def effective(self, sub, area, scope):
        return next(e for e in self.t.me(sub)['effective'] if (e['area'], e['scope']) == (area, scope))

    def audits(self, rev):
        with self.owner() as c:
            return c.execute('SELECT actor,action,old_value,new_value FROM aidexa_people.theme_audit WHERE revision_id=%s ORDER BY id', (rev,)).fetchall()

    def published(self, area, scope, overrides, name=None):
        """Taslak -> dogrulandi -> onaylandi -> yayinda; donus: kimlik."""
        r = self.t.create(self.admin, dict(area=area, scope=scope, name=name or 'T ' + uuid4().hex[:6], overrides=overrides)); i = r['id']
        v = self.t.validate(self.admin, i, dict(version=1)); self.assertEqual(v['status'], 'validated', v['report'])
        self.t.approve(self.approver, i, dict(version=2), approver=True)
        self.t.publish(self.approver, i, dict(version=3, activeVersion=self.av(area, scope)), approver=True)
        return i

    def test_migration_is_idempotent_and_creates_no_active_theme(self):
        sql = (ROOT / 'migrations/039_theme_revisions.sql').read_text()
        tables = ('theme_revision', 'theme_active', 'theme_user_choice', 'theme_audit')
        with self.owner() as c:
            before = [c.execute('SELECT count(*) FROM aidexa_people.' + t).fetchone()[0] for t in tables]
            c.execute(sql); c.execute(sql)
            self.assertEqual([c.execute('SELECT count(*) FROM aidexa_people.' + t).fetchone()[0] for t in tables], before)

    def test_draft_validate_approve_publish_and_active_changes_only_on_publish(self):
        scope = 'ui-kit'; before = (self.active('color', scope), self.av('color', scope))
        i = self.t.create(self.admin, dict(area='color', scope=scope, name='Kurum mavi', overrides={'button-primary': '#315F97', 'button-primary-hover': '#315f97', 'focus': '#3C6DA8'}))['id']  # EXA-59 karar 1: odak 3:1 yayin engeli; K-7 varsayilan odak
        r = self.rev(i); self.assertEqual((r['status'], r['version'], r['overrides']), ('draft', 1, {'button-primary': '#315f97', 'button-primary-hover': '#315f97', 'focus': '#3c6da8'}))
        with self.assertRaises(Conflict): self.t.update(self.admin, i, dict(version=2, name='x'))
        self.t.update(self.admin, i, dict(version=1, name='Kurum mavi 2'))
        v = self.t.validate(self.admin, i, dict(version=2)); self.assertEqual(v['status'], 'validated'); self.assertTrue(any(w['code'] == 'BELOW_TARGET' for w in v['report']['warnings']))
        self.t.update(self.admin, i, dict(version=3, overrides={'button-primary': '#315f97', 'button-primary-hover': '#2b5384', 'focus': '#3c6da8'}))
        r = self.rev(i); self.assertEqual((r['status'], r['validation'], r['validated_at']), ('draft', None, None))  # icerik degisti: dogrulama gecersiz
        with self.assertRaises(Conflict): self.t.approve(self.approver, i, dict(version=4), approver=True)
        self.t.validate(self.admin, i, dict(version=4)); self.t.approve(self.approver, i, dict(version=5), approver=True)
        self.assertEqual(self.rev(i)['status'], 'approved')
        self.assertEqual((self.active('color', scope), self.av('color', scope)), before)  # taslak/dogrulama/onay aktif temayi degistirmez
        with self.assertRaises(Conflict): self.t.publish(self.approver, i, dict(version=6, activeVersion=before[1] + 7), approver=True)
        p = self.t.publish(self.approver, i, dict(version=6, activeVersion=before[1]), approver=True)
        self.assertEqual((p['status'], p['activeVersion']), ('published', before[1] + 1)); self.assertEqual(self.active('color', scope), i)
        e = self.effective('u-' + uuid4().hex[:8], 'color', scope); self.assertEqual((e['source'], e['revisionId']), ('org', i))
        actions = [a[1] for a in self.audits(i)]
        self.assertEqual(actions, ['theme.create', 'theme.update', 'theme.validate', 'theme.update', 'theme.validate', 'theme.approve', 'theme.publish'])
        pub = self.audits(i)[-1]; self.assertEqual(pub[0], self.approver); self.assertEqual(pub[2]['activeRevision'], str(before[0]) if before[0] else 'factory'); self.assertEqual(pub[3]['activeRevision'], str(i))
        # yayinlanmis surum degismez (uygulama + veritabani tetigi)
        with self.assertRaises(Conflict): self.t.update(self.admin, i, dict(version=7, name='degisti'))
        with self.owner() as c:
            with self.assertRaises(psycopg.errors.RaiseException): c.execute("UPDATE aidexa_people.theme_revision SET overrides='{}'::jsonb WHERE id=%s", (i,))
            c.rollback()
        with self.owner() as c:
            with self.assertRaises(psycopg.errors.RaiseException): c.execute('DELETE FROM aidexa_people.theme_revision WHERE id=%s', (i,))
            c.rollback()
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_TEST_DSN']) as c:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege): c.execute('DELETE FROM aidexa_people.theme_audit')
            c.rollback()
            with self.assertRaises(psycopg.errors.InsufficientPrivilege): c.execute('DELETE FROM aidexa_people.theme_revision')
            c.rollback()
        # temizlik: fabrika varsayilanina don (diger testleri etkilemesin)
        self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to='factory'), approver=True)

    def test_four_eyes_author_cannot_approve_or_publish_kar020(self):
        scope = 'people-management'; other = 'test-approver2-' + uuid4().hex[:6]
        before = (self.active('color', scope), self.av('color', scope))
        i = self.t.create(self.admin, dict(area='color', scope=scope, name='Dort goz'))['id']
        self.t.validate(self.admin, i, dict(version=1))
        with self.assertRaises(Forbidden): self.t.approve(self.admin, i, dict(version=2), approver=True)   # yazar, rolu olsa bile onaylayamaz
        with self.assertRaises(Forbidden): self.t.approve(self.approver, i, dict(version=2), approver=False)  # onay yetkisi yok
        self.assertEqual(self.rev(i)['status'], 'validated')
        # onay yetkilisi taslagi guncellerse yazar olur ve artik onaylayamaz
        self.t.update(self.approver, i, dict(version=2, name='Dort goz 2'))
        self.assertEqual(self.rev(i)['authors'], [self.admin, self.approver])
        self.t.validate(self.admin, i, dict(version=3))
        with self.assertRaises(Forbidden): self.t.approve(self.approver, i, dict(version=4), approver=True)
        self.t.approve(other, i, dict(version=4), approver=True)
        with self.assertRaises(Forbidden): self.t.publish(self.admin, i, dict(version=5, activeVersion=before[1]), approver=True)
        with self.assertRaises(Forbidden): self.t.publish(self.approver, i, dict(version=5, activeVersion=before[1]), approver=True)
        with self.assertRaises(Forbidden): self.t.publish(other, i, dict(version=5, activeVersion=before[1]), approver=False)
        with self.assertRaises(Forbidden): self.t.rollback(self.admin, 'color', scope, dict(activeVersion=before[1], to='factory'), approver=False)
        self.assertEqual((self.active('color', scope), self.av('color', scope)), before)  # reddedilen girisimler aktif temayi degistirmez
        denied = [(a[0], a[1], a[3]['reason']) for a in self.audits(i) if a[1].endswith('_denied')]
        self.assertEqual(denied, [(self.admin, 'theme.approve_denied', 'author_cannot_approve'), (self.approver, 'theme.approve_denied', 'approver_role_required'),
                                  (self.approver, 'theme.approve_denied', 'author_cannot_approve'), (self.admin, 'theme.publish_denied', 'author_cannot_approve'),
                                  (self.approver, 'theme.publish_denied', 'author_cannot_approve'), (other, 'theme.publish_denied', 'approver_role_required')])
        self.t.publish(other, i, dict(version=5, activeVersion=before[1]), approver=True)
        r = self.rev(i); self.assertEqual((r['status'], r['approved_by'], r['published_by']), ('published', other, other))
        # veritabani da dort gozu korur (uygulama atlansa bile)
        j = self.t.create(self.admin, dict(area='color', scope=scope, name='DB kontrol'))['id']; self.t.validate(self.admin, j, dict(version=1))
        with self.owner() as c:
            with self.assertRaises(psycopg.errors.CheckViolation):
                c.execute("UPDATE aidexa_people.theme_revision SET status='approved',approved_by=%s,approved_at=clock_timestamp() WHERE id=%s", (self.admin, j))
            c.rollback()
        self.t.rollback(other, 'color', scope, dict(activeVersion=self.av('color', scope), to='factory'), approver=True)

    def test_low_contrast_and_invalid_values_never_publish(self):
        with self.assertRaises(Invalid): self.t.create(self.admin, dict(area='color', scope='v10', name='x', overrides={'text': 'url(https://example.org)'}))
        with self.assertRaises(Invalid): self.t.create(self.admin, dict(area='color', scope='v10', name='x', overrides={'sidebar-width': '#ffffff'}))
        with self.assertRaises(Invalid): self.t.create(self.admin, dict(area='color', scope='login', name='x'))
        with self.assertRaises(Invalid): self.t.create(self.admin, dict(area='menu', scope='web', name='x', overrides={'collapsed_desktop': 300}))
        before = (self.active('color', 'people-table'), self.av('color', 'people-table'))
        i = self.t.create(self.admin, dict(area='color', scope='people-table', name='Okunmaz', overrides={'table-header-color': '#ffffff'}))['id']
        v = self.t.validate(self.admin, i, dict(version=1)); self.assertEqual(v['status'], 'draft'); self.assertEqual(v['report']['errors'][0]['code'], 'LOW_CONTRAST')
        self.assertEqual(self.rev(i)['validation']['ok'], False)
        with self.assertRaises(Conflict): self.t.approve(self.approver, i, dict(version=2), approver=True)
        with self.assertRaises(Conflict): self.t.publish(self.approver, i, dict(version=2, activeVersion=before[1]), approver=True)
        self.assertEqual((self.active('color', 'people-table'), self.av('color', 'people-table')), before)
        self.assertEqual(self.audits(i)[-1][1], 'theme.validate_failed')
        for ov in ({'base_size_px': 11}, {'base_size_px': 19}, {'role_ratios': {'body': 0.8}}, {'role_scale': 1.1}):  # KAR-020: sinir disi kaydedilmez
            with self.assertRaises(Invalid): self.t.create(self.admin, dict(area='typography', scope='web', name='Sinir', overrides=ov))

    def test_concurrent_publish_with_same_active_version_conflicts(self):
        scope = 'people-management'; av = self.av('color', scope); ids = []
        for n in range(2):
            i = self.t.create(self.admin, dict(area='color', scope=scope, name='Es ' + str(n)))['id']
            self.t.validate(self.admin, i, dict(version=1)); self.t.approve(self.approver, i, dict(version=2), approver=True); ids.append(i)
        self.t.publish(self.approver, ids[0], dict(version=3, activeVersion=av), approver=True)
        with self.assertRaises(Conflict): self.t.publish(self.approver, ids[1], dict(version=3, activeVersion=av), approver=True)
        self.assertEqual(self.active('color', scope), ids[0]); self.assertEqual(self.rev(ids[1])['status'], 'approved')
        self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to='factory'), approver=True)

    def test_rollback_factory_reset_and_restore(self):
        scope = 'update-notice'
        a = self.published('color', scope, {'notice-title': '#1b2635'}); b = self.published('color', scope, {'notice-title': '#111111'})
        self.assertEqual(self.active('color', scope), b); self.assertEqual(self.rev(a)['status'], 'published')  # onceki yayin secilebilir kalir
        with self.assertRaises(Conflict): self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope) - 1, to=str(a)), approver=True)
        with self.assertRaises(Invalid): self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to=str(self.t.create(self.admin, dict(area='color', scope=scope, name='t'))['id'])), approver=True)
        with self.assertRaises(Missing): self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to=str(uuid4())), approver=True)
        self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to=str(a)), approver=True)
        self.assertEqual(self.active('color', scope), a); self.assertEqual(self.rev(b)['status'], 'withdrawn')
        self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to='factory'), approver=True)
        self.assertIsNone(self.active('color', scope)); self.assertEqual(self.rev(a)['status'], 'withdrawn')
        e = self.effective('u-' + uuid4().hex[:8], 'color', scope); self.assertEqual((e['source'], e['overrides']), ('factory', {}))
        with self.assertRaises(Conflict): self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to='factory'), approver=True)
        self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to=str(a)), approver=True)  # geri yukleme: yeni denetimli yayin olayi
        self.assertEqual((self.active('color', scope), self.rev(a)['status']), (a, 'published'))
        self.assertIn('theme.factory_reset', [x[1] for x in self.audits(a)]); self.assertEqual([x[1] for x in self.audits(a)].count('theme.rollback'), 2)
        self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to='factory'), approver=True)

    def test_personal_choice_priority_and_fallback(self):
        scope = 'portal-violet'; u1 = 'u1-' + uuid4().hex[:8]; u2 = 'u2-' + uuid4().hex[:8]
        dark = lambda h: {'text': h, 'text-muted': '#333333', 'sidebar-bg': h, 'sidebar-gradient-end': h, 'accent': h, 'accent-secondary': h}
        org = self.published('color', scope, dark('#000000'), 'Secilebilir')   # yayinda kalir, aktif degil
        alt = self.published('color', scope, dark('#111111'), 'Kurum varsayilani')  # aktif kurum varsayilani
        draft = self.t.create(self.admin, dict(area='color', scope=scope, name='Taslak'))['id']
        other_scope = self.published('color', 'portal-night', {'text': '#000000', 'page-bg': '#ffffff', 'surface': '#ffffff', 'text-muted': '#333333', 'sidebar-bg': '#000000', 'sidebar-gradient-end': '#000000', 'accent': '#000000', 'accent-secondary': '#000000', 'accent-text': '#000000'})
        for bad in (draft, other_scope, uuid4()):
            with self.assertRaises(Invalid): self.t.choose(u1, dict(area='color', scope=scope, revisionId=str(bad)))
        with self.assertRaises(Invalid): self.t.choose(u1, dict(area='typography', scope='web', revisionId=None))
        # alt aktif (kurum), org yayinda: u1 org'u kisisel secer
        self.assertEqual(self.active('color', scope), alt)
        self.assertIn(org, [o['id'] for o in self.t.me(u1)['options']])
        self.t.choose(u1, dict(area='color', scope=scope, revisionId=str(org)))
        self.assertEqual((self.effective(u1, 'color', scope)['source'], self.effective(u1, 'color', scope)['revisionId']), ('personal', org))
        self.assertEqual((self.effective(u2, 'color', scope)['source'], self.effective(u2, 'color', scope)['revisionId']), ('org', alt))  # baska kullanici etkilenmez
        self.assertEqual(self.effective(u1, 'color', scope)['personalChoice'], org)
        # secilen surum yayindan kaldirilinca otomatik kurum varsayilanina duser (secim kaydi silinmez)
        self.t.withdraw(self.approver, org, dict(version=self.rev(org)['version']), approver=True)
        e = self.effective(u1, 'color', scope); self.assertEqual((e['source'], e['revisionId'], e['personalChoice']), ('org', alt, org))
        with self.assertRaises(Conflict): self.t.withdraw(self.approver, alt, dict(version=self.rev(alt)['version']), approver=True)  # aktif surum: geri alma gerekir
        self.t.choose(u1, dict(area='color', scope=scope, revisionId=None))
        self.assertIsNone(self.effective(u1, 'color', scope)['personalChoice'])
        with self.owner() as c:
            rows = c.execute("SELECT action,old_value,new_value FROM aidexa_people.theme_audit WHERE actor=%s ORDER BY id", (u1,)).fetchall()
        self.assertEqual([r[0] for r in rows], ['theme.personal.select', 'theme.personal.clear'])
        self.assertEqual(rows[0][2], {'revision': str(org)}); self.assertEqual(rows[1][1], {'revision': str(org)})
        self.t.rollback(self.approver, 'color', scope, dict(activeVersion=self.av('color', scope), to='factory'), approver=True)
        self.t.rollback(self.approver, 'color', 'portal-night', dict(activeVersion=self.av('color', 'portal-night'), to='factory'), approver=True)
        e = self.effective(u2, 'color', scope); self.assertEqual(e['source'], 'factory')

    def test_typography_and_menu_follow_same_model(self):
        t = self.published('typography', 'web', {'base_size_px': 14, 'line_height': 1.5})
        m = self.published('menu', 'web', {'collapsed_desktop': 64, 'compact_max_760': 72})
        u = 'u-' + uuid4().hex[:8]
        self.assertEqual(self.effective(u, 'typography', 'web')['revisionId'], t); self.assertEqual(self.effective(u, 'menu', 'web')['overrides'], {'collapsed_desktop': 64, 'compact_max_760': 72})
        self.assertEqual(len(self.t.me(u)['effective']), 11)
        for area in ('typography', 'menu'): self.t.rollback(self.approver, area, 'web', dict(activeVersion=self.av(area, 'web'), to='factory'), approver=True)
        self.assertEqual(self.effective(u, 'typography', 'web')['source'], 'factory')


if __name__ == '__main__': unittest.main()
