"""EXA-112 (A-59, A-60, A-62..A-64): kurum aracı yetkisi. Tablolar ve durum görünümü 035'te kuruldu; İK girer, personel yalnız kendi durumunu görür.

Ehliyet numarası tutulmaz. Psikoteknik sonucu personele ve listeye dönmez; yalnız geçerlilik tarihi ve durum döner.
"""
from .domain import *

CLASSES=('M','A1','A2','A','B1','B','BE','C1','C1E','C','CE','D1','D1E','D','DE','F','G')
SRC=('SRC1','SRC2','SRC3','SRC4','SRC5')
DOCS=(('license','ehliyet'),('src','src'),('psycho','psikoteknik'))


def rows(v,allowed,until):
    if not isinstance(v,list) or len(v)>len(allowed): raise Invalid('Geçersiz sınıf listesi')
    out,seen=[],set()
    for x in v:
        shape(x,('class','issued')+(('until',) if until else ()))
        if not isinstance(x['class'],str) or x['class'] not in allowed or x['class'] in seen: raise Invalid('Sınıf seçimi geçersiz ya da iki kez seçilmiş')
        seen.add(x['class']);issued=day(x['issued'])
        if issued>today(): raise Invalid('Alınış tarihi gelecekte olamaz')
        if until and day(x['until'])<issued: raise Invalid('Geçerlilik tarihi alınış tarihinden önce olamaz')
        out.append((x['class'],issued)+((day(x['until']),) if until else ()))
    return out


def clean(d):
    shape(d,('version','license','src','psycho','required','manual'))
    lic=psy=man=None
    if d['license'] is not None:
        shape(d['license'],('until','classes'));lic=(day(d['license']['until']),rows(d['license']['classes'],CLASSES,False))
        if not lic[1]: raise Invalid('En az bir ehliyet sınıfı ekleyin')
    src=rows(d['src'],SRC,True)
    if d['psycho'] is not None:
        p=shape(d['psycho'],('date','until','suitable'));psy=(day(p['date']),day(p['until']),'uygun' if boolean(p['suitable']) else 'uygun_degil')
        if psy[0]>today() or psy[1]<psy[0]: raise Invalid('Psikoteknik tarihleri geçersiz')
    req=shape(d['required'],('license','src','psycho'));req=tuple(boolean(req[k]) for k in ('license','src','psycho'))
    if d['manual'] is not None:
        m=shape(d['manual'],('status','reason'))
        if m['status'] not in ('aktif','pasif'): raise Invalid('Yetki durumunu seçin')
        man=(m['status'],text(m['reason'],500))
    return None if d['version'] is None else version(d['version']),lic,src,psy,req,man


class Vehicle:
    def __init__(self,store): self.store=store
    def _read(self,c,sub):
        p=c.execute('SELECT subject,active,account_type,COALESCE(vehicle_use,EXISTS(SELECT 1 FROM aidexa_people.person_titles pt JOIN aidexa_people.titles t ON t.id=pt.title_id WHERE pt.person_subject=p.subject AND t.vehicle_use)) AS uses FROM aidexa_people.person p WHERE subject=%s',(sub,)).fetchone()
        if not p: raise Missing('Personel kaydı bulunamadı')
        return (p,c.execute('SELECT * FROM aidexa_people.vehicle_authority_status WHERE subject=%s',(sub,)).fetchone(),
                c.execute('SELECT version,manual_status,manual_reason,manual_at FROM aidexa_people.vehicle_authority WHERE subject=%s',(sub,)).fetchone(),
                c.execute('SELECT class,issued_on FROM aidexa_people.driving_license_class WHERE subject=%s ORDER BY class',(sub,)).fetchall(),
                c.execute('SELECT class,issued_on,valid_until FROM aidexa_people.src_certificate WHERE subject=%s ORDER BY class',(sub,)).fetchall())
    def card(self,sub):
        with self.store.tx() as c:
            p,s,a,lic,src=self._read(c,sub)
            until=c.execute('SELECT valid_until FROM aidexa_people.driving_license WHERE subject=%s',(sub,)).fetchone()
            psy=c.execute('SELECT test_date,valid_until,result FROM aidexa_people.psychotechnic WHERE subject=%s',(sub,)).fetchone()
        return {'uses':p['uses'],'version':a['version'] if a else None,'status':s['status'],'autoStatus':s['auto_status'],'invalid':s['invalid_docs'],
                'required':{'license':s['license_required'],'src':s['src_required'],'psycho':s['psycho_required']},
                'license':{'until':until['valid_until'],'classes':[{'class':x['class'],'issued':x['issued_on']} for x in lic]} if until else None,
                'src':[{'class':x['class'],'issued':x['issued_on'],'until':x['valid_until']} for x in src],
                'psycho':{'date':psy['test_date'],'until':psy['valid_until'],'suitable':psy['result']=='uygun'} if psy else None,
                'manual':{'status':a['manual_status'],'reason':a['manual_reason']} if a and a['manual_status'] else None}
    def mine(self,sub):
        """Yalnız araç kullanan ya da yetkisi tanımlanan personele döner (A-62)."""
        with self.store.tx() as c:
            p,s,a,lic,src=self._read(c,sub)
            warn=c.execute('SELECT warn_days FROM aidexa_people.vehicle_notice_settings WHERE id=1').fetchone()['warn_days']
        if not p['active'] or p['account_type']!='staff': raise Missing('Aktif personel kaydı bulunamadı')
        if not p['uses'] and not a: return {'applies':False}
        def doc(key,name):
            until=s[key+'_until'];left=(until-today()).days if until else None
            return {'kind':key,'required':s[key+'_required'],'until':until,'daysLeft':left,
                    'state':'gerekmez' if not s[key+'_required'] else 'pasif' if name in s['invalid_docs'] else 'yaklasiyor' if left<=warn else 'gecerli'}
        return {'applies':True,'status':s['status'],'manual':bool(a and a['manual_status']),'reason':a['manual_reason'] if a else None,
                'classes':[x['class'] for x in lic],'src':[x['class'] for x in src],'documents':[doc(*x) for x in DOCS]}
    def put(self,actor,sub,d):
        ver,lic,src,psy,req,man=clean(d)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            old=c.execute('SELECT version,manual_status,manual_reason,manual_by,manual_at FROM aidexa_people.vehicle_authority WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
            if (old['version'] if old else None)!=ver: raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın.')
            c.execute('DELETE FROM aidexa_people.driving_license WHERE subject=%s',(sub,));c.execute('DELETE FROM aidexa_people.src_certificate WHERE subject=%s',(sub,));c.execute('DELETE FROM aidexa_people.psychotechnic WHERE subject=%s',(sub,))
            if lic:
                c.execute('INSERT INTO aidexa_people.driving_license(subject,valid_until) VALUES(%s,%s)',(sub,lic[0]))
                for k,i in lic[1]: c.execute('INSERT INTO aidexa_people.driving_license_class(subject,class,issued_on) VALUES(%s,%s,%s)',(sub,k,i))
            for k,i,u in src: c.execute('INSERT INTO aidexa_people.src_certificate(subject,class,issued_on,valid_until) VALUES(%s,%s,%s,%s)',(sub,k,i,u))
            if psy: c.execute('INSERT INTO aidexa_people.psychotechnic(subject,test_date,valid_until,result) VALUES(%s,%s,%s,%s)',(sub,*psy))
            # Elle değişiklik aynıysa kimin ne zaman yaptığı korunur.
            if man and old and (old['manual_status'],old['manual_reason'])==man: who,at=old['manual_by'],old['manual_at']
            else: who,at=(actor,c.execute('SELECT clock_timestamp() AS t').fetchone()['t']) if man else (None,None)
            r=c.execute('INSERT INTO aidexa_people.vehicle_authority(subject,license_required,src_required,psycho_required,manual_status,manual_reason,manual_by,manual_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET license_required=EXCLUDED.license_required,src_required=EXCLUDED.src_required,psycho_required=EXCLUDED.psycho_required,manual_status=EXCLUDED.manual_status,manual_reason=EXCLUDED.manual_reason,manual_by=EXCLUDED.manual_by,manual_at=EXCLUDED.manual_at,version=aidexa_people.vehicle_authority.version+1 RETURNING version',(sub,*req,*(man or (None,None)),who,at)).fetchone()
            self.store.audit(c,actor,sub,'vehicle.update'+('_manual' if man else ''));self.store.bump(c,sub);return {'version':r['version']}
