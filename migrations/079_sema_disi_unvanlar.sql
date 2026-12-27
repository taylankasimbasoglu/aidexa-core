-- EXA-121 / A-273 (kullanici karari 28.12.2026: "sil biz sonra gerekli olursa ekleriz", "Onerdigin gibi yap"):
-- organizasyon semasinda yeri olmayan 47 unvan katalogdan silinir. SILME ICERIR; kurulumdan once yedek alinir.
-- Kisiye, kadroya, goreve, pozisyon talebine, personel hareketine, birlestirmeye veya role bagli unvan SILINMEZ, oldugu gibi kalir ve NOTICE ile bildirilir.
-- Kisi, birim, kadro ve gecmis kaydi degismez. Kullanici sonradan ayni adla yeniden ekleyebilir.
CREATE TEMP TABLE sil_079 ON COMMIT DROP AS
SELECT x.ad,translate(x.ad,'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz') AS anahtar FROM (VALUES
 ('Birim Sorumlusu'), ('Danışman'), ('Depo Elemanı'), ('Depo Sorumlusu'),
 ('Destek Personeli'), ('Direktör'), ('Ekip Lideri'), ('Eleman'),
 ('Genel Müdür Yardımcısı'), ('Gönüllü Koordinatörü'), ('Güvenlik Görevlisi'), ('Hukuk Müşaviri'),
 ('Koordinatör'), ('Kıdemli Uzman'), ('Lojistik Elemanı'), ('Mağaza Elemanı'),
 ('Memur'), ('Merkez Müdürü'), ('Muhasebe Elemanı'), ('Müdür'),
 ('Müdür Yardımcısı'), ('Mühendis'), ('Proje Personeli'), ('Proje Uzman Yardımcısı'),
 ('Proje Uzmanı'), ('Proje Yöneticisi'), ('Psikolog'), ('Saha Görevlisi'),
 ('Saha Koordinatörü'), ('Sekreter'), ('Sosyal Çalışmacı'), ('Sosyal İnceleme Görevlisi'),
 ('Stajyer'), ('Teknisyen'), ('Temizlik Personeli'), ('Temsilci Yardımcısı'),
 ('Tercüman'), ('Uzman'), ('Uzman Yardımcısı'), ('Yönetici Asistanı'),
 ('Yönetim Kurulu Başkanı'), ('Yönetim Kurulu Üyesi'), ('İletişim ve Kayıt Personeli'), ('İletişim ve Kayıt Uzman Yardımcısı'),
 ('İletişim ve Kayıt Uzmanı'), ('İşletme Müdürü'), ('Şoför')
) AS x(ad);

DO $$
DECLARE r record; n int := 0; k int := 0;
BEGIN
 FOR r IN SELECT t.id,t.name FROM aidexa_people.titles t JOIN sil_079 s ON s.anahtar=t.name_key ORDER BY t.name_key LOOP
  IF EXISTS (SELECT 1 FROM aidexa_people.person_titles WHERE title_id=r.id)
   OR EXISTS (SELECT 1 FROM aidexa_people.unit_titles WHERE title_id=r.id)
   OR EXISTS (SELECT 1 FROM aidexa_people.title_duty WHERE title_id=r.id)
   OR EXISTS (SELECT 1 FROM aidexa_people.position_request WHERE title_id=r.id)
   OR EXISTS (SELECT 1 FROM aidexa_people.movement_request WHERE title_ids ? r.id::text)
   OR EXISTS (SELECT 1 FROM aidexa_people.titles WHERE merged_into=r.id)
   OR EXISTS (SELECT 1 FROM aidexa_people.units WHERE manager_title=r.name)
  THEN k := k+1; RAISE NOTICE 'kullaniliyor, silinmedi: %',r.name;
  ELSE DELETE FROM aidexa_people.titles WHERE id=r.id; n := n+1; END IF;
 END LOOP;
 RAISE NOTICE 'silinen unvan: %, kullanildigi icin kalan: %',n,k;
END $$;

-- Kurumsal Bagisci Iletisim Mudurlugu kadrosu: Uzmani, Uzman Yardimcisi, Personeli (A-81'deki "yalniz mudur" kadrosunun yerine).
INSERT INTO aidexa_people.unit_titles(unit_id,title_id,sort_order)
SELECT u.id,t.id,(SELECT COALESCE(max(m.sort_order),0) FROM aidexa_people.unit_titles m WHERE m.unit_id=u.id)+10*x.sira
FROM (VALUES (1,'Kurumsal Bağışçı İletişim Uzmanı'),(2,'Kurumsal Bağışçı İletişim Uzman Yardımcısı'),(3,'Kurumsal Bağışçı İletişim Personeli')) AS x(sira,ad)
JOIN aidexa_people.units u ON u.code='KBIM' AND u.active JOIN aidexa_people.titles t ON t.name=x.ad AND t.active
ON CONFLICT DO NOTHING;
