# DS-01 / EXA-58 — Katalog ve tasarım bağlamı karşılaştırması

13.12.2026. Kaynak inceleme kanalı: ChatGPT. Bu belge analizdir, yeni modül yerleşimi onayı değildir. 

Kaynaklar: GitHub main ac056cd569c75b6c9f71daf2528b782a12e349bb, portal/catalog.json blob 238ba4f9a1ca3ab57bb9f071ae9d6c3d9a783c34; Library AIDEXA_Guncel_Modul_Envanteri_CURRENT.md (04.10.2026, CURRENT/ACTIVE). Library referansının daha yeni Linear kararlarıyla mutabakatı gerekir; tam Linear belge metinleri araç üzerinden okunamadı. KAR-001 V1.3 uygulanır: sınıflandırma INT/DS ile ilişkili analiz; kesin yeni GEN/INT yerleşim kararı kullanıcı onayı olmadan yazılmaz.

## Kaynak farkı

GitHub katalog: 10 eski grup, 29 uygulama, 87 bölüm. 0 uygulama unpublished işaretli. Bu işaret gerçek sunucu yayın durumu değildir. Yeni üst envanter: A01–A06, B01–B02, C01–C04, E01–E02 = 14 kullanıcı sistemi; D01–D06 altı teknik servis; Sistem Yönetimi ayrı. Personel portal.js içinde katalogdan ayrı PERSONEL bağlamıyla işlenir. Katalog yalnızlığı uygulama yokluğuna kanıt değildir.

| Eski kod | Uygulama | Aday hedef | Eşleşme durumu | Gerekçe |
|---|---|---|---|---|
| MOD-01.01 | Küresel STK Fırsat ve Hibe Araştırma Merkezi | — | açık | Hibe araştırma merkezi üst envanterde açıkça yer almıyor. |
| MOD-01.02 | Küresel STK Eğitim ve Tatbikat Araştırma Merkezi | — | açık | Dış eğitim ve tatbikat araştırması A01 kurumsal eğitim ile aynı işlev değil. |
| MOD-02.01 | Proje ve Öneri Yönetim Platformu | — | açık | Proje ve Öneri Yönetim Platformu üst envanterde açıkça yer almıyor; ayrı proje korunmalı. |
| MOD-03.01 | Elektronik Sosyal İnceleme Yönetim Sistemi (E-SİYS) | A02 | eşleşme | Sosyal İnceleme Yönetimi. |
| MOD-03.02 | Hane Sosyoekonomik Analiz Sistemi | A02 | eşleşme | Aile/hane/dosya ve ihtiyaç analizi. |
| MOD-03.03 | Sosyal Yardım Karar Destek Sistemi | A02 | eşleşme | Değerlendirme ve Karar Yönetimi. |
| MOD-03.04 | Nakdi Yardım Takip Sistemi | A02 | eşleşme | Yardım Planlama ve Takip. |
| MOD-03.05 | Uluslararası Öğrenci Kayıt ve Takip Sistemi | A02 | eşleşme | Özel Yardım Programları/Uluslararası Öğrenci. |
| MOD-03.06 | Periyodik Yardım Yönetim Sistemi | A02 | eşleşme | Periyodik/Aylık Yardımlar. |
| MOD-04.01 | Giyim Yardımı Beden ve Talep Yönetim Sistemi | A02/A03/B02 | kısmi | Talep A02, mağaza ve teslimat A03; randevu ilişkisi B02. Beden ölçüsü sahipliği ayrıca belirlenmeli. |
| MOD-04.02 | Giyim Yardımı Hedef ve Performans Takip Sistemi | A03/C04 | kısmi | Mağaza performansı A03, rapor altyapısı C04; ölçüm sözleşmesi belirsiz. |
| MOD-04.03 | Mağaza Randevu Yönetim Sistemi | B02/A03 | eşleşme | Ortak Randevu Yönetimi; mağaza tüketicisi A03. |
| MOD-05.01 | İş Sağlığı ve Güvenliği Yönetim Sistemi | A01/A06 | kısmi | İSG personel/eğitim A01, operasyon A06; ortak İSG işlevleri ve yetki/veri sınırı ayrı tasarım kararı. |
| MOD-05.02 | Kişisel Verilerin Korunması ve Uyum Yönetim Sistemi | — | açık | KVKK kurum geneli işlevi üst envanterde ayrı sistem değil; PCU/SEC görevleriyle kapsam uzlaştırılmalı. |
| MOD-05.03 | Kurumsal Kalite Yönetim Sistemi | — | açık | Kalite yönetimi ayrı sistem olarak belirtilmiyor; AUD ortak altyapısıyla özdeş kabul edilmez. |
| MOD-05.04 | Geri Bildirim ve Memnuniyet Yönetim Sistemi | — | açık | Kurum geneli geri bildirim ile mevcut personel feedback ekranı aynı kapsam değil. |
| MOD-06.01 | Seri Numaralı Belge ve Koçan Yönetim Sistemi | A04 | eşleşme | Resmî Makbuz ve Belge Takibi; mevcut BKY proje kapsamı korunur. |
| MOD-06.02 | Kurumsal Arşiv Yönetim Sistemi | A04 | eşleşme | Arşiv Yönetimi. |
| MOD-06.03 | Dijital Talimat ve Tebliğ Yönetim Sistemi | B01 | eşleşme | Dijital Talimat ve Onay Yönetimi. |
| MOD-06.04 | Kurumsal Dokümantasyon Yönetim Sistemi | D03 | kısmi | Belge/versiyonlama kabiliyeti D03; kullanıcıya dönük dokümantasyon işlevi ayrıca doğrulanmalı. |
| MOD-07.01 | Bina ve Tesis Yönetim Sistemi | A06 | eşleşme | Tesis Yönetimi. |
| MOD-07.02 | Demirbaş Yönetim Sistemi | A06 | eşleşme | Demirbaş/Varlık Yönetimi. |
| MOD-07.03 | Kurumsal Zimmet Yönetim Sistemi | A06 | eşleşme | Zimmet Yönetimi. |
| MOD-07.04 | Araç ve Filo Yönetim Sistemi | A06 | eşleşme | Araç ve Filo Yönetimi. |
| MOD-08.01 | Afet ve Acil Durum Yönetim Sistemi | — | açık | Afet operasyonları üst envanterde açıkça ayrı sistem değil. |
| MOD-09.01 | AIDEXA CORE Kurumsal Eğitim ve Yetkinlik Akademisi | A01 | kısmi | Kurumsal Eğitim Yönetimi; geniş akademi kapsamı ayrıca doğrulanmalı. |
| MOD-10.01 | Şartlı Bağış Takip ve Kontrol Sistemi | A05 | eşleşme | Şartlı Bağış Yönetimi. |
| MOD-10.02 | Kumbara Takip Sistemi | A05 | eşleşme | Kumbara Takip. |
| MOD-10.03 | Fatura Ödeme Takip Sistemi | A04 | kısmi | Mali İşler kapsamıyla ilişkili; fatura ödeme alt işlevi açıkça belirtilmemiş. |

Toplam: 16 doğrudan anlamsal eşleşme, 6 kısmi/çapraz aday, 7 açık. Doğrudan eşleşme de taşıma onayı değildir. Eski slug, rol, izin, ikon, bağlantı ve kayıtlar değiştirilmez; eşleşmeyen modüller silinmez.

## Tasarım tüketici kapsamı
- A/B/C kullanıcı ekranları ve E dış kanalları ortak tasarım token/bileşen sözleşmesini bağlamına göre tüketir; giriş/dış kanal ile V10/Personel iç ekran bağlamları aynı palete zorlanmaz.
- D01–D06 teknik servisler UI modülü değildir; yalnız yetkili Platform Servisleri ekranının tasarım bağlamı vardır. Sistem Yönetimi ayrı konsol; DS-05 katalog, DS-07 yönetici tema yönetimi burada hedeflenir.
- portal/portal.js satır 19–34, 72–76, 91: katalog filtreleme, PERSONEL ayrı bağlam, sayım ve arama. aidexa_people/api.py satır 337–379: yönetici/personel UI allowlist ve rotalar. portal/people_mount.py satır 41–44: katalog ve kimlik bağlamı ile kayıt. Kaynak referansı canlı ekran kanıtı değildir.
- DS-02 tokenlar; DS-03 ortak UI Kit; DS-04 ikon ve navigasyon; DS-05 katalog; DS-07 dinamik tema; DS-06 bütünleşik kabul. Kaynak dosyaları değiştirilmedi.

## Açık kabul
- Kısmi/açık katalog eşleşmelerinin kullanıcı ve mevcut modül tasarım dokümanlarıyla doğrulanması (tamamı güncel kanıtla).
- Claude: gerçek çalışan sürüm, UI ekran ve yetki davranışlarının redakte edilmiş kanıtı. Canlıda hiçbir değişiklik veya gerçek veriyle ekran görüntüsü alınması istenmez; güvenli sentetik/izole örnek kullanılır.
- PR incelemesi ve DS-01 kapanış onayı. Katalog eşleştirme matrisi üretildi; kesin yerleşim mutabakatı bekliyor.
