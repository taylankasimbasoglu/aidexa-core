"""Keep approved markup/styles; entirely remove demo script/iframe, not a production installer."""
from pathlib import Path
import re
from bs4 import BeautifulSoup
root=Path(__file__).resolve().parent
s=BeautifulSoup((root/'AIDEXA-V10-Logo-Birlesik-Prototip.html').read_text(),'html.parser')
old='\n'.join(x.get_text() for x in s.find_all('script'))
# Reuse only trusted static icon definitions and medal artwork, never demo state.
parts=[re.search(r'const paths=\{.*?\};',old,re.S).group(),*re.findall(r'Object\.assign\(paths,\{.*?\}\);',old,re.S)]
parts.append("Object.assign(paths,{menuFold:'<path d=\"M3 6h18M3 18h18M12 12h9M8 9l-3 3 3 3\"/>',menuUnfold:'<path d=\"M3 6h18M3 18h18M12 12h9M4 9l3 3-3 3\"/>'});")
medal=re.search(r'function medal\(.*?(?=function badgeGallery)',old,re.S).group()
colors=re.search(r'(?:const |let |,)medalColors=\{.*?\}',old,re.S).group(); colors='const '+colors[colors.index('medalColors='):]+';'
for x in s.find_all('script'): x.decompose()
s.select_one('#work').decompose()
for x in s.select('[data-open=admin]'): x.decompose()
s.select_one('#saveHint').string='Merkezi personel sistemi'
# A-15: 'Calisma Alanina Gecis Yapiniz' dugmesi ve alt yazisi kaldirilir; gecis sol menudeki Calisma Sayfam ile.
s.select_one('.intro-action').decompose()
for x in s.select('[data-icon]'):
    # Icons are populated by the static extracted definitions.
    x.clear()
notice=s.new_tag('p',id='liveStatus',attrs={'role':'status','class':'hint'});notice.string='Personel servisine bağlanılıyor…';s.select_one('#welcome').insert(0,notice)
s.select_one('#layout')['hidden']=''
for x in s.select('[data-card]'): x['hidden']=''
style=s.new_tag('style');style.string='#photo{background-image:none;background-color:#53677c} #dots button.dot{border:0;width:9px;height:9px;border-radius:50%;background:#c7d1db;padding:0;cursor:pointer} #dots button.dot.active{background:#466c9d} [hidden]{display:none!important}.livePending{color:#64748b;font-size:13px;padding:12px}.liveForm{display:grid;gap:12px}.liveForm label{display:grid;gap:5px}.liveForm input,.liveForm select{padding:8px;border:1px solid #ccd5df;border-radius:6px}.liveForm button{margin-top:6px}';s.head.append(style)
# A-12: profil menusu ve oturum kapatma onay penceresi (portal onay penceresiyle ayni davranis).
style2=s.new_tag('style');style2.string=('.profileMenu{position:fixed;z-index:30;min-width:190px;display:grid;gap:2px;padding:6px;background:#fff;border:1px solid #d8dde3;border-radius:10px;box-shadow:0 10px 30px #1a263733}'
 '.profileMenu button{text-align:left;padding:9px 12px;border:0;border-radius:7px;background:transparent;color:#34475d;font-size:13px;font-weight:650;cursor:pointer}'
 '.profileMenu button:hover,.profileMenu button:focus-visible{background:#eaf0f5}'
 '.logoutDialog{position:fixed;inset:0;margin:auto;width:min(420px,92vw);height:fit-content;max-height:92vh;border:1px solid #d6dde5;border-radius:16px;padding:26px;background:#fbfcfd;color:#34475d;box-shadow:0 20px 80px #1a263755}'
 '.logoutDialog::backdrop{background:#1c2839a8}.logoutDialog h2{font-size:21px;margin-bottom:10px}.logoutDialog p{margin-bottom:18px}'
 '.dialog-actions{display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-end}')
s.head.append(style2)
# A-16: sol menu daraltma dugmesi menunun ustune, ilk baslik ("CALISMA ALANIM") ile ayni satira, saga hizali tasinir.
cap=s.select_one('.navCaption');tog=s.select_one('#sideToggle')
navhead=s.new_tag('div',attrs={'class':'navHead'});cap.insert_before(navhead);navhead.append(cap.extract());navhead.append(tog.extract())
tog['data-icon']='menuFold'
style3=s.new_tag('style');style3.string=('.navHead{display:flex;align-items:center;justify-content:space-between;gap:6px;margin:0 0 8px;min-height:30px}'
 '.navHead .navCaption{margin:0;white-space:nowrap}'
 '.layout .mainNav #sideToggle{position:static;transform:none;width:30px;min-width:30px;height:30px;min-height:30px;flex:none;padding:0;border:0;background:transparent;box-shadow:none;border-radius:8px;z-index:auto;color:#53667c}'
 '.layout .mainNav #sideToggle:hover{background:#e7ebf0;border:0}.layout .mainNav #sideToggle svg{width:20px;height:20px}'
 '.navCollapsed .navHead{justify-content:center}'
 '.mainNav,.navItem,.layout{transition:none!important}')
s.head.append(style3)
# A-20: V8 menusunde Ayarlar ogesi menunun altina (profil blogunun ustune) tasinir; gorunum baska yerde degismez.
ayar=s.select_one('#mainNav [data-open=settings]');nav_bottom=s.new_tag('div',attrs={'class':'navBottom'})
s.select_one('#mainNav .navFoot').insert_before(nav_bottom);nav_bottom.append(ayar.extract())
style4=s.new_tag('style');style4.string='.mainNav nav{flex:1;align-content:start}.navBottom{display:grid;gap:8px;border-top:1px solid #d8dde3;padding-top:8px}'
s.head.append(style4)
menu=BeautifulSoup('<div class="profileMenu" id="profileMenu" role="menu" aria-label="Profil menüsü" hidden><button type="button" role="menuitem" id="menuProfile">Personel kartım</button><button type="button" role="menuitem" id="menuLogout">Oturumu kapat</button></div><dialog aria-labelledby="logoutTitle" class="logoutDialog" id="logoutDialog"><h2 id="logoutTitle">Oturumu kapat</h2><p id="logoutText">Oturumu kapatmak istiyor musunuz?</p><div class="dialog-actions"><button type="button" id="logoutCancel">Vazgeç</button><button class="primary" type="button" id="logoutConfirm">Oturumu kapat</button></div></dialog>','html.parser')
s.body.append(menu)
# Keep shell visible on failure but no personal contents until authenticated snapshot.
s.select_one('#layout').attrs.pop('hidden',None)
js=s.new_tag('script',src='/panel/people-v1/home-assets/live-home.js',type='module');s.body.append(js)
static=root.parent/'aidexa_people/static';(static/'live-home.html').write_text(str(s))
(static/'live-home.js').write_text('\n'.join(parts+[colors,medal])+'\n'+(root/'live-home-main.js').read_text())
