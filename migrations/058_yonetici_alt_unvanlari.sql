-- EXA-121 (kullanici karari 25.12.2026): her yonetici unvaninin alaninda Uzmani, Uzman Yardimcisi ve Personeli unvanlari da bulunur.
-- Yalniz ekleme: var olan unvan, grup ve kadro satiri degismez; ikinci kosuda satir eklenmez.
-- KBIM kadrosu A-81 karariyla yalniz mudurdur; unvanlari listeye eklenir, kadroya yazilmaz.
-- Uc unvani zaten tam olan alanlar (Proje ve Etkinlikler, Lojistik ve Dagitim, Uluslararasi Faaliyetler) listede yoktur.
CREATE TEMP TABLE alan_058 ON COMMIT DROP AS
SELECT a.sira,a.alan,a.birim,k.sira AS alt,a.alan||' '||k.ek AS ad,k.grup,
 translate(regexp_replace(btrim(a.alan||' '||k.ek),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz') AS anahtar
FROM (VALUES
 (1,'İnsan Kaynakları'::text,'IKM'::text),
 (2,'İdari İşler','IDM'),
 (3,'Satın Alma','IDM'),
 (4,'Muhasebe ve Finans','MIFM'),
 (5,'Bağışçı İlişkileri','BIM'),
 (6,'Ayni Bağış','BIM'),
 (7,'Yetim İlişkileri','YETIM'),
 (8,'Kurumsal İletişim','KIM'),
 (9,'Gönüllü İlişkileri','PEM'),
 (10,'Kurumsal Bağışçı İletişim',NULL),
 (11,'Yardım Hizmetleri','YHM'),
 (12,'Ulus İrtibat','LDM'),
 (13,'Arama Kurtarma','AKM'),
 (14,'Uluslararası İlişkiler','UFM'),
 (15,'Kurumsal Gelişim','KGM'),
 (16,'Bilgi Teknolojileri','BTM'),
 (17,'Proje',NULL)
) AS a(sira,alan,birim)
CROSS JOIN (VALUES (1,'Uzmanı'::text,'Uzman Kadrosu'::text),(2,'Uzman Yardımcısı','Uzman Kadrosu'),(3,'Personeli','Destek ve Operasyon')) AS k(sira,ek,grup);

INSERT INTO aidexa_people.titles(id,name,name_key,group_id)
SELECT gen_random_uuid(),x.ad,x.anahtar,(SELECT g.id FROM aidexa_people.title_groups g WHERE g.name=x.grup) FROM alan_058 x ORDER BY x.sira,x.alt
ON CONFLICT (name_key) DO NOTHING;

-- Mudurlugun kadrosunda olmayanlar mevcut sirayi bozmadan sona eklenir.
INSERT INTO aidexa_people.unit_titles(unit_id,title_id,sort_order)
SELECT u.id,t.id,(SELECT COALESCE(max(m.sort_order),0) FROM aidexa_people.unit_titles m WHERE m.unit_id=u.id)+10*(row_number() OVER (PARTITION BY u.id ORDER BY x.sira,x.alt))::int
FROM alan_058 x JOIN aidexa_people.units u ON u.code=x.birim AND u.active JOIN aidexa_people.titles t ON t.name_key=x.anahtar AND t.active
WHERE NOT EXISTS (SELECT 1 FROM aidexa_people.unit_titles v WHERE v.unit_id=u.id AND v.title_id=t.id)
ON CONFLICT DO NOTHING;
