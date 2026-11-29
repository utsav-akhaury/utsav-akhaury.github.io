# Checks the built site in _site/. Run from the repo root after `bundle exec jekyll build`.
require "minitest/autorun"

class NotesSiteTest < Minitest::Test
  SLUG = "how-sound-taught-me-pixels".freeze
  TOPIC = "_site/notes/#{SLUG}/index.html".freeze

  def setup
    assert File.exist?(TOPIC), "#{TOPIC} was not built"
    @page = File.read(TOPIC)
  end

  def test_topic_page_has_13_slides_with_alt
    assert_equal 13, @page.scan("<swiper-slide").size
    assert_includes @page, 'alt="Foldover = moiré: harmonics above the sampling limit fold back as fake notes; aliased rings; wheels spinning backwards."'
  end

  def test_topic_page_shows_meta_and_intro
    assert_includes @page, "13 slides"
    assert_includes @page, "Here are 10 overlaps, and counting."
  end

  def test_topic_text_starts_with_description
    article = @page[@page.index("<article>")..]
    lead = article.index("Every plugin in my DAW has a twin in computer vision.")
    refute_nil lead, "description missing from the text under the slides"
    assert_operator lead, :<, article.index("Curiosity about electronic music")
  end

  # Without a reserved height, every lazy image is 0px tall, sits in the first
  # viewport, and downloads on page load.
  def test_slide_and_cover_images_reserve_4_by_5_space
    assert_match(%r!swiper-container\.note-slides img\s*\{[^}]*aspect-ratio:\s*4\s*/\s*5!, @page)
    assert_match(%r!\.note-card img\s*\{[^}]*aspect-ratio:\s*4\s*/\s*5!, File.read("_site/notes/index.html"))
  end

  def test_webp_variants_generated
    assert File.exist?("_site/assets/img/notes/#{SLUG}/01-800.webp")
  end

  def test_pdf_not_published_by_default
    refute File.exist?("_site/notes/#{SLUG}.pdf")
    refute_includes @page, "Download PDF"
  end

  def test_og_image_is_cover
    assert_includes @page, %(content="https://utsav-akhaury.github.io/assets/img/notes/#{SLUG}/01.jpg")
  end

  def test_swiper_script_loaded
    assert_includes @page, "swiper-element-bundle.min.js"
  end

  def test_index_lists_topic_with_cover
    index = File.read("_site/notes/index.html")
    assert_includes index, %(href="/notes/#{SLUG}/")
    assert_includes index, "#{SLUG}/01"
    assert_includes index, "How sound taught me pixels"
  end

  def test_index_lists_topics_oldest_first
    index = File.read("_site/notes/index.html")
    first = index.index('note-card-title">How sound taught me pixels')
    second = index.index('note-card-title">If astrophysicists built guitar pedals')
    refute_nil first
    refute_nil second
    assert_operator first, :<, second
  end

  def test_navbar_has_notes_after_music
    home = File.read("_site/index.html")
    music = home.index('href="/music/"')
    notes = home.index('href="/notes/"')
    refute_nil music
    refute_nil notes, "navbar has no Notes link"
    assert_operator music, :<, notes
  end
end
