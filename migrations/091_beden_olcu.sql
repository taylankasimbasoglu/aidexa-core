-- EXA-118 / BDN-K01…K13: Beden Ölçü Talep Yönetimi (/giyim-yardimi/beden-olcu). Yalnız yeni tablo ekler; var olan tablo ve veri değişmez.
-- Kişi ölçüleri, açıklama ve bakım bilgisi (form), PDF raporunun anlık kopyası ve üretilen dosyalar AES-256-GCM ile şifreli yazılır (aidexa_people/hassas.py).
CREATE TABLE aidexa_people.beden_nokta (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id) ON DELETE RESTRICT,
 no integer NOT NULL CHECK(no>0), sira integer NOT NULL CHECK(sira BETWEEN 1 AND 99), aktif boolean NOT NULL DEFAULT true,
 tr varchar(120) NOT NULL CHECK(tr<>''), ar varchar(120) NOT NULL, fa varchar(120) NOT NULL, so varchar(120) NOT NULL,
 il varchar(60) NOT NULL DEFAULT '', ilce varchar(60) NOT NULL DEFAULT '', adres varchar(300) NOT NULL DEFAULT '', harita varchar(500) NOT NULL DEFAULT '',
 UNIQUE(birim,no), UNIQUE(id,birim)
);
-- silindi_at: kapanıştan 6 ay sonra aile bilgileri silindi (beden_sil); dağıtımın adı ve tarihleri kalır.
-- noktalar boş: birimin bütün etkin noktaları (sonradan eklenen de) kullanılır.
CREATE TABLE aidexa_people.beden_dagitim (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id) ON DELETE RESTRICT,
 ad varchar(160) NOT NULL CHECK(ad<>''), nokta_secen text NOT NULL CHECK(nokta_secen IN ('aile','personel')), noktalar bigint[],
 ic boolean NOT NULL, sure integer NOT NULL CHECK(sure BETWEEN 1 AND 60), acik boolean NOT NULL DEFAULT true,
 kapanis_at timestamptz, silindi_at timestamptz, kapatan varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 mesaj varchar(3000) NOT NULL, sms varchar(1000) NOT NULL, hatirlatma varchar(3000) NOT NULL, teslim_metni varchar(3000) NOT NULL,
 teslim jsonb NOT NULL DEFAULT '{}', acan varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX beden_dagitim_birim ON aidexa_people.beden_dagitim(birim);
-- anahtar: ailenin kişiye özel form bağlantısı. form: şifreli kişi ölçüleri; boşsa form gelmemiştir. acik_gun: form aileye yeniden açıldı.
CREATE TABLE aidexa_people.beden_aile (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, dagitim bigint NOT NULL REFERENCES aidexa_people.beden_dagitim(id) ON DELETE RESTRICT,
 no varchar(40) NOT NULL CHECK(no<>''), no_duz varchar(60) NOT NULL, ad varchar(120) NOT NULL CHECK(ad<>''), tel varchar(20) NOT NULL,
 il varchar(60) NOT NULL DEFAULT '', ilce varchar(60) NOT NULL DEFAULT '', mah varchar(120) NOT NULL DEFAULT '',
 nokta bigint REFERENCES aidexa_people.beden_nokta(id) ON DELETE RESTRICT, yeni_adres varchar(260) NOT NULL DEFAULT '',
 durum varchar(30) NOT NULL DEFAULT 'Beklemede' CHECK(durum IN ('Beklemede','Mesaj Hazırlandı','Mesaj Gönderildi','Form Açıldı','Form Alındı','Form Dolduruldu','Kontrol Gerekli','Personele Aktarıldı','Personelde','Hazırlandı','Dağıtımda','Teslim Edildi','İptal')),
 kontrol text NOT NULL DEFAULT '', dil text NOT NULL DEFAULT 'tr' CHECK(dil IN ('tr','ar','fa','so')),
 hazir boolean NOT NULL DEFAULT false, mesaj boolean NOT NULL DEFAULT false, metin varchar(3000), pdf boolean NOT NULL DEFAULT false, elle boolean NOT NULL DEFAULT false,
 anahtar varchar(64) NOT NULL UNIQUE, bag_kapali boolean NOT NULL DEFAULT false, bitis timestamptz, gun integer CHECK(gun BETWEEN 1 AND 60), acik_gun integer CHECK(acik_gun BETWEEN 1 AND 60),
 hatirlatma integer NOT NULL DEFAULT 0, teslim_hazir varchar(1200) NOT NULL DEFAULT '', teslim_giden varchar(1200) NOT NULL DEFAULT '',
 kisi integer NOT NULL DEFAULT 0, form_anahtar varchar(16), form bytea, form_at timestamptz,
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), UNIQUE(dagitim,no_duz), CHECK((form IS NULL)=(form_anahtar IS NULL) AND (form IS NULL)=(kisi=0))
);
CREATE INDEX beden_aile_degisen ON aidexa_people.beden_aile(dagitim,updated_at);
CREATE TABLE aidexa_people.beden_gecmis (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, aile bigint NOT NULL REFERENCES aidexa_people.beden_aile(id) ON DELETE RESTRICT,
 at timestamptz NOT NULL DEFAULT clock_timestamp(), metin varchar(1500) NOT NULL, eski varchar(30) NOT NULL DEFAULT '', yeni varchar(30) NOT NULL DEFAULT '',
 kaynak text NOT NULL CHECK(kaynak IN ('personel','aile','sistem')), kim varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL
);
CREATE INDEX beden_gecmis_aile ON aidexa_people.beden_gecmis(aile,id DESC);
-- veri: PDF hazırlandığı andaki kişi listesi (şifreli). Sonradan değişen aile beden_rapor_aile.bozuk ile işaretlenir.
CREATE TABLE aidexa_people.beden_rapor (
 id bigint GENERATED ALWAYS AS IDENTITY (START WITH 101) PRIMARY KEY, dagitim bigint NOT NULL REFERENCES aidexa_people.beden_dagitim(id) ON DELETE RESTRICT,
 nokta bigint NOT NULL REFERENCES aidexa_people.beden_nokta(id) ON DELETE RESTRICT, at timestamptz NOT NULL DEFAULT clock_timestamp(),
 kim varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, kisi integer NOT NULL, veri_anahtar varchar(16) NOT NULL, veri bytea NOT NULL
);
CREATE INDEX beden_rapor_dagitim ON aidexa_people.beden_rapor(dagitim);
CREATE TABLE aidexa_people.beden_rapor_aile (
 rapor bigint NOT NULL REFERENCES aidexa_people.beden_rapor(id) ON DELETE RESTRICT, aile bigint NOT NULL REFERENCES aidexa_people.beden_aile(id) ON DELETE RESTRICT,
 sira integer NOT NULL, bozuk boolean NOT NULL DEFAULT false, PRIMARY KEY(rapor,aile)
);
CREATE INDEX beden_rapor_aile_aile ON aidexa_people.beden_rapor_aile(aile);
-- İş kuyruğu (BDN: anında başlar, dakikada bir bekleyen ve hatalı işler yeniden denenir). dosya: şifreli çıktı; 7 gün sonra boşaltılır, kayıt kalır.
CREATE TABLE aidexa_people.beden_is (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, birim uuid NOT NULL REFERENCES aidexa_people.units(id) ON DELETE RESTRICT,
 dagitim bigint REFERENCES aidexa_people.beden_dagitim(id) ON DELETE RESTRICT, tur text NOT NULL CHECK(tur IN ('liste','pdf','excel','toplam','yeniden')),
 ilgili varchar(200) NOT NULL, veri jsonb NOT NULL DEFAULT '{}', durum text NOT NULL DEFAULT 'Bekliyor' CHECK(durum IN ('Bekliyor','Çalışıyor','Tamamlandı','Hata')),
 deneme integer NOT NULL DEFAULT 0, sonuc varchar(300) NOT NULL DEFAULT 'Sırada', isteyen varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 dosya_adi varchar(200), dosya_anahtar varchar(16), dosya bytea, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX beden_is_bekleyen ON aidexa_people.beden_is(updated_at) WHERE durum<>'Tamamlandı';
CREATE INDEX beden_is_birim ON aidexa_people.beden_is(birim,id DESC);
-- Tanımlar. genel: temsilciliğe göre ayrı (mesaj metinleri, iletişim telefonu). beden, sozluk, kilavuz: ortak, birim boş.
CREATE TABLE aidexa_people.beden_tanim (
 ad text NOT NULL CHECK(ad IN ('genel','beden','sozluk','kilavuz')), birim uuid REFERENCES aidexa_people.units(id) ON DELETE RESTRICT, veri jsonb NOT NULL,
 updated_by varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK((ad='genel')=(birim IS NOT NULL)), UNIQUE NULLS NOT DISTINCT(ad,birim)
);
-- KVKK (kullanıcı kararı BDN-K33, 31.12.2026): kapalı dağıtımın aile bilgileri kapanıştan 6 ay sonra silinir. Uygulama rolünün bu tablolarda silme yetkisi yoktur;
-- yalnız süresi dolmuş tek bir dağıtımı silen bu işlevi çağırır. Dönen: silinen dağıtım, yoksa boş.
CREATE FUNCTION aidexa_people.beden_sil() RETURNS bigint
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE d bigint;
BEGIN
 SELECT id INTO d FROM aidexa_people.beden_dagitim WHERE NOT acik AND silindi_at IS NULL AND kapanis_at < clock_timestamp() - interval '6 months' ORDER BY kapanis_at LIMIT 1 FOR UPDATE SKIP LOCKED;
 IF d IS NULL THEN RETURN NULL; END IF;
 DELETE FROM aidexa_people.beden_rapor_aile x USING aidexa_people.beden_rapor r WHERE x.rapor = r.id AND r.dagitim = d;
 DELETE FROM aidexa_people.beden_rapor WHERE dagitim = d;
 DELETE FROM aidexa_people.beden_is WHERE dagitim = d;
 DELETE FROM aidexa_people.beden_gecmis g USING aidexa_people.beden_aile a WHERE g.aile = a.id AND a.dagitim = d;
 DELETE FROM aidexa_people.beden_aile WHERE dagitim = d;
 UPDATE aidexa_people.beden_dagitim SET silindi_at = clock_timestamp() WHERE id = d;
 RETURN d;
END $$;
REVOKE ALL ON FUNCTION aidexa_people.beden_sil() FROM PUBLIC;
