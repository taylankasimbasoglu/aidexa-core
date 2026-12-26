-- EXA-121 (is 85): Benim Sayfam Yonetimi'nde kapali kalan alanlar. Yalniz ekleme: mevcut kayit, sutun ve tablo silinmez.
-- Alanlar aidexa_people/benim.py icinde dogrulanir; degisiklik gunlugu 050'deki hr_definition_log'dur.
CREATE TABLE aidexa_people.page_definition (
 id uuid PRIMARY KEY,
 kind text NOT NULL CHECK(kind IN ('page_text','feedback_topic','support_topic')),
 key varchar(200) NOT NULL CHECK(key<>''),
 data jsonb NOT NULL CHECK(jsonb_typeof(data)='object'),
 active boolean NOT NULL DEFAULT true, version integer NOT NULL DEFAULT 1,
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(kind,key)
);
-- Bugune kadar ekranda sabit duran konular ve destek birimleri.
INSERT INTO aidexa_people.page_definition(id,kind,key,data)
SELECT md5('aidexa:'||kind||':'||name)::uuid,kind,key,jsonb_build_object('name',name,'unitId',NULL,'sort',sira)
FROM (VALUES ('feedback_topic','görüş','Görüş',1),('feedback_topic','öneri','Öneri',2),('feedback_topic','beklenti','Beklenti',3),('feedback_topic','memnuniyet','Memnuniyet',4),('feedback_topic','sorun','Sorun',5),
 ('support_topic','insan kaynakları','İnsan kaynakları',1),('support_topic','idari işler','İdari işler',2),('support_topic','teknik destek','Teknik destek',3),('support_topic','sistem erişimi','Sistem erişimi',4)) AS t(kind,key,name,sira);
-- Yazildigi andaki konu adi: konu sonradan degisse ya da silinse de kayit okunur kalir.
ALTER TABLE aidexa_people.staff_feedback ADD COLUMN topic varchar(80) CHECK(topic<>'');
ALTER TABLE aidexa_people.support_ticket ADD COLUMN topic varchar(80) CHECK(topic<>'');
-- Duyuru, mevcut icerik ve gecmis tablolarini kullanir; ikinci bir duyuru tablosu acilmaz.
ALTER TABLE aidexa_people.content DROP CONSTRAINT content_kind_check;
ALTER TABLE aidexa_people.content ADD CONSTRAINT content_kind_check CHECK(kind IN ('news','price','daily','announcement'));
-- Etkinligin saati ve yeri, takdirin tarihi: onaylanan ekranda var, kayitta yoktu.
ALTER TABLE aidexa_people.calendar_entry ADD COLUMN start_time time, ADD COLUMN end_time time, ADD COLUMN place varchar(160) NOT NULL DEFAULT '',
 ADD CHECK((start_time IS NULL)=(end_time IS NULL)), ADD CHECK(end_time>start_time);
-- Birim amirinin Benim Sayfam'dan ekledigi etkinlik: ekleyen, kategori, aciklama ve secilen hatirlatma (bos dizi: hatirlatma yok, NULL: kisinin tercihi).
ALTER TABLE aidexa_people.calendar_entry ADD COLUMN created_by varchar(128) REFERENCES aidexa_people.person(subject),
 ADD COLUMN category varchar(20) CHECK(category IN ('egitim','toplanti','sosyal','isg','resmi')), ADD COLUMN note varchar(500) NOT NULL DEFAULT '',
 ADD COLUMN remind text[] CHECK(remind <@ ARRAY['hafta','gun','saat']);
ALTER TABLE aidexa_people.recognition ADD COLUMN given_on date;
ALTER TABLE aidexa_people.life_news ADD COLUMN event_date date;
ALTER TABLE aidexa_people.life_reaction ADD COLUMN message varchar(300) CHECK(message<>'');
-- "Sil": kayit yayindan kalkar ve yonetim listesinden duser; kaydin kendisi ve gecmisi durur.
CREATE TABLE aidexa_people.page_item_removed (
 kind text NOT NULL CHECK(kind IN ('announcement','daily','news','price','life','recognition','city','calendar')),
 id varchar(80) NOT NULL, actor varchar(128) NOT NULL, removed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(kind,id)
);
