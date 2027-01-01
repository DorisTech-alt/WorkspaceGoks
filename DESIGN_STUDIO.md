# Goks Visual Design Studio

The Visual Design Studio is the design-to-code workspace alongside the existing Design Library.

## What it does

- Add sections, headings, body copy, buttons, image blocks and product cards to a visual canvas.
- Select an element in the preview and edit its text, alt text, font size, colour, background and alignment.
- Preview the design at phone (375 px), tablet (768 px) and desktop (1280 px) widths.
- Search product, fashion, food, home and lifestyle photography from several free, keyless sources: Openverse, Wikimedia Commons, The Met and NASA, or search all free sources together. Results are filtered to commercially usable CC0, public-domain, CC BY and CC BY-SA licences where the source reports them.
- Search Unsplash through its official API when `UNSPLASH_ACCESS_KEY` is configured.
- Click any image thumbnail to open a larger preview with creator, licence, source and attribution links kept beside the image metadata.
- Upload local JPEG, PNG, WebP, GIF and AVIF images. SVG files are intentionally not accepted.
- Save designs locally, reopen them, copy generated HTML/CSS, or download a VS Code-ready ZIP.
- Give the AI access to image search through the `design_asset_search` tool. The AI can use returned image URLs and metadata when writing project code.

## Image source and licensing behaviour

### Free image providers

Openverse, Wikimedia Commons, The Met and NASA work without API keys. The provider selector also offers **All free sources**, which queries the four keyless providers, deduplicates matches and reports any provider that failed or was rate-limited instead of hiding the error.

- **Openverse** requests commercial-use media and applies an explicit allow-list of CC0, public-domain, CC BY and CC BY-SA licences.
- **Wikimedia Commons** keeps only results whose reported licence matches that allow-list and strips HTML from creator metadata.
- **The Met** returns public-domain Open Access collection images.
- **NASA** returns public-domain NASA imagery and upgrades `http://` asset links to HTTPS.

The studio retains the title, creator, source page, licence, licence URL and attribution where supplied. The generated page and `ASSET_CREDITS.md` retain source and licence links. The Visual Studio media cards and Design Library image tab show creator/source/licence links next to each result and open a larger preview when a thumbnail is clicked.

CC BY and CC BY-SA images require the licence's attribution and other applicable conditions. CC BY-SA has share-alike requirements for adaptations. Users remain responsible for reviewing the source listing and exact licence before publishing a project. Search metadata is not a legal determination.

Image search is a discovery integration, not a mirror or bulk downloader. Third-party images stay at their source URL in generated code. Local assets uploaded by the user are copied into the active workspace and included in exports.

### Unsplash

Set `UNSPLASH_ACCESS_KEY` in the app process environment and restart Goks. On Windows, for example:

```bat
setx UNSPLASH_ACCESS_KEY "your_unsplash_access_key"
```

The access key is read server-side and is not stored in the Goks settings file or exposed to browser JavaScript. Without the key, the Unsplash option explains how to configure it and Openverse remains available.

The studio uses the exact image URLs returned by the Unsplash API and keeps photographer and Unsplash links with the required referral parameters. When a user inserts a result, the server calls the photo's returned `links.download_location` endpoint. Unsplash image URLs remain hotlinked in generated HTML; the export does not silently download and re-host API photos.

Follow the current [Unsplash API guidelines](https://help.unsplash.com/en/articles/2511245-unsplash-api-guidelines), [hotlinking guidance](https://help.unsplash.com/en/articles/2511271-guideline-hotlinking-images), [download-event guidance](https://help.unsplash.com/en/articles/2511258-guideline-triggering-a-download) and [licence](https://unsplash.com/license). Do not use the image search integration to scrape or bulk-copy a stock catalogue, and do not use these images as AI training data.

## VS Code handoff

Choose **Download for VS Code** in the editor. The ZIP contains:

- `index.html` — editable page markup.
- `styles.css` — responsive page styles.
- `design.json` — saved visual element data.
- `ASSET_CREDITS.md` — source, creator and licence references.
- `assets/` — uploaded local images used in the design.

Unsplash and Openverse images continue to reference their original HTTPS URLs in the HTML. Openverse attribution and licence links remain in the document. The ZIP does not claim to include remote images for offline use.

Extract the ZIP and open the folder in VS Code. The copied HTML and CSS are the first handoff format; convert or refactor them into React, Vue, Svelte or another framework as part of the application implementation.

## AI handoff

**Continue with AI** places the current design structure, element content, image URLs, providers and credit metadata into the chat composer. The user reviews the prompt and sends it. The AI has a server-side `design_asset_search` tool as well as the existing component, template, theme, UX playbook and token tools.

The search tool finds usable images; it does not train a model on them. The AI should preserve the image URL, creator, source, licence and attribution when producing code.

## Storage and safeguards

- Saved visual design documents are stored in the Goks app data directory.
- Uploaded images are copied into the active workspace's `design-assets/` folder so that project code can reference them.
- Uploads are limited to 15 MB and validated against supported raster image signatures. SVG is excluded to avoid importing active markup.
- A website document supports up to 20 pages, 250 visual elements per page and 1,000 elements across the full website. Each page stores its own HTML, CSS and JavaScript source snapshot with bounded file sizes.
- Generated design documents use an explicit allow-list of CSS properties and safe URL rules. Image URLs must be HTTPS or point to the local workspace asset path.
- The editor is a visual front-end design and prototype workspace, not yet a complete Figma replacement. Free-form vector pen/path drawing, arbitrary rotation and positioning, multi-user collaboration and advanced live design-token binding remain future increments.
- Commerce product, stock, price, customer and checkout data remain presentation placeholders. Real payments, authentication, inventory and order processing require a separate secure backend.

## Endpoints

- `GET /api/design/assets/search?q=...` — search Openverse images.
- `GET /api/design/assets/search?q=...&provider=all` — search all free keyless providers (Openverse, Wikimedia Commons, The Met and NASA).
- `GET /api/design/assets/search?q=...&provider=wikimedia|met|nasa` — search one free provider.
- `GET /api/design/assets/search?q=...&provider=unsplash` — search Unsplash, when configured.
- `POST /api/design/assets/unsplash-use` — trigger the selected photo's official download-location event.
- `POST /api/design/assets/upload` — save a validated local raster image.
- `GET /api/design/assets/local` — list local workspace images.
- `GET /api/design/studio/documents` and `POST /api/design/studio/documents` — list and save designs.
- `GET /api/design/studio/documents/{id}` — reopen a saved design.
- `POST /api/design/studio/export` — return the VS Code project ZIP.


## Advanced editor, reusable layers and React/Vite export

The visual editor stores one nested document tree: every element has a stable ID and may be attached to a section. The tree drives the canvas, layer panel, saved design file and code exporters.

### Drag, reorder and layers

- Drag an element onto a section in the canvas to nest it.
- Drag layer rows to reorder siblings or nest an element into a section.
- Use the up/down, Nest in section and Move out controls for keyboard-friendly structural edits.
- Duplicate with children and delete a complete subtree from the selected element's properties.
- Reordering a section moves its nested children together. Parent IDs are checked and normalized on save to avoid invalid/cyclic trees.

### Reusable components

Select a layer, optionally a section containing nested blocks, enter a component name and choose **Save selected**. Goks stores its nested structure as a reusable design component with a version number. Insert the component from the reusable components shelf in another design; each inserted copy receives fresh element IDs and keeps its hierarchy and media credits.

Reusable components are design-time snippets. Updating a saved component version does not silently overwrite instances that have already been inserted into a document.

### React/Vite handoff

Choose **React/Vite ZIP** to export a runnable React and Vite project. The archive contains:

- `package.json`, `vite.config.js` and `index.html`
- `src/main.jsx` and `src/App.jsx`
- `src/components/DesignBlocks.jsx` with reusable `SectionBlock`, `ImageBlock` and `ProductCard` components
- `src/styles.css`, `design.json`, `ASSET_CREDITS.md` and `README.md`
- `public/assets/` for uploaded local images used by the design

Extract the ZIP in VS Code, then run:

```sh
npm install
npm run dev
npm run build
```

The browser preview and generated HTML/React projects use the same nested layer tree. Remote photo URLs remain remote and preserve creator/source/licence information; local uploads are packaged in the project. The generated storefront values remain presentation placeholders, not working inventory, checkout, payment or account logic.

The browser regression workflow checks canvas-to-layer drag-and-drop, reusable component save/insert, responsive editor layout, and runs `npm install` plus `npm run build` against a generated React/Vite archive.


## Live code workspace and source synchronisation

The generated-code panel includes editable index.html, styles.css and script.js sources. The fields provide offline syntax highlighting, line numbers, tab indentation and automatic indentation for nested blocks. Edits are saved locally per design so a browser refresh does not discard an unfinished source draft.

The source preview is a separate sandboxed iframe. HTML and CSS changes refresh automatically; JavaScript runs inside that preview and the frame does not receive the Goks origin. The preview content policy blocks network connections, nested frames, objects and form submissions. Use the phone, tablet and desktop controls to inspect the same source at different viewport widths.

Source and visual changes have explicit synchronisation actions:

- Sync source to visual design updates supported text, image, product and allowed style properties in the design layer tree when the source element retains its data-goks-node-id marker.
- Sync visual edits to source updates those supported elements in the editable HTML while preserving unrelated custom markup, CSS and the separate JavaScript source.

Custom elements and framework-specific code stay in the source project; they are not converted into visual layers automatically. Rebuild source from the visual tree only when you intend to replace the current HTML and CSS draft.

## Additional framework exports and deployment handoff

The studio can export:

- Static HTML/CSS/JavaScript projects.
- React and Vite projects.
- Vue 3 and Vite projects.

Project ZIPs preserve local uploaded images and include asset attribution records. The framework and static exports include starter configuration for Netlify, Vercel and Cloudflare Pages, plus a DEPLOYMENT.md with build and CLI instructions. Vite-based projects build to dist/; static HTML projects publish from the project root.

These are deployment-ready project archives, not automatic publishing. Create the site in the hosting provider and authenticate with its CLI or dashboard. Provider credentials remain outside the exported source and must never be committed to the project. Payment, authentication, database and other production services still need separately configured secure backends.

The browser regression workflow checks live JavaScript preview execution, source-to-layer and layer-to-source synchronisation, the offline editor, responsive canvas layouts, the approved templates and generated framework project builds.

## Compact workspace and dark theme

The main navigation keeps only common actions visible. Access settings, help and workspace details are grouped into expandable sections. The Design Library has one search bar, category tabs and a More menu. Visual Studio keeps secondary assets and export choices in small expandable panels.

The app follows the computer's dark or light theme the first time it opens. Use the theme control in the sidebar to change it. The choice is saved for the next launch. The code workspace uses one file tab at a time, so HTML, CSS and JavaScript each get the full editor width. The live preview remains below the editor and can be checked at phone, tablet and desktop sizes.

## Developer templates

The approved library now includes developer-focused examples as well as common product layouts:

- Developer console dashboard
- Desktop app settings
- API status monitor
- Analytics reporting dashboard
- Wallet card management
- SaaS project workspace
- Commerce checkout review
- Mobile app onboarding

All names, usage figures, incidents, balances and account details in the templates are sample data. They do not connect to a real service.

## Template photography and code screenshots

Several approved templates (photography portfolio, commerce storefront, commerce product page, real-estate listing, agency marketing site and the developer console) ship with real imagery instead of gradient placeholders:

- Photographs are stored locally under `static/assets/design/` and referenced in template markup with `{{asset:design/<file>}}` tokens. `design_lib` resolves each token to a deterministic embedded data URL when a template is loaded, so previews, exports and standalone template ZIPs are self-contained and satisfy the Studio Content Security Policy (`img-src https: data: blob:`).
- The developer console shows a real, line-numbered code screenshot captured from this repository (`static/assets/academy/`), generated by `.github/scripts/capture_code_screenshots.py`.
- Every photograph is a CC0, public-domain or CC BY work. Licensing, creator and source are recorded in `static/assets/design/credits.json` and repeated in each template's `credits` metadata and exported `README.md`. Replace the placeholder photos with your own work and keep the attribution notes.

Missing or unsafe asset names are left as literal tokens rather than loading an unintended file, so a typo fails visibly instead of silently embedding the wrong image.

## Software export files

Static, React and Vue exports share a common project setup. Each includes build instructions and starter settings for:

- Web hosting: Netlify, Vercel, Cloudflare Pages, GitHub Pages, Firebase Hosting and AWS Amplify.
- Containers: Dockerfile, Docker Compose and Nginx settings.
- Desktop apps: Electron and electron-builder targets for Windows NSIS/portable, macOS DMG/ZIP and Linux AppImage/DEB.
- Installable web apps: a PWA manifest, icon and service worker.
- Project hygiene: .gitignore, .env.example and SECURITY.md.

The exported desktop workflows can build each operating system in GitHub Actions. To publish signed installers, add your own certificates and secret values to your build environment. Do not commit them to the project. Publishing still requires a site or app listing in the hosting account you choose.


## Multi-page website design and responsive editing

A saved Studio design can contain up to 20 pages, for example Home, Shop, About, Contact and FAQ. Use the page bar above the canvas to add a blank page, duplicate a page, rename it or delete it. Each page has its own layer tree and saved HTML, CSS and JavaScript source.

The page navigation is included in the preview and in Static, React/Vite and Vue/Vite exports. Additional static HTML pages are placed in `pages/`; React and Vue exports use an in-app page switcher. Page links are generated from the page names and kept within the exported project.

Use the Desktop, Tablet and Phone preview controls, then select an element and change **Edit for screen size** in Properties. Desktop styles are the default. Tablet and phone values are saved as overrides and are emitted as media queries in the exported CSS. Use **Reset phone overrides** or **Reset tablet overrides** to return that element to its desktop values for that screen size.

The canvas includes image/product fit controls, element frame sizes, a resize handle on selected elements, shape blocks and dividers. Button elements can have safe HTTPS links, email/phone links, page links or section anchors. Website navigation, image credits and page source are preserved when the design is saved or exported.

A multi-page project ZIP includes the ready-to-preview website plus a `source/` folder containing the saved per-page HTML, CSS and JavaScript snapshots. This keeps custom code available alongside the generated visual project. The source snapshots are not automatically merged into React/Vue components; those exporters create framework code from the visual layer tree and include the saved source folder for continued code-first editing.

## Flutter starter project

The Design Library also includes **Luma Beauty Flutter storefront**, a separate Flutter/Dart mobile-app starter. It contains `pubspec.yaml`, a Material 3 theme, shared product cards, Home, Shop, Bag and Profile screens, and a widget test.

It is a real Dart project, not an HTML page. Download its ZIP, extract it, open the folder in VS Code or Android Studio, then run `flutter pub get`, `flutter analyze` and `flutter test`. It is a front-end sample only: product data and the bag are local demo state. Add a backend, accounts, catalogue, delivery and payment services before using it with customers.

The repository's quality workflow runs Flutter analysis and widget tests for this starter.


## Image and video generation services

Image and video generation use separate media endpoints. A chat model by itself does not create image or video files. Configure one of these server-side environment variables for each kind:

- Hosted image: `IMAGE_API_URL` and optional `IMAGE_API_KEY`.
- Local image: `LOCAL_IMAGE_API_URL` and optional `LOCAL_IMAGE_API_KEY`.
- Hosted video: `VIDEO_API_URL` and optional `VIDEO_API_KEY`.
- Local video: `LOCAL_VIDEO_API_URL` and optional `LOCAL_VIDEO_API_KEY`.

Local endpoints may use HTTP only on loopback (localhost). Hosted endpoints must use HTTPS. Environment settings take precedence over saved app settings. Saved keys are protected by the app's Windows key protection where available and are never returned by the public configuration endpoint.

The adapter accepts immediate binary image/video responses, base64 fields, and secure media URLs. It also supports asynchronous providers when the initial JSON response includes a provider-supplied status URL, for example:

```json
{
  "id": "job-123",
  "status": "queued",
  "status_url": "/v1/jobs/job-123"
}
```

The status URL must resolve to the same scheme, host and port as the configured media endpoint. Goks polls that URL, accepts processing/pending states and saves or returns the completed media result. Provider failure messages are shown as readable generation errors. The current polling window is up to six minutes; a provider that returns only a job ID without a status URL needs a provider-specific adapter before it can be used. A final media URL must be HTTPS or a local loopback URL. Never place API keys in query strings or in the endpoint URL.

The configuration and status routes are `GET /api/media/config`, `POST /api/media/config` and `GET /api/media/status`. Do not expose media API keys to browser code or commit them to a project repository.

### Built-in local image and PDF creation

When no external image endpoint is configured, Goks can still create real `.png` and `.jpg` files through its built-in local graphic renderer. The `generate_image` tool draws a deterministic graphic from the prompt (gradient, shapes and typography) and saves it under the workspace `images/` folder. This is a local graphic renderer, not an AI image-generation model; connect an external service for photorealistic or model-generated images.

The `create_pdf` tool builds real `.pdf` documents with `fpdf2`, with headings, lists, code blocks, blockquotes and page footers. Files are saved in the workspace `documents/` folder by default or at a safe workspace-relative path. Generated images and PDFs appear in the chat with a preview or download link. Video generation still requires an external service.
