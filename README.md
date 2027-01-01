# Crawl Test Site

A website that changes on its own, used to test a crawling service from end to end. The content is random and isn't meant to make sense.

<https://ethanpaneraa.github.io/crawlable-website/>

## What it does

About every 45 minutes, a GitHub Actions workflow changes the site and deploys it. Each run:

- creates 1–2 pages (more if needed to keep at least 6 live)
- rewrites 1–3 existing pages at the same address
- deletes 1–2 pages
- updates the home page and the list of all pages

Each generated page has at least 5,000 words. Each run starts the next one after a 45-minute wait, so a run normally shows as "Waiting" in the Actions tab. GitHub's own schedule is unreliable and is only a backup that restarts the cycle if it stops.

## Checking a crawl

Every generated page has a unique token (`tok-...`) that is replaced whenever the page is updated.

- **New token found:** the crawler picked up the change.
- **Old token still found:** its copy is out of date, or it missed a delete.

`generated/manifest.json` lists the live pages and what changed in the last 100 runs. GitHub Pages caches files for 10 minutes, so a crawler may briefly see the previous version.

## Files

| Path | Purpose |
|---|---|
| `scripts/mutate_site.py` | Makes the random changes. Page counts and word counts are set at the top. |
| `.github/workflows/update-site.yml` | Runs the script on a schedule and deploys the site |
| `generated/` | Generated pages and the manifest. Don't edit by hand. |
| `index.html` | Home page. The part between `AUTO:START` and `AUTO:END` is replaced on every run. |
| `about.html`, `site.css` | "How it works" page and the site's styles |

## Running it

- **Change the content locally:** `python3 scripts/mutate_site.py`, then open `index.html`. This edits the files in place but doesn't commit them.
- **Update now, or restart the cycle:** Actions → Update and deploy site → Run workflow. Leave the "auto" box unticked.
- **Stop the cycle:** disable the workflow from the "..." menu on the same page.
- **Before editing:** run `git pull`, because the workflow commits to `main`.

Under Settings → Pages, Source must be set to **GitHub Actions**. Under Settings → Environments, `wait-45-minutes` must have a 45-minute wait timer.
