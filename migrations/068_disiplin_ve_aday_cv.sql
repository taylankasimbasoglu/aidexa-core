-- EXA-121 (kullanici karari 26.12.2026): disiplin kaydi ve aday ozgecmis dosyasi. Yalniz ekleme; ikisi de uygulamada sifrelenir (hassas.py).
-- Sifreleme anahtari yoksa kayit yazilmaz ve okunmaz. Icerik, dosya adi ve gerekce acik metin olarak hicbir yerde durmaz.
CREATE TABLE aidexa_people.disiplin_kayit (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
 veri bytea NOT NULL CHECK(octet_length(veri) BETWEEN 29 AND 32768),
 ek_bicim text CHECK(ek_bicim IN ('application/pdf','image/jpeg','image/png')), ek_boyut integer CHECK(ek_boyut BETWEEN 1 AND 716800),
 ek_veri bytea CHECK(octet_length(ek_veri)=ek_boyut+28),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK((ek_bicim IS NULL)=(ek_veri IS NULL) AND (ek_boyut IS NULL)=(ek_veri IS NULL))
);
CREATE INDEX disiplin_kayit_subject ON aidexa_people.disiplin_kayit(subject,created_at DESC);

-- Aday silinince ozgecmisi de silinir (KVKK: geride adayla ilgili bilgi kalmaz).
CREATE TABLE aidexa_people.candidate_cv (
 candidate_id uuid PRIMARY KEY REFERENCES aidexa_people.candidate(id) ON DELETE CASCADE,
 bicim text NOT NULL CHECK(bicim IN ('application/pdf','image/jpeg','image/png')), boyut integer NOT NULL CHECK(boyut BETWEEN 1 AND 716800),
 anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
 ad bytea NOT NULL CHECK(octet_length(ad) BETWEEN 29 AND 1024), veri bytea NOT NULL CHECK(octet_length(veri)=boyut+28),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
