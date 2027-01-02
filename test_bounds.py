"""Prüft Menü 29–31, die Grenzen im Gesamtlauf und die Rückstellung ohne Gerät."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import bounds
import curve
import linux
import sentinel
import main
import processor
import supervisor
from core import Stop


class Limits(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory(dir=".")))
        self.file=self.root/"limits.json"
        self.path=self.root/"demo.json"
        self.enterContext(patch.object(bounds,"FILE",self.file))
        self.enterContext(patch.object(main,"DEMO",self.path))
        self.enterContext(patch.object(main,"DE",True))

    def test_edit_cancel_defaults(self):
        self.assertEqual(list(main.ACTIONS)[28:],["limits","limits-reset","reset-all"])
        self.assertEqual(bounds.read(),bounds.DEFAULTS)
        with patch("builtins.input",side_effect=["4","91","85","80","3300","1650","35","36","−30","25","JA"]):
            bounds.configure(False,main.tr)
        values=bounds.read()
        self.assertEqual(list(values.values()),[85,80,3300,1650,36,-30,25])
        with patch("builtins.input",side_effect=["2",""]),self.assertRaises(Stop):
            bounds.configure(False,main.tr)
        self.assertEqual(bounds.read(),values)
        self.file.write_text("{")
        with self.assertRaises(Stop):
            bounds.read()
        with patch("builtins.input",return_value="JA"):
            bounds.configure(True,main.tr)
        self.assertEqual(bounds.read(),bounds.DEFAULTS)

    def test_profiles_and_suite(self):
        for number,f,cu,scale,depth in [("1",1600,28,-10,0),("2",1700,32,-15,15),("3",1850,36,-20,20)]:
            expected=dict(cpu_temp=85,gpu_temp=80,cpu_mhz=3500,gpu_mhz=f,cu=cu,cpu_scale=scale,gpu_uv=depth)
            if number=="1":
                self.assertEqual(bounds.read(),expected)
            with patch.object(main,"DE",False),patch("builtins.input",side_effect=[number,"YES"]):
                bounds.configure(False,main.tr)
            self.assertEqual(bounds.read(),expected)
            with patch("sys.argv",["main.py","suite","--dry-run"]):
                main.main()
            data=json.loads(self.path.read_text("utf8"))
            cpu=json.loads(self.path.with_suffix(".cpu.json").read_text("utf8"))["result"]
            self.assertEqual(data["plan"]["bounds"],expected)
            self.assertEqual(data["plan"]["limits"],[85,80])
            self.assertEqual(data["plan"]["clocks"][-1],f)
            self.assertEqual(max(row["cu"] for row in data["results"].values()),cu)
            self.assertEqual(cpu["minimum"]["scale"],scale)
            self.assertEqual(cpu["reference"]["mhz"],3500)
            self.assertEqual(any(row["phase"]=="search" for row in data["probes"].values()),bool(depth))
        with patch("builtins.input",return_value="JA"):
            bounds.configure(True,main.tr)
        self.assertEqual(bounds.read(),bounds.PROFILES["1"])

    def test_existing_settings_and_cancel(self):
        old=dict(cpu_temp=90,gpu_temp=85,cpu_mhz=3600,gpu_mhz=2000,cu=40,cpu_scale=-50,gpu_uv=40)
        self.file.write_text(json.dumps(old))
        for choice in ("","0"):
            with patch("builtins.input",return_value=choice):
                bounds.configure(False,main.tr)
        with patch("builtins.input",return_value="5"),self.assertRaises(Stop):
            bounds.configure(False,main.tr)
        self.assertEqual(bounds.read(),old)
        with patch("builtins.input",side_effect=["3","JA"]):
            bounds.configure(False,main.tr)
        with patch("builtins.input",side_effect=["4","","","","","30","","","JA"]):
            bounds.configure(False,main.tr)
        self.assertEqual(bounds.read(),dict(bounds.PROFILES["3"],cu=30))
        self.assertEqual(bounds.PROFILES["3"]["cu"],36)

    def test_invalid(self):
        for key,value in dict(cpu_temp=91,gpu_temp=True,cu=37,cpu_scale=-2,
                              gpu_uv=41,cpu_mhz=3450,gpu_mhz=2001).items():
            with self.subTest(key=key),self.assertRaises(Stop):
                bounds.validate(dict(bounds.DEFAULTS,**{key:value}))
        for cmd in list(main.ACTIONS)[28:]:
            with patch("sys.argv",["main.py",cmd,"--dry-run"]),self.assertRaises(Stop):
                main.main()
        self.assertFalse(self.file.exists())

    def test_suite(self):
        for cu,f,depth in [(24,1500,0),(26,1650,15),(36,1850,25)]:
            settings=dict(bounds.DEFAULTS,cpu_temp=85,gpu_temp=80,cpu_mhz=3300,
                          gpu_mhz=f,cu=cu,cpu_scale=-9,gpu_uv=depth)
            self.file.write_text(json.dumps(settings))
            with patch("sys.argv",["main.py","suite","--dry-run","--gpu","77"]):
                main.main()
            data=json.loads(self.path.read_text("utf8"))
            cpu=json.loads(self.path.with_suffix(".cpu.json").read_text("utf8"))["result"]
            self.assertEqual(cpu["reference"]["mhz"],3300)
            self.assertEqual(cpu["minimum"]["scale"],-9)
            self.assertEqual(cpu["daily"]["scale"],-7)
            self.assertTrue(data["finished"])
            self.assertEqual(data["plan"]["limits"],[85,77])
            self.assertEqual(data["plan"]["clocks"][-1],f)
            self.assertEqual(max(r["cu"] for r in data["results"].values()),cu)
            for row in [*data["results"].values(),*data["probes"].values()]:
                self.assertLessEqual(row["mhz"],f)
                self.assertLessEqual(24+2*len(row["extra"]),cu)
                if "mv" in row:
                    self.assertLessEqual(curve.baseline(curve.SIM_CONFIG,row["mhz"])-row["mv"],depth)
            self.assertEqual(any(r["phase"]=="search" for r in data["probes"].values()),bool(depth))

    def test_cli_and_old_profile(self):
        self.file.write_text(json.dumps(dict(bounds.DEFAULTS,gpu_mhz=1600,cu=24)))
        for args in (["full","--clocks","1500,1700"],["single","0.0.3"]):
            with patch("sys.argv",["main.py",*args,"--dry-run"]),self.assertRaises(Stop):
                main.main()
        with patch("sys.argv",["main.py","full","--dry-run"]):
            main.main()
        self.file.write_text(json.dumps(bounds.DEFAULTS))
        with patch("sys.argv",["main.py","long","--best","--dry-run"]),self.assertRaises(Stop):
            main.main()

    def test_oc_requires_explicit_request(self):
        def probe(f,s,phase,duration):
            return dict(mhz=f,scale=s,vid=1180+s*5)
        for oc,expected in [(False,3500),(True,3550)]:
            result=processor.search(dict(scale=0),oc,probe,bounds=dict(cpu_mhz=3550))
            self.assertEqual(result["peak"]["mhz"],expected)

    def test_live_cpu_clock(self):
        board=Mock(plan=dict(bounds=dict(cpu_mhz=3300)))
        chip=processor.Processor(board,{},Mock())
        chip.cores=[0,2,4,6]
        read=chip.smu.q3_0x43_get_core_freq
        read.side_effect=[800,3300,1200,3200]
        chip.check_live_clock(3300)
        read.side_effect=[800,3300,3301,3200]
        with self.assertRaisesRegex(Stop,"CPU 4 / 3301"):
            chip.check_live_clock(3300)

    def test_cpufreq_rollback(self):
        board=Mock(plan=dict(bounds=dict(cpu_mhz=3300)))
        with patch("processor.Cap") as factory:
            cap=factory.return_value
            with self.assertRaises(KeyboardInterrupt):
                with supervisor.standard_clocks(board,{},None):
                    self.assertIs(board.cpu_cap,cap)
                    raise KeyboardInterrupt
            cap.set.assert_called_once_with(3300)
            cap.restore.assert_called_once()
            cap.set.side_effect=Stop("CPUFreq unavailable")
            with self.assertRaises(Stop):
                with supervisor.standard_clocks(board,{},None):
                    self.fail("unsupported cap")

    def test_stop_preserves_orphan_markers(self):
        for module,keys in ((linux,("UNIT","COPY","MARK")),(sentinel,("CURVE_UNIT","RECOVERY_UNIT"))):
            for key in keys:
                self.enterContext(patch.object(module,key,self.root/key))
        self.enterContext(patch.object(linux,"ROOT",self.root))
        self.enterContext(patch.object(linux,"run"))
        for orphan in (False,True):
            for unit in (linux.UNIT,sentinel.CURVE_UNIT,sentinel.RECOVERY_UNIT):
                unit.write_text("# BC250-CU-AUTOTEST")
            markers=[linux.MARK,self.root/"curve-pending"]
            if orphan:
                for marker in markers:
                    marker.touch()
            linux.uninstall()
            sentinel.remove_curve_watch()
            for marker in markers:
                self.assertEqual(marker.exists(),orphan)

    def test_undo_handover(self):
        hw,monitor,board=Mock(),Mock(),Mock()
        monitor.PENDING.exists.return_value=False
        monitor.FAULT.exists.return_value=False
        events=[]
        monitor.stop_curve_watch.side_effect=lambda:events.append("stop")
        monitor.remove_curve_watch.side_effect=lambda:events.append("remove")
        def change(board,original,undo,prepare):
            self.assertTrue(undo)
            prepare()
            events.append("restore")
        hw.replace_curve.side_effect=change
        hw.CONFIG.read_bytes.return_value=b"old"
        with patch("baseline.active_tt",return_value=b"old"):
            main.undo_tt(hw,monitor,board,b"old")
        self.assertEqual(events,["stop","restore","remove"])
        monitor.finish.assert_called_once()
        with patch("baseline.active_tt",return_value=b"wrong"),self.assertRaises(Stop):
            main.undo_tt(hw,monitor,board,b"old")
        monitor.block.assert_called_once()
        monitor.remove_curve_watch.assert_called_once()
        monitor.finish.assert_called_once()

    def test_reset(self):
        hw,monitor,boot=Mock(ROOT=self.root),Mock(),Mock()
        hw.active.return_value=False
        for obj,names in [(hw,"UNIT OVERRIDE TEMP FIXED MARK"),(monitor,"CURVE_UNIT RECOVERY_UNIT")]:
            for key in names.split():
                setattr(obj,key,self.root/key)
        hw.Board.return_value.boot=[]
        hw.UNIT.touch()
        hw.read.return_value="foreign"
        with self.assertRaises(Stop):
            main.reset_all(hw,monitor,boot)
        hw.uninstall.assert_not_called()
        hw.read.return_value="# BC250-CU-AUTOTEST"
        hw.MARK.touch()
        hw.TEMP.touch()
        with self.assertRaises(Stop):
            main.reset_all(hw,monitor,boot)
        hw.uninstall.assert_called_once_with()
        hw.reset_clock.assert_called_once()
        boot.removed.assert_not_called()
        hw.MARK.unlink()
        main.reset_all(hw,monitor,boot)
        boot.removed.assert_called_once()
        self.assertFalse(self.file.exists())
