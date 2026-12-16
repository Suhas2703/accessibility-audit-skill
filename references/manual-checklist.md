# Manual checklist (WCAG 2.2 AA)

Checks that automated tools miss or only partly cover. Use the parts that apply to the code in scope.

Mark each item **pass**, **fail**, **not applicable** or **needs human testing**. Items marked (live) cannot be confirmed from code alone. New criteria in WCAG 2.2 are marked **[2.2]**.

## Perceivable

- [ ] **1.1.1** Alt text conveys the purpose of the image in this context. Decorative images have `alt=""`. Charts and diagrams also have a text version or a data table.
- [ ] **1.1.1** Every icon-only control has a name. Open icon components, because the scanner skips them. A lone "×" or "⋮" is not a good name.
- [ ] **1.2.1 to 1.2.5** Audio has a transcript. Video has accurate captions and audio description where the picture carries meaning.
- [ ] **1.3.1** Lists, tables, headings, fieldsets and landmarks use real HTML elements. Data tables have `<th scope>`. Radio groups have a `<fieldset>` and `<legend>`.
- [ ] **1.3.2** The DOM order makes sense without CSS. Look for `order`, `row-reverse` and absolute positioning.
- [ ] **1.3.3** Instructions do not depend only on shape, position or sound ("press the round button on the right").
- [ ] **1.3.4** The page works in both portrait and landscape.
- [ ] **1.4.1** Color is not the only signal. Check links inside text, error fields, charts, and selected or required states.
- [ ] **1.4.3** Text contrast is at least 4.5:1, or 3:1 for large text. Also check placeholder, hover, visited and dark-mode colors, and text over images.
- [ ] **1.4.4** Text can zoom to 200% with nothing cut off. (live)
- [ ] **1.4.5** Text is real text, not an image of text.
- [ ] **1.4.10** At 320 CSS px wide, or 400% zoom, there is no scrolling in two directions. (live)
- [ ] **1.4.11** Input borders, icons, focus rings and states have at least 3:1 contrast with the colors next to them.
- [ ] **1.4.12** Text spacing can be increased without loss. Look for fixed heights on text containers. (live)
- [ ] **1.4.13** Content that appears on hover also appears on focus, can be dismissed with Escape, can be hovered, and stays until dismissed.

## Operable

- [ ] **2.1.1** Every mouse action has a keyboard way to do it, including hover menus, drag, double-click and custom widgets.
- [ ] **2.1.2** Focus is never trapped, except in a modal dialog that closes with Escape.
- [ ] **2.1.4** Single-letter shortcuts can be turned off or changed.
- [ ] **2.2.1** Time limits can be extended. Toasts that contain an action do not disappear too quickly.
- [ ] **2.2.2** Anything that moves or updates by itself for more than 5 seconds can be paused. Carousels have a pause button.
- [ ] **2.3.1** Nothing flashes more than 3 times a second.
- [ ] **2.4.1** There is a skip link, or there are proper landmarks, to get past repeated content.
- [ ] **2.4.2** Every page and every SPA route has its own title.
- [ ] **2.4.3** Focus order follows the visual order. Dialogs take focus when they open and return it when they close. After an item is deleted, focus goes somewhere sensible.
- [ ] **2.4.4** Link text makes sense with its context.
- [ ] **2.4.5** There is more than one way to find a page (menu, search, site map).
- [ ] **2.4.6** Headings and labels describe their content.
- [ ] **2.4.7** Focus is always visible. Search for `outline-none`, `outline: 0` and `:focus-visible` rules with no replacement.
- [ ] **2.4.11 [2.2] Focus Not Obscured (Minimum)** The focused element is not fully hidden behind sticky headers, footers, cookie banners or chat widgets. `scroll-padding-top` helps. (live)
- [ ] **2.5.1** Multi-finger or path gestures have a single-tap alternative.
- [ ] **2.5.2** Actions fire on up (`click`), not on down (`mousedown`, `touchstart`).
- [ ] **2.5.3** The visible label text is part of the accessible name. `aria-label="Submit form"` on a button that shows "Send" fails.
- [ ] **2.5.4** Actions triggered by shaking or tilting the device have a button too.
- [ ] **2.5.7 [2.2] Dragging Movements** Sortable lists, sliders, boards and maps also work with single clicks or taps, such as "Move up" buttons. Keyboard support alone does not meet this.
- [ ] **2.5.8 [2.2] Target Size (Minimum)** Targets are at least 24 by 24 CSS px, or have enough space around them. Links inside a sentence are exempt.

## Understandable

- [ ] **3.1.1, 3.1.2** The page language is correct, and passages in another language have their own `lang`.
- [ ] **3.2.1, 3.2.2** Focus or input does not cause a surprise change, such as a `<select>` that navigates on change.
- [ ] **3.2.3, 3.2.4** Navigation is in the same order on every page, and the same function has the same name.
- [ ] **3.2.6 [2.2] Consistent Help** Help links, contact details and chat are in the same relative order on every page that has them.
- [ ] **3.3.1** Errors are shown in text, name the field, and are linked to it (`aria-describedby`, `aria-invalid`).
- [ ] **3.3.2** Labels stay visible. Required fields and formats are explained before the user types.
- [ ] **3.3.3** Error messages say how to fix the problem.
- [ ] **3.3.4** Legal, financial and data-deleting actions can be reviewed, undone or confirmed.
- [ ] **3.3.7 [2.2] Redundant Entry** Data already entered in the same process is filled in or can be selected, such as "billing address same as shipping".
- [ ] **3.3.8 [2.2] Accessible Authentication (Minimum)** Login does not need a memory test or puzzle without an alternative. Password managers and paste work: no `onPaste` blocking, no `autocomplete="off"`, and one-time code fields accept paste.

## Robust

- [ ] **4.1.2** Custom widgets expose a name, role, state and value, and follow the [ARIA Authoring Practices](https://www.w3.org/WAI/ARIA/apg/patterns/). `aria-expanded`, `aria-selected`, `aria-pressed` and `aria-checked` change with the state.
- [ ] **4.1.2** Every ID in `aria-labelledby`, `aria-describedby` and `aria-controls` exists and is unique. IDs in repeated components are generated.
- [ ] **4.1.3** Status messages (saved, loading, number of results, errors) are announced with a live region, without moving focus.

4.1.1 Parsing was removed in WCAG 2.2, so do not report it.

## Quick keyboard test script

For a person to run on the live page. It takes about 5 minutes per page. Put the mouse away.

1. Reload the page and press **Tab** once. A skip link should appear, and **Enter** should move you past the menu.
2. Press **Tab** through the whole page. At each stop, ask: can I see the focus? Is it hidden behind something? Is the order logical?
3. Press **Shift+Tab** to go back. You should never get stuck.
4. Use every control: **Enter** for links, **Enter** and **Space** for buttons, **Space** for checkboxes, and the **arrow keys** for radios, tabs, menus and sliders.
5. Open each menu and dialog. Focus should move in. **Escape** should close it and return focus to the control that opened it.
6. In a dialog, keep pressing **Tab**. Focus should not reach the page behind it.
7. Submit the form empty. Focus or an announcement should take you to the first error.
8. Zoom to 400% and repeat step 2.

Then repeat the main task with a screen reader: NVDA with Firefox or Chrome on Windows, VoiceOver with Safari on macOS and iOS, TalkBack with Chrome on Android.
