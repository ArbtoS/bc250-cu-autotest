"""Startprofil und SIMD-Messungen ohne Root-Rechte, Hardware und laufendes systemd prüfen."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import linux
from linux import Board as RealBoard
import main
import processor
import sentinel
import suiteboot as boot
import supervisor
import wavecheck as wave
from core import Stop, VERSION
from runs import save_json


class WaveTests(unittest.TestCase):
    def test_wave_identity(self):
        words=[]
        for i in range(4):
            pos=(1<<18)|(1<<16)|(4<<10)|(i<<8)
            words.extend([pos,wave.golden(i,37,pos),pos])
        words[4]^=1
        words[-1]^=1<<8
        data=wave.analyse(words,37)
        self.assertEqual(data["errors"],{"1.1.4.1":1})
        self.assertEqual(data["changed"],1)
        self.assertNotIn("1.1.4.3",data["hits"])

    def test_coverage(self):
        hits={f"{se}.{sa}.{w}.{s}":1000 for se in range(2) for sa in range(2)
              for w in range(3) for s in range(4)}
        hits["0.0.0.0"]+=wave.COUNT-sum(hits.values())
        data=dict(hits=hits,changed=0,errors={})
        self.assertTrue(wave.coverage(data,[7]*4))
        self.assertFalse(wave.coverage(data,[15,7,7,7]))
        board=RealBoard.__new__(RealBoard)
        board.child=Mock(return_value=json.dumps(data))
        self.assertEqual(board.wave_check({"mask":[7]*4},None,[]),0)
        board.child.return_value=json.dumps(dict(unavailable="HIP/HIPRTC"))
        with self.assertRaisesRegex(Stop,"lost"):
            board.wave_check({},None,[])
        board.child.return_value=json.dumps(data)
        with self.assertRaisesRegex(Stop,"coverage"):
            board.wave_check({"mask":[15,7,7,7]},None,[])
        board.child.return_value=json.dumps(dict(data,errors={"0.0.1.1":1}))
        self.assertEqual(board.wave_check({"mask":[7]*4},None,[]),1)

    def test_absent(self):
        with patch.object(wave,"library",return_value=None):
            self.assertIn("unavailable",wave.measure())


class BootTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.tmp=Path(self.enterContext(tempfile.TemporaryDirectory(dir=".")))
        for module,names in ((boot,("FOLDER","STATUS","STATE","UNIT","DISABLED")),
                             (linux,("UNIT","MARK","OVERRIDE","TEMP","FIXED")),
                             (sentinel,("PENDING","FAULT","CURVE_UNIT","RECOVERY_UNIT"))):
            for name in names:
                self.enterContext(patch.object(module,name,self.tmp/getattr(module,name).name))
        self.enterContext(patch.object(boot,"CONFIG",boot.FOLDER/"approved.json"))
        self.enterContext(patch.object(linux,"ROOT",self.tmp))
        self.enterContext(patch.object(linux,"active",return_value=False))
        self.cmd=self.enterContext(patch.object(linux,"run",return_value="inactive"))
        self.enterContext(patch.dict("os.environ",{}))
        boot.FOLDER.mkdir()
        self.enterContext(patch.object(boot,"private_folder"))
        self.base=dict(profile="stock",mhz=3500,scale=0)
        self.board=Mock()
        self.board.user.pw_uid=1000
        self.board.user.pw_name="desktop"
        self.enterContext(patch.object(linux,"Board",return_value=self.board))
        self.enterContext(patch.object(processor,"origin",return_value=self.base))
        self.enterContext(patch.object(processor,"library",return_value=None))
        self.enterContext(patch.object(boot.os,"access",return_value=True))
        self.check=self.enterContext(patch.object(boot,"verify",return_value={"action":"suite"}))
        self.enterContext(patch.object(boot.baseline,"backup"))
        self.enterContext(patch.object(supervisor,"show"))
        self.live=self.enterContext(patch.object(supervisor,"run_cpu"))
        self.ctx=self.enterContext(patch.object(supervisor,"standards"))
        self.enterContext(patch("builtins.input",return_value="STOCK"))
        save_json(boot.STATE,dict(plan=dict(limits=[82,77])))
        for n in boot.REPORTS[1:]:
            (self.tmp/n).write_bytes(b"proof")

    def install(self):
        self.cmd.return_value="enabled"
        boot.install(Mock(),True)
        self.cmd.return_value="inactive"

    def test_choice_after_suite(self):
        for answer in ("","0","25","27"):
            with patch("builtins.input",return_value=answer),patch.object(boot,"install") as install, \
                    patch.object(supervisor,"validated_live"),patch.object(main,"DE",True):
                self.live.reset_mock()
                main.after_suite(self.board,boot.STATE,(self.base,None))
                if answer=="27":
                    install.assert_called_once_with(main.confirm,True)
                else:
                    install.assert_not_called()
                self.assertEqual(self.live.called,answer=="25")

    def test_startup_warning_before_enable(self):
        for de,word in ((True,"WARNUNG"),(False,"WARNING")):
            output=io.StringIO()
            with contextlib.redirect_stdout(output),patch.object(main,"DE",de), \
                    patch("builtins.input",side_effect=["STOCK",""]),self.assertRaises(Stop):
                boot.install(main.confirm,de)
            self.assertIn(word,output.getvalue())
            self.assertIn("systemd.mask="+boot.UNIT.name,output.getvalue())
            self.assertFalse(boot.UNIT.exists())
            self.assertFalse(boot.CONFIG.exists())
            self.cmd.assert_not_called()

    def test_install_boot_remove(self):
        self.install()
        self.assertIn("Restart=no",boot.UNIT.read_text())
        self.assertFalse(boot.DISABLED.exists())
        self.assertFalse(self.live.called)
        self.assertEqual(boot.plan()["limits"],[82,77])
        boot.boot()
        self.assertEqual(self.live.call_args.args[1],"cpu-live")
        self.ctx.assert_called_once()
        boot.disable()
        boot.removed()
        self.assertFalse(boot.installed())
        self.assertTrue(boot.DISABLED.exists())
        boot.boot()
        self.assertEqual(self.live.call_count,1)

    def test_disabled_during_check(self):
        self.install()
        self.check.side_effect=lambda *_:boot.DISABLED.touch()
        boot.boot()
        self.ctx.assert_not_called()
        self.live.assert_not_called()

    def test_report_and_code(self):
        self.install()
        for p in (boot.STATE,self.tmp/"processor.json",boot.FOLDER/"processor.py",boot.UNIT):
            before=p.read_bytes()
            p.write_bytes(before+b" ")
            with self.assertRaises(Stop):
                boot.boot()
            p.write_bytes(before)
        self.live.assert_not_called()

    def test_failed_install(self):
        self.cmd.side_effect=["",Stop("enable"),"","inactive",""]
        with self.assertRaisesRegex(Stop,"enable"):
            boot.install(Mock(),False)
        self.assertFalse(boot.installed())
        self.assertTrue(boot.DISABLED.exists())

    def test_unapproved_stock(self):
        with patch("builtins.input",return_value="YES"),self.assertRaises(Stop):
            boot.install(Mock(),False)
        self.assertFalse(boot.installed())

    def test_pending_or_fault(self):
        self.install()
        for marker in (sentinel.PENDING,sentinel.FAULT,linux.MARK,sentinel.CURVE_UNIT):
            marker.touch()
            with self.assertRaises(Stop):
                boot.boot()
            marker.unlink()
        self.live.assert_not_called()
        sentinel.PENDING.touch()
        boot.disable()
        with self.assertRaises(Stop):
            boot.removed()
        self.assertTrue(sentinel.PENDING.exists())

    def test_foreign_unit(self):
        boot.UNIT.write_text("foreign")
        with self.assertRaises(Stop):
            boot.disable()
        self.cmd.assert_not_called()
        self.assertTrue(boot.installed())

    def test_shutdown_keeps_recovery_marker(self):
        board=RealBoard.__new__(RealBoard)
        board.boot_service=board.changed=True
        board.watch=board.dirty=None
        board.raw=b"stock"
        linux.TEMP.write_bytes(b"draft")
        linux.OVERRIDE.touch()
        with patch("linux.tt_stopping",return_value=True),patch("linux.CONFIG") as cfg:
            cfg.read_bytes.return_value=board.raw
            board.restore()
        self.assertTrue(board.tt_shutdown)
        self.assertFalse(linux.OVERRIDE.exists())
        self.assertTrue(linux.TEMP.exists())
        with self.assertRaises(Stop):
            boot.removed()

    def test_recover_status(self):
        save_json(boot.STATUS,dict(start="test",status="TT_STOP_PENDING"))
        with patch("linux.CONFIG") as cfg,patch("baseline.active_tt",return_value=b"stock"):
            cfg.read_bytes.return_value=b"other"
            with self.assertRaises(Stop):
                boot.recovered()
            self.assertEqual(json.loads(boot.STATUS.read_text())["status"],"TT_STOP_PENDING")
            cfg.read_bytes.return_value=b"stock"
            boot.recovered()
            self.assertEqual(json.loads(boot.STATUS.read_text())["status"],"DISABLED")

    def test_shutdown_only(self):
        self.cmd.side_effect=["running","stopping","4 other.service stop waiting",
                              "stopping",f"3 {linux.TT}.service stop waiting"]
        self.assertFalse(linux.tt_stopping())
        self.assertFalse(linux.tt_stopping())
        self.assertTrue(linux.tt_stopping())

    def test_disabled_start_and_changed_profile(self):
        self.install()
        with patch.object(processor,"origin",return_value=dict(self.base,scale=-5)),self.assertRaises(Stop):
            boot.boot()
        self.board.user.pw_uid=999
        with self.assertRaises(Stop):
            boot.boot()
        self.live.assert_not_called()

    def test_early_shutdown(self):
        self.install()
        def terminate(*_):
            boot.request_stop()
            self.board.cancel_live()
        with patch.object(boot,"stopping",False):
            self.live.side_effect=terminate
            boot.boot()
            self.assertIsNone(self.board.cancel_live)
            self.assertTrue(boot.stopping)
        with patch.object(boot,"stopping",False):
            def unclean(*args):
                sentinel.PENDING.touch()
                terminate()
            self.live.side_effect=unclean
            with self.assertRaises(KeyboardInterrupt):
                boot.boot()

    def test_service_order(self):
        unit=boot.unit_text("bc250-smu-oc.service")
        for key in ("After","Wants"):
            self.assertIn(f"{key}={linux.TT}.service bc250-smu-oc.service",unit)
        with self.assertRaises(Stop):
            boot.unit_text("x.service\nExecStart=unsafe")

    def test_menu(self):
        self.assertEqual(list(main.ACTIONS)[26:28],["suite-install","suite-remove"])
        for action in list(main.ACTIONS)[26:28]:
            with patch("sys.argv",["main.py",action,"--dry-run"]),self.assertRaises(Stop):
                main.main()
