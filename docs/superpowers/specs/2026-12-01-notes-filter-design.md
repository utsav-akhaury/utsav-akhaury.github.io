# Notes topic filter — design

Date: 2026-12-01 · Status: approved in conversation · Size: small change

## Intent

With 19 topics and growing, visitors need a way to browse the Notes index by angle ("music × astro", "music × physics", …). Pills at the top of `/notes/` filter the cover grid.

## Decisions (user)

- Pills: **All · Signal processing · Astro · Physics · AI/ML · Theory**, one category per topic (no overlaps; Astro is separate from Physics).
- Mapping:

| Category key        | Label             | Topics (slugs)                                                                                                                                                                                              |
| ------------------- | ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `signal-processing` | Signal processing | how-sound-taught-me-pixels, how-jazz-taught-me-multi-resolution-analysis, how-mp3-taught-me-jpeg, the-vocoder-started-as-a-phone-trick                                                                      |
| `astro`             | Astro             | if-astrophysicists-built-guitar-pedals, the-universe-plays-in-tune                                                                                                                                          |
| `physics`           | Physics           | physics-did-it-first, your-favourite-edm-is-full-of-beats                                                                                                                                                   |
| `ai`                | AI/ML             | how-music-taught-me-gradient-descent, your-ai-audio-tools-have-image-twins, diffusion-models-are-filter-sweeps                                                                                              |
| `theory`            | Theory            | 8-flavours-of-major-and-minor, 8-things-that-make-me-love-a-song-instantly, negative-harmony, 4-doors-into-c, two-mirrors, the-brightness-ladder, harmonic-minors-ladder, i-accidentally-discovered-a-scale |

## Design (Claude's calls, approved)

- **Data:** each topic's front matter gets `category: <key>`. The pill list (key, label, order) lives in `_pages/notes.md` front matter as `categories:`, in order of first appearance in the grid. A topic with no/unknown category appears only under All.
- **Counts** on each pill, computed at build time.
- **Behaviour:** client-side filter, no reload. Clicking a pill shows only matching cards, marks the pill active (`aria-pressed`), and sets the URL hash (`/notes/#astro`) with `history.replaceState`. Loading `/notes/#<key>` applies that filter; an unknown hash means All. One pill at a time.
- **No JavaScript:** pills stay hidden; all topics show.
- **Look:** rounded pills like the About page's `.skill-pill` (divider-colour border, 999px radius); the active pill is filled with the theme colour. Pills wrap on narrow screens.
- **Non-goals:** multi-select, showing the category on topic pages, per-category pages.

## Approaches considered

| Approach                                        | Verdict                                                      |
| ----------------------------------------------- | ------------------------------------------------------------ |
| Client-side filter on the index (chosen)        | Instant, one page, shareable via `#hash`, a few lines of JS. |
| A generated page per category (`/notes/astro/`) | Reload on every tap; more pages for no gain at this size.    |
| CSS-only radio-button filter                    | No shareable URL; awkward markup.                            |
