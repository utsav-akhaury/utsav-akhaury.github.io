require "minitest/autorun"
require "yaml"

class NotesWorkflowTest < Minitest::Test
  # A push that only replaces a topic's PDF (or the plugin) must still deploy.
  def test_deploy_runs_when_notes_or_plugins_change
    workflow = YAML.load_file(File.expand_path("../.github/workflows/deploy.yml", __dir__))
    triggers = workflow["on"] || workflow[true] # YAML 1.1 reads the bare key `on` as true
    %w[push pull_request].each do |event|
      paths = triggers.fetch(event).fetch("paths")
      assert_includes paths, "_notes/**", "#{event} paths"
      assert_includes paths, "_plugins/**", "#{event} paths"
    end
  end
end
