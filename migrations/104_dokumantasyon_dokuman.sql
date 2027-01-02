-- EXA-16, 2. aşama: Dokümantasyon Yönetimi'nin doküman, sürüm, dosya ve onay kayıtları. Yeni tablo ve doküman tipine onay tanımı ekler; var olan kayıt değişmez.
-- onaylayanlar: kişi kimlikleri, seçim sırasıyla (DOC-K11, K38); boş olan tipte doküman onaya gönderilemez
ALTER TABLE aidexa_people.dokumantasyon_tip
 ADD COLUMN onay_tur varchar(10) NOT NULL DEFAULT 'Sıralı' CHECK(onay_tur IN ('Sıralı','Aynı anda','Karışık')), ADD COLUMN onaylayanlar varchar(128)[] NOT NULL DEFAULT '{}' CHECK(cardinality(onaylayanlar)<=20),
 ADD COLUMN onay_gun integer NOT NULL DEFAULT 5 CHECK(onay_gun BETWEEN 1 AND 90), ADD COLUMN surum integer NOT NULL DEFAULT 1;
-- Dosya parça parça, şifreli saklanır. Virüs taramasından geçmeyen dosya 'temiz' olmaz ve hiçbir dokümana bağlanamaz
CREATE TABLE aidexa_people.dokumantasyon_dosya (
 id uuid PRIMARY KEY, ad varchar(200) NOT NULL, uzanti varchar(5) NOT NULL, boyut bigint NOT NULL CHECK(boyut>0), parca integer NOT NULL CHECK(parca>0), durum varchar(11) NOT NULL DEFAULT 'yukleniyor' CHECK(durum IN ('yukleniyor','temiz')),
 kisi varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), tarama_at timestamptz, CHECK(durum<>'temiz' OR tarama_at IS NOT NULL)
);
CREATE INDEX dokumantasyon_dosya_kisi ON aidexa_people.dokumantasyon_dosya(kisi,at);
CREATE TABLE aidexa_people.dokumantasyon_dosya_parca (
 dosya uuid NOT NULL REFERENCES aidexa_people.dokumantasyon_dosya(id) ON DELETE CASCADE, sira integer NOT NULL CHECK(sira>=0), anahtar_no varchar(32) NOT NULL, veri bytea NOT NULL, PRIMARY KEY(dosya,sira)
);
-- ozel: yalnız bu kişiler görür; boşsa yetki dolaptan gelir (DOC-K13). gecer boşsa süresiz
CREATE TABLE aidexa_people.dokumantasyon_dokuman (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(20) NOT NULL UNIQUE, ad varchar(120) NOT NULL, tip bigint NOT NULL REFERENCES aidexa_people.dokumantasyon_tip(id), dolap bigint NOT NULL REFERENCES aidexa_people.dokumantasyon_dolap(id),
 klasor bigint NOT NULL REFERENCES aidexa_people.dokumantasyon_klasor(id), sorumlu varchar(128) NOT NULL, firma varchar(120) NOT NULL DEFAULT '', gecer date, hassas boolean NOT NULL DEFAULT false, ozel varchar(128)[] CHECK(ozel IS NULL OR cardinality(ozel)>0),
 arsiv_no varchar(40) UNIQUE, surum integer NOT NULL DEFAULT 1, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX dokumantasyon_dokuman_dolap ON aidexa_people.dokumantasyon_dokuman(dolap);
-- durum: calisma (kilitli), taslak, onay, yayin (yayınlayanı bekler), yayinda, eski, birakildi (saklanan eski taslak). Satır silinmez
-- onaylar: [{asil, asil_ad, unvan, son, yapan, yapan_ad, tarih}]; yapan boşsa onay bekler (DOC-K38, K40). deneme: kaçıncı kez onaya gönderildiği
CREATE TABLE aidexa_people.dokumantasyon_surum (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, dokuman bigint NOT NULL REFERENCES aidexa_people.dokumantasyon_dokuman(id), no integer NOT NULL CHECK(no>=0), durum varchar(9) NOT NULL CHECK(durum IN ('calisma','taslak','onay','yayin','yayinda','eski','birakildi')),
 dosya uuid NOT NULL REFERENCES aidexa_people.dokumantasyon_dosya(id), kisi varchar(128) NOT NULL, kisi_ad varchar(200) NOT NULL, tarih date NOT NULL, aciklama varchar(1000) NOT NULL DEFAULT '', gecer date, geri varchar(1000) NOT NULL DEFAULT '', serbest boolean NOT NULL DEFAULT false,
 onaylar jsonb NOT NULL DEFAULT '[]', onay_tur varchar(10) NOT NULL DEFAULT '', deneme integer NOT NULL DEFAULT 0, adim_tarih date, yayin_tarih date, yayinlayan_ad varchar(400) NOT NULL DEFAULT '', CHECK(durum NOT IN ('yayinda','eski') OR yayin_tarih IS NOT NULL)
);
CREATE INDEX dokumantasyon_surum_dokuman ON aidexa_people.dokumantasyon_surum(dokuman,id);
CREATE INDEX dokumantasyon_surum_dosya ON aidexa_people.dokumantasyon_surum(dosya);
CREATE UNIQUE INDEX dokumantasyon_surum_acik ON aidexa_people.dokumantasyon_surum(dokuman) WHERE durum IN ('calisma','taslak','onay','yayin');
CREATE UNIQUE INDEX dokumantasyon_surum_yayinda ON aidexa_people.dokumantasyon_surum(dokuman) WHERE durum='yayinda';
