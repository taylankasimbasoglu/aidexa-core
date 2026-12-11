CREATE TABLE aidexa_people.life_news (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject),
 category text NOT NULL CHECK(category IN ('birthday','marriage','graduation','school','military','return','support','condolence','other')),
 title varchar(160) NOT NULL, message varchar(1200) NOT NULL,
 audience text NOT NULL CHECK(audience IN ('all','unit')), unit_id uuid REFERENCES aidexa_people.units(id),
 starts date NOT NULL, ends date NOT NULL CHECK(ends>=starts AND ends-starts<=30),
 status text NOT NULL CHECK(status IN ('consent','pending','published','rejected','withdrawn')),
 version bigint NOT NULL DEFAULT 1, created_at timestamptz NOT NULL DEFAULT now(),
 consent_at timestamptz, approved_at timestamptz,
 CHECK(audience<>'unit' OR unit_id IS NOT NULL),
 CHECK(status NOT IN ('pending','published') OR consent_at IS NOT NULL),
 CHECK(status<>'published' OR approved_at IS NOT NULL)
);
CREATE INDEX life_news_subject ON aidexa_people.life_news(subject);
CREATE INDEX life_news_feed ON aidexa_people.life_news(status,starts,ends);
CREATE TABLE aidexa_people.life_reaction (
 news_id uuid NOT NULL REFERENCES aidexa_people.life_news(id), sender varchar(128) NOT NULL REFERENCES aidexa_people.person(subject),
 kind text NOT NULL CHECK(kind IN ('congrats','support','condolence')), created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(news_id,sender)
);
CREATE TABLE aidexa_people.recognition (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject),
 title varchar(160) NOT NULL, message varchar(1200) NOT NULL,
 active boolean NOT NULL DEFAULT true, version bigint NOT NULL DEFAULT 1, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX recognition_owner ON aidexa_people.recognition(subject,created_at);
CREATE TABLE aidexa_people.social_read (
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject), item_key varchar(100) NOT NULL,
 PRIMARY KEY(subject,item_key)
);
