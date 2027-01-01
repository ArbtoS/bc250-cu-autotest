"""Regressionstests ohne Gerätezugriff, einschließlich harter Unterbrechung."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import Demo, Session, Stop, hidden, mask, credible
from linux import profile, parse_registers, verify
from main import report
import tomllib


class Tests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path=Path(directory.name)/"state.json"
        self.hw=Demo()
        self.plan=dict(clocks=[1500], mode="quick", limits=[90,85])
        self.session=Session(self.path,self.hw,self.plan)
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def test_combinations(self):
        self.session.execute()
        best=self.session.data["best"]
        self.assertEqual(best["cu"],38)
        self.assertEqual(best["phase"],"soak")
        self.assertEqual(self.hw.current,self.hw.base)
        self.assertIn("SIMULATION",report(self.session.data))
        self.assertEqual(len([r for r in self.session.rows.values() if r["phase"]=="control"]),7)

    def test_higher_stage_quarantine(self):
        self.plan["clocks"]=[1500,1700]
        self.session.data["active"]=dict(phase="single",key="1500/single/0.0.3",extra=["0.0.3"],mhz=1500)
        self.session.execute()
        self.assertNotIn("1700/single/0.0.3",self.session.rows)
        self.assertNotIn("0.0.3",self.session.data["best"]["extra"])

    def test_bad_reference(self):
        with patch.object(self.hw,"test",return_value=dict(errors=1)):
            with self.assertRaises(Stop):
                self.session.execute()
        self.assertEqual(list(self.session.rows),["1500/reference/"])
        self.assertEqual(self.session.rows["1500/reference/"]["status"],"FAIL")

    def test_fail_safe(self):
        for status in ("TIMEOUT","THERMAL","CRASH","sensor"):
            scan=Session(self.path,self.hw,self.plan)
            with patch.object(self.hw,"test",side_effect=[dict(errors=0,rate=120,mad=0),Stop(status)]):
                with self.assertRaises(Stop):
                    scan.execute()
            self.assertEqual(self.hw.current,self.hw.base)
            self.assertEqual(scan.rows["1500/single/0.0.3"]["status"],status if status!="sensor" else "SUSPECT")
            self.assertFalse(scan.data["finished"])
            self.assertIsNone(scan.data["best"])

    def test_crash_resume(self):
        self.session.minimum=1
        self.session.trial("reference",1500,[])
        key="1500/single/0.0.3"
        self.session.data["active"]=dict(phase="single",key=key,extra=["0.0.3"],mhz=1500)
        self.session.save()
        resumed=Session(self.path,self.hw)
        with patch.object(self.hw,"test",wraps=self.hw.test) as test:
            resumed.execute()
            self.assertFalse(any(c.args[0]["phase"]=="reference" for c in test.call_args_list))
        self.assertEqual(resumed.rows[key]["status"],"SUSPECT")
        self.assertNotIn("0.0.3",resumed.data["best"]["extra"])

    def test_readback(self):
        with patch.object(self.hw,"check",side_effect=Stop("SPI")):
            with self.assertRaises(Stop):
                self.session.execute()
        self.assertFalse(json.loads(self.path.read_text())["finished"])
        self.assertEqual(self.hw.current,self.hw.base)

    def test_map(self):
        self.assertEqual(mask(self.hw.base,hidden(self.hw.base)),[31]*4)
        raw="7,7,7,7\n"+"0x07\n"*9
        self.assertEqual(parse_registers(raw)[0],[7]*4)
        with self.assertRaises(Stop):
            parse_registers(raw[2:])

    def test_load(self):
        self.assertFalse(credible(dict(rate=100,mad=1),dict(rate=104,mad=1),1))
        self.assertTrue(credible(dict(rate=100,mad=0),dict(rate=107,mad=0),1))

    def test_toml(self):
        raw="[temperature]\nthrottling=85\n"+ "".join(
            f"[[safe-points]]\nfrequency={f}\nvoltage={v}\n" for f,v in [(500,700),(1600,800),(2000,950)])
        data=tomllib.loads(profile(raw,1500).decode())
        self.assertEqual(data["safe-points"][-1],dict(frequency=1500,voltage=800))
        self.assertEqual(data["temperature"]["throttling"],85)
        with self.assertRaises(Stop):
            profile(raw,2050)

    def test_vulkan(self):
        for label in ("pixels","elements"):
            self.assertEqual(verify(f"device=AMD\nsummary {label}=16 passes=4 errors=1 int_errors=1 fp_errors=0"),1)
        for text in ("TIMEOUT","device=AMD",""):
            with self.assertRaises(Stop):
                verify(text)

    def test_preflight_does_not_restore_untouched_registers(self):
        from linux import Board
        board=Board.__new__(Board)
        board.changed=board.dirty=False
        with patch.object(board,"bridge") as bridge:
            board.restore()
            bridge.assert_not_called()

    def test_rollback_failure(self):
        with patch.object(self.hw,"restore",side_effect=Stop("RLC")):
            with self.assertRaises(Stop):
                self.session.execute()
        self.assertTrue(self.session.data["rollback_pending"])
        self.assertFalse(self.session.data["finished"])


if __name__=="__main__":
    unittest.main()
