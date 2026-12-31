"""EXA-121: Personel Listesi, Personel Kartı ve Çalışan Karnesi'nin sonradan açılan kayıtları (migrations/067, 068).

- Kariyer hareketi talebi (onay akışı) ve ileri tarihli hareket: MovementRequests. Tarihi gelen hareket ilk istekte işlenir.
- Kayıt defteri 'kart' alanı (hr_records.py): çalışan ve özlük belge türleri, deneme kuralı, kişinin yaka tipi ve metin imzaları, işten ayrılış.
- Yumuşak silme: arsivle() silinen satırı deleted_row'a kopyalar; uygulama bu tabloyu okuyamaz.
- Disiplin kaydı ve aday özgeçmişi: hassas.py kasasıyla şifreli; etkin görev yetkisi ister, her açılış görüntüleme kaydına yazılır.
- Son değişiklikler: denetim kaydının yalnız personele ait satırları (personnel_change görünümü); değer dönmez.
"""
import hashlib
import json
import re
import threading
from datetime import timedelta
from uuid import uuid4
from psycopg.types.json import Jsonb
from .db import uuid
from .domain import Conflict, Forbidden, Invalid, Missing, day, shape, text, today, version
from .hassas import ALANLAR, BELGE_BAYT, BELGELER, YETKI_YOK, belge_adi, belge_coz
from .hr_records import HrRecords, kucuk

IK_BIRIM_KODU = 'IKM'  # İnsan Kaynakları Müdürlüğü (036); birimin adı değişse de hatırlatma birimin başına gider
BELGE_TUR = re.compile(r'[a-z][a-z_]{1,39}')
SAGLIK_ADI = re.compile(r'sağlık|saglik|muayene|engel|kan grubu|rapor|aşı|tahlil')
NEDENLER = {'istifa': 'İstifa', 'emeklilik': 'Emeklilik', 'fesih': 'İşveren feshi', 'ikale': 'Karşılıklı anlaşma (ikale)', 'sure': 'Sözleşme süresinin bitimi', 'devir': 'Kurum dışına devir'}
RIZA = ('m3', 'm4', 'm5')  # yalnız açık rıza metinlerinde "Rıza vermedi" seçilir


def arsivle(c, actor, sub, kaynak, kayit, veri):
    """Silinen satırın son hali. Silmeyle aynı işlemde yazılır; yazılamazsa silme de olmaz."""
    c.execute('INSERT INTO aidexa_people.deleted_row(source,row_id,subject,data,deleted_by) VALUES(%s,%s,%s,%s,%s)', (kaynak, str(kayit or ''), sub, Jsonb(json.loads(json.dumps(veri, default=str))), actor))


def silinen_satirlar(eski, yeni):
    """Listeden kalkan satırlar: yeni listede birebir karşılığı olmayan ve ilk alanı (ad) da kalmayanlar; düzenlenen satır silinmiş sayılmaz."""
    adlar = {str(r.get('name', '')).casefold() for r in yeni}
    return [r for r in eski if r not in yeni and str(r.get('name', '')).casefold() not in adlar]


def ayrilis_acik(c, sub): return bool(c.execute("SELECT 1 FROM aidexa_people.hr_record WHERE kind='kayrilis' AND subject=%s", (sub,)).fetchone())


# ---------- Kayıt defteri 'kart' alanının kuralları (hr_records.KURAL)
def kart_kural(D, degisen):
    tur, belge = D['kturu'], D['kbelge']
    for t, mesaj in ((tur, 'Bu adla bir çalışan türü zaten var'), (belge, 'Bu adla bir özlük belge türü zaten var')):
        adlar = [kucuk(r['data']['ad']) for r in t.values()]
        if len(set(adlar)) != len(adlar): raise Conflict(mesaj)
    for k, r in (('kkart', D['kkart']), ('kayrilis', D['kayrilis'])):
        kisi = [x['subject'] for x in r.values()]
        if len(set(kisi)) != len(kisi): raise Conflict('Bu personel için kayıt zaten var; ekran yenilendi')
    kodlar = [r['data']['kod'] for r in belge.values()]
    if len(set(kodlar)) != len(kodlar): raise Conflict('Belge türü kodu zaten kullanılıyor')
    for t, _, eski, yeni in degisen:
        e, y = eski and eski['data'], yeni and yeni['data']
        if t == 'kturu':
            if not any(r['data']['aktif'] for r in tur.values()): raise Conflict('Son aktif çalışan türü silinemez ve pasife alınamaz')
            if y and y['kod'] != (e['kod'] if e else None): raise Invalid('Çalışan türünün kodu değiştirilemez')
            if e and y is None and any(r['data']['tur'] == eski['id'] for r in D['kkart'].values()): raise Conflict('Bu çalışan türü kullanımda; silinemez, pasife alabilirsiniz')
            if e and y and (e['deneme'], e['belirli']) != (y['deneme'], y['belirli']) and e['kod']: raise Conflict('Bu üç temel türün deneme ve süre kuralı değiştirilemez; yeni bir tür ekleyin')
        elif t == 'kbelge' and y:
            if e and y['kod'] != e['kod']: raise Invalid('Belge türünün kodu değiştirilemez')
            if not e and not y['kod'].startswith('ek_'): raise Invalid('Belge türü kodu geçersiz')
            if not y['saglik'] and ((e and e['saglik']) or SAGLIK_ADI.search(kucuk(y['ad']))): raise Invalid('Sağlıkla ilgili belge türü sağlık verisi olarak işaretlenmeli')
        elif t == 'kdeneme' and y:
            if y['varsayilan'] > y['azami']: raise Invalid('Varsayılan süre azami süreyi aşamaz')
            gunler = [x.strip() for x in y['hatirlat'].split(',')]
            if not all(re.fullmatch(r'[0-9]{1,2}', x) and int(x) <= 90 for x in gunler): raise Invalid('Hatırlatma günlerini 0–90 arası rakamlarla, virgülle ayırarak yazın')
        elif t == 'kkart' and y:
            if len({m['id'] for m in y['metin']}) != len(y['metin']): raise Invalid('Bir metin birden fazla yazılmış')
            for m in y['metin']:
                if m['d'] == 'red' and m['id'] not in RIZA: raise Invalid('Rıza vermedi yalnız açık rıza metinlerinde seçilir')
                if (m['d'] == 'imza') != bool(m['t']): raise Invalid('İmza tarihi yalnız imzalanan metinde ve zorunludur')
                if m['t'] and m['t'] > today().isoformat(): raise Invalid('İmza tarihi bugünden ileri olamaz')
            if y['tur'] and y['tur'] not in tur: raise Invalid('Çalışan türü bulunamadı')
            if y['tur'] and not tur[y['tur']]['data']['aktif'] and not (e and e['tur'] == y['tur']): raise Invalid('Pasif çalışan türü seçilemez')
        elif t == 'kayrilis':
            if e and e['durum'] == 'bitti': raise Conflict('Tamamlanmış ayrılış değiştirilemez')
            if y is None: continue
            if e is None:
                if y['durum'] != 'surec': raise Invalid('Ayrılış, süreç açılarak başlar')
                if y['tarih'] < today().isoformat(): raise Invalid('Ayrılış tarihi bugünden önce olamaz')
            elif any(e[k] != y[k] for k in ('tarih', 'neden', 'ac')): raise Conflict('Ayrılış tarihi ve nedeni süreç açıkken değişmez; süreci iptal edip yeniden başlatın')
            if y['neden'] in ('fesih', 'ikale') and len(y['ac']) < 10: raise Invalid('Bu neden için açıklama (en az 10 karakter) zorunludur')
            if y['durum'] == 'bitti' and not (y['borcOk'] and y['kidemOk'] and all(y['hesap'])): raise Conflict('Ayrılış tamamlanamaz: kontrol listesinde açık madde var')


class PersonelEk:
    def __init__(self, store, personnel, hassas, hr_records=None):
        self.store, self.personnel, self.h = store, personnel, hassas
        self.kayit = hr_records or HrRecords(store); self._gun, self._kilit = None, threading.Lock()

    # ---------- 'kart' kayıt alanı: veritabanı isteyen denetimler aynı işlemdedir
    def kart_yaz(self, actor, d, ik=False): return self.kayit.save(actor, 'kart', d, ik, sonra=lambda c, degisen: self._kart_sonra(c, actor, degisen))

    def _kart_sonra(self, c, actor, degisen):
        for tur, _, eski, yeni in degisen:
            if tur == 'kbelge' and yeni is None and c.execute('SELECT 1 FROM aidexa_people.hassas_belge WHERE tur=%s LIMIT 1', (eski['data']['kod'],)).fetchone():
                raise Conflict('Bu belge türünde yüklenmiş belge var; silinemez, pasife alabilirsiniz')
            if tur == 'kturu' and yeni is None and eski['data']['kod']:
                raise Conflict('Bu üç temel tür silinemez; pasife alabilirsiniz')
            if tur != 'kayrilis' or yeni is None: continue
            sub, y = yeni['subject'], yeni['data']
            p = c.execute('SELECT start_date,active FROM aidexa_people.person WHERE subject=%s FOR UPDATE', (sub,)).fetchone()
            if eski is None:
                if not p['active']: raise Invalid('Pasif personel için ayrılış süreci açılamaz')
                if c.execute("SELECT 1 FROM aidexa_people.movement_request WHERE subject=%s AND status IN ('pending','planned')", (sub,)).fetchone(): raise Conflict('Bekleyen veya planlı bir kariyer hareketi var; önce sonuçlandırın')
                if p['start_date'] and y['tarih'] < p['start_date'].isoformat(): raise Invalid('Ayrılış tarihi işe girişten önce olamaz')
            elif y['durum'] == 'bitti':
                if c.execute("SELECT 1 FROM aidexa_people.hr_record WHERE kind='zdemirbas' AND subject=%s", (sub,)).fetchone(): raise Conflict('Üzerinde zimmet var; önce Zimmet Paneli\'nden iade alın')
                if c.execute('SELECT 1 FROM aidexa_people.filo_zimmet WHERE kisi=%s AND iade IS NULL', (sub,)).fetchone(): raise Conflict('Üzerinde araç zimmeti var; önce Araç ve Filo\'dan iade alın')
                if c.execute("SELECT 1 FROM aidexa_people.staff_delegation WHERE status='active' AND ends>=%s AND %s IN (principal,deputy)", (today(), sub)).fetchone(): raise Conflict('Açık vekaleti var; önce sonlandırın')
                neden = (NEDENLER[y['neden']] + (' · ' + y['ac'] if y['ac'] else ''))[:200]
                c.execute('INSERT INTO aidexa_people.person_detail(subject,leave_date,leave_reason,updated_by) VALUES(%s,%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET leave_date=EXCLUDED.leave_date,leave_reason=EXCLUDED.leave_reason,updated_by=EXCLUDED.updated_by,version=aidexa_people.person_detail.version+1,updated_at=clock_timestamp()',
                          (sub, day(y['tarih']), neden, actor))
                self.store.audit(c, actor, sub, 'person.leave')

    # ---------- Kariyer hareketi talebi ve ileri tarihli hareket
    ISTEK = 'id,kind,effective,title_ids,unit_id,old_title,new_title,old_unit,new_unit,reason,document_no,status,steps,note,version,created_at'

    def hareketler(self, sub):
        self.vadesi_gelen()
        with self.store.tx() as c:
            rows = c.execute('SELECT ' + self.ISTEK + " FROM aidexa_people.movement_request WHERE subject=%s ORDER BY status IN ('pending','planned') DESC,created_at DESC LIMIT 50", (sub,)).fetchall()
            return {'items': [dict(r, id=str(r['id']), steps=self._adimlar(c, r['steps'])) for r in rows], 'today': today(), 'changes': self._degisiklik(c, 'WHERE v.target=%s', (sub,), 10)}

    @staticmethod
    def _adimlar(c, steps):
        ad = {r['subject']: ' '.join(filter(None, (r['first_name'], r['last_name']))) for r in c.execute('SELECT subject,first_name,last_name FROM aidexa_people.person WHERE subject=ANY(%s)', ([s['kisi'] for s in steps if s['kisi']],)).fetchall()} if steps else {}
        return [{'rol': s['rol'], 'kisi': ad.get(s['kisi'], ''), 'ok': s['ok'], 'at': s.get('at')} for s in steps]

    def _zincir(self, c, sub, unit):
        """Onay sırası: şimdiki doğrudan amir, birim değişiyorsa yeni birimin başı, son olarak İnsan Kaynakları."""
        amir = self.personnel._graph(c)[3].get(sub, {}).get('manager'); out = [{'rol': 'Doğrudan amir', 'kisi': amir, 'ok': False}] if amir else []
        yeni = c.execute('SELECT manager_subject FROM aidexa_people.units WHERE id=%s', (unit,)).fetchone() if unit else None
        if yeni and yeni['manager_subject'] and yeni['manager_subject'] not in (amir, sub): out.append({'rol': 'Yeni birimin amiri', 'kisi': yeni['manager_subject'], 'ok': False})
        return out + [{'rol': 'İnsan Kaynakları', 'kisi': None, 'ok': False}]

    def hareket_ac(self, actor, sub, ident, d):
        """mode 'isle': onayı alınmış ileri tarihli hareket planlanır. 'akis': onay adımları açılır. Bugün geçerli hareket movements ucundan işlenir."""
        shape(d, ('version', 'kind', 'effective', 'titleIds', 'unitId', 'reason', 'documentNo', 'mode')); ident = uuid(ident)
        if d['mode'] not in ('isle', 'akis'): raise Invalid('Kayıt şeklini seçin')
        govde = {k: v for k, v in d.items() if k != 'mode'}
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            x = self.personnel.hareket_denetle(c, sub, govde)
            if d['mode'] == 'isle' and x['when'] <= today(): raise Invalid('Tarihi gelmiş hareket doğrudan işlenir')
            if (x['when'] - today()).days > 730: raise Invalid('Geçerlilik tarihi en çok iki yıl sonrası olabilir')
            if c.execute("SELECT 1 FROM aidexa_people.movement_request WHERE subject=%s AND status IN ('pending','planned')", (sub,)).fetchone(): raise Conflict('Bu personelin bekleyen veya planlı bir hareketi var; önce sonuçlandırın')
            adim = self._zincir(c, sub, x['unit'] if not x['same_unit'] else None) if d['mode'] == 'akis' else []
            yeni = ', '.join(r['name'] for r in c.execute('SELECT name FROM aidexa_people.titles WHERE id=ANY(%s) ORDER BY name', (x['ids'],)).fetchall())
            r = c.execute('INSERT INTO aidexa_people.movement_request(id,subject,kind,effective,title_ids,unit_id,old_title,new_title,old_unit,new_unit,reason,document_no,status,steps,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING version',
                          (ident, sub, d['kind'], x['when'], Jsonb([str(i) for i in x['ids']]), x['unit'], x['p']['title'] or '', yeni[:400], x['eski_birim'], x['yeni_birim'], x['reason'], x['doc'], 'pending' if adim else 'planned', Jsonb(adim), actor)).fetchone()
            self.store.audit(c, actor, sub, 'movement.request' if adim else 'movement.plan')
        return {'id': str(ident), 'version': r['version'], 'status': 'pending' if adim else 'planned'}

    def hareket_karar(self, actor, sub, ident, d):
        shape(d, ('version', 'action', 'note')); ident = uuid(ident); v = version(d['version']); act = d['action']; note = text(d['note'] or '', 300, False)
        if act not in ('approve', 'reject', 'cancel'): raise Invalid('Geçersiz işlem')
        if act == 'reject' and len(note) < 5: raise Invalid('Ret gerekçesi en az 5 karakter olmalıdır')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            r = c.execute('SELECT * FROM aidexa_people.movement_request WHERE id=%s AND subject=%s FOR UPDATE', (ident, sub)).fetchone()
            if not r: raise Missing('Hareket kaydı bulunamadı')
            if r['version'] != v or r['status'] not in (('pending', 'planned') if act == 'cancel' else ('pending',)): raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın.')
            if act != 'approve':
                durum = 'rejected' if act == 'reject' else 'cancelled'
                self._durum(c, ident, durum, 'Reddedildi: ' + note if act == 'reject' else 'İK tarafından geri çekildi.' + (' ' + note if note else ''), r['steps'])
                self.store.audit(c, actor, sub, 'movement.' + act); return {'id': str(ident), 'status': durum}
            adim = r['steps']; i = next(n for n, s in enumerate(adim) if not s['ok'])
            adim[i] = {**adim[i], 'ok': True, 'kim': actor, 'at': today().isoformat()}
            self.store.audit(c, actor, sub, 'movement.approve')
            if not all(s['ok'] for s in adim): self._durum(c, ident, 'pending', '', adim); return {'id': str(ident), 'status': 'pending'}
            if r['effective'] > today(): self._durum(c, ident, 'planned', 'Onay akışı tamamlandı.', adim); return {'id': str(ident), 'status': 'planned'}
            self._isle(c, actor, r); self._durum(c, ident, 'applied', 'Onay akışı tamamlandı.', adim)
        return {'id': str(ident), 'status': 'applied'}

    @staticmethod
    def _durum(c, ident, durum, note, steps):
        c.execute('UPDATE aidexa_people.movement_request SET status=%s,note=%s,steps=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s', (durum, note[:300], Jsonb(steps), ident))

    def _isle(self, c, actor, r):
        p = self.personnel._person(c, r['subject'], lock=True)
        x = self.personnel.hareket_denetle(c, r['subject'], {'version': p['version'], 'kind': r['kind'], 'effective': r['effective'].isoformat(), 'titleIds': r['title_ids'], 'unitId': str(r['unit_id']) if r['unit_id'] else None, 'reason': r['reason'], 'documentNo': r['document_no']})
        self.personnel.hareket_isle(c, actor, r['subject'], uuid4(), r['kind'], x)

    def vadesi_gelen(self):
        """Tarihi gelen planlı hareketleri işler. Günde bir kez (süreç başına) çalışır; bir kaydın kuralı tutmazsa diğerleri işlenir, o kayıt nedeniyle planlı kalır."""
        t = today()
        if self._gun == t: return
        with self._kilit:
            if self._gun == t: return
            with self.store.tx() as c: L = c.execute("SELECT id FROM aidexa_people.movement_request WHERE status='planned' AND effective<=%s ORDER BY effective,created_at LIMIT 500", (t,)).fetchall()
            for x in L:
                try:
                    with self.store.tx() as c:
                        c.execute('SELECT pg_advisory_xact_lock(8216001)')
                        r = c.execute("SELECT * FROM aidexa_people.movement_request WHERE id=%s AND status='planned' FOR UPDATE", (x['id'],)).fetchone()
                        if not r: continue
                        self._isle(c, r['created_by'], r); self._durum(c, r['id'], 'applied', 'Geçerlilik tarihi geldi, işlendi.', r['steps'])
                except (Invalid, Conflict, Missing) as e:
                    with self.store.tx() as c: c.execute("UPDATE aidexa_people.movement_request SET note=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s AND status='planned' AND note IS DISTINCT FROM %s", (('İşlenemedi: ' + str(e))[:300],) + (x['id'], ('İşlenemedi: ' + str(e))[:300]))
            with self.store.tx() as c: self._deneme_hatirlat(c, t)
            self._gun = t

    def _deneme_hatirlat(self, c, t):
        """Deneme bitişi yaklaşan kişinin amirine ve İnsan Kaynakları biriminin başına uygulama içi bildirim. Aynı eşik için bir kez gider."""
        k = c.execute("SELECT data FROM aidexa_people.hr_record WHERE kind='kdeneme' LIMIT 1").fetchone()
        gunler = sorted(int(x) for x in re.findall(r'\d+', k['data'].get('hatirlat') or '')) if k else []
        if not gunler: return
        L = c.execute('SELECT d.subject,d.probation_end,p.first_name,p.last_name FROM aidexa_people.person_detail d JOIN aidexa_people.person p ON p.subject=d.subject WHERE p.active AND d.probation_end BETWEEN %s AND %s ORDER BY d.probation_end LIMIT 1000', (t, t + timedelta(days=gunler[-1]))).fetchall()
        if not L: return
        amir = self.personnel._graph(c)[3]
        ik = {r['manager_subject'] for r in c.execute("SELECT manager_subject FROM aidexa_people.units WHERE active AND manager_subject IS NOT NULL AND (code=%s OR name LIKE %s)", (IK_BIRIM_KODU, 'İnsan Kaynakları%')).fetchall()}
        for r in L:
            kalan = (r['probation_end'] - t).days; esik = next(g for g in gunler if g >= kalan)
            ad = 'Deneme süresi bitiyor · ' + ' '.join(filter(None, (r['first_name'], r['last_name']))) + ' · ' + r['probation_end'].strftime('%d.%m.%Y')
            for hedef in (ik | {amir.get(r['subject'], {}).get('manager')}) - {None, r['subject']}:
                key = hashlib.sha256(('deneme:%s:%s:%d' % (r['subject'], r['probation_end'], esik)).encode()).hexdigest()
                c.execute('INSERT INTO aidexa_people.calendar_notification(subject,notification_key,title,kind,starts) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(subject,notification_key) DO NOTHING', (hedef, key, ad[:300], 'trial_end', r['probation_end']))

    # ---------- Aile kaydı (İK) silme
    def aile_sil(self, actor, sub, ident, d):
        shape(d, ()); ident = uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            r = c.execute('SELECT id,name,kind,event,year,month,day,source FROM aidexa_people.family_day WHERE id=%s AND subject=%s FOR UPDATE', (ident, sub)).fetchone()
            if not r: raise Missing('Özel gün bulunamadı')
            arsivle(c, actor, sub, 'family_day', ident, r)
            c.execute('DELETE FROM aidexa_people.family_day WHERE id=%s', (ident,)); self.store.audit(c, actor, sub, 'family.hr_delete')
        return {'deleted': True}

    # ---------- Son değişiklikler
    @staticmethod
    def _degisiklik(c, kosul, par, n):
        rows = c.execute("SELECT v.action,v.created_at,btrim(concat(a.first_name,' ',a.last_name)) AS kim,btrim(concat(t.first_name,' ',t.last_name)) AS kisi FROM aidexa_people.personnel_change v LEFT JOIN aidexa_people.person a ON a.subject=v.actor "
                         'JOIN aidexa_people.person t ON t.subject=v.target ' + kosul + ' ORDER BY v.id DESC LIMIT %s', (*par, n)).fetchall()
        return [{'at': r['created_at'], 'kim': r['kim'], 'kisi': r['kisi'], 'islem': islem_adi(r['action'])} for r in rows]

    def degisiklikler(self, sinir=None):
        S = None if sinir is None else list(sinir)
        with self.store.tx() as c:
            # belgeler: belge türü başına belgesi yüklü kişi sayısı (yalnız sayı)
            n = c.execute('SELECT tur,count(DISTINCT subject) AS n FROM aidexa_people.hassas_belge WHERE %s::text[] IS NULL OR subject=ANY(%s) GROUP BY tur', (S, S)).fetchall()
            return {'items': self._degisiklik(c, 'WHERE %s::text[] IS NULL OR v.target=ANY(%s)', (S, S), 40), 'belgeler': {r['tur']: r['n'] for r in n}}

    # ---------- Disiplin kaydı
    DTUR = ('Sözlü uyarı', 'Yazılı uyarı', 'Kınama', 'Ücret kesintisi', 'İş sözleşmesi fesih önerisi')
    DSAV = ('Savunma alındı', 'Savunma istendi, süre içinde verilmedi', 'Savunma istenmedi')
    DALAN = ('tur', 'tarih', 'konu', 'yon', 'madde', 'sav', 'savTarih', 'savMetin', 'karar', 'kararTarih')

    def _disiplin(self, d, giris):
        def gun(k, ad):
            t = day(d[k])
            if t > today(): raise Invalid(ad + ' gelecekte olamaz')
            return t
        if d['tur'] not in self.DTUR: raise Invalid('Disiplin işlemi türünü seçin')
        if d['sav'] not in self.DSAV: raise Invalid('Savunma durumunu seçin')
        a = gun('tarih', 'Olay tarihi'); k = gun('kararTarih', 'Karar tarihi'); o = {'tur': d['tur'], 'sav': d['sav'], 'tarih': a.isoformat(), 'kararTarih': k.isoformat(), 'savTarih': None, 'savMetin': ''}
        if giris and a < giris: raise Invalid('Olay tarihi işe giriş tarihinden önce olamaz')
        if d['tur'] != 'Sözlü uyarı' and d['sav'] == 'Savunma istenmedi': raise Invalid('Yazılı uyarı ve üzeri işlemde savunma istenmesi gerekir')
        for f, en_az, cok, ad in (('konu', 5, 200, 'Konu'), ('yon', 3, 200, 'Yönetmelik'), ('madde', 1, 60, 'Madde numarası'), ('karar', 10, 2000, 'Karar metni')):
            o[f] = re.sub(r'\s+', ' ', d[f]).strip() if isinstance(d[f], str) else ''
            if not en_az <= len(o[f]) <= cok: raise Invalid(f'{ad} {en_az} ile {cok} karakter arasında olmalıdır')
        if d['sav'] == 'Savunma alındı':
            s = gun('savTarih', 'Savunma tarihi'); o['savTarih'] = s.isoformat(); o['savMetin'] = re.sub(r'\s+', ' ', d['savMetin']).strip() if isinstance(d['savMetin'], str) else ''
            if s < a: raise Invalid('Savunma tarihi olay tarihinden önce olamaz')
            if not 10 <= len(o['savMetin']) <= 2000: raise Invalid('Savunma özeti 10 ile 2000 karakter arasında olmalıdır')
        if k < max(a, day(o['savTarih']) if o['savTarih'] else a): raise Invalid('Karar tarihi olay ve savunma tarihinden önce olamaz')
        return o

    def _dveri(self, r, sub): return json.loads(self.h.kasa.ac(r['anahtar_no'], r['veri'], 'disiplin_kayit', 'veri:' + str(r['id']), sub))

    def disiplin_listesi(self, actor, sub):
        """Listede yalnız tür, tarih ve konu vardır; gerekçe, savunma ve karar ayrıntı ucundadır."""
        with self.store.tx() as c:
            y = self.h.erisim(c, actor, sub)
            self.h.kasa.anahtarlar()
            rows = c.execute('SELECT id,anahtar_no,veri,created_at FROM aidexa_people.disiplin_kayit WHERE subject=%s ORDER BY created_at DESC,id LIMIT 200', (sub,)).fetchall()
            out = [{'id': str(r['id']), **{k: v for k, v in self._dveri(r, sub).items() if k in ('tur', 'tarih', 'konu')}} for r in rows]
            if out: self.h.goruntulendi(c, actor, sub, 'disiplin')
        return {'items': out, 'yaz': y['yaz'], 'enCokBayt': BELGE_BAYT}

    def _disiplin_satiri(self, c, actor, sub, ident, kolon):
        self.h.erisim(c, actor, sub)
        r = c.execute('SELECT ' + kolon + ' FROM aidexa_people.disiplin_kayit d LEFT JOIN aidexa_people.person p ON p.subject=d.created_by WHERE d.id=%s AND d.subject=%s', (ident, sub)).fetchone()
        if not r: raise Missing('Disiplin kaydı bulunamadı')
        self.h.goruntulendi(c, actor, sub, 'disiplin', ident); return r

    def disiplin_ac(self, actor, sub, ident):
        ident = uuid(ident)
        with self.store.tx() as c:
            r = self._disiplin_satiri(c, actor, sub, ident, 'd.id,d.anahtar_no,d.veri,d.ek_boyut,d.created_at,p.first_name,p.last_name'); v = self._dveri(r, sub)
        return {'id': str(ident), **v, 'ekVar': r['ek_boyut'] is not None, 'kim': ' '.join(filter(None, (r['first_name'], r['last_name']))), 'at': r['created_at']}

    def disiplin_eki(self, actor, sub, ident):
        ident = uuid(ident)
        with self.store.tx() as c:
            r = self._disiplin_satiri(c, actor, sub, ident, 'd.id,d.anahtar_no,d.veri,d.ek_bicim,d.ek_veri')
            if r['ek_veri'] is None: raise Missing('Ek belge yok')
            return self._dveri(r, sub)['ek'], r['ek_bicim'], self.h.kasa.ac(r['anahtar_no'], r['ek_veri'], 'disiplin_kayit', 'ek:' + str(ident), sub)

    def disiplin_ekle(self, actor, sub, ident, d):
        """Kayıt değiştirilmez ve silinmez; yanlış kayıt için yeni kayıt açılır. Aynı kimlik ikinci kez yazılmaz."""
        shape(d, self.DALAN + ('ek',)); ident = uuid(ident)
        with self.store.tx() as c:
            self.h.erisim(c, actor, sub, islem='yaz'); self.h._kisi(c, sub)
            o = self._disiplin(d, c.execute('SELECT start_date FROM aidexa_people.person WHERE subject=%s', (sub,)).fetchone()['start_date']); o['ek'] = None; bicim = ham = None
            if d['ek'] is not None:
                shape(d['ek'], ('ad', 'icerik')); bicim, ham = belge_coz(d['ek']['icerik']); o['ek'] = belge_adi(d['ek']['ad'], bicim)
            no, veri = self.h.sifrele(c, 'disiplin_kayit', 'veri:' + str(ident), sub, json.dumps(o, ensure_ascii=False).encode())
            ek = self.h.kasa.sifrele('disiplin_kayit', 'ek:' + str(ident), sub, ham)[1] if ham else None
            c.execute('INSERT INTO aidexa_people.disiplin_kayit(id,subject,anahtar_no,veri,ek_bicim,ek_boyut,ek_veri,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)', (ident, sub, no, veri, bicim, len(ham) if ham else None, ek, actor))
            self.store.audit(c, actor, sub, 'discipline.add')
        return {'id': str(ident)}

    # ---------- Aday özgeçmişi. Aday personel değildir: herhangi bir kapsamdaki etkin İK görev yetkisi aranır.
    def _aday(self, c, actor, ident, yaz=False):
        y = self.h.yetkiler(c, actor, None)
        if not (y['yaz'] if yaz else self.h.gorur(c, actor, None, kurum=True)): raise Forbidden(YETKI_YOK)
        r = c.execute('SELECT id FROM aidexa_people.candidate WHERE id=%s' + (' FOR UPDATE' if yaz else ''), (ident,)).fetchone()
        if not r: raise Missing('Aday bulunamadı')
        return 'aday:' + str(ident)

    def cv_yaz(self, actor, ident, d):
        """icerik null: dosya kaldırılır."""
        shape(d, ('ad', 'icerik')); ident = uuid(ident)
        with self.store.tx() as c:
            kisi = self._aday(c, actor, ident, True)
            if d['icerik'] is None:
                if c.execute('DELETE FROM aidexa_people.candidate_cv WHERE candidate_id=%s RETURNING 1', (ident,)).fetchone(): self.store.audit(c, actor, str(ident), 'recruitment.candidate.cv_delete')
                return {'cv': None}
            bicim, ham = belge_coz(d['icerik']); ad = belge_adi(d['ad'], bicim)
            no, veri = self.h.sifrele(c, 'candidate_cv', 'veri', kisi, ham); _, adp = self.h.kasa.sifrele('candidate_cv', 'ad', kisi, ad.encode())
            c.execute('INSERT INTO aidexa_people.candidate_cv(candidate_id,bicim,boyut,anahtar_no,ad,veri,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(candidate_id) DO UPDATE SET bicim=EXCLUDED.bicim,boyut=EXCLUDED.boyut,anahtar_no=EXCLUDED.anahtar_no,ad=EXCLUDED.ad,veri=EXCLUDED.veri,created_by=EXCLUDED.created_by,created_at=clock_timestamp()',
                      (ident, bicim, len(ham), no, adp, veri, actor))
            self.store.audit(c, actor, str(ident), 'recruitment.candidate.cv')
        return {'cv': {'bicim': bicim, 'boyut': len(ham)}}

    def cv(self, actor, ident):
        ident = uuid(ident)
        with self.store.tx() as c:
            kisi = self._aday(c, actor, ident)
            r = c.execute('SELECT bicim,anahtar_no,ad,veri FROM aidexa_people.candidate_cv WHERE candidate_id=%s', (ident,)).fetchone()
            if not r: raise Missing('Özgeçmiş dosyası yok')
            ad, veri = self.h.kasa.ac(r['anahtar_no'], r['ad'], 'candidate_cv', 'ad', kisi).decode(), self.h.kasa.ac(r['anahtar_no'], r['veri'], 'candidate_cv', 'veri', kisi)
            self.h.goruntulendi(c, actor, kisi, 'belge:aday_cv', ident)
        return ad, r['bicim'], veri


# ---------- Denetim işlemlerinin okunur adı. Değer, sicil no ve görev kodu yazılmaz.
ISLEM = {'person.upsert': 'Personel kaydı kaydedildi', 'person.titles': 'Unvan değişti', 'person.registry_no': 'Sicil numarası değişti', 'person.detail': 'Kart bilgileri güncellendi', 'person.photo': 'Fotoğraf değişti',
         'person.movement': 'Kariyer hareketi işlendi', 'person.manager': 'Doğrudan amir atandı', 'person.manager_clear': 'Elle amir ataması kaldırıldı', 'person.experience': 'Kurum dışı deneyim kaydedildi', 'person.experience_delete': 'Kurum dışı deneyim silindi',
         'person.leave': 'İşten ayrılış tamamlandı', 'person.row_delete': 'Dil, eğitim veya acil durum kişisi silindi', 'family.hr_upsert': 'Aile ve özel gün kaydedildi', 'family.hr_delete': 'Aile ve özel gün silindi', 'family.request_approve': 'Aile bilgisi talebi onaylandı',
         'family.request_reject': 'Aile bilgisi talebi reddedildi', 'contact.request_approve': 'İletişim bilgisi talebi onaylandı', 'contact.request_reject': 'İletişim bilgisi talebi reddedildi', 'vehicle.update': 'Kurum aracı bilgileri güncellendi', 'delegation.create': 'Vekalet atandı', 'delegation.cancel': 'Vekalet iptal edildi', 'movement.request': 'Kariyer hareketi onaya gönderildi',
         'movement.plan': 'İleri tarihli hareket planlandı', 'movement.approve': 'Kariyer hareketi adımı onaylandı', 'movement.reject': 'Kariyer hareketi reddedildi', 'movement.cancel': 'Kariyer hareketi geri çekildi', 'discipline.add': 'Disiplin kaydı eklendi (gizli)',
         'hr.kkart': 'Metin imzaları ve kart seçimleri güncellendi', 'hr.kayrilis.create': 'İşten ayrılış süreci başlatıldı', 'hr.kayrilis.update': 'Ayrılış kontrol listesi güncellendi', 'hr.kayrilis.delete': 'İşten ayrılış süreci iptal edildi',
         'hr.zdemirbas': 'Zimmet kaydı değişti', 'duty.assign': 'Görev yetkisi verildi', 'duty.end': 'Görev yetkisi sonlandırıldı', 'dokuman': 'Personel belgesi kaydı değişti'}


def islem_adi(a):
    kok, _, alan = a.partition(':')
    if kok in ('hassas.yaz', 'hassas.sil') and alan in ALANLAR: return ALANLAR[alan][0] + (' kaydedildi' if kok == 'hassas.yaz' else ' silindi')
    if kok in ('hassas.belge_ekle', 'hassas.belge_sil'): return (BELGELER[alan][0] if alan in BELGELER else 'Özlük belgesi') + (' yüklendi' if kok.endswith('ekle') else ' silindi')
    while kok:
        if kok in ISLEM: return ISLEM[kok]
        kok = kok.rpartition('.')[0] if '.' in kok else ''
    return 'Kayıt güncellendi'
