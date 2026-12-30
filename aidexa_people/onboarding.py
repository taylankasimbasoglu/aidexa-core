"""EXA-121: İşe Başlatma ve Oryantasyon Takibi. Her personel için tek plan; adımlar, oturumlar ve gönderilen bildirimler.

Plan mevcut personel kaydına bağlıdır. Hesap AÇMAZ: kullanıcı adı, e-posta, rol ve erişimler yalnız Bilgi Teknolojileri'ne giden
görev yazısının içeriğidir; parola tutulmaz. Bildirim yalnız portal içidir: sorumluya Görevler'de görev açılır; dışarıya e-posta
veya SMS gitmez. Görev bitince adım da biter, sırasını bekleyen adım o zaman bildirilir.
"""
import json
import re
from uuid import uuid4
from .db import gecmis_kimligi
from .domain import *
from .izinli import izinler

HAZARD=('low','medium','high')
TYPES=('sgk','bt','zimmet','isg','ory','gorusme','ozel')
ROLES=('Çalışan (yalnız kendi sayfası)','Birim Yöneticisi','İK','İSG Sorumlusu','Eğitim ve Yetkinlik Yöneticisi','Denetmen','Belge Koçan ve Arşiv')
ACCESS=('Kurumsal e-posta','AIDEXA CORE','Ortak dosya alanı','Bağış kayıt sistemi','Muhasebe yazılımı','Stok ve depo yazılımı','Uzaktan erişim (VPN)','Dahili telefon hattı')
ITEM_NAMES={'M1':'İş telefonu','M2':'Dizüstü bilgisayar','M3':'Tablet','M4':'Ölçüm cihazı seti','M5':'KKD seti (baret, yelek, ayakkabı)','M6':'Araç anahtarı ve yakıt kartı'}
ITEMS=tuple(ITEM_NAMES)
RESULTS=('','katildi','katilmadi','ertelendi')
KEY=re.compile(r'[A-Za-z0-9_-]{1,40}'); CLOCK=re.compile(r'([01][0-9]|2[0-3]):[0-5][0-9]')
BODY_LIMIT=131072  # planın tamamı tek istekte gelir (görev yazıları dahil); portal genel sınırı 16 KB
STEP=('id','tip','ad','sor','son','yazi','yaziE','bekle','bit')
EXTRA={'bt':'bt','zimmet':'istek','isg':'isg','ory':'prog'}
SESSION=('id','bolum','anlatan','tarih','saat','sure','konu','d','gsure','puan','not','onayE','onayP')


def _key(v):
    if not isinstance(v,str) or not KEY.fullmatch(v): raise Invalid('Geçersiz adım kimliği')
    return v
def _person(v): return subject(v) if v!='' else ''
def _day(v): return day(v).isoformat() if v!='' else ''
def _hours(v,high,message):
    if type(v) not in (int,float) or not 0<=v<=high: raise Invalid(message)
    return v
def _lines(v,limit):
    if not isinstance(v,str): raise Invalid('Geçersiz metin')
    v='\n'.join(text(x,limit,False) for x in v.replace('\r\n','\n').split('\n')).strip()
    if len(v)>limit: raise Invalid(f'Görev yazısı en çok {limit} karakter olabilir')
    return v
def weekend(iso): return date.fromisoformat(iso).weekday()>=5
def dmy(iso): return '.'.join(reversed(iso.split('-')))
def num(v): return ('%g'%round(float(v),2)).replace('.',',')


def session_values(d):
    shape(d,SESSION)
    o={'id':_key(d['id']),'bolum':text(d['bolum'],80),'anlatan':_person(d['anlatan']),'tarih':_day(d['tarih']),'saat':d['saat'],'sure':_hours(d['sure'],8,'Oturum süresi en çok 8 saat olabilir.'),'konu':text(d['konu'],200,False),
       'd':d['d'],'gsure':_hours(d['gsure'],10,'Gerçekleşen süreyi 0,5 ile 10 saat arasında yazın.'),'puan':d['puan'],'not':text(d['not'],500,False),'onayE':boolean(d['onayE']),'onayP':boolean(d['onayP'])}
    if not isinstance(o['saat'],str) or (o['saat'] and not CLOCK.fullmatch(o['saat'])): raise Invalid('Geçersiz saat')
    if o['d'] not in RESULTS or type(o['puan']) is not int or not 0<=o['puan']<=5: raise Invalid('Sonucu seçin: Katıldı, Katılmadı ya da Ertelendi.')
    if o['d']=='katildi':
        if not o['gsure']>0: raise Invalid('Gerçekleşen süreyi 0,5 ile 10 saat arasında yazın.')
        if not o['puan']: raise Invalid('1 ile 5 arasında değerlendirme seçin.')
        if not (o['onayE'] and o['onayP']): raise Invalid('Eğitmen ve personel onayı işaretlenmeden katılım kaydedilmez.')
    elif o['gsure'] or o['puan'] or o['onayE'] or o['onayP']: raise Invalid('Süre, puan ve onay yalnız katılım kaydında olur')
    if o['d']=='katilmadi' and len(o['not'])<5: raise Invalid('Katılmama nedenini en az 5 karakterle yazın.')
    if o['d']=='ertelendi' and not (o['tarih'] and o['saat']): raise Invalid('Yeni tarih ve saati seçin.')
    return o


def step_values(d):
    tip=d.get('tip') if isinstance(d,dict) else None
    if not isinstance(tip,str) or tip not in TYPES: raise Invalid('Geçersiz adım türü')
    extra=EXTRA.get(tip);shape(d,STEP+((extra,) if extra else ()))
    o={'id':_key(d['id']),'tip':tip,'ad':text(d['ad'],80,False),'sor':_person(d['sor']),'son':_day(d['son']),'yazi':_lines(d['yazi'],4000),'yaziE':boolean(d['yaziE']),'bekle':boolean(d['bekle']),'bit':boolean(d['bit'])}
    if tip=='bt':
        b=shape(d['bt'],('kul','eposta','rol','erisim'))
        if b['rol'] not in ROLES or not isinstance(b['erisim'],list) or any(x not in ACCESS for x in b['erisim']) or len(set(b['erisim']))!=len(b['erisim']): raise Invalid('Rol ve erişimleri listeden seçin')
        o['bt']={'kul':text(b['kul'],60,False),'eposta':text(b['eposta'],160,False),'rol':b['rol'],'erisim':list(b['erisim'])}
    if tip=='zimmet':
        if not isinstance(d['istek'],list) or any(x not in ITEMS for x in d['istek']) or len(set(d['istek']))!=len(d['istek']): raise Invalid('Zimmetleri listeden seçin')
        o['istek']=[{'m':m,'v':''} for m in d['istek']]
    if tip=='isg':
        q=shape(d['isg'],('sure','temel'));o['isg']={'sure':_hours(q['sure'],40,'Eğitim süresini kontrol edin.'),'temel':_hours(q['temel'],40,'Eğitim süresini kontrol edin.')}
    if tip=='ory':
        if not isinstance(d['prog'],list) or len(d['prog'])>40: raise Invalid('Programda en çok 40 oturum olabilir')
        o['prog']=[session_values(x) for x in d['prog']]
        if len({x['id'] for x in o['prog']})!=len(o['prog']): raise Invalid('Geçersiz oturum listesi')
    return o


def plan_values(d):
    shape(d,('version','start','hazard','vehicle','steps','send'))
    if d['hazard'] not in HAZARD: raise Invalid('Tehlike sınıfını seçin')
    if not isinstance(d['steps'],list) or not 1<=len(d['steps'])<=30: raise Invalid('Planda 1 ile 30 arasında adım olabilir')
    steps=[step_values(x) for x in d['steps']];ids={x['id'] for x in steps};fixed=[x['tip'] for x in steps if x['tip']!='ozel']
    if len(ids)!=len(steps) or len(set(fixed))!=len(fixed): raise Invalid('Geçersiz adım listesi')
    send=d['send']
    if send is not None and (not isinstance(send,str) or (send!='all' and send not in ids)): raise Invalid('Geçersiz bildirim isteği')
    return {'version':version(d['version']) if d['version'] is not None else None,'start':day(d['start']),'hazard':d['hazard'],'vehicle':boolean(d['vehicle']),'steps':steps,'send':send}


def step_errors(a):
    """Bildirim göndermeden önceki tam denetim (ekrandaki kuralların aynısı); taslakta istenmez."""
    if a['bit']: return []
    h=[]
    if len(a['ad'])<3: h.append('adım adını yazın.')
    if not a['sor']: h.append('sorumlu seçin.')
    if not a['son']: h.append('son tarih seçin.')
    if len(a['yazi'])<20: h.append('görev yazısı en az 20 karakter olmalı.')
    if a['tip']=='bt':
        if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{2,}',a['bt']['kul']): h.append('kullanıcı adı en az 3 karakter olmalı; küçük harf, rakam ve nokta kullanın.')
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',a['bt']['eposta']): h.append('e-posta adresini kontrol edin.')
        if not a['bt']['erisim']: h.append('en az bir erişim seçin.')
    if a['tip']=='zimmet' and not a['istek']: h.append('en az bir zimmet seçin.')
    if a['tip']=='isg':
        if a['isg']['sure']<2: h.append('işe başlama eğitimi en az 2 saat olmalı.')
        if not a['isg']['temel']: h.append('temel eğitim süresini yazın.')
    if a['tip']=='ory':
        if not a['prog']: h.append('en az bir bölüm ekleyin.')
        h+=[o['bolum']+' satırında anlatan, tarih, saat, süre ve konu dolu olmalı.' for o in a['prog'] if not (o['anlatan'] and o['tarih'] and o['saat'] and o['sure']>0 and o['konu'])]
    return [(a['ad'] or 'Adsız adım')+': '+x for x in h]


def merge(old,new,now,sent=False,send_all=False):
    """Sunucunun tuttuğu alanlar istekten alınmaz: bitiş ve bildirim tarihleri, zimmet teslimi, son bildirilen içerik."""
    was={a['id']:a for a in old};out=[]
    for a in new:
        p=was.get(a['id'])
        if p and p['tip']!=a['tip']: raise Invalid('Adım türü değiştirilemez')
        a=dict(a,bit=((p or {}).get('bit') or now.isoformat()) if a['bit'] else '',g=(p or {}).get('g',''),gs=(p or {}).get('gs',''),gz=(p or {}).get('gz',''),gp=(p or {}).get('gp',{}),
               hz=True if send_all or not sent else (p['hz'] if p else False))
        if a['tip']=='zimmet':
            given={z['m']:z for z in (p or {}).get('istek',[]) if z['v']}
            if any(m not in {z['m'] for z in a['istek']} for m in given): raise Conflict('Verilmiş zimmet plandan çıkarılamaz')
            a['istek']=[given.get(z['m'],z) for z in a['istek']]
        if a['tip']=='ory':
            before={o['id']:o for o in (p or {}).get('prog',[])}
            for o in a['prog']:
                q=before.get(o['id'],{})
                if o['d']=='ertelendi' and (q.get('d')!='ertelendi' or q.get('tarih')!=o['tarih']):
                    if o['tarih']<now.isoformat(): raise Invalid('Yeni tarih bugünden önce olamaz.')
                    if weekend(o['tarih']): raise Invalid('Yeni tarih hafta sonuna denk geliyor; iş günü seçin.')
        out.append(a)
    if any(p['tip']!='ozel' and p['id'] not in {a['id'] for a in out} for p in old): raise Invalid('Hazır adımlar silinemez')
    return out


def digest(a): return '|'.join((a['ad'],a['sor'],a['son'],a['yazi']))
def session_digest(prog):
    m={}
    for o in prog:
        if o['anlatan']: m.setdefault(o['anlatan'],[]).append('|'.join((o['tarih'],o['saat'],'%g'%o['sure'],o['bolum'],o['konu'])))
    return {k:'\n'.join(v) for k,v in m.items()}


class Flow:
    """Bir planın bildirim akışı. notify(step,kind,recipient,title,body,session) ve finish/reopen dışarıdan verilir; veritabanı bilmez."""
    def __init__(self,plan,names,now,out): self.plan,self.names,self.now,self.out=plan,names,now.isoformat(),out
    def name(self,sub): return self.names.get(sub) or 'Personel'
    def title(self,a): return a['ad']+' · '+self.name(self.plan['subject'])
    def _cancel(self,a,who): self.out.notify(a,'cancelled',who,'İptal: '+self.title(a),f"Sayın {self.name(who)},\n\n{self.title(a)} görevi artık size ait değil.",False)
    def _sessions(self,a):
        new,was=session_digest(a['prog']),a['gp'];who=self.name(self.plan['subject']);title='Oryantasyon oturumunuz · '+who
        for s,z in new.items():
            if was.get(s)==z: continue
            rows='\n'.join(f"• {dmy(o['tarih'])} saat {o['saat']}, {num(o['sure'])} saat · {o['bolum']} · {o['konu']}" for o in a['prog'] if o['anlatan']==s)
            self.out.notify(a,'updated' if s in was else 'session',s,('Güncellendi: ' if s in was else '')+title,f"Sayın {self.name(s)},\n\n{who} için vereceğiniz oryantasyon oturumu:\n{rows}",True)
        for s in was:
            if s not in new: self.out.notify(a,'cancelled',s,'İptal: '+title,f"Sayın {self.name(s)},\n\n{who} için planlanan oryantasyon oturumunuz programdan çıkarıldı.",True)
        a['gp']=new
    def update(self,a):
        """Bildirilmiş adım değiştiyse yenisini bildir; sorumlu değiştiyse eskisine iptal gönder."""
        if not a['g'] or a['bit']: return
        z=digest(a)
        if z!=a['gz']:
            moved=a['gs']!=a['sor']
            if moved and a['gs']: self._cancel(a,a['gs'])
            self.out.notify(a,'new' if moved else 'updated',a['sor'],('' if moved else 'Güncellendi: ')+self.title(a),a['yazi'],False);a['gs'],a['gz']=a['sor'],z
        if a['tip']=='ory': self._sessions(a)
    def advance(self):
        S=self.plan['steps']
        for a in S:
            if a['tip']=='zimmet': a['bit']=(a['bit'] or self.now) if a['istek'] and all(z['v'] for z in a['istek']) else ''
            if a['tip']=='ory': a['bit']=(a['bit'] or self.now) if a['prog'] and all(o['d']=='katildi' for o in a['prog']) else ''
        if self.plan['sent_on']:
            for i,a in enumerate(S):
                if a['g'] or a['bit'] or not a['hz'] or (a['bekle'] and not all(x['bit'] for x in S[:i])): continue
                if step_errors(a) or not all(self.out.active(s) for s in {a['sor']}|{o['anlatan'] for o in a.get('prog',[])}): continue  # ayrılan sorumlu: plan ekranında yenisi seçilene kadar bekler
                a.update(g=self.now,gs=a['sor'],gz=digest(a));self.out.notify(a,'new',a['sor'],self.title(a),a['yazi'],False)
                if a['tip']=='ory': self._sessions(a)
        for a in S:
            if a['g']: self.out.state(a,a['gs'],bool(a['bit']),False)
            if a['tip']=='ory':
                for s in a['gp']: self.out.state(a,s,all(o['d']=='katildi' for o in a['prog'] if o['anlatan']==s),True)
    def removed(self,a):
        if a['g'] and not a['bit']: self._cancel(a,a['gs'])


class _Out:
    """Bildirimi kaydeder ve alıcının Görevler listesindeki karşılığını günceller."""
    def __init__(self,c,store,plan,actor):
        self.c,self.store,self.plan,self.actor=c,store,plan,actor;gecmis_kimligi(c,actor)
        me=c.execute("SELECT 1 FROM aidexa_people.person WHERE subject=%s",(actor,)).fetchone();self.creator=actor if me else None;self.sent=[]
    def _task(self,a,who,session): return self.c.execute('SELECT t.id,t.status FROM aidexa_people.onboarding_task o JOIN aidexa_people.staff_task t ON t.id=o.task_id WHERE o.plan=%s AND o.step_id=%s AND o.recipient=%s AND o.session=%s FOR UPDATE OF t',(self.plan,a['id'],who,session)).fetchone()
    def active(self,who): return bool(self.c.execute("SELECT 1 FROM aidexa_people.person WHERE subject=%s AND active AND account_type='staff'",(who,)).fetchone())
    def notify(self,a,kind,who,title,body,session):
        c=self.c
        if not self.active(who):
            if kind=='cancelled': return
            raise Invalid('Bildirim gidecek kişi aktif personel olmalı: '+a['ad'])
        c.execute('INSERT INTO aidexa_people.onboarding_notice(id,plan,step_id,kind,recipient,title,body) VALUES(%s,%s,%s,%s,%s,%s,%s)',(uuid4(),self.plan,a['id'],kind,who,title[:200],body[:6000]));self.sent.append(who)
        t=self._task(a,who,session);short=title[:160];note=body if len(body)<=1000 else body[:997]+'…';due=(max([o['tarih'] for o in a['prog'] if o['anlatan']==who],default=None) if session else a['son']) or None
        if kind=='cancelled':
            if t: c.execute("UPDATE aidexa_people.staff_task SET status='cancelled',version=version+1,updated_at=clock_timestamp() WHERE id=%s AND status<>'cancelled'",(t['id'],))
        elif t: c.execute("UPDATE aidexa_people.staff_task SET title=%s,description=%s,due=%s,status=CASE WHEN status IN ('cancelled','done') THEN 'new' ELSE status END,version=version+1,updated_at=clock_timestamp() WHERE id=%s",(short,note,due,t['id']))
        else:
            ident=uuid4()
            c.execute("INSERT INTO aidexa_people.staff_task(id,assignee,creator,title,description,due,priority) VALUES(%s,%s,%s,%s,%s,%s,'high')",(ident,who,self.creator,short,note,due))
            c.execute('INSERT INTO aidexa_people.onboarding_task(task_id,plan,step_id,recipient,session) VALUES(%s,%s,%s,%s,%s)',(ident,self.plan,a['id'],who,session))
        self.store.audit(c,self.actor,who,'onboarding.notice.'+kind)
    def state(self,a,who,done,session):
        t=self._task(a,who,session)
        if t and done and t['status'] in ('new','doing'): self.c.execute("UPDATE aidexa_people.staff_task SET status='done',note='İşe Başlatma ekranında tamamlandı',version=version+1,updated_at=clock_timestamp() WHERE id=%s",(t['id'],))
        if t and not done and t['status']=='done' and not session: self.c.execute("UPDATE aidexa_people.staff_task SET status='doing',note='',version=version+1,updated_at=clock_timestamp() WHERE id=%s",(t['id'],))


def _names(c,subs): return {r['subject']:r['first_name']+' '+r['last_name'] for r in c.execute('SELECT subject,first_name,last_name FROM aidexa_people.person WHERE subject=ANY(%s)',(list(subs),)).fetchall()}
def _people(plan):
    s={plan['subject']}
    for a in plan['steps']: s|={a['sor'],a.get('gs','')}|{o['anlatan'] for o in a.get('prog',[])}|set(a.get('gp',{}))
    return s-{''}


def task_plan(c,task):
    """Görev bir işe başlatma adımına bağlıysa planı kilitler (kilit sırası: plan, sonra görev)."""
    r=c.execute('SELECT plan,step_id,session FROM aidexa_people.onboarding_task WHERE task_id=%s',(task,)).fetchone()
    if r: c.execute('SELECT 1 FROM aidexa_people.onboarding_plan WHERE subject=%s FOR UPDATE',(r['plan'],))
    return r
def task_changed(c,store,actor,link,status,now=None):
    """Sorumlu görevini Görevler ekranında bitirince ya da geri açınca adım da değişir; sıradaki adım bildirilir."""
    if not link or link['session'] or status not in ('done','doing'): return
    now=now or today();p=c.execute('SELECT * FROM aidexa_people.onboarding_plan WHERE subject=%s',(link['plan'],)).fetchone()
    a=next((x for x in p['steps'] if x['id']==link['step_id']),None)
    if not a or a['tip']=='ory' or bool(a['bit'])==(status=='done'): return
    a['bit']=now.isoformat() if status=='done' else ''
    # Zimmet sorumlusu görevi bitirirse demirbaş kaydı olmayan kalemler de verilmiş sayılır; Zimmet Paneli'nden verilen kalem görevle geri alınmaz.
    for z in a.get('istek',[]):
        if not z.get('dem'): z['v']=a['bit']
    Flow(p,_names(c,_people(p)),now,_Out(c,store,link['plan'],actor)).advance()
    c.execute('UPDATE aidexa_people.onboarding_plan SET steps=%s,version=version+1,updated_at=clock_timestamp() WHERE subject=%s',(json.dumps(p['steps'],ensure_ascii=False),link['plan']))
    store.audit(c,actor,link['plan'],'onboarding.step.'+('done' if status=='done' else 'reopen'))



def item_code(name):
    """Kalem tanımının adı plandaki zimmet adıyla aynıysa kodu; marka ve model serbesttir, parantez içi açıklama aranmaz."""
    k=lambda v:' '.join(v.split('(')[0].replace('İ','i').replace('I','ı').casefold().split())
    return next((m for m,ad in ITEM_NAMES.items() if k(ad)==k(name)),None)
def asset_want(r):
    """Planın Zimmet Paneli'ne düşen isteği: bildirimi gitmiş, bitmemiş zimmet adımı. Planın diğer bölümleri verilmez."""
    a=next((x for x in r['steps'] if x['tip']=='zimmet' and x['g'] and not x['bit']),None)
    return a and {'subject':r['subject'],'start':r['start_date'],'due':a['son'],'clothing':r['clothing_size'] or '','shoe':r['shoe_size'] or '','items':[{'m':z['m'],'ad':ITEM_NAMES[z['m']],'v':z['v'],'seri':z.get('seri','')} for z in a['istek']]}
def asset_wanted(c): return [x for x in map(asset_want,c.execute('SELECT o.subject,o.start_date,o.steps,d.clothing_size,d.shoe_size FROM aidexa_people.onboarding_plan o LEFT JOIN aidexa_people.person_detail d ON d.subject=o.subject WHERE NOT o.removed AND o.sent_on IS NOT NULL ORDER BY o.start_date,o.subject').fetchall()) if x]
def apply_asset(steps,ident,name,serial,given):
    """Verilen ya da iade alınan demirbaşı planın zimmet adımına işler; değişiklik olduysa True. Tamamlanmış plan iadeyle geri açılmaz."""
    for a in steps:
        if a['tip']!='zimmet': continue
        if given:
            m=item_code(name);z=next((q for q in a['istek'] if q['m']==m and not q['v']),None)
            if z: z.update(v=given,seri=serial,dem=ident);return True
        elif not all(x['bit'] for x in steps):
            z=next((q for q in a['istek'] if q.get('dem')==ident),None)
            if z: z['v']='';del z['seri'],z['dem'];return True
    return False
def asset_changed(c,store,actor,sub,ident,name,serial,given,now=None):
    """Zimmet Paneli'nde demirbaş verilince (given: teslim günü) ya da iade alınınca (given: '') çalışır; aynı işlem içinde yazılır."""
    now=now or today();p=c.execute('SELECT * FROM aidexa_people.onboarding_plan WHERE subject=%s AND NOT removed FOR UPDATE',(sub,)).fetchone()
    if not p or not apply_asset(p['steps'],ident,name,serial,given): return
    Flow(p,_names(c,_people(p)),now,_Out(c,store,sub,actor)).advance()
    c.execute('UPDATE aidexa_people.onboarding_plan SET steps=%s,version=version+1,updated_at=clock_timestamp() WHERE subject=%s',(json.dumps(p['steps'],ensure_ascii=False),sub))
    store.audit(c,actor,sub,'onboarding.asset.'+('give' if given else 'return'))


class Onboarding:
    def __init__(self,store): self.store=store
    def listing(self):
        with self.store.tx() as c:
            rows=c.execute('SELECT o.*,p.first_name,p.last_name,p.title FROM aidexa_people.onboarding_plan o LEFT JOIN aidexa_people.person p ON p.subject=o.created_by ORDER BY o.created_at DESC LIMIT 500').fetchall()
            logs=c.execute('SELECT n.id,n.plan,n.step_id,n.kind,n.title,n.body,n.created_at,p.first_name,p.last_name FROM (SELECT *,row_number() OVER(PARTITION BY plan ORDER BY created_at DESC,id) AS k FROM aidexa_people.onboarding_notice) n LEFT JOIN aidexa_people.person p ON p.subject=n.recipient WHERE n.k<=100 ORDER BY n.created_at DESC').fetchall()
            izin=izinler(c,today())  # A-286: sorumlu bugün, anlatan oturum günü izinli mi; izin türü ve nedeni gitmez
        who=lambda r:' '.join(filter(None,(r['first_name'],r['last_name'])))
        return {'today':today(),'izin':izin,'removed':[r['subject'] for r in rows if r['removed']],
                'items':[{'subject':r['subject'],'start':r['start_date'],'hazard':r['hazard'],'vehicle':r['vehicle'],'steps':r['steps'],'sent':r['sent_on'],'by':who(r),'byTitle':r['title'] or '','version':r['version'],
                          'notices':[{'id':n['id'],'kind':n['kind'],'to':who(n),'title':n['title'],'body':n['body'],'at':n['created_at']} for n in logs if n['plan']==r['subject']]} for r in rows if not r['removed']]}
    def put(self,actor,sub,d,now=None):
        o=plan_values(d);now=now or today()
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            old=c.execute('SELECT * FROM aidexa_people.onboarding_plan WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
            if o['version'] is None and old and not old['removed']: raise Conflict('Bu personel için zaten plan var')
            if o['version'] is not None and (not old or old['removed'] or old['version']!=o['version']): raise Conflict('Plan siz açtıktan sonra değişti. Güncel plan yüklendi, tekrar deneyin.')
            before=old['steps'] if old else [];sent=old['sent_on'] if old else None
            steps=merge(before,o['steps'],now,bool(sent),o['send']=='all')
            plan={'subject':sub,'steps':steps,'sent_on':sent}
            staff={r['subject'] for r in c.execute("SELECT subject FROM aidexa_people.person WHERE subject=ANY(%s) AND active AND account_type='staff'",(list(_people(plan)|{x['sor'] for x in before}),)).fetchall()}
            # Gönderirken biten adımlar dışında herkes aktif olmalı; taslakta kayıtta kalan eski sorumlu engel değildir.
            was=set() if o['send']=='all' else {x['sor'] for x in before}|{s['anlatan'] for x in before for s in x.get('prog',[])}
            if (_people({'subject':sub,'steps':[dict(a,gs='',gp={}) for a in steps if not a['bit'] or o['send']!='all']})-staff)-was: raise Invalid('Sorumlu ve anlatan aktif personel olmalı')
            if o['send']=='all':
                errors=[e for a in steps for e in step_errors(a)]
                if errors: raise Invalid('Şu alanları tamamlayın: '+' '.join(errors[:8]))
            if not old: c.execute('INSERT INTO aidexa_people.onboarding_plan(subject,start_date,hazard,vehicle,created_by) VALUES(%s,%s,%s,%s,%s)',(sub,o['start'],o['hazard'],o['vehicle'],actor))
            out=_Out(c,self.store,sub,actor);flow=Flow(plan,_names(c,_people(plan)|{x['gs'] for x in before if x['gs']}),now,out)
            keep={a['id'] for a in steps}
            for a in before:
                if a['id'] not in keep: flow.removed(a)
            for a in steps:
                if o['send'] in ('all',a['id']):
                    if a['g'] and not a['bit'] and step_errors(a): raise Invalid('Şu alanları tamamlayın: '+' '.join(step_errors(a)))
                    flow.update(a)
            if o['send']=='all' and not plan['sent_on']: plan['sent_on']=now
            flow.advance()
            r=c.execute('UPDATE aidexa_people.onboarding_plan SET start_date=%s,hazard=%s,vehicle=%s,steps=%s,sent_on=%s,removed=false,version=version+1,updated_at=clock_timestamp()'+(',created_by=%s' if old and old['removed'] else '')+' WHERE subject=%s RETURNING version',
                        (o['start'],o['hazard'],o['vehicle'],json.dumps(steps,ensure_ascii=False),plan['sent_on'],*((actor,) if old and old['removed'] else ()),sub)).fetchone()
            self.store.audit(c,actor,sub,'onboarding.send' if o['send'] else 'onboarding.save');return {'subject':sub,'version':r['version'],'notified':len(out.sent),'waiting':sum(1 for a in steps if not a['g'] and not a['bit'])}
    def delete(self,actor,sub,d):
        """version null: henüz kaydedilmemiş öneri; yeniden önerilmesin diye işaretlenir."""
        shape(d,('version',));v=version(d['version']) if d['version'] is not None else None
        with self.store.tx() as c:
            p=c.execute('SELECT start_date FROM aidexa_people.person WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
            if not p: raise Missing('Personel kaydı bulunamadı')
            old=c.execute('SELECT version,removed FROM aidexa_people.onboarding_plan WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
            if (old and not old['removed'] and old['version']!=v) or (v is not None and (not old or old['removed'])): raise Conflict('Plan siz açtıktan sonra değişti. Güncel plan yüklendi, tekrar deneyin.')
            if not old: c.execute("INSERT INTO aidexa_people.onboarding_plan(subject,start_date,hazard,created_by) VALUES(%s,%s,'low',%s)",(sub,p['start_date'] or today(),actor))
            gecmis_kimligi(c,actor)
            c.execute("UPDATE aidexa_people.staff_task SET status='cancelled',version=version+1,updated_at=clock_timestamp() WHERE status IN ('new','doing') AND id IN (SELECT task_id FROM aidexa_people.onboarding_task WHERE plan=%s)",(sub,))
            c.execute('DELETE FROM aidexa_people.onboarding_task WHERE plan=%s',(sub,));c.execute('DELETE FROM aidexa_people.onboarding_notice WHERE plan=%s',(sub,))
            c.execute("UPDATE aidexa_people.onboarding_plan SET steps='[]',sent_on=NULL,removed=true,version=version+1,updated_at=clock_timestamp() WHERE subject=%s",(sub,))
            self.store.audit(c,actor,sub,'onboarding.delete');return {'subject':sub,'deleted':True}
