"""A-33: Yenilikler (surum notlari) ve guncelleme bildirimi.
Yayinlamak yalniz DUYURUR; hicbir kurulum/guncelleme tetiklemez. Zamanlanmis notlar OKUMA ANINDA yayinda sayilir (is parcacigi yok):
saklanan durum 'scheduled' kalir, etkin durum scheduled_at gectiyse 'published' olur. Admin yazmalari denetim kaydi (audit) uretir.
Saf mantik (gorunurluk, surum eslesmesi, etkin durum) veritabanindan bagimsizdir ve ayri test edilir."""
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from .domain import Invalid, Conflict, Missing, text, shape, version
from .db import uuid

KINDS={'yeni':'Yeni','guncellendi':'Güncellendi','duzeltildi':'Düzeltildi'}
GENERAL='genel'; ADMIN_ONLY='personel'
VERSION_RE=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}')
MODULE_RE=re.compile(r'[a-z0-9][a-z0-9-]{0,63}')
MAX_ITEMS=40; SUMMARY_ITEMS=3; LIST_LIMIT=50
LOCK=8216033

# ---------------- calisan surum ----------------
def running_version(environ=None,path=None):
    """Calisan uygulama surumu: AIDEXA_APP_VERSION ortam degiskeni, yoksa imaj derlenirken yazilan VERSION dosyasi (AIDEXA_VERSION_FILE ile degistirilebilir).
    Bilinmiyorsa '' doner (bildirim kutusu hic gosterilmez; Yenilikler listesi calisir)."""
    env=os.environ if environ is None else environ
    v=(env.get('AIDEXA_APP_VERSION') or '').strip()
    if not v:
        p=Path(path) if path else Path(env.get('AIDEXA_VERSION_FILE') or (Path(__file__).resolve().parent.parent/'VERSION'))
        try: v=p.read_text(encoding='utf-8').strip()[:64]
        except (OSError,UnicodeDecodeError): v=''
    return v if VERSION_RE.fullmatch(v) else ''

def norm_version(v):
    s=str(v or '').strip().lower()
    return s[5:] if s.startswith('test-') else s

def version_match(running,note_version):
    """Calisan surum, notun surumune esit mi? 'test-' oneki gormezden gelinir; en az 7 onaltilik karakterlik kisa SHA tam SHA'nin onekiyse eslesir."""
    a,b=norm_version(running),norm_version(note_version)
    if not a or not b: return False
    if a==b: return True
    short,long=sorted((a,b),key=len)
    return len(short)>=7 and re.fullmatch(r'[0-9a-f]+',short) is not None and long.startswith(short)

# ---------------- zaman / durum ----------------
def utcnow(): return datetime.now(timezone.utc)

def effective_status(status,scheduled_at,now=None):
    """Zamanlanmis not, zamani gectiyse yayinda sayilir."""
    now=now or utcnow()
    return 'published' if status=='published' or (status=='scheduled' and scheduled_at is not None and scheduled_at<=now) else status

def published_time(row,now=None):
    """Yayinda sayilan notun yayin zamani, aksi halde None."""
    if effective_status(row['status'],row.get('scheduled_at'),now)!='published': return None
    return row.get('published_at') or row.get('scheduled_at')

def parse_when(v):
    """Saat dilimli ISO-8601 tarih-saat; saat dilimsizse reddedilir (tarayici kendi dilimiyle gonderir)."""
    if not isinstance(v,str) or not 16<=len(v)<=40: raise Invalid('Geçersiz yayın zamanı')
    try: t=datetime.fromisoformat(v.replace('Z','+00:00'))
    except ValueError: raise Invalid('Geçersiz yayın zamanı') from None
    if t.tzinfo is None: raise Invalid('Yayın zamanı saat dilimiyle birlikte gönderilmeli')
    return t.astimezone(timezone.utc)

# ---------------- gorunurluk ----------------
class Catalog:
    """Modul kimlikleri: uygulama kisa adi (slug; rol 'access-<slug>') ve modul (grup) kimligi. Portal katalogundan kurulur."""
    def __init__(self,groups=None):
        self.groups={};self.apps={}
        for g in groups or ():
            slugs=[a['slug'] for a in g.get('apps',())]
            self.groups[g['id']]={'title':g.get('title',g['id']),'apps':slugs}
            for a in g.get('apps',()): self.apps[a['slug']]={'title':a.get('short') or a.get('title') or a['slug'],'group':g['id']}
        self.known=bool(self.groups)
    def keys(self): return set(self.groups)|set(self.apps)
    def title(self,key):
        if key==GENERAL: return 'Genel'
        if key==ADMIN_ONLY: return 'Personel ve Organizasyon'
        if key in self.apps: return self.apps[key]['title']
        if key in self.groups: return self.groups[key]['title']
        return key
    def options(self):
        """Yonetici formu icin secenekler: [{key,title,group}]."""
        out=[{'key':GENERAL,'title':'Genel (herkes görür)','group':''},{'key':ADMIN_ONLY,'title':'Personel ve Organizasyon (yalnız yöneticiler)','group':''}]
        for gid,g in self.groups.items():
            out.append({'key':gid,'title':g['title']+' (tüm modül)','group':g['title']})
            for s in g['apps']: out.append({'key':s,'title':self.apps[s]['title'],'group':g['title']})
        return out

def module_visible(key,roles,catalog=None,admin=False):
    """Madde kullaniciya gorunur mu? genel: herkes; personel: yalniz yonetici; uygulama: 'access-<slug>' rolu; modul: icindeki herhangi bir uygulamaya erisim. Yonetici hepsini gorur."""
    if admin or key==GENERAL: return True
    if key==ADMIN_ONLY: return False
    roles=roles or ()
    if catalog is not None and catalog.known:
        if key in catalog.apps: return 'access-'+key in roles
        if key in catalog.groups: return any('access-'+s in roles for s in catalog.groups[key]['apps'])
        return False
    return 'access-'+key in roles

def visible_items(items,roles,catalog=None):
    admin='portal-admin' in (roles or ())
    return [i for i in items if module_visible(i['module'],roles,catalog,admin)]

def summary(items,limit=SUMMARY_ITEMS):
    """Bildirim kutusu ozeti: ilk 2-3 madde ve kalan sayisi."""
    shown=items[:limit]
    return [{'kind':i['kind'],'kindLabel':KINDS[i['kind']],'text':i['body']} for i in shown],max(0,len(items)-len(shown))

def pick_update(notes,reads,running,roles,catalog=None,now=None):
    """Guncelleme bildirimi: kullanicinin gorebildigi, yayinda, henuz bildirimi yanitlanmamis ve surumu calisan surumle eslesen en yeni not. Yoksa None."""
    if not norm_version(running): return None
    best=None
    for n in notes:
        t=published_time(n,now)
        if t is None or not version_match(running,n['app_version']): continue
        if (reads.get(n['id']) or {}).get('notified_at'): continue
        items=visible_items(n['items'],roles,catalog)
        if not items: continue
        if best is None or t>best[0]: best=(t,n,items)
    if best is None: return None
    t,n,items=best
    shown,more=summary(items)
    return {'id':n['id'],'appVersion':n['app_version'],'title':n['title'],'publishedAt':t,'items':shown,'more':more}

# ---------------- dogrulama ----------------
def clean_items(raw,catalog=None):
    if not isinstance(raw,list) or not 1<=len(raw)<=MAX_ITEMS: raise Invalid('En az bir, en fazla %d madde girilmeli'%MAX_ITEMS)
    out=[]
    for n,i in enumerate(raw):
        shape(i,('kind','text'),('module','id'))
        kind=i['kind']
        if not isinstance(kind,str) or kind not in KINDS: raise Invalid('Geçersiz madde türü')
        body=text(i['text'],500)
        module=i.get('module') or GENERAL
        if not isinstance(module,str) or not MODULE_RE.fullmatch(module): raise Invalid('Geçersiz modül')
        if catalog is not None and catalog.known and module not in catalog.keys()|{GENERAL,ADMIN_ONLY}: raise Invalid('Bilinmeyen modül')
        out.append({'kind':kind,'body':body,'module':module,'order':(n+1)*10})
    return out

def clean_version(v):
    if not isinstance(v,str) or not VERSION_RE.fullmatch(v.strip()): raise Invalid('Sürüm yalnız harf, rakam, nokta, tire ve alt çizgi içerebilir (en çok 64 karakter)')
    return v.strip()

# ---------------- depo ----------------
NOTE_COLS='id,app_version,title,status,scheduled_at,published_at,version,created_by,created_at,updated_at'

class Releases:
    def __init__(self,store,catalog=None,running=None):
        self.store=store;self.catalog=catalog if isinstance(catalog,Catalog) else Catalog(catalog);self._running=running
    def running(self): return self._running() if callable(self._running) else (self._running if self._running is not None else running_version())

    def _notes(self,c,only=None):
        rows=c.execute('SELECT '+NOTE_COLS+' FROM aidexa_people.release_notes'+(' WHERE id=%s' if only else '')+' ORDER BY COALESCE(published_at,scheduled_at,created_at) DESC,id',(only,) if only else ()).fetchall()
        by={r['id']:{**r,'items':[]} for r in rows}
        if by:
            for i in c.execute('SELECT id,note_id,kind,body,module,sort_order FROM aidexa_people.release_note_items WHERE note_id=ANY(%s) ORDER BY sort_order,id',(list(by),)).fetchall(): by[i['note_id']]['items'].append(i)
        return list(by.values())

    def _reads(self,c,sub):
        return {r['note_id']:r for r in c.execute('SELECT note_id,read_at,notified_at FROM aidexa_people.release_note_reads WHERE person_subject=%s',(sub,)).fetchall()}

    def _visible_published(self,notes,roles,now):
        out=[]
        for n in notes:
            t=published_time(n,now)
            if t is None: continue
            items=visible_items(n['items'],roles,self.catalog)
            if items: out.append((t,n,items))
        out.sort(key=lambda x:x[0],reverse=True)
        return out

    # ---- personel gorunumu ----
    def listing(self,sub,roles,now=None):
        now=now or utcnow()
        with self.store.tx() as c: notes=self._notes(c);reads=self._reads(c,sub)
        vis=self._visible_published(notes,roles,now)[:LIST_LIMIT]
        items=[{'id':n['id'],'appVersion':n['app_version'],'title':n['title'],'publishedAt':t,'read':bool((reads.get(n['id']) or {}).get('read_at')),
                'items':[{'kind':i['kind'],'kindLabel':KINDS[i['kind']],'text':i['body'],'module':i['module'],'moduleTitle':self.catalog.title(i['module'])} for i in its]} for t,n,its in vis]
        return {'items':items,'unread':sum(1 for x in items if not x['read']),'running':self.running()}

    def status(self,sub,roles,now=None):
        """Hafif yoklama: okunmamis sayisi + (varsa) guncelleme bildirimi. Anahtar: tarayicidaki erteleme kaydi icin kisiye ozel, geri cevrilemez."""
        import hashlib
        now=now or utcnow()
        with self.store.tx() as c: notes=self._notes(c);reads=self._reads(c,sub)
        vis=self._visible_published(notes,roles,now)
        unread=sum(1 for t,n,its in vis if not (reads.get(n['id']) or {}).get('read_at'))
        run=self.running()
        return {'unread':unread,'running':run,'update':pick_update(notes,reads,run,roles,self.catalog,now),'key':hashlib.sha256(('release-snooze:'+sub).encode()).hexdigest()[:24]}

    def mark(self,sub,roles,d,now=None):
        """scope='list': Yenilikler acildi (gorunen yayinlanmis notlar okundu + bildirim yanitlandi). scope='notice': yalniz bildirim yanitlandi (ids zorunlu)."""
        shape(d,('scope',),('ids',))
        scope=d['scope']
        if scope not in ('list','notice'): raise Invalid('Geçersiz kapsam')
        ids=d.get('ids')
        if scope=='notice' and (not isinstance(ids,list) or not 1<=len(ids)<=20): raise Invalid('Bildirim kimliği gerekli')
        if ids is not None and (not isinstance(ids,list) or len(ids)>200): raise Invalid('Geçersiz kimlik listesi')
        wanted={uuid(i) for i in ids} if ids else None
        now=now or utcnow()
        with self.store.tx() as c:
            notes=self._notes(c)
            vis=[n['id'] for t,n,its in self._visible_published(notes,roles,now) if wanted is None or n['id'] in wanted]
            for nid in vis:
                if scope=='list': c.execute('INSERT INTO aidexa_people.release_note_reads(person_subject,note_id,read_at,notified_at) VALUES(%s,%s,clock_timestamp(),clock_timestamp()) ON CONFLICT (person_subject,note_id) DO UPDATE SET read_at=COALESCE(aidexa_people.release_note_reads.read_at,EXCLUDED.read_at),notified_at=COALESCE(aidexa_people.release_note_reads.notified_at,EXCLUDED.notified_at)',(sub,nid))
                else: c.execute('INSERT INTO aidexa_people.release_note_reads(person_subject,note_id,notified_at) VALUES(%s,%s,clock_timestamp()) ON CONFLICT (person_subject,note_id) DO UPDATE SET notified_at=COALESCE(aidexa_people.release_note_reads.notified_at,EXCLUDED.notified_at)',(sub,nid))
        return {'marked':len(vis)}

    # ---- yonetici ----
    def admin_list(self,now=None):
        now=now or utcnow()
        with self.store.tx() as c: notes=self._notes(c)
        out=[{**{k:n[k] for k in ('id','app_version','title','status','scheduled_at','published_at','version','created_by','updated_at')},'effective_status':effective_status(n['status'],n['scheduled_at'],now),
              'items':[{'id':i['id'],'kind':i['kind'],'text':i['body'],'module':i['module']} for i in n['items']]} for n in notes]
        return {'items':out,'running':self.running(),'modules':self.catalog.options(),'kinds':[{'key':k,'title':v} for k,v in KINDS.items()]}

    def put(self,actor,ident,d):
        shape(d,('appVersion','title','items','version'))
        ident=uuid(ident);ver=clean_version(d['appVersion']);title=text(d['title'],200);items=clean_items(d['items'],self.catalog)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            old=c.execute('SELECT version FROM aidexa_people.release_notes WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if old is None:
                if d['version'] is not None: raise Missing('Not bulunamadı')
                c.execute('INSERT INTO aidexa_people.release_notes(id,app_version,title,created_by) VALUES(%s,%s,%s,%s)',(ident,ver,title,actor))
                action='release.create';new=1
            else:
                if d['version'] is None or old['version']!=version(d['version']): raise Conflict('Not değişti. Güncel bilgiyi yeniden alın.')
                c.execute('UPDATE aidexa_people.release_notes SET app_version=%s,title=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(ver,title,ident))
                c.execute('DELETE FROM aidexa_people.release_note_items WHERE note_id=%s',(ident,))
                action='release.update';new=old['version']+1
            for i in items: c.execute('INSERT INTO aidexa_people.release_note_items(id,note_id,kind,body,module,sort_order) VALUES(%s,%s,%s,%s,%s,%s)',(uuid4(),ident,i['kind'],i['body'],i['module'],i['order']))
            self.store.audit(c,actor,str(ident),action)
            return {'id':ident,'version':new}

    def publish(self,actor,ident,d,now=None):
        """mode='now' hemen yayinlar; 'schedule' (at gerekli, gelecekte) zamanlar; 'draft' zamanlamayi iptal edip taslaga dondurur. Yayinlanmis not geri alinmaz."""
        shape(d,('mode','version'),('at',))
        ident=uuid(ident);mode=d['mode']
        if mode not in ('now','schedule','draft'): raise Invalid('Geçersiz yayın seçimi')
        now=now or utcnow()
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            old=c.execute('SELECT status,scheduled_at,version FROM aidexa_people.release_notes WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not old: raise Missing('Not bulunamadı')
            if old['version']!=version(d['version']): raise Conflict('Not değişti. Güncel bilgiyi yeniden alın.')
            eff=effective_status(old['status'],old['scheduled_at'],now)
            if eff=='published': raise Conflict('Bu not zaten yayınlandı')
            if mode=='draft':
                if old['status']!='scheduled': raise Conflict('Yalnız zamanlanmış not taslağa döndürülebilir')
                c.execute("UPDATE aidexa_people.release_notes SET status='draft',scheduled_at=NULL,version=version+1,updated_at=clock_timestamp() WHERE id=%s",(ident,))
                action='release.unschedule'
            else:
                if c.execute('SELECT 1 FROM aidexa_people.release_note_items WHERE note_id=%s LIMIT 1',(ident,)).fetchone() is None: raise Invalid('Yayınlamak için en az bir madde gerekli')
                if mode=='now':
                    c.execute("UPDATE aidexa_people.release_notes SET status='published',scheduled_at=NULL,published_at=clock_timestamp(),version=version+1,updated_at=clock_timestamp() WHERE id=%s",(ident,))
                    action='release.publish'
                else:
                    if 'at' not in d: raise Invalid('Yayın zamanı gerekli')
                    when=parse_when(d['at'])
                    if when<=now: raise Invalid('Yayın zamanı gelecekte olmalı')
                    c.execute("UPDATE aidexa_people.release_notes SET status='scheduled',scheduled_at=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s",(when,ident))
                    action='release.schedule'
            self.store.audit(c,actor,str(ident),action)
            return {'id':ident,'version':old['version']+1}

    def delete(self,actor,ident,d):
        """Yalniz taslak silinir (yayinlanmis/zamanlanmis not silinmez)."""
        shape(d,('version',));ident=uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            old=c.execute('SELECT status,version FROM aidexa_people.release_notes WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not old: raise Missing('Not bulunamadı')
            if old['version']!=version(d['version']): raise Conflict('Not değişti. Güncel bilgiyi yeniden alın.')
            if old['status']!='draft': raise Conflict('Yalnız taslak not silinebilir')
            c.execute('DELETE FROM aidexa_people.release_notes WHERE id=%s',(ident,))
            self.store.audit(c,actor,str(ident),'release.delete')
            return {'deleted':True}
