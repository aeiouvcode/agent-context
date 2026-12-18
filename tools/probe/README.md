# Keyboard probe bundle

Four scripts and what each one asserts. Two of them are baseline-and-state checks rather than
a11y checks: any lane that measures anything on a page should use `bootcheck.py`'s rule, because
a page that moves itself before you look will otherwise produce a false finding.

Requirements: python3, `websocket-client`, and `google-chrome` on PATH. Chrome is launched with
`--use-angle=swiftshader --enable-unsafe-swiftshader`, without which every WebGL page (Godot,
three.js) fails to boot and measures as having no focusables at all - that alone produced a
wrong "0 focusables" reading on three pages before it was found.

## probe.py - the census
`python3 probe.py --url URL --width 390 --height 844 --settle 4`
Enumerates visible tabbable elements with their accessible names, then presses a real Tab (CDP
Input.dispatchKeyEvent) up to `--maxtabs` times and records every stop. Prints focusables, named
count, stop count, distinct names, and each stop's tag/id/name as JSON.

## bootcheck.py - what the page does before anyone touches it
`python3 bootcheck.py <repo-dir-name> <port>` (serves /downloads/work/<repo> locally)
Reports which element is focused at load, whether it matches `:focus-visible`, and its computed
outline. Use it before claiming a `:focus-visible` rule is additive.

WHAT IT CAUGHT: Godot focuses its own canvas when it boots, and Chrome counts that focus as
keyboard-visible. An unscoped `#canvas:focus-visible` ring therefore paints for every visitor on
first load - a 3px border round the viewport that was not there before. Three live pages would
have shipped with it. The fix is to gate the ring on a class set by the first real keydown
(`html.kb`, as wildlight already does) and to verify BOTH states: no outline at boot, outline
after a Tab. A check that only looks at the Tab state passes exactly the broken patch.

## ringcheck.py - the two states in one run
`python3 ringcheck.py <repo-dir-name> <port>`
Reads the target canvas at rest, then Tab-walks to it and reports `:focus-visible` and the
computed outline at both points. This is the verification shape to quote in a report.

## walk2.py - the walk, started correctly
`python3 walk2.py <repo-dir-name> <port> [width]`
Blurs whatever the page left focused, focuses a `tabindex=-1` sentinel appended to the body, and
only then Tabs - so the walk starts from the top of the document rather than inside the page's own
tab order. Prints every stop with its outline and box-shadow.

WHAT IT CAUGHT: a comparison pass that took its "at rest" signature from whatever was focused at
load reported three password fields and a button as having no focus indication. Both fields are
auto-focused on load, so the baseline was already the focused state. All three were false
findings. Take the rest signature with focus explicitly moved off, never from the page's own
initial state.

## Known limits
- Prefix walks: pages with very large tab orders (how-to-live-better has 4510 tabbable elements,
  nocatch 201) are walked only over the first N stops. That is a traversal defect in itself, not
  a clean result.
- A separate ring element (wildlight paints `.a11y-ring` rather than an outline) reads as
  `outline: none` here; check the page's own mechanism before calling it a defect.
