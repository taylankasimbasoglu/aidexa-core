"""City library; no external image requests or user location tracking."""
import base64,binascii,io,json,math,re,warnings
from functools import lru_cache
from pathlib import Path
from datetime import datetime,timezone,timedelta
from .domain import Invalid,Conflict,Missing,Forbidden,text,shape,version,boolean

from .city_rules import tags,choose_images,select_city,fresh

LABELS={0:'Açık',1:'Az bulutlu',2:'Parçalı bulutlu',3:'Kapalı',45:'Sis',48:'Kırağılı sis',51:'Hafif çisenti',53:'Çisenti',55:'Yoğun çisenti',56:'Donan çisenti',57:'Donan çisenti',61:'Hafif yağmur',63:'Yağmur',65:'Kuvvetli yağmur',66:'Donan yağmur',67:'Donan yağmur',71:'Hafif kar',73:'Kar',75:'Yoğun kar',77:'Kar tanecikleri',80:'Hafif sağanak',81:'Sağanak',82:'Kuvvetli sağanak',85:'Kar sağanağı',86:'Yoğun kar sağanağı',95:'Gök gürültülü sağanak',96:'Dolu ve gök gürültüsü',99:'Şiddetli dolu ve gök gürültüsü'}
@lru_cache(maxsize=1)
def _sources():
    rows=json.loads((Path(__file__).resolve().parent/'sehir_fotograflari'/'liste.json').read_text(encoding='utf-8'))
    return {(r['title'],r['attribution']):r['source'] for r in rows}
def license_url(name):
    m=re.fullmatch(r'CC (BY(?:-SA)?) (\d\.\d)',name)
    if m:return f'https://creativecommons.org/licenses/{m[1].lower()}/{m[2]}/'
    return 'https://creativecommons.org/publicdomain/zero/1.0/' if name=='CC0' else 'https://artlibre.org/licence/lal/en/' if name.startswith('FAL') else ''
def credit(r):
    """KAR-053: kartta yalnız fotoğraf sahibinin adı; lisans, değişiklik ve kaynak ada basınca açılan penceredeki ayrı alanlardır."""
    p=[x.strip() for x in (r['attribution'] or '').split(' · ') if x.strip()]
    if not p:return None
    out={'author':re.sub(r'^Fotoğraf:\s*','',p[0]),'license':'','licenseUrl':'','change':'','detail':'','source':_sources().get((r['title'],r['attribution']),'')}
    if len(p)==4 and p[1]=='Wikimedia Commons':out.update(license=p[2],licenseUrl=license_url(p[2]),change=p[3][:1].upper()+p[3][1:])
    else:out['detail']=' · '.join(p[1:])
    return out
def code(v):
    if not isinstance(v,str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,39}',v):raise Invalid('Geçersiz şehir kodu')
    return v
def number(v,lo,hi):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:raise Invalid('Geçersiz koordinat/sayı')
    return float(v)
def city_values(d):
    shape(d,('name','latitude','longitude','active','interval','version'))
    i=d['interval']
    if type(i) is not int or not 5<=i<=60:raise Invalid('Geçiş 5–60 saniye olmalı')
    return text(d['name'],100),number(d['latitude'],-90,90),number(d['longitude'],-180,180),boolean(d['active']),i

def optimize(encoded):
    from PIL import Image,ImageOps,UnidentifiedImageError
    if not isinstance(encoded,str) or len(encoded)>11_200_000:raise Invalid('En fazla 8 MB fotoğraf yüklenebilir')
    try:
        raw=base64.b64decode(encoded,validate=True)
        if not raw or len(raw)>8*1024*1024:raise Invalid('Geçersiz fotoğraf boyutu')
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as im:
                if im.format not in ('JPEG','PNG','WEBP') or getattr(im,'n_frames',1)!=1 or im.width*im.height>25_000_000:raise Invalid('Tek kare JPEG, PNG veya WebP gerekli; en fazla 25 MP')
                im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((1920,1080));out=io.BytesIO();im.save(out,'WEBP',quality=83,method=4)
        if out.tell()>2_000_000:raise Invalid('Optimize görsel çok büyük')
        return out.getvalue()
    except (binascii.Error,OSError,UnidentifiedImageError,Image.DecompressionBombError,Image.DecompressionBombWarning,ValueError) as e:
        if isinstance(e,Invalid):raise
        raise Invalid('Fotoğraf okunamadı') from None

def image_values(d):
    shape(d,('title','note','attribution','active','version'),('image','remove','light','condition'))
    remove=boolean(d.get('remove',False)); active=boolean(d['active'])
    if remove and ('image' in d or active):raise Invalid('Silinen fotoğraf aktif olamaz')
    vals=(text(d['title'],120,active),text(d['note'],250,False),text(d['attribution'],300,active),active)
    return vals, optimize(d['image']) if 'image' in d else None,remove

def weather_values(d,now=None):
    now=now or datetime.now(timezone.utc)
    try:
        c=d['current']; units=d['current_units']; temp=number(c['temperature_2m'],-90,65); w=c['weather_code']; light=c['is_day']
        if units['temperature_2m']!='°C' or type(w) is not int or w not in LABELS or type(light) is not int or light not in (0,1) or d['utc_offset_seconds']!=0:raise ValueError()
        ts=datetime.fromisoformat(c['time']); ts=ts.replace(tzinfo=timezone.utc) if ts.tzinfo is None else ts.astimezone(timezone.utc)
        if not now-timedelta(hours=2)<=ts<=now+timedelta(minutes=20):raise ValueError()
    except (KeyError,TypeError,ValueError,OverflowError):raise Invalid('Meteoroloji yanıtı doğrulanamadı') from None
    return temp,w,bool(light),ts

class CityService:
    def __init__(self,store):self.store=store
    def list(self):
        with self.store.tx() as c:
            cities=c.execute('SELECT * FROM aidexa_people.city ORDER BY name').fetchall()
            images=c.execute('SELECT city_code,slot,title,note,attribution,active,version,light,condition,data IS NOT NULL AS uploaded FROM aidexa_people.city_image ORDER BY city_code,slot').fetchall()
            default=c.execute('SELECT title,note,attribution,active,version,data IS NOT NULL AS uploaded FROM aidexa_people.city_default_image WHERE id=1').fetchone()
        return {'cities':cities,'images':images,'default':default}
    def put_city(self,actor,ident,d):
        ident=code(ident); vals=city_values(d)
        if ident=='default':raise Invalid('Ayrılmış şehir kodu')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216006)');old=c.execute('SELECT version FROM aidexa_people.city WHERE code=%s FOR UPDATE',(ident,)).fetchone()
            if old:
                if old['version']!=version(d['version']):raise Conflict('Şehir kaydı değişti')
                c.execute('UPDATE aidexa_people.city SET name=%s,latitude=%s,longitude=%s,active=%s,interval_seconds=%s,version=version+1 WHERE code=%s',(*vals,ident))
            else:
                if d['version'] is not None:raise Conflict('Şehir bulunamadı')
                if c.execute('SELECT count(*) AS n FROM aidexa_people.city').fetchone()['n']>=250:raise Invalid('Şehir sınırı 250')
                c.execute('INSERT INTO aidexa_people.city(code,name,latitude,longitude,active,interval_seconds) VALUES(%s,%s,%s,%s,%s,%s)',(ident,*vals))
                c.execute('INSERT INTO aidexa_people.city_image(city_code,slot) SELECT %s,generate_series(1,3)',(ident,))
            self.store.audit(c,actor,ident,'city.upsert')
        return {'ok':True}
    def put_image(self,actor,ident,slot,d):
        ident=code(ident) if ident!='default' else ident
        if type(slot) is not int or not 1<=slot<=100 or (ident=='default' and slot!=1):raise Invalid('Geçersiz görsel sırası')
        vals,data,remove=image_values(d)
        light,condition=tags(d)
        if ident=='default' and (light,condition)!=('any','any'):raise Invalid('Varsayılan fotoğraf koşulsuz olmalı')
        table='city_default_image' if ident=='default' else 'city_image';where='id=%s' if ident=='default' else 'city_code=%s AND slot=%s';key=(1,) if ident=='default' else (ident,slot)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216006)')
            if ident!='default' and not c.execute('SELECT 1 FROM aidexa_people.city WHERE code=%s',(ident,)).fetchone():raise Missing('Şehir bulunamadı')
            old=c.execute(f'SELECT version,data IS NOT NULL AS uploaded FROM aidexa_people.{table} WHERE {where} FOR UPDATE',key).fetchone()
            if not old:
                if d['version'] is not None:raise Conflict('Görsel değişti')
                c.execute('INSERT INTO aidexa_people.city_image(city_code,slot) VALUES(%s,%s)',key)
            elif old['version']!=version(d['version']):raise Conflict('Görsel değişti')
            if vals[3] and data is None and not (old and old['uploaded'] and not remove):raise Invalid('Önce fotoğraf yükleyin')
            c.execute(f'UPDATE aidexa_people.{table} SET title=%s,note=%s,attribution=%s,active=%s,data=CASE WHEN %s THEN NULL ELSE COALESCE(%s,data) END,version=version+1 WHERE {where}',(*vals,remove,data,*key))
            if ident!='default' and ('light' in d or 'condition' in d):
                c.execute('UPDATE aidexa_people.city_image SET light=COALESCE(%s,light),condition=COALESCE(%s,condition) WHERE city_code=%s AND slot=%s',(light if 'light' in d else None,condition if 'condition' in d else None,*key))
            self.store.audit(c,actor,ident+':'+str(slot),'city.image.upsert')
        return {'ok':True}
    def reorder(self,actor,ident,d):
        ident=code(ident);shape(d,('slots','versions'));slots=d['slots'];versions=d['versions']
        if not isinstance(slots,list) or not isinstance(versions,list) or not 1<=len(slots)<=100 or len(slots)!=len(versions) or any(type(x) is not int or not 1<=x<=100 for x in slots) or len(set(slots))!=len(slots):raise Invalid('Geçersiz görsel sırası')
        versions=[version(v) for v in versions]
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216006)');rows=c.execute('SELECT * FROM aidexa_people.city_image WHERE city_code=%s ORDER BY slot FOR UPDATE',(ident,)).fetchall();by={r['slot']:r for r in rows}
            if set(slots)!=set(by) or any(by[k]['version']!=v for k,v in zip(slots,versions)):raise Conflict('Görsel listesi değişti')
            # Update fixed slots rather than rekey; versions always increase on destination.
            for dest,src in zip(sorted(slots),slots):
                r=by[src];c.execute('UPDATE aidexa_people.city_image SET title=%s,note=%s,attribution=%s,data=%s,active=%s,light=%s,condition=%s,version=version+1 WHERE city_code=%s AND slot=%s',(r['title'],r['note'],r['attribution'],r['data'],r['active'],r['light'],r['condition'],ident,dest))
            self.store.audit(c,actor,ident,'city.image.reorder')
        return {'ok':True}
    def unit_city(self,subject):
        with self.store.tx() as c:
            r=c.execute('SELECT u.city_code FROM aidexa_people.person p JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.subject=%s AND u.city_code IS NOT NULL',(subject,)).fetchone()
        return r['city_code'] if r else None
    def snapshot(self,prefs,detected=None):
        with self.store.tx() as c:
            cities=c.execute('SELECT code,name FROM aidexa_people.city WHERE active ORDER BY name').fetchall()
            chosen,mode=select_city(cities,prefs,detected);row=None;images=[];weather=None;status=None
            if chosen:
                row=c.execute('SELECT * FROM aidexa_people.city WHERE code=%s AND active',(chosen['code'],)).fetchone()
                if row:
                    images=c.execute('SELECT slot,title,note,attribution,version,light,condition FROM aidexa_people.city_image WHERE city_code=%s AND active AND data IS NOT NULL ORDER BY slot',(row['code'],)).fetchall()
                    if prefs.get('weather',True):weather=c.execute('SELECT temperature,code,is_day,observed_at,fetched_at FROM aidexa_people.city_weather WHERE city_code=%s AND latitude=%s AND longitude=%s AND fetched_at>now()-interval \'150 minutes\' AND observed_at>now()-interval \'150 minutes\'',(row['code'],row['latitude'],row['longitude'])).fetchone()
                    if prefs.get('weather',True):status=c.execute('SELECT ok,attempted_at FROM aidexa_people.city_weather_status WHERE city_code=%s AND latitude=%s AND longitude=%s',(row['code'],row['latitude'],row['longitude'])).fetchone()
            images=choose_images(images,weather if not status or status['ok'] else None)
            if not images:
                default=c.execute('SELECT title,note,attribution,version FROM aidexa_people.city_default_image WHERE id=1 AND active AND data IS NOT NULL').fetchone();images=[dict(default,slot=1,city='default')] if default else []
            else:images=[dict(x,city=row['code']) for x in images]
            images=[dict(x,credit=credit(x)) for x in images]
        if weather:weather=dict(weather,label=LABELS.get(weather['code'],'Bilinmiyor'),stale=not fresh(weather) or bool(status and not status['ok']),source='Open-Meteo')
        return {'cities':cities,'selected':row['name'] if row else None,'interval':row['interval_seconds'] if row else 7,'images':images if prefs.get('images',True) else [],'weather':weather,'locationMode':mode,'weatherStatus':'disabled' if not prefs.get('weather',True) else 'error' if status and not status['ok'] else 'available' if weather and not weather['stale'] else 'stale' if weather else 'unavailable'}
    def image(self,ident,slot,admin=False):
        if ident!='default':code(ident)
        with self.store.tx() as c:
            if ident=='default' and slot==1:r=c.execute('SELECT data FROM aidexa_people.city_default_image WHERE id=1 AND data IS NOT NULL AND (active OR %s)',(admin,)).fetchone()
            else:r=c.execute('SELECT i.data FROM aidexa_people.city_image i JOIN aidexa_people.city c ON c.code=i.city_code WHERE i.city_code=%s AND i.slot=%s AND i.data IS NOT NULL AND ((i.active AND c.active) OR %s)',(ident,slot,admin)).fetchone()
        if not r:raise Missing('Görsel bulunamadı')
        return bytes(r['data'])
