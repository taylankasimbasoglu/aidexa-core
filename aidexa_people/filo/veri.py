"""EXA-144: Araç ve Filo okumaları. Ekrana giden anlık görüntü (goruntu) kişinin rolüne göre süzülür; süzme sunucudadır."""
from ..domain import today
from . import kurallar as K

S = 'aidexa_people.'
ADLI = "btrim(p.first_name||' '||p.last_name)"


def hepsi(c, q, *a): return c.execute(q, a).fetchall()
def tek(c, q, *a): return c.execute(q, a).fetchone()
def g(v): return v.isoformat() if v else ''
def zt(z): return (z.date().isoformat(), z.strftime('%H:%M')) if z else ('', '')
def say(n): return float(n)


def ad_duzelt(x):
    """not_ ve is_: Python'un ayrılmış sözcükleri; ekrana not ve is olarak gider."""
    if isinstance(x, dict): return {{'not_': 'not', 'is_': 'is'}.get(k, k): ad_duzelt(v) for k, v in x.items()}
    return [ad_duzelt(v) for v in x] if isinstance(x, list) else x


def ayar(c): return tek(c, 'SELECT gun,eposta_gun,km,kime,sorumlular,onaycilar,version FROM ' + S + 'filo_ayar')


def surucu(c, ben):
    """Filo ekranını sürücü olarak açabilir mi: çalışan personel ve sürücü yetkisi var, ya da filoda üzerine kayıtlı iş var."""
    r = tek(c, f"""SELECT p.active AND p.account_type='staff' AS uygun, COALESCE(s.status,'pasif') AS durum,
        EXISTS(SELECT 1 FROM {S}filo_zimmet z WHERE z.kisi=p.subject AND z.iade IS NULL) OR EXISTS(SELECT 1 FROM {S}filo_tarih t WHERE t.sorumlu=p.subject)
        OR EXISTS(SELECT 1 FROM {S}filo_gorev d WHERE d.kisi=p.subject AND d.bit IS NULL AND NOT d.iptal) AS bagli
      FROM {S}person p LEFT JOIN {S}vehicle_authority_status s ON s.subject=p.subject WHERE p.subject=%s""", ben)
    return bool(r and r['uygun'] and (r['durum'] != 'pasif' or r['bagli']))


def yakit_araclari(c, kisi):
    """Sürücünün yakıt fişi girebileceği araçlar: üzerine zimmetli olan, şu an ya da bugün görevde kullandığı."""
    return [r['arac'] for r in hepsi(c, f'SELECT arac FROM {S}filo_gorev WHERE kisi=%s AND NOT iptal AND (bit IS NULL OR bit::date=%s) UNION SELECT arac FROM {S}filo_zimmet WHERE kisi=%s AND iade IS NULL', kisi, today(), kisi)]


def bul(gorevler, zimmetler, arac, z):
    """O anda aracı kullanan kişi: önce görev formu, yoksa araç zimmeti. (kişi | None, açıklama)"""
    for d in gorevler:
        if d['arac'] == arac and d['bas'] <= z and (d['bit'] is None or z <= d['bit']): return d['kisi'], 'Görev formu ' + d['no']
    L = [x for x in zimmetler if x['arac'] == arac and x['veris'] <= z.date() and (x['iade'] is None or z.date() <= x['iade'])]
    if len({x['kisi'] for x in L}) > 1: return None, 'O gün araç el değiştirdi, görev formu yok'
    if L: return max(L, key=lambda x: (x['veris'], x['id']))['kisi'], 'Görev formu yok, araç zimmetinde'
    return None, 'O saatte görev formu ve zimmet yok'


def baskasinin(c, ben):
    """Başka kişiye ait zimmet, görev formu ve cezaların (araç, kayıt no) çiftleri. Aracı sonradan alan sürücü bunları ve dosyalarını görmez."""
    G, Z = hepsi(c, f'SELECT * FROM {S}filo_gorev'), hepsi(c, f'SELECT * FROM {S}filo_zimmet'); acik = [d for d in G if not d['iptal']]
    C = {(x['arac'], x['tutanak_no']): x for x in hepsi(c, f'SELECT * FROM {S}filo_ceza ORDER BY NOT iptal,id')}  # yeniden girilen cezada geçerli kayıt esastır
    return {(x['arac'], x['no']) for x in (*G, *Z) if x['kisi'] != ben} | {n for n, x in C.items() if bul(acik, Z, x['arac'], x['zaman'])[0] != ben}


def demirbaslar(c):
    return hepsi(c, f"""SELECT z.id::text AS id,z.subject,z.version,z.data,k.data->>'ad' AS ad FROM {S}hr_record z JOIN {S}hr_record k ON k.kind='zkalem' AND k.id=(z.data->>'k')::uuid
      WHERE z.kind='zdemirbas' AND z.data->>'st' IN ('Depoda','Zimmette') ORDER BY (z.data->>'no')::int""")


def goruntu(c, kim, dosya):
    """kim: hizmet.Kim. dosya: şifreli dosya adını açan nesne (hizmet.Dosyalar)."""
    ben, filo, surucu_ = kim.sub, kim.filo, kim.surucu
    A = hepsi(c, f'SELECT a.*,u.name AS birim_ad FROM {S}filo_arac a LEFT JOIN {S}units u ON u.id=a.birim ORDER BY a.plaka'); Z = hepsi(c, f'SELECT * FROM {S}filo_zimmet ORDER BY id'); D = hepsi(c, f'SELECT * FROM {S}filo_gorev WHERE NOT iptal ORDER BY bas DESC,id DESC')
    SV = hepsi(c, f'SELECT s.*,f.ad AS firma_ad FROM {S}filo_servis s JOIN {S}filo_firma f ON f.id=s.firma ORDER BY s.id'); acik = {z['arac']: z for z in Z if z['iade'] is None}; gorevde = {d['arac'] for d in D if d['bit'] is None}; serviste = {s['arac'] for s in SV if s['durum'] == 'Serviste'}
    benim = {a['id'] for a in A if not surucu_ or (a['id'] in acik and acik[a['id']]['kisi'] == ben)}
    B = [b for b in hepsi(c, f'SELECT * FROM {S}filo_tarih ORDER BY bitis,id') if b['arac'] in benim or b['sorumlu'] == ben]
    H = [h for h in hepsi(c, f'SELECT h.*,s.no AS srv FROM {S}filo_hasar h LEFT JOIN {S}filo_servis s ON s.id=h.servis ORDER BY h.id DESC') if h['arac'] in benim or ben in (h['kullanan'], h['bildiren'])]
    def ic(tablo, ek=''): return [r for r in hepsi(c, f'SELECT * FROM {S}{tablo} {ek}') if r['arac'] in benim]
    CZ = ic('filo_ceza', 'WHERE NOT iptal ORDER BY zaman DESC'); Y = ic('filo_yakit', 'WHERE NOT iptal ORDER BY tarih DESC,id DESC'); GD = ic('filo_gider', 'WHERE NOT iptal ORDER BY tarih DESC,id DESC'); KM = ic('filo_km', 'WHERE NOT iptal ORDER BY id')
    IS = ic('filo_islem', 'WHERE NOT iptal ORDER BY tarih,id'); L = ic('filo_lastik', 'ORDER BY yer_tur DESC,id'); HR = ic('filo_hareket', 'ORDER BY id'); IP = ic('filo_iptal', 'ORDER BY id'); SV = [s for s in SV if s['arac'] in benim]; P = {}
    for r in hepsi(c, f'SELECT p.* FROM {S}filo_parca p ORDER BY p.id'): P.setdefault(r['servis'], []).append(r)
    gizli = baskasinin(c, ben) if surucu_ else (); CZ = [x for x in CZ if (x['arac'], x['tutanak_no']) not in gizli]
    if surucu_: IP = [x for x in IP if x['tablo'] not in ('gorev', 'ceza') or x['kim'] == ben]  # özetinde başka kişinin adı ya da cezası yazar
    ceza = {x['id']: bul(D, Z, x['arac'], x['zaman']) for x in CZ}; hasar_bag = {h['no'] for h in H}
    F = [f for f in hepsi(c, f'SELECT id,arac,bag,tur,bicim,boyut,ad_anahtar_no,ad,ekleyen,at FROM {S}filo_dosya ORDER BY at,id') if (f['arac'] in benim and (f['arac'], f['bag']) not in gizli) or f['bag'] in hasar_bag or f['ekleyen'] == ben]
    if surucu_: D = [d for d in D if d['kisi'] == ben]; Z = [z for z in Z if z['kisi'] == ben]
    ZD = demirbaslar(c) if filo or not surucu_ else [z for z in demirbaslar(c) if z['data'].get('arac') in benim]; ay = ayar(c)
    kisi = {ben, *ay['sorumlular'], *ay['onaycilar'], *(x for x, _ in ceza.values()), *(h['kullanan'] for h in H), *(b['sorumlu'] for b in B), *(d['kisi'] for d in D), *(z['kisi'] for z in Z), *(z['kisi'] for z in acik.values() if z['arac'] in benim),
            *(r['kim'] for r in (*KM, *IP, *IS)), *(s[k] for s in SV for k in ('acan', 'onaylayan')), *(z['subject'] for z in ZD)} - {None}
    if filo: L_ = hepsi(c, f"""SELECT p.subject,{ADLI} AS ad,COALESCE(u.name,'') AS birim,p.active AND p.account_type='staff' AS secilir,COALESCE(s.status,'pasif') AS yetki,COALESCE(d.work_email,'')<>'' AS eposta
        FROM {S}person p LEFT JOIN {S}units u ON u.id=p.unit_id LEFT JOIN {S}vehicle_authority_status s ON s.subject=p.subject LEFT JOIN {S}person_detail d ON d.subject=p.subject WHERE (p.active AND p.account_type='staff') OR p.subject=ANY(%s) ORDER BY p.last_name,p.first_name,p.subject""", list(kisi))
    else: L_ = hepsi(c, f"SELECT p.subject,{ADLI} AS ad,COALESCE(u.name,'') AS birim,false AS secilir,'' AS yetki,false AS eposta FROM {S}person p LEFT JOIN {S}units u ON u.id=p.unit_id WHERE p.subject=ANY(%s)", list(kisi))
    ad = {r['subject']: r['ad'] or 'Adı girilmemiş' for r in L_}
    birim = {r['subject']: r['birim'] for r in L_}
    def k(s, yok=''): return ad.get(s, 'Portal yöneticisi') if s else yok
    def arac(a):
        out = dict(id=a['id'], plaka=a['plaka'], ad=a['ad'], km=a['km'], aktif=int(a['aktif']), musait=a['aktif'] and a['id'] not in gorevde and a['id'] not in serviste)
        if a['id'] in benim: out.update(tip=a['tip'], yil=a['yil'], yakit=a['yakit'], birim=a['birim_ad'] or '', birimId=str(a['birim'] or ''), sasi=a['sasi'], motor=a['motor'], tescil=g(a['tescil']), sahip=a['sahip'], sahipAd=a['sahip_ad'], dn=a['demirbas_no'], not_=a['aciklama'], s=a['version'])
        return out
    def servis(s):
        return dict(id=s['id'], no=s['no'], v=s['arac'], durum=s['durum'], acan=k(s['acan']), acanS=s['acan'], tarih=g(s['tarih']), neden=s['neden'], sikayet=s['sikayet'], firma=s['firma_ad'], onay=g(s['onay']), onaylayan=k(s['onaylayan']), giris=g(s['giris']), gkm=s['gkm'], yakit=s['yakit'], ekip=s['ekipman'], anahtar=s['anahtar'], hasar=s['hasar'], sinir=s['sinir'],
                    cikis=g(s['cikis']), ckm=s['ckm'], islem=s['islem'], parca=[dict(id=p['id'], ad=p['ad'], adet=say(p['adet']), tur=p['tur'], tutar=say(p['tutar'])) for p in P.get(s['id'], ())], iscilik=say(s['iscilik']), diger=say(s['diger']), kdv=say(s['kdv']), toplam=say(s['toplam']), fatura=s['fatura'], ftar=g(s['fatura_tarihi']),
                    odeme=s['odeme'] or '', uneden=s['ucretsiz_neden'], kontrol=s['kontrol'], snt=g(s['sonraki_tarih']), snk=s['sonraki_km'] or '', kalan=s['kalan'], iptal=s['iptal_neden'], s=s['version'])
    tn = {l: [] for l in K.LISTE}
    for t in hepsi(c, f'SELECT * FROM {S}filo_tanim ORDER BY id'): tn[t['liste']].append(dict(id=t['id'], ad=t['ad'], on=int(t['aktif']), oto=int(t['oto']), s=t['version']))
    gorulen_arac = benim | {b['arac'] for b in B} | {h['arac'] for h in H} | {d['arac'] for d in D} | {z['arac'] for z in Z}; benim_oz = {r['subject']: r for r in L_}.get(ben, {})
    return ad_duzelt(dict(
        rol='filo' if filo else 'surucu' if surucu_ else 'onay', onayci=kim.onayci, surer=surucu_ or filo or surucu(c, ben), neden=kim.neden, bugun=today().isoformat(), ben=dict(id=ben, ad=ad.get(ben, 'Portal yöneticisi'), birim=benim_oz.get('birim', '')), dosyaKapali=dosya.kapali(),
        p=[dict(id=r['subject'], ad=ad[r['subject']], birim=r['birim'], y=r['yetki'], ep=r['eposta']) for r in L_ if r['secilir']], birimler=[dict(id=str(u['id']), ad=u['name']) for u in hepsi(c, f'SELECT id,name FROM {S}units WHERE active ORDER BY name')] if filo else [],
        v=[arac(a) for a in A if a['id'] in gorulen_arac or a['aktif']],
        b=[dict(id=b['id'], v=b['arac'], tur=b['tur'], bitis=g(b['bitis']), km=b['km'], pol=b['police'], sir=b['sirket'], s=b['version'], sor=dict(k=k(b['sorumlu']), ks=b['sorumlu'], not_=b['sorumlu_not'], yap=g(b['yapildi'])) if b['sorumlu'] else None) for b in B],
        tf=[dict(id=t['id'], ad=t['ad'] + ' ' + t['soyad'], birim=t['birim'], lok=t['lokasyon'], cihaz=t['cihaz'], durum=t['durum'], k=t['kisi_ad'] or '', tarih=t['at'].astimezone(K.TZ).date().isoformat(), son=t['son'].astimezone(K.TZ).date().isoformat() if t['son'] else '', s=t['version'])
            for t in hepsi(c, f"SELECT t.*,{ADLI} AS kisi_ad FROM {S}filo_telefon t LEFT JOIN {S}person p ON p.subject=t.kisi WHERE t.durum<>'Kapalı' ORDER BY t.durum DESC,t.id DESC")] if filo else [],
        f=[dict(id=f['id'], ad=f['ad'], tel=f['tel'], is_=f['yaptigi']) for f in hepsi(c, f'SELECT * FROM {S}filo_firma ORDER BY lower(ad)')], s=[servis(s) for s in SV], tn=tn,
        m=[dict(id=m['id'], ad=m['ad'], adet=m['adet'], zor=int(m['zorunlu']), on=int(m['aktif']), s=m['version']) for m in hepsi(c, f'SELECT * FROM {S}filo_malzeme ORDER BY id')],
        t=[dict(id=z['id'], no=z['no'], v=z['arac'], k=k(z['kisi']), ks=z['kisi'], al=g(z['veris']), akm=z['vkm'], iade=g(z['iade']), ikm=z['ikm'], tut=z['tutanak'], mal=z['malzeme'], eksik=z['eksik'], s=z['version']) for z in Z],
        c=[dict(id=x['id'], v=x['arac'], tarih=zt(x['zaman'])[0], saat=zt(x['zaman'])[1], yer=x['yer'], ihlal=x['ihlal'], tutar=say(x['tutar']), no=x['tutanak_no'], odeme=x['odeme'], k=k(ceza[x['id']][0], 'Bulunamadı'), ks=ceza[x['id']][0] or '', kn=ceza[x['id']][1]) for x in CZ],
        ha=[dict(id=h['id'], no=h['no'], v=h['arac'], tarih=zt(h['zaman'])[0], saat=zt(h['zaman'])[1], yer=h['yer'], k=k(h['kullanan']), ks=h['kullanan'] or '', tur=h['tur'], ac=h['aciklama'], karsi=h['karsi'], tutanak=h['tutanak'], sigorta=h['sigorta'], dosya=h['dosya'], durum=h['durum'], srv=h['srv'] or '', sonuc=h['sonuc'], s=h['version']) for h in H],
        dosya=[dict(id=str(f['id']), v=f['arac'], bag=f['bag'] or 'v', tur=f['tur'], ad=dosya.ad(f), resim=f['bicim'] != 'application/pdf', tarih=f['at'].astimezone(K.TZ).date().isoformat()) for f in F],
        ht=dict(gun=ay['gun'], mail=ay['eposta_gun'], km=ay['km'], kisi=ay['kime'], sorumlular=[dict(id=s, ad=k(s)) for s in ay['sorumlular']], onaycilar=[dict(id=s, ad=k(s)) for s in ay['onaycilar']], s=ay['version'], eposta=kim.eposta_acik),
        k=[dict(id=x['id'], v=x['arac'], tarih=g(x['tarih']), km=x['km'], kay=K.KMKAYNAK[x['kaynak']], elle=x['kaynak'] == 'elle') for x in KM], l=[dict(id=l['id'], v=l['arac'], ad=l['ad'], tak=l['yer_tur'], yer=l['yer'], tarih=g(l['tarih']), marka=l['marka'], t=l['lastikler'], s=l['version']) for l in L],
        lh=[dict(v=h['arac'], tarih=g(h['tarih']), ac=h['aciklama']) for h in HR if h['tur'] == 'lastik'], h=[dict(no=str(h['demirbas']), v=h['arac'], tarih=g(h['tarih']), ac=h['aciklama']) for h in HR if h['tur'] == 'demirbas'],
        g=[dict(id=x['id'], v=x['arac'], tur=x['tur'], tarih=g(x['tarih']), tutar=say(x['tutar']), not_=x['aciklama']) for x in GD], y=[dict(id=y['id'], v=y['arac'], tarih=g(y['tarih']), km=y['km'], lt=say(y['litre']), cins=y['cins'], tutar=say(y['tutar']), dolu=int(y['dolu']), ist=y['istasyon']) for y in Y],
        z=[dict(id=z['id'], no='ZMT-%d' % z['data']['no'], ad=z['ad'], seri=z['data']['seri'], v=z['data'].get('arac') or 0, k=k(z['subject']), ks=z['subject'] or '', tarih=z['data']['d'], dur=z['data'].get('aracDurum') or 'Sağlam', s=z['version']) for z in ZD],
        d=[dict(id=d['id'], no=d['no'], v=d['arac'], k=k(d['kisi']), ks=d['kisi'], birim=birim.get(d['kisi'], ''), bt=zt(d['bas'])[0], bs=zt(d['bas'])[1], bkm=d['bkm'], et=zt(d['bit'])[0], es=zt(d['bit'])[1], ekm=d['ekm'], amac=d['amac'], not_=d['sorun']) for d in D],
        ip=[dict(v=x['arac'], tur=dict(yakit='Yakıt', gider='Gider', ceza='Trafik cezası', gorev='Araç görev formu', km='Kilometre', servis='Servis faturası düzeltildi', islem='Yapılan işlem')[x['tablo']], tarih=g(x['tarih']), ac=x['ozet'], tutar=say(x['tutar']), neden=x['neden'], kim=k(x['kim']), it=x['at'].astimezone(K.TZ).date().isoformat()) for x in IP],
        **{'is': [dict(id=x['id'], no=x['no'], v=x['arac'], tarih=g(x['tarih']), b=x['baslik'], ac=x['aciklama'], k=k(x['kim'])) for x in IS]},
        gor=[r['anahtar'] for r in hepsi(c, f'SELECT anahtar FROM {S}filo_zil WHERE kisi=%s', ben)]))
