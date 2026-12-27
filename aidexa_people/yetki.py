"""A-263 / A-264 / A-265: yetki düzeni kayıtları.

Rol = Görev Yetkisi (duty, A-84). Unvan tek role bağlanır; kişiye ayrıca ek rol (duty_assignment) verilir. Rolde ekran düzeyi (1 görür, 2 işlem yapar,
3 onaylar), kapsam ve görülebilen hassas bilgiler seçilir. Düzenin durumu 'hazirlik' iken bu kayıtların erişime etkisi yoktur.
Yalnız portal yöneticisi (taze MFA) çağırır; her yazma denetim kaydı üretir.
"""
import re
from . import yetki_oneri as oneri
from .db import uuid
from .domain import Conflict, Invalid, Missing, boolean, shape, subject, text, today, version
from .personnel import WORKING
from .titles import tr_sort_key

# portal/insan_kaynaklari/adresler.json ile aynı adresler (test eşitliği doğrular). Kişinin kendi ekranları ve mobil ekranlar role bağlı değildir.
IK_EKRAN = (
    ('ik-paneli', 'İK Paneli'), ('personel-listesi', 'Personel Listesi'), ('yeni-personel', 'Yeni Personel'), ('personel-karti', 'Personel Kartı'), ('calisan-karnesi', 'Çalışan Karnesi'),
    ('ise-alim', 'İşe Alım'), ('ise-baslatma', 'İşe Başlatma'), ('oryantasyon-takibi', 'Oryantasyon Takibi'), ('izin-takvimi', 'İzin Takvimi'), ('giris-cikis', 'Giriş-Çıkış'), ('vekalet', 'Vekalet'),
    ('performans', 'Performans'), ('df-egitim-akademisi', 'DF Eğitim Akademisi'), ('isg-ve-uyum', 'İSG ve Uyum'), ('zimmet-paneli', 'Zimmet Paneli'), ('dokuman-yonetimi', 'Doküman Yönetimi'),
    ('harcama-ve-avans', 'Harcama ve Avans'), ('personel-borclari', 'Personel Borçları'), ('bordro-ve-puantaj', 'Bordro ve Puantaj'), ('ik-butcesi', 'İK Bütçesi'), ('dijital-talimatlar', 'Dijital Talimatlar'), ('raporlar', 'Raporlar'),
    ('organizasyon-semasi', 'Organizasyon Şeması'), ('organizasyon-semasi-tam-sayfa', 'Organizasyon Şeması (tam sayfa)'), ('organizasyon-tanimlari', 'Organizasyon Tanımları'),
    ('takvim-ve-mesai-tanimlari', 'Takvim ve Mesai Tanımları'), ('benim-sayfam-yonetimi', 'Benim Sayfam Yönetimi'), ('sistem-ayarlari', 'Sistem Ayarları'),
)
ROLE_BAGLI_DEGIL = frozenset({'benim-sayfam', 'bildirimler', 'gorevler', 'mobil-ana-sayfa', 'mobil-izin-talebi', 'mobil-onaylar', 'mobil-talepler'})
KAPSAM = ('kurum', 'kendi_lokasyon', 'kendi_birim', 'kendi', 'birim')
HASSAS = ('ucret', 'kimlik', 'iban', 'saglik', 'belge')
# Kapsamı sınırlı rolde seçilebilen İnsan Kaynakları ekranları: kayıtları kişiye göre süzülebilir (yetki_kapi.py). Diğerleri bütün kurumun kaydını gösterir.
SINIRLI_EKRAN = frozenset('ik/' + x for x in ('ik-paneli', 'personel-listesi', 'personel-karti', 'calisan-karnesi', 'organizasyon-semasi', 'izin-takvimi', 'giris-cikis', 'performans'))
SALT_DISI = ('app/project-proposal-studio/',)  # salt okunur çalışamayan modül: Denetçi ve Tanıtım gibi bütün ekranlar rollerine kapalıdır (kullanıcı kararı 27.12.2026)
KILITLI = frozenset({'ik', 'isg'})  # doğrudan kişiye verilen eski görevler; unvana bağlanmaz, buradan değişmez
# Süren ya da başlayacak vekaletler: elle açılanlar ve onaylı izindeki vekiller.
VEKALET = ("(SELECT 'manual' AS source,id,principal,deputy,reason,starts,ends FROM aidexa_people.staff_delegation WHERE status='active' UNION ALL "
           "SELECT 'leave',id,subject,deputy,'leave',starts,ends FROM aidexa_people.leave_request WHERE status='approved' AND deputy IS NOT NULL)")
SECIM = ' JOIN aidexa_people.vekalet_yetki s ON s.source=v.source AND s.ref=v.id AND s.principal=v.principal AND s.deputy=v.deputy '  # vekil değiştiyse eski seçim geçmez
KILIT = 8216042  # duties.py ile aynı
BAG_EN_COK = 500


def ekran_listesi(katalog):
    """Rolde seçilebilen bütün ekranlar. Kataloğa eklenen modül burada kendiliğinden görünür, bir role açılana kadar kimseye açılmaz."""
    out = [{'key': 'ik/' + a, 'name': ad, 'module': 'İnsan Kaynakları Yönetimi', 'app': '', 'group': 'İnsan Kaynakları Yönetimi'} for a, ad in IK_EKRAN]
    for g in katalog or []:
        for a in g.get('apps', []):
            bolum = (a.get('workspace') or {}).get('sections') or [{'title': a.get('short') or a['title'], 'path': 'ana'}]
            out += [{'key': 'app/%s/%s' % (a['slug'], s['path']), 'name': s['title'], 'module': a.get('short') or a['title'], 'app': a['slug'], 'group': g['title'], **({'noReadOnly': True} if ('app/%s/' % a['slug']) in SALT_DISI else {})} for s in bolum]
    return out


def birlestir(kaynaklar, ekranlar):
    """kaynaklar: [(kaynak bilgisi, rol)]. Aynı ekran birden çok rolden geliyorsa en yüksek düzey geçer; hepsinin kaynağı listede kalır."""
    ekran, hassas = {}, {}
    for k, r in kaynaklar:
        duzeyler = dict.fromkeys((e for e in ekranlar if not e.startswith(SALT_DISI)), 1) if r['all'] else {e: d for e, d in r['screens'].items() if e in ekranlar}
        for e, d in duzeyler.items():
            x = ekran.setdefault(e, {'level': 0, 'from': []}); x['level'] = max(x['level'], d); x['from'].append({**k, 'level': d, 'scope': r['scope']})
        for h in r['sensitive']: hassas.setdefault(h, []).append({**k, 'scope': r['scope']})
    return ekran, hassas


class Yetki:
    def __init__(self, store, katalog=None):
        self.store = store; self.ekran = ekran_listesi(katalog); self.anahtar = [e['key'] for e in self.ekran]; self._gecerli = frozenset(self.anahtar)

    # ---- okuma
    def _roller(self, c, kod=None):
        t = today(); S = 'aidexa_people.'
        rows = c.execute('SELECT d.code,d.name,d.description,d.scope,d.active,d.tum_ekranlar AS "all",d.tanitim AS tour,d.delegable,d.version,(SELECT count(*) FROM ' + S + 'title_duty x WHERE x.duty_code=d.code) AS titles,'
                         '(SELECT count(DISTINCT a.subject) FROM ' + S + 'duty_assignment a WHERE a.duty_code=d.code AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s)) AS people '
                         'FROM ' + S + 'duty d WHERE %s::text IS NULL OR d.code=%s', (t, t, kod, kod)).fetchall()
        by = {r['code']: {**r, 'screens': {}, 'sensitive': [], 'locked': r['code'] in KILITLI} for r in rows}
        for r in c.execute('SELECT duty_code,screen,level FROM ' + S + 'duty_screen').fetchall():
            if r['duty_code'] in by: by[r['duty_code']]['screens'][r['screen']] = r['level']
        for r in c.execute('SELECT duty_code,field FROM ' + S + 'duty_sensitive ORDER BY field').fetchall():
            if r['duty_code'] in by: by[r['duty_code']]['sensitive'].append(r['field'])
        return by

    def listing(self):
        with self.store.tx() as c:
            t = today(); S = 'aidexa_people.'; roller = self._roller(c)
            durum = c.execute('SELECT durum,version FROM ' + S + 'yetki_duzeni').fetchone()
            unvan = c.execute('SELECT t.id,t.name,g.name AS "group",x.duty_code AS role,(SELECT count(*) FROM ' + S + 'person_titles pt JOIN ' + S + 'person p ON p.subject=pt.person_subject WHERE pt.title_id=t.id AND ' + WORKING + ') AS people '
                              'FROM ' + S + 'titles t JOIN ' + S + 'title_groups g ON g.id=t.group_id LEFT JOIN ' + S + 'title_duty x ON x.title_id=t.id WHERE t.active', (t,)).fetchall()
            kisi = c.execute("SELECT p.subject,btrim(concat(p.first_name,' ',p.last_name)) AS name,p.title,u.name AS unit FROM " + S + 'person p LEFT JOIN ' + S + "units u ON u.id=p.unit_id WHERE p.account_type='staff' AND " + WORKING + ' LIMIT 5000', (t,)).fetchall()
            birim = c.execute('SELECT id,name FROM ' + S + 'units WHERE active').fetchall()
            ek = c.execute("SELECT a.id,a.subject,a.duty_code AS role,a.starts,a.ends,a.reason,a.version,u.name AS unit,btrim(concat(p.first_name,' ',p.last_name)) AS name,p.title FROM " + S + 'duty_assignment a JOIN ' + S + 'person p ON p.subject=a.subject LEFT JOIN ' + S + 'units u ON u.id=a.unit_id '
                           'WHERE a.ended_at IS NULL AND (a.ends IS NULL OR a.ends>=%s) LIMIT 2000', (t,)).fetchall()
        for r in unvan: r['suggested'] = oneri.unvan_rolu(r['name'])
        for x in (unvan, kisi, birim, ek): x.sort(key=lambda r: tr_sort_key(r['name']))
        yeni = [{'code': k, **r, 'screens': oneri.ekranlar(r, self._gecerli)} for k, r in oneri.ROLLER.items() if k not in roller]
        return {'state': durum['durum'], 'stateVersion': durum['version'], 'today': t, 'screens': self.ekran, 'roles': sorted(roller.values(), key=lambda r: tr_sort_key(r['name'])), 'suggestedRoles': yeni,
                'titles': unvan, 'people': kisi, 'units': birim, 'assignments': ek}

    def _kendi(self, c, sub, roller):
        """Kişinin kendi rolleri: unvandan ve doğrudan verilen ek rolden. Vekaletle gelen burada yoktur; bu yüzden yeniden devredilemez. None: çalışmıyor."""
        t = today(); S = 'aidexa_people.'
        p = c.execute('SELECT p.subject,p.unit_id,' + WORKING + " AS works,p.account_type FROM " + S + 'person p WHERE p.subject=%s', (t, sub)).fetchone()
        if not p: raise Missing('Personel kaydı bulunamadı')
        if not p['works'] or p['account_type'] != 'staff': return None
        out = []
        for r in c.execute('SELECT t.name,x.duty_code FROM ' + S + 'person_titles pt JOIN ' + S + 'titles t ON t.id=pt.title_id JOIN ' + S + 'title_duty x ON x.title_id=t.id WHERE pt.person_subject=%s ORDER BY t.name', (sub,)).fetchall():
            if r['duty_code'] in roller: out.append(({'kind': 'unvan', 'name': r['name'], '_kisi': sub, '_birim': None}, roller[r['duty_code']]))
        for r in c.execute('SELECT a.duty_code,a.ends,a.unit_id,u.name AS unit FROM ' + S + 'duty_assignment a LEFT JOIN ' + S + 'units u ON u.id=a.unit_id WHERE a.subject=%s AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s) ORDER BY a.created_at', (sub, t, t)).fetchall():
            if r['duty_code'] in roller: out.append(({'kind': 'ek', 'name': r['unit'] or '', 'ends': r['ends'], '_kisi': sub, '_birim': r['unit_id']}, roller[r['duty_code']]))
        return out

    @staticmethod
    def _sec(r, secim): return {**r, 'all': False, 'tour': False, 'screens': {e: d for e, d in r['screens'].items() if e in secim}, 'sensitive': [h for h in r['sensitive'] if h != 'saglik' and 'hassas/' + h in secim]}

    def _devredilir(self, L):
        """Vekile verilebilecek roller. Bütün ekranlar rolü ekran ekran seçilebilsin diye açılır; Tanıtım rolü ve devredilemez işaretli rol geçmez."""
        return [(k, {**r, 'screens': {e: 1 for e in self.anahtar if not e.startswith(SALT_DISI)}} if r['all'] else r) for k, r in L or [] if r['delegable'] and not r['tour']]

    def etkin(self, c, sub, hazir=None):
        """Kişinin bugün geçerli rolleri: unvandan, doğrudan verilen ek rolden ve süren vekaletten. Ayrılan ya da pasif kişinin hiçbir rolü yoktur."""
        t = today(); S = 'aidexa_people.'; roller = {k: v for k, v in (hazir or self._roller(c)).items() if v['active']}; out = self._kendi(c, sub, roller)
        if out is None: return []
        # A-266: Admin'de seçim yapılmış vekalet yalnız seçilen yetkileri getirir. Vekil edenin sonradan kaybettiği yetki vekilden de kalkar, kazandığı kendiliğinden geçmez.
        for v in c.execute("SELECT s.items,v.principal,v.ends,btrim(concat(k.first_name,' ',k.last_name)) AS name FROM " + VEKALET + ' v' + SECIM + 'JOIN ' + S + 'person k ON k.subject=v.principal WHERE v.deputy=%s AND v.starts<=%s AND v.ends>=%s ORDER BY v.starts,v.id', (sub, t, t)).fetchall():
            for k, r in self._devredilir(self._kendi(c, v['principal'], roller)):
                x = self._sec(r, set(v['items']))
                if x['screens'] or x['sensitive']: out.append(({'kind': 'vekalet', 'name': v['name'], 'ends': v['ends'], '_kisi': v['principal'], '_birim': k['_birim']}, x))
        # Admin'de seçim yapılmamışsa yalnız vekalet açılırken seçilmiş, vekil edene doğrudan verilmiş ve devredilebilir ek rol geçer; sağlık bilgisi geçmez (A-84).
        for r in c.execute("SELECT DISTINCT a.duty_code,a.unit_id,s.principal,s.ends,btrim(concat(k.first_name,' ',k.last_name)) AS name FROM " + S + 'staff_delegation s JOIN ' + S + 'staff_delegation_duty y ON y.delegation_id=s.id JOIN ' + S + 'duty d ON d.code=y.duty_code '
                           'JOIN ' + S + 'duty_assignment a ON a.subject=s.principal AND a.duty_code=d.code JOIN ' + S + 'person k ON k.subject=s.principal '
                           "WHERE s.deputy=%s AND s.status='active' AND s.starts<=%s AND s.ends>=%s AND d.active AND d.delegable AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s) "
                           "AND NOT EXISTS(SELECT 1 FROM " + S + "vekalet_yetki z WHERE z.source='manual' AND z.ref=s.id) AND " + WORKING.replace('p.', 'k.'), (sub, t, t, t, t, t)).fetchall():
            if r['duty_code'] in roller:
                rol = roller[r['duty_code']]; out.append(({'kind': 'vekalet', 'name': r['name'], 'ends': r['ends'], '_kisi': r['principal'], '_birim': r['unit_id']}, {**rol, 'sensitive': [h for h in rol['sensitive'] if h != 'saglik']}))
        return out

    @staticmethod
    def birimler(c, k, r):
        """Rolün kapsamındaki birimler: None bütün kurum. Alt birimler dahildir. 'kendi' kapsamında boş kümedir."""
        if r['scope'] == 'kurum' or r['scope'] == 'birim' and k['_birim'] is None: return None
        if r['scope'] == 'kendi': return frozenset()
        u = {'id': k['_birim']} if r['scope'] == 'birim' else c.execute('SELECT u.id,u.location_id FROM aidexa_people.person p JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.subject=%s', (k['_kisi'],)).fetchone()
        if not u: return frozenset()
        if r['scope'] == 'kendi_lokasyon': return frozenset(x['id'] for x in c.execute('SELECT id FROM aidexa_people.units WHERE id=%s OR location_id=%s', (u['id'], u['location_id'])).fetchall())
        if r['scope'] == 'birim': return frozenset({u['id']})
        return frozenset(x['id'] for x in c.execute('WITH RECURSIVE a(id) AS (SELECT %s::uuid UNION SELECT b.id FROM aidexa_people.units b JOIN a ON b.parent_id=a.id) SELECT id FROM a', (u['id'],)).fetchall())

    @classmethod
    def kisiler(cls, c, k, r):
        """Rolün kapsamındaki personel: None bütün kurum. Vekil, sınırlı kapsamla vekil edenin kendi kaydına işlem yapamaz."""
        B = cls.birimler(c, k, r)
        if B is None: return None
        S = {x['subject'] for x in c.execute('SELECT subject FROM aidexa_people.person WHERE unit_id=ANY(%s)', (list(B),)).fetchall()} if B else set()
        return frozenset(S | {k['_kisi']} if k['kind'] != 'vekalet' else S - {k['_kisi']})

    def kisi(self, sub):
        with self.store.tx() as c:
            K = [({a: b for a, b in k.items() if a[0] != '_'}, r) for k, r in self.etkin(c, subject(sub))]
            bos = [r['name'] for r in c.execute('SELECT t.name FROM aidexa_people.person_titles pt JOIN aidexa_people.titles t ON t.id=pt.title_id WHERE pt.person_subject=%s AND NOT EXISTS(SELECT 1 FROM aidexa_people.title_duty x WHERE x.title_id=t.id) ORDER BY t.name', (sub,)).fetchall()]
        ekran, hassas = birlestir([({**k, 'role': r['name']}, r) for k, r in K], self.anahtar)
        return {'subject': sub, 'roles': [{**k, 'role': r['name'], 'code': r['code'], 'scope': r['scope'], 'all': r['all'], 'tour': r['tour']} for k, r in K], 'screens': ekran, 'sensitive': hassas, 'titlesWithoutRole': bos}

    def karsilastir(self):
        """Düzen etkin olsa bugün kimin hangi ekranı hangi düzeyde açacağı. Yalnız okur; bugünkü erişim (Keycloak rolleri) Admin ekranında yanına konur."""
        with self.store.tx() as c:
            t = today(); S = 'aidexa_people.'; R = self._roller(c); durum = c.execute('SELECT durum,version FROM ' + S + 'yetki_duzeni').fetchone()
            kisi = c.execute("SELECT p.subject,btrim(concat(p.first_name,' ',p.last_name)) AS name,p.title,u.name AS unit FROM " + S + 'person p LEFT JOIN ' + S + "units u ON u.id=p.unit_id WHERE p.account_type='staff' AND " + WORKING + ' LIMIT 5000', (t,)).fetchall()
            for p in kisi:
                K = [({'kind': k['kind'], 'role': r['name']}, r) for k, r in self.etkin(c, p['subject'], R)]; e, h = birlestir(K, self.anahtar)
                p.update(roles=[k['role'] for k, _ in K], screens={a: x['level'] for a, x in e.items()}, sensitive=sorted(h), readOnly=bool(K) and all(r['all'] for _, r in K))
        kisi.sort(key=lambda r: tr_sort_key(r['name']))
        return {'state': durum['durum'], 'stateVersion': durum['version'], 'people': kisi}

    # ---- vekile geçecek yetkiler (A-266)
    def _vekalet(self, c, source, ident, kilit=False):
        if source not in ('manual', 'leave'): raise Invalid('Vekalet bulunamadı')
        ident = uuid(ident)
        if kilit: c.execute('SELECT 1 FROM aidexa_people.' + ('staff_delegation' if source == 'manual' else 'leave_request') + ' WHERE id=%s FOR UPDATE', (ident,))
        v = c.execute('SELECT v.* FROM ' + VEKALET + ' v WHERE v.source=%s AND v.id=%s', (source, ident)).fetchone()
        if not v: raise Missing('Süren bir vekalet bulunamadı')
        if v['ends'] < today(): raise Conflict('Bu vekaletin süresi bitti')
        return v

    def _vekalet_durumu(self, c, v, roller):
        """Vekil edenin devredilebilir yetkileri ve hangilerinin verildiği. Vekil sonradan değiştiyse seçim yapılmamış sayılır; sürüm yine kayıttan gelir."""
        s = c.execute('SELECT principal,deputy,items,version FROM aidexa_people.vekalet_yetki WHERE source=%s AND ref=%s', (v['source'], v['id'])).fetchone(); secili = bool(s) and (s['principal'], s['deputy']) == (v['principal'], v['deputy'])
        try: K = self._devredilir(self._kendi(c, v['principal'], roller))
        except Missing: K = []
        if secili: ver = set(s['items'])
        elif not s and v['source'] == 'manual':  # vekalet açılırken seçilen ek roller bugün geçiyor; liste bugünkü durumu gösterir
            kod = {r['duty_code'] for r in c.execute('SELECT duty_code FROM aidexa_people.staff_delegation_duty WHERE delegation_id=%s', (v['id'],)).fetchall()}
            ver = {x for k, r in K if k['kind'] == 'ek' and r['code'] in kod for x in [*r['screens'], *('hassas/' + h for h in r['sensitive'])]}
        else: ver = set()
        ekran, hassas = birlestir([({'kind': k['kind'], 'name': k['name'], 'role': r['name']}, {**r, 'all': False}) for k, r in K], self._gecerli); hassas.pop('saglik', None)
        L = [{'key': e['key'], 'name': e['name'], 'module': e['module'], 'level': ekran[e['key']]['level'], 'from': ekran[e['key']]['from'], 'given': e['key'] in ver} for e in self.ekran if e['key'] in ekran]
        L += [{'key': 'hassas/' + h, 'name': h, 'module': '', 'level': 1, 'from': hassas[h], 'given': 'hassas/' + h in ver} for h in HASSAS if h in hassas]
        return {'decided': secili, 'version': s['version'] if s else None, 'items': L}

    def vekaletler(self):
        with self.store.tx() as c:
            t = today(); S = 'aidexa_people.'; R = {k: r for k, r in self._roller(c).items() if r['active']}
            L = c.execute("SELECT v.*,btrim(concat(p.first_name,' ',p.last_name)) AS principal_name,p.title AS principal_title,btrim(concat(d.first_name,' ',d.last_name)) AS deputy_name,d.title AS deputy_title FROM " + VEKALET + ' v JOIN ' + S + 'person p ON p.subject=v.principal JOIN ' + S + 'person d ON d.subject=v.deputy WHERE v.ends>=%s ORDER BY v.starts,v.id LIMIT 500', (t,)).fetchall()
            for v in L: x = self._vekalet_durumu(c, v, R); v.update(decided=x['decided'], total=len(x['items']), given=sum(i['given'] for i in x['items']))
        return {'today': t, 'items': L}

    def vekalet(self, source, ident):
        with self.store.tx() as c:
            v = self._vekalet(c, source, ident); R = {k: r for k, r in self._roller(c).items() if r['active']}; t = today()
            gorev = [r['name'] for r in c.execute('SELECT DISTINCT d.name FROM aidexa_people.duty_assignment a JOIN aidexa_people.duty d ON d.code=a.duty_code WHERE a.subject=%s AND d.code=ANY(%s) AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s) ORDER BY d.name', (v['principal'], list(KILITLI), t, t)).fetchall()]
            return {'source': source, 'id': v['id'], 'starts': v['starts'], 'ends': v['ends'], 'lockedDuties': gorev, **self._vekalet_durumu(c, v, R)}

    def vekalet_ver(self, actor, source, ident, d):
        """Vekile geçecek yetkileri yazar. Boş liste: hiçbir yetki geçmez. Yalnız vekil edenin bugün gerçekten sahip olduğu yetki seçilebilir."""
        shape(d, ('items', 'version')); L = d['items']
        if not isinstance(L, list) or len(L) > 1000 or any(not isinstance(x, str) for x in L) or len(set(L)) != len(L): raise Invalid('Yetki seçimi geçersiz')
        if d['version'] is not None: version(d['version'])
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,)); v = self._vekalet(c, source, ident, True); x = self._vekalet_durumu(c, v, {k: r for k, r in self._roller(c).items() if r['active']})
            if x['version'] != d['version']: raise Conflict('Seçim değişti. Güncel bilgiyi yeniden alın.')
            if set(L) - {i['key'] for i in x['items']}: raise Conflict('Vekil olunan kişinin yetkileri değişti. Listeyi yeniden açın.')
            once = {i['key'] for i in x['items'] if i['given']}; n = (x['version'] or 0) + 1
            c.execute('INSERT INTO aidexa_people.vekalet_yetki(source,ref,principal,deputy,items,version,updated_by) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(source,ref) DO UPDATE SET principal=EXCLUDED.principal,deputy=EXCLUDED.deputy,items=EXCLUDED.items,version=EXCLUDED.version,updated_by=EXCLUDED.updated_by,updated_at=clock_timestamp()', (source, v['id'], v['principal'], v['deputy'], sorted(L), n, actor))
            self.store.audit(c, actor, v['deputy'], 'delegation.yetki:%d/%d' % (len(L), len(x['items'])))
            for ad, K in (('ver', set(L) - once), ('al', once - set(L))):
                for k in sorted(K): self.store.audit(c, actor, v['deputy'], ('delegation.%s:%s' % (ad, k))[:64])
            return {'version': n, 'given': len(L), 'total': len(x['items'])}

    # ---- yazma
    def durum(self, actor, d):
        """Düzeni etkinleştirir ya da hazırlığa döndürür. Kayıtlar silinmez; geri dönüş aynı yerden yapılır. Portal yöneticisinin erişimi iki durumda da aynıdır."""
        shape(d, ('state', 'version', 'reviewed'))
        if d['state'] not in ('hazirlik', 'etkin'): raise Invalid('Geçersiz durum')
        if d['state'] == 'etkin' and d['reviewed'] is not True: raise Invalid('Geçişten önce karşılaştırmayı inceleyip onaylayın')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,)); s = c.execute('SELECT durum,version FROM aidexa_people.yetki_duzeni FOR UPDATE').fetchone()
            if s['version'] != version(d['version']) or s['durum'] == d['state']: raise Conflict('Düzenin durumu değişti. Güncel bilgiyi yeniden alın.')
            if d['state'] == 'etkin' and not c.execute('SELECT 1 FROM aidexa_people.title_duty LIMIT 1').fetchone(): raise Conflict('Hiçbir unvana rol verilmemiş; önce unvanların rollerini seçin')
            c.execute('UPDATE aidexa_people.yetki_duzeni SET durum=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp()', (d['state'], actor))
            self.store.audit(c, actor, 'yetki_duzeni', 'duty.duzen:' + d['state'])
            return {'state': d['state'], 'stateVersion': s['version'] + 1}

    def _temiz(self, d):
        shape(d, ('name', 'description', 'scope', 'screens', 'sensitive', 'all', 'tour', 'active', 'version'))
        ad, ack = text(d['name'], 120), text(d['description'], 300, False); tum, tan, aktif = boolean(d['all']), boolean(d['tour']), boolean(d['active'])
        if d['scope'] not in KAPSAM: raise Invalid('Kapsam seçin')
        if tan and not tum: raise Invalid('Tanıtım rolü bütün ekranları salt okunur görür')
        e = d['screens']
        if not isinstance(e, dict) or len(e) > 1000: raise Invalid('Ekran yetkileri geçersiz')
        for k, v in e.items():
            if k not in self._gecerli: raise Invalid('Bilinmeyen ekran seçildi')
            if type(v) is not int or v not in (1, 2, 3): raise Invalid('Ekran düzeyi geçersiz')
        if tum and e: raise Invalid('Bütün ekranları salt okunur gören rolde tek tek ekran seçilmez')
        if d['scope'] != 'kurum':
            if tum: raise Invalid('Bütün ekranları gören rolün kapsamı bütün kurum olmalıdır')
            ad_ = {x['key']: x['name'] for x in self.ekran}; fazla = [ad_[k] for k in e if k.startswith('ik/') and k not in SINIRLI_EKRAN]
            if fazla: raise Invalid('Bu ekranlar bütün kurumun kaydını gösterir; kapsamı sınırlı rolde seçilemez: ' + ', '.join(sorted(fazla)[:4]) + (' …' if len(fazla) > 4 else ''))
        h = d['sensitive']
        if not isinstance(h, list) or any(x not in HASSAS for x in h) or len(set(h)) != len(h): raise Invalid('Hassas bilgi seçimi geçersiz')
        return ad, ack, tum, tan, aktif, e, sorted(h)

    def _yaz(self, c, actor, kod, eski, scope, ad, ack, tum, tan, aktif, e, h):
        degis = max(e.values(), default=0) >= 2; onay = 3 in e.values(); S = 'aidexa_people.'
        if eski: c.execute('UPDATE ' + S + 'duty SET name=%s,description=%s,scope=%s,tum_ekranlar=%s,tanitim=%s,active=%s,can_edit=%s,can_approve=%s,can_close=false,can_delete=%s,version=version+1,updated_at=clock_timestamp() WHERE code=%s', (ad, ack, scope, tum, tan, aktif, degis, onay, degis, kod))
        else: c.execute('INSERT INTO ' + S + 'duty(name,description,scope,tum_ekranlar,tanitim,active,can_edit,can_approve,can_delete,delegable,code) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', (ad, ack, scope, tum, tan, aktif, degis, onay, degis, not tan, kod))
        c.execute('DELETE FROM ' + S + 'duty_screen WHERE duty_code=%s', (kod,)); c.execute('DELETE FROM ' + S + 'duty_sensitive WHERE duty_code=%s', (kod,))
        for k, v in e.items(): c.execute('INSERT INTO ' + S + 'duty_screen(duty_code,screen,level) VALUES(%s,%s,%s)', (kod, k, v))
        for x in h: c.execute('INSERT INTO ' + S + 'duty_sensitive(duty_code,field) VALUES(%s,%s)', (kod, x))
        self.store.audit(c, actor, kod, 'duty.role'); self.store.audit(c, actor, kod, 'duty.hassas:' + (','.join(h) or '-'))

    def rol(self, actor, kod, d):
        ad, ack, tum, tan, aktif, e, h = self._temiz(d)
        if not isinstance(kod, str) or not re.fullmatch(r'[a-z][a-z0-9_]{1,39}', kod): raise Invalid('Geçersiz rol kodu')
        if kod in KILITLI: raise Invalid('Bu görev Sistem Ayarları › Görev Yetkileri ekranından yönetilir')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,)); R = self._roller(c, kod).get(kod)
            if (R is None) != (d['version'] is None) or (R and R['version'] != version(d['version'])): raise Conflict('Rol değişti. Güncel bilgiyi yeniden alın.')
            if c.execute('SELECT 1 FROM aidexa_people.duty WHERE name=%s AND code<>%s', (ad, kod)).fetchone(): raise Conflict('Bu adla başka bir rol var')
            if R:
                if not aktif and (R['titles'] or R['people']): raise Conflict('Bir unvana bağlı ya da kişiye verilmiş rol kapatılamaz')
                acik = c.execute('SELECT 1 FROM aidexa_people.duty_assignment WHERE duty_code=%s AND ended_at IS NULL LIMIT 1', (kod,)).fetchone()
                if 'birim' in (R['scope'], d['scope']) and R['scope'] != d['scope'] and acik: raise Conflict('Kişiye verilmiş rolün kapsamı değişmez; önce ek rolleri bitirin')
            if d['scope'] == 'birim' and R and R['titles']: raise Invalid('Unvana bağlı rolde “seçilen birim” kapsamı kullanılmaz')
            self._yaz(c, actor, kod, R, d['scope'], ad, ack, tum, tan, aktif, e, h)
            return {'code': kod, 'version': (R['version'] if R else 0) + 1}

    def _bagla(self, c, actor, ident, kod):
        if kod is None: c.execute('DELETE FROM aidexa_people.title_duty WHERE title_id=%s', (ident,))
        else: c.execute('INSERT INTO aidexa_people.title_duty(title_id,duty_code,updated_by) VALUES(%s,%s,%s) ON CONFLICT(title_id) DO UPDATE SET duty_code=EXCLUDED.duty_code,updated_by=EXCLUDED.updated_by,updated_at=clock_timestamp()', (ident, kod, actor))
        self.store.audit(c, actor, str(ident), 'duty.title:' + (kod or '-'))

    def unvanlar(self, actor, d):
        """Birden çok unvanın rolünü tek işlemde değiştirir. from: ekranda görülen eski rol; arada değişmişse hiçbiri yazılmaz."""
        shape(d, ('items',)); L = d['items']
        if not isinstance(L, list) or not 1 <= len(L) <= BAG_EN_COK: raise Invalid('Unvan seçin')
        for x in L: shape(x, ('titleId', 'role', 'from'))
        ids = [uuid(x['titleId']) for x in L]
        if len(set(ids)) != len(ids): raise Invalid('Aynı unvan iki kez seçildi')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,)); R = self._roller(c)
            var = {r['id']: r['duty_code'] for r in c.execute('SELECT t.id,x.duty_code FROM aidexa_people.titles t LEFT JOIN aidexa_people.title_duty x ON x.title_id=t.id WHERE t.id=ANY(%s) AND t.active', (ids,)).fetchall()}
            for i, x in zip(ids, L):
                if i not in var: raise Missing('Unvan bulunamadı')
                if var[i] != x['from']: raise Conflict('Unvanın rolü değişti. Güncel bilgiyi yeniden alın.')
                if x['role'] is not None: self._baglanir(R, x['role'])
                self._bagla(c, actor, i, x['role'])
            return {'changed': len(L)}

    @staticmethod
    def _baglanir(R, kod):
        r = R.get(kod)
        if not r or not r['active']: raise Invalid('Etkin bir rol seçin')
        if r['locked']: raise Invalid('Bu görev unvana bağlanmaz; yalnız kişiye verilir')
        if r['scope'] == 'birim': raise Invalid('“Seçilen birim” kapsamındaki rol unvana bağlanmaz; yalnız kişiye verilir')

    def oneri_uygula(self, actor, d):
        """Onaylanan önerileri yazar: eksik önerilen roller oluşur, seçilen ve henüz rolü olmayan unvanlar bağlanır. Var olan rol ve bağ değişmez."""
        shape(d, ('titleIds',)); L = d['titleIds']
        if not isinstance(L, list) or len(L) > BAG_EN_COK: raise Invalid('Unvan seçimi geçersiz')
        ids = {uuid(x) for x in L}
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,)); R = self._roller(c); adlar = {r['name'] for r in R.values()}; n = m = 0
            for k, r in oneri.ROLLER.items():
                if k in R: continue
                if r['name'] in adlar: raise Conflict('“%s” adında başka bir rol var; adını değiştirip yeniden deneyin' % r['name'])
                self._yaz(c, actor, k, None, r['scope'], r['name'], r['description'], r['all'], r['tour'], True, oneri.ekranlar(r, self._gecerli), sorted(r['sensitive'])); n += 1
            R = self._roller(c)
            for t in c.execute('SELECT t.id,t.name FROM aidexa_people.titles t WHERE t.active AND t.id=ANY(%s) AND NOT EXISTS(SELECT 1 FROM aidexa_people.title_duty x WHERE x.title_id=t.id) ORDER BY t.name', (list(ids),)).fetchall():
                kod = oneri.unvan_rolu(t['name'])
                if kod: self._baglanir(R, kod); self._bagla(c, actor, t['id'], kod); m += 1
            return {'roles': n, 'titles': m}
