"""Lüfterabgleich ohne reale Dienste und ohne Änderungen an der Lüfterkurve prüfen."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import unittest
from unittest.mock import patch, Mock
import cooling
import linux
from core import Stop


class CoolingTests(unittest.TestCase):
    def test_absent(self):
        result=Mock(stdout="LoadState=not-found\nActiveState=inactive\n",returncode=4)
        with patch("cooling.subprocess.run",return_value=result):
            self.assertIsNone(cooling.optional_service())
        self.assertEqual(cooling.boot_dependencies(None),"")

    def test_failed_service(self):
        for state in ("failed","inactive","activating"):
            with patch("cooling.service_info",return_value=dict(ActiveState=state,UnitFileState="enabled")):
                with self.assertRaises(Stop):
                    cooling.optional_service()

    def test_existing(self):
        with patch("cooling.service_info",return_value=dict(ActiveState="active")):
            unit=cooling.optional_service()
        self.assertEqual(unit,cooling.CANDIDATE)
        self.assertIn("Requisite="+unit,cooling.boot_dependencies(unit))
        self.assertNotIn("Requires=",cooling.boot_dependencies(unit))
        with patch("cooling.service_info",return_value=dict(ActiveState="inactive",UnitFileState="disabled")):
            self.assertIsNone(cooling.optional_service())

    def test_fail_closed(self):
        with patch("cooling.subprocess.run",return_value=Mock(stdout="",returncode=1)):
            with self.assertRaises(Stop):
                cooling.optional_service()
        with self.assertRaises(Stop):
            cooling.service_info("--bad.service")

    def test_guard(self):
        board=linux.Board.__new__(linux.Board)
        board.fixed=None
        board.watch=None
        board.sample=Mock()
        board.fan_unit=None
        with patch("linux.run",return_value="active"),patch("linux.active",return_value=False):
            board.guard()
            board.sample.assert_called_once()
            board.fan_unit=cooling.CANDIDATE
            with self.assertRaises(Stop):
                board.guard()

    def test_script_is_not_proof(self):
        self.assertEqual(cooling.extract("Tctl amdgpu temp1_input /unrelated"),
                         ["amdgpu","tctl","temp1_input"])
        info=dict(ActiveState="active",MainPID="42")
        cpu,gpu=Path("cpu").resolve(),Path("gpu").resolve()
        output=io.StringIO()
        with patch("cooling.service_info",return_value=info),patch("cooling.hints",return_value=["edge"]),\
             patch("cooling.observed",return_value={cpu}),redirect_stdout(output):
            cooling.compare(cpu,gpu,cooling.CANDIDATE,True)
        self.assertIn("CPU Tctl identischer offener Kanal",output.getvalue())
        self.assertIn("GPU edge offen",output.getvalue())

    def test_restarted(self):
        info=dict(ActiveState="active",MainPID="42")
        with patch("cooling.service_info",side_effect=[info,{}]),patch("cooling.hints",return_value=[]),\
             patch("cooling.observed",return_value=set()),redirect_stdout(io.StringIO()):
            with self.assertRaises(Stop):
                cooling.compare(Path("cpu"),Path("gpu"),cooling.CANDIDATE,False)
