"""EXA-109: Görevler sayfası (gerçek ekran dosyaları, taklit sunucu yanıtları)."""
import json, sys
from pathlib import Path
from urllib.parse import urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
S = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
P = '/panel/people-v1'; O = 'https://portal.test'; sent = []; errors = []
def t(i, **kw): return dict(dict(id=i, title='Görev ' + i, description='', due=None, daysLeft=None, priority='normal', status='new', note='', version=1, created='2026-12-24T10:00:00Z', own=True, person='Deneme Kişi'), **kw)
db = {'mine': [t('a', own=False, due='2026-12-20', daysLeft=-5, priority='urgent', description='bir\niki <b>x</b>'), t('b', status='done')], 'given': [t('c', own=False)]}


def handle(r):
    u = urlsplit(r.request.url); m = r.request.method; p = u.path
    def js(d, s=200): return r.fulfill(status=s, content_type='application/json', body=json.dumps(d))
    if p == '/benim-sayfam': return r.fulfill(status=200, content_type='text/html; charset=utf-8', body=(S / 'self-tasks.html').read_text())
    f = S / Path(p).name
    if '/self-assets/' in p and f.is_file(): return r.fulfill(status=200, content_type='text/css' if f.suffix == '.css' else 'text/javascript', body=f.read_text())
    if p == P + '/context': return js({'csrf': 'c' * 32})
    if p == P + '/me/task-people': return js({'items': [{'key': 'k' * 64, 'name': 'Ayşe Örnek', 'unit': 'Arşiv'}]})
    if p == P + '/me/tasks': return js(db)
    if p.startswith(P + '/me/tasks/'):
        d = r.request.post_data_json; sent.append((m, d)); i = p.rsplit('/', 1)[1]
        if m == 'PUT': (db['given'] if d['to'] else db['mine']).append(t(i, title=d['title'], own=not d['to'], priority=d['priority']))
        else:
            x = next(x for k in db.values() for x in k if x['id'] == i); x['version'] += 1
            if d['action'] == 'cancel': db['mine'] = [y for y in db['mine'] if y is not x]; db['given'] = [y for y in db['given'] if y is not x]
            else: x['status'] = {'start': 'doing', 'finish': 'review' if x['title'] == 'Onaylı iş' else 'done', 'reopen': 'doing'}[d['action']]; x['note'] = d['note'] or ''; return js({'id': i, 'status': x['status'], 'version': x['version']})
        return js({'id': i})
    return r.fulfill(status=404, body='')


with sync_playwright() as w:
    b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); p = b.new_page(viewport={'width': 1280, 'height': 900})
    p.on('pageerror', lambda e: errors.append(str(e))); p.route('**/*', handle)
    p.goto(O + '/benim-sayfam?ekran=gorevler&yeni=1'); p.locator('#mine article').first.wait_for()
    assert p.locator('#mine article').count() == 1 and '5 gün gecikti' in p.inner_text('#mine') and '<b>x</b>' in p.inner_text('#mine')
    assert '1 açık göreviniz var, 1 tanesi gecikti.' == p.inner_text('#notice')
    assert p.evaluate('document.activeElement.id') == 'title'
    p.get_by_role('button', name='Başla: Görev a').click(); p.get_by_text('Göreve başlandı.').wait_for()
    p.get_by_role('button', name='Tamamla: Görev a').click(); p.locator('dialog input').fill('Bitti'); p.locator('dialog').get_by_role('button', name='Tamamla').click(); p.get_by_text('Görev tamamlandı.').wait_for()
    assert sent[-1][1] == {'version': 2, 'action': 'finish', 'note': 'Bitti'} and 'Bu listede görev yok.' in p.inner_text('#mine')
    p.select_option('#filter', 'done', force=True); assert p.locator('#mine article').count() == 2 and 'Not: Bitti' in p.inner_text('#mine')
    p.get_by_role('button', name='Yeniden aç: Görev b').click(); p.get_by_text('Görev yeniden açıldı.').wait_for()
    p.select_option('#to', 'k' * 64, force=True); p.fill('#title', 'Yeni iş'); p.click('#send'); p.get_by_text('Görev eklendi.').wait_for()
    assert sent[-1] == ('PUT', {'to': 'k' * 64, 'title': 'Yeni iş', 'description': '', 'due': None, 'priority': 'normal'}) and p.input_value('#title') == ''
    assert p.locator('#given article').count() == 2 and p.locator('#given').get_by_role('button', name='Tamamla').count() == 0
    p.get_by_role('button', name='Listeden çıkar: Yeni iş').click(); p.locator('dialog').get_by_role('button', name='Listeden çıkar').click(); p.get_by_text('Görev listeden çıkarıldı.').wait_for()
    assert p.locator('#given article').count() == 1
    # Yeni Görevler'den kalan durum ve öncelikler adıyla görünür, görev ilerletilebilir
    db['mine'] += [t('e', title='Takılan iş', status='blocked', priority='critical'), t('f', title='Onaylı iş', status='review', priority='low', own=False)]; p.select_option('#filter', 'open', force=True); p.click('#refresh'); k = lambda ad: p.locator('#mine article', has_text=ad); k('Takılan iş').wait_for()
    assert 'Takılı' in k('Takılan iş').inner_text() and 'Kritik' in k('Takılan iş').inner_text() and 'Onay bekliyor' in k('Onaylı iş').inner_text() and 'Düşük' in k('Onaylı iş').inner_text() and 'undefined' not in p.inner_text('main')
    p.get_by_role('button', name='Devam et: Takılan iş').click(); p.get_by_text('Göreve başlandı.').wait_for(); assert 'Devam ediyor' in k('Takılan iş').inner_text()
    p.get_by_role('button', name='Tamamla: Onaylı iş').click(); p.locator('dialog').get_by_role('button', name='Tamamla').click(); p.get_by_text('Görev onaya gönderildi.').wait_for()
    p.set_viewport_size({'width': 390, 'height': 800}); assert p.evaluate('document.documentElement.scrollWidth') <= 390
    p.set_viewport_size({'width': 1280, 'height': 900})
    if sys.argv[-1].endswith('.png'): p.screenshot(path=sys.argv[-1], full_page=True)
    assert not errors, errors; b.close(); print('PASS: Görevler sayfası')
