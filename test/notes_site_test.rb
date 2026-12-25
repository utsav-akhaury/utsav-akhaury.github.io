# Checks the built site in _site/. Run from the repo root after `bundle exec jekyll build`.
require "minitest/autorun"
require "yaml"
require "date"

class NotesSiteTest < Minitest::Test
  SLUG = "how-sound-taught-me-pixels".freeze
  TOPIC = "_site/notes/#{SLUG}/index.html".freeze

  def setup
    assert File.exist?(TOPIC), "#{TOPIC} was not built"
    @page = File.read(TOPIC)
  end

  def test_topic_page_has_13_slides_with_alt
    assert_equal 13, @page.scan("<swiper-slide").size
    assert_includes @page, 'alt="Foldover = moiré: harmonics above the Nyquist limit fold back as fake notes; aliased rings; wheels spinning backwards."'
  end

  def test_topic_page_shows_meta_and_intro
    assert_includes @page, "13 slides"
    assert_includes @page, "Here are 10 overlaps, and counting."
  end

  def test_slides_are_pinch_zoomable
    container = @page[/<swiper-container[^>]*>/]
    assert_includes container, 'zoom="true"'
    assert_includes container, 'zoom-max-ratio="3"'
    assert_equal 13, @page.scan('<div class="swiper-zoom-container">').size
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

  # Swiper's zoom wrapper is a centring flexbox: without full width, each
  # figure shrinks to 0px before its image loads, and every slide loads at once.
  def test_zoom_wrapper_keeps_slides_full_width
    assert_match(%r!\.swiper-zoom-container\s*>\s*figure\s*\{[^}]*width:\s*100%!, @page)
  end

  # Touch screens swipe; the side arrows only cover slide content there.
  def test_arrows_hidden_on_touch_screens
    assert_match(/\(pointer:\s*coarse\)[^{]*\{\s*swiper-container\.note-slides::part\(button-prev\)/, @page)
    assert_includes @page, "swiper-container.note-slides::part(button-next)"
  end

  def test_arrows_are_grey_and_fade_until_hover
    assert_includes @page, "--swiper-navigation-color: var(--global-text-color-light)"
    assert_match(/@keyframes note-arrows-fade/, @page)
    assert_match(/swiper-container\.note-slides:hover::part\(button-prev\)[^{]*\{[^}]*animation:\s*none/, @page)
  end

  def test_webp_variants_generated
    assert File.exist?("_site/assets/img/notes/#{SLUG}/01-800.webp")
  end

  def test_pdf_not_published_by_default
    refute File.exist?("_site/notes/#{SLUG}.pdf")
    refute_includes @page, "Download PDF"
  end

  # Wide (1200x630) share image so link previews don't crop the 4:5 cover's title.
  def test_og_image_is_wide_share_card
    assert_includes @page, %(content="https://utsav-akhaury.github.io/assets/img/notes/#{SLUG}/share.jpg")
    assert_includes @page, %(<meta name="twitter:card" content="summary_large_image">)
    assert File.exist?("_site/assets/img/notes/#{SLUG}/share.jpg")
  end

  def test_large_previews_only_where_a_wide_image_exists
    notes = File.read("_site/notes/index.html")
    assert_includes notes, %(og:image" content="https://utsav-akhaury.github.io/assets/img/og/notes.jpg")
    assert_includes notes, %(<meta name="twitter:card" content="summary_large_image">)
    music = File.read("_site/music/index.html")
    assert_includes music, %(og:image" content="https://utsav-akhaury.github.io/assets/img/og/music.jpg")
    assert_includes music, %(<meta name="twitter:card" content="summary_large_image">)
    about = File.read("_site/index.html")
    assert_includes about, %(<meta name="twitter:card" content="summary">)
  end

  def ordered_slugs
    Dir.glob("_notes/*.md").sort_by { |md| front_matter(md)["order"] }.map { |md| File.basename(md, ".md") }
  end

  def pager(slug)
    html = File.read("_site/notes/#{slug}/index.html")
    html[/<nav class="note-pager".*?<\/nav>/m] || ""
  end

  def test_topic_pages_link_previous_and_next
    slugs = ordered_slugs
    first, second, third, last, before_last = slugs[0], slugs[1], slugs[2], slugs[-1], slugs[-2]
    refute_includes pager(first), "Previous"
    assert_match(%r{href="/notes/#{second}/"[^>]*>.*Next}m, pager(first))
    assert_match(%r{href="/notes/#{first}/"[^>]*>.*Previous}m, pager(second))
    assert_match(%r{href="/notes/#{third}/"[^>]*>.*Next}m, pager(second))
    assert_match(%r{href="/notes/#{before_last}/"[^>]*>.*Previous}m, pager(last))
    refute_includes pager(last), "Next"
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

  # Topics carry an `order:` number; the index follows it, not dates.
  def test_index_follows_order_field
    orders = Dir.glob("_notes/*.md").to_h do |md|
      [File.basename(md, ".md"), YAML.safe_load(File.read(md).split(/^---\s*$/)[1], permitted_classes: [Date, Time])["order"]]
    end
    orders.each { |slug, order| assert_kind_of Numeric, order, "#{slug} has no order" }
    expected = orders.sort_by { |_slug, order| order }.map(&:first)
    index = File.read("_site/notes/index.html")
    actual = index.scan(%r{href="/notes/([a-z0-9-]+)/"}).flatten.uniq
    assert_equal expected, actual
  end

  LENSES = {
    "signal-processing" => %w[how-sound-taught-me-pixels how-jazz-taught-me-multi-resolution-analysis how-mp3-taught-me-jpeg the-vocoder-started-as-a-phone-trick sample-rate-is-resolution mastering-is-photo-editing the-bass-that-isnt-there the-endlessly-rising-tone vinyls-eq-is-gamma-correction auto-tune-came-from-oil-exploration],
    "astro" => %w[if-astrophysicists-built-guitar-pedals an-optician-for-the-universe the-universe-plays-in-tune],
    "physics" => %w[physics-did-it-first your-favourite-edm-is-full-of-beats the-universe-plays-in-tune every-mix-is-a-3d-scene sound-plus-sound-equals-silence your-room-is-an-eq zoom-doesnt-compress-distance-does],
    "math" => %w[8-flavours-of-major-and-minor negative-harmony two-mirrors 4-doors-into-c the-brightness-ladder harmonic-minors-ladder i-accidentally-discovered-a-scale the-circle-of-fifths-hides-a-keyboard],
    "ai" => %w[how-music-taught-me-gradient-descent your-ai-audio-tools-have-image-twins diffusion-models-are-filter-sweeps an-optician-for-the-universe music-through-computer-vision attention-is-all-your-bass-needs],
  }.freeze

  MUSIC = {
    "production" => %w[how-sound-taught-me-pixels sample-rate-is-resolution mastering-is-photo-editing how-mp3-taught-me-jpeg the-vocoder-started-as-a-phone-trick if-astrophysicists-built-guitar-pedals physics-did-it-first your-favourite-edm-is-full-of-beats every-mix-is-a-3d-scene your-ai-audio-tools-have-image-twins diffusion-models-are-filter-sweeps music-through-computer-vision attention-is-all-your-bass-needs sound-plus-sound-equals-silence the-bass-that-isnt-there the-endlessly-rising-tone vinyls-eq-is-gamma-correction your-room-is-an-eq auto-tune-came-from-oil-exploration zoom-doesnt-compress-distance-does],
    "theory" => %w[how-jazz-taught-me-multi-resolution-analysis the-universe-plays-in-tune how-music-taught-me-gradient-descent 8-flavours-of-major-and-minor negative-harmony two-mirrors 4-doors-into-c the-brightness-ladder harmonic-minors-ladder i-accidentally-discovered-a-scale 8-things-that-make-me-love-a-song-instantly the-circle-of-fifths-hides-a-keyboard],
  }.freeze

  def front_matter(path)
    YAML.safe_load(File.read(path).split(/^---\s*$/)[1], permitted_classes: [Date, Time])
  end

  def test_every_topic_has_its_music_side_and_lens
    topics = Dir.glob("_notes/*.md").to_h { |md| [File.basename(md, ".md"), front_matter(md)] }
    expected_lens = Hash.new { |h, k| h[k] = [] }
    LENSES.each { |key, slugs| slugs.each { |slug| expected_lens[slug] << key } }
    expected_music = MUSIC.flat_map { |key, slugs| slugs.map { |slug| [slug, key] } }.to_h
    topics.each do |slug, fm|
      assert_equal expected_lens[slug].sort, Array(fm["category"]).sort, "#{slug} lens"
      expected_music[slug] ? assert_equal(expected_music[slug], fm["music"], "#{slug} music") : assert_nil(fm["music"], "#{slug} music")
      assert_operator Array(fm["category"]).size, :<=, 2, "#{slug} has at most 2 lenses"
    end
    page = front_matter("_pages/notes.md")
    assert_equal %w[production theory], page["music_filters"].map { _1["key"] }
    assert_equal %w[Production Theory], page["music_filters"].map { _1["label"] }
    assert_equal %w[signal-processing astro physics math ai], page["lenses"].map { _1["key"] }
    assert_equal ["Signal processing", "Astro", "Physics", "Math", "AI/ML"], page["lenses"].map { _1["label"] }
  end

  def index_html
    File.read("_site/notes/index.html")
  end

  def pill_counts(group)
    index_html.scan(%r{<button[^>]*class="note-filter"[^>]*data-group="#{group}"[^>]*data-filter="([^"]+)"[^>]*>.*?<span class="note-filter-count">(\d+)</span>}m)
  end

  # No "All" pill: tapping a selected pill clears it; the rows hold only real choices.
  def test_filter_pills_render_with_counts
    refute_includes index_html, 'data-filter="all"'
    assert_equal [%w[production 20], %w[theory 12]], pill_counts("music")
    assert_equal [%w[signal-processing 10], %w[astro 3], %w[physics 7], %w[math 8], %w[ai 6]], pill_counts("lens")
  end

  def test_filter_rows_are_labelled_music_then_lens
    labels = index_html.scan(%r{<span class="note-filter-label"[^>]*>([^<]+)</span>}).flatten
    assert_equal %w[Music Lens], labels
  end

  def test_cards_carry_their_music_side_and_lens
    html = index_html
    assert_equal 33, html.scan('class="note-card"').size
    assert_match(%r{<a class="note-card" data-music="" data-category="astro ai" href="/notes/an-optician-for-the-universe/"}, html)
    assert_match(%r{<a class="note-card" data-music="theory" data-category="astro physics" href="/notes/the-universe-plays-in-tune/"}, html)
    assert_match(%r{<a class="note-card" data-music="theory" data-category="math" href="/notes/negative-harmony/"}, html)
    assert_match(%r{<a class="note-card" data-music="theory" data-category="" href="/notes/8-things-that-make-me-love-a-song-instantly/"}, html)
  end

  def test_filters_hidden_until_script_runs
    html = index_html
    assert_match(/<div class="note-filters"[^>]*\bhidden\b/, html)
    assert_match(/<p class="note-empty"[^>]*\bhidden\b/, html)
    refute_match(/<a class="note-card"[^>]*\bhidden\b/, html)
  end

  # These elements set display, which would beat the browser's own [hidden] style.
  def test_hidden_elements_stay_hidden
    %w[note-card note-filters note-empty].each do |cls|
      assert_match(/\.#{cls}\[hidden\]\s*\{[^}]*display:\s*none/, index_html, cls)
    end
  end

  def test_topic_page_shows_no_date
    refute_match(/Nov \d+, 2026/, @page[@page.index("<body")..])
  end

  # The cover slide already shows the title, so cards are just the cover.
  def test_index_cards_show_only_covers
    index = File.read("_site/notes/index.html")
    refute_includes index, "note-card-title"
    refute_includes index, "note-card-date"
  end

  def test_index_shows_tagline_under_heading
    index = File.read("_site/notes/index.html")
    assert_includes index, '<p class="post-description">Music through the lens of physics, math, and AI — in search of a theory of everything.</p>'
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
