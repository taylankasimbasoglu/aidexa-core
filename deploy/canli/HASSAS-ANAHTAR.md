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
5. Yedek: dosyanın bir kopyasını sunucunun ve veritabanı yedeğinin dışında, erişimi kısıtlı ayrı bir yerde (ör. kurum parola kasası) saklayın. Yedek ile veritabanı aynı yerde durursa şifrelemenin anlamı kalmaz.

Dosya izni sahibinden başkasına açıksa (`400` veya `600` değilse) portal anahtarı kullanmaz.

## Kimler görür

Rol ve taze MFA yetmez; Sistem Ayarları › Görev Yetkileri'nde kodu `ik` olan etkin bir yetki de gerekir (adı "İK" yazılırsa kod kendiliğinden `ik` olur). Değiştirmek için "düzenleme", belge silmek için "silme" eylemi açık olmalıdır. Sağlık alanları ayrıca sağlık izni ister; bu izin panelden verilemez, kullanıcı kararıyla veritabanı sahibi hesabıyla yazılır:

    UPDATE aidexa_people.duty SET health=true, version=version+1 WHERE code='ik';

## Anahtar değiştirme

Yeni anahtar dosyanın **ilk satırına** eklenir, eskiler altında kalır: yeni kayıtlar ilk satırla şifrelenir, eski kayıtlar kendi anahtarıyla açılır. Kullanılmış bir satır silinirse o kayıtlar açılmaz ve yeni kayıt da yazılmaz. Değişiklikten sonra yedeği yenileyin.

## Sınırlar

- Belge en çok 700 KB (PDF, JPEG, PNG): Nginx'in genel 1 MB istek sınırına göre. Büyütmek için bu adrese ayrı `client_max_body_size` ve uygulamada `BELGE_BAYT` ile tablo sınırı birlikte değişmelidir.
- Yüklenen dosyada virüs taraması yapılmaz.
- Uygulama hesabı görüntüleme kaydını (`hassas_goruntuleme`) yalnız ekler ve okur; değiştiremez, silemez. Kayıt `GET /panel/people-v1/admin/hassas/goruntulemeler` ile yalnız portal yöneticisine açıktır.
