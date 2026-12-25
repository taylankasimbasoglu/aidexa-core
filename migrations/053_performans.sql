-- EXA-121 (kullanici karari 24.12.2026): Performans, Zimmet Paneli, DF Egitim Akademisi ve ISG ekranlarinin sunucuda karsiligi
-- olmayan kayitlari. Yalniz ekleme. Karsiligi olan kayitlar kendi tablosunda kalir (egitim ve yetkinlik katalogu, learning_record,
-- birim ve kisi tehlike sinifi); burada kopyalari tutulmaz.
-- data alaninin bicimi ve kurallari aidexa_people/hr_records.py icindedir; veritabani tur, kisi ve surum butunlugunu korur.
-- Saglik raporu, muayene ve test sonucu, belge dosyasi bu tabloya yazilmaz (tur listesinde yoktur).
CREATE TABLE aidexa_people.hr_record (
 id uuid PRIMARY KEY,
 kind varchar(24) NOT NULL CHECK(kind ~ '^[a-z0-9]{2,24}$'),
 subject varchar(128) REFERENCES aidexa_people.person(subject),
 sort integer NOT NULL DEFAULT 0 CHECK(sort BETWEEN 0 AND 100000),
 data jsonb NOT NULL CHECK(jsonb_typeof(data)='object'),
 version bigint NOT NULL DEFAULT 1,
 updated_by varchar(128) NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX hr_record_kind ON aidexa_people.hr_record(kind,sort,created_at,id);
CREATE INDEX hr_record_subject ON aidexa_people.hr_record(subject) WHERE subject IS NOT NULL;
-- Ekranlardaki "son degisiklikler" listesi: yapan ve zaman sunucudan gelir. Denetim kaydi ayrica aidexa_people.audit icindedir.
CREATE TABLE aidexa_people.hr_record_log (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, area varchar(16) NOT NULL, actor varchar(128) NOT NULL,
 topic varchar(60) NOT NULL DEFAULT '', summary varchar(300) NOT NULL CHECK(summary<>''),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX hr_record_log_area ON aidexa_people.hr_record_log(area,id DESC);
-- Prototipin uc sabit hedef kategorisi (kime uygulanacagi secilir); ornek kayit degildir, ekrandan degistirilebilir.
INSERT INTO aidexa_people.hr_record(id,kind,sort,data,updated_by) VALUES
 (gen_random_uuid(),'hkategori',1,'{"ad":"Tüm çalışanlar","tur":"all","aktif":true}','system'),
 (gen_random_uuid(),'hkategori',2,'{"ad":"Lokasyon","tur":"yer","aktif":true}','system'),
 (gen_random_uuid(),'hkategori',3,'{"ad":"Birim","tur":"birim","aktif":true}','system');
