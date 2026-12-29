"""A-37: Toplu egitim girisi. Bir oturum = tek egitim + tarih araligi + katilimci listesi. 'Kaydet ve dosyalara aktar' tek islemde (transaction) oturumu ve
katilan/kismen katilan her katilimcinin learning_record (tamamlandi) kaydini olusturur; katilmayan icin kayit acilmaz. Oturum sonradan duzenlenince bagli kayitlar
guncellenir; katilimci cikarilinca kaydi pasiflenir (silinmez). Yalniz yonetici (admin+MFA) cagirir; her yazma denetim kaydi uretir."""
import calendar,re
from datetime import date
from decimal import Decimal, InvalidOperation
from uuid import uuid4, UUID
from .domain import Invalid, Conflict, Missing, shape, text, day, today, boolean, version, REGISTRY_RE
from .db import uuid
from .titles import tr_sort_key
from .development import bounded_day, integer
from .o_gunku import onceki, o_gun

ATTENDANCE=('attended','absent','partial')
MAX_PARTICIPANTS=500
LOCK=8216005
SUBJECT_RE=re.compile(r'[A-Za-z0-9_-]{1,128}')

def hours_value(v,label):
    if isinstance(v,bool) or not isinstance(v,(int,float,str)): raise Invalid(label+' geçersiz')
    try: d=Decimal(str(v).strip().replace(',','.'))
    except InvalidOperation: raise Invalid(label+' geçersiz') from None
    if not d.is_finite() or not 0<d<=1000 or d.as_tuple().exponent<-2: raise Invalid(label+' 0’dan büyük, en fazla 1000 saat ve en çok 2 ondalık basamaklı olmalı')
    return d

def add_months(d,n):
    m=d.month-1+n;y=d.year+m//12;m=m%12+1
    return date(y,m,min(d.day,calendar.monthrange(y,m)[1]))

def clean(d,now=None):
    """Oturum ve katilimci alanlarini dogrular; veritabanina dokunmaz."""
    now=now or today()
    shape(d,('trainingId','started','ended','hours','trainer','venueType','venue','certificateGiven','validityMonths','description','participants','version'),('trainerSubject',))
    started=bounded_day(d['started']);ended=bounded_day(d['ended'])
    if ended<started: raise Invalid('Bitiş tarihi başlangıç tarihinden önce olamaz')
    if ended>now: raise Invalid('Bitiş tarihi gelecekte olamaz; kayıtlar “tamamlandı” olarak açılır')
    total=hours_value(d['hours'],'Eğitim süresi')
    if d['venueType'] not in ('place','online'): raise Invalid('Yer türü geçersiz')
    venue=text(d['venue'],200,d['venueType']=='place')
    cert=boolean(d['certificateGiven'])
    months=d['validityMonths']
    if months is not None:
        months=integer(months,1,600)
        if not cert: raise Invalid('Sertifika verilmeyen eğitimde geçerlilik süresi girilemez')
    ic=d.get('trainerSubject')  # A-280: kurum ici egitmen; adi kayitta personel kartindan yazilir
    if ic is not None and (not isinstance(ic,str) or not SUBJECT_RE.fullmatch(ic)): raise Invalid('Eğitmen geçersiz; personel listesinden seçin')
    parts=d['participants']
    if not isinstance(parts,list) or not 1<=len(parts)<=MAX_PARTICIPANTS: raise Invalid('Katılımcı sayısı 1–%d arasında olmalı'%MAX_PARTICIPANTS)
    out=[];seen=set()
    for p in parts:
        if not isinstance(p,dict): raise Invalid('Katılımcı geçersiz')
        shape(p,('subject','attendance'),('hours','certNo','score'))
        sub=p['subject']
        if not isinstance(sub,str) or not SUBJECT_RE.fullmatch(sub): raise Invalid('Geçersiz kullanıcı kimliği')
        if sub in seen: raise Invalid('Aynı personel listede iki kez olamaz')
        seen.add(sub)
        att=p['attendance']
        if att not in ATTENDANCE: raise Invalid('Katılım durumu geçersiz')
        cno=text(p.get('certNo') or '',180,False);score=p.get('score')
        if att=='absent':
            if p.get('hours') not in (None,0,'0','') or cno or score is not None: raise Invalid('Katılmayan personel için süre, sertifika numarası veya puan girilemez')
            hrs=Decimal(0)
        else:
            raw=p.get('hours')
            if raw in (None,''):
                if att=='partial': raise Invalid('Kısmen katılanlar için katıldığı süreyi girin')
                hrs=total
            else:
                hrs=hours_value(raw,'Katılım süresi')
                if hrs>total: raise Invalid('Katılım süresi eğitim süresinden fazla olamaz')
        if cno and not cert: raise Invalid('Sertifika verilmeyen eğitimde sertifika numarası girilemez')
        if score is not None: score=integer(score,0,100)
        out.append(dict(subject=sub,attendance=att,hours=hrs,cert_no=cno,score=score))
    return dict(training_id=uuid(d['trainingId']),started=started,ended=ended,hours=total,trainer=text(d['trainer'],180,ic is None),trainer_subject=ic,venue_type=d['venueType'],venue=venue,certificate_given=cert,
                validity_months=months,description=text(d['description'],1000,False),participants=out)

def record_values(s,p,ref,name):
    """Katilimci icin learning_record alanlari: tamamlandi, bitis tarihi tamamlanma tarihi, sure dakikaya cevrilir, sertifika/geçerlilik, kanit = oturum referansi."""
    cert=p['cert_no'] if s['certificate_given'] else ''
    expires=add_months(s['ended'],s['validity_months']) if cert and s['validity_months'] else None
    evidence='Eğitim oturumu '+ref+(' · puan '+str(p['score']) if p['score'] is not None else '')
    return dict(title=name,provider=s['trainer'],status='completed',started=s['started'],completed=s['ended'],minutes=int((p['hours']*60).to_integral_value()),certificate_ref=cert,expires=expires,evidence=evidence)

def flt(x): return None if x is None else float(x)

class TrainingSessions:
    def __init__(self,store): self.store=store

    # ---- yazma ----
    def put(self,actor,ident,d):
        ident=uuid(ident);s=clean(d);ver=None if d['version'] is None else version(d['version'])
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            old=c.execute('SELECT * FROM aidexa_people.training_sessions WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if old and old['version']!=ver: raise Conflict('Oturum değişti; yeniden yükleyin')
            if not old and ver is not None: raise Conflict('Oturum bulunamadı; yeniden yükleyin')
            tr=c.execute('SELECT id,name,active,merged_into FROM aidexa_people.trainings WHERE id=%s FOR SHARE',(s['training_id'],)).fetchone()
            if not tr or tr['merged_into'] or (not tr['active'] and not (old and old['training_id']==tr['id'])): raise Invalid('Geçersiz veya pasif eğitim; listeden eğitim seçin')
            if s['trainer_subject']:
                e=c.execute('SELECT first_name,last_name,active,account_type FROM aidexa_people.person WHERE subject=%s FOR SHARE',(s['trainer_subject'],)).fetchone()
                if not e or (not (old and old['trainer_subject']==s['trainer_subject']) and (not e['active'] or e['account_type']!='staff')): raise Invalid('Kurum içi eğitmen aktif personel olmalı; listeden seçin')
                s['trainer']=(e['first_name']+' '+e['last_name']).strip()[:180]
            existing={r['subject']:r for r in c.execute('SELECT * FROM aidexa_people.training_participants WHERE session_id=%s',(ident,)).fetchall()} if old else {}
            incoming={p['subject']:p for p in s['participants']}
            removed=sorted(k for k,v in existing.items() if v['active'] and k not in incoming)
            affected=sorted(set(incoming)|set(removed))
            people={r['subject']:r for r in c.execute('SELECT subject,active,account_type FROM aidexa_people.person WHERE subject=ANY(%s) ORDER BY subject FOR UPDATE',(affected,)).fetchall()}
            for sub in incoming:
                p=people.get(sub)
                if not p: raise Invalid('Personel kaydı bulunamadı')
                if not (existing.get(sub) and existing[sub]['active']) and (not p['active'] or p['account_type']!='staff'): raise Invalid('Yalnız aktif personel katılımcı olabilir')
            if old:
                ref=old['ref']
                c.execute('UPDATE aidexa_people.training_sessions SET training_id=%s,started=%s,ended=%s,hours=%s,trainer=%s,trainer_subject=%s,venue_type=%s,venue=%s,certificate_given=%s,validity_months=%s,description=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',
                          (s['training_id'],s['started'],s['ended'],s['hours'],s['trainer'],s['trainer_subject'],s['venue_type'],s['venue'],s['certificate_given'],s['validity_months'],s['description'],ident))
                new_version=old['version']+1
            else:
                year=today().year
                n=c.execute("SELECT COALESCE(max(substring(ref from 9)::int),0)+1 AS n FROM aidexa_people.training_sessions WHERE ref LIKE %s",('EG-%d-%%'%year,)).fetchone()['n']
                ref='EG-%d-%04d'%(year,n);new_version=1
                c.execute('INSERT INTO aidexa_people.training_sessions(id,ref,training_id,started,ended,hours,trainer,trainer_subject,venue_type,venue,certificate_given,validity_months,description,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                          (ident,ref,s['training_id'],s['started'],s['ended'],s['hours'],s['trainer'],s['trainer_subject'],s['venue_type'],s['venue'],s['certificate_given'],s['validity_months'],s['description'],actor))
            created=updated=absent=0
            for sub in sorted(incoming):
                p=incoming[sub];ex=existing.get(sub);rid=ex['record_id'] if ex else None
                if p['attendance']=='absent':
                    absent+=1
                    if rid: c.execute('UPDATE aidexa_people.learning_record SET active=false,version=version+1,updated_at=clock_timestamp() WHERE id=%s AND subject=%s',(rid,sub))
                else:
                    v=record_values(s,p,ref,tr['name'])
                    if rid:
                        c.execute('UPDATE aidexa_people.learning_record SET title=%s,provider=%s,status=%s,started=%s,completed=%s,minutes=%s,certificate_ref=%s,expires=%s,evidence=%s,active=true,training_id=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s AND subject=%s',
                                  (v['title'],v['provider'],v['status'],v['started'],v['completed'],v['minutes'],v['certificate_ref'],v['expires'],v['evidence'],tr['id'],rid,sub));updated+=1
                    else:
                        rid=uuid4()
                        c.execute('INSERT INTO aidexa_people.learning_record(id,subject,title,provider,status,started,completed,minutes,certificate_ref,expires,evidence,active,training_id) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true,%s)',
                                  (rid,sub,v['title'],v['provider'],v['status'],v['started'],v['completed'],v['minutes'],v['certificate_ref'],v['expires'],v['evidence'],tr['id']));created+=1
                    self.store.audit(c,actor,sub,'training_session.record')
                if ex: c.execute('UPDATE aidexa_people.training_participants SET attendance=%s,hours=%s,cert_no=%s,score=%s,active=true,record_id=%s,updated_at=clock_timestamp() WHERE session_id=%s AND subject=%s',(p['attendance'],p['hours'],p['cert_no'],p['score'],rid,ident,sub))
                else: c.execute('INSERT INTO aidexa_people.training_participants(session_id,subject,attendance,hours,cert_no,score,record_id) VALUES(%s,%s,%s,%s,%s,%s,%s)',(ident,sub,p['attendance'],p['hours'],p['cert_no'],p['score'],rid))
            for sub in removed:
                rid=existing[sub]['record_id']
                if rid: c.execute('UPDATE aidexa_people.learning_record SET active=false,version=version+1,updated_at=clock_timestamp() WHERE id=%s AND subject=%s',(rid,sub))
                c.execute('UPDATE aidexa_people.training_participants SET active=false,updated_at=clock_timestamp() WHERE session_id=%s AND subject=%s',(ident,sub))
                self.store.audit(c,actor,sub,'training_session.remove')
            if affected: c.execute('UPDATE aidexa_people.person SET version=version+1,updated_at=clock_timestamp() WHERE subject=ANY(%s)',(affected,))
            self.store.audit(c,actor,str(ident),'training_session.'+('update' if old else 'create'))
            return {'id':ident,'ref':ref,'version':new_version,'created':created,'updated':updated,'absent':absent,'removed':len(removed)}

    # ---- okuma ----
    @staticmethod
    def _o_gunku(c,rows,gun):
        """A-281: katilimcinin oturum gunundeki birimi yazilir; satirdan unvan cikarilir (yalniz eslestirme icin okunur)."""
        past=onceki(c,rows)
        for r in rows:
            e=o_gun(past.get(r['subject']),gun(r));r.pop('title',None)
            if e: r['unit']=e['unit'] or None;r['unit_id']=UUID(e['unitId']) if e['unitId'] else None

    def _unit_tree(self,c,unit_id):
        return [r['id'] for r in c.execute('WITH RECURSIVE t AS (SELECT id FROM aidexa_people.units WHERE id=%s UNION ALL SELECT u.id FROM aidexa_people.units u JOIN t ON u.parent_id=t.id) SELECT id FROM t',(unit_id,)).fetchall()]

    def get(self,ident):
        ident=uuid(ident)
        with self.store.tx() as c:
            s=c.execute('SELECT s.*,t.name AS training_name,g.name AS group_name FROM aidexa_people.training_sessions s JOIN aidexa_people.trainings t ON t.id=s.training_id JOIN aidexa_people.training_groups g ON g.id=t.group_id WHERE s.id=%s',(ident,)).fetchone()
            if not s: raise Missing('Oturum bulunamadı')
            rows=c.execute('SELECT tp.subject,tp.attendance,tp.hours,tp.cert_no,tp.score,tp.record_id,p.first_name,p.last_name,p.registry_no,p.unit_id,p.title,p.active AS person_active,u.name AS unit FROM aidexa_people.training_participants tp JOIN aidexa_people.person p ON p.subject=tp.subject LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE tp.session_id=%s AND tp.active',(ident,)).fetchall()
            self._o_gunku(c,rows,lambda r:s['ended'])
        rows.sort(key=lambda r:(tr_sort_key(r['last_name']),tr_sort_key(r['first_name']),r['subject']))
        s['hours']=flt(s['hours']);s['participants']=[{**r,'hours':flt(r['hours'])} for r in rows]
        return s

    def _where(self,c,a):
        """Suzgec: tarih araligi (oturumla ortusen), egitim, birim (alt birimler dahil, katilimcinin birimine gore)."""
        w=['s.active'];args=[]
        if a.get('from'): w.append('s.ended>=%s');args.append(day(a['from']))
        if a.get('to'): w.append('s.started<=%s');args.append(day(a['to']))
        if a.get('training_id'): w.append('s.training_id=%s');args.append(uuid(a['training_id']))
        return w,args

    def list(self,args,page=1):
        page=integer(page,1,10000)
        with self.store.tx() as c:
            w,a=self._where(c,args)
            if args.get('unit_id'):
                w.append('EXISTS (SELECT 1 FROM aidexa_people.training_participants x JOIN aidexa_people.person xp ON xp.subject=x.subject WHERE x.session_id=s.id AND x.active AND xp.unit_id=ANY(%s))');a.append(self._unit_tree(c,uuid(args['unit_id'])))
            rows=c.execute('SELECT s.id,s.ref,s.started,s.ended,s.hours,s.trainer,s.venue_type,s.venue,s.certificate_given,s.version,t.name AS training_name,g.name AS group_name,'
                           "(SELECT count(*) FROM aidexa_people.training_participants x WHERE x.session_id=s.id AND x.active AND x.attendance='attended') AS attended,"
                           "(SELECT count(*) FROM aidexa_people.training_participants x WHERE x.session_id=s.id AND x.active AND x.attendance='partial') AS partial,"
                           "(SELECT count(*) FROM aidexa_people.training_participants x WHERE x.session_id=s.id AND x.active AND x.attendance='absent') AS absent "
                           'FROM aidexa_people.training_sessions s JOIN aidexa_people.trainings t ON t.id=s.training_id JOIN aidexa_people.training_groups g ON g.id=t.group_id WHERE '+' AND '.join(w)+' ORDER BY s.started DESC,s.ref DESC LIMIT 51 OFFSET %s',(*a,(page-1)*50)).fetchall()
        return {'items':[{**r,'hours':flt(r['hours'])} for r in rows[:50]],'page':page,'hasMore':len(rows)>50}

    def report(self,args):
        """Kim hangi egitime katildi + kisi basina ve birim basina toplam saat (yalniz katildi/kismen katildi sayilir)."""
        with self.store.tx() as c:
            w,a=self._where(c,args)
            w.append('tp.active')
            agac=set(self._unit_tree(c,uuid(args['unit_id']))) if args.get('unit_id') else None
            rows=c.execute('SELECT s.id AS session_id,s.ref,s.started,s.ended,t.name AS training_name,g.name AS group_name,tp.subject,tp.attendance,tp.hours,tp.cert_no,tp.score,p.first_name,p.last_name,p.registry_no,p.unit_id,p.title,u.name AS unit '
                           'FROM aidexa_people.training_participants tp JOIN aidexa_people.training_sessions s ON s.id=tp.session_id JOIN aidexa_people.trainings t ON t.id=s.training_id JOIN aidexa_people.training_groups g ON g.id=t.group_id '
                           'JOIN aidexa_people.person p ON p.subject=tp.subject LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE '+' AND '.join(w)+' ORDER BY s.started DESC,s.ref DESC LIMIT 20001',a).fetchall()
            self._o_gunku(c,rows,lambda r:r['ended'])
        kesik=len(rows)>20000
        if agac is not None: rows=[r for r in rows if r['unit_id'] in agac]  # birim suzgeci de o gunku birime gore
        truncated=kesik or len(rows)>5000;rows=rows[:5000]
        people={};units={}
        for r in rows:
            name=(r['first_name']+' '+r['last_name']).strip();h=r['hours'] if r['attendance']!='absent' else Decimal(0)
            pt=people.setdefault(r['subject'],dict(subject=r['subject'],name=name,registryNo=r['registry_no'],unit=r['unit'],hours=Decimal(0),sessions=0,absent=0,sortname=(tr_sort_key(r['last_name']),tr_sort_key(r['first_name']))))
            ut=units.setdefault(r['unit_id'],dict(unitId=r['unit_id'],unit=r['unit'] or 'Birim atanmamış',hours=Decimal(0),people=set(),sessions=0))
            if r['attendance']=='absent': pt['absent']+=1
            else: pt['hours']+=h;pt['sessions']+=1;ut['hours']+=h;ut['sessions']+=1;ut['people'].add(r['subject'])
        items=[{**r,'name':(r['first_name']+' '+r['last_name']).strip(),'hours':flt(r['hours'] if r['attendance']!='absent' else 0)} for r in rows]
        ptot=sorted(people.values(),key=lambda x:(x['sortname'],x['subject']))
        utot=sorted(units.values(),key=lambda x:tr_sort_key(x['unit']))
        return {'items':items,'truncated':truncated,
                'personTotals':[{k:(flt(v) if k=='hours' else v) for k,v in x.items() if k!='sortname'} for x in ptot],
                'unitTotals':[{**{k:v for k,v in x.items() if k!='people'},'hours':flt(x['hours']),'people':len(x['people'])} for x in utot]}

    # ---- katilimci bulma ----
    def unit_members(self,unit_id,include_sub):
        """Birimdeki (istenirse alt birimler dahil) aktif personel; listeden cikarilabilir adaylar."""
        unit_id=uuid(unit_id)
        with self.store.tx() as c:
            ids=self._unit_tree(c,unit_id) if include_sub else [unit_id]
            rows=c.execute("SELECT p.subject,p.registry_no,p.first_name,p.last_name,p.unit_id,u.name AS unit FROM aidexa_people.person p LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.active AND p.account_type='staff' AND p.unit_id=ANY(%s)",(ids,)).fetchall()
        rows.sort(key=lambda r:(tr_sort_key(r['last_name']),tr_sort_key(r['first_name']),r['subject']))
        return {'items':rows}

    def resolve_registry(self,raw):
        """Yapistirilan sicil numaralarini (bosluk/satir/virgul/noktalı virgul ayracli) eslestirir: bulunan aktif personel, pasif/personel olmayan, bulunamayan/biçimi geçersiz."""
        if not isinstance(raw,str) or len(raw)>20000: raise Invalid('Sicil listesi geçersiz')
        tokens=[t.upper() for t in re.split(r'[\s,;]+',raw.strip()) if t]
        if len(tokens)>1000: raise Invalid('En fazla 1000 sicil numarası yapıştırılabilir')
        uniq=list(dict.fromkeys(tokens));good=[t for t in uniq if REGISTRY_RE.fullmatch(t)]
        found={}
        if good:
            with self.store.tx() as c:
                for r in c.execute('SELECT p.subject,p.registry_no,p.first_name,p.last_name,p.unit_id,p.active,p.account_type,u.name AS unit FROM aidexa_people.person p LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.registry_no=ANY(%s)',(good,)).fetchall(): found[r['registry_no']]=r
        matched=[];inactive=[];missing=[]
        for t in uniq:
            r=found.get(t)
            if not r: missing.append({'registryNo':t,'reason':'Bulunamadı' if REGISTRY_RE.fullmatch(t) else 'Biçim geçersiz (P + 7 rakam olmalı)'})
            elif r['active'] and r['account_type']=='staff': matched.append({k:r[k] for k in ('subject','registry_no','first_name','last_name','unit_id','unit')})
            else: inactive.append({'registryNo':t,'name':(r['first_name']+' '+r['last_name']).strip(),'reason':'Pasif veya personel kartı değil'})
        return {'matched':matched,'inactive':inactive,'notFound':missing,'duplicatesIgnored':len(tokens)-len(uniq)}
