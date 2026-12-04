# Notes two-row filter — design

Date: 2026-12-04 · Status: approved in conversation · Size: small change (extends `2026-12-01-notes-filter-design.md`)

## Intent

Every note has a music side and a science side. One pill row mixed them (Theory was a music side; the rest were science lenses), so a producer couldn't filter for production topics. Two labelled rows fix that.

```
Music  (All 25) (Production 13) (Theory 11)
Lens   (All 25) (Signal processing 6) (Astro 3) (Physics 4) (Math 7) (AI/ML 6)
```

## Decisions (user)

- Two rows, labelled **Music** and **Lens** (no explanatory sentence).
- Music row: Production, Theory. Lens row: Signal processing, Astro, Physics, **Math** (new; Theory leaves the lens row), AI/ML — physics, math, AI in the same order as the tagline.
- Order of topics is the user's call (unchanged here).

## Mapping

| Topic slug                                   | music      | lens (`category`) |
| -------------------------------------------- | ---------- | ----------------- |
| how-sound-taught-me-pixels                   | production | signal-processing |
| sample-rate-is-resolution                    | production | signal-processing |
| mastering-is-photo-editing                   | production | signal-processing |
| how-mp3-taught-me-jpeg                       | production | signal-processing |
| the-vocoder-started-as-a-phone-trick         | production | signal-processing |
| how-jazz-taught-me-multi-resolution-analysis | theory     | signal-processing |
| if-astrophysicists-built-guitar-pedals       | production | astro             |
| the-universe-plays-in-tune                   | theory     | astro, physics    |
| an-optician-for-the-universe                 | — (none)   | astro, ai         |
| physics-did-it-first                         | production | physics           |
| your-favourite-edm-is-full-of-beats          | production | physics           |
| every-mix-is-a-3d-scene                      | production | physics           |
| how-music-taught-me-gradient-descent         | theory     | ai                |
| your-ai-audio-tools-have-image-twins         | production | ai                |
| diffusion-models-are-filter-sweeps           | production | ai                |
| music-through-computer-vision                | production | ai                |
| attention-is-all-your-bass-needs             | production | ai                |
| 8-flavours-of-major-and-minor                | theory     | math              |
| negative-harmony                             | theory     | math              |
| two-mirrors                                  | theory     | math              |
| 4-doors-into-c                               | theory     | math              |
| the-brightness-ladder                        | theory     | math              |
| harmonic-minors-ladder                       | theory     | math              |
| i-accidentally-discovered-a-scale            | theory     | math              |
| 8-things-that-make-me-love-a-song-instantly  | theory     | — (none)          |

Counts: Production 13, Theory 11; Signal processing 6, Astro 3, Physics 4, AI/ML 6, Math 7. A topic with no value in a row shows only under that row's All.

## Design (Claude's calls)

- **Data:** topic front matter `music: production|theory` (omitted when none) and the existing `category:` (string or list of ≤2) for the lens. `_pages/notes.md` front matter: `music_filters:` and `lenses:` (key + label, display order) — `lenses` replaces `categories` (also removes the name clash with Jekyll's posts field).
- **Behaviour:** each row has its own All and one active pill; a card shows when it matches the active Music pill AND the active Lens pill. URL hash joins the non-All choices with `+` (`#theory+math`); tokens are matched to whichever row owns that key, unknown tokens ignored, so old links (`#astro`, `#theory`) keep working. `history.replaceState` as before.
- **Empty result** (e.g. Production × Math): a short "No notes match both. Try another pill." line instead of a blank grid.
- **No JavaScript:** both rows hidden, all covers shown (unchanged).
- **Look:** same pill style; a small muted row label before each row; rows stack on narrow screens.
