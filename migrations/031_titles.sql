-- A-32: Unvan katalogu (title_groups, titles) ve kisi-unvan iliskisi (person_titles). Idempotent: ikinci kosuda satir degismez.
-- name_key: Turkce buyuk/kucuk harf duyarsiz, bosluklari sadelestirilmis ad anahtari (veritabani yerel ayarindan bagimsiz translate ile).
-- Eski person.title sutunu KORUNUR (silinmez); secilen unvanlarin virgullu metni uygulama tarafindan orada tutulur.
CREATE TABLE IF NOT EXISTS aidexa_people.title_groups (
 id uuid PRIMARY KEY,
 name text NOT NULL CHECK(length(btrim(name)) BETWEEN 1 AND 100),
 name_key text NOT NULL UNIQUE,
 sort_order integer NOT NULL DEFAULT 0 CHECK(sort_order BETWEEN 0 AND 9999),
 active boolean NOT NULL DEFAULT true,
 created_by varchar(128) NOT NULL DEFAULT 'sistem',
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CONSTRAINT title_groups_key_matches CHECK(name_key = translate(regexp_replace(btrim(name),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz'))
);
CREATE TABLE IF NOT EXISTS aidexa_people.titles (
 id uuid PRIMARY KEY,
 name text NOT NULL CHECK(length(btrim(name)) BETWEEN 1 AND 200),
 name_key text NOT NULL UNIQUE,
 group_id uuid NOT NULL REFERENCES aidexa_people.title_groups(id) ON DELETE RESTRICT,
 active boolean NOT NULL DEFAULT true,
 merged_into uuid REFERENCES aidexa_people.titles(id) ON DELETE RESTRICT,
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 created_by varchar(128) NOT NULL DEFAULT 'sistem',
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CONSTRAINT titles_key_matches CHECK(name_key = translate(regexp_replace(btrim(name),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz')),
 CONSTRAINT titles_not_merged_into_self CHECK(merged_into IS DISTINCT FROM id)
);
CREATE INDEX IF NOT EXISTS titles_group_idx ON aidexa_people.titles(group_id);
CREATE TABLE IF NOT EXISTS aidexa_people.person_titles (
 person_subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 title_id uuid NOT NULL REFERENCES aidexa_people.titles(id) ON DELETE RESTRICT,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(person_subject,title_id)
);
CREATE INDEX IF NOT EXISTS person_titles_title_idx ON aidexa_people.person_titles(title_id);

INSERT INTO aidexa_people.title_groups(id,name,name_key,sort_order)
SELECT gen_random_uuid(),v.name,translate(regexp_replace(btrim(v.name),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz'),v.ord FROM (VALUES
 ('Üst Yönetim'::text,10),('Yönetici',20),('Uzman Kadrosu',30),('Destek ve Operasyon',40),('Saha',50),('Geçici ve Proje',60)
) AS v(name,ord) ON CONFLICT (name_key) DO NOTHING;

INSERT INTO aidexa_people.titles(id,name,name_key,group_id)
SELECT gen_random_uuid(),v.name,translate(regexp_replace(btrim(v.name),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz'),
 (SELECT g.id FROM aidexa_people.title_groups g WHERE g.name=v.grp)
FROM (VALUES
 ('Danışman','Üst Yönetim'),('Genel Müdür','Üst Yönetim'),('Genel Müdür Yardımcısı','Üst Yönetim'),('Yönetim Kurulu Başkanı','Üst Yönetim'),('Yönetim Kurulu Üyesi','Üst Yönetim'),('Şube Başkanı','Üst Yönetim'),
 ('Birim Sorumlusu','Yönetici'),('Direktör','Yönetici'),('Ekip Lideri','Yönetici'),('Koordinatör','Yönetici'),('Merkez Müdürü','Yönetici'),('Müdür','Yönetici'),('Müdür Yardımcısı','Yönetici'),('Proje Yöneticisi','Yönetici'),('Temsilci','Yönetici'),('Temsilci Yardımcısı','Yönetici'),
 ('Hukuk Müşaviri','Uzman Kadrosu'),('Kıdemli Uzman','Uzman Kadrosu'),('Mühendis','Uzman Kadrosu'),('Psikolog','Uzman Kadrosu'),('Sosyal Çalışmacı','Uzman Kadrosu'),('Tercüman','Uzman Kadrosu'),('Uzman','Uzman Kadrosu'),('Uzman Yardımcısı','Uzman Kadrosu'),
 ('Depo Elemanı','Destek ve Operasyon'),('Depo Sorumlusu','Destek ve Operasyon'),('Destek Personeli','Destek ve Operasyon'),('Eleman','Destek ve Operasyon'),('Güvenlik Görevlisi','Destek ve Operasyon'),('Mağaza Elemanı','Destek ve Operasyon'),('Mağaza Sorumlusu','Destek ve Operasyon'),('Memur','Destek ve Operasyon'),('Muhasebe Elemanı','Destek ve Operasyon'),('Sekreter','Destek ve Operasyon'),('Teknisyen','Destek ve Operasyon'),('Temizlik Personeli','Destek ve Operasyon'),('Yönetici Asistanı','Destek ve Operasyon'),('Şoför','Destek ve Operasyon'),
 ('Arama Kurtarma Personeli','Saha'),('Gönüllü Koordinatörü','Saha'),('Lojistik Elemanı','Saha'),('Saha Koordinatörü','Saha'),('Saha Görevlisi','Saha'),('Sosyal İnceleme Görevlisi','Saha'),
 ('Proje Personeli','Geçici ve Proje'),('Stajyer','Geçici ve Proje')
) AS v(name,grp) ON CONFLICT (name_key) DO NOTHING;

-- Eski person.title metinlerini aktar: katalogda yoksa "Aktarılan" grubunda olusturulur, sonra kisiye baglanir.
DO $$
DECLARE k text := 'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ'; l text := 'abcçdefgğhıijklmnoöpqrsştuüvwxyz'; gid uuid;
BEGIN
 IF EXISTS (SELECT 1 FROM aidexa_people.person p WHERE p.title IS NOT NULL AND btrim(p.title)<>'' AND NOT EXISTS (
     SELECT 1 FROM aidexa_people.titles t WHERE t.name_key=translate(regexp_replace(btrim(p.title),'\s+',' ','g'),k,l))) THEN
  INSERT INTO aidexa_people.title_groups(id,name,name_key,sort_order) VALUES(gen_random_uuid(),'Aktarılan',translate('Aktarılan',k,l),90) ON CONFLICT (name_key) DO NOTHING;
  SELECT id INTO gid FROM aidexa_people.title_groups WHERE name_key=translate('Aktarılan',k,l);
  INSERT INTO aidexa_people.titles(id,name,name_key,group_id,created_by)
  SELECT gen_random_uuid(),x.name,x.key,gid,'migrasyon' FROM (
   SELECT DISTINCT ON (translate(regexp_replace(btrim(p.title),'\s+',' ','g'),k,l)) regexp_replace(btrim(p.title),'\s+',' ','g') AS name, translate(regexp_replace(btrim(p.title),'\s+',' ','g'),k,l) AS key
   FROM aidexa_people.person p WHERE p.title IS NOT NULL AND btrim(p.title)<>'' ORDER BY translate(regexp_replace(btrim(p.title),'\s+',' ','g'),k,l), p.subject) x
  ON CONFLICT (name_key) DO NOTHING;
 END IF;
 INSERT INTO aidexa_people.person_titles(person_subject,title_id)
 SELECT p.subject,t.id FROM aidexa_people.person p JOIN aidexa_people.titles t ON t.name_key=translate(regexp_replace(btrim(p.title),'\s+',' ','g'),k,l)
 WHERE p.title IS NOT NULL AND btrim(p.title)<>'' ON CONFLICT DO NOTHING;
END $$;
