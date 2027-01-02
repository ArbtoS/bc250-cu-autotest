"""Regressionsprüfungen für Grafikvergleich, Lastwechsel, Verlauf und Startsicherheit."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

import gaming
import history
import linux
import main
import sentinel
import supervisor
from core import Stop,Session,Demo
from runs import save_json
from safety import Watch
from test_curve import Sensors


class Gaming(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.folder=Path(self.enterContext(tempfile.TemporaryDirectory(dir=".")))
        self.path=self.folder/"state.json"
        self.board=Sensors()
        self.board.current=self.board.original.copy()
        self.board.plan.update(total=True,suite=True,clocks=[1500,1700],seconds=900)
        self.board.watch=Watch(self.board)
        self.board.watch.phase("single")
        self.board.watch.cooldown=Mock()
        self.mem=history.History(self.folder,self.board.info)

    def test_graphics_before_cu(self):
        def row(fps,cu,edge):
            return dict(mhz=1850,cu=cu,status="PASS",measurements=[
                dict(fps=fps,noise=0,errors=0,peak=dict(cpu=65,gpu=edge))])
        a,b,c=row(100,26,60),row(103,28,66),row(104,30,69)
        self.assertIs(gaming.rank([a,b,c],[90,85]),b)
        self.assertIs(gaming.rank([a,b,c],[90,85],11),a)
        self.assertEqual(gaming.rank([row(110,26,60),b],[90,85])["cu"],26)
        a["measurements"][0]["fps"]=float("nan")
        with self.assertRaises(Stop):
            gaming.rank([a,b],[90,85])

    def test_smaller_mask_gets_full_proof(self):
        board=self.board
        def bench(row,seconds):
            out=Demo.test(board,row,seconds)
            out["fps"]=200 if len(row["extra"])==1 else 100
            return out
        board.test=bench
        session=Session(self.path,board,board.plan)
        session.execute()
        best=session.data["best"]
        self.assertEqual((best["cu"],best["seconds"],best["phase"]),(26,900,"soak"))
        self.assertTrue(any(r["cu"]>26 and r["phase"]=="soak" for r in session.rows.values()))
        self.assertEqual(board.current,board.base)

    def test_history_quarantine(self):
        cpu=dict(mhz=3500,scale=-39)
        gpu=dict(phase="search",mhz=1700,mv=810,mask=[15,7,7,7])
        for row in (cpu,gpu):
            self.mem.record(row,"verification")
        mem=history.History(self.folder,self.board.info)
        self.assertTrue(mem.blocked(dict(cpu,scale=-40)))
        self.assertFalse(mem.blocked(dict(cpu,scale=-38)))
        self.assertTrue(mem.blocked(dict(gpu,mask=[31,7,7,7],mv=800)))
        self.assertFalse(mem.blocked(dict(gpu,mv=820)))
        self.assertFalse(history.History(self.folder,dict(self.board.info,bios="other")).blocked(cpu))

    def test_interrupted_mask(self):
        save_json(self.folder/"test-pending.json",dict(action="suite"))
        row=dict(phase="group",mhz=1700,mask=[15,15,7,7])
        save_json(self.path,dict(hardware=self.board.info,active=row))
        self.mem.interrupted(self.folder)
        self.assertTrue(self.mem.blocked(dict(row,mhz=2000)))
        self.assertFalse(self.mem.blocked(dict(row,mask=[15,7,7,7])))
        self.assertFalse(self.mem.blocked(dict(row,mhz=1600)))

    def test_comparison_same_profile_only(self):
        data=dict(gaming=dict(cpu=3500,scale=-36,gap=10,peak=dict(cpu=70,gpu=71),fps=100))
        gpu=dict(best=dict(mask=[15,7,7,7]),curve=dict(sha256="demo"),plan=self.board.plan)
        self.mem.compare(data,gpu)
        data["gaming"]["peak"]=dict(cpu=75,gpu=71)
        self.mem.compare(data,gpu)
        self.assertTrue(data["gaming"].pop("trend")["warm"])
        gpu["curve"]["sha256"]="other"
        self.mem.compare(data,gpu)
        self.assertNotIn("trend",data["gaming"])

    def test_thermal_budget_only_tightens(self):
        w=self.board.watch
        w.adapt(11)
        self.assertEqual(w.window,("gpu",(80,73)))
        self.board.gpu=73
        with self.assertRaises(Stop):
            w.poll()

    def test_bursts_and_known_cpu_limit(self):
        board=self.board
        board.history=self.mem
        board.cursor=Mock(return_value="cursor")
        board.journal=Mock()
        board.watch.done.wait=Mock()
        self.mem.record(dict(mhz=3500,scale=-39),"interrupted")
        base=dict(scale=0,mhz=3500,profile="stock")
        chip=Mock()
        def load(row,duration):
            self.assertGreater(row["scale"],-39)
            return 1180+row["scale"]*5
        chip.load.side_effect=load
        with patch("processor.origin",return_value=base):
            supervisor.run_cpu(board,"cpu-uv",self.path,(base,None),None,chip)
        result=json.loads((self.folder/"processor.json").read_text())
        self.assertEqual(result["fallback"]["reason"],"history")
        self.assertEqual(result["result"]["daily"]["bursts"],[1000]*3)

    def test_boot_mask_and_journal(self):
        board=Mock()
        board.temperatures.return_value=dict(cpu=45,gpu=43)
        watch=Mock(stats={})
        target=[15,7,7,7]
        with patch("linux.ROOT",self.folder),patch("sentinel.FAULT",self.folder/"fault"), \
                patch("sentinel.time.monotonic",side_effect=[0,1,65]),patch("sentinel.time.sleep"):
            sentinel.startup(board,watch,"boot",target,"before",lambda:True)
        board.check.assert_called_once_with(target)
        board.journal.assert_called_once()
        self.assertEqual(json.loads((self.folder/"boot-check.json").read_text())["status"],"PASS")

    def test_mixed_crosscheck(self):
        board=self.board
        main.scan(self.path,board,board.plan)
        record=json.loads(self.path.read_text())
        board.watch.phase("mixed")
        def result(fps,temp):
            return dict(gpu=dict(peak=dict(cpu=temp,gpu=temp),errors=0,fps=fps,noise=0))
        data=dict(mixed=result(100,78))
        with patch("supervisor.mixed",return_value=result(99,71)):
            alt=supervisor.refine(board,Mock(),record,self.path,data,Mock())
        self.assertEqual(alt["best"]["mhz"],1500)
        self.assertEqual(alt["best"]["mask"],record["best"]["mask"])
        self.assertEqual(data["mixed"]["gpu"]["fps"],99)
        linux.validated_draft(board,json.loads(self.path.read_text()),self.path)

    def test_failure_does_not_replace_proof(self):
        board=self.board
        main.scan(self.path,board,board.plan)
        original=self.path.read_bytes()
        record=json.loads(original)
        before=self.path.with_suffix(".draft.toml").read_bytes()
        data=dict(mixed=dict(gpu=dict(peak=dict(cpu=78,gpu=78))))
        with patch("supervisor.mixed",side_effect=Stop("verification")),self.assertRaises(Stop):
            supervisor.refine(board,Mock(),record,self.path,data,Mock())
        self.assertEqual(self.path.read_bytes(),original)
        self.assertEqual(self.path.with_suffix(".draft.toml").read_bytes(),before)

    def test_deferred_approval(self):
        for rollback_ok in (True,False):
            board=self.board
            board.watch=None
            board.defer_approval=True
            base=dict(mhz=3500,scale=0,profile="stock")
            smu=Mock()
            smu.q3_0x43_get_core_freq.return_value=3500
            smu.q3_0x36_get_current_cpu_voltage.return_value=1100
            prepared=base,Mock(return_value=smu)
            with patch("processor.origin",return_value=base),patch("safety.Watch.cooldown"), \
                    patch("baseline.backup",return_value=True),patch("baseline.capture",return_value=rollback_ok), \
                    patch("sentinel.begin"),patch("sentinel.finish") as finish, \
                    patch("processor.Processor.load",side_effect=lambda r,t:1180+5*r["scale"]):
                with contextlib.nullcontext() if rollback_ok else self.assertRaisesRegex(Stop,"rollback"):
                    with supervisor.standards(board,prepared,"cpu-uv") as chip:
                        supervisor.run_cpu(board,"cpu-uv",self.path,prepared,None,chip)
                        self.assertEqual(json.loads((self.folder/"processor.json").read_text())["status"],"PENDING")
                self.assertEqual(finish.called,rollback_ok)
                state=json.loads((self.folder/"processor.json").read_text())
                self.assertEqual(state["status"],"PASS" if rollback_ok else "PENDING")

    def test_raster_in_load_loop(self):
        board=Mock()
        board.plan=self.board.plan
        board.fixed=(1500,800)
        board.wave_check.return_value=0  # Der Test misst die drei Rasterfenster.
        bursts=[]
        def child(args,timeout,row,cursor,samples):
            samples.extend([dict(mhz=1500,mv=800,cpu=53,gpu=55)]*10)
            if args[-1]=="raster":
                bursts.append(1)
                return json.dumps(dict(fps=100+len(bursts),noise=0,errors=0))
            return json.dumps(dict(rate=123,mad=1,errors=0,renderer="demo"))
        board.child.side_effect=child
        with patch("linux.SOURCES",{}),patch("linux.time.monotonic",side_effect=[0,50,100,310,360,630,680,905]):
            result=linux.Board.test(board,dict(phase="soak",mhz=1500),900)
        self.assertEqual((result["frame_runs"],result["fps"],result["noise"]),(3,102,1))
