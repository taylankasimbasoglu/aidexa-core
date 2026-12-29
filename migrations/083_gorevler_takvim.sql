-- EXA-109 (kullanici karari 28.12.2026): Gorev takvimi, yineleme, hatirlatici ve takvim rengi. Yalniz ekleme; hicbir kayit silinmez.
-- yineleme: bos, hazir araliklar ya da 'ozel:<1-99>:<birim>'. Gorev tamamlaninca siradaki kopyasi acilir; ayri bir zamanlayici yoktur.
ALTER TABLE aidexa_people.staff_task ADD COLUMN yineleme text NOT NULL DEFAULT '' CHECK(yineleme ~ '^(|gun|haftaici|hafta|ay|yil|ozel:[1-9][0-9]?:(gun|hafta|ay|yil))$');
-- yineleme_gun: ayin 29-31'inde baslayan gorevin asil gunu; kisa aydan sonra tarih kaymaz.
ALTER TABLE aidexa_people.staff_task ADD COLUMN yineleme_gun smallint CHECK(yineleme_gun BETWEEN 1 AND 31);
-- tekrar_kaynagi: kopyanin hangi gorevden dogdugu. Bir gorevden en cok bir kopya dogar (yeniden acilip tamamlansa da).
ALTER TABLE aidexa_people.staff_task ADD COLUMN tekrar_kaynagi uuid REFERENCES aidexa_people.staff_task(id) ON DELETE SET NULL;
CREATE UNIQUE INDEX staff_task_tekrar ON aidexa_people.staff_task(tekrar_kaynagi) WHERE tekrar_kaynagi IS NOT NULL;
ALTER TABLE aidexa_people.staff_task ADD COLUMN takvim_rengi text NOT NULL DEFAULT '' CHECK(takvim_rengi ~ '^(|#[0-9a-f]{6})$');

-- Hatirlatici kisiseldir: kuran kisiye, zamani gelince AIDEXA bildirimi olarak gorunur. zaman: bildirimin ait oldugu hatirlatma; ayni zaman icin bir kez yazilir.
ALTER TABLE aidexa_people.gorev_kisisel ADD COLUMN hatirlatici timestamptz;
CREATE INDEX gorev_kisisel_hatirlatici ON aidexa_people.gorev_kisisel(kisi,hatirlatici) WHERE hatirlatici IS NOT NULL;
ALTER TABLE aidexa_people.gorev_bildirim ADD COLUMN zaman timestamptz;
CREATE UNIQUE INDEX gorev_bildirim_zaman ON aidexa_people.gorev_bildirim(kime,gorev,zaman) WHERE zaman IS NOT NULL;
ALTER TABLE aidexa_people.gorev_bildirim DROP CONSTRAINT gorev_bildirim_tur_check;
ALTER TABLE aidexa_people.gorev_bildirim ADD CONSTRAINT gorev_bildirim_tur_check CHECK(tur IN ('atama','onay','asama','yaklasan','gecikme','takili','hatirlatici'));
ALTER TABLE aidexa_people.gorev_ayar DROP CONSTRAINT gorev_ayar_kapali_bildirim_check;
ALTER TABLE aidexa_people.gorev_ayar ADD CONSTRAINT gorev_ayar_kapali_bildirim_check CHECK(kapali_bildirim<@ARRAY['atama','onay','asama','yaklasan','gecikme','takili','hatirlatici']);
