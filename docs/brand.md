# Brand identity (proposal, awaiting client approval)

## Idea
The party's colours blended into soft gradients, with local photographs leading the home page.

## Colours
The party constitution names black, red, white and green. It gives no exact shades; these are our
choice. Replace them if the party supplies official values.

| Colour | Value | Used for |
| --- | --- | --- |
| Red | `#CE1126` | Home panel, buttons, current menu item |
| Green | `#006B3F` | Page title bands, events |
| Black | `#000000` | Menu, footer |
| White | `#FFFFFF` | Page background |
| Mist | `#F2F4F1` | Cards |

White text on red, green or black is readable; do not put red text on green or black.

## Type
Noto Sans, one family: narrow and heavy for headings, normal for reading. It has the Dagbani
letters ɛ ɔ ŋ ɣ ʒ, which many display fonts lack. It is served from the site, not a third party.

## Marks
- The mark is the party's umbrella logo, **from the official file only**. Save it as
  `frontend/public/brand/logo.png` (or `.svg`, `.webp`, `.jpg`) and restart or redeploy. It then
  appears in the header, home page, footer, portal, sign-in page and browser tab. A square file of
  at least 512 pixels with a transparent background works best.
- The current file was supplied by the client. It has only been trimmed and resized.
- No box is drawn behind the logo. On the black footer it has a thin light outline so that its
  black parts stay visible.
- Excel and PDF exports do not carry the logo.

## Home page slideshow
It shows the welcome, then up to three upcoming or ongoing published events (with the event's
cover picture if it has one), then any further photographs.

To add photographs, put `.jpg`, `.png` or `.webp` files in `frontend/public/images/hero/` and
restart or redeploy. They show in file-name order; the first is behind the welcome. Landscape
pictures about 2000 pixels wide, under 600 KB, work best.

`village-from-above.jpg` was supplied by the client on 29 November 2026. **Confirm before
launch**, for it and every later picture: where it was taken, who took it, permission to use it
and any credit line.

## Words and pictures
- Home headline: the party motto, "Unity, Stability and Development" (from the 2014 party
  constitution; confirm it is current).
- The woven panel on the home page holds the place of a photograph. Use approved local
  photographs with consent.

## Gradients
The woven stripe pattern was replaced by gradients on 29 November 2026, at the client's request.
They are defined in `frontend/src/app/globals.css`.
