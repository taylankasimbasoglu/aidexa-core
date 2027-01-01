-- EXA-137 (SBT-K01…K21): Şartlı Bağış Takip Yönetimi. Yalnız ekleme; mevcut tablo ve kayıt değişmez.
-- Kalan ve durum saklanmaz; bağıştan ve verilenlerden hesaplanır. Verilenin amacı ayrı saklanmaz: bağışın şartıdır, şart düzeltilince birlikte değişir (SBT-K19).
-- *_anahtar: Türkçe büyük harfli karşılık; büyük küçük harf farkıyla ikinci kayıt açılmaz.
CREATE TABLE aidexa_people.sartli_sart (
 id uuid PRIMARY KEY,
 ad varchar(60) NOT NULL, ad_anahtar varchar(180) NOT NULL UNIQUE,
 aktif boolean NOT NULL DEFAULT true,
 version bigint NOT NULL DEFAULT 1,
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

-- Nakit: tutar bağışın kendisidir, adet boştur. Kart: adet kart sayısı, tutar bir kartın tutarıdır.
CREATE TABLE aidexa_people.sartli_bagis (
 id uuid PRIMARY KEY,
 tur varchar(5) NOT NULL CHECK (tur IN ('nakit','kart')),
 tarih date NOT NULL,
 no varchar(40) NOT NULL, no_anahtar varchar(120) NOT NULL UNIQUE,
 bagisci_no varchar(40) NOT NULL, bagisci_ad varchar(120) NOT NULL,
 sart_id uuid NOT NULL REFERENCES aidexa_people.sartli_sart(id),
 adet integer CHECK (adet BETWEEN 1 AND 99999),
 tutar numeric(12,2) NOT NULL CHECK (tutar>0),
 version bigint NOT NULL DEFAULT 1,
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK ((tur='kart')=(adet IS NOT NULL))
);
CREATE INDEX sartli_bagis_sart ON aidexa_people.sartli_bagis(sart_id);

CREATE TABLE aidexa_people.sartli_cikis (
 id uuid PRIMARY KEY,
 bagis_id uuid NOT NULL REFERENCES aidexa_people.sartli_bagis(id),
 tarih date NOT NULL,
 aile_no varchar(40) NOT NULL, aile_ad varchar(120) NOT NULL,
 miktar numeric(12,2) NOT NULL CHECK (miktar>0), -- nakitte TL, kartta kart adedi
 makbuz varchar(40) NOT NULL, makbuz_anahtar varchar(120) NOT NULL,
 version bigint NOT NULL DEFAULT 1,
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX sartli_cikis_bagis ON aidexa_people.sartli_cikis(bagis_id);
CREATE INDEX sartli_cikis_makbuz ON aidexa_people.sartli_cikis(makbuz_anahtar);

-- Her değişiklik eski ve yeni değeriyle: kim, ne zaman. islem: birlikte yapılan değişiklikler; "Geri al" bunu kullanır.
CREATE TABLE aidexa_people.sartli_gecmis (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 islem uuid NOT NULL, konu varchar(20) NOT NULL,
 tablo varchar(5) NOT NULL CHECK (tablo IN ('sart','bagis','cikis')), kayit uuid NOT NULL,
 eski jsonb, yeni jsonb, kim varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX sartli_gecmis_islem ON aidexa_people.sartli_gecmis(islem);
CREATE INDEX sartli_gecmis_kayit ON aidexa_people.sartli_gecmis(kayit,id);
