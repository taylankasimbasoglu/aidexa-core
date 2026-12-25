"""A-30: Egitim ve yetkinlik katalogu (gruplu, Turkce alfabetik). Yalniz yonetici (admin+MFA) yazar; her yazma denetim kaydi (audit) uretir.
Ad esitligi titles.py ile ayni anahtar (title_key: Turkce buyuk/kucuk harf duyarsiz, bosluklari sadelestirilmis); SQL tarafinda 032 migration'indaki translate ile birebir ayni.
Iki katalog ayni kodu paylasir (tablo adlari yalniz bu sabit sozlukten gelir, kullanici girdisinden degil)."""
from uuid import uuid4
from .domain import Invalid, Conflict, Missing, shape, boolean, version
from .db import uuid
from .titles import title_key, tr_sort_key, clean_name

KINDS={
 'training':dict(groups='training_groups',items='trainings',records='learning_record',link='training_id',lock=8216003,word='eğitim',Word='Eğitim',audit='training'),
 'competency':dict(groups='competency_groups',items='competencies',records='skill_record',link='competency_id',lock=8216004,word='yetkinlik',Word='Yetkinlik',audit='competency'),
}
TRANSFERRED_GROUP='Aktarılan'
TRANSFERRED_ORDER=90

def group_sort_key(g):
    return (g['sort_order'],tr_sort_key(g['name']))

class Catalog:
    def __init__(self,store,kind):
        if kind not in KINDS: raise Invalid('Katalog türü geçersiz')
        self.store=store;self.kind=kind;k=KINDS[kind]
        self.G='aidexa_people.'+k['groups'];self.I='aidexa_people.'+k['items'];self.R='aidexa_people.'+k['records'];self.L=k['link']
        self.lock_id=k['lock'];self.word=k['word'];self.Word=k['Word'];self.audit_name=k['audit']

    # ---- okuma ----
    def catalog(self,include_inactive=False):
        """Gruplar (sort_order, sonra Turkce alfabetik) ve ogeler (grup sirasi, sonra Turkce alfabetik). Birlestirilmis/pasif ogeler yalniz include_inactive ile."""
        sessions=(' + (SELECT count(*) FROM aidexa_people.training_sessions s WHERE s.training_id=t.id)' if self.kind=='training' else '')
        with self.store.tx() as c:
            groups=c.execute(f'SELECT id,name,sort_order,active FROM {self.G}').fetchall()
            rows=c.execute(f'SELECT t.id,t.name,t.group_id,t.active,t.merged_into,t.version,((SELECT count(*) FROM {self.R} r WHERE r.{self.L}=t.id){sessions}) AS used_count FROM {self.I} t'+('' if include_inactive else ' WHERE t.active')).fetchall()
        groups.sort(key=group_sort_key)
        gname={g['id']:g['name'] for g in groups};order={g['id']:i for i,g in enumerate(groups)}
        items=[{**r,'group_name':gname.get(r['group_id'])} for r in rows]
        items.sort(key=lambda r:(order.get(r['group_id'],999),tr_sort_key(r['name'])))
        return {'groups':[g for g in groups if include_inactive or g['active']],'items':items}

    # ---- yazma ----
    def _resolve(self,c,key):
        """Anahtara uyan oge; birlestirilmis ise hedefine kadar izlenir."""
        sel=f'SELECT id,name,group_id,active,merged_into,version FROM {self.I} WHERE '
        r=c.execute(sel+'name_key=%s',(key,)).fetchone();seen=0
        while r and r['merged_into'] and seen<20:
            r=c.execute(sel+'id=%s',(r['merged_into'],)).fetchone();seen+=1
        return r

    def _group_ok(self,c,gid):
        return c.execute(f'SELECT 1 FROM {self.G} WHERE id=%s AND active',(gid,)).fetchone() is not None

    def add(self,actor,d):
        """Listede olmayan ogeyi ekler. Grup zorunludur. Ayni ad (Turkce buyuk/kucuk harf duyarsiz, kirpilmis) varsa YENI KAYIT ACILMAZ; mevcut oge doner."""
        shape(d,('name','groupId'))
        name=clean_name(d['name'],180);gid=uuid(d['groupId']);key=title_key(name)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(self.lock_id,))
            if not self._group_ok(c,gid): raise Invalid(f'{self.Word} grubu seçin')
            ex=self._resolve(c,key)
            if ex:
                if not ex['active']: raise Conflict(f'Bu {self.word} pasif durumda; Ayarlar ve Tanımlar ekranından etkinleştirin')
                return {'created':False,'id':ex['id'],'name':ex['name'],'groupId':ex['group_id']}
            r=c.execute(f'INSERT INTO {self.I}(id,name,name_key,group_id,created_by) VALUES(%s,%s,%s,%s,%s) RETURNING id,name,group_id',(uuid4(),name,key,gid,actor)).fetchone()
            self.store.audit(c,actor,str(r['id']),self.audit_name+'.create')
            return {'created':True,'id':r['id'],'name':r['name'],'groupId':r['group_id']}

    def _touch_records(self,c,ident,name):
        """Kayitlardaki uyumluluk basligini (title) katalog adiyla esler; surum artar."""
        return c.execute(f'UPDATE {self.R} SET title=%s,version=version+1,updated_at=clock_timestamp() WHERE {self.L}=%s',(name,ident)).rowcount

    def update(self,actor,ident,d):
        """Yeniden adlandir / grup degistir / pasiflestir. Alanlar verilmezse korunur. Yeniden adlandirma bagli kayitlarin basligina da yansir."""
        shape(d,('version',),('name','groupId','active'))
        ident=uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(self.lock_id,))
            old=c.execute(f'SELECT * FROM {self.I} WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not old: raise Missing(f'{self.Word} bulunamadı')
            if old['version']!=version(d['version']): raise Conflict(f'{self.Word} değişti. Güncel bilgiyi yeniden alın.')
            if old['merged_into']: raise Conflict(f'Birleştirilmiş {self.word} değiştirilemez')
            name=clean_name(d['name'],180) if 'name' in d else old['name']
            key=title_key(name);gid=uuid(d['groupId']) if 'groupId' in d else old['group_id']
            active=boolean(d['active']) if 'active' in d else old['active']
            if gid!=old['group_id'] and not self._group_ok(c,gid): raise Invalid(f'{self.Word} grubu seçin')
            if c.execute(f'SELECT id FROM {self.I} WHERE name_key=%s AND id<>%s',(key,ident)).fetchone(): raise Conflict(f'Bu adla başka bir {self.word} zaten var')
            c.execute(f'UPDATE {self.I} SET name=%s,name_key=%s,group_id=%s,active=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(name,key,gid,active,ident))
            if name!=old['name']: self._touch_records(c,ident,name)
            self.store.audit(c,actor,str(ident),self.audit_name+'.update')
            return {'id':ident,'version':old['version']+1}

    def merge(self,actor,source,d):
        """source ogesini hedefe birlestirir: kayitlar (ve egitim oturumlari) hedefe baglanir, kaynak pasif ve 'birlestirildi' olur. Kullanilan oge silinmez.
        Yetkinlikte ayni kisinin kaynak ve hedefte iki aktif kaydi varsa daha eski degerlendirme pasiflestirilir (silinmez)."""
        shape(d,('targetId','version'))
        source=uuid(source);target=uuid(d['targetId'])
        if source==target: raise Invalid(f'Bir {self.word} kendisiyle birleştirilemez')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(self.lock_id,))
            rows={r['id']:r for r in c.execute(f'SELECT * FROM {self.I} WHERE id=ANY(%s) FOR UPDATE',([source,target],)).fetchall()}
            if source not in rows or target not in rows: raise Missing(f'{self.Word} bulunamadı')
            if rows[source]['version']!=version(d['version']): raise Conflict(f'{self.Word} değişti. Güncel bilgiyi yeniden alın.')
            if rows[source]['merged_into']: raise Conflict(f'Bu {self.word} zaten birleştirilmiş')
            if not rows[target]['active'] or rows[target]['merged_into']: raise Conflict(f'Hedef {self.word} aktif olmalı')
            tname=rows[target]['name'];dups=0
            if self.kind=='competency':
                dups=c.execute(f"""UPDATE {self.R} s SET active=false,version=s.version+1,updated_at=clock_timestamp() FROM {self.R} t
                  WHERE s.{self.L}=%s AND t.{self.L}=%s AND s.subject=t.subject AND s.active AND t.active AND s.assessed<=t.assessed""",(source,target)).rowcount
                dups+=c.execute(f"""UPDATE {self.R} t SET active=false,version=t.version+1,updated_at=clock_timestamp() FROM {self.R} s
                  WHERE s.{self.L}=%s AND t.{self.L}=%s AND s.subject=t.subject AND s.active AND t.active AND s.assessed>t.assessed""",(source,target)).rowcount
            moved=c.execute(f'UPDATE {self.R} SET {self.L}=%s,title=%s,version=version+1,updated_at=clock_timestamp() WHERE {self.L}=%s',(target,tname,source)).rowcount
            if self.kind=='training': c.execute('UPDATE aidexa_people.training_sessions SET training_id=%s,version=version+1,updated_at=clock_timestamp() WHERE training_id=%s',(target,source))
            c.execute(f'UPDATE {self.I} SET merged_into=%s WHERE merged_into=%s',(target,source))
            c.execute(f'UPDATE {self.I} SET active=false,merged_into=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(target,source))
            self.store.audit(c,actor,str(source),'%s.merge>%s'%(self.audit_name,target))
            return {'moved':moved,'deactivatedDuplicates':dups,'targetId':target}

    def delete(self,actor,ident,d):
        """Yalniz hic kullanilmamis (kayda/oturuma bagli olmayan, baska ogenin birlestirme hedefi olmayan) oge silinir."""
        shape(d,('version',));ident=uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(self.lock_id,))
            old=c.execute(f'SELECT version,merged_into FROM {self.I} WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not old: raise Missing(f'{self.Word} bulunamadı')
            if old['version']!=version(d['version']): raise Conflict(f'{self.Word} değişti. Güncel bilgiyi yeniden alın.')
            if old['merged_into']: raise Conflict(f'Birleştirilmiş {self.word} silinemez; eski adı hedefe yönlendirmek için korunur')
            used=c.execute(f'SELECT 1 FROM {self.R} WHERE {self.L}=%s LIMIT 1',(ident,)).fetchone() or c.execute(f'SELECT 1 FROM {self.I} WHERE merged_into=%s LIMIT 1',(ident,)).fetchone()
            if not used and self.kind=='training': used=c.execute('SELECT 1 FROM aidexa_people.training_sessions WHERE training_id=%s LIMIT 1',(ident,)).fetchone()
            if used: raise Conflict(f'Kullanılan {self.word} silinemez; pasifleştirin veya birleştirin')
            c.execute(f'DELETE FROM {self.I} WHERE id=%s',(ident,));self.store.audit(c,actor,str(ident),self.audit_name+'.delete')
            return {'deleted':True}

    # ---- kayit baglantisi (development.put ayni islem icinde cagirir) ----
    def link(self,c,actor,item_id,title,current=None):
        """Kayit icin katalog ogesini cozer: (id, ad). item_id verilmisse o oge (pasif ise yalniz kaydin mevcut ogesiyse); verilmemisse (eski istemci) basliga gore eslestirilir,
        yoksa 'Aktarılan' grubunda olusturulur."""
        if item_id is not None:
            r=c.execute(f'SELECT id,name,active,merged_into FROM {self.I} WHERE id=%s FOR SHARE',(uuid(item_id),)).fetchone()
            if not r or r['merged_into']: raise Invalid(f'Geçersiz {self.word}')
            if not r['active'] and r['id']!=current: raise Invalid(f'Pasif {self.word} seçilemez')
            return r['id'],r['name']
        name=clean_name(title,180);key=title_key(name)
        c.execute('SELECT pg_advisory_xact_lock(%s)',(self.lock_id,))
        ex=self._resolve(c,key)
        if ex: return ex['id'],ex['name']
        g=c.execute(f'SELECT id FROM {self.G} WHERE name_key=%s',(title_key(TRANSFERRED_GROUP),)).fetchone()
        if not g: raise Invalid(f'Listeden bir {self.word} seçin')
        r=c.execute(f'INSERT INTO {self.I}(id,name,name_key,group_id,created_by) VALUES(%s,%s,%s,%s,%s) RETURNING id,name',(uuid4(),name,key,g['id'],actor)).fetchone()
        self.store.audit(c,actor,str(r['id']),self.audit_name+'.create')
        return r['id'],r['name']

    # ---- İnsan Kaynakları ekranları (hr_records.save ayni islem icinde cagirir) ----
    def adlar(self,c,idler):
        """{kimlik: (geçerli kimlik, ad)}; birlestirilmis ogede hedefi doner (merge zinciri tek adimda tutulur)."""
        rows=c.execute(f'SELECT s.id,t.id AS hedef,t.name FROM {self.I} s JOIN {self.I} t ON t.id=COALESCE(s.merged_into,s.id) WHERE s.id=ANY(%s::uuid[])',(list(set(idler)),)).fetchall()
        return {str(r['id']):(str(r['hedef']),r['name']) for r in rows}

    def ata(self,c,actor,item_id,name,group):
        """Kimlik yoksa ada uyan mevcut ogeyi, o da yoksa verilen grupta yeni ogeyi doner; kimlik varsa ad degisikligini kataloga isler."""
        name=clean_name(name,180);key=title_key(name)
        c.execute('SELECT pg_advisory_xact_lock(%s)',(self.lock_id,))
        ex=self._resolve(c,key)
        if item_id is None:
            if ex:
                if not ex['active']: raise Conflict(f'Bu {self.word} katalogda pasif durumda; önce katalogdan etkinleştirilmeli')
                return str(ex['id'])
            g=c.execute(f'SELECT id FROM {self.G} WHERE active ORDER BY (name_key=%s) DESC,sort_order,name LIMIT 1',(title_key(group),)).fetchone()
            if not g: raise Invalid(f'{self.Word} grubu bulunamadı')
            r=c.execute(f'INSERT INTO {self.I}(id,name,name_key,group_id,created_by) VALUES(%s,%s,%s,%s,%s) RETURNING id',(uuid4(),name,key,g['id'],actor)).fetchone()
            self.store.audit(c,actor,str(r['id']),self.audit_name+'.create');return str(r['id'])
        old=c.execute(f'SELECT name FROM {self.I} WHERE id=%s FOR UPDATE',(uuid(item_id),)).fetchone()
        if not old: raise Missing(f'{self.Word} bulunamadı')
        if old['name']!=name:
            if c.execute(f'SELECT 1 FROM {self.I} WHERE name_key=%s AND id<>%s',(key,uuid(item_id))).fetchone(): raise Conflict(f'Bu adla katalogda başka bir {self.word} zaten var')
            c.execute(f'UPDATE {self.I} SET name=%s,name_key=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(name,key,uuid(item_id)))
            self._touch_records(c,uuid(item_id),name);self.store.audit(c,actor,str(item_id),self.audit_name+'.update')
        return str(item_id)
