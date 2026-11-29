# Turns each _notes/<slug>.pdf into 1080px-wide slide images at
# assets/img/notes/<slug>/01.jpg … NN.jpg, using poppler's pdftoppm.
# The images are generated (gitignored); the PDF is the source of truth.

require "digest"
require "fileutils"
require "open3"
require "tmpdir"

module NotesSlides
  WIDTH = 1080
  STAMP = ".source-sha256".freeze
  JPEG_QUALITY = 90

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

  def slide_paths(out_dir)
    Dir.glob(File.join(out_dir, "[0-9][0-9].jpg")).sort
  end

  def render(pdf_path, out_dir)
    return slide_paths(out_dir) if up_to_date?(pdf_path, out_dir)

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

  def slides_for(slug, count, title, alts)
    alts = Array(alts)
    (1..count).map do |n|
      alt = alts[n - 1]
      alt = "#{title}, slide #{n} of #{count}" unless alt.is_a?(String) && !alt.strip.empty?
      { "path" => "assets/img/notes/#{slug}/#{format('%02d', n)}.jpg", "alt" => alt }
    end
  end
end
