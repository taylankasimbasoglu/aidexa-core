-- A-33: Yenilikler (surum notlari), notun maddeleri ve kisi bazli okundu/bildirim durumu. Idempotent: ikinci kosuda satir degismez.
-- Yayinlamak yalniz DUYURUR; hicbir kurulum/guncelleme tetiklemez. Zamanlanmis notlar okuma aninda yayinda sayilir (is parcacigi yok).
CREATE TABLE IF NOT EXISTS aidexa_people.release_notes (
 id uuid PRIMARY KEY,
 app_version varchar(64) NOT NULL CHECK(app_version ~ '^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$'),
 title text NOT NULL CHECK(length(btrim(title)) BETWEEN 1 AND 200),
 status text NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','scheduled','published')),
 scheduled_at timestamptz,
 published_at timestamptz,
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 created_by varchar(128) NOT NULL DEFAULT 'sistem',
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CONSTRAINT release_notes_status_times CHECK(
  (status='draft' AND scheduled_at IS NULL AND published_at IS NULL) OR
  (status='scheduled' AND scheduled_at IS NOT NULL AND published_at IS NULL) OR
  (status='published' AND published_at IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS release_notes_status_idx ON aidexa_people.release_notes(status,published_at DESC);
CREATE TABLE IF NOT EXISTS aidexa_people.release_note_items (
 id uuid PRIMARY KEY,
 note_id uuid NOT NULL REFERENCES aidexa_people.release_notes(id) ON DELETE CASCADE,
 kind text NOT NULL CHECK(kind IN ('yeni','guncellendi','duzeltildi')),
 body text NOT NULL CHECK(length(btrim(body)) BETWEEN 1 AND 500),
 module varchar(64) NOT NULL DEFAULT 'genel' CHECK(module ~ '^[a-z0-9][a-z0-9-]{0,63}$'),
 sort_order integer NOT NULL DEFAULT 0 CHECK(sort_order BETWEEN 0 AND 999)
);
CREATE INDEX IF NOT EXISTS release_note_items_note_idx ON aidexa_people.release_note_items(note_id,sort_order);
-- Kisi durumu: read_at = Yenilikler listesi acildi (menudeki nokta); notified_at = guncelleme kutusu yanitlandi. Kisi karti zorunlu degildir (FK yok).
CREATE TABLE IF NOT EXISTS aidexa_people.release_note_reads (
 person_subject varchar(128) NOT NULL,
 note_id uuid NOT NULL REFERENCES aidexa_people.release_notes(id) ON DELETE CASCADE,
 read_at timestamptz,
 notified_at timestamptz,
 PRIMARY KEY(person_subject,note_id)
);
CREATE INDEX IF NOT EXISTS release_note_reads_note_idx ON aidexa_people.release_note_reads(note_id);

-- Tohum: mevcut main surumu (2a7075e) icin TASLAK not; yayinlanmaz. Yayinlamadan once yonetici surum alanini calisan surumle eslestirir.
INSERT INTO aidexa_people.release_notes(id,app_version,title,status)
VALUES ('a3300000-0000-4000-8000-000000000001','2a7075e','Personel ve ortak ekran yenilikleri (PR 24–28)','draft')
ON CONFLICT (id) DO NOTHING;
INSERT INTO aidexa_people.release_note_items(id,note_id,kind,body,module,sort_order)
SELECT v.id::uuid,'a3300000-0000-4000-8000-000000000001',v.kind,v.body,v.module,v.ord FROM (VALUES
 ('a3300000-0000-4000-8000-000000000101','yeni','Personel kartı açarken “Kullanıcı seç” ile giriş hesabını listeden seçebilirsiniz; ad ve soyad otomatik gelir.','personel',10),
 ('a3300000-0000-4000-8000-000000000102','yeni','Birimlere tür verilebiliyor (Kurul, Müdürlük, Şube gibi) ve birimler “Organizasyon ağacı” ekranında bağlı oldukları yerle birlikte görülebiliyor.','personel',20),
 ('a3300000-0000-4000-8000-000000000103','yeni','Her personele sicil numarası veriliyor (P + 4 haneli yer kodu + 3 haneli sıra). Birim seçince sistem bir numara önerir; aynı numara iki kişiye verilemez.','personel',30),
 ('a3300000-0000-4000-8000-000000000104','yeni','Form alanlarının yanındaki “?” düğmesine tıklayınca alanın ne olduğunu, örneğini ve zorunlu olup olmadığını görebilirsiniz.','genel',40),
 ('a3300000-0000-4000-8000-000000000105','yeni','Ekranların üstünde “geri” düğmesi ve bulunduğunuz yeri gösteren yol çubuğu (ekmek kırıntısı) var.','genel',50),
 ('a3300000-0000-4000-8000-000000000106','guncellendi','Tüm ekranlarda “Ekle” ve “Düzenle” düğmeleri aynı görünüme getirildi.','genel',60),
 ('a3300000-0000-4000-8000-000000000107','guncellendi','Personel formunda konum seçimi adım adım ilerliyor: Konum türü, Konum, Birim, Alt birim.','personel',70),
 ('a3300000-0000-4000-8000-000000000108','yeni','Bir personele birden fazla unvan verilebiliyor; listede olmayan unvan, bir grup seçilerek eklenebiliyor.','personel',80),
 ('a3300000-0000-4000-8000-000000000109','guncellendi','Seçenek sayısı çok olan listelerde yazarak arama yapılabiliyor.','genel',90)
) AS v(id,kind,body,module,ord)
WHERE EXISTS (SELECT 1 FROM aidexa_people.release_notes WHERE id='a3300000-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
