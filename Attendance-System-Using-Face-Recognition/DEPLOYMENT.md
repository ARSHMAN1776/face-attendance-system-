# Deployment Guide

This guide covers moving **FaceAtten** from local/demo mode to a real production
server that businesses can rely on.

> The app runs on SQLite + the Django dev server out of the box (great for demos
> and small single-office use). For anything client-facing, follow the steps below.

---

## 1. Configuration via `.env`

Copy the example file and fill in real values:

```bash
cd Attendance-System-Using-Face-Recognition
cp .env.example .env
```

Generate a strong secret key:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Set in `.env`:
- `DJANGO_SECRET_KEY` — the generated key (**also encrypts face data — keep it stable**)
- `DJANGO_DEBUG=False`
- `DJANGO_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com`

When `DJANGO_DEBUG=False`, production security (HTTPS redirect, secure cookies,
HSTS, XSS/nosniff, clickjacking protection) is enabled automatically.

---

## 2. Install dependencies

```bash
pip install -r requirements.txt -r requirements-prod.txt
```

This adds Gunicorn (WSGI server), psycopg2 (PostgreSQL driver), and WhiteNoise
(static file serving).

---

## 3. Use PostgreSQL (recommended for production)

Create a database, then set in `.env`:

```
DB_ENGINE=postgresql
DB_NAME=attendance
DB_USER=postgres
DB_PASSWORD=your-strong-password
DB_HOST=localhost
DB_PORT=5432
```

Apply migrations:

```bash
python manage.py migrate
```

---

## 4. Create your own admin account

**Do not ship the demo accounts.** Create a fresh superuser:

```bash
python manage.py createsuperuser
```

Then delete the demo users (`admin`, `Arshman12`, etc.) from the Django admin
or a shell.

---

## 5. Collect static files

```bash
python manage.py collectstatic --noinput
```

---

## 6. Run with Gunicorn

```bash
gunicorn attendance_system_facial_recognition.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 120
```

Put **Nginx** (or another reverse proxy) in front for HTTPS termination, then
point it at Gunicorn on port 8000.

---

## 7. HTTPS is required

Face capture uses the browser camera (`getUserMedia`), which **only works over
HTTPS** (or `localhost`). Use a free certificate from Let's Encrypt (Certbot).

---

## Important notes for biometric data

- Face embeddings are encrypted at rest with a key derived from `DJANGO_SECRET_KEY`.
  If you change the key, previously captured faces can no longer be decrypted and
  must be re-captured.
- Face data is legally **biometric data**. Depending on your region (GDPR, BIPA,
  etc.) you may be required to obtain explicit consent and publish a privacy
  policy before collecting it. Consult local regulations before deploying.
