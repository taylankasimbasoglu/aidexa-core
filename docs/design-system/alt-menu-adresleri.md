# Alt menü adresleri (A-69 eki, 19.12.2026)

29 uygulama, 92 alt menü (EXA-74, 23.12.2026: Belge Koçan 3 alt menü yerine prototipin 8 ana grubu). Dayanak: Altyapı ve Sunucu Kararları, A-69, "19.12.2026 ek". Kaynak: `portal/catalog.json` içindeki `path` alanı.

Kural: `/<uygulama>/<alt-menü>`; küçük harf, Türkçe karaktersiz, kelimeler tireli. Eski `#sN` yeni adrese yönlenir. API adresleri değişmez.
`/<uygulama>` kökü aynı kalır ve ilk alt menüyü gösterir. Tek istisna (A-69 ek 2): `/giyim-yardimi` ana modülün özet adresidir; Beden Ölçü Talep uygulaması `/giyim-yardimi/beden-olculeri` adresinden açılır.

Uygulamayla aynı adlı üç alt menü kurala göre olduğu gibi bırakıldı: `/zimmet/zimmet`, `/memnuniyet/memnuniyet`, `/sosyal-inceleme/sosyal-inceleme`.

Tek uygulamalı ana modül (EXA-118, 23.12.2026: İSG, Belge Koçan, Arşiv; `"single": true`) ayrı özet adresi almaz; modül uygulamanın mevcut adresinden açılır.

Kapsam dışı: `/personel` ve `/personel/egitim` ekranlarının iç sekmeleri `#sN` kullanmaz; kullanıcı kararı bekliyor.

Yeni alt menü eklenince: `path` alanı, bu tablo ve `deploy/nginx/aidexa-portal-alt-menu.conf` birlikte güncellenir (`tests/test_short_paths.py` denetler).

## Küresel Araştırma ve Kaynak Geliştirme

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Hibe Araştırma Merkezi | Hibe çağrıları | `/hibe-arastirma#s0` | `/hibe-arastirma/hibe-cagrilari` |
| Hibe Araştırma Merkezi | Fon fırsatları | `/hibe-arastirma#s1` | `/hibe-arastirma/fon-firsatlari` |
| Hibe Araştırma Merkezi | İş birliği | `/hibe-arastirma#s2` | `/hibe-arastirma/is-birligi` |
| Eğitim ve Tatbikat Araştırma | Eğitim fırsatları | `/egitim-arastirma#s0` | `/egitim-arastirma/egitim-firsatlari` |
| Eğitim ve Tatbikat Araştırma | Tatbikatlar | `/egitim-arastirma#s1` | `/egitim-arastirma/tatbikatlar` |
| Eğitim ve Tatbikat Araştırma | Kapasite geliştirme | `/egitim-arastirma#s2` | `/egitim-arastirma/kapasite-gelistirme` |

## Proje ve Kurumsal Gelişim

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Proje ve Öneri Yönetim Platformu | Öneriler | `/proje-studyosu#s0` | `/proje-studyosu/oneriler` |
| Proje ve Öneri Yönetim Platformu | Projeler | `/proje-studyosu#s1` | `/proje-studyosu/projeler` |
| Proje ve Öneri Yönetim Platformu | Şablonlar | `/proje-studyosu#s2` | `/proje-studyosu/sablonlar` |

## Sosyal Yardım Yönetimi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| E-Sosyal İnceleme | Başvurular | `/sosyal-inceleme#s0` | `/sosyal-inceleme/basvurular` |
| E-Sosyal İnceleme | Sosyal inceleme | `/sosyal-inceleme#s1` | `/sosyal-inceleme/sosyal-inceleme` |
| E-Sosyal İnceleme | Değerlendirme | `/sosyal-inceleme#s2` | `/sosyal-inceleme/degerlendirme` |
| Hane Analizi | Hane bilgileri | `/hane-analiz#s0` | `/hane-analiz/hane-bilgileri` |
| Hane Analizi | Sosyoekonomik analiz | `/hane-analiz#s1` | `/hane-analiz/sosyoekonomik-analiz` |
| Hane Analizi | İhtiyaçlar | `/hane-analiz#s2` | `/hane-analiz/ihtiyaclar` |
| Yardım Karar Destek | Uygunluk | `/karar-destek#s0` | `/karar-destek/uygunluk` |
| Yardım Karar Destek | Karar süreçleri | `/karar-destek#s1` | `/karar-destek/karar-surecleri` |
| Yardım Karar Destek | Değerlendirme | `/karar-destek#s2` | `/karar-destek/degerlendirme` |
| Nakdi Yardım Takip | Ödeme planı | `/nakdi-yardim#s0` | `/nakdi-yardim/odeme-plani` |
| Nakdi Yardım Takip | Takip | `/nakdi-yardim#s1` | `/nakdi-yardim/takip` |
| Nakdi Yardım Takip | Raporlama | `/nakdi-yardim#s2` | `/nakdi-yardim/raporlama` |
| Uluslararası Öğrenci | Başvuru | `/uluslararasi-ogrenci#s0` | `/uluslararasi-ogrenci/basvuru` |
| Uluslararası Öğrenci | Öğrenci kayıtları | `/uluslararasi-ogrenci#s1` | `/uluslararasi-ogrenci/ogrenci-kayitlari` |
| Uluslararası Öğrenci | Takip | `/uluslararasi-ogrenci#s2` | `/uluslararasi-ogrenci/takip` |
| Periyodik Yardımlar | Yardım planı | `/periyodik-yardim#s0` | `/periyodik-yardim/yardim-plani` |
| Periyodik Yardımlar | Periyot | `/periyodik-yardim#s1` | `/periyodik-yardim/periyot` |
| Periyodik Yardımlar | Teslimat takibi | `/periyodik-yardim#s2` | `/periyodik-yardim/teslimat-takibi` |

## Lojistik ve Dağıtım Yönetimi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Beden Ölçü Talep | Beden ölçüleri | `/giyim-yardimi#s0` | `/giyim-yardimi/beden-olculeri` |
| Beden Ölçü Talep | Talep formları | `/giyim-yardimi#s1` | `/giyim-yardimi/talep-formlari` |
| Beden Ölçü Talep | Teslimat noktaları | `/giyim-yardimi#s2` | `/giyim-yardimi/teslimat-noktalari` |
| Giyim Performans | Hedefler | `/giyim-performans#s0` | `/giyim-performans/hedefler` |
| Giyim Performans | Gerçekleşme | `/giyim-performans#s1` | `/giyim-performans/gerceklesme` |
| Giyim Performans | Performans | `/giyim-performans#s2` | `/giyim-performans/performans` |
| Mağaza Randevu | Randevu takvimi | `/magaza-randevu#s0` | `/magaza-randevu/randevu-takvimi` |
| Mağaza Randevu | Saat planı | `/magaza-randevu#s1` | `/magaza-randevu/saat-plani` |
| Mağaza Randevu | Mağaza | `/magaza-randevu#s2` | `/magaza-randevu/magaza` |

## Kalite ve Denetim Yönetimi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| KVKK Yönetimi | Veri envanteri | `/kvkk#s0` | `/kvkk/veri-envanteri` |
| KVKK Yönetimi | Uyum | `/kvkk#s1` | `/kvkk/uyum` |
| KVKK Yönetimi | Başvurular | `/kvkk#s2` | `/kvkk/basvurular` |
| Kalite Yönetimi | Süreçler | `/kalite#s0` | `/kalite/surecler` |
| Kalite Yönetimi | Dokümanlar | `/kalite#s1` | `/kalite/dokumanlar` |
| Kalite Yönetimi | Denetimler | `/kalite#s2` | `/kalite/denetimler` |
| Geri Bildirim ve Memnuniyet | Geri bildirim | `/memnuniyet#s0` | `/memnuniyet/geri-bildirim` |
| Geri Bildirim ve Memnuniyet | Memnuniyet | `/memnuniyet#s1` | `/memnuniyet/memnuniyet` |
| Geri Bildirim ve Memnuniyet | İyileştirme | `/memnuniyet#s2` | `/memnuniyet/iyilestirme` |

## Kurumsal Bilgi, Belge ve Arşiv Yönetimi (menüde yok; adresleri sürer)

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Dijital Talimat ve Tebliğ | Talimat | `/talimat-teblig#s0` | `/talimat-teblig/talimat` |
| Dijital Talimat ve Tebliğ | Tebliğ | `/talimat-teblig#s1` | `/talimat-teblig/teblig` |
| Dijital Talimat ve Tebliğ | Takip | `/talimat-teblig#s2` | `/talimat-teblig/takip` |
| Dokümantasyon | Dokümanlar | `/dokumantasyon#s0` | `/dokumantasyon/dokumanlar` |
| Dokümantasyon | Sürüm | `/dokumantasyon#s1` | `/dokumantasyon/surum` |
| Dokümantasyon | Onay | `/dokumantasyon#s2` | `/dokumantasyon/onay` |

## İdari İşler Yönetimi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Bina ve Tesis | Tesis kayıtları | `/tesis#s0` | `/tesis/tesis-kayitlari` |
| Bina ve Tesis | Bakım | `/tesis#s1` | `/tesis/bakim` |
| Bina ve Tesis | Alan yönetimi | `/tesis#s2` | `/tesis/alan-yonetimi` |
| Demirbaş Yönetimi | Envanter | `/demirbas#s0` | `/demirbas/envanter` |
| Demirbaş Yönetimi | Konum | `/demirbas#s1` | `/demirbas/konum` |
| Demirbaş Yönetimi | Durum | `/demirbas#s2` | `/demirbas/durum` |
| Zimmet Yönetimi | Zimmet | `/zimmet#s0` | `/zimmet/zimmet` |
| Zimmet Yönetimi | Devir | `/zimmet#s1` | `/zimmet/devir` |
| Zimmet Yönetimi | İade | `/zimmet#s2` | `/zimmet/iade` |
| Araç ve Filo | Araç kayıtları | `/filo#s0` | `/filo/arac-kayitlari` |
| Araç ve Filo | Bakım | `/filo#s1` | `/filo/bakim` |
| Araç ve Filo | Gider | `/filo#s2` | `/filo/gider` |

## Afet Acil Durum Yönetimi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Afet ve Acil Durum | Hazırlık | `/afet#s0` | `/afet/hazirlik` |
| Afet ve Acil Durum | Koordinasyon | `/afet#s1` | `/afet/koordinasyon` |
| Afet ve Acil Durum | Kaynak planı | `/afet#s2` | `/afet/kaynak-plani` |

## Eğitim Akademisi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Eğitim Akademisi | Eğitimler | `/akademi#s0` | `/akademi/egitimler` |
| Eğitim Akademisi | Yetkinlik | `/akademi#s1` | `/akademi/yetkinlik` |
| Eğitim Akademisi | Katılım | `/akademi#s2` | `/akademi/katilim` |

## Mali İşlem ve Kontrol Yönetimi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Şartlı Bağış | Bağış amacı | `/sartli-bagis#s0` | `/sartli-bagis/bagis-amaci` |
| Şartlı Bağış | Tahsis | `/sartli-bagis#s1` | `/sartli-bagis/tahsis` |
| Şartlı Bağış | Kontrol | `/sartli-bagis#s2` | `/sartli-bagis/kontrol` |
| Kumbara Takip | Kumbara kayıtları | `/kumbara#s0` | `/kumbara/kumbara-kayitlari` |
| Kumbara Takip | Tahsilat | `/kumbara#s1` | `/kumbara/tahsilat` |
| Kumbara Takip | Takip | `/kumbara#s2` | `/kumbara/takip` |
| Fatura Ödeme Takip | Faturalar | `/fatura#s0` | `/fatura/faturalar` |
| Fatura Ödeme Takip | Ödeme planı | `/fatura#s1` | `/fatura/odeme-plani` |
| Fatura Ödeme Takip | Takip | `/fatura#s2` | `/fatura/takip` |

## İSG Yönetimi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| İSG Yönetimi | Risk değerlendirme | `/isg#s0` | `/isg/risk-degerlendirme` |
| İSG Yönetimi | İSG kayıtları | `/isg#s1` | `/isg/isg-kayitlari` |
| İSG Yönetimi | Kontroller | `/isg#s2` | `/isg/kontroller` |

## Belge Koçan Yönetimi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Belge Koçan Yönetimi | Görevlerim | `/belge-kocan#s0` | `/belge-kocan/gorevlerim` |
| Belge Koçan Yönetimi | Genel Durum | `/belge-kocan#s1` | `/belge-kocan/genel-durum` |
| Belge Koçan Yönetimi | Talep | `/belge-kocan#s2` | `/belge-kocan/talep` |
| Belge Koçan Yönetimi | Belge Stoğu | `/belge-kocan#s3` | `/belge-kocan/belge-stogu` |
| Belge Koçan Yönetimi | İşlemler | `/belge-kocan#s4` | `/belge-kocan/islemler` |
| Belge Koçan Yönetimi | Klasör İşlemleri | `/belge-kocan#s5` | `/belge-kocan/klasor-islemleri` |
| Belge Koçan Yönetimi | Raporlar | `/belge-kocan#s6` | `/belge-kocan/raporlar` |
| Belge Koçan Yönetimi | Ayarlar ve Tanımlar | `/belge-kocan#s7` | `/belge-kocan/ayarlar-ve-tanimlar` |

## Arşiv Yönetimi

| Uygulama | Alt menü | Mevcut adres | Yeni adres |
|---|---|---|---|
| Arşiv Yönetimi | Arşiv kayıtları | `/arsiv#s0` | `/arsiv/arsiv-kayitlari` |
| Arşiv Yönetimi | Sınıflandırma | `/arsiv#s1` | `/arsiv/siniflandirma` |
| Arşiv Yönetimi | Arama | `/arsiv#s2` | `/arsiv/arama` |
