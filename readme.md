# NAFU Architecture Docs

Rendered with [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/). Pushing to `main` deploys to GitHub Pages via `.github/workflows/ci.yml`.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
mkdocs serve          # http://127.0.0.1:8000
mkdocs build --strict # what CI effectively checks
```

Content lives in `docs/`; `docs/index.md` is the home page.
