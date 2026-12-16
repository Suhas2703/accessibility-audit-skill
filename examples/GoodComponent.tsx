/**
 * Accessible versions of the patterns in BadComponent.tsx.
 * The static scanner must report 0 issues for this file.
 */
import { useId, useRef, useState } from 'react';
import type { FormEvent, ReactNode } from 'react';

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

const CloseIcon = () => (
  <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false">
    <path d="M2 2l12 12M14 2L2 14" />
  </svg>
);

export function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <title>Shop | Acme</title>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
      </head>
      <body>
        <a className="skip-link" href="#main">Skip to main content</a>
        {children}
      </body>
    </html>
  );
}

export function GoodComponent({ products, onAdd, onClose }: Props) {
  const emailId = useId();
  const errorId = useId();
  const listId = useId();
  const dialogTitleId = useId();
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [error, setError] = useState<string | null>(null);
  const [isOpen, setIsOpen] = useState(true);
  const [status, setStatus] = useState('');

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const email = String(new FormData(event.currentTarget).get('email') ?? '');
    const isValid = email.includes('@');
    setError(isValid ? null : 'Enter an email address, for example name@example.com');
    if (isValid) setStatus('You are subscribed.');
    else event.currentTarget.querySelector<HTMLInputElement>('[name="email"]')?.focus();
  }

  return (
    <main id="main" tabIndex={-1}>
      <h1>Shop</h1>

      <nav aria-label="Shop sections">
        <a href="/"><img src="/logo.svg" alt="Acme home" /></a>
        <a href="/cart" aria-label="Cart"><img src="/cart.svg" alt="" /></a>
        <a href="/shipping">Read more about shipping</a>
      </nav>

      <h2>Featured products</h2>

      {/* An informative image, and a decorative one */}
      <img src="/team.jpg" alt="Five team members packing orders in the warehouse" />
      <img src="/divider.svg" alt="" />

      <button type="button" aria-label="Close panel" onClick={onClose}>
        <CloseIcon />
      </button>

      <button
        type="button"
        aria-expanded={isOpen}
        aria-controls={listId}
        onClick={() => setIsOpen((open) => !open)}
      >
        Product list
      </button>
      <ul id={listId} hidden={!isOpen}>
        {products.map((product) => (
          <li key={product.id}>
            <img src={product.photo} alt="" />
            {product.name}
            <button
              type="button"
              onClick={() => {
                onAdd(product);
                setStatus(`${product.name} was added to the cart.`);
              }}
            >
              Add<span className="sr-only"> {product.name} to the cart</span>
            </button>
          </li>
        ))}
      </ul>

      {/* Always in the page, so that screen readers announce changes */}
      <p role="status">{status}</p>

      <form onSubmit={handleSubmit} noValidate>
        <label htmlFor={emailId}>Email (required)</label>
        <input
          id={emailId}
          type="email"
          name="email"
          autoComplete="email"
          required
          aria-invalid={error !== null}
          aria-describedby={error ? errorId : undefined}
        />
        {error && <p id={errorId} className="field-error">{error}</p>}

        <label>
          Size
          <select name="size">
            <option>Small</option>
            <option>Large</option>
          </select>
        </label>
        <button type="submit">Subscribe</button>
      </form>

      <h2>See how it works</h2>
      <video src="/demo.mp4" controls>
        <track kind="captions" src="/demo.en.vtt" srcLang="en" label="English" />
      </video>
      <iframe src="https://example.com/map" title="Map of our store" />

      <button type="button" className="filter-button" onClick={() => dialogRef.current?.showModal()}>
        Filter
      </button>
      <dialog ref={dialogRef} aria-labelledby={dialogTitleId}>
        <h2 id={dialogTitleId}>Filter products</h2>
        <label htmlFor="filter-text">Product name</label>
        {/* autoFocus is correct here: the user has just opened the dialog */}
        <input id="filter-text" type="search" autoFocus />
        <button type="button" onClick={() => dialogRef.current?.close()}>Close</button>
      </dialog>

      <style>{`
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
        .skip-link:not(:focus) {
          position: absolute;
          transform: translateY(-200%);
        }
        .filter-button:focus:not(:focus-visible) {
          outline: none;
        }
        .filter-button:focus-visible {
          outline: 3px solid #1a5fb4;
          outline-offset: 2px;
        }
      `}</style>
    </main>
  );
}
