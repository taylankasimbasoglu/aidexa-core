-- EXA-121 (kullanici karari: Insan Kaynaklari modulunun butun ekranlari gercek veritabaninda): Ise Alim, Ise Baslatma ve
-- Oryantasyon Takibi. Yalniz ekleme. Aday icin ozgecmis dosyasi, kimlik no, saglik ve ucret bilgisi TUTULMAZ.
-- Saklama suresi kullanici kararidir; burada otomatik silme yoktur, aday kaydi ekrandan notlariyla birlikte silinir.
CREATE TABLE aidexa_people.recruitment_definition (
 id uuid PRIMARY KEY, kind text NOT NULL CHECK(kind IN ('stage','reason','source','template','task')),
 name varchar(120) NOT NULL CHECK(name<>''),
 stage_type text CHECK(stage_type IN ('normal','interview','offer','hired')),
 body varchar(2000) NOT NULL DEFAULT '', owner varchar(60) NOT NULL DEFAULT '',
 due_days smallint CHECK(due_days BETWEEN 0 AND 365), mentor boolean NOT NULL DEFAULT false,
 link varchar(40) NOT NULL DEFAULT '', link_label varchar(60) NOT NULL DEFAULT '',
 sort_order integer NOT NULL, active boolean NOT NULL DEFAULT true, version integer NOT NULL DEFAULT 1,
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK((kind='stage')=(stage_type IS NOT NULL)), CHECK((kind='task')=(due_days IS NOT NULL))
);
CREATE UNIQUE INDEX recruitment_definition_name ON aidexa_people.recruitment_definition(kind,lower(name));
CREATE UNIQUE INDEX recruitment_definition_hired ON aidexa_people.recruitment_definition(kind) WHERE stage_type='hired';
CREATE TABLE aidexa_people.position_request (
 id uuid PRIMARY KEY, year smallint NOT NULL, serial integer NOT NULL CHECK(serial>0),
 unit_id uuid NOT NULL REFERENCES aidexa_people.units(id),
 title_id uuid REFERENCES aidexa_people.titles(id) ON DELETE SET NULL, title_name varchar(200) NOT NULL,
 quantity smallint NOT NULL CHECK(quantity BETWEEN 1 AND 20),
 owner varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 template_id uuid REFERENCES aidexa_people.recruitment_definition(id) ON DELETE SET NULL,
 advert varchar(4000) NOT NULL DEFAULT '', reason varchar(1000) NOT NULL DEFAULT '',
 status text NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','pending','open','rejected','cancelled','closed')),
 step smallint NOT NULL DEFAULT 0 CHECK(step BETWEEN 0 AND 3), reject_note varchar(500) NOT NULL DEFAULT '',
 opened_on date, created_by varchar(128) NOT NULL, version integer NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(year,serial)
);
CREATE TABLE aidexa_people.position_approval (
 position_id uuid NOT NULL REFERENCES aidexa_people.position_request(id) ON DELETE CASCADE,
 step smallint NOT NULL CHECK(step BETWEEN 0 AND 2), decision text NOT NULL CHECK(decision IN ('approved','rejected')),
 decided_by varchar(128) NOT NULL, decided_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(position_id,step)
);
CREATE TABLE aidexa_people.candidate (
 id uuid PRIMARY KEY, position_id uuid NOT NULL REFERENCES aidexa_people.position_request(id),
 full_name varchar(120) NOT NULL CHECK(full_name<>''), email varchar(160) NOT NULL, phone varchar(18) NOT NULL,
 source_id uuid NOT NULL REFERENCES aidexa_people.recruitment_definition(id),
 education varchar(160) NOT NULL DEFAULT '', experience varchar(200) NOT NULL DEFAULT '',
 years smallint NOT NULL DEFAULT 0 CHECK(years BETWEEN 0 AND 50),
 stage_id uuid NOT NULL REFERENCES aidexa_people.recruitment_definition(id),
 score smallint CHECK(score BETWEEN 0 AND 100),
 reject_reason uuid REFERENCES aidexa_people.recruitment_definition(id), reject_note varchar(500) NOT NULL DEFAULT '',
 start_date date, mentor varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 version integer NOT NULL DEFAULT 1, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX candidate_position ON aidexa_people.candidate(position_id);
CREATE TABLE aidexa_people.candidate_note (
 id uuid PRIMARY KEY, candidate_id uuid NOT NULL REFERENCES aidexa_people.candidate(id) ON DELETE CASCADE,
 author varchar(128) NOT NULL, body varchar(1000) NOT NULL CHECK(body<>''), created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX candidate_note_candidate ON aidexa_people.candidate_note(candidate_id,created_at);
CREATE TABLE aidexa_people.candidate_task (
 candidate_id uuid NOT NULL REFERENCES aidexa_people.candidate(id) ON DELETE CASCADE,
 task_id uuid NOT NULL REFERENCES aidexa_people.recruitment_definition(id) ON DELETE CASCADE,
 done_by varchar(128) NOT NULL, done_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(candidate_id,task_id)
);
-- Ekrandaki "Son degisiklikler". Aday adi buraya YAZILMAZ: kimlikle tutulur, ad okunurken bulunur; silinen adayin adi kalmaz.
CREATE TABLE aidexa_people.recruitment_log (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), actor varchar(128) NOT NULL, action varchar(40) NOT NULL,
 object uuid NOT NULL, detail varchar(200) NOT NULL DEFAULT '', created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX recruitment_log_time ON aidexa_people.recruitment_log(created_at DESC);

INSERT INTO aidexa_people.recruitment_definition(id,kind,name,stage_type,sort_order)
 SELECT gen_random_uuid(),'stage',n,t,o*10 FROM (VALUES(1,'Başvuru','normal'),(2,'Ön görüşme','normal'),(3,'Mülakat','interview'),(4,'Teklif','offer'),(5,'İşe başladı','hired')) v(o,n,t);
INSERT INTO aidexa_people.recruitment_definition(id,kind,name,sort_order)
 SELECT gen_random_uuid(),k,n,o*10 FROM (VALUES
 (1,'reason','Aranan nitelikleri karşılamıyor'),(2,'reason','Mülakatta yetersiz bulundu'),(3,'reason','Ücret beklentisi uyuşmadı'),(4,'reason','Aday başvurudan çekildi'),
 (5,'reason','Teklif aday tarafından reddedildi'),(6,'reason','Başka aday tercih edildi'),(7,'reason','Referans kontrolü olumsuz'),
 (1,'source','Kariyer sitesi'),(2,'source','Doğrudan başvuru'),(3,'source','Referans'),(4,'source','Üniversite kariyer günü')) v(o,k,n);
INSERT INTO aidexa_people.recruitment_definition(id,kind,name,body,sort_order)
 SELECT gen_random_uuid(),'template',n,b,o*10 FROM (VALUES
 (1,'Standart uzman ilanı','{unvan} aranıyor. Birim: {birim}. Lokasyon: {lokasyon}. Başvuru için güncel özgeçmişinizi iletin; değerlendirme sonucu ön görüşmeye davet edilirsiniz.'),
 (2,'Saha ve lojistik personel ilanı','{birim} biriminde {unvan} olarak görev yapacak ekip arkadaşı aranıyor. Çalışma yeri: {lokasyon}. Saha çalışmasına uygun, ekip çalışmasına yatkın adaylar başvurabilir.'),
 (3,'Uzman yardımcısı ilanı','{birim} biriminde {unvan} pozisyonu için başvurular alınıyor. Lokasyon: {lokasyon}. Mezun ve yeni mezun adaylar değerlendirmeye alınır.')) v(o,n,b);
INSERT INTO aidexa_people.recruitment_definition(id,kind,name,owner,due_days,mentor,link,link_label,sort_order)
 SELECT gen_random_uuid(),'task',n,w,g,m,l,t,o*10 FROM (VALUES
 (1,'İşe giriş bildirgesi (SGK) ve sözleşme imzası','İnsan Kaynakları',1,false,'',''),
 (2,'Hesap, e-posta ve portal erişimi açıldı','Bilgi Teknolojileri',1,false,'',''),
 (3,'Zimmet teslimi (telefon, bilgisayar)','Zimmet Sorumlusu',2,false,'ZimmetPaneli','Zimmet Paneli'),
 (4,'KKD teslimi ve Temel İSG eğitimi','İSG Sorumlusu',5,false,'IsgEgitimleri','İSG ve Uyum'),
 (5,'Birim tanıtımı ve oryantasyon programı','Birim Yöneticisi',5,false,'EgitimAkademisi','DF Eğitim Akademisi'),
 (6,'Mentor eşleştirme','Eğitim ve Yetkinlik Yöneticisi',7,true,'EgitimAkademisi','Eğitim Akademisi'),
 (7,'Personel özlük dosyası tamamlandı','İnsan Kaynakları',10,false,'CalisanKarnesi','Çalışan Karnesi'),
 (8,'30. gün görüşmesi ve deneme süresi değerlendirmesi','Birim Yöneticisi',30,false,'Performans','Performans')) v(o,n,w,g,m,l,t);

-- Ise baslatma plani: kisi basina bir plan. steps: dogrulanmis adim listesi (aidexa_people/onboarding.py). removed: silinen plan
-- kendiliginden yeniden onerilmesin diye yalniz isaret kalir, adimlar ve bildirimler silinir.
CREATE TABLE aidexa_people.onboarding_plan (
 subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 start_date date NOT NULL, hazard text NOT NULL CHECK(hazard IN ('low','medium','high')), vehicle boolean NOT NULL DEFAULT false,
 steps jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(steps)='array'), sent_on date, removed boolean NOT NULL DEFAULT false,
 created_by varchar(128) NOT NULL, version integer NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.onboarding_notice (
 id uuid PRIMARY KEY, plan varchar(128) NOT NULL REFERENCES aidexa_people.onboarding_plan(subject) ON DELETE CASCADE,
 step_id varchar(40) NOT NULL, kind text NOT NULL CHECK(kind IN ('new','updated','cancelled','session')),
 recipient varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 title varchar(200) NOT NULL, body varchar(6000) NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX onboarding_notice_plan ON aidexa_people.onboarding_notice(plan,created_at DESC);
-- Bildirimin portal icindeki karsiligi: sorumluya acilan gorev. Gorev bitince adim da biter.
CREATE TABLE aidexa_people.onboarding_task (
 task_id uuid PRIMARY KEY REFERENCES aidexa_people.staff_task(id) ON DELETE CASCADE,
 plan varchar(128) NOT NULL REFERENCES aidexa_people.onboarding_plan(subject) ON DELETE CASCADE,
 step_id varchar(40) NOT NULL, recipient varchar(128) NOT NULL, session boolean NOT NULL DEFAULT false,
 UNIQUE(plan,step_id,recipient,session)
);
