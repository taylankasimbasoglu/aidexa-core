# Canlı işçiler (EXA-119, EXA-68, EXA-121)

Eski `deploy/aidexa-weather.*` ve `deploy/aidexa-calendar.*` dosyaları Docker öncesi düzen içindir; canlıda bu klasör kullanılır.

Hassas veri anahtarı: [HASSAS-ANAHTAR.md](HASSAS-ANAHTAR.md)

Beden Ölçü kurulumu ve geri dönüşü: [BEDEN-OLCU.md](BEDEN-OLCU.md)

## Şehir fotoğrafları (bir kez)

Yeni imaj ve `043_temsilcilik_sehirleri.sql` canlıya alındıktan sonra:

    docker exec <portal konteyneri> python -m aidexa_people.city_photos

Yalnız dokunulmamış boş yuvalar dolar. Yöneticinin yüklediği veya kaldırdığı fotoğraf değişmez; tekrar çalıştırılabilir.

## Hava durumu (saatte bir)

**Zamanlayıcının saatte bir çalışması kullanıcı tarafından onaylandı (24.12.2026, EXA-119).** Ekran kuralları saatlik yenilemeye göre ayarlıdır; aralık değişirse `city_rules.fresh` ve `city.py` içindeki süreler de değişmelidir.

1. `hava-durumu.sh` → `/opt/aidexa/canli/` (sahibi root, izin 755).
2. `/etc/aidexa/hava-durumu.env` (sahibi root, izin 600): `AIDEXA_PORTAL_KONTEYNER`, `AIDEXA_WEATHER_AUTHORIZED=YES`, `AIDEXA_WEATHER_MODE=noncommercial`. Bu dosyada parola yoktur.
3. İki `aidexa-hava-durumu` dosyası → `/etc/systemd/system/`, ardından `systemctl daemon-reload`.
4. Önce tek deneme: `systemctl start aidexa-hava-durumu.service`. Günlükte `Başarısız: 0` görülmeli.
5. Onay varsa: `systemctl enable --now aidexa-hava-durumu.timer`.

Geri dönüş: `systemctl disable --now aidexa-hava-durumu.timer`. Sıcaklık 75 dakika sonra "Son doğrulanmış veri" olarak işaretlenir, 150 dakika sonra ekrandan kalkar; eski veri güncelmiş gibi gösterilmez.

## Hatırlatmalar ve zamanlı raporlar (saatte bir)

**Zamanlayıcının kurulması ve saatte bir çalışması kullanıcı tarafından onaylandı (27.12.2026, EXA-121).** Takvim hatırlatmalarını, İK hatırlatma kurallarını ve zamanı gelen raporları üretir. Yalnız portal içi bildirim ve rapor kaydı yazar. Aynı olay aynı kişiye bir kez bildirilir; işçi yeniden çalışırsa tekrar bildirim çıkmaz. Kurumun sessiz saatinde İK hatırlatması ve rapor üretilmez.

1. `hatirlatma.sh` → `/opt/aidexa/canli/` (sahibi root, izin 755).
2. `/etc/aidexa/hatirlatma.env` (sahibi root, izin 600): `AIDEXA_PORTAL_KONTEYNER`, `AIDEXA_CALENDAR_WORKER_ENABLED=YES`. Bu dosyada parola yoktur.
3. İki `aidexa-hatirlatma` dosyası → `/etc/systemd/system/`, ardından `systemctl daemon-reload`.
4. Önce tek deneme: `systemctl start aidexa-hatirlatma.service`. Günlükteki iki `failed` değeri de `0` olmalı.
5. Deneme temizse: `systemctl enable --now aidexa-hatirlatma.timer`.

Geri dönüş: `systemctl disable --now aidexa-hatirlatma.timer`. Üretilmiş bildirimler silinmez.

## Fotoğraf seçimi

Şehirler: derneğin resmî sitesindeki genel merkez, şube ve temsilcilikler. Fotoğraflar Wikimedia Commons'tan, yalnız ticari kullanıma ve değişikliğe açık lisanslılardan seçildi. "En beğenilen" ölçüsü: Commons'ın öne çıkan/kaliteli işareti ve fotoğrafı kullanan Vikipedi sayfası sayısı (`liste.json` içinde `usage`). Dikey, karanlık, kaynağı silinmiş veya şehri anlatmayan adaylar elendi. Fotoğrafçı ve lisans her fotoğrafın altında görünür.
