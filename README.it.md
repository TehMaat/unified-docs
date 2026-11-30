# unified-docs

[English](README.md)

Lo standard comune dei repo di TehMaat: regole di lavoro con Claude, issue, PR, versioni, CHANGELOG, lingue, dati inventati, etichette e workflow. Questo repo è la fonte. Gli altri repo ne hanno una copia che si aggiorna da sola e che la CI controlla.

![Full Vibe Coded](https://img.shields.io/badge/Full-Vibe%20Coded-8a2be2)

## Come funziona

- **`blocco-claude.md`**: le regole brevi. Finiscono in cima al `CLAUDE.md` di ogni repo, tra due marcatori, e si leggono in ogni sessione.
- **`file/`**: i file comuni, con il percorso che avranno in ogni repo:
  - le pagine di dettaglio in `.github/standard/`, che Claude apre solo quando servono;
  - i moduli per le issue e il modello di PR;
  - `SECURITY.md`, `LICENSE` (AGPL-3.0) e `.editorconfig`;
  - `bump.py` e le etichette comuni;
  - il workflow `standard.yml`.
- **`.github/workflows/`**: i workflow riutilizzabili che `standard.yml` richiama con `@v1`:
  - `controllo` verifica che i file comuni non siano stati cambiati in locale;
  - `aggiorna` apre una PR quando esce una versione nuova;
  - `etichette` crea e aggiorna le etichette comuni;
  - `pulizia-branch` cancella i branch che non servono più.
- **`strumenti/standard.py`**: copia lo standard in un repo (`applica`) e controlla che sia allineato (`controlla`). Solo Python 3.

Ogni repo che segue lo standard ha:
- il suo `CLAUDE.md` in due parti: il blocco comune e, sotto, le regole del progetto con la sezione «Eccezioni allo standard»;
- in `.github/standard/VERSION`, la versione dello standard che segue.

## Adottare lo standard in un repo

1. Copia i file:
   ```bash
   git clone --depth 1 --branch v1 https://github.com/TehMaat/unified-docs /tmp/unified-docs
   ```
   ```bash
   python3 /tmp/unified-docs/strumenti/standard.py applica .
   ```
2. In `CLAUDE.md`, sotto il blocco comune, lascia solo quello che è proprio del progetto (stack, comandi, cartelle) e le eccezioni, ciascuna con il motivo.
3. Aggiungi `VERSION` e un `CHANGELOG.md` con `## [Unreleased]`. Controlla con `python3 .github/standard/bump.py controlla`.
4. Scrivi `.github/dependabot.yml` per gli ecosistemi del progetto (regole in `versioni.md`).
5. Togli i doppioni: il vecchio workflow di pulizia dei branch, i vecchi modelli e le vecchie etichette di stato, dopo aver spostato le issue su quelle nuove.
6. Nella PR elenca le impostazioni del repo di `.github/standard/README.md`: le attiva il maintainer a mano.

## Cambiare lo standard

1. Si apre una issue qui, con il modulo «Proposta».
2. Dopo l'okay si cambia in `file/` o in `blocco-claude.md`, poi `python3 strumenti/standard.py applica .` e `python3 -m unittest discover -s strumenti`.
3. Si alza la versione con `python3 .github/standard/bump.py patch|minor` e si scrive la voce nel `CHANGELOG.md`.
4. Al merge si creano la release e il tag `v1` aggiornato. Entro una settimana ogni repo riceve la sua PR `standard/vX.Y.Z`.

Licenza: [AGPL-3.0](LICENSE).
