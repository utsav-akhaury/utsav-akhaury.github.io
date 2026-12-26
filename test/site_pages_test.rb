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

  # Sound clips. One that plays whole names its `file`; a split one names the stem of its
  # parts (`name`: <name>.1.m4a, <name>.2.m4a, ...) and has no whole-clip file. Nothing else on disk.
  def test_sound_clips_point_to_real_files_on_real_slides
    entries = split = parts = 0
    referenced = []
    Dir.glob("_notes/*.md").each do |md|
      fm = front_matter(md)
      slug = File.basename(md, ".md")
      dir = "assets/audio/notes/#{slug}"
      Array(fm["sounds"]).each do |s|
        entries += 1
        assert_includes 1..fm["alt"].size, s["slide"], "#{slug}: slide #{s["slide"]} out of range"
        refute_empty s["label"].to_s, "#{slug}: clip without a label"
        if s["parts"]
          split += 1
          assert s["name"] && !s["file"], "#{slug}: a split clip names its parts' stem, not a file"
          s["parts"].each_with_index do |label, i|
            parts += 1
            refute_empty label.to_s, "#{slug}/#{s["name"]}: part #{i + 1} without a label"
            referenced << "#{dir}/#{s["name"]}.#{i + 1}.m4a"
          end
        else
          assert s["file"] && !s["name"], "#{slug}: a whole clip names its file"
          referenced << "#{dir}/#{s["file"]}"
        end
      end
    end
    referenced.each { |f| assert File.exist?(f), "#{f} missing" }
    assert_equal referenced.sort, Dir.glob("assets/audio/notes/**/*.m4a").sort, "audio files nothing points to"
    assert_equal [223, 118, 315], [entries, split, parts]
  end

  # Levels (tools/notes_audio.py, 2026-12-07): each clip (a split clip's parts together) at
  # -11 LUFS as heard, i.e. -14 on a plain meter for a mono file, unless its peaks stop it
  # first; no file's true peak over -1.1 dBTP after encoding.
  def test_clips_are_level_and_peak_safe
    skip "needs ffmpeg" unless system("command -v ffmpeg > /dev/null")
    clips = Dir.glob("_notes/*.md").flat_map do |md|
      dir = "assets/audio/notes/#{File.basename(md, ".md")}"
      Array(front_matter(md)["sounds"]).map do |s|
        s["parts"] ? s["parts"].each_index.map { |i| "#{dir}/#{s["name"]}.#{i + 1}.m4a" } : ["#{dir}/#{s["file"]}"]
      end
    end
    todo, done = Queue.new, Queue.new
    clips.each { |c| todo << c }
    8.times.map { Thread.new { while (c = (todo.pop(true) rescue nil)); done << [c, loudness(c)]; end } }.each(&:join)
    assert_equal 223, done.size
    done.size.times do
      files, (i, tp) = done.pop
      name = files.first.sub(/(\.\d+)?\.m4a\z/, "")
      assert_operator tp, :<=, -1.1, "#{name}: true peak #{tp} dBTP"
      assert_operator i, :<=, -10.5, "#{name}: #{i} LUFS, louder than the target"
      assert(i >= -11.5 || tp >= -1.6, "#{name}: #{i} LUFS with peaks only at #{tp} dBTP, so it could go louder")
    end
  end

  # [integrated LUFS as heard (mono = dual mono), true peak dBTP] of files played back to back.
  def loudness(files)
    chain = "ebur128=peak=true:dualmono=true"
    filt = if files.size > 1
             ["-filter_complex", "#{files.each_index.map { |k| "[#{k}:a]" }.join}concat=n=#{files.size}:v=0:a=1,#{chain}"]
           else
             ["-af", chain]
           end
    out = IO.popen(["ffmpeg", "-nostats", "-hide_banner", *files.flat_map { |f| ["-i", f] }, *filt, "-f", "null", "-"],
                   err: [:child, :out], &:read)
    s = out[/Summary:.*/m]
    [s[/I:\s+(-?[\d.]+) LUFS/, 1].to_f, s[/Peak:\s+(-?[\d.]+) dBFS/, 1].to_f]
  end

  # The user's calls (2026-12-05): a clip whose idea is the flow plays whole (progressions resolving,
  # call and response, the dim7 symmetries, Auto-Tune); parts that stand alone stay split.
  WHOLE = {
    "4-doors-into-c" => %w[dim7-inversions front-door side-door back-door secret-door three-dim7s],
    "8-things-that-make-me-love-a-song-instantly" =>
      %w[call-and-response chromatic-line mario-cadence suspension secondary-dominant tritone-sub],
    "how-jazz-taught-me-multi-resolution-analysis" => %w[two-five-one circle-of-fifths],
    "how-music-taught-me-gradient-descent" => %w[distance-from-home deceptive-cadence global-minimum],
    "i-accidentally-discovered-a-scale" => %w[c7alt-to-f],
    "negative-harmony" => %w[progression-mirrored],
    "the-vocoder-started-as-a-phone-trick" => %w[auto-tune],
  }.freeze
  SPLIT = {
    "the-universe-plays-in-tune" => %w[string-ratios],
    "how-music-taught-me-gradient-descent" => %w[saddle-point mirror-paths],
  }.freeze

  def test_flowing_clips_play_whole_and_standalone_parts_stay_split
    clip = lambda do |slug, name|
      c = Array(front_matter("_notes/#{slug}.md")["sounds"]).find { |s| s["name"] == name || s["file"] == "#{name}.m4a" }
      refute_nil c, "#{slug}/#{name} missing"
      c
    end
    WHOLE.each { |slug, names| names.each { |n| assert_nil clip.call(slug, n)["parts"], "#{slug}/#{n} should play whole" } }
    SPLIT.each { |slug, names| names.each { |n| refute_nil clip.call(slug, n)["parts"], "#{slug}/#{n} should be split" } }
  end

  # The topic page renders one group per clip, tied to its slide and hidden until the script runs.
  # A split clip is its lead line over one button per part; there is no button for the whole.
  def test_topic_page_has_slide_synced_sound_groups
    page = html("notes/your-favourite-edm-is-full-of-beats/index.html")
    assert_match(/<div class="note-sounds"[^>]*\bhidden\b/, page)
    groups = sound_groups(page)
    assert_equal %w[2 3 4 5 6 7 8], groups.map(&:first)
    first = groups.assoc("3").last
    assert_equal "Two notes 4 Hz apart pulse 4 times a second", first[%r{<p class="note-sound-lead"[^>]*>([^<]+)</p>}, 1]
    assert_equal ["440 Hz", "444 Hz", "Both"], first.scan(%r{<span>([^<]+)</span>}).flatten
    srcs = page.scan(%r{<button[^>]*class="note-sound"[^>]*data-src="([^"]+)"}m).flatten
    assert_equal 17, srcs.size
    assert_includes srcs, "/assets/audio/notes/your-favourite-edm-is-full-of-beats/beats-440-444.3.m4a"
    srcs.each { |src| assert File.exist?("_site#{src}"), "#{src} not published" }
    refute_includes html("notes/an-optician-for-the-universe/index.html"), 'class="note-sounds"'
  end

  # A clip that plays whole is one button with its full label, and no lead line.
  def test_whole_clips_are_one_button
    groups = sound_groups(html("notes/the-vocoder-started-as-a-phone-trick/index.html"))
    assert_equal %w[2 3 4 5 6 7 8 10 10 10], groups.map(&:first)
    assert_equal [3, 2, 1, 1, 1, 1, 1, 1, 1, 1], groups.map { |_, g| g.scan('class="note-sound"').size }
    assert_equal [true, true, false, false, false, false, false, false, false, false], groups.map { |_, g| g.include?('class="note-sound-lead"') }
  end

  # [slide, html] for each clip group in a topic page's sound box.
  def sound_groups(page)
    box = page[%r{<div class="note-sounds".*?</script>}m]
    refute_nil box, "sound box missing"
    box.split(/<div\s+class="note-sound-group"/).drop(1).map { |g| [g[/\A\s*data-slide="(\d+)"/, 1], g] }
  end

  # Slide 1 of every topic with clips says where the sound is, so nobody misses the buttons.
  def test_first_slide_says_which_slides_have_sound
    page = html("notes/your-favourite-edm-is-full-of-beats/index.html")
    hint = page[%r{<p class="note-sounds-hint".*?</p>}m]
    refute_nil hint, "slide-1 sound hint missing"
    assert_includes hint, "This note has sound on slides 2–8."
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
    assert_match(%r{<a[^>]*href="/notes/an-optician-for-the-universe/"[^>]*>\s*Plain-language version\s*</a>\s*</div>}, research,
                 "the plain-language pill should be the last button in the thesis's row")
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
