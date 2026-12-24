"""EXA-119: temsilcilik şehirlerinin lisanslı fotoğraflarını boş yuvalara ekler.
Çalıştırma: python -m aidexa_people.city_photos  (AIDEXA_PEOPLE_DSN gerekir; --kontrol yalnız dosyaları denetler).
Yalnız hiç dokunulmamış yuva doldurulur (fotoğraf yok ve sürüm 1). Yöneticinin yüklediği, değiştirdiği veya kaldırdığı
fotoğrafa dokunulmaz; tekrar çalıştırmak güvenlidir. Dış ağa çıkmaz."""
import hashlib,io,json,os,sys
from pathlib import Path
from .city import code

FOLDER=Path(__file__).resolve().parent/'sehir_fotograflari'
ACTOR='sistem:sehir-fotograflari'

def load(folder=FOLDER):
    """Listeyi okur ve her fotoğrafı doğrular; tek bozuk kayıtta hiçbir şey yazılmadan durur."""
    from PIL import Image
    rows=json.loads((folder/'liste.json').read_text(encoding='utf-8'));seen=set();out=[]
    for r in rows:
        key=(code(r['city']),r['slot'])
        if type(r['slot']) is not int or not 1<=r['slot']<=3 or key in seen:raise ValueError('Geçersiz yuva: '+str(key))
        seen.add(key)
        for field,limit in (('title',120),('attribution',300)):
            if not isinstance(r[field],str) or not r[field].strip() or len(r[field])>limit:raise ValueError(f'Geçersiz {field}: {key}')
        name=f"{r['city']}-{r['slot']}.webp";data=(folder/name).read_bytes()
        if len(data)>2_000_000 or hashlib.sha256(data).hexdigest()!=r['sha256']:raise ValueError('Dosya doğrulanamadı: '+name)
        with Image.open(io.BytesIO(data)) as im:
            if im.format!='WEBP' or im.width>1920 or im.height>1080:raise ValueError('Biçim uygun değil: '+name)
            im.load()
        out.append(dict(r,data=data))
    return out

def install(store,rows):
    """{'added':n,'kept':n,'missing':[şehir]} döndürür. Tek işlem: ya hepsi ya hiçbiri."""
    added=kept=0;missing=[]
    with store.tx() as c:
        c.execute('SELECT pg_advisory_xact_lock(8216006)')
        for r in rows:
            old=c.execute('SELECT version,data IS NOT NULL AS uploaded FROM aidexa_people.city_image WHERE city_code=%s AND slot=%s FOR UPDATE',(r['city'],r['slot'])).fetchone()
            if not old:missing.append(f"{r['city']}:{r['slot']}");continue
            if old['uploaded'] or old['version']!=1:kept+=1;continue
            c.execute("UPDATE aidexa_people.city_image SET title=%s,note='',attribution=%s,data=%s,active=true,version=version+1 WHERE city_code=%s AND slot=%s",(r['title'],r['attribution'],r['data'],r['city'],r['slot']))
            store.audit(c,ACTOR,f"{r['city']}:{r['slot']}",'city.image.seed');added+=1
    return {'added':added,'kept':kept,'missing':missing}

def main(argv=None):
    rows=load()
    if '--kontrol' in (sys.argv[1:] if argv is None else argv):print('Doğrulanan fotoğraf:',len(rows));return
    from .db import Store
    r=install(Store(os.environ['AIDEXA_PEOPLE_DSN']),rows)
    print('Eklenen:',r['added'],'Korunan:',r['kept'],'Bulunamayan yuva:',', '.join(r['missing']) or 'yok')
    if r['missing']:raise SystemExit(2)
if __name__=='__main__':main()
