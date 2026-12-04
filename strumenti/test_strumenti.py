"""Test di standard.py e bump.py: python3 -m unittest discover -s strumenti"""

import contextlib
import datetime
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # le dataclass lo cercano qui
    spec.loader.exec_module(module)
    return module


standard = load("standard", HERE / "standard.py")
bump = load("bump", HERE.parent / "file/.github/standard/bump.py")
lingue = load("lingue", HERE.parent / "file/.github/standard/lingue.py")


class StandardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_applica_e_controlla(self):
        (self.repo / "CLAUDE.md").write_text("# Progetto\n\nRegole locali.\n", encoding="utf-8")
        self.assertTrue(standard.check(self.repo))
        standard.apply(self.repo)
        self.assertEqual(standard.check(self.repo), [])
        claude = (self.repo / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertTrue(claude.startswith("# Progetto\n\n<!-- standard:inizio"))
        self.assertIn("Regole locali.", claude)
        self.assertTrue((self.repo / ".github/workflows/standard.yml").is_file())
        self.assertEqual(standard.apply(self.repo), [])

    def test_crea_claude_se_manca(self):
        standard.apply(self.repo)
        claude = (self.repo / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("## Eccezioni allo standard", claude)
        self.assertEqual(standard.check(self.repo), [])

    def test_modifiche_locali_si_vedono(self):
        standard.apply(self.repo)
        (self.repo / "SECURITY.md").write_text("altro\n", encoding="utf-8")
        claude = self.repo / "CLAUDE.md"
        claude.write_text(claude.read_text(encoding="utf-8").replace("Lingua", "Lingue"), encoding="utf-8")
        errors = standard.check(self.repo)
        self.assertIn("SECURITY.md è diverso dallo standard", errors)
        self.assertIn("il blocco comune di CLAUDE.md è diverso dallo standard", errors)

    def test_la_parte_locale_si_puo_cambiare(self):
        standard.apply(self.repo)
        claude = self.repo / "CLAUDE.md"
        claude.write_text(claude.read_text(encoding="utf-8") + "\nAltra regola.\n", encoding="utf-8")
        self.assertEqual(standard.check(self.repo), [])

    def test_un_file_tolto_dallo_standard_si_cancella(self):
        standard.apply(self.repo)
        manifest = self.repo / standard.MANIFEST
        manifest.write_text(manifest.read_text(encoding="utf-8") + "vecchio.txt\n", encoding="utf-8")
        (self.repo / "vecchio.txt").write_text("x", encoding="utf-8")
        self.assertIn("rimosso vecchio.txt", standard.apply(self.repo))
        self.assertFalse((self.repo / "vecchio.txt").exists())


class BumpTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        (self.repo / "VERSION").write_text("0.4.1\n", encoding="utf-8")
        (self.repo / "CHANGELOG.md").write_text(
            "# Changelog\n\n## [Unreleased]\n\n### New\n- Thing (#3)\n\n## [0.4.1] - 2026-01-02\n\n### Fixed\n- Bug (#2)\n",
            encoding="utf-8",
        )
        web = self.repo / "web"
        web.mkdir()
        (web / "package.json").write_text('{\n  "name": "web",\n  "version": "0.4.1",\n  "dependencies": {"x": "1.0.0"}\n}\n', encoding="utf-8")
        lock = {"name": "web", "version": "0.4.1", "lockfileVersion": 3, "packages": {"": {"name": "web", "version": "0.4.1"}, "node_modules/x": {"version": "0.4.1"}}}
        (web / "package-lock.json").write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
        (web / "node_modules").mkdir()
        (web / "node_modules/package.json").write_text('{"version": "9.9.9"}', encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        subprocess.run(["git", "add", "VERSION", "CHANGELOG.md", "web/package.json", "web/package-lock.json"], cwd=self.repo, check=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_minor(self):
        self.assertEqual(bump.check(self.repo), [])
        new = bump.bump(self.repo, "minor", datetime.date(2026, 3, 4))
        self.assertEqual(new, "0.5.0")
        self.assertEqual((self.repo / "VERSION").read_text(encoding="utf-8"), "0.5.0\n")
        changelog = (self.repo / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [Unreleased]\n\n## [0.5.0] - 2026-03-04\n\n### New\n- Thing (#3)", changelog)
        self.assertEqual(bump.notes(changelog, "0.5.0"), "### New\n- Thing (#3)")
        lock = json.loads((self.repo / "web/package-lock.json").read_text(encoding="utf-8"))
        self.assertEqual((lock["version"], lock["packages"][""]["version"]), ("0.5.0", "0.5.0"))
        self.assertEqual(lock["packages"]["node_modules/x"]["version"], "0.4.1")
        self.assertIn('"dependencies": {"x": "1.0.0"}', (self.repo / "web/package.json").read_text(encoding="utf-8"))
        self.assertEqual(bump.check(self.repo), [])

    def test_unreleased_vuota(self):
        bump.bump(self.repo, "patch")
        with self.assertRaises(SystemExit):
            bump.bump(self.repo, "patch")

    def test_controlla_vede_le_differenze(self):
        (self.repo / "VERSION").write_text("0.4.2\n", encoding="utf-8")
        errors = bump.check(self.repo)
        self.assertIn("web/package.json: versione 0.4.1, in VERSION c'è 0.4.2", errors)
        self.assertIn("In CHANGELOG.md manca la sezione ## [0.4.2]", errors)

    def test_main_note(self):
        cwd = os.getcwd()
        os.chdir(self.repo)
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(bump.main(["bump.py", "note", "v0.4.1"]), 0)
        finally:
            os.chdir(cwd)
        self.assertEqual(out.getvalue(), "### Fixed\n- Bug (#2)\n")


class LingueTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text="x"):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_una_lingua_sola_si_salta(self):
        self.write("README.md")
        self.write("docs/installazione.md")
        self.assertIsNone(lingue.check(self.repo))

    def test_due_lingue_allineate(self):
        self.write("README.md", "[Italiano](README.it.md)")
        self.write("README.it.md", "[English](README.md)")
        for lang in ("en", "it"):
            self.write(f"docs/{lang}/README.md")
            self.write(f"docs/{lang}/usage.md")
        self.assertEqual(lingue.check(self.repo), [])

    def test_pagine_e_link_mancanti(self):
        self.write("README.md", "niente link")
        self.write("README.it.md", "[English](README.md)")
        self.write("docs/en/usage.md")
        self.write("docs/it/uso.md")
        errors = lingue.check(self.repo)
        self.assertIn("README.md non ha il link a README.it.md", errors)
        self.assertIn("docs/en/usage.md non ha la versione in docs/it/", errors)
        self.assertIn("docs/it/uso.md non ha la versione in docs/en/", errors)


if __name__ == "__main__":
    unittest.main()


revisione = load("revisione", HERE / "revisione.py")


class RevisioneTest(unittest.TestCase):
    """La revisione trimestrale (#12), con i registri finti: nessuna rete."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        p = self.repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def test_major_npm_e_pip(self):
        self.write("web/package.json", json.dumps({"dependencies": {"react": "^18.2.0", "zod": "^3.1.0"}, "devDependencies": {"vite": "workspace:*"}}))
        self.write("node_modules/x/package.json", json.dumps({"dependencies": {"ignorato": "1.0.0"}}))
        self.write("backend/requirements.txt", "fastapi==0.110.0\ncryptography>=41.0\n# commento\n")
        cache = {
            "https://registry.npmjs.org/react": {"dist-tags": {"latest": "19.1.0"}},
            "https://registry.npmjs.org/zod": {"dist-tags": {"latest": "4.0.0-beta.1"}, "versions": {"3.9.0": {}, "4.0.0-beta.1": {}}},
            "https://pypi.org/pypi/fastapi/json": {"info": {"version": "0.115.0"}},
            "https://pypi.org/pypi/cryptography/json": {"info": {"version": "44.0.0"}},
        }
        found = {(m.nome, m.ultima) for m in revisione.majors(self.repo, cache)}
        # react 18 → 19 e cryptography 41 → 44 sì; zod (solo una beta della 4), fastapi (0.x) no
        self.assertEqual(found, {("react", "19.1.0"), ("cryptography", "44.0.0")})

    def test_runtime_vicini_alla_fine(self):
        self.write("Dockerfile", "FROM node:20-alpine3.19 AS build\nFROM python:3.13-slim\n")
        self.write(".github/workflows/ci.yml", "      - uses: actions/setup-go@v5\n        with:\n          go-version: '1.24'\n")
        oggi = datetime.date(2026, 12, 3)
        cache = {
            "https://endoflife.date/api/nodejs.json": [{"cycle": "26", "eol": "2029-04-30"}, {"cycle": "20", "eol": "2026-04-30"}],
            "https://endoflife.date/api/alpine.json": [{"cycle": "3.24", "eol": "2028-05-01"}, {"cycle": "3.19", "eol": "2025-11-01"}],
            "https://endoflife.date/api/python.json": [{"cycle": "3.14", "eol": "2030-10-31"}, {"cycle": "3.13", "eol": "2029-10-31"}],
            "https://endoflife.date/api/go.json": [{"cycle": "1.26", "eol": False}, {"cycle": "1.24", "eol": "2027-02-11"}],
        }
        found = {(r.prodotto, r.ciclo) for r in revisione.runtimes(self.repo, cache, oggi)}
        # Node 20 e Alpine 3.19 già finiti, Go 1.24 entro 6 mesi; Python 3.13 no
        self.assertEqual(found, {("nodejs", "20"), ("alpine", "3.19"), ("go", "1.24")})

    def test_major_dal_titolo_e_trimestre(self):
        self.assertTrue(revisione.is_major_bump("Bump next from 14.2.35 to 16.4.6 in /frontend"))
        self.assertFalse(revisione.is_major_bump("Bump alpine from 3.22 to 3.24 in the docker group"))
        self.assertFalse(revisione.is_major_bump("Bump the npm group with 18 updates"))
        self.assertEqual(revisione.trimestre(datetime.date(2027, 4, 1)), "2027 T2")

    def test_niente_da_segnalare(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), unittest.mock.patch.object(revisione, "majors", return_value=[]), unittest.mock.patch.object(revisione, "runtimes", return_value=[]):
            self.assertEqual(revisione.main([str(self.repo), "--issue"]), 0)
        self.assertIn("Niente da segnalare", out.getvalue())
