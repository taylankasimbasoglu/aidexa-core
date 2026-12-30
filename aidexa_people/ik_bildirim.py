"""EXA-121: Performans hatırlatması ve İSG süre uyarıları (portal bildirimi).

Elle gönderim ekrandaki "Hatırlat" düğmesidir; kurala bağlı gönderimi takvim zamanlayıcısı yapar (ik_rapor.zamanla çağırır).
Kanal yalnız portaldır: e-posta ve mobil kanal seçilse de gönderim yapılmaz. Aynı kişiye aynı olay için bir kez bildirim gider.
"""
from datetime import date, timedelta
from .bildirim_metni import metin
from .domain import Conflict, Invalid, Missing, shape, today
from .hr_records import SGK_TUR
from .ik_rapor import IK_LISTE, bildir
from .personnel import WORKING, Personnel

GRUP = {'oz': ('Öz değerlendirme bekleyen', 'Öz değerlendirme', 'Öz değerlendirmeniz bekleniyor'), 'yon': ('Yönetici değerlendirmesi bekleyen', 'Yöneticide', 'Yönetici değerlendirmeniz bekleniyor'),
        'bas': ('Başlamayan', 'Başlamadı', 'Değerlendirmeniz başlamadı')}
ASAMA = {'Hedef belirleme': 'hS', 'Öz değerlendirme': 'oS', 'Yönetici değerlendirmesi': 'yS', '360° geri bildirim': 'tS', 'Kalibrasyon toplantısı': 'kal', 'Sonuçların paylaşılması': 'sonuc'}
KAPALI = ' bildirimi Sistem Ayarları › Bildirim Kuralları’nda kapalı'


def tr(d): return d.strftime('%d.%m.%Y')


def acik_donem(c): return c.execute("SELECT id,data FROM aidexa_people.hr_record WHERE kind='donem' AND data->>'durum'='Açık' ORDER BY data->>'bas' DESC,id LIMIT 1").fetchone()


def bekleyen(c, donem, gruplar):
    """[(kişi, grup kodu)]: açık dönemde seçilen gruptaki çalışan personel."""
    d = {GRUP[g][1]: g for g in gruplar}
    return [(r['subject'], d[r['durum']]) for r in c.execute("SELECT h.subject,h.data->>'durum' AS durum FROM aidexa_people.hr_record h JOIN aidexa_people.person p ON p.subject=h.subject WHERE h.kind='degerlendirme' AND h.data->>'donem'=%s AND h.data->>'durum'=ANY(%s) AND p.account_type='staff' AND "
                                                                + WORKING + ' ORDER BY h.subject LIMIT 5000', (str(donem), list(d), today())).fetchall()]


def perf_gonder(c, dn, L, ek, amir, yonetici, asama=None, tarih=None):
    """Kişilere ve (istenirse) yöneticilerine gönderir; yönetici kaç kişi beklediğini tek bildirimde görür. Dönen: (kişi, yönetici)."""
    n = m = 0; son = tr(tarih or date.fromisoformat(dn['data']['son'])); say = {}
    for s, g in L:
        n += bildir(c, {s}, f"perf:{dn['id']}:{s}:{ek}", metin(c, 'performance', asama=asama or GRUP[g][2], tarih=son), today())
        y = amir.get(s, {}).get('manager')
        if y and (yonetici or g == 'yon'): say[y] = say.get(y, 0) + 1
    for y, k in say.items(): m += bildir(c, {y}, f"perf-yon:{dn['id']}:{y}:{ek}", metin(c, 'performance', asama=f"{asama + ' · ' if asama else ''}ekibinizde {k} kişinin değerlendirmesi bekliyor", tarih=son), today())
    return n, m


class IkBildirim:
    def __init__(self, store): self.store = store

    def performans(self, actor, d):
        """groups: oz | yon | bas; subject: yalnız o kişi (liste satırındaki Hatırlat)."""
        shape(d, ('groups', 'subject')); G = d['groups']
        if not isinstance(G, list) or not G or len(set(map(str, G))) != len(G) or any(g not in GRUP for g in G): raise Invalid('En az bir grup seçin')
        with self.store.tx() as c:
            dn = acik_donem(c)
            if not dn: raise Conflict('Açık değerlendirme dönemi yok')
            if metin(c, 'performance', asama='', tarih='') is None: raise Conflict('Performans' + KAPALI)
            L = [x for x in bekleyen(c, dn['id'], G) if d['subject'] is None or x[0] == d['subject']]
            if not L: raise Missing('Seçimde hatırlatma bekleyen kişi yok')
            yon = c.execute("SELECT 1 FROM aidexa_people.hr_record WHERE kind='hatirlatma' AND (data->>'aktif')::boolean AND (data->>'yon')::boolean LIMIT 1").fetchone() is not None
            n, m = perf_gonder(c, dn, L, 'elle:' + today().isoformat(), Personnel(self.store)._graph(c)[3], yon)
            if n or m:
                c.execute("INSERT INTO aidexa_people.hr_record_log(area,actor,topic,summary) VALUES('performans',%s,'Hatırlatma',%s)", (actor, f'Hatırlatma gönderildi: {n} kişi' + (f', {m} yönetici' if m else ''))); self.store.audit(c, actor, str(dn['id']), 'performans.hatirlat')
        return {'sent': n, 'managers': m, 'waiting': len(L)}

    def program(self, actor, d):
        """İSG yıllık programı bütün etkin personele bildirilir; günde bir kez."""
        shape(d, ('year',)); y = d['year']; t = today()
        if type(y) is not int or y not in (t.year, t.year + 1): raise Invalid('Yıl geçersiz')
        with self.store.tx() as c:
            k = c.execute("SELECT count(*) AS n FROM aidexa_people.hr_record WHERE kind='program' AND (data->>'yil')::int=%s AND data->>'dur'<>'İptal'", (y,)).fetchone()['n']
            if not k: raise Conflict('Bu yılın programında eğitim yok')
            b = metin(c, 'isg_program', yil=y, sayi=k)
            if b is None: raise Conflict('İSG yıllık programı' + KAPALI)
            n = bildir(c, {r['subject'] for r in c.execute("SELECT p.subject FROM aidexa_people.person p WHERE p.account_type='staff' AND " + WORKING + ' LIMIT 5000', (t,)).fetchall()}, f'isg-program:{y}:{t}', b, t)
            if n: c.execute("INSERT INTO aidexa_people.hr_record_log(area,actor,topic,summary) VALUES('isg',%s,'ayar',%s)", (actor, f'Yıllık program personele bildirildi: {y} · {n} kişi')); self.store.audit(c, actor, str(y), 'isg.program_bildir')
        return {'sent': n}


# ---------- zamanlayıcı
def performans_kurallari(store, c, t, amir):
    dn = acik_donem(c); n = 0
    if not dn: return 0
    for r in c.execute("SELECT id,data FROM aidexa_people.hr_record WHERE kind='hatirlatma' AND (data->>'aktif')::boolean AND data->'kanal' ? 'Portal' ORDER BY sort,id LIMIT 200").fetchall():
        k = r['data']; g = date.fromisoformat(dn['data'][ASAMA[k['asama']]])
        if g + timedelta(days=k['zaman']) != t: continue
        L = bekleyen(c, dn['id'], [x for x, v in GRUP.items() if v[0] == k['grup']] or list(GRUP))
        if k['grup'] == 'Tüm katılımcılar': L = [(x['subject'], 'bas') for x in c.execute("SELECT h.subject FROM aidexa_people.hr_record h JOIN aidexa_people.person p ON p.subject=h.subject WHERE h.kind='degerlendirme' AND h.data->>'donem'=%s AND " + WORKING, (str(dn['id']), t)).fetchall()]
        n += sum(perf_gonder(c, dn, L, f"{r['id']}:{t}", amir, k['yon'], k['asama'], g))
    return n


def is_gunu(a, n, tatil):
    while n:
        a += timedelta(days=1)
        if a.weekday() < 5 and a not in tatil: n -= 1
    return a


def isg_uyarilari(store, c, t, amir, saglik=None, tatil=()):
    """uyari kuralları: eğitim ve muayene geçerliliği, iş kazası SGK bildirimi. Kalan süre kuralın eşiğine inince her eşik için bir bildirim."""
    from .hassas import Kapali
    K = [r for r in c.execute("SELECT id,data FROM aidexa_people.hr_record WHERE kind='uyari' AND (data->>'aktif')::boolean AND data->'kanal' ? 'portal' ORDER BY sort,id LIMIT 200").fetchall() if r['data']['key'] != 'ozel']
    if not K: return 0
    kisi = {r['subject']: r['ad'] for r in c.execute("SELECT p.subject,concat_ws(' ',p.first_name,p.last_name) AS ad FROM aidexa_people.person p WHERE p.account_type='staff' AND " + WORKING + ' LIMIT 5000', (t,)).fetchall()}
    rol = {'ik': {r['subject'] for r in c.execute(IK_LISTE, (t, t, t)).fetchall()}, 'isg': {r['subject'] for r in c.execute(IK_LISTE.replace("d.code='ik'", "d.code='isg'"), (t, t, t)).fetchall()}}; n = 0
    for r in K:
        k = r['data']; L = []  # (anahtar, ilgili kişi, ad, kayıt, son gün, kalan)
        if k['key'] == 'egit': L = [(x[0], x[1], kisi[x[1]], x[2], x[3], (x[3] - t).days) for x in egitim_bitisleri(c) if x[1] in kisi]
        elif k['key'] == 'saglik' and saglik:
            try: L = [(i, s, kisi[s], 'Periyodik muayene', b, (b - t).days) for s, i, b in saglik.yenilemeler(c) if s in kisi]
            except Kapali: L = []
        elif k['key'] == 'sgk':
            for x in c.execute("SELECT id,subject,data FROM aidexa_people.hr_record WHERE kind='olay' AND data->>'tur'=ANY(%s) AND data->>'sgk' IS NULL AND (data->>'d')::date>=%s", (list(SGK_TUR), t - timedelta(days=30))).fetchall():
                a = date.fromisoformat(x['data']['d']); b = is_gunu(a, 3, tatil); m = 0
                while m < 9 and is_gunu(t, m, tatil) < b: m += 1
                L.append((x['id'], x['subject'], x['data']['tur'], 'olay ' + tr(a), b, m if t <= b else -1))
        for anahtar, s, ad, kayit, b, kalan in L:
            esik = min((g for g in k['gun'] if g >= kalan), default=None)
            if kalan < 0 or esik is None: continue
            kisiler = {'by': amir.get(s, {}).get('manager'), 'sorumlu' if k['key'] == 'sgk' else 'kisi': s}  # olayda kişi, DÖF sorumlusudur
            kime = set().union(*(rol[q] if q in rol else {kisiler.get(q)} for q in k['roller'])) - {None}
            n += bildir(c, kime, f"isg:{r['id']}:{anahtar}:{b}:{esik}", metin(c, 'isg', uyari=k['ad'], kisi=ad, kayit=kayit, tarih=tr(b)), b)
    return n


def egitim_bitisleri(c):
    """İSG ekranındaki hesap: kayıtta bitiş yazılıysa o, değilse eğitim tarihi + türün periyodu (sınıfa göre 2 ya da 3 yıl, İSG-K05). [(kayıt, kişi, ad, bitiş)]"""
    R = c.execute("""SELECT DISTINCT ON (r.subject,r.training_id) r.id,r.subject,t.name AS ad,r.completed,r.expires,h.data AS d,COALESCE(p.hazard_class,u.hazard_class) AS sinif FROM aidexa_people.learning_record r JOIN aidexa_people.trainings t ON t.id=r.training_id
          JOIN aidexa_people.hr_record h ON h.kind='egturu' AND (h.data->>'aktif')::boolean AND (SELECT COALESCE(k.merged_into,k.id) FROM aidexa_people.trainings k WHERE k.id=(h.data->>'kid')::uuid)=r.training_id
          JOIN aidexa_people.person p ON p.subject=r.subject LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE r.active AND r.status='completed' AND r.completed IS NOT NULL ORDER BY r.subject,r.training_id,r.completed DESC,r.updated_at DESC,r.id""").fetchall()
    return [(r['id'], r['subject'], r['ad'], r['expires'] or ay_ekle(r['completed'], (24 if r['sinif'] == 'tehlikeli' else 36) if r['d']['per'] == 'sinif' else r['d']['ay'])) for r in R]


def ay_ekle(d, n):
    y, m = divmod(d.month - 1 + n, 12); y += d.year; m += 1
    for g in range(d.day, 27, -1):
        try: return d.replace(year=y, month=m, day=g)
        except ValueError: pass
    return d.replace(year=y, month=m, day=min(d.day, 28))


def zamanla(store, c, t, amir, hassas):
    from .attendance import Attendance
    from .isg_saglik import IsgSaglik
    return performans_kurallari(store, c, t, amir) + isg_uyarilari(store, c, t, amir, IsgSaglik(store, hassas) if hassas else None, set(Attendance(store)._holidays(t - timedelta(days=30), t + timedelta(days=10))))
