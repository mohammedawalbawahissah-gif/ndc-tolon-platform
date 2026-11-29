# Dagbani wording

## Where it stands
Every string has Dagbani wording, but **it is a draft that no Dagbani speaker has approved**.
Most of it was machine-translated by an AI that is not reliable in Dagbani; a few words come from
volunteer translations of Wikipedia's software. The **status** column says which is which, and
`machine draft - check carefully` marks the weakest, including the party motto and the consent
and privacy sentences. Do not launch with unchecked wording.

Dates, month names and error messages from the server stay in English, as does the portal.

## For the translator
1. Open `docs/dagbani-translations.csv` in Excel.
2. Fill the **dagbani** column. Correct existing entries where needed.
3. Put **approved** in the **status** column and your name in **reviewer**.
4. To type ɛ ɔ ŋ ɣ ʒ, use a Dagbani or Ghanaian-languages keyboard.
5. Save as **CSV UTF-8 (Comma delimited)**. Any other CSV type destroys these letters.

## For the developer
    cd frontend
    npm run i18n:dag                 (show everything filled in, drafts too, for review)
    npm run i18n:dag -- --approved   (before launch: approved rows only)

This updates the sheet with any new English strings and rewrites `src/i18n/dag.ts`.
Commit both files.

## What the sheet does not cover
News, events, pages and biographies are translated in the portal: open the record, choose
Dagbani, and have a second person approve it. The notice above the Dagbani site is in English
and is in `app/[locale]/(public)/layout.tsx`.
