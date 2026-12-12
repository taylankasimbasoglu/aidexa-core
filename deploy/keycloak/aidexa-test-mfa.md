# aidexa-test realm'i: rol bazli MFA (OTP) için Keycloak adımları

Karar A-08, iş listesi 2.5. Bu belge **yalnız test realm'i `aidexa-test`** içindir. Canlı realm `aidexa` bu belgeyle değiştirilmez; canlı için ayrı onay gerekir.
Kod Keycloak'ı değiştirmez. Bu adımlar sunucuda, Keycloak yöneticisi tarafından elle çalıştırılır. Belgede parola, secret veya token yoktur.

Önkoşul: portal test ortamı şu ortam değişkenleriyle çalışır (gizli değildir):

```
OIDC_ISSUER=https://<test-alan-adi>/auth/realms/aidexa-test
OIDC_CLIENT_ID=aidexa-portal-test
AIDEXA_ADMIN_ACR=aidexa-mfa
AIDEXA_MFA_STEPUP_ENABLED=1
```

## Genel kurallar

- Tüm komutlar **Keycloak container'ının içinde** (ör. `docker exec -it <keycloak-container> bash`) çalışır.
- Container'da **`awk` yoktur**. Çıktı ayrıştırma için yalnız bash (`read`, `case`, `[ ]`) kullanılır.
- `kcadm.sh` standart girdiyi okur. Döngü içinde her `kcadm.sh` çağrısına `</dev/null` eklenir; yoksa döngü ilk satırda biter.
- Portal yolu `/auth` ile başladığı için sunucu adresi `http://localhost:8080/auth` kabul edilmiştir. Farklıysa `--server` değerini değiştirin.

## 0. Hazırlık: oturum ve kısayollar

```bash
KC=/opt/keycloak/bin/kcadm.sh
R=aidexa-test
# Parola komut satırına yazılmaz; kcadm sorar:
$KC config credentials --server http://localhost:8080/auth --realm master --user <yonetici-kullanici-adi>

# Yardımcı: bir akıştaki (yalnız o akışın çocukları) execution kimliğini providerId ile bulur
exec_id() {  # $1=akış takma adı  $2=providerId
  $KC get "authentication/flows/$1/executions" -r $R --fields id,providerId --format csv --noquotes </dev/null \
    | while IFS=, read -r id prov; do [ "$prov" = "$2" ] && echo "$id"; done
}
# Yardımcı: alt akışın execution kimliği (displayName = takma ad)
sub_id() {  # $1=üst akış takma adı  $2=alt akış takma adı
  $KC get "authentication/flows/$1/executions" -r $R --fields id,displayName --format csv --noquotes </dev/null \
    | while IFS=, read -r id name; do [ "$name" = "$2" ] && echo "$id"; done
}
```

Kontrol: `exec_id` çıktısının boş olmadığını her adımda gözle doğrulayın. Alan sırası farklı çıkarsa `--fields` sırasını ve `read` değişkenlerini buna göre değiştirin.

## (a) OTP politikasını etkinleştir

6 haneli, 30 saniyelik zaman tabanlı kod (telefon uygulaması):

```bash
$KC update realms/$R -s otpPolicyType=totp -s otpPolicyAlgorithm=HmacSHA1 \
  -s otpPolicyDigits=6 -s otpPolicyPeriod=30 -s otpPolicyLookAheadWindow=1 </dev/null

# CONFIGURE_TOTP zorunlu eylemi açık olmalı (OTP'si olmayan kullanıcı ilk girişte kurar)
$KC update authentication/required-actions/CONFIGURE_TOTP -r $R -s enabled=true -s defaultAction=false </dev/null
```

Doğrulama: `$KC get realms/$R --fields otpPolicyType,otpPolicyDigits,otpPolicyPeriod </dev/null`

## (b) ACR `aidexa-mfa` değerini Güvence Düzeyi (LoA) 2'ye eşle

Gerçek `acr.loa.map` değeri **JSON metni (string)** olmalıdır:

```bash
$KC update realms/$R -s 'attributes."acr.loa.map"="{\"aidexa-mfa\":2}"' </dev/null
$KC get realms/$R --fields 'attributes(acr.loa.map)' </dev/null
```

Beklenen çıktı: değer `{"aidexa-mfa":2}` metnidir (nesne değil). Nesne olarak görünüyorsa komutu yukarıdaki biçimde yeniden çalıştırın.

## (c) LoA'ya göre koşullu OTP içeren tarayıcı akışı

LoA 1 = parola, LoA 2 = parola + OTP. Yapı:

```
aidexa-browser-loa
  Cookie                                  ALTERNATIVE
  aidexa-loa-forms (alt akış)             ALTERNATIVE
    aidexa-loa-level1 (alt akış)          CONDITIONAL
      Condition - Level of Authentication REQUIRED  (seviye 1)
      Username Password Form              REQUIRED
    aidexa-loa-level2 (alt akış)          CONDITIONAL
      Condition - Level of Authentication REQUIRED  (seviye 2)
      OTP Form                            REQUIRED
```

```bash
F=aidexa-browser-loa
$KC create authentication/flows -r $R -s alias=$F -s providerId=basic-flow -s topLevel=true -s builtIn=false </dev/null

# Cookie
$KC create "authentication/flows/$F/executions/execution" -r $R -s provider=auth-cookie </dev/null
$KC update "authentication/flows/$F/executions" -r $R -b "{\"id\":\"$(exec_id $F auth-cookie)\",\"requirement\":\"ALTERNATIVE\"}" </dev/null

# Form alt akışı
$KC create "authentication/flows/$F/executions/flow" -r $R -s alias=aidexa-loa-forms -s type=basic-flow -s provider=registration-page-form </dev/null
$KC update "authentication/flows/$F/executions" -r $R -b "{\"id\":\"$(sub_id $F aidexa-loa-forms)\",\"requirement\":\"ALTERNATIVE\"}" </dev/null

# Seviye 1 alt akışı: koşul + parola
$KC create "authentication/flows/aidexa-loa-forms/executions/flow" -r $R -s alias=aidexa-loa-level1 -s type=basic-flow -s provider=registration-page-form </dev/null
$KC update "authentication/flows/aidexa-loa-forms/executions" -r $R -b "{\"id\":\"$(sub_id aidexa-loa-forms aidexa-loa-level1)\",\"requirement\":\"CONDITIONAL\"}" </dev/null
$KC create "authentication/flows/aidexa-loa-level1/executions/execution" -r $R -s provider=conditional-level-of-authentication </dev/null
$KC create "authentication/flows/aidexa-loa-level1/executions/execution" -r $R -s provider=auth-username-password-form </dev/null
C1=$(exec_id aidexa-loa-level1 conditional-level-of-authentication)
$KC update "authentication/flows/aidexa-loa-level1/executions" -r $R -b "{\"id\":\"$C1\",\"requirement\":\"REQUIRED\"}" </dev/null
$KC update "authentication/flows/aidexa-loa-level1/executions" -r $R -b "{\"id\":\"$(exec_id aidexa-loa-level1 auth-username-password-form)\",\"requirement\":\"REQUIRED\"}" </dev/null
$KC create "authentication/executions/$C1/config" -r $R -b '{"alias":"aidexa-loa-1","config":{"loa-condition-level":"1","loa-max-age":"36000","loa-store-in-user-session":"true"}}' </dev/null

# Seviye 2 alt akışı: koşul + OTP
$KC create "authentication/flows/aidexa-loa-forms/executions/flow" -r $R -s alias=aidexa-loa-level2 -s type=basic-flow -s provider=registration-page-form </dev/null
$KC update "authentication/flows/aidexa-loa-forms/executions" -r $R -b "{\"id\":\"$(sub_id aidexa-loa-forms aidexa-loa-level2)\",\"requirement\":\"CONDITIONAL\"}" </dev/null
$KC create "authentication/flows/aidexa-loa-level2/executions/execution" -r $R -s provider=conditional-level-of-authentication </dev/null
$KC create "authentication/flows/aidexa-loa-level2/executions/execution" -r $R -s provider=auth-otp-form </dev/null
C2=$(exec_id aidexa-loa-level2 conditional-level-of-authentication)
$KC update "authentication/flows/aidexa-loa-level2/executions" -r $R -b "{\"id\":\"$C2\",\"requirement\":\"REQUIRED\"}" </dev/null
$KC update "authentication/flows/aidexa-loa-level2/executions" -r $R -b "{\"id\":\"$(exec_id aidexa-loa-level2 auth-otp-form)\",\"requirement\":\"REQUIRED\"}" </dev/null
$KC create "authentication/executions/$C2/config" -r $R -b '{"alias":"aidexa-loa-2","config":{"loa-condition-level":"2","loa-max-age":"36000","loa-store-in-user-session":"true"}}' </dev/null
```

Doğrulama: `$KC get "authentication/flows/$F/executions" -r $R --fields displayName,requirement,level </dev/null` çıktısı yukarıdaki ağaçla aynı olmalıdır. Config alan adları sürüme göre farklıysa önce `$KC get authentication/config-description/conditional-level-of-authentication -r $R </dev/null` ile doğrulayın.

### Akışı yalnız test istemcisine bağla (önerilen)

Realm'in genel tarayıcı akışı değişmez; yalnız `aidexa-portal-test` bu akışı kullanır:

```bash
FLOW_ID=$($KC get authentication/flows -r $R --fields id,alias --format csv --noquotes </dev/null | while IFS=, read -r id alias; do [ "$alias" = "$F" ] && echo "$id"; done)
CID=$($KC get clients -r $R -q clientId=aidexa-portal-test --fields id --format csv --noquotes </dev/null)
$KC update clients/$CID -r $R -s "authenticationFlowBindingOverrides.browser=$FLOW_ID" </dev/null
```

Alternatif (tüm realm istemcilerini etkiler, önerilmez): `$KC update realms/$R -s browserFlow=$F </dev/null`.

OTP'si olmayan kullanıcı, seviye 2 istendiğinde OTP Form adımında `CONFIGURE_TOTP` ile telefon uygulamasını kurmaya yönlendirilir.

## (d) Token ve introspection `acr` taşımalı

Portal `acr` değerini introspection yanıtından okur. `acr` istemci kapsamı (client scope) ve içindeki "acr loa level" eşleyici açık olmalıdır:

```bash
SID=$($KC get client-scopes -r $R -q name=acr --fields id --format csv --noquotes </dev/null)
$KC get client-scopes/$SID/protocol-mappers/models -r $R --fields name,config </dev/null
# "acr loa level" için: id.token.claim, access.token.claim ve introspection.token.claim = true olmalı

# İstemcinin varsayılan kapsamlarında acr var mı?
$KC get clients/$CID/default-client-scopes -r $R --fields name </dev/null
# Yoksa ekle:
$KC update clients/$CID/default-client-scopes/$SID -r $R </dev/null
```

Eşleyicide `access.token.claim` veya `introspection.token.claim` kapalıysa açın:
`$KC update client-scopes/$SID/protocol-mappers/models/<eslestirici-id> -r $R -s 'config."access.token.claim"=true' -s 'config."introspection.token.claim"=true' </dev/null`

## Deneme (test realm'i)

1. Portal test ortamında `AIDEXA_MFA_STEPUP_ENABLED=1` ile açın. Yönetici Ayarlar > Yönetici güvenliği > "İki adımlı doğrulama (MFA)" bölümünü açın.
2. `portal-admin` açık ve kilitli görünmelidir. Bir test rolünü (ör. `portal-access`) açıp kaydedin.
3. Test personeli: rol kapalıyken yalnız parola ile girer; rol açıkken parola sonrası OTP ister (ilk seferde telefon uygulamasını kurar).
4. Test yöneticisi: parola sonrası OTP ister; Yönetici Ayarlar ekranı açılır.
5. Keycloak seviye 2 vermezse portal bir kez yeniden dener, sonra "MFA tamamlanamadı" hata sayfasını gösterir (döngü olmaz).

## Geri alma (yalnız test realm'i)

```bash
$KC update clients/$CID -r $R -s 'authenticationFlowBindingOverrides={}' </dev/null
$KC delete authentication/flows/$FLOW_ID -r $R </dev/null
```

Portal tarafında `AIDEXA_MFA_STEPUP_ENABLED` kaldırılır veya `0` yapılır; yönetici ekranlarının kendi ACR şartı etkilenmez.

## Canlı realm `aidexa` uyarısı

Canlı realm'de OTP/ACR akışı henüz yoktur. Bu belge canlıya uygulanmamıştır. Canlıya geçmeden önce proje sahibinin ayrı onayı ve bu adımların canlıda uygulanması gerekir.
