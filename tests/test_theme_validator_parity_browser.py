"""DS-07 / EXA-64: Python sunucu dogrulayicisi ile depodaki JS dogrulayicinin (shared/design-system/theme-color-validator.mjs)
ayni vektorlerde ayni sonucu verdigini gercek tarayici (Chromium) icinde dogrular.

Karsilastirma, JS ciktisinda bulunan her alan icin yapilir. main'deki JS surumu 'warnings'/'meetsTarget' ve validateTypography
icermiyorsa o alanlar burada karsilastirilamaz; bunlar tests/test_theme_validation_unit.py'deki KAR-018 (PR #52) JS ciktisindan
uretilmis beklenen degerlerle zaten karsilastirilir. KAR-018 JS surumu birlestiginde ayni test bu alanlari da canli karsilastirir."""
import json
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aidexa_people import theme_validation as tv  # noqa: E402
from tests.test_theme_validation_unit import same  # noqa: E402

VALIDATOR = (ROOT / 'shared/design-system/theme-color-validator.mjs').read_text(encoding='utf-8')
FACTORY = (ROOT / 'shared/design-system/factory-tokens.json').read_text(encoding='utf-8')
VECTORS = json.loads((ROOT / 'tests/fixtures/design-system/theme-validator-vectors.json').read_text(encoding='utf-8'))['vectors']


def project(py, js):
    """Python sonucunu JS ciktisinda bulunan alanlara indirger (ic ice 'checks' ogeleri dahil)."""
    out = {k: py[k] for k in js if k in py}
    if 'checks' in js and isinstance(js['checks'], list) and js['checks'] and 'checks' in py:
        keys = list(js['checks'][0])
        out['checks'] = [{k: c[k] for k in keys if k in c} for c in py['checks']]
    return out


def run():
    rules, factory = tv.load_rules(), tv.load_factory()
    raw = json.dumps([{k: v[k] for k in v if k != 'expected'} for v in VECTORS])
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox'])
        try:
            page = browser.new_page()
            page.set_content('<!doctype html><html lang="tr"><body></body></html>')
            result = page.evaluate('''async ([src,factory,vectors,policy])=>{
              const url=URL.createObjectURL(new Blob([src],{type:'text/javascript'}));
              const m=await import(url);const f=JSON.parse(factory),V=JSON.parse(vectors);
              return {typography:typeof m.validateTypography==='function',
                out:V.map(v=>v.kind==='color'?m.validateCandidate(f,v.scope,v.overrides):(m.validateTypography?m.validateTypography(policy,v.overrides):null))};
            }''', [VALIDATOR, FACTORY, raw, tv.TYPOGRAPHY_POLICY])
        finally:
            browser.close()
    compared = 0
    for v, js in zip(VECTORS, result['out']):
        if js is None: continue
        py = tv.validate_candidate(factory, v['scope'], v['overrides'], rules) if v['kind'] == 'color' else tv.validate_typography(tv.TYPOGRAPHY_POLICY, v['overrides'])
        for key in ('ok', 'eligibleForPublish', 'errors'): assert key in js, (key, js)
        assert same(project(py, js), js), (v, project(py, js), js)
        compared += 1
    colors = sum(1 for v in VECTORS if v['kind'] == 'color')
    assert compared >= colors, (compared, colors)
    print(f'{compared}/{len(VECTORS)} vektor canli JS ile ayni (validateTypography JS: {"var" if result["typography"] else "yok; birim testi KAR-018 beklenenleriyle karsilastirir"})')


if __name__ == '__main__':
    run()
