# unified-docs

<!-- standard:inizio · TehMaat/unified-docs v1.1.1 · non modificare qui: si cambia in TehMaat/unified-docs -->
## Standard comune

Queste regole valgono in tutti i repo di TehMaat e arrivano da `TehMaat/unified-docs`. Non si cambiano qui: per cambiarne una si apre una issue su `TehMaat/unified-docs`. Se in questo repo una regola non va bene, l'eccezione si scrive, con il motivo, nella parte locale di questo file (sezione «Eccezioni allo standard»). I file comuni sono elencati in `.github/standard/file.txt` e non si modificano qui; la CI lo controlla. I dettagli stanno in `.github/standard/`: aprili solo quando servono.

- **Lingua**: con il maintainer, nelle issue, nelle PR e nei commit si scrive in italiano. README e docs in due lingue: `README.md` e `docs/en/` in inglese, `README.it.md` e `docs/it/` in italiano. L'interfaccia è in italiano e in inglese, con i testi nei file di traduzione e mai scritti nel codice. Il CHANGELOG è solo in inglese. Dettagli in `lingue.md`.
- **Proposte → issue**: ogni proposta del maintainer (funzione, modifica, problema, idea) diventa una issue con le sezioni dei moduli in `.github/ISSUE_TEMPLATE/` e l'etichetta `da-approvare`. Prima si cerca una issue aperta sullo stesso tema. Dai il link e **fermati**: si scrive codice solo dopo l'okay (etichetta `approvata` o un commento), oppure subito se la proposta dice esplicitamente «vai». Le idee nate durante il lavoro diventano issue nuove. Dettagli in `processo.md`.
- **PR**: un branch per issue. La PR segue `.github/pull_request_template.md`, scrive `Closes #N` e la versione. Codice, test, docs nelle due lingue, screenshot e CHANGELOG cambiano nella stessa PR.
- **Versione**: sta in `VERSION`. Ogni PR che cambia l'app la alza con `python3 .github/standard/bump.py patch|minor` (patch per sole correzioni, minor per novità o cambi di comportamento, major solo se lo chiede il maintainer). Le PR di sole docs, test, CI o Dependabot non la cambiano. Al merge la CI crea tag e release. Dettagli in `versioni.md`.
- **CHANGELOG**: `CHANGELOG.md` nella radice, in inglese, per chi usa l'app. Le voci vanno in `## [Unreleased]`, sotto `### New`, `### Fixed` e `### Upgrade notes`, con il numero della issue o della PR.
- **Commit**: una riga breve in italiano; il corpo solo se serve spiegare un perché.
- **Dati inventati**: negli esempi, nei test, nelle docs e negli screenshot mai nomi, indirizzi, email, host, chiavi o titoli veri. Domini `example.org`, IP `192.0.2.x`, `198.51.100.x`, `203.0.113.x`. Dettagli in `dati.md`.
- **README e docs**: in cima al README ci sono il banner, i badge (con Full Vibe Coded) e l'avviso Full Vibe Coded, seguiti da sezioni fisse; le pagine sono uguali in `docs/en/` e `docs/it/`; le immagini stanno in `docs/img/`. Dettagli in `readme.md`.
- **Branch**: si cancellano da soli dopo il merge e, se abbandonati, dopo 30 giorni. Mai quelli con una PR aperta o un commit negli ultimi 7 giorni; mai quelli `keep/…`.
- **Altri repo**: le loro issue si citano come `TehMaat/<repo>#N`.
<!-- standard:fine -->

## Questo progetto

`unified-docs` è la fonte dello standard comune dei repo di TehMaat. Il processo è descritto in `README.it.md`.

- **Dove si cambia**: le regole brevi in `blocco-claude.md`; i file che finiscono negli altri repo in `file/`, con lo stesso percorso che avranno là; i workflow riutilizzabili in `.github/workflows/` (`controllo`, `aggiorna`, `etichette`, `pulizia-branch`).
- **Dopo ogni modifica** a `file/` o a `blocco-claude.md`: `python3 strumenti/standard.py applica .`, così la copia di questo repo resta allineata. Il workflow Test lo controlla.
- **Test**: `python3 -m unittest discover -s strumenti`.
- **Versione**: ogni PR che cambia lo standard (`file/`, `blocco-claude.md`, `strumenti/`, i workflow riutilizzabili) alza `VERSION` con `python3 .github/standard/bump.py patch|minor`. Patch se cambia solo la forma, minor se cambia una regola o si aggiunge un file. Major solo se lo chiede il maintainer: cambia `@v1` nei workflow, e gli altri repo vanno aggiornati a mano. Al merge il workflow Rilascio crea il tag e la release e sposta `v1`.
- **Brevità**: il blocco comune si legge in ogni sessione di ogni repo. Ogni riga in più costa token ovunque: i dettagli vanno nelle pagine di `file/.github/standard/`.
- **Una regola nuova** si scrive per tutti i repo. Se un repo ha bisogno di altro, quella è un'eccezione nella parte locale del suo `CLAUDE.md`.

## Eccezioni allo standard

- Il README e i testi dello standard sono in italiano, con un `README.md` inglese breve: lo standard si legge in italiano.
- `.github/workflows/standard.yml` non c'è: qui i workflow si richiamano dalla copia locale (`standard-qui.yml`), e il controllo lo fa il workflow Test.
