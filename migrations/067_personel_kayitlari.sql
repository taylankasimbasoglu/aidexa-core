-- EXA-121 (kullanici karari 26.12.2026): Personel Listesi, Personel Karti ve Calisan Karnesi'nde kapali kalan islemlerin kaydi.
-- Yalniz ekleme: mevcut tablo, sutun ve kayit degismez, veri silinmez.

-- Kariyer hareketi talebi ve ileri tarihli hareket. Uygulanan hareket ayrica career_movement'a yazilir; bu satir kaynagini gosterir.
-- Gecerlilik tarihi gelen planli hareket ilk istekte islenir (personel_ek.py); zamanlayici gerekmez.
CREATE TABLE aidexa_people.movement_request (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 kind text NOT NULL CHECK(kind IN ('terfi','unvan','nakil','duzeltme')), effective date NOT NULL,
 title_ids jsonb NOT NULL CHECK(jsonb_typeof(title_ids)='array'), unit_id uuid, -- yabanci anahtar yok: birim silinirse hareket birimsiz islenmez, planli kalir
 old_title varchar(400) NOT NULL DEFAULT '', new_title varchar(400) NOT NULL DEFAULT '',
 old_unit varchar(200) NOT NULL DEFAULT '', new_unit varchar(200) NOT NULL DEFAULT '',
 reason varchar(300) NOT NULL CHECK(length(btrim(reason))>0), document_no varchar(80) NOT NULL DEFAULT '',
 status text NOT NULL CHECK(status IN ('pending','planned','applied','rejected','cancelled')),
 steps jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(steps)='array'), note varchar(300) NOT NULL DEFAULT '',
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX movement_request_subject ON aidexa_people.movement_request(subject,created_at DESC);
CREATE INDEX movement_request_due ON aidexa_people.movement_request(effective) WHERE status='planned';

-- Yumusak silme: ekrandan silinen satir (deneyim, aile gunu, dil, egitim, acil durum kisisi) burada durur. Uygulama yalniz ekler, okuyamaz.
CREATE TABLE aidexa_people.deleted_row (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, source varchar(40) NOT NULL, row_id varchar(64) NOT NULL DEFAULT '',
 subject varchar(128) NOT NULL, data jsonb NOT NULL CHECK(jsonb_typeof(data)='object'),
 deleted_by varchar(128) NOT NULL, deleted_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX deleted_row_subject ON aidexa_people.deleted_row(subject,deleted_at DESC);

-- "Son degisiklikler" listeleri: uygulama denetim tablosunu okuyamaz; yalniz personel kaydina ait islemler bu gorunumden okunur.
-- Gorevli rol, giris ve goruntuleme gibi kayitlar ve degerler gorunmez.
CREATE VIEW aidexa_people.personnel_change AS
 SELECT id,actor,target,action,created_at FROM aidexa_people.audit
 WHERE action LIKE 'person.%' OR action LIKE 'family.%' OR action LIKE 'hassas.%' OR action LIKE 'vehicle.update%' OR action LIKE 'delegation.%'
  OR action LIKE 'movement.%' OR action LIKE 'discipline.%' OR action LIKE 'hr.kkart.%' OR action LIKE 'hr.kayrilis.%'
  OR action LIKE 'hr.zdemirbas.%' OR action LIKE 'duty.%' OR action LIKE 'dokuman.%';

-- Personel Listesi > Tanimlar: prototipteki uc calisan turu, on ozluk belge turu ve deneme suresi kurali. Ekrandan degistirilebilir.
-- kod: turun eski kayitlarla ve sifreli belgelerle bagi; degistirilemez.
INSERT INTO aidexa_people.hr_record(id,kind,sort,data,updated_by) VALUES
 (gen_random_uuid(),'kturu',0,'{"kod":"kadrolu","ad":"Kadrolu","ack":"Belirsiz süreli iş sözleşmesi; deneme süresi uygulanmaz (kadroya geçiş veya nakil)","deneme":false,"belirli":false,"aktif":true}','system'),
 (gen_random_uuid(),'kturu',1,'{"kod":"deneme","ad":"Deneme süreli","ack":"Belirsiz süreli sözleşme; deneme süresi sonunda kadrolu olur","deneme":true,"belirli":false,"aktif":true}','system'),
 (gen_random_uuid(),'kturu',2,'{"kod":"sozlesmeli","ad":"Sözleşmeli","ack":"Belirli süreli sözleşme; bitiş tarihi zorunlu","deneme":false,"belirli":true,"aktif":true}','system'),
 (gen_random_uuid(),'kdeneme',0,'{"varsayilan":2,"azami":2,"hatirlat":"30, 7, 0","bitis":"ik"}','system');
INSERT INTO aidexa_people.hr_record(id,kind,sort,data,updated_by)
 SELECT gen_random_uuid(),'kbelge',b.sira,jsonb_build_object('kod',b.kod,'ad',b.ad,'zorunlu',true,'kosul','tum','saglik',b.kod='saglik_raporu','aktif',true),'system'
 FROM (VALUES (0,'kimlik','Kimlik fotokopisi'),(1,'diploma','Diploma'),(2,'is_sozlesmesi','İş sözleşmesi'),(3,'sgk_giris','SGK işe giriş bildirgesi'),(4,'sabika_kaydi','Sabıka kaydı'),
  (5,'saglik_raporu','İşe giriş sağlık raporu'),(6,'ikametgah','İkametgâh belgesi'),(7,'vesikalik','Vesikalık fotoğraf'),(8,'iban_beyani','Banka IBAN beyanı'),(9,'kvkk_onayi','KVKK aydınlatma onayı')) AS b(sira,kod,ad);
