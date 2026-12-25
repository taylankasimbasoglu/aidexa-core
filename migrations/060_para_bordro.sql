-- EXA-121 (kullanici karari: Insan Kaynaklari modulunun butun ekranlari gercek veritabaninda):
-- Bordro ve Puantaj, Personel Borclari, Harcama ve Avans. Yalniz ekleme: mevcut tablo, sutun ve kayit degismez.
-- Kisiye ait tutar ve gerekce uygulamada AES-256-GCM ile sifrelenir (055 ile ayni anahtar); veritabani acik deger gormez.

-- Kural ve tanimlar (kisisel veri yok): borc turu, harcama kategorisi, bordro kalemi, puantaj kodu, katsayi, donem...
CREATE TABLE aidexa_people.para_tanim (
 ekran text NOT NULL CHECK(ekran IN ('borc','harcama','bordro')), tur varchar(20) NOT NULL CHECK(tur ~ '^[a-z]{2,20}$'),
 id varchar(40) NOT NULL CHECK(id ~ '^[A-Za-z0-9-]{1,40}$'), sira integer NOT NULL DEFAULT 0,
 veri jsonb NOT NULL CHECK(jsonb_typeof(veri)='object'), version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(ekran,tur,id)
);
-- Kisiye ait para kayitlari. veri: sifreli JSON (tutar, gerekce, taksitler). acik=false: kapanmis kayit; silinmez.
-- donem yalniz 'bordro' satirinda doludur (YYYY-AA); 'ucret' satirinda gecerlilik tarihi baslar sutunundadir.
CREATE TABLE aidexa_people.para_kayit (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 tur text NOT NULL CHECK(tur IN ('plan','kalem','harcama','avans','ucret','bordro')), acik boolean NOT NULL DEFAULT true,
 donem char(7) CHECK(donem ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'), baslar date,
 anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
 veri bytea NOT NULL CHECK(octet_length(veri) BETWEEN 29 AND 65536), version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK((tur='bordro')=(donem IS NOT NULL)), CHECK((tur='ucret')=(baslar IS NOT NULL))
);
CREATE INDEX para_kayit_tur ON aidexa_people.para_kayit(tur,acik,updated_at DESC);
CREATE INDEX para_kayit_subject ON aidexa_people.para_kayit(subject,tur);
CREATE UNIQUE INDEX para_kayit_bordro ON aidexa_people.para_kayit(subject,donem) WHERE tur='bordro';
CREATE UNIQUE INDEX para_kayit_ucret ON aidexa_people.para_kayit(subject,baslar) WHERE tur='ucret';
-- Puantaj izin, tatil ve onayli fazla mesai kayitlarindan hesaplanir; burada yalniz elle degistirilen gunler ve onaylar tutulur.
CREATE TABLE aidexa_people.puantaj_gun (
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, gun date NOT NULL,
 kod varchar(40) NOT NULL, dakika smallint NOT NULL DEFAULT 0 CHECK(dakika BETWEEN 0 AND 1440),
 actor varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(subject,gun)
);
CREATE TABLE aidexa_people.puantaj_onay (
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 donem char(7) NOT NULL CHECK(donem ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
 actor varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(subject,donem)
);
-- Ekrandaki "Son degisiklikler". Tutar ve kisi adi yazilmaz; ad kimlikten okunur. Uygulama hesabi yalniz ekler ve okur.
CREATE TABLE aidexa_people.para_log (
 id bigserial PRIMARY KEY, ekran text NOT NULL CHECK(ekran IN ('borc','harcama','bordro','butce')), actor varchar(128) NOT NULL,
 subject varchar(128), islem varchar(300) NOT NULL CHECK(islem<>''), created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX para_log_ekran ON aidexa_people.para_log(ekran,id DESC);

-- Prototipteki baslangic tanimlari. Ornek kisi, plan, ucret, donem ve kidem tavani eklenmez.
-- Tutarlar kurustur. Degerler yasal deger degildir; IK ekrandan degistirir.
INSERT INTO aidexa_people.para_tanim(ekran,tur,id,sira,veri) VALUES
('borc','tur','avans',1,'{"ad":"Avans","yon":"borc","yontem":"bordro","azami":25,"limit":3000000,"maxT":6,"mahsup":"oto","belge":true,"aktif":true,"sistem":true}'),
('borc','tur','zimmet',2,'{"ad":"Zimmet bedeli","yon":"borc","yontem":"bordro","azami":25,"limit":2000000,"maxT":3,"mahsup":"onay","belge":true,"aktif":true,"sistem":true}'),
('borc','tur','fazla',3,'{"ad":"Fazla ödeme","yon":"borc","yontem":"bordro","azami":25,"limit":1000000,"maxT":3,"mahsup":"oto","belge":false,"aktif":true,"sistem":true}'),
('borc','tur','harcama',4,'{"ad":"Harcama iadesi","yon":"alacak","yontem":"elle","azami":null,"limit":2000000,"maxT":1,"mahsup":"oto","belge":true,"aktif":true,"sistem":true}'),
('borc','tur','mesai',5,'{"ad":"Mesai ödemesi","yon":"alacak","yontem":"bordro","azami":null,"limit":2000000,"maxT":1,"mahsup":"oto","belge":false,"aktif":true,"sistem":true}'),
('harcama','kategori','1',1,'{"ad":"Yol / akaryakıt","limit":null,"ltur":"Limitsiz","fis":50000,"kural":"her","bk":false,"ek":"Yol güzergâhı","aktif":true}'),
('harcama','kategori','2',2,'{"ad":"Yemek","limit":45000,"ltur":"Kişi başı günlük","fis":50000,"kural":"her","bk":false,"ek":"","aktif":true}'),
('harcama','kategori','3',3,'{"ad":"Konaklama","limit":250000,"ltur":"Gecelik","fis":50000,"kural":"her","bk":false,"ek":"Fatura","aktif":true}'),
('harcama','kategori','4',4,'{"ad":"Malzeme","limit":null,"ltur":"Limitsiz","fis":50000,"kural":"her","bk":true,"ek":"","aktif":true}'),
('harcama','kategori','5',5,'{"ad":"Haberleşme / baskı","limit":null,"ltur":"Limitsiz","fis":50000,"kural":"her","bk":false,"ek":"Teklif ya da fatura","aktif":true}'),
('harcama','kategori','6',6,'{"ad":"Bağışçı ağırlama","limit":150000,"ltur":"Etkinlik başı","fis":50000,"kural":"her","bk":false,"ek":"Davetli listesi","aktif":true}'),
('harcama','cfg','genel',1,'{"maxTutar":3000000,"maxTaksit":6,"maxAylik":600000,"kesintiOran":25,"ilkAy":1,"acikAvans":true,"istisna":"İK Yöneticisi onayı ve yazılı gerekçe","minAsim":20,"fisUyari":"{esik} üzeri harcamada fiş zorunludur.","asimUyari":"Kategori limiti ({limit}) aşıldı. Açıklamaya aşım nedenini en az {min} karakterle yazın.","hAkis":"Harcama · birim amiri → Muhasebe","aAkis":"Avans · birim amiri → İK → Muhasebe"}'),
('bordro','kalem','k1',1,'{"kod":"BRT","ad":"Brüt ücret","tur":"ek","vergi":true,"sgk":true,"tutar":0,"aktif":true,"sistem":true}'),
('bordro','kalem','k2',2,'{"kod":"FMO","ad":"Fazla mesai ödemesi","tur":"ek","vergi":true,"sgk":true,"tutar":0,"aktif":true,"sistem":true}'),
('bordro','kalem','k3',3,'{"kod":"AVK","ad":"Avans taksiti kesintisi","tur":"kesinti","vergi":false,"sgk":false,"tutar":0,"aktif":true,"sistem":true}'),
('bordro','kalem','k4',4,'{"kod":"SGK","ad":"SGK işçi payı","tur":"kesinti","vergi":true,"sgk":true,"tutar":0,"aktif":true,"sistem":true}'),
('bordro','kalem','k5',5,'{"kod":"GVK","ad":"Gelir vergisi","tur":"kesinti","vergi":true,"sgk":false,"tutar":0,"aktif":true,"sistem":true}'),
('bordro','kod','C',1,'{"harf":"Ç","ad":"Çalıştı","ucretli":true,"kat":"","kalem":"k1","renk":"C","aktif":true,"sistem":true}'),
('bordro','kod','I',2,'{"harf":"İ","ad":"İzin","ucretli":true,"kat":"","kalem":"","renk":"I","aktif":true,"sistem":true}'),
('bordro','kod','R',3,'{"harf":"R","ad":"Raporlu","ucretli":false,"kat":"","kalem":"","renk":"R","aktif":true,"sistem":true}'),
('bordro','kod','M',4,'{"harf":"M","ad":"Fazla mesai","ucretli":true,"kat":"fm","kalem":"k2","renk":"M","aktif":true,"sistem":true}'),
('bordro','kod','H',5,'{"harf":"H","ad":"Hafta sonu","ucretli":true,"kat":"","kalem":"","renk":"H","aktif":true,"sistem":true}'),
('bordro','kod','P',6,'{"harf":"·","ad":"Planlı gün","ucretli":false,"kat":"","kalem":"","renk":"P","aktif":true,"sistem":true}'),
('bordro','kat','fm',1,'{"ad":"Fazla mesai (hafta içi)","deger":1.5}'),
('bordro','kat','hs',2,'{"ad":"Hafta sonu çalışması","deger":2}'),
('bordro','kat','rt',3,'{"ad":"Resmî tatil çalışması","deger":2}'),
('bordro','par','genel',1,'{"kes":25,"bolen":225}');
