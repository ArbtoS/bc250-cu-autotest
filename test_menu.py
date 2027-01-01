"""Prüft die Menüschleife und getrennte Aktionsaufrufe ohne Hardwarezugriff."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import main


class MenuTests(unittest.TestCase):
    def invoke(self, keys, *options):
        """Startet das echte Programm mit getrennten Simulationsdateien."""
        with tempfile.TemporaryDirectory(dir=".") as folder:
            return subprocess.run(
                [sys.executable, "-B", str(Path(main.__file__).resolve()), *options],
                cwd=folder, input=keys, text=True, capture_output=True,
                errors="replace", timeout=30, check=True,
            )

    def test_repeat_and_exit(self):
        for lang, prompt in (("de", "0  Beenden"), ("en", "0  Exit")):
            with self.subTest(lang=lang):
                result = self.invoke("21\n21\n0\n21\n", "--lang", lang)
                self.assertEqual(result.stdout.count(prompt), 3)
                self.assertEqual(result.stdout.count("SE.SH / WGP"), 2)
                self.assertFalse(result.stderr, result.stderr)

    def test_invalid_input_and_eof(self):
        result = self.invoke("99\n\n7\n3\n8\nx\n", "--lang", "en")
        self.assertEqual(result.stdout.count("0  Exit"), 5)
        self.assertEqual(result.stdout.count("Invalid selection"), 2)
        self.assertIn("Enter whole minutes", result.stderr)

    def test_selection_isolation_after_failure(self):
        # Auch nach Fehlern keine Dauer oder Maskenauswahl an die nächste Aktion vererben.
        keys = ["7", "2", "60", "8", "", "2", "0"]
        with patch.object(sys, "argv", ["main.py", "--cpu", "80"]), \
                patch("builtins.input", side_effect=keys), \
                patch.object(main, "run_selection", side_effect=[1, 0, 0]) as run, \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            main.main()
        commands = [call.args[0][5:] for call in run.call_args_list]
        self.assertEqual(commands, [
            ["long", "--cpu", "80", "--best", "--minutes", "60"],
            ["all", "--cpu", "80", "--minutes", "15"],
            ["sensors", "--cpu", "80"],
        ])

    def test_direct_command_runs_once(self):
        result = self.invoke("21\n", "demo", "--lang", "en")
        self.assertEqual(result.stdout.count("SE.SH / WGP"), 1)
        self.assertNotIn("0  Exit", result.stdout)
