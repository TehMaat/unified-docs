#!/usr/bin/env python3
"""Copia lo standard comune in un repository e controlla che sia allineato.

    python3 strumenti/standard.py applica <repo>    copia i file comuni e il blocco di CLAUDE.md
    python3 strumenti/standard.py controlla <repo>  fallisce se il repo è diverso dallo standard

La versione dello standard è quella di questa copia di unified-docs (il suo VERSION).
Solo Python 3, nessuna dipendenza.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent
FILES = SOURCE / "file"
BLOCK = SOURCE / "blocco-claude.md"
MANIFEST = ".github/standard/file.txt"
VERSION_FILE = ".github/standard/VERSION"
# Il workflow che richiama quelli di unified-docs: in unified-docs stesso non serve.
CALLER = ".github/workflows/standard.yml"
START = "<!-- standard:inizio"
END = "<!-- standard:fine -->"
BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.S)


def version() -> str:
    return (SOURCE / "VERSION").read_text(encoding="utf-8").strip()


def is_source(repo: Path) -> bool:
    return repo.resolve() == SOURCE


def managed(repo: Path) -> list[str]:
    names = sorted(
        p.relative_to(FILES).as_posix()
        for p in FILES.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    )
    return [n for n in names if not (is_source(repo) and n == CALLER)]


def block() -> str:
    text = BLOCK.read_text(encoding="utf-8").strip()
    head = f"{START} · TehMaat/unified-docs v{version()} · non modificare qui: si cambia in TehMaat/unified-docs -->"
    return f"{head}\n{text}\n{END}\n"


def expected(repo: Path) -> dict[str, str]:
    """Il contenuto che i file comuni devono avere nel repo."""
    files = {n: (FILES / n).read_text(encoding="utf-8") for n in managed(repo)}
    files[VERSION_FILE] = version() + "\n"
    files[MANIFEST] = "".join(n + "\n" for n in [*managed(repo), VERSION_FILE, MANIFEST])
    return files


def with_block(claude: str | None, repo: Path) -> str:
    """CLAUDE.md con il blocco comune aggiornato: subito dopo il titolo, se non c'era."""
    if claude is None:
        return f"# {repo.resolve().name}\n\n{block()}\n## Questo progetto\n\n## Eccezioni allo standard\n\nNessuna.\n"
    if BLOCK_RE.search(claude):
        return BLOCK_RE.sub(lambda _: block(), claude, count=1)
    lines = claude.splitlines(keepends=True)
    if lines and lines[0].startswith("# "):
        return lines[0] + "\n" + block() + "\n" + "".join(lines[1:]).lstrip("\n")
    return block() + "\n" + claude


def apply(repo: Path) -> list[str]:
    changed = []
    old_manifest = repo / MANIFEST
    old = old_manifest.read_text(encoding="utf-8").split() if old_manifest.is_file() else []
    files = expected(repo)
    for name in old:
        if name not in files and (repo / name).is_file():
            (repo / name).unlink()
            changed.append(f"rimosso {name}")
    for name, content in files.items():
        path = repo / name
        if path.is_file() and path.read_text(encoding="utf-8") == content:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        if name == ".github/standard/bump.py":
            path.chmod(0o755)
        changed.append(f"scritto {name}")
    claude_path = repo / "CLAUDE.md"
    claude = claude_path.read_text(encoding="utf-8") if claude_path.is_file() else None
    new = with_block(claude, repo)
    if new != claude:
        claude_path.write_text(new, encoding="utf-8")
        changed.append("aggiornato il blocco comune di CLAUDE.md")
    return changed


def check(repo: Path) -> list[str]:
    errors = []
    for name, content in expected(repo).items():
        path = repo / name
        if not path.is_file():
            errors.append(f"manca {name}")
        elif path.read_text(encoding="utf-8") != content:
            errors.append(f"{name} è diverso dallo standard")
    claude_path = repo / "CLAUDE.md"
    if not claude_path.is_file():
        errors.append("manca CLAUDE.md")
    else:
        found = BLOCK_RE.search(claude_path.read_text(encoding="utf-8"))
        if not found:
            errors.append("in CLAUDE.md manca il blocco comune")
        elif found.group(0).rstrip("\n") != block().rstrip("\n"):
            errors.append("il blocco comune di CLAUDE.md è diverso dallo standard")
    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in ("applica", "controlla"):
        print(__doc__, file=sys.stderr)
        return 2
    repo = Path(argv[2])
    if argv[1] == "applica":
        changed = apply(repo)
        print("\n".join(changed) if changed else "Niente da cambiare.")
        print(f"Standard v{version()}.")
        return 0
    errors = check(repo)
    if errors:
        print(f"Il repo non segue lo standard v{version()}:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        print(
            "I file comuni non si cambiano nel repo: si cambiano in TehMaat/unified-docs. "
            "Per riallinearli: python3 <unified-docs>/strumenti/standard.py applica .",
            file=sys.stderr,
        )
        return 1
    print(f"Standard v{version()}: tutto allineato.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
