# MkDocs Material Guide for Architecture Docs

Working notes (2026-12-18), modelled on <https://squidfunk.github.io/mkdocs-material/getting-started/>.
The rules were proven on a sample architecture-docs site ("the reference site"); paths like `docs/guidelines/` are examples from it.
Reference for the `mkdocs-material-docs` skill. Look up the section for the feature you need.

Every section has the same shape:

- **What**: the UI pattern the reader sees.
- **Config**: what goes in `mkdocs.yml`.
- **Syntax**: what the author writes in Markdown.
- **Our rule**: the recommended default for an architecture-docs site.
- **Status**: what the reference site had enabled. It is *not* the state of the repo you are in: read that repo's `mkdocs.yml`.

Versions proven: `mkdocs-material==9.8.2`, `pymdown-extensions==13.1.2`. Check the target repo's `requirements.txt` for its own.
Hard rules: no new pip dependency without a reason, and `mkdocs build --strict` must pass.

> Heads-up: the build prints "Material for MkDocs reaches end of life on May 5, 2027". Its successor is
> Zensical (same team, reads the existing `mkdocs.yml`). Everything below stays valid until then. Plan a migration spike in 2027.

---

## Part A: Getting started

### A1. Installation

- **What**: a local preview identical to the published site.
- **How**: `python -m venv venv && source venv/bin/activate && pip install -r requirements.txt`.
- **Preview**: `mkdocs serve` serves <http://127.0.0.1:8000/architecture/>. The path comes from `site_url`.
- **Build**: `mkdocs build --strict` turns every warning (broken link, missing nav file) into a failure.
- **Publish**: CI (`.github/workflows/ci.yml`) runs `mkdocs gh-deploy --force` on push to `main`.
- **Our rule**: always run the strict build before committing docs.

### A2. Creating your site

- `mkdocs.yml` holds `site_name`, `site_url`, `repo_url`, `theme`, `plugins`, `markdown_extensions`, `extra` and `nav`.
- `docs/` holds the Markdown. Folder = section, `readme.md` = section landing page.
- **Gotcha**: MkDocs only promotes `index.md` / `README.md` to a section's index URL. Lowercase `readme.md` builds to
  `<section>/readme/`, so it shows as an ordinary first page in the section, not as the clickable section title.
  Renaming to `README.md` would make `navigation.indexes` work. Not done yet (it touches every link and is a separate change).

---

## Part B: Setup (site chrome, all in `mkdocs.yml`)

### B1. Changing the colors

- **What**: the header/link colour, plus the light/dark toggle in the header.
- **Config**: `theme.palette` is a list of schemes, each with `media`, `scheme` (`default` | `slate`), `primary`, `accent` and a `toggle {icon, name}`.
- **Our rule**: same as the Material site. Three toggles: system (`material/link`) → light (`indigo`/`indigo`) → dark (`slate`, `black`/`indigo`).
- **Status**: done.

### B2. Changing the fonts

- **What**: body and code typefaces, loaded from Google Fonts.
- **Config**: `theme.font.text`, `theme.font.code`. `font: false` stops loading from Google (see B5).
- **Status**: `Roboto` / `Roboto Mono` (same as the Material site).

### B3. Changing the language

- **Config**: `theme.language: en` (the default). It sets UI strings such as "Search" and "Table of contents", plus the search stemmer.
- **Status**: default. Nothing to do.

### B4. Changing the logo and icons

- **What**: the logo top-left, the favicon, and icons used by the theme (repo, edit, admonitions).
- **Config**:
  - `theme.icon.logo: material/robot-outline` uses a bundled icon, so no asset is needed.
  - `theme.logo: assets/logo.png` uses an image instead.
  - `theme.favicon: assets/favicon.ico`.
  - `theme.icon.repo`, `theme.icon.edit`, `theme.icon.admonition.<type>` override individual icons.
- **Icon sets**: `material/…`, `fontawesome/{brands,solid,regular}/…`, `octicons/…`, `simple/…`.
  Search them at <https://squidfunk.github.io/mkdocs-material/reference/icons-emojis/#search>.
- **Status**: icon logo set. Favicon is still the default (add `docs/assets/favicon.ico` when branding exists).

### B5. Ensuring data privacy

- **What**: no third-party requests (Google Fonts, external images) from readers' browsers.
- **Config**: `plugins: [privacy]` downloads external assets at build time and self-hosts them.
- **Our rule**: not needed for an internal architecture site. Enable it if the site ever goes public with analytics or cookie concerns.
- **Status**: off.

### B6. Setting up navigation

- **What**: top tabs, sidebar sections, breadcrumbs, back-to-top, prev/next footer, right-hand TOC.
- **Config**: `theme.features`:

| Feature                       | Effect                                                    | Here |
|-------------------------------|-----------------------------------------------------------|------|
| `navigation.instant`          | SPA-style page loads (no full reload)                     | off† |
| `navigation.instant.progress` | progress bar on slow loads                                | off  |
| `navigation.tracking`         | URL hash follows the active heading                       | off  |
| `navigation.tabs`             | top-level `nav` entries become tabs under the header      | on   |
| `navigation.tabs.sticky`      | tabs stay visible while scrolling                         | off  |
| `navigation.sections`         | 2nd-level entries render as bold groups in the sidebar    | on   |
| `navigation.expand`           | all sidebar groups open by default                        | off  |
| `navigation.path`             | breadcrumbs above the page title                          | off  |
| `navigation.indexes`          | `index.md`/`README.md` becomes the section's page         | on*  |
| `navigation.top`              | "Back to top" button                                      | on   |
| `navigation.footer`           | previous/next links in the footer                         | on   |
| `toc.follow`                  | right-hand TOC scrolls to the active heading              | on   |
| `toc.integrate`               | TOC moves into the left sidebar                           | off  |

  \* Only works for `index.md`/`README.md`. See A2.
  † Off, as on the Material site. Instant loading fetches pages with XHR and can break links when the site is served
  anywhere other than `site_url` (IDE preview, `file://`, a different port). The feature set mirrors the Material site's own `mkdocs.yml`.
- **Explicit `nav:`**: without it, MkDocs sorts pages alphabetically. Tabs here: Home → Requirements → Architecture → Decision Records → Guidelines.
  The Architecture tab holds **High Level Design** (a single page) and **Component Level Design** (a sidebar group via
  `navigation.sections`: Common Standards, then one entry per component, named without a suffix).
- **Naming for readers**: pages say *component* for what we build (`# Identity Component`) and *provider* for external or
  infrastructure dependencies (IAM Provider, Email Provider). Machine names (folders, URLs, JSON) keep `-service`,
  and so do diagrams (Mermaid blocks, `.mmd` files): participants stay `Identity Service`, `IAM Service`.
  Section index pages (`readme.md` link lists) are kept out of `nav:` because the sidebar already lists the children.
  A new page must be added to `nav:`.
- **Note**: tabs only appear at widths of 1220px and above. Narrower screens get the hamburger drawer.
- **Our rule**: never write a manual "Table of Contents" in a page. The right-hand TOC is generated from headings (`toc` extension, `permalink: true` adds the ¶ anchors).

### B7. Setting up site search

- **Config**: `plugins: [search]`, plus features `search.suggest` (autocomplete), `search.highlight` (highlights hits on the target page) and `search.share` (copy a link to the search).
- **Status**: search, suggest and highlight are on.

### B8. Setting up site analytics

- **Config**: `extra.analytics: {provider: google, property: G-XXXX}`. Optional `extra.analytics.feedback` adds the "Was this page helpful?" widget.
- **Status**: off. Not wanted for internal docs.

### B9. Setting up social cards

- **What**: auto-generated preview images when a page link is shared.
- **Config**: `plugins: [social]`. Needs `pillow` + `cairosvg` (new dependencies, plus Cairo system libraries in CI).
- **Status**: skipped (new dependencies).

### B10. Setting up a blog

- **Config**: `plugins: [blog]`. Posts go in `docs/blog/posts/YYYY-MM-DD-*.md` with `date:` front matter.
- **Our rule**: candidate home for dated design notes or change logs. Not needed yet.

### B11. Setting up tags

- **Config**: `plugins: [tags]`, then `tags: [identity, kafka]` in page front matter. An optional tags index page lists them.
- **Our rule**: useful once there are more than about 10 factsheets (tag by domain, by store, by "uses Kafka"). Not yet.

### B12. Setting up versioning

- **Config**: `mike` (a new dependency) + `extra.version.provider: mike`. Adds a version selector to the header.
- **Status**: no. The architecture docs track `main` only.

### B13. Setting up the header

- **Features**: `header.autohide` (header hides on scroll) and `announce.dismiss` (a dismissible announcement bar).
- **Announcement bar**: needs `theme.custom_dir: overrides` and `overrides/main.html`:

  ```html
  {% extends "base.html" %}
  {% block announce %}MVP design freeze: 2027-01-15. <a href="...">Details</a>{% endblock %}
  ```

- **Status**: not set up. There is nothing to announce yet. Add both pieces when there is a real message.

### B14. Setting up the footer

- **Config**:
  - `navigation.footer` adds prev/next links.
  - `copyright:` sets the copyright line.
  - `extra.social` (list of `{icon, link}`) adds icons on the right.
  - `extra.generator: false` hides "Made with Material".
- **Status**: copyright and a LinkedIn icon are set.

### B15. Adding a git repository

- **Config**:
  - `repo_url` + `repo_name` add the repo badge (stars/forks) in the header. `theme.icon.repo` sets its icon.
  - `edit_uri: edit/main/docs/` + feature `content.action.edit` add the pencil icon (edit on GitHub). `content.action.view` adds a "view source" icon.
  - "Last updated" dates need the `git-revision-date-localized` plugin. Contributor avatars need `git-committers`. Both are new dependencies.
- **Status**: badge and edit icon are on. Dates and contributors are skipped.
- **Known noise**: the browser console shows a 404 for `api.github.com/…/releases/latest`. The repo has no releases. It is harmless.

### B16. Adding a comment system

- Giscus via `overrides/partials/comments.html` + `comments: true` in front matter.
- **Our rule**: no. Use PR review for doc discussion.

### B17. Building an optimized site / for offline usage

- `plugins: [optimize]` compresses images (needs image libraries).
- `plugins: [offline]` + `use_directory_urls: false` produce a zip-able site that opens from the file system.
- **Our rule**: not needed. The site is small and served from GitHub Pages.

### B18. Extensions (the Markdown features Part C relies on)

Enabled in `markdown_extensions`:

- **Python Markdown**: `abbr`, `admonition`, `attr_list`, `def_list`, `footnotes`, `md_in_html`, `tables`, `toc` (`permalink`, GitHub-style `slugify`).
- **PyMdown**: `details`, `emoji` (twemoji + Material icons), `highlight`, `inlinehilite`, `snippets`, `superfences` (+ `mermaid` fence), `tabbed` (`alternate_style: true`), `tasklist`, `mark`, `keys`.
- Not enabled: `caret`, `tilde`, `critic`, `arithmatex`, `smartsymbols`, `betterem`. Add one only when a page needs it.

---

## Part C: Reference (what authors write in pages)

### C1. Admonitions (callouts)

- **What**: coloured boxes with an icon and title.
- **Syntax**: the body is indented 4 spaces:

  ```markdown
  !!! note
      Payment status is updated only from the verified webhook.

  !!! warning "Not idempotent"
      Retrying this call sends a second email.

  ??? info "Collapsed by default"
      Long detail here.

  ???+ example "Expanded but collapsible"
      ...
  ```

- **Types**: `note`, `abstract`, `info`, `tip`, `success`, `question`, `warning`, `failure`, `danger`, `bug`, `example`, `quote`.
- **Inline side boxes**: `!!! info inline end` floats the box to the right.
- **Our rule**:
  - `!!! note`: clarifications (the old `**Note**:` lines; 17 were converted).
  - `!!! warning`: something that breaks correctness or security if ignored.
  - `??? info`: long optional detail.
  - Keep `## Important Considerations` as headings, so they stay in the TOC.

### C2. Annotations

- **What**: numbered (+) markers that open a tooltip.
- **In code**: feature `content.code.annotate`, then a comment `# (1)!` inside the code block plus a numbered list after the block:

  ````markdown
  ```yaml
  retries: 3 # (1)!
  ```

  1. Then the message goes to the DLQ.
  ````

- **In prose**: add `{ .annotate }` after a paragraph containing `(1)`.
- **Our rule**: use for explaining individual JSON or YAML fields in payload examples, instead of a long table. Not used yet.

### C3. Buttons

- **Syntax**: `[Open the API guidelines](guidelines/api-guidelines.md){ .md-button }`. Use `{ .md-button .md-button--primary }` for a filled button.
- **Our rule**: rarely. Prefer cards (C10) on landing pages.

### C4. Code blocks

- **Syntax**: ```` ```json title="Request" linenums="1" hl_lines="2 3" ````. Inline highlighting: `` `#!python range()` ``.
- **Features**: `content.code.copy` (copy button, on) and `content.code.annotate` (on).
- **Our rule**: payloads are always `json`. Placeholders are `<angle-brackets>`.

### C5. Content tabs

- **What**: one box with switchable tabs.
- **Syntax**: the label is in quotes and the body is indented 4 spaces, including fenced code:

  ````markdown
  === "Request"

      ```json
      { "email": "user@example.com" }
      ```

  === "Response"

      ```json
      { "status": "PENDING_VERIFICATION" }
      ```
  ````

- **Feature**: `content.tabs.link` makes all tabs with the same label switch together across the page. **Off here**: with 15+ Request/Response sets per page, one click flipped every set and jumped the scroll.
- **Our rule**:
  - API payloads use `=== "Request"` / `=== "Response"`. Topic payloads use `=== "Kafka Success"` / `=== "Kafka Failure"`. Text-only bodies stay as text (`None`).
  - This replaced the old `**Request Payload**:` labels: 84 tabs across the factsheets and template.
  - Multi-outcome responses (OTP vs session, for example) can become extra tabs: `=== "Response (OTP challenge)"`.

### C6. Data tables

- Standard pipe tables (the `tables` extension). Sortable columns need `tablesort` JS via `extra_javascript`.
- **Styling**: `docs/stylesheets/extra.css` (via `extra_css`) makes tables full width (`.md-typeset__table {min-width:100%}` +
  `table:not([class]) {display:table}`, the recipe from the Material docs), compact, zebra-striped, with a primary-colour header
  and an accent hover. It uses theme variables, so it follows light/dark automatically.
- **Our rule**: tables are the main format here. Key/value tables use a bold attribute column. Keep them column-aligned with
  `scripts/format_md_tables.py` (bundled with this skill).

### C7. Diagrams

- **Syntax**: a ```` ```mermaid ```` fence (the `superfences` custom fence is configured). Supports sequence, flowchart, class, state, ER, gantt and pie.
  The diagram is themed automatically for light/dark mode.
- **Our rule**:
  - Sequence diagrams are inline Mermaid; GitHub renders the same fence.
  - ER diagrams stay dbdiagram.io SVG exports (`docs/er-diagram.svg`), because DBML has no on-page renderer.
  - New factsheets should use Mermaid `erDiagram` instead.
- **Single-source option** (not used): inside a mermaid fence, `--8<-- "docs/.../flow.mmd"` pulls in a `.mmd` file via `snippets`. The diagram then won't render on GitHub.

### C8. Footnotes

- **Syntax**: `Text[^1]` … `[^1]: The footnote.` Feature `content.footnote.tooltips` shows them on hover.
- **Our rule**: use for sources and PRD references in requirements.

### C9. Formatting

- On here: `==highlight==` (`mark`), `++ctrl+c++` (`keys`), `- [x] task` (`tasklist`).
- Would need `caret` / `tilde`: `^^insert^^`, `~~delete~~`, `H~2~O`.
- **Our rule**: `==…==` sparingly, for "decision pending" text in requirements.

### C10. Grids

- **Card grid** (needs `attr_list` + `md_in_html`):

  ```markdown
  <div class="grid cards" markdown>

  -   :material-server-network:{ .lg .middle } **Services**

      ---

      One line describing the section.

      [:octicons-arrow-right-24: Service factsheets](component-level-design/readme.md)

  </div>
  ```

- Use a generic `<div class="grid" markdown>` to place any blocks side by side.
- **Our rule**: landing pages (`docs/index.md`, and section `readme.md` files when they grow) use card grids.

### C11. Icons and emojis

- **Syntax**: `:material-robot-outline:`, `:fontawesome-brands-github:`, `:octicons-arrow-right-24:`, `:smile:`.
  Size or align with `{ .lg .middle }`. Colour with a custom CSS class.
- **Our rule**: icons only on landing cards and status markers. Don't decorate headings.

### C12. Images

- **Syntax**: `![Alt](docs/x.svg){ width="600" loading=lazy }`. Alignment: `{ align=left }`.
- **Caption**: `<figure markdown>…<figcaption>…</figcaption></figure>`.
- **Light/dark variants**: `![x](a.png#only-light)` + `![x](b.png#only-dark)`.
- **Zoom**: the `glightbox` plugin (a new dependency).
- **Our rule**: always give alt text. The HLA PNGs are wide, so consider `{ loading=lazy }` and a caption.

### C13. Lists

- Bullet, numbered, definition lists (`def_list`: `Term` + `:   Definition`) and task lists.
- **Our rule**: use definition lists for glossaries.

### C14. Math

- Needs `pymdownx.arithmatex` + MathJax/KaTeX JS. Not needed here.

### C15. Tooltips

- **Link title**: `[text](url "Tooltip")`.
- **Abbreviation**: `*[RPS]: Requests per second` anywhere in the page underlines every "RPS".
- **Glossary**: a shared glossary file can be auto-appended via `snippets.auto_append`.
- **Feature**: `content.tooltips` (on) gives them Material styling.
- **Our rule**: a shared `docs/includes/abbreviations.md` (RPS, NFR, ADR, DLQ, OTP, IAM…) via `auto_append` is the next easy win.
  Not done yet, to keep this change content-neutral.

---

## Part D: Example information architecture (reference site, 2026-12-19)

A layout that worked well for architecture docs. Use it as a starting proposal, not as the current state of your repo.

```
Home                         docs/index.md (6 cards)
Requirements                 docs/requirement/2026/mvp/  (overview, functional/ x6 groups, NFR, security, scope, decisions, principles, traceability)
Architecture
├── High Level Design        docs/high-level-design/readme.md
└── Component Level Design   docs/component-level-design/  (Common Standards + one page per component)
Decision Records             docs/adr/2026/*.md
Guidelines                   docs/guidelines/  (API, Event, Database, Scheduled Background Job, Coding)
Tools                        docs/tools/  (Mermaid, dbdiagram.io; live samples via snippets)
```

Optional companion skills, if installed: `service-factsheet` (component pages), `mermaid-sequence-diagram` (flows), `database-er-diagram` (data models). This skill doesn't need them.
