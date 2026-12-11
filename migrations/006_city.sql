CREATE TABLE aidexa_people.city (
 code varchar(40) PRIMARY KEY, name varchar(100) NOT NULL UNIQUE,
 latitude double precision NOT NULL CHECK(latitude BETWEEN -90 AND 90),
 longitude double precision NOT NULL CHECK(longitude BETWEEN -180 AND 180),
 active boolean NOT NULL DEFAULT true, interval_seconds integer NOT NULL DEFAULT 7 CHECK(interval_seconds BETWEEN 5 AND 60),
 version bigint NOT NULL DEFAULT 1
);
INSERT INTO aidexa_people.city(code,name,latitude,longitude) VALUES
('antalya','Antalya',36.8969,30.7133),('istanbul','İstanbul',41.0082,28.9784),('ankara','Ankara',39.9334,32.8597),('izmir','İzmir',38.4237,27.1428),('bursa','Bursa',40.195,29.060),('kocaeli','Kocaeli',40.7654,29.9408),('agri','Ağrı',39.7191,43.0503),('kastamonu','Kastamonu',41.3887,33.7827),('gaziantep','Gaziantep',37.0662,37.3833),('erzurum','Erzurum',39.9055,41.2658),('giresun','Giresun',40.9128,38.3895),('mersin','Mersin',36.8121,34.6415);
CREATE TABLE aidexa_people.city_image (
 city_code varchar(40) NOT NULL REFERENCES aidexa_people.city(code), slot integer NOT NULL CHECK(slot BETWEEN 1 AND 100),
 title varchar(120) NOT NULL DEFAULT '', note varchar(250) NOT NULL DEFAULT '', attribution varchar(300) NOT NULL DEFAULT '',
 data bytea, active boolean NOT NULL DEFAULT false, version bigint NOT NULL DEFAULT 1,
 PRIMARY KEY(city_code,slot), CHECK(data IS NULL OR octet_length(data)<=2000000),
 CHECK(NOT active OR (data IS NOT NULL AND title<>'' AND attribution<>''))
);
INSERT INTO aidexa_people.city_image(city_code,slot) SELECT code,slot FROM aidexa_people.city CROSS JOIN generate_series(1,3) AS slot;
CREATE TABLE aidexa_people.city_default_image (
 id integer PRIMARY KEY CHECK(id=1), title varchar(120) NOT NULL DEFAULT '', note varchar(250) NOT NULL DEFAULT '', attribution varchar(300) NOT NULL DEFAULT '',
 data bytea, active boolean NOT NULL DEFAULT false, version bigint NOT NULL DEFAULT 1,
 CHECK(data IS NULL OR octet_length(data)<=2000000), CHECK(NOT active OR (data IS NOT NULL AND title<>'' AND attribution<>''))
);
INSERT INTO aidexa_people.city_default_image(id) VALUES(1);
CREATE TABLE aidexa_people.city_weather (
 city_code varchar(40) PRIMARY KEY REFERENCES aidexa_people.city(code),
 temperature double precision NOT NULL CHECK(temperature BETWEEN -90 AND 65), code integer NOT NULL, is_day boolean NOT NULL,
 observed_at timestamptz NOT NULL, fetched_at timestamptz NOT NULL DEFAULT now(), latitude double precision NOT NULL, longitude double precision NOT NULL
);
