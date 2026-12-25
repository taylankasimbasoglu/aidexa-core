"""EXA-121 (kullanıcı isteği 25.12.2026): prototipteki örnek personel gerçek kayda yüklenir; organizasyon ağacı dolu görünür.

Kişiler tamamen uydurmadır, giriş hesapları yoktur ve kimlikleri 'ornek-' ile başlar. TC kimlik no, IBAN, ücret ve sağlık bilgisi yazılmaz.
Yalnız ekleme: var olan kişiye (düzeltilmiş örnek kart dahil) dokunulmaz, bu yüzden yarıda kalan yükleme yeniden çalıştırılabilir.
Ehliyet, SRC ve psikoteknik yalnız unvanı araç kullanmayı gerektirende bulunur.

  python -m aidexa_people.ornek_personel          yalnız sayar, yazmaz
  python -m aidexa_people.ornek_personel --yaz    yükler
"""
import argparse, base64, io, json, os
from datetime import timedelta
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from .db import Store
from .domain import today
from .personnel import Personnel
from .vehicle import Vehicle

KOK = Path(__file__).resolve().parent
ACTOR = 'ornek-personel-yukleme'
ONEK = 'ornek-'


def kisiler(): return json.loads((KOK / 'ornek/personel.json').read_text(encoding='utf-8'))


def resim_dosyasi():
    for p in (KOK.parent / 'insan_kaynaklari/gorsel/kisiler.png', KOK.parent / 'portal/insan_kaynaklari/gorsel/kisiler.png'):
        if p.is_file(): return p
    raise SystemExit('Örnek kişi resimleri bulunamadı')


def resim(tablo, n):
    """Prototipteki resim tablosundan (12 sütun, 100x120) n. kişinin çizimi; 600x720 JPEG, base64."""
    from PIL import Image
    x, y = n % 12 * 100, n // 12 * 120; out = io.BytesIO()
    tablo.crop((x, y, x + 100, y + 120)).convert('RGB').resize((600, 720), Image.LANCZOS).save(out, 'JPEG', quality=90)
    return base64.b64encode(out.getvalue()).decode()


def birim_bul(kod, birimler):
    """Prototipteki alt birim (3407-YH) sunucuda yoksa kişi bağlı olduğu birime (3407) yazılır."""
    return birimler.get(kod) or birimler.get(kod.split('-')[0])


def yer_kodu(birim, idler):
    """Sicildeki yer kodu: yukarı doğru ilk 4 haneli birim; Genel Merkez'deki kurullarda 0034, Ankara Şube Yönetim Kurulu'nda 0006."""
    while birim:
        if len(birim['code']) == 4 and birim['code'].isdigit(): return birim['code']
        if birim['code'] == 'SBK': return '0006'
        birim = idler.get(birim['parent_id'])
    return '0034'


def arac_belgesi(k, bugun):
    d = lambda gun: (bugun + timedelta(days=gun)).isoformat(); n = int(k['id'][-3:]) % 60
    return dict(version=None, license=dict(until=d(1500 + n), classes=[{'class': 'B', 'issued': d(-2500 - n)}]), src=[{'class': 'SRC4', 'issued': d(-700 - n), 'until': d(1100 + n)}],
                psycho=dict(date=d(-400 - n), until=d(1400 + n), suitable=True), required=dict(license=True, src=True, psycho=True), manual=None)


def hazirla(store, liste):
    """Yazmadan önce bütün birim ve unvanları doğrular; eksik varsa hiçbir şey yazılmaz."""
    with store.tx() as c:
        idler = {u['id']: u for u in c.execute('SELECT id,code,parent_id FROM aidexa_people.units WHERE active').fetchall()}
        unvanlar = {t['name']: t for t in c.execute('SELECT id,name,vehicle_use FROM aidexa_people.titles WHERE active').fetchall()}
        var = {r['subject'] for r in c.execute('SELECT subject FROM aidexa_people.person WHERE subject LIKE %s', (ONEK + '%',)).fetchall()}
        sira = {r['yer']: r['n'] for r in c.execute("SELECT substr(registry_no,2,4) AS yer,max(substr(registry_no,6)::int) AS n FROM (SELECT registry_no FROM aidexa_people.used_registry_numbers UNION SELECT registry_no FROM aidexa_people.person WHERE registry_no IS NOT NULL) q GROUP BY 1").fetchall()}
    birimler = {u['code']: u for u in idler.values()}
    eksik = sorted({k['birim'] for k in liste if not birim_bul(k['birim'], birimler)} | {k['unvan'] for k in liste if k['unvan'] not in unvanlar})
    if eksik: raise SystemExit('Sunucuda bulunmayan birim veya unvan: ' + ', '.join(eksik))
    isler = []
    for k in liste:
        if k['id'] in var: continue
        b, t = birim_bul(k['birim'], birimler), unvanlar[k['unvan']]; yer = yer_kodu(b, idler); sira[yer] = sira.get(yer, 0) + 1
        if sira[yer] > 999: raise SystemExit('Sicil numarası sınırı doldu: ' + yer)
        isler.append(dict(k, unit=str(b['id']), title=str(t['id']), sicil='P%s%03d' % (yer, sira[yer]), arac=k['src'] or t['vehicle_use']))
    return isler


def yukle(store, isler, tablo=None):
    p, v, bugun = Personnel(store), Vehicle(store), today()
    for k in isler:
        store.put_person(ACTOR, k['id'], dict(first=k['ad'], last=k['soyad'], title=k['unvan'], unitId=k['unit'], start=k['giris'], type='staff', active=not k['ayrilis'], version=None,
                                              registryNo=k['sicil'], titleIds=[k['title']], hazardClass=None, vehicleUse=True if k['arac'] else None), require_registry_no=True)
    birim_baslari(store, kisiler())
    return bolumler(store, p, v, kisiler(), tablo, bugun)


def birim_baslari(store, liste):
    """Başında kimse kayıtlı olmayan birime, o birimin yönetici unvanını taşıyan örnek kişi yazılır; amir bağları buradan hesaplanır.
    Kayıtlı bir birim başı varsa değişmez. İdari İşler'in müdürü İnsan Kaynakları'nda kayıtlıdır (iki müdürlüğün ortak müdürü)."""
    with store.tx() as c:
        birimler = {u['code']: u for u in c.execute('SELECT id,code,name,parent_id,active,version,manager_title,manager_subject FROM aidexa_people.units WHERE active').fetchall()}
        kisi = {r['subject']: r['unit_id'] for r in c.execute('SELECT subject,unit_id FROM aidexa_people.person WHERE active AND subject LIKE %s', (ONEK + '%',)).fetchall()}
    n = 0
    for u in birimler.values():
        if u['manager_subject'] or not u['manager_title']: continue
        yer = {u['id']} | ({birimler['IKM']['id']} if u['code'] == 'IDM' and 'IKM' in birimler else set())
        bas = next((k['id'] for k in liste if k['unvan'] == u['manager_title'] and kisi.get(k['id']) in yer), None)
        if not bas: continue
        store.put_unit(ACTOR, str(u['id']), dict(code=u['code'], name=u['name'], parentId=str(u['parent_id']) if u['parent_id'] else None, active=True, version=u['version'], managerSubject=bas)); n += 1
    return n


def bolumler(store, p, v, liste, tablo, bugun):
    """Her kişinin yalnız hiç yazılmamış bölümlerini doldurur; kullanıcının düzelttiği bölüm ezilmez."""
    with store.tx() as c:
        kart = {r['subject']: r for r in c.execute("""SELECT p.subject,p.vehicle_use,u.code,EXISTS(SELECT 1 FROM aidexa_people.person_detail x WHERE x.subject=p.subject) AS detay,
          EXISTS(SELECT 1 FROM aidexa_people.person_photo x WHERE x.subject=p.subject) AS foto,EXISTS(SELECT 1 FROM aidexa_people.vehicle_authority x WHERE x.subject=p.subject) AS arac,
          EXISTS(SELECT 1 FROM aidexa_people.family_day x WHERE x.subject=p.subject) AS aile
          FROM aidexa_people.person p LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.subject LIKE %s""", (ONEK + '%',)).fetchall()}
    n = 0
    for k in liste:
        r = kart.get(k['id'])
        if not r: continue
        if not r['aile']:
            for i, (ad, yakin, tur, tarih) in enumerate(k['aile']):
                store.put_family_hr(ACTOR, k['id'], str(uuid5(NAMESPACE_URL, 'aidexa/%s/aile/%d' % (k['id'], i))), dict(version=None, record=dict(name=ad, kind=yakin, event=tur, date=tarih)))
        if tablo is not None and not r['foto']: p.put_photo(ACTOR, k['id'], dict(content=resim(tablo, k['resim'])))
        if r['vehicle_use'] and not r['arac'] and not k['ayrilis']: v.put(ACTOR, k['id'], arac_belgesi(k, bugun))
        if not r['detay']: p.put_detail(ACTOR, k['id'], dict(version=None, detail=k['detay'])); n += 1
    return n


def main():
    a = argparse.ArgumentParser(); a.add_argument('--yaz', action='store_true'); yaz = a.parse_args().yaz
    from PIL import Image
    store, liste = Store(os.environ['AIDEXA_PEOPLE_DSN']), kisiler(); isler = hazirla(store, liste); tablo = Image.open(resim_dosyasi())
    print('Örnek kişi: %d · zaten kayıtlı: %d · eklenecek: %d · araç belgesi olacak: %d' % (len(liste), len(liste) - len(isler), len(isler), sum(bool(k['arac']) for k in isler)))
    if not yaz: return print('Yalnız sayım yapıldı; yüklemek için --yaz ekleyin.')
    yukle(store, isler, tablo)
    with store.tx() as c:
        s = c.execute("""SELECT count(*) AS kisi,count(*) FILTER (WHERE EXISTS(SELECT 1 FROM aidexa_people.person_detail x WHERE x.subject=p.subject)) AS detay,
          count(*) FILTER (WHERE EXISTS(SELECT 1 FROM aidexa_people.person_photo x WHERE x.subject=p.subject)) AS foto,
          count(*) FILTER (WHERE EXISTS(SELECT 1 FROM aidexa_people.src_certificate x WHERE x.subject=p.subject)) AS src,count(DISTINCT unit_id) AS birim,
          (SELECT count(*) FROM aidexa_people.units u WHERE u.active AND u.manager_subject LIKE %s) AS bas FROM aidexa_people.person p WHERE subject LIKE %s""", (ONEK + '%',) * 2).fetchone()
    print('Kayıtlı örnek kişi: %(kisi)d · detay: %(detay)d · resim: %(foto)d · SRC: %(src)d · birim: %(birim)d · başı dolan birim: %(bas)d' % s)


if __name__ == '__main__': main()
