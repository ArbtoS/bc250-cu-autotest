"""Prüft die WGP-Suche mit zwei unterschiedlich ausgelasteten Shader Engines."""
import contextlib
import io
import unittest
from unittest.mock import patch
from core import Demo, Session, Stop, credible, hidden


class Balanced(Demo):
    """Simuliertes Durchsatzmodell. Eine einzelne Ergänzung ist noch nicht messbar."""
    faulty=None
    flat=False

    def test(self,row,duration):
        left,right=[sum(n.bit_count() for n in self.current[k:k+2]) for k in (0,2)]
        rate=24 if self.flat else 4*min(left,right)
        return dict(rate=rate,errors=int(self.faulty in row["extra"]),mad=0,noise=0,fps=rate)


class BalanceTests(unittest.TestCase):
    def scan(self,fault=None,flat=False):
        board=Balanced()
        board.faulty=fault
        board.flat=flat
        with patch.object(Session,"save",lambda s:None),contextlib.redirect_stdout(io.StringIO()):
            s=Session("memory",board,dict(clocks=[1500,1700],mode="full",suite=True,limits=[90,85]))
            s.execute()
        self.assertEqual(board.current,board.base)
        return s

    def test_balance(self):
        s=self.scan()
        self.assertEqual(s.data["best"]["cu"],40)
        for f in (1500,1700):
            rows=[r for r in s.rows.values() if r["mhz"]==f]
            self.assertEqual(sum(r["phase"]=="single" and r["status"]=="CHECK" for r in rows),8)
            self.assertEqual(sum(r["phase"]=="control" for r in rows),8)
            self.assertEqual([r["cu"] for r in rows if r["phase"]=="group"],[28,32,36,40])

    def test_invalid_controls(self):
        for value in (0,-1,float("nan"),float("inf")):
            with self.assertRaises(Stop):
                credible(dict(rate=value,mad=0),dict(rate=125,mad=0),1)

    def test_no_gain(self):
        self.assertEqual(self.scan(flat=True).data["best"]["cu"],24)

    def test_defect(self):
        for fault in hidden(Demo.base):
            s=self.scan(fault)
            self.assertEqual(s.data["best"]["cu"],36)
            self.assertFalse(any(fault in r["extra"] and r["phase"]!="single" for r in s.rows.values()))
