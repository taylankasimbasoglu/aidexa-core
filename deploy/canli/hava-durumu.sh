#!/bin/sh
# EXA-119 / EXA-68: hava durumu iscisini calisan canli portal konteynerinde bir kez calistirir.
# Konteyner icinde calistigi icin her zaman canli surum ve mevcut veritabani baglantisi kullanilir; ayri sir dosyasi yoktur.
# /etc/aidexa/hava-durumu.env: AIDEXA_PORTAL_KONTEYNER=<ad>, AIDEXA_WEATHER_AUTHORIZED=YES, AIDEXA_WEATHER_MODE=noncommercial
set -eu
: "${AIDEXA_PORTAL_KONTEYNER:?konteyner adi gerekli}"
: "${AIDEXA_WEATHER_AUTHORIZED:?kullanim onayi gerekli}"
: "${AIDEXA_WEATHER_MODE:?saglayici kullanim turu gerekli}"
exec docker exec -e AIDEXA_WEATHER_AUTHORIZED -e AIDEXA_WEATHER_MODE "$AIDEXA_PORTAL_KONTEYNER" \
  timeout 230 python -m aidexa_people.weather_worker
