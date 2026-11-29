# Architecture decisions

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-11-29 | One repository: `frontend/` and `backend/` | One team; API and UI change together; deployed as two services |
| 2026-11-29 | Django 5.2 LTS | Security support to April 2028; plan the move to 6.2 LTS after April 2027 |
| 2026-11-29 | No Celery or Redis yet (departs from the handover stack) | Add when imports, large exports or retryable jobs need a queue |
| 2026-11-29 | Custom user model from the first migration | Django cannot easily swap it later |
| 2026-11-29 | One web origin; Next.js proxies `/api` | HttpOnly session cookies and CSRF without CORS |

## Open
- Login identifier: email or phone (needed for Milestone 1).
- Password reset method, given notifications are in-app only.
- Roles and who approves sensitive role grants.
- ESLint is held at 9, which the starter uses but ESLint no longer supports. Revisit when
  `eslint-config-next` works cleanly with a newer major.

## Rules
- No real membership records until the data-protection gates are met.
- No invented names, units, statements or Dagbani translations.
