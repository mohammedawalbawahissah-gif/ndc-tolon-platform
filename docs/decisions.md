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
| 2026-11-29 | Cloudflare R2 for files (Railway volume as the alternative), always served by Django | Architecture proposal; one place for access checks |
| 2026-11-29 | Two-step sign-in with an authenticator app | Required for sensitive access in production |
| 2026-11-29 | Backend deployed from a Dockerfile; no `railway.json` | Predictable build; Railway deprecated its config file |

## Assumed, awaiting client approval
- Changing published wording takes it offline until it is approved again.
- Writers cannot approve their own wording (events are the exception).
- Executives see members only with a separately approved membership access role. This is
  stricter than the architecture proposal.
- Export is a separate role. Minimum member age 18. No retention periods set.
- Membership is off in production. Two-step sign-in is mandatory for sensitive roles.
- Member fields are kept to a minimum. Counts under 10 are hidden in summaries.
- Branch and Area officers do not see constituency-wide meetings or documents.

## Open
- Client to confirm the roles in `backend/apps/access/roles.py` against party documents.
- Data ownership, Act 843 registration and notice, privacy text.
- Official units, names and content; Dagbani wording and reviewer; branding, logo and maps.
- Domain and hosting accounts; training; sign-off.
- Known security limits are listed in [security.md](security.md).
- ESLint is held at 9, which the starter uses but ESLint no longer supports. Revisit when
  `eslint-config-next` works cleanly with a newer major.

## Rules
- No real membership records until the data-protection gates are met.
- No invented names, units, statements or Dagbani translations.
