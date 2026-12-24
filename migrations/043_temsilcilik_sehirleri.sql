-- EXA-119 (kullanici talebi 23.12.2026): Deniz Feneri Dernegi temsilciligi olan ve kutuphanede bulunmayan sehirler.
-- Yalniz ekleme: mevcut sehir, fotograf ve ayarlar degismez. Yonetici ayni sehri elle eklediyse atlanir. Idempotent.
INSERT INTO aidexa_people.city(code,name,latitude,longitude) VALUES
('afyonkarahisar','Afyonkarahisar',38.7569,30.5387),('sanliurfa','Şanlıurfa',37.1674,38.7955)
ON CONFLICT DO NOTHING;
INSERT INTO aidexa_people.city_image(city_code,slot)
SELECT c.code,s FROM aidexa_people.city c CROSS JOIN generate_series(1,3) AS s WHERE c.code IN ('afyonkarahisar','sanliurfa')
ON CONFLICT DO NOTHING;
