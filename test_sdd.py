#!/usr/bin/env python3
"""Tests para sdd.py."""

import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import sdd


class SddTestCase(unittest.TestCase):
    """sdd.py opera sobre rutas relativas (Path.cwd()); cada test corre en su propio dir
    y con stdout silenciado (sdd.py imprime prompts/confirmaciones por diseno interactivo)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._prev_cwd = os.getcwd()
        os.chdir(self._tmp.name)
        self._stdout_patcher = contextlib.redirect_stdout(io.StringIO())
        self._stdout_patcher.__enter__()

    def tearDown(self):
        self._stdout_patcher.__exit__(None, None, None)
        os.chdir(self._prev_cwd)
        self._tmp.cleanup()


class TestHelpers(SddTestCase):
    def test_slugify_basic(self):
        self.assertEqual(sdd.slugify("Exportar Reporte CSV"), "exportar-reporte-csv")

    def test_slugify_strips_accents_and_punctuation(self):
        self.assertEqual(sdd.slugify("  ¿Qué onda?! "), "qu-onda")

    def test_slugify_empty_falls_back_to_feature(self):
        self.assertEqual(sdd.slugify("   "), "feature")

    def test_bulletize_formats_lines(self):
        self.assertEqual(sdd.bulletize("uno\n- dos\n* tres\n"), "- uno\n- dos\n- tres")

    def test_bulletize_empty_text_has_placeholder(self):
        self.assertEqual(sdd.bulletize(""), "- Pendiente de definir.")

    def test_numbered_items_strips_bullets(self):
        self.assertEqual(sdd.numbered_items("- uno\n* dos\ntres"), ["uno", "dos", "tres"])

    def test_numbered_items_empty_has_placeholder(self):
        self.assertEqual(sdd.numbered_items(""), ["Pendiente de definir"])


class TestReadSection(SddTestCase):
    def setUp(self):
        super().setUp()
        self.path = Path("doc.md")
        self.path.write_text(
            "# Titulo\n\n## Problema\n\nTexto del problema.\n\n## Objetivos\n\n- uno\n",
            encoding="utf-8",
        )

    def test_extracts_existing_section(self):
        self.assertEqual(sdd.read_section(self.path, "Problema"), "Texto del problema.")

    def test_missing_section_returns_empty(self):
        self.assertEqual(sdd.read_section(self.path, "Riesgos"), "")

    def test_missing_file_returns_empty(self):
        self.assertEqual(sdd.read_section(Path("no-existe.md"), "Problema"), "")


class TestWriteFile(SddTestCase):
    def test_creates_new_file(self):
        target = Path("out") / "doc.md"
        sdd.write_file(target, "contenido", force=False)
        self.assertEqual(target.read_text(encoding="utf-8"), "contenido\n")

    @patch("sdd.yes_no", return_value=False)
    def test_keeps_existing_file_without_force_if_user_declines(self, _mock_yes_no):
        target = Path("doc.md")
        target.write_text("original\n", encoding="utf-8")
        sdd.write_file(target, "nuevo", force=False)
        self.assertEqual(target.read_text(encoding="utf-8"), "original\n")

    @patch("sdd.yes_no", return_value=True)
    def test_overwrites_existing_file_without_force_if_user_confirms(self, mock_yes_no):
        target = Path("doc.md")
        target.write_text("original\n", encoding="utf-8")
        sdd.write_file(target, "nuevo", force=False)
        self.assertEqual(target.read_text(encoding="utf-8"), "nuevo\n")
        mock_yes_no.assert_called_once()

    def test_force_overwrites_without_asking(self):
        target = Path("doc.md")
        target.write_text("original\n", encoding="utf-8")
        with patch("sdd.yes_no") as mock_yes_no:
            sdd.write_file(target, "nuevo", force=True)
            mock_yes_no.assert_not_called()
        self.assertEqual(target.read_text(encoding="utf-8"), "nuevo\n")


class TestFeatureResolution(SddTestCase):
    def _make_feature_dir(self, number, slug):
        path = sdd.SPECS_DIR / f"{number:03d}-{slug}"
        path.mkdir(parents=True)
        return path

    def test_feature_dirs_empty_when_no_specs(self):
        self.assertEqual(sdd.feature_dirs(), [])

    def test_next_feature_number_starts_at_one(self):
        self.assertEqual(sdd.next_feature_number(), 1)

    def test_next_feature_number_increments(self):
        self._make_feature_dir(1, "primera")
        self._make_feature_dir(2, "segunda")
        self.assertEqual(sdd.next_feature_number(), 3)

    def test_resolve_feature_without_value_returns_last(self):
        self._make_feature_dir(1, "primera")
        self._make_feature_dir(2, "segunda")
        feature = sdd.resolve_feature(None)
        self.assertEqual(feature.number, 2)
        self.assertEqual(feature.slug, "segunda")

    def test_resolve_feature_by_number(self):
        self._make_feature_dir(1, "primera")
        self._make_feature_dir(2, "segunda")
        feature = sdd.resolve_feature("001")
        self.assertEqual(feature.slug, "primera")

    def test_resolve_feature_by_slug(self):
        self._make_feature_dir(1, "primera")
        feature = sdd.resolve_feature("primera")
        self.assertEqual(feature.number, 1)

    def test_resolve_feature_unknown_value_exits(self):
        self._make_feature_dir(1, "primera")
        with self.assertRaises(SystemExit):
            sdd.resolve_feature("no-existe")

    def test_resolve_feature_without_specs_exits(self):
        with self.assertRaises(SystemExit):
            sdd.resolve_feature(None)


class TestCommandSpecDuplicateNumber(SddTestCase):
    """Caso borde marcado por TESTING: --number repetido con un slug distinto."""

    @patch("builtins.input", side_effect=["Primera feature", "."] + ["."] * 9)
    def test_first_spec_with_number_one_succeeds(self, _mock_input):
        args = type("Args", (), {"number": 1, "force": False})()
        sdd.command_spec(args)
        self.assertTrue((sdd.SPECS_DIR / "001-primera-feature").exists())

    @patch("builtins.input", side_effect=["Primera feature", "."] + ["."] * 9)
    def test_duplicate_number_with_different_slug_is_rejected(self, _mock_input):
        args = type("Args", (), {"number": 1, "force": False})()
        sdd.command_spec(args)

        with patch("builtins.input", side_effect=["Otra feature", "."] + ["."] * 9):
            with self.assertRaises(SystemExit):
                sdd.command_spec(args)

        # La feature original no debe haberse tocado, y no debe haberse creado una segunda con el mismo numero.
        self.assertTrue((sdd.SPECS_DIR / "001-primera-feature").exists())
        self.assertFalse((sdd.SPECS_DIR / "001-otra-feature").exists())

    @patch("builtins.input", side_effect=["Primera feature", "."] + ["."] * 9)
    def test_same_number_with_same_slug_is_treated_as_overwrite(self, _mock_input):
        args = type("Args", (), {"number": 1, "force": True})()
        sdd.command_spec(args)
        with patch("builtins.input", side_effect=["Primera feature", "."] + ["."] * 9):
            sdd.command_spec(args)  # no debe lanzar SystemExit: mismo path, no colisiona consigo mismo.
        self.assertTrue((sdd.SPECS_DIR / "001-primera-feature").exists())


class TestCommandsSmoke(SddTestCase):
    """Smoke test de cada comando individual, con respuestas minimas via input() mockeado."""

    def test_init_generates_constitution(self):
        with patch("builtins.input", side_effect=["Proyecto Demo", ".", "", "", ""]):
            sdd.command_init(type("Args", (), {"force": False})())
        content = (sdd.ROOT_MEMORY / "constitution.md").read_text(encoding="utf-8")
        self.assertIn("Constitucion: Proyecto Demo", content)

    def test_spec_generates_spec_file(self):
        with patch("builtins.input", side_effect=["Feature X"] + ["."] * 10):
            sdd.command_spec(type("Args", (), {"number": None, "force": False})())
        feature = sdd.feature_dirs()[0]
        self.assertTrue((feature.path / "spec.md").exists())

    def test_plan_generates_plan_file(self):
        with patch("builtins.input", side_effect=["Feature X"] + ["."] * 10):
            sdd.command_spec(type("Args", (), {"number": None, "force": False})())
        with patch("builtins.input", side_effect=["."] * 6):
            sdd.command_plan(type("Args", (), {"feature": None, "force": False})())
        feature = sdd.feature_dirs()[0]
        self.assertTrue((feature.path / "plan.md").exists())

    def test_tasks_generates_tasks_file(self):
        with patch("builtins.input", side_effect=["Feature X"] + ["."] * 10):
            sdd.command_spec(type("Args", (), {"number": None, "force": False})())
        with patch("builtins.input", side_effect=["."]):
            sdd.command_tasks(type("Args", (), {"feature": None, "force": False})())
        feature = sdd.feature_dirs()[0]
        self.assertTrue((feature.path / "tasks.md").exists())

    def test_prompts_generates_three_files_without_input(self):
        with patch("builtins.input", side_effect=["Feature X"] + ["."] * 10):
            sdd.command_spec(type("Args", (), {"number": None, "force": False})())
        with patch("builtins.input") as mock_input:
            sdd.command_prompts(type("Args", (), {"feature": None, "force": False})())
            mock_input.assert_not_called()
        feature = sdd.feature_dirs()[0]
        for role in ("DEV", "TESTING", "SINGLE_DEVELOPER"):
            self.assertTrue((feature.path / "prompts" / f"{role}.txt").exists())


class TestCommandAllEndToEnd(SddTestCase):
    def test_all_generates_full_structure(self):
        responses = (
            ["Proyecto Demo", ".", "", "", ""]  # init
            + ["Feature X"] + ["."] * 10  # spec
            + ["."] * 6  # plan
            + ["."]  # tasks
        )
        with patch("builtins.input", side_effect=responses):
            sdd.command_all(type("Args", (), {"number": None, "force": False})())

        self.assertTrue((sdd.ROOT_MEMORY / "constitution.md").exists())
        feature = sdd.feature_dirs()[0]
        expected = [
            feature.path / "spec.md",
            feature.path / "plan.md",
            feature.path / "tasks.md",
            feature.path / "prompts" / "DEV.txt",
            feature.path / "prompts" / "TESTING.txt",
            feature.path / "prompts" / "SINGLE_DEVELOPER.txt",
        ]
        for path in expected:
            self.assertTrue(path.exists(), f"falta {path}")
            self.assertTrue(path.read_text(encoding="utf-8").strip(), f"{path} esta vacio")


if __name__ == "__main__":
    unittest.main()
