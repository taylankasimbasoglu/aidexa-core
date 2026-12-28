-- EXA-109 (kullanici karari 28.12.2026): bicimli not, gorev dosyalari ve hesapta saklanan gorunum secimleri. Yalniz ekleme; hicbir kayit silinmez.
-- not_bicim: notun bicimi, HTML degil dugum listesidir (aidexa_people/gorevler/kurallar.py denetler). Duz yazisi description alaninda durmaya devam eder.
ALTER TABLE aidexa_people.staff_task ADD COLUMN not_bicim jsonb CHECK(not_bicim IS NULL OR jsonb_typeof(not_bicim)='array');

-- Gorevin dosyalari: 062'deki yontemle sifrelenir (12 bayt nonce + sifreli metin + 16 bayt etiket), ad da sifrelidir. baglanti: dosya yerine internet adresi.
-- Kaldirilan dosya silinmez, yalniz listeden cikar.
CREATE TABLE aidexa_people.gorev_dosya (
 id uuid PRIMARY KEY, gorev uuid NOT NULL REFERENCES aidexa_people.staff_task(id) ON DELETE CASCADE,
 baglanti varchar(500), bicim text CHECK(bicim IN ('application/pdf','image/jpeg','image/png')), boyut integer CHECK(boyut BETWEEN 1 AND 716800),
 anahtar_no char(16) REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT, veri bytea CHECK(octet_length(veri)=boyut+28),
 ad_anahtar_no char(16) REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT, ad bytea CHECK(octet_length(ad) BETWEEN 29 AND 1024),
 ekleyen varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 kaldirildi_at timestamptz, kaldiran varchar(128),
 CHECK(CASE WHEN baglanti IS NULL THEN num_nulls(bicim,boyut,anahtar_no,veri,ad_anahtar_no,ad)=0 ELSE num_nonnulls(bicim,boyut,anahtar_no,veri,ad_anahtar_no,ad)=0 END)
);
CREATE INDEX gorev_dosya_gorev ON aidexa_people.gorev_dosya(gorev,created_at) WHERE kaldirildi_at IS NULL;

-- Kisinin gorunum secimleri, son kullanilanlari ve sabitledigi listeler; yalniz kendisi okur ve yazar.
CREATE TABLE aidexa_people.gorev_tercih (
 kisi varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 veri jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(veri)='object'), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

-- 080'deki gecmis yazicisi, tek fark: bicimli notun metni de gecmise yazilmaz, yalniz degistigi yazilir.
CREATE OR REPLACE FUNCTION aidexa_people.gorev_gecmis_yaz() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE d jsonb := '{}'; k text; o jsonb; n jsonb; olay_ text; r record;
BEGIN
 IF TG_OP='DELETE' THEN r := OLD; olay_ := 'kayit_silindi'; d := jsonb_build_object('title',jsonb_build_array(OLD.title,NULL),'status',jsonb_build_array(OLD.status,NULL));
 ELSIF TG_OP='INSERT' THEN r := NEW; olay_ := 'olusturuldu'; d := jsonb_build_object('assignee',jsonb_build_array(NULL,NEW.assignee),'due',jsonb_build_array(NULL,NEW.due));
 ELSE
  r := NEW; o := to_jsonb(OLD); n := to_jsonb(NEW);
  FOR k IN SELECT jsonb_object_keys(n) LOOP
   CONTINUE WHEN k IN ('version','updated_at','onceki_durum','tamamlandi_at','donus_kim','donus_gerekce') OR o->k IS NOT DISTINCT FROM n->k;
   d := d||jsonb_build_object(k,CASE WHEN k IN ('description','note','not_bicim') THEN 'true'::jsonb ELSE jsonb_build_array(o->k,n->k) END);
  END LOOP;
  IF d='{}' THEN RETURN NULL; END IF;
  olay_ := COALESCE(NULLIF(current_setting('aidexa.gorev_olay',true),''),CASE WHEN d ? 'status' THEN 'durum' ELSE 'degisti' END);
 END IF;
 INSERT INTO aidexa_people.gorev_gecmis(gorev,kim,olay,degisen,aciklama)
  VALUES(r.id,COALESCE(NULLIF(current_setting('aidexa.gorev_kim',true),''),CASE WHEN TG_OP='INSERT' THEN r.creator END),olay_,d,left(COALESCE(current_setting('aidexa.gorev_aciklama',true),''),500));
 RETURN NULL;
END $$;
