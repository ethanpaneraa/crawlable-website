#!/usr/bin/env python3
"""Randomly create, update and delete generated pages so a crawler has changes to detect.

Every run creates, updates and deletes at least one page (the first run only creates).
Only generated/ and the marked block in index.html are touched; hand-written pages are safe.

generated/manifest.json lists the live pages and the recent changes, so a test can compare
what the crawler saw with what actually happened.
"""
import html
import json
import random
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "generated"
MANIFEST = OUT / "manifest.json"
INDEX = ROOT / "index.html"

MIN_PAGES = 6
MAX_PAGES = 14
HISTORY_RUNS = 100
MIN_WORDS = 5000  # per page; each page gets between MIN_WORDS and roughly MAX_WORDS
MAX_WORDS = 6000

SUBJECTS = ["The harbor office", "A retired surveyor", "The night bus", "The town library",
            "A stray penguin", "The weather station", "The night shift", "The repair crew",
            "The corner bakery", "The museum archive"]
VERBS = ["recalibrated", "misplaced", "audited", "observed", "restarted", "catalogued",
         "contradicted", "repainted", "relocated", "approved"]
OBJECTS = ["the backup generators", "three crates of oranges", "the quarterly report",
           "a cello recital", "the spare cables", "the bus timetable",
           "an unsigned memo", "the rain gauges", "last week's lunch menu"]
ENDINGS = ["without explanation", "before sunrise", "for the second time today",
           "under protest", "during a drill", "to nobody's surprise", "at minimum volume"]


def new_token():
    return "tok-" + uuid.uuid4().hex[:12]


def sentence():
    return "{} {} {} {}.".format(*(random.choice(w) for w in (SUBJECTS, VERBS, OBJECTS, ENDINGS)))


def article():
    """Return HTML sections whose paragraphs total at least MIN_WORDS words."""
    target = random.randint(MIN_WORDS, MAX_WORDS)
    words = 0
    parts = []
    while words < target:
        heading = "{} and {}".format(random.choice(SUBJECTS), random.choice(OBJECTS))
        parts.append("      <h2>{}</h2>".format(html.escape(heading)))
        for _ in range(random.randint(3, 6)):
            text = " ".join(sentence() for _ in range(random.randint(4, 8)))
            words += len(text.split())
            parts.append("      <p>{}</p>".format(html.escape(text)))
    return "\n".join(parts)


def layout(title, body, current=""):
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — Crawl Test Site</title>
  <link rel="stylesheet" href="../site.css" />
</head>
<body>
  <header>
    <nav class="bar">
      <a class="name" href="../index.html">Crawl Test Site</a>
      <a href="../index.html">Home</a>
      <a href="index.html"{current}>All pages</a>
      <a href="../about.html">How it works</a>
    </nav>
  </header>
  <main>
    <h1>{title}</h1>
{body}
  </main>
  <footer>All content on this site is random text made for testing.</footer>
</body>
</html>
""".format(title=html.escape(title), body=body, current=current)


def readable(timestamp):
    return timestamp.replace("T", " ").replace("Z", " UTC")


def write_page(page):
    body = """    <p class="meta">Revision {revision}. Created {created}, updated {updated}.<br />Token: <code>{token}</code></p>
{text}""".format(text=article(), revision=page["revision"], token=page["token"],
                 created=readable(page["created"]), updated=readable(page["updated"]))
    (OUT / page["file"]).write_text(layout(page["title"], body), encoding="utf-8")


def write_listing(pages, now):
    rows = "\n".join(
        '      <tr><td><a href="{}">{}</a></td><td>{}</td><td>{}</td></tr>'.format(
            p["file"], html.escape(p["title"]), p["revision"], readable(p["updated"]))
        for p in sorted(pages, key=lambda p: p["updated"], reverse=True))
    body = """    <p class="lede">{} pages are live. Last run: {}.</p>
    <table>
      <tr><th>Page</th><th>Revision</th><th>Updated</th></tr>
{}
    </table>""".format(len(pages), readable(now), rows)
    (OUT / "index.html").write_text(layout("All pages", body, ' aria-current="page"'), encoding="utf-8")


def update_homepage(run, count):
    # Page tokens are left out on purpose: a token should only be found on its own page,
    # otherwise an old token here would look like a stale copy of that page.
    rows = []
    for kind in ("created", "updated", "deleted"):
        for item in run[kind]:
            title = html.escape(item["title"])
            if kind != "deleted":
                title = '<a href="generated/{}">{}</a>'.format(item["file"], title)
            rows.append('      <tr><td class="{}">{}</td><td>{}</td></tr>'.format(kind, kind.capitalize(), title))
    block = """<!-- AUTO:START -->
    <h2>What changed in the last run</h2>
    <p class="meta">{now}. Home page token: <code>{token}</code></p>
    <table>
      <tr><th>Change</th><th>Page</th></tr>
{rows}
    </table>
    <p style="margin-top:1rem"><a href="generated/index.html">See all {count} live pages</a></p>
    <!-- AUTO:END -->""".format(now=readable(run["time"]), token=run["homepage_token"], rows="\n".join(rows), count=count)
    source = INDEX.read_text(encoding="utf-8")
    result, found = re.subn(r"<!-- AUTO:START -->.*?<!-- AUTO:END -->", lambda _: block, source, flags=re.S)
    if found != 1:
        raise SystemExit("Expected exactly one AUTO:START/AUTO:END block in index.html, found %d" % found)
    INDEX.write_text(result, encoding="utf-8")


def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT.mkdir(exist_ok=True)
    state = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {"pages": [], "runs": []}
    pages = state["pages"]
    run = {"time": now, "homepage_token": new_token(), "created": [], "updated": [], "deleted": []}

    # Pick deletions and updates from the existing pages first, so no page
    # is created, updated and deleted within the same run.
    if pages:
        deletes = 2 if len(pages) >= MAX_PAGES else 1
        chosen = random.sample(pages, min(len(pages), deletes + random.randint(1, 3)))
        for page in chosen[:deletes]:
            path = OUT / page["file"]
            if path.exists():
                path.unlink()
            pages.remove(page)
            run["deleted"].append({"file": page["file"], "title": page["title"], "last_token": page["token"]})
        for page in chosen[deletes:]:
            old = page["token"]
            page.update(token=new_token(), updated=now, revision=page["revision"] + 1)
            write_page(page)
            run["updated"].append({"file": page["file"], "title": page["title"], "old_token": old, "token": page["token"]})

    creates = max(MIN_PAGES - len(pages), random.randint(1, 2))
    for _ in range(creates):
        ident = uuid.uuid4().hex[:8]
        page = {"file": "page-%s.html" % ident,
                "title": "%s %s" % (random.choice(SUBJECTS), ident),
                "token": new_token(), "created": now, "updated": now, "revision": 1}
        write_page(page)
        pages.append(page)
        run["created"].append({"file": page["file"], "title": page["title"], "token": page["token"]})

    write_listing(pages, now)
    update_homepage(run, len(pages))
    state["runs"] = ([run] + state["runs"])[:HISTORY_RUNS]
    MANIFEST.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print("created %d, updated %d, deleted %d, live %d" % (
        len(run["created"]), len(run["updated"]), len(run["deleted"]), len(pages)))


if __name__ == "__main__":
    main()
