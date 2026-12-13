"""A-32 ortak aranabilir secim bileseni: 8'den fazla secenekte otomatik, Turkce/buyuk-kucuk harf duyarsiz suzme + vurgu, klavye, Esc, grup basliklari,
coklu secim (cip), eklenebilir liste, ARIA. Yerel <select> degeri/change olaylari korunur."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
CITIES=['Ankara','Adana','İstanbul','Işık Köyü','Izmir','Şanlıurfa','Çanakkale','Ğ Kasabası','Ömerli','Üsküdar']
HTML='''<!doctype html><html lang="tr"><body><form id="f">
<label>Şehir <select name="city" required><option value="">Şehir seçilmedi</option>%s</select></label>
<label>Küçük liste <select name="small"><option value="a">A</option><option value="b">B</option></select></label>
<label>Unvan <select name="titles" multiple data-searchable="1"><optgroup label="Yönetici" data-group-id="g1"><option value="t1">Müdür</option><option value="t2">Müdür Yardımcısı</option></optgroup><optgroup label="Saha" data-group-id="g2"><option value="t3">Saha Görevlisi</option><option value="t4">Şoför</option></optgroup></select></label>
</form></body></html>'''%''.join('<option value="%s">%s</option>'%(c.lower(),c) for c in CITIES)
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=b.new_page(viewport={'width':1200,'height':800});errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_content(HTML);p.add_style_tag(content=(s/'ui-kit.css').read_text());p.add_script_tag(content=(s/'searchable-select.js').read_text())
        p.evaluate("()=>{window.changes=[];document.querySelector('[name=city]').addEventListener('change',e=>changes.push(e.target.value))}")
        # yalniz >8 secenek (veya data-searchable) gelistirilir
        assert p.locator('.ss').count()==2 and p.locator('select[name=small]').evaluate("e=>!e.closest('.ss')")
        city=p.locator('.ss').first;trig=city.locator('button.ss-trigger');assert trig.get_attribute('aria-label')=='Şehir' and trig.get_attribute('aria-expanded')=='false'
        assert p.locator('select[name=city]').get_attribute('aria-hidden')=='true'
        trig.click();pop=city.locator('.ss-pop');assert pop.is_visible() and trig.get_attribute('aria-expanded')=='true'
        search=pop.locator('input.ss-search');assert p.evaluate("document.activeElement.classList.contains('ss-search')")
        assert search.get_attribute('role')=='combobox' and pop.locator('ul').get_attribute('role')=='listbox' and pop.locator('li[role=option]').count()==11
        # Turkce + buyuk/kucuk harf duyarsiz alt dize
        search.fill('ist');assert pop.locator('li[role=option]').all_inner_texts()==['İstanbul'] and pop.locator('mark').inner_text()=='İst'
        search.fill('İST');assert pop.locator('li[role=option]').count()==1
        search.fill('IŞ');assert pop.locator('li[role=option]').all_inner_texts()==['Işık Köyü'],pop.locator('li[role=option]').all_inner_texts()   # I -> ı
        search.fill('i');assert 'Işık Köyü' not in pop.locator('li[role=option]').all_inner_texts() and 'İstanbul' in pop.locator('li[role=option]').all_inner_texts()
        search.fill('anak');assert pop.locator('li[role=option]').all_inner_texts()==['Çanakkale'] and pop.locator('mark').inner_text()=='anak'
        search.fill('zzz');assert pop.locator('.ss-status').inner_text()=='Sonuç bulunamadı' and pop.locator('li[role=option]').count()==0
        # klavye: ok + Enter
        search.fill('an');opts=pop.locator('li[role=option]').all_inner_texts();assert opts==['Ankara','Adana','İstanbul','Şanlıurfa','Çanakkale'],opts
        p.keyboard.press('ArrowDown');act=pop.locator('li.ss-active').inner_text();assert act==opts[1],(act,opts)
        p.keyboard.press('Enter');assert pop.is_hidden() and p.locator('select[name=city]').input_value()==opts[1].lower() and p.evaluate('changes')==[opts[1].lower()]
        assert trig.inner_text().strip()==opts[1] and p.evaluate("document.activeElement.classList.contains('ss-trigger')")
        # Esc kapatir ve secimi degistirmez; yeniden acinca arama temiz
        trig.press('ArrowDown');assert pop.is_visible();p.keyboard.press('Escape');assert pop.is_hidden() and p.locator('select[name=city]').input_value()==opts[1].lower()
        trig.click();assert search.input_value()=='' and pop.locator('li[role=option]').count()==11
        # dis tiklama kapatir
        p.mouse.click(1100,700);assert pop.is_hidden()
        # yazarak acilis + yerel select_option goruntuyu gunceller
        trig.focus();p.keyboard.type('adan');assert pop.is_visible() and search.input_value()=='adan' and pop.locator('li[role=option]').all_inner_texts()==['Adana'];p.keyboard.press('Escape')
        p.locator('select[name=city]').select_option('ankara');assert trig.inner_text().strip()=='Ankara'
        # coklu secim: cipler, Enter secer ama acik kalir, X kaldirir
        ut=p.locator('.ss').nth(1);ut_trig=ut.locator('button.ss-trigger');ut_trig.click();upop=ut.locator('.ss-pop');usearch=upop.locator('input.ss-search')
        assert upop.locator('ul').get_attribute('aria-multiselectable')=='true' and upop.locator('li.ss-group').all_inner_texts()==['Yönetici','Saha']
        usearch.fill('görev');assert upop.locator('li.ss-group').all_inner_texts()==['Saha'] and upop.locator('li[role=option]').all_inner_texts()==['Saha Görevlisi']  # bos grup basligi gizlenir
        usearch.fill('müdür');p.keyboard.press('Enter');p.keyboard.press('ArrowDown');p.keyboard.press('Enter');assert upop.is_visible()
        assert p.locator("select[name=titles]").evaluate("e=>[...e.selectedOptions].map(o=>o.value)")==['t1','t2'] and ut.locator('.ss-chip').count()==2
        assert upop.locator('li[aria-selected=true]').count()==2
        ut.locator('.ss-chip-x').first.click();assert p.locator("select[name=titles]").evaluate("e=>[...e.selectedOptions].map(o=>o.value)")==['t2'] and ut.locator('.ss-chip').count()==1
        assert ut.locator('.ss-chip-x').first.get_attribute('aria-label')=='Müdür Yardımcısı seçimini kaldır'
        p.keyboard.press('Escape')
        # eklenebilir liste: "..." listede yoksa ekle + zorunlu grup
        p.evaluate("""()=>{window.added=[];AidexaSelect.onAdd(document.querySelector('[name=titles]'),async(text,g)=>{added.push([text,g.dataset.groupId]);return {value:'t9',label:text,groupLabel:g.label}})}""")
        ut_trig.click();usearch.fill('Yeni Unvan');add=upop.locator('li.ss-add');assert add.inner_text()=='“Yeni Unvan” listede yoksa ekle'
        p.keyboard.press('ArrowDown') if upop.locator('li.ss-active.ss-add').count()==0 else None
        add.click();upop.get_by_role('button',name='Ekle',exact=True).click();assert upop.locator('.ss-err').inner_text()=='Grup seçmek zorunludur.' and p.evaluate('added.length')==0
        upop.locator('select.ss-addgroup').select_option('Saha');upop.get_by_role('button',name='Ekle',exact=True).click()
        p.wait_for_function('added.length===1');assert p.evaluate('added[0]')==['Yeni Unvan','g2']
        assert p.locator("select[name=titles] optgroup[data-group-id=g2] option[value=t9]").count()==1 and 't9' in p.locator("select[name=titles]").evaluate("e=>[...e.selectedOptions].map(o=>o.value)")
        assert ut.locator('.ss-chip').count()==2
        usearch.fill('MÜDÜR');assert upop.locator('li.ss-add').count()==0   # tam ad listede varsa ekleme satiri yok (buyuk/kucuk harf duyarsiz)
        usearch.fill('Yeni unvan');assert upop.locator('li.ss-add').count()==0
        # form gonderimi yerel deger kaynagindan
        vals=p.evaluate("()=>{const f=new FormData(document.getElementById('f'));return [f.get('city'),f.getAll('titles')]}");assert vals[0]=='ankara' and sorted(vals[1])==['t2','t9'],vals
        assert not errors,errors;b.close()
    print('PASS: aranabilir seçim: >8 otomatik, Türkçe/büyük-küçük harf duyarsız süzme + vurgu, klavye, Esc, gruplar, çoklu seçim çipleri, ekle satırı (zorunlu grup), ARIA')
main()
