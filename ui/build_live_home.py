"""Keep approved markup/styles; entirely remove demo script/iframe, not a production installer."""
from pathlib import Path
import re
from bs4 import BeautifulSoup
root=Path(__file__).resolve().parent
s=BeautifulSoup((root/'AIDEXA-V10-Logo-Birlesik-Prototip.html').read_text(),'html.parser')
old='\n'.join(x.get_text() for x in s.find_all('script'))
# Reuse only trusted static icon definitions and medal artwork, never demo state.
parts=[re.search(r'const paths=\{.*?\};',old,re.S).group(),*re.findall(r'Object\.assign\(paths,\{.*?\}\);',old,re.S)]
medal=re.search(r'function medal\(.*?(?=function badgeGallery)',old,re.S).group()
colors=re.search(r'(?:const |let |,)medalColors=\{.*?\}',old,re.S).group(); colors='const '+colors[colors.index('medalColors='):]+';'
for x in s.find_all('script'): x.decompose()
s.select_one('#work').decompose()
for x in s.select('[data-open=admin]'): x.decompose()
s.select_one('#saveHint').string='Merkezi personel sistemi'
for x in s.select('[data-icon]'):
    # Icons are populated by the static extracted definitions.
    x.clear()
notice=s.new_tag('p',id='liveStatus',attrs={'role':'status','class':'hint'});notice.string='Personel servisine bağlanılıyor…';s.select_one('#welcome').insert(0,notice)
s.select_one('#layout')['hidden']=''
for x in s.select('[data-card]'): x['hidden']=''
style=s.new_tag('style');style.string='#photo{background-image:none;background-color:#53677c} #dots button.dot{border:0;width:9px;height:9px;border-radius:50%;background:#c7d1db;padding:0;cursor:pointer} #dots button.dot.active{background:#466c9d} [hidden]{display:none!important}.livePending{color:#64748b;font-size:13px;padding:12px}.liveForm{display:grid;gap:12px}.liveForm label{display:grid;gap:5px}.liveForm input,.liveForm select{padding:8px;border:1px solid #ccd5df;border-radius:6px}.liveForm button{margin-top:6px}';s.head.append(style)
# Keep shell visible on failure but no personal contents until authenticated snapshot.
s.select_one('#layout').attrs.pop('hidden',None)
js=s.new_tag('script',src='/panel/people-v1/home-assets/live-home.js',type='module');s.body.append(js)
static=root.parent/'aidexa_people/static';(static/'live-home.html').write_text(str(s))
(static/'live-home.js').write_text('\n'.join(parts+[colors,medal])+'\n'+(root/'live-home-main.js').read_text())
