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
