# Build context = repository root:  docker build -f portal/Dockerfile -t <etiket> .
FROM python:3.12.16-slim-trixie
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY portal/requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt && pip check && pip freeze > /app/dependencies.lock
COPY --chmod=644 portal/app.py portal/aidx_icons.py portal/portal_backend.py portal/security.py portal/envconfig.py portal/wsgi_secure.py portal/people_mount.py portal/mfa_policy.py portal/page_paths.py portal/studio_identity.py portal/catalog.json portal/catalog.txt portal/portal.html portal/portal.css portal/portal.js portal/studio-shell.js portal/admin_backend.py portal/admin.html portal/admin.css portal/admin.js portal/yetki.js portal/sifreli.js portal/index.html portal/ui.css portal/v10.css portal/aidexa-logo.png portal/favicon.png portal/favicon.ico portal/apple-touch-icon.png /app/
COPY --chmod=755 portal/assets/ /app/assets/
COPY --chmod=755 portal/vendor/ /app/vendor/
# KAR-051: sabit logo dosyalari
COPY --chmod=755 portal/marka/ /app/marka/
# EXA-74 (T-26): Belge Koçan Yönetimi modülü (66 ekran, motor, Inter yazı tipi); canlıda AIDEXA_BELGE_KOCAN_ACIK=1 ile açılır.
COPY --chmod=755 portal/belge_kocan/ /app/belge_kocan/
# EXA-114: Belge Kocan gercek kayitli ekranlar; canlida AIDEXA_BELGE_KOCAN_VERI_ACIK=1 ile acilir
COPY --chmod=755 portal/belge_stok/ /app/belge_stok/
# EXA-121: Insan Kaynaklari Yonetimi modulu (onaylanan prototip); canlida AIDEXA_IK_ACIK=1 ile acilir. Motor belge_kocan ile ortaktir.
COPY --chmod=755 portal/insan_kaynaklari/ /app/insan_kaynaklari/
COPY --chmod=755 aidexa_people/ /app/aidexa_people/
# EXA-117: ISG modulu sayfasi (/idari-isler/isg)
COPY --chmod=755 portal/isg_modulu/ /app/isg_modulu/
# EXA-130: Giyim Performans sayfasi
COPY --chmod=755 portal/giyim_performans/ /app/giyim_performans/
# EXA-151: Arsiv Yonetimi sayfasi; canlida AIDEXA_ARSIV_ACIK=1 ile acilir
COPY --chmod=755 portal/arsiv/ /app/arsiv/
# EXA-16: Dokumantasyon Yonetimi sayfasi (/kalite); canlida AIDEXA_DOKUMANTASYON_ACIK=1 ile acilir
COPY --chmod=755 portal/dokumantasyon/ /app/dokumantasyon/
# EXA-137: Sartli Bagis sayfasi; canlida AIDEXA_SARTLI_BAGIS_ACIK=1 ile acilir
COPY --chmod=755 portal/sartli_bagis/ /app/sartli_bagis/
# EXA-144: Arac ve Filo sayfasi
COPY --chmod=755 portal/filo/ /app/filo/
# DS-07 (EXA-64): sunucu tema dogrulamasi tek kaynaktan okur (izinli alanlar/kontrast ciftleri ve fabrika degerleri); yalniz okuma.
# Klasor izni 755 (x biti olmadan icerik okunamaz); dosyalar 644. Once klasor acilir, sonra dosyalar kopyalanir.
RUN install -d -m 755 /app/shared/design-system
COPY --chmod=644 shared/design-system/theme-color-validator.mjs shared/design-system/factory-tokens.json shared/design-system/surface-rules.json /app/shared/design-system/
# A-33: calisan surum (Yenilikler guncelleme bildirimi). Derleme argumani verilirse o (orn. commit sha7); verilmezse
# derlenen dosyalardan turetilen 'yapi-<7 hane>' parmak izi yazilir. Calisma aninda AIDEXA_APP_VERSION ortam degiskeni oncelikli.
ARG AIDEXA_VERSION=
RUN v="${AIDEXA_VERSION}"; if [ -z "$v" ]; then v="yapi-$(find /app -type f ! -name dependencies.lock ! -name VERSION -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -c1-7)"; fi; printf '%s' "$v" > /app/VERSION && chmod 644 /app/VERSION
EXPOSE 8080/tcp
USER 10001:10001
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "4", "--timeout", "40", "--worker-tmp-dir", "/tmp", "wsgi_secure:app"]
