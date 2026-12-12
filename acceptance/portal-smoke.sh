#!/usr/bin/env bash
# Portal imaji duman testi (is listesi 5.4).
# Imaji (varsayilan aidexa/portal:ci) sahte, yalniz CI'ya ozel degerlerle calistirir ve temel davranisi dogrular.
# Kullanim: bash acceptance/portal-smoke.sh [imaj]
# Ag gerekmez: OIDC saglayicisina baslangicta ve bu testlerde baglanilmaz. Gercek secret kullanilmaz.
set -euo pipefail

IMAGE="${1:-aidexa/portal:ci}"
NAME="portal-smoke-$$"
HOST="ci.invalid"
PORT="${SMOKE_PORT:-18080}"
BASE="http://127.0.0.1:${PORT}"
TMP="$(mktemp -d)"
FAILS=0

ENVS=(
  -e OIDC_ISSUER=https://ci.invalid/realms/ci
  -e OIDC_CLIENT_ID=ci-portal
  -e OIDC_CLIENT_SECRET=ci-sahte-secret-degil
  -e OIDC_REDIRECT_URI=https://ci.invalid/giris/dogrula
  -e OIDC_POST_LOGOUT_REDIRECT_URI=https://ci.invalid/
  -e PORTAL_SECRET_KEY=ci-sahte-anahtar-yalniz-test-icin-0123456789
  -e AIDEXA_PUBLIC_ORIGIN=https://ci.invalid
  -e AIDEXA_TRUSTED_HOSTS=ci.invalid
)

cleanup() {
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  rm -rf "$TMP"
}
trap cleanup EXIT

fail() { echo "HATA: $*" >&2; FAILS=$((FAILS + 1)); }
ok()   { echo "TAMAM: $*"; }

# 6) Imajdaki tum portal modulleri iceri aktarilabilmeli (Dockerfile'da eksik COPY'yi yakalar)
echo "== 6) Modul import kontrolu"
# Dockerfile'in kopyaladigi dosyalar ile depodaki portal/*.py karsilastirilir.
missing=""
for f in portal/*.py; do
  b="$(basename "$f")"
  docker run --rm --entrypoint python "$IMAGE" -c "import os,sys; sys.exit(0 if os.path.exists('/app/$b') else 1)" \
    || missing="$missing $b"
done
if [ -n "$missing" ]; then
  fail "depodaki portal modulleri imajda yok (Dockerfile COPY eksik):$missing"
else
  ok "portal/*.py dosyalarinin tamami imajda mevcut"
fi
if docker run --rm --read-only --tmpfs /tmp --tmpfs /sessions:uid=10001,gid=10001,mode=700 --entrypoint python "${ENVS[@]}" -e AIDEXA_MFA_STEPUP_ENABLED=1 -e AIDEXA_ADMIN_ACR=ci-acr "$IMAGE" -c "
import importlib, glob, os, sys
sys.path.insert(0, '/app')
mods = sorted(os.path.basename(p)[:-3] for p in glob.glob('/app/*.py'))
for m in mods:
    importlib.import_module(m)
    print('import tamam:', m)
"; then
  ok "tum modullerin importu basarili"
else
  fail "modul importu basarisiz"
fi

# 1) Konteyner acilir ve ~10 sn ayakta kalir
echo "== 1) Konteyner baslangici"
docker run -d --name "$NAME" --read-only \
  --tmpfs /tmp --tmpfs /sessions:uid=10001,gid=10001,mode=700 \
  -p "127.0.0.1:${PORT}:8080" "${ENVS[@]}" "$IMAGE" >/dev/null

up=0
for _ in $(seq 1 30); do
  if curl -s -o /dev/null -H "Host: $HOST" "$BASE/giris"; then up=1; break; fi
  sleep 1
done
[ "$up" = 1 ] || fail "konteyner 30 sn icinde HTTP yaniti vermedi"
sleep 10
if [ "$(docker inspect -f '{{.State.Running}}' "$NAME")" = "true" ]; then
  ok "konteyner 10 sn sonra hala calisiyor"
else
  fail "konteyner kapandi"
  docker logs "$NAME" 2>&1 | tail -30 >&2
fi
if docker logs "$NAME" 2>&1 | grep -q "Traceback"; then
  fail "konteyner gunlugunde Traceback var"
  docker logs "$NAME" 2>&1 | tail -30 >&2
else
  ok "gunlukte Traceback yok"
fi

req() { # req <yontem> <yol> <cikti-onek> [ek curl argumanlari]
  local m="$1" p="$2" o="$3"; shift 3
  curl -sS -X "$m" -o "$TMP/$o.body" -D "$TMP/$o.hdr" -w '%{http_code}' -H "Host: $HOST" "$@" "$BASE$p" > "$TMP/$o.code" 2>"$TMP/$o.err" || {
    echo "000" > "$TMP/$o.code"; : > "$TMP/$o.hdr"; cat "$TMP/$o.err" >&2
  }
}
code() { cat "$TMP/$1.code"; }
hdr()  { tr -d '\r' < "$TMP/$1.hdr" | grep -i "^$2:" | head -1 | cut -d: -f2- | sed 's/^ *//' || true; }

# 2) /giris -> 302 /giris/baslat
echo "== 2) /giris"
req GET /giris giris
[ "$(code giris)" = "302" ] && ok "/giris 302" || fail "/giris beklenen 302, gelen $(code giris)"
case "$(hdr giris location)" in
  */giris/baslat) ok "/giris yonlendirmesi /giris/baslat" ;;
  *) fail "/giris Location beklenen /giris/baslat, gelen '$(hdr giris location)'" ;;
esac

# 3) Oturumsuz /panel ve /portal-v127/context
echo "== 3) Oturumsuz erisim"
req GET /panel panel
[ "$(code panel)" = "302" ] && ok "/panel oturumsuz 302" || fail "/panel beklenen 302, gelen $(code panel)"
case "$(hdr panel location)" in
  */giris) ok "/panel -> /giris" ;;
  *) fail "/panel Location beklenen /giris, gelen '$(hdr panel location)'" ;;
esac
req GET /portal-v127/context ctx
[ "$(code ctx)" = "401" ] && ok "/portal-v127/context oturumsuz 401" || fail "/portal-v127/context beklenen 401, gelen $(code ctx)"

# 3b) A-14: V10 arayuz dosyalari imajda ve sunuluyor (Dockerfile COPY eksigini yakalar)
for f in v10.css vendor/bootstrap.min.css vendor/bootstrap.bundle.min.js portal.js; do
  req GET "/portal-v127/$f" asset_v10
  [ "$(code asset_v10)" = "200" ] && ok "/portal-v127/$f 200" || fail "/portal-v127/$f beklenen 200, gelen $(code asset_v10)"
done
req GET /portal-v127/vendor/LICENSE.txt asset_lic
[ "$(code asset_lic)" = "404" ] && ok "vendor izinli liste disi dosya 404" || fail "vendor LICENSE.txt beklenen 404, gelen $(code asset_lic)"

# 4) Basliklar
echo "== 4) Guvenlik basliklari"
for r in giris panel; do
  rp="$(hdr $r referrer-policy)"
  [ "$rp" = "same-origin" ] && ok "/$r Referrer-Policy same-origin" || fail "/$r Referrer-Policy beklenen same-origin, gelen '$rp'"
  csp="$(hdr $r content-security-policy)"
  case "$csp" in *"script-src 'self'"*) ok "/$r CSP script-src 'self'" ;; *) fail "/$r CSP script-src 'self' yok: '$csp'" ;; esac
  case "$csp" in *"form-action 'self'"*) ok "/$r CSP form-action 'self'" ;; *) fail "/$r CSP form-action 'self' yok: '$csp'" ;; esac
  case "$csp" in *unsafe-inline*) fail "/$r CSP unsafe-inline iceriyor: '$csp'" ;; *) ok "/$r CSP unsafe-inline yok" ;; esac
done

# 5) POST /cikis oturum/CSRF olmadan 403 (Origin: null, tarayicinin gonderdigi gibi)
echo "== 5) POST /cikis korumasi"
req POST /cikis cikis -H "Origin: null"
[ "$(code cikis)" = "403" ] && ok "POST /cikis CSRF'siz 403" || fail "POST /cikis beklenen 403, gelen $(code cikis)"
req POST /cikis cikis2 -H "Origin: https://$HOST" --data "csrf=sahte"
[ "$(code cikis2)" = "403" ] && ok "POST /cikis sahte CSRF 403" || fail "POST /cikis sahte CSRF beklenen 403, gelen $(code cikis2)"

# Son: calisma sirasinda Traceback olustu mu
if docker logs "$NAME" 2>&1 | grep -q "Traceback"; then
  fail "istekler sonrasi gunlukte Traceback var"
  docker logs "$NAME" 2>&1 | tail -30 >&2
fi

echo
if [ "$FAILS" -ne 0 ]; then echo "SONUC: $FAILS kontrol basarisiz" >&2; exit 1; fi
echo "SONUC: tum duman kontrolleri gecti"
