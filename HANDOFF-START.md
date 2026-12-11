# Başlangıç — 11 Aralık 2026 (Türkiye saati)

Kaynak: Library'de erişilebilen en yeni AIDEXA-CORE49-V10-kumulatif-kaynak.zip, 10 Aralık 2026 20:47 UTC / 23:47 TRT. Son aramada daha yeni ZIP bulunmadı; sonraki otomasyon çıktılarının erişilebilirliği garanti değildir. Orijinal kaynak 253 dosya, 28 migration; SHA-256: 236a0a17e2fba1d08d97b1a0486e35b7b635cc1a51d54ab1b5b2a9a71db75468. CORE48 ve bu sohbetteki CORE12 paketinde bulunan her dosya adı CORE49'da mevcuttur; bu tek başına fonksiyonel bütünlük kanıtı değildir. CORE12 ile ortak migration, referans ve logo dosyaları byte-birebir aynı. CORE49 kaynaklarının içeriği değiştirilmedi; teslimat dokümanları ve yerel test raporu eklendi.

1. ZIP'i yalnız yeni, izole çalışma dizinine çıkar. `INSTALL.md` adımlarını izle.
2. Claude Code'a bu dizinde `CLAUDE.md` talimatını uygulat.
3. `TEST-PLAN.md` ve tüm `acceptance/pending-core*.md` dosyalarındaki işleri yürüt.
4. Başlangıç testinde 175 test, 164 başarılı, 5 hata, 6 DB skip. `handoff/LOCAL-TEST-CORE49.log` ham kayıt. Python compileall ve Node live-sync testi geçti. Gerçek DB/Keycloak/Docker testleri burada yürütülmedi.
5. Canlıya geçme. Sonuç ve düzeltilmiş kümülatif ZIP'i geri gönder. AIDEXA otomasyonu duraklatıldı; DF Project Studio ayrı.
