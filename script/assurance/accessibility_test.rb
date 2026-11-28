require_relative "../../test/application_system_test_case"
require "json"

class AccessibilityAssuranceTest < ApplicationSystemTestCase
  {
    "marketplace" => :root_path,
    "sign-in" => :new_session_path,
    "registration" => :new_registration_path
  }.each do |name, route|
    test "WCAG automated checks on #{name}" do
      visit public_send(route)
      assert_selector "main"
      page.execute_script(File.read(ENV.fetch("AXE_SOURCE")))
      result = Capybara.using_wait_time(30) do
        page.evaluate_async_script(<<~JS)
          const done = arguments[arguments.length - 1];
          axe.run(document, {
            runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] }
          }).then(done, error => done({ error: String(error) }));
        JS
      end
      File.write("tmp/assurance/axe-#{name}.json", JSON.pretty_generate(result))
      assert_nil result["error"], "axe-core did not complete"
      assert_kind_of Array, result.fetch("violations")
      assert_operator result.fetch("passes").size, :>, 0, "No accessibility rules evaluated"
      violations = result.fetch("violations")
      puts "#{name}: #{violations.size} violations; #{result.fetch("incomplete").size} manual-review candidates"
      assert_empty violations, violations.map { |v| "#{v.fetch("id")}: #{v.fetch("help")}" }.join("\n")
    end
  end
end
