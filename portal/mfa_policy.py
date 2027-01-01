"""Rol bazli MFA politikasi (karar A-08): saf mantik, Flask/ag/DB bagimliligi yok.

Varsayilan: yalniz yonetici rolu (portal-admin) MFA ister; diger tum roller kapali.
portal-admin kilitlidir: yonetici ekranlari her zaman MFA (ACR) ister, bu kural politikadan bagimsizdir.
"""

import re
import time

from page_paths import PEOPLE_ADMIN_PATHS

# A-21 (guncel: oturum suresi karari, 16.12.2026): yonetici ekranlari icin MFA tazelik penceresi KAYAN penceredir.
# Tazelik = beklenen acr VE simdi - max(auth_time, admin_seen) <= pencere. Pencere yonetim panelinden ayarlanir
# (admin_reverify_idle_minutes); kayit yoksa varsayilan 120 dk. Kural aidexa_people/domain.py icinde de ayni sekilde
# bulunur (paket bagimsizligi icin); tests/test_admin_reverify.py iki kopyanin ayni davrandigini dogrular.
DEFAULT_IDLE_MINUTES = 120
MIN_IDLE_MINUTES = 15
MAX_IDLE_MINUTES = 480
ADMIN_MFA_MAX_AGE = DEFAULT_IDLE_MINUTES * 60  # varsayilan pencere (sn)

LOCKED_ON = frozenset({'portal-admin'})
DEFAULT_REQUIRED = frozenset({'portal-admin'})

PROCEED = 'proceed'   # giris devam eder
RETRY = 'retry'       # bir kez MFA ile yeniden kimlik dogrulama istenir
FAIL = 'fail'         # Keycloak MFA ACR dondurmedi: acik hata sayfasi


def effective_required(stored_required):
    """Kayitli 'zorunlu' roller kumesi + kilitli roller. Kayit yoksa varsayilan."""
    return frozenset(stored_required or ()) | LOCKED_ON


def stepup_decision(roles, token_acr, required_roles, expected_acr, attempt):
    """Giris sonrasi karar.

    roles          : dogrulanmis (introspect) kullanici rolleri
    token_acr      : dogrulanmis token'daki acr
    required_roles : MFA zorunlu roller (effective_required)
    expected_acr   : AIDEXA_ADMIN_ACR (orn. 'aidexa-mfa')
    attempt        : bu giris denemesinde MFA yukseltmesi kac kez istendi (dongu korumasi)
    """
    if not expected_acr:
        return FAIL  # yapilandirma eksik: kapali basarisiz
    needed = set(roles or ()) & set(required_roles)
    if not needed:
        return PROCEED
    if token_acr == expected_acr:
        return PROCEED
    return FAIL if attempt >= 1 else RETRY


def valid_idle_minutes(value):
    """Ayar degeri: bool olmayan tam sayi, MIN..MAX dakika."""
    return type(value) is int and MIN_IDLE_MINUTES <= value <= MAX_IDLE_MINUTES


def admin_fresh(auth_time, seen, now, max_age=ADMIN_MFA_MAX_AGE):
    """Kayan tazelik: auth_time sayi olmali (yoksa/gecersizse taze degil); seen (son basarili yonetici istegi) varsa
    ve sayiysa pencere max(auth_time, seen)'den olculur. Gelecekteki zaman (negatif yas) taze sayilmaz."""
    if type(auth_time) not in (int, float):
        return False
    last = max(auth_time, seen) if type(seen) in (int, float) else auth_time
    return 0 <= now - last <= max_age


# A-21: yeniden dogrulamaya izin verilen yonetici SAYFA yollari (API ve dosya istekleri degil).
_ADMIN_PAGES = PEOPLE_ADMIN_PATHS | {'/admin', '/giyim-yardimi/beden-olcu'}  # EXA-118: yönetici bütün temsilcilikleri görür; sayfa kapalıyken 404

# EXA-121: gerçek yönetici API'sine bağlı İnsan Kaynakları sayfaları. Yalnız yeniden doğrulama DÖNÜŞ yoludur;
# sayfa ve API yetkisi değişmez (insan_kaynaklari.BAGLI ile aynı olduğu testlidir).
HR_PAGES = frozenset({'/insan-kaynaklari/organizasyon-tanimlari', '/insan-kaynaklari/organizasyon-semasi',
                      '/insan-kaynaklari/organizasyon-semasi-tam-sayfa',
                      '/insan-kaynaklari/personel-listesi', '/insan-kaynaklari/yeni-personel', '/insan-kaynaklari/personel-karti',
                      '/insan-kaynaklari/izin-takvimi',
                      '/insan-kaynaklari/calisan-karnesi',
                      '/insan-kaynaklari/gorevler',
                      '/insan-kaynaklari/benim-sayfam',
                      '/insan-kaynaklari/ik-paneli', '/insan-kaynaklari/bildirimler',
                      '/insan-kaynaklari/raporlar', '/insan-kaynaklari/sistem-ayarlari',
                      '/insan-kaynaklari/vekalet', '/insan-kaynaklari/takvim-ve-mesai-tanimlari', '/insan-kaynaklari/benim-sayfam-yonetimi',
                      '/insan-kaynaklari/performans', '/insan-kaynaklari/zimmet-paneli',
                      '/insan-kaynaklari/isg-ve-uyum', '/insan-kaynaklari/df-egitim-akademisi',
                      '/insan-kaynaklari/ise-alim', '/insan-kaynaklari/ise-baslatma', '/insan-kaynaklari/oryantasyon-takibi', '/insan-kaynaklari/giris-cikis',
                      '/insan-kaynaklari/personel-borclari', '/insan-kaynaklari/harcama-ve-avans', '/insan-kaynaklari/bordro-ve-puantaj', '/insan-kaynaklari/ik-butcesi',
                      '/insan-kaynaklari/dokuman-yonetimi', '/insan-kaynaklari/dijital-talimatlar'})


def admin_page_path(path):
    """True yalniz izin listesindeki yonetici sayfa yolu icin (sorgu/parca/ek dizin yok)."""
    return isinstance(path, str) and path in _ADMIN_PAGES


# EXA-144: araç karekodu ve telefondaki görev formu giriş yaptıktan sonra aynı araca döner. Yalnız bu iki biçim kabul edilir.
_FILO = re.compile(r'/filo(?:\?telefon=\d{0,9})?', re.ASCII)


def filo_donus(value):
    return value if isinstance(value, str) and _FILO.fullmatch(value) else '/filo'


def safe_admin_next(value):
    """Yeniden dogrulama sonrasi donulecek yol: ayni kaynak, '/' ile baslar, '//' yok, izin listesinde."""
    if not isinstance(value, str) or not value.startswith('/') or value.startswith('//'):
        return None
    return value if admin_page_path(value) or value in HR_PAGES or _FILO.fullmatch(value) else None


def admin_claims_state(claims, expected_acr, sub, now=None, seen=None, max_age=ADMIN_MFA_MAX_AGE):
    """Yonetici talepleri (introspection) durumu: 'ok' | 'reverify' | 'deny'.

    'reverify': token aktif ve dogru kullanici, ama acr beklenen degil veya auth_time yok veya son islemden (admin_seen / auth_time) bu yana max_age asildi.
    'deny': yapilandirma yok, token aktif degil veya kullanici uyusmuyor (yeniden dogrulama cozmez).
    """
    now = time.time() if now is None else now
    if not expected_acr or not isinstance(claims, dict) or claims.get('active') is not True:
        return 'deny'
    if not isinstance(sub, str) or not sub or claims.get('sub') != sub:
        return 'deny'
    fresh = admin_fresh(claims.get('auth_time'), seen, now, max_age)
    return 'ok' if claims.get('acr') == expected_acr and fresh else 'reverify'
