---
name: mkdocs-material-docs
description: Create and update a Material for MkDocs documentation site (built for architecture docs, works for any MkDocs repo). Covers mkdocs.yml theme, palette, fonts, features and extensions; navigation tabs, sidebar groups and naming; landing-page card grids; converting pages to admonitions, content tabs and live snippets; table styling via extra.css; splitting large pages or regrouping folders without losing content; and verifying with a strict build and a browser check. It analyzes the current site first and asks before changing structure, URLs or naming. Use this whenever the user mentions the docs site, mkdocs, Material theme, navigation, tabs, sidebar, menu, homepage, "make the docs look like X", restructuring or splitting documentation, renaming sections or folders, or anything about how the documentation is presented, even if they never say "MkDocs".
---

# MkDocs Material Docs

`<skill-dir>` means the directory this SKILL.md lives in.

The target repo publishes its docs with Material for MkDocs: find `mkdocs.yml`, its `docs_dir` (default `docs/`), and how it is deployed (e.g. a workflow under `.github/workflows/`). Changes to the site are cheap to make but expensive to get wrong. A renamed folder breaks published URLs, a mis-indented tab silently swallows content, and a config feature can break every tab link. So understand the current site, agree on the change, and then verify it the way a reader would see it.

## Sources of truth (read first)

| File | Why |
|---|---|
| `mkdocs.yml` | Theme, features, extensions, `extra_css`, and the explicit `nav:` |
| `references/material-guide.md` (this skill) | Every Material feature: what it does, the config, the syntax, the recommended rule, and its status on the reference site. Look up the section you need instead of guessing syntax |
| `<docs>/index.md` | The landing page (a card grid, if it follows the house style) |
| Files listed under `extra_css` | Custom styling, e.g. tables |
| `requirements.txt` | Pinned MkDocs / Material versions, and how to build (`mkdocs`, `venv/bin/mkdocs`, `python -m mkdocs`) |

## Phase 1: Analyze

1. Classify the request. It usually falls under one or more of these:
   - **Site chrome:** theme, palette, fonts, logo, features, header, footer.
   - **Information architecture:** tabs, sidebar groups, names, page order, folder layout.
   - **Page presentation:** admonitions, tabs, cards, tables, snippets, diagrams.
   - **Content restructuring:** splitting a big page, merging pages, regrouping.
2. Read the current state: `mkdocs.yml` (features and the full `nav:`), the docs tree (`find <docs> -name '*.md'`), and the pages involved. The guide's "Status" lines describe a reference site, not the repo in front of you.
3. If the user points at a reference site, fetch it and note the concrete patterns: which tabs, how the sidebar is grouped, which components appear. For the Material site's own config, read the raw `mkdocs.yml` from github.com/squidfunk/mkdocs-material.
4. Find the blast radius. List everything that links to what you'll move or rename:
   ```bash
   grep -rn '<old-path-or-name>' <docs> mkdocs.yml .claude 2>/dev/null
   ```

## Phase 2: Ask (one batch, then wait)

Show the user:

1. **Current → proposed** as a text tree of the nav, when structure changes. A tree is much easier to judge than a description.
   ```
   Requirements
   ├── Product Overview
   ├── Functional Requirements
   │   ├── Accounts and Access        FR-01, FR-09, FR-10
   │   └── ...
   ```
2. **Questions that change the outcome**, each with a recommended default:
   - Naming: "'Building Blocks' or 'Component Level Design'?" Reader-facing names are the user's call. Offer two or three options with your pick.
   - Scope: "Menu labels only, page titles too, or body text everywhere?"
   - URLs: "Renaming `factsheets/` changes published URLs. Rename the folder, or only the menu label?" Never rename folders without a yes.
   - Grouping: "Is FR-14 Notifications grouped with Usage and Audit, or with Accounts?"
   - Trade-offs worth flagging: for example, features that the Material site itself leaves off.
3. **Things you found:** pre-existing broken links, empty pages, pages missing from `nav:`.

Then **stop and wait.** Small, unambiguous requests ("rename the tab to Decision Records") don't need a question round. Do them and say what you did.

## Phase 3: Change

### House rules (with the reasons)

These are defaults. Where the repo already does something consistently differently (palette, naming, nav style), keep the repo's choice and mention the difference instead of "fixing" it.

- **Explicit `nav:`.** Without it, MkDocs sorts pages alphabetically, so every new page must be added. Section index pages (link-list `readme.md` files) are kept out of `nav:` because the sidebar already lists the children.
- **Lowercase `readme.md` is not a section index.** MkDocs only promotes `index.md` / `README.md`. A lowercase `readme.md` builds to `<dir>/readme/`, so link to it by its full path.
- **Features mirror the Material site's own `mkdocs.yml`.** Two features stay **off** on purpose:
  - `navigation.instant`: it loads pages over XHR and breaks links when the site is served from anywhere other than `site_url`.
  - `content.tabs.link`: with many Request/Response tab sets on a page, one click switched them all and made the page jump.
- **Palette and fonts:** indigo, a black header in dark mode, a three-way light/dark/system toggle, Roboto and Roboto Mono.
- **Naming for readers** (architecture docs):
  - Pages say *component* for what the team builds and *provider* for external or infrastructure dependencies.
  - Machine names keep `-service`: folders, URLs and JSON values.
  - Diagrams keep "Service" in Mermaid participants and `.mmd` files.
- **No hand-written Table of Contents.** Material renders it on the right from the headings. To make something navigable, make it a heading.
- **Tabs and admonitions:** the body is indented 4 spaces, *including* fenced code and tables inside it. A table that loses its indent drops out of the tab with no warning. `format_md_tables.py` keeps indents.
- **Nested fences:** the outer fence needs more backticks than the inner one (` ```` ` around ` ``` `).
- **Live samples:** `--8<-- "docs/…/file.mmd"` inside a fence embeds a real repo file. Configure `pymdownx.snippets` with `base_path: [.]` and `check_paths: true` so a missing file fails the build.
- **Landing pages** use `<div class="grid cards" markdown>` cards. Keep an even number of cards so the 2-column grid has no gap.
- **Anchors on bold labels:** a paragraph like `**Views**` gets no anchor. Add `{ #views }` on the next line so other pages can link to it.

### Recipes

- **Convert plain pages** (manual TOC → removed, `**Note**:` → `!!! note`, `**Request Payload**:` → tabs):
  `python3 <skill-dir>/scripts/convert_to_material.py <files>`, then review the diff.
- **Split or regroup a large page.** Cut at headings with a small script. Never retype content. Give each page its original section title, minus the old number. Then prove nothing was lost:
  ```bash
  python3 <skill-dir>/scripts/check_split_coverage.py <original or REV:path> <new files…>
  ```
  The result must show `0 missing`, apart from the titles you deliberately moved into nav labels. If something is missing, find out why before going on. It may have been removed upstream, which is the user's call, not yours.
- **Rename a folder:** `mv`, then update every path from the Phase 1 grep (`mkdocs.yml`, cross-page links, and any local skills or scripts that mention it). Links between pages at the same depth don't change.
- **Restyle tables:** use a stylesheet listed in `extra_css` (create `<docs>/stylesheets/extra.css` if there is none) with theme variables (`var(--md-primary-fg-color)` and so on), so light and dark mode both work.

## Phase 4: Verify, then report

```bash
python3 <skill-dir>/scripts/format_md_tables.py <changed .md files>
mkdocs build --strict -d /tmp/site-check     # (or the repo venv binary) zero WARNINGs; INFO "not in nav" only for intentional pages
```

Strict build doesn't catch everything. Anchor problems are only `INFO`, and content that rendered as raw text passes too. Also check:

- Grep the build output for `anchor` to catch broken links you added.
- The built HTML counts: `grep -o 'class="tabbed-set' | wc -l` matches the number of tab groups you wrote, and no raw `=== "` or `!!! ` text appears in the HTML.
- In the browser, if one is available (`mkdocs serve`, or a server the user already has running), at a width of at least 1220px (narrower windows hide the tabs):
  - click every top tab
  - open one changed page
  - switch one tab set
  - check that diagrams render, not "Syntax error"

Report briefly:

- what changed (show the nav tree if it changed)
- what you verified, and how
- anything you deliberately left alone, such as URL changes, pre-existing broken links and suspected upstream deletions
