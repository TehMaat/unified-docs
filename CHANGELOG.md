# Changelog

Every version of the shared standard, newest first. Versions follow [semver](https://semver.org): a minor version changes a rule or adds a file, a patch only changes the wording.

## [Unreleased]

## [1.3.0] - 2026-12-03

### New
- **Quarterly dependency review**: on the first day of every quarter the *Standard* workflow opens (or updates) the issue «Revisione delle dipendenze · YYYY Qn» with the major updates waiting, the runtimes close to the end of their support (endoflife.date) and the Dependabot pull requests to look at; nothing is opened when there is nothing to report. It can be run by hand too (#12).

### Upgrade notes
- `.github/workflows/standard.yml` changes: the update pull request cannot bring it (the workflow token cannot change workflows), so apply the standard by hand with `python3 strumenti/standard.py applica <repo>`.

## [1.2.0] - 2026-12-02

### New
- **Dependabot**: the monthly groups bring only minor and patch updates (`update-types: [minor, patch]`); every major update comes in a pull request of its own, to try and migrate alone (#10).

### Upgrade notes
- In every repository add `update-types: [minor, patch]` to each group of `.github/dependabot.yml` (local file).

## [1.1.1] - 2026-11-30

### Fixed
- The repository settings (Actions opening pull requests, private vulnerability reporting, Dependabot alerts and security updates, social preview, rules on `main`) are turned on by hand by the maintainer: Claude sessions cannot change them, so the adoption pull request lists them (#8).

## [1.1.0] - 2026-11-30

### New
- **README and docs** (#4): shared layout in `readme.md`. The README opens with the language link, a banner, the badges, the Full Vibe Coded note and the main screenshot, then fixed sections; docs are the same pages in `docs/en/` and `docs/it/`; logo, banner, screenshots and diagrams live in `docs/img/`.
- `immagini.mjs` draws the README banner (English and Italian) and the link preview from `.github/progetto.json`, with the same template for every project.
- `lingue.py` checks that README and docs exist in both languages; the shared check runs it on every pull request. Projects with a single language are skipped until they are translated.

### Fixed
- Workflows use `actions/checkout@v5` and `actions/github-script@v8`, which run on Node 24.

## [1.0.0] - 2026-11-30

### New
- **Shared standard v1** (#1, #2): short rules for `CLAUDE.md`, detail pages in `.github/standard/` (process, versions and changelog, languages, made-up data), issue forms (proposal, problem, idea for later), pull request template, shared labels, `SECURITY.md`, AGPL-3.0 `LICENSE`, `.editorconfig` and `bump.py`.
- **Shared workflows** (#3): check, update (opens a pull request when a new version is out), labels and branch cleanup, called by every repository with one `standard.yml`.
- `strumenti/standard.py` copies the standard into a repository and checks that nothing was changed locally.
