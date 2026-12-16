---
name: accessibility-audit
description: Use when the user asks to check, audit, review or fix accessibility (a11y), WCAG conformance, screen reader or keyboard support, color contrast, or ADA/EAA compliance in React/JSX/TSX, Vue, Svelte, HTML or CSS code, or on a running web page.
---

# Accessibility audit (WCAG 2.2 AA)

Audit web UI code, report issues by severity, and fix them. Work through the six steps in order.

Script and reference paths below are relative to this skill's folder, not to the project being audited. Use `python` if `python3` is not available (common on Windows).

## Step 1: Scope

Decide what to audit before running anything:

- **Files or folders** named by the user. If none are named, use the UI source folder (for example `src/`, `app/`, `components/`), or the changed files when the request is about a change.
- **A URL**, if the user gave one or a dev server is already running. Only audit pages the user owns or is allowed to test.
- **Report only, or report and fix?** If the user asked only for an audit or review, stop after step 5 and offer to fix.

State the scope in one or two lines, then continue.

## Step 2: Static scan (always)

```bash
python3 scripts/static_audit.py <paths...>
```

Options: `--format json` for structured output, `--fail-on error|warning` for CI.

Treat every finding as a **lead to confirm**, not as a fact:

1. Open the file at the reported line and read the surrounding code.
2. Drop false positives, for example a label that is rendered by a parent component.
3. Look for the same mistake in shared components. One fix there can clear many findings.

Read [references/rules.md](references/rules.md) when a finding looks wrong, or when you need to know what a rule cannot see.

## Step 3: Runtime scan (only if a URL is available)

```bash
node scripts/axe_audit.mjs <urls...> --out axe-report.json
```

This runs axe-core in a real browser, so it catches computed contrast and rendered ARIA problems that source code cannot show.

- Exit code 2 means Playwright, axe or the browser is missing. The script prints the install commands. Ask before adding dependencies to the user's project.
- If there is no URL or the scan cannot run, skip this step and **say so in the report** under "Not checked".
- One run covers one page state. Menus, dialogs and error states need their own check.

## Step 4: Manual review

Automated tools find only a minority of accessibility issues. Read [references/manual-checklist.md](references/manual-checklist.md) and go through the parts that apply to the code in scope. Prioritise:

- Keyboard: can every action be reached, used and left with the keyboard alone?
- Focus: does it move into dialogs, return on close, and stay visible?
- Names and states: do custom widgets expose a name, role and state?
- Errors and updates: are they tied to the field and announced?

Check the color pairs found in the CSS, theme tokens or Tailwind config:

```bash
python3 scripts/contrast.py "#767676" "#ffffff"            # normal text
python3 scripts/contrast.py "#949494" "#ffffff" --large    # 24px+, or 18.66px+ bold
python3 scripts/contrast.py "#949494" "#ffffff" --ui       # borders, icons, focus rings
python3 scripts/contrast.py "#999" "#ffffff" --suggest     # nearest passing color
```

Never claim that something was tested with a screen reader or a keyboard when you only read the code. List it under "Needs human testing" instead.

## Step 5: Report

Use the structure in [references/report-template.md](references/report-template.md). Group findings by severity:

| Severity | Meaning |
| --- | --- |
| Critical | Blocks a task completely for some users |
| Serious | Makes a task very hard, or hides important content |
| Moderate | Causes confusion or extra work, but there is a way around it |
| Minor | Small annoyance or best practice |

The scanner's `error` and `warning` are not these severities. Choose the level from the real effect on users.

Every finding must have:

1. The problem, in plain language
2. Who is affected (for example "keyboard users", "screen reader users", "people with low vision")
3. The WCAG criterion, number and name
4. The location as `file:line`
5. The fix, as a code diff

Merge repeated findings that share one cause, and list all their locations. Do not say the product "is WCAG compliant": say which checks passed.

## Step 6: Fix

Apply fixes if the user asked for them, most severe first. Read [references/fix-patterns.md](references/fix-patterns.md) for before/after code.

- **Native HTML before ARIA.** Use `<button>`, `<a href>`, `<label>` and `<dialog>` before adding roles.
- **Never remove a focus outline.** Restyle it with `:focus-visible` instead.
- **Keep the visual design** unless contrast requires a change. When replacing a `div` with a `button`, reset the button styles so that it looks the same.
- **Do not guess content.** If you cannot tell what an image shows or what an icon button does, ask, or mark it clearly for the author.
- Follow the project's own components, naming and i18n functions for new text.
- Keep each change small, and do not refactor unrelated code.

Then verify:

1. Run the step 2 scan again on the same paths (and step 3, if it ran).
2. Run the project's own type check, lint and tests if they exist.
3. Report the counts before and after, and explain anything that is left.

## Reference files

Load these only when the step needs them:

| File | Load it when |
| --- | --- |
| [references/rules.md](references/rules.md) | Checking whether a scanner finding is real |
| [references/manual-checklist.md](references/manual-checklist.md) | Doing the manual review (step 4) |
| [references/report-template.md](references/report-template.md) | Writing the report (step 5) |
| [references/fix-patterns.md](references/fix-patterns.md) | Writing a fix (steps 5 and 6) |

For sample input and output, see [examples/BadComponent.tsx](examples/BadComponent.tsx), [examples/GoodComponent.tsx](examples/GoodComponent.tsx) and [examples/bad-page.html](examples/bad-page.html).
