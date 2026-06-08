# Python CRM

A SaaS-oriented CRM starter built with Django, Django REST Framework, React, PostgreSQL, Redis, Celery, and Docker.

## What is included

- Django + DRF backend with organization-scoped CRM data and initial migrations
- Role-aware tenant guards that reject invalid org headers and cross-org record linking
- Token auth, profile endpoint, team endpoint, and password change endpoint
- CRUD APIs for companies, contacts, leads, deals, tasks, notes, activities, and dashboard metrics
- Lead conversion workflow that creates linked contact, company, and deal records
- React SPA with dashboard, pipeline board, CRUD forms, list management, and workflow screens
- Django admin registrations and a `/health/` endpoint for deployment checks
- Local dev Docker Compose and separate production Compose + Nginx path
- Demo seed command and backend test coverage for key SaaS boundaries

## Local development

1. Copy `.env.example` to `.env`.
2. From `backend`, run `python manage.py migrate`.
3. Seed demo data with `python manage.py seed_demo`.
4. Start the backend with `python manage.py runserver 8001`.
5. From `frontend`, run `npm install` and `npm run dev`.
6. Open `http://localhost:5173` and sign in with `admin` / `admin123`.

## Production container path

1. Set `DJANGO_ENV=prod` in `.env`.
2. Configure production values for `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and Postgres credentials.
3. Build and start with:

```powershell
docker compose -f docker-compose.prod.yml up --build
```

4. Health check:

```text
GET /health/
```

## Key capabilities

- Dashboard counts, pipeline stages, and recent activity
- Company, contact, lead, deal, task, and note CRUD
- Lead-to-deal conversion
- Organization-scoped list/detail actions with auth token + org header
- Team roster endpoint for assignment workflows
- Password change endpoint at `/api/v1/auth/change-password/`
- SMTP-backed portal invite emails when email settings are configured
- Admin panel access at `/admin/`

## Real SMTP invite delivery

Set these values in `.env` for a real SMTP provider:

```env
DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
DJANGO_EMAIL_HOST=smtp.your-provider.com
DJANGO_EMAIL_PORT=587
DJANGO_EMAIL_HOST_USER=your-user@example.com
DJANGO_EMAIL_HOST_PASSWORD=your-app-password
DJANGO_EMAIL_USE_TLS=1
DJANGO_EMAIL_USE_SSL=0
DJANGO_DEFAULT_FROM_EMAIL=CRM <your-user@example.com>
FRONTEND_BASE_URL=https://your-frontend-domain.com
```

Restart the backend after updating `.env`. New invites and resend actions will then email the signup link directly to the invited inbox.

## Useful commands

```powershell
cd D:\CRM-nkthakur\backend
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 8001
python -m pytest
python manage.py check
```

```powershell
cd D:\CRM-nkthakur\frontend
npm run dev
npm run build
```
