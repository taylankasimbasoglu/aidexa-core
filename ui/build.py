from pathlib import Path
import base64,re,sys
p=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else p/'Benim-Sayfam-V8-original.html'
out=Path(sys.argv[2]) if len(sys.argv)>2 else p
out.mkdir(parents=True,exist_ok=True)
v=src.read_text();s=(p/'workspace.html').read_text()
# Use the original release asset, not a raster extracted from a screenshot or mockup.
logo_uri='data:image/png;base64,'+base64.b64encode((p/'assets/logo.png').read_bytes()).decode()
s=s.replace('<span class="brandmark" data-icon="layers"></span>',f'<span class="brandmark"><img alt="AIDEXA CORE" src="{logo_uri}"></span>')
v,n=re.subn(r'(<header class="top"><div class="brand"><img src=")[^"]+(" )?',lambda m:m[1]+logo_uri+(m[2] or ''),v,count=1);assert n==1
for key,file in [('__BOOTSTRAP_CSS__','vendor/bootstrap.min.css'),('__CSS__','workspace.css'),('__BOOTSTRAP_JS__','vendor/bootstrap.bundle.min.js'),('__CATALOG__','catalog.json'),('__JS__','workspace.js')]:
    text=(p/file).read_text()
    # EXA-61 / KAR-014 (19.12.2026): merkezi simge modülü, workspace.js'ten önce ayrı bir script etiketinde gömülür
    if key=='__JS__': text=(p.parent/'shared/design-system/icons/dist/aidx-icons.js').read_text(encoding='utf-8')+'</script><script>'+text
    s=s.replace(key,text)
(p/'work-template.html').write_text(s)
standalone=s.replace('__AIDEXA_MODEL__','{"name":"Örnek Personel"}')
(out/'AIDEXA-V10-Logo-Calisma-Sayfam.html').write_text(standalone)
v,n=re.subn(r"(const WORK_TEMPLATE_B64=')[^']+(')",lambda m:m[1]+base64.b64encode(s.encode()).decode()+m[2],v,count=1);assert n==1
v=v.replace('Onaylanan V1.3.6 modül arayüzü','Çalışma Sayfam V10 modül arayüzü').replace('type:state.profile.type});if(workModel','type:state.profile.type,photo:state.profilePhoto||"",unit:state.profile.unit||""});if(workModel',1)
v=v.replace("function setPage(p){page=p;", "function setPage(p){page=p;document.body.classList.toggle('v9-work',p==='work');",1)
v=v.replace("$('sideToggle').onclick=", "window.addEventListener('message',e=>{if(e.source!==$('workFrame').contentWindow)return;if(e.data?.type==='aidexa-v9-personal')setPage('personal');if(e.data?.type==='aidexa-v9-settings')openDialog('settings')});$('sideToggle').onclick=",1)
v=v.replace('</head>','<style>body.v9-work>.top{display:none}body.v9-work #layout{display:block;min-height:100dvh}body.v9-work #mainNav{display:none}body.v9-work #work{height:100dvh;max-width:none;padding:0}body.v9-work .pageRegion{min-width:0}</style></head>',1)
(out/'AIDEXA-V10-Logo-Birlesik-Prototip.html').write_text(v)
