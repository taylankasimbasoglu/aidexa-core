"""EXA-121: izin dışı vekalet kaydı ve izin talebindeki vekillerin ortak listesi.

Vekalet varsayılan olarak hiçbir yetki devretmez. Vekile geçecek yetkiler yalnız Admin › Roller ve yetkiler › Vekalet'te seçilir (A-266, A-270; yetki.py);
burada yalnız sonuç okunur. staff_delegation_duty tablosu artık okunmaz ve yazılmaz. İzin kaynaklı vekalet izin talebinden okunur,
buradan değiştirilemez. İK yöneticisi kendisinin vekil eden ya da vekil olduğu kaydı açamaz, iptal edemez.
"""
from .db import uuid
from .domain import *
from .hr_definitions import rule
from .ik_erisim import KENDI_KAYDI

REASONS=('assignment','other')


def new_values(d,now=None):
    shape(d,('principal','deputy','reason','starts','ends'));p,v=subject(d['principal']),subject(d['deputy'])
    if p==v: raise Invalid('Vekil eden ile vekil aynı kişi olamaz')
    if not isinstance(d['reason'],str) or d['reason'] not in REASONS: raise Invalid('Nedeni seçin')
    a,b=day(d['starts']),day(d['ends']);now=now or today()
    if b<a: raise Invalid('Bitiş tarihi başlangıçtan önce olamaz')
    if b<now: raise Invalid('Bitiş tarihi geçmişte olamaz')
    if (b-a).days>365: raise Invalid('Vekalet en çok 366 gün olabilir')
    return p,v,d['reason'],a,b


class Delegations:
    def __init__(self,store,adlar=None): self.store=store;self.adlar=adlar or {}  # yetki anahtarı -> ad (Yetki.adlar)
    def listing(self):
        with self.store.tx() as c:
            own=c.execute("SELECT d.id,d.principal,d.deputy,d.reason,d.starts,d.ends,d.status,d.cancel_reason,d.version,d.created_at,d.updated_at,p.first_name AS by_first,p.last_name AS by_last FROM aidexa_people.staff_delegation d LEFT JOIN aidexa_people.person p ON p.subject=d.created_by ORDER BY d.starts DESC,d.id LIMIT 2000").fetchall()
            leave=c.execute("SELECT id,subject AS principal,deputy,starts,ends,status,manager_status,created_at,updated_at FROM aidexa_people.leave_request WHERE deputy IS NOT NULL ORDER BY starts DESC,id LIMIT 2000").fetchall()
            secim={(r['source'],str(r['ref'])):r for r in c.execute('SELECT source,ref,principal,deputy,items FROM aidexa_people.vekalet_yetki').fetchall()}
        def row(r,source):
            z=secim.get((source,str(r['id'])));z=z if z and (z['principal'],z['deputy'])==(r['principal'],r['deputy']) else None  # vekil değiştiyse eski seçim geçmez
            return dict(r,permissions=[self.adlar.get(x,x) for x in z['items']] if z else None,id=str(r['id']),source=source,starts=r['starts'].isoformat(),ends=r['ends'].isoformat(),created_at=r['created_at'].isoformat(),updated_at=r['updated_at'].isoformat())
        return {'today':today().isoformat(),'items':[row(r,'manual') for r in own]+[row(r,'leave') for r in leave]}
    def create(self,actor,ident,d,own=True):
        ident=uuid(ident);p,v,reason,a,b=new_values(d)
        if not own and actor in (p,v): raise Forbidden(KENDI_KAYDI)
        with self.store.tx() as c:
            for s in sorted((p,v)): self.store.lock(c,s,staff=True)  # sabit sıra: karşılıklı iki kayıt kilitlenmez
            k=rule(c)
            if (b-a).days+1>k['maxDays'] and not k['overLimit']: raise Invalid(f"Vekalet en çok {k['maxDays']} gün olabilir")
            if c.execute("SELECT 1 FROM aidexa_people.staff_delegation WHERE principal=%(p)s AND status='active' AND starts<=%(b)s AND ends>=%(a)s UNION ALL SELECT 1 FROM aidexa_people.leave_request WHERE subject=%(p)s AND deputy IS NOT NULL AND status IN ('pending','approved') AND starts<=%(b)s AND ends>=%(a)s LIMIT 1",{'p':p,'a':a,'b':b}).fetchone(): raise Conflict('Bu kişinin seçilen tarihlerde başka vekili var')
            if c.execute("SELECT 1 FROM aidexa_people.staff_delegation WHERE deputy=%(p)s AND status='active' AND starts<=%(b)s AND ends>=%(a)s UNION ALL SELECT 1 FROM aidexa_people.leave_request WHERE deputy=%(p)s AND status='approved' AND starts<=%(b)s AND ends>=%(a)s LIMIT 1",{'p':p,'a':a,'b':b}).fetchone(): raise Conflict('Bu kişi seçilen tarihlerde başkasının vekili; vekil yeniden vekil gösteremez')
            if c.execute("SELECT 1 FROM aidexa_people.leave_request WHERE subject=%s AND status='approved' AND starts<=%s AND ends>=%s LIMIT 1",(v,b,a)).fetchone(): raise Conflict('Seçilen vekil bu tarihlerde izinli')
            r=c.execute('INSERT INTO aidexa_people.staff_delegation(id,principal,deputy,reason,starts,ends,created_by) VALUES(%s,%s,%s,%s,%s,%s,(SELECT subject FROM aidexa_people.person WHERE subject=%s)) RETURNING version',(ident,p,v,reason,a,b,actor)).fetchone()
            self.store.audit(c,actor,p,'delegation.create')
        return {'id':str(ident),'version':r['version']}
    def cancel(self,actor,ident,d,own=True):
        shape(d,('version','reason'));ver=version(d['version']);note=text(d['reason'],300);ident=uuid(ident)
        if len(note)<5: raise Invalid('İptal gerekçesi en az 5 karakter olmalı')
        with self.store.tx() as c:
            r=c.execute('SELECT principal,deputy,status,version FROM aidexa_people.staff_delegation WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not r: raise Missing('Vekalet kaydı bulunamadı')
            if not own and actor in (r['principal'],r['deputy']): raise Forbidden(KENDI_KAYDI)
            if r['version']!=ver or r['status']!='active': raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın')
            c.execute("UPDATE aidexa_people.staff_delegation SET status='cancelled',cancel_reason=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s",(note,ident))
            self.store.audit(c,actor,r['principal'],'delegation.cancel')
        return {'id':str(ident),'status':'cancelled'}
