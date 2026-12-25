"""EXA-121 · Benim Sayfam Yönetimi'nin Benim Sayfam'daki etkisi. Sentetik fetch; prefs sunucunun gerçek apply_cards işleviyle hazırlanır.

Kapatılan bileşen görünmez, zorunlu bileşen kişi gizlemiş olsa da görünür; ikisi de kişisel ayarlarda sorulmaz ve kişinin kayıtlı tercihi ezilmez.
"""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / 'tests')]
from aidexa_people.hr_definitions import apply_cards  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

static = root / 'aidexa_people/static'


def main():
    html = (static / 'live-home.html').read_text()
    js = (static / 'live-home.js').read_text().replace("import {startPeopleSync} from './live-sync.js';", (static / 'live-sync.js').read_text().replace('export function', 'function'))
    kart = {'hidden': ['aidPrices', 'clock', 'events', 'weather'], 'locked': ['holidays']}
    kayitli = {'holidays': False, 'badge': False}
    veri = {'status': 'linked', 'profile': {'type': 'staff', 'first': 'Sentetik', 'last': 'Test', 'title': 'Görev', 'unit': 'Birim', 'start': '2020-12-10'}, 'revision': 1, 'orgRevision': 0, 'family': [],
            'leave': None, 'tenure': None, 'celebrations': [], 'city': {'selected': 'İstanbul', 'cities': [{'name': 'İstanbul'}], 'images': [], 'interval': 7, 'weather': {'temperature': 12, 'label': 'Açık', 'stale': False}}}
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for cards in ({'hidden': [], 'locked': []}, kart):
            p = b.new_page(viewport={'width': 1440, 'height': 900})
            hata = []
            p.on('pageerror', lambda e: hata.append(str(e)))
            p.set_content(html)
            p.evaluate("d=>{window.testData=d;window.gonderilen=[];window.fetch=async(u,o)=>{if(o&&o.method==='PATCH')gonderilen.push(o.body);return {ok:true,json:async()=>structuredClone({...testData,csrf:'x'})}}}",
                       dict(veri, cards=cards, prefs=apply_cards(kayitli, cards)))
            p.add_script_tag(content=js)
            p.wait_for_function("document.querySelector('#greeting').textContent.includes('Sentetik')", timeout=7000)
            yonetilen = bool(cards['hidden'])
            gizli = lambda k: p.locator('[data-card=%s]' % k).last.is_hidden()  # noqa: E731
            assert (gizli('aidPrices'), gizli('events'), gizli('holidays'), gizli('badge'), gizli('city')) == (yonetilen, yonetilen, not yonetilen, True, False), cards
            assert p.locator('#localClock').is_visible() is not yonetilen and ('Meteoroloji kapalı' in p.inner_text('#weatherText')) is yonetilen
            # Kişisel ayarlar: yönetilen bileşen sorulmaz ve kayda gitmez.
            p.locator('[data-open=settings]').first.evaluate('e=>e.click()')
            p.wait_for_selector('form[data-help-form=home-settings]')
            adlar = p.eval_on_selector_all('form[data-help-form=home-settings] input[type=checkbox]', 'l=>l.map(x=>x.name)')
            assert all((k in adlar) is not yonetilen for k in ('aidPrices', 'events', 'holidays')) and 'badge' in adlar and 'tenure' in adlar, adlar
            p.locator('form[data-help-form=home-settings] button[type=submit]').click()
            p.wait_for_function('gonderilen.length===1')
            s = json.loads(p.evaluate('gonderilen[0]'))['settings']
            assert ('holidays' in s) is not yonetilen and s['badge'] is False, s
            assert not hata, hata
            p.close()
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
