# Keycloak giriş teması — salt okunur döküm

Canlıdaki Keycloak giriş temasının birebir kopyası (EXA-64). Bu klasör yalnız referanstır; buradaki bir değişiklik canlıya yansımaz. Temanın canlıya kurulması ayrıca işleme özel kullanıcı onayı ister (A-110 madde 3).

| Alan | Değer |
| -- | -- |
| Alınma tarihi | 20.12.2026 11:37 (Türkiye saati) |
| Keycloak sürümü | 26.8.2 (`quay.io/keycloak/keycloak:26.8.2-3`) |
| Sunucudaki kaynak | `/opt/aidexa/ortak/identity/themes/aidexa-core-v116` |
| Konteynerdeki yol | `/opt/keycloak/themes/aidexa-core-v116` (`aidexa-identity-keycloak-1`, salt okunur bağlı) |
| Realm | `aidexa` (`login_theme = aidexa-core-v116`) |

## İçerik

- `aidexa-core-v116/login/`: `theme.properties`, `login.ftl`, `template.ftl`, Türkçe mesajlar, CSS, JS ve görseller. Dosyalar değiştirilmeden kopyalandı.
- `realm-giris-ayarlari.json`: realm'in yalnız tema, dil ve giriş ekranı alanları.
- `SHA256SUMS`: dosya özetleri. Doğrulama: `cd reference/keycloak-tema && sha256sum -c SHA256SUMS`

## Bilinmesi gerekenler

- Tema, Keycloak'ın kendi `keycloak` temasını temel alır (`parent=keycloak`, `import=common/keycloak`). `css/login.css`, `footer.ftl`, `passkeys.ftl`, `theme-resources.ftl` ve bazı JS dosyaları oradan gelir; Keycloak imajının parçası oldukları için burada yoktur.
- Özel tema yalnız giriş ekranındadır. Hesap, yönetim ve e-posta temaları özelleştirilmemiştir.
- Yalnız `messages_tr.properties` vardır. Realm'de İngilizce de açık; İngilizce metinler temel temadan gelir.

## Alınmayanlar

İstemciler ve istemci sırları, parolalar, tokenlar, anahtarlar, kullanıcılar, kişisel veri, parola ve kaba kuvvet politikaları, kimlik doğrulama akışları ve `compose.yaml`.

## Kullanılan komutlar

Hepsi salt okunurdur; Keycloak'ta yazma, ayar değişikliği veya yeniden başlatma yapılmadı.

```bash
docker exec aidexa-identity-keycloak-1 cat /opt/keycloak/version.txt

# Barındırıcı ile konteynerdeki dosyaların aynı olduğu SHA-256 ile karşılaştırıldı
find /opt/aidexa/ortak/identity/themes/aidexa-core-v116 -type f -exec sha256sum {} +
docker exec aidexa-identity-keycloak-1 sh -c 'cd /opt/keycloak/themes/aidexa-core-v116 && find . -type f -exec sha256sum {} +'

cp -r /opt/aidexa/ortak/identity/themes/aidexa-core-v116 reference/keycloak-tema/

# Realm alanları: salt okunur veritabanı oturumu, yalnız aşağıdaki sütunlar
docker exec -e PGOPTIONS='-c default_transaction_read_only=on' aidexa-identity-postgres-1 \
  psql -U postgres -d keycloak -X -At -c "<sorgu>"
```

```sql
select jsonb_pretty(to_jsonb(t))
from (select r.name as realm,
  r.display_name, (select value from realm_attribute where realm_id=r.id and name='displayNameHtml') as display_name_html,
  r.login_theme,
  r.account_theme,
  r.admin_theme,
  r.email_theme,
  r.internationalization_enabled,
  r.default_locale, (select coalesce(jsonb_agg(value order by value),'[]') from realm_supported_locales where realm_id=r.id) as supported_locales,
  r.registration_allowed,
  r.reg_email_as_username,
  r.remember_me,
  r.reset_password_allowed,
  r.login_with_email_allowed,
  r.duplicate_emails_allowed,
  r.edit_username_allowed,
  r.verify_email
  from realm r where r.name='aidexa') t
```
