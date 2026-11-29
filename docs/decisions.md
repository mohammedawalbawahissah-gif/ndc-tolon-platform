# Architecture decisions

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-11-29 | One repository: `frontend/` and `backend/` | One team; API and UI change together; deployed as two services |
| 2026-11-29 | Django 5.2 LTS | Security support to April 2028; plan the move to 6.2 LTS after April 2027 |
| 2026-11-29 | No Celery or Redis yet (departs from the handover stack) | Add when imports, large exports or retryable jobs need a queue |
| 2026-11-29 | Custom user model from the first migration | Django cannot easily swap it later |
| 2026-11-29 | One web origin; Next.js proxies `/api` | HttpOnly session cookies and CSRF without CORS |

| 2026-11-29 | Officers sign in with email or phone | Chosen by Wolbi Royal |
| 2026-11-29 | Password reset: an administrator issues a temporary password (48 hours, changed at first use) | Notifications are in-app only |
| 2026-11-29 | The Secretary approves sensitive roles | Membership and (later) export access |
| 2026-11-29 | IT Administrator and Secretary are also sensitive roles | Otherwise an administrator could grant themselves approval or account control |
| 2026-11-29 | Only a super administrator changes or resets accounts with sensitive access | A password reset must not bypass approval |

## Open
- Client to confirm the roles in `backend/apps/access/roles.py` against party documents.
- **Before any real membership data:** two-factor sign-in (not built yet), per-IP sign-in
  limits and the real client address in the audit trail (both need the deployment proxy).
- Known limit: an administrator who creates or resets an ordinary account knows its temporary
  password until the officer changes it. The approver should confirm the person before approving.
- Organizational assignments (who holds which position) arrive with leadership profiles.
- ESLint is held at 9, which the starter uses but ESLint no longer supports. Revisit when
  `eslint-config-next` works cleanly with a newer major.

## Rules
- No real membership records until the data-protection gates are met.
- No invented names, units, statements or Dagbani translations.
