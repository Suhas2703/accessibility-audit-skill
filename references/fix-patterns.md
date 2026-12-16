# Fix patterns

Before and after code in React and TypeScript. The same HTML works in Vue, Svelte and plain HTML: use `for` instead of `htmlFor`, `tabindex` instead of `tabIndex`, and so on.

Contents: [Icon-only button](#icon-only-button) · [Clickable div](#clickable-div) · [Anchor used as a button](#anchor-used-as-a-button) · [Form labels](#form-labels) · [Form errors](#form-errors) · [Alt text](#alt-text) · [Focus styles](#focus-styles) · [Modal](#modal) · [Live regions](#live-regions) · [Toggles](#toggles) · [Skip link](#skip-link) · [SPA route change](#spa-route-change) · [Viewport](#viewport) · [Reduced motion](#reduced-motion)

## Icon-only button

WCAG 4.1.2

```tsx
// Before
<button onClick={onClose}><CloseIcon /></button>
```

```tsx
// After
<button type="button" aria-label="Close cart" onClick={onClose}>
  <CloseIcon aria-hidden="true" />
</button>
```

Name the action, not the picture: "Close cart", not "X icon". Check that the icon component passes `aria-hidden` on to its `<svg>`.

## Clickable div

WCAG 2.1.1, 4.1.2

```tsx
// Before
<div className="card-action" onClick={onOpen}>Open details</div>
```

```tsx
// After
<button type="button" className="card-action" onClick={onOpen}>Open details</button>
```

Keep the look with a small reset. Do not remove the outline:

```css
.card-action {
  appearance: none;
  border: 0;
  padding: 0;
  background: none;
  font: inherit;
  color: inherit;
  text-align: inherit;
  cursor: pointer;
}
```

A button may only contain inline content (no `<div>` or headings). If the whole card is clickable, put one real link in the card and stretch it with `.card a::after { content: ""; position: absolute; inset: 0; }`.

Only if a `<button>` is impossible:

```tsx
// After
<div
  role="button"
  tabIndex={0}
  onClick={onOpen}
  onKeyDown={(event) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault(); // stops Space from scrolling the page
      onOpen();
    }
  }}
>
  Open details
</div>
```

## Anchor used as a button

WCAG 2.1.1, 4.1.2. A link goes somewhere. A button does something.

```tsx
// Before
<a href="#" onClick={onDelete}>Delete</a>
<span onClick={() => navigate('/pricing')}>Pricing</span>
```

```tsx
// After
<button type="button" className="link-button" onClick={onDelete}>Delete</button>
<a href="/pricing">Pricing</a>
```

In an SPA, use the router's `<Link>`. It renders a real `<a href>`, so opening in a new tab works too.

## Form labels

WCAG 3.3.2, 1.3.1, 4.1.2

```tsx
// Before
<input type="email" placeholder="Email" />
```

```tsx
// After
function EmailField() {
  const id = useId(); // unique even if the component is used twice
  return (
    <>
      <label htmlFor={id}>Email</label>
      <input id={id} type="email" name="email" autoComplete="email" />
    </>
  );
}
```

If the design has no visible label, hide it visually but keep it for screen readers. A visible label is better for everyone.

```tsx
// After
<label htmlFor="site-search" className="sr-only">Search</label>
<input id="site-search" type="search" placeholder="Search products" />
```

```css
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
  border: 0;
}
```

Tailwind has `sr-only` built in. For a group of radios or checkboxes, use `<fieldset>` with a `<legend>`.

## Form errors

WCAG 3.3.1, 3.3.3, 1.4.1

```tsx
// Before
<input className={error ? 'red-border' : ''} />
{error && <div className="red">Invalid</div>}
```

```tsx
// After
<label htmlFor="phone">Phone</label>
<input
  id="phone"
  type="tel"
  name="phone"
  autoComplete="tel"
  aria-invalid={Boolean(error)}
  aria-describedby={error ? 'phone-hint phone-error' : 'phone-hint'}
/>
<p id="phone-hint">10 digits, no spaces</p>
{error && <p id="phone-error">Enter a phone number with 10 digits</p>}
```

When the user submits, move focus to the first field with an error, or to an error summary at the top of the form.

## Alt text

WCAG 1.1.1

```tsx
// Before
<img src="/chart.png" alt="chart.png" />
<a href="/"><img src="/logo.svg" /></a>
```

```tsx
// After
{/* Informative: what it tells the user */}
<img src="/team.jpg" alt="Five team members packing orders" />

{/* Decorative, or repeats text next to it: empty alt */}
<img src="/divider.svg" alt="" />

{/* Functional: where the link goes or what the button does */}
<a href="/"><img src="/logo.svg" alt="Acme home" /></a>

{/* Complex: short alt, with the details in the page */}
<figure>
  <img src="/chart.png" alt="Sales by quarter, details below" />
  <figcaption>Sales grew from 2M in Q1 to 5M in Q4.</figcaption>
</figure>

{/* Inline SVG that carries meaning */}
<svg role="img" aria-label="Verified account" viewBox="0 0 16 16"><path d="M2 8l4 4 8-8" /></svg>
```

## Focus styles

WCAG 2.4.7, 1.4.11, 2.4.11

```css
/* Before */
button:focus {
  outline: none;
}
```

```css
/* After */
:focus-visible {
  outline: 3px solid #1a5fb4; /* at least 3:1 against the background */
  outline-offset: 2px;
}

html {
  scroll-padding-top: 5rem; /* keeps focus out from under a sticky header */
}
```

`:focus-visible` shows the ring for keyboard users, but usually not after a mouse click on a button. A `box-shadow` ring alone is invisible in Windows High Contrast mode, so keep an outline too (`outline: 2px solid transparent` is enough).

Tailwind:

```tsx
// Before
<button type="button" className="outline-none">Save</button>
```

```tsx
// After
<button
  type="button"
  className="focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700"
>
  Save
</button>
```

In Tailwind v3, add `focus-visible:outline` to that list.

## Modal

WCAG 2.1.2, 2.4.3, 4.1.2. The native `<dialog>` makes the rest of the page inert, closes with Escape, and returns focus.

```tsx
// Before
{isOpen && (
  <div className="overlay">
    <div className="modal">
      <h2>Delete project?</h2>
      <span onClick={onClose}>×</span>
    </div>
  </div>
)}
```

```tsx
// After
function ConfirmDialog({ isOpen, onClose, onConfirm }: ConfirmDialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = ref.current;
    if (isOpen && !dialog?.open) dialog?.showModal(); // not show(): that is not modal
    if (!isOpen && dialog?.open) dialog.close();
  }, [isOpen]);

  return (
    // onClose also runs when the user presses Escape
    <dialog ref={ref} aria-labelledby={titleId} onClose={onClose}>
      <h2 id={titleId}>Delete project?</h2>
      <p>You cannot undo this.</p>
      <button type="button" onClick={onClose}>Cancel</button>
      <button type="button" onClick={onConfirm}>Delete project</button>
    </dialog>
  );
}
```

Keep the dialog in the page and toggle it with `isOpen`. If the parent removes it while it is open, focus is lost. Style the background with `dialog::backdrop`.

## Live regions

WCAG 4.1.3

```tsx
// Before
{saved && <div className="toast">Saved</div>}
```

```tsx
// After
{/* Keep the container in the page, and change only its text */}
<div role="status">{saved ? 'Saved' : ''}</div>
<div role="alert">{failure ? 'Could not save. Try again.' : ''}</div>
```

Use `role="status"` (polite) for most messages, and `role="alert"` (interrupts) only for urgent errors.

## Toggles

WCAG 4.1.2

```tsx
// Before
<button className={isMuted ? 'on' : 'off'} onClick={toggleMute}>Mute</button>
<button onClick={toggleMenu}>Menu</button>
```

```tsx
// After
{/* On/off: the state changes, the name stays the same */}
<button type="button" aria-pressed={isMuted} onClick={toggleMute}>Mute</button>

{/* Show/hide */}
<button type="button" aria-expanded={isOpen} aria-controls="site-menu" onClick={toggleMenu}>
  Menu
</button>
<ul id="site-menu" hidden={!isOpen}>
  <li><a href="/pricing">Pricing</a></li>
</ul>
```

Do not change both the name and the state: "Unmute, pressed" is confusing. For simple show/hide text, `<details>` and `<summary>` need no script. Do not use `role="menu"` for site navigation.

## Skip link

WCAG 2.4.1

```tsx
// Before
<body>
  <Header />
  <div className="content">{children}</div>
</body>
```

```tsx
// After
<body>
  <a className="skip-link" href="#main">Skip to main content</a>
  <Header />
  <main id="main" tabIndex={-1}>{children}</main>
</body>
```

```css
.skip-link {
  position: absolute;
  top: 0.5rem;
  left: 0.5rem;
  z-index: 100;
  padding: 0.5rem 1rem;
  background: #fff;
  color: #1a1a1a;
}
.skip-link:not(:focus) {
  transform: translateY(-200%);
}
```

## SPA route change

WCAG 2.4.2, 2.4.3. The browser does not announce a client-side page change.

```tsx
// Before
<Routes>{routes}</Routes>
```

```tsx
// After
function Page({ title, children }: PageProps) {
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    document.title = `${title} | Acme`;
    headingRef.current?.focus();
  }, [title]);

  return (
    <main id="main">
      <h1 ref={headingRef} tabIndex={-1}>{title}</h1>
      {children}
    </main>
  );
}
```

Skip the focus move on the first page load. Next.js announces route changes itself, so there it is enough to set a unique title and `<h1>` on each page.

## Viewport

WCAG 1.4.4

```html
<!-- Before -->
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
```

```html
<!-- After -->
<meta name="viewport" content="width=device-width, initial-scale=1">
```

If the reason was iOS zooming in on form fields, set the input `font-size` to at least 16px instead. In Next.js, remove `userScalable` and `maximumScale` from the `viewport` export.

## Reduced motion

WCAG 2.2.2, 2.3.3 (AAA, but good practice)

```css
/* Before */
.hero {
  animation: slide 20s infinite;
}
```

```css
/* After */
.hero {
  animation: slide 600ms ease-out;
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

For motion in JavaScript, check `window.matchMedia('(prefers-reduced-motion: reduce)').matches`. Motion that plays by itself for more than 5 seconds also needs a pause button.
