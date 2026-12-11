FROM python:3.12.16-slim-trixie
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt && pip check && pip freeze > /app/dependencies.lock
COPY --chmod=644 app.py envconfig.py portal_backend.py security.py wsgi_secure.py catalog.json catalog.txt portal.html portal.css portal.js admin_backend.py admin.html admin.css admin.js index.html ui.css aidexa-logo.png favicon.png favicon.ico apple-touch-icon.png /app/
COPY --chmod=755 assets/ /app/assets/
EXPOSE 8080/tcp
USER 10001:10001
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "4", "--timeout", "40", "--worker-tmp-dir", "/tmp", "wsgi_secure:app"]
