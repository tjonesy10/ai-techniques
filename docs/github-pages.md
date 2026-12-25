# Lab site and GitHub Pages

The static lab site is generated from the ledgers:

```sh
python3 tools/build_site.py
python3 tools/build_site.py --check
```

Output is written to `site/`. CI rebuilds the site and fails if the committed files are stale.

## Turning Pages on

Publishing is the owner's decision. This repository only ships the workflow.

1. Open the GitHub repository **Settings → Pages**.
2. Set **Source** to **GitHub Actions**.
3. Optionally set the repository variable `GITHUB_PAGES_ENABLED` to `true` if you want the deploy job to run on `main`. Until that variable is set, the workflow still builds the site artifact and skips deploy, so CI stays green.

The workflow file is [`.github/workflows/pages.yml`](../.github/workflows/pages.yml).
