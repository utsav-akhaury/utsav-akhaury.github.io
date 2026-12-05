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

  # Sound clips: every `sounds:` entry names a real file and a real slide,
  # and every part label has its own file (<name>.1.m4a, <name>.2.m4a, ...).
  def test_sound_clips_point_to_real_files_on_real_slides
    entries = 0
    parts = 0
    Dir.glob("_notes/*.md").each do |md|
      fm = front_matter(md)
      slug = File.basename(md, ".md")
      Array(fm["sounds"]).each do |s|
        entries += 1
        assert File.exist?("assets/audio/notes/#{slug}/#{s["file"]}"), "#{slug}: #{s["file"]} missing"
        assert_includes 1..fm["alt"].size, s["slide"], "#{slug}: slide #{s["slide"]} out of range"
        refute_empty s["label"].to_s, "#{slug}: clip without a label"
        stem = File.basename(s["file"], ".m4a")
        Array(s["parts"]).each_with_index do |label, i|
          parts += 1
          refute_empty label.to_s, "#{slug}/#{stem}: part #{i + 1} without a label"
          assert File.exist?("assets/audio/notes/#{slug}/#{stem}.#{i + 1}.m4a"), "#{slug}/#{stem}: part #{i + 1} missing"
        end
        refute File.exist?("assets/audio/notes/#{slug}/#{stem}.#{Array(s["parts"]).size + 1}.m4a"),
               "#{slug}/#{stem}: a part file without a label"
      end
    end
    assert_equal 160, entries
    assert_equal 370, parts
  end

  # The topic page renders one group per clip, tied to its slide and hidden until the script runs:
  # a button for the whole clip, then a chip per part.
  def test_topic_page_has_slide_synced_sound_groups
    page = html("notes/your-favourite-edm-is-full-of-beats/index.html")
    assert_match(/<div class="note-sounds"[^>]*\bhidden\b/, page)
    groups = sound_groups(page)
    assert_equal %w[3 4 5 7 8], groups.map(&:first)
    assert(groups.all? { |_, body| body.scan('class="note-sound"').size == 1 }, "one whole-clip button per group")
    chips = groups.first.last.scan(%r{<button[^>]*class="note-sound-part"[^>]*>\s*([^<]+?)\s*</button>}m).flatten
    assert_equal ["440 Hz", "444 Hz", "Both"], chips
    srcs = page.scan(%r{<button[^>]*class="note-sound(?:-part)?"[^>]*data-src="([^"]+)"}m).flatten
    assert_equal 5 + 13, srcs.size
    assert_includes srcs, "/assets/audio/notes/your-favourite-edm-is-full-of-beats/beats-440-444.3.m4a"
    srcs.each { |src| assert File.exist?("_site#{src}"), "#{src} not published" }
    refute_includes html("notes/an-optician-for-the-universe/index.html"), 'class="note-sounds"'
  end

  # A clip that is one continuous sound gets no chips.
  def test_single_sound_clips_have_no_chips
    groups = sound_groups(html("notes/the-vocoder-started-as-a-phone-trick/index.html"))
    assert_equal %w[2 3 4 10 10 10], groups.map(&:first)
    chip_counts = groups.map { |_, body| body.scan('class="note-sound-part"').size }
    assert_equal [3, 2, 0, 0, 0, 2], chip_counts # voder, vocoder and talk box are one sound each
  end

  # [slide, html] for each clip group in a topic page's sound box.
  def sound_groups(page)
    box = page[%r{<div class="note-sounds".*?</script>}m]
    refute_nil box, "sound box missing"
    box.split('<div class="note-sound-group"').drop(1).map { |g| [g[/\A\s*data-slide="(\d+)"/, 1], g] }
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
