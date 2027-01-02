"""Fehlerpfade der Beta 0.4 mit simulierten Registern, CPUFreq-Dateien und Diensten."""
from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import tempfile
import unittest
from unittest.mock import Mock, patch

import cpucap
import curve
import linux
import main
import processor as cpu
import safety
import sentinel
import supervisor
from core import Demo, Session, Stop
from test_curve import Sensors


class Checks(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        self.folder=Path(self.enterContext(tempfile.TemporaryDirectory(dir=".")))
        self.path=self.folder/"state.json"

    def test_temperature_and_trend(self):
        sensor=Sensors()
        w=safety.Watch(sensor)
        w.phase("single")
        sensor.gpu=75
        with self.assertRaisesRegex(Stop,"reserve single gpu"):
            w.poll()
        w.phase("mixed")
        w.poll()
        sensor.cpu=85
        with self.assertRaisesRegex(Stop,"reserve mixed cpu"):
            w.poll()
        for key in ("cpu","gpu"):
            t=safety.Trend()
            with self.assertRaisesRegex(Stop,"trend "+key):
                for i in range(5):
                    sample=dict(cpu=51,gpu=45)
                    sample[key]=72+i
                    t.observe(i/2,sample,[80,80])

    def test_cooldown_needs_both(self):
        sensor=Sensors()
        w=safety.Watch(sensor)
        w.phase("single")
        sensor.gpu=70
        with patch("safety.COOL_HOLD",0),patch("safety.COOL_TIMEOUT",0.01),patch("safety.INTERVAL",0.001):
            with self.assertRaisesRegex(Stop,"cooldown"):
                w.cooldown()
            sensor.gpu=69
            w.cooldown()

    def test_cpu_thermal_floor(self):
        attempts=[]
        def warm(f,s,phase,duration):
            attempts.append(f)
            raise cpu.Warm()
        with self.assertRaises(cpu.Warm):
            cpu.search(dict(scale=0),False,warm,lambda f:f-100)
        self.assertEqual(attempts,[3500,3400,3300,3200])
        with self.assertRaisesRegex(Stop,"floor"):
            cpu.search(dict(scale=0),False,warm,lambda f:3100)

    def test_cpu_thermal_fallback_disables_oc(self):
        def probe(f,s,phase,duration):
            if f==3500:
                raise cpu.Warm()
            self.assertLessEqual(f,3400)
            return dict(mhz=f,scale=s,vid=1150+s*5)
        result=cpu.search(dict(scale=0),True,probe,lambda f:f-100)
        self.assertEqual(result["daily"]["mhz"],3400)

    def test_fault_never_retries(self):
        lower=Mock()
        with self.assertRaises(Stop):
            cpu.search(dict(scale=0),True,Mock(side_effect=Stop("MCE")),lower)
        lower.assert_not_called()

    def test_cpufreq_bounds_and_restore(self):
        self.enterContext(patch("cpucap.ROOT",self.folder))
        self.enterContext(patch("cpucap.os.cpu_count",return_value=2))
        cap=cpucap.Cap()
        self.assertFalse(cap.supported(3300))
        for i in range(2):
            folder=self.folder/f"policy{i}"
            folder.mkdir()
            (folder/"scaling_max_freq").write_text("3500000")
            (folder/"scaling_min_freq").write_text("1000000")
            (folder/"affected_cpus").write_text(str(i))
        with self.assertRaises(Stop):
            cap.set(3100)
        cap.set(3400)
        cap.set(3200)
        self.assertEqual((folder/"scaling_max_freq").read_text(),"3200000")
        cap.restore()
        self.assertEqual((folder/"scaling_max_freq").read_text(),"3500000")
        (folder/"scaling_available_frequencies").write_text("3500000 3000000")
        self.assertFalse(cap.supported(3200))

    def test_clocks_follow_uv(self):
        steps=[]
        def probe(f,s,phase,duration):
            steps.append((phase,f,s))
            if f==3600:
                return None
            return dict(mhz=f,scale=s,vid=1180+s*5+(f-3500)//2)
        r=cpu.search(dict(scale=0),True,probe)
        self.assertEqual(steps[0],("reference",3500,0))
        self.assertLess(steps.index(("reserve",3500,-44)),steps.index(("oc",3525,-44)))
        self.assertEqual((r["peak"]["mhz"],r["daily"]["mhz"]),(3575,3550))

    def test_vid_target_and_margin(self):
        for start,end in ((1180,-46),(1135,-37),(1100,-30)):
            steps=[]
            def probe(f,s,phase,duration):
                steps.append((phase,s,duration))
                return dict(mhz=f,scale=s,vid=start+s*5)
            r=cpu.search(dict(scale=0),False,probe)
            self.assertEqual(min(s for _,s,_ in steps),end)
            self.assertLessEqual(r["minimum"]["vid"],950)
            self.assertEqual(steps[-1],("daily",end+2,cpu.LONG))
            self.assertFalse(any(phase=="oc" for phase,_,_ in steps))

    def test_fine_backoff_and_daily_retry(self):
        for fail,expected in (("uv",-36),("reserve",-42),("daily",-42)):
            steps=[]
            def probe(f,s,phase,duration):
                steps.append((phase,s,duration))
                if phase==fail and s==(-39 if fail=="uv" else -44):
                    return None
                return dict(mhz=f,scale=s,vid=1180+s*5)
            r=cpu.search(dict(scale=0),False,probe)
            self.assertEqual([s for p,s,_ in steps if p=="uv"][16:21],[-34,-36,-37,-38,-39])
            self.assertEqual(steps[-2:],[("reserve",expected,cpu.SHORT),("daily",expected,cpu.LONG)])
            self.assertEqual(r["daily"]["scale"],expected)

    def test_real_runner_reverts_before_retry(self):
        for twice in (False,True):
            board=Sensors()
            board.current=board.original.copy()
            board.watch=safety.Watch(board)
            base=dict(scale=-9,mhz=3500,profile="known")
            chip=Mock()
            changes=[]
            chip.change.side_effect=lambda row:changes.append(row["scale"])
            def load(row,seconds):
                if row["scale"]==-39 or (twice and row["phase"]=="reserve"):
                    raise cpu.Unstable("verification")
                return 1180+row["scale"]*5
            chip.load.side_effect=load
            with patch("processor.origin",return_value=base):
                def run():
                    supervisor.run_cpu(board,"cpu-uv",self.path,(base,None),None,chip)
                if twice:
                    with self.assertRaises(cpu.Unstable):
                        run()
                else:
                    run()
            self.assertEqual(changes[changes.index(-39)+1],-36)
            record=json.loads((self.folder/"processor.json").read_text())
            self.assertEqual(record["status"],"STOP" if twice else "PASS")
            if not twice:
                self.assertEqual(record["result"]["daily"]["vid"],1000)
                self.assertEqual(record["fallback"]["scale"],-39)

    def test_target_unreachable_no_oc(self):
        for fail in (None,-24):
            def probe(f,s,phase,duration):
                self.assertNotEqual(phase,"oc")
                self.assertGreaterEqual(s,cpu.MIN_SCALE)
                if s==fail:
                    return None
                return dict(mhz=f,scale=s,vid=1180+s*2)
            r=cpu.search(dict(scale=0),True,probe)
            self.assertEqual(r["daily"]["scale"],-48 if fail is None else -20)
            self.assertGreater(r["minimum"]["vid"],cpu.UV_TARGET)

    def test_vid_stall_and_low_reference(self):
        for vid,count in ((1180,1+cpu.STALL_STEPS),(950,1)):
            probe=Mock(return_value=dict(vid=vid,scale=0,mhz=3500))
            with self.assertRaises(cpu.Stop):
                cpu.search(dict(scale=0),False,probe)
            self.assertEqual(probe.call_count,count)

    def test_daily_must_confirm_uv(self):
        def probe(f,s,phase,duration):
            return dict(mhz=f,scale=s,vid=1180 if phase=="daily" else 1180+s*5)
        with self.assertRaisesRegex(Stop,"daily UV"):
            cpu.search(dict(scale=0),False,probe)

    def test_no_boost_before_uv(self):
        smu=Mock()
        smu.q3_0x43_get_core_freq.return_value=3500
        smu.q3_0x36_get_current_cpu_voltage.return_value=1100
        c=cpu.Processor(Mock(plan={}),dict(scale=-9,profile="known"),smu)
        with self.assertRaises(Stop):
            c.change(dict(mhz=3600,scale=0))
        self.assertFalse(smu.mock_calls)
        c.change(dict(mhz=3525,scale=-16))
        c.restore()
        writes=[(a[0],a[1][0]) for a in smu.mock_calls if "boost" in a[0] or "scale" in a[0]]
        self.assertEqual([v for _,v in writes],[3500,-16,3525,3500,-9])

    def test_daily_curve(self):
        board=Sensors()
        board.plan.update(total=True,clocks=[1500,1700],seconds=900)
        session=Session(self.path,board,board.plan)
        session.execute()
        data=json.loads(self.path.read_text())
        self.assertEqual(data["peak_result"]["mhz"],1700)
        self.assertEqual(data["best"]["mhz"],1650)
        self.assertIn("dynamic/1650/835",data["probes"])
        linux.validated_draft(board,data,self.path)

    def test_clock_backoff(self):
        board=Demo()
        def faulty(row,duration):
            if row["mhz"]==1700:
                return dict(errors=1)
            return Demo.test(board,row,duration)
        session=Session(self.path,board,dict(mode="full",clocks=[1500,1700,1850],limits=[90,85]))
        with patch.object(board,"test",side_effect=faulty):
            session.execute()
        self.assertEqual(session.data["backoff"]["restored"],1500)
        self.assertFalse(any(k.startswith("1850/") for k in session.rows))
        self.assertEqual(len(session.rows["1700/reference/"]["measurements"]),1)

    def test_profile_safety(self):
        raw=curve.SIM_CONFIG.replace(b"voltage = 800",b"voltage = 720")
        self.assertEqual(curve.baseline(curve.standard_curve(raw),1500),800)
        self.assertEqual(curve.baseline(raw,1500),720)
        with self.assertRaises(Stop):
            curve.render(curve.SIM_CONFIG,{500:690})

    def test_crash_latch(self):
        with patch("sentinel.PENDING",self.folder/"pending"),patch("sentinel.FAULT",self.folder/"fault"):
            sentinel.begin("suite")
            with self.assertRaises(Stop):
                sentinel.begin("suite")
            sentinel.finish()
            sentinel.block("reset")
            with self.assertRaises(Stop):
                sentinel.begin("suite")

    def test_curve_rollback_rejects_manual_change(self):
        file=self.folder/"config"
        file.write_bytes(b"manual")
        with patch("linux.CONFIG",file),patch("linux.write_config") as write,self.assertRaises(Stop):
            sentinel.rollback_curve("old")
        write.assert_not_called()

    def test_boot_roundtrip(self):
        """Echter Ablauf 24 → 27 → Startprüfung → Stopp → 28, nur Geräte und systemd simuliert."""
        import suiteboot as boot
        from types import SimpleNamespace
        board=Sensors()
        board.current=board.original.copy()
        board.standard=curve.standard_curve(board.raw)
        board.plan.update(total=True,suite=True,clocks=[1500],seconds=900)
        board.watch=safety.Watch(board)
        board.watch.phase("single")
        board.watch.cooldown=Mock()
        base=dict(scale=0,mhz=3500,profile="stock")
        chip=Mock()
        chip.load.side_effect=lambda row,seconds:1180+5*row["scale"]
        self.enterContext(patch("processor.origin",return_value=base))
        with patch("supervisor.boot_id",return_value="first"):
            supervisor.run_cpu(board,"suite",self.path,(base,None),
                               lambda:main.scan(self.path,board,board.plan),chip)
        proof=(self.folder/"processor.json").read_bytes()
        for module,keys in ((boot,("FOLDER","STATUS","STATE","UNIT","DISABLED")),
                            (linux,("UNIT","MARK","OVERRIDE","TEMP","FIXED")),
                            (sentinel,("PENDING","FAULT","CURVE_UNIT","RECOVERY_UNIT"))):
            for key in keys:
                self.enterContext(patch.object(module,key,self.folder/getattr(module,key).name))
        self.enterContext(patch.object(boot,"CONFIG",boot.FOLDER/"approved.json"))
        self.enterContext(patch.object(linux,"ROOT",self.folder))
        self.enterContext(patch.object(boot,"private_folder"))
        self.enterContext(patch.object(linux,"active",return_value=False))
        cmd=self.enterContext(patch.object(linux,"run",return_value="enabled"))
        self.enterContext(patch.object(linux,"Board",return_value=board))
        self.enterContext(patch.dict("os.environ",{}))
        self.enterContext(patch.object(boot.os,"access",return_value=True))
        self.enterContext(patch("builtins.input",return_value="STOCK"))
        self.enterContext(patch("baseline.backup",return_value={"verified":True}))
        self.enterContext(patch("baseline.capture",return_value={"verified":True}))
        self.enterContext(patch("safety.Watch.cooldown"))
        self.enterContext(patch("supervisor.boot_id",return_value="second"))
        smu=Mock()
        smu.q3_0x43_get_core_freq.return_value=3500
        smu.q3_0x36_get_current_cpu_voltage.return_value=1100
        self.enterContext(patch("processor.library",return_value=Mock(return_value=smu)))
        self.enterContext(patch("processor.Processor.load",side_effect=chip.load.side_effect))
        board.user=SimpleNamespace(pw_name="desktop",pw_uid=1000)
        board.history=Mock()
        board.history.blocked.return_value=False
        board.watch=None
        boot.install(Mock(),True)
        board.plan=boot.plan()
        # SIGTERM trifft erst nach Boot-Vorprüfung in der ersten Abkühlphase ein.
        def cancel_cooldown():
            boot.request_stop()
            board.cancel_live()
        with patch("safety.Watch.cooldown",side_effect=cancel_cooldown) as cooldown, \
                patch.object(boot,"stopping",False),patch.object(board,"clock") as clock, \
                patch("sentinel.begin") as begin:
            boot.boot()
            cooldown.assert_called_once()
            clock.assert_not_called()
            begin.assert_not_called()
            self.assertFalse(sentinel.PENDING.exists())
        board.cursor=Mock(return_value="cursor")
        self.enterContext(patch("supervisor.BURSTS",0))
        with patch.object(boot,"stopping",False):
            def stop_early(*_):
                boot.request_stop()
                boot.check_stop()
            board.journal=Mock(side_effect=stop_early)
            boot.boot()
            self.assertEqual((self.folder/"processor.json").read_bytes(),proof)
            self.assertFalse(sentinel.PENDING.exists())
        board.journal=Mock(side_effect=[None,KeyboardInterrupt])
        with patch("baseline.active_tt",side_effect=lambda:board.draft):
            boot.boot()
        event=json.loads((self.folder/"cpu-last.json").read_text())
        self.assertEqual(event["restart"]["errors"],0)
        self.assertEqual(event["status"],"PASS")
        self.assertEqual(board.current,board.original)
        self.assertEqual((self.folder/"processor.json").read_bytes(),proof)
        self.assertFalse(sentinel.PENDING.exists())
        cmd.return_value="inactive"
        boot.disable()
        boot.removed()
        self.assertFalse(boot.installed())

    def test_suite_order_and_restore(self):
        board=Sensors()
        board.current=board.original.copy()
        board.standard=curve.standard_curve(board.raw)
        board.plan.update(total=True,clocks=[1500,1700],seconds=900,suite=True)
        board.watch=safety.Watch(board)
        board.watch.phase("single")
        board.watch.cooldown=Mock()
        base=dict(scale=-9,mhz=3500,profile="known")
        chip=Mock()
        steps=[]
        def load(row,seconds):
            steps.append(row["phase"])
            self.assertEqual(row["mhz"],3500)
            return 1180+row["scale"]*5
        chip.load.side_effect=load
        def gpu():
            self.assertEqual(steps[-1],"daily")
            steps.append("gpu")
            main.scan(self.path,board,board.plan)
        with patch("processor.origin",return_value=base):
            supervisor.run_cpu(board,"suite",self.path,(base,None),gpu,chip)
        result=json.loads((self.folder/"processor.json").read_text())
        self.assertEqual(result["status"],"PASS")
        self.assertIn("mixed",result)
        self.assertEqual(supervisor.validated_live(board,self.path,base),result)
        # Derselbe echte Simulationsablauf muss alle zusätzlichen Hürden von 27
        # bis auf die auf Windows nicht vorhandene Bootkennung erfüllen.
        import suiteboot
        board.history=Mock()
        copy=dict(result,boot="test-boot")
        with patch.object(suiteboot,"STATE",self.path), patch.object(supervisor,"validated_live",return_value=copy):
            self.assertEqual(suiteboot.verify(board,base),copy)
            for key,value in (("action","cpu-uv"),("boot",None),("gaming",None)):
                with patch.dict(copy,{key:value}),self.assertRaises(Stop):
                    suiteboot.verify(board,base)
        self.path.write_bytes(self.path.read_bytes()+b" ")
        with self.assertRaisesRegex(Stop,"GPU report"):
            supervisor.validated_live(board,self.path,base)
        self.assertEqual(steps[-2:],["gpu","daily"])
        self.assertEqual(steps[0],"reference")
        self.assertEqual(result["steps"][0]["scale"],0)
        self.assertFalse(self.path.with_suffix(".verified.json").exists())
        chip.restore.assert_called_once()
        self.assertEqual(board.current,board.original)

    def test_hot_cpu_kills_only_cpu_search(self):
        sensor=Sensors()
        w=safety.Watch(sensor)
        w.phase("single")
        w.cpu_process=Mock(pid=77)
        w.cpu_process.poll.return_value=None
        sensor.cpu=78
        with patch("safety.os.killpg",create=True) as kill,patch("safety.signal.SIGKILL",9,create=True):
            w.poll()
            kill.assert_called_once_with(77,9)
            self.assertTrue(w.cpu_warm.is_set())
            sensor.gpu=76
            with self.assertRaisesRegex(Stop,"reserve single gpu"):
                w.poll()

    def test_mixed_failure_blocks_approval(self):
        board=Sensors()
        board.current=board.original.copy()
        board.standard=curve.standard_curve(board.raw)
        board.plan.update(total=True,clocks=[1500],seconds=900,suite=True)
        base=dict(scale=-9,mhz=3500,profile="known")
        smu=Mock()
        smu.q3_0x43_get_core_freq.return_value=3500
        smu.q3_0x36_get_current_cpu_voltage.return_value=1100
        prepared=(base,Mock(return_value=smu))
        def load(row,seconds):
            return 1180+row["scale"]*5
        with patch("processor.origin",return_value=base),patch("safety.Watch.cooldown"), \
                patch("supervisor.mixed",side_effect=Stop("mixed error")), \
                patch("processor.Processor.load",side_effect=load),self.assertRaisesRegex(Stop,"mixed error"):
            with patch("baseline.backup",return_value={}),patch("baseline.capture",return_value={}), \
                    supervisor.standards(board,prepared) as chip:
                supervisor.run_cpu(board,"suite",self.path,prepared,
                                   lambda:main.scan(self.path,board,board.plan),chip)
        smu.q3_0x50_scale_f_vid_curve.assert_called_with(-9)
        smu.close.assert_called_once()
        self.assertEqual(json.loads((self.folder/"processor.json").read_text())["status"],"STOP")
        self.assertEqual(board.current,board.original)

    def test_monitor_fault_restores_live_mask(self):
        import hashlib
        board=Mock()
        board.dirty=True
        board.plan=dict(limits=[90,85])
        board.temperatures.return_value=dict(cpu=50,gpu=45)
        board.journal.side_effect=Stop("CRASH")
        config=self.folder/"config"
        config.write_bytes(b"initial")
        cpu_sensor=self.folder/"cpu"
        gpu_sensor=self.folder/"gpu"
        with patch("linux.Board",return_value=board),patch("linux.CONFIG",config), \
                patch("linux.channels",return_value=(cpu_sensor,gpu_sensor)), \
                patch("linux.ROOT",self.folder),patch("sentinel.signal.signal"), \
                patch("sentinel.FAULT",self.folder/"fault"),patch("sentinel.CHECK",0.001), \
                self.assertRaisesRegex(Stop,"CRASH"):
            sentinel.monitor("live",hashlib.sha256(b"initial").hexdigest(),[90,85],[15,7,7,7])
        board.restore.assert_called_once()
        self.assertTrue((self.folder/"fault").exists())
        self.assertTrue((self.folder/"live-pending").exists())

    def test_monitor_no_reapply_on_unclean_boot(self):
        (self.folder/"boot-pending").write_text("interrupted")
        with patch("linux.ROOT",self.folder),patch("linux.Board") as board, \
                patch("sentinel.FAULT",self.folder/"fault"),patch("sentinel.signal.signal"), \
                self.assertRaisesRegex(Stop,"unclean"):
            sentinel.monitor("boot","test",[90,85],[15,7,7,7])
        board.assert_not_called()

    def test_repeated_errors_abort(self):
        board=Demo()
        def faulty(row,duration):
            if row["phase"]=="single":
                return dict(errors=1)
            return Demo.test(board,row,duration)
        session=Session(self.path,board,dict(mode="quick",clocks=[1500],limits=[90,85]))
        with patch.object(board,"test",side_effect=faulty),self.assertRaisesRegex(Stop,"repeated"):
            session.execute()
        self.assertFalse(session.data["finished"])
        self.assertEqual(board.current,board.base)

    def test_unconfirmed_boost_never_raises_voltage(self):
        smu=Mock()
        smu.q3_0x43_get_core_freq.return_value=3600
        chip=cpu.Processor(Mock(),dict(scale=0,profile="stock"),smu)
        chip.dirty=True
        with self.assertRaisesRegex(Stop,"rollback MHz"):
            chip.restore()
        smu.q3_0x50_scale_f_vid_curve.assert_not_called()
