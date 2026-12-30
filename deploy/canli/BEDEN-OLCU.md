# Beden Ölçü Talep Yönetimi: kurulum ve geri dönüş (EXA-118)

**Hazırlık. Uygulamak için kullanıcının canlı onayı (BDN-K14) ve işleme özel Nginx onayı gerekir.** Sır, parola, sunucu adresi ve kişisel veri rapora yazılmaz.

## Neyi etkiler

- Veritabanına 8 yeni tablo ve bir işlev eklenir (`091_beden_olcu.sql`). Var olan tablo ve veri değişmez.
- Portal konteyneri yeni imajla bir kez, modül açılırken bir kez yeniden oluşturulur; her birinde kısa kesinti olur.
- Nginx'e tek `include` satırı eklenir. Mevcut blok değişmez.
- Modül açılınca menüdeki eski boş "Giyim Yardımı Beden ve Talep" sayfasının yerine gerçek ekran gelir. Eski adres yeni adrese yönlenir.
- Keycloak değişmez. Panel, var olan `access-clothing-size-request` rolünü kullanır.

## 0. Ön kontrol (yalnız okuma)

Biri bile tutmuyorsa durun ve bildirin.

1. PR 241'in son sürümünde zorunlu kontroller yeşil ve aynı sürüm için bağımsız kabul yazılı.
2. `aidexa_people.schema_migrations` içinde `090_isg_egitim_suresi.sql` var, `091` ile başlayan kayıt yok. Aynı numara `main`'de başka işe verildiyse önce numara değişir.
3. Hassas veri anahtarı: portal ortamında `AIDEXA_HASSAS_ANAHTAR_DOSYASI` var, dosya izni `400` veya `600`, Admin › Şifreli bilgiler "Kurulu ve çalışıyor" gösteriyor ve yedeği alınmış. Anahtar yoksa önce [HASSAS-ANAHTAR.md](HASSAS-ANAHTAR.md) uygulanır. **Var olan anahtar değiştirilmez.**
4. `access-clothing-size-request` rolü Keycloak'ta tanımlı. Yoksa rol eklemek ayrı kullanıcı onayı ister.
5. Diskte veritabanı yedeği ve yeni imaj için yer var.

## 1. Yedek

Yeni klasör: `/opt/aidexa/yedek/beden-olcu-<tarih>` (izin `700`).

- Portal veritabanının tam yedeği (`pg_dump -Fc`). `pg_restore --list` ile okunabildiği denetlenir.
- Çalışan imajın etiketi, portal ortam dosyası ve konteyner tanımı.
- `/etc/nginx/sites-enabled/aidexa-canli.conf`.

## 2. Portal ve veritabanı (modül kapalı)

1. PR 241 `main`'e birleşir. Portal imajı bu commit'ten derlenir (`canli-<sha7>`, A-111). Derleme başarısızsa eski imaj sürer.
2. `migrate.py` sahip hesabıyla bir kez çalışır; `Applied 091_beden_olcu.sql` ve `Migration transaction committed` yazmalı. Hata verirse işlem bütünüyle geri alınır, eski portal çalışmaya devam eder.
3. Portal yeni imajla başlar. `AIDEXA_BEDEN_OLCU_ACIK` **henüz verilmez**.
4. Denetim: `/saglik` (konteynerin portundan) ve `/giris` 200, `/app/VERSION` = sha7, günlükte hata yok, menü eskisi gibi.

## 3. Nginx (işleme özel onay)

```sh
set -e
Y=/opt/aidexa/yedek/beden-olcu-...   # 1. adımdaki klasör
C=/etc/nginx/sites-enabled/aidexa-canli.conf
[ "$(grep -c '^ *include snippets/aidexa-portal-isg.conf;' "$C")" = 1 ]   # yoksa durur; satırın yeri elle belirlenir
install -m 644 deploy/nginx/aidexa-portal-beden-olcu.conf /etc/nginx/snippets/
sed -i '\#^ *include snippets/aidexa-portal-isg.conf;#a\    include snippets/aidexa-portal-beden-olcu.conf;' "$C"
[ "$(grep -c '^ *include snippets/aidexa-portal-beden-olcu.conf;' "$C")" = 1 ]   # tam bir kez
diff "$Y/aidexa-canli.conf" "$C" || true   # yalnız bir satır eklenmeli
nginx -t && systemctl reload nginx
```

Bir denetim ya da `nginx -t` hata verirse reload yapılmaz, aşağıdaki geri dönüş uygulanır.

## 4. Modülü açma

Portal ortamına `AIDEXA_BEDEN_OLCU_ACIK=1` eklenir ve portal konteyneri aynı imajla **yeniden oluşturulur**. `docker restart` yetmez: yeni ortam değişkenini okumaz. `docker exec PORTAL printenv AIDEXA_BEDEN_OLCU_ACIK` çıktısı `1` olmalı. Nginx'ten **önce** yapılmaz; menü açılmayan adrese gider.

## 5. Denetim

Canlıya deneme ailesi yazılmaz: uygulamanın kayıt silme yetkisi yoktur.

| Kontrol | Beklenen |
| -- | -- |
| `/saglik`, `/giris` | 200 |
| `/giyim-yardimi/beden-olcu`, giriş yapmadan | `/giris` sayfasına yönlenir |
| `/giyim-yardimi/beden-olcu/form` | 200 |
| Aşağıdaki uydurma anahtarlı istek | 404 ve `{"kod":"gecersiz"}` |
| Günlükte `Beden Ölçü kuyruğu bekliyor` | Yok |
| Yetkili personelle panel | Açılır, yalnız kendi temsilciliği görünür |
| Genel Ayarlar › KVKK metni ve açık rıza | İkisi de "Yayınlanmasın" |

```sh
A=https://www.aidexacore.org.tr
curl -sS -w '\n%{http_code}\n' -H "Origin: $A" -H 'Content-Type: application/json' \
  -d '{"t":"uydurmaanahtaruydurmaanahtaruydurma"}' "$A/giyim-yardimi/beden-olcu/form/ac"
```

503 dönerse 091 uygulanmamıştır; 404 HTML dönerse Nginx satırı ya da ayar eksiktir.

## Geri dönüş

Sorunun olduğu adımdan geriye doğru, yalnız gerekenler:

1. **Modülü kapat:** `AIDEXA_BEDEN_OLCU_ACIK` kaldırılır, portal konteyneri aynı imajla yeniden oluşturulur (`docker restart` yetmez, modül açık kalır). Denetim: `docker exec PORTAL printenv AIDEXA_BEDEN_OLCU_ACIK` boş, `/giyim-yardimi/beden-olcu/form` 404. Menü ve adresler eski haline döner, kayıtlar durur. Çoğu sorunda bu yeter. Kapalıyken aile bağlantıları açılmaz ve 6 ay sonra silme çalışmaz.
2. **Nginx:** `Y` 1. adımdaki yedek klasörüne yeniden ayarlanır (`ls "$Y/aidexa-canli.conf"` dosyayı göstermeli). `cp -a "$Y/aidexa-canli.conf" /etc/nginx/sites-enabled/aidexa-canli.conf`, `rm /etc/nginx/snippets/aidexa-portal-beden-olcu.conf`, `nginx -t && systemctl reload nginx`.
3. **Portal:** önceki imaj etiketiyle başlatılır. Eski portal yeni tablolarla çalışır.
4. **Veritabanı:** yeni tablolar yerinde bırakılır; zararsızdır. Tabloları silmek ya da yedekten dönmek veri kaybettirir, yalnız kullanıcının ayrı onayıyla yapılır.
