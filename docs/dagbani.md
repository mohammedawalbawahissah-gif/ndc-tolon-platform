# Dagbani wording

## Where it stands
Only a few menu and button words are filled in. They come from volunteer translations of
Wikipedia's software (MediaWiki and its extensions, translatewiki.net), made for that software,
so **a fluent Dagbani speaker must check each one in this site's context**. For example, "Home"
uses the wording for Wikipedia's "Main page". Nothing was machine-translated. Everything else
shows in English on the Dagbani site.

## For the translator
1. Open `docs/dagbani-translations.csv` in Excel.
2. Fill the **dagbani** column. Correct existing entries where needed.
3. Put **approved** in the **status** column and your name in **reviewer**.
4. To type ɛ ɔ ŋ ɣ ʒ, use a Dagbani or Ghanaian-languages keyboard.
5. Save as **CSV UTF-8 (Comma delimited)**. Any other CSV type destroys these letters.

## For the developer
    cd frontend
    npm run i18n:dag                 (show everything filled in, for review)
    npm run i18n:dag -- --approved   (before launch: approved rows only)

This updates the sheet with any new English strings and rewrites `src/i18n/dag.ts`.
Commit both files.

## What the sheet does not cover
News, events, pages and biographies are translated in the portal: open the record, choose
Dagbani, and have a second person approve it. The notice above the Dagbani site is in English
and is in `app/[locale]/(public)/layout.tsx`.
