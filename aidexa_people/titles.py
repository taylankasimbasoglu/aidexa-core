"""A-32: Unvan katalogu (title_groups/titles) ve kisi-unvan iliskisi. Yalniz yonetici (admin+MFA) cagirir; her yazma denetim kaydi (audit) uretir.
Ad esitligi Turkce buyuk/kucuk harf duyarsiz, bosluklari sadelestirilmis anahtarla (name_key) yapilir; ayni kural 031 migration'inda translate ile uygulanir."""
import re
from uuid import uuid4
from .domain import Invalid, Conflict, Missing, text, shape, boolean, version
from .db import uuid

_UP='ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ'
_LOW='abcçdefgğhıijklmnoöpqrsştuüvwxyz'
_FOLD=str.maketrans(_UP,_LOW)
# Turkce alfabe sirasi (ICU tr ile ayni): ... g ğ h ı i j ... o ö p q r s ş t u ü v w x y z
_ORDER={c:i for i,c in enumerate('abcçdefgğhıijklmnoöpqrsştuüvwxyz')}
MAX_PER_PERSON=5
BIRIM_KILIDI='SELECT pg_advisory_xact_lock(8216001)'  # birim yazan işlemlerin kilidi; unvan kilidinden (8216002) önce alınır

def title_key(name):
    """Karsilastirma anahtari: kirp, ic bosluklari tek bosluk yap, Turkce kucuk harf (I->ı, İ->i). SQL'deki translate ile birebir ayni."""
    return re.sub(r'\s+',' ',name.strip()).translate(_FOLD)

def tr_sort_key(s):
    """Python tarafi Turkce alfabetik siralama anahtari (ICU/yerel ayara bagimli degil). Harf olmayanlar harflerden once gelir."""
    k=title_key(s)
    return tuple((1000+_ORDER[c]) if c in _ORDER else ord(c) for c in k),s

def tr_sorted(items,key=lambda x:x):
    return sorted(items,key=lambda x:tr_sort_key(key(x)))

YONETICI_SINIR=100  # units.manager_title ve unit_types.default_manager_title sınırı (029)

def yonetici_unvani(c,ad,eski=None):
    """A-289: Birimin ve birim türünün yönetici unvanı, unvan listesindeki açık bir unvandır; listedeki yazılışı döner. Değişmeyen eski değer korunur."""
    if not ad or (eski and title_key(ad)==title_key(eski)): return eski if ad else None
    t=c.execute('SELECT name FROM aidexa_people.titles WHERE name_key=%s AND active AND merged_into IS NULL',(title_key(ad),)).fetchone()
    if not t: raise Invalid('Yönetici unvanı unvan listesinde yok; listeden seçin')
    return t['name']

def yonetici_yerleri(c,ad):
    """Bu unvanı yönetici unvanı olarak kullanan birimler ve birim türleri."""
    k=title_key(ad);bul=lambda sql:[x for x in c.execute(sql).fetchall() if title_key(x['unvan'])==k]
    return (bul('SELECT id,name,active,manager_title AS unvan FROM aidexa_people.units WHERE manager_title IS NOT NULL ORDER BY name,id'),
            bul('SELECT id,name,active,default_manager_title AS unvan FROM aidexa_people.unit_types ORDER BY sort_order,name'))

def clean_name(v,limit=200):
    v=text(v,limit)
    return re.sub(r'\s+',' ',v)

class Titles:
    def __init__(self,store): self.store=store

    # ---- okuma ----
    def catalog(self,include_inactive=False):
        """Gruplar (sort_order sirasi) ve unvanlar (Turkce alfabetik). Birlestirilmis/pasif unvanlar yalniz include_inactive ile."""
        with self.store.tx() as c:
            groups=c.execute('SELECT id,name,sort_order,active FROM aidexa_people.title_groups ORDER BY sort_order,name_key').fetchall()
            rows=c.execute('SELECT t.id,t.name,t.group_id,t.active,t.merged_into,t.version,t.vehicle_use,(SELECT count(*) FROM aidexa_people.person_titles pt WHERE pt.title_id=t.id) AS used_count FROM aidexa_people.titles t'+('' if include_inactive else ' WHERE t.active')).fetchall()
        gname={g['id']:g['name'] for g in groups}
        items=[{**r,'group_name':gname.get(r['group_id'])} for r in rows]
        order={g['id']:i for i,g in enumerate(groups)}
        items.sort(key=lambda r:(order.get(r['group_id'],999),tr_sort_key(r['name'])))
        return {'groups':[g for g in groups if include_inactive or g['active']],'items':items}

    def person_titles(self,c,subjects):
        """{subject: [ {id,name} ... ]} Turkce alfabetik."""
        if not subjects: return {}
        out={}
        for r in c.execute('SELECT pt.person_subject,t.id,t.name,t.vehicle_use FROM aidexa_people.person_titles pt JOIN aidexa_people.titles t ON t.id=pt.title_id WHERE pt.person_subject=ANY(%s)',(list(subjects),)).fetchall():
            out.setdefault(r['person_subject'],[]).append({'id':r['id'],'name':r['name'],'vehicle_use':r['vehicle_use']})
        for v in out.values(): v.sort(key=lambda t:tr_sort_key(t['name']))
        return out

    # ---- yazma ----
    def _resolve(self,c,key):
        """Anahtara uyan unvan; birlestirilmis ise hedefine kadar izlenir."""
        r=c.execute('SELECT id,name,group_id,active,merged_into,version FROM aidexa_people.titles WHERE name_key=%s',(key,)).fetchone()
        seen=0
        while r and r['merged_into'] and seen<20:
            r=c.execute('SELECT id,name,group_id,active,merged_into,version FROM aidexa_people.titles WHERE id=%s',(r['merged_into'],)).fetchone();seen+=1
        return r

    def add(self,actor,d):
        """Listede olmayan unvani ekler. Grup zorunludur. Ayni ad (Turkce buyuk/kucuk harf duyarsiz, kirpilmis) varsa YENI KAYIT ACILMAZ; mevcut unvan doner."""
        shape(d,('name','groupId'))
        name=clean_name(d['name']);gid=uuid(d['groupId']);key=title_key(name)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216002)')
            if not c.execute('SELECT 1 FROM aidexa_people.title_groups WHERE id=%s AND active',(gid,)).fetchone(): raise Invalid('Unvan grubu seçin')
            ex=self._resolve(c,key)
            if ex:
                if not ex['active']: raise Conflict('Bu unvan pasif durumda; Unvanlar ekranından etkinleştirin')
                return {'created':False,'id':ex['id'],'name':ex['name'],'groupId':ex['group_id']}
            r=c.execute('INSERT INTO aidexa_people.titles(id,name,name_key,group_id,created_by) VALUES(%s,%s,%s,%s,%s) RETURNING id,name,group_id',(uuid4(),name,key,gid,actor)).fetchone()
            from .organizasyon import gunluk
            gunluk(c,actor,'unvan',r['id'],name,'Unvan eklendi');self.store.audit(c,actor,str(r['id']),'title.create')
            return {'created':True,'id':r['id'],'name':r['name'],'groupId':r['group_id']}

    def _yonetici_bos(self,c,ad,islem,kapali=True):
        """A-289: Birimde veya birim türünde yönetici unvanı olan unvan silinmez, kapatılmaz. kapali=False: kapalı birim ve türler engel olmaz."""
        yer=[x['name']+ek for liste,ek in zip(yonetici_yerleri(c,ad),('',' (birim türü)')) for x in liste if kapali or x['active']]
        if yer: raise Conflict('Bu unvan yönetici unvanı olarak kullanılıyor: '+', '.join(yer[:3])+(' ve %d yer daha'%(len(yer)-3) if len(yer)>3 else '')+'. Önce orada başka unvan seçin; unvan bu yüzden '+islem)

    def _yonetici_degis(self,c,actor,eski,yeni):
        """A-289: Unvanın adı değişince veya unvan birleşince birimlerin ve birim türlerinin yönetici unvanı da değişir. Dönen: değişen birim sayısı."""
        birim,tur=yonetici_yerleri(c,eski)
        if (birim or tur) and len(yeni)>YONETICI_SINIR: raise Invalid('Yönetici unvanı olarak kullanılan unvanın adı en fazla %d karakter olabilir'%YONETICI_SINIR)
        from .organizasyon import gunluk
        for x in birim:
            c.execute('UPDATE aidexa_people.units SET manager_title=%s,version=version+1 WHERE id=%s',(yeni,x['id']))
            gunluk(c,actor,'birim',x['id'],x['name'],'Yönetici unvanı unvan listesiyle birlikte değişti: '+yeni);self.store.audit(c,actor,str(x['id']),'unit.manager_title')
        for x in tur:
            c.execute('UPDATE aidexa_people.unit_types SET default_manager_title=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(yeni,x['id']))
            gunluk(c,actor,'tur',x['id'],x['name'],'Varsayılan yönetici unvanı unvan listesiyle birlikte değişti: '+yeni);self.store.audit(c,actor,str(x['id']),'unit_type.manager_title')
        if birim or tur: c.execute('UPDATE aidexa_people.org_revision SET revision=revision+1 WHERE id=1')
        return len(birim)

    def update(self,actor,ident,d):
        """Yeniden adlandir / grup degistir / pasiflestir. Alanlar verilmezse korunur."""
        shape(d,('version',),('name','groupId','active','vehicleUse'))
        ident=uuid(ident)
        with self.store.tx() as c:
            c.execute(BIRIM_KILIDI);c.execute('SELECT pg_advisory_xact_lock(8216002)')
            old=c.execute('SELECT * FROM aidexa_people.titles WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not old: raise Missing('Unvan bulunamadı')
            if old['version']!=version(d['version']): raise Conflict('Unvan değişti. Güncel bilgiyi yeniden alın.')
            if old['merged_into']: raise Conflict('Birleştirilmiş unvan değiştirilemez')
            name=clean_name(d['name']) if 'name' in d else old['name']
            key=title_key(name);gid=uuid(d['groupId']) if 'groupId' in d else old['group_id']
            active=boolean(d['active']) if 'active' in d else old['active']
            vehicle=boolean(d['vehicleUse']) if 'vehicleUse' in d else old['vehicle_use']
            if gid!=old['group_id'] and not c.execute('SELECT 1 FROM aidexa_people.title_groups WHERE id=%s AND active',(gid,)).fetchone(): raise Invalid('Unvan grubu seçin')
            dup=c.execute('SELECT id FROM aidexa_people.titles WHERE name_key=%s AND id<>%s',(key,ident)).fetchone()
            if dup: raise Conflict('Bu adla başka bir unvan zaten var')
            if old['active'] and not active: self._yonetici_bos(c,old['name'],'kapatılamadı',False)
            c.execute('UPDATE aidexa_people.titles SET name=%s,name_key=%s,group_id=%s,active=%s,vehicle_use=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(name,key,gid,active,vehicle,ident))
            birim=0
            if name!=old['name'] or key!=old['name_key']: self._refresh_person_text(c,ident);birim=self._yonetici_degis(c,actor,old['name'],name)
            from .organizasyon import gunluk,degisen,etkin_islem
            y=dict(name=name,group_id=gid,active=active,vehicle_use=vehicle)
            gunluk(c,actor,'unvan',ident,name,etkin_islem(old,y,degisen(old,y,(('name','ad'),('group_id','unvan grubu'),('vehicle_use','araç kullanımı')))))
            self.store.audit(c,actor,str(ident),'title.update')
            return {'id':ident,'version':old['version']+1,'units':birim}

    def merge(self,actor,source,d):
        """source unvanini hedefe birlestirir: kisiler hedefe tasinir (cift kayit olusmaz), kaynak pasif ve 'birlestirildi' olur. Kullanilan unvan silinmez."""
        shape(d,('targetId','version'))
        source=uuid(source);target=uuid(d['targetId'])
        if source==target: raise Invalid('Bir unvan kendisiyle birleştirilemez')
        with self.store.tx() as c:
            c.execute(BIRIM_KILIDI);c.execute('SELECT pg_advisory_xact_lock(8216002)')
            rows={r['id']:r for r in c.execute('SELECT * FROM aidexa_people.titles WHERE id=ANY(%s) FOR UPDATE',([source,target],)).fetchall()}
            if source not in rows or target not in rows: raise Missing('Unvan bulunamadı')
            if rows[source]['version']!=version(d['version']): raise Conflict('Unvan değişti. Güncel bilgiyi yeniden alın.')
            if rows[source]['merged_into']: raise Conflict('Bu unvan zaten birleştirilmiş')
            if not rows[target]['active'] or rows[target]['merged_into']: raise Conflict('Hedef unvan aktif olmalı')
            subs=[r['person_subject'] for r in c.execute('SELECT person_subject FROM aidexa_people.person_titles WHERE title_id=%s',(source,)).fetchall()]
            c.execute('INSERT INTO aidexa_people.person_titles(person_subject,title_id) SELECT person_subject,%s FROM aidexa_people.person_titles WHERE title_id=%s ON CONFLICT DO NOTHING',(target,source))
            c.execute('DELETE FROM aidexa_people.person_titles WHERE title_id=%s',(source,))
            # Birim kadroları da hedefe taşınır; aynı birimde ikisi de varsa sayılar toplanır (girilmemiş sayı uydurulmaz).
            kadro=c.execute('INSERT INTO aidexa_people.unit_titles(unit_id,title_id,sort_order,norm) SELECT unit_id,%s,sort_order,norm FROM aidexa_people.unit_titles WHERE title_id=%s ON CONFLICT(unit_id,title_id) DO UPDATE SET norm=LEAST(999,COALESCE(aidexa_people.unit_titles.norm+EXCLUDED.norm,aidexa_people.unit_titles.norm,EXCLUDED.norm)),version=aidexa_people.unit_titles.version+1 RETURNING 1',(target,source)).fetchall()
            c.execute('DELETE FROM aidexa_people.unit_titles WHERE title_id=%s',(source,))
            # A-263: hedefin rolü yoksa kaynağınki geçer; hedefin kendi rolü değişmez.
            c.execute('INSERT INTO aidexa_people.title_duty(title_id,duty_code,updated_by) SELECT %s,duty_code,%s FROM aidexa_people.title_duty WHERE title_id=%s ON CONFLICT DO NOTHING',(target,actor,source))
            c.execute('DELETE FROM aidexa_people.title_duty WHERE title_id=%s',(source,))
            c.execute('UPDATE aidexa_people.titles SET active=false,merged_into=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(target,source))
            for s in subs: self._refresh_person_text(c,None,s)
            birim=self._yonetici_degis(c,actor,rows[source]['name'],rows[target]['name'])
            from .organizasyon import gunluk
            a,b=rows[source]['name'],rows[target]['name']
            gunluk(c,actor,'unvan',source,a,'Birleştirildi → '+b+(' (%d kadro kaydı taşındı)'%len(kadro) if kadro else ''));gunluk(c,actor,'unvan',target,b,'"'+a+'" unvanı bu unvana birleştirildi')
            self.store.audit(c,actor,str(source),'title.merge>%s'%target)
            return {'moved':len(subs),'targetId':target,'units':birim}

    def delete(self,actor,ident,d):
        """Yalniz hic kullanilmamis (kimseye bagli olmayan, baska unvanin birlestirme hedefi olmayan) unvan silinir."""
        shape(d,('version',));ident=uuid(ident)
        with self.store.tx() as c:
            c.execute(BIRIM_KILIDI);c.execute('SELECT pg_advisory_xact_lock(8216002)')
            old=c.execute('SELECT version,name FROM aidexa_people.titles WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not old: raise Missing('Unvan bulunamadı')
            if old['version']!=version(d['version']): raise Conflict('Unvan değişti. Güncel bilgiyi yeniden alın.')
            if c.execute('SELECT 1 FROM aidexa_people.person_titles WHERE title_id=%s LIMIT 1',(ident,)).fetchone() or c.execute('SELECT 1 FROM aidexa_people.titles WHERE merged_into=%s LIMIT 1',(ident,)).fetchone(): raise Conflict('Kullanılan unvan silinemez; pasifleştirin veya birleştirin')
            if c.execute('SELECT 1 FROM aidexa_people.unit_titles WHERE title_id=%s LIMIT 1',(ident,)).fetchone(): raise Conflict('Bir birimin kadrosunda tanımlı unvan silinemez; pasifleştirin veya birleştirin')
            self._yonetici_bos(c,old['name'],'silinemedi')
            from .organizasyon import gunluk
            c.execute('DELETE FROM aidexa_people.titles WHERE id=%s',(ident,));gunluk(c,actor,'unvan',ident,old['name'],'Unvan silindi');self.store.audit(c,actor,str(ident),'title.delete')
            return {'deleted':True}

    # ---- kisi baglantisi (db.put_person tarafindan ayni islem icinde cagrilir) ----
    def set_person_titles(self,c,actor,sub,title_ids):
        ids=[]
        if not isinstance(title_ids,list) or len(title_ids)>MAX_PER_PERSON: raise Invalid('En fazla %d unvan seçilebilir'%MAX_PER_PERSON)
        for t in title_ids:
            u=uuid(t)
            if u not in ids: ids.append(u)
        rows={r['id']:r for r in c.execute('SELECT id,active,merged_into FROM aidexa_people.titles WHERE id=ANY(%s)',(ids,)).fetchall()} if ids else {}
        have={r['title_id'] for r in c.execute('SELECT title_id FROM aidexa_people.person_titles WHERE person_subject=%s',(sub,)).fetchall()}
        for u in ids:
            r=rows.get(u)
            if not r or r['merged_into']: raise Invalid('Geçersiz unvan')
            if not r['active'] and u not in have: raise Invalid('Pasif unvan seçilemez')
        c.execute('DELETE FROM aidexa_people.person_titles WHERE person_subject=%s AND NOT (title_id=ANY(%s))',(sub,ids))
        for u in ids: c.execute('INSERT INTO aidexa_people.person_titles(person_subject,title_id) VALUES(%s,%s) ON CONFLICT DO NOTHING',(sub,u))
        self._refresh_person_text(c,None,sub)
        if set(ids)!=have: self.store.audit(c,actor,sub,'person.titles')

    def _refresh_person_text(self,c,title_id,sub=None):
        """Uyumluluk: eski person.title sutununu secilen unvanlarin virgullu (Turkce alfabetik) metniyle esler."""
        subs=[sub] if sub else [r['person_subject'] for r in c.execute('SELECT person_subject FROM aidexa_people.person_titles WHERE title_id=%s',(title_id,)).fetchall()]
        for s in subs:
            names=tr_sorted([r['name'] for r in c.execute('SELECT t.name FROM aidexa_people.person_titles pt JOIN aidexa_people.titles t ON t.id=pt.title_id WHERE pt.person_subject=%s',(s,)).fetchall()])
            c.execute('UPDATE aidexa_people.person SET title=%s WHERE subject=%s',(', '.join(names)[:200],s))
