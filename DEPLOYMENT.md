# Production deployment checklist

1. Create a virtualenv and install `requirements.txt`.
2. Copy `.env.example` outside the repository as `/srv/pile-parvaneh/.env`, replace every secret/example value and keep it readable only by the service account.
3. Create PostgreSQL database/user, then run:
   - `python manage.py migrate`
   - `python manage.py sync_roles`
   - `python manage.py collectstatic --noinput`
   - `python manage.py check --deploy`
4. Run the test suite against PostgreSQL before the first production start: `python manage.py test`.
5. Install/adjust the sample Gunicorn systemd unit and both timer units in `deploy/systemd/`, then enable the service and timers.
6. Install/adjust `deploy/nginx/pile-parvaneh.conf`, configure TLS, and verify `/health/` returns HTTP 200.
7. Configure SMTP and Bale credentials and use their in-app test actions before opening access to users.
8. Schedule `deploy/scripts/backup.sh` daily and test restoring both the PostgreSQL dump and media archive.

The production settings refuse to start without `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and PostgreSQL configuration when `DJANGO_ENV=production`.

## Docker Compose

برای اجرای یک‌دست و بدون نصب مستقیم PostgreSQL/Gunicorn روی میزبان، فایل‌های Docker پروژه نیز آماده هستند. راهنمای `DOCKER.md` را ببینید. اجرای محلی کامل با یک فرمان انجام می‌شود:

```bash
docker compose up -d --build
```

در این حالت `migrate`، `sync_roles` و `collectstatic` داخل کانتینر اجرا می‌شوند و static/media/database روی Docker named volume قرار می‌گیرند.
