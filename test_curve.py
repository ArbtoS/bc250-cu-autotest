"""Tests für Testphasen, Kurvenfreigabe und durchgehende Überwachung ohne Hardware."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch,Mock
import linux
from core import Demo, Session, Stop
from curve import SIM_CONFIG, points, render, probe, PROBE
from safety import Watch


class Sensors(Demo):
    """Messwerte auch während Umschaltung und Rückstellung liefern."""
    def __init__(self):
        self.info=dict(base=self.base,toml=hashlib.sha256(self.raw).hexdigest())
        self.plan=dict(clocks=[1500],mode="full",limits=[90,85],tune=True)
        self.cpu=62
        self.gpu=50
        self.watching=[]

    def temperatures(self):
        return dict(cpu=self.cpu,gpu=self.gpu)

    check_limits=linux.Board.check_limits

    def restore(self):
        self.watching.append(self.watch is not None)
        super().restore()

    def fixed_clock(self,mhz,mv):
        self.watching.append(self.watch is not None)
        super().fixed_clock(mhz,mv)

    def dynamic(self,draft):
        self.watching.append(self.watch is not None)
        super().dynamic(draft)


class CurveTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.folder=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path=self.folder/"state.json"
        self.hw=Sensors()
        self.session=Session(self.path,self.hw,self.hw.plan)

    def test_end_to_end_and_tamper(self):
        self.session.execute()
        data=json.loads(self.path.read_text())
        self.assertTrue(data["finished"])
        self.assertTrue(all(self.hw.watching))
        self.assertGreater(len(self.hw.watching),5)
        self.assertIsNone(self.hw.watch)
        self.assertEqual(self.hw.current,self.hw.original)
        self.assertEqual(data["curve"]["points"],{"1500":785})
        self.assertEqual(data["probes"]["search/1500/770"]["status"],"SUSPECT")
        draft=linux.validated_draft(self.hw,data,self.path)
        self.assertEqual(points(draft),[(500,700),(1500,785)])
        for key in ("reserve/1500/785","dynamic/1500/785"):
            row=data["probes"][key]
            measured=row.pop("measured_mv")
            with self.assertRaises(Stop):
                linux.validated_draft(self.hw,data,self.path)
            row["measured_mv"]=794
            with self.assertRaises(Stop):
                linux.validated_draft(self.hw,data,self.path)
            row["measured_mv"]=measured
        self.path.with_suffix(".draft.toml").write_bytes(SIM_CONFIG)
        with self.assertRaises(Stop):
            linux.validated_draft(self.hw,data,self.path)

    def test_no_draft_if_dynamic_fails(self):
        real=self.hw.test
        def fail(row,duration):
            if row["phase"]=="dynamic":
                return dict(errors=1)
            return real(row,duration)
        with patch.object(self.hw,"test",side_effect=fail), self.assertRaises(Stop):
            self.session.execute()
        self.assertFalse(self.session.data["finished"])
        self.assertFalse(self.path.with_suffix(".draft.toml").exists())
        self.assertEqual(self.hw.current,self.hw.original)

    def test_interrupted_voltage_not_repeated(self):
        key="search/1500/770"
        self.session.data["active"]=dict(phase="search",key=key,mhz=1500,extra=["0.0.4"])
        self.session.save()
        session=Session(self.path,self.hw)
        session.recover()
        self.assertFalse(probe(session,1500,770,"search",PROBE))
        self.assertNotIn(key,session.rows)

    def test_bad_curves(self):
        for chosen in ({1500:820},{1500:720},{1500:790,1700:780}):
            with self.assertRaises(Stop):
                render(SIM_CONFIG,chosen)
        with self.assertRaises(Stop):
            render(SIM_CONFIG+b"\n[unexpected]\nx=1\n",{1500:790})

    def test_emergency_while_waiting_for_service(self):
        def stop(mhz,mv):
            self.hw.gpu=85
            time.sleep(0.06)
            self.hw.gpu=55
            self.hw.watch.check()
        with patch("safety.INTERVAL",0.005),patch.object(self.hw,"fixed_clock",side_effect=stop):
            with self.assertRaisesRegex(Stop,"THERMAL"):
                self.session.execute()
        self.assertTrue(self.hw.watching[-1])
        self.assertEqual(self.session.data["thermal"]["gpu"],85)
        self.assertFalse(self.session.data["finished"])

    def test_thermal_during_restore(self):
        def rollback():
            self.hw.cpu=90
        with patch.object(self.hw,"restore",side_effect=rollback),self.assertRaisesRegex(Stop,"THERMAL"):
            self.session.execute()
        self.assertFalse(json.loads(self.path.read_text())["finished"])

    def test_lost_sensor_terminates_load(self):
        watch=Watch(self.hw)
        proc=Mock(pid=123)
        proc.poll.return_value=None
        watch.process=proc
        self.enterContext(patch("safety.signal.SIGKILL",9,create=True))
        with patch("safety.os.killpg",create=True) as kill,patch("safety.INTERVAL",0.005):
            with self.assertRaisesRegex(Stop,"sensor"):
                with watch:
                    self.hw.cpu=0
                    time.sleep(0.05)
                    watch.check()
            kill.assert_any_call(123,9)

    def test_stalled_sensor(self):
        event=threading.Event()
        with patch("safety.STALE",0.03),patch("safety.INTERVAL",0.005):
            with self.assertRaisesRegex(Stop,"sensor timeout"):
                with Watch(self.hw) as watch:
                    with patch.object(self.hw,"temperatures",side_effect=lambda:event.wait(0.4)):
                        time.sleep(0.09)
                        event.set()
                        watch.check()

    def test_install_failure_restores_config(self):
        config=self.folder/"config.toml"
        config.write_bytes(self.hw.raw)
        (self.folder/("config-"+self.hw.info["toml"]+".toml")).write_bytes(self.hw.raw)
        with patch("linux.ROOT",self.folder),patch("linux.CONFIG",config),patch("linux.active",return_value=True),\
             patch("linux.write_config",side_effect=config.write_bytes),\
             patch("linux.run",side_effect=[Stop("restart"),""]):
            with self.assertRaisesRegex(Stop,"restart"):
                linux.replace_curve(self.hw,render(self.hw.raw,{1500:790}),True)
        self.assertEqual(config.read_bytes(),self.hw.raw)

    def test_fixed_clock_order(self):
        board=linux.Board.__new__(linux.Board)
        board.plan=self.hw.plan
        board.watch=Watch(self.hw)
        board.raw=SIM_CONFIG
        board.fixed=None
        board.guard=Mock()
        board.rail=Mock(return_value=(1500,790))
        config=self.folder/"config.toml"
        config.write_bytes(SIM_CONFIG)
        port=self.folder/"pp_od_clk_voltage"
        with patch("linux.GPU",self.folder),patch("linux.CONFIG",config),patch("linux.FIXED",self.folder/"fixed"),patch("linux.run") as run,patch("linux.time.sleep"):
            board.fixed_clock(1500,790)
            run.assert_called_once_with("systemctl","stop",linux.TT)
            self.assertEqual(port.read_bytes(),b"vc 0 1500 790c")
            with self.assertRaises(Stop):
                board.fixed_clock(1500,820)
            self.assertEqual(config.read_bytes(),SIM_CONFIG)

    def test_undo_rejects_modified_file(self):
        draft=render(self.hw.raw,{1500:790})
        before=self.hw.info["toml"]
        after=hashlib.sha256(draft).hexdigest()
        (self.folder/"previous.json").write_text(json.dumps(dict(before=before,after=after)))
        (self.folder/("config-"+before+".toml")).write_bytes(self.hw.raw)
        with patch("linux.ROOT",self.folder):
            with self.assertRaises(Stop):
                linux.previous_curve(self.hw)
            self.hw.info["toml"]=after
            self.assertEqual(linux.previous_curve(self.hw),SIM_CONFIG)

    def test_select_by_label(self):
        for kind,desired,other in (("k10temp","Tctl","Tdie"),("amdgpu","edge","junction")):
            dev=self.folder/kind
            dev.mkdir()
            (dev/"name").write_text(kind)
            for i,label in enumerate((other,desired),1):
                (dev/f"temp{i}_label").write_text(label)
                (dev/f"temp{i}_input").write_text("99000" if i==1 else "62300")
            path=linux.sensor_channel(dev,kind,desired)
            self.assertEqual(linux.temperature(path,kind,desired),62.3)
            (dev/"temp1_label").write_text(desired)
            with self.assertRaises(Stop):
                linux.sensor_channel(dev,kind,desired)
            (dev/"temp2_fault").write_text("1")
            with self.assertRaises(Stop):
                linux.temperature(path,kind,desired)
            (dev/"temp2_label").write_text("other")
            with self.assertRaises(Stop):
                linux.temperature(path,kind,desired)

    def test_cpu_and_edge_have_separate_limits(self):
        self.hw.check_limits(dict(cpu=86,gpu=84))
        for cpu,gpu in [(86,85),(90,72)]:
            with self.assertRaisesRegex(Stop,"THERMAL"):
                self.hw.check_limits(dict(cpu=cpu,gpu=gpu))

    def test_guard_only_checks_governors_and_sensors(self):
        board=linux.Board.__new__(linux.Board)
        board.fixed=None
        board.watch=None
        board.sample=Mock()
        with patch("linux.run",return_value="active") as run,patch("linux.active",return_value=False) as active:
            board.guard()
            run.assert_called_once_with("systemctl","show","-p","ActiveState","--value",linux.TT+".service")
            self.assertEqual([x.args[0] for x in active.call_args_list],linux.CONFLICTS)
            board.sample.assert_called_once()

    def test_boot_dependencies(self):
        board=Mock(info={"toml":"test"},manager="manager",plan={"limits":[90,85]})
        unit=self.folder/"test.service"
        with patch("sentinel.WATCH_DIR",self.folder/"monitor"),patch("linux.UNIT",unit),patch("linux.MARK",self.folder/"mark"),patch("linux.COPY",self.folder/"bridge"),patch("linux.run"):
            linux.install(board,[7]*4)
        deps=[line for line in unit.read_text().splitlines() if line.startswith(("Requires=","Requisite=","After=","Wants="))]
        self.assertEqual(deps,["After="+linux.TT+".service","Wants="+linux.TT+".service"])
        self.assertIn("sentinel.py boot",unit.read_text())
        self.assertNotIn("sleep 120",unit.read_text())

    def test_controller_conflict(self):
        board=linux.Board.__new__(linux.Board)
        board.fixed=(1500,800)
        board.watch=Watch(self.hw)
        with patch("linux.run",return_value="active"),patch("linux.active",return_value=True):
            with self.assertRaisesRegex(Stop,"governor"):
                board.guard()


if __name__=="__main__":
    unittest.main()
