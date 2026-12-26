"""Validated shared content. No personal records or arbitrary server URL fetching."""
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit
from uuid import uuid5, NAMESPACE_URL
from .domain import Invalid, Conflict, Missing, text, shape, boolean, version, day, today, TZ
from .db import uuid

KINDS=('news','price','daily')
HOSTS={'www.denizfeneri.org.tr','denizfeneri.org.tr'}
CATEGORIES=('Ayet bilgisi','Hadis bilgisi','Özgün iyilik sözü')

def url(v, hosts=HOSTS, optional=False):
    v=text(v,1000,not optional)
    if not v and optional:return ''
    try:
        u=urlsplit(v)
        if u.scheme!='https' or u.hostname not in hosts or u.username or u.password or u.port is not None or '\\' in v or any(x.isspace() for x in v):raise ValueError()
    except ValueError:raise Invalid('Geçersiz kaynak bağlantısı') from None
    return v

def validate(kind,d):
    if kind=='news':
        shape(d,('title','body','date','url','image'))
        dt=day(d['date'])
        if dt>today():raise Invalid('Haber tarihi gelecekte olamaz')
        return dict(title=text(d['title'],180),body=text(d['body'],600),date=dt.isoformat(),url=url(d['url']),image=url(d['image'],optional=True))
    if kind=='price':
        shape(d,('title','region','unit','kind','amount','currency','url'),('validUntil',))
        if d['kind'] not in ('listed','free') or d['currency'] not in ('TRY','USD','EUR'):raise Invalid('Geçersiz fiyat türü veya para birimi')
        if d['kind']=='free':
            if d['amount'] is not None:raise Invalid('Serbest tutar sayısal bedel içermez')
            a=None
        else:
            try:
                if isinstance(d['amount'],bool):raise ValueError()
                a=Decimal(str(d['amount']))
                if not a.is_finite() or not 0<a<=1000000000 or a.as_tuple().exponent < -2:raise ValueError()
            except (ValueError,InvalidOperation):raise Invalid('Geçersiz yardım bedeli') from None
            a=format(a.quantize(Decimal('0.01')),'f')
        return dict(title=text(d['title'],180),region=text(d['region'],100),unit=text(d['unit'],100),kind=d['kind'],amount=a,currency=d['currency'],url=url(d['url']),**({'validUntil':day(d['validUntil']).isoformat()} if d.get('validUntil') else {}))
    if kind=='daily':
        shape(d,('category','text','source','url','date','reviewed'))
        if d['category'] not in CATEGORIES:raise Invalid('Geçersiz mesaj kategorisi')
        return dict(category=d['category'],text=text(d['text'],1200),source=text(d['source'],200),url=url(d['url'],{'kuran.diyanet.gov.tr','sunnah.com','www.diyanet.gov.tr','diyanet.gov.tr'},True),date=day(d['date']).isoformat() if d['date'] else '',reviewed=boolean(d['reviewed']))
    raise Invalid('Geçersiz içerik türü')

def choose_daily(rows, now=None):
    now=now or today(); key=now.isoformat()
    valid=[r for r in rows if r['active'] and r['payload']['reviewed']]
    valid.sort(key=lambda r:str(r['id']))
    pinned=[r for r in valid if r['payload']['date']==key]
    pool=[r for r in valid if not r['payload']['date']]
    return pinned[0] if pinned else pool[now.toordinal()%len(pool)] if pool else None

def public_row(r,now=None):
    now=now or datetime.now(TZ)
    return {'id':str(r['id']),**r['payload'],'origin':r['origin'],'verifiedAt':r['verified_at'].isoformat(),'stale':r['kind']!='daily' and now-r['verified_at']>timedelta(hours=24)}

class Content:
    def __init__(self,store):self.store=store
    def snapshot(self):
        with self.store.tx() as c:
            rows=c.execute('SELECT * FROM aidexa_people.content WHERE active ORDER BY id').fetchall()
            status=c.execute('SELECT * FROM aidexa_people.source_status ORDER BY kind').fetchall()
        news=sorted((r for r in rows if r['kind']=='news'),key=lambda r:r['payload']['date'],reverse=True)[:50]
        prices=sorted((r for r in rows if r['kind']=='price' and r['payload'].get('validUntil','9999')>=today().isoformat()),key=lambda r:r['payload']['title'])[:300]
        daily=choose_daily([r for r in rows if r['kind']=='daily'])
        return dict(news=[public_row(r) for r in news],prices=[public_row(r) for r in prices],daily=public_row(daily) if daily else None,status=status)
    def list(self,kind):
        if kind not in KINDS:raise Invalid('Geçersiz içerik türü')
        with self.store.tx() as c:return c.execute('SELECT * FROM aidexa_people.content WHERE kind=%s ORDER BY id LIMIT 5000',(kind,)).fetchall()
    def history(self,ident):
        with self.store.tx() as c:return c.execute("SELECT * FROM aidexa_people.content_history WHERE kind='price' AND id=%s ORDER BY version DESC LIMIT 200",(uuid(ident),)).fetchall()
    def put(self,actor,kind,ident,d):
        shape(d,('payload','active','version'))
        p=validate(kind,d['payload']); active=boolean(d['active']); ident=uuid(ident)
        if kind=='daily' and active and not p['reviewed']:raise Invalid('Editoryal onay gerekli')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216004)')
            old=c.execute('SELECT * FROM aidexa_people.content WHERE kind=%s AND id=%s FOR UPDATE',(kind,ident)).fetchone()
            if old and old['version']!=version(d['version']) or not old and d['version'] is not None:raise Conflict('Kayıt değişti')
            if kind=='daily' and active and p['date'] and c.execute("SELECT 1 FROM aidexa_people.content WHERE kind='daily' AND active AND id<>%s AND payload->>'date'=%s",(ident,p['date'])).fetchone():raise Conflict('Bu tarih için aktif mesaj mevcut')
            # Same natural key should not be entered twice via manual and automatic paths.
            key='url' if kind=='news' else 'title' if kind=='price' else None
            if key and c.execute("SELECT 1 FROM aidexa_people.content WHERE kind=%s AND id<>%s AND payload->>%s=%s",(kind,ident,key,p[key])).fetchone():raise Conflict('Bu kaynak zaten kayıtlı; mevcut kaydı düzenleyin')
            self._save(c,kind,ident,p,active,'manual',old)
            self.store.audit(c,actor,str(ident),'content.'+kind+'.upsert')
        return {'ok':True}
    def _save(self,c,kind,ident,p,active,origin,old):
        from psycopg.types.json import Jsonb
        if old and (old['payload'],old['active'],old['origin'])==(p,active,origin):
            c.execute('UPDATE aidexa_people.content SET verified_at=now() WHERE kind=%s AND id=%s',(kind,ident));return
        v=old['version']+1 if old else 1
        c.execute('INSERT INTO aidexa_people.content(kind,id,payload,active,origin,version) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(kind,id) DO UPDATE SET payload=EXCLUDED.payload,active=EXCLUDED.active,origin=EXCLUDED.origin,version=EXCLUDED.version,verified_at=now()', (kind,ident,Jsonb(p),active,origin,v))
        c.execute('INSERT INTO aidexa_people.content_history(kind,id,version,payload,active,origin) VALUES(%s,%s,%s,%s,%s,%s)',(kind,ident,v,Jsonb(p),active,origin))
    def automatic(self,kind,items,detail=''):
        if kind not in ('news','price'):raise Invalid('Geçersiz otomatik kaynak')
        records=[validate(kind,x) for x in items]
        key='url' if kind=='news' else 'title'
        if len({p[key] for p in records})!=len(records):raise Invalid('Mükerrer kaynak kaydı')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216004)')
            for p in records:
                old=c.execute('SELECT * FROM aidexa_people.content WHERE kind=%s AND payload->>%s=%s FOR UPDATE',(kind,key,p[key])).fetchone()
                if old and old['origin']!='automatic':continue
                ident=old['id'] if old else uuid5(NAMESPACE_URL,'aidexa:'+kind+':'+p[key])
                self._save(c,kind,ident,p,True,'automatic',old)
            c.execute('INSERT INTO aidexa_people.source_status(kind,attempted_at,successful,item_count,detail) VALUES(%s,now(),%s,%s,%s) ON CONFLICT(kind) DO UPDATE SET attempted_at=now(),successful=EXCLUDED.successful,item_count=EXCLUDED.item_count,detail=EXCLUDED.detail',(kind,bool(records),len(records),detail[:500]))
    def seed(self,rows):
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216004)')
            for r in rows:
                p=validate('daily',dict(category=r['category'],text=r['text'],source=r['source'],url=r['url'],date=r['date'],reviewed=r['category']==CATEGORIES[2]))
                ident=uuid5(NAMESPACE_URL,'aidexa:'+r['id'])
                if not c.execute("SELECT 1 FROM aidexa_people.content WHERE kind='daily' AND id=%s",(ident,)).fetchone():self._save(c,'daily',ident,p,p['reviewed'],'seed',None)
