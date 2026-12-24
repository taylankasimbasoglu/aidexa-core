-- EXA-105 (kullanici karari 25.12.2026): hastalik/rapor izni gecmis tarihli girilebilir, en cok 30 gun geriye.
-- Yalniz ekleme: diger turlerde deger 0, yani gecmis tarih kabul edilmez.
ALTER TABLE aidexa_people.leave_type ADD COLUMN backdate_days smallint NOT NULL DEFAULT 0 CHECK(backdate_days BETWEEN 0 AND 365);
UPDATE aidexa_people.leave_type SET backdate_days=30 WHERE code='sick';
