-- EXA-151 (ARS-K01…K43): Arşiv Yönetimi. Yalnız ekleme; mevcut tablo ve kayıt değişmez.
-- Kişi, birim, unvan, izin ve vekâlet İnsan Kaynakları kaydıdır; burada yalnız kimlikleri durur (A-283, A-102).
-- Hiçbir arşiv kaydı silinmez: iptal ve imha işaretlenir, numara bir daha kullanılmaz. Etikete basılan numara birincil anahtardır.
CREATE TABLE aidexa_people.arsiv_rol (
 kisi varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 rol varchar(12) CHECK(rol IN ('ay_t','ay_s','ay_g','temsilci','subeidari','subemud','subebsk','idari','yhd','gm','denetmen','birimsor','birimmud','admin')),
 birim uuid NOT NULL REFERENCES aidexa_people.units(id),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- Bir birimde onay veren rolde tek kişi bulunur
CREATE UNIQUE INDEX arsiv_rol_tek ON aidexa_people.arsiv_rol(birim,rol) WHERE rol IN ('ay_t','temsilci','subeidari','subemud','subebsk','idari','yhd','gm');

-- Ekrandan düzenlenen ayarlar: kural, numara, bildirim, donem, yetki, etiket; gunluk: hatırlatmaların en son üretildiği gün. Kaydı olmayan ayarın varsayılanı koddadır.
CREATE TABLE aidexa_people.arsiv_ayar (
 anahtar varchar(20) PRIMARY KEY CHECK(anahtar IN ('kural','numara','bildirim','donem','yetki','etiket','gunluk')), deger jsonb NOT NULL,
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.arsiv_kural_gecmis (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kural varchar(10) NOT NULL, eski varchar(10) NOT NULL, yeni varchar(10) NOT NULL, neden varchar(500) NOT NULL DEFAULT '',
 kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.arsiv_form_surum (
 form varchar(10) NOT NULL CHECK(form IN ('koli','sandik','raf','tutanak','talep','imha','liste')), no integer NOT NULL CHECK(no>0), tasarim jsonb NOT NULL,
 kim varchar(300) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(form,no)
);

CREATE TABLE aidexa_people.arsiv_klasor (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(80) NOT NULL CHECK(btrim(ad)<>''), ad_anahtar varchar(200) NOT NULL UNIQUE,
 kapasite integer CHECK(kapasite BETWEEN 1 AND 100000), aktif boolean NOT NULL DEFAULT true
);
INSERT INTO aidexa_people.arsiv_klasor(ad,ad_anahtar) VALUES('Klasör','klasor');
CREATE TABLE aidexa_people.arsiv_tur (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(120) NOT NULL CHECK(btrim(ad)<>''), ad_anahtar varchar(250) NOT NULL UNIQUE,
 mudurluk varchar(120) NOT NULL, nusha varchar(14) NOT NULL CHECK(nusha IN ('Koçan seti','Asıl + suret','Tek nüsha')), aciklama varchar(200) NOT NULL DEFAULT '',
 kaynak varchar(8) NOT NULL CHECK(kaynak IN ('Otomatik','Manuel')), seri boolean NOT NULL, yaprak integer CHECK(yaprak BETWEEN 1 AND 1000),
 paket integer NOT NULL CHECK(paket BETWEEN 1 AND 100000), olcu varchar(6) NOT NULL CHECK(olcu IN ('koçan','belge','sayfa')), koli integer NOT NULL CHECK(koli BETWEEN 1 AND 1000),
 klasor integer REFERENCES aidexa_people.arsiv_klasor(id), yil_ayri boolean NOT NULL DEFAULT false, saklama integer CHECK(saklama BETWEEN 1 AND 100), aktif boolean NOT NULL DEFAULT true,
 CHECK((nusha='Koçan seti')=(olcu='koçan')), CHECK((olcu='koçan')=(yaprak IS NOT NULL))
);
INSERT INTO aidexa_people.arsiv_tur(ad,ad_anahtar,mudurluk,nusha,aciklama,kaynak,seri,yaprak,paket,olcu,koli) VALUES
 ('Gider Makbuzu','gider makbuzu','Mali ve Finans','Koçan seti','Asıl yaprak + koçan dibi + koçan','Otomatik',true,50,10,'koçan',4),
 ('Gider Pusulası','gider pusulasi','Mali ve Finans','Koçan seti','Asıl yaprak + koçan dibi + koçan','Otomatik',true,50,10,'koçan',4),
 ('Gider Makbuzu A4','gider makbuzu a4','Mali ve Finans','Asıl + suret','Asıl ve suret ayrı föy, aynı koli','Otomatik',true,NULL,500,'belge',6),
 ('Ayni Bağış Alındı Belgesi','ayni bagis alindi belgesi','Lojistik ve Dağıtım','Asıl + suret','Asıl ve suret ayrı föy, aynı koli','Otomatik',true,NULL,500,'belge',6),
 ('Ayni Yardım Teslim Belgesi','ayni yardim teslim belgesi','Lojistik ve Dağıtım','Asıl + suret','Asıl ve suret ayrı föy, aynı koli','Otomatik',true,NULL,500,'belge',6),
 ('Banka dekontu','banka dekontu','Mali ve Finans','Tek nüsha','Manuel paket, tarih aralığı','Manuel',false,NULL,500,'sayfa',6),
 ('Kredi kartı slibi','kredi karti slibi','Mali ve Finans','Tek nüsha','Manuel paket, tarih aralığı','Manuel',false,NULL,500,'sayfa',8),
 ('İş avansı dokümanı','is avansi dokumani','Mali ve Finans','Tek nüsha','Manuel paket, tarih aralığı','Manuel',false,NULL,500,'sayfa',6),
 ('Satın alma dokümanı','satin alma dokumani','Lojistik ve Dağıtım','Tek nüsha','Manuel paket, numara aralığı','Manuel',true,NULL,500,'sayfa',6);

CREATE TABLE aidexa_people.arsiv_depo (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(120) NOT NULL CHECK(btrim(ad)<>''), ad_anahtar varchar(250) NOT NULL UNIQUE,
 kod varchar(20) NOT NULL DEFAULT '', birim uuid NOT NULL REFERENCES aidexa_people.units(id), aciklama varchar(200) NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX arsiv_depo_kod ON aidexa_people.arsiv_depo(kod) WHERE kod<>'';
CREATE TABLE aidexa_people.arsiv_oda (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, depo integer NOT NULL REFERENCES aidexa_people.arsiv_depo(id), ad varchar(120) NOT NULL CHECK(btrim(ad)<>''), ad_anahtar varchar(250) NOT NULL,
 kod varchar(20) NOT NULL DEFAULT '', UNIQUE(depo,ad_anahtar)
);
CREATE UNIQUE INDEX arsiv_oda_kod ON aidexa_people.arsiv_oda(depo,kod) WHERE kod<>'';
CREATE TABLE aidexa_people.arsiv_raf (
 no varchar(40) PRIMARY KEY, ad varchar(120) NOT NULL DEFAULT '', oda integer NOT NULL REFERENCES aidexa_people.arsiv_oda(id), birim uuid NOT NULL REFERENCES aidexa_people.units(id),
 tarih date NOT NULL, iptal jsonb
);
CREATE TABLE aidexa_people.arsiv_sandik (
 no varchar(40) PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id), raf varchar(40) REFERENCES aidexa_people.arsiv_raf(no) ON UPDATE CASCADE, tarih date NOT NULL, iptal jsonb
);
CREATE INDEX arsiv_sandik_raf ON aidexa_people.arsiv_sandik(raf);
CREATE TABLE aidexa_people.arsiv_koli (
 no varchar(40) PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id), tur integer NOT NULL REFERENCES aidexa_people.arsiv_tur(id),
 durum varchar(10) NOT NULL DEFAULT 'Açık' CHECK(durum IN ('Açık','Tamamlandı')), sandik varchar(40) REFERENCES aidexa_people.arsiv_sandik(no) ON UPDATE CASCADE, tarih date NOT NULL, iptal jsonb
);
CREATE INDEX arsiv_koli_sandik ON aidexa_people.arsiv_koli(sandik);

-- Paketi hazır belgeler. yillar: [{"y":yıl,"son":o yılın son numarası}]; kapandi: serinin tamamı paketlendi
CREATE TABLE aidexa_people.arsiv_seri (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id), tur integer NOT NULL REFERENCES aidexa_people.arsiv_tur(id),
 on_ek varchar(12) NOT NULL DEFAULT '', ilk bigint NOT NULL CHECK(ilk>0), son bigint NOT NULL, tarih date NOT NULL, yillar jsonb NOT NULL, hazir boolean NOT NULL DEFAULT false, kapandi boolean NOT NULL DEFAULT false, CHECK(son>=ilk)
);
CREATE INDEX arsiv_seri_acik ON aidexa_people.arsiv_seri(birim) WHERE NOT kapandi;
CREATE INDEX arsiv_seri_aralik ON aidexa_people.arsiv_seri(on_ek,ilk,son) WHERE NOT kapandi;

CREATE TABLE aidexa_people.arsiv_imha (
 no varchar(40) PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id), asama integer NOT NULL DEFAULT 1, onaylar jsonb NOT NULL DEFAULT '[]', yalniz_son boolean NOT NULL,
 tarih date NOT NULL, kim varchar(300) NOT NULL, geri jsonb, bitis date, yontem varchar(200), taniklar varchar(300)
);
-- acik: paket dolmadı, devreden belgeler eklenebilir. asama: 0 onayda değil, 1… onay sırası, sıradan büyükse arşivlendi. yapraklar: koçan başına sayılan yaprak
CREATE TABLE aidexa_people.arsiv_paket (
 no varchar(40) PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id), tur integer NOT NULL REFERENCES aidexa_people.arsiv_tur(id), kaynak varchar(8) NOT NULL CHECK(kaynak IN ('Otomatik','Manuel')),
 on_ek varchar(12), ilk bigint, son bigint, ilk_tarih date, son_tarih date, adet integer CHECK(adet>0), aciklama varchar(200) NOT NULL DEFAULT '', nusha varchar(12) NOT NULL CHECK(nusha IN ('Koçan seti','Asıl','Suret','Tek nüsha')),
 koli varchar(40) REFERENCES aidexa_people.arsiv_koli(no) ON UPDATE CASCADE, tarih date NOT NULL, klasor_ad varchar(80) NOT NULL DEFAULT '', kapasite integer, acik boolean NOT NULL DEFAULT false,
 yillar jsonb, yapraklar jsonb, eksik varchar(1000) NOT NULL DEFAULT '', asama integer NOT NULL DEFAULT 0, onaylar jsonb NOT NULL DEFAULT '[]', geri jsonb,
 imha varchar(40) REFERENCES aidexa_people.arsiv_imha(no), imha_tarih date, iptal jsonb,
 CHECK((kaynak='Otomatik' AND on_ek IS NOT NULL AND ilk IS NOT NULL AND yillar IS NOT NULL) OR (kaynak='Manuel' AND ilk_tarih IS NOT NULL AND son_tarih>=ilk_tarih AND adet IS NOT NULL)), CHECK((ilk IS NULL)=(son IS NULL)), CHECK(son>=ilk)
);
CREATE INDEX arsiv_paket_koli ON aidexa_people.arsiv_paket(koli);
CREATE INDEX arsiv_paket_birim ON aidexa_people.arsiv_paket(birim);
CREATE INDEX arsiv_paket_aralik ON aidexa_people.arsiv_paket(on_ek,ilk,son);
CREATE TABLE aidexa_people.arsiv_imha_paket (
 imha varchar(40) NOT NULL REFERENCES aidexa_people.arsiv_imha(no), paket varchar(40) NOT NULL REFERENCES aidexa_people.arsiv_paket(no), yer varchar(500) NOT NULL DEFAULT '', PRIMARY KEY(imha,paket)
);

-- asama: verilmiş onay sayısı. sahip: talebi yapan rol; acan: kaydı açan kişi
CREATE TABLE aidexa_people.arsiv_talep (
 no varchar(40) PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id), tur integer NOT NULL REFERENCES aidexa_people.arsiv_tur(id), belge varchar(40) NOT NULL, paket varchar(40) NOT NULL REFERENCES aidexa_people.arsiv_paket(no),
 nusha varchar(12) NOT NULL, neden varchar(1000) NOT NULL, tarih date NOT NULL, iade_plan date NOT NULL, asama integer NOT NULL DEFAULT 0, onaylar jsonb NOT NULL DEFAULT '[]',
 sahip varchar(60) NOT NULL, acan_rol varchar(60) NOT NULL, acan varchar(128) NOT NULL, teslim jsonb, iade date, iade_durum varchar(8) CHECK(iade_durum IN ('Tam','Eksik','Hasarlı')), iade_not varchar(1000) NOT NULL DEFAULT '',
 ret jsonb, cekildi jsonb, uzatma jsonb, kayit jsonb NOT NULL DEFAULT '[]', CHECK(iade IS NULL OR teslim IS NOT NULL)
);
CREATE INDEX arsiv_talep_paket ON aidexa_people.arsiv_talep(paket);
CREATE INDEX arsiv_talep_birim ON aidexa_people.arsiv_talep(birim);
CREATE TABLE aidexa_people.arsiv_sayim (
 no varchar(40) PRIMARY KEY, raf varchar(40) NOT NULL REFERENCES aidexa_people.arsiv_raf(no) ON UPDATE CASCADE, birim uuid NOT NULL REFERENCES aidexa_people.units(id), tarih date NOT NULL, kim varchar(300) NOT NULL,
 beklenen text[] NOT NULL, eksik text[] NOT NULL, fazla text[] NOT NULL
);
CREATE TABLE aidexa_people.arsiv_aktarim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, at timestamptz NOT NULL DEFAULT clock_timestamp(), tip varchar(12) NOT NULL CHECK(tip IN ('Zamanlayıcı','Elle','Excel')), birim uuid REFERENCES aidexa_people.units(id),
 turler varchar(500) NOT NULL, adet integer NOT NULL, kim varchar(300) NOT NULL
);
-- Sistem öncesi arşiv: yalnız yıllık toplam
CREATE TABLE aidexa_people.arsiv_eski (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, yil integer NOT NULL CHECK(yil BETWEEN 1950 AND 2100), birim uuid NOT NULL REFERENCES aidexa_people.units(id), tur integer NOT NULL REFERENCES aidexa_people.arsiv_tur(id),
 adet integer NOT NULL CHECK(adet BETWEEN 1 AND 100000000), kim varchar(300) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.arsiv_hareket (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, at timestamptz NOT NULL DEFAULT clock_timestamp(), tur varchar(20) NOT NULL, kayit varchar(128) NOT NULL, islem varchar(1500) NOT NULL,
 birim uuid REFERENCES aidexa_people.units(id), kim varchar(400) NOT NULL, kisi varchar(128) NOT NULL
);
CREATE INDEX arsiv_hareket_kayit ON aidexa_people.arsiv_hareket(kayit,id);
CREATE INDEX arsiv_hareket_birim ON aidexa_people.arsiv_hareket(birim,id);
CREATE TABLE aidexa_people.arsiv_bildirim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, anahtar varchar(160) NOT NULL, baslik varchar(200) NOT NULL, metin varchar(1000) NOT NULL DEFAULT '',
 ekran varchar(12) NOT NULL, kayit varchar(40) NOT NULL DEFAULT '', at timestamptz NOT NULL DEFAULT clock_timestamp(), okundu_at timestamptz, UNIQUE(kisi,anahtar)
);
CREATE INDEX arsiv_bildirim_acik ON aidexa_people.arsiv_bildirim(kisi) WHERE okundu_at IS NULL;
-- Aynı istek ikinci kez gelirse yeniden yapılmaz, ilk sonucu döner
CREATE TABLE aidexa_people.arsiv_islem (
 id uuid PRIMARY KEY, kisi varchar(128) NOT NULL, ad varchar(30) NOT NULL, sonuc jsonb NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
