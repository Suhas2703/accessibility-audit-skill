/**
 * Test fixture: every static rule that applies to JSX is broken here on purpose.
 *
 * "BAD <rule>" marks a violation on the next line.
 * "OK" marks a correct look-alike on the next line, which must not be flagged.
 *
 * Do not copy this code. See GoodComponent.tsx for the accessible versions.
 */
import type { ReactNode } from 'react';

interface Product {
  id: number;
  name: string;
  photo: string;
}

interface Props {
  products: Array<Product>;
  onAdd: (product: Product) => void;
  onClose: () => void;
}

const TrashIcon = (props: { 'aria-hidden'?: boolean | 'true' }) => (
  <svg viewBox="0 0 16 16" width="16" height="16" {...props}>
    <path d="M3 4h10l-1 11H4z" />
  </svg>
);

export function RootLayout({ children }: { children: ReactNode }) {
  return (
    // BAD A11Y008: no lang
    <html>
      <head>
        {/* BAD A11Y016: zoom is blocked */}
        <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1" />
      </head>
      <body>{children}</body>
    </html>
  );
}

export function BadComponent({ products, onAdd, onClose }: Props) {
  const isBusy = products.length < 1 && products.length > -1;

  return (
    <main>
      <h2>Shop</h2>
      {/* BAD A11Y009: h2 to h4 */}
      <h4>Featured products</h4>

      {/* BAD A11Y001: no alt */}
      <img src="/banner.png" />
      {/* BAD A11Y018: the alt text is a file name */}
      <img src="/team.jpg" alt="team.jpg" />
      {/* BAD A11Y018: starts with "image of" */}
      <img src="/office.jpg" alt="Image of our office" />

      {/* BAD A11Y002: only an unnamed svg */}
      <button type="button" onClick={onClose}>
        <svg viewBox="0 0 16 16">
          <path d="M2 2l12 12M14 2L2 14" />
        </svg>
      </button>
      {/* BAD A11Y002: the only content is hidden from screen readers */}
      <button type="button" onClick={onClose}>
        <TrashIcon aria-hidden="true" />
      </button>

      {/* BAD A11Y003: a link with no href */}
      <a onClick={onClose}>Close panel</a>
      {/* BAD A11Y003: href="#" used as a button */}
      <a href="#" onClick={() => onClose()}>Dismiss</a>

      <ul>
        {products.map((product) => (
          // BAD A11Y004: no role, tabIndex or key handler
          <li key={product.id} className={isBusy ? 'busy' : ''} onClick={() => onAdd(product)}>
            {product.name}
          </li>
        ))}
      </ul>
      {/* BAD A11Y004: has a role, but no tabIndex or key handler */}
      <div role="button" onClick={onClose}>Hide list</div>

      {/* BAD A11Y005: only a placeholder */}
      <input type="text" name="coupon" placeholder="Coupon code" />
      {/* BAD A11Y005: no label at all */}
      <select name="size">
        <option>Small</option>
        <option>Large</option>
      </select>

      {/* BAD A11Y006: positive tabIndex */}
      <button type="button" tabIndex={3}>Apply</button>

      <label htmlFor="search">Search</label>
      {/* BAD A11Y007: takes focus on page load */}
      <input id="search" type="search" autoFocus />

      {/* BAD A11Y010: focusable, but hidden from screen readers */}
      <button type="button" aria-hidden="true">Help</button>

      {/* BAD A11Y011: no title */}
      <iframe src="https://example.com/map" />

      {/* BAD A11Y012: the link contains only a decorative image */}
      <a href="/cart"><img src="/cart.svg" alt="" /></a>

      {/* BAD A11Y013: inline style removes the outline */}
      <button type="button" style={{ outline: 'none', color: '#333' }}>Filter</button>

      {/* BAD A11Y014: no captions */}
      <video src="/demo.mp4" controls />

      {/* BAD A11Y015: misspelled attribute */}
      <nav aria-lable="Main">
        <a href="/">Home</a>
      </nav>
      {/* BAD A11Y015: invalid role */}
      <div role="alrt">Your session is about to expire</div>

      {/* BAD A11Y017: vague link text */}
      <a href="/shipping">Click here</a>

      <label htmlFor="email">Email</label>
      {/* BAD A11Y019: no autocomplete */}
      <input id="email" type="email" name="email" />

      {/* ---------- Correct look-alikes: none of these may be flagged ---------- */}

      {/* OK: icon button with aria-label */}
      <button type="button" aria-label="Close panel" onClick={onClose}>
        <svg viewBox="0 0 16 16" aria-hidden="true">
          <path d="M2 2l12 12M14 2L2 14" />
        </svg>
      </button>

      {/* OK: the icon is aria-hidden and the button has visible text */}
      <button type="button" onClick={onClose}>
        <TrashIcon aria-hidden="true" />
        Delete
      </button>

      {/* OK: the content is a component, so the scanner cannot tell and must not guess */}
      <button type="button" onClick={onClose}><TrashIcon /></button>

      {/* OK: the name comes from an expression */}
      <a href="/account">{products[0]?.name}</a>

      {/* OK: complete custom button, with ">" inside an attribute */}
      <div
        role="button"
        tabIndex={0}
        onClick={() => onClose()}
        onKeyDown={(event) => {
          if (event.key === 'Enter' || event.key === ' ') onClose();
        }}
      >
        Hide list
      </div>

      {/* OK: wrapped in a label */}
      <label>
        Quantity
        <input type="number" name="quantity" />
      </label>

      {/* OK: linked with htmlFor */}
      <label htmlFor="notes">Notes</label>
      <textarea id="notes" name="notes" />

      {/* OK: decorative image */}
      <img src="/divider.svg" alt="" />

      {/* OK: the image names the link */}
      <a href="/"><img src="/logo.svg" alt="Acme home" /></a>
    </main>
  );
}
