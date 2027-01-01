"""Automatische Profilübernahme in den Test und Rückkehr ohne echte Hardware."""
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path, PurePosixPath
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import baseline
import processor
import supervisor
from core import Stop
from test_curve import Sensors


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory(dir="."))).resolve()
        self.conf=self.root/"custom.conf"
        self.conf.write_text("[overclock]\nfrequency = 3500\nscale = -23\nmax_temperature = 90\n")
        self.base=dict(service="bc250-smu-oc.service",config=str(self.conf),mhz=3500,
                       scale=-23,profile=hashlib.sha256(self.conf.read_bytes()).hexdigest())
        self.board=Sensors()
        self.board.info.update(kernel="demo",bios="test")
        self.board.original=[15,7,7,7,0,0,0,0,15]
        self.board.current=self.board.original.copy()
        self.board.snapshot=lambda:(self.board.base,self.board.current.copy())
        tt=self.root/"config.toml"
        tt.write_bytes(self.board.raw)
        self.enterContext(patch("linux.CONFIG",tt))
        self.enterContext(patch("linux.ROOT",self.root))
        self.enterContext(patch("baseline.active_tt",return_value=self.board.raw))
        self.enterContext(patch("cpucap.ROOT",self.root))

    def test_auto_profile_without_second_confirmation(self):
        with patch("processor.origin",return_value=self.base),patch("processor.library"), \
                patch("builtins.input",side_effect=AssertionError):
            detected,_=supervisor.prepare(self.board,"full",self.root,True)
        self.assertEqual(detected,self.base)

    def test_no_service_is_not_evidence_for_stock(self):
        with patch("processor.origin",return_value=dict(profile="stock")), \
                patch("builtins.input",return_value="JA"),self.assertRaises(Stop):
            supervisor.prepare(self.board,"quick",self.root,True)

    def test_custom_service_and_ambiguous_source(self):
        names=["cpu-uv.service","bc250-cooling.service"]
        def run(_,operation,*args):
            if operation=="list-units":
                return "\n".join(names)
            unit,_,key,_=args
            self.assertNotIn("cooling",unit)
            if unit not in names:
                return "not-found"
            if key=="LoadState":
                return "loaded"
            return "{ argv[]=/usr/bin/bc250-apply --apply /etc/custom.conf ; }"

        with patch("linux.run",side_effect=run),patch("processor.Path",PurePosixPath), \
                patch("processor.service_profile",side_effect=lambda unit,*_:unit):
            self.assertEqual(processor.origin(),"cpu-uv.service")
            names.append(processor.SERVICE)
            with self.assertRaisesRegex(Stop,"multiple profiles"):
                processor.origin()

    def test_exact_apply_arguments_only(self):
        for command in ("/usr/bin/python3 /opt/tool/bc250_apply.py --apply /etc/custom.conf",
                        "/usr/bin/bc250-apply -a /etc/custom.conf"):
            with patch("processor.Path",PurePosixPath):
                self.assertEqual(str(processor.applied_path("{ argv[]="+command+" ; }")),"/etc/custom.conf")
        for cmd in ("sh -c bc250-apply --apply /etc/custom.conf","bc250-apply --apply ../custom.conf",
                    "bc250-apply --apply /etc/file.conf --install"):
            with self.assertRaises(Stop):
                processor.applied_path("argv[]="+cmd+" ;")

    def test_changed_config_is_rejected(self):
        self.conf.write_text("changed")
        with self.assertRaisesRegex(Stop,"CPU config changed"):
            baseline.backup(self.board,self.base,self.root)

    def test_service_state_and_freshness(self):
        values=dict(LoadState="loaded",Result="success",ExecMainStatus="0",ExecMainCode="1",
                    SubState="dead",NeedDaemonReload="no",ExecMainStartTimestampMonotonic="1000000")
        fake=Mock()
        fake.stat.return_value=SimpleNamespace(st_uid=0,st_mode=0o600,st_size=100,st_mtime=1)
        fake.is_symlink.return_value=False
        fake.read_bytes.return_value=self.conf.read_bytes()
        with patch("processor.Path") as path:
            path.return_value.read_text.return_value="30 20"
            def probe():
                return processor.service_profile("test.service",fake,values.__getitem__)
            self.assertEqual(probe()["scale"],-23)
            fake.stat.return_value.st_mtime=10**11
            with self.assertRaises(Stop):
                probe()
            values["Result"]="failed"
            with self.assertRaises(Stop):
                probe()

    def test_saves_and_reuses_all_files(self):
        first=baseline.backup(self.board,self.base,self.root)
        self.assertEqual(first["cpu.conf"],self.conf.read_bytes())
        self.assertEqual(first,baseline.backup(self.board,self.base,self.root))
        folder,=(self.root/"Sicherungen").iterdir()
        (folder/"cpu.conf").write_bytes(b"corrupt")
        with self.assertRaisesRegex(Stop,"SHA256"):
            baseline.backup(self.board,self.base,self.root)

    def test_incomplete_backup_prevents_write(self):
        with patch("processor.origin",return_value=self.base),patch("safety.Watch.cooldown"), \
                patch("baseline.backup",side_effect=OSError("disk")),patch.object(self.board,"set") as set_mask, \
                self.assertRaises(OSError):
            with supervisor.standards(self.board,(self.base,Mock())):
                self.fail()
        set_mask.assert_not_called()

    def test_interrupt_returns_custom_mask_and_scale(self):
        original=self.board.original.copy()
        smu=Mock()
        smu.q3_0x43_get_core_freq.return_value=3500
        smu.q3_0x36_get_current_cpu_voltage.return_value=1100
        with patch("processor.origin",return_value=self.base),patch("safety.Watch.cooldown"), \
                patch("sentinel.begin") as begin,patch("sentinel.finish") as finish, \
                self.assertRaises(KeyboardInterrupt):
            with supervisor.standards(self.board,(self.base,Mock(return_value=smu)),"quick"):
                self.assertEqual(self.board.current[:4],self.board.base)
                smu.q3_0x50_scale_f_vid_curve.assert_called_once_with(0)
                self.board.set([31]*4)
                self.board.restore()
                self.assertEqual(self.board.current[:4],self.board.base)
                raise KeyboardInterrupt
        begin.assert_called_once()
        finish.assert_called_once()
        self.assertEqual(self.board.current,original)
        smu.q3_0x50_scale_f_vid_curve.assert_called_with(-23)

    def test_running_tt_override_rejected(self):
        with patch("baseline.active_tt",return_value=b"other"),self.assertRaisesRegex(Stop,"TT"):
            baseline.capture(self.board,self.base)
