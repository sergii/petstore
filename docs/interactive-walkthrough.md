# Interactive walkthrough experiment

The existing Selenium marketplace search test optionally captures real browser screenshots and target coordinates. The output is a click-through recording, not a live application. Normal test execution does not capture screenshots for this experiment.

Run locally with the existing test dependencies and supported Chrome:

```sh
RAILS_ENV=test bin/rails db:prepare
CAPTURE_WALKTHROUGH=1 SYSTEM_TEST_DRIVER=selenium bin/rails test test/system/marketplace_test.rb -n test_filter_listings
ruby script/walkthrough/build.rb tmp/walkthroughs/find-a-listing
bundle exec ruby script/walkthrough/check_player.rb tmp/walkthroughs/find-a-listing/index.html
```

Open the generated index.html in a browser, or download the interactive walkthrough CI artifact and extract it. The player is standalone and uses embedded PNGs, native buttons, and CSS. The manifest and raw screenshots remain available for other renderers.

The experiment uses synthetic fixtures only. Do not enable this on real customer data. CI also checks hotspot navigation, back, next, restart, terminal state and alignment at two viewport widths in Chromium. This does not establish cross-browser compatibility or accessibility. Video and branching are out of scope.
