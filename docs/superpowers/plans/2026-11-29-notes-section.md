# Notes Section Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `/notes/` section where each topic is a PDF that the build turns into a swipeable 4:5 slide carousel.

**Architecture:** A `notes` Jekyll collection holds one `<slug>.md` + `<slug>.pdf` per topic in `_notes/`. A plugin renders each PDF to `assets/img/notes/<slug>/NN.jpg` with poppler's `pdftoppm` in a `:site, :after_reset` hook (before Jekyll reads, so the existing `jekyll-imagemagick` generator makes WebP variants), then in `:site, :post_read` attaches slide data to each doc and drops unpublished PDFs. A `note` layout renders the carousel with the theme's existing Swiper Element; `_pages/notes.md` renders the index grid.

**Tech Stack:** Jekyll 4.4.1 (al-folio), Ruby (4.0.5 local, 3.3 in CI), poppler `pdftoppm`, Swiper Element 11.0.5 (already in `_config.yml` third-party libs), jekyll-imagemagick 1.4.0, minitest.

**Spec:** `docs/superpowers/specs/2026-11-29-notes-section-design.md`

## Global Constraints

- Render width exactly 1080 px: `pdftoppm -jpeg -jpegopt quality=90 -scale-to-x 1080 -scale-to-y -1` (never DPI-based; PDF page sizes in points vary between exports).
- Generated images: `assets/img/notes/<slug>/01.jpg … NN.jpg` (two-digit, 1-based). Gitignored, never committed.
- The PDF is never written to `_site` unless that topic's front matter has `download: true`.
- Missing poppler, corrupt PDF, or any per-topic failure: `Jekyll.logger.warn("NotesSlides:", msg)` and continue. Nothing raises out of a hook.
- Shell out only with argument arrays (`Open3.capture3(*args)`), never a shell string: file names contain spaces.
- No new gems. Must run on Ruby 3.3 and 4.0.
- Alt fallback text: `"#{title}, slide #{n} of #{count}"`.
- URLs: index `/notes/`, topics `/notes/<slug>/`. Navbar `nav_order: 5` (after Music, which is 4).
- Carousel: one slide at a time, max 540 px wide on desktop, full width on phones; arrows + keyboard + swipe; fraction counter (`3 / 13`) below the slide, no dots.
- Git: work on branch `notes-section`; local commits only, never push (push to `main` deploys). Commit messages are plain imperative sentences (repo style, e.g. "Add notes slide renderer").
- Before each commit, run `npx prettier --write` on the changed `.liquid`/`.md`/`.yml` files (AGENTS.md).

## Review Focus

1. **poppler not installed** (Docker image, fresh Mac, a CI workflow without it): build succeeds, one warning, topic page renders without a carousel, index card renders without a cover. Pinned by `test_render_all_without_poppler_warns_and_returns_empty` (Task 1) and the empty-topic check (Task 3).
2. **File names with spaces** (the user's exports are named like `How sound taught me pixels.pdf`): rendering must work. Pinned by `test_render_handles_spaces_in_path` (Task 1).
3. **Re-exported PDF** with fewer pages, or copied in with an older modification time (Finder keeps dates): no stale or old slides. Pinned by `test_render_removes_stale_pages` and `test_render_rerenders_when_content_changes_despite_older_mtime` (Task 1).
4. **One corrupt PDF among good ones:** the others still render. Pinned by `test_render_all_skips_corrupt_pdf_and_continues` (Task 1).
5. **Topic file without a PDF yet** (or PDF deleted): page and index card render with no broken images; orphaned image folders get cleaned up. Pinned by `test_render_all_removes_orphan_image_dirs` (Task 1) and the empty-topic check (Task 3).

---

### Task 1: Slide renderer (pure Ruby, unit-tested)

**Files:**

- Create: `_plugins/notes-slides.rb` (module only in this task; hooks come in Task 2)
- Create: `test/notes_slides_test.rb`
- Modify: `_config.yml` `exclude:` list (add `docs` and `test`)
- Modify: `.gitignore` (add `assets/img/notes/`)

**Interfaces:**

- Produces (module `NotesSlides` in `_plugins/notes-slides.rb`):
  - `NotesSlides::WIDTH = 1080`
  - `class NotesSlides::Error < StandardError`
  - `NotesSlides.poppler_available? -> Boolean` (true iff `pdftoppm -v` runs; rescue `Errno::ENOENT`)
  - `NotesSlides.up_to_date?(pdf_path, out_dir) -> Boolean`: true iff `out_dir/01.jpg` exists and `out_dir/.source-sha256` equals the SHA-256 hex of the PDF (content-based, not mtime)
  - `NotesSlides.render(pdf_path, out_dir) -> Array<String>`: absolute paths of `01.jpg..NN.jpg`, sorted. If up to date, returns the existing files without running pdftoppm. Otherwise renders into a `Dir.mktmpdir`, deletes `out_dir/*.jpg`, moves pages in numeric order (sort by the integer after the last `-`, since pdftoppm's zero-padding depends on page count) to `%02d.jpg`, writes the stamp. Raises `NotesSlides::Error` (message includes pdftoppm's stderr) on non-zero exit or zero pages.
  - `NotesSlides.render_all(source_dir) -> Hash{String => Integer}`: slug ⇒ page count for every `source_dir/_notes/*.pdf` (slug = basename without `.pdf`), output to `source_dir/assets/img/notes/<slug>/`. Warns once and returns `{}` if poppler is missing. Rescues `NotesSlides::Error` per PDF (warn, skip). Deletes subfolders of `assets/img/notes/` with no matching PDF.
  - `NotesSlides.slides_for(slug, count, title, alts) -> Array<Hash>`: `[{"path" => "assets/img/notes/<slug>/01.jpg", "alt" => ...}, …]`, `count` entries. Alt is `alts[i]` when it's a non-blank string, else the fallback. Extra `alts` are ignored. `alts` may be `nil`.
  - `NotesSlides.warn(msg)`: `Jekyll.logger.warn("NotesSlides:", msg)`

- [ ] **Step 1: Set up branch and local tool**

```bash
git checkout -b notes-section
brew install poppler
pdftoppm -v   # expect: "pdftoppm version 2x.x.x" on stderr
```

- [ ] **Step 2: Write the failing tests** in `test/notes_slides_test.rb`

Header: `require "minitest/autorun"`, `require "jekyll"`, `require "tmpdir"`, `require_relative "../_plugins/notes-slides"`. Use `Dir.mktmpdir` per test. Width check: `IO.popen(["magick", "identify", "-format", "%w", path], &:read).to_i`. Skip the poppler-dependent tests with `skip "poppler missing" unless NotesSlides.poppler_available?`.

Fixture helper (poppler needs a valid xref):

```ruby
def write_pdf(path, pages:, size: [400, 500])
  objs = ["<< /Type /Catalog /Pages 2 0 R >>",
          "<< /Type /Pages /Kids [#{(0...pages).map { |i| "#{i + 3} 0 R" }.join(' ')}] /Count #{pages} >>"]
  pages.times { objs << "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 #{size.join(' ')}] >>" }
  out = +"%PDF-1.4\n"
  offsets = objs.each_with_index.map { |o, i| off = out.bytesize; out << "#{i + 1} 0 obj\n#{o}\nendobj\n"; off }
  xref = out.bytesize
  out << "xref\n0 #{objs.size + 1}\n0000000000 65535 f \n"
  offsets.each { |off| out << format("%010d 00000 n \n", off) }
  out << "trailer\n<< /Size #{objs.size + 1} /Root 1 0 R >>\nstartxref\n#{xref}\n%%EOF\n"
  File.binwrite(path, out)
end
```

Tests:

- `test_slides_for_uses_alt_then_fallback`: `slides_for("demo", 3, "Demo", ["First", "  "])` returns paths `assets/img/notes/demo/01.jpg`..`03.jpg` and alts `["First", "Demo, slide 2 of 3", "Demo, slide 3 of 3"]`.
- `test_slides_for_ignores_extra_alts_and_nil`: `slides_for("d", 1, "D", ["a", "b"]).size == 1`; `slides_for("d", 2, "D", nil).map { _1["alt"] } == ["D, slide 1 of 2", "D, slide 2 of 2"]`; `slides_for("d", 0, "D", nil) == []`.
- `test_render_produces_numbered_jpgs_at_1080`: for both `size: [400, 500]` and `size: [2160, 2700]`, a 12-page PDF yields basenames `01.jpg`..`12.jpg` (checks the padding fix) and `01.jpg` is 1080 px wide.
- `test_render_skips_when_up_to_date`: render, record `File.mtime(01.jpg)`, sleep 1.1 s, render again; mtime unchanged.
- `test_render_removes_stale_pages`: render a 3-page PDF, overwrite with a 2-page PDF, render; out_dir has exactly `01.jpg`, `02.jpg`.
- `test_render_rerenders_when_content_changes_despite_older_mtime`: render 2-page PDF, overwrite with 3-page PDF, `File.utime(Time.at(0), Time.at(0), pdf)`, render; 3 JPGs.
- `test_render_handles_spaces_in_path`: PDF at `"#{tmp}/my deck.pdf"`, out_dir `"#{tmp}/out dir"`; 1 JPG.
- `test_render_raises_on_corrupt_pdf`: file containing `"not a pdf"`; `assert_raises(NotesSlides::Error)`.
- `test_render_all_skips_corrupt_pdf_and_continues`: `_notes/good.pdf` (2 pages) + `_notes/bad.pdf` (garbage); result `== {"good" => 2}`; `assets/img/notes/good/02.jpg` exists.
- `test_render_all_removes_orphan_image_dirs`: pre-create `assets/img/notes/gone/01.jpg` with no `_notes/gone.pdf`; after `render_all`, that dir is gone.
- `test_render_all_without_poppler_warns_and_returns_empty`: with `ENV["PATH"]` set to an empty temp dir (restore in `ensure`), `render_all(tmp) == {}` and no exception.

- [ ] **Step 3: Run tests to verify they fail**

Run: `bundle exec ruby test/notes_slides_test.rb`
Expected: LoadError / NameError for `NotesSlides`.

- [ ] **Step 4: Implement the `NotesSlides` module** in `_plugins/notes-slides.rb` per the Interfaces block. Use `Digest::SHA256.file`, `Open3.capture3`, `FileUtils`. No hooks yet.

- [ ] **Step 5: Run tests to verify they pass**

Run: `bundle exec ruby test/notes_slides_test.rb`
Expected: `11 runs, … 0 failures, 0 errors, 0 skips`

- [ ] **Step 6: Exclude non-site folders and generated images**
  - `_config.yml` `exclude:` append `- docs` and `- test`.
  - `.gitignore` append `assets/img/notes/`.

- [ ] **Step 7: Commit**

```bash
git add _plugins/notes-slides.rb test/notes_slides_test.rb _config.yml .gitignore docs/superpowers
git commit -m "Add notes slide renderer that turns PDFs into 1080px JPGs"
```

---

### Task 2: Topic pages (collection, hooks, layout, first topic)

**Files:**

- Modify: `_plugins/notes-slides.rb` (append hook registration)
- Modify: `_config.yml` (`collections:` and `defaults:`)
- Create: `_layouts/note.liquid`
- Create: `_notes/how-sound-taught-me-pixels.md`
- Create: `_notes/how-sound-taught-me-pixels.pdf` (copy of `~/Downloads/Post_1.pdf`)
- Create: `test/notes_site_test.rb`

**Interfaces:**

- Consumes: `NotesSlides.render_all`, `NotesSlides.slides_for`, `NotesSlides.warn` (Task 1).
- Produces (on each `site.collections["notes"].docs` doc's `data`, used by the layout and Task 3's index):
  - `slides`: `Array<{"path" => String, "alt" => String}>` (empty when no images)
  - `og_image`: `"#{site.config['url']}#{site.config['baseurl']}/assets/img/notes/<slug>/01.jpg"`, set only when slides is non-empty
  - `pdf_url`: the PDF static file's `url` (`/notes/<slug>.pdf`), set only when `download == true`
  - user front matter: `title`, `date`, `description`, `alt` (Array<String>), optional `instagram` (String URL), optional `download` (Boolean)

- [ ] **Step 1: Write the failing site test** `test/notes_site_test.rb` (minitest; run from the repo root; reads files under `_site/`)

In `setup`, `assert File.exist?(path)` for `path = "_site/notes/how-sound-taught-me-pixels/index.html"`, then `@page = File.read(path)`. That way an unbuilt topic fails instead of skipping.

- `test_topic_page_has_13_slides_with_alt`: `page.scan("<swiper-slide").size == 13`; `page.include?('alt="Foldover = moiré: harmonics above the sampling limit fold back as fake notes; aliased rings; wheels spinning backwards."')`
- `test_topic_page_shows_meta_and_intro`: includes `"13 slides"` and `"Here are 10 overlaps, and counting."`
- `test_webp_variants_generated`: `File.exist?("_site/assets/img/notes/how-sound-taught-me-pixels/01-800.webp")`
- `test_pdf_not_published_by_default`: `refute File.exist?("_site/notes/how-sound-taught-me-pixels.pdf")`; `refute page.include?("Download PDF")`
- `test_og_image_is_cover`: includes `'content="https://utsav-akhaury.github.io/assets/img/notes/how-sound-taught-me-pixels/01.jpg"'`
- `test_swiper_script_loaded`: includes `"swiper-element-bundle.min.js"`

- [ ] **Step 2: Run it to verify it fails**

Run: `bundle exec jekyll build && bundle exec ruby test/notes_site_test.rb`
Expected: 6 failures at the `setup` assertion (topic page not built).

- [ ] **Step 3: Configure the collection** in `_config.yml`

```yaml
collections:
  # …existing…
  notes:
    output: true
    permalink: /notes/:name/

defaults:
  # …existing assets scope…
  - scope:
      type: notes
    values:
      layout: note
      images:
        slider: true
```

- [ ] **Step 4: Register hooks** at the bottom of `_plugins/notes-slides.rb`
  - `Jekyll::Hooks.register :site, :after_reset { |site| NotesSlides.render_all(site.source) }`
  - `Jekyll::Hooks.register :site, :post_read { |site| NotesSlides.attach(site) }`, where `NotesSlides.attach(site) -> nil` does the following for each notes doc (slug = `doc.basename_without_ext`, count = number of `[0-9][0-9].jpg` files in the image dir): set `slides`, `og_image`, and `pdf_url` per Interfaces; warn when `alt` has more entries than `count`. For each `.pdf` in `site.collections["notes"].files` whose matching doc lacks `download: true` (or has no doc), delete it from both `collection.files` and `site.static_files`.
  - Wrap each hook body in `rescue StandardError => e` → `NotesSlides.warn(e.message)`.

- [ ] **Step 5: Create `_layouts/note.liquid`** (`layout: default`). Structure, top to bottom:
  - Same header markup as `_layouts/page.liquid` (`.post` › `header.post-header` › `h1.post-title`). Under it, a `p.post-meta` reading `{{ page.date | date: "%b %-d, %Y" }} · {{ page.slides.size }} slides`.
  - Only if `page.slides.size > 0`: `<swiper-container navigation="true" pagination="true" pagination-type="fraction" keyboard="true" space-between="16" grab-cursor="true">`, then one `<swiper-slide>` per slide containing `{% include figure.liquid path=slide.path alt=slide.alt sizes="(min-width: 576px) 540px, 95vw" class="img-fluid rounded" %}`. Pass `loading="eager"` for `forloop.first`.
  - Buttons row (`d-flex flex-wrap gap-2`), each rendered only if set: Instagram (`page.instagram`) styled like the Instagram button in `_pages/music.md:137` and labelled "View on Instagram"; `page.pdf_url` as `btn btn-sm btn-outline-primary` labelled "Download PDF".
  - `<article>{{ content }}</article>`
  - Inline `<style>` (site convention, cf. `_pages/music.md`): `swiper-container { max-width: 540px; margin: 0 auto; }` and `swiper-container::part(pagination) { position: static; margin-top: 0.5rem; }`. Use `--global-text-color` / `--global-theme-color` for arrow and counter colours so dark mode works.

- [ ] **Step 6: Add the first topic**

```bash
cp ~/Downloads/Post_1.pdf _notes/how-sound-taught-me-pixels.pdf
```

`_notes/how-sound-taught-me-pixels.md`, with the user's exact copy (`instagram:` omitted until the user provides the post URL):

```markdown
---
title: How sound taught me pixels
date: 2026-11-29
description: Every plugin in my DAW has a twin in computer vision.
alt:
  - "Title: How sound taught me pixels. A cyan sound wave turns into the same wave drawn as stripes."
  - "How I’m wired: piano and production, electronics engineering and an astrophysics PhD patch into signal processing."
  - "One idea, three signals: sound is 1D over time, an image is 2D over space, and video is 3D, both at once."
  - "EQ = image filtering: low-pass and high-pass on a sound’s 1D spectrum and an image’s 2D spectrum. Blur vs edges."
  - "Compression = tone mapping: a compressor curve beside an image tone curve, and a clipped sky vs a tone-mapped one."
  - "Reverb = motion blur: a clap convolved with a room’s impulse response; a photo convolved with a shaky-hand kernel."
  - "Saturation = S-curves: soft curves round a sine and add photo contrast; hard steps give bit-crushing and posterising."
  - "Chorus = misaligned copies: three slightly late, wobbling waves, and a test card on an old CRT with its colours off."
  - "Flanger = soap-bubble colours: a comb filter’s moving notches beside a soap film where some colours cancel."
  - "Delay = ghosting: a pluck with fading echoes, an image with a shifted ghost copy, and fading motion trails."
  - "Mid/side = luma/chroma: left/right become mid (shared) and side (width); an image becomes sharp brightness, blocky colour."
  - "Foldover = moiré: harmonics above the sampling limit fold back as fake notes; aliased rings; wheels spinning backwards."
  - "Waveforms = stripes: sine, triangle, square and saw with their harmonics, and the same four drawn as stripes."
---

Curiosity about electronic music led me to electronics engineering. From signals, I moved to images: a PhD in astrophysics, training AI to de-blur telescope images. That took me deeper into computer vision.

The two worlds merged until I could see every sound as an image: EQ is image filtering, reverb is motion blur, compression is tone mapping. Here are 10 overlaps, and counting.
```

- [ ] **Step 7: Build and run the site test**

Run: `bundle exec jekyll build && bundle exec ruby test/notes_site_test.rb && bundle exec ruby test/notes_slides_test.rb`
Expected: both suites `0 failures, 0 errors, 0 skips`. The build log shows no `NotesSlides:` warnings.

- [ ] **Step 8: Verify the download path** (temporary change, then revert)

Set `download: true` in the topic's front matter, then `bundle exec jekyll build`.
Expected: `_site/notes/how-sound-taught-me-pixels.pdf` exists, and the page contains `href="/notes/how-sound-taught-me-pixels.pdf"` and "Download PDF". Revert to no `download` key, rebuild, re-run `test/notes_site_test.rb` → passes.

- [ ] **Step 9: Format and commit**

```bash
npx prettier --write _layouts/note.liquid _notes/how-sound-taught-me-pixels.md _config.yml
git add _plugins/notes-slides.rb _config.yml _layouts/note.liquid _notes test/notes_site_test.rb
git commit -m "Add notes topic pages with swipeable slide carousel"
```

---

### Task 3: Notes index page and navbar

**Files:**

- Create: `_pages/notes.md`
- Modify: `test/notes_site_test.rb` (add index tests)

**Interfaces:**

- Consumes: doc data `slides`, `title`, `date`, `url` (Task 2).

- [ ] **Step 1: Add failing tests** to `test/notes_site_test.rb`
  - `test_index_lists_topic_with_cover`: `_site/notes/index.html` includes `href="/notes/how-sound-taught-me-pixels/"`, `how-sound-taught-me-pixels/01`, and `How sound taught me pixels`.
  - `test_navbar_has_notes_after_music`: in `_site/index.html`, `index('href="/music/"') < index('href="/notes/"')`.

- [ ] **Step 2: Run to verify they fail**

Run: `bundle exec jekyll build && bundle exec ruby test/notes_site_test.rb`
Expected: the 2 new tests fail (no `_site/notes/index.html`).

- [ ] **Step 3: Create `_pages/notes.md`**

Front matter: `layout: page`, `title: Notes`, `permalink: /notes/`, `nav: true`, `nav_order: 5`, `hide_description: true`, `description: "Notes by Utsav Akhaury on music production and signal processing, as swipeable slides."` (placeholder meta copy; the user may reword it).

Body: `{% assign notes = site.notes | sort: 'date' | reverse %}`, then a `.notes-grid` with one card per note: a link to `note.url` wrapping the cover (`figure.liquid`, `path=note.slides[0].path`, `alt=note.title`, `sizes="(min-width: 768px) 30vw, 48vw"`, `class="img-fluid rounded z-depth-1"`; omitted when `note.slides.size == 0`), the title, and `note.date | date: "%b %Y"`. Inline `<style>`: `.notes-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; }`; at `max-width: 576px` use `repeat(2, …)`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `bundle exec jekyll build && bundle exec ruby test/notes_site_test.rb`
Expected: `0 failures, 0 errors, 0 skips`

- [ ] **Step 5: Verify the empty-topic case** (temporary file, then delete)

Create `_notes/zz-empty.md` with only `title: Empty test` and `date: 2026-01-01`, then `bundle exec jekyll build`.
Expected: build succeeds; `_site/notes/zz-empty/index.html` exists and contains no `<swiper-container`; `_site/notes/index.html` lists "Empty test" with no `<img` inside its card. Delete `_notes/zz-empty.md` and rebuild.

- [ ] **Step 6: Format and commit**

```bash
npx prettier --write _pages/notes.md
git add _pages/notes.md test/notes_site_test.rb
git commit -m "Add notes index page to the navbar"
```

---

### Task 4: CI and live review

**Files:**

- Modify: `.github/workflows/deploy.yml` (the `sudo apt-get install -y imagemagick` line in "Install and Build")
- Modify: any other workflow whose `apt-get install` line installs `imagemagick` (find with `grep -n "apt-get install" .github/workflows/*.yml`)

- [ ] **Step 1: Add poppler to CI.** Change each matching line to `sudo apt-get install -y imagemagick poppler-utils`.

- [ ] **Step 2: Verify**

Run: `grep -n "poppler-utils" .github/workflows/*.yml`
Expected: one hit per workflow that installs imagemagick, including `deploy.yml`.

- [ ] **Step 3: Live review with the user**

Run: `bundle exec jekyll serve`, then open `http://localhost:4000/notes/`. Hard-refresh, because local serve can send stale CSS. Check with the user:

- index grid at desktop and phone widths
- topic page: slide fits a laptop screen; swipe works in the devtools phone view; arrows and ←/→ keys work; the counter sits below the slide; dark mode looks right
- the navbar shows Notes after Music

Apply the user's size and spacing tweaks in small increments.

- [ ] **Step 4: Final test run, format, commit**

```bash
bundle exec jekyll build && bundle exec ruby test/notes_slides_test.rb && bundle exec ruby test/notes_site_test.rb
npx prettier --write .github/workflows/*.yml _layouts/note.liquid _pages/notes.md
git add .github/workflows _layouts/note.liquid _pages/notes.md
git commit -m "Install poppler in CI and polish notes layout"
```

Expected: all tests pass. Do not push; the user decides when to push to `main`, which deploys.
