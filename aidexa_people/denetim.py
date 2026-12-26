"""EXA-121: modüllerin işlem kayıtlarının tek listede okunması (Sistem Ayarları › Denetim Kaydı). Yalnız portal yöneticisi.

Merkezi aidexa_people.audit tablosunu uygulama bilerek okuyamaz (yalnız ekler); buradaki kayıtlar modüllerin uygulamaya açık işlem günlükleridir.
Kişinin ücreti, kimlik numarası ya da sağlık bilgisi yoktur: kim, kimin kaydında, hangi işlemi, ne zaman.
"""
from .domain import Invalid, day
from .hassas import ALANLAR

MODUL = {'tanim': 'Tanımlar', 'mesai': 'Giriş-Çıkış', 'borc': 'Personel Borçları', 'harcama': 'Harcama ve Avans', 'bordro': 'Bordro ve Puantaj', 'butce': 'İK Bütçesi', 'hassas': 'Hassas bilgi görüntüleme',
         'dokuman': 'Doküman Yönetimi', 'gorev': 'Görev Yetkileri', 'vekalet': 'Vekalet', 'kariyer': 'Personel hareketi', 'isealim': 'İşe Alım', 'kayit': 'Performans, zimmet, İSG, eğitim', 'tema': 'Görünüm'}
# Her parça aynı sütunları verir: modül, işlem, nesne, işlemi yapan, ilgili kişi, zaman.
PARCA = ("SELECT 'tanim' AS module,action AS islem,kind::text AS nesne,actor,NULL::text AS subject,created_at AS at FROM aidexa_people.hr_definition_log",
         "SELECT 'mesai',action,to_char(day,'DD.MM.YYYY'),actor,subject,created_at FROM aidexa_people.attendance_log",
         "SELECT ekran,islem,NULL,actor,subject,created_at FROM aidexa_people.para_log",
         "SELECT 'hassas','view',alan,actor,subject,at FROM aidexa_people.hassas_goruntuleme",
         "SELECT 'dokuman',e.islem,NULL,e.actor,d.subject,e.at FROM aidexa_people.dokuman_erisim e JOIN aidexa_people.dokuman_dosya d ON d.id=e.dosya",
         "SELECT 'gorev','assign',duty_code,assigned_by,subject,created_at FROM aidexa_people.duty_assignment",
         "SELECT 'gorev','end',duty_code,ended_by,subject,ended_at FROM aidexa_people.duty_assignment WHERE ended_at IS NOT NULL",
         "SELECT 'vekalet','add',NULL,created_by,principal,created_at FROM aidexa_people.staff_delegation",
         "SELECT 'kariyer',kind,NULL,created_by,subject,created_at FROM aidexa_people.career_movement",
         "SELECT 'isealim',action,NULLIF(detail,''),actor,NULL,created_at FROM aidexa_people.recruitment_log",
         "SELECT CASE WHEN area IN ('dokuman','dokumankisi') THEN 'dokuman' ELSE 'kayit' END,summary,CASE WHEN area='dokumankisi' THEN NULL ELSE NULLIF(topic,'') END,actor,CASE WHEN area='dokumankisi' THEN topic END,created_at FROM aidexa_people.hr_record_log",
         "SELECT 'tema',action,area,actor,NULL,created_at FROM aidexa_people.theme_audit")
SAYFA = 100
KATLA = "lower(translate(%s,'Iİ','ıi'))"


def liste(store, modul='', bas='', bit='', once='', ara=''):
    from datetime import datetime
    kos, arg = [], []
    if modul:
        if modul not in MODUL: raise Invalid('Modül seçimi geçersiz')
        kos.append('x.module=%s'); arg.append(modul)
    for v, k in ((bas, "x.at>=(%s::date::timestamp AT TIME ZONE 'Europe/Istanbul')"), (bit, "x.at<((%s::date+1)::timestamp AT TIME ZONE 'Europe/Istanbul')")):
        if v: kos.append(k); arg.append(day(v))
    if once:
        try: z = datetime.fromisoformat(once)
        except ValueError: z = None
        if z is None or z.tzinfo is None: raise Invalid('Sayfa geçersiz')
        kos.append('x.at<%s'); arg.append(z)
    ara = ' '.join(ara.split())
    if len(ara) > 80: raise Invalid('Arama metni en çok 80 karakter olabilir')
    if ara: kos.append('strpos(' + KATLA % "concat_ws(' ',p.first_name,p.last_name,h.first_name,h.last_name,x.islem,x.nesne)" + ',%s)>0'); arg.append(ara.replace('I', 'ı').replace('İ', 'i').lower())
    with store.tx() as c:
        L = c.execute("SELECT x.module,x.islem AS action,x.nesne AS object,x.at,x.actor,NULLIF(concat_ws(' ',p.first_name,p.last_name),'') AS by,NULLIF(concat_ws(' ',h.first_name,h.last_name),'') AS target FROM (" + ' UNION ALL '.join(PARCA)
                      + ') x LEFT JOIN aidexa_people.person p ON p.subject=x.actor LEFT JOIN aidexa_people.person h ON h.subject=x.subject' + (' WHERE ' + ' AND '.join(kos) if kos else '') + ' ORDER BY x.at DESC LIMIT %s', (*arg, SAYFA + 1)).fetchall()
    for r in L:
        actor = r.pop('actor'); r['by'] = r['by'] or ('Zamanlayıcı' if actor == 'system' else 'Personel kaydı eşleşmemiş'); r['at'] = r['at'].isoformat()
        if r['module'] == 'hassas': r['object'] = ALANLAR[r['object']][0] if r['object'] in ALANLAR else (r['object'] or '').partition(':')[0].capitalize()
    return {'modules': [{'code': k, 'name': v} for k, v in MODUL.items()], 'more': len(L) > SAYFA, 'items': L[:SAYFA]}
