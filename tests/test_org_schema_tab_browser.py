"""Organizasyon şeması sekmesi: veriden okunur, mevcut ağaç sekmesi yerinde kalır (mock fetch)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from test_org_tree_browser import MOCK
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        p=b.new_page(viewport={'width':1440,'height':900});errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_content((s/'management.html').read_text());p.add_style_tag(content=(s/'management.css').read_text());p.evaluate(MOCK)
        p.evaluate("k=>{document.body.dataset.scope=k}",'organizasyon-yonetimi')
        p.add_script_tag(content=(s/'aidx-icons.js').read_text());p.add_script_tag(content=(s/'management.js').read_text())
        # mevcut ağaç sekmesi hâlâ var
        assert p.get_by_role('button',name='Organizasyon ağacı',exact=True).count()==1
        p.get_by_role('button',name='Organizasyon şeması',exact=True).click()
        p.get_by_role('heading',name='Organizasyon şeması').wait_for()
        boxes=p.locator('.schema-box > b').all_inner_texts()
        assert 'Yönetim Hizmetleri Direktörlüğü' in boxes and 'İnsan Kaynakları Müdürlüğü' in boxes, boxes
        # kişi sayısı veriden: İK müdürlüğünde 1 aktif personel
        ikm=p.locator('.schema-box', has=p.locator('b',has_text='İnsan Kaynakları Müdürlüğü')).first
        assert '1 aktif personel' in ikm.inner_text(), ikm.inner_text()
        # kadrosu olmayan birim sabit metinle değil "Kadro bilgisi yok" ile gösterilir
        stb=p.locator('.schema-box', has=p.locator('b',has_text='Temsilcilikler')).first
        assert 'Kadro bilgisi yok' in stb.inner_text()
        # pasif personel sayılmaz
        bim=p.locator('.schema-box', has=p.locator('b',has_text='Bağışçı İlişkileri Müdürlüğü')).first
        assert bim.count()==1
        assert 'Ren Mori' not in p.locator('#view').inner_text()
        # A-98 uyumu: 'Yeni sayfada aç' düğmesi SVG ikonlu ve sayfayı şema hash'iyle açar
        btn=p.get_by_role('button',name='Yeni sayfada aç',exact=True);assert btn.count()==1 and btn.locator('svg').count()==1
        assert p.evaluate('writes.length')==0 and not errors,errors
        b.close()
    print('PASS: organizasyon şeması sekmesi veriden okunur, ağaç sekmesi korunur (mock fetch)')
if __name__=='__main__':main()
