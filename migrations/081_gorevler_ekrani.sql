-- EXA-109 (kullanici karari 28.12.2026): yeni Gorevler ekraninin ek alanlari. Yalniz ekleme; hicbir kayit silinmez.
-- panoda: asamalar pano kartinda da gorunsun ("Panoda goster").
ALTER TABLE aidexa_people.staff_task ADD COLUMN panoda boolean NOT NULL DEFAULT false;
-- Tarihe bagli bildirimler: son tarihe 1 gun kaldi, suresi gecti, takili. gun: bildirimin ait oldugu son tarih; ayni tarih icin bir kez yazilir.
ALTER TABLE aidexa_people.gorev_bildirim DROP CONSTRAINT gorev_bildirim_tur_check;
ALTER TABLE aidexa_people.gorev_bildirim ADD CONSTRAINT gorev_bildirim_tur_check CHECK(tur IN ('atama','onay','asama','yaklasan','gecikme','takili'));
ALTER TABLE aidexa_people.gorev_bildirim ADD COLUMN gun date;
CREATE UNIQUE INDEX gorev_bildirim_gun ON aidexa_people.gorev_bildirim(kime,gorev,tur,gun) WHERE gun IS NOT NULL;
ALTER TABLE aidexa_people.gorev_ayar DROP CONSTRAINT gorev_ayar_kapali_bildirim_check;
ALTER TABLE aidexa_people.gorev_ayar ADD CONSTRAINT gorev_ayar_kapali_bildirim_check CHECK(kapali_bildirim<@ARRAY['atama','onay','asama','yaklasan','gecikme','takili']);
