-- EXA-121 (kullanici karari: Insan Kaynaklari modulunun butun ekranlari gercek veritabaninda): IK Butcesi.
-- Yalniz ekleme. Kisisel veri yoktur; tutarlar tam liradir. Degisiklik kaydi 060'taki para_log tablosundadir (ekran='butce').
-- Gerceklesen tutar saklanmaz: Bordro ve Puantaj ekraninda hazirlanan donemlerden okunur.
CREATE TABLE aidexa_people.butce_plan (
 yil smallint PRIMARY KEY CHECK(yil BETWEEN 2020 AND 2100), durum text NOT NULL DEFAULT 'taslak' CHECK(durum IN ('taslak','onayli')),
 veri jsonb NOT NULL CHECK(jsonb_typeof(veri)='object'), version bigint NOT NULL DEFAULT 1 CHECK(version>0), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.butce_revizyon (
 yil smallint NOT NULL REFERENCES aidexa_people.butce_plan(yil) ON DELETE RESTRICT, sira integer NOT NULL CHECK(sira>0),
 durum text NOT NULL DEFAULT 'bekliyor' CHECK(durum IN ('bekliyor','onaylandi','reddedildi','geri')),
 veri jsonb NOT NULL CHECK(jsonb_typeof(veri)='object'), created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0), PRIMARY KEY(yil,sira)
);
