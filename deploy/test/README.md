# Test otomatik kurulumu (A-19)

Yalnız **test** ortamı (test.aidexacore.org.tr) içindir; canlıya dokunmaz.

- `otomatik-kurulum.sh`: GitHub `main` yeni commit gösterirse `/opt/aidexa/kaynak` eşitlenir (yalnız ff-only, elle değişiklik varsa durur), `aidexa/portal:test-<commit>` imajı derlenir, `/opt/aidexa/test/portal/compose.yaml` yeni imaja geçer. Sağlık kontrolü (giriş 302, konteyner çalışıyor, Traceback yok) geçmezse önceki imaja dönülür. Kullanılmayan eski `test-*` imajlarından en yeni 3'ü tutulur.
- Kayıt: `/opt/aidexa/yedek/raporlar/test-otomatik-kurulum.log` (gizli bilgi yazılmaz).
- `aidexa-test-otomatik-kurulum.timer`: her 3 dakikada bir çalıştırır.

Kurulum (sunucu root, bir kez): servis ve zamanlayıcı dosyaları `/etc/systemd/system/` altına kopyalanır, `systemctl daemon-reload`, `systemctl enable --now aidexa-test-otomatik-kurulum.timer`.
Durdurma: `systemctl disable --now aidexa-test-otomatik-kurulum.timer`.
Ön koşul: test compose'unda `AIDEXA_ADMIN_ENABLED` değeri `"true"` olmamalı (`"0"` veya `"1"`).
