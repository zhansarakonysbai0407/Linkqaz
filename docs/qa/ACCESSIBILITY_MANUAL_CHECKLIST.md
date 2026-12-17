# Accessibility manual verification checklist

Automated browser checks catch basic regressions, but they do not replace keyboard,
screen-reader, zoom, or assistive-technology testing. Run this checklist before
a release and record the browser, operating system, date, and any defects.

## Keyboard-only pass

- [ ] Start at the top of the page and use Tab / Shift+Tab only.
- [ ] Confirm focus is visible on every interactive element.
- [ ] Confirm focus order follows the visual and task order.
- [ ] Confirm links and buttons activate with Enter; buttons also work with Space.
- [ ] Confirm dialogs, menus, and popovers can be opened, used, and dismissed by keyboard.
- [ ] Confirm no keyboard trap occurs.
- [ ] Confirm validation errors are announced or discoverable and focus is not lost.
- [ ] Confirm the public profile links and lead/contact form can be completed without a pointer.

## Screen-reader pass

- [ ] Check the page title and primary heading on registration/login.
- [ ] Check landmarks (banner, navigation where present, main, footer where present).
- [ ] Check each form control announces its label, role, required state, and error/help text.
- [ ] Check icon-only controls have meaningful accessible names.
- [ ] Check success, failure, and loading feedback is announced when it changes.
- [ ] Check public creator profile links have meaningful names and link purpose.
- [ ] Check lead form submission feedback is announced.

## Zoom, reflow, and visual checks

- [ ] At 200% browser zoom, all primary tasks remain available without horizontal scrolling.
- [ ] At narrow mobile width, content and controls do not overlap or become clipped.
- [ ] Text contrast and focus indicators remain visible in the supported themes.
- [ ] Do not rely on color alone to communicate errors or status.

## Test record

Record the date, tester, browser/OS, page/flow, result, and issue URL for each
failure. Do not record real creator contact details or other personal data in
screenshots or test reports. Automated checks in Playwright are a baseline, not
a claim of WCAG conformance.
