#!/bin/sh
# EXA-121: hatirlatma ve zamanli rapor iscisini calisan canli portal konteynerinde bir kez calistirir.
# Yalniz portal ici bildirim ve rapor kaydi uretir; e-posta gondermez, kayit silmez.
# Konteyner icinde calistigi icin her zaman canli surum ve mevcut veritabani baglantisi kullanilir; ayri sir dosyasi yoktur.
# /etc/aidexa/hatirlatma.env: AIDEXA_PORTAL_KONTEYNER=<ad>, AIDEXA_CALENDAR_WORKER_ENABLED=YES
set -eu
: "${AIDEXA_PORTAL_KONTEYNER:?konteyner adi gerekli}"
: "${AIDEXA_CALENDAR_WORKER_ENABLED:?calistirma onayi gerekli}"
exec docker exec -e AIDEXA_CALENDAR_WORKER_ENABLED "$AIDEXA_PORTAL_KONTEYNER" \
  timeout 230 python -m aidexa_people.calendar_worker
