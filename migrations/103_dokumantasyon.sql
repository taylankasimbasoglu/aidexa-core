-- EXA-16 (DOC-K15…K45), 1. aşama: Dokümantasyon Yönetimi'nin oda, dolap, klasör, yetki ve talep kayıtları. Yalnız yeni tablo ekler; var olan tablo ve veri değişmez.
-- Hazır gelen tek kayıt doküman tipleridir. Kişi, birim, oda ve dolap yazılmaz.
CREATE TABLE aidexa_people.dokumantasyon_ayar (
 anahtar varchar(40) PRIMARY KEY, deger jsonb NOT NULL, updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.dokumantasyon_tip (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(80) NOT NULL, ad_anahtar varchar(80) NOT NULL UNIQUE, kod varchar(4) NOT NULL UNIQUE CHECK(kod ~ '^[A-ZÇĞİÖŞÜ]{2,4}$'),
 kalite boolean NOT NULL DEFAULT false, simge varchar(40) NOT NULL DEFAULT 'dokuman-sablon', sira integer NOT NULL DEFAULT 0, aktif boolean NOT NULL DEFAULT true
);
INSERT INTO aidexa_people.dokumantasyon_tip(ad,ad_anahtar,kod,kalite,simge,sira) VALUES
 ('Prosedür','prosedür','PRO',true,'dokuman-kalite',10),('Talimat','talimat','TAL',true,'dokuman-kalite',20),('Kalite El Kitabı','kalite el kitabı','KEK',true,'dokuman-kalite',30),
 ('Form tasarımı','form tasarımı','FRM',true,'dokuman-kalite',40),('İş akışı','iş akışı','AKS',true,'dokuman-kalite',50),('Ürün planı','ürün planı','PLN',true,'dokuman-kalite',60),
 ('Sözleşme','sözleşme','SOZ',false,'dokuman-sozlesme',70),('İhale dosyası','ihale dosyası','IHA',false,'dokuman-sablon',80),('Tedarikçi fiyatı','tedarikçi fiyatı','FIY',false,'dokuman-firma',90),
 ('Sunum','sunum','SUN',false,'dokuman-sablon',100),('Duyuru','duyuru','DUY',false,'dokuman-yayin',110),('Sirküler','sirküler','SIR',false,'dokuman-sablon',120),
 ('Teknik çizim','teknik çizim','CIZ',false,'dokuman-sablon',130),('Teknik bilgi','teknik bilgi','TEK',false,'dokuman-sablon',140),('Toplantı notu','toplantı notu','TOP',false,'dokuman-sablon',150),
 ('Yazışma','yazışma','YAZ',false,'dokuman-sablon',160);
CREATE TABLE aidexa_people.dokumantasyon_oda (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(120) NOT NULL, ad_anahtar varchar(120) NOT NULL UNIQUE, aciklama varchar(300) NOT NULL DEFAULT '', at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.dokumantasyon_dolap (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, oda bigint NOT NULL REFERENCES aidexa_people.dokumantasyon_oda(id), birim uuid NOT NULL REFERENCES aidexa_people.units(id), ad varchar(120) NOT NULL, ad_anahtar varchar(120) NOT NULL,
 tipler bigint[] NOT NULL CHECK(cardinality(tipler) BETWEEN 1 AND 200), surum integer NOT NULL DEFAULT 1, at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(birim,ad_anahtar)
);
CREATE INDEX dokumantasyon_dolap_oda ON aidexa_people.dokumantasyon_dolap(oda);
CREATE TABLE aidexa_people.dokumantasyon_klasor (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, dolap bigint NOT NULL REFERENCES aidexa_people.dokumantasyon_dolap(id), ad varchar(120) NOT NULL, ad_anahtar varchar(120) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(dolap,ad_anahtar)
);
-- Yetki değişince satır silinir; eskisi hareket kaydında kalır
CREATE TABLE aidexa_people.dokumantasyon_yetki (
 dolap bigint NOT NULL REFERENCES aidexa_people.dokumantasyon_dolap(id), kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, duzey varchar(3) NOT NULL CHECK(duzey IN ('oku','tam')), PRIMARY KEY(dolap,kisi)
);
CREATE INDEX dokumantasyon_yetki_kisi ON aidexa_people.dokumantasyon_yetki(kisi);
-- Birim başına dolap ve oda talep edebilen tek personel (DOC-K32, K36)
CREATE TABLE aidexa_people.dokumantasyon_talepci (
 birim uuid PRIMARY KEY REFERENCES aidexa_people.units(id) ON DELETE CASCADE, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, veren varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- onaylar: [{asil, asil_ad, unvan, yapan, yapan_ad, tarih}]; vekil onaylarsa iki ad da yazılır (DOC-K40)
CREATE TABLE aidexa_people.dokumantasyon_talep (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id), kisi varchar(128) NOT NULL, kisi_ad varchar(200) NOT NULL, tur varchar(5) NOT NULL CHECK(tur IN ('Dolap','Oda')),
 ad varchar(120) NOT NULL, neden varchar(1000) NOT NULL, durum varchar(6) NOT NULL DEFAULT 'birim' CHECK(durum IN ('birim','gm','dy','acildi','ret')), onaylar jsonb NOT NULL DEFAULT '[]',
 ret_neden varchar(1000) NOT NULL DEFAULT '', ret_ad varchar(400) NOT NULL DEFAULT '', tarih date NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), CHECK(durum<>'ret' OR ret_neden<>'')
);
CREATE INDEX dokumantasyon_talep_birim ON aidexa_people.dokumantasyon_talep(birim);
CREATE INDEX dokumantasyon_talep_acik ON aidexa_people.dokumantasyon_talep(durum) WHERE durum IN ('birim','gm','dy');
CREATE TABLE aidexa_people.dokumantasyon_hareket (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, at timestamptz NOT NULL DEFAULT clock_timestamp(), konu varchar(12) NOT NULL, kayit varchar(64) NOT NULL, islem varchar(2000) NOT NULL, kim varchar(400) NOT NULL, kisi varchar(128) NOT NULL
);
CREATE INDEX dokumantasyon_hareket_kayit ON aidexa_people.dokumantasyon_hareket(konu,kayit,id);
CREATE TABLE aidexa_people.dokumantasyon_bildirim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, anahtar varchar(160) NOT NULL, baslik varchar(200) NOT NULL, metin varchar(1000) NOT NULL DEFAULT '',
 ekran varchar(12) NOT NULL, acil boolean NOT NULL DEFAULT false, at timestamptz NOT NULL DEFAULT clock_timestamp(), okundu_at timestamptz, UNIQUE(kisi,anahtar)
);
CREATE INDEX dokumantasyon_bildirim_acik ON aidexa_people.dokumantasyon_bildirim(kisi) WHERE okundu_at IS NULL;
-- Aynı istek ikinci kez gelirse yeniden yapılmaz, ilk sonucu döner
CREATE TABLE aidexa_people.dokumantasyon_islem (
 id uuid PRIMARY KEY, kisi varchar(128) NOT NULL, ad varchar(30) NOT NULL, sonuc jsonb NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
