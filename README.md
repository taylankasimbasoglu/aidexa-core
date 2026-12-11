# AIDEXA CORE V8 — CORE-01 / ORG altyapı geliştirme paketi

Bu paket ara geliştirme teslimidir. **CANLIYA KURMAYIN.** Mevcut `/panel`, Keycloak, Nginx, 29 uygulama ve V8 onaylı HTML değişmez. Referans HTML dosyaları yalnızca tasarım bütünlüğü için kopyalandı; örnek veriler PostgreSQL'e aktarılmaz.

## Gerçek kod kapsamı
- PostgreSQL şeması: organizasyon ağacı, Keycloak subject ile birebir personel eşleştirmesi, ayrı aile günleri, tercih kayıtları, doğrulanmış izin bakiyesi, işlem denetimi, organizasyon sürümü. Şema göçü işlem bütünlüğü ve SHA-256 kontrolü ile uygulanır. Ayrı, kısıtlı çalışma hesabı kullanılır.
- Personel/inceleme türleri ayrıdır. Aile kayıtlarına sadece kayıt sahibinin oturum kimliğiyle erişilir. İK listesi aile bilgilerini içermez. Aile kayıtları gün/ay ve tercih edilen isimle sınırlıdır. Yönetici işlemi mevcut portal-admin ve 5 dakika içinde doğrulanmış MFA gerektirir. Personel oluşturma/düzenlemede ayrıca güvenilir Keycloak dizin kontrolü zorunludur.
- Kıdem sayacı (yıl, ay, gün, saat, dakika) ve 1/3/5/10/15/20 rozetleri. Saat bilgisi verilmediğinden işe giriş tarihinin 00.00'ı varsayılır; fiilî çalışılan saat değildir. 29 Şubat özel günleri artık olmayan yıllarda 28 Şubat olarak gösterilir; bu ürün kararı gözden geçirilebilir.
- İzin bakiyesi İK tarafından doğrulanan kayıt: devreden + hak edilen - kullanılan. Bekleyen ayrı gösterilir. İzin verisi yoksa null, hiçbir varsayılan hak veya örnek izin üretmez. Bu faz otomatik hukuki hak hesabı veya izin talep/onay süreci içermez.
- Parametreli SQL, sürüm uyuşmazlığında 409, aile kaydında sahiplik filtresi, işlem bazlı transaction, pasif ve inceleme hesaplarının kısıtlanması. Denetim kaydı aile adı/özel gün ayrıntısı içermez. KVKK saklama/imha politikası ve denetim erişimi sonraki aşamada belirlenir.

## API sözleşmesi
Tümü mevcut portalın `/panel/people-v1` koruma alanında. GET /me doğrudan oturumun subject değerini kullanır, dışarıdan personel id kabul etmez. Boş personel kaydı `status: unlinked`. `revision` personel sürümü, `orgRevision` organizasyon sürümü. `/me` veri yapısı V8 profile/family/leave/prefs alanlarına uyarlanmıştır. UI bağlantısı henüz yapılmadı; yeni kaydı başka oturumda otomatik gösterecek SSE/polling sonraki aşamadır. API kaydın commit edilmesinden sonra sonraki GET'te yeni değeri verir.

| Method | Path | Açıklama |
|---|---|---|
| GET | /me | Kendi personel kartı, kıdem, özel günler, izin ve tercihler |
| PUT | /me/family/{uuid} | {version, record:{name,kind,month,day}}; kind child/spouse/marriage/self/other |
| DELETE | /me/family/{uuid} | {version} |
| PATCH | /me/settings | {version,settings:{family:false,...}} |
| GET | /admin/people | İK personel listesi (aile bilgisi yok, en fazla 5000; sayfalama sonraki faz) |
| PUT | /admin/people/{subject} | {first,last,title,unitId,start,type,active,version}; yeni kayıtta version:null; type staff/review |
| GET | /admin/units | İK organizasyon listesi |
| PUT | /admin/units/{uuid} | {code,name,parentId,active,version}; yeni kayıtta version:null |
| PUT | /admin/leave/{subject} | {version,carry,earned,used,pending,asOf,reference} |

Yazma işlemleri mevcut www origin + X-CSRF-Token + server session gerektirir. Yetki kontrolleri tarayıcıya bırakılmaz. ACR eşleşmesi mevcut güvenlik yapılandırmasıyla sağlanmalıdır. Kimlik callback'leri gerçek `security.mount` içerisindeki doğrulanmış roller ve claim fonksiyonları olmalıdır; `verified_subject_exists` mevcut yetkili dizin servisi ile tam subject eşleştirmesi yapmalıdır. Bu callback bağlanmadan paket etkinleştirilmemelidir. Yeni API henüz çalışan wsgi mount'a eklenmedi. Yeni personel modülü katalogda yayınlanmadı.

## Test ve kurulum notları (geliştirici için)
`python -m unittest discover -s tests -v` — yerel domain testleri; test PostgreSQL yapılandırması yoksa DB kabul testi skip edilir. `python -m compileall -q aidexa_people migrate.py tests`.
`requirements.txt` yalnızca PostgreSQL sürücüsünü tanımlar; portalın mevcut Flask sürümünü değiştirmeyin. Nihai dağıtımda sürümler ve hash'ler sabitlenecektir.
`migrate.py` yalnızca onaylı ayrılmış uygulama DB'sinde, yedek alındıktan sonra, ayrı owner DSN ve önceden oluşturulmuş en az yetkili login runtime rolü ile yürütülür. Ortam değişkenleri `AIDEXA_PEOPLE_MIGRATION_DSN` ve `AIDEXA_PEOPLE_RUNTIME_ROLE`. Keycloak DB'sine uygulanmaz. Runtime rolü owner veya ayrıcalıklı rol üyesi olmamalıdır. Üretim kimlik bilgileri paket içermez. Canlı sunucu uyumluluk kontrolü bekleniyor.
PostgreSQL kabul testi için yalnızca disposable test veritabanı kullanılır: `AIDEXA_PEOPLE_TEST_DSN`, `AIDEXA_PEOPLE_TEST_ONLY=YES`. Sentetik kayıtlar bırakır; gerçek DB kullanmayın. Kullanıcıdan ayrı test kurulumu istenmiyor; nihai testler geliştirme aşaması ve toplu kabul kapsamında yürütülecek.

## Açık kapsam
Gerçek DB/Flask HTTP testi, migration doğrulaması, profil fotoğrafları, personel giriş UI bağlantısı, görev geçmişi, izin hak/talep/onay motoru, anlık bildirim motoru, çalışma arkadaşları/paylaşım onayı, haberler/fiyatlar, tatiller, hava durumu/şehir görselleri, eğitim, takdir, 100 mesaj editoryal yayın, destek, MFA kullanıcı tercihleri, canlı mount ve toplu kabul. Bunlar tamamlanmış değildir. Mevcut sunucuya müdahale yapılmadı.


# CORE02 — İK yönetimi, izin iş akışı ve veri yenileme

CORE01 üzerine eklenmiştir; ilk migration değiştirilmedi. `002_leave_workflow.sql` yeni tabloyu ekler, `migrate.py` runtime izinlerini günceller. Eski README üst bölümünün henüz yapılmadığına dair notlarının bir kısmı aşağıdaki yeni kapsamla güncellenmiştir.

- `/panel/people-v1/admin/ui`: gerçek API'ye bağlı personel kartı, organizasyon, doğrulanmış izin bakiyesi ve izin talep/onay yönetimi. Mevcut oturum, rol ve yakın zamanda MFA şartı korunur. Kaynaklar da bu kontrolün arkasındadır. Bu yönetim ekranı referans V8 prototipinden ayrıdır; henüz portal menüsüne bağlanmamıştır. Subject elle girilir, dizin callback'i gerçek kullanıcıyı doğrulamalıdır.
- İzin talebi: `GET /me/leave-requests`, `PUT /me/leave-requests/{uuid}` (version, start, end, days), `PATCH /me/leave-requests/{uuid}` (version, action=cancel). İK: `GET /admin/leave-requests`, `PATCH /admin/leave-requests/{subject}/{uuid}` (version, action=approve/reject/cancel/complete; approve için charged). `GET /admin/leave/{subject}` yalnız İK doğrulanmış bakiyeyi döndürür. `/context` ve `/admin/context` oturuma ait CSRF bilgisi verir.
- Onaylı izin ayrılır, bitiş gününden sonra tamamlandığında kullanılan günlere eklenir. Harici bekleyen bakiye ayrı kalır. Çakışma, mükerrer tamamlamayı ve fazla onaylamayı önlemek için personel satır kilidi kullanılır. Personel yalnız kendi bekleyen talebini iptal eder. İK gün sayısını doğrular; mevzuata dayalı otomatik hak ve iş günü hesabı henüz eklenmedi. Harici kayıtlarla mutabakat gereklidir.
- `static/live-sync.js`: 3 saniyelik varsayılan, tek uçuşlu, iptal edilebilir ve kimlik hatasında duran güncelleme adaptörü. V8 ana ekranına bağlanması ve anlık SSE sonraki faz. Ağ hatasında tüketici açık bir hata göstermeli; örnek kayda dönmemelidir.
- V8 referans HTML ve çalışma şablonu değişmedi. Bu fazda hiçbir canlı kurulum yapılmaz.
- Test: `python -m unittest discover -s tests -v`, `node tests/test_live_sync.mjs`, `node --check aidexa_people/static/management.js`. PostgreSQL/Flask ve tarayıcı kabul testleri henüz çalıştırılmadı.
- Sıradaki: gerçek portal güvenlik callback'leri ile bağlantı; personel kendi izin talep UI'si ve V8 veri adaptörü; kutlama/paylaşım/onay motoru; diğer tüm V8 kapsamı.

# CORE03 — V10 onaylı çalışma UI, gerçek logo, personel izin ekranı
- `ui/` V10 onaylı çalışma tasarımı ve V8 orijinal kişisel ekranını içerir. `ui/assets/logo.png` V1.3.6 dağıtımındaki `assets/logo.png` dosyasının byte-birebir kopyasıdır (SHA256 fd1133b4d1a9daf61df40ed309735c845b5a8823da31214ce33ff0157967946e). Önceki gömülü PNG bozuktu. `build.py` iki sayfada gerçek logoyu kullanır; orijinal V8 dosyası değişmez. V10 prototipte örnek veri ve yetki simülasyonu vardır; canlıya yüklenmez.
- `/panel/people-v1/me/leave-ui` kişisel izin ekranı: doğrulanmış bakiye, talep oluşturma, bekleyen talebi iptal etme, durum listesi ve 3 saniyelik güncelleme. API oturum kontrolü, CSRF, kayıt sürümü ve mevcut iş akışını kullanır; demo veriye dönmez. Kaynakları `/panel/people-v1/self-assets/` altında oturum korumasındadır. İzin gün sayısı hâlâ İK tarafından doğrulanır. Onaylı V8 kartına bağlantı ve canlı portal mount işlemleri henüz yapılmadı.
- `tests/test_self_leave_ui.py` doğrudan Chromium üzerinden simüle edilmiş fetch sözleşmesini ve iki logonun render edilmesini sınar. Gerçek PostgreSQL/Keycloak testi değildir; localhost gezinmesi ortam politikasıyla engellendiği için HTTP testi de değildir. V10 testleri de yeniden çalıştırılmıştır: 29 uygulama/87 bölüm, 10 grup flyout. Canlıya kurmayın.
- Sonraki: V8 gerçek snapshot adaptörü ve portal security callback bağlantısı, kutlama/paylaşım motorları, diğer kaynak entegrasyonları; V10 katalog/iş ekranlarının gerçek API'lere bağlanması. Mevcut 29 uygulama korunur.

# CORE04 — Kişisel ekran gerçek API adaptörü ve kutlamalar
- CORE03 kümülatif paketinden ilerler. `ui/` onaylı V8/V10 kaynakları korunur. `ui/build_live_home.py` onaylı birleşik HTML'den ayrı bir canlı ekran türetir: demo scriptleri, localStorage, iframe ve örnek yönetim girişleri tamamen çıkarılır; mevcut CSS, SVG ikon/madalya çizimleri ve gerçek logo kullanılır. Derleme için BeautifulSoup gerekir; üretim çalışmasında gerekmez. `ui/live-home-main.js` yeni adaptörün düzenlenebilir kaynağıdır.
- `/panel/people-v1/me/home-ui` ve `/home-assets/<asset>` oturum korumalıdır. `/me` API'sinden gerçek kart, aile, izin, kıdem ve tercihler okunur; 3 saniyelik polling uygulanır. Erişim/bağlantı hatasında kişisel içerik kaldırılır. Yeni kayıtları sunucudan almadan örnek veriye dönülmez. Eksik izin kaydı tire olarak gösterilir. Profil fotoğrafı, harici içerikler, bildirimler ve geri kalan kartlar henüz bağlanmamıştır; açık durum mesajı gösterilir. Bu ara ekran tam fonksiyonlu canlı portal değildir. Mevcut çalışma paneli `/panel` bağlantısı kullanılır, V10'un üretim mount'u sonraki fazdır. Doğrudan oturum açılışına bağlanmadı.
- Aile özel günleri ekle/düzenle/sil ve kişisel tercih formları mevcut API, CSRF ve sürüm kontrolü ile bağlanmıştır; bu yazma işlemlerinin uçtan uca testleri beklemektedir. Bu ara sürümün form görünümleri nihai UI bileşen standardı için tekrar kontrol edilecektir. Kurumsal mesajlar hâlâ onaylı sabit varsayılandır; yönetim kütüphanesi sonraki aşama. MFA ayarı sunulmaz, gerçek entegrasyon olmadan simüle edilmez.
- `celebrations.py` yalnız ilgili personelin özel günlerini üretir: işe girişin ilk günü hizmet yıl dönümü sayılmaz; 29 Şubat kuralı, yıl geçişi, kişisel opt-out, 0–30 gün saklama aralığı, varsayılan 3 gün. `/me` yanıtı `celebrations` alanını içerir. İlk başarılı snapshot'ta o günün kutlamaları modal açar; sonraki günlerde kutlama kartı görünür. Bu, henüz gerçek giriş yönlendirmesi değildir. Çalışma arkadaşlarına yayın yapılmaz.
- Doğrulama: 37 unittest keşfedildi, 36 geçti, 1 PostgreSQL skip; önceki izin UI ve logo tarayıcı kontrat testleri ile polling Node testi geçti. Yeni tarayıcı kontrat testi (sentetik fetch): kişi/kıdem/izin gösterimi, kutlama modalı, güncelleme, boş izin, metin XSS ve 403 sonrası temizleme. Flask HTTP, gerçek PostgreSQL, Keycloak, gerçek CRUD ve canlı portal mount bekliyor. Canlı sunucuya müdahale edilmedi. **Kurmayın.**
- Sıradaki: paylaşıma açık çalışma arkadaşı günleri ve İK yaşam haberleri için ayrı izin/yayın modeli; API ve İK ekranları; gerçek portal güvenlik callback bağlantısı ve V10 üretim adaptörü. Önceki tüm açık kapsam korunur.

# CORE05 — Çalışma arkadaşları, yaşam haberleri, takdir ve bildirimler
- CORE04 üzerine kümülatif ek. `003_staff_social.sql` ile yaşam haberi, tekil tepki, kişisel takdir ve okundu kayıtları; önceki migration dosyaları değişmez. `migrate.py` yeni tablo izinlerini tanımlar. Önceki tüm açık kapsam devam eder.
- `social.py`: personelin kendi haberini İK'ya iletmesi, İK'nın personele onay taslağı göndermesi, onay sonrası ayrı yayın kararı, birim/tüm personel hedefi, tarih aralığı ve geri çekme. Yalnız aktif staff hesaplarına gösterim, inceleme hesabına boş sosyal veri. Yayın öncesi personelin metni ve hedef kitleyi onaylaması şarttır. Yayın süresi en fazla 31 takvim günü, başlangıç en fazla 90 gün ileri. Onay sonrası metin değiştirilmez; yeni taslak oluşturulur. Sonuçlanan kayıtlar ve geçmiş tepki kayıtları için saklama/imha politikası henüz uygulanmadı.
- Çalışma arkadaşlarının yaklaşan 30 günlük doğum günü/hizmet yıl dönümü yalnız `shareBirthday` veya `shareService` açıkça true ise görünür; başlangıçta kapalı. Diğer aile özel günleri otomatik aktarılmaz: çocuk/eş ve aile bilgileri yalnız ayrı onaylı haberle paylaşılır. Personelin onayı üçüncü kişilerin gerekli hukuki veri işleme koşullarının yerine geçmez; İK, hassas içerik ve üçüncü kişi izinlerini ayrıca doğrulamalıdır. Sağlık tanısı/rapor gibi veri girişi tasarlanmamıştır; serbest metin için editoryal kontrol, saklama/imha ve özel nitelikli veri prosedürü canlı kabul öncesi gereklidir.
- İlgili haber için tekil hazır tebrik/geçmiş olsun/başsağlığı tepkisi. Serbest mesajlaşma yok. Kurumsal takdir yalnız ilgili personelin ekranında. Bildirimler: onay bekleyen taslak, yayın/ret, tepki ve takdir; okundu bilgisi kalıcı tabloya yazılır. İK bildirim kuyruğu henüz eklenmedi. Bildirim ve haber listeleri sınırlı (100/200), sayfalama henüz yok.
- API: `/me/life-news` GET, `/me/life-news/{id}` PUT/PATCH, `/me/life-news/{id}/react` POST, `/me/social-read` POST; `/admin/life-news` GET, `/admin/life-news/{subject}/{id}` PUT, `/admin/life-news/{id}` PATCH, `/admin/recognition` GET, `/admin/recognition/{subject}/{id}` PUT, `/admin/recognition/{id}` PATCH. `/me` snapshot'a social eklenir. Mevcut CSRF, oturum, yönetici MFA ve parametreli sorgu kuralları korunur. Hedef kitle denetimi sunucu sorgusundadır, yalnız UI filtresi değildir. Gerçek portal security mount henüz bağlanmadı.
- İK yönetim ekranına iki sekme, Benim Sayfam mevcut kartlarına veri adaptörü, özel gün paylaşım tercihleri, haber onayı/geri çekme, tepki, bildirim okuma ve takdir pencereleri. Canlı adaptör, önceki onaylı referans HTML/CSS ve V10 kaynaklarını değiştirmez; `ui/live-home-main.js` adaptörü güncellenir. İK tasarımı nihai V10 standardına taşınacak. Üç saniyelik polling ile ortak kartlar ve açık salt okunur sosyal pencereler yenilenir. Taslak düzenleme yerine yeni taslak ve geri çekme desteklenir.
- Test: 44 unittest, 42 başarılı, 2 gerçek PostgreSQL testi skip; Node polling testi, önceki mock tarayıcı testleri ve 2 yeni sosyal tarayıcı senaryosu başarılı. Yeni PostgreSQL senaryosu birim izolasyonu, onay, geri çekme, paylaşım tercihi, tepki tekilliği, takdir görünürlüğü için hazırlanmış ancak koşul sağlanmadığı için çalıştırılmadı. Flask/Keycloak, SQL migration ve gerçek yazma işlemleri doğrulanmadı. Referans SHA ve önceki migration byte karşılaştırmaları başarılı. **Canlıya kurmayın.**
- Sonraki: resmî dernek haberleri, bağış bedelleri ve kaynak zamanlayıcı; manuel kayıt ve güncellik denetimi; günlük mesaj kütüphanesi; şehir/meteoroloji/takvim; gerçek portal ve V10 iş ekranı bağlantıları. Mevcut 29 uygulama/87 bölüm korunur.

# CORE06 — Kurumsal içerik kaynak motoru
- 004_content.sql: haber, bedel, günlük mesaj, fiyat geçmişi ve kaynak durum kayıtları. Manuel kayıtlar otomatik tarama tarafından ezilmez. Para tutarları Decimal ile doğrulanır.
- Resmî alan adı izin listesi, robots.txt kontrolü, açık kaynak kullanım izni, sınırlı yanıt boyutu ve zaman aşımı. Haber fotoğrafı yalnız resmî adres üzerinden gösterilir; canlı erişim ve kullanım hakkı doğrulanmadı. Sekiz tanımlı proje için kesin eşleşme aranır; belirsiz fiyat alınmaz.
- 100 mesaj kaynak dosyası, editoryal onay gerektiren dinî içerik varsayılan pasif; tarihli veya dönüşümlü yayın. Yönetim ekranı ve V8 kart adaptörü, kaynak güncellik uyarısı.
- systemd zamanlayıcı şablonları hazır, etkinleştirilmedi. Gerçek kaynak taraması, PostgreSQL migration/CRUD, Flask HTTP ve Keycloak kabulü bekliyor. Kaynak motoru ayrı runtime yetkisi ve operatör onayı gerektirir.
- Sıradaki: şehir/meteoroloji/lisanslı görseller, dinamik tatil ve takvim; güvenlik ve gerçek portal entegrasyonu. Canlıya kurmayın.

# CORE07 — Takvim altyapısı (ilk bölüm)
005_calendar.sql, CalendarService ve yönetici GET/PUT uç noktaları eklendi. Sabit resmî tatiller her yıl üretilir; 28 Ekim yarım gün gösterilir. Değişken bayramlar ve kurumsal etkinlikler kaynak bilgisi olan yönetici kayıtlarıyla desteklenir; otomatik resmî kaynak doğrulaması henüz yoktur. Tamlık uyarısı açık kalır. /me snapshot calendar alanını döndürür. Yönetim formu ve V8 takvim kartlarının bağlanması, meteoroloji ve şehir görselleri sonraki işlerdir. 58 unittest: 56 başarılı, 2 PostgreSQL skip. Python compileall başarılı. Canlıya kurmayın.

# CORE08 — Şehir ve görsel yönetimi, meteoroloji, takvim arayüzü
- CORE07 ZIP'ten çıkarılarak devam edildi. `006_city.sql`: 12 şehir, yaklaşık merkez koordinatları, 36 boş/pasif fotoğraf yuvası (her şehir için 3), ayrı varsayılan kurumsal görsel, şehir bazlı hava önbelleği. Fotoğraflar kullanıcı tarafından yüklenir; sahte şehir fotoğrafı veya sıcaklık kullanılmaz. Yeni şehir başına 3 alan otomatik açılır; şehir başına en çok 100 görsel, toplam 250 şehir. Fotoğraf yoksa yüklenmiş varsayılan görsel, o da yoksa nötr kurumsal fon.
- Yönetim: `/panel/people-v1/admin/city-ui`, mevcut yönetim ekranından bağlantı. Şehir ve süre düzenleme, aktif/pasif, fotoğraf yükleme/değiştirme/kaldırma, başlık/açıklama/kaynak ve kullanım hakkı, düğme veya sürükle-bırak sıralama. API oturum, mevcut yönetici MFA, CSRF, kayıt sürümü ve işlem denetimi kullanır. En fazla 8 MiB orijinal, 25 MP, tek kare JPEG/PNG/WebP; sunucuda yeniden kodlanan, metadata'sı aktarılmayan en fazla 1920×1080 WebP, 2 MB üst sınır. Yükleme için Nginx/WSGI body limiti ve performans testi nihai kurulumda kontrol edilmeli (JSON base64 nedeniyle yalnız yükleme rotasında yaklaşık 12 MB gerekir; diğer yazma rotaları 32 KiB). Fotoğraf verisi PostgreSQL bytea; yedekleme kapsamı ve disk kapasitesi kabulde kontrol edilecek. Yönetici ekranında fotoğraf önizlemesi kaydedilmiş dosya üzerinden; henüz kaydedilmemiş görselin önizlemesi yok. Drag/reorder ve gerçek DB CRUD uçtan uca test edilmedi.
- Meteoroloji: Open-Meteo resmî API dokümanı https://open-meteo.com/en/docs. Kullanım yetkisi `AIDEXA_WEATHER_AUTHORIZED=YES` olmadan worker çalışmaz; `AIDEXA_WEATHER_MODE=noncommercial` veya `customer`, ücretli kullanım için `AIDEXA_WEATHER_API_KEY`. Uygun hizmet şartları kurum tarafından doğrulanmalıdır. Dış servise yalnız şehir merkezleri gönderilir, kişisel koordinatlar veya kimlik gönderilmez. 15 dk timer şablonu, doğrulanmış WMO kodu, sıcaklık birimi, UTC veri zamanı ve koordinata bağlı önbellek. 20 dk sonra güncellik uyarısı, 60 dk sonrasında sıcaklık gizlenir. Ağ erişimi/servis kurulumu yok; gerçek sorgu doğrulanmadı. Worker için ayrı en az yetkili DB hesabı (city SELECT, city_weather SELECT/INSERT/UPDATE) ve servis hesabı nihai kurulumda oluşturulacak. Çok şehirli çalışma yükü ve zamanlayıcı doğrulaması bekliyor.
- Benim Sayfam canlı adaptörü: manuel şehir seçimi, görsel ve otomatik slayt/hava durumu tercihleri, ileri/geri ve nokta seçimi, 5–60 saniye geçiş, ortak veride değişiklik olduğunda 3 sn polling. Otomatik IP/GeoLite2 şehir tespiti ve gündüz/gece/hava koşuluna özel görsel seçimi henüz yoktur. Şehir kütüphanesi dışı şehir için yönetici yeni koordinat kaydı eklemelidir. Saat Europe/Istanbul. Onaylı V8/V10 referans dosyaları değiştirilmedi.
- Takvim: `/panel/people-v1/admin/calendar-ui` gerçek API sözleşmesine bağlı yönetim formu, resmî tatil ve etkinlik kartları ile ayrıntı listeleri. Değişken dinî bayramların otomatik resmî kaynak bağlantısı ve tamlık doğrulaması hâlâ açık; doğrulanmadı uyarısı gizlenmez.
- CORE08 tarayıcı kontrat testinde ortak veri değişimlerinin önceki polling anahtarında atlandığı tespit edildi; `live-sync.js` anahtarına social/content/calendar/city alanları eklendi. Tekrar test başarılı. 63 unittest keşfedildi: 61 geçti, 2 gerçek PostgreSQL testi skip. Yeni şehir tarayıcı kontrat testi (sentetik fetch) başarılı: 3 alan, yükleme payload, slayt seçimi, polling sonrası güncelleme, boş görsel ve hava fallback, takvim kartı. Bu gerçek HTTP/DB/Keycloak testi değildir. Önceki Node ve canlı ana sayfa kontrat testleri başarılı. Üretim portal mount ve Nginx henüz bağlı değil. **Canlıya kurmayın.**

# CORE09 — Kişisel gelişim, eğitim, sertifika ve yetkinlik yönetimi
- Başlangıç: CORE08 kümülatif ZIP. 007_development.sql ayrı migration; önceki 001–006 değiştirilmedi. Eğitim ve yetkinlik kayıtları kişiye bağlı, sürümlü ve aktif/pasif. Eğitim durumu planlandı/devam ediyor/tamamlandı/iptal; tamamlanma tarihi ve doğrulama kaynağı zorunlu, tamamlanmamış kayıtta kazanılmış süre veya sertifika bulunamaz. Sertifika referansı ve geçerlilik tarihi kayıt edilir, dosya yükleme, imza doğrulama ve dış sertifika doğrulama henüz yoktur. Aktif kayıtlardan tamamlanan eğitim, toplam dakika, planlanan/devam eden, süresi geçmemiş ve geçmiş sertifika referansı sayıları hesaplanır; bu sayılar bağımsız benzersiz sertifika belgesi sayısı değildir.
- Yetkinlik seviyesi/hedefi 1–5 ölçeği ile İK tarafından doğrulama kaynağı ve değerlendirme tarihi girilerek kaydedilir. Bu ölçek teknik başlangıç kararıdır; görev bazlı yetkinlik matrisi, seviye rubriği, hedef/öğrenme planı ve Eğitim Akademisi entegrasyonu sonraki kapsam. Aynı personelde aynı isimli aktif yetkinlik tekrarına izin verilmez. Arşivleme fiziksel silme değildir; yasal saklama ve imha politikası açık kalır.
- /admin/development-ui: mevcut portal-admin + MFA koruması, personel seçimi, eğitim/sertifika ve yetkinlik sekmeleri, ekleme/düzenleme, aktif/pasif, 50 satırlık sayfalama, görüntülenen sayfada metin araması. /me/development-ui: yalnız kendi aktif kayıtlarını salt okunur gösterir. API: GET /me/development/<kind>, GET /admin/development/<sub>/<kind>, PUT /admin/development/<sub>/<kind>/<ident>. kind yalnız learning/skill; yazma CSRF, parametreli SQL, personel satır kilidi ve kayıt sürümü kontrolüne bağlı. Yetki kontrolü sunucuda. Ayrı eğitim yöneticisi rolü henüz yok; mevcut yönetici + MFA şartı korunur. Genel yönetim ekranına bağlantı eklendi. UI ayrı sade kurumsal ekran; nihai V10 kütüphane entegrasyonu değil.
- /me development özeti ve üç saniyelik polling anahtarı ile Benim Sayfam kartı güncellenir. Onaylı referans dosyaları değiştirilmedi; yalnız canlı adaptör güncellendi. İnceleme hesaplarında gelişim özeti boş, detay API erişimi reddedilir. Kullanıcı eğitim kaydı ekleyemez; İK doğrulaması esas. Kayıt sayfalarının otomatik yenilenmesi ve sunucu genel araması sonraki kapsam.
- 72 unittest: 69 başarılı, 3 PostgreSQL kabul testi skip. Node polling testi, yeni Chromium sentetik fetch testi (yönetim kayıt payload, personel seçimi, sayfa filtresi, salt okunur görünüm, XSS metin, ana kart polling) başarılı. Gerçek HTTP, PostgreSQL migration/CRUD, Keycloak, yetki izolasyonu ve V10 üretim mount bekliyor. **Canlıya kurmayın.** Sıradaki CORE10 personel destek merkezi; tüm eski açık maddeler korunur.

## CORE10 — Personel Destek Merkezi
- `008_support.sql`: destek talepleri, birim yönlendirme alanı ve eklemeli işlem geçmişi. Önceki yedi migration değiştirilmedi.
- Personel kendi taleplerini oluşturur, listeler, ayrıntı ve mesajları okur; açık talebi iptal, çözülmüş talebi kapatma/yeniden açma ve açık süreçte mesaj verme işlemleri yapabilir. Yanıt bekleyen talebe personel mesajı işlemi yeniden `in_progress` durumuna geçirir.
- Merkezi yönetici mevcut MFA korumalı admin yetkisiyle kategori/birim/öncelik atar, işleme alır, yanıt bekler ve çözer. Birim bazlı yetki ataması henüz yok; yönlendirme birim bilgisi olarak kaydedilir. Personel başka bir kullanıcının talebine erişemez (sorgu kısıtı; gerçek DB testi bekliyor).
- `/panel/people-v1/me/support-ui`, `/panel/people-v1/admin/support-ui`: filtreli, sayfalı liste ve ayrıntı/işlem formları. Kişisel kart destek sayıları, canlı yenileme anahtarına dahil edildi. Talep çözüm tarihi saklanır; SLA, tatil takvimiyle süre hesaplama, e-posta/bildirim kuyruğu, dosya ekleri ve ayrı birim yetkileri sonraki aşamada.
- Doğrulama: `python -m unittest discover -s tests -p 'test_*.py' -v` (81 test: 77 geçti, 4 PostgreSQL testi atlandı); `node tests/test_live_sync.mjs`; `python tests/test_support_browser.py` (sentetik API). Gerçek HTTP, PostgreSQL, Keycloak ve canlı sunucu kabulü yapılmadı. Tarayıcı testinde destek verisinin yenileme anahtarında eksik olduğu bulundu ve düzeltildi; tekrar test geçti.
- Varsayılan kararlar: dört kategori (İK, Bilgi İşlem/Teknik Destek, İdari İşler, Diğer), üç öncelik (normal/yüksek/acil), altı durum, 50 kayıt/sayfa, mesajlar düz metin. Birimler gerçek kurum tanımından seçilir. Onaylı referans dosyaları korunur; bu yeni ekranlar V10 tam çalışma kabuğuna henüz bağlanmadı.

## CORE11 — Sizi Dinliyoruz ve personel memnuniyeti
- CORE10 kümülatif ZIP temel alındı. `009_feedback.sql` ayrı migration: geri bildirim, anket, katılım kaydı, soru/puan bazında toplu sayım. Önceki migration dosyaları korunur.
- Personel öneri, beklenti, şikâyet ve diğer geri bildirimleri kimliğiyle veya kimliksiz olarak gönderir. Kimliksiz kayda subject yazılmaz; gönderim için personel oturumu gereklidir, kimliksiz gönderim kişisel takipte görünmez ve gönderim yanıtı kayıt ID'si içermez. Metnin kendisi, altyapı/oturum günlükleri veya DB işlem geçmişi kimliği ortaya çıkarabilir; mutlak anonimlik iddiası yoktur. Üretimde log, saklama/imha, erişim ve kötüye kullanım kontrolleri ayrıca değerlendirilmelidir.
- Yönetici (mevcut portal-admin + MFA) geri bildirimleri durum/kategori ile filtreler, değerlendirme/iyileştirme notu ve sürümlü durum geçişi kaydeder. Notun son sürümü tutulur; ayrı geçmiş ekranı, sorumlu/termin ve iş planı entegrasyonu henüz yoktur. İsimli geri bildirim yalnız sahibinin kişisel listesinde görünür. Arama mevcut sayfayla sınırlı.
- Anket: 1–10 soru, 1–5 puan, 366 güne kadar tarih aralığı, taslak/yayın/kapatma. Yayınlandıktan sonra değişiklik yok. Yayın süresi dışında cevap alınmaz. Katılım tablosunda survey_id ve subject tutulur, cevaplar kişiyle ilişkilendirilmiş kayıtlar yerine soru/puan sayacına eklenir. Tek katılım, transaction ve anket satır kilidiyle korunur. Sadece kapatılmış ve en az 5 katılımcılı anketlerde toplu dağılım/ortalama yöneticiye gösterilir; birim kırılımı, açık uçlu cevaplar, gelişmiş grafikler ve otomatik kapatma henüz yoktur. Bu eşik başlangıç kararıdır, tek başına anonimlik garantisi değildir.
- `/panel/people-v1/me/feedback-ui` ve `/panel/people-v1/admin/feedback-ui`: geri bildirim ve anket sekmeleri, liste, arama, form, değerlendirme, sonuç dağılımı. /me snapshot + polling anahtarı ile V8 canlı adaptör kartı bağlı. Onaylı V8/V10 referansları değiştirilmedi; yeni ekranlar tam V10 çalışma kabuğuna henüz bağlanmadı.
- Test: 91 unittest (86 geçti, 5 gerçek PostgreSQL testi skip), Node polling ve Chromium sentetik fetch kontratı geçti. İlk tarayıcı testinde metin seçicisi aynı adlı filtre seçeneğine de eşleşti; seçici tabloya sınırlandı ve yeniden test başarılı. Gerçek PostgreSQL, HTTP, Keycloak, birimler arası yetki ve anonimlik altyapı değerlendirmesi yapılmadı. Canlıya kurmayın. Sıradaki CORE12 şehir/meteoroloji açıkları; önceki açık maddeler aynen devam eder.

## CORE12 – Şehir seçimi, görsel koşulları ve meteoroloji hata durumu

- Onaylı V8/V10 referansları korunur. 010_city_conditions.sql yalnız ekleme yapar; mevcut fotoğraflar `any/any` olarak devam eder. Yönetim ekranında her fotoğraf için günün bölümü ve hava koşulu seçilebilir; yeniden sıralamada etiketler de taşınır.
- Güncel hava verisiyle uyumlu ve koşulsuz fotoğraflar sıra numarası sırasıyla gösterilir. Veri 20 dakikadan eskiyse, geçersizse veya son sağlayıcı çağrısı başarısızsa yalnız koşulsuz görseller kullanılır; yoksa kurumsal varsayılan veya boş arka plan gösterilir. Meteoroloji kapalıysa koşulsuz görseller kullanılır. Son doğrulanmış sıcaklık en fazla mevcut 60 dakika önbellek ve 2 saat gözlem sınırları içinde, eski veri etiketiyle gösterilir.
- Varsayılan şehir seçim modu manueldir. Otomatik mod isteğe bağlıdır. `AIDEXA_CITY_IP_MAP` ortam değişkeni sunucu yöneticisinin sağladığı, güncel ve lisanslı, en fazla 2 MB/20.000 kayıtlı JSON CIDR eşleştirme dosyasına işaret edebilir. Şema: `[ {"network":"CIDR", "city":"sehir-kodu"} ]` (yer tutucular; gerçek adres eşleştirmesi içermez). En uzun önek kazanır. Özel/yerel, ayrılmış ve multicast IP'ler reddedilir. IP hiçbir dış servise gönderilmez ve bu özellik IP kaydetmez. Nginx/WSGI erişim günlükleri bu özellikten bağımsızdır; veri minimizasyonu ve saklama politikaları ayrıca doğrulanmalıdır. Dosya yoksa/geçersizse veya eşleşme yoksa manuel şehir kullanılır. Yalnız `request.remote_addr` okunur, istemcinin X-Forwarded-For başlığı doğrudan işlenmez. Reverse proxy arkasında doğru istemci adresi için güvenilir proxy konfigürasyonu ve sahte başlık testleri gereklidir; o zamana kadar manuel mod güvenli varsayılandır. Gerçek IP veri dosyası pakete dahil değildir.
- Meteoroloji worker her şehir için son deneme sonucunu saklar; API anahtarı ve URL hata günlüklerine yazılmaz. Sağlayıcı etkinleştirme ve lisans koşulları önceki sürümdeki gibi korunur. Canlı meteoroloji, gerçek proxy, PostgreSQL migrasyonu ve Keycloak testleri yapılmadı. Birim ve simüle edilmiş tarayıcı testleri geçmiştir; üretim kurulum paketi değildir.
- 96 birim testi keşfedildi: 91 başarılı, 5 atlandı (DB). Şehir yönetim ekranı, etiket payload, slayt ve hata mesajı tarayıcı testleri geçti. Kaynak paketi önceki CORE11 ZIP üzerine oluşturuldu; eski migrasyonlar ve onaylı referanslar değişmedi.

## CORE13 — Yıllık bayram paketi ve takvim kapsam kontrolü
- CORE12 ZIP temel alındı. 011_calendar_review.sql, yönetici MFA/CSRF korumalı yıllık paket GET/PUT API ve takvim yönetim formu eklendi. Diyanet alan adı ve tarih biçimi/mesafesi doğrulanır; kaynak içeriğinin doğruluğu operatör karşılaştırmasına dayanır, otomatik web doğrulaması değildir. İlk günlerden 3/4 günlük bayram ve 13.00 arifeleri üretilir. Aynı yılın eski manuel dinî kayıtları silinmeden görünümde yıllık paketle değiştirilir; yıl sınırını aşan kayıtlar korunur ve uyarı üretilir. Yıl sınırını aşan yıllık paketler ve aynı yılda iki kez gerçekleşen bayramlar desteklenmez. Mevcut ve sonraki yıl için ayrı kapsam kontrolü yapılır. Gerçek tarih verisi eklenmedi. Sürüm kontrolü ve denetim kaydı mevcut; DB testi bekliyor. Kaynak otomatik çekme, özel gün kütüphanesi, hatırlatma ve paket geri çekme henüz açık. Onaylı referanslar korunur. Canlıya kurmayın.
- 101 unittest: 96 başarılı, 5 DB skip. Node polling ve JS sözdizimi başarılı. Yeni yönetim formunun tarayıcı/HTTP testi yapılmadı. Sonraki adım takvim açıkları ve personel/organizasyon bütünlüğü.

## CORE14 — Takvim paketi geri çekme
- CORE13 üzerine migration 012, MFA korumalı POST geri çekme rotası, zorunlu gerekçe, sürüm ve işlem kilidi, denetim kaydı ve yönetim ekranı düğmesi eklendi. Geri çekilen paket görünüm kapsamından çıkar; önceki manuel kayıtlar yeniden görünür ve kapsam uyarısı oluşur. Yeniden onay aynı kaydı yeni sürümle etkinleştirir. Gerekçe son geri çekme için saklanır; yeniden onayda temizlenir, genel denetim olayı kalır. Tam gerekçe geçmişi henüz yoktur.
- 105 unittest: 100 geçti, 5 DB skip. Yeni dört test mock transaction kullanır. Node polling ve JS sözdizimi başarılı. Yeni geri çekme UI tarayıcı testi, gerçek PostgreSQL ve Keycloak kabulü yapılmadı. Otomatik Diyanet kaynağı, özel günler, hatırlatmalar ve organizasyon modülü açık. Canlıya kurmayın.

## CORE15 — Takvim işlem geçmişi
- CORE14 üzerine 013 migration, yalnız eklemeli geçmiş tablosu, yönetici korumalı GET geçmiş API ve ekran düğmesi eklendi. Onay/geri çekme işlemi ile aynı transaction içinde tarih, aktör, sürüm, gerekçe ve kaynak/tarih anlık görüntüsü saklanır. Runtime rolüne yalnız SELECT/INSERT verilir. Önceki gerekçeler geriye dönük üretilmez. Ekran son 500 işlemi gösterir; kaynak ve bayram tarihleri API'de mevcut, ekranda henüz gösterilmiyor.
- 108 test: 103 başarılı, 5 DB skip. JS sözdizimi ve Node polling başarılı. Yeni ekranın tarayıcı ve gerçek DB/Keycloak kabulü bekliyor. Diyanet otomatik kaynak, özel günler, hatırlatmalar ve yıl sınırı açık. Canlıya kurmayın.

## CORE16 — Bilgilendirme amaçlı özel günler
- TAK-25 başlangıç kütüphanesi: sekiz sabit tarihli özel gün, mevcut ve sonraki yıl için otomatik üretim. Etkinlik akışına eklenir; resmî tatil ve izin hesaplamasına eklenmez. V8 canlı adaptörü özel gün etiketi gösterir. Kaynak bağlantıları başlangıç referanslarıdır; ağ üzerinden doğrulanmadı. Kütüphane yönetici tarafından düzenlenebilir değildir; dinamik özel günler ve kapsam genişletme açık.
- 111 unittest: 106 başarılı, 5 DB skip. Node polling ve canlı adaptör sözdizimi başarılı. Gerçek tarayıcı takvim kabulü, PostgreSQL, Keycloak ve Diyanet kaynağı bekliyor. Hatırlatmalar ve yıl sınırı açık. Canlıya kurmayın.

## CORE17 — TAK-26 uygulama içi takvim hatırlatmaları
- CORE16 ZIP temel alındı. Takvim snapshot üzerinden yalnız bağlı personel için 0–30 gün aralığında, varsayılan 3 gün, kapatılabilir hatırlatmalar; tatil/etkinlik tercihleri korunur. Aynı tür, başlık ve tarih aralığındaki kayıtlar tekilleştirilir. V8 bildirim paneli ve kişisel ayarlara bağlandı. Aile verisi kullanılmaz. Mevcut JSON tercih deposu kullanılır; migration yok.
- Bunlar güncel uygulama içi hatırlatmalardır; kalıcı teslimat kuyruğu, okundu durumu, geçmiş, e-posta/push ve kişiye atanmış etkinlikler yoktur. Rozet hatırlatma sayısını da içerir. Gerçek HTTP/DB/Keycloak ve yeni bildirim ekranının tarayıcı kabulü bekliyor.
- 116 test: 111 başarılı, 5 atlandı; Node polling ve JS sözdizimi başarılı. Canlıya kurmayın.

## CORE18 — Kalıcı takvim bildirimleri
- 014 migration ve kişisel bildirim deposu, oturum sahibine bağlı tekil SHA-256 anahtar, idempotent okundu işlemi, son 200 kayıt ve V8 bildirim paneli eklendi. Mevcut hatırlatma tercihleri yeni kayıt üretimini kontrol eder; eski geçmiş korunur. Kayıtlar oturum sahibinin snapshot isteğinde oluşturulur, arka plan teslimatı yoktur. İptal edilen etkinliğin geçmiş kaydı korunur; iptal etiketi, saklama/imha politikası, kişiye özel atama, sayfalama ve tüm geçmiş için okunmamış sayaç henüz yoktur. Rozet son 200 kayıtla sınırlıdır.
- 120 unittest: 115 başarılı, 5 DB skip. Yeni depo testleri mock kullanır. Gerçek migration, PostgreSQL, Keycloak ve yeni bildirim ekranı tarayıcı kabulü bekliyor. Canlıya kurmayın.

## CORE19 — Bildirim geçmişi API ve toplu okundu
- CORE18 üzerine oturum sahibine bağlı filtreli geçmiş API (all/read/unread, offset 0–100000, limit 1–100), tüm takvim kayıtlarını kapsayan okunmamış sayaç ve CSRF korumalı toplu okundu işlemi eklendi. V8 rozet ve toplu okundu düğmesi bağlandı. Geçmiş filtre/sayfalama henüz UI'ya bağlanmadı; offset sayfalama eşzamanlı eklemelerde kayabilir. Sosyal bildirimler toplu işlem kapsamı dışında. Yeni migration yok.
- 124 unittest: 119 başarılı, 5 DB skip. Yeni dört test mock kullanır. Gerçek HTTP, PostgreSQL, Keycloak ve yeni UI kabulü bekliyor. Arka plan motoru, kişisel atama, iptal ve imha politikası açık. Canlıya kurmayın.

## CORE20 — Takvim bildirimleri filtreleme ve sayfalama arayüzü
- CORE19 ZIP temel alındı. Mevcut API ile tümü/okundu/okunmadı filtresi, 20 kayıtlık sayfalar, önceki/sonraki düğmeleri, yenileme ve hata durumu bağlandı. Sosyal bildirimler ayrı gösterilir. Eski isteklerin yanıtları ve kapanmış panel yanıtları işlenmez. Yetki hatasında kişisel ekran temizlenir. Offset sayfalama eşzamanlı eklemelerde kayabilir. Okundu işleminden sonra ilk sayfaya dönülür. Onaylı referanslar değişmedi.
- 124 unittest: 119 başarılı, 5 DB skip. Chromium sentetik fetch filtre/sayfalama testi, Node polling ve JS sözdizimi başarılı. Gerçek HTTP/DB/Keycloak, okundu işleminin yeni panelde tarayıcı kabulü, arka plan motoru, kişisel atama, iptal ve imha politikası açık. Canlıya kurmayın.

## CORE21 — BLD-13
- Added opt-in calendar worker, keyset batching of active staff, transactional preference reads and existing idempotent notification insert. Existing authenticated snapshot path retained. No personal event assignment or external delivery yet.
- systemd service/timer are templates, disabled until operator provisions dedicated account, restricted DB credentials and environment file (AIDEXA_CALENDAR_WORKER_ENABLED=YES, AIDEXA_PEOPLE_DSN). 15-minute interval; 240-second timeout inherited from weather template; large deployments require load testing. No production installation.
- 127 unittest: 122 passed, 5 skipped; worker tests mock DB. Node polling passed. Real DB, Keycloak, worker service and concurrent calendar changes not verified. Calendar snapshot is taken once per run; cancellation reconciliation remains open. Do not deploy yet.

## CORE22 — BLD-12 audience targeting
- Additive migration 015, optional exclusive staff subject or direct unit UUID, public default for legacy entries, religious holidays always public. Admin calendar form accepts target identifiers; existing MFA/CSRF route retained. Personal snapshot and background worker query by authenticated/active staff subject. Target identifiers omitted from personal calendar response. No recursive unit membership or multi-target selection; representation must be a unit. Existing delivered history is not revoked when target changes; do not use confidential event content until cancellation/revocation policy is verified. Worker now queries calendar per person; load test required. Real PostgreSQL, HTTP/Keycloak and browser acceptance pending. Do not deploy.
- 132 tests discovered, 127 passed, 5 skipped (DB). New tests validate input and mock query construction, not actual SQL execution.

## CORE23 — BLD-17 cancellation reconciliation
- Calendar edits (including target changes and deactivation) delete old matching inbox keys in the same transaction. Annual holiday review replaces matching manual notifications; withdrawal deletes generated bundle keys. Authenticated inbox materialization and worker acquire a shared calendar advisory lock before fresh calendar reads, coordinating with existing exclusive writer lock.
- Policy decision: delete obsolete inbox content rather than retain potentially confidential titles; read history for those keys is lost. Legacy keys are content-based, so identical events may temporarily lose shared notifications and be regenerated. No cancellation message, stable event identity, organization-transfer reconciliation, or browser cache invalidation yet. Existing historical stale records from before CORE23 are not retroactively cleaned. No migration. Real PostgreSQL concurrency, runtime grants and Keycloak not tested; do not deploy.
- 135 unittest discovered, 130 passed, 5 skipped; three new mock tests. Node polling passed.

## CORE24 — BLD-16 retention
- Migration 016 adds aggregate-only retention audit and index. Explicit opt-in and two mandatory operator-approved retention periods (31–3650 days). Daily timer template, one batch of at most 500 per run by default. Current/future reminders excluded. Read age measured from read_at; unread age from creation. Deletion and audit share one transaction. Runtime DELETE grant also fixes missing grant for CORE23 revocation. Audit records themselves have no automated retention yet. No UI, dry-run, legal-hold or stable event identity; do not enable until institutional approval and real DB acceptance. No production installation.
- 139 unittest discovered, 134 passed, 5 skipped; four new mock tests. SQL execution and concurrency not verified against PostgreSQL.

## CORE25 – BLD-23
Manual calendar entries now use their existing UUID as the notification identity (SHA-256 namespaced key). Reminder deduplication uses this key. Revocation removes the UUID key and the old content-derived key for compatibility. Generated holidays retain their previous keys. Legacy ambiguous records are not backfilled; duplicates may remain until the relevant entry is edited or retention applies. Existing read state is not migrated. No schema change. 142 tests: 137 passed, 5 skipped; real PostgreSQL/Keycloak and concurrency acceptance pending.

## CORE26
Multi-target calendar API, migration 017, recursive active-unit ancestry, searchable multi-select admin UI. Legacy single-target fields retained; combined legacy/multi selection rejected. Limits: 200 targets per type, existing directory API 5000 rows, first 100 search matches. Counter counts explicit selections, not resolved unique recipients. PostgreSQL migration/query and browser integration not verified; stale notifications after organizational changes remain open. No production deployment.

## CORE27 — Unique audience preview
- Added admin-only, CSRF-protected audience count endpoint and explicit preview button. Counts active staff once using the existing calendar audience predicate, including recursive ancestry. Count is a point-in-time estimate, not a delivery guarantee. Full event form validation applies. No migration or reference design changes. Real PostgreSQL execution, browser/Keycloak acceptance, stale notification reconciliation and legacy identity migration remain pending. Do not deploy.
- 149 unittest discovered, 144 passed, 5 skipped; two new mock tests. Calendar JS syntax passed.

## CORE28
Inbox reconciliation on read/count/page/mark/sync and worker: current organization membership checked for stored calendar entries including historical entries. Unique legacy keys migrate to stable IDs; existing read timestamps and earliest creation preserved on merge. Ambiguous legacy keys with denied audience removed, all-permitted ambiguous keys left unchanged. No schema change. SQL and concurrency not verified on PostgreSQL; reconciliation scans all calendar entries and needs performance testing. Generated holidays sharing legacy content may be affected; browser cached content is not revoked. Existing historical rows without a matching calendar entry cannot be attributed. No live deployment.

## CORE29 — Inbox refresh and query overhead
- Include inbox rows and unread count in live polling signature; open inbox refreshes its current page when calendar, organization or inbox snapshot changes. Existing request serial guard discards obsolete responses. Snapshot history and unread count now share one transaction and reconciliation pass. Additive migration 018 indexes unread subjects and event keys. No approved reference changes.
- 153 unittest discovered, 148 passed, 5 DB skipped. Node polling and simulated Chromium inbox filter/refresh via explicit snapshot draw passed. No PostgreSQL execution or load measurement, no Keycloak acceptance. Polling is not instantaneous; historical pages outside the snapshot may still require manual refresh if no observed revision changes. Reconciliation still scans all calendar entries. Do not deploy.

### CORE30 — isolated PostgreSQL acceptance harness
Build on a Docker-capable test host: `docker build -f acceptance/Dockerfile -t aidexa-acceptance-python:local .` then `bash acceptance/run-postgres.sh`. Uses a fresh PostgreSQL 16 container, no published ports, isolated network, separate runtime role, read-only source mount, and automatic database cleanup. Runs migrations twice and all unittest cases, including new targeted calendar inbox acceptance. Never supply production credentials. Docker and psycopg are absent in the current environment; actual database acceptance remains unverified. The test image build requires package registry access. Browser/Keycloak and performance acceptance are not covered by this harness.

## CORE31 — Retention preview
- Added non-destructive `python -m aidexa_people.notification_retention --preview` using the same bounded eligibility predicate as deletion. Explicit policy configuration remains mandatory. Preview reports only a count up to the batch limit, not a total or a deletion guarantee. No migration or UI change. Institutional policy, legal hold, audit retention and server acceptance remain open. Do not enable production deletion yet.

### CORE32
MFA korumalı yönetim ekranında sunucu saklama politikası görüntüleme ve CSRF korumalı, salt okunur imha önizlemesi eklendi. Politika değişikliği ve imha yetkisi web arayüzüne verilmedi. Sunucu ortam değişkenleri web ve worker arasında eşleşmelidir. Hukuki saklama istisnaları ve denetim saklama politikası açık. Gerçek sunucu kabulü ertelendi.

## CORE33
Migration 019 adds owner-managed notification retention holds; scheduled retention preview and deletion exclude held keys. Owner-only audit retention CLI previews by default, requires explicit environment approval and --apply for deletion. No policy enabled. Hold references must be opaque case references, not personal details. Holds do not preserve evidence across other deletion paths; comprehensive archive remains open. No runtime audit DELETE grant. Server acceptance deferred (acceptance/pending-core33.md).

## CORE34
Migration 020 adds owner-only independent evidence snapshots at hold creation/update, without foreign keys to person or inbox. Existing available held notifications are backfilled. Missing original notifications cannot be reconstructed. No runtime grants added; owner access and archive disposal require institutional policy and server acceptance. Existing hold deletion does not delete evidence. No live DB tests run.

## CORE35
Migration 021 adds restricted evidence access function and access audit table. Separate reader CLI commits audit before emitting evidence. No web/runtime grants or automatic deletion. Direct SQL rollback and owner bypass require external audit or trusted access boundary; comprehensive auditing remains open. Server execution deferred.

## CORE36
Migration 022 emits minimal server LOG access markers outside transaction rollback. Example pgAudit configuration covers direct SQL access; remote immutable log collection and actual server acceptance remain pending. No automatic configuration or deletion enabled.

## CORE37
Ramazan başlangıç yılına bağlı paketlerde Kurban ve arife yıl geçişi, komşu yıl sorgusu ve görünüm üst sınırı eklendi. Migration 023. Tam miladi yıl kapsaması ve kaynak otomasyonu açık; sunucu testleri ertelendi.

## CORE38
Diyanet HTTPS HTML tablo aday veri adaptörü eklendi (`python -m aidexa_people.calendar_source URL YEAR`). Yönlendirmeler reddedilir, boyut/zaman sınırı vardır, eksik veya belirsiz tarihler reddedilir. Çıktı onaysız JSON; veritabanına yazmaz. Gerçek kaynak HTML biçimi doğrulanmadı. Çoklu aday çıkarımı mevcut, çoklu paket kaydı ve yönetim arayüzü açık. Otomatik zamanlayıcı ve sunucu kabulü bekliyor.

### CORE39
Migration 024 and calendar_source_store persist unreviewed source candidates, including multiple pairs, with idempotent refresh. Existing publication and review routes unchanged. Run `python -m aidexa_people.calendar_source_store URL YEAR` with AIDEXA_PEOPLE_DSN. No automatic publication. Scheduling and review UI remain open.

## CORE40
Opt-in daily calendar candidate worker and systemd units. Configure `/etc/aidexa/calendar-source.env` with `AIDEXA_CALENDAR_SOURCE_ENABLED=YES`, `AIDEXA_PEOPLE_DSN` and `AIDEXA_CALENDAR_SOURCE_ENTRIES` as a JSON array of verified official URL/year objects (1–8 entries, current year minus one through plus two). Disabled by default; no units installed or enabled. Individual source failures do not stop other entries and return a nonzero exit status. Source URLs must be verified and maintained annually. No publication or approval UI changes. Server acceptance deferred.

## CORE41
Candidate listing and one-time accept/reject with mandatory reason, admin MFA/CSRF and transactional audit. No publication. Migration 025. PostgreSQL/browser acceptance deferred.

## CORE42
Explicit candidate publication/withdrawal, migration 026, admin buttons and snapshot integration. Legacy bundles take precedence; conflict visibility and full-year coverage remain open. No live database tests.

## CORE43
Legacy precedence retained; suppressed non-identical candidate pairs now invalidate verification and appear in admin conflict/history view. Annual completeness evidence remains open.

## CORE44
Migration 027 adds owner-only annual coverage attestation, bound to selected bundle dates and source. Run calendar_attest.py YEAR --evidence REFERENCE --confirmed only after independent official comparison of all occurrences and boundary dates. Runtime can read but not attest. Publication history SELECT grant corrected. No automatic claim of official completeness.

## CORE45
Migration 028 preserves coverage attestation history with baseline and transactional trigger. Admin candidate panel displays current coverage and latest 200 history records. Runtime has read-only access; owner-only attestation remains. Earlier overwritten attestations cannot be reconstructed. DB and browser acceptance deferred.

## CORE46
Civil-year v2 coverage fingerprint includes every bundle intersecting the year, including adjacent-year eves and carryover days. Snapshot requires attestations for displayed civil years, not all fetched package years. Owner can explicitly attest an empty year after independent official comparison. All v1 attestations become stale and must be renewed. No official source or DB acceptance performed.

## CORE47
Manual religious dates in covered years are quarantined if not exact duplicates. Admin candidate status reports manual conflicts; records remain editable. No live acceptance.

## CORE48
Reconcile future religious inbox entries against authoritative snapshot under shared calendar lock; preserve generated keys from legacy ID migration. Cleanup is subject-scoped and limited to current and next civil year. DB and browser acceptance deferred.

## CORE49
Cosmetic calendar edits update stable-ID notification titles without resetting read state. Schedule/audience changes retain existing revocation behavior. Legacy content keys are removed. Mock SQL tests only; live acceptance deferred.
