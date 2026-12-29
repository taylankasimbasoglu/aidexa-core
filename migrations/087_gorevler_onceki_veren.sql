-- EXA-109: bagimsiz inceleme duzeltmeleri. Yalniz ekleme; hicbir kayit silinmez, 080-086 degismez.
-- Gorev el degistirdikce onceki sorumlu ve o gunku veren burada sirayla durur. Gorev onceki bir kisiye donunce o gunku veren, kabul ve amir onayi geri gelir;
-- boylece kimse baskasinin verdigi isi baska birim uzerinden dolastirip kendi basina onaylayamaz.
CREATE TABLE aidexa_people.gorev_onceki_veren (
 gorev uuid NOT NULL REFERENCES aidexa_people.staff_task(id) ON DELETE CASCADE, sira integer NOT NULL,
 veren varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 sorumlu varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 kabul text NOT NULL DEFAULT '', amir_onay text NOT NULL DEFAULT '', disaridan boolean NOT NULL DEFAULT false,
 PRIMARY KEY(gorev,sira)
);

-- Listeden cikarilma ve iptal haberi, etkinligin o anki adini ve zamanini tasir; sonradan degisen bilgi cikarilan kisiye gorunmez.
ALTER TABLE aidexa_people.gorev_bildirim ADD COLUMN etkinlik_ad varchar(180), ADD COLUMN etkinlik_gun date, ADD COLUMN etkinlik_saat time;
