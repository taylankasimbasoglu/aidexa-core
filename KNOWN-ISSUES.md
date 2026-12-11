# Bilinen açık işler / kabul engelleri

## Handoff sırasında doğrudan doğrulanan hata kayıtları
Python 3.13.5, `python -m unittest discover -s tests -v`: 175 test, 164 başarılı, 5 error, 6 skip. Ham kayıt `handoff/LOCAL-TEST-CORE49.log`.

| Test | Hata |
|---|---|
| test_calendar_audience.AudienceTests.test_snapshot_query_scoped | StopIteration: mock execute yanıt sırası yeni calendar_source_candidate sorgusunu karşılamıyor |
| test_calendar_inbox_page.InboxPageTests.test_page_scope_and_next | StopIteration: reconcile içindeki snapshot sorgusu mock yanıtlarını tüketiyor |
| test_calendar_reconcile.ReconcileTests.test_ambiguous_denied | AttributeError: Store None, tx yok |
| test_calendar_reconcile.ReconcileTests.test_revoked_scoped | Aynı AttributeError |
| test_calendar_reconcile.ReconcileTests.test_unique_merge | Aynı AttributeError |

Ön teşhis test fixture uyumsuzluğu; gerçek işlevin doğru olduğu henüz kanıtlanmadı. CORE48/49 ile eklenen snapshot/reconcile akışını ve transaction/lock bağlantılarını gerçek PostgreSQL'de doğrula. 6 DB skip: calendar, development, feedback, people, social, support. Test ortamı oluşturulmalı. Python compileall ve Node live-sync (22.16.0) geçti. CORE49'un kendi önceki test kaydı yalnız iki grup üç mock testi, gerçek DB/browser/server yok.

## Üretim engelleri
- Gerçek Flask portal mount, Keycloak verified callbacks, token/MFA ve Origin ortam yapılandırması eksik. Mevcut çalışan V1.3.6 ile uyum kanıtlanmalı.
- 28 migration gerçek sunucuda çalıştırılmadı; runtime yetkileri, eşzamanlı kilit, veri izolasyonu ve restore kabulü açık.
- V10 prototipinin 29 uygulama ve 87 bölüme gerçek iş servisleriyle bağlantısı tamamlanmış sayılmaz. Onaylı UI korunmalı; demo kullanımından kaçınılmalı.
- Resmi yıllık bayram kapsama kanıtı, kaynak gerçek HTML ve worker konfigürasyonu, v2 attestation yenilemesi, geçmiş bildirim sınırı, external audit, yük/performance, retention kurumsal politikası açık. Tüm ayrıntılar README son bölümleri ve `acceptance/pending-core*.md` dosyalarında.
- Gerçek şehir görselleri kullanıcı tarafından yüklenecek. IP-şehir eşleştirmesi, meteoroloji lisansı ve kaynak bağlantısı; haber/fiyat doğrulaması, sertifika yükleme/yetkinlik matrisi, destek SLA/ek/destek birimi yetkileri, detaylı geri bildirim raporları ve log gizliliği açık işler arasında. README tarihsel notlarının güncel kodla karşılaştırılması gerekir.
- Kesin tamamlanma yüzdesi yok; işlevleri gerçek kanıtla kapat.
