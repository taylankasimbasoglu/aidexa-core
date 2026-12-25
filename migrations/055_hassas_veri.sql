-- EXA-121 (kullanici onayi 25.12.2026): ucret, IBAN, TC kimlik no, saglik bilgisi ve ozluk belgeleri sifreli saklanir.
-- Yalniz ekleme: mevcut tablo, sutun ve kayit degismez. Idempotent.
-- Deger ve dosya uygulamada sifrelenir (AES-256-GCM); veritabani acik deger ve anahtar gormez.
-- veri = 12 bayt nonce + sifreli metin + 16 bayt etiket. anahtar_no yalniz anahtarin kimligidir.

-- Kullanilmis anahtarlarin kimligi: sunucudaki dosyada bunlardan biri eksikse yeni kayit yazilmaz.
CREATE TABLE IF NOT EXISTS aidexa_people.hassas_anahtar (
 anahtar_no char(16) PRIMARY KEY CHECK(anahtar_no ~ '^[0-9a-f]{16}$'),
 ilk_kullanim timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE IF NOT EXISTS aidexa_people.hassas_deger (
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 alan varchar(40) NOT NULL CHECK(alan ~ '^[a-z][a-z_]{1,39}$'),
 anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
 veri bytea NOT NULL CHECK(octet_length(veri) BETWEEN 29 AND 32768),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(subject,alan)
);

-- Belge degistirilmez; yenisi eklenir veya kayit silinir. Dosya adi da sifrelidir.
CREATE TABLE IF NOT EXISTS aidexa_people.hassas_belge (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 tur varchar(40) NOT NULL CHECK(tur ~ '^[a-z][a-z_]{1,39}$'),
 bicim text NOT NULL CHECK(bicim IN ('application/pdf','image/jpeg','image/png')),
 boyut integer NOT NULL CHECK(boyut BETWEEN 1 AND 716800),
 anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
 ad bytea NOT NULL CHECK(octet_length(ad) BETWEEN 29 AND 1024),
 veri bytea NOT NULL CHECK(octet_length(veri)=boyut+28),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS hassas_belge_subject_idx ON aidexa_people.hassas_belge(subject,created_at DESC);

-- Kim, kimin, hangi alanini, ne zaman goruntuledi. Uygulama hesabi yalniz ekler ve okur (migrate.py); deger yazilmaz.
-- Kisi kaydina yabanci anahtar yoktur: goruntuleme kaydi kisi kaydindan bagimsiz kalir.
CREATE TABLE IF NOT EXISTS aidexa_people.hassas_goruntuleme (
 id bigserial PRIMARY KEY, actor varchar(128) NOT NULL, subject varchar(128) NOT NULL,
 alan varchar(60) NOT NULL, kayit uuid, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS hassas_goruntuleme_subject_idx ON aidexa_people.hassas_goruntuleme(subject,id DESC);
