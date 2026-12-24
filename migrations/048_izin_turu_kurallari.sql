-- EXA-105 (kullanici karari 25.12.2026): hastalik/rapor izni gecmis tarihli girilebilir, en cok 30 gun geriye.
-- Yalniz ekleme: diger turlerde deger 0, yani gecmis tarih kabul edilmez.
ALTER TABLE aidexa_people.leave_type ADD COLUMN backdate_days smallint NOT NULL DEFAULT 0 CHECK(backdate_days BETWEEN 0 AND 365);
UPDATE aidexa_people.leave_type SET backdate_days=30 WHERE code='sick';
-- 7578 sayili Kanun md. 16 (Resmi Gazete 1.5.2026, sayi 33240): 4857 Ek Madde 2'de babalik izni 5 gunden 10 gune cikti.
-- 046 eski sureyle yazilmisti. Mevcut taleplere dokunulmaz.
UPDATE aidexa_people.leave_type SET fixed_days=10,hint='Eşin doğum yapması hâlinde 10 gün ücretli izin.' WHERE code='paternity' AND fixed_days=5;
-- Kullanici karari 25.12.2026 "Bu izni ekle": 4857 Ek Madde 2, ikinci fikra. Bir takvim yilinda toplam ust sinir yearly_days'te durur.
-- Ad, amir ekraninda cocugun saglik durumunu aciklamayacak bicimde secildi.
ALTER TABLE aidexa_people.leave_type ADD COLUMN yearly_days smallint CHECK(yearly_days BETWEEN 1 AND 366);
INSERT INTO aidexa_people.leave_type(code,name,paid,uses_balance,fixed_days,legal_ref,hint,sort_order,yearly_days) VALUES
 ('child_care','Çocuk tedavi izni',true,false,NULL,'4857 sayılı İş Kanunu Ek Madde 2','En az %70 engelli veya süreğen hastalığı olan çocuğun tedavisi için, raporla. Çalışan anne babadan yalnız biri kullanabilir.',45,10);
