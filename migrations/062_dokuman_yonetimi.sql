-- EXA-121: Dokuman Yonetimi ekraninin dosyalari. Yalniz ekleme: mevcut tablo, sutun ve kayit degismez.
-- Kategori, klasor, hedef kitle grubu, sablon ve talimat tanimlari 053'teki hr_record icindedir (aidexa_people/hr_records.py);
-- burada yalniz dosyanin kendisi durur. Dosya, adi ve gerekcesi 055'teki yontemle sifrelenir: 12 bayt nonce + sifreli metin + 16 bayt etiket.
-- Dosya degistirilmez ve silinmez: yeni surum yeni satirdir, hatali personel belgesi gerekcesiyle gecersiz kilinir.
-- Saklama suresi karari verilmedi; bu tablolarda sure alani ve kendiliginden silme yoktur.
CREATE TABLE aidexa_people.dokuman_dosya (
 id uuid PRIMARY KEY,
 yer varchar(10) NOT NULL CHECK(yer IN ('klasor','talimat','personel')),
 hedef uuid,                                                    -- klasor ya da talimat kaydi (hr_record); personel belgesinde bos
 subject varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 tur varchar(20), surum varchar(20) NOT NULL CHECK(surum ~ '^[0-9]+([.][0-9]+){0,2}$'),
 imza date, imza_tur varchar(40),
 kitle jsonb CHECK(kitle IS NULL OR jsonb_typeof(kitle)='array'), -- bos: tum personel
 okundu boolean NOT NULL DEFAULT false, sablon uuid,
 gecerli boolean NOT NULL DEFAULT true,
 bicim text NOT NULL CHECK(bicim IN ('application/pdf','image/jpeg','image/png')),
 boyut integer NOT NULL CHECK(boyut BETWEEN 1 AND 716800),
 anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
 veri bytea NOT NULL CHECK(octet_length(veri)=boyut+28),
 bilgi_anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
 bilgi bytea NOT NULL CHECK(octet_length(bilgi) BETWEEN 29 AND 8192),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_by varchar(128), updated_at timestamptz,
 CHECK((yer='personel')=(subject IS NOT NULL)), CHECK((yer='personel')=(hedef IS NULL)),
 CHECK(yer<>'personel' OR (tur IS NOT NULL AND imza IS NOT NULL AND imza_tur IS NOT NULL)), CHECK(gecerli OR yer='personel')
);
CREATE INDEX dokuman_dosya_hedef_idx ON aidexa_people.dokuman_dosya(hedef) WHERE hedef IS NOT NULL;
CREATE INDEX dokuman_dosya_subject_idx ON aidexa_people.dokuman_dosya(subject) WHERE subject IS NOT NULL;

-- Kim, hangi dosyayi, ne zaman acti ya da indirdi. Personel belgesi ayrica hassas_goruntuleme'ye yazilir. Uygulama yalniz ekler ve okur.
CREATE TABLE aidexa_people.dokuman_erisim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 dosya uuid NOT NULL REFERENCES aidexa_people.dokuman_dosya(id) ON DELETE RESTRICT,
 actor varchar(128) NOT NULL, islem varchar(10) NOT NULL CHECK(islem IN ('goruntule','indir')),
 at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX dokuman_erisim_dosya_idx ON aidexa_people.dokuman_erisim(dosya,id DESC);
