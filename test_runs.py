"""Abnahme von Einzelmodi, Gesamtlauf und Unterbrechungen ohne Hardwarezugriff."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from core import Demo, Session, Stop, atomic
import main
import runs


def plan(action,minutes=None,best=False):
    return main.plan_for(SimpleNamespace(action=action,minutes=minutes,best=best,
                                         clocks=None,cpu=90,gpu=85,wgp=None))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        self.path=Path(self.enterContext(tempfile.TemporaryDirectory()))/"demo.json"
        self.hw=Demo()

    def scan(self,action,**kw):
        cfg=plan(action,**kw)
        if action in ("all","full"):
            cfg["clocks"]=[1500]
        main.scan(self.path,self.hw,cfg)
        return json.loads(self.path.read_text())

    def test_reference_preserves_current_state(self):
        with patch.object(self.hw,"restore"),patch.object(self.hw,"clock") as clock,\
             patch.object(self.hw,"set") as switch:
            result=self.scan("reference")
            self.assertTrue(result["finished"])
            self.assertEqual(len(result["results"]),1)
            self.assertEqual(next(iter(result["results"].values()))["cu"],24)
            clock.assert_not_called()
            switch.assert_not_called()
        self.hw.original=[15,7,7,7]
        with self.assertRaisesRegex(Stop,"stock"):
            self.scan("reference")

    def test_only_full_result_unlocks_reuse(self):
        self.scan("quick")
        for action in ("undervolt","long"):
            with self.assertRaises(Stop):
                self.scan(action,best=action=="long")
        self.assertEqual(json.loads(self.path.read_text())["plan"]["mode"],"quick")

    def test_reuse_after_other_tests(self):
        best=self.scan("full")["best"]
        self.scan("reference")
        result=self.scan("long",minutes=45,best=True)
        row=next(iter(result["results"].values()))
        self.assertEqual((row["mask"],row["seconds"]),(best["mask"],2700))
        voltage=self.scan("undervolt")
        self.assertEqual(voltage["results"],{})
        self.assertEqual(voltage["best"],best)
        self.assertIn("curve",voltage)
        self.hw.info=dict(self.hw.info,kernel="changed")
        with self.assertRaises(Stop):
            self.scan("undervolt")

    def test_duration_bounds(self):
        for action,minutes in [("long",0),("long",1441),("all",14),("full",10)]:
            with self.assertRaises(Stop):
                plan(action,minutes)
        self.assertEqual(plan("long",1)["seconds"],60)

    def test_complete_order_and_duration(self):
        data=self.scan("all",minutes=30)
        self.assertEqual(next(iter(data["results"].values()))["phase"],"reference")
        self.assertTrue(data["scan_complete"])
        self.assertTrue(any(row["phase"]=="single" for row in data["results"].values()))
        last=list(data["probes"].values())[-1]
        self.assertEqual((last["phase"],last["seconds"]),("dynamic",1800))
        self.assertEqual(last["mask"],data["best"]["mask"])

    def test_resume_required_points(self):
        for phase in runs.MANDATORY:
            with self.subTest(phase=phase):
                real=self.hw.test
                def interrupt(row,seconds):
                    if row["phase"]==phase:
                        row.update(last_sample=dict(cpu=65,gpu=71,mhz=1499,mv=790),sample_time="test")
                        raise Stop("CRASH")
                    return real(row,seconds)
                with patch.object(self.hw,"test",side_effect=interrupt),self.assertRaises(Stop):
                    self.scan("all")
                saved=json.loads(self.path.read_text())
                self.assertFalse(saved["finished"])
                self.assertEqual(saved["active"]["phase"],phase)
                with patch.object(self.hw,"test",wraps=real) as observed:
                    resumed=Session(self.path,self.hw)
                    resumed.execute()
                    phases=[a.args[0]["phase"] for a in observed.call_args_list]
                self.assertEqual(phases[0],phase)
                self.assertNotIn("single",phases)
                self.assertEqual(phases.count(phase),1)
                self.assertTrue(resumed.data["finished"])
                event=runs.latest(self.path,resumed.data)
                self.assertEqual(event["last_sample"]["gpu"],71)
                self.assertIn("1499 MHz",main.details(event))

    def test_new_run_does_not_forget_incident(self):
        with patch.object(self.hw,"test",side_effect=Stop("TIMEOUT")),self.assertRaises(Stop):
            self.scan("reference")
        data=self.scan("reference")
        self.assertEqual(runs.latest(self.path,data)["reason"],"TIMEOUT")

    def test_no_fallback_to_nonatomic_write(self):
        self.path.write_bytes(b"old")
        with patch("core.os.replace",side_effect=PermissionError),patch("core.time.sleep"):
            with self.assertRaises(PermissionError):
                atomic(self.path,b"new")
        self.assertEqual(self.path.read_bytes(),b"old")


if __name__=="__main__":
    unittest.main()
