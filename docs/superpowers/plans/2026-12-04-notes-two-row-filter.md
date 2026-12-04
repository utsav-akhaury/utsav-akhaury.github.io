# Notes Two-Row Filter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the single pill row on `/notes/` with a Music row (Production, Theory) and a Lens row (Signal processing, Astro, Physics, Math, AI/ML) that filter together.

**Architecture:** Topics gain `music:`; `category:` loses `theory` and gains `math`. `_pages/notes.md` renders two labelled rows from `music_filters:` and `lenses:`; cards carry `data-music` and `data-category`; the inline script keeps one active key per row and ANDs them.

**Tech Stack:** Jekyll/Liquid, inline vanilla JS, minitest site tests, headless Chrome (CDP) check.

**Spec:** `docs/superpowers/specs/2026-12-04-notes-two-row-filter-design.md`

## Global Constraints

- Mapping and counts exactly as the spec table (Production 13, Theory 11; SP 6, Astro 3, Physics 4, AI/ML 6, Math 7; All 25 in both rows).
- Row labels exactly "Music" and "Lens"; pill order as in the spec sketch.
- Hash: non-All keys joined by `+`, Music first (`#theory+math`); old single-key links still work.
- Work on the existing `posts-21-25` branch; don't push.

## Review Focus

1. **Empty intersection** (Production × Math): message shown, never a silent blank grid. Pinned by Task 2 Step 5.
2. **Old links** `#astro`, `#theory`: still filter correctly. Pinned by Task 2 Step 5.
3. **Topics missing a side** (optician has no music; 8 things has no lens): visible only under that row's All. Pinned by Task 1 test + Task 2 Step 5.
4. **`[hidden]` override** for the new message and row elements (author `display` rules). Pinned by `test_hidden_elements_stay_hidden`.
5. **No JS:** both rows hidden, 25 covers visible. Pinned by `test_filters_hidden_until_script_runs`.

---

### Task 1: Data — music side and lenses

**Files:** `_notes/*.md` (25), `_pages/notes.md` front matter, `test/notes_site_test.rb`

- [ ] **Step 1:** Rewrite `test_every_topic_has_its_category` to assert both mappings from the spec (`LENSES` and `MUSIC` hashes; missing → `nil`/`[]`), at most 2 lenses each, and the page front matter `music_filters` keys `%w[production theory]` with labels `["Production", "Theory"]`, `lenses` keys `%w[signal-processing astro physics math ai]` with labels `["Signal processing", "Astro", "Physics", "Math", "AI/ML"]`.
- [ ] **Step 2:** Run `bundle exec jekyll build && bundle exec ruby test/notes_site_test.rb` — Expected: that test fails.
- [ ] **Step 3:** Set `music:` / `category:` per the spec on all 25 topics (remove `theory`, add `math`; omit `music` for the optician and `category` for 8 things); replace `categories:` with `music_filters:` + `lenses:` in `_pages/notes.md`.
- [ ] **Step 4:** Run the same command — Expected: the data test passes (pill tests may fail until Task 2).
- [ ] **Step 5:** Commit "Give notes a music side and a Math lens".

### Task 2: Two-row pills

**Files:** `_pages/notes.md`, `test/notes_site_test.rb`

- [ ] **Step 1: Tests**
  - `test_filter_pills_render_with_counts`: Music row `[%w[all 25], %w[production 13], %w[theory 11]]`; Lens row `[%w[all 25], %w[signal-processing 6], %w[astro 3], %w[physics 4], %w[math 7], %w[ai 6]]` (buttons carry `data-group="music"|"lens"`).
  - Row labels "Music" and "Lens" present, in that order.
  - Cards: optician `data-music="" data-category="astro ai"`; negative-harmony `data-music="theory" data-category="math"`; 25 cards.
  - `test_filters_hidden_until_script_runs`: the filters wrapper has `hidden`; an empty-result element (`note-empty`) exists with `hidden`.
  - `test_hidden_elements_stay_hidden`: `[hidden] { display: none }` rules for `.note-card`, `.note-filters`, `.note-empty`.
- [ ] **Step 2:** Run — Expected: new assertions fail.
- [ ] **Step 3:** Markup/CSS: one `.note-filters` wrapper (hidden) with two `.note-filter-row` lines, each a muted `.note-filter-label` then buttons (`data-group`, `data-filter`, `aria-pressed`, count span); `<p class="note-empty" hidden>No notes match both. Try another pill.</p>` after the grid; cards get `data-music="{{ note.music }}"`.
- [ ] **Step 4:** Script: state `{music: "all", lens: "all"}`; `applyFilters()` shows a card when both rows match (lens via space-split list); toggles `aria-pressed` per row; shows `.note-empty` when 0 visible; writes the hash (Music key first, `+`-joined, none → bare path). On load and `hashchange`, parse `+` tokens into whichever row has that key.
- [ ] **Step 5:** Build, run all three suites (0 failures), then browser check via CDP on a static server of `_site`: load → 25; Production → 13; Theory + Math → 7, hash `#theory+math`; Production + Math → 0 with message visible; fresh `#astro` → 3; fresh `#theory` → 11; fresh `#foo` → 25; optician visible only under Music All; 8 things only under Lens All.
- [ ] **Step 6:** Prettier, commit "Split notes filters into Music and Lens rows".
