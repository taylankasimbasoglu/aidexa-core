"""EXA-121: Raporlar ekranının sunucu tarafı: tarih aralıklı Mesai ve Puantaj verisi, çalıştırılan rapor kaydı, akıllı hatırlatmalar.

Rapor dosyası sunucuda üretilmez ve saklanmaz; yalnız hangi raporun kim tarafından hangi süzgeçle çalıştırıldığı yazılır.
Puantaj verisini yalnız puantör yetkisi olan kişi alır; tutar, TC kimlik no ve sağlık bilgisi hiçbir rapora girmez.
Hatırlatma ve zamanlı rapor bildirimi portal gelen kutusuna (calendar_notification) düşer; var olan takvim zamanlayıcısı gönderir
(calendar_worker.py). E-posta gönderilmez, dosya eklenmez. Kurumun sessiz saatinde bildirim bekletilir.
"""
import hashlib
from datetime import date, datetime, timedelta
from uuid import NAMESPACE_URL, uuid5
from psycopg.types.json import Jsonb
from . import ik_ayar
from .bildirim_metni import metin
from .attendance import Attendance, extra, day_off
from .db import uuid
from .domain import TZ, Conflict, Forbidden, Invalid, day, shape, text, today
from .personnel import WORKING, Personnel

EN_COK_GUN = 366
PUANTOR_DEGIL = 'Puantaj raporunu yalnız puantör oluşturabilir; puantör yetkiniz kapalı.'
IK_LISTE = ("SELECT DISTINCT p.subject,concat_ws(' ',p.first_name,p.last_name) AS name,p.title FROM aidexa_people.duty_assignment a JOIN aidexa_people.duty d ON d.code=a.duty_code JOIN aidexa_people.person p ON p.subject=a.subject "
            "WHERE d.code='ik' AND d.active AND d.can_view AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s) AND p.account_type='staff' AND " + WORKING + ' ORDER BY name LIMIT 200')


def aralik(bas, bit):
    a, b = day(bas), day(bit)
    if b < a: raise Invalid('Bitiş tarihi başlangıçtan önce olamaz')
    if (b - a).days >= EN_COK_GUN: raise Invalid('Tarih aralığı en çok bir yıl olabilir')
    if a.year < 2000: raise Invalid('Geçersiz tarih')
    return a, b


def _dk(t): return int(t[:2]) * 60 + int(t[3:])


def mesai_satiri(r, plan, tatil):
    """Gün kaydından süreler (dakika). Çıkışı eksik kayıtta net ve fazla süre bilinmez (None)."""
    g, c, o = r['day'], r['in'], r['out']; m = {'subject': r['subject'], 'day': g, 'in': c, 'out': o, 'source': r['source'], 'shift': plan['ad'] if plan else None, 'worktime': plan['sablon'] if plan else None, 'net': None, 'late': None, 'extra': None}
    if c and o:
        n = _dk(o) - _dk(c); n += 1440 if n <= 0 else 0
        mola = plan['mola'] if plan else 0; m['net'] = max(0, n - mola) if n > mola else n
    if plan and not day_off(g, plan['gun'], g in tatil):
        if c: gec = _dk(c) - _dk(plan['bas']); m['late'] = gec if gec > plan['tolerans'] else 0
        if c and o: m['extra'] = extra({'in': _saat(c), 'out': _saat(o)}, _saat(plan['bas']), _saat(plan['bit']), False)
    elif plan and c and o: m['late'] = 0; m['extra'] = m['net']
    return m


def _saat(s): return datetime.strptime(s, '%H:%M').time()


# ---------- hatırlatmalar
def yildonumu(basla, bugun):
    for y in (bugun.year, bugun.year + 1):
        try: t = basla.replace(year=y)
        except ValueError: t = date(y, 2, 28)
        if t >= bugun: return t, y - basla.year


def olaylar(c, kural, bugun):
    """Kuralın bugünkü sonucu: [{subject, date, text}]. Kişi yoksa subject None (toplu olay)."""
    o, n = kural['event'], kural['threshold']; son = bugun + timedelta(days=n); K = "p.account_type='staff' AND " + WORKING
    ad = "concat_ws(' ',p.first_name,p.last_name) AS ad"
    if o == 'probation':
        R = c.execute(f'SELECT p.subject,{ad},d.probation_end AS t FROM aidexa_people.person p JOIN aidexa_people.person_detail d ON d.subject=p.subject WHERE {K} AND d.probation_end BETWEEN %s AND %s ORDER BY t,ad LIMIT 1000', (bugun, bugun, son)).fetchall()
        return [{'subject': r['subject'], 'date': r['t'], 'text': r['ad']} for r in R]
    if o == 'anniversary':
        L = []
        for r in c.execute(f'SELECT p.subject,{ad},p.start_date AS t FROM aidexa_people.person p WHERE {K} AND p.start_date IS NOT NULL LIMIT 5000', (bugun,)).fetchall():
            t, y = yildonumu(r['t'], bugun)
            if y >= 1 and t <= son: L.append({'subject': r['subject'], 'date': t, 'text': f"{r['ad']} · {y}. yıl"})
        return sorted(L, key=lambda x: (x['date'], x['text']))
    if o in ('training', 'first_aid'):
        ilk = o == 'first_aid'
        R = c.execute(f"""SELECT x.subject,x.ad,x.egitim,x.t FROM (SELECT DISTINCT ON (r.subject,COALESCE(k.merged_into,r.training_id,r.id)) r.subject,{ad},COALESCE(k.name,r.title) AS egitim,r.expires AS t FROM aidexa_people.learning_record r
              JOIN aidexa_people.person p ON p.subject=r.subject LEFT JOIN aidexa_people.trainings k ON k.id=r.training_id WHERE {K} AND r.active AND r.status='completed' ORDER BY r.subject,COALESCE(k.merged_into,r.training_id,r.id),r.completed DESC,r.updated_at DESC) x
              WHERE x.t BETWEEN %s AND %s AND (replace(lower(translate(x.egitim,'İI','iı')),' ','') LIKE '%%ilkyard%%')=%s ORDER BY x.t,x.ad LIMIT 1000""", (bugun, bugun, son, ilk)).fetchall()
        return [{'subject': r['subject'], 'date': r['t'], 'text': f"{r['ad']} · {r['egitim']}"} for r in R]
    if o == 'leave_low':
        R = c.execute(f"""SELECT p.subject,{ad},b.as_of AS t,b.carry+b.earned-b.used-b.pending-COALESCE((SELECT sum(q.charged) FROM aidexa_people.leave_request q JOIN aidexa_people.leave_type y ON y.code=q.kind WHERE q.subject=p.subject AND q.status='approved' AND y.uses_balance),0) AS kal
              FROM aidexa_people.leave_balance b JOIN aidexa_people.person p ON p.subject=b.subject WHERE {K} ORDER BY kal,ad LIMIT 5000""", (bugun,)).fetchall()
        return [{'subject': r['subject'], 'date': r['t'], 'text': f"{r['ad']} · {('%g' % r['kal']).replace('.', ',')} gün"} for r in R if r['kal'] < n]
    if o == 'missing_out':
        R = c.execute(f'SELECT a.day,count(*)::int AS n FROM aidexa_people.attendance_day a JOIN aidexa_people.person p ON p.subject=a.subject WHERE {K} AND a.time_in IS NOT NULL AND a.time_out IS NULL AND a.day BETWEEN %s AND %s GROUP BY a.day HAVING count(*)>=%s ORDER BY a.day DESC', (bugun, bugun - timedelta(days=7), bugun - timedelta(days=1), n)).fetchall()
        return [{'subject': None, 'date': r['day'], 'text': f"{r['n']} kişinin çıkış kaydı eksik"} for r in R]
    R = c.execute(f"""SELECT p.subject,{ad},k.data->>'ad' AS kalem,(h.data->>'yen')::date AS t FROM aidexa_people.hr_record h JOIN aidexa_people.person p ON p.subject=h.subject LEFT JOIN aidexa_people.hr_record k ON k.id=(h.data->>'k')::uuid
          WHERE {K} AND h.data->>'yen' IS NOT NULL AND (h.kind='zdemirbas' AND h.data->>'st' IN ('Zimmette','İade bekliyor') OR h.kind='kkt' AND h.data->>'durum'='Aktif') AND (h.data->>'yen')::date BETWEEN %s AND %s ORDER BY t,ad LIMIT 1000""", (bugun, bugun, son)).fetchall()
    return [{'subject': r['subject'], 'date': r['t'], 'text': f"{r['ad']} · {r['kalem'] or 'Zimmet'}"} for r in R]


def sessiz(c, an):
    """Kurum geneli sessiz saat (Sistem Ayarları › Bildirim). Tanım yoksa ya da kapalıysa bekletme yoktur."""
    r = c.execute("SELECT data FROM aidexa_people.hr_definition WHERE kind='quiet_hours' AND active").fetchone()
    if not r or not r['data']['on']: return False
    a, b, t = r['data']['start'], r['data']['end'], an.strftime('%H:%M')
    return a <= t < b if a < b else t >= a or t < b


def son_zaman(z, an):
    """Zamanlamanın an'a kadar gelmiş son çalışma anı (en çok 40 gün geriye)."""
    for i in range(41):
        g = an.date() - timedelta(days=i); t = datetime.combine(g, _saat(z['time']), an.tzinfo)
        if t > an: continue
        if z['type'] == 'haftalik' and (g.weekday() + 1) % 7 != z['weekday']: continue
        if z['type'] == 'aylik' and not ((g + timedelta(days=1)).day == 1 if z['monthday'] == 'son' else g.day == z['monthday']): continue
        return t
    return None


def donem(kod, bugun):
    if kod == 'gecen_ay': b = bugun.replace(day=1) - timedelta(days=1); return b.replace(day=1), b
    return {'son_30': bugun - timedelta(days=29), 'yil': bugun.replace(month=1, day=1)}.get(kod, bugun.replace(day=1)), bugun


def bildir(c, kime, anahtar, baslik, gun, tur='hr_reminder'):
    """Çalışan personelin portal gelen kutusuna bir kez düşer; aynı anahtar ikinci kez yazılmaz. Başlık boşsa bildirim kuralı kapalıdır."""
    if not baslik: return 0
    if not kime: return 0
    k = hashlib.sha256(('ik-rapor:' + anahtar).encode()).hexdigest()
    return len(c.execute("INSERT INTO aidexa_people.calendar_notification(subject,notification_key,title,kind,starts) SELECT p.subject,%s,%s,%s,%s FROM aidexa_people.person p WHERE p.subject=ANY(%s) AND p.account_type='staff' AND " + WORKING
                         + ' ON CONFLICT(subject,notification_key) DO NOTHING RETURNING subject', (k, baslik[:300], tur, gun, sorted(kime), today())).fetchall())


class IkRapor:
    def __init__(self, store, hassas): self.store, self.hassas = store, hassas

    def ozet(self, actor):
        with self.store.tx() as c:
            t = today(); P = ik_ayar.puantorler(c)
            aday = c.execute(IK_LISTE, (t, t, t)).fetchall(); eksik = P - {r['subject'] for r in aday}
            if eksik: aday += c.execute("SELECT subject,concat_ws(' ',first_name,last_name) AS name,title FROM aidexa_people.person WHERE subject=ANY(%s) ORDER BY name", (sorted(eksik),)).fetchall()
            K = c.execute("SELECT id,data FROM aidexa_people.hr_definition WHERE kind='report_rule' AND active LIMIT 100").fetchall()
            H = {str(r['id']): [{'date': x['date'], 'text': x['text']} for x in olaylar(c, r['data'], t)] for r in K}
            R = c.execute("SELECT r.id,r.template_id,r.name,r.source,r.format,r.params,r.rows,r.origin,r.created_at,concat_ws(' ',p.first_name,p.last_name) AS by,p.title FROM aidexa_people.report_run r LEFT JOIN aidexa_people.person p ON p.subject=r.actor "
                          "WHERE (r.source<>'puantaj' OR %s) AND (r.actor=%s OR r.params->>'access' IS DISTINCT FROM 'self') ORDER BY r.created_at DESC,r.id LIMIT 20", (actor in P, actor)).fetchall()
            S = {str(r['template_id']): r['at'] for r in c.execute('SELECT template_id,max(created_at) AS at FROM aidexa_people.report_run WHERE template_id IS NOT NULL GROUP BY template_id').fetchall()}
        return {'today': t, 'actor': actor, 'timekeeper': actor in P, 'candidates': aday, 'reminders': H, 'runs': [dict(r, id=str(r['id']), by=r['by'] or 'Bilinmiyor', title=r['title'] or '') for r in R], 'lastRuns': S}

    def veri(self, actor, kaynak, bas, bit):
        a, b = aralik(bas, bit)
        if kaynak == 'mesai':
            A = Attendance(self.store); tatil = set(A._holidays(a, b))
            with self.store.tx() as c:
                from .vardiya import oku
                plan = oku(c); B = {r['subject']: r['unit_id'] for r in c.execute("SELECT subject,unit_id FROM aidexa_people.person WHERE account_type='staff' LIMIT 5000").fetchall()}
                R = A._days(c, a, b)
            if len(R) >= 20000: raise Invalid('Bu aralıkta çok fazla kayıt var; daha kısa bir aralık seçin')
            return {'from': a, 'to': b, 'items': [mesai_satiri(r, plan(B.get(r['subject']), r['day']), tatil) for r in R]}
        if kaynak == 'puantaj':
            from .bordro import kadro, puantaj
            from .para import Defter
            with self.store.tx() as c:
                if actor not in ik_ayar.puantorler(c): raise Forbidden(PUANTOR_DEGIL)
                d = Defter(c, self.hassas, actor); dn = {'id': '-', 'bas': a, 'bit': min(b, d.bugun)}
                if dn['bit'] < a: return {'from': a, 'to': b, 'items': []}
                subs = kadro(d, dn); X = puantaj(d, dn, subs); plan = d.vardiyalar(); P = d.kisiler(); L = []
                for s in subs:
                    n = 0
                    for g in X[s]['gunler']:
                        if not g['k'] or g['k'] in 'HPIR' or g.get('uz') or g.get('kat'): continue  # çalışılmayan gün; tatildeki mesai normal süre değildir
                        v = plan(P[s]['birim'], g['t']); n += (_dk(v['bit']) - _dk(v['bas'])) % 1440 - v['mola'] if v else 480
                    x = X[s]; L.append({'subject': s, 'worked': x['cal'], 'normal': n, 'overtime': x['ms'], 'leave': x['iz'] + x['ra'], 'absent': x['uz']})
            return {'from': a, 'to': b, 'items': L}
        raise Invalid('Rapor kaynağı geçersiz')

    def calisti(self, actor, ident, d):
        """Rapor oluşturuldu: dosya değil, kaydı yazılır."""
        shape(d, ('templateId', 'name', 'source', 'format', 'params', 'rows')); ident = uuid(ident)
        k, p = ik_ayar.sec(d['source'], ik_ayar.ALANLAR, 'Veri kaynağı seçin'), shape(d['params'], ('fields', 'city', 'unitId', 'worker', 'from', 'to')); L = p['fields']
        if not isinstance(L, list) or not L or any(not isinstance(x, str) or x not in ik_ayar.ALANLAR[k] for x in L): raise Invalid('Rapor alanları geçersiz')
        a, b = aralik(p['from'], p['to']) if p['from'] is not None or p['to'] is not None else (None, None)
        o = {'fields': L, 'city': text(p['city'], 60) if p['city'] is not None else None, 'unitId': str(uuid(p['unitId'])) if p['unitId'] is not None else None, 'worker': ik_ayar.sec(p['worker'], ik_ayar.CALISAN, 'Çalışan türünü seçin'),
             'from': a.isoformat() if a else None, 'to': b.isoformat() if b else None}
        ad, f, n = text(d['name'], 80), ik_ayar.sec(d['format'], ik_ayar.BICIM, 'Biçim seçin'), ik_ayar.tam(d['rows'], 1, 1000000, 'Kayıt sayısı')
        with self.store.tx() as c:
            if k == 'puantaj' and actor not in ik_ayar.puantorler(c): raise Forbidden(PUANTOR_DEGIL)
            t = None
            if d['templateId'] is not None:
                t = uuid(d['templateId']); r = c.execute("SELECT data FROM aidexa_people.hr_definition WHERE id=%s AND kind='report_template' AND active", (t,)).fetchone()
                if not r or r['data']['access'] == 'self' and r['data']['owner'] != actor: raise Conflict('Şablon silinmiş ya da pasife alınmış')
                o['access'] = r['data']['access']
            if not c.execute('INSERT INTO aidexa_people.report_run(id,template_id,name,source,format,params,rows,actor) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id', (ident, t, ad, k, f, Jsonb(o), n, actor)).fetchone(): raise Conflict('Bu rapor zaten kaydedilmiş')
            self.store.audit(c, actor, str(ident), 'report.run')
        return {'id': str(ident)}

    # ---------- zamanlayıcı (calendar_worker)
    def zamanla(self, an=None):
        """Etkin kuralların bildirimleri ve zamanı gelen şablonlar. Aynı olay aynı kişiye bir kez bildirilir; hata bir kuralı durdurur, diğerlerini durdurmaz."""
        an = an or datetime.now(TZ); t = an.date(); out = {'reminders': 0, 'reports': 0, 'failed': 0}
        with self.store.tx() as c:
            if sessiz(c, an): return dict(out, quiet=True)
            K = c.execute("SELECT id,kind,data,updated_at FROM aidexa_people.hr_definition WHERE kind IN ('report_rule','report_template') AND active ORDER BY kind,id LIMIT 1000").fetchall()
            ik = {r['subject'] for r in c.execute(IK_LISTE, (t, t, t)).fetchall()}; amir = Personnel(self.store)._graph(c)[3]
            uye = {}
            for r in c.execute("SELECT subject,unit_id FROM aidexa_people.person WHERE account_type='staff' AND unit_id IS NOT NULL LIMIT 5000").fetchall(): uye.setdefault('birim:' + str(r['unit_id']), set()).add(r['subject'])

        def kimler(L, sub=None):
            o = set()
            for x in L: o |= ik if x == 'ik' else {amir.get(sub, {}).get('manager')} - {None} if x == 'yonetici' else {x[5:]} if x.startswith('kisi:') else uye.get(x, set())
            return o
        for r in K:
            v = r['data']
            try:
                with self.store.tx() as c:
                    c.execute('SELECT pg_advisory_xact_lock(8216050)')
                    if not c.execute('SELECT 1 FROM aidexa_people.hr_definition WHERE id=%s AND active AND updated_at=%s', (r['id'], r['updated_at'])).fetchone(): continue
                    if r['kind'] == 'report_rule':
                        for x in olaylar(c, v, t): out['reminders'] += bildir(c, kimler(v['recipients'], x['subject']), f"{r['id']}:{x['subject'] or '-'}:{x['date']}", metin(c, 'hr_reminder', olay=ik_ayar.OLAY[v['event']][0], kayit=x['text'], tarih=x['date'].strftime('%d.%m.%Y')), x['date'])
                        continue
                    z = v['schedule']; n = son_zaman(z, an) if z['type'] != 'elle' else None
                    if not n or n < r['updated_at'] or an - n > timedelta(days=1): continue
                    a, b = donem(v['period'], t); p = {'fields': v['fields'], 'city': v['city'], 'unitId': v['unitId'], 'worker': v['worker'], 'from': a.isoformat(), 'to': b.isoformat(), 'access': v['access']}
                    i = uuid5(NAMESPACE_URL, f"aidexa-rapor/{r['id']}/{n.isoformat()}")
                    if not c.execute("INSERT INTO aidexa_people.report_run(id,template_id,name,source,format,params,origin,actor) VALUES(%s,%s,%s,%s,%s,%s,'zamanli',%s) ON CONFLICT DO NOTHING RETURNING id", (i, r['id'], v['name'], v['source'], v['format'], Jsonb(p), v['owner'])).fetchone(): continue
                    out['reports'] += 1
                    if v['source'] == 'puantaj': A = {x[5:] for x in v['recipients']} & ik_ayar.puantorler(c)
                    else: A = kimler([x for x in v['recipients'] if x != 'yonetici']) | (set() if 'yonetici' not in v['recipients'] else {m['manager'] for m in amir.values() if m['manager']})
                    bildir(c, A, str(i), metin(c, 'hr_report', rapor=v['name']), t, 'hr_report')
            except Exception: out['failed'] += 1
        from . import ik_bildirim
        try:
            with self.store.tx() as c: out['reminders'] += ik_bildirim.zamanla(self.store, c, t, amir, self.hassas)
        except Exception: out['failed'] += 1
        return out
