# Officer guide

Draft for training. Check it against the screens during the first session.
The portal is at `<website>/portal`. It is in English. You only see what your role allows.

## Signing in

1. Sign in with your email or phone number and your password.
2. First time: you are asked to replace your temporary password (at least 12 characters).
3. Roles with sensitive access must set up two-step sign-in: install an authenticator app, open
   **Security**, scan the code, type the six digits and **save the recovery codes**.
4. You are signed out after 60 minutes without activity.

Forgotten password: ask an administrator, who gives you a temporary one (valid 48 hours).
Never share an account.

## Administrators

- **Add officer** under Organisation > Officers. Give the temporary password privately.
- **Give role** on the officer's page. Choose the role and, where asked, the Electoral Area or
  Branch. Sensitive roles wait for the Secretary under **Role approvals**.
- When someone leaves a position, remove their role the same day.
- **Reset two-step sign-in** for a lost phone, only after confirming who is asking.
- Electoral Areas, Branches and positions: official names only. Deactivate, never delete.

## Website editors and approvers

- **News and statements**: create the record, add the English wording, **Save wording**,
  **Send for review**. A different person approves it, then publishes it.
- Changing approved wording takes it off the website until it is approved again.
- Dagbani wording is entered separately and approved separately. Until then the Dagbani site
  shows the English text. Do not paste machine translation without a fluent reviewer.
- **Photos and videos**: describe each photo. Publish only with the consent of the people shown,
  and take extra care with children. Location data is removed from uploads.
- **Leadership profiles**: only confirmed people, with their consent. Enter the phone and email
  they agree to publish. Use **Add office** to set the position: this decides whether they appear
  under Constituency, Electoral Area or Branch Executives. Then **Publish profile**. The biography
  is wording, so it is approved separately. To remove someone who has left, set the office's end date.
- **Website messages**: answer by phone or email, then mark the message resolved. The platform
  sends nothing outside itself.

## Branch and Electoral Area officers

- **Monthly reports**: save a draft, then **Submit for review**. If it is returned, read the
  comment, correct it and submit again.
- **Meetings**, **Documents**, **Tasks** and **Notices** are under Work.
  Never upload a membership list as a document.

## Membership (only when switched on)

- Record a person only with their consent, after they have seen the privacy notice. Record how
  and when they agreed, and the notice version.
- Opening a member's record is logged.
- A withdrawal or removal request is acted on promptly: **withdraw consent** or **remove data**.
- Export only when there is no other way, give the true reason, keep the file off shared devices
  and delete it when the task is done.
- Import from CSV (technical officer): run `python manage.py import_members file.csv --officer
  <email>` to check, then add `--apply`. Delete the file afterwards.

## If something goes wrong

Lost device, shared password, a list sent to the wrong person, or anything unexpected on the
website: tell the Secretary and the IT Administrator at once. Do not try to hide or tidy it.
See `security.md`.

## Loading the executive list from a spreadsheet
For whoever runs the server. From `backend/`:

    python manage.py import_executives "list.xlsx" --dry-run
    python manage.py import_executives "list.xlsx" --publish

Only the S/N, NAME and POSITION columns are read. `--publish-phones` also reads CONTACT and puts
every number on the public profiles: use it only with each person's agreement. To remove one,
clear the public phone on that leader's profile in the portal. Without `--publish` the profiles are saved as
drafts. `--publish` shows them at once, without the usual second-person approval, and is recorded
in the activity log. Also: `--secretary-name`, `--secretary-photo`, `--secretary-bio` (a text
file) and `--end-others` (end constituency offices not in the list). Keep the spreadsheet out of
the project folder: it holds identity numbers and phone numbers.

## Loading branch executives
For whoever runs the server. The workbook has the sheets Electoral Areas, Branches and Officers.
From `backend/`:

    python manage.py import_branch_executives "branch-executives.xlsx" --dry-run
    python manage.py import_branch_executives "branch-executives.xlsx"

This saves everyone as an unpublished draft, without phone numbers. Electoral Areas with an empty
name are created inactive, so they stay off the website. Correct shortened branch names in the
workbook before the first run (afterwards, edit them in the portal). To publish, fill in every
Electoral Area name (or add `--without-area-names` to show officers by branch only; run the
loader again with the names when you have them), get approval, then add `--publish` (once: running it again also republishes
anyone since removed). `--publish-phones` puts numbers on the public profiles and needs each
person's agreement. Names already saved are never overwritten. Later changes of officers are made
in the portal. Keep the workbook out of the project folder: it holds phone numbers.

### Branch headshots
After the branch executives are loaded:

    python manage.py import_branch_photos "branch-photos.zip" --dry-run
    python manage.py import_branch_photos "branch-photos.zip"

Photos stay private while a profile is a draft. They are filed in a non-public album, which keeps
them out of the gallery: never show that album on the website. The loader's `--publish` shows each
photo with its profile. If you publish a profile in the portal instead, also show its photo in the
media library. Profiles that already have a photo are left alone. Keep the zip out of the project
folder.
