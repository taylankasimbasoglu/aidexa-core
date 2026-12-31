-- EXA-144: Araç ve Filo Yönetim Sistemi. Yalnız ekleme; mevcut tablolar değişmez.
-- Kişi ve birim İnsan Kaynakları kaydıdır, burada yalnız kimlikleri durur. Ehliyet, SRC ve psikoteknik tutulmaz; yalnız vehicle_authority_status okunur (A-64).
-- Demirbaş kaydı İnsan Kaynakları Zimmet Paneli'ndedir (hr_record 'zdemirbas'); araçta duran demirbaşın kaydında aracın kimliği yazar, ikinci liste yoktur.
-- Kayıt silinmez: iptal edilen satır işaretlenir ve filo_iptal'e nedeni yazılır. Numara bir daha kullanılmaz.
CREATE TABLE aidexa_people.filo_tanim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 liste varchar(12) NOT NULL CHECK(liste IN ('arac','yakit','cins','gorev','gider','neden','is','parca','hasar','belge')),
 ad varchar(80) NOT NULL CHECK(btrim(ad)<>''), aktif boolean NOT NULL DEFAULT true, oto boolean NOT NULL DEFAULT false,
 version bigint NOT NULL DEFAULT 1
);
CREATE UNIQUE INDEX filo_tanim_ad ON aidexa_people.filo_tanim(liste,lower(ad));
INSERT INTO aidexa_people.filo_tanim(liste,ad,oto) SELECT l,x,x='Otomobil' FROM (VALUES
 (1,'arac',ARRAY['Otomobil','Panelvan','Kamyonet','Minibüs','Kamyon','Otobüs']),
 (2,'yakit',ARRAY['Dizel','Benzin','LPG','Hibrit','Elektrik']),
 (3,'gorev',ARRAY['Yardım dağıtımı','Sosyal inceleme','Bağışçı ziyareti','Malzeme taşıma','Resmî işlem','Diğer']),
 (4,'gider',ARRAY['Otoyol ve köprü','Sigorta','Vergi','Muayene ve ölçüm','Temizlik','Diğer']),
 (5,'neden',ARRAY['Periyodik bakım','Mekanik arıza','Elektrik/elektronik','Fren/lastik','Kaporta/boya','Muayene öncesi kontrol','Diğer']),
 (6,'is',ARRAY['Periyodik bakım','Mekanik','Elektrik','Fren','Lastik','Kaporta ve boya','Diğer']),
 (7,'parca',ARRAY['Orijinal','Muadil','Revizyonlu','Çıkma']),
 (8,'hasar',ARRAY['Trafik kazası','Park hâlinde hasar','Cam hasarı','Diğer']),
 (10,'cins',ARRAY['Dizel','Benzin','LPG','AdBlue']),
 (9,'belge',ARRAY['Ruhsat','Trafik poliçesi','Kasko poliçesi','Muayene raporu','Fatura','Hasar fotoğrafı','Kaza tutanağı','İmzalı zimmet tutanağı','Diğer'])
) v(n,l,a), unnest(a) WITH ORDINALITY u(x,s) ORDER BY n,s;
CREATE TABLE aidexa_people.filo_malzeme (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(80) NOT NULL CHECK(btrim(ad)<>''),
 adet integer NOT NULL DEFAULT 1 CHECK(adet BETWEEN 1 AND 999), zorunlu boolean NOT NULL DEFAULT false, aktif boolean NOT NULL DEFAULT true, version bigint NOT NULL DEFAULT 1
);
CREATE UNIQUE INDEX filo_malzeme_ad ON aidexa_people.filo_malzeme(lower(ad));
INSERT INTO aidexa_people.filo_malzeme(ad,adet,zorunlu) VALUES
 ('Ruhsat',1,true),('Yedek anahtar',1,false),('Bijon anahtarı',1,true),('İlk yardım çantası',1,true),('Üçgen reflektör',2,true),('Çekme halatı',1,false),('HGS etiketi',1,false),('Kar zinciri',1,false);
CREATE TABLE aidexa_people.filo_firma (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(160) NOT NULL CHECK(btrim(ad)<>''), tel varchar(40) NOT NULL DEFAULT '', yaptigi varchar(160) NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX filo_firma_ad ON aidexa_people.filo_firma(lower(ad));

CREATE TABLE aidexa_people.filo_arac (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 plaka varchar(16) NOT NULL CHECK(btrim(plaka)<>''), ad varchar(120) NOT NULL CHECK(btrim(ad)<>''), tip varchar(80) NOT NULL, yil integer NOT NULL CHECK(yil BETWEEN 1950 AND 2100), yakit varchar(80) NOT NULL,
 birim uuid REFERENCES aidexa_people.units(id), km integer NOT NULL CHECK(km BETWEEN 0 AND 9999999), aktif boolean NOT NULL DEFAULT true,
 sasi varchar(17) NOT NULL DEFAULT '' CHECK(sasi='' OR sasi ~ '^[A-HJ-NPR-Z0-9]{17}$'), motor varchar(40) NOT NULL DEFAULT '', tescil date,
 sahip varchar(20) NOT NULL DEFAULT 'Dernek malı' CHECK(sahip IN ('Dernek malı','Kiralık','Tahsisli')), sahip_ad varchar(160) NOT NULL DEFAULT '', demirbas_no varchar(40) NOT NULL DEFAULT '', aciklama varchar(1000) NOT NULL DEFAULT '',
 version bigint NOT NULL DEFAULT 1, updated_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE UNIQUE INDEX filo_arac_plaka ON aidexa_people.filo_arac(replace(plaka,' ',''));
CREATE UNIQUE INDEX filo_arac_sasi ON aidexa_people.filo_arac(sasi) WHERE sasi<>'';
-- Aracın bütün kilometre okumaları tek yerdedir; aracın güncel kilometresi iptal edilmemiş en büyük okumadır.
CREATE TABLE aidexa_people.filo_km (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), tarih date NOT NULL, km integer NOT NULL CHECK(km BETWEEN 0 AND 9999999),
 kaynak varchar(20) NOT NULL CHECK(kaynak IN ('ilk','elle','yakit','zimmet','iade','gorev_bas','gorev_bit','servis_giris','servis_cikis')), kayit bigint, kim varchar(128) NOT NULL, iptal boolean NOT NULL DEFAULT false, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX filo_km_arac ON aidexa_people.filo_km(arac,km DESC);
CREATE TABLE aidexa_people.filo_tarih (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id),
 tur varchar(20) NOT NULL CHECK(tur IN ('Yıllık bakım','Muayene','Trafik sigortası','Kasko','Egzoz ölçümü','Kira sözleşmesi')),
 bitis date NOT NULL, km integer CHECK(km BETWEEN 1 AND 9999999), police varchar(60) NOT NULL DEFAULT '', sirket varchar(160) NOT NULL DEFAULT '',
 sorumlu varchar(128) REFERENCES aidexa_people.person(subject), sorumlu_not varchar(500) NOT NULL DEFAULT '', yapildi date, version bigint NOT NULL DEFAULT 1, updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(arac,tur), CHECK(yapildi IS NULL OR sorumlu IS NOT NULL)
);
CREATE TABLE aidexa_people.filo_servis (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(12) NOT NULL UNIQUE CHECK(no ~ '^SRV-[0-9]{4,}$'), arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id),
 durum varchar(12) NOT NULL DEFAULT 'Açıldı' CHECK(durum IN ('Açıldı','Onaylandı','Serviste','Tamamlandı','İptal')), acan varchar(128) NOT NULL, tarih date NOT NULL, neden text[] NOT NULL CHECK(cardinality(neden)>0), sikayet varchar(2000) NOT NULL, firma bigint NOT NULL REFERENCES aidexa_people.filo_firma(id),
 onay date, onaylayan varchar(128), giris date, gkm integer, yakit varchar(10) NOT NULL DEFAULT '', anahtar integer, ekipman text[] NOT NULL DEFAULT '{}', sinir varchar(40) NOT NULL DEFAULT '', hasar varchar(1000) NOT NULL DEFAULT '',
 cikis date, ckm integer, islem jsonb NOT NULL DEFAULT '[]', iscilik numeric(12,2) NOT NULL DEFAULT 0, diger numeric(12,2) NOT NULL DEFAULT 0, kdv numeric(12,2) NOT NULL DEFAULT 0, toplam numeric(12,2) NOT NULL DEFAULT 0,
 fatura varchar(60) NOT NULL DEFAULT '', fatura_tarihi date, odeme varchar(12) CHECK(odeme IN ('Ödendi','Ödenecek','Ücretsiz')), ucretsiz_neden varchar(40) NOT NULL DEFAULT '', kontrol text[] NOT NULL DEFAULT '{}', sonraki_tarih date, sonraki_km integer, kalan varchar(1000) NOT NULL DEFAULT '', iptal_neden varchar(500) NOT NULL DEFAULT '',
 version bigint NOT NULL DEFAULT 1, updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK((durum='Tamamlandı')=(cikis IS NOT NULL AND odeme IS NOT NULL)), CHECK(odeme IS NULL OR (odeme='Ücretsiz')=(toplam=0)), CHECK(odeme IS DISTINCT FROM 'Ödendi' OR (fatura<>'' AND fatura_tarihi IS NOT NULL))
);
CREATE UNIQUE INDEX filo_servis_acik ON aidexa_people.filo_servis(arac) WHERE durum IN ('Açıldı','Onaylandı','Serviste');
CREATE TABLE aidexa_people.filo_parca (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, servis bigint NOT NULL REFERENCES aidexa_people.filo_servis(id), ad varchar(160) NOT NULL, adet numeric(8,2) NOT NULL CHECK(adet>0), tur varchar(80) NOT NULL, tutar numeric(12,2) NOT NULL CHECK(tutar>=0)
);
CREATE INDEX filo_parca_servis ON aidexa_people.filo_parca(servis);
CREATE TABLE aidexa_people.filo_zimmet (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(12) NOT NULL UNIQUE CHECK(no ~ '^AZM-[0-9]{4,}$'), arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject),
 veris date NOT NULL, vkm integer NOT NULL, iade date, ikm integer, tutanak varchar(16) NOT NULL DEFAULT 'İmza bekliyor' CHECK(tutanak IN ('İmza bekliyor','İmzalı')), malzeme jsonb NOT NULL DEFAULT '[]', eksik jsonb NOT NULL DEFAULT '[]',
 version bigint NOT NULL DEFAULT 1, updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), CHECK((iade IS NULL)=(ikm IS NULL)), CHECK(iade IS NULL OR iade>=veris)
);
CREATE UNIQUE INDEX filo_zimmet_acik ON aidexa_people.filo_zimmet(arac) WHERE iade IS NULL;
CREATE INDEX filo_zimmet_kisi ON aidexa_people.filo_zimmet(kisi);
CREATE TABLE aidexa_people.filo_gorev (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(12) NOT NULL UNIQUE CHECK(no ~ '^GRV-[0-9]{4,}$'), arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject),
 bas timestamp NOT NULL, bkm integer NOT NULL, bit timestamp, ekm integer, amac varchar(80) NOT NULL, sorun varchar(1000) NOT NULL DEFAULT '', iptal boolean NOT NULL DEFAULT false, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK((bit IS NULL)=(ekm IS NULL)), CHECK(bit IS NULL OR (bit>=bas AND ekm>=bkm))
);
CREATE UNIQUE INDEX filo_gorev_arac_acik ON aidexa_people.filo_gorev(arac) WHERE bit IS NULL AND NOT iptal;
CREATE UNIQUE INDEX filo_gorev_kisi_acik ON aidexa_people.filo_gorev(kisi) WHERE bit IS NULL AND NOT iptal;
-- Görev formu için bir kez kaydedilen telefonlar: anahtarın kendisi telefonda, özeti burada durur.
CREATE TABLE aidexa_people.filo_telefon (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, anahtar char(64) NOT NULL UNIQUE CHECK(anahtar ~ '^[0-9a-f]{64}$'), ad varchar(80) NOT NULL, soyad varchar(80) NOT NULL, birim varchar(120) NOT NULL, lokasyon varchar(120) NOT NULL, cihaz varchar(40) NOT NULL,
 durum varchar(10) NOT NULL DEFAULT 'Bekliyor' CHECK(durum IN ('Bekliyor','Onaylı','Kapalı')), kisi varchar(128) REFERENCES aidexa_people.person(subject), onay_at timestamptz, son timestamptz, at timestamptz NOT NULL DEFAULT clock_timestamp(),
 version bigint NOT NULL DEFAULT 1, updated_by varchar(128), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), CHECK(durum<>'Onaylı' OR kisi IS NOT NULL)
);
CREATE INDEX filo_telefon_durum ON aidexa_people.filo_telefon(durum);
CREATE TABLE aidexa_people.filo_yakit (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), tarih date NOT NULL, km integer NOT NULL, litre numeric(8,2) NOT NULL CHECK(litre>0), cins varchar(80) NOT NULL, tutar numeric(12,2) NOT NULL CHECK(tutar>0),
 dolu boolean NOT NULL, istasyon varchar(120) NOT NULL DEFAULT '', kim varchar(128) NOT NULL, iptal boolean NOT NULL DEFAULT false, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX filo_yakit_arac ON aidexa_people.filo_yakit(arac,km);
CREATE TABLE aidexa_people.filo_gider (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), tur varchar(80) NOT NULL, tarih date NOT NULL, tutar numeric(12,2) NOT NULL CHECK(tutar>0), aciklama varchar(500) NOT NULL DEFAULT '', kim varchar(128) NOT NULL, iptal boolean NOT NULL DEFAULT false, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- Araç işlem geçmişine elle yazılan işler ve tarih yenilemeleri; belge ve fotoğraf filo_dosya.bag = no ile bağlanır.
CREATE TABLE aidexa_people.filo_islem (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(12) NOT NULL UNIQUE CHECK(no ~ '^ISL-[0-9]{4,}$'), arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), tarih date NOT NULL, baslik varchar(160) NOT NULL CHECK(btrim(baslik)<>''), aciklama varchar(2000) NOT NULL DEFAULT '', kim varchar(128) NOT NULL, iptal boolean NOT NULL DEFAULT false, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX filo_islem_arac ON aidexa_people.filo_islem(arac,tarih);
CREATE TABLE aidexa_people.filo_ceza (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), zaman timestamp NOT NULL, yer varchar(200) NOT NULL DEFAULT '', ihlal varchar(200) NOT NULL, tutar numeric(12,2) NOT NULL CHECK(tutar>0), tutanak_no varchar(60) NOT NULL,
 odeme varchar(12) NOT NULL CHECK(odeme IN ('Ödendi','Ödenecek')), kim varchar(128) NOT NULL, iptal boolean NOT NULL DEFAULT false, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE UNIQUE INDEX filo_ceza_no ON aidexa_people.filo_ceza(lower(tutanak_no)) WHERE NOT iptal;
CREATE TABLE aidexa_people.filo_hasar (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(12) NOT NULL UNIQUE CHECK(no ~ '^HSR-[0-9]{4,}$'), arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), zaman timestamp NOT NULL, yer varchar(200) NOT NULL, kullanan varchar(128) REFERENCES aidexa_people.person(subject), tur varchar(80) NOT NULL, aciklama varchar(2000) NOT NULL,
 karsi varchar(40) NOT NULL DEFAULT '', tutanak varchar(40) NOT NULL DEFAULT 'Yok', sigorta varchar(160) NOT NULL DEFAULT '', dosya varchar(60) NOT NULL DEFAULT '', durum varchar(12) NOT NULL DEFAULT 'Bildirildi' CHECK(durum IN ('Bildirildi','Sigortada','Onarımda','Kapandı')),
 servis bigint REFERENCES aidexa_people.filo_servis(id), sonuc varchar(1000) NOT NULL DEFAULT '', bildiren varchar(128) NOT NULL, version bigint NOT NULL DEFAULT 1, updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), CHECK(durum<>'Kapandı' OR sonuc<>'')
);
CREATE TABLE aidexa_people.filo_lastik (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), ad varchar(20) NOT NULL CHECK(ad IN ('Yaz lastiği','Kış lastiği','Dört mevsim','Stepne')),
 yer_tur smallint NOT NULL CHECK(yer_tur IN (0,1,2)), yer varchar(160) NOT NULL DEFAULT '', tarih date NOT NULL, marka varchar(120) NOT NULL, lastikler jsonb NOT NULL CHECK(jsonb_typeof(lastikler)='array'), version bigint NOT NULL DEFAULT 1, updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK((yer_tur=2)=(ad='Stepne')), CHECK(yer_tur<>0 OR yer<>'')
);  -- yer_tur: 0 saklanıyor, 1 araca takılı, 2 stepne
CREATE UNIQUE INDEX filo_lastik_takili ON aidexa_people.filo_lastik(arac) WHERE yer_tur=1;
CREATE UNIQUE INDEX filo_lastik_stepne ON aidexa_people.filo_lastik(arac) WHERE yer_tur=2;
-- Lastik ve demirbaş hareketleri: tur 'lastik' ya da 'demirbas'
CREATE TABLE aidexa_people.filo_hareket (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tur varchar(10) NOT NULL CHECK(tur IN ('lastik','demirbas')), arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), demirbas uuid, tarih date NOT NULL, aciklama varchar(500) NOT NULL, kim varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), CHECK((tur='demirbas')=(demirbas IS NOT NULL))
);
CREATE INDEX filo_hareket_arac ON aidexa_people.filo_hareket(arac,id);
-- Belge ve fotoğraf: içerik ve dosya adı şifreli durur (Doküman Yönetimi ile aynı kasa).
CREATE TABLE aidexa_people.filo_dosya (
 id uuid PRIMARY KEY, arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), bag varchar(60) NOT NULL DEFAULT '', tur varchar(80) NOT NULL, bicim varchar(20) NOT NULL CHECK(bicim IN ('application/pdf','image/jpeg','image/png')), boyut integer NOT NULL CHECK(boyut BETWEEN 1 AND 716800),
 anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no), veri bytea NOT NULL, ad_anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no), ad bytea NOT NULL, ekleyen varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX filo_dosya_arac ON aidexa_people.filo_dosya(arac,at);
CREATE TABLE aidexa_people.filo_iptal (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tablo varchar(8) NOT NULL CHECK(tablo IN ('yakit','gider','ceza','gorev','km','servis','islem')), kayit bigint NOT NULL, arac bigint NOT NULL REFERENCES aidexa_people.filo_arac(id), ozet varchar(500) NOT NULL, tarih date NOT NULL, tutar numeric(12,2) NOT NULL DEFAULT 0, neden varchar(500) NOT NULL CHECK(btrim(neden)<>''), kim varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE UNIQUE INDEX filo_iptal_tek ON aidexa_people.filo_iptal(tablo,kayit) WHERE tablo<>'servis';  -- servis: fatura düzeltmesi, birden çok olabilir
CREATE TABLE aidexa_people.filo_ayar (
 id smallint PRIMARY KEY CHECK(id=1), gun integer[] NOT NULL DEFAULT '{30,7,1}' CHECK(cardinality(gun)>0), eposta_gun integer NOT NULL DEFAULT 2 CHECK(eposta_gun IN (1,2,3,7)), km integer NOT NULL DEFAULT 1000 CHECK(km BETWEEN 1 AND 100000),
 kime text[] NOT NULL DEFAULT '{sorumlu,zimmetli}' CHECK(cardinality(kime)>0 AND kime <@ '{sorumlu,onay,zimmetli}'), sorumlular text[] NOT NULL DEFAULT '{}', onaycilar text[] NOT NULL DEFAULT '{}', version bigint NOT NULL DEFAULT 1, updated_by varchar(128)
);
INSERT INTO aidexa_people.filo_ayar(id) VALUES(1);
-- Panel bildirimi ve e-posta kuyruğu. Aynı anahtar aynı kişiye ikinci kez yazılamaz.
CREATE TABLE aidexa_people.filo_bildirim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject), anahtar varchar(120) NOT NULL, metin varchar(500) NOT NULL, adres varchar(80) NOT NULL, tarih date, okundu_at timestamptz, at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(kisi,anahtar)
);
CREATE TABLE aidexa_people.filo_eposta (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject), anahtar varchar(120) NOT NULL, konu varchar(200) NOT NULL, metin varchar(2000) NOT NULL, durum varchar(12) NOT NULL DEFAULT 'bekliyor' CHECK(durum IN ('bekliyor','gonderiliyor','gonderildi','hata')), deneme integer NOT NULL DEFAULT 0, sonraki timestamptz NOT NULL DEFAULT clock_timestamp(), gonderildi_at timestamptz, at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(kisi,anahtar)
);
CREATE INDEX filo_eposta_sira ON aidexa_people.filo_eposta(sonraki) WHERE durum IN ('bekliyor','gonderiliyor');
CREATE TABLE aidexa_people.filo_zil (kisi varchar(128) NOT NULL, anahtar varchar(120) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(kisi,anahtar));  -- zil listesinde görülenler
-- Her işlem: istek numarası aynı isteğin iki kez işlenmesini önler, veri alanı gönderilen değerleri saklar.
CREATE TABLE aidexa_people.filo_gecmis (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, istek uuid NOT NULL UNIQUE, islem varchar(24) NOT NULL, veri jsonb NOT NULL, yanit jsonb NOT NULL, kim varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
