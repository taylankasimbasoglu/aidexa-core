# Build context = repository root:  docker build -f portal/Dockerfile -t <etiket> .
FROM python:3.12.16-slim-trixie
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY portal/requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt && pip check && pip freeze > /app/dependencies.lock
COPY --chmod=644 portal/app.py portal/portal_backend.py portal/security.py portal/envconfig.py portal/wsgi_secure.py portal/people_mount.py portal/mfa_policy.py portal/catalog.json portal/catalog.txt portal/portal.html portal/portal.css portal/portal.js portal/admin_backend.py portal/admin.html portal/admin.css portal/admin.js portal/index.html portal/ui.css portal/v10.css portal/aidexa-logo.png portal/favicon.png portal/favicon.ico portal/apple-touch-icon.png /app/
COPY --chmod=755 portal/assets/ /app/assets/
COPY --chmod=755 portal/vendor/ /app/vendor/
COPY --chmod=755 aidexa_people/ /app/aidexa_people/
EXPOSE 8080/tcp
USER 10001:10001
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "4", "--timeout", "40", "--worker-tmp-dir", "/tmp", "wsgi_secure:app"]
