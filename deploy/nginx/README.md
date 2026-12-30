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
cp -a /etc/nginx/sites-enabled/aidexa-canli.conf /etc/nginx/snippets/aidexa-portal-alt-menu.conf "$Y/"; echo "$Y"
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

---

# A-69 eki: alt menü adresleri (hazırlık; uygulama ayrı onay ister)

`aidexa-portal-alt-menu.conf` 92 alt menü adresini 29 blokla ekler (uygulama başına bir blok). Mevcut hiçbir blok değişmez; listede olmayan alt adresler 404 kalır. Bu ek olmadan alt menü adresleri canlıda 404 verir.

Canlıda değişen tek satır (`/etc/nginx/sites-enabled/aidexa-canli.conf`):

```diff
     include snippets/aidexa-portal-kisa-adresler.conf;
+    include snippets/aidexa-portal-alt-menu.conf;
```

Sıra: önce Nginx, sonra portal. Ters sırada menüden açılan alt ekranlar yenilenince 404 olur.

```sh
set -e
# 1) Yedek
Y=/opt/aidexa/yedek/nginx-alt-menu-$(date -u +%Y%m%dT%H%M%SZ); install -d -m 700 "$Y"
cp -a /etc/nginx/sites-enabled/aidexa-canli.conf "$Y/"; echo "$Y"
# 2) Uygulama
install -m 644 deploy/nginx/aidexa-portal-alt-menu.conf /etc/nginx/snippets/
sed -i '\#^ *include snippets/aidexa-portal-kisa-adresler.conf;#a\    include snippets/aidexa-portal-alt-menu.conf;' /etc/nginx/sites-enabled/aidexa-canli.conf
diff "$Y/aidexa-canli.conf" /etc/nginx/sites-enabled/aidexa-canli.conf || true   # yalnız bir satır eklenmeli
# 3) Denetim; hata verirse reload yapılmaz, geri dönüş uygulanır
nginx -t && systemctl reload nginx
```

Geri dönüş (`$Y`: 1. adımın yazdırdığı yol). Portal güncellendiyse önce portal eski imaja alınır:

```sh
cp -a "$Y/aidexa-canli.conf" /etc/nginx/sites-enabled/aidexa-canli.conf
rm /etc/nginx/snippets/aidexa-portal-alt-menu.conf
nginx -t && systemctl reload nginx
```

---

# EXA-64 / KAR-002 eki: Tasarım Yönetimi adresi (hazırlık; uygulama ayrı onaylı kurulum)

`aidexa-portal-tasarim-yonetimi.conf` tek adres ekler: `/tasarim-yonetimi`. Kurulum sırası ve geri dönüş, yukarıdaki kısa adres ekiyle aynıdır; dosya adı farklıdır ve `sites-enabled/aidexa-canli.conf` içine ayrı bir `include` satırı ister. Eski `/panel/people-v1/ui/theme-admin.html` adresi Flask tarafından kalıcı yönlendirmeyle `/tasarim-yonetimi` adresine gider; Nginx'te ek gerekmez.

**EXA-100 eki (22.12.2026, kullanıcı onayı):** Aynı dosyaya ikinci blok eklendi: `/tasarim-yonetimi/bilesen-katalogu`. Dosya zaten kuruluysa yeni `include` gerekmez: yedek, dosyanın yeni sürümünü kopyalama, `nginx -t`, reload, **sonra** portal. Sıra önemlidir: portal önce kurulursa Tema sayfasındaki "Bileşen kataloğu" bağlantısı ve eski `/panel/people-v1/ui/design-catalog.html` adresinin yönlendirmesi Nginx'te karşılıksız kalır. Geri dönüş: yedekteki dosyayı geri kopyala, `nginx -t`, reload.

---

# A-69 ek 2 / EXA-66: ana modül özet adresleri

`aidexa-portal-modul-adresleri.conf` dokuz adres ekler (`/sosyal-yardim`, `/mali-isler` gibi); `/giyim-yardimi` canlıda zaten tanımlıdır. Kurulum sırası ve geri dönüş kısa adres ekiyle aynıdır: yedek, dosya, `sites-enabled/aidexa-canli.conf` içine ayrı `include` satırı, `nginx -t`, reload, sonra portal. Eski uzun modül adreslerini portal 301 ile yenisine yönlendirir; Nginx'teki eski bloklar bunun için kalır.

---

# EXA-117 eki: İSG modülü sayfası

`aidexa-portal-isg.conf` tek adres ekler: `/idari-isler/isg`. Mevcut hiçbir blok değişmez. Kurulum sırası kısa adres ekiyle aynıdır: yedek, dosya, `sites-enabled/aidexa-canli.conf` içinde `aidexa-portal-modul-adresleri.conf` satırından sonra ayrı `include` satırı, `nginx -t`, reload, sonra portal. Bu ek olmadan adres canlıda 404 verir.

Geri dönüş: `aidexa-canli.conf` yedekten geri konur, `aidexa-portal-isg.conf` silinir, `nginx -t`, reload.

---

# EXA-118 eki: Beden Ölçü paneli ve aile formu

`aidexa-portal-beden-olcu.conf` şu adresleri ekler: `/giyim-yardimi/beden-olcu` (personel paneli), `/giyim-yardimi/beden-olcu/form` (ailenin girişsiz açtığı form), `/form/ac`, `/form/gonder` ve formun `/form/dosya/…` dosyaları. Mevcut hiçbir blok değişmez; eski `/giyim-yardimi/beden-olculeri` adresi kalır ve modül açıkken yeni adrese yönlenir. Kurulum sırası İSG ekiyle aynıdır: yedek, dosya, ayrı `include` satırı, `nginx -t`, reload. Kurulum için kullanıcının işleme özel onayı gerekir; bu ek olmadan adres canlıda 404 verir.

Modülün açılması için ayrıca 091 numaralı veritabanı değişikliği, hassas veri anahtarı (`AIDEXA_HASSAS_ANAHTAR_DOSYASI`) ve `AIDEXA_BEDEN_OLCU_ACIK=1` ayarı gerekir. Ayar yoksa modülün hiçbir adresi, menüsü ve işi çalışmaz.

Adım adım kurulum: `deploy/canli/BEDEN-OLCU.md`.

Geri dönüş: ayar kaldırılıp portal konteyneri yeniden oluşturulur (`docker restart` ortam değişkenini yenilemez); `aidexa-canli.conf` yedekten geri konur, dosya silinir, `nginx -t`, reload. Tablolar ve kayıtlar yerinde kalır.

---

# EXA-64 eki: logo yükleme sınırı

`aidexa-portal-logo-siniri.conf` yalnız `/panel/people-v1/admin/theme/logo/revisions` adresinde istek sınırını 4 MB yapar; diğer adresler 1 MB'ta kalır. Ayrı bir `include` satırı ister; mevcut blok değişmez.

---

# EXA-23 / EXA-27 eki: Proje Stüdyosu

`aidexa-portal-studyo.conf`, `/proje-studyosu` ve altını `127.0.0.1:18090` adresindeki stüdyoya yönlendirir. Ayrı bir `include` satırı ister ve `/etc/nginx/snippets/aidexa-portal.conf` içindeki eski `location = /proje-studyosu` bloğunun kaldırılmasını gerektirir (ikinci tanım `nginx -t` hatasıdır).

Kurulumdan önce `sites-enabled/aidexa-canli.conf` ve `snippets/aidexa-portal.conf` yedeklenir. Geri dönüş: iki dosya yedekten geri konur, `aidexa-portal-studyo.conf` silinir, `nginx -t`, reload. Portal kodu değişmediği için eski ekran hemen geri gelir.

---

# EXA-74 eki: Belge Koçan Yönetimi ekran adresleri (hazırlık; uygulama ayrı onay ister)

`aidexa-portal-belge-kocan.conf` iki blok ekler: Belge Koçan'ın 64 ekran adresi (`/belge-kocan/<ekran>`; 8 ana grup adresi `aidexa-portal-alt-menu.conf` içindedir) ile eski 3 alt menü adresi (`seri-numarasi`, `kocan`, `zimmet` → Belge Stoğu) ve prototip bağlantı adresleri (`/belge-kocan/<Ekran>.dc.html`, portal kısa adrese yönlendirir). Modül canlıda `AIDEXA_BELGE_KOCAN_ACIK=1` olmadıkça kök ve 8 menü grubu bugünkü portal sayfasını gösterir, diğer modül adresleri Türkçe 404 verir (T-26: demo veri canlıya aktarılmaz; Aşama 2'de açılır).

**Önemli:** `aidexa-portal-alt-menu.conf` bu PR'da değişti (Belge Koçan'ın 3 eski alt menüsü yerine 8 ana grup). Canlıda iki dosya birlikte güncellenmelidir; aksi halde portal menüsündeki 8 Belge Koçan grubu Nginx'ten geçmez.

Canlıda değişen tek satır (`/etc/nginx/sites-enabled/aidexa-canli.conf`):

```diff
     include snippets/aidexa-portal-alt-menu.conf;
+    include snippets/aidexa-portal-belge-kocan.conf;
```

```sh
set -e
# 1) Yedek
Y=/opt/aidexa/yedek/nginx-belge-kocan-$(date -u +%Y%m%dT%H%M%SZ); install -d -m 700 "$Y"
cp -a /etc/nginx/sites-enabled/aidexa-canli.conf "$Y/"; echo "$Y"
# 2) Uygulama
install -m 644 deploy/nginx/aidexa-portal-alt-menu.conf deploy/nginx/aidexa-portal-belge-kocan.conf /etc/nginx/snippets/
sed -i '\#^ *include snippets/aidexa-portal-alt-menu.conf;#a\    include snippets/aidexa-portal-belge-kocan.conf;' /etc/nginx/sites-enabled/aidexa-canli.conf
diff "$Y/aidexa-canli.conf" /etc/nginx/sites-enabled/aidexa-canli.conf || true   # yalnız bir satır eklenmeli
# 3) Denetim; hata verirse reload yapılmaz, geri dönüş uygulanır
nginx -t && systemctl reload nginx
```

Geri dönüş:

```sh
cp -a "$Y/aidexa-canli.conf" /etc/nginx/sites-enabled/aidexa-canli.conf
cp -a "$Y/aidexa-portal-alt-menu.conf" /etc/nginx/snippets/aidexa-portal-alt-menu.conf
rm /etc/nginx/snippets/aidexa-portal-belge-kocan.conf
nginx -t && systemctl reload nginx
```

---

# EXA-121 eki: İnsan Kaynakları Yönetimi ekran adresleri (hazırlık; uygulama ayrı onay ister)

`aidexa-portal-insan-kaynaklari.conf` üç blok ekler: `/insan-kaynaklari`, 35 ekran adresi ve prototip bağlantı adresleri (`/insan-kaynaklari/<Ekran>.dc.html`, portal kısa adrese yönlendirir). Mevcut hiçbir blok değişmez. Modül `AIDEXA_IK_ACIK=1` olmadıkça bu adresler Türkçe 404 verir ve sol menü değişmez.

Sıra: yedek, dosya, `sites-enabled/aidexa-canli.conf` içinde `include snippets/aidexa-portal-alt-menu.conf;` satırından sonra `include snippets/aidexa-portal-insan-kaynaklari.conf;`, `nginx -t`, reload. Portalda `AIDEXA_IK_ACIK=1` Nginx eklendikten **sonra** verilir; aksi halde menü geçmeyen bir adrese gider.

Geri dönüş: önce `AIDEXA_IK_ACIK` kaldırılır (eski menü geri gelir); gerekirse `aidexa-canli.conf` yedekten geri konur, ek dosya silinir, `nginx -t`, reload.

## /Anasayfa eki (KAR-051, EXA-121)

`aidexa-portal-anasayfa.conf` iki blok ekler: `/Anasayfa` ve küçük harfli yazım `/anasayfa` (portal bunu `/Anasayfa` adresine yönlendirir). Başka adresi değiştirmez.

Sıra: yedek, dosya, `sites-enabled/aidexa-canli.conf` içinde `include snippets/aidexa-portal-kisa-adresler.conf;` satırından sonra `include snippets/aidexa-portal-anasayfa.conf;`, `nginx -t`, reload, `/Anasayfa` denetimi; ancak bundan sonra portalın ortamına `AIDEXA_ANASAYFA_ACIK=1` eklenir. Bu anahtar olmadan `/panel` eskisi gibi açılır.

Geri dönüş: önce `AIDEXA_ANASAYFA_ACIK` kaldırılır (`/panel` yeniden doğrudan açılır); gerekirse include satırı yedekten geri alınır, `nginx -t`, reload. **Nginx değişikliği kullanıcının ayrı onayıyla uygulanır.**
