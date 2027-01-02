"""Optionale CPUFreq-Obergrenze. Niemals den Governor oder den Leerlauftakt ändern."""
import os
from pathlib import Path
from core import Stop

FLOOR = 3200  # MHz, kleinster zulässiger Testpunkt
DOWN = 100  # MHz je thermischem Rückschritt
ROOT = Path("/sys/devices/system/cpu/cpufreq")


class Cap:
    """Nur vollständige, unveränderte Linux-Policies setzen und jede Änderung zurücklesen."""
    def __init__(self):
        self.original={}
        self.last={}

    def supported(self, mhz):
        if not FLOOR<=mhz<3500 or mhz%DOWN:
            return False
        covered=set()
        for folder in ROOT.glob("policy[0-9]*"):
            maximum=folder/"scaling_max_freq"
            minimum=folder/"scaling_min_freq"
            choices=folder/"scaling_available_frequencies"
            if not maximum.is_file() or not minimum.is_file():
                return False
            if (int(minimum.read_text())>mhz*1000 or int(maximum.read_text())<mhz*1000
                    or not os.access(maximum,os.W_OK)
                    or (choices.exists() and str(mhz*1000) not in choices.read_text().split())):
                return False
            covered.update(map(int,(folder/"affected_cpus").read_text().split()))
        return bool(covered) and covered==set(range(os.cpu_count()))

    def set(self, mhz, *, curve_active=False):
        """Bei aktivem UV darf ausschließlich Processor.restore die Obergrenze aufheben."""
        if not self.supported(mhz):
            raise Stop("CPUFreq unavailable")
        try:
            for path in ROOT.glob("policy[0-9]*/scaling_max_freq"):
                current=int(path.read_text())
                if path in self.last and current!=self.last[path]:
                    raise Stop("CPUFreq conflict")
                self.original.setdefault(path,current)
                self.last[path]=mhz*1000
                path.write_text(str(mhz*1000))
                actual=int(path.read_text())
                if actual!=mhz*1000:
                    self.last[path]=actual
                    raise Stop("CPUFreq readback")
            if not self.last or not self.supported(mhz):
                raise Stop("CPUFreq topology")
        except BaseException:
            if not curve_active:
                self.restore()
            raise

    def check(self):
        if any(int(p.read_text())!=f for p,f in self.last.items()):
            raise Stop("CPUFreq changed")

    def restore(self):
        failed=[]
        for path,old in list(self.original.items()):
            try:
                current=int(path.read_text())
                if current!=old:
                    if current!=self.last[path]:
                        raise Stop("CPUFreq conflict")
                    path.write_text(str(old))
                if int(path.read_text())!=old:
                    raise Stop("CPUFreq rollback")
                del self.last[path],self.original[path]
            except (OSError,ValueError,Stop):
                failed.append(str(path))
        if failed:
            raise Stop("CPUFreq rollback "+str(failed))
