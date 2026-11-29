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

## DOM-only comparison

Run the same four checkpoints using the repository's pinned browserless runner:

```sh
bundle exec domstride setup
RAILS_ENV=test bin/rails db:prepare
CAPTURE_WALKTHROUGH=1 SYSTEM_TEST_DRIVER=domstride bin/rails test test/system/marketplace_test.rb -n test_filter_listings
bundle exec ruby script/walkthrough/build_dom.rb tmp/walkthroughs/find-a-listing-dom
```

The capture and build steps do not use Chromium. The result is a reconstructed DOM preview, not pixel evidence. It uses a restricted HTML allowlist, the trusted local stylesheet, a sandboxed inert iframe with no application scripts or network, and explicit target selectors. The search field value is preserved for this synthetic fixture. Do not generalize this capture to customer data. The raw intermediate manifest is sensitive and must never be published; the builder replaces it with the allowlisted version before artifact upload. The viewer computes target geometry on display. A separate Chromium smoke test checks content and hotspot positions at two widths; it is not part of capture and is not a pixel parity check.

## W1: Contextual tooltips

Both renderers share a tooltip overlay with title, description and instruction. It follows the hotspot, chooses a non-overlapping placement within the stage and is hidden when no valid placement exists or the walkthrough ends. The description remains available below the stage; the overlay does not intercept pointer events or duplicate screen-reader announcements. Optional checkpoint accent: blue (default), teal, purple or orange. The search submit step uses teal as a synthetic example. Reduced-motion preference disables the pulse. CI checks content, bounds, no hotspot overlap, colors and reduced motion in addition to existing navigation. Mobile and visual fidelity audits remain later work.

Canonical research roadmap: https://github.com/sergii/specdrive/pull/52 (W/A/E).

## W2: Derived action animation (first slice)

Hotspot click animates a synthetic cursor and click ripple in either renderer. DOM mode additionally derives gradual search typing from the adjacent verified checkpoint: only an explicitly annotated synthetic search field, a matching field type and an observed prefix/next value are supported. This is presentation, not recorded input timing or a new test execution. No app event is dispatched and the next checkpoint replaces the preview. Screenshot mode does not fabricate intermediate pixel states. Next skips the animation; back/restart cancel it and restore the snapshot. Reduced motion bypasses the sequence. Tests sample the intermediate field values, cursor/ripple visibility, restart, skip and reduced motion. General field capture, recorded cursor trajectories, and arbitrary application controls remain open. No production code or dependencies added.

Guided forward navigation in DOM mode now smoothly scrolls the newly loaded inert snapshot toward the next target (350 ms, only if movement is needed). The hotspot and tooltip remain hidden during motion. Back, restart and immediate Next cancel the frame animation, and reduced motion skips it. Screenshot mode does not synthesize uncaptured pixels. A constrained-height Chromium viewer check samples intermediate scroll positions; visual fidelity and wider viewport coverage remain separate roadmap gates.

### Responsive tooltip regression

CI #24 and #28: screenshot renderer passed, DOM capture/build passed, DOM viewer failed the tooltip assertion after resize. #28 diagnostic showed a visible hotspot with a hidden tooltip at step 2. A local isolated Chromium reproduction of shrink-to-fit positioning with a stale offset measured 38 x 1173 px before and 270 x 76 px after resetting the offset and assigning an explicit responsive width. Both renderers now measure independently of prior position, and the browser contract tests force a stale offset beyond the current stage. The reproduction is not a full application verification; the final CI is required before W1/W2 acceptance.

## W3: Smooth transitions (first slice)

CI #32 (596f3a2363a799e3e2843831cacf69e7d8bcbdb3) passed both renderer jobs, including W1 stale-position regression and W2 action/DOM scroll contracts. W3 adds a shared 240 ms incoming-frame opacity transition after a guided hotspot action, starting only when the new image or inert DOM document is loaded. It does not interpolate application state, change geometry, or claim recorded timing. Next/back/restart remain immediate and cancel previous transitions; reduced motion disables them. Browser checks sample intermediate opacity and check cancellation/final state. DOM diff/morph and target-aware zoom/pan remain open. No new dependencies.

### W3: Keyed DOM reflow (scoped experiment)

The filter step explicitly identifies a filter-listings action. Sanitization retains only bounded synthetic Rails listing IDs as data-walkthrough-key on listing-card articles and rejects duplicates. With matching viewport width, one listing grid, a strict subset of uniquely identified cards, and measured geometry changes, the DOM player uses a 320 ms FLIP transform on surviving cards. Positions are relative to the grid, not the previous scroll offset. Removed cards disappear in the new verified snapshot; no fabricated exit animation or general DOM morph is claimed. Unsupported/ambiguous changes fall back to the ordinary frame fade; reduced motion, direct navigation, resize and cancellation restore the exact snapshot. Hotspot and tooltip wait until reflow and scroll finish. Frame loads are generation-bound. The iframe remains inert and sandboxed, with no application scripts or network. The browser test verifies identity, intermediate transform, expanded card, exact filtered outcome, restored hotspot, cancellation and reduced motion. Synthetic data only; no production identifiers/publication policy or arbitrary morph contract established.

### W3.3: Smart focus

CI #38 passed both renderer jobs at 01ad74e9bd21aa41d9c6bc03110e345ca53d1f7b, including keyed reflow. The optional Focus target control now applies a presentation-only scale around the active hotspot, leaving the overlay and tooltip unscaled. DOM mode computes the maximum fitting scale from the actual target rectangle and available space around its anchor (cap 1.8x); screenshot mode uses 1.5x around the recorded point, not an inferred target rectangle. Focus is disabled when there is no target or insufficient room. Full frame restores the original view; navigation, resize and DOM scroll reset focus. Reduced motion applies the transform immediately; otherwise the incoming zoom takes 220 ms. No automatic focus or camera pan yet. Screenshot zoom magnifies captured pixels; DOM is reconstructed by the viewing browser, not original visual evidence. Browser tests check measured scale, anchor alignment, tooltip, reset, resize, navigation and reduced motion. No new application code or dependencies.

### W3.4: Follow-target camera (smart pan)

CI #44 passed both renderer jobs at 999691347d9639e296261a9ce1b47955d33461f4, including the manual anchor-preserving smart focus. The new optional Follow target toggle persists across steps and frames the active point closer to the center. A bounded 320 ms scale/translation interpolation transforms the incoming frame while projecting the hotspot into the same coordinate system on each animation frame; tooltip remains unscaled. Translation is clamped to available evidence so no blank edges are introduced. DOM uses the actual target rectangle to cap scale at 1.8x; screenshot uses the recorded point and 1.5x scale. Large DOM targets may remain at full scale. Manual Focus target is disabled while following. Stop following restores full frame; navigation cancels pending camera movement; resize recomputes immediately; reduced motion skips interpolation. Direct Back/Next stays immediate. Guided action waits for camera motion to finish, and DOM morph/scroll precedes camera framing. This is a derived incoming-frame camera move, not a continuous physical camera trajectory across different snapshots. Browser checks sample intermediate transforms, overlay alignment, frame bounds, mode persistence and reset. No app changes or additional dependencies.

### W3.5: Transition policy

CI #50 passed both jobs at 5b621cf88f8499a94a77bfa709488f58c9aea8ac, including W3.4 follow-camera checks. A pure shared transition policy now selects cursor/ripple, DOM-only search typing, scoped morph-or-fade for filtering, ordinary fade, DOM-only scroll, and optional camera mode. Guided navigation animates; direct navigation and reduced motion do not interpolate. Follow mode may still frame a target instantly. Unknown actions fall back to ordinary click/fade rather than inventing intermediate states. Morph remains gated by actual stable-key/geometry validation. Durations live in one immutable configuration. Manual zoom remains explicit; its duration is shared. Existing cancellation, geometry and evidence checks remain in place. Both browser contracts execute a 160-case policy matrix in addition to existing behavior checks. This is a scoped PoC policy, not a new artifact protocol or general animation scripting API. No new dependencies or application changes.

## W4: Adaptive viewport (first slice)

CI #52 passed both jobs at 61808f7607189a0b7a6d5e5e7d772d0b95f1fdf0, including W3.5 policy matrix. The shared preview selector offers Auto, desktop (1024 x 720), tablet (768 x 1024), mobile (390 x 844) and mobile landscape (844 x 390). Width is capped by available host space; the indicator displays actual preview dimensions, not a device claim. DOM mode resizes the inert iframe, letting captured CSS media queries reflow the same sanitized snapshot. Screenshot mode only fits the original aspect ratio to the selected width, not a mobile reconstruction. No capture rerun or new screenshot. Switching presets reloads the current checkpoint and cancels stale animation; step identity and follow preference persist. Narrow host controls wrap and use larger touch targets. The independent browser check exercises all four presets and four checkpoints, actual DOM viewport and CSS padding breakpoint, screenshot aspect ratio, hotspot geometry, preserved scenario state, a narrow 390 px host and keyboard navigation. Real-device Safari/touch, comprehensive accessibility, theme support and viewport visual fidelity remain open. No production app changes or new dependencies.

### W4.2: Independent application viewport (minimal PoC)

CI #53 verified W4.1. Explicit DOM presets now retain logical iframe width when the host is narrower. A fitted wrapper scales the document, not the reader controls, and target coordinates are projected to the fitted stage. Auto still adapts to host width. On a narrow host, desktop remains desktop (1024 logical CSS pixels) and mobile remains mobile (390). The check covers all four host/application combinations. Camera zoom/follow is intentionally unavailable when the preview is fitted; full presentation/accessibility polish and divergent workflow variants are deferred to W6/W8/A1. Screenshot mode remains a scaled original capture, not another application variant.

## W5: Renderer comparison (first measurement pass)

CI #53 screenshot ZIP: 361244 bytes; DOM ZIP: 13027 bytes, from the same four-checkpoint scenario. The individual test-framework durations were 1.093150 s and 1.234014 s on separate jobs; these do not establish relative capture speed. New paired benchmark runs on one runner, warms each mode once, alternates order for three measured iterations per mode, uses fresh Rails/driver processes, records monotonic capture/build durations and standalone HTML/raw directory bytes separately, publishes raw JSON and medians. Environment setup/downloads, browser viewer playback, visual fidelity, and video are not included in this first pass. No generic speed or size claim. No new dependencies or app changes.
