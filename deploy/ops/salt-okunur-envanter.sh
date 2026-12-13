#!/usr/bin/env bash
# EXA-24 (OPS-01) — Gerçek sunucunun SALT OKUNUR envanteri.
#
# Bu betik hiçbir şeyi değiştirmez, silmez, durdurmaz veya başlatmaz.
# Yalnız okur ve tek bir rapor dosyası yazar:
#   /opt/aidexa/yedek/raporlar/envanter-<tarih>.txt  (izin 600)
#
# Gizli bilgi ve kişisel veri rapora girmez:
#   - .env / app.env dosyalarından yalnız DEĞİŞKEN ADLARI yazılır, değerler yazılmaz.
#   - Git uzak adreslerindeki kullanıcı/token kısmı gizlenir.
#   - Keycloak'ta gerçek kişilerin kullanıcı adı, e-postası ve kimliği yazılmaz;
#     yalnız sayıları yazılır. Kimlik ve kullanıcı adı yalnız test adayları
#     (aidexa-test realm'i, "test" ile başlayan adlar) ve servis hesapları için yazılır.
#   - Personel veritabanından kayıt içeriği okunmaz; yalnız tablo satır sayıları.
#
# Çalıştırma (Sunucu root terminali):
#   bash /opt/aidexa/kaynak/deploy/ops/salt-okunur-envanter.sh

set -u
umask 077

RAPOR_DIZIN=/opt/aidexa/yedek/raporlar
[ -d "$RAPOR_DIZIN" ] || RAPOR_DIZIN=/root
RAPOR="$RAPOR_DIZIN/envanter-$(date +%Y%m%d-%H%M).txt"

bolum() { printf '\n==================== %s ====================\n' "$1"; }
gizle() {
  # URL içindeki kullanıcı:parola@ / token@ kısmını ve AD=değer biçimindeki değerleri gizler.
  sed -E -e 's#(https?://)[^/@[:space:]]+@#\1***@#g' \
         -e 's#((PASS|PASSWORD|SECRET|TOKEN|KEY|DSN)[A-Za-z0-9_]*=)[^[:space:]]+#\1***#Ig'
}

{
echo "AIDEXA salt okunur envanter — $(date '+%d.%m.%Y %H:%M %Z') — $(hostname)"
echo "Bu rapor gizli değer ve kişisel veri içermez (EXA-24)."

bolum "1. Sistem"
uname -sr
. /etc/os-release 2>/dev/null && echo "$PRETTY_NAME"
df -h / | tail -n 1
echo "Docker: $(docker --version 2>/dev/null)"
docker compose version 2>/dev/null

bolum "2. Git kaynakları (/opt/aidexa altında)"
echo "GitHub main (uzak):"
git -C /opt/aidexa/kaynak ls-remote origin refs/heads/main 2>/dev/null | cut -c1-12 || echo "  okunamadı"
find /opt/aidexa -maxdepth 3 -name .git -type d 2>/dev/null | while read -r g; do
  d=$(dirname "$g")
  echo "--- $d"
  echo "  HEAD   : $(git -C "$d" rev-parse --short=12 HEAD 2>/dev/null)  $(git -C "$d" log -1 --format='%cd %s' --date=format:'%d.%m.%Y %H:%M' 2>/dev/null)"
  echo "  dal    : $(git -C "$d" branch --show-current 2>/dev/null)"
  echo "  elle değişiklik (dosya sayısı): $(git -C "$d" status --porcelain 2>/dev/null | wc -l)"
  echo "  uzak   : $(git -C "$d" remote get-url origin 2>/dev/null | gizle)"
done

bolum "3. Docker konteynerleri"
docker ps -a --format '{{.Names}}|{{.Image}}|{{.Status}}|{{.Label "com.docker.compose.project"}}' 2>/dev/null \
  | sort | column -t -s '|' -N 'KONTEYNER,IMAJ,DURUM,COMPOSE PROJESI'

bolum "3a. Çalışan imajın commit etiketi"
docker ps --format '{{.Names}}' 2>/dev/null | sort | while read -r c; do
  rev=$(docker inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$c" 2>/dev/null)
  dig=$(docker inspect -f '{{.Image}}' "$c" 2>/dev/null | cut -c1-19)
  printf '%-45s %-14s %s\n' "$c" "${rev:0:12}" "$dig"
done

bolum "4. Docker imajları (aidexa ve servisler)"
docker images --format '{{.Repository}}:{{.Tag}}|{{.ID}}|{{.CreatedSince}}|{{.Size}}' 2>/dev/null \
  | sort | column -t -s '|' -N 'IMAJ,ID,OLUSTURMA,BOYUT'

bolum "5. Docker volume'ları"
docker volume ls --format '{{.Name}}|{{.Label "com.docker.compose.project"}}' 2>/dev/null \
  | sort | column -t -s '|' -N 'VOLUME,COMPOSE PROJESI'
echo "--- volume kullanan konteynerler"
docker ps -a --format '{{.Names}}' 2>/dev/null | sort | while read -r c; do
  v=$(docker inspect -f '{{range .Mounts}}{{if eq .Type "volume"}}{{.Name}} {{end}}{{end}}' "$c" 2>/dev/null)
  b=$(docker inspect -f '{{range .Mounts}}{{if eq .Type "bind"}}{{.Source}} {{end}}{{end}}' "$c" 2>/dev/null)
  echo "$c  volume: ${v:-—}  bağlama: ${b:-—}"
done

bolum "6. Docker ağları ve üyeleri"
docker network ls --format '{{.Name}}' 2>/dev/null | sort | while read -r n; do
  echo "$n: $(docker network inspect -f '{{range .Containers}}{{.Name}} {{end}}' "$n" 2>/dev/null)"
done

bolum "7. Compose dosyaları (imaj, port, ağ satırları)"
find /opt/aidexa -maxdepth 4 \( -name 'compose*.y*ml' -o -name 'docker-compose*.y*ml' \) 2>/dev/null | sort | while read -r f; do
  echo "--- $f"
  grep -nE '^\s*(image|container_name|networks):|^\s+- *"?[0-9.]*:?[0-9]+:[0-9]+' "$f" 2>/dev/null | gizle
done

bolum "8. Veritabanları (her PostgreSQL konteyneri)"
# pq <konteyner> <veritabanı>  — SQL'i standart girdiden okur; yalnız okuma sorguları çalıştırılır.
pq() { docker exec -i "$1" sh -c 'psql -X -q -U "$POSTGRES_USER" -d "$0" -At -F " | " -v ON_ERROR_STOP=1' "$2" 2>/dev/null; }
PG_KONTEYNERLER=$(docker ps --format '{{.Names}} {{.Image}}' 2>/dev/null | awk '$2 ~ /postgres/ {print $1}' | sort)
for c in $PG_KONTEYNERLER; do
  echo "--- $c"
  echo "  veritabanları:"
  echo "select datname from pg_database where not datistemplate order by 1;" | pq "$c" postgres | sed 's/^/    /'
  echo "  roller:"
  echo "select rolname || case when rolsuper then ' (superuser)' else '' end from pg_roles where rolname !~ '^pg_' order by 1;" | pq "$c" postgres | sed 's/^/    /'
  for db in $(echo "select datname from pg_database where not datistemplate and datname <> 'postgres';" | pq "$c" postgres); do
    echo "  [$db] tablo satır sayıları (yalnız sayı; aidexa şemaları ve Keycloak kullanıcı/realm tabloları):"
    echo "select schemaname || '.' || relname || ' = ' || n_live_tup from pg_stat_user_tables where schemaname <> 'public' or relname in ('user_entity','realm') order by 1;" | pq "$c" "$db" | head -n 200 | sed 's/^/    /'
    if [ "$(echo "select 1 from information_schema.tables where table_schema='aidexa_people' and table_name='schema_migrations';" | pq "$c" "$db")" = "1" ]; then
      echo "  [$db] uygulanmış migration'lar:"
      echo "select string_agg(name, ' ' order by name) from aidexa_people.schema_migrations;" | pq "$c" "$db" | sed 's/^/    /'
    fi
  done
done

bolum "9. Keycloak (veritabanından salt okunur)"
for c in $PG_KONTEYNERLER; do
  for db in $(echo "select datname from pg_database where not datistemplate;" | pq "$c" postgres); do
    [ "$(echo "select 1 from information_schema.tables where table_name='user_entity' limit 1;" | pq "$c" "$db")" = "1" ] || continue
    echo "--- Keycloak veritabanı: $c / $db"
    echo "  Realm'ler (ad | etkin):"
    echo "select name, enabled from realm order by 1;" | pq "$c" "$db" | sed 's/^/    /'
    echo "  İstemciler (realm | client_id | etkin | servis hesabı):"
    echo "select r.name, c.client_id, c.enabled, c.service_accounts_enabled from client c join realm r on r.id=c.realm_id where c.client_id not in ('account','account-console','admin-cli','broker','realm-management','security-admin-console') order by 1,2;" | pq "$c" "$db" | sed 's/^/    /'
    echo "  'test' içeren yönlendirme adresleri (realm | client | adres):"
    echo "select r.name, c.client_id, u.value from redirect_uris u join client c on c.id=u.client_id join realm r on r.id=c.realm_id where u.value ilike '%test%' order by 1,2;" | pq "$c" "$db" | sed 's/^/    /'
    echo "  Kullanıcı sayıları (realm | kişi | servis hesabı | devre dışı):"
    echo "select r.name, count(*) filter (where u.service_account_client_link is null), count(*) filter (where u.service_account_client_link is not null), count(*) filter (where not u.enabled) from user_entity u join realm r on r.id=u.realm_id group by 1 order by 1;" | pq "$c" "$db" | sed 's/^/    /'
    echo "  TEST ADAYLARI ve servis hesapları (realm | kimlik | kullanıcı adı | etkin | tür):"
    echo "select r.name, u.id, u.username, u.enabled, case when u.service_account_client_link is not null then 'servis' when r.name='aidexa-test' then 'test-realm' else 'ad test ile başlıyor' end from user_entity u join realm r on r.id=u.realm_id where r.name='aidexa-test' or u.username ilike 'test%' or u.service_account_client_link is not null order by 1,3;" | pq "$c" "$db" | sed 's/^/    /'
    echo "  Gruplar (realm | grup | üye sayısı):"
    echo "select r.name, g.name, count(m.user_id) from keycloak_group g join realm r on r.id=g.realm_id left join user_group_membership m on m.group_id=g.id group by 1,2 order by 1,2;" | pq "$c" "$db" | sed 's/^/    /'
    echo "  DİKKAT — adı 'test' içeren gruplarda adı 'test' ile BAŞLAMAYAN kişi sayısı (elle incelenecek; ad yazılmaz):"
    echo "select r.name, g.name, count(*) from user_group_membership m join keycloak_group g on g.id=m.group_id join realm r on r.id=g.realm_id join user_entity u on u.id=m.user_id where g.name ilike '%test%' and u.username not ilike 'test%' and u.service_account_client_link is null group by 1,2 order by 1,2;" | pq "$c" "$db" | sed 's/^/    /'
  done
done

bolum "10. systemd zamanlayıcıları ve servisleri (aidexa, yedek)"
systemctl list-timers --all --no-pager 2>/dev/null | grep -iE 'aidexa|yedek|backup|NEXT'
echo "--- birim dosyaları"
systemctl list-unit-files --no-pager 2>/dev/null | grep -iE 'aidexa|yedek|backup'
echo "--- cron (değerler gizli)"
crontab -l 2>/dev/null | grep -vE '^\s*(#|$)' | gizle
ls -1 /etc/cron.d 2>/dev/null | sed 's/^/  \/etc\/cron.d\//'

bolum "11. Nginx (yalnız sunucu adı, dinleme, yönlendirme satırları)"
if command -v nginx >/dev/null 2>&1; then
  nginx -T 2>/dev/null | grep -E '^# configuration file|^\s*(server_name|listen|proxy_pass|root|auth_request|return 30)' | gizle
else
  echo "Nginx ana makinede yok; konteynerde olabilir (bölüm 3)."
fi
echo "--- etkin siteler"
ls -l /etc/nginx/sites-enabled/ /etc/nginx/conf.d/ 2>/dev/null

bolum "12. TLS sertifikaları (alan adı ve bitiş tarihi)"
for d in /etc/letsencrypt/live/*/; do
  [ -f "$d/fullchain.pem" ] || continue
  echo "$(basename "$d"): $(openssl x509 -noout -enddate -in "$d/fullchain.pem" 2>/dev/null | cut -d= -f2)  SAN: $(openssl x509 -noout -ext subjectAltName -in "$d/fullchain.pem" 2>/dev/null | tail -n1 | tr -d ' ')"
done

bolum "13. Dinlenen portlar"
ss -ltnpH 2>/dev/null | awk '{print $4, $6}' | sed -E 's/pid=[0-9]+,fd=[0-9]+//g' | sort -u

bolum "14. Ayar dosyaları (/etc/aidexa) — yalnız ad, izin ve DEĞİŞKEN ADLARI"
find /etc/aidexa -type f 2>/dev/null | sort | while read -r f; do
  echo "--- $(stat -c '%a %U' "$f") $f"
  # Değişken adları YALNIZ .env dosyalarından okunur. Anahtar, sertifika ve diğer
  # dosyaların içeriğine hiç bakılmaz (PEM satırlarındaki '=' yüzünden parça sızmasın).
  case "$f" in
    *.env) sed -nE 's/^\s*(export\s+)?([A-Za-z_][A-Za-z0-9_]*)=.*/    \2/p' "$f" 2>/dev/null | sort -u | tr '\n' ' '; echo ;;
  esac
done

bolum "15. Yedekler (klasör boyutları ve son dosyalar)"
du -sh /opt/aidexa/yedek/* 2>/dev/null
echo "--- son 10 yedek dosyası"
find /opt/aidexa/yedek /var/backups -type f \( -name '*.sql*' -o -name '*.dump' -o -name '*.tar*' -o -name '*.gz' -o -name '*.bak*' \) -printf '%TY-%Tm-%Td %TH:%TM  %s  %p\n' 2>/dev/null | sort -r | head -n 10

bolum "16. /opt/aidexa ve /var/lib/aidexa klasör yapısı (2 düzey)"
find /opt/aidexa /var/lib/aidexa -maxdepth 2 -type d 2>/dev/null | sort

echo
echo "Envanter bitti. Hiçbir şey değiştirilmedi."
} 2>&1 | tee "$RAPOR"

chmod 600 "$RAPOR"
echo
echo "Rapor: $RAPOR"
