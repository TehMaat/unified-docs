# Changelog

Every version of the shared standard, newest first. Versions follow [semver](https://semver.org): a minor version changes a rule or adds a file, a patch only changes the wording.

## [Unreleased]

## [1.0.0] - 2026-11-30

### New
- **Shared standard v1** (#1, #2): short rules for `CLAUDE.md`, detail pages in `.github/standard/` (process, versions and changelog, languages, made-up data), issue forms (proposal, problem, idea for later), pull request template, shared labels, `SECURITY.md`, AGPL-3.0 `LICENSE`, `.editorconfig` and `bump.py`.
- **Shared workflows** (#3): check, update (opens a pull request when a new version is out), labels and branch cleanup, called by every repository with one `standard.yml`.
- `strumenti/standard.py` copies the standard into a repository and checks that nothing was changed locally.
