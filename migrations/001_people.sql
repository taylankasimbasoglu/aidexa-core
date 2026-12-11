CREATE SCHEMA IF NOT EXISTS aidexa_people;
CREATE TABLE aidexa_people.units (
 id uuid PRIMARY KEY, code varchar(40) NOT NULL UNIQUE, name varchar(200) NOT NULL,
 parent_id uuid REFERENCES aidexa_people.units(id) ON DELETE RESTRICT,
 active boolean NOT NULL DEFAULT true, version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 CHECK(parent_id IS DISTINCT FROM id)
);
CREATE TABLE aidexa_people.person (
 subject varchar(128) PRIMARY KEY, first_name varchar(100) NOT NULL, last_name varchar(100) NOT NULL,
 title varchar(200) NOT NULL DEFAULT '', unit_id uuid REFERENCES aidexa_people.units(id) ON DELETE RESTRICT,
 start_date date, account_type text NOT NULL CHECK(account_type IN ('staff','review')),
 active boolean NOT NULL DEFAULT true, version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(account_type <> 'review' OR (start_date IS NULL AND unit_id IS NULL AND title=''))
);
CREATE TABLE aidexa_people.family_day (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 name varchar(100) NOT NULL, kind text NOT NULL CHECK(kind IN ('child','spouse','marriage','self','other')),
 month smallint NOT NULL CHECK(month BETWEEN 1 AND 12), day smallint NOT NULL CHECK(day BETWEEN 1 AND 31),
 CHECK(day <= CASE month WHEN 2 THEN 29 WHEN 4 THEN 30 WHEN 6 THEN 30 WHEN 9 THEN 30 WHEN 11 THEN 30 ELSE 31 END)
);
CREATE INDEX family_owner ON aidexa_people.family_day(subject);
CREATE TABLE aidexa_people.preference (
 subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 settings jsonb NOT NULL CHECK(jsonb_typeof(settings)='object')
);
-- Verified HR balances only. Missing row = unknown, never zero by assumption.
CREATE TABLE aidexa_people.leave_balance (
 subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 carry numeric(7,2) NOT NULL CHECK(carry>=0), earned numeric(7,2) NOT NULL CHECK(earned>=0),
 used numeric(7,2) NOT NULL CHECK(used>=0), pending numeric(7,2) NOT NULL CHECK(pending>=0),
 as_of date NOT NULL, reference varchar(200) NOT NULL,
 CHECK(used<=carry+earned)
);
CREATE TABLE aidexa_people.audit (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, actor varchar(128) NOT NULL,
 target varchar(128) NOT NULL, action varchar(64) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX audit_target ON aidexa_people.audit(target,created_at);
CREATE TABLE aidexa_people.org_revision (id integer PRIMARY KEY CHECK(id=1), revision bigint NOT NULL DEFAULT 0);
INSERT INTO aidexa_people.org_revision(id) VALUES(1);
