# Deployment (Railway + Cloudflare R2)

Not yet carried out. The production settings were run locally against a stand-in for R2.
The container file and the Railway steps below have **not** been run, so expect to adjust
them on the first deployment. Do it on a staging project first.

Railway has deprecated `railway.json`, so the settings are entered in its dashboard.

## 0. Before you start

- The constituency should own the Railway, Cloudflare, GitHub and domain accounts.
- Declare where data is hosted (Data Protection Act, 2012 (Act 843): see `security.md`).
- Run `python scripts/new_keys.py` in `backend/`. Save all four values in a password manager.
  **If `FIELD_ENCRYPTION_KEY` is lost, encrypted membership fields cannot be recovered.**

## 1. File storage (Cloudflare R2)

1. Create a bucket. Leave public access **off**; Django serves every file after its own checks.
2. Create an API token limited to that bucket (object read and write).
3. Note the account's S3 endpoint, access key ID and secret.

A Railway volume also works: mount it at `/data`, set `DJANGO_MEDIA_ROOT=/data/media` instead of
the `R2_*` variables, and set `RAILWAY_RUN_UID=0` so the container can write to it.

## 2. Database

Add PostgreSQL to the Railway project and switch on its backups.

## 3. API service

New service from the GitHub repository. Settings:

| Setting | Value |
| --- | --- |
| Root directory | `backend` (Railway then uses `backend/Dockerfile`) |
| Pre-deploy command | `sh -c "python manage.py migrate --noinput && python manage.py sync_roles"` |
| Healthcheck path | `/api/v1/public/health/` |

Variables:

| Variable | Value |
| --- | --- |
| `DJANGO_SETTINGS_MODULE` | `config.settings.prod` |
| `DATABASE_URL` | reference to the PostgreSQL service |
| `DJANGO_SECRET_KEY` | from `new_keys.py` |
| `FIELD_ENCRYPTION_KEY` | from `new_keys.py` |
| `BLIND_INDEX_KEY` | from `new_keys.py` (never change it once members exist) |
| `DJANGO_ALLOWED_HOSTS` | the API's domain, plus `healthcheck.railway.app` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | the **website** address, e.g. `https://www.example.org` |
| `R2_BUCKET`, `R2_ENDPOINT_URL`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | from step 1 |
| `MEMBERSHIP_MODE` | `off` |

Optional: `REQUIRE_TWO_FACTOR` (default `true`), `DJANGO_SSL_REDIRECT` (default `true`),
`DJANGO_HSTS_SECONDS` (default 3600), `MEMBERSHIP_MINIMUM_AGE` (18),
`RETENTION_MEMBERS_MONTHS`, `RETENTION_ENQUIRIES_MONTHS`, `RETENTION_REGISTRATIONS_MONTHS`
(0: nothing is removed). Leave `TRUSTED_PROXY_COUNT` unset until step 7.

Give the service a public domain.

## 4. Website service

Second service from the same repository.

| Setting | Value |
| --- | --- |
| Root directory | `frontend` |
| Build command | `npm run build` |
| Start command | `npm run start` |
| Variable `BACKEND_URL` | the API address, e.g. `https://api.example.org` (no slash at the end) |

`BACKEND_URL` is read **when the site is built**. After changing it, redeploy.
Attach the public domain here, and make sure `DJANGO_CSRF_TRUSTED_ORIGINS` matches it exactly.

Before launch, run `npm run i18n:dag -- --approved` on your computer and commit the result, so
that no unchecked Dagbani goes live (see `dagbani.md`). The draft notice on
the Dagbani pages disappears by itself once everything shown is approved.

## 5. Daily job

Third service from the same repository, root directory `backend`, with the same variables as the
API. Cron schedule `15 6 * * *` (UTC is Ghana time). Start command:

    sh -c "python manage.py send_reminders && python manage.py clearsessions && python manage.py apply_retention"

`apply_retention` only reports. Add `--apply` after the client approves retention periods.

## 6. First administrator

Open a shell in the API service (`railway ssh` with the Railway CLI), then:

    python manage.py create_admin

Sign in at `/portal` and set up two-step sign-in. Create a second super administrator, held by a
different person, so that one lost phone does not lock everyone out.

## 7. Checks after deploying

- [ ] `https://<website>/api/v1/public/health/` shows `{"status": "ok"}`
- [ ] `/en` and `/dag` load; `/api/docs/` does not exist, and `/django-admin/` exists only if
      `DJANGO_ADMIN_ENABLED=true` (on the `api` address; super administrators with two-step sign-in)
- [ ] Sign in, two-step setup, sign out, sign in with a code
- [ ] Upload a photo, publish it, see it in the gallery, redeploy, see it still there
- [ ] Upload a document close to 10 MB
- [ ] Send a test message from the contact page and find it in the portal
- [ ] Take a backup and restore it into an empty database (`backups.md`)
- [ ] Per-visitor rate limits: all visitors currently share one limit. Setting
      `TRUSTED_PROXY_COUNT` needs the real `X-Forwarded-For` chain to be inspected first;
      a wrong number lets visitors fake their address.

## Rolling back

Redeploy the previous deployment in Railway. Migrations are not reversed automatically: restore
a backup if a migration changed data.

## Speed

- The website keeps anonymous public data for 30 seconds (`apiGetPublic` in
  `frontend/src/lib/api/server.ts`). An approval or removal made in the portal therefore appears
  within about 30 seconds. If the API is failing, a copy up to 5 minutes old is shown instead.
  Portal pages are never kept.
- Public photos may be kept by a visitor's browser for one hour.
- The API runs 2 workers with 8 threads each, so slow photo downloads do not hold up pages.
- Put `web`, `api` and `Postgres` in the same Railway region.

## Django admin (optional)

Set `DJANGO_ADMIN_ENABLED=true` on `api`, then open `<api address>/django-admin/`. It can manage
every table, for super administrators only, with two-step sign-in. It skips the portal's approval
steps; changes made there are written to the audit log. The audit log itself is read-only, and
membership records cannot be added or edited while `MEMBERSHIP_MODE=off`. Roles are reset from
`apps/access/roles.py` by `sync_roles` on every deploy.
