> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** Teknik Kararlar — CURRENT
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/teknik-kararlar-current-058012e677c4>
> **Linear kimliği:** `be24c0eb-5c5e-4b58-a1f6-2a7ad1943061`
> **Sürüm (Linear updatedAt):** `2026-12-13T19:44:11.660Z`
> **İçerik SHA-256:** `33af1a248f460fc0aeebf8471f47e5267e71c4a333b604575efe25a786d57443` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
> [!NOTE]
> Bu belge Belge Koçan Yönetimi modülünün ve sonraki YOP modüllerinin teknik ve geliştirme kararlarını içerir. Modülün iş kararları [Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/belge-kocan-yonetimi-tasarim-dokumani-6d2ee063eab3>) belgesindedir. Teknik kararlar sayfanın sonundaki "Karar günlüğü" bölümündedir; numaraları T-01'den başlar.

## 1. Kapsam

Belge Koçan Yönetimi ve sonraki YOP modülleri. Kararlar bu modüllerin teknolojisini, arayüz standartlarını, renk ve yazı tipini, depo ve sunum adresini, onay durumlarını ve yaşam döngüsünü kapsar.

## 2. Bağlı belgeler ve durumları

| Belge | Bağlantı | Durum |
| -- | -- | -- |
| Proje Kapsam Dokümanı (SRS) | [Claude Docs](<https://claude.ai/artifact/9GvQ7EiVHTGWRzLLaDsg9z>) | Onaylandı — proje sahibi, 02.12.2026 |
| Teknik Mimari ve Tasarım Anayasası | [Claude Docs](<https://claude.ai/artifact/RhqmMg3U8mrzkX8ySNgmxq>) | ONAYLANDI (02.12.2026) |
| Frontend Standartları Şartnamesi | [Claude Docs](<https://claude.ai/artifact/RqDthRd36wZuC6h1QyC4hy>) | ONAYLANDI (02.12.2026) |
| ER taslağı (Sistem mimarisi ve veritabanı) | [Claude Docs](<https://claude.ai/artifact/PKeshbvUwX39JZLdf8V5Cu>) | Onaylandı — proje sahibi, 05.12.2026; E109–E111 onaylandı 07.12.2026 (53 tablo) |
| YOP Modül İskelet Standardı (tüm modüller; T-19) | [Claude Docs](<https://claude.ai/artifact/LYN2Quo98DHPk5wEiyMjjA>) | Taslak; proje sahibi onayı bekliyor (05.12.2026) |
| Modül Tanıtım Kitapçığı ve Modül Video Tanım Senaryosu — Hazırlama Kuralları (tüm modüller; T-23) | [Claude Docs](<https://claude.ai/artifact/1UkaBixcyQTaTSDzAaoUSz>) | Onaylandı — proje sahibi, 05.12.2026 |

**Diğer belgeler:** [Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/belge-kocan-yonetimi-tasarim-dokumani-6d2ee063eab3>) · [Karar ve Entegrasyon Kontrol Listesi — CURRENT](<https://linear.app/taylankasimbasoglu/document/karar-ve-entegrasyon-kontrol-listesi-current-b9c6dc373373>) · [Sohbet · Belge Koçan Yönetimi — İş Listesi](<https://linear.app/taylankasimbasoglu/document/sohbet-belge-kocan-yonetimi-is-listesi-cc60f4a0c425>)

## Karar günlüğü

### T-01 · Teknoloji ve sunum/devir

**02.12.2026 · Teknoloji ve sunum/devir** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Proje kendi teknolojimizle çalışan iskelet sistem olarak geliştirilir. Sunumda sistem web sayfamız üzerinden çalışır hâlde gösterilir; gerekirse kodlar konteynerlerde (Docker Compose) gösterilir. Onaylanınca YOP'a taşımayı BT üstlenir. YOP'un hangi teknolojiyle çalıştığı belirleyici değildir (proje sahibi: "YOP'un hangi teknolojiyle çalıştığı önemsiz"). Devirde teslim: konteynerler + kaynak kod, OpenAPI API sözleşmesi, Kapsam Dokümanı ve Anayasa.
**Gerekçe:** YOP'un hangi teknolojiyle çalıştığı önemsizdir; YOP'a taşımayı onaydan sonra BT üstlenir.
**Reddedilen:** —
**Şema:**

```
Kendi teknolojimizle iskelet sistem
 → Sunum: web sayfamız üzerinden çalışır · gerekirse konteynerlerde (Docker Compose)
 → Onay → YOP'a taşımayı BT üstlenir (YOP'un teknolojisi belirleyici değil)
Devirde teslim: konteynerler + kaynak kod · OpenAPI API sözleşmesi · Kapsam Dokümanı · Anayasa
```

### T-02 · Veritabanı ve backend

**02.12.2026 · Veritabanı ve backend** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** PostgreSQL + Django + Django REST Framework; Next.js yalnız arayüz; API sözleşmesi OpenAPI, TypeScript tipleri şemadan üretilir; arka plan işleri Celery + Redis; Excel openpyxl, PDF WeasyPrint (API'de).
**Gerekçe:** —
**Reddedilen:**

* PostgreSQL + NestJS.
* Yalnız Next.js sunucu tarafı.

**Şema:**

```
Veritabanı: PostgreSQL
Backend   : Django + Django REST Framework
Arayüz    : Next.js (yalnız arayüz)
API       : OpenAPI sözleşmesi → TypeScript tipleri şemadan üretilir
Arka plan : Celery + Redis
Çıktılar  : Excel openpyxl · PDF WeasyPrint (API'de)
```

### T-03 · Frontend

**02.12.2026 · Frontend** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** React + Next.js + TypeScript; shadcn/ui (Tailwind) + Lucide; React Hook Form + Zod; TanStack Query.
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
React + Next.js + TypeScript
Arayüz: shadcn/ui (Tailwind) + Lucide
Form  : React Hook Form + Zod
Veri  : TanStack Query
```

### T-04 · Veri tablosu

**02.12.2026 · Veri tablosu** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** TanStack Table + shadcn/ui Data Table; uzun listeler TanStack Virtual; Excel çıktısı Django'da openpyxl. Tüm tablolarda her sütun başlığında tek arama/filtre simgesi vardır; basılınca sütun türüne göre panel açılır: metin sütunu → arama kutusu; seçenekli sütun (Tür, Durum, Belge vb.) → aramalı işaretlenebilir liste (Tümü + değerler; alt düğmeler Temizle · Kapat · Uygula, K-72); tarih sütunu → tarih aralığı (iki ayrı alan, T-05); sayı sütunu → en az / en çok. Başlık adına tıklayınca artan/azalan sıralama ve ok işareti görünür. Etkin filtrede sütun simgesi dolu görünür ve tablonun üstünde "N filtre etkin · Temizle" satırı çıkar. Tablonun üstünde tüm sütunlarda arayan genel arama kutusu vardır. Filtreler ekranda hatırlanmaz. Kapsam: tüm tablosal görünümler (listeler, raporlar, Görevlerim'deki "Onayımı / işlemimi bekleyenler" dahil). Talimat: "bu tür başlıkların yanlarında filtre ve arama işaretleri olmalı. istersek arayabileceğimiz istersek filtreleyebileceğimiz şekilde ve bu tüm tablosal görünümlerde olmalı". Kural Şartname'ye yazılır. Ölçüt: lisans istemeyecek ve projeyi görsel olarak güçlendirecek.
**Gerekçe:** Ölçüt: lisans istemeyecek ve projeyi görsel olarak güçlendirecek.
**Reddedilen:**

* AG Grid (Excel dışa aktarma, ana satır/ayrıntı, gruplama yalnız ücretli Enterprise'da; kendi teması farklı).

**Şema:**

```
Tablo        : TanStack Table + shadcn/ui Data Table
Uzun listeler: TanStack Virtual
Excel        : Django'da openpyxl
Sütun başlığı : tek arama/filtre simgesi (metin: arama · seçenekli: aramalı işaretli liste · tarih: aralık · sayı: en az/en çok) · başlığa tık: sıralama
             etkin filtre göstergesi + "N filtre etkin · Temizle" · üstte genel arama · filtreler hatırlanmaz · tüm tablosal görünümler
Ölçüt        : lisans istemeyecek · projeyi görsel olarak güçlendirecek
```

### T-05 · Arayüz kütüphaneleri

**02.12.2026 · Arayüz kütüphaneleri** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Grafik shadcn/ui Charts (Recharts); Tarih seçici shadcn/ui Date Picker (React DayPicker) + date-fns Türkçe, tek ortak tarih seçici kısayollu (alana ya da takvim simgesine basınca takvim açılır; Türkçe ay ve gün adları, hafta Pazartesi başlar; ay ileri/geri; güne basınca alan GG.AA.YYYY olarak dolar ve takvim kapanır; Esc kapatır; elle yazım GG.AA.YYYY maskesiyle yapılır: rakam yazıldıkça noktalar kendiliğinden gelir, 03122026 → 03.12.2026; alandan çıkınca geçerlilik denetlenir, geçersiz tarih (31.02.2026 gibi) alan altında uyarı ve kırmızı kenarlıkla gösterilir, yazılan tarih takvimde seçili görünür; kısayollar Bugün ve Dün). Tarih aralığı olan her yerde (rapor süzgeçleri, tablo tarih filtresi, dönem seçimleri) iki ayrı alan kullanılır: "Başlangıç tarihi" ve "Bitiş tarihi"; her birinin kendi takvim simgesi ve takvimi vardır, tek kutulu aralık seçici yoktur; bitiş başlangıçtan önce olamaz (bitiş takviminde başlangıçtan önceki günler pasif, elle yanlış girilirse alan altında uyarı); aralık kısayolları (Bu ay, Geçen ay, Son 7 gün, Son 30 gün) iki alanın yanındaki "Hızlı seç" açılır menüsünde durur ve iki alanı birlikte doldurur. Tarih alanları koyu temada ve İngilizce dilde de çalışır (Start date / End date), tüm ekranlarda, 12 rolde. Talimat: "burada tarih ile ilgili nerede bir işlem varsa iki ayrı bölüm olmalı. tek bir bölümden seçim yapılmamalı" ve "aynı zamanda elimizle de tarih değiştirmeliyiz"; Anlık bildirim Sonner; Bildirim zili ek kütüphane yok (Popover + TanStack Query aralıklı çekme); Ctrl+K cmdk (shadcn Command); Tema next-themes; Dil next-intl; Çoklu sekme Zustand; Klavye react-hotkeys-hook; PDF WeasyPrint; Uzun liste TanStack Virtual. Kod denetimi ESLint + Prettier; testler Vitest + Testing Library, Playwright. Listede olmayan kütüphane önce Anayasa'ya eklenir (proje sahibi onayı), sonra kullanılır.
**Gerekçe:** —
**Reddedilen:** Tek kutulu tarih aralığı seçici.
**Şema:**

```
Grafik        : shadcn/ui Charts (Recharts)
Tarih seçici  : shadcn/ui Date Picker (React DayPicker) + date-fns Türkçe · tek ortak, kısayollu (Bugün, Dün) · GG.AA.YYYY maskeli elle yazım · geçersiz tarih uyarısı
               aralık: iki ayrı alan "Başlangıç tarihi" / "Bitiş tarihi" (her biri kendi takvimiyle) · bitiş başlangıçtan önce olamaz · "Hızlı seç" menüsü (Bu ay, Geçen ay, Son 7 gün, Son 30 gün) iki alanı birlikte doldurur
Anlık bildirim: Sonner
Bildirim zili : ek kütüphane yok (Popover + TanStack Query aralıklı çekme)
Ctrl+K        : cmdk (shadcn Command)
Tema / Dil    : next-themes / next-intl
Çoklu sekme   : Zustand
Klavye        : react-hotkeys-hook
PDF           : WeasyPrint · Uzun liste: TanStack Virtual
Kod denetimi  : ESLint + Prettier
Test          : Vitest + Testing Library · Playwright
Listede olmayan kütüphane → önce Anayasa'ya eklenir (proje sahibi onayı) → sonra kullanılır
```

### T-06 · MainLayout ve klavye

**02.12.2026 · MainLayout ve klavye** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Tek sabit dış çerçeve; üst bar Ctrl+K global arama, aktif birim/dönem seçici, bildirimler, tema (Açık/Koyu), dil; uygulama içi çoklu sekme. Sekme şeridi çalışır: sekmeye basınca o ekrana geçilir, × kapatır; şeritte sabit örnek sekme yoktur, başta yalnız açık ekranın sekmesi bulunur. Menüde normal tık: ekran açıksa o sekmeye geçer, değilse yeni uygulama sekmesinde açılır. Menü maddesinde sağ tık: "Yeni sekmede aç" (uygulama içi; Ctrl+tık ve orta tuş da aynı) ve "Tarayıcıda yeni sekmede aç". Sekmeye sağ tık: Kapat, Diğerlerini kapat, Sağdakileri kapat, Yenile. Yarım formu olan sekme kapatılırken kaydedilmemiş veri uyarısı çıkar. Enter: tek satırlı alanda sonraki alana geçer, formu kaydetmez; çok satırlı alanda (açıklama, kapatma sebebi, ret notu) yeni satır açar, alandan Tab ile çıkılır. Tab sonraki alan; Ctrl+S kaydet; Esc aktif pencere/modalı kapatır. Sıfır veri kayıplı hata yönetimi.
**Gerekçe:** —
**Reddedilen:** Menüde bağlantıyı kopyalama; sürükleyerek sekme sıralama; sekmelerin oturum boyunca hatırlanması.
**Şema:**

```
MainLayout: tek sabit dış çerçeve · uygulama içi çoklu sekme
Üst bar   : Ctrl+K global arama · aktif birim/dönem seçici · bildirimler · tema (Açık/Koyu) · dil
Enter     : tek satırlı alan → sonraki alan (form kaydedilmez)
            çok satırlı alan (açıklama, kapatma sebebi, ret notu) → yeni satır · Tab ile çıkılır
Tab: sonraki alan · Ctrl+S: kaydet · Esc: aktif pencere/modalı kapat
Sekme şeridi: sekmeye basınca o ekrana geçilir · × kapatır · sabit örnek sekme yok
Menü tık: açıksa o sekmeye geç · değilse yeni uygulama sekmesi · sağ tık: "Yeni sekmede aç" (Ctrl+tık, orta tuş) + "Tarayıcıda yeni sekmede aç"
Sekme sağ tık: Kapat · Diğerlerini kapat · Sağdakileri kapat · Yenile · yarım form: kaydedilmemiş veri uyarısı
Hata yönetimi: sıfır veri kaybı
```

### T-07 · Renkler ve yazı tipi

**02.12.2026 · Renkler ve yazı tipi** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Açık tema: ana renk #5477A2 (YOP ile aynı; yalnız aktif menü ve birincil butonlar); sayfa arka planı #F5F7FA (YOP ile aynı); kart/tablo/üst bar/sol menü #FFFFFF; tablo başlığı #EEF1F6; kırmızı #DC2626 (zemin #FEE2E2) hata, silme, gecikmiş iş, açık çelişki, zayi, iptal, hatalı alan; yeşil: işaret (rozet noktası, halka, ikon, çerçeve) #16A34A, yazı #15803D, zemin #DCFCE7 — onay ve aktif; sarı #B45309 (zemin #FEF3C7) uyarı ve beklemede. Koyu tema: sayfa #111827, kart #1F2937, tablo başlığı #273244, yazı #F3F4F6, ana renk #7B9CC6, kırmızı #F87171/#450A0A, yeşil #4ADE80/#052E16, sarı #FBBF24/#451A03. Varsayılan tema Açık, kişinin seçimi hatırlanır. Yazı tipi Inter (tablolarda tabular-nums). Buton yüksekliği h-9 (36 px). Grafik veri paleti istisnası: yalnız grafiklerde kullanılan 6 renklik veri paleti: #2E86C1 · #D55E00 · #009E73 · #CC79A7 · #B8860B · #9A6FC8 (tuval uygulamasında seçilen değerler; 04.12.2026 onaylandı); açık ve koyu temada ≥3:1 kontrast, renk körü dostu; durum renkleri yalnız durum için kullanılır; #5477A2 grafiklerde kullanılmaz; #5477A2 arayüz kuralı aynen sürer (K-59). Çip / hap biçimli filtre ve durum düğmelerinde üzerine gelme tonları (K-70): seçili olmayan çip beyazdan #EEF1F6 zemine ve #9CA3AF kenarlığa geçer (koyu temada #1F2937 → #273244, kenarlık #4B5563); seçili çip üzerine gelince bir ton açılır (#374151 → #4B5563; koyu temada #D1D5DB → #E5E7EB); geçiş 150 ms; TD-3 üzerine gelme etkisine eklenir. Rapor tablosu istisnası (K-74): Belge koçan envanteri tablosunda sütun grupları açık zemin tonlarıyla ayrılır (teslim alınan mavi, kullanılan turuncu, kullanıma hazır yeşil). Tonlar açık ve koyu temada kontrast testlidir. Excel ve PDF dışa aktarımı aynı renkleri korur. Rapor tablosu istisnası (K-75): Koçan Takip Listesi'nde durum sütunları açık zemin tonlarıyla ayrılır (Açılmamış sarı, Aktif yeşil, Pasif turuncu); açık ve koyu temada kontrast testlidir, Excel ve PDF dışa aktarımı aynı renkleri korur. Arayüzün geri kalanında renk kuralı aynen sürer.
**Gerekçe:** Ana renk ve sayfa arka planı YOP ile aynıdır.
**Reddedilen:** —
**Şema:**

```
AÇIK TEMA
 ana renk #5477A2 (YOP ile aynı; yalnız aktif menü + birincil butonlar)
 sayfa #F5F7FA (YOP ile aynı) · kart/tablo/üst bar/sol menü #FFFFFF · tablo başlığı #EEF1F6
 kırmızı #DC2626 / zemin #FEE2E2 : hata · silme · gecikmiş iş · açık çelişki · zayi · iptal · hatalı alan
 yeşil işaret #16A34A · yazı #15803D · zemin #DCFCE7 : onay · aktif
 sarı #B45309 / zemin #FEF3C7 : uyarı · beklemede
KOYU TEMA
 sayfa #111827 · kart #1F2937 · tablo başlığı #273244 · yazı #F3F4F6 · ana renk #7B9CC6
 kırmızı #F87171/#450A0A · yeşil #4ADE80/#052E16 · sarı #FBBF24/#451A03
Varsayılan tema Açık (kişinin seçimi hatırlanır)
Yazı tipi Inter (tablolarda tabular-nums) · Buton yüksekliği h-9 (36 px)
Grafik veri paleti (istisna): yalnız grafiklerde 6 renk: #2E86C1 · #D55E00 · #009E73 · #CC79A7 · #B8860B · #9A6FC8 (tuval uygulamasında seçilen değerler; 04.12.2026 onaylandı) · açık ve koyu temada ≥3:1 kontrast · renk körü dostu · #5477A2 grafiklerde kullanılmaz · durum renkleri yalnız durum için · #5477A2 arayüz kuralı aynen sürer
Çip / hap üzerine gelme (K-70): seçili değil beyaz → #EEF1F6 + kenarlık #9CA3AF (koyu: #1F2937 → #273244, kenarlık #4B5563) · seçili #374151 → #4B5563 (koyu: #D1D5DB → #E5E7EB) · 150 ms
Rapor tablosu istisnası (K-74): Belge koçan envanteri sütun grupları açık zemin tonları (teslim alınan mavi · kullanılan turuncu · kullanıma hazır yeşil) · açık/koyu kontrast testli · Excel ve PDF aynı renkler · arayüzün geri kalanında renk kuralı aynen sürer
Rapor tablosu istisnası (K-75): Koçan Takip Listesi durum sütunları açık zemin tonları (Açılmamış sarı · Aktif yeşil · Pasif turuncu) · açık/koyu kontrast testli · Excel ve PDF aynı renkler · arayüzün geri kalanında renk kuralı aynen sürer
```

### T-08 · Depo ve sunum adresi

**02.12.2026 · Depo ve sunum adresi** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Yeni GitHub deposu "yop-moduller" (Belge Koçan Yönetimi ve sonraki YOP modülleri); sunum adresi [www.aidexacore.org.tr/belgekocan](<https://www.aidexacore.org.tr/belgekocan>).
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
GitHub deposu : yop-moduller (Belge Koçan Yönetimi + sonraki YOP modülleri)
Sunum adresi  : www.aidexacore.org.tr/belgekocan
```

### T-09 · Anayasa onayı

**02.12.2026 · Anayasa onayı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Teknik Mimari ve Tasarım Anayasası 02.12.2026'da onaylandı (öneri maddeleri ve Ö-01…Ö-09 dahil: denetim izi, güvenlik/HTTPS, kişisel veri, test, depo ve teslim (dal+PR, CI yeşil), ortamlar, yedekleme, ekran uyumu, erişilebilirlik).
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
Teknik Mimari ve Tasarım Anayasası: ONAYLANDI (02.12.2026)
Kapsam: öneri maddeleri + Ö-01…Ö-09
 denetim izi · güvenlik/HTTPS · kişisel veri · test · depo ve teslim (dal+PR, CI yeşil)
 · ortamlar · yedekleme · ekran uyumu · erişilebilirlik
```

### T-10 · Şartname onayı

**02.12.2026 · Şartname onayı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Frontend Standartları Şartnamesi 02.12.2026'da onaylandı (18 öneri dahil).
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
Frontend Standartları Şartnamesi: ONAYLANDI (02.12.2026) · 18 öneri dahil
```

### T-11 · Yaşam döngüsü

**02.12.2026 · Yaşam döngüsü** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** 8 adım: 1 İhtiyaç analizi ve kapsam; 2 Sistem mimarisi ve veritabanı (ER); 3 UI/UX (Claude tasarım tuvalinde menüye göre sıralı tel kafes ve işlem ekranları + tasarım sistemi; Figma kullanılmaz — proje sahibi 02.12.2026 01:44); 4 Geliştirme ve iş takibi; 5 Test ve pilot kabul; 6 Sunum, onay ve BT'ye devir; 7 Eğitim ve dokümantasyon; 8 Devreye alma ve bakım. AIDEXA 14 aşamalı çerçevesi değişmez.
**Gerekçe:** —
**Reddedilen:**

* Figma'da tel kafes ve prototip.

**Şema:**

```
1 İhtiyaç analizi ve kapsam
2 Sistem mimarisi ve veritabanı (ER)
3 UI/UX (Claude tasarım tuvalinde menüye göre sıralı tel kafes ve işlem ekranları + tasarım sistemi; Figma kullanılmaz — proje sahibi 02.12.2026 01:44)
4 Geliştirme ve iş takibi
5 Test ve pilot kabul
6 Sunum, onay ve BT'ye devir
7 Eğitim ve dokümantasyon
8 Devreye alma ve bakım
AIDEXA 14 aşamalı çerçevesi DEĞİŞMEZ
```

### T-12 · Renk, boy ve süzgeç çubuğu hizası

**02.12.2026 · Renk, boy ve süzgeç çubuğu hizası** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Seçili filtre, aktif sekme zemini (K-67) ve seçili kart çerçevesi nötr koyu gri #374151 (açık tema); ana renk #5477A2 yalnız aktif menü ve birincil butonda. Koyu temada seçili filtre/sekme/kart rengi #D1D5DB (açık temada #374151). Buton boyları: sayfa butonları ve giriş alanları h-9 (36 px); tablo satırı içi ve etiket butonları kompakt boy h-8 (32 px); süzgeç çubuğu h-9 (36 px); Şartname ve Anayasa'ya eklenir. Ayarlar'daki aç/kapa anahtarları: açık yeşil işaret (#16A34A), kapalı kırmızı (#DC2626; T-25). Durum rozeti çerçeve tonları (sarı #FCD34D, kırmızı #FCA5A5, yeşil #86EFAC) ve kullanılan nötr gri tonlar (metin #4B5563, ikincil metin #6B7280, çizgi ve devre dışı öğe #9CA3AF, ince ayraç #E5E7EB, nötr rozet zemini #F3F4F6) Anayasa 6 ve Şartname 4'e değişken olarak yazılır; listede olmayan ton kullanılmaz. Tek istisna: dil seçici bayrakları (Türkiye, İngiltere). Üzerine gelme etkisi (onaylı paletten, yeni ton yok) sistemdeki tüm düğme, simge düğmesi, sekme, menü maddesi, açılır liste seçeneği, çip, kart ve satırdadır; Talimat: "sistemdeki tüm butonlara effektler gelmeli. hangi butona imleç gelirse efekt olmalı". Tüm öğelerde imleç el, 150 ms geçiş, klavye odağında odağı çerçevesi; pasif öğede etki yoktur (imleç "not-allowed"). Tıklanabilir kartlar (tüm rollerin Görevlerim kartları, Genel Durum kartları ve tıklanınca bir yere giden diğer kartlar): kenarlık #E5E7EB → #9CA3AF, hafif gölge, kart 2 px yukarı kalkar, zemin #FFFFFF → #F5F7FA; ana renk #5477A2 kullanılmaz. Liste ve tablo satırlarında zemin hafifçe koyulaşır. Birincil düğme (#5477A2, ör. Onayla): hafif koyulaşma (brightness 0.92), hafif gölge, 1 px yükselme, basınca yükselme geri gelir. Tehlike/ret düğmesi (Reddet): kenarlık ve yazı #DC2626, zemin #FEE2E2. İkincil düğme (beyaz, gri kenarlık): zemin #F5F7FA, kenarlık #9CA3AF. Simge düğmeleri (üst çubuk arama, bayrak, tema, zil; tablo başlık simgeleri; × kapatma; takvim): zemin #F3F4F6 vurgu. Sekmeler, menü maddeleri, açılır liste seçenekleri, sayfalama: zemin #F5F7FA (seçili olan seçili rengini korur). Koyu temada onaylı koyu tonlar kullanılır. Kural Anayasa 6 ve Şartname 4'e yazılır. Satır sonundaki "Aç" ve diğer satır içi işlem bağlantıları (Kapat, Detay vb.) tüm tablolarda kompakt ikincil düğmedir: h-8 (32 px), beyaz zemin, #D1D5DB kenarlık, #374151 yazı; ana renk kullanılmaz. Süzgeç çubuğu hizası (03.12.2026 23:02): süzgeç çubuklarında tüm alanlar aynı hizadadır; her alanın üstünde etiket durur (Birim, Alt birim, Yön, Başlangıç tarihi, Bitiş tarihi), kutular aynı yükseklikte (h-9, 36 px) ve aynı alt çizgidedir; etiketi olmayan düğme kutu hizasındadır. "Hızlı seç" tüm sistemde Bitiş tarihi alanının hemen sağında (8 px aralıkla) ve aynı hizadadır. Talimat (proje sahibi): "burada tüm sütunlar aynı hizada olacak" ve "Hızlı seç tüm sistemde bitiş tarihine çok yakın konumda ve hizasında olacak". Etiketlerde K-58'deki terim (Birim, Alt birim) kullanılır.
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
AÇIK TEMA : seçili filtre · aktif sekme zemini (K-67) · seçili kart çerçevesi = nötr koyu gri #374151
             ana renk #5477A2 yalnız aktif menü + birincil buton
KOYU TEMA  : seçili filtre · sekme · kart = #D1D5DB
Boy        : sayfa butonları + giriş alanları h-9 (36 px)
             tablo satırı içi · etiket butonları h-8 (32 px)
             süzgeç çubuğu h-9 (36 px)
Anahtar    : açık = yeşil #16A34A · kapalı = kırmızı #DC2626 (T-25)
Rozet çerçeve: sarı #FCD34D · kırmızı #FCA5A5 · yeşil #86EFAC
Nötr gri tonlar: metin #4B5563 · ikincil metin #6B7280 · çizgi/devre dışı #9CA3AF · ince ayraç #E5E7EB · nötr rozet zemini #F3F4F6 + rozet tonları → Anayasa 6 ve Şartname 4'e değişken olarak
Listede olmayan ton kullanılmaz · tek istisna: dil seçici bayrakları (Türkiye, İngiltere)
Üzerine gelme: tüm düğme/simge düğmesi/sekme/menü maddesi/açılır liste seçeneği/çip/kart/satır · imleç el · 150 ms · odağı çerçevesi · pasifte etki yok
  kart: kenarlık #E5E7EB→#9CA3AF + gölge + 2 px yükselme + zemin #F5F7FA · satır: zemin hafif koyulaşır
  birincil: brightness 0.92 + gölge + 1 px yükselme · ret: #DC2626 kenarlık/yazı + #FEE2E2 zemin · ikincil: #F5F7FA zemin + #9CA3AF kenarlık
  simge düğmesi: #F3F4F6 · sekme/menü/açılır liste/sayfalama: #F5F7FA (çip/süzgeç düğmeleri: K-70) · satır içi "Aç": h-8, beyaz, #D1D5DB kenarlık, #374151 yazı
Süzgeç çubuğu: tüm alanlar aynı hizada · üstte etiket (Birim · Alt birim · Yön · Başlangıç tarihi · Bitiş tarihi) · kutular h-9 (36 px), aynı alt çizgi · etiketsiz düğme kutu hizasında
  "Hızlı seç": tüm sistemde Bitiş tarihi alanının hemen sağında (8 px), aynı hizada
```

### T-13 · Üst çubuk

**02.12.2026 · Üst çubuk** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Üst çubuk öğeleri: Ctrl+K arama, aktif birim/dönem seçici, bildirim zili, tema, dil, çoklu sekme şeridi; Tam ekran, Onayımı bekleyenler ve Profil öğeleri yoktur. Üst çubuktaki aktif birim/dönem seçici: Birim seçimi birden çok birimi görebilen rollerde (GM rolleri, Admin, Denetmen) ekranları tek birime süzer; tek birimli rollerde sabit görünür. Dönem: ay seçilir; listeler, raporlar ve dönemlik iade bu aya göre açılır. Birim seçici GM alt birim personelinde sabittir (yalnız dönem seçilir); birim seçebilen "GM rolleri" = GM Belge Yöneticisi ve İlgili müdürlük müdürü; ayrıca Admin ve Denetmen. Üst çubuk öğeleri gerçekten çalışır: Aktif birim seçici birden çok birimi görebilen rollerde açılır liste ile seçilir ve ekrandaki veriyi o birime daraltır; dönem seçici ayı seçer, listeler ve raporlar seçilen aya göre açılır; arama (büyüteç ve Ctrl+K) komut paletini açar, ekran adları ve kayıt numaraları aranır, sonuca basınca ilgili ekran açılır; dil: bayrağa basınca liste açılır, Türkçe (Türkiye bayrağı) ve English (İngiltere bayrağı), İngilizce seçilince üst çubuk, sol menü ve ekran başlıkları çevrilir (tam çeviri messages/en.json ile); tema (ay simgesi) açık/koyu temayı gerçekten değiştirir; bildirim zili paneli açar, bildirimler listelenir, okundu işaretlenir, sayı rozeti azalır, bildirime basınca ilgili ekran açılır. Seçimler (birim, dönem, dil, tema) tüm ekranlarda geçerlidir. Rol seçilince Aktif birim rolün birimine göre değişir: Temsilcilik rolünde temsilcilik, Şube rolünde şube, GM rolünde Genel Merkez; çok birimli GM rollerinde açılır listeden başka birim seçilebilir, tek birimli rollerde sabittir (tüm ekranlarda, 12 rolde). Bildirim zili: okunmamış bildirim varken yeni bildirim gelince hemen kısa sallanır (yaklaşık 0,8 sn), okunmamış kaldıkça her 10 saniyede bir yeniden sallanır, tümü okununca durur; hareketi azalt (prefers-reduced-motion) açıkken sallanmaz, yalnız rozet görünür; ana renk kullanılmaz; tüm ekranlarda, 12 rolde, koyu temada.
**Gerekçe:** —
**Reddedilen:** Bildirim zilinin sürekli sallanması (WCAG 2.2.2).
**Şema:**

```
Üst çubuk: Ctrl+K arama · aktif birim/dönem seçici · bildirim zili · tema · dil · çoklu sekme şeridi
           Tam ekran YOK · Onayımı bekleyenler YOK · Profil YOK
Birim seçimi: GM Belge Yöneticisi · İlgili müdürlük müdürü · Admin · Denetmen → ekranları tek birime süzer
            GM alt birim personeli ve tek birimli roller → sabit (yalnız dönem seçilir)
Dönem     : ay seçilir → listeler · raporlar · dönemlik iade bu aya göre açılır
Çalışır    : birim (veriyi daraltır) · dönem (ay) · arama/Ctrl+K komut paleti · dil (Türkçe / English; üst çubuk, menü, başlıklar çevrilir) · tema (açık/koyu) · bildirim paneli (okundu, rozet, ekrana gitme)
             seçimler tüm ekranlarda geçerli · rol seçilince Aktif birim rolün birimine göre değişir (çok birimli GM rollerinde seçilebilir)
Zil         : yeni bildirimde hemen kısa sallanır · okunmamışken 10 sn'de bir yeniden · tümü okununca durur · hareketi azalt açıkken yalnız rozet
```

### T-14 · Kapsam Dokümanı onayı ve Tasarım belgesi başlığı

**02.12.2026 · Kapsam Dokümanı onayı ve Tasarım belgesi başlığı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Proje Kapsam Dokümanı (SRS), bu turdaki düzeltmeler işlendikten sonra onaylıdır: "Onaylandı — proje sahibi, 02.12.2026". Claude Docs tasarım belgesinin başlığı "Belge Koçan Yönetimi: Dikte, Belgeler ve İş Akışları" olarak kalır (proje sahibi onayı, 02.12.2026).
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
Proje Kapsam Dokümanı (SRS): Onaylandı — proje sahibi, 02.12.2026
Claude Docs tasarım belgesi başlığı: "Belge Koçan Yönetimi: Dikte, Belgeler ve İş Akışları" (proje sahibi onayı, 02.12.2026)
```

### T-15 · ER onayı

**05.12.2026 · ER onayı** *(Belge Koçan Yönetimi sohbeti; kaynak soru: ER gözden geçirme Adım 1–6; Adım 6 cevabı: "Hepsi doğru, ER'i onaylıyorum")*
**Karar:**

* Veri Modeli (ER) Taslağı ([ER](<https://claude.ai/artifact/PKeshbvUwX39JZLdf8V5Cu>)), E104, E105, E106 ve E107 değişiklikleri işlenmiş hâliyle 05.12.2026'da proje sahibince onaylanmıştır: "Onaylandı — proje sahibi, 05.12.2026". Açık kalem yoktur (0).
* Proje yaşam döngüsünün 2. adımı (Sistem mimarisi ve veritabanı) tamamlanır; tabloların kodla oluşturulması için ER engeli kalkar. Kodlamaya başlama ayrıca proje sahibinin onayıyla olur.
* 07.12.2026: E109, E110 ve E111 değişiklikleri proje sahibince onaylanıp ER'e işlendi (cevap: "Hepsini güncelle, ER'i onaya sun" ve "Üçünü de onaylıyorum"): E109 — Dernek Gelirleri Alındı Belgesi 3 nüsha, bky_document_type.copy_type'a DONOR_PROCESS_STUB (bağışçı nüshası + işlem nüshası + koçan dibi; K-87); E110 — Formlar, yeni tablolar bky_form_template ve bky_form_template_version, bky_handover_report ve bky_folder_label'a form_template_version_id, rapor çıktısında kullanılan sürüm denetim izine (K-88); E111 — menü grubu adı "Ayarlar ve Tanımlar", bky_screen'e Formlar ekranı, yalnız Admin (K-90). Tablo sayısı 51 → 53. ER onaylı durumunu korur.

**Gerekçe:** 51 tablo ve bütünlük kuralları iş kuralı düzeyinde altı adımda gözden geçirildi.
**Reddedilen:** —
**Şema:**

```
ER (Claude Docs): ONAYLANDI — proje sahibi, 05.12.2026 (E104–E107 işlenmiş hâliyle) · açık kalem 0
Ek onay 07.12.2026: E109 (3 nüsha) · E110 (form şablonu + sürüm tabloları) · E111 (grup adı + Formlar ekranı) · 53 tablo
Yaşam döngüsü 2. adım (Sistem mimarisi ve veritabanı): TAMAMLANDI
Tabloların kodla oluşturulması: ER engeli kalktı · kodlamaya başlama ayrıca proje sahibinin onayıyla
```

### T-16 · Kapsam iki katmanda korunur

**03.12.2026 · Kapsam iki katmanda korunur** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Kapsam iki katmanda korunur: Django sorgu seviyesi + PostgreSQL satır düzeyi güvenlik (RLS). Anayasa 3 kuralı değişmez; RLS netliği eklendi. Genel Durum teknik notu: toplamlar sunucuda, RLS kapsamıyla hesaplanır; dışa aktarım denetim izine yazılır (K-59).
**Gerekçe:** —
**Reddedilen:** Yalnız sorgu seviyesi (RLS yok)
**Şema:**

```
Kapsam koruması: Django sorgu seviyesi + PostgreSQL satır düzeyi güvenlik (RLS)
Anayasa 3 kuralı: değişmez · RLS netliği eklendi
Genel Durum (K-59): toplamlar sunucuda, RLS kapsamıyla hesaplanır · dışa aktarım denetim izine yazılır
```

### T-17 · Admin'in düzenlediği adlar veritabanında, sabit metinler dil dosyasında

**03.12.2026 · Admin'in düzenlediği adlar veritabanında, sabit metinler dil dosyasında** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Admin'in Ayarlar'dan düzenlediği adlar (durum adı ve tanımı, belge türü, kurul adı, rol adı) veritabanında tutulur; düzenlenmeyen sabit metinler (ekran adı, bildirim işlemi adı, sistem durum adları) dil dosyasında (messages/tr.json) kalır. Renk sütunu serbest renk değil renk anahtarı (token adı) taşır; Admin yalnız Anayasa 6'da tanımlı anahtarlardan seçer. Şartname 2 (kural 4) ve 7'ye bu istisna yazılır. `bky_screen.name` ve `bky_notification_event.name` dil dosyası anahtarı olur. Görünüm ekranı durum ve onay dalı renkleri de bu kurala bağlıdır.
**Gerekçe:** —
**Reddedilen:** Her şey dil dosyasında (Admin ad değiştiremez)
**Şema:**

```
Veritabanında (Admin Ayarlar'dan düzenler): durum adı ve tanımı · belge türü · kurul adı · rol adı
Dil dosyasında (messages/tr.json): ekran adı · bildirim işlemi adı · sistem durum adları
Renk sütunu: renk anahtarı (token adı) · Admin yalnız Anayasa 6'daki anahtarlardan seçer
bky_screen.name · bky_notification_event.name → dil dosyası anahtarı
Görünüm ekranı durum ve onay dalı renkleri de bu kurala bağlı
Şartname 2 (kural 4) ve 7: bu istisna yazılır
```

### T-18 · Prototip yayını ve gerçek uygulama kurulumu

**04.12.2026 · Prototip yayını ve gerçek uygulama kurulumu** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Sıra: önce tasarım prototipi sunucuda yayınlanır; ardından ER onayı alınır, gerçek uygulama (PostgreSQL + Django/DRF + Next.js, Docker Compose) kodlanır ve aynı sunucuya kurulur. Sunucu: Natro XCloud 4 bulut sunucu (Türkiye lokasyonu; 4 vCPU · 8 GB RAM · 300 GB SSD; $29,99/ay; sipariş #510530939, 04.12.2026; sonraki AIDEXA modülleri de bu sunucuda çalışır). Satın alma ve ödeme proje sahibi tarafından yapılır. Erişim: [https://www.aidexacore.org.tr/belgekocan](<https://www.aidexacore.org.tr/belgekocan>) adresi (alt alan adı değil, mevcut sitenin /belgekocan yolu) + HTTPS + kullanıcı adı/şifre (Nginx temel kimlik doğrulama, yalnız /belgekocan yolu için); arama motorlarına kapalı (noindex; robots.txt'de Disallow: /belgekocan/). Prototip tüm bağlantılarda /belgekocan/ alt yolunda çalışır. [www.aidexacore.org.tr](<http://www.aidexacore.org.tr>) DNS kaydı yeni sunucunun IP adresine yönlendirilir. Prototip, tuvaldeki ekranlardan üretilen bağımsız statik site olarak yayınlanır (Claude tuval çalışma ortamına bağlı olmadan); demo veri ve 12 rol seçimi korunur. Prototip, proje sahibinin incelemesi beklenmeden hemen yayınlanır; incelemedeki düzeltmeler yayından sonra prototipe işlenir (07.12.2026; soru: "Prototip AIDEXA sunucusuna ne zaman yüklensin?", cevap: "Şimdi yükle, sonra güncelle"). Sunucu aktiftir; erişim bilgileri proje sahibindedir (07.12.2026). Durum: Prototip yayında — [https://www.aidexacore.org.tr/belgekocan/](<https://www.aidexacore.org.tr/belgekocan/>) (07.12.2026; tuval sürümü 1796665369-5c61, paket SHA-256 c1aedf8b…f5f9, 66 ekran; kullanıcı adı aidexa, şifre proje sahibinde; şifresiz istek 401, X-Robots-Tag noindex/nofollow, robots.txt Disallow: /belgekocan/; proje sahibi tarayıcıda denedi). Nginx: /etc/nginx/snippets/belgekocan.conf, sites-available/default içine tek include satırı; yedek /root/nginx-default.bak-20261207.
**Gerekçe:** Yöneticilere hızlıca gösterilebilir demo; gerçek sistem ER onayından sonra aynı altyapıda kurulur.
**Reddedilen:**

* Yalnız prototip.
* Doğrudan gerçek uygulama.
* Derneğin BT sunucusu.
* DigitalOcean sunucusu (Amsterdam; sunucu silindi, yurt dışı).
* Veridyen Gold Bulut SR-4 (2 Core · 8 GB · $24,66/ay + KDV).
* Natro XCloud 2 (40 GB disk ve 4 GB bellek birçok modül için yetmez).
* Yalnız VPN erişimi.
* Herkese açık yayın.
* Prototipin proje sahibinin incelemesi bitince yüklenmesi.
* Prototipin hiç yayınlanmayıp doğrudan kodlanması.

**Şema:**

```
1 Statik prototip (tuvaldeki ekranlardan bağımsız statik site · demo veri · 12 rol seçimi)
   şimdi yayınlanır → proje sahibinin incelemesi → düzeltmeler güncellenir (07.12.2026)
   ↓
2 Natro XCloud 4 bulut sunucu (Türkiye · 4 vCPU · 8 GB · 300 GB SSD · $29,99/ay · sipariş #510530939)
   Nginx + HTTPS + kullanıcı adı/şifre (temel kimlik doğrulama, yalnız /belgekocan yolu için) · noindex + robots.txt (Disallow: /belgekocan/)
   Adres: https://www.aidexacore.org.tr/belgekocan (mevcut sitenin /belgekocan yolu; alt alan adı değil · DNS kaydı yeni sunucu IP'sine yönlendirilir) · tüm bağlantılar /belgekocan/ alt yolunda
   ↓
3 ER onayı
   ↓
4 Docker Compose ile gerçek uygulama (PostgreSQL + Django/DRF + Next.js) · aynı sunucuya kurulur
```

### T-19 · YOP Modül İskelet Standardı

**05.12.2026 · YOP Modül İskelet Standardı** *(Belge Koçan Yönetimi sohbeti; soru: "Ortak modül iskeletini nasıl standartlaştıralım?")*
**Karar:** Belge Koçan Yönetimi'nde alınan ve tüm YOP modüllerine uygulanacak ortak kararlar modüle özgü kurallardan ayrılarak tek bir "YOP Modül İskelet Standardı" belgesinde (Claude Docs) toplanır: ihtiyaç analizinden canlıya alıma yol haritası (T-11), mimari ve teknoloji yığını (T-01, T-02, T-03), onaylı kütüphaneler (T-04, T-05), arayüz standartları ve ortak ekran kalıpları (T-06, T-07, T-12, T-13 ve BKY'de alınan ortak arayüz kararları), veri ve güvenlik kuralları (Anayasa 3, T-16, T-17), depo, ortam ve yayın (T-08, T-18), belge seti ve Linear düzeni, çalışma yöntemi. Belgede yeni modül başlangıç kontrol listesi bulunur. Yeni modüller bu standartla başlar; modüle özgü kurallar modülün kendi Kapsam, ER ve Tasarım belgelerinde kalır. Standart, proje sahibinin onayıyla yürürlüğe girer; ortak bir karar değişirse bu belgeye işlenir.
**Gerekçe:** Ortak kararlar BKY belgelerinde modüle özgü kurallarla karışık durduğundan, yeni modüle BKY'ye özgü kuralların taşınması önlenir.
**Reddedilen:**

* Anayasa ve Şartname'yi ortaklaştırmak (yeni belge olmadan).
* Yalnız Linear'da kısa kontrol listesi.

**Şema:**

```
BKY kararları ─┬─ ortak olanlar ──► YOP Modül İskelet Standardı (Claude Docs)
               │                     yol haritası · teknoloji · kütüphaneler · arayüz · veri/güvenlik
               │                     depo/yayın · belge seti · çalışma yöntemi · başlangıç kontrol listesi
               └─ BKY'ye özgü ──► BKY Kapsam · ER · Tasarım (yerinde kalır)
Yeni modül ──► İskelet Standardı ile başlar ──► kendi Kapsam · ER · Tasarım belgeleri
```

### T-20 · Sürümler

**05.12.2026 · Sürümler** *(Belge Koçan Yönetimi sohbeti; kaynak soru: PostgreSQL, Python, Node.js ve Docker için en güncel, güçlü ve tercih edilen sürümlerin tespiti)*
**Karar:** Kullanılacak sürümler: PostgreSQL 18.7 (18 serisinin en son kararlı sürümü); Python 3.14.9 (3.14 serisinin en son kararlı sürümü); Node.js 26 LTS (en son LTS sürümü); Docker Engine 29.10.x (29 serisinin en son sürümü, Docker Compose ile birlikte). Sunucuya kurulan Docker Engine bu sürümde olacak; PostgreSQL, Python ve Node.js konteynerler içinde bu sürümlerle çalışacak. Kurulumdan sonra sürümler `docker version`, `psql --version`, `python3 --version` ve `node --version` ile doğrulanacak. Sürüm değişikliği yapılırsa bu karar yenilenir.
**Gerekçe:** Kararlı ve güvenlik düzeltmesi alan en güncel sürümler; kütüphane uyumu yaygın olarak doğrulanmış.
**Reddedilen:**

* PostgreSQL 19: yeni çıktı, Django uyumu doğrulanmadı.
* Python 3.15.0: yeni çıktı, Django, Celery ve WeasyPrint uyumu doğrulanmadı.
* Node.js 24: bakım (maintenance) aşamasında.

**Şema:**

```
PostgreSQL : 18.7 (kararlı, 18 serisi)
Python     : 3.14.9 (kararlı, 3.14 serisi)
Node.js    : 26 LTS
Docker     : Engine 29.10.x + Compose (sunucuya kurulur)
Doğrulama  : docker version · psql --version · python3 --version · node --version
```

### T-21 · Proje içi giriş

**05.12.2026 · Proje içi giriş** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tek giriş ve test kullanıcıları)*
**Karar:** Tek bir girişle tüm modüllere erişilir. Test için başka kullanıcılar ve parolalar konur; gönderilen kişiler bu kullanıcı adı ve şifreyle girerek modülleri görebilir. Giriş, YOP oturumu devralınana kadar bu projenin kendi kimlik doğrulama servisiyle yapılır (kullanıcı adı ve parola, HTTPS). Kullanıcılar ve test hesapları Admin tarafından Çalışma Masası › Kimlik Doğrulama Servisi ekranında açılır; ilk girişte parola değiştirilmesi zorunludur. Oturum sunucuda tutulur. Anayasa'daki "Oturum" kuralı bu karara göre güncellenmiştir.
**Gerekçe:** Modüller ayrı giriş istemeden tek oturumla çalışır; YOP girişi gelene kadar proje kendi test ve kullanıcı hesaplarıyla çalışabilir.
**Reddedilen:** Modül başına ayrı giriş; girişin yalnız Nginx temel kimlik doğrulamasıyla yapılması (ortak parola, kişiye özel hesap yok).

**Şema:**

```
Kullanıcı → tek giriş (kullanıcı adı + parola, HTTPS)
     → tüm modüller (ayrı giriş yok)
Kullanıcılar: Admin Çalışma Masası › Kimlik Doğrulama Servisi
İlk giriş: parola değiştirme zorunlu
YOP girişi gelince: kimlik doğrulama YOP oturumuna devredilir
```

### T-22 · AIDEXA auth giriş ekran kararı

**06.12.2026 · AIDEXA auth giriş ekran kararı** *(Belge Koçan Yönetimi sohbeti; kaynak soru: giriş ekranı tasarımı — kullanıcı adı ve parola alanları hangi görünümde olacak?)*
**Karar:** Masaüstü giriş ekranı Dijital-Masaustu tasarımı olarak onaylandı. Logo arka plan kutusu olmadan (şeffaf zemin) sol tarafta yer alır; altında "Logonun anlamı" alanında kalp kufi posteri gösterilir. Sağda giriş kartı: başlık "Hoş geldiniz", alt metin "Dijital İyilik Merkezi'ne giriş yapın.", "Kullanıcı adı" ve "Parola" alanları yumuşak gölgeli (içe çökük) pill biçiminde, 48 px yükseklikte, ikonlu; parola alanında göster/gizle düğmesi (aria-label'lı) vardır. Birincil düğme "Giriş yap" #5477A2 zeminli, 50 px yüksekliğinde. Sayfa zemini #E8EDF3, yazı tipi Inter. Kartın altında: "Tek girişle tüm modüllere erişirsiniz. İlk girişte parolanızı değiştirmeniz istenir." Açık kalanlar: parolamı unuttum akışı, hatalı giriş durumu, mobil varyantın (Dijital-Mobil) kararı.
**Gerekçe:** Proje sahibi bu görünümü beğendi; "Dijital" kimliğini yansıtır ve tek giriş kararıyla (T-21) uyumludur.
**Reddedilen:**

* Logonun etrafında arka plan kutusu veya yuvarlak zemin (proje sahibi: logoda arka plan olmayacak).
* Ortalanmış düz kart düzeni (Alt-Ortali) — proje sahibi bu düzeni seçmedi.
* Görsel kimliği başka bir uygulamadan kopyalamak (yalnız yumuşak gölge dili alındı; başka markaya ait logo, metin ve renk kullanılmadı).

**Şema:**

```
Masaüstü giriş (1280×820) — Dijital-Masaustu · ONAYLANDI (06.12.2026)
Sol  : logo (şeffaf zemin) · "Logonun anlamı" + kalp kufi posteri
Sağ  : kart "Hoş geldiniz"
       Kullanıcı adı [pill, içe çökük, ikon]
       Parola      [pill, içe çökük, ikon, göster/gizle]
       [Giriş yap · #5477A2]
       Not: tek giriş · ilk girişte parola değişimi zorunlu
Sayfa #E8EDF3 · Inter · yumuşak gölge (neumorphic)
Açık: parolamı unuttum · hatalı giriş · mobil varyant
```

PNG:

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/eb58afac-2137-4e81-bcf9-f449064192b6/34d24f4b-4aa8-457a-af94-a95d4ec911c4?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9lYjU4YWZhYy0yMTM3LTRlODEtYmNmOS1mNDQ5MDY0MTkyYjYvMzRkMjRmNGItNGFhOC00NTdhLWFmOTQtYTk1ZDRlYzkxMWM0IiwiaWF0IjoxNzk3MjcyNjM4LCJleHAiOjE3OTcyNzI5Mzh9.0uVDo_YtQEm2ljBDE-noFFnlCOknS0xb0VxzHt7vDyw","alt":"dijital-masaustu-giris.png"}}</linear-image>

### T-23 · Modül Tanıtım Kitapçığı ve Modül Video Tanım Senaryosu standardı

**05.12.2026 · Modül Tanıtım Kitapçığı ve Modül Video Tanım Senaryosu standardı** *(Belge Koçan Yönetimi sohbeti; kaynak soru: "BKY için Kararlara Dayalı Özellik Listesi hazırlayabilir miyiz?" ve ardından sorulan dört soru: standardın yeri, sıra, mevcut durum metni, okuyucu)*
**Karar:**

* Her modül için "Modül Tanıtım Kitapçığı" hazırlanır. Kitapçık şu sorulara cevap verir: modül nedir; neden ihtiyaç var; dernek bu işi bugün nasıl yapıyor; modül kabul edilirse hangi özelliklere sahip olacak (her özellik dayandığı K-/T- kararıyla); işleyiş; iş akışı; onay akışı; süreçlere göre neler elde edilecek; veriler nereden gelecek; modül sisteme ilk eklendiğinde GM'nin stok girişinden alt birimlerin işlemlerine kadar süreç; menüler ve her menüde yapılabilen işlemler; roller, yetkiler ve hangi rolün neler yapabildiği. İlgili yetkililere anlatırken iş akışını bozmadan anlatılır ve sorulacak her sorunun cevabını verir.
* Kitapçığa dayanarak her modül için "Modül Video Tanım Senaryosu" hazırlanır: metinden video hazırlatmak için hem metin hem görsel olarak modülü tanıtan senaryo.
* İki belgenin hazırlama kuralları, YOP Modül İskelet Standardı'ndan ayrı, bağımsız bir standart belgede tutulur; tüm modüller için çalışma standardıdır. Herhangi bir modülde "Modül Tanıtım Kitapçığı belge kurallarına göre hazırla" denince o modülün kitapçığı bu kurallarla hazırlanır.
* Sıra: 1) Hazırlama Kuralları standardı 2) BKY Modül Tanıtım Kitapçığı 3) BKY Modül Video Tanım Senaryosu. Bir iş bitmeden sonrakine geçilmez.
* Kitapçık katmanlı tek belgedir; okuyucular: Yönetim Kurulu ve Genel Müdür; ilgili müdürler ve denetim; kullanıcılar (Belge Yöneticisi, Belge Sorumlusu, Temsilci, alt birim personeli).
* Hazırlama Kuralları belgesi ([Claude Docs](<https://claude.ai/artifact/1UkaBixcyQTaTSDzAaoUSz>)) bağımsız denetimden sonra 05.12.2026'da onaylandı: "Onaylandı — proje sahibi, 05.12.2026". Proje sahibinin onayladığı ek kurallar: uzunluk sınırları (Katman 1 en fazla iki sayfa; "Bir cümlede modül" tek cümle + en fazla üç cümle açıklama), sürüm ve güncelleme (kapakta sürüm, tarih, durum; karar değişince ilgili bölüm ve karar dizini aynı gün güncellenir, sürüm artar), kurum teyidi bekleyen ifadeler değiştirilmez ve not düşülür, video kuralları (sahne süresi saniye; toplam süre ve video aracı proje sahibine sorulur; logo yalnız kurumun verdiği dosyayla; müzik ve hazır görsel lisansı belli kaynaktan).
* Proje sahibinin verdiği "Ana Belge — Bölüm 1: Amaç, Kapsam ve Gerekçe" metni kitapçığın "neden ihtiyaç var / bugünkü çalışma düzeni" bölümünde kullanılır; anlamı korunarak bozuk ifadeler ve terimler BKY adlarına göre düzeltilir, her düzeltme eski/yeni olarak proje sahibine gösterilir ve onayıyla yazılır.

**Gerekçe:** Modülü yetkililere tek, tutarlı ve kararlara dayalı bir belgeyle anlatmak ve aynı yapıyı her modülde tekrar kullanmak.
**Reddedilen:**

* Kuralları YOP Modül İskelet Standardı'nın belge setine bağlamak.
* Önce BKY kitapçığını yazıp kuralları ondan çıkarmak.
* Bölüm 1 metnini olduğu gibi kullanmak.

**Şema:**

```
Hazırlama Kuralları (bağımsız standart, tüm modüller)
   ├─► Modül Tanıtım Kitapçığı (katmanlı: yönetim özeti → müdürler ve denetim → kullanıcılar)
   │      neden · bugünkü düzen · özellikler (K-/T- kararıyla) · işleyiş · iş akışı · onay akışı
   │      kazanımlar · veri kaynakları · GM stok girişinden alt birime süreç · menüler · roller ve yetkiler
   └─► Modül Video Tanım Senaryosu (kitapçığa dayanır; metin + görsel)
Sıra: 1 Kurallar → 2 BKY Kitapçığı → 3 BKY Video Senaryosu
Bölüm 1 metni → anlamı korunarak düzeltilir · eski/yeni proje sahibine gösterilir
```

### T-24 · Sunucuda Claude Code (ayrı kullanıcı)

**07.12.2026 · Sunucuda Claude Code (ayrı kullanıcı)** *(Belge Koçan Yönetimi sohbeti; kaynak soru: "server içinde claudeyi açalım mı?" ve ardından "Sunucuda Claude Code'u nasıl açalım?" → "Evet, ayrı kullanıcıyla")*
**Karar:**

* Natro XCloud 4 sunucusunda (Ubuntu 24.04; T-18) Claude Code kurulur ve sunucu işleri (Nginx, HTTPS, şifre, noindex, DNS kontrolü, prototipin ve sonra gerçek uygulamanın kurulumu) bu sunucu ajanıyla yapılır.
* Sunucu yönetimi root hesabıyla yapılır; root yalnız SSH anahtarıyla girer, parolayla giriş kapalıdır (A-06, 11.12.2026). Claude Code root ile değil, ayrı `aidexa` kullanıcısıyla kurulur ve çalışır; `aidexa` hesabına sudo yetkisi ve SSH anahtarı verilmez. Kurulum komutu: `curl -fsSL https://claude.ai/install.sh | bash` (aidexa kullanıcısıyla).
* Anthropic hesabıyla girişi proje sahibi yapar; şifre, kod ve anahtarlar Claude'a verilmez ve sohbete yazılmaz.
* Prototip güncellemeleri GitHub + otomatik çekmeyle yapılır (07.12.2026; soru: "Prototip güncellemeleri nasıl yapılsın?", cevap: "GitHub + otomatik çekme"): statik paket yop-moduller deposunda prototip/belgekocan/ klasöründe tutulur; Claude değişikliği dal + PR ile gönderir ve main'e alır; sunucu depoyu yalnız okuyabilen bir deploy key ile /var/www/aidexa/yop-moduller/ altına klonlar, bir systemd zamanlayıcısı her dakika main'i çeker; /var/www/aidexa/belgekocan bu klasöre sembolik bağlantı olur, Nginx ayarı değişmez. Proje sahibinin güncelleme başına adımı yoktur. Durum (07.12.2026): kurulum tamamlandı ve canlıda denendi — deploy key "aidexa-sunucu" (salt okunur), depo kopyası /var/www/aidexa/yop-moduller, systemd yop-moduller-cek.timer (her dakika, aidexa kullanıcısı, git pull --ff-only), /var/www/aidexa/belgekocan → yop-moduller/prototip/belgekocan sembolik bağlantısı (eski klasör /var/www/aidexa/belgekocan.eski-20261207 olarak yedekte), Nginx /belgekocan/ konumunda Cache-Control: no-cache (yedek /opt/aidexa/yedek/ayar-yedekleri/belgekocan.conf.bak-20261207); deneme sürümü (PR <pull-request id="c13b186a-5ba3-4db4-82f6-405a2d5f7f9e" label="Makbuz ve Koçan Takip — REST API" href="https://linear.app/taylankasimbasoglu/review/makbuz-ve-kocan-takip-rest-api-e449712f103e" />) bir dakika içinde canlıya geldi ve bildirim çıktı.
* Yeni sürüm bildirimi ve son sürüm (07.12.2026; soru: "Prototipte yeni sürüm için hangileri olsun?", cevap: "İkisi birden"): her pakette version.json (sürüm, tarih-saat, kısa açıklama) yayınlanır; açık sayfa dakikada bir bakar, sürüm değişmişse ekranın sağ altında gri (#374151) zeminli, beyaz yazılı bildirim çıkar: "Yeni sürüm yayınlandı (tarih): açıklama"; hemen yanında "Yenile" ve "Sonra yenile" düğmeleri vardır. Sonra yenile bildirimi o sürüm için kapatır; daha yeni bir sürüm gelince bildirim yeniden çıkar (yalnız prototip motorunda; tuval ekranlarına dokunulmaz). Talimat (proje sahibi, 07.12.2026): "bunu hem aşağıya sağa alalım hemde sarı renkli olmasın. gri içinde beyaz yazsın. yenile butonu da hemen yanında olsun. birde yanına sonra yenile yazsın". Nginx /belgekocan/ konumuna Cache-Control: no-cache eklenir; tarayıcı her açılışta dosyanın değişip değişmediğini sorar, Yenile her zaman son sürümü getirir.
* İlk yükleme (07.12.2026) VS Code ile yapıldı: bu sohbette zip paketi hazırlanır (SHA-256 ile), proje sahibi VS Code'dan sunucuya yükler, sunucu ajanı açıp /var/www/aidexa/belgekocan/ altına yayınlar (07.12.2026; cevap: "Şimdilik VS Code ile yükle"; neden: bu oturumdan GitHub'a erişim yok). Gerçek uygulama kodlanırken dosyalar GitHub yop-moduller deposu üzerinden gider (T-08): dal + PR, sunucu ajanı depodan çeker.
* Root yetkisi gereken adımları (paket kurulumu, Nginx ayarı, şifre dosyası) proje sahibi root terminalinde çalıştırır; /var/www/aidexa klasörü aidexa kullanıcısına verilir, böylece sunucu ajanı prototip güncellemelerini sudo olmadan yapar. Prototip adresinin kullanıcı adı aidexa'dır; şifreyi proje sahibi belirler ve terminale kendisi yazar. Sunucuda elle değişiklik yapılmaz; iş bitiminde GitHub main, sunucu ve yerel kopyanın eşit olduğu denetlenir.
* Sunucu ajanına verilen talimatlarda her karar için Linear sayfa bağlantısı ve bölüm adı yazılır.

**Gerekçe:** Sunucu kurulumu ve kontrolü komutları elle taşımadan, sunucunun kendisinde daha hızlı ve daha az hatayla yapılır; ayrı kullanıcı hatalı bir komutun tüm sunucuyu bozmasını önler.
**Reddedilen:**

* Claude Code'un root ile kurulması.
* Sunucuda Claude Code olmadan, komutların proje sahibince elle çalıştırılması.

**Şema:**

```
SUNUCU AJANI (Natro XCloud 4 · Ubuntu 24.04)
 Yönetim    : root (yalnız SSH anahtarı; A-06)
 Kullanıcı   : aidexa (Claude Code ve otomatik çekme; sudo yok)
 Kurulum     : curl -fsSL https://claude.ai/install.sh | bash   (aidexa kullanıcısıyla)
 Giriş       : Anthropic hesabıyla girişi proje sahibi yapar (şifre / kod Claude'a verilmez)

 Bu sohbet (Claude)                      Sunucudaki Claude Code
 prototip ve gerçek uygulama ──► GitHub yop-moduller (dal + PR → main) ──► sunucu her dakika çeker (deploy key, salt okunur)
                                   prototip/belgekocan/ ──► /var/www/aidexa/belgekocan (sembolik bağlantı; Nginx aynı)
 ilk yükleme (07.12.2026): zip + SHA-256, VS Code ile
 Root adımları (Nginx, şifre dosyası): proje sahibi root terminalinde · giriş adı: aidexa
                                                                   Nginx · HTTPS · şifre · noindex · DNS kontrolü
 Talimatlarda her karar için Linear sayfa bağlantısı ve bölüm adı verilir
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/bc20dbea-fea1-45d1-bfbf-8bfa79673a94/55f1ca6f-2add-4823-ac13-7a63b6db83ae?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9iYzIwZGJlYS1mZWExLTQ1ZDEtYmZiZi04YmZhNzk2NzNhOTQvNTVmMWNhNmYtMmFkZC00ODIzLWFjMTMtN2E2M2I2ZGI4M2FlIiwiaWF0IjoxNzk3MjcyNjM4LCJleHAiOjE3OTcyNzI5Mzh9.bHN50kAsDP9lBTV_kbXJ-3LyF370x_xb8m_oBb8heFk","alt":"T-24.png"}}</linear-image>

### T-25 · Aç/kapa anahtarı (Aktif / Pasif)

**13.12.2026 · Aç/kapa anahtarı (Aktif / Pasif)** *(AIDEXA Core sohbeti; kaynak soru: aktif/pasif durum nasıl gösterilecek? Cevap: "tüm ayarlarda bu olacak. sadece kurum aracı ile ilgili değil")*
**Karar:** Tüm ayarlarda aynı aç/kapa anahtarı kullanılır. Anahtar açıkken zemin yeşil (#16A34A) ve üzerinde beyaz onay işareti olur; yanında "Aktif" yazar. Anahtar kapalıyken zemin kırmızı (#DC2626) ve üzerinde beyaz çarpı işareti olur; yanında "Pasif" yazar.
**Gerekçe:** Durum iki bakışta okunur; ayarların tamamında aynı görünüm tutarlılık sağlar.
**Reddedilen:** —
**Durum:** Tamamlandı
  **Şema:**

```
AÇIK   : zemin #16A34A · beyaz onay işareti · yanında "Aktif"
KAPALI : zemin #DC2626 · beyaz çarpı işareti · yanında "Pasif"
Kapsam : tüm ayarlar (kurum aracı dahil)
Çelişki: giderildi (kapalı = kırmızı, 13.12.2026)
```