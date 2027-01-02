"""Überwachung über alle Phasen bis zum Ende der Rückstellung, unabhängig von UMR und TT."""
import os
import signal
import threading
import time
from core import Stop

INTERVAL = 0.25  # Sekunden zwischen zwei Temperaturprüfungen
STALE = 2.0  # Sekunden bis ein blockierter Sensor als Ausfall gilt


# Vorwarnung nur bei anhaltendem Anstieg nahe der individuellen Abschaltgrenze.
# Abstände zur jeweiligen harten Grenze in Kelvin. Gemischte Last nie bis ans Limit treiben.
MARGINS = {"single":10, "mixed":5, "live":5}
EARLY = 2  # K vor dem Einzeltestlimit CPU-Last für den thermischen Rückschritt stoppen
COOL_GAP = 5  # zusätzliche Kelvin Hysterese vor einer neuen Lastphase
COOL_HOLD = 5  # Sekunden stabil unter der Freigabeschwelle
COOL_TIMEOUT = 180  # maximale Abkühlzeit in Sekunden
WINDOW = 2.0  # Sekunden für den Trend
HEADROOM = 6  # °C bis zur harten Grenze
RISE = 1.5  # °C/s über das Messfenster
HORIZON = 3  # Sekunden bis zur voraussichtlichen Grenzverletzung


class Trend:
    """Getrennte Verläufe auswerten. Ein einzelner Sprung reicht nicht."""
    def __init__(self):
        self.samples = []

    def observe(self, now, sample, limits):
        self.samples.append((now, sample))
        while len(self.samples)>1 and self.samples[1][0] <= now-WINDOW:
            self.samples.pop(0)
        start, first = self.samples[0]
        if now-start < WINDOW or len(self.samples)<4:
            return
        middle = self.samples[len(self.samples)//2][1]
        for key, limit in zip(("cpu","gpu"),limits):
            rate = (sample[key]-first[key])/(now-start)
            gap = limit-sample[key]
            if (first[key]<middle[key]<sample[key] and rate>=RISE
                    and gap<=min(HEADROOM,rate*HORIZON)):
                raise Stop(f"THERMAL trend {key} {rate:.1f} C/s")


class Watch:
    """Ein Fehler bleibt bis zum Ende des Laufs verriegelt. Nur die Rückstellung darf weiterlaufen."""
    def __init__(self, board):
        self.board = board
        self.done = threading.Event()
        self.process = None
        self.cpu_process = None
        self.cpu_reader = None
        self.cpu_warm=threading.Event()
        self.error = None
        self.last = 0
        self.stats = dict(count=0, cpu=0, gpu=0)
        self.threads = []
        self.window=None
        self.trend = Trend()

    def phase(self, name):
        """Die relativen Reserven gelten auch für niedrigere, manuell gesetzte Grenzen."""
        limits=self.board.plan["limits"]
        margin=MARGINS[name]
        ceilings=tuple(limit-margin for limit in limits)
        if min(ceilings)<=0:
            raise Stop("thermal reserve")
        self.stats.setdefault("phases",{}).setdefault(name,dict(limits=ceilings,cpu=0,gpu=0))
        self.window=(name,ceilings)
        print(f"{name} · CPU Tctl < {ceilings[0]} °C | GPU Edge < {ceilings[1]} °C",flush=True)

    def adapt(self,cpu_gap):
        """Fehlt der CPU Reserve, die GPU-Suche um bis zu drei Kelvin früher stoppen."""
        if cpu_gap is None:
            return
        extra=min(3,max(0,MARGINS["single"]+3-cpu_gap))
        if extra:
            limits=self.board.plan["limits"]
            ceilings=(limits[0]-MARGINS["single"],limits[1]-MARGINS["single"]-extra)
            self.stats["phases"]["gpu"]=dict(limits=ceilings,cpu=0,gpu=0)
            self.window=("gpu",ceilings)
            print("GPU Edge <",ceilings[1],"°C | CPU Tctl <",ceilings[0],"°C",flush=True)

    def cooldown(self):
        """Kein Lastwechsel, bis beide Kanäle fünf Sekunden unter der Freigabe bleiben."""
        started=time.monotonic()
        since=None
        target=tuple(n-COOL_GAP for n in self.window[1])
        print("Cooldown · CPU / GPU °C",target,flush=True)
        while True:
            self.check()
            now=time.monotonic()
            if now-started>=COOL_TIMEOUT:
                raise Stop("THERMAL cooldown timeout")
            sample=self.board.temperatures()
            if all(sample[k]<value for k,value in zip(("cpu","gpu"),target)):
                if since is None:
                    since=now
                if now-since>=COOL_HOLD:
                    self.check()
                    return
            else:
                since=None
            self.done.wait(INTERVAL)

    def trip(self, error):
        if not self.error:
            self.error = str(error) or "sensor"
            self.stats["error"] = self.error
        for proc in (self.process,self.cpu_process):
            if proc and proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def check(self):
        if self.last and time.monotonic()-self.last > STALE:
            self.trip("sensor timeout")
        if self.error:
            raise Stop(self.error)

    def poll(self):
        sample = self.board.temperatures()
        self.last = time.monotonic()
        for key in ("cpu","gpu"):
            self.stats[key] = max(self.stats[key], sample[key])
        self.stats["count"] += 1
        self.board.check_limits(sample)
        name,limits=self.window or ("live",self.board.plan["limits"])
        if self.window:
            peaks=self.stats["phases"][name]
            for key,limit in zip(("cpu","gpu"),limits):
                peaks[key]=max(peaks[key],sample[key])
                if sample[key]>=limit:
                    raise Stop(f"THERMAL reserve {name} {key} {sample[key]} >= {limit}")
        # Nur bei reiner CPU-Suche frühzeitig die Last wegnehmen. Eine ausgelöste
        # Sicherheitsabschaltung bleibt unabhängig davon bis zum Ende verriegelt.
        proc=self.cpu_process
        rising_cpu=False
        try:
            self.trend.observe(self.last, sample, limits)
        except Stop as exc:
            if not (str(exc).startswith("THERMAL trend cpu ") and name=="single"
                    and proc and proc.poll() is None and sample["gpu"]<limits[1]-HEADROOM):
                raise
            rising_cpu=True
        if (name=="single" and proc and proc.poll() is None
                and (rising_cpu or sample["cpu"]>=limits[0]-EARLY)):
            self.cpu_warm.set()
            self.trend=Trend()
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
        reader=self.cpu_reader
        if reader:
            self.stats["cpu_vid_max"]=max(reader(),self.stats.get("cpu_vid_max",0))

    def loop(self, reader):
        while not self.done.wait(INTERVAL):
            try:
                if reader:
                    self.poll()
                else:
                    # Auch ein blockierendes Lesen in sysfs darf die Last nicht freigeben.
                    self.check()
            except Exception as exc:
                self.trip(exc)

    def __enter__(self):
        self.poll()
        self.board.watch = self
        for reader in (True,False):
            thread = threading.Thread(target=self.loop,args=(reader,),daemon=True)
            thread.start()
            self.threads.append(thread)
        return self

    def __exit__(self, kind, value, trace):
        self.done.set()
        for thread in self.threads:
            thread.join(timeout=STALE)
        self.board.watch = None
        if kind is None:
            self.check()
            try:
                self.poll()
            except Exception as exc:
                self.trip(exc)
                self.check()
