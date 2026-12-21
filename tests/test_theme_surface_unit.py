"""DS-07 / EXA-64 'Degrade ve golge' (EXA-94 1/7, KAR-002): tipli gradyan ve golge dogrulamasi.
Veritabani ve Flask gerekmez. Kabul: yalniz tanimli bicim ve sinirlar; metin-gradyan kontrasti 4,5:1 (hedef 7:1);
golge icin kontrast yok ama olcu siniri var; CSS yalniz dogrulanmis degerden uretilir; test gevsetme yok."""
import pathlib
import unittest

from aidexa_people import theme_validation as tv

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = tv.load_rules()
F = tv.load_factory()
S = tv.load_surface_rules(rules=R)


def grad(stops=None, angle=145):
    stops = stops if stops is not None else [{'color': '#ffffff', 'position': 0}, {'color': '#e7f2ff', 'position': 100}]
    return {'kind': 'linear', 'angle': angle, 'stops': stops}


def layer(**kw):
    base = {'x': 0, 'y': 7, 'blur': 13, 'spread': 0, 'color': '#183f74', 'opacity': 25}
    base.update(kw)
    return base


class SurfaceRules(unittest.TestCase):
    def test_contract_file_matches_single_source_colors(self):
        self.assertEqual(sorted(S['fields']), ['people-management', 'portal-blue', 'portal-fluent-gray', 'portal-night', 'portal-violet', 'v10'])
        for scope, keys in S['fields'].items():
            for key in keys: self.assertNotIn(key, R[scope]['editable'], (scope, key))

    def test_broken_contract_fails_closed(self):
        import json, tempfile
        bad = json.loads((ROOT / 'shared/design-system/surface-rules.json').read_text(encoding='utf-8'))
        bad['fields']['v10']['page-bg'] = {'type': 'shadow'}  # renk tek kaynagindaki alanla cakisiyor
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as fh:
            json.dump(bad, fh)
        with self.assertRaises(tv.ThemeRulesUnavailable): tv.load_surface_rules(path=fh.name, rules=R)


class GradientValidation(unittest.TestCase):
    def test_valid_gradient_passes_and_renders_css(self):
        r = tv.validate_candidate(F, 'portal-blue', {'card-bg': grad()}, R, surface=S)
        self.assertTrue(r['ok'], r['errors'])
        self.assertEqual(r['typed']['card-bg']['css'], 'linear-gradient(145deg,#ffffff 0%,#e7f2ff 100%)')
        self.assertFalse(r['eligibleForPublish'])

    def test_low_text_contrast_on_a_stop_blocks_publish(self):
        r = tv.validate_candidate(F, 'portal-blue', {'card-bg': grad([{'color': '#7fa6d6', 'position': 0}, {'color': '#ffffff', 'position': 100}], 0)}, R, surface=S)
        self.assertFalse(r['ok'])
        self.assertIn({'code': 'LOW_CONTRAST', 'key': 'card-bg', 'foreground': 'text-muted', 'background': '#7fa6d6'}, r['errors'])

    def test_bad_shapes_are_rejected_with_code(self):
        bad = [
            {'kind': 'radial', 'angle': 0, 'stops': grad()['stops']},
            grad(angle=361), grad(angle=True),
            grad([{'color': '#ffffff', 'position': 0}]),
            grad([{'color': '#ffffff', 'position': 0}, {'color': '#000000', 'position': 50}, {'color': '#111111', 'position': 40}, {'color': '#222222', 'position': 100}]),
            grad([{'color': '#ffffff', 'position': 10}, {'color': '#000000', 'position': 100}]),
            grad([{'color': '#fff', 'position': 0}, {'color': '#000000', 'position': 100}]),
            grad([{'color': '#ffffff', 'position': 0, 'extra': 1}, {'color': '#000000', 'position': 100}]),
            {'kind': 'linear', 'angle': 0, 'stops': grad()['stops'], 'css': 'url(x)'},
            'linear-gradient(red,blue)',
        ]
        for v in bad:
            r = tv.validate_candidate(F, 'portal-blue', {'card-bg': v}, R, surface=S)
            self.assertFalse(r['ok'], v)
            self.assertEqual(r['errors'][0]['code'], 'INVALID_GRADIENT', v)


class ShadowValidation(unittest.TestCase):
    def test_valid_shadow_renders_rgba_layers(self):
        sh = {'layers': [layer(), layer(y=1, blur=2, opacity=20)]}
        r = tv.validate_candidate(F, 'portal-blue', {'panel-shadow': sh}, R, surface=S)
        self.assertTrue(r['ok'], r['errors'])
        self.assertEqual(r['typed']['panel-shadow']['css'], '0px 7px 13px 0px rgba(24,63,116,0.25),0px 1px 2px 0px rgba(24,63,116,0.2)')
        self.assertEqual(r['typedChecks'], [])  # golge metin kontrasti degil, olcu sinirina tabi

    def test_shadow_limits_and_shape(self):
        bad = [{'layers': []}, {'layers': [layer()] * 4}, {'layers': [layer(x=41)]}, {'layers': [layer(blur=81)]},
               {'layers': [layer(spread=-21)]}, {'layers': [layer(opacity=101)]}, {'layers': [layer(color='#abc')]},
               {'layers': [layer(extra=1)]}, {'layers': [layer(y=1.5)]}, '0 0 0 red']
        for v in bad:
            r = tv.validate_candidate(F, 'portal-blue', {'panel-shadow': v}, R, surface=S)
            self.assertFalse(r['ok'], v)
            self.assertEqual(r['errors'][0]['code'], 'INVALID_SHADOW', v)

    def test_card_shadow_only_on_people_management(self):
        r = tv.validate_candidate(F, 'people-management', {'card-shadow': {'layers': [layer(opacity=8)]}}, R, surface=S)
        self.assertTrue(r['ok'], r['errors'])


class ScopeBoundary(unittest.TestCase):
    def test_typed_key_outside_its_scope_is_not_editable(self):
        r = tv.validate_candidate(F, 'v10', {'card-bg': grad()}, R, surface=S)
        self.assertEqual(r['errors'][0]['code'], 'TOKEN_NOT_EDITABLE')

    def test_plain_color_override_still_works(self):
        r = tv.validate_candidate(F, 'portal-blue', {'text': '#102038'}, R, surface=S)
        self.assertTrue(r['ok'], r['errors'])
        self.assertNotIn('typed', r)


if __name__ == '__main__':
    unittest.main()


class StoredShape(unittest.TestCase):
    """Kaydetmeden once normallestirme: tipli deger korunur, bozuk tipli deger kaydedilmez (tip hatasi asla kaydedilmez)."""
    def test_clean_overrides_keeps_typed_value_and_rejects_bad_one(self):
        from aidexa_people.theme import Theme
        t = Theme(object())
        g = grad()
        out = t.clean_overrides('color', 'portal-blue', {'card-bg': g, 'text': '#102038'})
        self.assertEqual(out, {'card-bg': g, 'text': '#102038'})
        with self.assertRaises(Exception):
            t.clean_overrides('color', 'portal-blue', {'card-bg': grad(angle=999)})

class CatalogSurface(unittest.TestCase):
    """DS-07 kataloğu: istemci tipli alanları ve sınırları yalnız bu bicimde görür (kural sunucuda kalır)."""
    def test_catalog_exposes_typed_fields_and_limits(self):
        from aidexa_people.theme import Theme
        c = Theme(object()).catalog()
        self.assertEqual(c['surface']['portal-blue'], {'card-bg': {'type': 'gradient', 'text_on': ['text', 'text-muted']}, 'panel-shadow': {'type': 'shadow'}})
        self.assertEqual(c['surface']['v10'], {'panel-shadow': {'type': 'shadow'}})
        self.assertEqual(c['surfaceLimits']['gradient']['stops'], [2, 4])
        self.assertEqual(c['surfaceLimits']['shadow']['layers'], [1, 3])
        for scope, keys in c['surface'].items():
            for key in keys: self.assertNotIn(key, c['editable']['color'][scope])


if __name__ == "__main__":
    unittest.main()
