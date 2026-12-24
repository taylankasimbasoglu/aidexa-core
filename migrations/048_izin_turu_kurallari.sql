-- EXA-105 (kullanici karari 25.12.2026): hastalik/rapor izni gecmis tarihli girilebilir, en cok 30 gun geriye.
-- Yalniz ekleme: diger turlerde deger 0, yani gecmis tarih kabul edilmez.
ALTER TABLE aidexa_people.leave_type ADD COLUMN backdate_days smallint NOT NULL DEFAULT 0 CHECK(backdate_days BETWEEN 0 AND 365);
UPDATE aidexa_people.leave_type SET backdate_days=30 WHERE code='sick';
-- 7578 sayili Kanun md. 16 (Resmi Gazete 1.5.2026, sayi 33240): 4857 Ek Madde 2'de babalik izni 5 gunden 10 gune cikti.
-- 046 eski sureyle yazilmisti. Mevcut taleplere dokunulmaz.
UPDATE aidexa_people.leave_type SET fixed_days=10,hint='Eşin doğum yapması hâlinde 10 gün ücretli izin.' WHERE code='paternity' AND fixed_days=5;
