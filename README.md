# Party Scout FS

Public weekly database of events (music, sports and other) in San Francisco, Los Angeles,
Chicago and New York, one report per city and week. Powers a small GitHub Pages site that reads the JSON straight from `data/`.

**🌐 Live site: https://vasyaod.github.io/party-scout-fs/**

## File index

Read this whole file before modifying data in the repo.

- [SOURCES.md](SOURCES.md) — master list of sites we pull listings + prices from (canonical)
- [REQUIREMENTS.md](REQUIREMENTS.md) — rules the data and site must follow
- [MODEL.md](MODEL.md) — JSON data model, field by field

## Layout

```
index.html        GitHub Pages app (vanilla JS, reads data/*.json)
SOURCES.md        master list of sites we pull listings + prices from (canonical)
REQUIREMENTS.md   rules the data and site must follow
MODEL.md          JSON data model, field by field
CNAME             custom domain (party-scout-fs.f-proj.com)
.nojekyll         serve files as-is (no Jekyll processing)
404.html          Pages' catch-all: hands a well-formed /<city>/<week>[/<event>]
                  path to the hash-routed app, shows a dead-end card otherwise
data/
  index.json      list of all weeks, newest first
  <YYYY-MM-DD>.json   one week (Monday-dated), machine-readable
  <YYYY-MM-DD>.md     same week, human-readable digest
tools/            checks run over the data (see Checks below)
hooks/            git hooks — install them once per clone (see Before you commit)
.github/workflows/  CI that runs those checks
```

Each week is named after the **Monday** of the week its window falls in, e.g.
the Thu–Sun Jun 25–28 2026 weekend lives under `2026-06-22.*`.

## Week JSON shape

See **[MODEL.md](MODEL.md)** for the full field-by-field JSON data model (week
object, per-event fields, `index.json`). The rules behind those fields — pricing,
merge/never-delete, JSON-only-but-actionable links, verification — are in
**[REQUIREMENTS.md](REQUIREMENTS.md)**.

## Checks

CI (`.github/workflows/data-integrity.yml`) refuses a pull request or a push to
`main` that removes an event from a week file — REQUIREMENTS.md rule 7 says an
event that drops out of view is kept and flagged `active: false`, never deleted.
Additions, `active` flips and re-keyed `id`s all pass. So do the two removals
rule 7 allows, a duplicate folded into its keeper and a spectator game on the
`sports` track, when the commit message declares them. To run it by hand against
whatever you are about to push:

```
python3 tools/check_no_event_deletions.py --base origin/main
```

CI (`.github/workflows/static-pages.yml`, on every push to `main` touching
`data/` or the pages, and hourly) also fails when a week has no prerendered
pages: every `data/<city>/<week>.json` needs `<city>/<week>/index.html`, and a
current or upcoming week (on the city's own clock) needs `<city>/<week>/<eid>/index.html`
for every card with `enriched >= 1`. Link-preview bots and crawlers run no JS, so
a missing page is a 404 and a "Page not found" preview (party-scout-service#182
renders them). By hand:

```
python3 tools/check_static_pages.py
```

## Updating

The files here are generated — do not hand-edit. The generator lives in
`party-scout-code` (in the agent workspace):

```
python generate.py weeks/<week>.input.json --repo /path/to/party-scout-fs
```

## Validation

`scripts/validate_data.py` checks `data/` against [MODEL.md](MODEL.md) — event
schema, each city's `index.json` vs its week files, and `data/stats.json`
totals. It runs on every push/PR that touches `data/` (`.github/workflows/validate.yml`).

```
python3 scripts/validate_data.py        # stdlib only, no install
```

Violations that pre-date the check are recorded per check in
`scripts/validation_baseline.json`; the run fails only when a check goes
*above* its baseline, i.e. on a new or growing violation. In CI it also fails
when a check goes above its count in the commit the push/PR builds on
(`--ref`), so once the data improves below the baseline, the leftover headroom
cannot hide a regression. Fix those in the generator, not by hand-editing
`data/`.

## Before you commit — install the hooks

**Run this once in every clone, including a throwaway one an agent just made:**

```
python3 tools/install_hooks.py          # points core.hooksPath at hooks/
python3 tools/install_hooks.py --check  # exit 0 only if the gate is really live
```

Git installs nothing on clone, so until you run it the only thing checking
`data/` is CI — after the push has already landed on `main` and gone live.
With it installed, every commit that touches `data/` or `scripts/` is measured
first by `tools/pre_commit_validate.py`:

- it validates **the tree the commit would record** (`git commit -a` included),
  not the working tree;
- it refuses the commit only for a check whose count goes **up** against `HEAD`
  — you are never blocked by a violation someone else committed, and it says so
  when `data/` is above its baseline for reasons that pre-date you;
- `git commit --no-verify` skips it. CI does not, which is why
  `validate.yml` stays exactly as it was.

Run the gate by hand — no hook, no commit needed — with
`python3 tools/pre_commit_validate.py`. That it actually refuses a bad commit
is pinned by `python3 tools/test_pre_commit_validate.py`, which makes real
commits in throwaway repos.

## Site

GitHub Pages serves from the repo root. Live at
**https://vasyaod.github.io/party-scout-fs/** — pick a week from the dropdown,
browse events grouped by track. Each card links out where a link exists.
