CREATE TABLE aidexa_people.content (
 kind text NOT NULL CHECK(kind IN ('news','price','daily')),
 id uuid NOT NULL, payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 active boolean NOT NULL DEFAULT false, origin text NOT NULL CHECK(origin IN ('manual','automatic','seed')),
 verified_at timestamptz NOT NULL DEFAULT now(), version bigint NOT NULL DEFAULT 1,
 PRIMARY KEY(kind,id)
);
CREATE TABLE aidexa_people.content_history (
 kind text NOT NULL, id uuid NOT NULL, version bigint NOT NULL, payload jsonb NOT NULL,
 active boolean NOT NULL, origin text NOT NULL, changed_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(kind,id,version), FOREIGN KEY(kind,id) REFERENCES aidexa_people.content(kind,id)
);
CREATE TABLE aidexa_people.source_status (
 kind text PRIMARY KEY CHECK(kind IN ('news','price')), attempted_at timestamptz NOT NULL,
 successful boolean NOT NULL, item_count integer NOT NULL CHECK(item_count>=0), detail varchar(500) NOT NULL
);
