"""Einzelne Spannungsfehler, 5-mV-Suche und Freigabegrenzen ohne GPU prüfen."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

import curve
import linux
import safety
from core import MAX_GPU, Session, Stop
from test_curve import Sensors


class VoltageTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.folder=Path(self.enterContext(tempfile.TemporaryDirectory(dir=".")))
        self.path=self.folder/"state.json"
        self.board=Sensors()

    def block(self,readings):
        """Die zuvor vom Median verdeckte Spitze in die Lastprüfung einspeisen."""
        board=Mock(plan={},fixed=(2000,950))
        board.wave_check.return_value=0  # Hier nur den Spannungspfad prüfen.
        def child(args,timeout,row,cursor,samples):
            samples.extend(dict(mhz=2000,mv=v,cpu=53,gpu=55) for v in readings)
            return json.dumps(dict(rate=123,mad=1,errors=0,renderer="demo"))
        board.child.side_effect=child
        with patch("linux.SOURCES",{}),patch("linux.time.monotonic",side_effect=[0,5]):
            return linux.Board.test(board,dict(phase="soak",mhz=2000),4)

    def test_single_spike_and_missing(self):
        for index in (0,5,9):
            for bad in (1000,959,941,None,0):
                readings=[950]*10
                readings[index]=bad
                with self.subTest(index=index,bad=bad),self.assertRaisesRegex(Stop,"VDDGFX"):
                    self.block(readings)
        self.assertEqual(self.block([950]*8+[958,942])["errors"],0)

    def test_different_tt_points(self):
        table=[(1000,700),(1500,800),(1700,850),(2000,950)]
        for freq,mv in ((1600,850),(1000,700),(1900,950)):
            self.assertEqual(linux.checked_voltage(freq,mv,table),mv)
        with self.assertRaisesRegex(Stop,"VDDGFX"):
            linux.checked_voltage(1600,900,table)

    def monitor(self):
        b=linux.Board.__new__(linux.Board)
        b.plan=self.board.plan
        b.gpu=self.folder
        b.temperatures=self.board.temperatures
        b.watch=safety.Watch(b)
        for key,val in (("freq1_input","2000000000"),("in0_input","950"),("in0_label","vddgfx")):
            (self.folder/key).write_text(val)
        b.monitor_tt(curve.SIM_CONFIG)
        b.watch.poll()
        return b

    def test_lower_limit_in_target_window(self):
        b=self.monitor()
        (self.folder/"in0_input").write_text("700")
        for mhz in (1940,1950,1999,2000):
            (self.folder/"freq1_input").write_text(str(mhz*1000000))
            with self.assertRaisesRegex(Stop,"VDDGFX"):
                b.watch.poll()
        (self.folder/"in0_input").write_text("942")
        b.watch.poll()

    def test_saved_clock_ceiling(self):
        b=self.monitor()
        b.plan["bounds"]={"gpu_mhz":1850}
        b.transition([(1850,950)])
        b.watch.poll()
        b.arm_voltage([(1850,950)])
        with self.assertRaisesRegex(Stop,"GPU MHz"):
            b.watch.poll()
        (self.folder/"freq1_input").write_text("1850000000")
        b.watch.poll()

    def test_first_transition(self):
        b=self.monitor()
        b.raw=curve.SIM_CONFIG
        b.voltage_table=b.watch.gpu_reader=None
        b.transition([(1500,800)])
        b.watch.poll()
        (self.folder/"in0_input").write_text("959")
        with self.assertRaisesRegex(Stop,"VDDGFX"):
            b.watch.poll()
        b.voltage_table=b.watch.gpu_reader=None
        with self.assertRaisesRegex(Stop,"VDDGFX"):
            b.transition([(1500,800)])

    def test_handover_voltage_before_and_after_restart(self):
        b=self.monitor()
        b.raw=curve.SIM_CONFIG
        b.info=self.board.info
        b.guard=Mock()
        b.watch=b.voltage_table=None
        config=self.folder/"config.toml"
        config.write_bytes(b.raw)
        (self.folder/("config-"+b.info["toml"]+".toml")).write_bytes(b.raw)
        draft=curve.render(b.raw,{1500:790})
        handover=Mock()
        def restart(*args):
            if config.read_bytes()==draft:
                self.assertTrue(b.voltage_table[1])
                b.watch.poll()
        def settling(seconds):
            self.assertFalse(b.voltage_table[1])
            # Der alte Wert 950 mV überschreitet bereits jetzt das neue Maximum.
            b.watch.poll()
        with patch("linux.ROOT",self.folder),patch("linux.CONFIG",config), \
                patch("linux.write_config",side_effect=config.write_bytes), \
                patch("linux.run",side_effect=restart),patch("linux.active",return_value=True), \
                patch("linux.time.sleep",side_effect=settling):
            with self.assertRaisesRegex(Stop,"VDDGFX"):
                linux.replace_curve(b,draft,remember=True,handover=handover)
        handover.assert_not_called()
        self.assertEqual(config.read_bytes(),b.raw)

    def test_undo_interrupted_at_handover(self):
        b=self.monitor()
        b.raw=curve.SIM_CONFIG
        b.info=self.board.info
        b.guard=Mock()
        b.watch=b.voltage_table=None
        config=self.folder/"config.toml"
        config.write_bytes(b.raw)
        (self.folder/("config-"+b.info["toml"]+".toml")).write_bytes(b.raw)
        original=curve.render(b.raw,{1500:800})
        def stop():
            self.assertTrue(b.watch.threads)
            self.assertTrue(b.voltage_table[1])
            raise KeyboardInterrupt
        with patch("linux.ROOT",self.folder),patch("linux.CONFIG",config), \
                patch("linux.write_config",side_effect=config.write_bytes), \
                patch("linux.run") as run,patch("linux.active",return_value=True),self.assertRaises(KeyboardInterrupt):
            linux.replace_curve(b,original,undo=True,prepare=stop)
        self.assertEqual(config.read_bytes(),original)
        run.assert_called_once_with("systemctl","restart",linux.TT)

    def test_sensor_faults(self):
        b=self.monitor()
        for key,bad in (("in0_label","other"),("in0_fault","1"),("in0_input","1000")):
            p=self.folder/key
            old=p.read_text() if p.exists() else "0"
            p.write_text(bad)
            with self.assertRaisesRegex(Stop,"VDDGFX"):
                b.watch.poll()
            p.write_text(old)
        (self.folder/"in0_input").unlink()
        with self.assertRaisesRegex(Stop,"missing"):
            b.watch.poll()

    def test_spike_stops_both_loads(self):
        b=self.monitor()
        w=b.watch
        w.process=Mock(pid=77)
        w.cpu_process=Mock(pid=78)
        w.process.poll.return_value=w.cpu_process.poll.return_value=None
        (self.folder/"in0_input").write_text("1000")
        with patch("safety.signal.SIGKILL",9,create=True),patch("safety.os.killpg",create=True) as kill, \
                patch.object(w.done,"wait",side_effect=[False,True]):
            w.loop(True)
        self.assertEqual({call.args[0] for call in kill.call_args_list},{77,78})
        with self.assertRaisesRegex(Stop,"VDDGFX"):
            w.check()

    def test_frequency_limit_even_with_custom_curve(self):
        raw=curve.SIM_CONFIG+b"\n[[safe-points]]\nfrequency = 2100\nvoltage = 1000\n"
        self.assertEqual(MAX_GPU,2000)
        self.assertEqual(linux.maximum(linux.profile(raw.decode(),2000)),2000)
        b=self.monitor()
        b.raw=raw
        b.guard=Mock()
        with self.assertRaises(Stop):
            linux.profile(raw.decode(),2001)
        with self.assertRaises(Stop):
            curve.render(raw,{2100:1000})
        with self.assertRaises(Stop):
            b.fixed_clock(2100,1000)
        with self.assertRaises(Stop):
            b.monitor_tt(raw)
        with self.assertRaises(Stop):
            linux.checked_voltage(2001,950,[(2000,950)])

    def test_steps_and_reserve(self):
        session=Session(self.path,self.board,self.board.plan)
        session.execute()
        points=session.data["probes"]
        self.assertEqual([r["mv"] for r in points.values() if r["phase"]=="search"],
                         [795,790,785,780,775,770])
        self.assertEqual(session.data["voltage_min"]["1500"],775)
        self.assertEqual(session.data["curve"]["points"][1500],785)

    def test_unmeasurable_step_is_not_counted(self):
        original=self.board.test
        def same(row,seconds):
            out=original(row,seconds)
            if row["phase"]=="search":
                row["measured_mv"]=800
            return out
        self.board.test=same
        session=Session(self.path,self.board,self.board.plan)
        session.execute()
        self.assertEqual(session.data["curve"]["points"][1500],800)
        self.assertNotIn("search/1500/790",session.data["probes"])
        self.assertEqual(session.data["probes"]["search/1500/795"]["status"],"SUSPECT")

    def test_missing_margin_stops_approval(self):
        original=self.board.test
        def missing(row,seconds):
            out=original(row,seconds)
            if row["phase"]=="reserve":
                row["measured_mv"]=775
            return out
        self.board.test=missing
        session=Session(self.path,self.board,self.board.plan)
        with self.assertRaisesRegex(Stop,"VDDGFX reserve"):
            session.execute()
        self.assertNotIn("curve",session.data)
        self.assertEqual(self.board.current,self.board.base)
