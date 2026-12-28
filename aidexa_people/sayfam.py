"""EXA-121 (iş 85): Benim Sayfam'ın kişinin kendisine açılan kalan kayıtları ve birim amirinin etkinlik girişi.

Yalnız ekranda yazan alanlar döner. Başkasının izninde tür yazılmaz ve yalnız kendi birimindekiler görünür; belge dosyası ve sağlık bilgisi
bu yoldan hiç okunmaz. Etkinlik mevcut takvim kaydıdır: amir yalnız kendi ekibinin birimleri için ekler, yalnız kendi eklediğini değiştirir.
"""
from .benim import chain
from .calendar_service import revoke
from .db import uuid
from .domain import *
from .personnel import Personnel
from datetime import date,time,timedelta  # domain'in * aktarımından sonra: 'time' orada modüldür

CATEGORIES=('egitim','toplanti','sosyal','isg','resmi')
REMIND=('hafta','gun','saat')
LEAVE_DAYS=30
MANAGER_ONLY='Etkinliği yalnız birim amiri, kendi ekibinin birimleri için ekleyebilir'


def _time(v):
    try:
        if not isinstance(v,str) or len(v)!=5: raise ValueError
        return time.fromisoformat(v)
    except ValueError: raise Invalid('Saat geçersiz') from None

def event_values(d):
    """(başlık, gün, başlangıç, bitiş, yer, kategori, birimler, hatırlatma, açıklama)"""
    shape(d,('version','title','date','start','end','place','category','units','remind','note'))
    g=day(d['date'])
    if not today()<=g<=date(2100,12,31): raise Invalid('Etkinlik tarihi bugünden önce olamaz')
    if (d['start'] is None)!=(d['end'] is None): raise Invalid('Başlangıç ve bitiş saati birlikte yazılır')
    a,b=(None,None) if d['start'] is None else (_time(d['start']),_time(d['end']))
    if a is not None and b<=a: raise Invalid('Bitiş saati başlangıçtan sonra olmalı')
    if d['category'] not in CATEGORIES: raise Invalid('Kategori seçin')
    if not isinstance(d['units'],list) or not 1<=len(d['units'])<=60: raise Invalid('En az bir birim seçin')
    if not isinstance(d['remind'],list) or any(not isinstance(x,str) or x not in REMIND for x in d['remind']) or len(set(d['remind']))!=len(d['remind']): raise Invalid('Hatırlatma seçimi geçersiz')
    if d['version'] is not None: version(d['version'])
    return text(d['title'],180),g,a,b,text(d['place'],160),d['category'],sorted({str(uuid(x)) for x in d['units']}),[x for x in REMIND if x in d['remind']],text(d['note'],500,False)

def headcount(units,people):
    """Kök birimin altındaki ana birimlere göre aktif personel sayısı; en çok 9 dilim, kalanı 'Diğer'."""
    n={}
    for u in people:
        yol=[]
        while u in units and u not in yol: yol.append(u);u=units[u]['parent_id']
        ad=units[yol[-2] if len(yol)>1 else yol[-1]]['name'] if yol else 'Birimi yok'
        n[ad]=n.get(ad,0)+1
    l=sorted(n.items(),key=lambda x:(-x[1],x[0]))
    return [{'name':a,'count':s} for a,s in (l if len(l)<=9 else l[:8]+[('Diğer',sum(s for _,s in l[8:]))])]


class OwnPage:
    def __init__(self,store): self.store=store;self.people=Personnel(store)
    def _managed(self,c,sub):
        """Amirin etkinlik açabileceği birimler: doğrudan ekibinin birimleri ve onların alt birimleri. Ekibi yoksa boş."""
        people,units,_,links=self.people._graph(c)
        own={p['unit_id'] for p in people if p['active'] and links.get(p['subject'],{}).get('manager')==sub and p['unit_id'] in units}
        while True:
            alt={i for i,u in units.items() if u['parent_id'] in own}-own
            if not alt: break
            own|=alt
        return {str(r['id']):r['name'] for r in c.execute('SELECT id,name FROM aidexa_people.units WHERE active AND id=ANY(%s)',(list(own),)).fetchall()}
    def mine(self,sub):
        now=today()
        with self.store.tx() as c:
            me=self.store.lock(c,sub,staff=True)
            deputy=c.execute("""SELECT p.first_name,p.last_name,x.starts,x.ends,x.pending FROM (
                SELECT subject AS who,starts,ends,status='pending' AS pending FROM aidexa_people.leave_request WHERE deputy=%s AND status IN ('pending','approved') AND ends>=%s
                UNION ALL SELECT principal,starts,ends,false FROM aidexa_people.staff_delegation WHERE deputy=%s AND status='active' AND ends>=%s) x JOIN aidexa_people.person p ON p.subject=x.who ORDER BY x.starts LIMIT 50""",(sub,now,sub,now)).fetchall()
            leaves=c.execute("""SELECT p.first_name,p.last_name,p.title,r.starts,r.ends,r.requested AS days FROM aidexa_people.leave_request r JOIN aidexa_people.person p ON p.subject=r.subject
                WHERE p.unit_id=%s AND p.subject<>%s AND p.active AND r.status='approved' AND r.ends>=%s AND r.starts<=%s ORDER BY r.starts,p.first_name LIMIT 20""",(me['unit_id'],sub,now,now+timedelta(days=LEAVE_DAYS))).fetchall()
            units={u['id']:u for u in c.execute('SELECT id,parent_id,name FROM aidexa_people.units').fetchall()}
            staff=[r['unit_id'] for r in c.execute("SELECT unit_id FROM aidexa_people.person WHERE active AND account_type='staff'").fetchall()]
            contact=c.execute('SELECT work_email,extension,corporate_line,mobile FROM aidexa_people.person_detail WHERE subject=%s',(sub,)).fetchone()
            yer=chain(c,sub);unvan={str(r['title_id']) for r in c.execute('SELECT title_id FROM aidexa_people.person_titles WHERE person_subject=%s',(sub,)).fetchall()}
            rules=[]
            for r in c.execute("SELECT id,data FROM aidexa_people.hr_record WHERE kind='dtalimat' AND (data->>'on')::boolean ORDER BY sort,id").fetchall():
                d=r['data'];h=d['hedef']
                if h['tum'] or yer&set(h['birimler']+h['loks']) or unvan&set(h['unvanlar']) or sub in h['kisiler']:
                    rules.append({'id':str(r['id']),'kind':d['tur'],'name':d['ad'],'version':d['surum'],'published':d['yayin'],'all':h['tum']})
            notes=c.execute("SELECT n.request,n.note,n.version FROM aidexa_people.leave_note n JOIN aidexa_people.leave_request r ON r.id=n.request WHERE r.subject=%s OR (r.manager=%s AND r.manager_status='pending' AND r.status='pending')",(sub,sub)).fetchall()
            managed=self._managed(c,sub)
            own=c.execute("SELECT id,version,audience_units FROM aidexa_people.calendar_entry WHERE created_by=%s AND active AND ends>=%s AND cardinality(audience_subjects)=0",(sub,now)).fetchall()
        name=lambda r:(r.pop('first_name')+' '+r.pop('last_name')).strip()
        return {'deputyOf':[{'name':name(r),**r} for r in deputy],'leaves':[{'name':name(r),**r} for r in leaves],'units':headcount(units,staff),'total':len(staff),
                'contact':contact or {k:'' for k in ('work_email','extension','corporate_line','mobile')},'rules':rules,'leaveNotes':{str(r['request']):{'note':r['note'],'version':r['version']} for r in notes},
                'events':{'units':sorted(({'id':i,'name':n} for i,n in managed.items()),key=lambda x:x['name']),'own':[{'id':str(r['id']),'version':r['version'],'units':[str(x) for x in r['audience_units']]} for r in own]}}
    def put_leave_note(self,sub,ident,d,hr=False):
        """Kişi kendi bekleyen talebine, İK personel adına girdiği talebe açıklama yazar; talep sonuçlanınca değişmez."""
        shape(d,('version','note'));ident=uuid(ident);v=None if d['version'] is None else version(d['version']);note=text(d['note'],500)
        with self.store.tx() as c:
            r=c.execute('SELECT subject,status FROM aidexa_people.leave_request WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not r or r['subject']!=sub and not hr: raise Missing('İzin talebi bulunamadı')
            if r['status']!='pending': raise Conflict('Sonuçlanan talebin açıklaması değiştirilemez')
            old=c.execute('SELECT version FROM aidexa_people.leave_note WHERE request=%s',(ident,)).fetchone()
            if (old['version'] if old else None)!=v: raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın')
            n=c.execute('INSERT INTO aidexa_people.leave_note(request,note) VALUES(%s,%s) ON CONFLICT(request) DO UPDATE SET note=EXCLUDED.note,version=aidexa_people.leave_note.version+1,updated_at=clock_timestamp() RETURNING version',(ident,note)).fetchone()['version']
            self.store.audit(c,sub,str(ident),'leave.note')
        return {'version':n}
    def _event(self,c,sub,ident,v):
        self.store.lock(c,sub,staff=True);c.execute('SELECT pg_advisory_xact_lock(8216005)')
        old=c.execute('SELECT * FROM aidexa_people.calendar_entry WHERE id=%s FOR UPDATE',(ident,)).fetchone()
        if old and old['created_by']!=sub: raise Forbidden('Yalnız kendi eklediğiniz etkinliği değiştirebilirsiniz')
        if (old['version'] if old and old['active'] else None)!=v: raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın')
        return old
    def put_event(self,sub,ident,d):
        title,g,a,b,place,cat,units,remind,note=event_values(d);ident=uuid(ident)
        with self.store.tx() as c:
            old=self._event(c,sub,ident,d['version']);ok=self._managed(c,sub)
            if not set(units)<=set(ok): raise Forbidden(MANAGER_ONLY)
            if old and not old['active']: raise Conflict('Silinmiş etkinlik yeniden açılamaz')
            row=dict(kind='event',title=title,starts=g,ends=g,half_day=False,source='Birim etkinliği',active=True,audience_units=units,include_descendants=False,start_time=a,end_time=b,place=place,category=cat,remind=remind,note=note,created_by=sub)
            cols=list(row);ph={k:'%s::uuid[]' if k=='audience_units' else '%s' for k in cols}
            c.execute(f"INSERT INTO aidexa_people.calendar_entry(id,{','.join(cols)}) VALUES(%s,{','.join(ph[k] for k in cols)}) ON CONFLICT(id) DO UPDATE SET "+','.join(f'{k}=EXCLUDED.{k}' for k in cols)+',version=aidexa_people.calendar_entry.version+1',(ident,*row.values()))
            if old: revoke(c,[old])  # tarihi ya da kitlesi değişen etkinliğin bildirimi yeniden üretilir
            self.store.audit(c,sub,str(ident),'calendar.own.'+('update' if old else 'add'))
        return {'id':ident}
    def delete_event(self,sub,ident,d):
        shape(d,('version',));ident=uuid(ident)
        with self.store.tx() as c:
            old=self._event(c,sub,ident,version(d['version']))
            c.execute('UPDATE aidexa_people.calendar_entry SET active=false,version=version+1 WHERE id=%s',(ident,));revoke(c,[old])
            self.store.audit(c,sub,str(ident),'calendar.own.delete')
        return {'removed':True}
