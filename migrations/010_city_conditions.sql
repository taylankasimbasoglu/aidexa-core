-- Additive migration; old photo slots remain unchanged and valid.
ALTER TABLE aidexa_people.city_image ADD COLUMN light varchar(8) NOT NULL DEFAULT 'any' CHECK(light IN ('any','day','night'));
ALTER TABLE aidexa_people.city_image ADD COLUMN condition varchar(8) NOT NULL DEFAULT 'any' CHECK(condition IN ('any','clear','cloudy','fog','rain','snow','storm'));
CREATE TABLE aidexa_people.city_weather_status (
 city_code varchar(40) PRIMARY KEY REFERENCES aidexa_people.city(code),
 latitude double precision NOT NULL, longitude double precision NOT NULL,
 attempted_at timestamptz NOT NULL DEFAULT now(), ok boolean NOT NULL
);
