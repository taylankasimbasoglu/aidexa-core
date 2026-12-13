#!/usr/bin/env bash
# AIDEXA test otomatik kurulumu (A-19). YALNIZ TEST ortamini gunceller; canliya dokunmaz.
# GitHub main yeni commit gosterirse: kaynak esitlenir, imaj derlenir, test portali yeni imaja
# gecer, saglik kontrolu gecmezse onceki imaja donulur. Gizli bilgi yazdirilmaz.
set -uo pipefail
# Betik git kopyasinin icinde; kendi guncellemesi calisirken bozulmasin diye once kopyadan calisir.
if [ -z "${AIDEXA_OTO_KOPYA:-}" ]; then cp "$0" /run/aidexa-test-otomatik-kurulum.sh && AIDEXA_OTO_KOPYA=1 exec bash /run/aidexa-test-otomatik-kurulum.sh; exit 1; fi
KAYNAK=/opt/aidexa/kaynak
TEST=/opt/aidexa/test/portal
COMPOSE=$TEST/compose.yaml
KONTEYNER=aidexa-portal-test-portal-test-1
HOST='Host: test.aidexacore.org.tr'
LOG=/opt/aidexa/yedek/raporlar/test-otomatik-kurulum.log
YEDEK=/opt/aidexa/yedek/ayar-yedekleri
SAKLA=3   # kullanilmayan test-* imajlarindan en yeni 3 tanesi tutulur

log(){ printf '%s %s\n' "$(date '+%F %T')" "$*" >>"$LOG"; }
exec 9>/run/aidexa-test-otomatik-kurulum.lock
flock -n 9 || exit 0

cd "$KAYNAK" || { log "HATA: kaynak klasoru yok"; exit 1; }
git fetch -q origin main || { log "HATA: git fetch"; exit 1; }
YEREL=$(git rev-parse HEAD); UZAK=$(git rev-parse origin/main)
CALISAN=$(grep -oE 'aidexa/portal:[A-Za-z0-9._-]+' "$COMPOSE" | head -1)
HEDEF="aidexa/portal:test-${UZAK:0:7}"
[ "$YEREL" = "$UZAK" ] && [ "$CALISAN" = "$HEDEF" ] && exit 0

if [ -n "$(git status --porcelain)" ]; then log "HATA: kaynakta elle degisiklik var, kurulum yapilmadi"; exit 1; fi
git checkout -q main && git merge -q --ff-only origin/main || { log "HATA: ff-only birlestirme"; exit 1; }
grep -q 'AIDEXA_ADMIN_ENABLED: "true"' "$COMPOSE" && { log "HATA: AIDEXA_ADMIN_ENABLED \"true\"; once \"0\" veya \"1\" yapilmali"; exit 1; }

log "BASLADI ${UZAK:0:7} (calisan: $CALISAN)"
if ! docker build -q -f portal/Dockerfile --build-arg AIDEXA_VERSION="${UZAK:0:7}" -t "$HEDEF" --label org.opencontainers.image.revision="$UZAK" . >/dev/null 2>>"$LOG"; then
  log "HATA: imaj derlenemedi ${UZAK:0:7}"; exit 1
fi
B="$YEDEK/test-portal-compose.yaml.bak-$(date +%Y%m%d-%H%M%S)"; cp -p "$COMPOSE" "$B"
sed -i -E "s#aidexa/portal:[A-Za-z0-9._-]+#$HEDEF#" "$COMPOSE"
cd "$TEST" && docker compose up -d >/dev/null 2>>"$LOG"

saglik(){
  local i g
  for i in $(seq 1 12); do
    sleep 5
    g=$(curl -s -o /dev/null -w '%{http_code}' -H "$HOST" http://127.0.0.1:18090/giris)
    [ "$g" = 302 ] && break
  done
  [ "$g" = 302 ] || return 1
  [ "$(docker inspect -f '{{.State.Running}}' $KONTEYNER 2>/dev/null)" = true ] || return 1
  ! docker logs --since 2m $KONTEYNER 2>&1 | grep -q Traceback
}
if saglik; then
  log "TAMAM test $HEDEF calisiyor; kaynak $(git -C "$KAYNAK" rev-parse --short=7 HEAD), git temiz"
else
  log "HATA: saglik kontrolu gecmedi -> $CALISAN imajina geri donuluyor"
  docker logs --tail 20 $KONTEYNER 2>&1 | grep -v -iE 'dsn|password|secret|token' >>"$LOG"
  cp -p "$B" "$COMPOSE"; docker compose up -d >/dev/null 2>>"$LOG"
  exit 1
fi
# Eski, kullanilmayan test-* imajlarini temizle (en yeni $SAKLA tanesi kalir).
docker images aidexa/portal --format '{{.CreatedAt}}|{{.Tag}}' | sort -r | cut -d'|' -f2 \
  | grep '^test-' | grep -v "^${HEDEF#aidexa/portal:}$" | tail -n +$((SAKLA+1)) \
  | while read -r t; do docker rmi "aidexa/portal:$t" >/dev/null 2>&1 && log "eski imaj silindi: $t"; done
exit 0
