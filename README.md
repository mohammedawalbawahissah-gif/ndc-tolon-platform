# NDC Tolon Digital Platform

Developed by Wolbi Royal. Status: Milestone 1 (sign-in, roles, organization, audit) with officer and role screens.

- `backend/` Django 5.2 + Django REST Framework + PostgreSQL
- `frontend/` Next.js + TypeScript + Tailwind CSS
- `docs/` decisions and the API schema (`openapi.yaml`)

After changing the API: `python manage.py spectacular --file ..\docs\openapi.yaml`, then
`npm run api:types` in `frontend/`.

## Needs
Git, Python 3.12 or later, Node.js 22 LTS, PostgreSQL 16 or later.

## Run (two terminals, Windows CMD)

Backend, after first-time setup:

    cd backend
    .venv\Scripts\activate
    python manage.py runserver

Frontend:

    cd frontend
    npm run dev

Public site: http://localhost:3000 · Portal: http://localhost:3000/portal · API docs: http://localhost:8000/api/docs/

## First-time setup

    cd backend
    py -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements/dev.txt
    createdb -U postgres -h localhost ndc_tolon
    python scripts\init_env.py
    python manage.py migrate
    python manage.py sync_roles
    python manage.py create_admin

    cd ..\frontend
    npm ci

## Checks

    cd backend  &&  python manage.py test  &&  ruff check .
    cd frontend &&  npm run lint  &&  npm run typecheck  &&  npm run build
