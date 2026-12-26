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
