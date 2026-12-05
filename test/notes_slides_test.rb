require "minitest/autorun"
require "jekyll"
require "tmpdir"
require "fileutils"
require_relative "../_plugins/notes-slides"

class NotesSlidesTest < Minitest::Test
  def setup
    @tmp = Dir.mktmpdir("notes-slides")
  end

  def teardown
    FileUtils.rm_rf(@tmp)
  end

  # Minimal valid PDF with blank pages (poppler needs a correct xref table).
  def write_pdf(path, pages:, size: [400, 500])
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [#{(0...pages).map { |i| "#{i + 3} 0 R" }.join(' ')}] /Count #{pages} >>"]
    pages.times { objs << "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 #{size.join(' ')}] >>" }
    out = +"%PDF-1.4\n"
    offsets = objs.each_with_index.map do |o, i|
      off = out.bytesize
      out << "#{i + 1} 0 obj\n#{o}\nendobj\n"
      off
    end
    xref = out.bytesize
    out << "xref\n0 #{objs.size + 1}\n0000000000 65535 f \n"
    offsets.each { |off| out << format("%010d 00000 n \n", off) }
    out << "trailer\n<< /Size #{objs.size + 1} /Root 1 0 R >>\nstartxref\n#{xref}\n%%EOF\n"
    FileUtils.mkdir_p(File.dirname(path))
    File.binwrite(path, out)
  end

  def width_of(path)
    IO.popen(["magick", "identify", "-format", "%w", path], &:read).to_i
  end

  def jpg_names(dir)
    Dir.children(dir).select { |f| f.match?(/\A\d+\.jpg\z/) }.sort # slides only, not share.jpg
  end

  def require_poppler
    skip "poppler missing" unless NotesSlides.poppler_available?
  end

  def test_slides_for_uses_alt_then_fallback
    slides = NotesSlides.slides_for("demo", 3, "Demo", ["First", "  "])
    assert_equal %w[01 02 03].map { |n| "assets/img/notes/demo/#{n}.jpg" }, slides.map { _1["path"] }
    assert_equal ["First", "Demo, slide 2 of 3", "Demo, slide 3 of 3"], slides.map { _1["alt"] }
  end

  def test_slides_for_ignores_extra_alts_and_nil
    assert_equal 1, NotesSlides.slides_for("d", 1, "D", %w[a b]).size
    assert_equal ["D, slide 1 of 2", "D, slide 2 of 2"], NotesSlides.slides_for("d", 2, "D", nil).map { _1["alt"] }
    assert_equal [], NotesSlides.slides_for("d", 0, "D", nil)
  end

  # The slide-1 hint names the slides that have sound, the way a person would write them.
  def test_slide_list_reads_like_a_sentence
    assert_equal "slide 3", NotesSlides.slide_list([3])
    assert_equal "slide 4", NotesSlides.slide_list([4, 4])
    assert_equal "slides 3 and 4", NotesSlides.slide_list([4, 3])
    assert_equal "slides 3–5, 7 and 8", NotesSlides.slide_list([3, 4, 5, 7, 8])
    assert_equal "slides 3, 4, 6 and 8", NotesSlides.slide_list([3, 4, 6, 8])
    assert_equal "slides 2–13", NotesSlides.slide_list((2..13).to_a)
    assert_equal "", NotesSlides.slide_list([])
  end

  def test_slides_for_escapes_quotes_for_html_attributes
    slides = NotesSlides.slides_for("d", 2, 'My "deck"', ['The word "aliasing"'])
    assert_equal "The word &quot;aliasing&quot;", slides[0]["alt"]
    assert_equal "My &quot;deck&quot;, slide 2 of 2", slides[1]["alt"]
  end

  # Builds a throwaway Jekyll site from @tmp so the plugin's hooks run for real.
  def read_site
    config = Jekyll.configuration(
      "source" => @tmp,
      "destination" => File.join(@tmp, "_site"),
      "collections" => { "notes" => { "output" => true, "permalink" => "/notes/:name/" } }
    )
    Jekyll::Site.new(config).tap(&:read)
  end

  def test_attach_warns_for_topic_without_pdf
    require_poppler
    FileUtils.mkdir_p(File.join(@tmp, "_notes"))
    File.write(File.join(@tmp, "_notes", "lonely.md"), "---\ntitle: Lonely\n---\n")
    _out, err = capture_subprocess_io { read_site }
    assert_match(/lonely: no slides/, err)
  end

  def test_attach_warns_for_pdf_without_topic
    require_poppler
    write_pdf(File.join(@tmp, "_notes", "Orphan Deck.pdf"), pages: 1)
    _out, err = capture_subprocess_io { read_site }
    assert_match(/Orphan Deck\.pdf has no matching/, err)
  end

  def test_render_produces_numbered_jpgs_at_1080
    require_poppler
    [[400, 500], [2160, 2700]].each do |size|
      pdf = File.join(@tmp, "deck-#{size[0]}.pdf")
      out = File.join(@tmp, "out-#{size[0]}")
      write_pdf(pdf, pages: 12, size: size)
      paths = NotesSlides.render(pdf, out)
      expected = (1..12).map { |n| format("%02d.jpg", n) }
      assert_equal expected, paths.map { File.basename(_1) }
      assert_equal expected, jpg_names(out)
      assert_equal 1080, width_of(File.join(out, "01.jpg"))
    end
  end

  def test_render_makes_a_wide_share_image
    require_poppler
    pdf = File.join(@tmp, "deck.pdf")
    out = File.join(@tmp, "out")
    write_pdf(pdf, pages: 2)
    NotesSlides.render(pdf, out)
    share = File.join(out, "share.jpg")
    assert File.exist?(share), "share.jpg missing"
    assert_equal "1200x630", IO.popen(["magick", "identify", "-format", "%wx%h", share], &:read)
  end

  def test_render_skips_when_up_to_date
    require_poppler
    pdf = File.join(@tmp, "deck.pdf")
    out = File.join(@tmp, "out")
    write_pdf(pdf, pages: 2)
    NotesSlides.render(pdf, out)
    before = File.mtime(File.join(out, "01.jpg"))
    sleep 1.1
    NotesSlides.render(pdf, out)
    assert_equal before, File.mtime(File.join(out, "01.jpg"))
  end

  def test_render_removes_stale_pages
    require_poppler
    pdf = File.join(@tmp, "deck.pdf")
    out = File.join(@tmp, "out")
    write_pdf(pdf, pages: 3)
    NotesSlides.render(pdf, out)
    write_pdf(pdf, pages: 2)
    NotesSlides.render(pdf, out)
    assert_equal %w[01.jpg 02.jpg], jpg_names(out)
  end

  def test_render_rerenders_when_content_changes_despite_older_mtime
    require_poppler
    pdf = File.join(@tmp, "deck.pdf")
    out = File.join(@tmp, "out")
    write_pdf(pdf, pages: 2)
    NotesSlides.render(pdf, out)
    write_pdf(pdf, pages: 3)
    File.utime(Time.at(0), Time.at(0), pdf)
    NotesSlides.render(pdf, out)
    assert_equal %w[01.jpg 02.jpg 03.jpg], jpg_names(out)
  end

  def test_render_handles_spaces_in_path
    require_poppler
    pdf = File.join(@tmp, "my deck.pdf")
    out = File.join(@tmp, "out dir")
    write_pdf(pdf, pages: 1)
    NotesSlides.render(pdf, out)
    assert_equal %w[01.jpg], jpg_names(out)
  end

  def test_render_raises_on_corrupt_pdf
    require_poppler
    pdf = File.join(@tmp, "bad.pdf")
    File.write(pdf, "not a pdf")
    assert_raises(NotesSlides::Error) { NotesSlides.render(pdf, File.join(@tmp, "out")) }
  end

  def test_render_all_skips_corrupt_pdf_and_continues
    require_poppler
    write_pdf(File.join(@tmp, "_notes", "good.pdf"), pages: 2)
    File.write(File.join(@tmp, "_notes", "bad.pdf"), "not a pdf")
    assert_equal({ "good" => 2 }, NotesSlides.render_all(@tmp))
    assert File.exist?(File.join(@tmp, "assets/img/notes/good/02.jpg"))
  end

  def test_render_all_removes_orphan_image_dirs
    require_poppler
    write_pdf(File.join(@tmp, "_notes", "kept.pdf"), pages: 1)
    orphan = File.join(@tmp, "assets/img/notes/gone")
    FileUtils.mkdir_p(orphan)
    File.write(File.join(orphan, "01.jpg"), "x")
    NotesSlides.render_all(@tmp)
    refute Dir.exist?(orphan)
    assert Dir.exist?(File.join(@tmp, "assets/img/notes/kept"))
  end

  def test_render_all_without_poppler_warns_and_returns_empty
    write_pdf(File.join(@tmp, "_notes", "deck.pdf"), pages: 1)
    empty_bin = Dir.mktmpdir("empty-path")
    old_path = ENV["PATH"]
    ENV["PATH"] = empty_bin
    assert_equal({}, NotesSlides.render_all(@tmp))
  ensure
    ENV["PATH"] = old_path
    FileUtils.rm_rf(empty_bin) if empty_bin
  end
end
