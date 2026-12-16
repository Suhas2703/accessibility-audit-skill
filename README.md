# accessibility-audit

An [Agent Skill](https://agentskills.io) that audits web UI code against **WCAG 2.2 AA**, reports the issues by severity, and fixes them. It works in Claude Code and in GitHub Copilot in VS Code.

It covers React (JSX/TSX), Vue, Svelte, HTML, CSS and SCSS, and running pages.

## What it does

1. **Scopes** the audit: files, folders or a URL.
2. **Scans the source** with a Python script that has 20 rules and no dependencies.
3. **Scans the running page** with axe-core, if there is a URL.
4. **Reviews by hand** what tools miss: keyboard support, focus, names, error messages and contrast.
5. **Reports** each issue with who it affects, the WCAG criterion, `file:line` and a diff.
6. **Fixes** the issues with native HTML first, then scans again.

## Example prompts

- "Audit `src/components` for accessibility"
- "Is the checkout form usable with a screen reader?"
- "Check http://localhost:3000 against WCAG 2.2 AA"
- "Fix the keyboard support in `Dropdown.tsx`"
- "Does #999 on white pass color contrast?"
- "We need to meet the EAA. What should we fix first?"

## Install

The folder must be named `accessibility-audit`. Replace `https://github.com/Suhas2703/accessibility-audit-skill` with the address of this repository.

**Claude Code, one project:**

```bash
git clone https://github.com/Suhas2703/accessibility-audit-skill .claude/skills/accessibility-audit
```

**Claude Code, all your projects:**

```bash
git clone https://github.com/Suhas2703/accessibility-audit-skill ~/.claude/skills/accessibility-audit
```

**GitHub Copilot in VS Code:**

```bash
git clone https://github.com/Suhas2703/accessibility-audit-skill .github/skills/accessibility-audit
```

To commit the skill with your project, delete the `.git` folder inside the copy first.

Requirements:

- Python 3.8 or later.
- Only for the runtime scan: Node.js 20 or later, plus these packages in your project:

  ```bash
  npm install --save-dev playwright @axe-core/playwright
  npx playwright install chromium
  ```

## Use the scripts directly

On Windows, use `python` if `python3` is not found.

### Static scan

```bash
python3 scripts/static_audit.py examples/bad-page.html
```

```text
# Static accessibility scan

Files scanned: 1 | Errors: 5 | Warnings: 3

## Summary by rule

| Rule | Severity | WCAG | Issue | Count |
| --- | --- | --- | --- | --- |
| A11Y001 | error | 1.1.1 | Image has no alt attribute | 1 |
| A11Y005 | error | 3.3.2 | Form field has no label | 1 |
| A11Y008 | error | 3.1.1 | Page has no language | 1 |
| A11Y009 | warning | 1.3.1 | Heading level skipped | 1 |
| A11Y013 | error | 2.4.7 | Focus outline removed | 1 |
| A11Y016 | error | 1.4.4 | Viewport blocks zoom | 1 |
| A11Y017 | warning | 2.4.4 | Vague link text | 1 |
| A11Y020 | warning | 2.4.2 | Page has no title | 1 |

## Findings

### ERROR A11Y008 (WCAG 3.1.1): Page has no language

- Where: examples/bad-page.html:4
- Code: `<html>`
- Detail: Screen readers may read the page with the wrong pronunciation.
- Fix: Add the page language, for example `<html lang="en">`.

...
```

| Option | Effect |
| --- | --- |
| `--format md` or `json` | Output format. The default is `md` |
| `--fail-on error` | Exit 1 if there are errors |
| `--fail-on warning` | Exit 1 if there are errors or warnings |

All rules are listed in [references/rules.md](references/rules.md).

### Contrast

```bash
python3 scripts/contrast.py "#999" "#fff" --suggest
```

```text
Foreground #999999 on background #ffffff
Contrast 2.84:1
FAIL AA  (normal text, needs 4.5:1)
FAIL AAA (normal text, needs 7:1)
Suggestion: #767676 (4.54:1, passes AA)
```

Use `--large` for large text and `--ui` for icons, borders and focus rings. The exit code is 0 if AA passes, and 1 if not.

### Runtime scan

```bash
node scripts/axe_audit.mjs http://localhost:3000 http://localhost:3000/cart --out axe-report.json
```

It prints a summary for each page, sorted by impact:

```text
## http://localhost:3000/bad-page.html

Rules with violations: 8 (critical: 1, serious: 3, moderate: 4, minor: 0)

### CRITICAL: Images must have alternative text (image-alt)

- WCAG: 1.1.1
- Elements: 1
- Help: https://dequeuniversity.com/rules/axe/4.14/image-alt?application=playwright
- `img[src$="story.jpg"]`: `<img src="story.jpg">`
  - Element does not have an alt attribute

...
```

Use `--tags wcag2a,wcag2aa` to change which rules run. Violations do not change the exit code: 0 means that every page was scanned, 1 that a page could not be scanned, and 2 that something is missing.

## Use in CI (GitHub Actions)

```yaml
name: Accessibility
on: [pull_request]

permissions:
  contents: read

jobs:
  static-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Scan the source
        run: python3 .claude/skills/accessibility-audit/scripts/static_audit.py src --fail-on error
```

Change the path to `.github/skills/` if you installed it there. The scan has false positives and no ignore list, so start without `--fail-on` on an existing project.

## Folder structure

```text
accessibility-audit/
├── SKILL.md                  Instructions for the agent
├── README.md
├── LICENSE
├── scripts/
│   ├── static_audit.py       Source scan, 20 rules
│   ├── contrast.py           Color contrast
│   └── axe_audit.mjs         Runtime scan with axe-core
├── references/               Loaded by the agent only when needed
│   ├── manual-checklist.md   What tools miss, and a keyboard test
│   ├── fix-patterns.md       Before and after code
│   ├── report-template.md    Report format and severity guide
│   └── rules.md              Every rule and its false positives
└── examples/                 Test files for the scanner
    ├── BadComponent.tsx
    ├── GoodComponent.tsx
    └── bad-page.html
```

## Limitations

- **Automated checks find only a minority of accessibility issues.** A clean scan does not mean that a page is accessible or compliant.
- **Always test with a keyboard and a screen reader**, and with disabled users if you can. The [manual checklist](references/manual-checklist.md) has a short keyboard test.
- The static scan reads one file at a time. It does not know what your own components render, so it skips content it cannot see instead of guessing.
- The runtime scan sees one state of each page, without logging in. Menus, dialogs and errors that are closed are not checked.
- This is not legal advice about the ADA, the EAA or any other law.

## Contributing

To add a rule to the static scan:

1. Add an entry to `RULES` in `scripts/static_audit.py`: id, severity, WCAG criterion, title and fix hint.
2. Add the check to a `check_*` method in the `Audit` class, and call `self.flag(...)`. If the code cannot tell, do not report.
3. Add a violation to an example file with a `BAD A11Y0XX` comment on the line above it, plus a correct look-alike marked `OK`.
4. Add the accessible version to `GoodComponent.tsx`, which must stay at 0 issues.
5. Document the rule and its false positives in `references/rules.md`.

Then check the results:

```bash
python3 scripts/static_audit.py examples/
python3 scripts/static_audit.py examples/GoodComponent.tsx --fail-on warning
```

## Credits
Built by Suhas B M with the help of Claude (Anthropic)


## License

[MIT](LICENSE)
