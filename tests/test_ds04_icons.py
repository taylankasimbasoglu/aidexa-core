"""EXA-61 / DS-04 / KAR-014: merkezi simge sözlüğü, tek sprite ve katalog üretimi.

Ağ, sunucu, veritabanı yok; üretici geçici kopya üzerinde çalıştırılır. Kayıtlı çıktıların güncel olduğu,
V10 icon() çiziminin EXA-61 öncesiyle birebir aynı kaldığı, özgün kaynakların korunduğu ve
hatalı kaynak / yinelenen anahtar / aynı çizim / eksik eşleme / simge içi id çakışması kontrolleri doğrulanır.
"""
import hashlib
import json
import re
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / 'shared/design-system/icons'
sys.path.insert(0, str(ICONS))
import build_icons  # noqa: E402

BASELINE = json.loads((ROOT / 'tests/fixtures/ds04_v10_icon_baseline.json').read_text(encoding='utf-8'))
MANIFEST = json.loads((ICONS / 'icons.manifest.json').read_text(encoding='utf-8'))
OUT = MANIFEST['outputs']
SVG = '{http://www.w3.org/2000/svg}'
COPY = ['shared/design-system/icons/icons.manifest.json', 'shared/design-system/icons/src', 'shared/design-system/icons/dist',
        'portal/assets', 'portal/catalog.json', 'portal/portal.js', 'portal/index.html', 'portal/admin.html']
NEW_UI = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" '
          'stroke-linecap="round" stroke-linejoin="round"><path d="M4 4h16v16H4zM8 12h8"/></svg>\n')


def runtime_region(js):
    """portal.js AIDX-ICONS bölgesindeki paths/aliases nesnelerini okur."""
    obj = lambda name: dict(re.findall(r"'([^']+)':'([^']*)'", re.search(rf'const {name}=\{{(.*?)\}};\n', js).group(1)))
    return obj('paths'), obj('aliases'), re.search(r"const ICON_VERSION='([^']+)'", js).group(1)


def resolve(paths, aliases, fallback, k):
    return paths.get(k) or paths.get(aliases.get(k)) or paths[fallback]


class Workspace:
    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for rel in COPY:
            src, dst = ROOT / rel, self.root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            (shutil.copytree if src.is_dir() else shutil.copy2)(src, dst)
        return self

    def __exit__(self, *a):
        self.tmp.cleanup()

    def p(self, rel):
        return self.root / rel

    def build(self):
        return build_icons.build(self.root)

    def codes(self):
        try:
            build_icons.build(self.root)
        except build_icons.IconError as e:
            return [c for c, _ in e.problems], str(e)
        return [], ''


class GeneratedOutputs(unittest.TestCase):
    def test_committed_outputs_are_current_and_share_one_version(self):
        ver, outputs = build_icons.build(ROOT)
        for rel, content in outputs.items():
            self.assertEqual((ROOT / rel).read_text(encoding='utf-8'), content, f'{rel} güncel değil: build_icons.py çalıştırın')
        d = json.loads((ROOT / OUT['dictionary']).read_text(encoding='utf-8'))
        c = json.loads((ROOT / OUT['catalog']).read_text(encoding='utf-8'))
        sprite = ET.fromstring((ROOT / OUT['sprite']).read_text(encoding='utf-8'))
        _, _, js_ver = runtime_region((ROOT / OUT['runtime']).read_text(encoding='utf-8'))
        self.assertEqual({d['version'], c['version'], sprite.get('data-aidx-icons-version'), js_ver}, {ver})

    def test_sprite_ids_unique_and_internal_refs_resolve_inside_symbol(self):
        sprite = ET.fromstring((ROOT / OUT['sprite']).read_text(encoding='utf-8'))
        all_ids = [el.get('id') for el in sprite.iter() if el.get('id')]
        self.assertEqual(len(all_ids), len(set(all_ids)))
        symbols = list(sprite)
        self.assertTrue(all(s.tag == SVG + 'symbol' for s in symbols))
        for s in symbols:
            ids = {el.get('id') for el in s.iter() if el.get('id')}
            for el in s.iter():
                for v in el.attrib.values():
                    for ref in re.findall(r'url\(#([^)]+)\)', v):
                        self.assertIn(ref, ids, s.get('id'))
                        self.assertTrue(ref.startswith(s.get('id') + '--'), ref)
        d = json.loads((ROOT / OUT['dictionary']).read_text(encoding='utf-8'))
        sym_ids = {s.get('id') for s in symbols}
        for e in d['entries']:
            self.assertIn(e['symbol'], sym_ids, e['id'])
        self.assertEqual(d['counts'], {'ui': 73, 'ui_aliases': 29, 'art': 73, 'art_unique': 42})
        self.assertEqual(len(symbols), 73 + 42)

    def test_ui_sprite_symbols_match_runtime_markup(self):
        sprite = (ROOT / OUT['sprite']).read_text(encoding='utf-8')
        paths, _, _ = runtime_region((ROOT / OUT['runtime']).read_text(encoding='utf-8'))
        for k, markup in paths.items():
            self.assertIn(f'<symbol id="aidx-ui-{k}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" '
                          f'stroke-linecap="round" stroke-linejoin="round">{markup}</symbol>', sprite)


class V10Unchanged(unittest.TestCase):
    """İzinsiz görsel değişiklik yok: her anahtarın icon() sonucu EXA-61 öncesiyle aynı."""
    js = (ROOT / 'portal/portal.js').read_text(encoding='utf-8')

    def test_icon_component_frame_unchanged(self):
        self.assertIn('function icon(k){return `' + BASELINE['frame'] + '${paths[k]||paths[aliases[k]]||paths.file}</svg>`}', self.js)

    def test_every_baseline_and_catalog_key_resolves_to_same_markup(self):
        paths, aliases, _ = runtime_region(self.js)
        old_p, old_a = BASELINE['paths'], BASELINE['aliases']
        # EXA-61 kararı (19.12.2026): 3 yeni simge (save, org-chevron, org-toggle).
        # EXA-70 kararı (20.12.2026): katalogdaki eksik 16 anahtar için 6 yeni çizgi simge; diğerleri takma ad.
        # EXA-109 (28.12.2026): Görevler ekranı için kendi çizimimiz 5 yeni simge (pin, grip, inbox, board, task-add).
        # EXA-109 (28.12.2026): Görevler not düzenleyicisi için kendi çizimimiz 8 yeni simge (bold … clear-format).
        # Temel 43 anahtarın çizimi birebir aynı kalmalı.
        # KAR-063 (01.01.2027): 'lock-open' (Kilidi aç).
        self.assertEqual(set(paths) - set(old_p), {'save', 'gear', 'org-chevron', 'org-toggle', 'chat', 'helmet', 'id', 'measure', 'pig', 'scale', 'new-tab', 'pin', 'grip', 'inbox', 'board', 'task-add', 'stopwatch', 'palette', 'bolt', 'percent',
                                                 'bold', 'italic', 'underline', 'strike', 'list-bullet', 'list-ordered', 'highlight', 'clear-format',
                                             'lock-open', 'square'})
        self.assertEqual(set(old_p) - set(paths), set())
        for k in old_p:
            self.assertEqual(paths[k], old_p[k], k)
        # Tek fark: kendine işaret eden 'search' takma adı (etkisiz) kaldırıldı.
        # EXA-70 (20.12.2026): 16 eksik katalog anahtarı için takma adlar (aşağıda 'SIXTEEN' ile denetlenir).
        new_aliases = {'alarm': 'alert', 'bank': 'building', 'badge': 'award', 'cap': 'book', 'coins': 'wallet', 'desk': 'archive',
                       'doc': 'file', 'files': 'file', 'house': 'home', 'notify': 'bell'}
        self.assertEqual({k: v for k, v in old_a.items() if k != v} | new_aliases, aliases)
        catalog = json.loads((ROOT / 'portal/catalog.json').read_text(encoding='utf-8'))
        keys = set(old_p) | set(old_a) | {g['icon'] for g in catalog} | {a['icon'] for g in catalog for a in g['apps']} | {'yok-boyle-simge', ''}
        # EXA-70: 16 eksik anahtar bilinçli olarak değişti; diğer tüm anahtarlar birebir aynı kalmalı.
        sixteen = {'alarm', 'badge', 'bank', 'cap', 'chat', 'coins', 'desk', 'doc', 'files', 'helmet', 'house', 'id', 'measure', 'notify', 'pig', 'scale'}
        for k in sorted(keys - sixteen):
            self.assertEqual(resolve(paths, aliases, 'file', k), resolve(old_p, old_a, 'file', k), k)

    def test_sixteen_missing_keys_resolve_to_their_own_drawing(self):
        # EXA-70 (20.12.2026): 16 eksik anahtar artık takma ad veya kendi çizgi simgesiyle çözülüyor; varsayılan kayıt yok.
        c = json.loads((ROOT / OUT['catalog']).read_text(encoding='utf-8'))
        self.assertEqual(c['default_fallbacks'], [])
        paths, aliases, _ = runtime_region(self.js)
        missing = ['alarm', 'badge', 'bank', 'cap', 'chat', 'coins', 'desk', 'doc', 'files',
                   'helmet', 'house', 'id', 'measure', 'notify', 'pig', 'scale']
        for k in missing:
            # Her anahtar ya kendi çizimine ya da açıkça seçilmiş bir takma ada bağlı olmalı (belge/dosya için 'file' bilinçli).
            with self.subTest(key=k):
                self.assertTrue(k in paths or k in aliases, k)


class OriginalSourcesPreserved(unittest.TestCase):
    def test_art_svgs_match_ds01_inventory_blobs(self):
        inv = json.loads((ROOT / 'docs/design-system/source-inventory.json').read_text(encoding='utf-8'))['svg_assets']
        self.assertEqual(len(inv), 73)
        for item in inv:
            data = (ROOT / item['path']).read_bytes()
            self.assertEqual(hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest(), item['blob_sha'], item['path'])
        d = json.loads((ROOT / OUT['dictionary']).read_text(encoding='utf-8'))
        legacy = {e['legacy_url'] for e in d['entries'] if e['set'] == 'art'}
        self.assertEqual(legacy, {'/portal-v127/assets/' + Path(i['path']).name for i in inv})

    def test_admin_legacy_path_still_listed(self):
        c = json.loads((ROOT / OUT['catalog']).read_text(encoding='utf-8'))
        shield = next(e for e in c['entries'] if e['id'] == 'art/shield')
        self.assertTrue(any(u['source'].startswith('portal/admin.html') and u['context'] == 'eski yol' for u in shield['usages']))


class AutoUpdate(unittest.TestCase):
    def test_new_svg_updates_dictionary_sprite_catalog_and_runtime_in_same_version(self):
        with Workspace() as w:
            old_ver, _ = w.build()
            (w.p('shared/design-system/icons/src/ui/ds04-deneme.svg')).write_text(NEW_UI, encoding='utf-8')
            shutil.copy(w.p('portal/assets/house.svg'), w.p('portal/assets/ds04-deneme-art.svg'))
            text = w.p('portal/assets/ds04-deneme-art.svg').read_text(encoding='utf-8').replace('ry="5"', 'ry="6"', 1)
            w.p('portal/assets/ds04-deneme-art.svg').write_text(text, encoding='utf-8')
            self.assertEqual(build_icons.main(['--root', str(w.root)]), 0)
            d = json.loads(w.p(OUT['dictionary']).read_text(encoding='utf-8'))
            c = json.loads(w.p(OUT['catalog']).read_text(encoding='utf-8'))
            sprite = w.p(OUT['sprite']).read_text(encoding='utf-8')
            paths, _, js_ver = runtime_region(w.p(OUT['runtime']).read_text(encoding='utf-8'))
            new_ver = d['version']
            self.assertNotEqual(new_ver, old_ver)
            self.assertEqual({c['version'], js_ver, ET.fromstring(sprite).get('data-aidx-icons-version')}, {new_ver})
            self.assertIn('ui/ds04-deneme', {e['id'] for e in d['entries']})
            self.assertIn('art/ds04-deneme-art', {e['id'] for e in c['entries']})
            self.assertIn('id="aidx-ui-ds04-deneme"', sprite)
            self.assertIn('id="aidx-art-ds04-deneme-art"', sprite)
            self.assertIn('id="aidx-art-ds04-deneme-art--skin"', sprite)
            self.assertEqual(paths['ds04-deneme'], '<path d="M4 4h16v16H4zM8 12h8"/>')
            self.assertEqual(build_icons.main(['--root', str(w.root), '--check']), 0)


class QualityChecks(unittest.TestCase):
    def assertProblem(self, w, code, fragment):
        codes, text = w.codes()
        self.assertIn(code, codes, text)
        self.assertIn(fragment, text)
        self.assertEqual(build_icons.main(['--root', str(w.root), '--check']), 2)

    def test_malformed_source(self):
        with Workspace() as w:
            w.p('shared/design-system/icons/src/ui/bozuk.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"><path></svg>', encoding='utf-8')
            self.assertProblem(w, 'hatali-kaynak', 'bozuk.svg: XML')

    def test_wrong_frame_and_script_and_external_link(self):
        with Workspace() as w:
            w.p('shared/design-system/icons/src/ui/kalin.svg').write_text(NEW_UI.replace('1.65', '2'), encoding='utf-8')
            w.p('portal/assets/betik.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><script>alert(1)</script></svg>', encoding='utf-8')
            w.p('portal/assets/dis.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><use href="https://ornek.invalid/a.svg#x"/></svg>', encoding='utf-8')
            codes, text = w.codes()
            for frag in ('kalin.svg: kök öznitelikleri', 'betik.svg: izin verilmeyen öğe <script>', 'dis.svg: dış bağlantı'):
                self.assertIn(frag, text)

    def test_missing_viewbox_and_dangling_reference(self):
        with Workspace() as w:
            w.p('portal/assets/vb.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0h1"/></svg>', encoding='utf-8')
            w.p('portal/assets/ref.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path fill="url(#yok)" d="M0 0h1"/></svg>', encoding='utf-8')
            codes, text = w.codes()
            self.assertIn('vb.svg: viewBox', text)
            self.assertIn("ref.svg: tanımsız iç başvuru ['yok']", text)

    def test_duplicate_keys(self):
        with Workspace() as w:
            shutil.copy(w.p('shared/design-system/icons/src/ui/home.svg'), w.p('shared/design-system/icons/src/ui/hoMe.svg'))
            al = w.p('shared/design-system/icons/src/ui/aliases.json')
            al.write_text(al.read_text(encoding='utf-8').replace('{', '{\n "box": "folder",\n "home": "folder",', 1), encoding='utf-8')
            codes, text = w.codes()
            self.assertGreaterEqual(codes.count('yinelenen-anahtar'), 3, text)
            self.assertIn('"box" anahtarı birden fazla', text)
            self.assertIn('takma ad "home" bir çizim anahtarıyla aynı', text)
            self.assertIn('home.svg: "home" anahtarı "hoMe" ile çakışıyor', text)

    def test_same_drawing(self):
        with Workspace() as w:
            raw = w.p('shared/design-system/icons/src/ui/home.svg').read_text(encoding='utf-8')
            w.p('shared/design-system/icons/src/ui/ev.svg').write_text(raw.replace('"/>', '" />'), encoding='utf-8')
            shutil.copy(w.p('portal/assets/house.svg'), w.p('portal/assets/house-kopya.svg'))
            codes, text = w.codes()
            self.assertIn('ui: "home" ile "ev" aynı çizim', text)
            self.assertIn("'house-kopya'", text)
            self.assertEqual(codes.count('ayni-cizim'), 2, text)

    def test_missing_mappings(self):
        with Workspace() as w:
            cat = json.loads(w.p('portal/catalog.json').read_text(encoding='utf-8'))
            cat[0]['apps'][0]['icon'] = 'cizimi-olmayan'
            cat[0]['apps'][1]['asset'] = 'icon-olmayan.svg'
            w.p('portal/catalog.json').write_text(json.dumps(cat, ensure_ascii=False), encoding='utf-8')
            js = w.p('portal/portal.js')
            js.write_text(js.read_text(encoding='utf-8') + "\nconst t=btn('Deneme','olmayan-dugme','x')+panel('P','olmayan-panel','')+icon('olmayan-ikon');\n", encoding='utf-8')
            al = w.p('shared/design-system/icons/src/ui/aliases.json')
            al.write_text(al.read_text(encoding='utf-8').replace('{', '{\n "kirik": "yok-hedef",', 1), encoding='utf-8')
            codes, text = w.codes()
            for frag in ('"cizimi-olmayan" anahtarının', 'asset "icon-olmayan.svg"', '"olmayan-dugme" simgesi', '"olmayan-panel" simgesi',
                         '"olmayan-ikon" simgesi', '"kirik" -> "yok-hedef"'):
                self.assertIn(frag, text)

    def test_stale_default_fallback(self):
        with Workspace() as w:
            # Onaylı varsayılan listesi artık boş; bayat giriş kontrolünü, 'house' anahtarını listeye geri koyarak ve
            # takma adını kaldırarak (çizim ile takma ad çakışmasın diye) sınarız.
            w.p('shared/design-system/icons/src/ui/house.svg').write_text(NEW_UI, encoding='utf-8')
            al = w.p('shared/design-system/icons/src/ui/aliases.json')
            aliases = json.loads(al.read_text(encoding='utf-8'))
            aliases.pop('house', None)
            al.write_text(json.dumps(aliases, ensure_ascii=False), encoding='utf-8')
            mf = w.p('shared/design-system/icons/icons.manifest.json')
            manifest = json.loads(mf.read_text(encoding='utf-8'))
            manifest['default_fallbacks']['keys'] = ['house']
            mf.write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
            self.assertProblem(w, 'eksik-esleme', '"house" artık çözümleniyor')

    def test_icon_internal_id_collision(self):
        with Workspace() as w:
            w.p('portal/assets/cift-id.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><defs><linearGradient id="b"/>'
                                                      '<linearGradient id="b"/></defs><path fill="url(#b)" d="M0 0h1"/></svg>', encoding='utf-8')
            w.p('shared/design-system/icons/src/ui/kimlikli.svg').write_text(NEW_UI.replace('<path ', '<path id="x" '), encoding='utf-8')
            codes, text = w.codes()
            self.assertEqual(codes.count('id-cakismasi'), 2, text)
            self.assertIn("cift-id.svg: simge içinde yinelenen id ['b']", text)
            self.assertIn('kimlikli.svg: satır içi ui simgesinde id', text)


if __name__ == '__main__':
    unittest.main()
