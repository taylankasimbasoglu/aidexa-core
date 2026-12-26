-- EXA-121: Personelin "Okudum, anladim" onayi ve ISG saglik gozetimi kayitlari. Yalniz ekleme: mevcut tablo, sutun ve kayit degismez.
-- Onay dosyaya (surume) verilir, geri alinmaz; uygulama yalniz ekler ve okur.
CREATE TABLE IF NOT EXISTS aidexa_people.dokuman_onay (
 dosya uuid NOT NULL REFERENCES aidexa_people.dokuman_dosya(id) ON DELETE RESTRICT,
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(dosya,subject)
);
CREATE INDEX IF NOT EXISTS dokuman_onay_subject_idx ON aidexa_people.dokuman_onay(subject);

-- Muayene kaydi ve rapor/test talebi saglik bilgisidir: tur, tarih, sonuc ve not 055'teki yontemle sifrelenir (12 bayt nonce + metin + 16 bayt etiket).
-- Teshis, olcum degeri ve rapor icerigi icin alan yoktur. Silinen kayit isaretlenir, satir kalir.
CREATE TABLE IF NOT EXISTS aidexa_people.isg_saglik (
 id uuid PRIMARY KEY,
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 tur varchar(10) NOT NULL CHECK(tur IN ('muayene','talep')),
 anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
 veri bytea NOT NULL CHECK(octet_length(veri) BETWEEN 29 AND 4096),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 silindi_at timestamptz
);
CREATE INDEX IF NOT EXISTS isg_saglik_subject_idx ON aidexa_people.isg_saglik(subject) WHERE silindi_at IS NULL;

-- Giris-Cikis: duzeltme talebi, fazla mesai talebi ve elle kayit icin istege bagli destekleyici belge. Dosya ve adi 055'teki yontemle sifrelenir; degismez, silinmez.
CREATE TABLE IF NOT EXISTS aidexa_people.giris_cikis_belge (
 id uuid PRIMARY KEY,
 tur varchar(12) NOT NULL CHECK(tur IN ('corrections','overtime','entries')), talep uuid NOT NULL,
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 bicim text NOT NULL CHECK(bicim IN ('application/pdf','image/jpeg','image/png')), boyut integer NOT NULL CHECK(boyut BETWEEN 1 AND 716800),
 anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
 ad bytea NOT NULL CHECK(octet_length(ad) BETWEEN 29 AND 1024), veri bytea NOT NULL CHECK(octet_length(veri)=boyut+28),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tur,talep)
);
