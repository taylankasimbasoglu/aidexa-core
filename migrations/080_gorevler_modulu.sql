-- EXA-109 / GRV-K01..K20 (kullanici karari 28.12.2026): Gorevler modulu veri modeli. Yalniz ekleme; hicbir kayit silinmez.
-- Eski gorevler ayni tabloda kalir. Eski durum ve oncelik degerleri gecerliligini korur; yeni degerler eklenir.
-- Durum: new Baslatilmadi, doing Devam ediyor, blocked Takili, review Onay bekliyor, done Tamamlandi, cancelled Cop kutusu.
-- Oncelik: critical Kritik, urgent ve high (eski "Yuksek oncelik") Acil, normal Normal, low Dusuk.
ALTER TABLE aidexa_people.staff_task DROP CONSTRAINT staff_task_status_check;
ALTER TABLE aidexa_people.staff_task ADD CONSTRAINT staff_task_status_check CHECK(status IN ('new','doing','blocked','review','done','cancelled'));
ALTER TABLE aidexa_people.staff_task DROP CONSTRAINT staff_task_priority_check;
ALTER TABLE aidexa_people.staff_task ADD CONSTRAINT staff_task_priority_check CHECK(priority IN ('low','normal','high','urgent','critical'));

CREATE TABLE aidexa_people.gorev_ekip (
 id uuid PRIMARY KEY, ad varchar(80) NOT NULL CHECK(ad<>''), birim uuid REFERENCES aidexa_people.units(id) ON DELETE SET NULL,
 aktif boolean NOT NULL DEFAULT true, version integer NOT NULL DEFAULT 1, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- sahip: ekip amiri. Ozel izinlerde goruntuleme uyelikle gelir; yorum ve duzenleme ayri secilir.
CREATE TABLE aidexa_people.gorev_ekip_uye (
 ekip uuid NOT NULL REFERENCES aidexa_people.gorev_ekip(id) ON DELETE CASCADE,
 kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 rol text NOT NULL CHECK(rol IN ('sahip','icerik','salt','ozel')), duzenle boolean NOT NULL DEFAULT false,
 PRIMARY KEY(ekip,kisi)
);
CREATE INDEX gorev_ekip_uye_kisi ON aidexa_people.gorev_ekip_uye(kisi);

-- atayan: gorevi veren kisi; geri cevrilen gorev ona doner ve tamamlama onayini o verir. Gorev baska birime yeniden verilirse
-- yeni veren olur. creator kaydi ilk acandir, degismez.
-- gorunurluk: 'ozel' yalniz sorumlu, veren, izleyenler. Eski kayitlar bugunku gibi iki kisiye gorunur kalsin diye varsayilan 'ozel'dir.
ALTER TABLE aidexa_people.staff_task
 ADD COLUMN atayan varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 ADD COLUMN birim uuid REFERENCES aidexa_people.units(id) ON DELETE SET NULL,
 ADD COLUMN modul varchar(60) NOT NULL DEFAULT '',
 ADD COLUMN ekip uuid REFERENCES aidexa_people.gorev_ekip(id) ON DELETE SET NULL,
 ADD COLUMN kaynak uuid REFERENCES aidexa_people.units(id) ON DELETE SET NULL,
 ADD COLUMN bagli_kayit varchar(60) NOT NULL DEFAULT '',
 ADD COLUMN once_bitmeli uuid REFERENCES aidexa_people.staff_task(id) ON DELETE SET NULL,
 ADD COLUMN baslangic date, ADD COLUMN saat time, ADD COLUMN bitis_saati time,
 ADD COLUMN etiketler text[] NOT NULL DEFAULT '{}' CHECK(cardinality(etiketler)<=20),
 ADD COLUMN acil_is boolean NOT NULL DEFAULT false,
 ADD COLUMN gorunurluk text NOT NULL DEFAULT 'ozel' CHECK(gorunurluk IN ('calisma','ozel')),
 ADD COLUMN arsiv boolean NOT NULL DEFAULT false,
 ADD COLUMN kabul text NOT NULL DEFAULT '' CHECK(kabul IN ('','bekliyor','kabul')),
 ADD COLUMN amir_onay text NOT NULL DEFAULT '' CHECK(amir_onay IN ('','bekliyor','onay')),
 ADD COLUMN disaridan boolean NOT NULL DEFAULT false,
 ADD COLUMN donus text NOT NULL DEFAULT '' CHECK(donus IN ('','kabul','amir','tamamlama')),
 ADD COLUMN donus_kim varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 ADD COLUMN donus_gerekce varchar(500) NOT NULL DEFAULT '',
 ADD COLUMN onceki_durum text NOT NULL DEFAULT '',
 ADD COLUMN tamamlandi_at timestamptz,
 ADD CONSTRAINT staff_task_tarih_sirasi CHECK(baslangic IS NULL OR due IS NULL OR baslangic<=due),
 ADD CONSTRAINT staff_task_saat_sirasi CHECK(bitis_saati IS NULL OR (saat IS NOT NULL AND saat<bitis_saati)),
 ADD CONSTRAINT staff_task_bagimlilik CHECK(once_bitmeli<>id);
UPDATE aidexa_people.staff_task t SET atayan=t.creator,birim=(SELECT p.unit_id FROM aidexa_people.person p WHERE p.subject=t.assignee),
 tamamlandi_at=CASE WHEN t.status='done' THEN t.updated_at END,onceki_durum=CASE WHEN t.status='cancelled' THEN 'new' ELSE '' END;
CREATE INDEX staff_task_birim ON aidexa_people.staff_task(birim,created_at DESC);
CREATE INDEX staff_task_ekip ON aidexa_people.staff_task(ekip) WHERE ekip IS NOT NULL;

CREATE TABLE aidexa_people.gorev_izleyen (
 gorev uuid NOT NULL REFERENCES aidexa_people.staff_task(id) ON DELETE CASCADE,
 kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, PRIMARY KEY(gorev,kisi)
);
CREATE INDEX gorev_izleyen_kisi ON aidexa_people.gorev_izleyen(kisi);
-- sorumlu bos: asamayi gorevin sorumlusu yapar.
CREATE TABLE aidexa_people.gorev_asama (
 id uuid PRIMARY KEY, gorev uuid NOT NULL REFERENCES aidexa_people.staff_task(id) ON DELETE CASCADE,
 sira integer NOT NULL, ad varchar(160) NOT NULL CHECK(ad<>''),
 sorumlu varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 bitti_at timestamptz, bitiren varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL
);
CREATE INDEX gorev_asama_gorev ON aidexa_people.gorev_asama(gorev,sira);
CREATE INDEX gorev_asama_sorumlu ON aidexa_people.gorev_asama(sorumlu) WHERE bitti_at IS NULL;

-- Kisisel duzen: yalniz kisinin kendisi gorur; gorev gecmisine yazilmaz.
CREATE TABLE aidexa_people.gorev_grup (
 id uuid PRIMARY KEY, sahip varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 ad varchar(60) NOT NULL CHECK(ad<>''), renk text NOT NULL CHECK(renk ~ '^#[0-9a-f]{6}$'), sira integer NOT NULL DEFAULT 0,
 bitti boolean NOT NULL DEFAULT false, UNIQUE(id,sahip)
);
CREATE UNIQUE INDEX gorev_grup_bitti ON aidexa_people.gorev_grup(sahip) WHERE bitti;
CREATE TABLE aidexa_people.gorev_kisisel (
 gorev uuid NOT NULL REFERENCES aidexa_people.staff_task(id) ON DELETE CASCADE,
 kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 sabit boolean NOT NULL DEFAULT false, bugun date, plan text NOT NULL DEFAULT '' CHECK(plan IN ('','bugun','hafta','sonra')),
 grup uuid, onceki_grup uuid, PRIMARY KEY(gorev,kisi),
 FOREIGN KEY(grup,kisi) REFERENCES aidexa_people.gorev_grup(id,sahip) ON DELETE SET NULL(grup),
 FOREIGN KEY(onceki_grup,kisi) REFERENCES aidexa_people.gorev_grup(id,sahip) ON DELETE SET NULL(onceki_grup)
);

CREATE TABLE aidexa_people.gorev_bildirim (
 id uuid PRIMARY KEY, kime varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 gorev uuid NOT NULL REFERENCES aidexa_people.staff_task(id) ON DELETE CASCADE, tur text NOT NULL CHECK(tur IN ('atama','onay','asama')),
 olay varchar(30) NOT NULL, kim varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), okundu_at timestamptz
);
CREATE INDEX gorev_bildirim_kime ON aidexa_people.gorev_bildirim(kime,created_at DESC);

-- Kurum ayarlari (K01, K02, K03, K12). gorunurluk_kapsam: 'calisma' gorevini ayni birim mi, butun personel mi gorur.
CREATE TABLE aidexa_people.gorev_ayar (
 tek boolean PRIMARY KEY DEFAULT true CHECK(tek),
 ekip_amir boolean NOT NULL DEFAULT true, kabul boolean NOT NULL DEFAULT true, kritik_onay boolean NOT NULL DEFAULT true, tam_onay boolean NOT NULL DEFAULT true,
 son_tarih text NOT NULL DEFAULT 'hepsi' CHECK(son_tarih IN ('hepsi','baskasi','istege')),
 gorunurluk_kapsam text NOT NULL DEFAULT 'birim' CHECK(gorunurluk_kapsam IN ('birim','kurum')),
 bitti_oto boolean NOT NULL DEFAULT true, kapali_bildirim text[] NOT NULL DEFAULT '{}' CHECK(kapali_bildirim<@ARRAY['atama','onay','asama']),
 version integer NOT NULL DEFAULT 1, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO aidexa_people.gorev_ayar(tek) VALUES(true);

-- Silinmeyen gecmis. Gorev ya da kisi kaydi kalksa da gecmis kalsin diye baska tabloya bagli degildir; ad degil kimlik tutulur.
CREATE TABLE aidexa_people.gorev_gecmis (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, gorev uuid NOT NULL, kim varchar(128), olay varchar(40) NOT NULL,
 degisen jsonb NOT NULL DEFAULT '{}', aciklama varchar(500) NOT NULL DEFAULT '', at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX gorev_gecmis_gorev ON aidexa_people.gorev_gecmis(gorev,id);
CREATE INDEX gorev_gecmis_at ON aidexa_people.gorev_gecmis(at);
CREATE TABLE aidexa_people.gorev_tanim_gecmis (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, konu varchar(20) NOT NULL, kayit uuid, kim varchar(128) NOT NULL,
 once jsonb, sonra jsonb NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO aidexa_people.gorev_gecmis(gorev,kim,olay,degisen,aciklama,at)
 SELECT id,creator,'olusturuldu',jsonb_build_object('assignee',jsonb_build_array(NULL,assignee),'due',jsonb_build_array(NULL,due)),'Eski kayıttan aktarıldı',created_at FROM aidexa_people.staff_task ORDER BY created_at,id;
INSERT INTO aidexa_people.gorev_gecmis(gorev,kim,olay,degisen,aciklama,at)
 SELECT id,NULL,'aktarildi',jsonb_build_object('status',jsonb_build_array('new',status)),'Eski kayıttaki son durum',updated_at FROM aidexa_people.staff_task WHERE status<>'new' ORDER BY updated_at,id;

CREATE FUNCTION aidexa_people.gorev_gecmis_kilit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'gorev gecmisi degistirilemez ve silinemez'; END $$;
CREATE TRIGGER gorev_gecmis_satir BEFORE UPDATE OR DELETE ON aidexa_people.gorev_gecmis FOR EACH ROW EXECUTE FUNCTION aidexa_people.gorev_gecmis_kilit();
CREATE TRIGGER gorev_gecmis_bosaltma BEFORE TRUNCATE ON aidexa_people.gorev_gecmis FOR EACH STATEMENT EXECUTE FUNCTION aidexa_people.gorev_gecmis_kilit();
CREATE TRIGGER gorev_tanim_gecmis_satir BEFORE UPDATE OR DELETE ON aidexa_people.gorev_tanim_gecmis FOR EACH ROW EXECUTE FUNCTION aidexa_people.gorev_gecmis_kilit();
CREATE TRIGGER gorev_tanim_gecmis_bosaltma BEFORE TRUNCATE ON aidexa_people.gorev_tanim_gecmis FOR EACH STATEMENT EXECUTE FUNCTION aidexa_people.gorev_gecmis_kilit();

-- Turetilen alanlar: Ise Baslatma ve bugunku ekran da bu tabloya yazar.
CREATE FUNCTION aidexa_people.gorev_turet() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  IF NEW.birim IS NULL THEN SELECT unit_id INTO NEW.birim FROM aidexa_people.person WHERE subject=NEW.assignee; END IF;
  NEW.atayan := COALESCE(NEW.atayan,NEW.creator);
  IF NEW.status='done' THEN NEW.tamamlandi_at := clock_timestamp(); END IF;
 ELSIF NEW.status IS DISTINCT FROM OLD.status THEN
  IF NEW.status='cancelled' THEN NEW.onceki_durum := OLD.status;
  ELSE
   IF NEW.status='new' THEN NEW.arsiv := false; END IF;  -- yeniden gonderilen gorev arsivde kaybolmasin
   NEW.onceki_durum := ''; NEW.tamamlandi_at := CASE WHEN NEW.status<>'done' THEN NULL WHEN OLD.status='cancelled' THEN OLD.tamamlandi_at ELSE clock_timestamp() END; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER gorev_turet BEFORE INSERT OR UPDATE ON aidexa_people.staff_task FOR EACH ROW EXECUTE FUNCTION aidexa_people.gorev_turet();

-- Her degisiklik, hangi ekrandan yazilirsa yazilsin gecmise duser. Kisi, olay ve aciklama islem icinde aidexa.gorev_* ayarindan gelir.
-- Aciklama ve bitirme notu metninin kendisi gecmise kopyalanmaz, yalniz degistigi yazilir.
CREATE FUNCTION aidexa_people.gorev_gecmis_yaz() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE d jsonb := '{}'; k text; o jsonb; n jsonb; olay_ text; r record;
BEGIN
 IF TG_OP='DELETE' THEN r := OLD; olay_ := 'kayit_silindi'; d := jsonb_build_object('title',jsonb_build_array(OLD.title,NULL),'status',jsonb_build_array(OLD.status,NULL));
 ELSIF TG_OP='INSERT' THEN r := NEW; olay_ := 'olusturuldu'; d := jsonb_build_object('assignee',jsonb_build_array(NULL,NEW.assignee),'due',jsonb_build_array(NULL,NEW.due));
 ELSE
  r := NEW; o := to_jsonb(OLD); n := to_jsonb(NEW);
  FOR k IN SELECT jsonb_object_keys(n) LOOP
   CONTINUE WHEN k IN ('version','updated_at','onceki_durum','tamamlandi_at','donus_kim','donus_gerekce') OR o->k IS NOT DISTINCT FROM n->k;
   d := d||jsonb_build_object(k,CASE WHEN k IN ('description','note') THEN 'true'::jsonb ELSE jsonb_build_array(o->k,n->k) END);
  END LOOP;
  IF d='{}' THEN RETURN NULL; END IF;
  olay_ := COALESCE(NULLIF(current_setting('aidexa.gorev_olay',true),''),CASE WHEN d ? 'status' THEN 'durum' ELSE 'degisti' END);
 END IF;
 INSERT INTO aidexa_people.gorev_gecmis(gorev,kim,olay,degisen,aciklama)
  VALUES(r.id,COALESCE(NULLIF(current_setting('aidexa.gorev_kim',true),''),CASE WHEN TG_OP='INSERT' THEN r.creator END),olay_,d,left(COALESCE(current_setting('aidexa.gorev_aciklama',true),''),500));
 RETURN NULL;
END $$;
CREATE TRIGGER gorev_gecmis_yaz AFTER INSERT OR UPDATE OR DELETE ON aidexa_people.staff_task FOR EACH ROW EXECUTE FUNCTION aidexa_people.gorev_gecmis_yaz();
