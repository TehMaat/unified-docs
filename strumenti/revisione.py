#!/usr/bin/env python3
"""Revisione trimestrale delle dipendenze (#12): cosa c'è da aggiornare e cosa sta invecchiando.

    python3 strumenti/revisione.py <repo>            stampa la revisione in Markdown
    python3 strumenti/revisione.py <repo> --issue    apre o aggiorna la issue del trimestre (GH_TOKEN, GITHUB_REPOSITORY)

Tre liste:
  1. le major in attesa: le dipendenze dichiarate (package.json, go.mod, requirements*.txt,
     pyproject.toml) la cui ultima versione sul registro ha una major più alta di quella usata;
  2. i runtime vicini alla fine del supporto (entro SOGLIA_GIORNI): Node, Python, Go, Alpine,
     Debian e Ubuntu nei Dockerfile, nei workflow e nei file di versione, confrontati con
     endoflife.date;
  3. le PR di Dependabot ferme da più di FERMA_GIORNI o con la CI rossa.

Se non c'è niente da segnalare non apre niente. Solo Python 3, nessuna dipendenza: legge i
registri pubblici (npm, PyPI, proxy di Go, endoflife.date) e l'API di GitHub del repo.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

SOGLIA_GIORNI = 183
FERMA_GIORNI = 30
SKIP_DIRS = {"node_modules", ".git", "vendor", "dist", "build", ".next", "__pycache__", ".venv", "venv"}
ETICHETTA = "manutenzione"
UA = {"User-Agent": "unified-docs-revisione"}


# ---------- dati ----------


@dataclass
class Major:
    ecosistema: str
    file: str
    nome: str
    usata: str
    ultima: str


@dataclass
class Runtime:
    prodotto: str
    ciclo: str
    dove: str
    fine: dt.date | None
    ultimo_ciclo: str


@dataclass
class PrFerma:
    numero: int
    titolo: str
    giorni: int
    ci_rossa: bool
    major: bool


# ---------- utilità ----------


def files(repo: Path, names: tuple[str, ...] = (), glob: str | None = None) -> list[Path]:
    out = []
    for p in repo.rglob(glob or "*"):
        if any(part in SKIP_DIRS for part in p.relative_to(repo).parts):
            continue
        if p.is_file() and (glob or p.name in names):
            out.append(p)
    return sorted(out)


def major_of(version: str) -> int | None:
    """La major di una versione o di un intervallo npm/pip (^1.2.3, ~=2.0, >=3, v1.4.0)."""
    m = re.search(r"(\d+)(?:\.\d+)*", version or "")
    return int(m.group(1)) if m else None


def get_json(url: str, cache: dict) -> object | None:
    if url in cache:
        return cache[url]
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            data = json.loads(r.read().decode())
    except (urllib.error.URLError, TimeoutError, ValueError):
        data = None
    cache[url] = data
    return data


# ---------- 1. major in attesa ----------


def npm_deps(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    deps = {}
    for key in ("dependencies", "devDependencies", "optionalDependencies"):
        for name, spec in (data.get(key) or {}).items():
            if isinstance(spec, str) and re.match(r"^[\^~>=<\s]*\d", spec):
                deps[name] = spec
    return deps


def go_deps(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    deps = {}
    for m in re.finditer(r"^\s*(?:require\s+)?([\w.\-]+\.[\w.\-]+/[^\s]+)\s+(v[\d.]+[^\s]*)(\s*//\s*indirect)?", text, re.M):
        if not m.group(3):
            deps[m.group(1)] = m.group(2)
    return deps


def pip_deps(path: Path) -> dict[str, str]:
    deps = {}
    if path.name == "pyproject.toml":
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        lines = list(data.get("project", {}).get("dependencies", []))
        for group in data.get("project", {}).get("optional-dependencies", {}).values():
            lines += group
    else:
        lines = path.read_text(encoding="utf-8").splitlines()
    for line in lines:
        m = re.match(r"^\s*([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*([=~<>!]=?\s*[\d][^;,\s]*)", line)
        if m:
            deps[m.group(1)] = m.group(2)
    return deps


def latest(ecosistema: str, nome: str, cache: dict) -> str | None:
    if ecosistema == "npm":
        data = get_json(f"https://registry.npmjs.org/{urllib.parse.quote(nome, safe='@')}", cache)
        if not isinstance(data, dict):
            return None
        tag = data.get("dist-tags", {}).get("latest")
        if tag and "-" not in tag:
            return tag
        # «latest» a volte è una versione di prova: la stabile più alta
        stabili = [v for v in data.get("versions", {}) if re.fullmatch(r"\d+\.\d+\.\d+", v)]
        return max(stabili, key=lambda v: tuple(int(x) for x in v.split(".")), default=None)
    if ecosistema == "pip":
        data = get_json(f"https://pypi.org/pypi/{nome}/json", cache)
        version = (data or {}).get("info", {}).get("version") if isinstance(data, dict) else None
        return version if version and re.fullmatch(r"[\d.]+", version) else None
    if ecosistema == "go":
        # La major nuova di un modulo Go è un altro percorso (…/v2, …/v3): si prova quella dopo
        base = re.sub(r"/v\d+$", "", nome)
        cur = major_of(nome.rsplit("/v", 1)[1]) if re.search(r"/v\d+$", nome) else 1
        found = None
        for nxt in range(cur + 1, cur + 4):
            data = get_json(f"https://proxy.golang.org/{base.lower()}/v{nxt}/@latest", cache)
            if isinstance(data, dict) and data.get("Version"):
                found = data["Version"]
            else:
                break
        return found
    return None


def majors(repo: Path, cache: dict) -> list[Major]:
    out = []
    sources = [("npm", p, npm_deps) for p in files(repo, ("package.json",))]
    sources += [("go", p, go_deps) for p in files(repo, ("go.mod",))]
    sources += [("pip", p, pip_deps) for p in files(repo, ("pyproject.toml",)) + files(repo, glob="requirements*.txt")]
    for ecosistema, path, read in sources:
        try:
            deps = read(path)
        except (ValueError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            continue
        for nome, usata in sorted(deps.items()):
            ultima = latest(ecosistema, nome, cache)
            if not ultima:
                continue
            if ecosistema == "go":
                out.append(Major(ecosistema, str(path.relative_to(repo)), nome, usata, ultima))
                continue
            a, b = major_of(usata), major_of(ultima)
            if a is not None and b is not None and b > a:
                out.append(Major(ecosistema, str(path.relative_to(repo)), nome, usata, ultima))
    return out


# ---------- 2. runtime ----------

# immagine Docker → prodotto di endoflife.date
IMMAGINI = {"node": "nodejs", "python": "python", "golang": "go", "alpine": "alpine", "debian": "debian", "ubuntu": "ubuntu"}
DEBIAN = {"bullseye": "11", "bookworm": "12", "trixie": "13", "forky": "14"}
UBUNTU = {"jammy": "22.04", "noble": "24.04"}


def cycle_of(prodotto: str, tag: str) -> str | None:
    """Il ciclo di endoflife.date da un tag (22-alpine → 22, 3.12-slim → 3.12, bookworm → 12)."""
    tag = tag.split("@")[0]
    for nome in tag.replace("-", " ").split():
        if prodotto == "debian" and nome in DEBIAN:
            return DEBIAN[nome]
        if prodotto == "ubuntu" and nome in UBUNTU:
            return UBUNTU[nome]
    m = re.match(r"v?(\d+)(?:\.(\d+))?", tag)
    if not m:
        return None
    if prodotto in ("nodejs", "debian"):
        return m.group(1)
    return f"{m.group(1)}.{m.group(2)}" if m.group(2) else m.group(1)


def runtime_uses(repo: Path) -> list[tuple[str, str, str]]:
    """(prodotto, ciclo, dove) per ogni runtime trovato."""
    out = []
    for df in files(repo, glob="Dockerfile*"):
        for m in re.finditer(r"^\s*FROM\s+(?:--platform=\S+\s+)?([\w./-]+):([\w.\-]+)", df.read_text(encoding="utf-8"), re.M):
            immagine = m.group(1).split("/")[-1]
            prodotto = IMMAGINI.get(immagine)
            ciclo = cycle_of(prodotto, m.group(2)) if prodotto else None
            if ciclo:
                out.append((prodotto, ciclo, f"{df.relative_to(repo)} ({m.group(1)}:{m.group(2)})"))
            # il sistema sotto l'immagine: node:22-alpine3.20 → Alpine 3.20
            alp = re.search(r"alpine(\d+\.\d+)", m.group(2))
            if alp:
                out.append(("alpine", alp.group(1), f"{df.relative_to(repo)} ({m.group(1)}:{m.group(2)})"))
            for cod, ver in DEBIAN.items():
                if cod in m.group(2) and prodotto != "debian":
                    out.append(("debian", ver, f"{df.relative_to(repo)} ({m.group(1)}:{m.group(2)})"))
    wf = repo / ".github" / "workflows"
    if wf.is_dir():
        for y in sorted(wf.glob("*.y*ml")):
            text = y.read_text(encoding="utf-8")
            for chiave, prodotto in (("node-version", "nodejs"), ("python-version", "python"), ("go-version", "go")):
                for m in re.finditer(rf"{chiave}:\s*['\"]?([\d.]+)", text):
                    out.append((prodotto, cycle_of(prodotto, m.group(1)), f"{y.relative_to(repo)} ({chiave}: {m.group(1)})"))
    for nome, prodotto in ((".nvmrc", "nodejs"), (".node-version", "nodejs"), (".python-version", "python")):
        for p in files(repo, (nome,)):
            ciclo = cycle_of(prodotto, p.read_text(encoding="utf-8").strip())
            if ciclo:
                out.append((prodotto, ciclo, str(p.relative_to(repo))))
    for p in files(repo, ("go.mod",)):
        m = re.search(r"^go\s+(\d+\.\d+)", p.read_text(encoding="utf-8"), re.M)
        if m:
            out.append(("go", m.group(1), f"{p.relative_to(repo)} (go {m.group(1)})"))
    seen, uniq = set(), []
    for item in out:
        if item[1] and item not in seen:
            seen.add(item)
            uniq.append(item)
    return uniq


def runtimes(repo: Path, cache: dict, oggi: dt.date) -> list[Runtime]:
    out = []
    for prodotto, ciclo, dove in runtime_uses(repo):
        data = get_json(f"https://endoflife.date/api/{prodotto}.json", cache)
        if not isinstance(data, list):
            continue
        row = next((r for r in data if str(r.get("cycle")) == ciclo), None)
        ultimo = str(data[0].get("cycle")) if data else ""
        if row is None:
            continue
        eol = row.get("eol")
        fine = dt.date.fromisoformat(eol) if isinstance(eol, str) else None
        if eol is True or (fine and (fine - oggi).days <= SOGLIA_GIORNI):
            out.append(Runtime(prodotto, ciclo, dove, fine, ultimo))
    return out


# ---------- 3. PR di Dependabot ----------


def gh(path: str, token: str) -> object:
    req = urllib.request.Request(
        f"https://api.github.com/{path}",
        headers={**UA, "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def is_major_bump(titolo: str) -> bool:
    m = re.search(r"from v?([\d.]+\S*) to v?([\d.]+\S*)", titolo)
    if not m:
        return False
    a, b = major_of(m.group(1)), major_of(m.group(2))
    return a is not None and b is not None and b > a


def dependabot_prs(repo_name: str, token: str, oggi: dt.date) -> list[PrFerma]:
    out = []
    for pr in gh(f"repos/{repo_name}/pulls?state=open&per_page=100", token):
        if pr["user"]["login"] != "dependabot[bot]":
            continue
        giorni = (oggi - dt.date.fromisoformat(pr["created_at"][:10])).days
        runs = gh(f"repos/{repo_name}/commits/{pr['head']['sha']}/check-runs?per_page=100", token)["check_runs"]
        rossa = any(r.get("conclusion") in ("failure", "timed_out", "cancelled") for r in runs)
        major = is_major_bump(pr["title"])
        if rossa or major or giorni > FERMA_GIORNI:
            out.append(PrFerma(pr["number"], pr["title"], giorni, rossa, major))
    return out


# ---------- issue ----------


def trimestre(oggi: dt.date) -> str:
    return f"{oggi.year} T{(oggi.month - 1) // 3 + 1}"


def report(m: list[Major], r: list[Runtime], p: list[PrFerma], oggi: dt.date) -> str:
    righe = [
        f"Revisione delle dipendenze del {oggi.isoformat()} (TehMaat/unified-docs#12). Da approvare: "
        "ogni voce che si decide di fare diventa una issue sua, migrata in una PR a sé, una alla volta, "
        "partendo dai runtime vicini alla fine del supporto.",
        "",
    ]
    if r:
        righe += ["### Runtime vicini alla fine del supporto", "", "| Runtime | Ciclo | Fine del supporto | Ultimo ciclo | Dove |", "|---|---|---|---|---|"]
        for x in sorted(r, key=lambda x: x.fine or dt.date.min):
            fine = x.fine.isoformat() if x.fine else "già finito"
            righe.append(f"| {x.prodotto} | {x.ciclo} | {fine} | {x.ultimo_ciclo} | `{x.dove}` |")
        righe.append("")
    if m:
        righe += ["### Major in attesa", "", "| Pacchetto | Usata | Ultima | File |", "|---|---|---|---|"]
        for x in m:
            righe.append(f"| `{x.nome}` ({x.ecosistema}) | `{x.usata}` | `{x.ultima}` | `{x.file}` |")
        righe.append("")
    if p:
        righe += ["### PR di Dependabot da guardare", "", "| PR | Aperta da | CI | Major |", "|---|---|---|---|"]
        for x in p:
            righe.append(f"| #{x.numero} {x.titolo} | {x.giorni} giorni | {'rossa' if x.ci_rossa else 'verde'} | {'sì' if x.major else 'no'} |")
        righe.append("")
    righe += ["---", "_Aperta dal workflow «Standard» (revisione), ogni 3 mesi._"]
    return "\n".join(righe)


def issue(repo_name: str, token: str, titolo: str, corpo: str) -> str:
    def call(method: str, path: str, body: dict) -> dict:
        req = urllib.request.Request(
            f"https://api.github.com/{path}",
            data=json.dumps(body).encode(),
            method=method,
            headers={**UA, "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())

    q = urllib.parse.quote(f'repo:{repo_name} is:issue in:title "{titolo}"')
    found = [i for i in gh(f"search/issues?q={q}", token).get("items", []) if i["title"] == titolo]
    if found:
        return call("PATCH", f"repos/{repo_name}/issues/{found[0]['number']}", {"body": corpo})["html_url"]
    return call("POST", f"repos/{repo_name}/issues", {"title": titolo, "body": corpo, "labels": [ETICHETTA, "da-approvare"]})["html_url"]


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    repo = Path(argv[0]).resolve()
    oggi = dt.date.today()
    cache: dict = {}
    token, repo_name = os.environ.get("GH_TOKEN", ""), os.environ.get("GITHUB_REPOSITORY", "")
    m = majors(repo, cache)
    r = runtimes(repo, cache, oggi)
    p = dependabot_prs(repo_name, token, oggi) if token and repo_name else []
    corpo = report(m, r, p, oggi)
    if "--issue" not in argv:
        print(corpo)
        return 0
    if not (m or r or p):
        print("Niente da segnalare: nessuna issue.")
        return 0
    print(issue(repo_name, token, f"Revisione delle dipendenze · {trimestre(oggi)}", corpo))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
