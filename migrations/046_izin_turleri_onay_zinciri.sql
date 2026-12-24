-- EXA-105 (kullanici kararlari 24.12.2026, A-107 ek): izin turleri, amir onayi, vekil ve ise baslama tarihi.
-- Yalniz ekleme: mevcut izin talepleri ve bakiyeler degismez. Eski talepler 'annual' turunde, amir adimi 'none' sayilir.
CREATE TABLE aidexa_people.leave_type (
 code text PRIMARY KEY CHECK(code ~ '^[a-z_]{2,32}$'),
 name varchar(80) NOT NULL,
 paid boolean NOT NULL,
 uses_balance boolean NOT NULL,
 fixed_days smallint CHECK(fixed_days BETWEEN 1 AND 365),
 legal_ref varchar(120) NOT NULL DEFAULT '',
 hint varchar(200) NOT NULL DEFAULT '',
 sort_order smallint NOT NULL DEFAULT 0,
 active boolean NOT NULL DEFAULT true,
 CHECK(NOT uses_balance OR fixed_days IS NULL)
);
-- Kanundaki turler (kullanici secimi "Kanundaki turler"). Dogum izni IK'nin girdigi kayit olarak kalir, burada yok.
INSERT INTO aidexa_people.leave_type(code,name,paid,uses_balance,fixed_days,legal_ref,hint,sort_order) VALUES
 ('annual','Yıllık izin',true,true,NULL,'4857 sayılı İş Kanunu m.53','Yıllık izin bakiyenizden düşer.',10),
 ('marriage','Evlilik izni',true,false,3,'4857 sayılı İş Kanunu Ek Madde 2','Evlenme veya evlat edinme hâlinde 3 gün ücretli izin.',20),
 ('paternity','Babalık izni',true,false,5,'4857 sayılı İş Kanunu Ek Madde 2','Eşin doğum yapması hâlinde 5 gün ücretli izin.',30),
 ('bereavement','Ölüm izni',true,false,3,'4857 sayılı İş Kanunu Ek Madde 2','Anne, baba, eş, kardeş veya çocuğun ölümü hâlinde 3 gün ücretli izin.',40),
 ('unpaid','Ücretsiz izin',false,false,NULL,'','Süreyi İK onaylar.',50),
 ('sick','Hastalık / rapor izni',true,false,NULL,'','Rapor tarihlerini giriniz; raporu İK ile paylaşınız.',60);

ALTER TABLE aidexa_people.leave_request
 ADD COLUMN kind text NOT NULL DEFAULT 'annual' REFERENCES aidexa_people.leave_type(code),
 ADD COLUMN return_date date,
 ADD COLUMN deputy varchar(128) REFERENCES aidexa_people.person(subject),
 ADD COLUMN manager varchar(128) REFERENCES aidexa_people.person(subject),
 ADD COLUMN manager_status text NOT NULL DEFAULT 'none' CHECK(manager_status IN ('none','pending','approved','rejected')),
 ADD COLUMN manager_at timestamptz,
 ADD COLUMN manager_note varchar(300) NOT NULL DEFAULT '',
 ADD CONSTRAINT leave_request_return_after_end CHECK(return_date IS NULL OR return_date>ends),
 ADD CONSTRAINT leave_request_deputy_not_self CHECK(deputy IS NULL OR deputy<>subject),
 ADD CONSTRAINT leave_request_manager_step CHECK((manager IS NULL)=(manager_status='none'));
CREATE INDEX leave_request_manager_queue ON aidexa_people.leave_request(manager,created_at) WHERE manager_status='pending';
CREATE INDEX leave_request_deputy ON aidexa_people.leave_request(deputy,starts) WHERE deputy IS NOT NULL;
