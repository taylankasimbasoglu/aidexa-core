"""EXA-121: Giriş-Çıkış. Elle kayıt ve geri alma, düzeltme talebi, fazla mesai talebi.

Kart cihazı ve mobil bağlantı yoktur: gün kaydı elle girilir ya da onaylı düzeltmeyle oluşur. Konum ve biyometrik veri
tutulmaz; destekleyici belge şifreli saklanır (giris_cikis_belge.py). İK yöneticisi kendi gün kaydını değiştiremez, kendi talebini sonuçlandıramaz; talep açabilir.
"""
import json
import re
from .db import uuid
from .domain import *
from .domain import TZ
from datetime import date, datetime, time, timedelta  # domain'deki time modülünü bilerek örter
from .ik_erisim import KENDI_KAYDI, KENDI_TALEBI


KINDS=('missing_out','wrong_in','wrong_out','no_record','overtime_out')
IN_KINDS=('wrong_in','no_record')
TOLERANCE=5  # kayıtlı fazla süre talepten en çok bu kadar dakika kısa olabilir
CHANGED='Kayıt siz açtıktan sonra değişti. Liste yenilendi, tekrar deneyin.'
LEAVE="r.status IN ('approved','completed')"


def clock(): return datetime.now(TZ)
def hm(t): return t.strftime('%H:%M') if t else None
def minute(t): return t.hour*60+t.minute
def at(v,message):
    if not isinstance(v,str) or not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d',v): raise Invalid(message)
    return time.fromisoformat(v)
def why(v,message):
    if not isinstance(v,str): raise Invalid('Geçersiz metin')
    v=text(re.sub(r'\s+',' ',v),500,False)
    if len(v)<10: raise Invalid(message)
    return v
def maybe(v): return version(v) if v is not None else None
def past(d,now,message):
    if d>now.date(): raise Invalid(message)
    return d
def open_period(d,now,message):
    if (d.year,d.month)!=(now.year,now.month): raise Invalid(message)


def entry_values(d,now):
    shape(d,('subject','day','in','out','night','reason','version'))
    o={'subject':subject(d['subject']),'day':past(day(d['day']),now,'Gelecek tarih için kayıt girilemez.'),'in':at(d['in'],'Giriş saatini kontrol edin.') if d['in'] is not None else None,
       'out':at(d['out'],'Çıkış saatini kontrol edin.') if d['out'] is not None else None,'night':boolean(d['night']),'version':maybe(d['version'])}
    open_period(o['day'],now,'Önceki dönem puantajı kapalı; düzeltme talebi açın.')
    if not o['in'] and not o['out']: raise Invalid('Giriş ya da çıkış saatinden en az biri girilmeli.')
    if o['day']==now.date():
        for k,ad in (('in','Giriş'),('out','Çıkış')):
            if o[k] and o[k]>now.time(): raise Invalid(f'{ad} saati şu andan ({hm(now)}) sonra olamaz.')
    o['reason']=why(d['reason'],'Gerekçe zorunlu; en az 10 karakter yazın.')
    return o

def correction_values(d,now):
    shape(d,('subject','day','kind','time','reason'))
    o={'subject':subject(d['subject']),'day':past(day(d['day']),now,'Gelecek tarih için düzeltme talebi açılamaz.'),'time':at(d['time'],'Doğru saati girin.')}
    if not isinstance(d['kind'],str) or d['kind'] not in KINDS: raise Invalid('Düzeltme türünü seçin.')
    if o['day']<now.date()-timedelta(days=366): raise Invalid('Bir yıldan eski kayıt için talep açılamaz.')
    if o['day']==now.date() and o['time']>now.time(): raise Invalid(f'Doğru saat şu andan ({hm(now)}) sonra olamaz.')
    return {**o,'kind':d['kind'],'reason':why(d['reason'],'Gerekçe en az 10 karakter olmalı.')}

def overtime_values(d,now):
    shape(d,('subject','day','minutes','reason','shift'));s=shape(d['shift'],('name','start','end','weekDays'))
    o={'subject':subject(d['subject']),'day':past(day(d['day']),now,'Gelecek tarih için talep açılamaz.')}
    open_period(o['day'],now,"Önceki dönem puantajı kapalı; İK'ya düzeltme talebiyle başvurun.")
    if type(d['minutes']) is not int or d['minutes']<30: raise Invalid('Süre en az 30 dakika olmalı.')
    if d['minutes']>480: raise Invalid('Süre en fazla 8 saat olabilir.')
    if d['minutes']%15: raise Invalid('Süre 15 dakikanın katı olmalı.')
    if type(s['weekDays']) is not int or not 1<=s['weekDays']<=6: raise Invalid('Geçersiz vardiya')
    return {**o,'minutes':d['minutes'],'reason':why(d['reason'],'Neden en az 10 karakter olmalı.'),'shift_name':text(s['name'],80),
            'shift_start':at(s['start'],'Geçersiz vardiya'),'shift_end':at(s['end'],'Geçersiz vardiya'),'week_days':s['weekDays']}

def decision(d,allowed):
    shape(d,('version','action'))
    if not isinstance(d['action'],str) or d['action'] not in allowed: raise Invalid('Geçersiz işlem')
    return version(d['version']),d['action']


def check(rec):
    if rec['in'] and rec['out'] and not rec['night'] and rec['out']<=rec['in']: raise Invalid(f"Çıkış, girişten sonra olmalı ({hm(rec['in'])}).")
    return rec
def packed(rec): return {'in':hm(rec['in']),'out':hm(rec['out']),'night':rec['night'],'source':rec['source']} if rec else None
def merged(rec,o):
    """Elle kayıt: girilmeyen saat eski kayıttan kalır."""
    return check({'in':o['in'] or (rec['in'] if rec else None),'out':o['out'] or (rec['out'] if rec else None),'night':o['night'],'source':'manual'})
def corrected(rec,kind,t):
    k='in' if kind in IN_KINDS else 'out'
    return check({**{'in':rec['in'] if rec else None,'out':rec['out'] if rec else None,'night':bool(rec and rec['night'])},k:t,'source':'correction'})

def day_off(d,week_days,holiday): return holiday or d.weekday()>=week_days
def extra(rec,start,end,off):
    """Kayıttaki fazla süre (dakika); giriş veya çıkış eksikse None. İş günü olmayan günde sürenin tamamı fazla mesaidir."""
    if not rec or not rec['in'] or not rec['out']: return None
    i,o=minute(rec['in']),minute(rec['out'])
    if o<=i: o+=1440
    if off: return o-i
    e=minute(end)+(1440 if end<=start else 0)
    return max(0,o-max(e,i))


class Attendance:
    def __init__(self,store): self.store=store
    def _holidays(self,first,last):
        from .calendar_service import CalendarService
        cal=CalendarService(self.store);L=[h for y in range(first.year,last.year+1) for h in cal.snapshot(now=date(y,1,1))['holidays'] if not h['half_day']]
        return sorted({x for h in L for n in range((h['ends']-h['starts']).days+1) if first<=(x:=h['starts']+timedelta(days=n))<=last})
    def _log(self,c,actor,action,sub,d,detail=''):
        self.store.audit(c,actor,sub,'attendance.'+action)
        c.execute('INSERT INTO aidexa_people.attendance_log(actor,action,subject,day,detail) VALUES(%s,%s,%s,%s,%s)',(actor,action,sub,d,detail))
    def _person(self,c,sub,d):
        """Kişi satırı kilitlenir: aynı kişinin gün kayıtları tek sıradan değişir."""
        p=self.store.lock(c,sub,staff=True)
        if p['start_date'] and d<p['start_date']: raise Invalid('Bu tarihte personel henüz işe başlamamıştı.')
    def _leave(self,c,sub,d,message):
        if c.execute(f'SELECT 1 FROM aidexa_people.leave_request r WHERE r.subject=%s AND {LEAVE} AND %s BETWEEN r.starts AND r.ends',(sub,d)).fetchone(): raise Conflict(message)
    def _day(self,c,sub,d): return c.execute('SELECT time_in AS "in",time_out AS "out",night,source,version FROM aidexa_people.attendance_day WHERE subject=%s AND day=%s FOR UPDATE',(sub,d)).fetchone()
    def _save(self,c,sub,d,rec):
        if rec is None: c.execute('DELETE FROM aidexa_people.attendance_day WHERE subject=%s AND day=%s',(sub,d));return
        c.execute('INSERT INTO aidexa_people.attendance_day(subject,day,time_in,time_out,night,source) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(subject,day) DO UPDATE SET time_in=excluded.time_in,time_out=excluded.time_out,night=excluded.night,source=excluded.source,version=attendance_day.version+1,updated_at=clock_timestamp()',
                  (sub,d,rec['in'],rec['out'],rec['night'],rec['source']))
    def _request(self,c,table,ident,v):
        """Kilit sırası her yerde aynıdır: önce kişi, sonra talep."""
        ident=uuid(ident);r=c.execute(f'SELECT subject,day FROM aidexa_people.{table} WHERE id=%s',(ident,)).fetchone()
        if not r: raise Missing('Talep bulunamadı')
        c.execute('SELECT 1 FROM aidexa_people.person WHERE subject=%s FOR UPDATE',(r['subject'],))
        r=c.execute(f'SELECT * FROM aidexa_people.{table} WHERE id=%s FOR UPDATE',(ident,)).fetchone()
        if r['version']!=v: raise Conflict(CHANGED)
        if r['status']!='pending': raise Conflict('Bu talep sonuçlanmış.')
        return r

    # ---- okuma
    def _days(self,c,first,last,sub=None):
        return [{'subject':r['subject'],'day':r['day'],'in':hm(r['time_in']),'out':hm(r['time_out']),'night':r['night'],'source':r['source'],'version':r['version']} for r in
                c.execute('SELECT * FROM aidexa_people.attendance_day WHERE day BETWEEN %s AND %s AND (%s::varchar IS NULL OR subject=%s) ORDER BY day,subject LIMIT 20000',(first,last,sub,sub)).fetchall()]
    def _leaves(self,c,first,last,sub=None):
        return c.execute(f'SELECT r.subject,r.starts,r.ends,r.kind FROM aidexa_people.leave_request r WHERE {LEAVE} AND r.starts<=%s AND r.ends>=%s AND (%s::varchar IS NULL OR r.subject=%s) ORDER BY r.starts LIMIT 5000',(last,first,sub,sub)).fetchall()
    def snapshot(self):
        now=clock().date();first=min(now.replace(day=1),now-timedelta(days=now.weekday()+7));hol=self._holidays(first,now+timedelta(days=7))
        name="concat_ws(' ',{0}.first_name,{0}.last_name) AS {1}"
        with self.store.tx() as c:
            people=[r['subject'] for r in c.execute("SELECT subject FROM aidexa_people.person WHERE active AND account_type='staff' LIMIT 5000").fetchall()]
            entries=c.execute('SELECT e.*,'+name.format('p','name')+','+name.format('a','by')+' FROM aidexa_people.attendance_entry e JOIN aidexa_people.person p ON p.subject=e.subject LEFT JOIN aidexa_people.person a ON a.subject=e.actor ORDER BY e.created_at DESC LIMIT 100').fetchall()
            reqs={t:c.execute('SELECT q.*,'+name.format('p','name')+','+name.format('a','by')+f" FROM aidexa_people.{t} q JOIN aidexa_people.person p ON p.subject=q.subject LEFT JOIN aidexa_people.person a ON a.subject=q.created_by ORDER BY (q.status='pending') DESC,q.created_at DESC LIMIT 200").fetchall()
                  for t in ('attendance_correction','overtime_request')}
            log=c.execute('SELECT l.action,l.day,l.detail,l.created_at AS at,'+name.format('p','name')+','+name.format('a','by')+' FROM aidexa_people.attendance_log l JOIN aidexa_people.person p ON p.subject=l.subject LEFT JOIN aidexa_people.person a ON a.subject=l.actor ORDER BY l.created_at DESC LIMIT 8').fetchall()
            days,leaves=self._days(c,first,now),self._leaves(c,first,now+timedelta(days=7))
            old={(r['subject'],r['day']):r for r in c.execute('SELECT d.subject,d.day,d.time_in AS "in",d.time_out AS "out" FROM aidexa_people.attendance_day d JOIN aidexa_people.overtime_request q ON q.subject=d.subject AND q.day=d.day').fetchall()}
        offs=set(hol)|(set(self._holidays(min(r['day'] for r in reqs['overtime_request']),first)) if any(r['day']<first for r in reqs['overtime_request']) else set())
        def ot(r):
            rec=old.get((r['subject'],r['day']));x=extra(rec,r['shift_start'],r['shift_end'],day_off(r['day'],r['week_days'],r['day'] in offs))
            return {**{k:r[k] for k in ('id','subject','name','day','minutes','reason','status','step','version','created_by','by')},'in':hm(rec['in']) if rec else None,'out':hm(rec['out']) if rec else None,'extra':x,'match':x is not None and x>=r['minutes']-TOLERANCE}
        return {'today':now,'from':first,'people':people,'days':days,'leaves':leaves,'holidays':hol,
                'entries':[{**{k:r[k] for k in ('id','subject','name','day','reason','by')},'in':hm(r['time_in']),'out':hm(r['time_out']),'old':r['old_day'],'at':r['created_at'],'undone':r['undone_at'] is not None} for r in entries],
                'corrections':[{**{k:r[k] for k in ('id','subject','name','day','kind','reason','status','step','version','by')},'time':hm(r['time_at']),'old':hm(r['old_time'])} for r in reqs['attendance_correction']],
                'overtime':[ot(r) for r in reqs['overtime_request']],'log':log}
    def week(self,sub,first):
        sub,first=subject(sub),day(first);last=first+timedelta(days=6)
        if first.weekday()!=0 or not date(2000,1,1)<=first<=clock().date(): raise Invalid('Geçersiz hafta')
        hol=self._holidays(first,last)
        with self.store.tx() as c: return {'days':self._days(c,first,last,sub),'leaves':self._leaves(c,first,last,sub),'holidays':hol}

    # ---- elle kayıt
    def put_entry(self,actor,ident,d,own=True):
        ident=uuid(ident);o=entry_values(d,clock());sub=o['subject']
        if not own and sub==actor: raise Forbidden(KENDI_KAYDI)
        with self.store.tx() as c:
            self._person(c,sub,o['day']);self._leave(c,sub,o['day'],'Bu personel o gün izinli görünüyor; önce izin kaydını düzeltin.')
            rec=self._day(c,sub,o['day'])
            if (rec['version'] if rec else None)!=o['version']: raise Conflict(CHANGED)
            new=merged(rec,o)
            if not c.execute('INSERT INTO aidexa_people.attendance_entry(id,subject,day,time_in,time_out,old_day,new_day,reason,actor) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO NOTHING RETURNING id',
                             (ident,sub,o['day'],o['in'],o['out'],json.dumps(packed(rec)) if rec else None,json.dumps(packed(new)),o['reason'],actor)).fetchone(): raise Conflict('Bu kayıt zaten eklenmiş.')
            self._save(c,sub,o['day'],new);self._log(c,actor,'entry.add',sub,o['day'],' / '.join(filter(None,('giriş '+hm(o['in']) if o['in'] else '','çıkış '+hm(o['out']) if o['out'] else ''))))
        return {'id':ident}
    def undo_entry(self,actor,ident,d,own=True):
        ident=uuid(ident);shape(d,('action',))
        if d['action']!='undo': raise Invalid('Geçersiz işlem')
        with self.store.tx() as c:
            r=c.execute('SELECT subject,day FROM aidexa_people.attendance_entry WHERE id=%s',(ident,)).fetchone()
            if not r: raise Missing('Kayıt bulunamadı')
            if not own and r['subject']==actor: raise Forbidden(KENDI_KAYDI)
            c.execute('SELECT 1 FROM aidexa_people.person WHERE subject=%s FOR UPDATE',(r['subject'],))
            r=c.execute('SELECT * FROM aidexa_people.attendance_entry WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if r['undone_at']: raise Conflict('Bu kayıt zaten geri alınmış.')
            if packed(self._day(c,r['subject'],r['day']))!=r['new_day']: raise Conflict('Bu günün kaydı sonradan yeniden değişti; önce sonraki değişikliği geri alın.')
            o=r['old_day'];self._save(c,r['subject'],r['day'],{**o,'in':time.fromisoformat(o['in']) if o['in'] else None,'out':time.fromisoformat(o['out']) if o['out'] else None} if o else None)
            c.execute('UPDATE aidexa_people.attendance_entry SET undone_by=%s,undone_at=clock_timestamp() WHERE id=%s',(actor,ident));self._log(c,actor,'entry.undo',r['subject'],r['day'])
        return {'id':ident}

    # ---- düzeltme talebi: birim yöneticisi onayı, İK onayı, kayıt düzelir
    def put_correction(self,actor,ident,d):
        ident=uuid(ident);o=correction_values(d,clock());sub=o['subject']
        with self.store.tx() as c:
            self._person(c,sub,o['day']);self._leave(c,sub,o['day'],'Bu personel bu tarihte izinli; önce İzin Takvimi kaydını düzeltin.')
            rec=self._day(c,sub,o['day']);corrected(rec,o['kind'],o['time'])
            if o['kind'] not in IN_KINDS and not (rec and rec['in']): raise Conflict('Bu gün için giriş kaydı yok; önce giriş saatini düzeltin.')
            if not c.execute('INSERT INTO aidexa_people.attendance_correction(id,subject,day,kind,time_at,old_time,reason,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id',
                             (ident,sub,o['day'],o['kind'],o['time'],rec['in' if o['kind'] in IN_KINDS else 'out'] if rec else None,o['reason'],actor)).fetchone(): raise Conflict('Bu kişi, tarih ve tür için açık bir düzeltme talebi var.')
            self._log(c,actor,'correction.open',sub,o['day'],hm(o['time']))
        return {'id':ident,'version':1}
    def act_correction(self,actor,ident,d,own=True):
        v,act=decision(d,('approve','reject'))
        with self.store.tx() as c:
            r=self._request(c,'attendance_correction',ident,v)
            if not own and r['subject']==actor: raise Forbidden(KENDI_TALEBI)
            done=act=='reject' or r['step']==2
            if act=='approve' and done:
                self._leave(c,r['subject'],r['day'],'Bu personel bu tarihte izinli; önce İzin Takvimi kaydını düzeltin.')
                try: self._save(c,r['subject'],r['day'],corrected(self._day(c,r['subject'],r['day']),r['kind'],r['time_at']))
                except Invalid as e: raise Conflict('Kayıt talepten sonra değişti. '+str(e)) from None
            self._decide(c,'attendance_correction',actor,r,act,done)
            self._log(c,actor,'correction.'+('reject' if act=='reject' else 'apply' if done else 'manager'),r['subject'],r['day'],hm(r['time_at']))
        return {'id':ident,'version':v+1}
    def _decide(self,c,table,actor,r,act,done):
        if done: c.execute(f'UPDATE aidexa_people.{table} SET status=%s,decided_by=%s,decided_at=clock_timestamp(),version=version+1 WHERE id=%s',({'approve':'approved','reject':'rejected','withdraw':'withdrawn'}[act],actor,r['id']))
        else: c.execute(f'UPDATE aidexa_people.{table} SET step=2,manager_by=%s,version=version+1 WHERE id=%s',(actor,r['id']))

    # ---- fazla mesai: birim amiri onayı, İK onayı; giriş-çıkış kaydıyla eşleşmeden onaylanamaz
    def put_overtime(self,actor,ident,d):
        ident=uuid(ident);o=overtime_values(d,clock());sub=o['subject']
        with self.store.tx() as c:
            self._person(c,sub,o['day'])
            if not c.execute('INSERT INTO aidexa_people.overtime_request(id,subject,day,minutes,reason,shift_name,shift_start,shift_end,week_days,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id',
                             (ident,sub,o['day'],o['minutes'],o['reason'],o['shift_name'],o['shift_start'],o['shift_end'],o['week_days'],actor)).fetchone(): raise Conflict('Bu personel için bu tarihte açık ya da onaylı talep var.')
            self._log(c,actor,'overtime.open',sub,o['day'],str(o['minutes']))
        return {'id':ident,'version':1}
    def act_overtime(self,actor,ident,d,own=True):
        v,act=decision(d,('approve','reject','withdraw'))
        with self.store.tx() as c: r=c.execute('SELECT day FROM aidexa_people.overtime_request WHERE id=%s',(uuid(ident),)).fetchone()
        if not r: raise Missing('Talep bulunamadı')
        holiday=bool(self._holidays(r['day'],r['day'])) if act=='approve' else False
        with self.store.tx() as c:
            r=self._request(c,'overtime_request',ident,v)
            if act=='withdraw':
                if r['created_by']!=actor: raise Forbidden('Talebi yalnız açan kişi geri çekebilir.')
                if r['step']!=1: raise Conflict('Birim amiri onayladıktan sonra talep geri çekilemez.')
            elif not own and r['subject']==actor: raise Forbidden(KENDI_TALEBI)
            if act=='approve':
                x=extra(self._day(c,r['subject'],r['day']),r['shift_start'],r['shift_end'],day_off(r['day'],r['week_days'],holiday))
                if x is None or x<r['minutes']-TOLERANCE: raise Conflict('Giriş-çıkış kaydı talep edilen süreyi karşılamıyor. Önce düzeltme talebi açın.')
            done=act!='approve' or r['step']==2;self._decide(c,'overtime_request',actor,r,act,done)
            self._log(c,actor,'overtime.'+('manager' if not done else act),r['subject'],r['day'],str(r['minutes']))
        return {'id':ident,'version':v+1}
