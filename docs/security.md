# Security and data protection

## What is in place

- Server-side permissions on every protected endpoint, limited to the officer's own
  Electoral Area or Branch. Records outside it answer "not found".
- Membership access only through separately approved roles; export is a further role.
- Session cookies that scripts cannot read, CSRF protection, 60-minute inactivity limit.
- Argon2 password hashing, account lockout, 48-hour temporary passwords.
- Two-step sign-in (authenticator app and recovery codes), required in production for super
  administrators and sensitive roles.
- Birth year, phone and party card number encrypted in the database.
- Files kept private and served only after checks; images re-encoded to remove location data.
- Activity log of sensitive actions. Search terms are left out of the API access log.
- Public forms rate-limited.

## Known limits (accept or fix before launch)

1. **No independent security review has been done.**
2. Member search terms are sent in the web address, so hosting and proxy logs may keep them.
3. Communications Officer is not a sensitive role, yet reads website messages, event
   registrations and internal documents.
4. An administrator who creates or resets an ordinary account knows its temporary password
   until the officer changes it.
5. Lockout is per account. There is no per-address sign-in limit until the proxy chain is
   confirmed (`TRUSTED_PROXY_COUNT`).
6. Whoever holds the password at first sign-in can enrol two-step sign-in.
7. Encryption covers three fields. Names and other details rely on access control and the
   host's protection.
8. Uploaded documents are checked by type and size, not scanned for viruses.

## Before any real membership record (client decisions)

- [ ] Data controller named; registration with the Data Protection Commission confirmed
- [ ] Legal advice on processing political opinion (special personal data under Act 843)
- [ ] Privacy notice and consent wording approved, with a version number
- [ ] Hosting country declared; written processor agreement with Wolbi Royal
- [ ] Minimum age and retention periods approved
- [ ] Membership officers named, trained, with two-step sign-in
- [ ] Backup restore tested; independent security review done

Only then set `MEMBERSHIP_MODE=live` on a database that never held test records.

## If there is an incident

1. Contain: disable the account, revoke the role, take the page down or stop the service.
2. Preserve: note the time, keep the activity log and host logs. Do not delete evidence.
3. Rotate exposed secrets. For the field key, set `FIELD_ENCRYPTION_KEY=new,old`
   (old values stay readable). Do not change `BLIND_INDEX_KEY` without rebuilding the index.
4. Tell the Secretary. Act 843 can require notifying the Data Protection Commission and the
   people affected: get legal advice without delay.
5. Record what happened and what was changed.
