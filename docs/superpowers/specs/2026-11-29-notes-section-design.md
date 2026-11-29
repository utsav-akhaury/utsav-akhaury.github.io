# Notes section — design

Date: 2026-11-29 · Status: approved (user supplied the first topic's caption and alt text as the go-ahead)

## Intent

A new **Notes** section on the site for music-knowledge carousels (Canva, 4:5, the same ones posted on Instagram). Each topic is one swipeable set of slides, and topics accumulate over time like a blog. Adding a topic has to be as easy as posting a PDF on LinkedIn: export the PDF, drop it in, push.

## Goals

- Add a topic with one PDF and one tiny text file. No manual image exporting, resizing, or renaming.
- Fast on phones: visitors load small images, one slide at a time as they swipe.
- Looks like the rest of the site (light/dark mode, fonts), not like an embedded Instagram/Canva widget.
- Each slide can carry alt text (written by the user) for screen readers and Google.

## Non-goals (for now)

Tags/categories, comments, an RSS feed for notes, a fullscreen viewer, Instagram/Canva embeds, pagination of the index.

## Anti-goals

- Adding a topic grows into more than "PDF + tiny file."
- A bad or missing PDF breaks the whole site build.
- Phones download full-size images or the whole PDF up front.

## Constraints

- al-folio Jekyll site, deployed by GitHub Actions (`.github/workflows/deploy.yml`) to GitHub Pages: 1 GB published site limit, 1 GB repo guideline. Repo is ~104 MB, built site 81 MB.
- The first topic's PDF (`~/Downloads/Post_1.pdf`) is 6.4 MB, 13 pages, each page a 2160×2700 JPEG (4:5), assembled on macOS: **image-only, no text layer**. Page dimensions in points differ between exports (the earlier Canva export was 810×1012.5 pt), so rendering must target a pixel width, not a DPI.
- The theme already ships Swiper (carousel) and the `jekyll-imagemagick` WebP pipeline (480/800/1400 widths, scans `assets/img/` on disk at build time).
- Neither the user's Mac nor CI has a PDF rasterizer yet.

## Approaches considered

| Approach                                                                | Verdict                                                                                                                                  |
| ----------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| **Convert PDF → images at build time** (like LinkedIn does server-side) | **Chosen.** Visitor gets small responsive images; author only handles the PDF. Costs one install (`brew install poppler`) + one CI line. |
| Render the PDF in the visitor's browser (PDF.js)                        | Rejected: phones download the full 12.8 MB PDF + ~1 MB of script, with a blank flash while pages render.                                 |
| Export JPGs by hand and commit them                                     | Rejected by the user: less convenient than dropping in a PDF.                                                                            |
| Instagram embed                                                         | Rejected: Instagram look (no dark mode), heavy scripts, breaks if the post changes.                                                      |
| Canva embed / cloud image host / Drive links                            | Rejected: heavy viewer + branding, or an extra account, or unreliable for websites.                                                      |

## What gets built

### Authoring (what the user does per topic)

```
_notes/how-sound-taught-me-pixels.md     ← tiny file (below)
_notes/how-sound-taught-me-pixels.pdf    ← the Canva PDF, same name
```

```yaml
---
title: How sound taught me pixels
order: 1 # index position; any number, decimals allowed (e.g. 2.5); topics without one go last
description: Every electronic music production and synth move has a twin in computer vision.
instagram: https://www.instagram.com/p/XXXX/ # optional
download: false # optional; true publishes the PDF as a download
alt: # optional; one entry per slide, in order
  - "How sound taught me pixels: every electronic music production and synth move has a twin in computer vision. A sine wave drawn as a curve, then as light and dark stripes."
  - "How I'm wired: piano and music production, electronics engineering, and a PhD in astrophysics all meet in signal processing."
  # …
---
Optional intro paragraph(s), shown under the carousel.
```

Alt text: slides without an `alt` entry fall back to "<title>, slide N of M". The build warns (doesn't fail) if the `alt` list is longer than the page count. The user supplied all 13 entries for the first topic (verbatim in the plan).

Caption split: the first sentence of the Instagram-style caption is `description` (index card subtitle, meta description, link previews); the remaining paragraphs are the page body (intro text under the carousel).

PDF size tip: aim for ~2× the display size (≈2160 px wide, ~5–6 MB), as `Post_1.pdf` does. The PDF is source only (never served unless `download: true`), but every re-export stays in git history forever. Never below 1080 px wide; avoid heavy compression, since the fine moiré/stripe patterns would pick up artifacts.

### Build step (new plugin in `_plugins/`)

- Before Jekyll reads the site (on every build/rebuild), for each `_notes/<slug>.pdf`:
  - render each page to `assets/img/notes/<slug>/NN.jpg` at exactly 1080 px wide (Canva's native size) with `pdftoppm -scale-to-x 1080 -scale-to-y -1`, regardless of the PDF's page size in points;
  - skip if the PDF's content hasn't changed since the last render (SHA-256 stamp next to the images; modification times are unreliable because Finder copies keep old dates);
  - remove stale images if a re-exported PDF has fewer pages than before.
- No text extraction or OCR: alt text comes only from the topic's front matter.
- Because the JPGs land in `assets/img/` before the existing WebP pipeline runs, they get 480/800/1400 WebP versions automatically.
- Generated images are **not committed** (`assets/img/notes/` in `.gitignore`); only the PDF is.
- The PDF itself is **not published** unless the topic sets `download: true`.
- If poppler isn't installed or a PDF fails to convert: log a warning, skip that topic's slides, keep building.

### Pages

- **Notes index** `/notes/`, in the navbar after Music (`nav_order: 5`). Grid of cover slides (page 1), oldest first (chronological, per the user), 3 per row on desktop and 2 on phones.

  ```
  Notes
  <one-line intro, user's words>

  ┌──────┐  ┌──────┐  ┌──────┐
  │cover │  │cover │  │cover │
  │ 4:5  │  │ 4:5  │  │ 4:5  │
  └──────┘  └──────┘  └──────┘
  How sound   …          …
  taught me pixels
  Nov 2026
  ```

- **Topic page** `/notes/<slug>/`. One slide at a time, capped at ~540 px wide on desktop so a whole slide fits a laptop screen; full width on phones. Swipe on touch; arrow buttons and ←/→ keys on desktop. A "3 / 13" counter instead of dots (the slides already have dots baked in). Images lazy-load.

  ```
  How sound taught me pixels
  Nov 29, 2026 · 13 slides

     ‹  ┌──────────────┐  ›
        │   slide 3    │
        │     4:5      │
        └──────────────┘
             3 / 13
  [View on Instagram]  [Download PDF]   ← each only if set

  Optional intro text
  ```

- Share previews: the topic page's link preview image is its cover slide.

### Other changes

- `_config.yml`: add the `notes` collection (`output: true`, permalink `/notes/:name/`); exclude `docs/` from the site build (so this spec isn't published).
- `deploy.yml`: add `poppler-utils` to the existing `apt-get install` line.
- One-time on the Mac: `brew install poppler`.

## Calls made by Claude (user can override)

- Downloads off by default because of PDF size.
- Alt text is hand-written in front matter (user's choice over OCR); no visible "read as text" transcript.
- Counter instead of dots; 540 px desktop cap; 3/2-column index. All are expected to be tuned live in `jekyll serve`.
- Flat `_notes/` folder with matching file names, not one folder per topic.

## Left to the builder

Exact Jekyll hook to use (must run before read so JPGs are picked up as static files and by the WebP pipeline); how to keep the PDF out of `_site` when `download` is false; Swiper config details; styling within the site's existing CSS variables.
