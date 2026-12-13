"""DS-01: retention/leave help text and native range checks; no real API or DB."""
import hashlib
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'aidexa_people/static'
EXPECTED = {'retention.html': '8e06b8eb80b1c0dece07f14bb5f1abe15704e37d',
            'self-leave.html': '8aaaa41e8f77ad0c7a25c4c21d02a7686951f0e5',
            'ui-kit.js': '1d802c61d057844c37bc9e29516b8baa96c0deed',
            'ui-kit.css': '08366aea8b22c2e5b106a0d59110ddde2547b508'}


def git_blob(path):
    b = path.read_bytes()
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()


def dictionary():
    fragment = os.environ.get('AIDEXA_HELP_FRAGMENT')
    if not fragment:
        return (STATIC / 'field-help-texts.js').read_text(encoding='utf-8')
    # Local restricted mode: compare transfer fingerprint, not the full dictionary blob.
    s = Path(fragment).read_text(encoding='utf-8')
    h = 2166136261
    b = s.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h = ((h ^ (b[i]+256*b[i+1]))*16777619) & 0xffffffff
    assert (len(b)//2,h)==(866,0xc1775d), 'Help fragment differs'
    return "(()=>{const H={};const T=(t,e,r)=>{const o={t};if(e)o.e=e;if(typeof r==='boolean')o.r=r;return o};\n"+s+"window.AIDEXA_FIELD_HELP=H;})();"


def run(browser):
    # Historical blob fingerprints apply only to manually transferred fragments.
    # A repository checkout must exercise the current sources, including deliberate UI Kit updates.
    if os.environ.get('AIDEXA_HELP_FRAGMENT'):
        for name, sha in EXPECTED.items():
            assert git_blob(STATIC/name)==sha, name
    for name, fields in [('retention', {'read':['31–3650','tam sayı','veri silmez'], 'unread':['31–3650','tam sayı','politikayı değiştirmez']}),
                         ('self-leave', {'start':['Geçmiş bir tarih seçilemez'], 'end':['Başlangıçtan önce olamaz','366 gündür'], 'days':['yarım günlük','tarih aralığını aşamaz','izin onayı anlamına gelmez']})]:
        p=browser.new_page(viewport={'width':1280,'height':900})
        p.route('**/*',lambda r:r.abort()); errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        html=(STATIC/(name+'.html')).read_text(encoding='utf-8')
        p.set_content(re.sub(r'<script\b[^>]*>.*?</script>|<link\b[^>]*>','',html,flags=re.S|re.I))
        p.add_style_tag(content=(STATIC/'ui-kit.css').read_text(encoding='utf-8'))
        p.add_script_tag(content=dictionary())
        p.add_script_tag(content=(STATIC/'ui-kit.js').read_text(encoding='utf-8'))
        for key, terms in fields.items():
            c=p.locator('#'+key); btn=c.locator('xpath=ancestor::label').locator('.fh-btn')
            expect(btn).to_have_count(1)
            pop=p.locator('#'+btn.get_attribute('aria-controls'))
            for term in terms: expect(pop).to_contain_text(term)
            expect(pop.locator('.fh-req')).to_have_text('Zorunlu')
            assert c.evaluate('e=>e.required')
            print('PASS help',name,key,flush=True)
        if name=='retention':
            checks=[('read','30',False),('read','31',True),('read','3650',True),('read','3651',False),('unread','31.5',False)]
        else:
            checks=[('days','0.25',False),('days','0.5',True),('days','1.25',False),('days','366',True),('days','366.5',False)]
        for key,value,valid in checks:
            c=p.locator('#'+key); c.fill(value)
            assert c.evaluate('e=>e.validity.valid')==valid,(key,value)
        assert not errors,errors
        print('PASS native boundaries',name,flush=True);p.close()


if __name__=='__main__':
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
        try:run(b)
        finally:b.close()
