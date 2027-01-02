-- EXA-114 (K-03…K-100): Belge Koçan Yönetimi; tanımlar, stok, talep, transfer, iade, kullanım, klasör ve formlar. Yalnız ekleme; mevcut tablo ve kayıt değişmez.
-- Kişi, birim ve unvan İnsan Kaynakları kaydıdır; burada yalnız kimlikleri durur (A-283). Hiçbir koçan kaydı silinmez.
CREATE TABLE aidexa_people.bky_tur (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(120) NOT NULL CHECK(btrim(ad)<>''), ad_anahtar varchar(250) NOT NULL UNIQUE,
 sahip uuid REFERENCES aidexa_people.units(id), bicim varchar(4) NOT NULL CHECK(bicim IN ('Cilt','A4')), nusha varchar(12) NOT NULL CHECK(nusha IN ('Asıl + koçan','3 nüsha','Asıl + Suret')),
 adet integer NOT NULL CHECK(adet BETWEEN 1 AND 10000), aktif boolean NOT NULL DEFAULT true,
 iade varchar(4) NOT NULL DEFAULT 'yapi' CHECK(iade IN ('gm','yapi'))  -- gm: kullanılan yapraklar belgeyi veren yapıya aylık iade edilir; yapi: şube ya da temsilcilikte klasörlenir (K-35)
);
-- Sahibi olan müdürlük kurulumda ekrandan seçilir: birim kimliği kurulumdan kuruluma değişir
INSERT INTO aidexa_people.bky_tur(ad,ad_anahtar,bicim,nusha,adet,iade) VALUES
 ('Gider Makbuzu','gider makbuzu','Cilt','Asıl + koçan',50,'gm'), ('Gider Pusulası','gider pusulasi','Cilt','Asıl + koçan',50,'gm'), ('Dernek Gelirleri Alındı Belgesi','dernek gelirleri alindi belgesi','Cilt','3 nüsha',50,'gm'),
 ('Gider Makbuzu A4','gider makbuzu a4','A4','Asıl + Suret',500,'gm'), ('Ayni Yardım Teslim Belgesi','ayni yardim teslim belgesi','A4','Asıl + Suret',500,'yapi'), ('Ayni Bağış Alındı Belgesi','ayni bagis alindi belgesi','A4','Asıl + Suret',500,'yapi');
CREATE TABLE aidexa_people.bky_tur_birim (
 tur integer NOT NULL REFERENCES aidexa_people.bky_tur(id), birim uuid NOT NULL REFERENCES aidexa_people.units(id), PRIMARY KEY(tur,birim)
);
CREATE TABLE aidexa_people.bky_depo (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ad varchar(120) NOT NULL CHECK(btrim(ad)<>''), ad_anahtar varchar(250) NOT NULL UNIQUE, birim uuid NOT NULL REFERENCES aidexa_people.units(id),
 sorumlu varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, sorumlu2 varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, aktif boolean NOT NULL DEFAULT true
);
CREATE UNIQUE INDEX bky_depo_birim ON aidexa_people.bky_depo(birim) WHERE aktif;
-- Bir kişi birden çok birimde görevli olabilir (K-79); ekranda hangisiyle çalıştığını seçer
CREATE TABLE aidexa_people.bky_rol (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 rol varchar(8) NOT NULL CHECK(rol IN ('gm.by','gm.mud','gm.alt','gm.den','gm.adm','sube.sby','sube.bm','sube.sm','sube.alt','tem.bs','tem.tm','tem.alt')),
 birim uuid NOT NULL REFERENCES aidexa_people.units(id), updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(kisi,rol,birim)
);
CREATE TABLE aidexa_people.bky_ayar (
 anahtar varchar(20) PRIMARY KEY CHECK(anahtar IN ('yetki','asgari','harf','genel','bildirim','durum','akis','logo','tarama')), deger jsonb NOT NULL, updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- Numara: harf + GGAAYY + yıl içinde artan dört hane; yıl başında 0001'e döner (K-29). kod sabittir, yazılan harf ayardır
-- S stok girişi, R talep, T transfer, Z zimmet transfer tutanağı, İ iade, İZ zimmet iade tutanağı
CREATE TABLE aidexa_people.bky_sayac (
 kod varchar(2) NOT NULL CHECK(kod IN ('T','Z','İ','S','R','İZ')), yil integer NOT NULL CHECK(yil BETWEEN 2020 AND 2999), son integer NOT NULL CHECK(son>=0), PRIMARY KEY(kod,yil)
);
CREATE TABLE aidexa_people.bky_giris (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(20) NOT NULL UNIQUE, depo integer NOT NULL REFERENCES aidexa_people.bky_depo(id), karar_no varchar(60) NOT NULL DEFAULT '', karar_tarih date,
 devir boolean NOT NULL DEFAULT false, tarih date NOT NULL, kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), iptal varchar(1000) NOT NULL DEFAULT '', iptal_kim varchar(300) NOT NULL DEFAULT '',
 CHECK(devir OR (karar_no<>'' AND karar_tarih IS NOT NULL))
);
-- zincir: koçanın şimdiki depoya gelene kadar geçtiği depolar, iade bu sırayla geri gider. yolda, iade: süren işlem; dip: biten koçanın dibinin iade edildiği depo
-- Bir satır bir koçan ya da bir pakettir. depo: durduğu ya da çıktığı depo; zimmet_birim doluysa zimmetlidir
CREATE TABLE aidexa_people.bky_kocan (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tur integer NOT NULL REFERENCES aidexa_people.bky_tur(id), seri varchar(10) NOT NULL DEFAULT '', ilk bigint NOT NULL CHECK(ilk>0), son bigint NOT NULL, hane smallint NOT NULL CHECK(hane BETWEEN 1 AND 15),
 giris bigint NOT NULL REFERENCES aidexa_people.bky_giris(id), depo integer NOT NULL REFERENCES aidexa_people.bky_depo(id), durum varchar(6) NOT NULL DEFAULT 'Stokta' CHECK(durum IN ('Stokta','Aktif','Pasif','İptal','Zayi')), kalan integer NOT NULL,
 zimmet_birim uuid REFERENCES aidexa_people.units(id), zimmet_kisi varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, zimmet_tarih date,
 zincir integer[] NOT NULL DEFAULT '{}', yolda bigint, iade bigint, dip integer REFERENCES aidexa_people.bky_depo(id),
 UNIQUE(tur,seri,ilk), CHECK(son>=ilk), CHECK(kalan BETWEEN 0 AND son-ilk+1), CHECK((durum='Stokta')=(zimmet_birim IS NULL)), CHECK(durum<>'Stokta' OR kalan=son-ilk+1)
);
CREATE INDEX bky_kocan_depo ON aidexa_people.bky_kocan(depo); CREATE INDEX bky_kocan_zimmet ON aidexa_people.bky_kocan(zimmet_birim) WHERE zimmet_birim IS NOT NULL;
CREATE TABLE aidexa_people.bky_hareket (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, at timestamptz NOT NULL DEFAULT clock_timestamp(), tur varchar(20) NOT NULL, kayit varchar(60) NOT NULL, islem varchar(1500) NOT NULL, birim uuid REFERENCES aidexa_people.units(id), kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL
);
CREATE TABLE aidexa_people.bky_bildirim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, anahtar varchar(160) NOT NULL, baslik varchar(200) NOT NULL, metin varchar(1000) NOT NULL DEFAULT '',
 ekran varchar(40) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), okundu_at timestamptz, UNIQUE(kisi,anahtar)
);
CREATE INDEX bky_bildirim_okunmamis ON aidexa_people.bky_bildirim(kisi) WHERE okundu_at IS NULL;
-- Aynı istek ikinci kez gelirse yeniden yapılmaz, ilk sonuç döner
CREATE TABLE aidexa_people.bky_islem (id uuid PRIMARY KEY, kisi varchar(128) NOT NULL, ad varchar(20) NOT NULL, sonuc jsonb NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp());
-- ---- talep (K-08…K-10). veren: belgeyi verecek deponun birimi; alan: teslim alacak birim. adimlar: onay sırası, her adımda kimin ne karar verdiği
CREATE TABLE aidexa_people.bky_talep (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(20) NOT NULL UNIQUE, tarih date NOT NULL, isteyen uuid NOT NULL REFERENCES aidexa_people.units(id), alan uuid NOT NULL REFERENCES aidexa_people.units(id), veren uuid NOT NULL REFERENCES aidexa_people.units(id),
 gerekce varchar(1000) NOT NULL DEFAULT '', durum varchar(8) NOT NULL CHECK(durum IN ('taslak','onay','onayli','kismen','kabul','tamam','red','kapali')), adimlar jsonb NOT NULL DEFAULT '[]', sebep varchar(1000) NOT NULL DEFAULT '',
 kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), son_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.bky_talep_kalem (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, talep bigint NOT NULL REFERENCES aidexa_people.bky_talep(id) ON DELETE CASCADE, tur integer NOT NULL REFERENCES aidexa_people.bky_tur(id), miktar integer NOT NULL CHECK(miktar BETWEEN 1 AND 100000), onay integer CHECK(onay BETWEEN 0 AND 100000), UNIQUE(talep,tur)
);
-- ---- transfer (K-12…K-14, K-36). dis: başka yapının deposuna; ic: kendi alt birimine zimmet. Teslim bitene kadar koçan gönderenin sorumluluğundadır
CREATE TABLE aidexa_people.bky_transfer (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(20) NOT NULL UNIQUE, tur varchar(3) NOT NULL CHECK(tur IN ('dis','ic')), talep bigint REFERENCES aidexa_people.bky_talep(id), sebep varchar(1000) NOT NULL DEFAULT '', depo integer NOT NULL REFERENCES aidexa_people.bky_depo(id),
 alan uuid NOT NULL REFERENCES aidexa_people.units(id), alan_depo integer REFERENCES aidexa_people.bky_depo(id), alan_kisi varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, durum varchar(7) NOT NULL CHECK(durum IN ('onay','yolda','sayildi','tamam','red','iptal')),
 kismi boolean NOT NULL DEFAULT false, adimlar jsonb NOT NULL DEFAULT '[]', eksik varchar(1000) NOT NULL DEFAULT '', red varchar(1000) NOT NULL DEFAULT '', tarih date NOT NULL, gonderim date, teslim date, tutanak varchar(20) UNIQUE,
 kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), son_at timestamptz NOT NULL DEFAULT clock_timestamp(), CHECK((tur='dis')=(alan_depo IS NOT NULL)), CHECK((durum='tamam')=(tutanak IS NOT NULL))
);
CREATE INDEX bky_transfer_talep ON aidexa_people.bky_transfer(talep);
CREATE TABLE aidexa_people.bky_transfer_kocan (transfer bigint NOT NULL REFERENCES aidexa_people.bky_transfer(id), kocan bigint NOT NULL REFERENCES aidexa_people.bky_kocan(id), geldi boolean, PRIMARY KEY(transfer,kocan));
CREATE INDEX bky_transfer_kocan_kocan ON aidexa_people.bky_transfer_kocan(kocan);
ALTER TABLE aidexa_people.bky_kocan ADD FOREIGN KEY(yolda) REFERENCES aidexa_people.bky_transfer(id);
-- ---- iade (K-35, K-65, K-66). depo doluysa gönderen deponun kendisidir ve iade yapı dışına gider
CREATE TABLE aidexa_people.bky_iade (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, no varchar(20) NOT NULL UNIQUE, birim uuid NOT NULL REFERENCES aidexa_people.units(id), depo integer REFERENCES aidexa_people.bky_depo(id), alan integer NOT NULL REFERENCES aidexa_people.bky_depo(id), durum varchar(7) NOT NULL CHECK(durum IN ('onay','duzelt','yolda','sayildi','tamam','iptal')),
 kismi boolean NOT NULL DEFAULT false, adimlar jsonb NOT NULL DEFAULT '[]', eksik varchar(1000) NOT NULL DEFAULT '', red varchar(1000) NOT NULL DEFAULT '', tarih date NOT NULL, gonderim date, teslim date, tutanak varchar(20) UNIQUE,
 kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), son_at timestamptz NOT NULL DEFAULT clock_timestamp(), CHECK((durum='tamam')=(tutanak IS NOT NULL))
);
ALTER TABLE aidexa_people.bky_kocan ADD FOREIGN KEY(iade) REFERENCES aidexa_people.bky_iade(id);
-- ---- kullanım, iptal, zayi (K-15…K-17, K-97). Bir satır bir yapraktır; depo: yaprağın iade edildiği depo
CREATE TABLE aidexa_people.bky_kullanim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kocan bigint NOT NULL REFERENCES aidexa_people.bky_kocan(id), no bigint NOT NULL CHECK(no>0), tur varchar(8) NOT NULL CHECK(tur IN ('Kullanım','İptal','Zayi')), etiket varchar(40) NOT NULL DEFAULT '', tarih date NOT NULL, aciklama varchar(1000) NOT NULL DEFAULT '',
 kaynak varchar(6) NOT NULL CHECK(kaynak IN ('Manuel','Excel')), yazim varchar(40) NOT NULL, birim uuid NOT NULL REFERENCES aidexa_people.units(id), zimmet varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, onay varchar(5) NOT NULL DEFAULT 'bekle' CHECK(onay IN ('bekle','onay','red')), adimlar jsonb NOT NULL DEFAULT '[]', red varchar(1000) NOT NULL DEFAULT '',
 depo integer REFERENCES aidexa_people.bky_depo(id), iade bigint REFERENCES aidexa_people.bky_iade(id), dogru_at timestamptz, dogru_kim varchar(300), kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), onay_at timestamptz, CHECK(tur='Kullanım' OR aciklama<>'')
);
CREATE UNIQUE INDEX bky_kullanim_tek ON aidexa_people.bky_kullanim(kocan,no) WHERE onay<>'red';
CREATE INDEX bky_kullanim_bekleyen ON aidexa_people.bky_kullanim(id) WHERE onay='bekle'; CREATE INDEX bky_kullanim_tarih ON aidexa_people.bky_kullanim(tarih);
CREATE TABLE aidexa_people.bky_iade_kalem (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, iade bigint NOT NULL REFERENCES aidexa_people.bky_iade(id), tur varchar(6) NOT NULL CHECK(tur IN ('yaprak','kocan','bos')), kocan bigint NOT NULL REFERENCES aidexa_people.bky_kocan(id), kullanim bigint REFERENCES aidexa_people.bky_kullanim(id), geldi boolean, CHECK((tur='yaprak')=(kullanim IS NOT NULL))
);
CREATE INDEX bky_iade_kalem_iade ON aidexa_people.bky_iade_kalem(iade);
-- Çelişki: yazım ve tarih sırası (K-18, K-22)
CREATE TABLE aidexa_people.bky_celiski (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, kullanim bigint NOT NULL REFERENCES aidexa_people.bky_kullanim(id), tur varchar(5) NOT NULL CHECK(tur IN ('yazım','tarih')), yazilan varchar(60) NOT NULL, dogru varchar(60) NOT NULL, aciklama varchar(200) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), bildirim_at timestamptz, duzeldi_at timestamptz, duzelten varchar(300)
);
CREATE UNIQUE INDEX bky_celiski_acik ON aidexa_people.bky_celiski(kullanim,tur) WHERE duzeldi_at IS NULL;
-- ---- klasör (K-34, K-64): sırtlık birime aittir; bir klasörde tek belge türü, birden çok aralık olur
CREATE TABLE aidexa_people.bky_sirtlik (id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id), ad varchar(120) NOT NULL CHECK(btrim(ad)<>''), ad_anahtar varchar(250) NOT NULL, kisa varchar(12) NOT NULL CHECK(kisa<>''), UNIQUE(birim,ad_anahtar), UNIQUE(birim,kisa));
CREATE TABLE aidexa_people.bky_klasor (id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, sirtlik integer NOT NULL REFERENCES aidexa_people.bky_sirtlik(id), no integer NOT NULL CHECK(no BETWEEN 1 AND 99999), tur integer NOT NULL REFERENCES aidexa_people.bky_tur(id), UNIQUE(sirtlik,no));
CREATE TABLE aidexa_people.bky_klasor_aralik (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, klasor integer NOT NULL REFERENCES aidexa_people.bky_klasor(id) ON DELETE CASCADE, seri varchar(10) NOT NULL DEFAULT '', ilk bigint NOT NULL CHECK(ilk>0), son bigint NOT NULL, hane smallint NOT NULL CHECK(hane BETWEEN 1 AND 15), CHECK(son>=ilk));
-- ---- çıktı formlarının tasarımı (K-88): her kayıt yeni sürümdür, eski sürüm silinmez
CREATE TABLE aidexa_people.bky_form (id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, form varchar(40) NOT NULL, surum integer NOT NULL CHECK(surum>0), tasarim jsonb NOT NULL, kim varchar(300) NOT NULL, kisi varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(form,surum));
