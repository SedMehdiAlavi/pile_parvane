# اجرای پروژه با Docker

## اجرای معمولی روی سیستم محلی

پروژه فایل `.env` را می‌خواند. اگر قبلاً `.env.example` را به `.env` تبدیل کرده‌اید، کافی است از ریشه پروژه اجرا کنید:

```bash
docker compose up -d --build
```

سپس برنامه در این آدرس در دسترس است:

```text
http://localhost:8000
```

`APP_PORT` در `.env` می‌تواند پورت را تغییر دهد.

## چه چیزهایی خودکار اجرا می‌شوند؟

هنگام بالا آمدن سرویس وب، داخل کانتینر به‌ترتیب این فرمان‌ها اجرا می‌شوند:

```text
python manage.py migrate --noinput
python manage.py sync_roles
python manage.py collectstatic --noinput
```

`collectstatic` داخل Docker و روی named volume اجرا می‌شود؛ بنابراین پوشه `staticfiles/` روی سیستم میزبان ساخته نمی‌شود.

Compose این سرویس‌ها را بالا می‌آورد:

- `db`: PostgreSQL
- `web`: Django + Gunicorn
- `nginx`: ورودی HTTP و سرو فایل‌های static/media
- `scheduler-messages`: پیام‌های زمان‌بندی‌شده و یادآوری‌ها
- `scheduler-reports`: گزارش‌های زمان‌بندی‌شده

داده‌های PostgreSQL، staticهای جمع‌آوری‌شده و media داخل Docker named volume نگه‌داری می‌شوند و داخل پوشه پروژه ایجاد نمی‌شوند.

## فرمان‌های پرکاربرد

مشاهده وضعیت:

```bash
docker compose ps
```

مشاهده لاگ‌ها:

```bash
docker compose logs -f
```

خاموش‌کردن:

```bash
docker compose down
```

خاموش‌کردن و حذف تمام داده‌های Docker پروژه، شامل دیتابیس و media:

```bash
docker compose down -v
```

**هشدار:** گزینه `-v` داده‌های PostgreSQL و فایل‌های آپلودشده را حذف می‌کند.

اجرای فرمان Django داخل کانتینر:

```bash
docker compose exec web python manage.py <command>
```

مثلاً ساخت superuser:

```bash
docker compose exec web python manage.py createsuperuser
```

یا اجرای تست‌ها:

```bash
docker compose exec web python manage.py test
```

## تنظیمات `.env`

برای اجرای محلی، `compose.yaml` به‌طور پیش‌فرض HTTPS/HSTS را غیرفعال می‌کند و `localhost` را به hostهای مجاز اضافه می‌کند؛ بنابراین `.env` تولیدشده از `.env.example` بدون نیاز به تغییر این گزینه‌ها قابل استفاده است.

مقادیر PostgreSQL، SMTP و Bale همچنان از `.env` خوانده می‌شوند. داخل کانتینر، `POSTGRES_HOST` به‌طور خودکار روی سرویس `db` قرار می‌گیرد؛ مقدار `POSTGRES_HOST=127.0.0.1` داخل `.env` لازم نیست تغییر کند.

برای استفاده Docker در production، گزینه‌های `DOCKER_*` را متناسب با HTTPS و reverse proxy واقعی تنظیم کنید و secret/passwordهای نمونه را حتماً تغییر دهید.

## نکته درباره دیتابیس قبلی

Docker Compose از PostgreSQL داخل volume اختصاصی استفاده می‌کند. اگر قبلاً داده واقعی داخل `db.sqlite3` یا PostgreSQL دیگری دارید، آن داده‌ها به‌طور خودکار وارد دیتابیس Docker نمی‌شوند و باید migration/import داده جداگانه انجام شود.
