# Hassas veri anahtarı (EXA-121, bir kez)

Ücret, IBAN, TC kimlik no, sağlık bilgisi ve özlük belgeleri veritabanına şifreli yazılır. Anahtar yalnız sunucudaki bir dosyadadır; depoda, veritabanında ve günlükte yoktur. Dosya kurulmadan bu alanlar kapalı kalır ("Hassas bilgiler kapalı", 503); diğer ekranlar çalışır.

**Anahtar kaybolursa bu bilgiler bir daha açılamaz.** Veritabanı yedeği tek başına yetmez.

## Kurulum

Anahtarı sunucuda yetkili kişi üretir. Çıktı ekrana yazdırılmaz; sohbete, Linear'a veya e-postaya konmaz.

1. Klasör ve anahtar (`10001`, portal konteynerinin kullanıcısıdır):

       install -d -m 700 -o 10001 -g 10001 /etc/aidexa/hassas
       (umask 077; set -C; openssl rand -base64 32 > /etc/aidexa/hassas/anahtar)
       chown 10001:10001 /etc/aidexa/hassas/anahtar && chmod 400 /etc/aidexa/hassas/anahtar

   `set -C` var olan dosyanın üzerine yazmaz. Komut "cannot overwrite existing file" derse durun: anahtar zaten vardır.
2. Portal konteynerine klasörü salt okunur bağlayın: `/etc/aidexa/hassas:/run/aidexa-hassas:ro`.
3. Portal ortamına yalnız dosya yolunu ekleyin: `AIDEXA_HASSAS_ANAHTAR_DOSYASI=/run/aidexa-hassas/anahtar`.
4. `055_hassas_veri.sql` ve `056_personel_ek_alanlar.sql` geçişlerinden sonra portalı yeniden başlatın.
5. Yedek: portal açıldıktan sonra Admin › Şifreli bilgiler › “Yedek al” (aşağıda). Yedek alınıp denetlenmeden bu alanlara gerçek bilgi girilmez.

Dosya izni sahibinden başkasına açıksa (`400` veya `600` değilse) portal anahtarı kullanmaz.

## Yedek alma ve denetleme (A-272)

Admin › Şifreli bilgiler ekranı yalnız portal yöneticisine açıktır. Anahtarı göstermez, silmez, değiştirmez.

1. “Yedek al”: son 5 dakikada tek kullanımlık şifre girilmediyse giriş ekranı yeniden sorar. Dönünce en az 12 karakterlik yedek parolası belirlenir ve `aidexa-anahtar-yedegi-YYYY-AA-GG.yedek` dosyası iner. Dosyada anahtar dosyasının bütün satırları vardır; parolayla kilitlidir (scrypt + AES-256-GCM). **Parola unutulursa yedek açılamaz**; parola hiçbir yerde saklanmaz.
2. Dosya iki ayrı yerde, parola dosyadan ayrı bir yerde saklanır. Hiçbiri veritabanı yedeğinin yanında durmaz.
3. “Yedeği denetle”: dosya ve parola sunucudaki anahtarla karşılaştırılır; hiçbir şey değişmez.

Yedek alınınca bütün portal yöneticilerine portal içi bildirim gider. Saatlik iş şunları hatırlatır: yedek yok (haftada bir), yedek üç aydır denetlenmedi (ayda bir), anahtar bir yıldır aynı (ayda bir). Bildirimler ana sayfadaki Bildirimler penceresinde ve bu ekranda görünür.

Alınan yedekler ve denetimler `hassas_yedek` tablosuna yazılır (kim, ne zaman, sonuç); parola, anahtar ve dosya yazılmaz.

## Yedekten geri yükleme

Yalnız sunucuda, yetkili kişi yapar; ekranda bu işlem yoktur. Araç anahtarı ekrana yazmaz ve var olan dosyanın üzerine yazmaz.

1. Yedek dosyasını sunucuya, yalnız sizin okuyabildiğiniz bir klasöre koyun (ör. `/root/anahtar-geri`, izin `700`).
2. Hedef klasörü hazırlayın: `install -d -m 700 -o 10001 -g 10001 /etc/aidexa/hassas`. İçinde `anahtar` dosyası duruyorsa silmeyin; önce başka adla saklayın.
3. Aracı ağ bağlantısı olmadan çalıştırın (`PORTAL_IMAJI`: çalışan portalın imajı). Parolayı araç sorar; komut satırına yazılmaz:

       docker run --rm -it --network none --user 0 --entrypoint python \
         -v /root/anahtar-geri:/yedek:ro -v /etc/aidexa/hassas:/hedef \
         PORTAL_IMAJI -m aidexa_people.anahtar_yedek geri-yukle /yedek/DOSYA_ADI.yedek /hedef/anahtar
       chown 10001:10001 /etc/aidexa/hassas/anahtar

4. Portalı yeniden başlatın; Şifreli bilgiler ekranında “Kurulu ve çalışıyor” görünmeli ve “Yedeği denetle” doğru sonuç vermelidir.
5. Sunucudaki yedek kopyasını silin.

## Kimler görür

Rol ve taze MFA yetmez; Sistem Ayarları › Görev Yetkileri'nde kodu `ik` olan etkin bir yetki de gerekir (adı "İK" yazılırsa kod kendiliğinden `ik` olur). Değiştirmek için "düzenleme", belge silmek için "silme" eylemi açık olmalıdır. Kişi eklemenin kısa yolu Admin › Şifreli bilgiler › Kimler görür'dür; iki ekran aynı kaydı kullanır.

Sağlık alanları ayrıca sağlık izni ister. İzin, Kişi ekle penceresindeki “Sağlık bilgisini de görsün” düğmesiyle kişi başına verilir ve kapalı gelir (`duty_assignment.health`); vekile geçmez. Görev tanımındaki `duty.health` açıksa İK görev yetkisi olan herkes görür; bu alan panelden değiştirilmez.

## Anahtar değiştirme

Yeni anahtar dosyanın **ilk satırına** eklenir, eskiler altında kalır: yeni kayıtlar ilk satırla şifrelenir, eski kayıtlar kendi anahtarıyla açılır. Kullanılmış bir satır silinirse o kayıtlar açılmaz ve yeni kayıt da yazılmaz. Değişiklikten sonra eski yedek geçerli sayılmaz: ekran yeniden “Hiç alınmadı” gösterir, yeni yedek alın.

## Sınırlar

- Belge en çok 700 KB (PDF, JPEG, PNG): Nginx'in genel 1 MB istek sınırına göre. Büyütmek için bu adrese ayrı `client_max_body_size` ve uygulamada `BELGE_BAYT` ile tablo sınırı birlikte değişmelidir.
- Yüklenen dosyada virüs taraması yapılmaz.
- Uygulama hesabı görüntüleme kaydını (`hassas_goruntuleme`) yalnız ekler ve okur; değiştiremez, silemez. Kayıt `GET /panel/people-v1/admin/hassas/goruntulemeler` ile yalnız portal yöneticisine açıktır.
