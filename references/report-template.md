# Report template

Copy the structure below. Remove sections that are empty, except "Not checked / needs human testing": that section is always required.

Order findings by severity. Merge findings that share one cause, and list every location.

````markdown
# Accessibility audit: <project or page>

- **Standard:** WCAG 2.2 Level AA
- **Date:** <YYYY-MM-DD>
- **Scope:** <files, folders or URLs>
- **Methods:** static scan (static_audit.py), runtime scan (axe-core) <or "runtime scan skipped: no URL">, manual code review, contrast checks

## Summary

<Two to four sentences: the overall state, the biggest barrier and who it affects, and what to fix first.>

| Severity | Count |
| --- | --- |
| Critical | 0 |
| Serious | 0 |
| Moderate | 0 |
| Minor | 0 |

## Findings

### 1. [Critical] The "Close" button in the cart has no name

- **WCAG:** 4.1.2 Name, Role, Value (A)
- **Where:** `src/cart/CartPanel.tsx:42`
- **Who is affected:** Screen reader and voice control users
- **Problem:** The button contains only an icon. A screen reader says "button", so the user cannot tell that it closes the cart.
- **Fix:**

```diff
- <button onClick={onClose}>
-   <CloseIcon />
+ <button type="button" aria-label="Close cart" onClick={onClose}>
+   <CloseIcon aria-hidden="true" />
  </button>
```

### 2. [Serious] ...

## Checked and passing

- <For example: all form fields in scope have labels (3.3.2)>

## Not checked / needs human testing

- <For example: runtime scan, because no URL was available>
- Screen reader testing (NVDA, VoiceOver)
- Keyboard test on the live page
- <Dynamic states that were not opened, such as error messages or dialogs>

## Next steps

1. <The most important fix>
2. <Fixes in shared components that clear several findings>
3. <How to prevent it: a lint plugin, a CI check, a test with users>
````

## Severity guide

Choose the severity from the effect on a real user, not from the rule number. If a finding is between two levels, the main task (sign in, buy, submit) goes up a level, and a rarely used page goes down.

| Severity | When | Examples |
| --- | --- | --- |
| **Critical** | Some users cannot complete a task, and there is no way around it | Checkout button is a `div` with no keyboard access; unnamed button for a key action; keyboard trap; login that blocks password managers with no alternative |
| **Serious** | Users can finish only with great difficulty, or miss important content | Form field with no label; no visible focus; body text at 3:1 contrast; error message not announced; zoom blocked |
| **Moderate** | Confusing or slow, but users can work around it | Skipped heading level; missing skip link; vague link text; missing autocomplete |
| **Minor** | Small annoyance, or best practice without a WCAG failure | Alt text that starts with "image of"; redundant ARIA role |

## Wording

- Say what the user experiences before you name the rule.
- Say "I read the code" and "I ran axe" for what was really done. Do not imply human or screen reader testing.
- Do not write "compliant" or "100% accessible". Write "no issues found by these checks".
