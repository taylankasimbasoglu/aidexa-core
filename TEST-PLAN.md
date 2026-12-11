# Sunucu kabul planı — CORE49

Her satır PASS/FAIL/SKIP/BLOCKED, komut, ortam, beklenen/gerçek sonuç, log ve düzeltme commit'i ile raporlanır. Başlangıç: 175 test, 164 pass, 5 error, 6 skip. Gerçek veri yerine sentetik kullanıcılar (en az iki birim, iki personel, review, admin, pasif hesap) kullan.

| ID | Test | Kabul ölçütü |
|---|---|---|
| T01 | Paket ve geçmiş | CRC, tüm baseline SHA, referans SHA, logo; yeni çalışma kopyası ve başlangıç commit'i |
| T02 | Regresyon | `python -m unittest discover -s tests -v`, `python -m compileall -q aidexa_people migrate.py calendar_attest.py tests ui`, `node tests/test_live_sync.mjs`; 5 bilinen hatayı araştır; skip gerekçeli |
| T03 | PostgreSQL migration | İzole PG16, 001–028 sıralı, ikinci koşu idempotent, checksum uyuşmazlığı ve rollback testi |
| T04 | DB güvenliği | Runtime owner değil; DDL/ayrıcalık/esas evidence tablosu erişimi reddedilir; iki personel arasında izolasyon, transaction, concurrency |
| T05 | Keycloak / HTTP | Gerçek doğrulanmış oturum, yanlış issuer/audience/token, expiry, pasif/review, doğru rol, MFA, logout, CSRF ve Origin denial; gerçek Flask mount |
| T06 | Benim Sayfam | Orijinal tasarım, foto/logo, kıdem, izin, kutlama, özel veri, bağlantı kesilince verilerin kaldırılması; gerçek API/DB |
| T07 | Personel ve izin | Organizasyon, personel eşleştirme, izin onay/iptal/tamamlama, eşzamanlı çakışma, bakiye mutabakatı |
| T08 | Yaşam haberleri | Onay, hedef kitle, onay geri çekme, takdir, bildirim, aile verisi gizliliği |
| T09 | İçerik ve şehir | Kaynak URL izin listesi, SSRF koruması, fiyat geçmişi, stale durum, manuel 12 şehir/36 alan, fotoğraf doğrulama, EXIF/optimizasyon, izinli dış kaynak |
| T10 | Eğitim, destek, feedback | İş akışı, yetkiler, kayıt sürümü, anket mükerrer oy ve en az 5 kişi eşiği, loglarda kimlik sızıntısı |
| T11 | Takvim | Sabit/yarım gün, resmi dinî tarih kaynak doğrulaması, çapraz yıl, kapsam attestation, aday onay/yayın/geri alma, manuel çakışma |
| T12 | Bildirim | Kararlı kimlik, okundu koruma, başlık/tarih değişimi, hedef/organizasyon değişiminde erişimin kaldırılması, eski anahtar mutabakatı, okunmamış sayı, worker concurrency, gizli içeriğin cache'den temizlenmesi |
| T13 | Saklama/evidence | Önizleme, hold, worker ve audit, owner-only evidence, yetkisiz erişim/red, rollback dışı audit; kurumsal onay olmadan imha yok |
| T14 | V10 çalışma UI | 10 grup/29 uygulama/87 bölüm referans açılışı, flyout, filtre, tablo, erişilebilirlik, gerçek modül yetkisi ve API; demo sayıları/CRUD canlıda yok |
| T15 | Tarayıcı | Chromium gerçek HTTP, JS syntax, referans karşılaştırması; 3 saniye polling, bağlantı/oturum hatası; local browser fixture başarıları gerçek kabul sayılmaz |
| T16 | Operasyon | İşçi servislerini yalnız ayrı ortamda dene; timeout, restart, kaynak hatası, log redaksiyonu, backup/restore ve yük testi, kaynak kapasitesi |
| T17 | Entegrasyon ve kapanış | Mevcut çalışan hizmetlerin değişmediğini doğrula; tüm `acceptance/pending-core31.md`–`pending-core49.md` kayıtlarını kapat veya açıkça BLOCKED bırak; canlıya geçiş için ayrıca karar |

İlk beş hata için `KNOWN-ISSUES.md`. CORE30 script gerçek DB testlerinin ilk çalıştırıcısıdır; Keycloak/HTTP, browser ve yük testlerini kendiliğinden sağlamaz. Gerçek kabul ortamı kurulmadan PASS yazma. Üretim sisteminde yıkıcı test yapma.
