# Turns each _notes/<slug>.pdf into 1080px-wide slide images at
# assets/img/notes/<slug>/01.jpg … NN.jpg, using poppler's pdftoppm.
# The images are generated (gitignored); the PDF is the source of truth.

require "cgi"
require "digest"
require "fileutils"
require "open3"
require "tmpdir"

module NotesSlides
  WIDTH = 1080
  STAMP = ".source-sha256".freeze
  JPEG_QUALITY = 90
  SHARE = "share.jpg".freeze # 1200x630 link-preview card: the cover centred on its own background colour

  class Error < StandardError; end

  module_function

  def warn(msg)
    Jekyll.logger.warn("NotesSlides:", msg)
  end

  def poppler_available?
    _out, _err, status = Open3.capture3("pdftoppm", "-v")
    status.success?
  rescue Errno::ENOENT
    false
  end

  def up_to_date?(pdf_path, out_dir)
    stamp = File.join(out_dir, STAMP)
    File.exist?(File.join(out_dir, "01.jpg")) &&
      File.exist?(stamp) &&
      File.read(stamp).strip == Digest::SHA256.file(pdf_path).hexdigest
  end

  # ImageMagick 7 ships `magick`; Ubuntu's ImageMagick 6 (CI) ships `convert`.
  def imagemagick
    return @imagemagick if defined?(@imagemagick)

    @imagemagick = [["magick"], ["convert"]].find do |cmd|
      Open3.capture3(*cmd, "-version")[2].success?
    rescue Errno::ENOENT
      false
    end
  end

  def make_share_image(out_dir)
    cover = File.join(out_dir, "01.jpg")
    return false unless File.exist?(cover) && imagemagick

    colour, _err, status = Open3.capture3(*imagemagick, cover, "-format", "%[pixel:p{4,4}]", "info:")
    colour = status.success? && !colour.strip.empty? ? colour.strip : "#16151f"
    _out, err, status = Open3.capture3(*imagemagick, cover, "-resize", "x630", "-background", colour,
                                       "-gravity", "center", "-extent", "1200x630", "-quality", "88",
                                       File.join(out_dir, SHARE))
    warn("share image failed for #{out_dir}: #{err.strip}") unless status.success?
    status.success?
  end

  def slide_paths(out_dir)
    Dir.glob(File.join(out_dir, "[0-9][0-9].jpg")).sort
  end

  def render(pdf_path, out_dir)
    if up_to_date?(pdf_path, out_dir)
      make_share_image(out_dir) unless File.exist?(File.join(out_dir, SHARE))
      return slide_paths(out_dir)
    end

    Dir.mktmpdir("notes-slides") do |tmp|
      args = ["pdftoppm", "-jpeg", "-jpegopt", "quality=#{JPEG_QUALITY}",
              "-scale-to-x", WIDTH.to_s, "-scale-to-y", "-1", pdf_path, File.join(tmp, "p")]
      _out, err, status = Open3.capture3(*args)
      raise Error, "pdftoppm failed for #{pdf_path}: #{err.strip}" unless status.success?

      # pdftoppm's zero-padding depends on the page count, so sort numerically.
      pages = Dir.glob(File.join(tmp, "p-*.jpg")).sort_by { |f| File.basename(f, ".jpg").split("-").last.to_i }
      raise Error, "pdftoppm produced no pages for #{pdf_path}" if pages.empty?

      FileUtils.mkdir_p(out_dir)
      FileUtils.rm_f(Dir.glob(File.join(out_dir, "*.jpg")))
      pages.each_with_index { |page, i| FileUtils.mv(page, File.join(out_dir, format("%02d.jpg", i + 1))) }
    end
    File.write(File.join(out_dir, STAMP), Digest::SHA256.file(pdf_path).hexdigest)
    make_share_image(out_dir)
    slide_paths(out_dir)
  end

  def render_all(source_dir)
    pdfs = Dir.glob(File.join(source_dir, "_notes", "*.pdf"))
    images_root = File.join(source_dir, "assets", "img", "notes")
    slugs = pdfs.map { |pdf| File.basename(pdf, ".pdf") }
    Dir.glob(File.join(images_root, "*")).each do |dir|
      FileUtils.rm_rf(dir) if File.directory?(dir) && !slugs.include?(File.basename(dir))
    end
    return {} if pdfs.empty?

    unless poppler_available?
      warn("pdftoppm not found, so slides were not generated. Install poppler (macOS: brew install poppler).")
      return {}
    end

    pdfs.each_with_object({}) do |pdf, counts|
      slug = File.basename(pdf, ".pdf")
      counts[slug] = render(pdf, File.join(images_root, slug)).size
    rescue Error => e
      warn(e.message)
    end
  end

  # "alt" comes back HTML-escaped: figure.liquid writes it straight into alt="…".
  def slides_for(slug, count, title, alts)
    alts = Array(alts)
    (1..count).map do |n|
      alt = alts[n - 1]
      alt = "#{title}, slide #{n} of #{count}" unless alt.is_a?(String) && !alt.strip.empty?
      { "path" => "assets/img/notes/#{slug}/#{format('%02d', n)}.jpg", "alt" => CGI.escapeHTML(alt) }
    end
  end

  # "slides 3–5, 7 and 8": which slides have sound clips, for the hint on slide 1.
  # Runs of three or more become a range; shorter runs are listed one by one.
  def slide_list(numbers)
    nums = numbers.map(&:to_i).uniq.sort
    return "" if nums.empty?

    parts = nums.slice_when { |a, b| b != a + 1 }.flat_map do |run|
      run.size >= 3 ? ["#{run.first}–#{run.last}"] : run.map(&:to_s)
    end
    list = parts.size == 1 ? parts.first : "#{parts[0..-2].join(', ')} and #{parts.last}"
    "#{nums.size == 1 ? 'slide' : 'slides'} #{list}"
  end

  # Attaches slide data to each notes doc and keeps PDFs out of _site
  # unless the topic opts in with `download: true`.
  def attach(site)
    collection = site.collections["notes"]
    return unless collection

    docs = collection.docs.to_h { |doc| [doc.basename_without_ext, doc] }
    poppler = nil
    docs.each do |slug, doc|
      count = slide_paths(File.join(site.source, "assets", "img", "notes", slug)).size
      # Without poppler, render_all has already said why there are no slides.
      if count.zero? && (poppler = poppler.nil? ? poppler_available? : poppler)
        warn("#{slug}: no slides. Put the PDF at _notes/#{slug}.pdf (same name as the .md).")
      end
      alts = doc.data["alt"]
      if alts.is_a?(Array) && alts.size > count
        warn("#{slug}: #{alts.size} alt texts but #{count} slides; extra alt texts are ignored.")
      end
      doc.data["slides"] = slides_for(slug, count, doc.data["title"], alts)
      sounds = doc.data["sounds"]
      doc.data["sound_slides"] = slide_list(sounds.map { |s| s["slide"] }) if sounds.is_a?(Array) && !sounds.empty?
      if count.positive?
        image = File.exist?(File.join(site.source, "assets", "img", "notes", slug, SHARE)) ? SHARE : "01.jpg"
        doc.data["og_image"] = "#{site.config['url']}#{site.config['baseurl']}/assets/img/notes/#{slug}/#{image}"
      end
    end

    collection.files.select { |f| f.extname.casecmp?(".pdf") }.each do |file|
      doc = docs[file.basename]
      unless doc
        warn("_notes/#{file.name} has no matching _notes/#{file.basename}.md, so its slides aren't shown anywhere.")
      end
      if doc && doc.data["download"] == true
        doc.data["pdf_url"] = file.url
      else
        collection.files.delete(file)
        site.static_files.delete(file)
      end
    end
  end
end

if defined?(Jekyll::Hooks)
  Jekyll::Hooks.register :site, :after_reset do |site|
    NotesSlides.render_all(site.source)
  rescue StandardError => e
    NotesSlides.warn(e.message)
  end

  Jekyll::Hooks.register :site, :post_read do |site|
    NotesSlides.attach(site)
  rescue StandardError => e
    NotesSlides.warn(e.message)
  end
end
