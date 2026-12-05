# Checks the built About, Music, Research and Notes index pages in _site/.
# Run from the repo root after `bundle exec jekyll build`.
require "minitest/autorun"
require "yaml"
require "date"

class SitePagesTest < Minitest::Test
  def html(path)
    file = "_site/#{path}"
    assert File.exist?(file), "#{file} was not built"
    File.read(file)
  end

  def ordered_slugs
    Dir.glob("_notes/*.md")
       .sort_by { |md| YAML.safe_load(File.read(md).split(/^---\s*$/)[1], permitted_classes: [Date, Time])["order"] }
       .map { |md| File.basename(md, ".md") }
  end

  def front_matter(path)
    YAML.safe_load(File.read(path).split(/^---\s*$/)[1], permitted_classes: [Date, Time])
  end

  # Sound clips: every `sounds:` entry names a real file and a real slide.
  def test_sound_clips_point_to_real_files_on_real_slides
    entries = 0
    Dir.glob("_notes/*.md").each do |md|
      fm = front_matter(md)
      slug = File.basename(md, ".md")
      Array(fm["sounds"]).each do |s|
        entries += 1
        assert File.exist?("assets/audio/notes/#{slug}/#{s["file"]}"), "#{slug}: #{s["file"]} missing"
        assert_includes 1..fm["alt"].size, s["slide"], "#{slug}: slide #{s["slide"]} out of range"
        refute_empty s["label"].to_s, "#{slug}: clip without a label"
      end
    end
    assert_equal 160, entries
  end

  # The topic page renders one button per clip, tied to its slide, hidden until the script runs.
  def test_topic_page_has_slide_synced_sound_buttons
    page = html("notes/your-favourite-edm-is-full-of-beats/index.html")
    assert_match(/<div class="note-sounds"[^>]*\bhidden\b/, page)
    buttons = page.scan(%r{<button[^>]*class="note-sound"[^>]*data-slide="(\d+)"[^>]*data-src="([^"]+)"}m)
    assert_equal %w[3 4 5 7 8], buttons.map(&:first)
    buttons.each { |_, src| assert File.exist?("_site#{src}"), "#{src} not published" }
    refute_includes html("notes/an-optician-for-the-universe/index.html"), 'class="note-sounds"'
  end

  # Slide 1 of every topic with clips says where the sound is, so nobody misses the buttons.
  def test_first_slide_says_which_slides_have_sound
    page = html("notes/your-favourite-edm-is-full-of-beats/index.html")
    hint = page[%r{<p class="note-sounds-hint".*?</p>}m]
    refute_nil hint, "slide-1 sound hint missing"
    assert_includes hint, "This note has sound on slides 3–5, 7 and 8."
    Dir.glob("_notes/*.md").each do |md|
      next unless front_matter(md)["sounds"]
      slug = File.basename(md, ".md")
      assert_includes html("notes/#{slug}/index.html"), 'class="note-sounds-hint"', "#{slug}: no sound hint"
    end
    refute_includes html("notes/an-optician-for-the-universe/index.html"), 'class="note-sounds-hint"'
  end

  # 3 — About shows the first three notes (the user's curated order) as covers.
  def test_about_shows_first_three_note_covers
    about = html("index.html")
    strip = about[%r{<div class="notes-strip".*?</div>}m] # covers are <figure>s, so the first </div> closes the strip
    refute_nil strip, "notes strip missing on About"
    links = strip.scan(%r{href="/notes/([a-z0-9-]+)/"}).flatten.uniq
    assert_equal ordered_slugs.first(3), links
    assert_equal 3, strip.scan("<img").size
  end

  # 8 — the plain-language pointer lives on the Research page, not About.
  def test_plain_language_badge_on_thesis_not_about
    refute html("index.html").include?("plain-language version"), "About still mentions the plain-language version"
    research = html("publications/index.html")
    assert_match(%r{<a[^>]*href="/notes/an-optician-for-the-universe/"[^>]*>\s*Plain-language version\s*</a>}, research)
  end

  # 6 — each index cover carries its Music and Lens labels (shown on hover, desktop).
  def test_index_covers_carry_their_labels
    index = html("notes/index.html")
    tags = lambda do |slug|
      card = index[%r{<a class="note-card"[^>]*href="/notes/#{slug}/".*?</a>}m]
      card.to_s.scan(%r{<span class="note-card-tag">([^<]+)</span>}).flatten
    end
    assert_equal %w[Theory Math], tags.call("negative-harmony")
    assert_equal %w[Astro AI/ML], tags.call("an-optician-for-the-universe")
    assert_equal %w[Theory], tags.call("8-things-that-make-me-love-a-song-instantly")
    assert_match(/@media \(hover: hover\)/, index)
  end

  # 7 — Music highlights open in a fullscreen, swipeable viewer with captions.
  def test_music_highlights_use_the_fullscreen_gallery
    music = html("music/index.html")
    gallery = music[%r{<div class="music-gallery pswp-gallery">.*?</div>\s*\n\s*\n}m] || music[%r{<div class="music-gallery pswp-gallery">.*}m]
    refute_nil gallery, "gallery missing"
    items = gallery.scan(%r{<a [^>]*data-pswp-width="\d+"[^>]*data-pswp-height="\d+"[^>]*>}).size
    assert_equal 15, items
    refute_match(/data-zoomable/, gallery[/\A.*?<h2/m] || gallery)
    assert_includes music, "photoswipe-setup.js"
    assert_includes music, "photoswipe.min.css"
    assert File.exist?("_site/assets/js/photoswipe-setup.js")
  end
end
