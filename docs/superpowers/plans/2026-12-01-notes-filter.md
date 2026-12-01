# Notes Topic Filter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pills above the `/notes/` grid (All · Signal processing · Astro · Physics · AI/ML · Theory) that filter the covers by category.

**Architecture:** Each topic's front matter gets `category: <key>`; `_pages/notes.md` front matter lists the pills (`categories:` key + label, in display order). Liquid renders the pills (with counts) and tags each card with `data-category`; a small inline script toggles cards, marks the active pill, and syncs the URL hash.

**Tech Stack:** Jekyll/Liquid (al-folio), vanilla JS inline in the page (site convention, cf. `_pages/about.md`), minitest site tests, headless Chrome (CDP) for the behaviour check.

**Spec:** `docs/superpowers/specs/2026-12-01-notes-filter-design.md`

## Global Constraints

- Keys/labels/order exactly: `signal-processing` "Signal processing", `astro` "Astro", `physics` "Physics", `ai` "AI/ML", `theory` "Theory"; plus "All" first.
- One category per topic; mapping exactly as the spec table (Theory 8, Signal processing 4, Astro 2, Physics 2, AI/ML 3; All 19).
- Hash format `/notes/#<key>`; set with `history.replaceState` (no history entries); "All" clears the hash.
- No JS: pills hidden (`hidden` attribute in the HTML), every card visible.
- Work on the existing `post-19` branch; commit per task; don't push.

## Review Focus

1. **Unknown or stale hash** (`/notes/#foo`): shows All, never an empty grid. Pinned in Task 2 Step 6.
2. **`[hidden]` overridden by author CSS** (`.note-card { display: block }` beats the UA `hidden` style): filtered-out cards must actually disappear. Pinned by `test_hidden_elements_stay_hidden` and Task 2 Step 6.
3. **JavaScript off**: pills invisible, all 19 covers visible. Pinned by `test_filters_hidden_until_script_runs`.
4. **New topic without `category`**: appears under All only, no error. Pinned in Task 2 Step 6 (temporary topic).
5. **Deep link** (`/notes/#theory` opened fresh): filter applied on load with the right pill active. Pinned in Task 2 Step 6.

---

### Task 1: Categories on every topic

**Files:**

- Modify: `_notes/*.md` (19 files: add `category:` after `order:`)
- Modify: `_pages/notes.md` front matter (add `categories:`)
- Test: `test/notes_site_test.rb`

**Interfaces:**

- Produces: topic front matter `category: <key>` (String); page front matter

  ```yaml
  categories:
    - { key: signal-processing, label: Signal processing }
    - { key: astro, label: Astro }
    - { key: physics, label: Physics }
    - { key: ai, label: AI/ML }
    - { key: theory, label: Theory }
  ```

- [ ] **Step 1: Write the failing test** `test_every_topic_has_its_category` — parse each `_notes/*.md` front matter (same YAML approach as `test_index_follows_order_field`) and assert the slug→category hash equals the spec table exactly; also parse `_pages/notes.md` front matter and assert `categories.map { _1["key"] } == %w[signal-processing astro physics ai theory]`.
- [ ] **Step 2: Run** `bundle exec ruby test/notes_site_test.rb` — Expected: that test FAILS (no categories).
- [ ] **Step 3: Add** `category:` to the 19 topics and `categories:` to `_pages/notes.md` per the spec.
- [ ] **Step 4: Run** `bundle exec jekyll build && bundle exec ruby test/notes_site_test.rb` — Expected: 0 failures.
- [ ] **Step 5: Commit** `git add _notes _pages/notes.md test/notes_site_test.rb && git commit -m "Give each note a category"`

---

### Task 2: Filter pills on the index

**Files:**

- Modify: `_pages/notes.md` (pills markup, `data-category` on cards, CSS, inline script)
- Test: `test/notes_site_test.rb`

**Interfaces:**

- Consumes: `category` / `categories` (Task 1).
- Produces markup:
  - `<div class="note-filters" hidden>` containing, first, `<button type="button" class="note-filter" data-filter="all" aria-pressed="true">All <span class="note-filter-count">19</span></button>`, then one per `categories` entry with `data-filter="<key>"`, `aria-pressed="false"`, label, and its count.
  - Each card: `<a class="note-card" data-category="{{ note.category }}" …>`.

- [ ] **Step 1: Write failing tests**
  - `test_filter_pills_render_with_counts`: index contains, in this order, `data-filter="all"`, `signal-processing`, `astro`, `physics`, `ai`, `theory`; the count spans read 19, 4, 2, 2, 3, 8 respectively.
  - `test_cards_carry_their_category`: 19 `class="note-card"` anchors; for `the-universe-plays-in-tune` the card has `data-category="astro"`, for `negative-harmony` `data-category="theory"`.
  - `test_filters_hidden_until_script_runs`: the `note-filters` div has the `hidden` attribute and no `note-card` has `hidden`.
  - `test_hidden_elements_stay_hidden`: page CSS contains a `.note-card[hidden]` rule with `display: none` (and the same for `.note-filters[hidden]` if it gets a `display` value).
- [ ] **Step 2: Run** — Expected: the 4 new tests FAIL.
- [ ] **Step 3: Markup + CSS** in `_pages/notes.md`. Count with `where`: `{% assign n = site.notes | where: "category", c.key | size %}`. Pill style mirrors About's `.skill-pill` (1px `var(--global-divider-color)` border, `border-radius: 999px`, `padding: 3px 12px`, `font-size: 0.85em`); active (`[aria-pressed="true"]`) filled with `var(--global-theme-color)` and text `var(--global-bg-color)`; `.note-filters { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 1.25rem; }`; count span slightly dimmed.
- [ ] **Step 4: Inline script** at the end of `_pages/notes.md`: `applyFilter(key: string): void` sets `card.hidden = key !== "all" && card.dataset.category !== key` for each card, sets `aria-pressed` on pills, and `history.replaceState(null, "", key === "all" ? location.pathname : "#" + key)`. On load: `key = location.hash.slice(1)`, falling back to `"all"` when no pill has that `data-filter`; then remove `hidden` from `.note-filters`. Pill click → `applyFilter(pill.dataset.filter)`; `hashchange` → re-apply.
- [ ] **Step 5: Run** `bundle exec jekyll build && bundle exec ruby test/notes_site_test.rb` — Expected: 0 failures.
- [ ] **Step 6: Browser check** (serve `_site` on `127.0.0.1:4001`, headless Chrome via CDP, visible = `card.offsetParent !== null`):
  - `/notes/` → 19 visible, "All" pressed, pills visible.
  - click Astro → 2 visible, URL ends `#astro`; click All → 19 visible, no hash.
  - fresh load `/notes/#theory` → 8 visible, Theory pressed.
  - fresh load `/notes/#foo` → 19 visible, All pressed.
  - temporary `_notes/zz-test.md` (title + order only, no category) → build → visible under All only; delete it and rebuild.
- [ ] **Step 7: Format & commit** `npx prettier --write _pages/notes.md && git add _pages/notes.md test/notes_site_test.rb && git commit -m "Add category filter pills to the notes index"`
