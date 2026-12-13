# API image. Railway builds this automatically when the service root directory is backend/.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod

WORKDIR /app
COPY requirements/ requirements/
RUN pip install --no-cache-dir -r requirements/prod.txt
COPY . .
# Collects the admin's stylesheets. The test settings need no secrets; the address is never used.
RUN DATABASE_URL=postgresql://build@localhost/build python manage.py collectstatic --noinput --settings=config.settings.test

RUN useradd --system --uid 10001 app
USER app

# The access log records the path only: query strings can contain names being searched for.
CMD ["sh", "-c", "exec gunicorn config.wsgi:application --bind [::]:${PORT:-8000} --workers 2 --threads 8 --timeout 60 --access-logfile - --access-logformat '%(t)s %(m)s %(U)s %(s)s %(L)ss'"]
