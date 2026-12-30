"""Görevler veri erişimi: modülün bütün SQL'i buradadır. Personel, birim ve unvan AIDEXA kaydından okunur, kopyalanmaz (A-267)."""
import hashlib
import json
from uuid import uuid4

from psycopg import Error as VeriHatasi  # noqa: F401 (toplu işlem)
from psycopg.types.json import Jsonb

SUTUN = {'baslik': 'title', 'aciklama': 'description', 'birim': 'birim', 'modul': 'modul', 'ekip': 'ekip', 'oncelik': 'priority', 'baslangic': 'baslangic', 'son': 'due',
         'saat': 'saat', 'bitis': 'bitis_saati', 'etiketler': 'etiketler', 'kaynak': 'kaynak', 'kayit': 'bagli_kayit', 'once': 'once_bitmeli', 'gorunurluk': 'gorunurluk', 'panoda': 'panoda', 'notlar': 'not_bicim', 'yineleme': 'yineleme', 'renk': 'takvim_rengi', 'hedef': 'hedef'}
YAZILAN = frozenset(SUTUN.values()) | {'assignee', 'atayan', 'status', 'note', 'acil_is', 'arsiv', 'kabul', 'amir_onay', 'disaridan', 'donus', 'donus_kim', 'donus_gerekce', 'yineleme_gun', 'tekrar_kaynagi', 'otomasyon', 'otomasyon_kaynagi'}
PERSONEL = "p.active AND p.account_type='staff'"
# Kişinin görevdeki yeri. GORUR tek görünürlük kuralıdır; liste ve tek kayıt aynı ifadeyi kullanır.
AMIRIM = ("EXISTS(SELECT 1 FROM aidexa_people.gorev_ekip_uye a JOIN aidexa_people.gorev_ekip e ON e.id=a.ekip AND e.aktif JOIN aidexa_people.gorev_ekip_uye u ON u.ekip=a.ekip AND u.kisi=t.assignee "
          "WHERE a.kisi=%(ben)s AND a.rol='sahip' AND t.assignee<>%(ben)s)")
# GRV-K23: Kritik görevin amir onayı ekip amirinindir; sorumlunun hiç ekip amiri yoksa birim yöneticisinindir. Birim yöneticisi yalnız bu onayı verir, başka yetki kazanmaz.
# Veri.kritik_onaylayan ile aynı kuraldır.
# Bitmiş ve çöpteki görevde bekleyen onay yoktur.
ONAYIM = ("(t.amir_onay='bekliyor' AND t.status NOT IN ('done','cancelled') AND (" + AMIRIM + " OR (t.assignee<>%(ben)s AND EXISTS(SELECT 1 FROM aidexa_people.person sp JOIN aidexa_people.units su ON su.id=sp.unit_id AND su.active WHERE sp.subject=t.assignee AND su.manager_subject=%(ben)s) "
          "AND NOT EXISTS(SELECT 1 FROM aidexa_people.gorev_ekip_uye u JOIN aidexa_people.gorev_ekip e ON e.id=u.ekip AND e.aktif JOIN aidexa_people.gorev_ekip_uye a ON a.ekip=u.ekip AND a.rol='sahip' "
          "JOIN aidexa_people.person p ON p.subject=a.kisi AND " + PERSONEL + " WHERE u.kisi=t.assignee AND a.kisi<>t.assignee))))")
ILGILI = ("(%(ben)s IN (t.assignee,t.creator,t.atayan) OR EXISTS(SELECT 1 FROM aidexa_people.gorev_izleyen i WHERE i.gorev=t.id AND i.kisi=%(ben)s) OR EXISTS(SELECT 1 FROM aidexa_people.gorev_asama s WHERE s.gorev=t.id AND s.sorumlu=%(ben)s) "
          "OR " + ONAYIM + ")")  # özel görevi görenler
GORUR = ("(" + ILGILI + " OR (t.gorunurluk='calisma' AND (%(kurum)s OR t.birim=%(birim)s OR r.rol IS NOT NULL OR " + AMIRIM + ")))")
OKU = ("SELECT t.*,r.rol,COALESCE(r.duzenle,false) AS duzenle," + AMIRIM + " AS amirim," + ONAYIM + " AS onayim,EXISTS(SELECT 1 FROM aidexa_people.onboarding_task o WHERE o.task_id=t.id) AS bagli,EXISTS(SELECT 1 FROM aidexa_people.gorev_plani_silinen s WHERE s.gorev=t.id) AS plani_silindi,"
       "(SELECT h.ad FROM aidexa_people.gorev_hedef h WHERE h.id=t.hedef AND h.aktif) AS hedef_ad,k.sabit,k.bugun AS bugun_gunu,k.plan,k.grup,k.hatirlatici FROM aidexa_people.staff_task t LEFT JOIN aidexa_people.gorev_ekip re ON re.id=t.ekip AND re.aktif "
       "LEFT JOIN aidexa_people.gorev_ekip_uye r ON r.ekip=re.id AND r.kisi=%(ben)s LEFT JOIN aidexa_people.gorev_kisisel k ON k.gorev=t.id AND k.kisi=%(ben)s WHERE ")
EKIBI = "LEFT JOIN aidexa_people.gorev_ekip re ON re.id=t.ekip AND re.aktif LEFT JOIN aidexa_people.gorev_ekip_uye r ON r.ekip=re.id AND r.kisi=%(ben)s "
# Hedefi sahibi, ekleyen, sahibiyle aynı açık ekipte olan ve hedefe bağlı bir görevi gören kişi görür.
HEDEF_YAKIN = ("(%(ben)s IN (h.sahip,h.ekleyen) OR EXISTS(SELECT 1 FROM aidexa_people.gorev_ekip_uye a JOIN aidexa_people.gorev_ekip e ON e.id=a.ekip AND e.aktif JOIN aidexa_people.gorev_ekip_uye u ON u.ekip=a.ekip AND u.kisi=h.sahip WHERE a.kisi=%(ben)s) "
               "OR EXISTS(SELECT 1 FROM aidexa_people.staff_task t " + EKIBI + "WHERE t.hedef=h.id AND t.status<>'cancelled' AND " + GORUR + "))")
HEDEF_GORUR = 'h.aktif AND ' + HEDEF_YAKIN
GORUNUM = {'acik': "t.status IN ('new','doing','blocked','review') AND NOT t.arsiv", 'biten': "t.status='done' AND NOT t.arsiv", 'arsiv': "t.arsiv AND t.status<>'cancelled'", 'cop': "t.status='cancelled'"}

# Her migration'dan (080–088) bir sütun: biri yoksa modül bu veritabanında çalışamaz.
GEREKEN = (('gorev_gecmis', 'aciklama'), ('staff_task', 'panoda'), ('gorev_tercih', 'veri'), ('staff_task', 'takvim_rengi'), ('gorev_davet', 'yanit'), ('gorev_odak', 'dk'), ('staff_task', 'otomasyon_kaynagi'), ('gorev_onceki_veren', 'sorumlu'), ('gorev_bildirim', 'etkinlik_ad'), ('gorev_plani_silinen', 'gorev'))


# Tarihe ve duruma bağlı bildirim yalnız geçerliyken görünür: görev bitince, tarihi değişince ya da başkasına geçince listeden düşer.
# Davet bildirimi etkinlik sürdükçe ve kişi davetliyken görünür; iptal ve listeden çıkarılma haberi kalır.
BILDIRIM = ("FROM aidexa_people.gorev_bildirim b LEFT JOIN aidexa_people.staff_task t ON t.id=b.gorev LEFT JOIN aidexa_people.calendar_entry e ON e.id=b.etkinlik WHERE b.kime=%(ben)s AND NOT b.tur=ANY(%(kapali)s) AND CASE "
            "WHEN b.tur='davet' THEN b.olay IN ('davet_iptal','davet_cikarildi') OR (e.active AND EXISTS(SELECT 1 FROM aidexa_people.gorev_davet d WHERE d.etkinlik=e.id AND d.kisi=b.kime AND d.cikarildi_at IS NULL)) "
            "WHEN b.tur IN ('yaklasan','gecikme','takili') THEN "
            "%(ben)s IN (t.assignee,t.atayan) AND " + GORUNUM['acik'] + " AND CASE b.tur WHEN 'takili' THEN t.status='blocked' WHEN 'yaklasan' THEN b.gun=t.due AND t.due=%(bugun)s::date+1 ELSE b.gun=t.due AND t.due<%(bugun)s END ELSE true END")
# Davetli etkinlik: bir kişinin düzenlediği ve seçtiği kişilere açtığı takvim kaydı. Birim ve kurum etkinlikleri (sonradan kişilere açılmış olsa da) buraya girmez;
# kaynağından ayrılır. calendar_service.DAVETLI ile aynı olmalıdır.
DAVETLI = 'Görevler etkinliği'
ETKINLIK = ("FROM aidexa_people.calendar_entry e LEFT JOIN aidexa_people.gorev_davet d ON d.etkinlik=e.id AND d.kisi=%(ben)s AND d.cikarildi_at IS NULL WHERE e.active AND e.kind='event' AND e.source='" + DAVETLI + "' AND e.created_by IS NOT NULL AND cardinality(e.audience_subjects)>0 "
            "AND (e.created_by=%(ben)s OR d.kisi IS NOT NULL)")


def _yaz(alanlar): return {k: Jsonb(v) if k == 'not_bicim' and v is not None else v for k, v in alanlar.items()}
def anahtar(sub): return hashlib.sha256(('task:' + sub).encode()).hexdigest()


class Veri:
    """Tek işlem (transaction) içindeki veri erişimi."""
    def __init__(self, c): self.c = c
    def _hepsi(self, q, p=()): return self.c.execute(q, p).fetchall()
    def _bir(self, q, p=()): return self.c.execute(q, p).fetchone()

    def hazir(self):
        """Modülün tabloları kurulu mu (080–088 uygulanmış mı)."""
        return self._bir("SELECT count(*) AS n FROM pg_catalog.pg_attribute a JOIN pg_catalog.pg_class s ON s.oid=a.attrelid JOIN pg_catalog.pg_namespace n ON n.oid=s.relnamespace JOIN unnest(%s::text[],%s::text[]) g(tablo,sutun) ON g.tablo=s.relname AND g.sutun=a.attname "
                         "WHERE n.nspname='aidexa_people' AND NOT a.attisdropped", tuple(map(list, zip(*GEREKEN))))['n'] == len(GEREKEN)

    # AIDEXA'nın gerçek kayıtları
    def personel(self):
        return self._hepsi(f"SELECT p.subject,p.first_name||' '||p.last_name AS ad,p.title AS unvan,p.unit_id,u.name AS birim FROM aidexa_people.person p LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE {PERSONEL} ORDER BY p.first_name,p.last_name,p.subject")
    def izinliler(self, bugun):
        """A-284: bugün izinli olan -> vekili (yoksa None). İznin türü, nedeni ve tarihleri bilerek okunmaz. İzinde vekil seçilmemişse yürürlükteki vekâlet geçerlidir."""
        return {r['subject']: r['vekil'] for r in self._hepsi("""SELECT r.subject,max(COALESCE(r.deputy,d.deputy)) AS vekil FROM aidexa_people.leave_request r
          LEFT JOIN aidexa_people.staff_delegation d ON d.principal=r.subject AND d.status='active' AND %(b)s BETWEEN d.starts AND d.ends
          WHERE r.status IN ('approved','completed') AND %(b)s BETWEEN r.starts AND r.ends GROUP BY r.subject""", {'b': bugun})}
    def kisi(self, sub): return self._bir(f"SELECT p.subject,p.unit_id FROM aidexa_people.person p WHERE p.subject=%s AND {PERSONEL}", (sub,))
    def kisi_kilitle(self, sub): return self._bir('SELECT active,account_type FROM aidexa_people.person WHERE subject=%s FOR NO KEY UPDATE', (sub,))
    def kisi_birimleri(self, kisiler): return {r['subject']: r['unit_id'] for r in self._hepsi('SELECT subject,unit_id FROM aidexa_people.person WHERE subject=ANY(%s)', (list(kisiler),))}  # ayrılanlar da
    def cozumle(self, anahtarlar):
        """Özet anahtar -> kişi; kurumdan ayrılan ya da bilinmeyen anahtar dönmez."""
        if not anahtarlar: return {}
        return {k: r['subject'] for r in self._hepsi(f'SELECT p.subject FROM aidexa_people.person p WHERE {PERSONEL}') if (k := anahtar(r['subject'])) in anahtarlar}
    def adlar(self, kisiler):
        return {r['subject']: r['ad'] for r in self._hepsi("SELECT subject,first_name||' '||last_name AS ad FROM aidexa_people.person WHERE subject=ANY(%s)", (list(kisiler),))}
    def birimler(self): return self._hepsi('SELECT u.id,u.name AS ad,u.parent_id AS ust,y.name AS tur FROM aidexa_people.units u LEFT JOIN aidexa_people.unit_types y ON y.id=u.unit_type_id WHERE u.active ORDER BY u.sort_order NULLS LAST,u.name')
    def birim_var(self, i): return bool(self._bir('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active', (i,)))
    def birim_adlari(self, idler): return {str(r['id']): r['name'] for r in self._hepsi('SELECT id,name FROM aidexa_people.units WHERE id=ANY(%s::uuid[])', (list(idler),))}

    # Ayarlar ve ekipler
    def ayar(self, kilit=False): return self._bir('SELECT * FROM aidexa_people.gorev_ayar' + (' FOR UPDATE' if kilit else ''))
    def ayar_yaz(self, v):
        self.c.execute('UPDATE aidexa_people.gorev_ayar SET ' + ','.join(k + '=%s' for k in v) + ',version=version+1,updated_at=clock_timestamp()', tuple(v.values()))
    def ekipler(self): return self._hepsi('SELECT id,ad,birim,aktif,version FROM aidexa_people.gorev_ekip ORDER BY ad,id')
    def ekip(self, i, kilit=False): return self._bir('SELECT id,ad,birim,aktif,version FROM aidexa_people.gorev_ekip WHERE id=%s' + (' FOR UPDATE' if kilit else ''), (i,))
    def ekip_uyeleri(self, idler): return self._hepsi(f'SELECT u.ekip,u.kisi,u.rol,u.duzenle FROM aidexa_people.gorev_ekip_uye u JOIN aidexa_people.person p ON p.subject=u.kisi AND {PERSONEL} WHERE u.ekip=ANY(%s) ORDER BY u.ekip,u.kisi', (list(idler),))
    def ekip_rolleri(self, i):
        """{kişi: rol}; ekip yoksa ya da kapalıysa None."""
        e = self.ekip(i); return {r['kisi']: r['rol'] for r in self.ekip_uyeleri([i])} if e and e['aktif'] else None
    def ekip_yaz(self, i, ad, birim, aktif, uyeler):
        self.c.execute('INSERT INTO aidexa_people.gorev_ekip(id,ad,birim,aktif) VALUES(%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET ad=EXCLUDED.ad,birim=EXCLUDED.birim,aktif=EXCLUDED.aktif,version=gorev_ekip.version+1,updated_at=clock_timestamp()', (i, ad, birim, aktif))
        self.c.execute('DELETE FROM aidexa_people.gorev_ekip_uye WHERE ekip=%s', (i,))
        for k, (rol, duzenle) in uyeler.items(): self.c.execute('INSERT INTO aidexa_people.gorev_ekip_uye(ekip,kisi,rol,duzenle) VALUES(%s,%s,%s,%s)', (i, k, rol, duzenle))
    def ekip_arkadaslari(self, sub):
        """Kişiyle aynı açık ekipte olanlar."""
        return {r['kisi'] for r in self._hepsi('SELECT DISTINCT u.kisi FROM aidexa_people.gorev_ekip_uye a JOIN aidexa_people.gorev_ekip e ON e.id=a.ekip AND e.aktif JOIN aidexa_people.gorev_ekip_uye u ON u.ekip=a.ekip WHERE a.kisi=%s', (sub,))}
    def amirleri(self, sub):
        """Kişinin bulunduğu açık ekiplerin sahipleri; kişinin kendisi hariç."""
        return [r['kisi'] for r in self._hepsi(f"SELECT DISTINCT a.kisi FROM aidexa_people.gorev_ekip_uye u JOIN aidexa_people.gorev_ekip e ON e.id=u.ekip AND e.aktif JOIN aidexa_people.gorev_ekip_uye a ON a.ekip=u.ekip AND a.rol='sahip' JOIN aidexa_people.person p ON p.subject=a.kisi AND {PERSONEL} WHERE u.kisi=%s AND a.kisi<>%s ORDER BY 1", (sub, sub))]
    def kritik_onaylayan(self, sub):
        """Kişiye başka birimden gelen Kritik görevi onaylayacaklar: ekip amirleri, yoksa birim yöneticisi (GRV-K23). Yöneticisi de yoksa ya da kişinin kendisiyse boş döner."""
        return self.amirleri(sub) or [r['subject'] for r in self._hepsi(f"SELECT p.subject FROM aidexa_people.person s JOIN aidexa_people.units u ON u.id=s.unit_id AND u.active JOIN aidexa_people.person p ON p.subject=u.manager_subject AND {PERSONEL} WHERE s.subject=%s AND p.subject<>%s", (sub, sub))]
    def bekleyen_onaylar(self, kisiler): return self._hepsi("SELECT id,assignee FROM aidexa_people.staff_task WHERE amir_onay='bekliyor' AND status NOT IN ('done','cancelled') AND assignee=ANY(%s)", (list(kisiler),))
    def renk_yaz(self, moduller, yuzde): self.c.execute('UPDATE aidexa_people.gorev_ayar SET modul_renk=%s,yuzde_renk=%s,version=version+1,updated_at=clock_timestamp()', (Jsonb(moduller), yuzde))
    def sablonlar(self): return self._hepsi('SELECT id,ad,adimlar,version FROM aidexa_people.gorev_sablon WHERE aktif ORDER BY ad,id')
    def sablon(self, i): return self._bir('SELECT id,ad,adimlar,aktif,version FROM aidexa_people.gorev_sablon WHERE id=%s FOR UPDATE', (i,))
    def sablon_yaz(self, i, ad, adimlar): self.c.execute('INSERT INTO aidexa_people.gorev_sablon(id,ad,adimlar) VALUES(%s,%s,%s) ON CONFLICT(id) DO UPDATE SET ad=EXCLUDED.ad,adimlar=EXCLUDED.adimlar,version=gorev_sablon.version+1,updated_at=clock_timestamp()', (i, ad, Jsonb(adimlar)))
    def sablon_kapat(self, i): self.c.execute('UPDATE aidexa_people.gorev_sablon SET aktif=false,version=version+1,updated_at=clock_timestamp() WHERE id=%s', (i,))
    def otomasyonlar(self): return self._hepsi('SELECT id,tur,ad,tetik,durum,kosul,deger,dogru,yanlis,aktif,kuran,version FROM aidexa_people.gorev_otomasyon WHERE silindi_at IS NULL ORDER BY created_at,id')
    def otomasyon(self, i): return self._bir('SELECT * FROM aidexa_people.gorev_otomasyon WHERE id=%s AND silindi_at IS NULL FOR UPDATE', (i,))
    def otomasyon_ekle(self, i, kuran, x):
        s = {'id': i, 'kuran': kuran, **x}; return bool(self._bir(f"INSERT INTO aidexa_people.gorev_otomasyon({','.join(s)}) VALUES({','.join(['%s'] * len(s))}) ON CONFLICT DO NOTHING RETURNING 1 AS x", tuple(s.values())))
    def otomasyon_ac(self, i, aktif): self.c.execute('UPDATE aidexa_people.gorev_otomasyon SET aktif=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s', (aktif, i))
    def otomasyon_kapat(self, i): self.c.execute('UPDATE aidexa_people.gorev_otomasyon SET aktif=false,silindi_at=clock_timestamp(),version=version+1,updated_at=clock_timestamp() WHERE id=%s', (i,))
    def calisacaklar(self, tetik, durum, sinir):
        """Açık kurallar; kuranı ayrılmış olan çalışmaz. Önce tek satırlık kurallar, sonra akışlar."""
        return self._hepsi(f"SELECT o.*,p.unit_id AS kuran_birim FROM aidexa_people.gorev_otomasyon o JOIN aidexa_people.person p ON p.subject=o.kuran AND {PERSONEL} WHERE o.aktif AND o.silindi_at IS NULL AND o.tetik=%s AND o.durum IS NOT DISTINCT FROM %s ORDER BY o.tur DESC,o.created_at,o.id LIMIT %s", (tetik, durum, sinir))
    def takibi_var(self, kural, gorev): return bool(self._bir('SELECT 1 AS x FROM aidexa_people.staff_task WHERE otomasyon=%s AND otomasyon_kaynagi=%s', (kural, gorev)))
    def bugun_mu(self, gorev, kisi, bugun): return bool(self._bir('SELECT 1 AS x FROM aidexa_people.gorev_kisisel WHERE gorev=%s AND kisi=%s AND bugun=%s', (gorev, kisi, bugun)))
    def tanim_gecmisi(self, konu, kayit, kim, once, sonra):
        j = lambda v: None if v is None else json.dumps(v, ensure_ascii=False, default=str)
        self.c.execute('INSERT INTO aidexa_people.gorev_tanim_gecmis(konu,kayit,kim,once,sonra) VALUES(%s,%s,%s,%s,%s)', (konu, kayit, kim, j(once), j(sonra)))

    # Görevler
    def _p(self, ben, birim, ayar, **k): return dict(k, ben=ben, birim=birim, kurum=ayar['gorunurluk_kapsam'] == 'kurum')
    def gorevler(self, ben, birim, ayar, gorunum, sinir):
        return self._hepsi(OKU + GORUR + ' AND ' + GORUNUM[gorunum] + (' ORDER BY COALESCE(k.sabit,false) DESC,t.due NULLS LAST,t.created_at,t.id' if gorunum == 'acik' else ' ORDER BY t.updated_at DESC,t.id') + ' LIMIT %(sinir)s', self._p(ben, birim, ayar, sinir=sinir))
    def ozet(self, ben, birim, ayar, bugun):
        """Birim ve modüle göre sayılar; yalnız kişinin görebildiği, arşivde ve çöpte olmayan görevler."""
        acik = GORUNUM['acik']
        return self._hepsi(f"SELECT t.birim,t.modul,count(*) FILTER(WHERE {acik}) AS acik,count(*) FILTER(WHERE {acik} AND (t.acil_is OR t.priority IN ('high','urgent','critical'))) AS acil,count(*) FILTER(WHERE {acik} AND t.due<%(bugun)s) AS gecikmis,count(*) FILTER(WHERE t.status='done') AS tamam "
                           "FROM aidexa_people.staff_task t " + EKIBI + "WHERE NOT t.arsiv AND t.status<>'cancelled' AND " + GORUR + ' GROUP BY t.birim,t.modul', self._p(ben, birim, ayar, bugun=bugun))
    def ekip_sayilari(self, ben, birim, ayar, bugun, kisiler, bas, son):
        """{kişi: durum sayıları ve bas–son dönemindeki iş yükü}; yalnız isteyenin görebildiği, arşivde ve çöpte olmayan görevler."""
        acik = GORUNUM['acik']; gun = "(t.tamamlandi_at AT TIME ZONE 'Europe/Istanbul')::date"; bitti = f"(t.status='done' AND {gun} BETWEEN %(bas)s AND %(son)s)"; gec = f"({acik} AND t.due<%(bugun)s)"; donem = f"(t.due BETWEEN %(bas)s AND %(son)s OR {bitti} OR {gec})"
        say = lambda ad, k: f"count(*) FILTER(WHERE {k}) AS {ad}"
        return {r['kisi']: r for r in self._hepsi('SELECT t.assignee AS kisi,' + ','.join((say('acik', acik), say('baslamadi', "t.status='new'"), say('suruyor', "t.status='doing'"), say('tamam', "t.status='done'"), say('gecikmis', gec), say('atanan', donem), say('biten', bitti), say('donem_acik', f'{donem} AND {acik}'), say('zamaninda', f"{bitti} AND (t.due IS NULL OR {gun}<=t.due)")))
                                                  + ' FROM aidexa_people.staff_task t ' + EKIBI + "WHERE NOT t.arsiv AND t.status<>'cancelled' AND t.assignee=ANY(%(kisiler)s) AND " + GORUR + ' GROUP BY t.assignee', self._p(ben, birim, ayar, bugun=bugun, kisiler=list(kisiler), bas=bas, son=son))}
    def rapor(self, ben, birim, ayar, sinir, kutu=None, kisi=None):
        """Raporun görevleri ve geçmişi: yalnız isteyenin görebildiği, çöpte olmayan görevler. Dönüş: (görevler, geçmiş satırları)."""
        l = self._hepsi('SELECT t.id,t.title,t.birim,t.modul,t.assignee,t.atayan,t.status,t.priority,t.due,t.arsiv,t.kaynak,t.kabul,t.amir_onay,t.created_at FROM aidexa_people.staff_task t ' + EKIBI + "WHERE t.status<>'cancelled' AND " + GORUR
                        + (' AND t.birim IS NOT DISTINCT FROM %(kb)s::uuid AND t.modul=%(km)s' if kutu else '') + (' AND t.assignee=%(kisi)s' if kisi else '') + ' ORDER BY t.created_at DESC,t.id LIMIT %(sinir)s', self._p(ben, birim, ayar, sinir=sinir, kisi=kisi, **(dict(zip(('kb', 'km'), kutu)) if kutu else {})))
        return l, self._hepsi("SELECT gorev,olay,degisen-ARRAY['description','note','title','not_bicim','etiketler'] AS degisen,at FROM aidexa_people.gorev_gecmis WHERE gorev=ANY(%s) AND (olay='olusturuldu' OR degisen ?| ARRAY['status','kabul','amir_onay','assignee']) ORDER BY id", ([g['id'] for g in l],))
    def rapor_kutulari(self, ben, birim, ayar): return self._hepsi('SELECT DISTINCT t.birim,t.modul FROM aidexa_people.staff_task t ' + EKIBI + "WHERE t.status<>'cancelled' AND " + GORUR, self._p(ben, birim, ayar))
    def ekibim(self, sub):
        """Kişinin sahibi olduğu açık ekiplerin üyeleri."""
        return {r['kisi'] for r in self._hepsi(f"SELECT DISTINCT u.kisi FROM aidexa_people.gorev_ekip_uye a JOIN aidexa_people.gorev_ekip e ON e.id=a.ekip AND e.aktif JOIN aidexa_people.gorev_ekip_uye u ON u.ekip=a.ekip JOIN aidexa_people.person p ON p.subject=u.kisi AND {PERSONEL} WHERE a.kisi=%s AND a.rol='sahip'", (sub,))}
    # Odak, alışkanlık, geri sayım: her sorgu kişinin kendisiyle sınırlıdır; başka hiçbir sorgu bu tabloları okumaz
    def odak_ozeti(self, ben, bugun): return self._bir("SELECT count(*) FILTER(WHERE (created_at AT TIME ZONE 'Europe/Istanbul')::date=%s) AS bugun,COALESCE(sum(dk),0)::int AS toplam FROM aidexa_people.gorev_odak WHERE kisi=%s", (bugun, ben))
    def odak_kayitlari(self, ben, sinir): return self._hepsi('SELECT id,gorev,dk,created_at FROM aidexa_people.gorev_odak WHERE kisi=%s ORDER BY created_at DESC,id LIMIT %s', (ben, sinir))
    def odak_ekle(self, i, ben, gorev, dk): return bool(self._bir('INSERT INTO aidexa_people.gorev_odak(id,kisi,gorev,dk) VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING 1 AS x', (i, ben, gorev, dk)))
    def aliskanliklar(self, ben): return self._hepsi('SELECT a.id,a.ad,ARRAY(SELECT g.gun FROM aidexa_people.gorev_aliskanlik_gun g WHERE g.aliskanlik=a.id ORDER BY g.gun DESC LIMIT 1000) AS gunler FROM aidexa_people.gorev_aliskanlik a WHERE a.kisi=%s ORDER BY a.created_at,a.id', (ben,))
    def aliskanlik_var(self, i, ben): return bool(self._bir('SELECT 1 AS x FROM aidexa_people.gorev_aliskanlik WHERE id=%s AND kisi=%s', (i, ben)))
    def aliskanlik_ekle(self, i, ben, ad): return bool(self._bir('INSERT INTO aidexa_people.gorev_aliskanlik(id,kisi,ad) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING RETURNING 1 AS x', (i, ben, ad)))
    def aliskanlik_gun(self, i, gun, yapildi): self.c.execute('INSERT INTO aidexa_people.gorev_aliskanlik_gun(aliskanlik,gun) VALUES(%s,%s) ON CONFLICT DO NOTHING' if yapildi else 'DELETE FROM aidexa_people.gorev_aliskanlik_gun WHERE aliskanlik=%s AND gun=%s', (i, gun))
    def aliskanlik_sil(self, i, ben): return bool(self._bir('DELETE FROM aidexa_people.gorev_aliskanlik WHERE id=%s AND kisi=%s RETURNING 1 AS x', (i, ben)))
    def geri_sayimlar(self, ben): return self._hepsi('SELECT id,ad,tarih FROM aidexa_people.gorev_geri_sayim WHERE kisi=%s ORDER BY tarih,created_at,id', (ben,))
    def geri_sayim_ekle(self, i, ben, ad, tarih): return bool(self._bir('INSERT INTO aidexa_people.gorev_geri_sayim(id,kisi,ad,tarih) VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING 1 AS x', (i, ben, ad, tarih)))
    def geri_sayim_sil(self, i, ben): return bool(self._bir('DELETE FROM aidexa_people.gorev_geri_sayim WHERE id=%s AND kisi=%s RETURNING 1 AS x', (i, ben)))

    # Etkinlik ve davetler: etkinliğin kendisi Benim Sayfam takviminin kaydıdır
    def etkinlikler(self, ben, bas, son): return self._hepsi('SELECT e.*,d.yanit AS yanitim ' + ETKINLIK + ' AND e.starts BETWEEN %(bas)s AND %(son)s ORDER BY e.starts,e.start_time NULLS FIRST,e.id LIMIT 1000', {'ben': ben, 'bas': bas, 'son': son})
    def etkinlik(self, ben, i, kilit=False): return self._bir('SELECT e.*,d.yanit AS yanitim ' + ETKINLIK + ' AND e.id=%(id)s' + (' FOR UPDATE OF e' if kilit else ''), {'ben': ben, 'id': i})
    def etkinlik_sayisi(self, ben, bugun): return self._bir('SELECT count(*) AS n FROM aidexa_people.calendar_entry WHERE created_by=%s AND active AND starts>=%s AND source=%s', (ben, bugun, DAVETLI))['n']
    def etkinlik_ekle(self, i, ben, x):
        """Dönüş: yazıldı mı (aynı kimlikle kayıt varsa hayır)."""
        return bool(self._bir("INSERT INTO aidexa_people.calendar_entry(id,kind,title,starts,ends,half_day,source,active,created_by,audience_subjects,start_time,end_time,place,note) VALUES(%s,'event',%s,%s,%s,false,%s,true,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING 1 AS x",
                              (i, x['baslik'], x['gun'], x['gun'], DAVETLI, ben, [ben], x['saat'], x['bitis'], x['yer'], x['aciklama'])))
    def etkinlik_yaz(self, i, x):
        self.c.execute('UPDATE aidexa_people.calendar_entry SET title=%s,starts=%s,ends=%s,start_time=%s,end_time=%s,place=%s,note=%s,version=version+1 WHERE id=%s', (x['baslik'], x['gun'], x['gun'], x['saat'], x['bitis'], x['yer'], x['aciklama'], i))
    def etkinlik_kapat(self, i): self.c.execute('UPDATE aidexa_people.calendar_entry SET active=false,version=version+1 WHERE id=%s', (i,))
    def davetliler(self, idler): return self._hepsi(f"SELECT d.etkinlik,d.kisi,d.yanit,p.first_name||' '||p.last_name AS ad FROM aidexa_people.gorev_davet d JOIN aidexa_people.person p ON p.subject=d.kisi AND {PERSONEL} WHERE d.etkinlik=ANY(%s) AND d.cikarildi_at IS NULL ORDER BY p.first_name,p.last_name,d.kisi", (list(idler),))
    def davet_ekle(self, i, kisi): self.c.execute("INSERT INTO aidexa_people.gorev_davet(etkinlik,kisi) VALUES(%s,%s) ON CONFLICT(etkinlik,kisi) DO UPDATE SET yanit='bekliyor',yanit_at=NULL,cikarildi_at=NULL", (i, kisi))
    def davet_cikar(self, i, kisiler): self.c.execute('UPDATE aidexa_people.gorev_davet SET cikarildi_at=clock_timestamp() WHERE etkinlik=%s AND kisi=ANY(%s)', (i, list(kisiler)))
    def davet_yanit(self, i, yanit, kisi=None):
        """kisi verilmezse bütün davetlilerin yanıtı (zamanı değişen etkinlik)."""
        self.c.execute("UPDATE aidexa_people.gorev_davet SET yanit=%s,yanit_at=CASE WHEN %s<>'bekliyor' THEN clock_timestamp() END WHERE etkinlik=%s AND (%s::text IS NULL OR kisi=%s) AND cikarildi_at IS NULL", (yanit, yanit, i, kisi, kisi))
    def etkinlik_gorenler(self, i):
        """Takvimde görecekler: düzenleyen ve katılmayacağını söylemeyen davetliler."""
        self.c.execute("UPDATE aidexa_people.calendar_entry e SET audience_subjects=ARRAY[e.created_by]||ARRAY(SELECT d.kisi FROM aidexa_people.gorev_davet d WHERE d.etkinlik=e.id AND d.cikarildi_at IS NULL AND d.yanit<>'ret' AND d.kisi<>e.created_by ORDER BY 1) WHERE e.id=%s", (i,))
    def dolu_saatler(self, ben, birim, ayar, kisiler, gun, haric):
        """O gün seçilen kişilerden en az birinin dolu olduğu saatler: katıldığı etkinlikler ve isteyenin görebildiği saatli açık görevleri. Kimin, neden dolu olduğu dönmez.
        Hedef kitle ölçütü takvimle aynıdır (calendar_service.snapshot). haric yalnız isteyenin kendi etkinliğidir; başkasının etkinliği bununla yoklanamaz."""
        p = self._p(ben, birim, ayar, kisiler=list(kisiler), gun=gun, haric=haric)
        return self._hepsi("SELECT to_char(e.start_time,'HH24:MI') AS a,to_char(e.end_time,'HH24:MI') AS b FROM aidexa_people.calendar_entry e WHERE e.active AND e.start_time IS NOT NULL AND %(gun)s BETWEEN e.starts AND e.ends AND NOT (e.id IS NOT DISTINCT FROM %(haric)s::uuid AND e.created_by IS NOT DISTINCT FROM %(ben)s) AND ((e.audience_subject IS NULL AND e.audience_unit IS NULL AND cardinality(e.audience_subjects)=0 AND cardinality(e.audience_units)=0) "
                           "OR EXISTS(SELECT 1 FROM aidexa_people.person p WHERE p.subject=ANY(%(kisiler)s) AND (p.subject=e.audience_subject OR p.unit_id=e.audience_unit OR p.subject=ANY(e.audience_subjects) OR p.unit_id=ANY(e.audience_units) "
                           "OR (e.include_descendants AND EXISTS(WITH RECURSIVE ust AS (SELECT id,parent_id FROM aidexa_people.units WHERE id=p.unit_id AND active UNION SELECT u.id,u.parent_id FROM aidexa_people.units u JOIN ust ON u.id=ust.parent_id WHERE u.active) SELECT 1 FROM ust WHERE id=ANY(e.audience_units)))))) "
                           "UNION SELECT to_char(t.saat,'HH24:MI'),to_char(COALESCE(t.bitis_saati,CASE WHEN t.saat>='23:00' THEN '23:59' ELSE t.saat+interval '1 hour' END),'HH24:MI') FROM aidexa_people.staff_task t " + EKIBI + 'WHERE t.assignee=ANY(%(kisiler)s) AND t.due=%(gun)s AND t.saat IS NOT NULL AND ' + GORUNUM['acik'] + ' AND ' + GORUR, p)
    def hedefler(self, ben, birim, ayar): return self._hepsi('SELECT h.id,h.ad,h.bitis,h.sahip,h.ekleyen FROM aidexa_people.gorev_hedef h WHERE ' + HEDEF_GORUR + ' ORDER BY h.bitis,h.ad,h.id LIMIT 500', self._p(ben, birim, ayar))
    def hedef(self, ben, birim, ayar, i, kilit=False): return self._bir('SELECT h.id,h.sahip,h.ekleyen FROM aidexa_people.gorev_hedef h WHERE h.id=%(id)s AND ' + HEDEF_GORUR + (' FOR UPDATE' if kilit else ''), self._p(ben, birim, ayar, id=i))
    def hedef_gorevleri(self, ben, birim, ayar, idler):
        return self._hepsi('SELECT t.id,t.hedef,t.title,t.status,t.due FROM aidexa_people.staff_task t ' + EKIBI + "WHERE t.hedef=ANY(%(idler)s) AND t.status<>'cancelled' AND " + GORUR + ' ORDER BY t.due NULLS LAST,t.created_at,t.id', self._p(ben, birim, ayar, idler=list(idler)))
    def hedef_sayisi(self, ben): return self._bir('SELECT count(*) AS n FROM aidexa_people.gorev_hedef WHERE ekleyen=%s AND aktif', (ben,))['n']
    def hedef_ekle(self, i, ad, bitis, sahip, ekleyen): return bool(self._bir('INSERT INTO aidexa_people.gorev_hedef(id,ad,bitis,sahip,ekleyen) VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING 1 AS x', (i, ad, bitis, sahip, ekleyen)))
    def hedef_kapat(self, i): self.c.execute('UPDATE aidexa_people.gorev_hedef SET aktif=false,updated_at=clock_timestamp() WHERE id=%s', (i,))
    def hedef_adlari(self, ben, birim, ayar, idler):
        """Yalnız kişinin görebildiği hedefler; silinmiş olan da aynı ölçütle."""
        return {str(r['id']): r['ad'] for r in self._hepsi('SELECT h.id,h.ad FROM aidexa_people.gorev_hedef h WHERE h.id=ANY(%(idler)s::uuid[]) AND ' + HEDEF_YAKIN, self._p(ben, birim, ayar, idler=list(idler)))}
    def ilgili(self, ben, i):
        """Görev özelken de görebilen kişi mi (sorumlu, veren, izleyen, aşama sorumlusu, onayı beklenen amir)."""
        return bool(self._bir('SELECT 1 AS x FROM aidexa_people.staff_task t WHERE t.id=%(id)s AND ' + ILGILI, {'ben': ben, 'id': i}))
    def gorev(self, ben, birim, ayar, i, kilit=False):
        return self._bir(OKU + 't.id=%(id)s AND ' + GORUR + (' FOR NO KEY UPDATE OF t' if kilit else ''), self._p(ben, birim, ayar, id=i))
    def gorunen_basliklar(self, ben, birim, ayar, idler):
        return {r['id']: r for r in self._hepsi('SELECT t.id,t.title,t.status FROM aidexa_people.staff_task t ' + EKIBI + 'WHERE t.id=ANY(%(idler)s) AND ' + GORUR, self._p(ben, birim, ayar, idler=list(idler)))}
    def acik_verdigi(self, ben): return self._bir("SELECT count(*) AS n FROM aidexa_people.staff_task WHERE creator=%s AND status IN ('new','doing','blocked','review')", (ben,))['n']
    def ekle(self, i, ben, alanlar):
        s = {'id': i, 'creator': ben, 'atayan': ben, **_yaz(alanlar)}; assert set(s) - {'id', 'creator'} <= YAZILAN
        self.c.execute(f"INSERT INTO aidexa_people.staff_task({','.join(s)}) VALUES({','.join(['%s'] * len(s))})", tuple(s.values()))
    def tekrari_var(self, i): return bool(self._bir('SELECT 1 AS x FROM aidexa_people.staff_task WHERE tekrar_kaynagi=%s', (i,)))
    def yaz(self, i, alanlar):
        assert set(alanlar) <= YAZILAN
        return self._bir('UPDATE aidexa_people.staff_task SET ' + ''.join(k + '=%s,' for k in alanlar) + 'version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING version', (*_yaz(alanlar).values(), i))['version']

    # Görevin önceki sorumluları ve o günkü verenleri (en eskisi başta)
    def onceki_verenler(self, gorev): return self._hepsi('SELECT veren,sorumlu,kabul,amir_onay,disaridan FROM aidexa_people.gorev_onceki_veren WHERE gorev=%s ORDER BY sira', (gorev,))
    def onceki_verenler_yaz(self, gorev, liste):
        self.c.execute('DELETE FROM aidexa_people.gorev_onceki_veren WHERE gorev=%s', (gorev,))
        for n, x in enumerate(liste): self.c.execute('INSERT INTO aidexa_people.gorev_onceki_veren(gorev,sira,veren,sorumlu,kabul,amir_onay,disaridan) VALUES(%s,%s,%s,%s,%s,%s,%s)', (gorev, n, x['veren'], x['sorumlu'], x['kabul'], x['amir_onay'], x['disaridan']))

    # Aşamalar ve izleyenler
    def asamalar(self, idler): return self._hepsi('SELECT id,gorev,ad,sorumlu,bitti_at,bitiren FROM aidexa_people.gorev_asama WHERE gorev=ANY(%s) ORDER BY gorev,sira,id', (list(idler),))
    def asamalari_yaz(self, gorev, liste):
        """liste: (kimlik ya da None, ad, sorumlu). Kimliği korunan aşamanın bitme bilgisi de korunur."""
        self.c.execute('DELETE FROM aidexa_people.gorev_asama WHERE gorev=%s AND NOT id=ANY(%s)', (gorev, [i for i, _, _ in liste if i]))
        for n, (i, ad, kim) in enumerate(liste):
            if i: self.c.execute('UPDATE aidexa_people.gorev_asama SET sira=%s,ad=%s,sorumlu=%s WHERE id=%s AND gorev=%s', (n, ad, kim, i, gorev))
            else: self.c.execute('INSERT INTO aidexa_people.gorev_asama(id,gorev,sira,ad,sorumlu) VALUES(%s,%s,%s,%s,%s)', (uuid4(), gorev, n, ad, kim))
    def asama_bitir(self, i, kim, bitti):
        self.c.execute('UPDATE aidexa_people.gorev_asama SET bitti_at=CASE WHEN %s THEN clock_timestamp() END,bitiren=%s WHERE id=%s', (bitti, kim if bitti else None, i))
    def izleyenler(self, idler): return self._hepsi('SELECT gorev,kisi FROM aidexa_people.gorev_izleyen WHERE gorev=ANY(%s) ORDER BY gorev,kisi', (list(idler),))
    def izleyenleri_yaz(self, gorev, kisiler):
        self.c.execute('DELETE FROM aidexa_people.gorev_izleyen WHERE gorev=%s AND NOT kisi=ANY(%s)', (gorev, list(kisiler)))
        for k in kisiler: self.c.execute('INSERT INTO aidexa_people.gorev_izleyen(gorev,kisi) VALUES(%s,%s) ON CONFLICT DO NOTHING', (gorev, k))

    # Kişisel düzen: her sorgu kişinin kendisiyle sınırlıdır
    def kisisel_yaz(self, gorev, ben, alanlar):
        assert set(alanlar) <= {'sabit', 'bugun', 'plan', 'grup', 'hatirlatici'}
        s = {'gorev': gorev, 'kisi': ben, **alanlar}
        self.c.execute(f"INSERT INTO aidexa_people.gorev_kisisel({','.join(s)}) VALUES({','.join(['%s'] * len(s))}) ON CONFLICT(gorev,kisi) DO UPDATE SET " + ','.join(f'{k}=EXCLUDED.{k}' for k in alanlar) + (',onceki_grup=NULL' if 'grup' in alanlar else ''), tuple(s.values()))
    def gruplar(self, ben): return self._hepsi('SELECT id,ad,renk,sira,bitti FROM aidexa_people.gorev_grup WHERE sahip=%s ORDER BY sira,ad,id', (ben,))
    def grup_yaz(self, i, ben, ad, renk, sira, bitti):
        """Başkasının grubu güncellenmez; dönüş yazıldı mı."""
        if bitti: self.c.execute('UPDATE aidexa_people.gorev_grup SET bitti=false WHERE sahip=%s AND id<>%s AND bitti', (ben, i))
        return bool(self._bir('INSERT INTO aidexa_people.gorev_grup(id,sahip,ad,renk,sira,bitti) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET ad=EXCLUDED.ad,renk=EXCLUDED.renk,sira=EXCLUDED.sira,bitti=EXCLUDED.bitti WHERE gorev_grup.sahip=EXCLUDED.sahip RETURNING 1 AS x', (i, ben, ad, renk, sira, bitti)))
    def grup_sil(self, i, ben): return bool(self._bir('DELETE FROM aidexa_people.gorev_grup WHERE id=%s AND sahip=%s RETURNING 1 AS x', (i, ben)))
    def tercih(self, ben):
        """Kişinin görünüm seçimleri; ilk açılışta None döner ve kayıt açılır."""
        if self._bir('INSERT INTO aidexa_people.gorev_tercih(kisi) VALUES(%s) ON CONFLICT DO NOTHING RETURNING 1 AS x', (ben,)): return None
        return self._bir('SELECT veri FROM aidexa_people.gorev_tercih WHERE kisi=%s', (ben,))['veri']
    def tercih_yaz(self, ben, v):
        self.c.execute('INSERT INTO aidexa_people.gorev_tercih(kisi,veri) VALUES(%s,%s) ON CONFLICT(kisi) DO UPDATE SET veri=gorev_tercih.veri||EXCLUDED.veri,updated_at=clock_timestamp()', (ben, Jsonb(v)))
    def ilk_gruplar(self, ben, gruplar):
        """Kişinin hiç grubu yoksa başlangıç gruplarını kurar; sorumlusu olduğu görevler açık ya da bitmiş oluşuna göre yerleşir."""
        if self.gruplar(ben): return
        for n, (ad, renk, bitti) in enumerate(gruplar): self.grup_yaz(uuid4(), ben, ad, renk, n, bitti)
        self.c.execute("INSERT INTO aidexa_people.gorev_kisisel(gorev,kisi,grup) SELECT t.id,g.sahip,g.id FROM aidexa_people.staff_task t JOIN LATERAL (SELECT sahip,id FROM aidexa_people.gorev_grup WHERE sahip=t.assignee AND bitti=(t.status='done') ORDER BY sira,id LIMIT 1) g ON true "
                       "WHERE t.assignee=%s AND t.status<>'cancelled' ON CONFLICT(gorev,kisi) DO UPDATE SET grup=EXCLUDED.grup WHERE gorev_kisisel.grup IS NULL", (ben,))
    def ilk_gruba(self, gorev, sorumlu):
        """Yeni görev, sorumlusunun ilk grubuna (Yapılacaklar) girer."""
        self.c.execute('INSERT INTO aidexa_people.gorev_kisisel(gorev,kisi,grup) SELECT %s,sahip,id FROM aidexa_people.gorev_grup WHERE sahip=%s AND NOT bitti ORDER BY sira,ad,id LIMIT 1 ON CONFLICT(gorev,kisi) DO NOTHING', (gorev, sorumlu))
    def bitti_grubu(self, gorev, sorumlu, bitti):
        """Tamamlanan görev, "Bitti" grubu olan sorumlunun ve görevi gruplamış kişilerin Bitti grubuna geçer; geri açılınca eski grubuna döner."""
        if bitti:
            self.c.execute('INSERT INTO aidexa_people.gorev_kisisel(gorev,kisi,grup) SELECT %s,sahip,id FROM aidexa_people.gorev_grup WHERE sahip=%s AND bitti ON CONFLICT(gorev,kisi) DO NOTHING', (gorev, sorumlu))
            self.c.execute('UPDATE aidexa_people.gorev_kisisel k SET onceki_grup=k.grup,grup=g.id FROM aidexa_people.gorev_grup g WHERE k.gorev=%s AND g.sahip=k.kisi AND g.bitti AND (k.grup IS NOT NULL OR k.kisi=%s) AND k.grup IS DISTINCT FROM g.id', (gorev, sorumlu))
        else: self.c.execute('UPDATE aidexa_people.gorev_kisisel k SET grup=k.onceki_grup,onceki_grup=NULL FROM aidexa_people.gorev_grup g WHERE k.gorev=%s AND g.id=k.grup AND g.bitti', (gorev,))

    # Dosyalar: içerik ve ad şifreli gelir, burada açılmaz
    def dosyalar(self, gorev): return self._hepsi('SELECT id,baglanti,bicim,boyut,ad_anahtar_no,ad,ekleyen,created_at FROM aidexa_people.gorev_dosya WHERE gorev=%s AND kaldirildi_at IS NULL ORDER BY created_at,id', (gorev,))
    def dosya_toplam(self, gorev): return self._bir('SELECT count(*) AS n FROM aidexa_people.gorev_dosya WHERE gorev=%s', (gorev,))['n']  # kaldırılanlar da
    def dosya(self, gorev, i): return self._bir('SELECT * FROM aidexa_people.gorev_dosya WHERE id=%s AND gorev=%s AND kaldirildi_at IS NULL', (i, gorev))
    def dosya_ekle(self, k): return bool(self._bir(f"INSERT INTO aidexa_people.gorev_dosya({','.join(k)}) VALUES({','.join(['%s'] * len(k))}) ON CONFLICT DO NOTHING RETURNING 1 AS x", tuple(k.values())))
    def dosya_kaldir(self, i, kim): self.c.execute('UPDATE aidexa_people.gorev_dosya SET kaldirildi_at=clock_timestamp(),kaldiran=%s WHERE id=%s', (kim, i))

    # Geçmiş ve bildirim
    def olay(self, gorev, kim, olay, aciklama='', degisen=None):
        """staff_task dışında kalan değişiklikler; satırın kendi değişiklikleri veri tabanında kendiliğinden yazılır."""
        self.c.execute('INSERT INTO aidexa_people.gorev_gecmis(gorev,kim,olay,degisen,aciklama) VALUES(%s,%s,%s,%s,%s)', (gorev, kim, olay, json.dumps(degisen or {}, ensure_ascii=False), aciklama[:500]))
    def olay_var(self, gorev, olay): return bool(self._bir('SELECT 1 AS x FROM aidexa_people.gorev_gecmis WHERE gorev=%s AND olay=%s LIMIT 1', (gorev, olay)))
    def gecmis(self, gorev): return self._hepsi('SELECT id,kim,olay,degisen,aciklama,at FROM aidexa_people.gorev_gecmis WHERE gorev=%s ORDER BY id DESC LIMIT 500', (gorev,))
    def ekip_adlari(self, idler): return {str(r['id']): r['ad'] for r in self._hepsi('SELECT id,ad FROM aidexa_people.gorev_ekip WHERE id=ANY(%s::uuid[])', (list(idler),))}
    def bildirim_ekle(self, kime, gorev, tur, olay, kim, etkinlik=None, son=None):
        """son: kişinin artık göremeyeceği etkinliğin son gördüğü hâli; bildirim canlı kayıt yerine bunu gösterir."""
        s = son or {}; self.c.execute('INSERT INTO aidexa_people.gorev_bildirim(id,kime,gorev,tur,olay,kim,etkinlik,etkinlik_ad,etkinlik_gun,etkinlik_saat) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', (uuid4(), kime, gorev, tur, olay, kim, etkinlik, s.get('title'), s.get('starts'), s.get('start_time')))
    def bildirim_turet(self, ben, bugun):
        """Son tarihe 1 gün kaldı (sorumluya) ve süresi geçti (sorumluya ve verene); her son tarih için bir kez yazılır."""
        self.c.execute("INSERT INTO aidexa_people.gorev_bildirim(id,kime,gorev,tur,olay,gun) SELECT gen_random_uuid(),%(ben)s::varchar,t.id,x.tur,x.tur,t.due FROM aidexa_people.staff_task t CROSS JOIN (VALUES('yaklasan'),('gecikme')) x(tur) WHERE " + GORUNUM['acik'] +
                       " AND ((x.tur='yaklasan' AND t.assignee=%(ben)s::varchar AND t.due=%(bugun)s::date+1) OR (x.tur='gecikme' AND %(ben)s::varchar IN (t.assignee,t.atayan) AND t.due<%(bugun)s)) ON CONFLICT(kime,gorev,tur,gun) WHERE gun IS NOT NULL DO NOTHING", {'ben': ben, 'bugun': bugun})
        # Zamanı gelen hatırlatıcı yalnız kuran kişiye, her zaman için bir kez; bitmiş görevde yazılmaz.
        self.c.execute("INSERT INTO aidexa_people.gorev_bildirim(id,kime,gorev,tur,olay,zaman,created_at) SELECT gen_random_uuid(),k.kisi,k.gorev,'hatirlatici','hatirlatici',k.hatirlatici,k.hatirlatici FROM aidexa_people.gorev_kisisel k JOIN aidexa_people.staff_task t ON t.id=k.gorev "
                       "WHERE k.kisi=%s AND k.hatirlatici<=clock_timestamp() AND " + GORUNUM['acik'] + ' ON CONFLICT(kime,gorev,zaman) WHERE zaman IS NOT NULL DO NOTHING', (ben,))
    def bildirimler(self, ben, bugun, kapali, sinir):
        return self._hepsi('SELECT * FROM (SELECT b.id,b.gorev,b.tur,b.olay,b.kim,b.gun,b.created_at,b.okundu_at,b.etkinlik,' + ','.join(f"CASE WHEN b.olay IN ('davet_iptal','davet_cikarildi') THEN b.{a} ELSE e.{k} END AS {a}" for a, k in (('etkinlik_ad', 'title'), ('etkinlik_gun', 'starts'), ('etkinlik_saat', 'start_time'))) + ' ' + BILDIRIM + ' ORDER BY b.okundu_at IS NOT NULL,b.created_at DESC,b.id LIMIT %(sinir)s) s ORDER BY created_at DESC,id', {'ben': ben, 'bugun': bugun, 'kapali': kapali, 'sinir': sinir})
    def okunmamis(self, ben, bugun, kapali): return self._bir('SELECT count(*) AS n ' + BILDIRIM + ' AND b.okundu_at IS NULL', {'ben': ben, 'bugun': bugun, 'kapali': kapali})['n']
    def okundu(self, ben, idler, okundu=True):
        self.c.execute('UPDATE aidexa_people.gorev_bildirim SET okundu_at=CASE WHEN %s THEN clock_timestamp() END WHERE kime=%s AND (okundu_at IS NULL)=%s AND (%s OR id=ANY(%s))', (okundu, ben, okundu, idler is None, idler or []))
