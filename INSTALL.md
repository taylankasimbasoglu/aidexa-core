# İzole sunucu test kurulum talimatı

**Canlı kurulum değil, kaynak aktarımı ve kabul hazırlığıdır.** Önce sunucunun kaynak ve port kapasitesini kontrol et. Root SSH kullanılsa bile Claude'u mümkünse ayrı, kısıtlı çalışma hesabıyla ve yalnız test dizininde çalıştır; Docker erişimi root eşdeğeri olabilir, yetkiyi sınırla. Mevcut uygulama dizinlerinin üzerine yazma.

Windows PowerShell (sunucu adresi bu depoda tutulmaz; Linear "AIDEXA Core — Altyapı ve Sunucu Kararları — CURRENT" belgesinden alınıp `$env:AIDEXA_SUNUCU` olarak tanımlanır):
```powershell
scp -i "$env:USERPROFILE\.ssh\aidexa_vps" "$env:USERPROFILE\Downloads\AIDEXA-CORE49-SUNUCU-TEST.zip" "root@$env:AIDEXA_SUNUCU":/root/
ssh -i "$env:USERPROFILE\.ssh\aidexa_vps" "root@$env:AIDEXA_SUNUCU"
```
Sunucuda (yeni dizin; var olan dizine yazmaz):
```bash
set -e
umask 077
WORK=$(mktemp -d /root/aidexa-core49-review.XXXXXX)
python3 -m zipfile -t /root/AIDEXA-CORE49-SUNUCU-TEST.zip
python3 -m zipfile -e /root/AIDEXA-CORE49-SUNUCU-TEST.zip "$WORK"
cd "$WORK"
sha256sum -c BASELINE-SHA256SUMS.txt
sha256sum -c reference/SHA256SUMS.txt
pwd
```
ZIP doğrulaması önce yerel yayımlanan SHA-256 ile karşılaştırılmalıdır. Kaynak değişiklikleri için ayrı kopya/yerel Git oluştur, salt okunur baseline sakla. `git init` sonrası ilk commit'e kişisel veriler ve secret dahil etme; remote push yapma. Claude Code zaten kuruluysa `claude` ile aç; bu klasörün `CLAUDE.md` dosyasını okuyup TEST-PLAN.md'yi uygulamasını söyle. Kurulu değilse mevcut sunucu politikası uyarınca kurulum için ayrıca onay al.

### PostgreSQL kabulü (Claude tarafından)
Mevcut Docker, disk/RAM ve izinleri kontrol et (`docker ps`, `docker image ls`, `df -h`, `free -h`, `ss -ltn`); secret içeren inspect/env çıktısını raporlama. Test için yeni image etiketi seç; kaynak `acceptance/run-postgres.sh` varsayılan `aidexa-acceptance-python:local` etiketine bağlı. Bu etiket başka işe aitse çalışma kopyasında benzersiz test etiketi ayarla; çalışan image üzerine yazma. Dockerfile registry erişimi gerektirir.
```bash
docker build -f acceptance/Dockerfile -t aidexa-acceptance-python:local .
bash acceptance/run-postgres.sh
```
Yalnızca varsayılan test etiketi boş veya bu çalışma için ayrılmışsa bu komutları kullan. Script benzersiz container ve network none kullanır, port yayınlamaz, DB'yi test sonunda kaldırır. Test parolaları yalnız disposable ortam içindir. Python runner migration'ları iki kez ve unittest discovery çalıştırır. Browser fixture'ları atlanabilir/bağımlılık eksikliği çıkabilir; ayrıca Node/Chromium ile doğrula, eksik testi başarılı sayma. Kaynak kodunun doğrudan production'a kopyalanması, mevcut servislerin restart edilmesi, systemd şablonlarının kurulması ve prod DB migration yasaktır.

### Keycloak ve gerçek HTTP
Mevcut portal kaynaklarını ve callback sözleşmesini incele. Ayrı test portalı, ayrı realm/instance ve DB, sentetik hesaplar, yalnız loopback erişimi veya SSH tüneli kullan. Port çakışmasını kontrol et. Üretim secret kopyalama. Mevcut Origin kuralını güvenli test yapılandırmasına taşı, geniş CORS veya dev bypass oluşturma. Canlıya geçiş ancak tüm sonuçlar kullanıcı tarafından ayrıca onaylandıktan sonra planlanır.
