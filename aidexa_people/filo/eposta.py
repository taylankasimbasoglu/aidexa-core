"""EXA-144: hatırlatmaların üretilmesi ve e-posta gönderimi. Ek hizmet, port ya da zamanlayıcı yoktur; portal içindeki tek iş parçacığı 10 dakikada bir bakar (A-267 kuyruğu gibi).

Kayıtlar PostgreSQL'dedir: portal kapalıyken kaçan gün açılınca üretilir, aynı hatırlatma aynı kişiye ikinci kez yazılamaz (kisi, anahtar tekildir).
E-posta, gönderici hesabı sunucuda tanımlanana kadar kapalıdır ve kuyruğa da yazılmaz; açıldığında birikmiş eski iletiler gitmez."""
import logging
import os
import smtplib
import ssl
import threading
import time
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path

from ..domain import TZ, today
from . import kurallar as K
from .veri import S, ayar

ARALIK, SAAT, DENEME = 600, 8, 6  # saniye; İstanbul saatiyle günün ilk iletisi; en çok deneme
KILIT = 8216145
kayit = logging.getLogger('aidexa.filo')


class Posta:
    """SMTP ayarı ortamdan gelir; parola yalnız sunucudaki dosyadadır, ortamda ve kayıtta görünmez."""
    def __init__(self, env=None):
        e = os.environ if env is None else env
        self.acik = e.get('AIDEXA_FILO_EPOSTA_ACIK', '') == '1'; self.sunucu, self.port, self.kullanici, self.gonderen, self.dosya = e.get('AIDEXA_EPOSTA_SUNUCU', ''), int(e.get('AIDEXA_EPOSTA_PORT', '') or 587), e.get('AIDEXA_EPOSTA_KULLANICI', ''), e.get('AIDEXA_EPOSTA_GONDEREN', '') or e.get('AIDEXA_EPOSTA_KULLANICI', ''), e.get('AIDEXA_EPOSTA_PAROLA_DOSYASI', '')
        if self.acik and not (self.sunucu and self.kullanici and '@' in self.gonderen and self.dosya): kayit.error('Filo e-postası kapalı: gönderici ayarı eksik'); self.acik = False

    def ac(self):
        b = ssl.create_default_context(); parola = Path(self.dosya).read_text(encoding='utf-8').strip()
        s = smtplib.SMTP_SSL(self.sunucu, self.port, timeout=20, context=b) if self.port == 465 else smtplib.SMTP(self.sunucu, self.port, timeout=20)
        try:
            if self.port != 465: s.starttls(context=b)
            s.login(self.kullanici, parola)
        except Exception: s.close(); raise
        return s

    def ileti(self, adres, konu, metin, no):
        m = EmailMessage(); m['From'] = formataddr(('AIDEXA CORE', self.gonderen)); m['To'] = adres; m['Subject'] = konu; m['Message-ID'] = make_msgid(idstring='filo%d' % no, domain=self.gonderen.rsplit('@', 1)[1]); m['Auto-Submitted'] = 'auto-generated'; m.set_content(metin); return m


def metin(b, bugun, adres):
    """(panel metni, e-posta konusu, e-posta metni)"""
    gecti = K.kalan_durum(b['bitis'], b['km'], b['arac_km'], bugun, 0, 0) == 'gecti'; son = K.tr(b['bitis']) + (f" veya {K.bin_(b['km'])} km" if b['km'] else '')
    konu = f"{b['plaka']}: {b['tur']}" + (' süresi geçti' if gecti else ' için son tarih ' + K.tr(b['bitis']))
    e = f"{b['plaka']} plakalı {b['arac_ad']} aracının {K.kucuk(b['tur'])} için son tarihi {son}.\n\nSorumlu: {b['sorumlu_ad'] or 'Atanmadı'}" + (f"\nNot: {b['sorumlu_not']}" if b['sorumlu_not'] else '') + ('\n' + K.tr(b['yapildi']) + ' tarihinde yapıldı olarak bildirildi; yeni tarih bekleniyor.' if b['yapildi'] else '') + f"\n\nİşlem yapılıp yeni tarih girilince bu hatırlatma kapanır.\n{adres}/filo#takvim\n\nBu ileti AIDEXA CORE tarafından otomatik gönderildi."
    return f"{b['plaka']} aracının {K.kucuk(b['tur'])} " + ('süresi geçti' if gecti else 'zamanı yaklaşıyor') + f". Son tarih {son}.", konu, e


def uret(c, eposta_acik, adres, bugun=None):
    """Bugün gereken bütün hatırlatmaları yazar; yeni yazılan (panel, e-posta) sayısını döndürür."""
    bugun = bugun or today(); ay = ayar(c); n = {'panel': 0, 'eposta': 0}
    for b in c.execute(f"""SELECT t.*,a.km AS arac_km,a.plaka,a.ad AS arac_ad,z.kisi AS zimmetli,btrim(p.first_name||' '||p.last_name) AS sorumlu_ad FROM {S}filo_tarih t JOIN {S}filo_arac a ON a.id=t.arac AND a.aktif
        LEFT JOIN {S}filo_zimmet z ON z.arac=a.id AND z.iade IS NULL LEFT JOIN {S}person p ON p.subject=t.sorumlu ORDER BY t.id""").fetchall():
        grup = {'sorumlu': ay['sorumlular'], 'onay': ay['onaycilar'], 'zimmetli': [b['zimmetli']]}; yollar = K.hatirlatmalar(b, ay, bugun)
        if not yollar: continue
        p, konu, e = metin(b, bugun, adres)
        kime = {'panel': {b['sorumlu'], *(x for g in ay['kime'] for x in grup[g])} - {None}, 'eposta': {b['sorumlu'], *ay['sorumlular']} - {None}}
        for yol, anahtar in yollar:
            if yol == 'panel': n['panel'] += c.execute(f'INSERT INTO {S}filo_bildirim(kisi,anahtar,metin,adres,tarih) SELECT subject,%s,%s,%s,%s FROM {S}person WHERE subject=ANY(%s) AND active ON CONFLICT DO NOTHING', (anahtar, p[:500], '/filo#takvim', b['bitis'], list(kime['panel']))).rowcount
            elif eposta_acik: n['eposta'] += c.execute(f"INSERT INTO {S}filo_eposta(kisi,anahtar,konu,metin) SELECT p.subject,%s,%s,%s FROM {S}person p JOIN {S}person_detail d ON d.subject=p.subject WHERE p.subject=ANY(%s) AND p.active AND p.account_type='staff' AND d.work_email LIKE '%%_@_%%' ON CONFLICT DO NOTHING", (anahtar, konu[:200], e[:2000], list(kime['eposta']))).rowcount
    return n


class Hatirlatici:
    def __init__(self, store, adres, posta=None, aralik=ARALIK): self.store, self.adres, self.posta, self.aralik, self.kilit, self.parca = store, adres, posta or Posta(), aralik, threading.Lock(), None; self.giden = set()

    def uyan(self):
        with self.kilit:
            if self.parca is None or not self.parca.is_alive(): self.parca = threading.Thread(target=self._dongu, name='filo-hatirlatma', daemon=True); self.parca.start()

    def _dongu(self):
        while True:
            try: self.tur()
            except Exception as e: kayit.warning('Filo hatırlatmaları bekliyor: %s', type(e).__name__)  # ayrıntı yazılmaz: iletide kişi bilgisi olabilir
            time.sleep(self.aralik)

    def tur(self, saat=None):
        """Bir kontrol. Gece üretilmez; aynı anda birden çok portal işçisi varsa yalnız biri üretir."""
        if (K.simdi().hour if saat is None else saat) < SAAT: return
        with self.store.tx() as c:
            if c.execute('SELECT pg_try_advisory_xact_lock(%s) AS k', (KILIT,)).fetchone()['k']: uret(c, self.posta.acik, self.adres)
        if self.posta.acik: self.gonder()

    def _al(self):
        """Sıradaki ileti. Gönderirken portal kapanırsa ileti 15 dakika sonra yeniden denenir. Kişi ayrıldıysa, iş e-postası silindiyse ya da işin tarihi yenilendiyse ileti gitmez ve sırayı tutmaz."""
        with self.store.tx() as c:
            c.execute(f"""UPDATE {S}filo_eposta e SET durum='hata' WHERE durum='bekliyor' AND NOT (EXISTS(SELECT 1 FROM {S}person p JOIN {S}person_detail d ON d.subject=p.subject WHERE p.subject=e.kisi AND p.active AND p.account_type='staff' AND d.work_email LIKE '%%_@_%%')
              AND EXISTS(SELECT 1 FROM {S}filo_tarih t JOIN {S}filo_arac a ON a.id=t.arac AND a.aktif WHERE starts_with(e.anahtar,'t'||t.id||'-'||to_char(t.bitis,'YYYY-MM-DD')||'-')))""")
            return c.execute(f"""UPDATE {S}filo_eposta e SET durum='gonderiliyor',deneme=deneme+1,sonraki=clock_timestamp()+interval '15 minutes' FROM {S}person_detail d WHERE d.subject=e.kisi
              AND e.id=(SELECT x.id FROM {S}filo_eposta x JOIN {S}person_detail y ON y.subject=x.kisi WHERE x.durum IN ('bekliyor','gonderiliyor') AND x.sonraki<=clock_timestamp() ORDER BY x.id FOR UPDATE OF x SKIP LOCKED LIMIT 1) RETURNING e.id,e.konu,e.metin,e.deneme,e.at,d.work_email AS adres""").fetchone()

    def _bitir(self, i, durum, dakika=0):
        with self.store.tx() as c: c.execute(f"UPDATE {S}filo_eposta SET durum=%s,sonraki=clock_timestamp()+make_interval(mins=>%s),gonderildi_at=CASE WHEN %s='gonderildi' THEN clock_timestamp() END WHERE id=%s", (durum, dakika, durum, i))

    def gonder(self):
        s = None
        try:
            while x := self._al():
                try:
                    if x['id'] not in self.giden:  # gitti ama yazılamadıysa yeniden gönderilmez, yalnız yazılır
                        if s is None: s = self.posta.ac()
                        s.send_message(self.posta.ileti(x['adres'], x['konu'], x['metin'], x['id'])); self.giden.add(x['id'])
                except Exception as e:
                    kayit.warning('Filo e-postası gönderilemedi: %s', type(e).__name__); self._bitir(x['id'], 'hata' if x['deneme'] >= DENEME else 'bekliyor', 10 * 2 ** x['deneme'])
                    if not isinstance(e, smtplib.SMTPRecipientsRefused): return  # sunucu ya da hesap sorunu: kalanlar sonraki kontrolde
                    continue
                self._bitir(x['id'], 'gonderildi'); self.giden.discard(x['id'])  # burada hata olursa ileti "gonderiliyor" kalır, 15 dakika sonra yalnız kaydı tamamlanır
        finally:
            if s is not None:
                try: s.quit()
                except Exception: pass
