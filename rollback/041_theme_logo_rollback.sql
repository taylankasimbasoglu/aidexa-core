-- GERI DONUS 041 (DS-07 / EXA-64 logo). Otomatik calismaz; yalnizca onayli geri donus adiminda elle uygulanir.
-- UYARI: bu betik logo tablolarini ve tum yuklenmis logo iceriklerini SILER. Denetim kaydi (theme_audit) silinmez. Canli geri donus oncesi
-- yedek (pg_dump) alinmali ve kullanici onayi alinmalidir (A-110: veri silen adim). Tema renk/tipografi verisi etkilenmez.
DROP TRIGGER IF EXISTS theme_logo_revision_no_delete ON aidexa_people.theme_logo_revision;
DROP TRIGGER IF EXISTS theme_logo_asset_no_delete ON aidexa_people.theme_logo_asset;
DROP FUNCTION IF EXISTS aidexa_people.theme_logo_no_delete();
DROP TABLE IF EXISTS aidexa_people.theme_notification_read;
DROP TABLE IF EXISTS aidexa_people.theme_notification;
DROP TABLE IF EXISTS aidexa_people.theme_logo_active;
DROP TABLE IF EXISTS aidexa_people.theme_logo_revision;
DROP TABLE IF EXISTS aidexa_people.theme_logo_asset;
