"""Fehlerfenster der Beta 0.51 ohne SMU, echte Dienstaufrufe oder Lastprozesse prüfen."""
import contextlib
import hashlib
import io
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

import linux
import processor
import safety
import sentinel
import supervisor
from core import Stop
from test_curve import Sensors


class Protection(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.folder=Path(self.enterContext(tempfile.TemporaryDirectory(dir=".")))
        b=self.board=Sensors()
        b.watch=safety.Watch(b)
        b.cursor=Mock(return_value="cursor")
        b.user=SimpleNamespace(pw_uid=1000,pw_gid=1000,pw_name="demo",pw_dir="/")
        self.chip=processor.Processor(b,dict(scale=-18,profile="known"),Mock())
        self.enterContext(patch("linux.os.getgrouplist",return_value=[],create=True))
        self.enterContext(patch("safety.signal.SIGKILL",9,create=True))
        self.kill=self.enterContext(patch("safety.os.killpg",create=True))
        self.spawn=self.enterContext(patch("safety.subprocess.Popen"))
        self.proc=Mock(pid=77)
        self.proc.poll.return_value=None
        self.spawn.return_value=self.proc

    def load(self,slot):
        if slot=="process":
            linux.Board.child(self.board,["mock"],30,{},"cursor",[])
        else:
            self.chip.load({},900)

    def test_abort_during_both_launches(self):
        def start(*args,**kwargs):
            self.assertTrue(kwargs["start_new_session"])
            safety.interrupt()
            return self.proc
        self.spawn.side_effect=start
        for slot in ("process","cpu_process"):
            with self.subTest(slot=slot),self.assertRaises(KeyboardInterrupt):
                self.load(slot)
            self.kill.assert_called_once_with(77,9)
            self.proc.wait.assert_called_once()
            self.assertIsNone(getattr(self.board.watch,slot))
            self.kill.reset_mock()
            self.proc.reset_mock()

    def test_abort_after_registration(self):
        for slot in ("process","cpu_process"):
            with patch("safety.time.monotonic",side_effect=KeyboardInterrupt),self.assertRaises(KeyboardInterrupt):
                self.load(slot)
            self.assertIsNone(getattr(self.board.watch,slot))
        self.assertEqual(self.kill.call_count,2)
        self.assertEqual(self.proc.wait.call_count,2)

    def test_alarm_inside_launch(self):
        def start(*args,**kwargs):
            self.board.watch.trip("sensor")
            return self.proc
        self.spawn.side_effect=start
        with self.assertRaisesRegex(Stop,"sensor"):
            self.chip.load({},900)
        self.kill.assert_called_once_with(77,9)
        self.proc.wait.assert_called_once()

    def test_late_journal_return(self):
        def cursor():
            self.board.watch.done.set()
            self.board.watch=None
            return "cursor"
        self.board.cursor.side_effect=cursor
        with self.assertRaises(Stop):
            self.chip.load({},900)
        self.spawn.assert_not_called()

    def test_mixed_waits_for_cpu_after_alarm(self):
        waiting=threading.Event()
        stopped=threading.Event()
        finished=threading.Event()
        b=self.board
        def delayed():
            waiting.set()
            if stopped.wait(2):
                finished.set()
            return "cursor"
        def fail(*args):
            self.assertTrue(waiting.wait(2))
            raise Stop("GPU STOP")
        def trip(reason):
            b.watch.error=str(reason)
            stopped.set()
        b.cursor.side_effect=delayed
        b.test=fail
        self.chip.daily=dict(mhz=3500)
        data=dict(best=dict(mhz=1500,mask=b.base,extra=[]))
        with patch("linux.validated_draft",return_value=b.raw),patch.object(b.watch,"trip",side_effect=trip), \
                self.assertRaisesRegex(Stop,"GPU STOP"):
            supervisor.mixed(b,self.chip,data,self.folder/"state.json")
        self.assertTrue(finished.is_set())
        self.spawn.assert_not_called()

    def test_exit_reaps_both(self):
        w=self.board.watch
        w.process=self.proc
        w.cpu_process=Mock(pid=78)
        w.cpu_process.poll.return_value=None
        other=w.cpu_process
        w.__exit__(KeyboardInterrupt,None,None)
        self.assertEqual({call.args[0] for call in self.kill.call_args_list},{77,78})
        other.wait.assert_called_once()
        self.proc.wait.assert_called_once()
        self.assertIsNone(self.board.watch)

    def test_cap_file_restored_on_vid_failure(self):
        path=self.folder/"scaling_max_freq"
        path.write_text("3200000")
        c=self.chip
        c.cap.original[path]=3500000
        c.cap.last[path]=3200000
        c.dirty=True
        c.smu.q3_0x43_get_core_freq.return_value=3200
        c.smu.q3_0x36_get_current_cpu_voltage.side_effect=OSError("VID")
        with self.assertRaisesRegex(OSError,"VID"):
            c.restore()
        self.assertEqual(int(path.read_text()),3500000)
        self.assertFalse(c.cap.last)
        self.assertTrue(c.dirty)

    def test_tt_rollback_has_readers(self):
        b=self.board
        config=self.folder/"tt"
        config.write_bytes(b.raw)
        (self.folder/("config-"+b.info["toml"]+".toml")).write_bytes(b.raw)
        monitors=[]
        def write(raw):
            self.assertTrue(all(t.is_alive() for t in b.watch.threads))
            self.assertFalse(b.watch.done.is_set())
            monitors.append(b.watch)
            config.write_bytes(raw)
        with patch("linux.ROOT",self.folder),patch("linux.CONFIG",config),patch("linux.active",return_value=True), \
                patch("linux.write_config",side_effect=write),patch("linux.run",side_effect=[Stop("restart"),""]), \
                self.assertRaisesRegex(Stop,"restart"):
            linux.replace_curve(b,b"alternative")
        self.assertEqual(config.read_bytes(),b.raw)
        self.assertEqual(len(monitors),2)
        self.assertIs(monitors[0],monitors[1])

    def test_service_rollback_has_readers(self):
        b=self.board
        config=self.folder/"tt"
        config.write_bytes(b.raw)
        b.temperatures=lambda:dict(cpu=55,gpu=45)
        b.monitor_tt=Mock()
        b.journal=Mock(side_effect=Stop("CRASH"))
        def restore(*_):
            self.assertFalse(b.watch.done.is_set())
            self.assertTrue(all(t.is_alive() for t in b.watch.threads))
        b.restore=Mock(side_effect=restore)
        for kind in ("live","curve"):
            b.dirty=kind=="live"
            with patch("linux.Board",return_value=b),patch("linux.CONFIG",config), \
                    patch("linux.channels",return_value=(config,config)),patch("linux.ROOT",self.folder), \
                    patch("sentinel.signal.signal"),patch("sentinel.FAULT",self.folder/(kind+"-fault")), \
                    patch("sentinel.rollback_curve",side_effect=restore) as undo,patch("sentinel.CHECK",0.001), \
                    self.assertRaisesRegex(Stop,"CRASH"):
                sentinel.monitor(kind,hashlib.sha256(b.raw).hexdigest(),[90,85],b.base if b.dirty else [])
            self.assertIsNone(b.watch)
            self.assertEqual(undo.called,kind=="curve")
        b.restore.assert_called_once()

    def test_missing_channels_preserve_fault_and_rollback(self):
        config=self.folder/"tt"
        config.write_bytes(self.board.raw)
        digest=hashlib.sha256(self.board.raw).hexdigest()
        with patch("linux.Board",return_value=self.board),patch("linux.CONFIG",config), \
                patch("linux.channels",side_effect=Stop("sensor")),patch("linux.ROOT",self.folder), \
                patch("sentinel.signal.signal"),patch("sentinel.FAULT",self.folder/"fault"), \
                patch("sentinel.rollback_curve") as undo,self.assertRaisesRegex(Stop,"sensor"):
            sentinel.monitor("curve",digest,[90,85],[])
        undo.assert_called_once_with(digest)
        self.assertTrue((self.folder/"fault").exists())

    def test_alarm_at_first_read_allows_only_restore(self):
        b=self.board
        b.cpu=95
        def rollback():
            self.assertTrue(b.watch.recovery)
            with self.assertRaises(Stop):
                self.chip.load({},900)
        with self.assertRaisesRegex(Stop,"THERMAL"):
            with safety.protected_change(b,rollback):
                self.fail()
        self.spawn.assert_not_called()

    def test_write_failure_keeps_low_clock(self):
        for command in ("q3_0x8f_set_max_cpu_boost_clk","q3_0x50_scale_f_vid_curve",
                        "disable_extra_cpu_gpu_voltage"):
            chip=processor.Processor(self.board,dict(scale=-18,profile="known"),Mock())
            chip.dirty=True
            chip.smu.q3_0x43_get_core_freq.return_value=3200
            getattr(chip.smu,command).side_effect=OSError("write")
            chip.cap=Mock()
            with self.assertRaisesRegex(OSError,"write"):
                chip.restore()
            chip.cap.restore.assert_not_called()
            self.assertTrue(chip.dirty)

    def test_undo_never_reinstalls_uv(self):
        b=self.board
        config=self.folder/"tt"
        config.write_bytes(b.raw)
        (self.folder/("config-"+b.info["toml"]+".toml")).write_bytes(b.raw)
        with patch("linux.ROOT",self.folder),patch("linux.CONFIG",config),patch("linux.active",return_value=True), \
                patch("linux.write_config",side_effect=config.write_bytes) as write, \
                patch("linux.run",side_effect=[Stop("restart"),""]),self.assertRaisesRegex(Stop,"restart"):
            linux.replace_curve(b,b"original",undo=True)
        self.assertEqual(config.read_bytes(),b"original")
        self.assertEqual([x.args[0] for x in write.call_args_list],[b"original"]*2)

    def test_install_failure_before_first_write(self):
        b=self.board
        config=self.folder/"tt"
        config.write_bytes(b.raw)
        (self.folder/("config-"+b.info["toml"]+".toml")).write_bytes(b.raw)
        with patch("linux.ROOT",self.folder),patch("linux.CONFIG",config),patch("linux.write_config") as write, \
                self.assertRaisesRegex(Stop,"enable"):
            linux.replace_curve(b,b"new",remember=True,prepare=Mock(side_effect=Stop("enable")))
        write.assert_not_called()

    def test_boot_recovery_before_tt(self):
        import json
        config=self.folder/"tt"
        digest=hashlib.sha256(b"draft").hexdigest()
        before=hashlib.sha256(b"original").hexdigest()
        (self.folder/("config-"+before+".toml")).write_bytes(b"original")
        (self.folder/"previous.json").write_text(json.dumps(dict(before=before,after=digest)))
        pending=self.folder/"pending"
        fault=self.folder/"fault"
        with patch("linux.ROOT",self.folder),patch("linux.CONFIG",config),patch("sentinel.PENDING",pending), \
                patch("sentinel.FAULT",fault),patch("linux.write_config",side_effect=config.write_bytes), \
                patch("linux.run") as run:
            config.write_bytes(b"draft")
            sentinel.recover_before_tt(digest)
            self.assertEqual(config.read_bytes(),b"draft")
            pending.write_text('{"action":"accept-curve"}')
            config.write_bytes(b"user")
            sentinel.recover_before_tt(digest)
            self.assertEqual(config.read_bytes(),b"user")
            config.write_bytes(b"draft")
            sentinel.recover_before_tt(digest)
            self.assertEqual(config.read_bytes(),b"original")
            self.assertTrue(fault.exists())
            run.assert_not_called()

    def test_preflight_unit_order(self):
        pre=self.folder/"pre.service"
        post=self.folder/"post.service"
        with patch("sentinel.RECOVERY_UNIT",pre),patch("sentinel.CURVE_UNIT",post), \
                patch("sentinel.WATCH_DIR",self.folder),patch("sentinel.snapshot"), \
                patch("linux.run") as run,patch("sentinel.os.sync",create=True):
            run.return_value=pre.name
            sentinel.prepare_curve(self.board,b"draft")
        self.assertIn("Before="+linux.TT+".service",pre.read_text())
        self.assertIn("RequiredBy="+linux.TT+".service",pre.read_text())
        self.assertIn("sentinel.py recover ",pre.read_text())
        self.assertIn("After="+linux.TT+".service",post.read_text())
        self.assertIn("sentinel.py curve ",post.read_text())
        self.assertEqual([c.args[2] for c in run.call_args_list if c.args[1]=="is-enabled"],
                         [pre.name,post.name])

    def test_topology_failure_with_and_without_active_uv(self):
        for dirty in (True,False):
            path=self.folder/"policy0"/"scaling_max_freq"
            path.parent.mkdir(exist_ok=True)
            path.write_text("3200000" if dirty else "3500000")
            c=processor.Processor(self.board,dict(scale=-18,profile="known"),Mock())
            c.dirty=dirty
            if dirty:
                c.cap.original[path]=3500000
                c.cap.last[path]=3200000
            with patch("cpucap.ROOT",self.folder),patch.object(c.cap,"supported",side_effect=[True,False]), \
                    self.assertRaisesRegex(Stop,"topology"):
                c.change(dict(mhz=3200,scale=-40))
            self.assertEqual(int(path.read_text()),3200000 if dirty else 3500000)
            if dirty:
                c.smu.q3_0x43_get_core_freq.return_value=3200
                c.smu.q3_0x36_get_current_cpu_voltage.return_value=1050
                c.restore()
                self.assertEqual(int(path.read_text()),3500000)

    def test_stock_does_not_write_if_already_reset(self):
        b=Mock(base=[7]*4,original=[7]*4)
        linux.apply(b,b.base)
        b.check.assert_called_once_with(b.base)
        b.set.assert_not_called()
        b.restore.assert_not_called()

    def test_stock_read_failure_never_enables_extra_cus(self):
        b=self.board
        b.original=[15,7,7,7]
        b.restore=Mock()
        b.check=Mock(side_effect=Stop("SPI"))
        b.set=Mock()
        with patch("linux.channels",return_value=(None,None)),patch("linux.ROOT",self.folder), \
                patch("sentinel.block") as block,self.assertRaisesRegex(Stop,"SPI"):
            linux.apply(b,b.base)
        b.set.assert_called_once_with(b.base)
        b.restore.assert_not_called()
        block.assert_called_once()

    def test_install_owner_and_broken_backup(self):
        import json
        config=self.folder/"tt"
        config.write_bytes(b"draft")
        digest=hashlib.sha256(b"draft").hexdigest()
        before=hashlib.sha256(b"original").hexdigest()
        backup=self.folder/("config-"+before+".toml")
        backup.write_bytes(b"original")
        (self.folder/"previous.json").write_text(json.dumps(dict(before=before,after=digest)))
        with patch("linux.ROOT",self.folder),patch("linux.CONFIG",config), \
                patch("sentinel.PENDING",self.folder/"pending"),patch("sentinel.FAULT",self.folder/"fault"), \
                patch("sentinel.owner",return_value=["boot","1"]) as owner, \
                patch("linux.write_config",side_effect=config.write_bytes):
            sentinel.begin("accept-curve")
            sentinel.recover_before_tt(digest)
            self.assertEqual(config.read_bytes(),b"draft")
            owner.return_value=["boot","2"]
            backup.write_bytes(b"damaged")
            with self.assertRaisesRegex(Stop,"TT backup"):
                sentinel.recover_before_tt(digest)
            backup.write_bytes(b"original")
            sentinel.recover_before_tt(digest)
            self.assertEqual(config.read_bytes(),b"original")
