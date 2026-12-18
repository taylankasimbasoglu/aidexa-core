# EXA-66 / A-69: Nginx eki (hazırlık; uygulama ayrı onay ister)

`aidexa-portal-kisa-adresler.conf` 29 tam eşleşmeli adres ekler. Bloklar canlıdaki modül bloklarının aynısıdır; mevcut hiçbir blok değişmez.

Canlıda değişen tek satır (`/etc/nginx/sites-enabled/aidexa-canli.conf`; `sites-available` altındaki kopya farklıdır, kullanılmaz):

```diff
     include snippets/aidexa-portal-v14.conf;
+    include snippets/aidexa-portal-kisa-adresler.conf;
```

Sıra: önce Nginx, sonra portal. Nginx eki eski portalla zararsızdır (yeni adresler portal güncellenene kadar 404 verir). Ters sırada giriş sonrası `/benim-sayfam` 404 olur.

```sh
set -e
# 1) Yedek
Y=/opt/aidexa/yedek/nginx-exa66-$(date -u +%Y%m%dT%H%M%SZ); install -d -m 700 "$Y"
cp -a /etc/nginx/sites-enabled/aidexa-canli.conf "$Y/"; echo "$Y"
# 2) Uygulama
install -m 644 deploy/nginx/aidexa-portal-kisa-adresler.conf /etc/nginx/snippets/
sed -i '\#^ *include snippets/aidexa-portal-v14.conf;#a\    include snippets/aidexa-portal-kisa-adresler.conf;' /etc/nginx/sites-enabled/aidexa-canli.conf
diff "$Y/aidexa-canli.conf" /etc/nginx/sites-enabled/aidexa-canli.conf || true   # yalnız bir satır eklenmeli
# 3) Denetim; hata verirse reload yapılmaz, geri dönüş uygulanır
nginx -t && systemctl reload nginx
```

Geri dönüş (`$Y`: 1. adımın yazdırdığı yol). Portal güncellendiyse önce portal eski imaja alınır:

```sh
cp -a "$Y/aidexa-canli.conf" /etc/nginx/sites-enabled/aidexa-canli.conf
rm /etc/nginx/snippets/aidexa-portal-kisa-adresler.conf
nginx -t && systemctl reload nginx
```
