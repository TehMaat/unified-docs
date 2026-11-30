# unified-docs

[Italiano](README.it.md)

The shared standard for TehMaat's repositories: how to work with Claude, issues, pull requests, versions, changelog, languages, made-up data, labels and workflows. This repository is the source. Every other repository keeps a copy that updates itself and that CI checks.

![Full Vibe Coded](https://img.shields.io/badge/Full-Vibe%20Coded-8a2be2)

- `blocco-claude.md`: the short rules, copied at the top of every repository's `CLAUDE.md`.
- `file/`: the shared files, at the path they get in every repository.
- `.github/workflows/`: reusable workflows (check, update, labels, branch cleanup), called with `@v1`.
- `strumenti/standard.py`: copies the standard into a repository and checks it.

The standard is written in Italian: see [README.it.md](README.it.md) for how it works and how to adopt it.

License: [AGPL-3.0](LICENSE).
