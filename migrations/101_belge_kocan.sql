-- EXA-114 (K-04…K-07, K-27, K-29, K-47, K-48, K-96, K-98 1. aşama): Belge Koçan Yönetimi, tanımlar ve stok. Yalnız ekleme; mevcut tablo ve kayıt değişmez.
-- Kişi, birim ve unvan İnsan Kaynakları kaydıdır; burada yalnız kimlikleri durur (A-283). Hiçbir koçan kaydı silinmez.
CREATE TABLE aidexa_people.bky_tur (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(120) NOT NULL CHECK(btrim(ad)<>''), ad_anahtar varchar(250) NOT NULL UNIQUE,
 sahip uuid REFERENCES aidexa_people.units(id), bicim varchar(4) NOT NULL CHECK(bicim IN ('Cilt','A4')), nusha varchar(12) NOT NULL CHECK(nusha IN ('Asıl + koçan','3 nüsha','Asıl + Suret')),
 adet integer NOT NULL CHECK(adet BETWEEN 1 AND 10000), aktif boolean NOT NULL DEFAULT true
);
-- Sahibi olan müdürlük kurulumda ekrandan seçilir: birim kimliği kurulumdan kuruluma değişir
INSERT INTO aidexa_people.bky_tur(ad,ad_anahtar,bicim,nusha,adet) VALUES
 ('Gider Makbuzu','gider makbuzu','Cilt','Asıl + koçan',50), ('Gider Pusulası','gider pusulasi','Cilt','Asıl + koçan',50), ('Dernek Gelirleri Alındı Belgesi','dernek gelirleri alindi belgesi','Cilt','3 nüsha',50),
 ('Gider Makbuzu A4','gider makbuzu a4','A4','Asıl + Suret',500), ('Ayni Yardım Teslim Belgesi','ayni yardim teslim belgesi','A4','Asıl + Suret',500), ('Ayni Bağış Alındı Belgesi','ayni bagis alindi belgesi','A4','Asıl + Suret',500);
CREATE TABLE aidexa_people.bky_tur_birim (
 tur integer NOT NULL REFERENCES aidexa_people.bky_tur(id), birim uuid NOT NULL REFERENCES aidexa_people.units(id), PRIMARY KEY(tur,birim)
);
CREATE TABLE aidexa_people.bky_depo (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(120) NOT NULL CHECK(btrim(ad)<>''), ad_anahtar varchar(250) NOT NULL UNIQUE, birim uuid NOT NULL REFERENCES aidexa_people.units(id),
 sorumlu varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, sorumlu2 varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, aktif boolean NOT NULL DEFAULT true
);
CREATE UNIQUE INDEX bky_depo_birim ON aidexa_people.bky_depo(birim) WHERE aktif;
-- Bir kişi birden çok birimde görevli olabilir (K-79); ekranda hangisiyle çalıştığını seçer
CREATE TABLE aidexa_people.bky_rol (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 rol varchar(8) NOT NULL CHECK(rol IN ('gm.by','gm.mud','gm.alt','gm.den','gm.adm','sube.sby','sube.bm','sube.sm','sube.alt','tem.bs','tem.tm','tem.alt')),
 birim uuid NOT NULL REFERENCES aidexa_people.units(id), updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(kisi,rol,birim)
);
CREATE TABLE aidexa_people.bky_ayar (
 anahtar varchar(20) PRIMARY KEY CHECK(anahtar IN ('yetki','asgari','harf')), deger jsonb NOT NULL, updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- Numara: harf + GGAAYY + yıl içinde artan dört hane; yıl başında 0001'e döner (K-29). kod sabittir, yazılan harf ayardır
-- S stok girişi, R talep, T transfer, Z zimmet transfer tutanağı, İ iade, İZ zimmet iade tutanağı
CREATE TABLE aidexa_people.bky_sayac (
 kod varchar(2) NOT NULL CHECK(kod IN ('T','Z','İ','S','R','İZ')), yil integer NOT NULL CHECK(yil BETWEEN 2020 AND 2999), son integer NOT NULL CHECK(son>=0), PRIMARY KEY(kod,yil)
);
CREATE TABLE aidexa_people.bky_giris (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(20) NOT NULL UNIQUE, depo integer NOT NULL REFERENCES aidexa_people.bky_depo(id), karar_no varchar(60) NOT NULL DEFAULT '', karar_tarih date,
 devir boolean NOT NULL DEFAULT false, tarih date NOT NULL, kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(devir OR (karar_no<>'' AND karar_tarih IS NOT NULL))
);
-- Bir satır bir koçan ya da bir pakettir. depo: durduğu ya da çıktığı depo; zimmet_birim doluysa zimmetlidir
CREATE TABLE aidexa_people.bky_kocan (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tur integer NOT NULL REFERENCES aidexa_people.bky_tur(id), seri varchar(10) NOT NULL DEFAULT '', ilk bigint NOT NULL CHECK(ilk>0), son bigint NOT NULL, hane smallint NOT NULL CHECK(hane BETWEEN 1 AND 15),
 giris bigint NOT NULL REFERENCES aidexa_people.bky_giris(id), depo integer NOT NULL REFERENCES aidexa_people.bky_depo(id), durum varchar(6) NOT NULL DEFAULT 'Stokta' CHECK(durum IN ('Stokta','Aktif','Pasif','İptal','Zayi')), kalan integer NOT NULL,
 zimmet_birim uuid REFERENCES aidexa_people.units(id), zimmet_kisi varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, zimmet_tarih date,
 UNIQUE(tur,seri,ilk), CHECK(son>=ilk), CHECK(kalan BETWEEN 0 AND son-ilk+1), CHECK((durum='Stokta')=(zimmet_birim IS NULL)), CHECK(durum<>'Stokta' OR kalan=son-ilk+1)
);
CREATE INDEX bky_kocan_depo ON aidexa_people.bky_kocan(depo); CREATE INDEX bky_kocan_zimmet ON aidexa_people.bky_kocan(zimmet_birim) WHERE zimmet_birim IS NOT NULL;
CREATE TABLE aidexa_people.bky_hareket (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, at timestamptz NOT NULL DEFAULT clock_timestamp(), tur varchar(20) NOT NULL, kayit varchar(60) NOT NULL, islem varchar(1500) NOT NULL, birim uuid REFERENCES aidexa_people.units(id), kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL
);
CREATE TABLE aidexa_people.bky_bildirim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, anahtar varchar(160) NOT NULL, baslik varchar(200) NOT NULL, metin varchar(1000) NOT NULL DEFAULT '',
 ekran varchar(40) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), okundu_at timestamptz, UNIQUE(kisi,anahtar)
);
CREATE INDEX bky_bildirim_okunmamis ON aidexa_people.bky_bildirim(kisi) WHERE okundu_at IS NULL;
-- Aynı istek ikinci kez gelirse yeniden yapılmaz, ilk sonuç döner
CREATE TABLE aidexa_people.bky_islem (id uuid PRIMARY KEY, kisi varchar(128) NOT NULL, ad varchar(20) NOT NULL, sonuc jsonb NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp());
