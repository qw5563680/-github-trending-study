# @plannotator/ui

Plannotator's document UI — markdown rendering, themes, the annotation editor, settings, comments, and layout — as installable building blocks. Published so a separate app (the commercial Workspaces app) can reuse the exact same experience, while Plannotator itself stays unchanged.

Ships with **`@plannotator/core`**: a small, browser-safe, zero-dependency package of the pure utilities and types `ui` builds on (carved out so `ui` can be installed standalone without Plannotator's server code).

## Why this exists

Workspaces needs the same document experience Plannotator has — render docs, annotate, comment, theme, edit — but backed by its own infrastructure (its own storage, auth, realtime, AI). Rather than fork or rebuild, it **installs these packages and plugs in its own backend.** Plannotator passes nothing and behaves exactly as before.

## How it works: host-override seams

Every place the UI talks to a backend (loading a doc preview, saving settings, persisting drafts, streaming comments, listing files, calling AI, etc.) is an **optional seam** that defaults to Plannotator's behavior. A host swaps in its own implementations through **one call at startup**:

```ts
import { configurePlannotatorUI } from "@plannotator/ui/configure";

configurePlannotatorUI({
  storageBackend,              // where settings persist
  identityProvider,           // who the current user is
  imageSrcResolver,           // how image paths resolve to URLs
  uploadTransport,             // where pasted/attached images upload to
  docPreviewFetcher,
  fileTreeBackend,
  draftTransport,
  externalAnnotationTransport, // live/agent comments
  aiTransport,
  skillCatalogTransport,       // skill-reference catalog for comment composers
  skillContentTransport,       // human-only skill contents for feedback injection
  skillReferenceExport,        // false: no per-comment "Skills referenced" list (a host composing one block per message)
  skillInstructionsDestination, // what the human-only line says instructions go with (default "your feedback")
  serverSync,
  webmcp,                      // browser-agent (WebMCP) provider policy: { enabled, namePrefix }
  mathRendererLoader,          // how KaTeX loads when no renderer is registered before first math render
  identityGenerator,           // sync generator behind the default "tater" name (no identityProvider)
  alertIconRenderer,           // (name) => ReactNode | null for a GitHub alert title line's <!-- icon: name --> (default: null, the type's icon)
  fenceTheme,                  // (colorTheme, mode) => Shiki theme name | undefined for code fences (default: SHIKI_THEME_MAP, else plannotator-fence-dark/light: Pierre's default with its low-contrast colours fixed; outside a ThemeProvider the mode is the page's)
  componentTooltips,           // true: ui's own hover text (components/HostTitle) draws as ui's Tooltip, not a native title (ui 0.53.0; default false)
  commentCard,                 // true or { pane, foot } (CSS selectors): the comment box is a small card by the words, "Comment" on its button, a chevron that keeps the words; import "@plannotator/ui/comment-card.css" (default false: today's popover)
  visibleCommentDrafts,        // true: a Viewer comment closed with words keeps its highlight and a floating "Draft" badge that reopens it (default false)
  digitHexIssueRefs,           // true: digit-only #123456 / #12345678 link as issue refs (when a ref link can be built), not hex swatches (default false)
  crossRepoRefsWithoutRepo,    // true | { host }: owner/repo#123 links on github.com, or that host, where InlineMarkdown has no githubRepo (default false: plain text); may be set again, mounted text re-renders
  touchSelectionToolbar,       // true: on a touch screen the selection toolbar goes below the selection (clear of iOS's edit menu), inside the screen, with 44px buttons (default false)
  refCardTransport,            // (href, ref, signal) => card data for an issue / PR / MR link; with one, useRefHoverCards(rootRef) draws hover cards (default: none, no card, no request). refCardRouteTransport(route) builds one over a server route
  refCardBitbucket,            // true: Bitbucket Cloud pull request links get a hover card too (default: false, plain links); only for a host whose transport reads them
  refCardAction,               // (ref, result) => { label, open } | null: the host's own link on a ref card, left of "Open on GitHub", asked when a card draws, on refreshRefCardAction() and on the press (default: none, the forge's link alone). The Inbox's "Open in Reviews"
  refCardClick,                // true: a plain click / tap / Enter / Space on a ref written in prose (InlineMarkdown's #12, owner/repo#12, a bare URL to the page itself) opens its card pinned instead of following it (default false: a click follows the link). Any other link follows its href either way
  deferOffscreenCodeHighlight, // true: a code fence off screen stays plain until it comes near (highlighted before it shows), the rest in idle time (default false)
  codeHighlightWorker,         // { html(code, lang, theme) }: with deferOffscreenCodeHighlight, a waiting fence's markup made off the main thread (default: none)
  loadSettingsFromBackend,     // true: re-hydrate settings from your (synchronous) storageBackend after install, applied last
  pageMarks,                   // true: <body data-pn-popout> while a PopoutDialog is open, <html data-pn-selection-chooser> while the code review's selection chooser shows, so a host's build can key theme.css's / comments.css's html:has(…) / body:has(…) on them (default false)
  clickAWord,                  // false: a click on a word in the Viewer's Select input method makes nothing, as before (default true: it highlights the word); the Viewer's own clickAWord prop wins
  diagramRemoteLoads,          // false: labels, styles, directives and front matter keep only #fragments and data: pictures. For every source tested nothing loaded from a fence Pele drew, but that is not a guarantee; in a fence that falls back to Mermaid (the source can decide which engine draws a fence, and Pele failing to load sends every fence to Mermaid), a diagram's own style / classDef statements, which Mermaid applies itself (seen in state, class, block and treemap diagrams), plus picture nodes and sequence actor icons still load unless your page CSP blocks them, so an enforced CSP is REQUIRED for a guarantee (a Content-Security-Policy-Report-Only policy does not block): img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data: (HANDOFF "Diagrams that load nothing from another host"). Default true, as before
});
```

Anything you don't pass keeps Plannotator's default. A few component-specific overrides (e.g. an "open in editor" diff action) are passed as props where you render that component.

### Resize-handle seams (`ResizeHandle` / `useResizablePanel`)

The sidebar/panel resize handle exposes seams for hosts that want different edge interactions (e.g. no hover reveal, click-to-collapse). All default to today's behavior — pass nothing and it's unchanged.

- **Suppress / restyle the hover reveal.** The inner visible track carries a `[data-resize-track]` attribute (same host-CSS pattern as the collapse button's `[data-collapse]`), and `ResizeHandle` takes a `trackClassName` prop. To kill the pop-in from host CSS:
  ```css
  [data-resize-track] { background: none !important; }
  ```
- **Click-to-collapse anywhere on the handle.** The handle can't tell a click from a drag-start on its own — the hook owns the pointer state machine. Pass `onClick` to `useResizablePanel`; it fires on pointer-up only when the pointer never traveled past `clickThreshold` (default 4px), so a genuine click on the full-width handle can collapse the panel while drags still resize:
  ```ts
  const resize = useResizablePanel({ storageKey, side: "left", onSnapClose: collapse, onClick: collapse });
  ```
- **Resize from the keyboard.** `resizeTo(px)` from `useResizablePanel` sets the width the way a finished drag does: clamped to `minWidth`/`maxWidth`, applied, and saved under `storageKey`. A value that is not a finite number is ignored.

Building your own tooltip and removing the built-in double-click reset are host-side concerns (override `onDoubleClick` where you render the handle).

### Page frame (`components/frame`, `frame.css`)

The rail, edges, versions panel, reading line and phone sheets around a document, with host words, storage and colours passed in. See [`components/frame/README.md`](components/frame/README.md).

### Lazy renderers and the eager entries (`utils/math`, `utils/generateIdentity`, `utils/mermaid`; 0.32.0)

`Viewer` displays native diagram fences as source by default. To render and annotate them, wrap the viewer in `NativeDiagramProvider` from `@plannotator/ui/components/diagram/NativeDiagramProvider`. The provider loads the native canvas on the first diagram. Extended font outlines load from the host’s own assets when a label needs them. Native diagrams use the active surface’s theme colors, including custom light and dark palettes. Changing the theme keeps the current viewport, pins, and open comment editor. An explicitly authored paper or primary ink selects the drawing’s own palette. Individual header tones and compatible fills take precedence over the host defaults. The CLI exports the authored SVG.

The Mermaid runtime, the Graphviz engine, KaTeX and the username dictionary are off the static import graph of `Viewer`, so a host that bundles by route does not download them for a plain markdown read. Graphviz has its own slot since 0.41.0 (`utils/graphviz`, the same shape as Mermaid's: lazy `import('@viz-js/viz')` on the first dot fence, or `setGraphvizRuntime` from the host) and the block shows the source fence under a status until the SVG lands. Mermaid, Graphviz, KaTeX and the dictionary sit behind synchronous slots:

- **Math.** Without registration, a math node renders its TeX as text in the same wrapper (same `data-math-tex` / `data-math-display` / `aria-label` / class names), loads KaTeX via `import('katex')`, and re-renders typeset. To keep math typeset on the very first commit, as Plannotator does, add one line to your entry: `import "@plannotator/ui/utils/math-eager";`. To put KaTeX and its stylesheet on one lazy chunk instead, pass `mathRendererLoader`. The stylesheet remains your job either way (see "Consuming it", step 3). The default `import('katex')` is the only runtime mention of `katex` in the package and lives in `utils/math-default-loader` (0.33.0), called only while no loader is registered; a registered loader is never backfilled by it, though a default load already in flight at registration still fills the slot (pre-existing), so register the loader before the first math render. Chunk emission is static, so a bundler still emits that chunk (never requested) unless you alias the module away; see HANDOFF.md "Lazy renderers and eager entries" for the two-line alias. The Mermaid runtime has its own `import("katex")` for `$$` labels, which leaves a second, shared KaTeX chunk in a host build even with the alias; since 0.34.0 a host redirects that one import (for importers inside the `mermaid` package only) to `@plannotator/ui/utils/mermaid-math-slot`, which typesets the labels through your registered renderer, so one KaTeX chunk remains and it is yours. Recipe and measurement in HANDOFF.md, same section. `resetMathRenderer()` empties the slot only and keeps a registered loader (0.34.0); `setMathRendererLoader(null)` is the explicit way back to the package default.
- **Mermaid.** Without registration, the first diagram on a page fetches the runtime through `import('mermaid')` and the block shows the source fence under a "Rendering diagram" status until the SVG lands; a failed import is dropped from the memo, re-attempted once after a short delay, and the error panel (with the source) offers Retry, which issues another fresh attempt. **Since 0.40.0 (Mermaid 12.0.0, ELK layout by default, Safari 17.4+) this lazy path is Plannotator's own**: the plan editor no longer imports the eager entry, so a document with no diagram never downloads the runtime in a chunked build. `import "@plannotator/ui/utils/mermaid-eager";` in your entry registers and initializes the runtime at startup instead, if you would rather it never fail separately from the app. Mermaid 12 lays flowchart, state, class, ER and requirement diagrams out with ELK (orthogonal edges, different packing); every generated SVG `id` keeps its 11.x shape, but children of `g.edgePaths` are now in declaration order, so select edges by id (`{renderId}-L_{from}_{to}_{n}`, `{renderId}-edge{n}`), never by DOM position. Details in HANDOFF.md "Mermaid 12 (0.40.0)". **Diagrams follow the colour theme.** Before every render `MermaidBlock` calls `applyMermaidTheme` (`utils/mermaidTheme`), which reads the theme tokens off the document (`--background`, `--foreground`, `--card`, `--border`, `--muted`, `--muted-foreground`, `--primary`, the accent tokens and `--font-sans`; `readThemeTokens`), derives a complete `themeVariables` set for every diagram family from them (`buildMermaidThemeVariables(tokens, mode)`, pure; base theme `dark` under a dark resolved mode, `default` under light; every text-on-fill pair guarded to WCAG 4.5:1 and every line 3:1, rule in the module doc) and runs the global `mermaid.initialize` once per `(palette, mode, shadow amount)` key, re-rendering mounted diagrams when the key changes. The key comes from `useTheme()`, so a host that mounts `ThemeProvider` and ships `theme.css` gets diagrams in its palette with nothing to configure. **The node shadow follows the palette too.** Mermaid 12's neo look shadows every node from a fixed `rgba(185,185,185,1)` grey; the mapping keeps the look and replaces that filter, setting `themeVariables.dropShadow` from the page's own ground at `options.shadowAmount` (0..1, default `DEFAULT_MERMAID_SHADOW_AMOUNT` = **0.7** of Mermaid's geometry; 1 reproduces its `1px 2px 2px` exactly, 0 publishes `dropShadow: false` and the neo rules render `filter: none`). Its polarity follows the page — lighter than the ground on a dark page, darker on a light one, which is what Mermaid's own `insertLookDefs` does and what keeps a shadow visible at all. A host that wants Mermaid's grey passes its own `themeVariables.dropShadow` after ours; one that wants none passes `{ shadowAmount: 0 }`. `mermaidThemeKey(palette, mode, amount?)` appends the amount only when it is not the default, so a host that names none keeps the key it had. **Fallback contract:** with no tokens on the document (no `ThemeProvider`, no `theme.css`) `readThemeTokens` returns `undefined`, nothing is re-initialized, and the runtime keeps the static `MERMAID_CONFIG` it was initialized with, so such a host renders byte-identically to 0.39.0. `MERMAID_CONFIG` keeps its value and meaning (`securityLevel: 'strict'` pinned); the new exports are additive. Honest limit of any in-page retry: a browser records a failed module fetch in its module map for the page lifetime, so a fresh `import()` of the same chunk URL rejects without a request; the retry recovers failures after the fetch (engine instantiation, initialize) and hosts that version chunk URLs. A host that needs recovery from a failed first fetch uses versioned chunk URLs or a `vite:preloadError` reload at app level. The `Viewer`'s lazy blocks (Mermaid, Graphviz, HTML and SVG embeds), the diagram popout and the Source pane each sit in `components/LazyBlockBoundary`: when a chunk cannot load, that one block shows its source under a quiet "Couldn't load this view. Reload" line ("This page was updated. Reload to see this" when the chunk answers 404), and the rest of the page stays mounted.
- **Identity.** With an `identityProvider` the generator is never called and the word lists stay out of your bundle. Without one, default names come from a small built-in pool of the same `adjective-noun-tater` shape; `import "@plannotator/ui/utils/identity-tater";` registers the full dictionary, or pass your own `identityGenerator`.

Plannotator's own entries import the eager math and identity modules (`math-eager` and `identity-tater` in both `packages/editor/App.tsx` and `packages/review-editor/App.tsx`), which is what keeps math typeset on the first commit and names minted from the full dictionary; neither app imports `mermaid-eager` since 0.40.0, so the Mermaid runtime rides a lazy chunk, both on the share portal and in the plan and review apps (which since #1618 ship as one packed file whose server answers each chunk at `/assets/*`, instead of inlining them). `tests/entry-assets.test.ts` fails if an eager math/identity import is dropped or an eager Mermaid import creeps back. The plan editor also imports `utils/tater-sprites-eager`, which registers Tater mode's sprite sheets for the Viewer and the annotation toolstrip; a host that never turns `taterMode` on leaves it out, and the sheets stay out of its bundle. See HANDOFF.md "Lazy renderers and eager entries" and "Mermaid 12 (0.40.0)".

### Markdown editor extensions + wiki links (`MarkdownEditor` / `InlineMarkdown`)

- **`MarkdownEditor` takes CM6 extensions.** `extensions?: readonly Extension[]` (from `@codemirror/state`) is forwarded verbatim into the underlying editor — the seam for `wikiLinks(config)`, `y-codemirror.next` collab bindings, custom keymaps.

  > **⚠️ Captured once per `documentId` — not reactive.** The engine reads the array a single time at document mount; swapping the array later is silently ignored until a `documentId` change remounts. Pass a stable reference, and feed changing data through extension config callbacks that close over live state (refs/getters) — never through new arrays.

- **`wikiLinks` is re-exported from `@plannotator/ui/components/MarkdownEditor`** together with `WikiLinksConfig`, `WikiLinkSuggestion`, `WikiLinkResolvedTarget`, `WikiLinkStatus`. Import it from there — `@plannotator/atomic-editor` stays off the supported-import list:
  ```tsx
  import { MarkdownEditor, wikiLinks } from "@plannotator/ui/components/MarkdownEditor";

  const editorExtensions = [wikiLinks({ suggest, resolve, onOpen })]; // stable reference!
  <MarkdownEditor markdown={md} documentId={docId} editorHandleRef={ref} extensions={editorExtensions} />
  ```
- **`embedPicker(config)` and `embedSlashItem()` are re-exported from the same surface.** Compose the static item into `slashCommands({ items: [...] })` and pass the picker beside it in the stable `extensions` array. `getTargets`, `buildInsertLine`, optional `uploadTarget`, and optional `getNotice` stay live through callbacks. Optional `labels` (`upload`, `empty`, `noMatch(query)`) reword the three rows that say "HTML"; absent keys keep the built-in text. The host owns embed grammar and upload error UI; the package owns filtering, async anchor mapping, single-flight upload state, and paragraph-safe insertion through the re-exported `planEmbedInsert()`.
- **`linkWidgets(...specs)` and `refreshLinkWidgets` are re-exported from the same surface** (since 0.47.0, engine `@plannotator/atomic-editor` ^0.9.0), with the types `LinkWidgetSpec` and `LinkWidgetLink`. A spec's `match(link)` gets `{ url, text, title?, from, to }` for a single-line `[text](url)` link whose syntax the engine would hide, and returns a CM6 `WidgetType` to draw in the link's place (first non-null spec wins) or `null` for the engine's normal link. The reveal rule (caret, focus, pointer-press freeze, diff ranges) stays the engine's, so the widget comes and goes exactly when the hidden syntax would; `match` is never asked about table-cell links or links wrapping an image. `match` runs on every rebuild: keep it synchronous and side-effect free and implement `eq` on the widget. When the answer changes without a document edit (data arrived after mount), dispatch `view.dispatch({ effects: refreshLinkWidgets.of(null) })`; it changes no text and adds no history entry.
  ```tsx
  import { linkWidgets, refreshLinkWidgets, type LinkWidgetSpec } from "@plannotator/ui/components/MarkdownEditor";

  const spec: LinkWidgetSpec = { match: (link) => (isMine(link.url) ? new MyChip(link) : null) };
  const editorExtensions = [linkWidgets(spec)]; // stable reference!
  ```
- **The viewer resolves wiki-links synchronously.** `InlineMarkdown` takes `resolveLinkedDoc?: (target) => { label?; status?: 'active' | 'deleted' } | null` — called with the raw stored target (opaque ids like `doc_01XYZ`, no `.md` normalization). Return a `label` to display live titles (stored label is the fallback, target the last resort); return `status: 'deleted'` for a muted non-link ("Document deleted") instead of a live link. Absent or `null` → rendering is unchanged. Sync-only by design: back it with an in-memory cache.

Wiki links require `@plannotator/markdown-editor ^0.3.2` and `@plannotator/atomic-editor ^0.7.0` (see HANDOFF.md § "Wiki-link seams (0.27.0)"); link widgets require `@plannotator/markdown-editor ^0.5.0` and `@plannotator/atomic-editor ^0.9.0`, which is what 0.47.0 declares (see HANDOFF.md § "Host link widgets (0.47.0)").

### Hover-card providers and plain-text linkers (`utils/refCardProviders`; unreleased, core 0.25.32)

Hover cards beyond GitHub and GitLab, added for the Inbox's Linear cards (#3063). Two global registers, outside `configurePlannotatorUI`; both are empty by default, so a host that registers nothing renders and fetches exactly as before.

- **`registerRefCardProvider({ parse, owns, View?, label? })`** returns an unregister function. `refCardTarget(href)` (`utils/refCard.ts`) asks the providers after `parseForgeRefUrl`, so a provider's links get the same controller, delay, pinning, phone sheet and client cache as a forge link, fetched through the host's own `refCardTransport` (no transport, no card, as before). Its refs travel as `ForgeRef` objects whose `platform` names the provider at runtime. `RefCardView` hands a ref the provider `owns` to its `View` (same `RefCardViewProps`); `label` names the card for screen readers ("Linear issue ENG-123"). `components/RefHoverCard` also exports the card's parts for a provider's own card: `RefCardAvatar`, `RefCardMarkdown` (the safe body renderer: no images, links behind Open · Cancel), `RefCardStateIcon`, `refCardTimeAgo`.
- **`registerPlainTextLinker((text, previousChar) => spans)`** returns an unregister function. `InlineMarkdown` adds the spans beside bare URLs and code paths, never over one, never inside code or a link's label. Text already on screen re-renders when a linker comes or goes (`usePlainTextLinkers`).
- **`components/LinearRefCardView`** is the Linear card (`@plannotator/core/linear-ref-card` holds the link parser, `findLinearIdentifiers` and the card fields). Its optional `noKeyText` replaces the no-key line ("Add a Linear API key to see details here.") with the host's own words, such as where its key is set. The description and latest comment go through `htmlAsText` first: a line that would open a raw HTML block or a directive (`:::question`, `:::note`), also inside a quote, list item, alert or heading, is shown as code, so nothing from Linear reaches the HTML renderer or draws a callout or an answerable question card. It then parses the result as the renderer does, checking the content of every block except code and math (so a block type added later is covered), and falls back to one code block for the whole text. The Inbox registers it in `packages/inbox/linearCards.tsx`.
- **`utils/linearLinkCards`** exports `linearLinkCardProvider`, a provider for Linear issue links (`https://linear.app/<workspace>/issue/ENG-123`) that draws the card with `LinearRefCardView`. A bare `ENG-123` stays text. A host whose `refCardTransport` reads Linear issue links registers it with `registerRefCardProvider(linearLinkCardProvider)`. Plan review and annotate register it in `packages/editor/App.tsx`, code review in `packages/review-editor/App.tsx`.

### Frozen markdown diff (`MarkdownDiff`)

- **`MarkdownDiff` renders two markdown revisions as a frozen, themed comparison** — the newer revision as the real (uncollapsed) document, deletions projected struck-through in place, char/word change emphasis, a change-count toolbar with prev/next, a clickable keyboard-accessible overview rail, and a changed-line gutter. The surface is never editable (edits are rejected at the state and view boundaries; the content DOM is `contenteditable="false"`).
- **Same shim pattern as `MarkdownEditor`:** theme resolves from `ThemeProvider` (or pass `mode` directly), `gridEnabled` applies the identical card chrome, and `extensions` composes CM6 extensions — `wikiLinks` included — into the frozen view, with the same captured-once, stable-reference calling convention:
  ```tsx
  import { MarkdownDiff } from "@plannotator/ui/components/MarkdownDiff";
  import { wikiLinks } from "@plannotator/ui/components/MarkdownEditor";

  const diffExtensions = [wikiLinks({ resolve, onOpen })]; // stable reference!
  <MarkdownDiff originalMarkdown={older} modifiedMarkdown={newer} documentId={docId}
                editorHandleRef={ref} extensions={diffExtensions} />
  ```
- **Bytes are the contract:** `ref.current.getMarkdown()` / `.getOriginalMarkdown()` return the exact input strings (CRLF and trailing whitespace included); `getChangeCount()` / `goToNextChange()` / `goToPreviousChange()` drive review navigation.

Requires `@plannotator/markdown-editor ^0.4.0` and `@plannotator/atomic-editor ^0.8.0` (which adds a `@codemirror/merge` peer — declared by this package). See HANDOFF.md § "Frozen markdown diff (0.28.0)".

### Raw-HTML annotation viewer (`HtmlViewer`)

`components/html-viewer` is supported host surface as of 0.29.0: the overlay-projection annotation viewer for raw HTML (placed comment markers, pinpoint element anchors, shift-click multi-target comments). Its contract is **props plus the validated iframe message protocol** — not `configurePlannotatorUI()`, which only governs the backend surfaces around it. Drive the `annotations` prop (marker numbering derives from its array order); `readOnly` keeps markers painted and clickable while disabling all authoring. **0.29.0 also carries a breaking migration:** highlight.js is gone and `.hljs` selectors are inert — style code via the exported `pn-code` class (`CODE_BLOCK_CLASS` in `utils/codeHighlight`). See HANDOFF.md § "Raw-HTML annotation viewer + syntax-highlighting migration (0.29.0)" before upgrading from 0.28.0.

**`sandbox`** (published in ui 0.55.0): the srcdoc frame's whole `sandbox` attribute. The default is `"allow-scripts allow-modals"`, so a page's `alert`, `confirm` and `prompt` open. A host that shows documents other people wrote passes `sandbox="allow-scripts"`, so no dialog draws over its origin. `hostNavigates` still adds `allow-popups`. A non-string such as `null` gets the default. `""` is the strictest frame: no scripts, so nothing on the page can be annotated. A changed value applies when the frame next loads a document. Do not add `allow-same-origin`. See HANDOFF.md § "`HtmlViewer` `sandbox`".

**`inline`** (unreleased): `inline?: { height: number; colorScheme?: "light" | "dark" }` draws the page in the host's own text with none of the viewer's chrome: no card (background, corners, shadow), no bar above the frame (the global Comment button, attachments, the diff toggle), no ring while Annotate is armed. The frame is `height` pixels tall (the host measures the page; the bridge's own `resize` is not used), and it carries `colorScheme` on a transparent background, so a page with a transparent background shows the host's text behind it. A pin's comment box opens beside its element and ends above the frame's foot (`CommentPopover` `placement: 'side'` with `keepAbove`, below), its header names the element by tag and label ("rect · Pro, W3") and the row of target chips shows only from the second element on; the pinned element's box is a ring a little off its edge, and a comment's marker sits above its element, on its top edge at the clicked x (the clicked point where that edge does not show), so neither hides a small element such as a chart's bar; with Annotate on and focus outside the page, Escape runs `onAnnotateModeExit` in the capture phase and is used (`preventDefault`, `stopPropagation`), so the host's own Escape does not also run; while the host has a dialog, a sheet, a menu, a list of choices or a popover open anywhere in the window, Escape is left to the host (a window marked `data-chat-window` that stays open beside the text, such as an Ask AI window, counts only while focus is in it). Ignored with `fullViewport` and in live (`src`) mode. Absent → the viewer exactly as before. The Plannotator Inbox uses it for a message's live `html` block while the person comments on its elements (below).

**`structuralAnchors`** (unreleased): `structuralAnchors?: boolean`, a promise the host makes: the document shown is, byte for byte, the one every annotation in `annotations` was made on. Then an element with no text and no stable id (an SVG chart's bar) is anchored by its place and its signature: `HtmlElementAnchor.structure` (`HtmlAnchorStructure` in `@plannotator/core/html-anchor`: `{ path, ns, attrs }`, the child-index path from the root element, the namespace, and the element's own attributes). Restore follows the path and takes the element only on an exact signature match, never one nearby; otherwise the comment is unanchored. `parseHtmlElementAnchor` (core and ui) validates and caps it (`parseHtmlAnchorStructure`) and refuses an anchor whose `structure` is not valid. Absent → such an element gets no anchor, as before, and a `structure` a page posts is dropped. Ignored in live (`src`) mode. `HtmlEmbedHost.annotate` turns it on for a block, which shows only the comments made on its own source.

**`CommentPopover` `keepAbove`** (unreleased): `keepAbove?: HTMLElement | null`, for the comment card with `placement: 'side'`: the card ends above that element's foot (as much of it as shows; `visibleFootOf`) and stays inside the card's pane, beside the anchor (right, else left; from the anchor's top down, or from the foot up when the anchor is low), else over it, else under it, else on it. A phone docks the card as always. Absent → as before. `computeCommentCardGeometry` takes it as `floor`.

**Comments on a live `html` fence (`HtmlEmbedHost.annotate`; unreleased).** `Viewer`'s `htmlEmbeds` host may also pass `annotate: HtmlEmbedAnnotate`:

```ts
htmlEmbeds={{
  frameUrl,                 // as before: the fence's page, served under EMBED_RESPONSE_CSP
  annotate: {
    frameUrl,               // (document) => URL of the annotatable document, served under the SAME policy
    indexOf,                // (block) => its place among the document's live html blocks, from 1 (0: no pen)
    annotations,            // the document's comments that carry `htmlBlockAnchor`
    onAdd,                  // (annotation) => kept? (`blockId` and `htmlBlockAnchor` are set)
    selectedId, onSelect,   // the comment the host points at; a marker pressed
    onRestoreReport,        // { attempted, unanchored }: what a block could not draw
    allowImages,            // false: no image button in the comment box
  },
}}
```

Absent → no pen, and the block is the frame it always was. With it, a pen at the end of the block's caption turns on the viewer's pinpoint over the page: the block frames the page again through `HtmlViewer` (`inline`, `frameUrl`, `sandbox={EMBED_SANDBOX}`), from `buildEmbedDocument(html, { closeHead: true })` (core; `closeHead` ends our `<head>` before the page so the bridge lands in it; absent → the document as before). That second document, and the viewer's chunk, load only once the pen is first turned on or the block has a comment to show. The host must serve it under `EMBED_RESPONSE_CSP` and nothing wider: never `'self'`, never `allow-same-origin`. A comment carries `Annotation.htmlBlockAnchor` (`@plannotator/core/html-block-anchor`: `{ v: 1, index, id, sourceLine }`) beside `htmlAnchor` / `elementContext`; a block draws only the comments made on its place and its source, and reports the rest unanchored. The text highlighter skips rows with `htmlBlockAnchor`. `utils/parser` exports `additionalTargetsExportBlock` beside `elementContextExportBlock` for a host that writes its own feedback entry.

#### HTML annotation parity seams (0.32.0)

Everything a host needs around `HtmlViewer` to match Plannotator's HTML annotation experience, all additive and all defaulting to today's behavior. Requires `@plannotator/core` 0.25.0 (the `html-anchor` subpath), so install and publish core before ui:

- **`projectHostThreads(threads, { openOnly?, documentLevel?, maxTargets? })`** and **`buildPersistedHtmlAnchor(source, { maxBytes?, maxTargets? })`** from `components/html-viewer` (pure, from `@plannotator/core/html-anchor`): project stored rows onto the `annotations` prop in the order that becomes the marker numbering, and trim a composed comment's anchor for persistence with cap drops and size drops reported separately. A row with nothing restorable projects as a document-level `GLOBAL_COMMENT` by default (`documentLevel: 'global'`, never reported as unanchored) or, with `documentLevel: 'unanchored'`, as a textless page `COMMENT` the unanchored report names. **HTML-only:** the projection carries `originalText`, `htmlAnchor` and `htmlAdditionalTargets`, and pins `blockId` to `""`, offsets to `0` and no `startMeta` / `endMeta`; on the markdown `Viewer` a projected `COMMENT` with quoted text still re-anchors by whole-document text search, but with `blockId` `""` and offsets `0` it loses export ordering (every such row sorts first and ties), the "lines N-M" location label, disambiguation when the same text repeats (first match wins), and the no-flash meta restore; a host that needs those carries `blockId`, the offsets and the web-highlighter metas in its own projection. **Element context rides both helpers** (next publish, #1521): `buildPersistedHtmlAnchor` accepts `elementContext` on its source and `context` on each additional target and writes them back as `PersistedHtmlAnchor.elementContext` / `HtmlAnnotationTarget.context` (serialized after `htmlAdditionalTargets` and after each target's `anchor`, so a row without context stays byte-identical on the wire), and `projectHostThreads` returns both on the projection so a host panel and its per-row Copy see them. Contexts are shed before targets under `maxBytes`, whose 16 KiB default is unchanged. The validator, `parseHtmlElementContext`, lives in `@plannotator/core/html-anchor` and is re-exported from `components/html-viewer`.
- **`onUnanchoredChange`** is keyed to the bridge's restore (one complete report per document after the restore batch, the empty set included) and complete over the `annotations` prop: textless page rows are reported without being posted, and a locally minted id the host swapped out of its list is not. It replaces a host's `mark-applied` bookkeeping for the unanchored set; the local-to-server mark swap itself stays host-side. **Nothing is delivered before the bridge's first post-restore report for a document (per reload generation):** a prop-side change before that point does not fire the callback, so do not gate host state on a prop-side delivery arriving first; treat the first call as the restore's verdict.
- **`hooks/useHtmlRefresh({ fetchSnapshot, onSnapshot, onUnanchored?, onResult? })`**: the refresh cycle with the stale-response and document-change guards, backend behind `fetchSnapshot`.
- **`components/HtmlSurfaceControls`**: the eye / refresh / pen header controls with Plannotator's markup and `labels` overrides.
- **`AnnotationPanel` `unanchoredIds`**: an "Unanchored" chip on the listed cards.
- **Links travel on the link guard's port (bridge protocol 2).** A person's link click (`onOpenLink`) reaches the viewer only on a `MessagePort` that a small link guard, the first script in the frame's document, offers once per load with that load's key; the viewer takes one offer per load it started and never hands the frame a port. A `link-click` on the window, a forged `ready`, a second offer and a link with no person's click are ignored. During a person's click the page controls the address sent (it can rewrite or wrap the clicked target), so the host's own scheme and origin checks still decide what it opens. Nothing changes for a host that renders `HtmlViewer`; a host that builds the frame's document itself must change: see "What a host must change for bridge protocol 2" below.
- **`HtmlViewer` `scrollBehavior`** (`'auto'` for reduced motion) and **`maxAdditionalTargets`** (a product cap the bridge honors too). With the cap enforced upstream (bridge toggle, parent trust boundary on submit and on restore, `projectHostThreads` `maxTargets` on read), a composed comment never reaches the host with more targets than the cap, so a host's own cap-dropped handling (`capDroppedTargets` from `buildPersistedHtmlAnchor`, or a message-counting listener) is unreachable in normal operation; keep it only as a backstop for rows written by an older host build or by another writer. Byte-budget drops (`sizeDroppedTargets`) are a separate path and remain reachable.
- **`HtmlViewer` `scrollClear`** (optional `() => { left, top, bottom } | null`, frame pixels): where a host's own panel floats over the frame's right side. Read when an annotation is selected and sent as `clear` on `scroll-to`: a mark under the panel scrolls to just below it where the page can scroll and there is room, else it is centred as before. Absent or null: the message and the scroll are unchanged; an older bridge ignores the field.
- An `ExternalAnnotationTransport` whose `subscribe` emits `snapshot` on a host push keeps `useExternalAnnotations` off its fallback poll.

See HANDOFF.md § "HTML annotation parity seams".

#### What a host must change for bridge protocol 2

Bridge protocol 2 takes a person's link clicks off the window. The bridge no longer posts `plannotator-bridge-link-click` on the window, and the viewer no longer takes one from there.

**A host that renders `HtmlViewer`** (inline bridge or `bridgeScriptUrl`) changes no code. `onOpenLink(href, frame?)` fires as before. On `bridgeScriptUrl`, serve the `bridge-script.asset.js` of the same package version: an older asset reports version 1, the banner shows, and its links are not followed.

**A host that builds the frame's document itself** puts `BRIDGE_SCRIPT` or the asset into its own srcdoc or served page and listens for the bridge's messages. It does these steps for every load it starts:

1. **Mint a key** for every load it starts: every new srcdoc, every new `src`, every reload. Use `const key = newLinkKey()`, which gives 16 random bytes as 32 lowercase hex characters.
2. **Put the link guard first.** Make `html = injectLinkGuard(html, key)` the last step of building the document. The guard goes right after a leading doctype, or at the very start, so no byte of the page comes before it.
   - For a served frame, also put the key in the address: `src = withLinkKey(url, key, location.href)`. This adds `__pnk=<key>` to the address.
   - The guard reads that key in preference to the inline one, and removes it with `replaceState` before the page's scripts run.
3. **Arm the load before the frame can post.** Keep `key` as the expected key, mark the load "not taken", and close the previous load's port.
4. **Accept exactly one offer per load.** The guard creates a `MessageChannel` and posts `{ type: LINK_OFFER_MESSAGE, key }` to the parent, transferring one port. In the host's window `message` listener:
   - Take the offer only when all of these hold: `event.source === iframe.contentWindow`, the type is the offer, the load is not taken, `event.data.key === expected`, and `event.ports[0]` exists. Then mark the load taken and listen on the port.
   - Otherwise close `event.ports[0]` and ignore the message.
   - A wrong key does not use up the load. A second offer, even with the right key, is refused.
5. **Take links from that port only.** Each link arrives as `{ type: LINK_CLICK_MESSAGE, href }`, the raw href, at most 2048 characters.
   - Treat it as untrusted: refuse control characters, resolve it, and check its scheme and origin.
   - Never post a port to the frame. Ignore a window `link-click`.

**A host that loads the bridge as an external script** cannot use step 2's inline guard, for example because its CSP blocks inline scripts. Such a host builds its own document with `bridge-script.asset.js`, which is the same code as `BRIDGE_SCRIPT`. It puts the load's key on the bridge's own tag:

```ts
const key = newLinkKey(); // step 1; arm it before the frame loads (step 3)
const tag = `<script src="${bridgeAssetUrl}" data-plannotator-link-key="${key}"></script>`;
iframe.srcdoc = withMyBridgeTag(page, tag); // no injectLinkGuard: the bridge installs the guard from its tag
```

What the bridge does with the tag:

- When it starts, the bridge reads `data-plannotator-link-key` from its own tag (`document.currentScript`) and installs the link guard with that key.
- It does this only when no guard ran before it and the session is not live.
- The guard accepts only 32 lowercase hex characters, which `newLinkKey()` makes.
- The guard then offers the port exactly as in step 4, and steps 3 to 5 are unchanged.

What the host must get right:

- **A classic script.** Use a classic `<script src>`, not `type="module"`: a module has no `document.currentScript`, so the bridge finds no key.
- **A served frame.** You can also give the same key in the address (`withLinkKey`). The guard prefers the address's key. Arm the key you put in the address.
- **No key on the tag.** Without the attribute there is no guard, and no link is followed. Annotation still works.
- **Where the guard runs.** The guard runs where the tag is. Any script of the page that comes before the tag runs first and can take the guard's place, then send links with no click.
  - Put the tag before every script of the page that your document allows.
  - `HtmlViewer`'s `bridgeScriptUrl` path puts it at the end of `<head>`, which has the same limit.

**A host that stays on protocol 1 with the new bridge script fails closed for links.** On a link click:

- The bridge still stops the frame from navigating.
- In-page `#` links still scroll.
- The bridge never posts `link-click` on the window. Without a guard in the document it has nowhere to send the link, so no link is followed.

Annotation, selection and the other window messages are unchanged. The bridge's `ready` message reports `protocolVersion: 2`.

Before (protocol 1):

```ts
iframe.srcdoc = withMyBridge(page);
window.addEventListener("message", (e) => {
  if (e.source !== iframe.contentWindow) return;
  if (e.data?.type === "plannotator-bridge-link-click") openLink(e.data.href);
});
```

After (protocol 2):

```ts
import { LINK_CLICK_MESSAGE, LINK_OFFER_MESSAGE, injectLinkGuard, newLinkKey } from "@plannotator/ui/components/html-viewer";

let load = { key: "", taken: false, port: null as MessagePort | null };

function show(page: string) {
  load.port?.close();
  const key = newLinkKey();
  load = { key, taken: false, port: null }; // armed before the frame can post
  iframe.srcdoc = injectLinkGuard(withMyBridge(page), key); // last step: the guard goes first
}

window.addEventListener("message", (e) => {
  if (e.source !== iframe.contentWindow || e.data?.type !== LINK_OFFER_MESSAGE) return;
  const port = e.ports[0];
  if (!port || load.taken || e.data.key !== load.key) return port?.close();
  load.taken = true;
  load.port = port;
  port.onmessage = (m) => {
    if (m.data?.type === LINK_CLICK_MESSAGE && typeof m.data.href === "string") openLink(m.data.href); // check it first
  };
});
```

**What a page can still do.** During a person's click, the page's own script controls the address that is sent.

- It can rewrite the clicked link's `href`, or wrap the clicked element in a link, before the guard reads it.
- So a real click anywhere on a hostile page, even a click meant to place a pin, can send any address except `javascript:`.
- With no person's click, it sends nothing.

The host's own checks are what limit that address:

- `parseBridgeMessage` caps the href at 2048 characters and refuses control characters.
- In annotate and plan review, `resolveHtmlLinkIntent` decides what the address means:
  - A relative or root path opens as a linked document through `/api/doc`.
  - An image opens only from the page's own folder.
  - Another local file type only shows a toast.
  - Another origin opens in a new tab (`noopener,noreferrer`).
  - `data:`, `file:`, `mailto:` and `blob:` are dropped.
- In the Inbox, a link to a thread on the Inbox's own origin opens in place. Another port, another host or the web opens in a new tab.

So a hostile page can use a person's click to do what a link it drew could do, including moving the Inbox to another thread.

On the inline path the guard is placed without scanning the page, so no script of the page runs before it, whatever the page contains. On `bridgeScriptUrl` the asset runs the guard at the end of `<head>`, so a script the page puts earlier in `<head>` runs first there and can take the guard's place.

#### The bridge script as an asset (`bridgeScriptUrl`; 0.33.0)

By default `HtmlViewer` inlines its 185 KB in-page bridge script into every srcdoc document. A host that serves the package's generated `components/html-viewer/bridge-script.asset.js` as a static file can pass its URL instead:

```ts
import bridgeScriptUrl from "@plannotator/ui/components/html-viewer/bridge-script.asset.js?url";

<HtmlViewer rawHtml={html} bridgeScriptUrl={bridgeScriptUrl} … />
```

The srcdoc then carries one classic `<script src>` in the exact place the inline script sat (at the end of `<head>`, before the body), the browser caches the asset across documents, and the bridge's `ready` message carries `BRIDGE_PROTOCOL_VERSION`, which the viewer checks: a stale cached asset (no stamp, or another version) logs one console warning naming both versions and shows a dismissible error banner in the surface (`onBridgeUnavailable` fires too); no `ready` within `bridgeReadyTimeoutMs` (default 5000) shows a timeout banner. The package owns that banner by default (`bridgeErrorDisplay="banner"`); a host that renders its own notice from `onBridgeUnavailable` passes `bridgeErrorDisplay="none"` (0.34.0) and no strip is rendered, while the callback and the console warning are unchanged. The URL is resolved against your document's base (`document.baseURI`) before it is written into the srcdoc, never against the framed page, so a page's own `<base href>` cannot redirect it. Plannotator passes nothing and stays inline; none of this runs on the inline path. **CSP:** the package sets no CSP `<meta>` in the srcdoc document (except `connect-src 'none'` for a page that carries `<meta name="plannotator-network" content="none">`, which Plannotator's servers add to a document opened outside the session's roots; it names no `script-src`), and the frame is an opaque origin so the classic script needs no CORS (no `crossorigin` is set), but a CSP delivered as a header on your page is inherited by the frame: allow `script-src` for the asset's origin. Because the frame is an opaque origin, an asset served with `Cross-Origin-Resource-Policy: same-origin` (common alongside COEP) is blocked; serve it with a CORP that admits cross-origin loads, or without CORP. To also drop the inline literal from your viewer chunk, alias the package's relative `./bridge-script` import (match `/^\.\/bridge-script$/`, never a bare `/\/bridge-script$/`, which would also catch another package's `bridge-script` entry) to the generated `bridge-script.lite` module (see HANDOFF.md § "HTML viewer bridge as an asset").

#### Also blessed in 0.32.0: `shortcuts` and `utils/inputMethod`

- **`@plannotator/ui/shortcuts`**: the declarative keyboard-shortcut engine (`defineShortcutScope`, `useShortcutScope`) and the per-surface scopes, including `useHtmlAnnotateShortcuts` for the Mod+Shift+A Annotate/Interact chord on HTML surfaces. Pure React plus `utils/platform`; no backend.
- **`@plannotator/ui/utils/inputMethod`**: `getInputMethod(surface)` / `saveInputMethod(method, surface)` / `refreshInputMethodStamp(method)`, the per-surface pinpoint-or-drag preference with its TTL, persisted through the `storageBackend` seam.

#### Toolstrip host props (0.35.0)

`components/AnnotationToolstrip` is supported host surface: the annotation mode toolstrip with per-tool opt-outs, all defaulting to today's rendering.

- **`hideQuickLabel`** omits the Quick Label tool. `StickyHeaderLane` forwards it, so the pinned scroll header stays consistent. It hides the button only — it does not clamp the mode, so keep host mode state out of `'quickLabel'` (including preferences restored through `utils/editorMode`).
- **`showHelpLink={false}`** for hosts: the default help modal embeds Plannotator's own video walkthroughs.
- **`hideInputMethodSwitch`** omits the pinpoint/drag input-method switch.

#### Sticky header lane host props

`components/StickyHeaderLane` is the measured compact companion to `Viewer`'s
`[data-sticky-actions]` cluster. Its defaults preserve Plannotator's ghost-header
behavior: hidden and inert at rest, then visible with card chrome once stuck.

- **`visibility="always"`** keeps the existing measured left lane visible and
  interactive at rest as well as while stuck. Resting lanes have no background,
  border, backdrop, shadow, or new document padding; stuck lanes retain the
  incumbent chrome. The lane remains zero-height and absolutely positioned, so
  the host must reserve a clear header-height region; otherwise its visible
  controls can cover and intercept interaction with document content below.
- **`sticky={false}`** uses non-sticky positioning, creates no intersection
  observer, and scrolls away normally. Pass the same value to
  `Viewer.stickyActions` so the left lane and right action cluster follow one
  policy. By itself it leaves the default stuck-only lane permanently hidden;
  combine it with `visibility="always"` for a visible non-sticky header. The
  measured Viewer-actions width is still reserved because both clusters share
  the lane at rest before they scroll away together.
- Wide, tight icon-only, and narrow stacked layouts continue to derive from the
  wrapper width and the measured action-cluster width. `hideQuickLabel` is still
  forwarded to the compact toolstrip.

#### Viewer-owned document header

Use `Viewer.annotationHeader` when the compact annotation controls must be
visible at rest. Viewer then owns one in-flow header containing those controls
on the left and its existing Global comment / Copy actions on the right:

```tsx
<Viewer
  mode={mode}
  inputMethod={inputMethod}
  stickyActions={stickyActions}
  annotationHeader={{
    onInputMethodChange: setInputMethod,
    onModeChange: setMode,
    hideQuickLabel: true,
  }}
  // ...the existing Viewer props
/>
```

The trailing action cluster keeps full-width labels unless you also pass
`actionsLabelMode` (`'full' | 'short' | 'icon'`); the header measures the real
cluster either way, so omitting it costs earlier stacking on narrow columns,
never breakage.

The header reserves its real responsive height before document content. It
keeps active labels in the wide layout, switches the compact toolstrip to
icons in the tight layout, and stacks the two clusters when narrow or wrapped.
All Viewer badge context moves into the same measured header. With
`stickyActions={true}` the complete header pins and gains the existing stuck
chrome; with `false` it remains in flow and scrolls away. The complete header
has `data-print-hide`, so it contributes no print layout.

As with Viewer's legacy sticky actions and anchor navigation, hosts with a
custom scroll element must wrap Viewer in `ScrollViewportProvider` from
`@plannotator/ui/hooks/useScrollViewport` and pass that actual scroll element.
Without the provider, CSS page stickiness can still apply, but Viewer cannot
observe the host scroller to add stuck chrome or calculate anchor clearance.

The header reuses Viewer's `[data-sticky-actions]` cluster, so host CSS that
restyled that selector for the legacy floating bar (negative margins are the
common case) applies inside the header too and pulls the action cluster out of
its row. Scope such rules away from the header, e.g.
`[data-viewer-document-header] [data-sticky-actions] { margin-top: 0; margin-right: 0; }`.

With `stickyActions` on, the legacy bar's `[data-sticky-actions]` cluster is no
longer the sticky element or a float: it pins inside a zero-height
`[data-sticky-actions-lane]`, beside a static float that reserves the title's
wrap space. Both copy the cluster's measured size and margins, so margin
overrides on `[data-sticky-actions]` still apply. Do not give the cluster
`position: sticky` and a float together: Firefox narrows float-avoiding blocks
such as table and code wrappers around a sticky float's stuck position.

The config is intentionally typed rather than a React-node slot. Viewer reuses
its existing `mode`, `inputMethod`, and `taterMode`; the config supplies only
the state-change callbacks and optional `hideQuickLabel`. Compact toolstrips
never render the Plannotator help modal. Hiding Quick Label does not clamp the
mode, so hosts must still prevent stored `'quickLabel'` state from reaching
Viewer. Omit `annotationHeader` to preserve the legacy floating action bar
exactly. The standalone `StickyHeaderLane` remains supported for Plannotator's
hidden-at-rest ghost lane, but its always-visible mode is an overlay and is not
the in-flow host integration.

#### Content under the title (`Viewer.belowTitle`; ui 0.54.0)

`belowTitle?: ReactNode` draws a host's node right under the document's
title, e.g. a references block (pull requests, depends on, links, referenced
by). Use it instead of inserting into the Viewer's DOM.

- **Where.** When the body's first block is a level-1 heading, right after
  that heading (`data-placement="below-title"`). Otherwise (a body that opens
  with a paragraph, a `## heading`, or a `# title` further down) at the top of
  the body, before the first block and after the frontmatter card
  (`data-placement="top"`). The heading itself is unchanged.
- **Outside the document text.** The wrapper `[data-viewer-below-title]` is
  `annotation-exclude` (no comment starts in it, its text is never searched
  or quoted), `data-pinpoint-ignore` (pinpoint and Vim skip it),
  `data-print-hide`, and carries no `data-block-id`; heading slugs, the TOC,
  exports and share links come from `blocks` and never see it.
- **Comment positions ignore it.** web-highlighter's `startMeta`/`endMeta`
  count elements by tag across the whole article, so a `<p>` or `<a>` in the
  slot would renumber later comments. The highlighter stores and restores
  positions as if the slot were not there, so the same comment has the same
  metas with or without the slot, and with any slot contents. A selection
  from the title that ends in the slot is cut back to the end of the title.
  Only the wrapper the Viewer draws counts: its attribute carries a per-load
  value, so a `<div data-viewer-below-title>` an author writes as raw HTML is
  never taken for it. Match the wrapper by presence
  (`[data-viewer-below-title]`), not by value.
- **Absent is absent.** `undefined`, `null` and booleans draw no wrapper; the
  DOM is exactly the one without the prop.

See HANDOFF.md § "Viewer `belowTitle` (published in ui 0.54.0)".

### Diagram engine (`components/diagram`; 0.41.0)

One renderer slot and one canvas render every Mermaid and Graphviz diagram — the fences in `Viewer` (`MermaidBlock`, `GraphvizBlock`), their popout, and whatever a host renders itself. `DiagramViewer` from `@plannotator/ui/components/diagram` takes `kind`, `source`, `theme` (`{ colorTheme, mode, shadowAmount? }`), `comments: DiagramComment[]` and `onCreateComment(anchor, text, additionalTargets)`; pass `onSave(source) => Promise<{ status: 'ok' } | { status: 'stale', currentSource }>` to get the Source pane (left of the canvas on desktop, under it on the phone; `readOnlySource` shows it without Save), and `sourceOpen` to toggle it. Zoom, pan and fit are the canvas's (wheel, drag, `+` `-` `0`, arrow keys); a click opens the composer at the part beneath while a drag pans (4 px threshold, 10 px for a finger), nothing highlights on a plain mouse-over (the ring under the pointer needs the platform modifier held), every edge carries an invisible 14 px hit path in one top layer and a click is resolved by priority over everything under the pointer (node, then edge, then cluster; an edge label is its edge), a click on no part comments on the whole diagram (kind `diagram`), sequence diagrams are addressable (actors, messages, notes, frames), a saved comment paints a ring and a numbered badge from the array order, and every comment re-resolves against each render through the engine's finder (id, then label, then unanchored — reported through `onUnanchoredChange`). The anchor is `DiagramAnchor` from `@plannotator/core/diagram-anchor` (`{ v: 1, family, kind, id | from + to, label, sourceLine }`, document lines), and Plannotator stores it as `Annotation.diagramAnchor`. Runtime slots: `utils/mermaid` (as before) and `utils/graphviz` (new, same shape, `@viz-js/viz` pinned `3.31.0`), each lazy on first use or filled by the host. `DiagramPopout` is the full-size viewer in the `PopoutDialog` chrome. See HANDOFF.md § "Diagram engine (0.41.0)" for every export, the adapter, the sanitizer and the migration notes.

### Pele engine (on, where it can)

`pele` 1.13.0 is a dependency and the engine switch (`DIAGRAM_ENGINE_MODE` in `utils/diagram-engine.ts`) is `'pele-where-safe'`: `utils/diagram-render` draws every Mermaid fence it can with Pele, loaded lazily through `pele/lazy`, and a fence Pele cannot parse or does not know falls back to Mermaid, whose runtime is loaded only then. A host gets this with nothing to do; a host that fills the Mermaid slot still has it used for the fences that fall back. Under `'mermaid'` no build carries any of Pele (its one import is behind `PELE_IN_BUILD` in `utils/pele.ts`, a constant the bundler folds). See [PELE.md](PELE.md) for the switch, what Pele costs, the capability map and the theme adapter.

### Host toolbar seams (0.43.0)

Two opt-in props for hosts that want their own commands and their own people
inside the annotation UI. Both default to today's behavior — pass neither and
the toolbar and the comment composer render byte-for-byte what they rendered
in 0.42.0 (proven by diffing the mounted `outerHTML` against the base commit).

- **`AnnotationToolbar` `selectionActions`** (forwarded by `Viewer` to both its
  toolbars, and by `HtmlViewer` to the HTML selection toolbar): an array of
  `{ id, label, detail?, icon?, onSelect(ctx) }`. They render as ONE wand
  button (`data-selection-actions`) in the slot the quick-labels Zap occupied,
  opening the package's dropdown below it (arrows + Enter + Escape, nothing
  preselected until the first arrow). `onSelect` receives
  `{ text, blockId, startOffset, endOffset, element }` — the same coordinates
  an annotation created from that selection would carry (`blockId: ''` and
  `startOffset: 0` on a surface with no blocks, such as raw HTML) — and the
  toolbar closes. **The package creates no annotation:** what an action does is yours.
  An empty array renders no button.
- **`AnnotationToolbar` `selectionActionsIcon`** (forwarded by `Viewer` and
  `HtmlViewer`): the glyph on the `selectionActions` button, so a host can match
  the wand it draws elsewhere. Absent means the pa

<!-- 内容过长，已在此处截断；完整内容见原仓库 -->
