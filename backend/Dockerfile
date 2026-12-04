FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
# Driver ODBC 18 da Microsoft + dependências Python; ferramentas de compilação saem no fim.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends curl gnupg2 ca-certificates gcc g++ unixodbc-dev; \
    curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg; \
    echo "deb [arch=amd64,arm64 signed-by=/usr/share/keyrings/microsoft-prod.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" > /etc/apt/sources.list.d/mssql-release.list; \
    apt-get update; \
    ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18; \
    pip install --no-cache-dir -r requirements.txt; \
    apt-get purge -y --auto-remove gcc g++ curl gnupg2; \
    rm -rf /var/lib/apt/lists/*

COPY . .
# Gera os arquivos estáticos do admin já no modo de produção (não precisa de banco).
RUN DJANGO_DEBUG=false DJANGO_SECRET_KEY=build-only FIELD_ENCRYPTION_KEY=build-only DJANGO_SSL_REDIRECT=false \
    python manage.py collectstatic --noinput

# Roda sem privilégios de administrador.
RUN useradd --create-home --uid 10001 app && mkdir -p /app/media && chown -R app:app /app/media
USER app

EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60", "--access-logfile", "-"]
