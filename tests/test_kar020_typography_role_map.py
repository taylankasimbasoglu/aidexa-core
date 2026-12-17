"""KAR-020 tipografi rol eşlemesi: kaynak konumu, sayım ve oran tutarlılığı; veritabanı gerekmez."""
import json
import re
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP = json.loads((ROOT / 'docs/design-system/typography-role-map.json').read_text(encoding='utf-8'))
ROLES = {r['rol']: r for r in MAP['roles']}
USAGES = MAP['usages']
BASE = MAP['temel_px']
DECL = re.compile(r'font-size\s*:\s*$')


def px(value):
    assert value.endswith('px'), value
    return Fraction(value[:-2])


def clamp_parts(raw):
    return [p.strip() for p in raw[len('clamp('):-1].split(',')]


def css_regions(path, text):
    if path.endswith('.html'):
        return [(m.start(1), m.end(1)) for m in re.finditer(r'<style[^>]*>(.*?)</style>', text, re.S)]
    return [(0, len(text))]


def font_size_positions(path):
    """Bağımsız sayım: stil bölgelerindeki her 'font-size:' bildiriminin değer konumu (satır, sütun)."""
    text = (ROOT / path).read_text(encoding='utf-8')
    clean = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), text, flags=re.S)
    found = set()
    for a, b in css_regions(path, clean):
        for m in re.finditer(r'(?<![-\w])font-size\s*:\s*', clean[a:b]):
            off = a + m.end()
            line = text.count('\n', 0, off) + 1
            col = off - (text.rfind('\n', 0, off) + 1) + 1
            found.add((line, col))
    return found


class SourceLocationTest(unittest.TestCase):
    def test_every_usage_found_at_line_and_column(self):
        cache = {}
        for u in USAGES:
            lines = cache.setdefault(u['dosya'], (ROOT / u['dosya']).read_text(encoding='utf-8').split('\n'))
            line = lines[u['satir'] - 1]
            start = u['sutun'] - 1
            with self.subTest(no=u['no']):
                self.assertEqual(line[start:start + len(u['ham_deger'])], u['ham_deger'])
                self.assertRegex(line[:start], DECL)
                tail = line[start + len(u['ham_deger']):].lstrip()
                self.assertTrue(tail[:1] in (';', '}', '!'), tail[:10])

    def test_scope_files_fully_covered(self):
        expected = {}
        for u in USAGES:
            expected.setdefault(u['dosya'], set()).add((u['satir'], u['sutun']))
        for n in MAP['main_yeni_kullanimlar']:
            expected.setdefault(n['dosya'], set()).add((n['satir'], n['sutun']))
        for path, positions in expected.items():
            with self.subTest(path=path):
                self.assertEqual(font_size_positions(path), positions)

    def test_main_additions_are_outside_377(self):
        keys = {(u['dosya'], u['satir'], u['sutun']) for u in USAGES}
        for n in MAP['main_yeni_kullanimlar']:
            self.assertNotIn((n['dosya'], n['satir'], n['sutun']), keys)
            line = (ROOT / n['dosya']).read_text(encoding='utf-8').split('\n')[n['satir'] - 1]
            self.assertTrue(line[n['sutun'] - 1:].startswith(n['ham_deger']))


class CountTest(unittest.TestCase):
    def test_kar020_reference_counts(self):
        self.assertEqual(len(USAGES), 377)
        self.assertEqual(len({u['ham_deger'] for u in USAGES}), 84)
        kinds = Counter(u['tur'] for u in USAGES)
        self.assertEqual(kinds, Counter(px=310, clamp=49, em=15, zero=3))
        unique = {k: len({u['ham_deger'] for u in USAGES if u['tur'] == k}) for k in kinds}
        self.assertEqual(unique, {'px': 25, 'clamp': 47, 'em': 11, 'zero': 1})
        twelve = [u for u in USAGES if u['ham_deger'] == '12px']
        self.assertEqual(len(twelve), 75)
        self.assertEqual(sum(u['bag_sinifi'] == 'reference-locked' for u in twelve), 11)
        fixed = [px(u['ham_deger']) for u in USAGES if u['tur'] == 'px']
        self.assertEqual((min(fixed), max(fixed)), (8, 34))

    def test_counts_block_matches_usages(self):
        c = MAP['counts']
        self.assertEqual(c['kullanim'], len(USAGES))
        self.assertEqual(c['farkli_deger'], len({u['ham_deger'] for u in USAGES}))
        self.assertEqual(c['bag_sinifi'], dict(Counter(u['bag_sinifi'] for u in USAGES)))
        self.assertEqual(c['rol'], {r: sum(u['rol'] == r for u in USAGES) for r in ROLES})
        self.assertEqual(c['belirsiz'], sum(u['rol'] == 'belirsiz' for u in USAGES))
        self.assertEqual(c['davranis_sifir'], sum(u['tur'] == 'zero' for u in USAGES))
        self.assertEqual(sum(c['rol'].values()) + c['belirsiz'] + c['davranis_sifir'], len(USAGES))
        self.assertEqual(c['main_yeni_kullanim'], len(MAP['main_yeni_kullanimlar']))
        for r in MAP['roles']:
            self.assertEqual(r['kullanim'], c['rol'][r['rol']])

    def test_exceptions(self):
        small = [u for u in USAGES if u['tur'] == 'px' and px(u['ham_deger']) < 12]
        self.assertEqual(len(small), 126)
        self.assertEqual(sum(u['bag_sinifi'] != 'reference-locked' for u in small), 113)
        self.assertEqual(sum(u['bag_sinifi'] == 'reference-locked' for u in small), 13)
        self.assertEqual(Counter(u['ham_deger'] for u in small),
                         Counter({'8px': 4, '9px': 7, '10px': 40, '11px': 73, '11.5px': 2}))
        over = [u for u in USAGES if u['tur'] == 'px' and px(u['ham_deger']) > 32]
        self.assertEqual([u['ham_deger'] for u in over], ['34px'])
        clamp_small = [u for u in USAGES if u['tur'] == 'clamp' and px(clamp_parts(u['ham_deger'])[0]) < 12]
        ex = MAP['counts']['istisna']
        self.assertEqual(ex['12px_alti_sabit'], 126)
        self.assertEqual(ex['12px_alti_sabit_aktif'], 113)
        self.assertEqual(ex['12px_alti_sabit_referans'], 13)
        self.assertEqual(ex['clamp_min_12px_alti'], len(clamp_small))
        self.assertEqual(ex['32px_ustu_sabit'], 1)
        listed = Counter(e['istisna_turu'] for e in MAP['exceptions'])
        self.assertEqual(listed['12px_alti_sabit'], 126)
        self.assertEqual(listed['32px_ustu_sabit'], 1)
        self.assertEqual(listed['clamp_min_12px_alti'], len(clamp_small))
        for u in small:
            self.assertIn('12px_alti_sabit', u['istisna_turu'])
        for u in clamp_small:
            self.assertIn('clamp_min_12px_alti', u['istisna_turu'])


class RatioTest(unittest.TestCase):
    def test_roles_and_limits(self):
        self.assertEqual(BASE, 13)
        expected = {'govde': 13, 'kucuk': 11, 'etiket': 11, 'dugme': 13, 'tablo': 12, 'kart_basligi': 16,
                    'bolum_basligi': 18, 'sayfa_basligi': 24, 'kpi': 24, 'menu': 13}
        self.assertEqual({r: v['fabrika_px'] for r, v in ROLES.items()}, expected)
        for name, r in ROLES.items():
            ratio = Fraction(r['fabrika_px'], BASE)
            with self.subTest(rol=name):
                self.assertEqual(Fraction(r['oran_kesir']), ratio)
                self.assertAlmostEqual(r['oran'], float(ratio), places=3)
                self.assertEqual(BASE * ratio, r['fabrika_px'])
                self.assertLessEqual(r['fabrika_px'], 32)
                if r['dar_set']:
                    lo, hi = (Fraction(x) for x in r['dar_set'])
                    self.assertTrue(lo <= ratio <= hi)
        self.assertGreaterEqual(ROLES['govde']['fabrika_px'], 12)
        for name in ('kucuk', 'etiket'):
            self.assertEqual(ROLES[name]['dar_set'], ['0.80', '0.90'])
        for name in ('kart_basligi', 'bolum_basligi', 'sayfa_basligi'):
            self.assertEqual(ROLES[name]['dar_set'], ['1.2', '2.0'])

    def test_no_visible_change_at_base_13(self):
        for u in USAGES:
            with self.subTest(no=u['no']):
                if u['rol'] in (None, 'belirsiz'):
                    self.assertIsNone(u['sapma_orani'])
                    continue
                role_px = BASE * Fraction(ROLES[u['rol']]['fabrika_px'], BASE)
                if u['tur'] == 'px':
                    s = Fraction(u['sapma_kesir'])
                    self.assertEqual(role_px * s, px(u['ham_deger']))
                    self.assertAlmostEqual(u['sapma_orani'], float(s), places=6)
                elif u['tur'] == 'clamp':
                    lo, vw, hi = clamp_parts(u['ham_deger'])
                    sc = u['sapma_clamp']
                    self.assertEqual(role_px * Fraction(sc['min_kesir']), px(lo))
                    self.assertEqual(role_px * Fraction(sc['max_kesir']), px(hi))
                    self.assertEqual(sc['tercih'], vw)
                else:
                    self.assertEqual(u['tur'], 'em')
                    self.assertEqual(u['goreli_carpan'], u['ham_deger'])

    def test_mapping_status(self):
        for u in USAGES:
            with self.subTest(no=u['no']):
                if u['tur'] == 'zero':
                    self.assertIsNone(u['rol'])
                    self.assertEqual(u['durum'], 'davranis_korunur')
                elif u['rol'] == 'belirsiz':
                    self.assertEqual(u['durum'], 'belirsiz')
                    self.assertEqual(len(set(u['aday_roller'])), 2)
                    self.assertTrue(set(u['aday_roller']) <= set(ROLES))
                    self.assertTrue(u['gerekce'].strip())
                else:
                    self.assertIn(u['rol'], ROLES)
                    self.assertEqual(u['durum'], 'eslendi')
                    self.assertEqual([h for h in u['ipucu_rolleri'] if h != 'simge'], [u['rol']])


if __name__ == '__main__':
    unittest.main()
