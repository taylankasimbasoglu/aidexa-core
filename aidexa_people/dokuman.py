"""EXA-121 Doküman Yönetimi: belge dosyaları (migrations/062) ve onları kullanan tanımların denetimi.

Tanımlar (kategori, klasör, hedef kitle grubu, şablon, talimat) hr_records 'dokuman' alanındadır. Dosyanın kendisi, adı ve gerekçesi
hassas.py ile aynı kasada şifrelenir; anahtar yoksa hiçbir dosya yazılmaz ve açılmaz. Rol ve taze MFA'yı çağıran uç doğrular; burada
ayrıca etkin İK görev yetkisi aranır, personel belgesinde yetkinin birim kapsamına ve kendi kaydı kuralına bakılır.
Her görüntüleme ve indirme kaydedilir. Dosya silinmez: yeni sürüm yeni satırdır, hatalı personel belgesi gerekçesiyle geçersiz kılınır.
Personelin okuma onayı ve hatırlatması okundu.py içindedir. Saklama süresi karar beklediği için burada yoktur.
"""
import json
from psycopg.types.json import Jsonb
from .db import uuid
from .domain import Conflict, Forbidden, Invalid, Missing, day, shape, subject, text, today, version
from .hassas import YETKI_YOK, Kapali, belge_adi, belge_coz
from .teblig_duzen import talimat_numarasi
from .hr_records import GRUP_TUR, HrRecords, Sec, Surum, kucuk, surum_sirasi
from .talimat_gozden import durum as gozden_durumu

PDF = 'application/pdf'
TUR = Sec('Sözleşme', 'Taahhütname', 'Protokol', 'Tutanak')
IMZA = Sec('Islak imza', 'Elektronik imza (e-imza)', 'Mobil imza', 'Sistem içi onay')
EN_COK_DOSYA = 5000
KURUM = 'kurum'  # kişiye ait olmayan belgenin şifreleme bağlamı
KOLON = 'id,yer,hedef,subject,tur,surum,imza,imza_tur,kitle,okundu,sablon,gecerli,bicim,boyut,bilgi_anahtar_no,bilgi,version,created_by,created_at'
DEGISTI = 'Kayıt başka bir oturumda değişti; güncel kaydı yeniden alın'


def baslik(v):
    v = text(v, 160)
    if len(v) < 3: raise Invalid('Belge adı en az 3 karakter olmalı')
    return v


def imza_gunu(v):
    d = day(v)
    if d > today(): raise Invalid('İmza tarihi bugünden sonra olamaz')
    if d.year < 1990: raise Invalid('İmza tarihi 1990 öncesi olamaz')
    return d


class Dokumanlar:
    def __init__(self, store, hassas): self.store, self.h, self.kayit = store, hassas, HrRecords(store)

    # ---- Yetki ve şifreleme
    def _kurum(self, c, actor, yaz=False):
        """Kurum belgesi: etkin İK görev yetkisi (yazmak için düzenleme izni de)."""
        y = self.h.yetkiler(c, actor, None)
        if not y['gor'] and (yaz or not self.h.gorur(c, actor, None, kurum=True)): raise Forbidden(YETKI_YOK)
        if yaz and not y['yaz']: raise Forbidden('Görev yetkiniz bu bilgiyi değiştirmeye izin vermiyor')

    def _sifrele(self, c, ident, sub, ne, veri): return self.h.sifrele(c, 'dokuman_dosya', ne + ':' + str(ident), sub or KURUM, veri)

    def _bilgi(self, r): return json.loads(self.h.kasa.ac(r['bilgi_anahtar_no'], r['bilgi'], 'dokuman_dosya', 'bilgi:' + str(r['id']), r['subject'] or KURUM))

    def _paket(self, c, ident, sub, bilgi): return self._sifrele(c, ident, sub, 'bilgi', json.dumps(bilgi, ensure_ascii=False).encode())

    def _ekle(self, c, actor, ident, d, bilgi, yalniz_pdf=False, **k):
        """Dosyayı şifreleyip ekler. k: tablo sütunları."""
        bicim, veri = belge_coz(d['icerik'])
        if yalniz_pdf and bicim != PDF: raise Invalid('Yalnız PDF dosyası yüklenebilir')
        if c.execute('SELECT count(*) AS n FROM aidexa_people.dokuman_dosya').fetchone()['n'] >= EN_COK_DOSYA: raise Conflict('Dosya sayısı sınırı aşıldı')
        ad = belge_adi(d['ad'], bicim); sub = k.get('subject'); no, paket = self._sifrele(c, ident, sub, 'veri', veri); bno, bpaket = self._paket(c, ident, sub, dict(bilgi, dosya=ad))
        k = dict(k, id=ident, bicim=bicim, boyut=len(veri), anahtar_no=no, veri=paket, bilgi_anahtar_no=bno, bilgi=bpaket, created_by=actor)
        if c.execute('INSERT INTO aidexa_people.dokuman_dosya(' + ','.join(k) + ') VALUES(' + ','.join(['%s'] * len(k)) + ') ON CONFLICT DO NOTHING RETURNING id', list(k.values())).fetchone() is None: raise Conflict('Bu kayıt zaten mevcut')
        self.store.audit(c, actor, sub or str(ident), 'dokuman.ekle:' + k['yer'])
        return ad

    def _gunluk(self, c, actor, ozet, sub=None):
        """Ekrandaki "Son değişiklikler". Kişiye ait satır ayrı alandadır; yalnız o kişiyi görebilene döner. Belgenin adı yazılmaz."""
        c.execute('INSERT INTO aidexa_people.hr_record_log(area,actor,topic,summary) VALUES(%s,%s,%s,%s)', ('dokumankisi' if sub else 'dokuman', actor, sub[:60] if sub else 'Belge', ozet[:300]))

    # ---- Okuma
    def listele(self, actor):
        """Tanımlar her zaman; dosya ve personel belgesi satırları yalnız yetki ve anahtar varsa. Dosya içeriği dönmez."""
        out = self.kayit.listing('dokuman')
        with self.store.tx() as c:
            out['yetkiler'] = c.execute('SELECT code,name FROM aidexa_people.duty WHERE active ORDER BY name,code').fetchall()
            out['numaralar'] = {str(r['talimat']): r['no'] for r in c.execute('SELECT talimat,no FROM aidexa_people.talimat_no').fetchall()}; out['gozden'] = gozden_durumu(c)
            y = self.h.yetkiler(c, actor, None); out.update(yaz=y['yaz'], dosyalar=[], kapali='')
            kurum = self.h.gorur(c, actor, None, kurum=True)
            if not kurum and not self.h.gorur(c, actor, None): out['kapali'] = YETKI_YOK; return out
            rows = c.execute('SELECT ' + KOLON + ' FROM aidexa_people.dokuman_dosya ORDER BY created_at,id LIMIT %s', (EN_COK_DOSYA,)).fetchall()
            kisiler = {r['subject'] for r in rows if r['subject']}; gor = {s: self.h.gorur(c, actor, s) for s in kisiler}; yazar = {s: self.h.yetkiler(c, actor, s)['yaz'] for s in kisiler}
            rows = [r for r in rows if (gor[r['subject']] if r['subject'] else kurum)]
            try:
                self.h.kasa.anahtarlar()
                for r in rows: r.update(self._bilgi(r))
            except Kapali as e: out['kapali'] = str(e); return out
            from .okundu import Okundu
            out['onaylar'] = Okundu(self.store, self).durum(c, rows)
            izin = [s[:60] for s, v in gor.items() if v]
            kisi = c.execute("SELECT topic,summary,created_at,actor FROM aidexa_people.hr_record_log WHERE area='dokumankisi' AND topic=ANY(%s) ORDER BY id DESC LIMIT 40", (izin,)).fetchall()
        for r in rows: del r['bilgi'], r['bilgi_anahtar_no']; r['yaz'] = yazar[r['subject']] if r['subject'] else y['yaz']
        out['dosyalar'] = rows; out['log'] = sorted(out['log'] + kisi, key=lambda r: r['created_at'], reverse=True)[:40]
        return out

    def dosya(self, actor, ident, islem):
        """Ekran (goruntule) ya da indirme (indir): önce kayıt, sonra içerik. Kayıt yazılamazsa dosya da verilmez."""
        ident = uuid(ident)
        if islem not in ('goruntule', 'indir'): raise Invalid('Geçersiz işlem')
        with self.store.tx() as c:
            self._kurum(c, actor)
            r = c.execute('SELECT ' + KOLON + ',anahtar_no,veri FROM aidexa_people.dokuman_dosya WHERE id=%s', (ident,)).fetchone()
            if not r: raise Missing('Belge bulunamadı')
            if r['subject']: self.h.erisim(c, actor, r['subject'])
            b = self._bilgi(r); veri = self.h.kasa.ac(r['anahtar_no'], r['veri'], 'dokuman_dosya', 'veri:' + str(ident), r['subject'] or KURUM)
            c.execute('INSERT INTO aidexa_people.dokuman_erisim(dosya,actor,islem) VALUES(%s,%s,%s)', (ident, actor, islem)); ne = 'görüntülendi' if islem == 'goruntule' else 'indirildi'
            if r['subject']:
                self.h.goruntulendi(c, actor, r['subject'], 'belge:dokuman', ident); self._gunluk(c, actor, f"Personel belgesi {ne}: {self._ad(c, r['subject'])} · {r['tur']} v{r['surum']}", r['subject'])
            else: self._gunluk(c, actor, f"Belge {ne}: {b['dosya']} v{r['surum']}")
        return b['dosya'], r['bicim'], veri

    @staticmethod
    def _ad(c, sub):
        p = c.execute('SELECT first_name,last_name FROM aidexa_people.person WHERE subject=%s', (sub,)).fetchone()
        return (p['first_name'] + ' ' + p['last_name']).strip() if p else sub

    # ---- Tanımlar
    def _denet(self, c, degisen, dosyali=False):
        """Defterin görmediği bağlar: dosyası olan tanım silinmez, talimatın sürümü yalnız dosyasıyla değişir, seçilen unvan ve yetki gerçektir."""
        silinen = [i for tur, i, _, y in degisen if y is None and tur in ('dklasor', 'dtalimat')]
        if silinen and c.execute('SELECT 1 FROM aidexa_people.dokuman_dosya WHERE hedef=ANY(%s::uuid[]) LIMIT 1', (silinen,)).fetchone(): raise Conflict('Kayıtlı dosyası var, silinemez. Pasife alabilirsiniz.')
        for tur, ident, e, y in degisen:
            if tur == 'dsablon' and y is None and c.execute('SELECT 1 FROM aidexa_people.dokuman_dosya WHERE sablon=%s LIMIT 1', (ident,)).fetchone(): raise Conflict('Şablon kullanımda: bu şablondan yüklenmiş belge var, silinemez. Pasife alabilirsiniz.')
            if tur == 'dgrup' and y is None and c.execute("SELECT 1 FROM aidexa_people.dokuman_dosya WHERE kitle ? %s LIMIT 1", (ident,)).fetchone(): raise Conflict('Grup bir belgenin hedef kitlesi, silinemez. Pasife alabilirsiniz.')
            if tur == 'dtalimat' and y and not dosyali and (e is None or any(e['data'][k] != y['data'][k] for k in ('surum', 'dosya', 'yayin'))): raise Invalid('Talimat dosyasıyla birlikte yayınlanır')
            eski = set(e['data']['hedef']['unvanlar']) if e and tur == 'dtalimat' else set(e['data']['uye']) if e and tur == 'dgrup' else set()
            unvan = set(y['data']['hedef']['unvanlar']) - eski if y and tur == 'dtalimat' else set()
            if unvan and c.execute('SELECT count(*) AS n FROM aidexa_people.titles WHERE id=ANY(%s::uuid[]) AND active', (list(unvan),)).fetchone()['n'] != len(unvan): raise Invalid('Seçilen unvan bulunamadı')
            yetki = set(y['data']['uye']) - eski if y and tur == 'dgrup' and y['data']['tur'] == GRUP_TUR[2] else set()
            if yetki and c.execute('SELECT count(*) AS n FROM aidexa_people.duty WHERE code=ANY(%s) AND active', (list(yetki),)).fetchone()['n'] != len(yetki): raise Invalid('Seçilen görev yetkisi bulunamadı')

    def yapi(self, actor, d, ik=False): return self.kayit.save(actor, 'dokuman', d, ik, sonra=self._denet)

    def _tanim(self, c, tur, ident, mesaj):
        r = c.execute("SELECT data FROM aidexa_people.hr_record WHERE id=%s AND kind=%s AND (data->>'on')::boolean FOR SHARE", (ident, tur)).fetchone()
        if not r: raise Invalid(mesaj)
        return r['data']

    def _kilit(self, c): c.execute('SELECT pg_advisory_xact_lock(8216053)')  # hr_records.KILIT: tanım silinirken ona dosya eklenmesin

    # ---- Yükleme
    def yukle(self, actor, ident, d):
        """Kurum belgesi. kitle null: tüm personel."""
        shape(d, ('klasor', 'surum', 'kitle', 'okundu', 'sablon', 'ad', 'icerik')); ident = uuid(ident); klasor = uuid(d['klasor']); surum = Surum(d['surum']); sablon = None if d['sablon'] is None else uuid(d['sablon'])
        if type(d['okundu']) is not bool: raise Invalid('Geçersiz seçim')
        kitle = d['kitle']
        if kitle is not None:
            if not isinstance(kitle, list) or not 1 <= len(kitle) <= 60: raise Invalid('Hedef kitle için en az bir grup seçin')
            kitle = sorted({str(uuid(x)) for x in kitle})
        with self.store.tx() as c:
            self._kurum(c, actor, True); self._kilit(c); f = self._tanim(c, 'dklasor', klasor, 'Klasör bulunamadı ya da pasif'); self._tanim(c, 'dkategori', f['kat'], 'Kategori pasif')
            for g in kitle or (): self._tanim(c, 'dgrup', g, 'Hedef kitle grubu bulunamadı ya da pasif')
            if sablon and self._tanim(c, 'dsablon', sablon, 'Şablon bulunamadı ya da pasif')['klasor'] != str(klasor): sablon = None  # klasör sonradan değiştirildi
            ad = self._ekle(c, actor, ident, d, {}, yer='klasor', hedef=klasor, surum=surum, kitle=None if kitle is None else Jsonb(kitle), okundu=d['okundu'], sablon=sablon)
            self._gunluk(c, actor, f"Belge yüklendi: {ad} v{surum} · {f['ad']}")
        return {'id': ident, 'ad': ad}

    def talimat(self, actor, ident, d):
        """ident: dosyanın kimliği. Yeni talimat (version null) ya da mevcut talimatın yeni sürümü; tanım ve dosya tek işlemde yazılır."""
        shape(d, ('id', 'version', 'data', 'note', 'ad', 'icerik')); ident = uuid(ident); tid = uuid(d['id']); yeni = d['version'] is None; notu = text(d['note'], 500, not yeni)
        if not yeni and len(notu) < 5: raise Invalid('Değişiklik notu en az 5 karakter olmalı')
        if not isinstance(d['data'], dict): raise Invalid('Geçersiz alanlar')
        data = dict(d['data'], dosya=str(ident), yayin=today().isoformat())

        def sonra(c, degisen):
            self._kurum(c, actor, True); self._denet(c, degisen, True); (_, _, e, y), = degisen; y = y['data']
            if e and surum_sirasi(y['surum']) <= surum_sirasi(e['data']['surum']): raise Invalid('Yeni sürüm mevcut sürümden (v' + e['data']['surum'] + ') büyük olmalı')
            if e and not e['data']['on']: raise Conflict('Talimat yayından kaldırılmış; önce yayına alın')
            self._ekle(c, actor, ident, d, {'not': notu}, True, yer='talimat', hedef=tid, surum=y['surum'], okundu=y['onay']); talimat_numarasi(c, actor, tid)
            if y['onay']:
                from .okundu import Kadro, duyur, talimat_onay
                duyur(c, y, Kadro(c).hedef(y['hedef']) - set(talimat_onay(c, tid, y)), 'yayin')
        ad = text(data.get('ad'), 160); surum = Surum(data.get('surum'))
        with self.store.tx() as c: sort = c.execute("SELECT COALESCE((SELECT sort FROM aidexa_people.hr_record WHERE id=%s),(SELECT max(sort)+1 FROM aidexa_people.hr_record WHERE kind='dtalimat'),0) AS n", (tid,)).fetchone()['n']
        return self.kayit.save(actor, 'dokuman', {'changes': [{'kind': 'dtalimat', 'id': str(tid), 'version': d['version'], 'subject': None, 'sort': sort, 'data': data}], 'topic': 'Talimat',
                                                  'summary': ('Talimat/kural yayınlandı: ' if yeni else 'Yeni sürüm yayınlandı: ') + ad + ' v' + surum}, sonra=sonra)

    # ---- Personel belgeleri
    def _tekrar(self, c, sub, ident, tur, ad, surum):
        """Aynı personelde aynı tür, ad ve sürüm bir kez geçerli olabilir (ad şifreli olduğundan burada açılıp karşılaştırılır)."""
        for r in c.execute("SELECT " + KOLON + " FROM aidexa_people.dokuman_dosya WHERE subject=%s AND gecerli AND tur=%s AND surum=%s AND id<>%s", (sub, tur, surum, ident)).fetchall():
            if kucuk(self._bilgi(r)['baslik']) == kucuk(ad): raise Conflict('Bu personel için aynı belge ve sürüm zaten kayıtlı')

    def personel(self, actor, ident, d):
        shape(d, ('subject', 'tur', 'baslik', 'surum', 'imza', 'imzaTur', 'ad', 'icerik')); ident = uuid(ident); sub = subject(d['subject']); tur, ad, surum, imza, it = TUR(d['tur']), baslik(d['baslik']), Surum(d['surum']), imza_gunu(d['imza']), IMZA(d['imzaTur'])
        with self.store.tx() as c:
            self.h.erisim(c, actor, sub, islem='yaz'); self.h._kisi(c, sub); self._tekrar(c, sub, ident, tur, ad, surum)
            self._ekle(c, actor, ident, d, {'baslik': ad}, True, yer='personel', subject=sub, tur=tur, surum=surum, imza=imza, imza_tur=it)
            self._gunluk(c, actor, f'Personel belgesi eklendi: {self._ad(c, sub)} · {tur} v{surum}', sub)
        return {'id': ident}

    def personel_degis(self, actor, ident, d):
        """action edit: bilgiler (dosya değişmez) · action void: gerekçeyle geçersiz kılma; geri alınmaz."""
        ident = uuid(ident)
        if not isinstance(d, dict) or d.get('action') not in ('edit', 'void'): raise Invalid('Geçersiz işlem')
        sil = d['action'] == 'void'; shape(d, ('version', 'action', 'reason') if sil else ('version', 'action', 'tur', 'baslik', 'surum', 'imza', 'imzaTur')); v = version(d['version'])
        if sil:
            neden = text(d['reason'], 500)
            if len(neden) < 10: raise Invalid('Gerekçe en az 10 karakter olmalı')
        else: tur, ad, surum, imza, it = TUR(d['tur']), baslik(d['baslik']), Surum(d['surum']), imza_gunu(d['imza']), IMZA(d['imzaTur'])
        with self.store.tx() as c:
            self._kurum(c, actor)
            r = c.execute('SELECT ' + KOLON + " FROM aidexa_people.dokuman_dosya WHERE id=%s AND yer='personel' FOR UPDATE", (ident,)).fetchone()
            if not r: raise Missing('Belge bulunamadı')
            sub = r['subject']; self.h.erisim(c, actor, sub, islem='yaz'); self.h._kisi(c, sub)
            if r['version'] != v or not r['gecerli']: raise Conflict(DEGISTI)
            b = self._bilgi(r)
            if sil: b['neden'] = neden; tur, surum, imza, it = r['tur'], r['surum'], r['imza'], r['imza_tur']
            else: self._tekrar(c, sub, ident, tur, ad, surum); b['baslik'] = ad
            no, paket = self._paket(c, ident, sub, b)
            c.execute('UPDATE aidexa_people.dokuman_dosya SET tur=%s,surum=%s,imza=%s,imza_tur=%s,gecerli=%s,bilgi_anahtar_no=%s,bilgi=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (tur, surum, imza, it, not sil, no, paket, actor, ident))
            self.store.audit(c, actor, sub, 'dokuman.' + ('gecersiz' if sil else 'duzenle') + ':personel')
            self._gunluk(c, actor, f"Personel belgesi {'geçersiz kılındı' if sil else 'güncellendi'}: {self._ad(c, sub)} · {tur} v{surum}", sub)
        return {'id': ident, 'version': v + 1}
