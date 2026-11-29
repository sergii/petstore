# Exhaustive policy matrix, independent of actual browser layout.
def check_transition_policy(driver)
  result = driver.execute_script(<<~JS)
    const errors = [];
    let cases = 0;
    for (const renderer of ["dom", "screenshot"])
    for (const action of ["fill-search", "filter-listings", "open-listing", "unknown", null])
    for (const guided of [true,false])
    for (const reduced of [true,false])
    for (const follow of [true,false])
    for (const hasTarget of [true,false]) {
      const input = {renderer,action,guided,reduced,follow,hasTarget};
      const p = transitionPolicy(input);
      const moving = guided && !reduced;
      const expected = {
        cursor:moving && hasTarget,
        ripple:moving && hasTarget,
        typing:moving && hasTarget && renderer==="dom" && action==="fill-search",
        frame:!moving ? "none" : renderer==="dom" && action==="filter-listings" ? "morph-or-fade" : "fade",
        scroll:moving && renderer==="dom" && hasTarget,
        camera:!follow || !hasTarget ? "none" : moving ? "animate" : "instant"
      };
      if (JSON.stringify(p)!==JSON.stringify(expected) || !Object.isFrozen(p)) errors.push({input,p,expected});
      cases++;
    }
    if (!Object.isFrozen(motionDurations) || Object.values(motionDurations).some(n=>!Number.isFinite(n)||n<=0)) errors.push("Invalid motion timing configuration");
    return {cases,errors};
  JS
  raise "Transition policy errors: #{result["errors"].inspect}" unless result["errors"].empty?
  raise "Incomplete policy matrix" unless result["cases"] == 160
  puts "W3.5 verified #{result["cases"]} policy combinations"
end
