# Printezy reference UI stabilization

The storefront keeps the existing Next.js/FastAPI application, approved gift-box
logo and favicon, catalogue APIs, authentication, saved designs and commerce flows.

## Root causes and changes

- Earlier CSS layers left the hero cream, oversized mobile spacing, four-column
  featured cards and an absolutely positioned search with no mobile submit button.
  `storefront.css` establishes the navy/coral reference composition and breakpoints.
- The hero's minimum height combined with its aspect ratio expanded its width on
  tablets. Its dimensions now stay within the content container.
- Uniform sheet crop metadata did not match the existing image sheets' actual row
  boundaries. Cropped cells now fit individually, without adjacent products or
  distorted images. Product detail and seller media use the same image component.
- The design preview allowed its transformed sheet to escape the container. The
  container now clips its own image; document-wide overflow hiding was removed.
- Customer registration sent a string instead of the API's required consent
  boolean. The form now sends the correct payload.
- Repeating a header search on the shop route retained the previous listing state.
  Initial server data and the listing key now follow the submitted query.
- Product variant selection was disconnected from the customization studio. The
  selected active variant is carried into the existing saved-design editor.
- The mobile design canvas's minimum height forced it wider than the viewport.
  Its dimensions now adapt independently. New text fits configured normalized
  print areas; legacy percentage preview zones retain existing whole-canvas mode.
- Cart quantity/removal changes did not refresh header counts. They now announce
  successful mutations. Wishlist controls handle pending updates and failures.
- Seller navigation included two nonexistent routes. Those links were removed;
  existing seller workflows remain intact.
- Bulk pages had a negative photograph margin that exceeded the desktop viewport,
  and a support CTA pointed to a missing route. The photograph stays inside its
  container and the CTA uses the existing support chat entry.
- On-demand image optimization stalled during local browser testing. Existing
  catalogue photos are now prepared as WebP assets (25,163,738 original bytes to
  1,652,404 derived bytes across 12 photos), served directly by Next Image.
  Original assets and API URLs remain intact; remote/uploaded photos retain normal
  Next optimization. Eager catalogue prefetch and invisible card hover images were
  removed to reduce unnecessary requests. Existing fonts are hosted locally.

## Reproduce verification

Verified locally on 13 October 2026:

- Frontend: 66 tests passed; ESLint, TypeScript and production build passed.
- Backend: 87 tests passed, with three existing dependency/serialization warnings.
- Browser: homepage at 320, 360, 375, 390, 430, 768, 820, 1024, 1280, 1440 and
  1920px; 26 customer/seller entry routes at 1440, 768 and 390px (78 page checks).
- Navigation destinations, mobile menu/Escape, repeated and empty searches,
  wishlist persistence/merge, gallery zoom/views, selected variants, saved-design
  cart additions, quantity/removal counts, registration/login/logout and form
  validation passed. No unexpected console/runtime/hydration errors, network
  failures, broken images or horizontal page overflow were recorded.
- Expected unauthenticated 401 responses and the checkout email-verification 403
  are authorization guards. Live payments and email delivery were not exercised.
- Screenshots: `.dev/browser/viewport-1440.png`, `viewport-768.png`,
  `viewport-390.png`, their full-page counterparts and per-route screenshots.

Run the backend on `http://localhost:8000` and the frontend on
`http://localhost:3000`, with the existing development catalogue.

```powershell
npm test --prefix frontend
npm run lint --prefix frontend
# From frontend:
npx tsc --noEmit --incremental false
npm run build
npx playwright install chromium
npm run test:e2e
# Optional installed Chrome:
$env:E2E_BROWSER_CHANNEL = 'chrome'
npm run test:e2e
```

The browser script only permits local services. It creates clearly named local
QA accounts and saved designs, tests guest wishlist merging and cart mutations,
and checks the email-verification gate without placing an order or charging a
payment. Screenshot and result output is in `.dev/browser/` (ignored by Git).
Backend regressions use an explicit workspace temporary directory because the
default Windows pytest temporary directory was inaccessible.

## Asset provenance

Catalogue WebP files are compressed derivatives of existing repository photos;
no product, price, review, discount or inventory record was fabricated. The
promotional hero is separate artwork, identified as printing inspiration in its
alternative text, rather than a catalogue photograph.

- Hero: `frontend/public/images/hero-merchandise.webp`, 106,724 bytes. Generated
  with the built-in image-generation tool, then resized/compressed for the site.
- Original output retained at
  `C:/Users/ravi2/.codex/generated_images/01a13508-d35d-7dc3-8f94-6557e8c9234f/exec-3f8c59c2-8480-4ead-b18b-a202c6abb6fd.png`.
- Fonts: original variable fonts from the Google Fonts `ofl/dmsans` and
  `ofl/manrope` repositories. SIL Open Font License copies are included beside
  the font files in `frontend/public/fonts/`.
- The attached reference screenshot is not included in the website assets.

Generation prompt:

> Use case: product-mockup. Asset type: standalone website hero merchandise photograph, NOT a UI screenshot. Create a realistic high-end studio photo matching this scene: a white cotton T-shirt hanging on a wooden hanger against a dark navy panel wall, on a warm wood tabletop a white ceramic mug and a beige baseball cap, with a framed mountain print and leafy green plant behind. T-shirt graphic has original coral and navy playful typographic art reading 'Good Things Take Time'; mug says 'Your Design Here' in dark navy. No brand logos. Wide landscape 3:2 composition, shirt prominently in center-left, mug front center, cap front right. Full products visible, detailed cotton and ceramic textures, warm daylight. Dark navy #102C4B at left edge blending into the backdrop, softly lit cream wall right. Only merchandise photo, no webpage text, heading, buttons, navigation, prices, UI, border or watermark. This is an original promotional concept photograph, not evidence of catalogue inventory.
