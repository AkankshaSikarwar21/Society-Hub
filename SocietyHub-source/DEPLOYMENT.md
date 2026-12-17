# SocietyHub Deployment Preparation

This document describes deployment preparation only. It does not deploy or publish the application, and it does not choose or activate paid hosting.

## Development vs. production

The application uses environment variables from `DJANGO_ENV`:

- `DJANGO_ENV=development` is the default.
- `DJANGO_ENV=production` requires `DJANGO_SECRET_KEY`.
- Development defaults allow localhost, HTTP, and non-secure cookies.
- Production defaults enable HTTPS-oriented settings, but HTTPS settings can be overridden through environment variables during staged validation.

Copy `.env.example` locally as `.env` for shell-based local use. Never commit `.env` or real credentials.

## Secret key generation and storage

Generate a new secret key before production use:

Windows PowerShell:

```powershell
& .\venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Linux/macOS:

```bash
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```

Store the generated value only in the hosting platform's encrypted environment-variable or secrets manager. Do not place it in source, templates, shell scripts, screenshots, logs, or `.env.example`.

Set:

```text
DJANGO_ENV=production
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=<secret from a secrets manager>
```

## Domain and CSRF configuration

Replace placeholders only after the hosting domain is known. Do not invent or use example domains in production.

Set `DJANGO_ALLOWED_HOSTS` to the exact hostnames, for example:

```text
DJANGO_ALLOWED_HOSTS=community.example.com,app.example.com
```

Set `DJANGO_CSRF_TRUSTED_ORIGINS` to exact HTTPS origins:

```text
DJANGO_CSRF_TRUSTED_ORIGINS=https://community.example.com,https://app.example.com
```

Do not include a path, wildcard, or the `https://` protocol in `DJANGO_ALLOWED_HOSTS`. Include the protocol in `DJANGO_CSRF_TRUSTED_ORIGINS`.

## HTTPS and reverse proxy

Terminate HTTPS at a reverse proxy or hosting load balancer. The public listener should redirect HTTP to HTTPS. Forward requests to Django over a private or loopback connection, or over the hosting platform's internal network.

If the proxy sets `X-Forwarded-Proto: https`, set:

```text
DJANGO_SECURE_PROXY_SSL_HEADER=true
```

Only enable this when Django is reachable exclusively through a trusted proxy. If the proxy performs TLS and Django is directly reachable by clients, do not enable it without network controls.

Production environment values:

```text
DJANGO_SECURE_SSL_REDIRECT=true
DJANGO_SESSION_COOKIE_SECURE=true
DJANGO_CSRF_COOKIE_SECURE=true
```

Do not enable secure HTTPS-only cookies or redirect for a local HTTP server.

## HSTS configuration

Start with:

```text
DJANGO_SECURE_HSTS_SECONDS=0
DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=false
DJANGO_SECURE_HSTS_PRELOAD=false
```

After HTTPS and redirects are verified for the primary domain, a conservative sequence is:

1. Set a short HSTS max age, such as `300` seconds.
2. Monitor real HTTPS and redirect behavior.
3. Increase to `86400`, then `604800`, then `31536000` only after HTTPS is stable.
4. Enable `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=true` only when every subdomain supports HTTPS.
5. Enable `DJANGO_SECURE_HSTS_PRELOAD=true` only after organizational approval and domain preload-list readiness.

HSTS is browser-cached and difficult to reverse. Preload approval is an external browser-policy process.

## Email and SMTP

SMTP is not required unless email functionality is enabled.

For SMTP, set:

```text
DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
DJANGO_EMAIL_HOST=<smtp-host>
DJANGO_EMAIL_PORT=587
DJANGO_EMAIL_HOST_USER=<smtp-user>
DJANGO_EMAIL_HOST_PASSWORD=<smtp-password-in-secrets-manager>
DJANGO_EMAIL_USE_TLS=true
DJANGO_EMAIL_USE_SSL=false
DJANGO_DEFAULT_FROM_EMAIL=<verified-sender-address>
```

For local development, retain:

```text
DJANGO_EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

Do not store SMTP passwords in source, `.env.example`, command history, or logs.

## Static files

The settings define:

```text
STATIC_URL=/static/
STATIC_ROOT=<project>/staticfiles
```

At build or deployment time run:

```powershell
& .\venv\Scripts\python.exe manage.py collectstatic --noinput
```

The current local verification collected 159 static files without errors. The resulting `staticfiles/` directory is generated and must not be committed.

Configure the web server, reverse proxy, or CDN to serve `STATIC_ROOT` at `/static/`. On a platform that supports build artifacts, collect static files during each deployment build.

## Media files

No current model has a `FileField` or `ImageField`, so no private or public media upload path is active. `MEDIA_ROOT` is configured locally at `<project>/media/` and `MEDIA_URL=/media/`.

Before implementing uploads:

- Decide public versus private media access.
- Use allowlisted file types and validated file sizes.
- Use object storage or persistent hosting storage.
- Do not store private records or documents in public static storage.
- Generate signed or authenticated media URLs for private documents.
- Never use upload filenames as an authorization mechanism.
- Document retention and malware-scanning requirements.

## PostgreSQL migration plan

SQLite remains in use until a PostgreSQL plan is approved and implemented. Do not migrate automatically.

Before migration:

1. Choose and provision PostgreSQL infrastructure with the hosting organization.
2. Configure a database secrets variable outside source control.
3. Add a production database setting that supports PostgreSQL without changing development settings.
4. Create a complete backup of `db.sqlite3` and preserve migration history.
5. Run `python manage.py makemigrations --check --dry-run`.
6. Run `python manage.py migrate --plan` against a disposable copy or staging database.
7. Export or convert records only after testing constraints and text encodings.
8. Apply migrations in a maintenance window.
9. Import data into staging PostgreSQL and run all tests.
10. Reconcile counts for users, societies, flats, bills, payments, complaints, notices, facilities and bookings.
11. Verify foreign keys, unique constraints and indexes.
12. Configure rollback to the existing SQLite snapshot and migration state.
13. Perform DNS or application cutover only after staging approval.

The existing SQLite database must not be deleted or reset during preparation.

## Dependency scanning

Run:

```powershell
& .\venv\Scripts\python.exe -m pip install pip-audit
& .\venv\Scripts\pip-audit.exe -r requirements.txt
```

A scan was performed during preparation and found no known vulnerabilities in the direct requirements snapshot. Repeat the scan before deployment because vulnerability databases and dependency releases change over time.

## Hosting-platform instructions

A specific hosting platform was not selected. Use one of these safe deployment patterns:

### WSGI platform or container

1. Install dependencies from `requirements.txt`.
2. Set environment variables from `.env.example` placeholders.
3. Run migrations only after backup and staged validation.
4. Run `collectstatic --noinput`.
5. Start the WSGI server behind HTTPS using a platform-supported proxy or application load balancer.
6. Configure health checks against a public or internal HTTP route.
7. Configure logs and alerts without exposing secrets or tokens.

Suggested process command for a platform that supports processes:

```text
python manage.py migrate --noinput
python manage.py collectstatic --noinput
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
```

`gunicorn` is not currently in `requirements.txt`. Add it before using this command, or use the platform's approved WSGI server.

### VPS/reverse proxy

1. Keep Django bound to loopback or a private interface.
2. Use a supported reverse proxy such as nginx or Caddy.
3. Configure TLS certificates through the hosting provider or certificate manager.
4. Redirect HTTP to HTTPS.
5. Proxy application traffic to the WSGI process.
6. Proxy `/static/` to `STATIC_ROOT` or serve it through an object/CDN layer.
7. Configure firewall rules for SSH, HTTP and HTTPS only as needed.
8. Start and monitor Gunicorn or another approved WSGI process supervisor.

Before public deployment, the actual domain, TLS configuration and database infrastructure must be supplied and approved.

## Deployment verification

Run before deployment:

```powershell
& .\venv\Scripts\python.exe manage.py check
& .\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
& .\venv\Scripts\python.exe manage.py collectstatic --noinput
& .\venv\Scripts\python.exe manage.py test
& .\venv\Scripts\pip-audit.exe -r requirements.txt
```

For production environment validation, set real placeholder-free production variables in the deployment environment and run:

```powershell
& .\venv\Scripts\python.exe manage.py check --deploy
```

Do not run production checks with a real secret key in shell history or source control.

## Deployment readiness

No public deployment is authorized or performed by this preparation. Remaining blockers are infrastructure choices and real hosting values: domain, TLS termination, HSTS policy, email provider, media storage, PostgreSQL approval and hosting platform.

Render build command:

```text
pip install -r requirements.txt && python manage.py collectstatic --noinput
```

Render start command:

```text
gunicorn config.wsgi:application
```

Do not include `python manage.py migrate --noinput` in the build command. Apply migrations separately after PostgreSQL provisioning and migration approval.
