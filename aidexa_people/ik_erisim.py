"""EXA-121: İK yöneticisinin (access-human-resources) erişebildiği yönetim uçları.

Açık izin listesidir: burada (yöntem, adres kuralı) olarak yazmayan her yönetim ucu, sayfa ve dosya yalnız portal-admin'indir.
Yeni uç eklendiğinde tests/test_ik_erisim.py bilinçli bir karar ister. Rol yalnız AIDEXA_IK_ACIK=1 iken geçerlidir;
MFA düzeyi (acr) ve oturum tazeliği portal-admin ile aynıdır. İK yöneticisi yönetim yolundan kendi kaydını değiştiremez,
kendi talebini sonuçlandıramaz; portal-admin'in kuralı değişmez.
"""
ROL_IK = 'access-human-resources'  # portal/insan_kaynaklari ile aynı ad (paket bağımsızlığı için kopya; test eşitliği doğrular)
KENDI_KAYDI = 'Kendi kaydınızı buradan değiştiremezsiniz; işlemi başka bir İK yöneticisi veya portal yöneticisi yapmalıdır'
KENDI_TALEBI = 'Kendi talebinizi sonuçlandıramazsınız; işlemi başka bir İK yöneticisi veya portal yöneticisi yapmalıdır'

IZINLI = frozenset({
    ('GET', '/admin/context'),
    # Personel kaydı ve formu
    ('GET', '/admin/people'), ('PUT', '/admin/people/<sub>'),
    ('GET', '/admin/directory-users'), ('GET', '/admin/registry-no/suggest'),
    ('GET', '/admin/units'), ('GET', '/admin/unit-types'), ('GET', '/admin/titles'), ('GET', '/admin/cities'),  # yalnız okuma
    # Organizasyon ekranlarının okuduğu kayıtlar; yazma yalnız şemada gizleme (kayıt silmez, yetki vermez)
    ('GET', '/admin/locations'), ('GET', '/admin/org/changes'), ('GET', '/admin/org/history'), ('GET', '/admin/org/history/<gun>'),
    ('GET', '/admin/org/hidden'), ('PUT', '/admin/org/hidden'),
    # Personel kartı
    ('GET', '/admin/hr/people'), ('GET', '/admin/hr/summary'), ('GET', '/admin/hr/people/<sub>'),
    ('PUT', '/admin/hr/people/<sub>/detail'),
    ('GET', '/admin/hr/people/<sub>/photo'), ('PUT', '/admin/hr/people/<sub>/photo'),
    ('PUT', '/admin/hr/people/<sub>/movements/<ident>'),
    ('PUT', '/admin/hr/people/<sub>/experience/<ident>'), ('DELETE', '/admin/hr/people/<sub>/experience/<ident>'),
    ('PUT', '/admin/hr/people/<sub>/manager'),
    ('GET', '/admin/hr/people/<sub>/vehicle'), ('PUT', '/admin/hr/people/<sub>/vehicle'),
    # Hassas veri: rol yetmez, hassas.py ayrıca etkin görev yetkisi arar. Görüntüleme kaydını okuma ucu burada bilerek yoktur (yalnız portal-admin).
    ('GET', '/admin/hr/hassas/yeni'), ('GET', '/admin/hr/people/<sub>/hassas'), ('GET', '/admin/hr/people/<sub>/hassas/<alan>'), ('PUT', '/admin/hr/people/<sub>/hassas/<alan>'),
    ('PUT', '/admin/hr/people/<sub>/hassas/belge/<ident>'), ('GET', '/admin/hr/people/<sub>/hassas/belge/<ident>'), ('DELETE', '/admin/hr/people/<sub>/hassas/belge/<ident>'),
    # Personel kayıtları (personel_ek.py): tanımlar ve kart kaydı, hareket talebi, son değişiklikler rolle; disiplin ve aday özgeçmişi ayrıca etkin görev yetkisi arar
    ('GET', '/admin/hr/records/kart'), ('PUT', '/admin/hr/records/kart'), ('GET', '/admin/hr/changes'),
    ('GET', '/admin/hr/people/<sub>/movement-requests'), ('PUT', '/admin/hr/people/<sub>/movement-requests/<ident>'), ('PATCH', '/admin/hr/people/<sub>/movement-requests/<ident>'),
    ('GET', '/admin/hr/people/<sub>/discipline'), ('GET', '/admin/hr/people/<sub>/discipline/<ident>'), ('PUT', '/admin/hr/people/<sub>/discipline/<ident>'), ('GET', '/admin/hr/people/<sub>/discipline/<ident>/file'),
    ('DELETE', '/admin/people/<sub>/family/<ident>'), ('GET', '/admin/recruitment/candidates/<ident>/cv'), ('PUT', '/admin/recruitment/candidates/<ident>/cv'),
    # Performans ve Zimmet Paneli kayıtları (kendi kaydı hr_records.save içinde denetlenir)
    ('GET', '/admin/hr/records/performans'), ('PUT', '/admin/hr/records/performans'),
    ('GET', '/admin/hr/records/zimmet'), ('PUT', '/admin/hr/records/zimmet'),
    # İSG ve Uyum, DF Eğitim Akademisi: tanımlar ve yalnız İSG eğitimlerinin geçerliliği. Genel katalog ve gelişim uçları açılmaz.
    ('GET', '/admin/hr/records/isg'), ('PUT', '/admin/hr/records/isg'),
    ('GET', '/admin/hr/records/egitim'), ('PUT', '/admin/hr/records/egitim'),
    # Doküman Yönetimi: tanımlar rolle; dosya yükleme, açma ve personel belgesi için dokuman.py ayrıca etkin görev yetkisi arar
    ('GET', '/admin/hr/records/dokuman'), ('PUT', '/admin/hr/records/dokuman'), ('GET', '/admin/hr/documents/<ident>'),
    ('PUT', '/admin/hr/documents/folder/<ident>'), ('PUT', '/admin/hr/documents/instruction/<ident>'),
    ('PUT', '/admin/hr/documents/personal/<ident>'), ('PATCH', '/admin/hr/documents/personal/<ident>'),
    ('PUT', '/admin/hr/documents/instruction/<ident>/remind'), ('PUT', '/admin/hr/documents/instruction/<ident>/review'), ('PUT', '/admin/hr/documents/instruction/<ident>/review-interval'), ('PUT', '/admin/hr/performance/remind'), ('PUT', '/admin/hr/safety/program/notify'),  # portal bildirimi
    # Dijital Talimatlar: tebliğ hazırlama ve onay (teblig.py)
    ('GET', '/admin/hr/notices'), ('GET', '/admin/hr/notices/<ident>'), ('PUT', '/admin/hr/notices/<ident>'), ('PATCH', '/admin/hr/notices/<ident>'), ('PUT', '/admin/hr/notices/<ident>/revision'),
    ('PATCH', '/admin/hr/notices/<ident>/decision'), ('PUT', '/admin/hr/notice-audience'), ('PUT', '/admin/hr/notice-types'), ('PUT', '/admin/hr/notice-library/<ident>'),
    ('PUT', '/admin/hr/notice-files/<ident>'), ('PUT', '/admin/hr/notice-files/<ident>/<int:sira>'), ('PUT', '/admin/hr/notice-settings'), ('PUT', '/admin/hr/notices/<ident>/remind'), ('PUT', '/admin/hr/notices/<ident>/questions/<soru>'), ('GET', '/admin/hr/notices/<ident>/files/<dosya_id>'),
    ('PUT', '/admin/hr/notice-series/<ident>'), ('PUT', '/admin/hr/notice-design'), ('PUT', '/admin/hr/notice-numbers'), ('PUT', '/admin/hr/notice-authority/<ident>'), ('GET', '/admin/hr/notice-sources'), ('PUT', '/admin/hr/notice-sources/<ident>'), ('GET', '/admin/hr/notice-sources/<ident>'), ('GET', '/admin/hr/notice-archive'), ('GET', '/admin/hr/notice-archive/<ident>'), ('GET', '/admin/hr/notice-archive/<ident>/files/<dosya_id>'),
    # İSG sağlık gözetimi: isg_saglik.py ayrıca sağlık yetkisi arar, her listeleme kayda geçer
    ('GET', '/admin/hr/safety/health'), ('PUT', '/admin/hr/safety/health/<ident>'), ('DELETE', '/admin/hr/safety/health/<ident>'), ('PUT', '/admin/hr/safety/health/<ident>/remind'),
    ('GET', '/admin/hr/learning'), ('PUT', '/admin/hr/people/<sub>/learning/<ident>'),
    # İzin, aile ve belge
    ('GET', '/admin/leave-requests'), ('PATCH', '/admin/leave-requests/<sub>/<ident>'),
    ('GET', '/admin/leave-overview'),  # İzin Takvimi: türler, tatiller, bakiyeler
    ('GET', '/admin/leave/<sub>'), ('PUT', '/admin/leave/<sub>'),
    ('PUT', '/admin/leave-requests/<sub>/<ident>'), ('PATCH', '/admin/leave-requests/<sub>/<ident>/deputy'),  # İK adına giriş, vekil
    ('PUT', '/admin/leave-types/<code>'), ('PATCH', '/admin/leave-types/<code>'), ('DELETE', '/admin/leave-types/<code>'), ('PATCH', '/admin/leave-type-order'),
    ('PUT', '/admin/leave-settings/<key>'),  # kıdem hakkı, devir, birim eşiği
    ('GET', '/admin/people/<sub>/family'), ('PUT', '/admin/people/<sub>/family/<ident>'),
    ('GET', '/admin/family-requests'), ('PATCH', '/admin/family-requests/<ident>'),
    ('GET', '/admin/contact-requests'), ('PATCH', '/admin/contact-requests/<ident>'),
    ('GET', '/admin/document-requests'), ('PATCH', '/admin/document-requests/<ident>'),
    # Vekalet kaydı (yetki devretmez), mesai ve vardiya tanımları, Benim Sayfam bileşenleri
    ('GET', '/admin/hr/delegations'), ('PUT', '/admin/hr/delegations/<ident>'), ('PATCH', '/admin/hr/delegations/<ident>'),
    ('GET', '/admin/hr/definitions'), ('GET', '/admin/hr/definitions/<kind>/log'), ('PUT', '/admin/hr/definitions/<kind>/<ident>'), ('DELETE', '/admin/hr/definitions/<kind>/<ident>'),
    # Raporlar: tarih aralıklı veri, çalıştırma kaydı ve hatırlatmalar. Puantaj verisi ayrıca puantör yetkisi arar (ik_rapor.py).
    ('GET', '/admin/hr/reports'), ('GET', '/admin/hr/reports/data/<source>'), ('PUT', '/admin/hr/reports/runs/<ident>'),
    # Benim Sayfam Yönetimi: duyuru, kart metinleri, konular; personelin görüşleri. Diğer içerik ve destek talepleri portal-admin'dedir.
    ('GET', '/admin/hr/page'), ('PUT', '/admin/hr/page/texts/<group>'), ('PUT', '/admin/hr/page/topics/<ident>'), ('DELETE', '/admin/hr/page/topics/<ident>'), ('POST', '/admin/hr/page/reset'),
    ('PUT', '/admin/hr/announcements/<ident>'), ('DELETE', '/admin/hr/announcements/<ident>'), ('GET', '/admin/feedback'), ('PATCH', '/admin/feedback/<ident>'),
    # Bildirimler: kişinin kendi okundu işareti ve tercihi
    ('PUT', '/admin/leave-notes/<ident>'),
    ('GET', '/admin/hr/reminders'), ('POST', '/admin/hr/reminders/read'), ('PUT', '/admin/hr/reminders/preferences'),
    # İşe Alım, İşe Başlatma, Oryantasyon
    ('GET', '/admin/recruitment'),
    ('PUT', '/admin/recruitment/definitions/<ident>'), ('PATCH', '/admin/recruitment/definitions/<ident>'), ('DELETE', '/admin/recruitment/definitions/<ident>'),
    ('PUT', '/admin/recruitment/positions/<ident>'), ('PATCH', '/admin/recruitment/positions/<ident>'), ('DELETE', '/admin/recruitment/positions/<ident>'),
    ('PUT', '/admin/recruitment/candidates/<ident>'), ('PATCH', '/admin/recruitment/candidates/<ident>'), ('DELETE', '/admin/recruitment/candidates/<ident>'),
    ('GET', '/admin/onboarding'), ('PUT', '/admin/onboarding/<sub>'), ('DELETE', '/admin/onboarding/<sub>'),
    # Giriş-Çıkış
    ('GET', '/admin/attendance'), ('GET', '/admin/attendance/<sub>/week/<first>'),
    ('PUT', '/admin/attendance/<tur>/<talep>/file/<ident>'), ('GET', '/admin/attendance/files/<ident>'),  # belge: etkin İK görev yetkisi de aranır
    ('PUT', '/admin/attendance/entries/<ident>'), ('PATCH', '/admin/attendance/entries/<ident>'),
    ('PUT', '/admin/attendance/corrections/<ident>'), ('PATCH', '/admin/attendance/corrections/<ident>'),
    ('PUT', '/admin/attendance/overtime/<ident>'), ('PATCH', '/admin/attendance/overtime/<ident>'),
    # Para ekranları: rol yetmez, para.py ayrıca etkin İK görev yetkisi ve kapsamı arar.
    ('GET', '/admin/para/borc'), ('PATCH', '/admin/para/borc'), ('GET', '/admin/para/borc/sinir/<sub>'), ('GET', '/admin/para/harcama'),
    ('PATCH', '/admin/para/harcama'), ('GET', '/admin/para/harcama/<ident>/belge/<alan>'), ('GET', '/admin/para/bordro'), ('PATCH', '/admin/para/bordro'),
    ('GET', '/admin/para/bordro/tutar'), ('GET', '/admin/para/butce'), ('PATCH', '/admin/para/butce'),
})


def izinli(method, rule, prefix):
    """rule: Flask'ın eşleştirdiği adres kuralı (istek yolu değil). Eşleşme yoksa ret."""
    return isinstance(rule, str) and rule.startswith(prefix + '/') and (method, rule[len(prefix):]) in IZINLI
