"""A-73..A-82 mock HTTP sozlesmesi: Organizasyon agaci onaylanan prototip duzeninde (https://claude.ai/artifact/9gtzztapRUgTR7AAz7SwAH).
Makam satiri (Sube Baskani / Genel Mudur / Rehberlik ve Denetim), Genel Mudur altinda direktorluk sutunlari, mudurluk kartlarinda
yonetici + kadro unvanlari + unvana bagli personel, ic ice alt birim, kart ac/kapa ve Tumunu kapat/ac."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];s=root/'aidexa_people/static'
MOCK='''()=>{window.writes=[];window.fetch=async(url,opt={})=>{const path=String(url);let j={items:[]};
const U=(id,code,name,parent,raw,ord,titles=[],extra={})=>({id,code,name,parent_id:parent,active:true,version:1,unit_type_id:null,unit_type:null,manager_title:raw,manager_title_raw:raw,manager_subject:null,manager_person:null,functional_unit_id:null,functional_unit:null,sort_order:ord,titles,...extra});
const units=[U('u-yk','YK','Yönetim Kurulu',null,'Genel Başkan',10),
 U('u-rdk','RDK','Rehberlik ve Denetim Koordinatörlüğü','u-yk','Rehberlik ve Denetim Koordinatörü',30,[{id:'t-icd',name:'İç Denetçi'}]),
 U('u-gm','0034','Genel Müdürlük','u-yk','Genel Müdür',20),
 U('u-sbk','SBK','Ankara Şube Yönetim Kurulu','u-yk','Şube Başkanı',5),
 U('u-sb','0006','Ankara Şube','u-sbk','Şube Müdürü',10),
 U('u-sb1','0006-YH','Yardım Hizmetleri','u-sb','Yardım Hizmetleri Yöneticisi',10),
 U('u-sb2','0006-LD','Lojistik ve Dağıtım','u-sb','Lojistik ve Dağıtım Yöneticisi',20),
 U('u-yhd','YHD','Yönetim Hizmetleri Direktörlüğü','u-gm',null,10),
 U('u-idm','IDM','İdari İşler Müdürlüğü','u-yhd','İnsan Kaynakları ve İdari İşler Müdürü',20,[{id:'t-idy',name:'İdari İşler Yöneticisi'}]),
 U('u-ikm','IKM','İnsan Kaynakları Müdürlüğü','u-yhd','İnsan Kaynakları ve İdari İşler Müdürü',10,[{id:'t-iky',name:'İnsan Kaynakları Yöneticisi'}]),
 U('u-kgid','KGID','Kaynak Geliştirme ve İletişim Direktörlüğü','u-gm','Kaynak Geliştirme Kıdemli Uzmanı',20),
 U('u-bim','BIM','Bağışçı İlişkileri Müdürlüğü','u-kgid','Bağışçı İlişkileri Müdürü',10,[{id:'t-biu',name:'Bağışçı İlişkileri Uzmanı'}]),
 U('u-yet','YETIM','Yetim Birimi','u-bim','Yetim Birimi Yöneticisi',10,[{id:'t-yiu',name:'Yetim İlişkileri Uzmanı'}]),
 U('u-stb','STB','Temsilcilikler','u-gm',null,50),
 ...[['3407','Akdeniz'],['3425','Doğu Anadolu'],['3435','Ege'],['3441','Kocaeli']].map(([c,n],i)=>U('u-'+c,c,n+' Temsilciliği','u-stb','Temsilci',(i+1)*10))];
if(opt.method&&opt.method!=='GET'){writes.push([path,opt.method]);j={ok:true}}
else if(path.endsWith('/context'))j={csrf:'test-admin-csrf-1234'};
else if(path.endsWith('/admin/people'))j={items:[
 {subject:'kc-1',first_name:'Haruto',last_name:'Tanaka',active:true,account_type:'staff',version:1,unit_id:'u-ikm',title:'İnsan Kaynakları Yöneticisi',titles:[{id:'t-iky',name:'İnsan Kaynakları Yöneticisi'}]},
 {subject:'kc-2',first_name:'Yui',last_name:'Sato',active:true,account_type:'staff',version:1,unit_id:'u-rdk',title:'İç Denetçi',titles:[{id:'t-icd',name:'İç Denetçi'}]},
 {subject:'kc-3',first_name:'Ren',last_name:'Mori',active:false,account_type:'staff',version:1,unit_id:'u-bim',title:'Bağışçı İlişkileri Uzmanı',titles:[{id:'t-biu',name:'Bağışçı İlişkileri Uzmanı'}]}]};
else if(path.endsWith('/admin/units'))j={items:units};
return {ok:true,status:200,json:async()=>structuredClone(j)}}}'''
def main():
    with sync_playwright() as w:
        b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        p=b.new_page(viewport={'width':1440,'height':900});errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_content((s/'management.html').read_text());p.add_style_tag(content=(s/'management.css').read_text());p.evaluate(MOCK)
        p.evaluate("k=>{document.body.dataset.scope=k}",'organizasyon-yonetimi')
        p.add_script_tag(content=(s/'aidx-icons.js').read_text());p.add_script_tag(content=(s/'management.js').read_text())
        p.get_by_role('button',name='Organizasyon ağacı',exact=True).click();p.get_by_role('heading',name='Organizasyon ağacı').wait_for()
        assert 'org-wide' in p.locator('article.card').first.get_attribute('class').split()  # agac tam genislik
        # makam satiri: sort_order sirasi, Genel Mudur ortada (hub)
        row1=p.locator('ul.org-row1 > li.org-li > .org-box > b').all_inner_texts();assert row1==['Şube Başkanı','Genel Müdür','Rehberlik ve Denetim Koordinatörü'],row1
        assert p.locator('ul.org-top > li > .org-box > b').inner_text()=='Genel Başkan'
        assert p.locator('ul.org-row1 > li.org-li').nth(1).get_attribute('class').split()==['org-li','org-hub']
        # sube hatti: Sube Baskani > Sube Muduru > alt birim kartlari (yonetici unvani koyu)
        sube=p.locator('ul.org-row1 > li.org-li').first
        assert sube.locator(':scope > ul > li > .org-box > b').inner_text()=='Şube Müdürü'
        cards=sube.locator('.org-card .org-mh').all_inner_texts();assert cards==['Yardım Hizmetleri','Lojistik ve Dağıtım'],cards
        assert sube.locator('.org-chip.org-hd').first.inner_text()=='Yardım Hizmetleri Yöneticisi'
        # Rehberlik ve Denetim: kadro unvani kutu, unvani tasiyan kisi ile
        rdk=p.locator('ul.org-row1 > li.org-li').nth(2).locator(':scope > ul > li > .org-box');assert rdk.locator('b').inner_text()=='İç Denetçi' and 'Yui Sato' in rdk.inner_text()
        # ikinci satir: direktorlukler sirali, renkli, alt basliklar
        dirs=p.locator('ul.org-row2 > li.org-col > .org-box > b').all_inner_texts();assert dirs==['Yönetim Hizmetleri Direktörlüğü','Kaynak Geliştirme ve İletişim Direktörlüğü','Temsilcilikler'],dirs
        subs=p.locator('ul.org-row2 > li.org-col > .org-box > small').all_inner_texts();assert subs==['İnsan Kaynakları · İdari İşler','Kaynak Geliştirme Kıdemli Uzmanı','Başında Temsilci'],subs
        cls=[p.locator('ul.org-row2 > li.org-col > .org-box').nth(i).get_attribute('class').split()[1] for i in range(3)];assert cls==['org-p0','org-p1','org-p2'],cls
        assert p.locator('.org-legend .org-chip').all_inner_texts()==dirs
        # mudurluk karti: koyu yonetici unvani, unvana bagli kisi (unvan cipi yerine kisi), siralama
        yhd=p.locator('ul.org-row2 > li.org-col').first
        assert yhd.locator('.org-card .org-mh').all_inner_texts()==['İnsan Kaynakları Müdürlüğü','İdari İşler Müdürlüğü']
        ikm=yhd.locator('.org-card').first
        assert ikm.locator('.org-chip.org-hd').inner_text()=='İnsan Kaynakları ve İdari İşler Müdürü'
        pp=ikm.locator('.org-pp');assert pp.count()==1 and 'Haruto Tanaka' in pp.inner_text() and 'İnsan Kaynakları Yöneticisi' in pp.inner_text() and pp.locator('.org-av').inner_text()=='HT'
        assert ikm.locator('.org-chip:not(.org-hd)').count()==0
        # ic ice alt birim ve pasif personel gosterilmez (unvan cipi kalir)
        bim=p.locator('ul.org-row2 > li.org-col').nth(1).locator('.org-card').first
        assert bim.locator('.org-sub .org-subname').inner_text()=='Yetim Birimi' and 'Yetim İlişkileri Uzmanı' in bim.locator('.org-sub').inner_text()
        assert 'Ren Mori' not in bim.inner_text() and 'Bağışçı İlişkileri Uzmanı' in bim.locator('.org-chip').all_inner_texts()
        # kart ac/kapa
        h=ikm.locator('.org-mh');assert h.get_attribute('aria-expanded')=='true' and h.locator('svg').count()==1
        h.click();assert h.get_attribute('aria-expanded')=='false' and ikm.locator('.org-body').first.is_hidden()
        h.click();assert ikm.locator('.org-body').first.is_visible()
        # Tumunu kapat / ac (SVG ikonlu)
        tg=p.locator('button.org-toggle');assert tg.locator('svg').count()==1 and tg.inner_text().strip()=='Tümünü kapat'
        tg.click();assert tg.inner_text().strip()=='Tümünü aç' and p.locator('.org-mh[aria-expanded=true]').count()==0 and p.locator('.org-card > .org-body:visible').count()==0
        tg.click();assert tg.inner_text().strip()=='Tümünü kapat' and p.locator('.org-mh[aria-expanded=false]').count()==0
        assert p.evaluate('writes.length')==0 and not errors,errors
        b.close()
    print('PASS: organizasyon agaci prototip duzeni, kadro unvanlari, personel eslesmesi, ac/kapa (mock fetch)')
if __name__=='__main__':main()
