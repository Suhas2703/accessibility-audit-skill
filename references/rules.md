# Static rules

Every rule in `scripts/static_audit.py`. Read this when a finding looks wrong, or to know what a clean scan does not prove.

## How the scanner treats unknown content

- If the name of a button or link comes from a `{expression}`, a slot, or a component such as `<CloseIcon />`, the name checks (A11Y002, A11Y012) are skipped. **Check those by hand:** `<button><CloseIcon /></button>` is very often unnamed.
- If an element has spread attributes (`{...props}`, `v-bind="obj"`), the checks for missing attributes are skipped.
- Children marked `aria-hidden="true"` do not count as text. The `alt` text of a child `<img>` does.
- Native elements are checked, and so are `<Image>`, `motion.*` elements and common link components (`Link`, `NavLink`, `router-link`). Other components such as `<Button>` or `<Input>` are not.

## Rules

| Rule | Severity | WCAG | What it flags | Known false positives |
| --- | --- | --- | --- | --- |
| A11Y001 | error | 1.1.1 | `img` or `Image` with no `alt`, unless it has an ARIA label, `role="presentation"`/`none` or `aria-hidden` | An `Image` component that is not a web image (React Native, canvas libraries) |
| A11Y002 | error | 4.1.2 | `button` or `role="button"` with no text, `aria-label`, `aria-labelledby` or `title` | Text added by script after load; loading skeletons |
| A11Y003 | error | 2.1.1 | `<a>` with a click handler and no `href` or `href="#"`; any `javascript:` href | A framework that adds the `href` at runtime |
| A11Y004 | error | 2.1.1 | Click handler on a `div`, `span`, `li` and similar with no interactive role, or with a role but no `tabIndex` or key handler | A backdrop or table cell click that repeats an action available elsewhere; widgets where the parent handles keys (`aria-activedescendant`) |
| A11Y005 | error | 3.3.2 | `input`, `select` or `textarea` with no label. Hidden, submit, button and reset inputs are skipped | The `<label>` is in another file or component |
| A11Y006 | warning | 2.4.3 | `tabIndex` greater than 0 | None known |
| A11Y007 | warning | 2.4.3 | `autoFocus`, except inside a dialog, or when a component only passes on its own `autoFocus` prop | A view the user just opened, such as a search panel |
| A11Y008 | error | 3.1.1 | `<html>` with no `lang` | `lang` set at runtime or by the server |
| A11Y009 | warning | 1.3.1 | Skipped heading level, such as h2 to h4. In JSX, each component is checked separately | Headings in different branches of a condition |
| A11Y010 | error | 4.1.2 | `aria-hidden="true"` on a focusable element, or on a parent of one | Focus traps that pass focus on at once; parents that are also `display: none` |
| A11Y011 | error | 4.1.2 | `iframe` with no `title` or ARIA label | Frames hidden by CSS, such as tracking frames |
| A11Y012 | error | 2.4.4 | Link with no text, image `alt`, ARIA label or `title` | Text added by script after load |
| A11Y013 | error | 2.4.7 | `outline: none` or `0` in CSS, inline styles, style objects and styled-components | A `:focus-visible` style in a **separate** rule; containers with `tabindex="-1"` such as dialogs |
| A11Y014 | warning | 1.2.2 | `<video>` with no captions or subtitles `<track>`. Muted videos are skipped | Captions in the player or burned into the video; videos with no sound |
| A11Y015 | error | 4.1.2 | An `aria-*` attribute or role that is not in WAI-ARIA 1.2, and camelCase such as `ariaLabel` on JSX elements | ARIA 1.3 draft names such as `aria-description` (the finding says so) |
| A11Y016 | error | 1.4.4 | Viewport meta with `user-scalable=no` or `maximum-scale` below 2 | Pages shown only inside a native app |
| A11Y017 | warning | 2.4.4 | Link named only "click here", "read more", "learn more", "here" or "more" | Nearby text in the same sentence or list item makes it clear, which is enough for 2.4.4 |
| A11Y018 | warning | 1.1.1 | `alt` that is a file name, or starts with "image of" or "picture of" | The medium matters, as in an art catalogue |
| A11Y019 | warning | 1.3.5 | Email, phone, name, address or pincode field with no `autocomplete` | The field is about someone else, such as "add a customer" |
| A11Y020 | warning | 2.4.2 | HTML page with a missing or empty `<title>` | The title is set by script |

Severity here is the scanner's confidence and importance for CI. It is not the Critical/Serious/Moderate/Minor level in the report.

## Known false negatives

The scanner does not see:

- `outline: none` inside a `:focus-visible` rule that has no replacement style. Search for it by hand.
- The Tailwind classes `outline-none` and `outline-hidden`. Check that a `focus-visible:` class replaces them.
- HTML inside strings, template literals or `.ts` files (Angular inline templates, Lit). `.ts` files are only checked for A11Y013.
- `viewport` exported as an object in Next.js (`userScalable: false`, `maximumScale: 1`).
- Pug templates and indented Sass.
- Contrast, focus order, focus management, or anything else that depends on the rendered page.

The scanner skips `node_modules`, `dist`, `build`, `.next`, `.git`, `coverage`, `*.d.ts`, minified files, tests and stories. A file that you name directly is always scanned.

## Use with a linter

This scanner is a quick check with no setup. For checks while you type, also use:

- React: [eslint-plugin-jsx-a11y](https://github.com/jsx-eslint/eslint-plugin-jsx-a11y). Its `settings["jsx-a11y"].components` option maps your own components (`Button` to `button`), which this scanner cannot do.
- Vue: [eslint-plugin-vuejs-accessibility](https://github.com/vue-a11y/eslint-plugin-vuejs-accessibility).
- Svelte: the compiler has accessibility warnings built in. Do not silence them.
