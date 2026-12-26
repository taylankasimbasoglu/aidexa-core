"""EXA-104 (onaylı prototip 24.12.2026): belge talebi. Personel ister, İK karşılar; teslim şeklini İK belirler.

Belge dosyası, kimlik numarası ve ücret bilgisi tutulmaz; yalnız talep, durum, teslim şekli ve İK notu tutulur.
"""
import re
from .db import uuid
from .domain import *
from .ik_erisim import KENDI_TALEBI
from .ik_ayar import acik_mi

NEEDS={'employment':'','payslip':'period','sgk':'','salary':'institution'}
DELIVERY=('pdf','signed','post')
OPEN=('received','preparing')
FROM={'prepare':('received',),'deliver':OPEN,'reject':OPEN}
TO={'prepare':'preparing','deliver':'delivered','reject':'rejected'}
FIELDS='id,kind,period,institution,reason,status,delivery,note,version,created_at,updated_at'


def new_values(d,now=None):
    shape(d,('kind','period','institution','reason'));now=now or today()
    kind=d['kind']
    if not isinstance(kind,str) or kind not in NEEDS: raise Invalid('Belge türünü seçin')
    need=NEEDS[kind];period=institution=None
    if need=='period':
        period=d['period']
        if not isinstance(period,str) or not re.fullmatch(r'[0-9]{4}-(0[1-9]|1[0-2])',period): raise Invalid('Bordro dönemini seçin')
        if not f'{now.year-10:04d}-01'<=period<f'{now.year:04d}-{now.month:02d}': raise Invalid('Yalnız kapanmış dönem seçilebilir')
    elif d['period'] is not None: raise Invalid('Dönem yalnız bordro için seçilir')
    if need=='institution':
        institution=text(d['institution'],160)
        if len(institution)<3: raise Invalid('Yazının verileceği kurumu yazın')
    elif d['institution'] is not None: raise Invalid('Kurum yalnız maaş yazısı için yazılır')
    reason=text(d['reason'],200)
    if len(reason)<10: raise Invalid('Gerekçe en az 10 karakter olmalı')
    return kind,period,institution or '',reason


def out(r): return dict(r,id=str(r['id']),created_at=r['created_at'].isoformat(),updated_at=r['updated_at'].isoformat())


class DocumentRequests:
    def __init__(self,store): self.store=store
    def create(self,sub,ident,d):
        ident=uuid(ident);vals=new_values(d)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)  # kişi kilidi: aynı anda gelen iki istek ikinci kaydı açamaz
            acik_mi(c,'belge',vals[0])
            if c.execute("SELECT 1 FROM aidexa_people.document_request WHERE subject=%s AND kind=%s AND period IS NOT DISTINCT FROM %s AND lower(institution)=lower(%s) AND status IN ('received','preparing')",(sub,*vals[:3])).fetchone(): raise Conflict('Aynı belge için açık bir talebiniz var; sonuçlanmasını bekleyin')
            r=c.execute(f'INSERT INTO aidexa_people.document_request(id,subject,kind,period,institution,reason) VALUES(%s,%s,%s,%s,%s,%s) RETURNING {FIELDS}',(ident,sub,*vals)).fetchone()
            self.store.audit(c,sub,sub,'document.request');self.store.bump(c,sub);return out(r)
    def mine(self,sub):
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            return {'items':[out(r) for r in c.execute(f'SELECT {FIELDS} FROM aidexa_people.document_request WHERE subject=%s ORDER BY created_at DESC,id LIMIT 50',(sub,)).fetchall()]}
    def cancel(self,sub,ident,d):
        shape(d,('version',));v=version(d['version']);ident=uuid(ident)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            r=c.execute('SELECT status,version FROM aidexa_people.document_request WHERE id=%s AND subject=%s FOR UPDATE',(ident,sub)).fetchone()
            if not r: raise Missing('Belge talebi bulunamadı')
            if r['version']!=v or r['status']!='received': raise Conflict('Talep artık iptal edilemez')
            c.execute("UPDATE aidexa_people.document_request SET status='cancelled',version=version+1,updated_at=clock_timestamp() WHERE id=%s",(ident,))
            self.store.audit(c,sub,sub,'document.cancel');self.store.bump(c,sub);return {'id':str(ident),'status':'cancelled'}
    def queue(self):
        """Açık talepler ve son 30 günde sonuçlananlar; açıklar eskiden yeniye önce gelir."""
        cols=','.join('r.'+x for x in FIELDS.split(','))
        with self.store.tx() as c:
            rows=c.execute(f"SELECT {cols},r.subject,p.first_name,p.last_name,u.name AS unit FROM aidexa_people.document_request r JOIN aidexa_people.person p ON p.subject=r.subject LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE r.status IN ('received','preparing') OR (r.status IN ('delivered','rejected') AND r.updated_at>clock_timestamp()-interval '30 days') ORDER BY (r.status IN ('received','preparing')) DESC,CASE WHEN r.status IN ('received','preparing') THEN r.created_at END,r.updated_at DESC LIMIT 500").fetchall()
        return {'items':[out(r) for r in rows]}
    def decide(self,actor,ident,d,own=True):
        # own=False: İK yöneticisi kendi talebini sonuçlandıramaz (EXA-121).
        shape(d,('version','action','delivery','note'));v=version(d['version']);ident=uuid(ident);act=d['action']
        if not isinstance(act,str) or act not in TO: raise Invalid('Geçersiz işlem')
        if (act=='deliver')!=(d['delivery'] is not None) or (act=='deliver' and d['delivery'] not in DELIVERY): raise Invalid('Teslim şeklini seçin')
        if act=='reject' and not d['note']: raise Invalid('Ret nedenini yazın')
        note=text(d['note'],300) if d['note'] else ''
        with self.store.tx() as c:
            # Kilit sırası personel yollarıyla aynıdır: önce kişi, sonra talep.
            r=c.execute('SELECT subject FROM aidexa_people.document_request WHERE id=%s',(ident,)).fetchone()
            if not r: raise Missing('Belge talebi bulunamadı')
            sub=r['subject']
            if not own and sub==actor: raise Forbidden(KENDI_TALEBI)
            c.execute('SELECT 1 FROM aidexa_people.person WHERE subject=%s FOR UPDATE',(sub,))  # ayrılan personelin belgesi de karşılanır
            r=c.execute('SELECT status,version FROM aidexa_people.document_request WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if r['version']!=v or r['status'] not in FROM[act]: raise Conflict('Talep güncellendi')
            c.execute('UPDATE aidexa_people.document_request SET status=%s,delivery=%s,note=%s,decided_by=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(TO[act],d['delivery'],note,actor,ident))
            self.store.audit(c,actor,sub,'document.'+act);self.store.bump(c,sub);return {'id':str(ident),'status':TO[act]}
