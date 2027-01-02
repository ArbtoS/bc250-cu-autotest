"""Überwachung über alle Phasen bis zum Ende der Rückstellung, unabhängig von UMR und TT."""
from contextlib import contextmanager
import subprocess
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


# Die Python-Signalbehandlung läuft nur im Hauptthread. Keine Signalmaske
# vererben, sonst könnte auch das Lastprogramm Abbruchsignale blockieren.
_defer=0
_pending=False


def interrupt(*_):
    """Abbruch nur im kurzen Startfenster und während der Bereinigung zurückstellen."""
    global _pending
    if _defer:
        _pending=True
        return
    raise KeyboardInterrupt


@contextmanager
def uninterrupted():
    """Auch wiederholtes Strg+C darf keine halbe Prozessregistrierung hinterlassen."""
    global _defer,_pending
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    _defer+=1
    deliver=False
    try:
        yield
    finally:
        _defer-=1
        if not _defer and _pending:
            _pending=False
            deliver=True
    if deliver:
        raise KeyboardInterrupt


@contextmanager
def protected_change(board,rollback,phase=None):
    """Bei Fehler vor dem Abschalten der Sensoren zurückstellen, genau einmal."""
    watch=Watch(board)
    if phase:
        watch.phase(phase)
    restored=False
    try:
        with watch:
            try:
                yield watch
                watch.check()
            except BaseException:
                with uninterrupted():
                    restored=True
                    rollback()
                raise
    except BaseException:
        if not restored:
            # Fehler beim Eintritt oder der letzten Messung am Kontextende.
            # Eine bereits installierte Kurve auch bei Sensorfehler zurücknehmen.
            with uninterrupted(), Watch(board,recovery=True):
                rollback()
        raise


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
    def __init__(self, board,recovery=False):
        self.recovery=recovery  # Nur Rückstellung trotz Sensorfehler, nie Last zulassen.
        self.board = board
        self.done = threading.Event()
        self.process = None
        self.cpu_process = None
        self.cpu_reader = None
        self.gpu_reader = None
        self.cpu_warm=threading.Event()
        self.error = None
        self.last = 0
        self.stats = dict(count=0, cpu=0, gpu=0)
        self.threads = []
        self.window=None
        self.trend = Trend()
        self._reading=threading.Lock()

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
            if getattr(self.board,"cancel_live",None):
                self.board.cancel_live()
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

    def _stop(self,proc):
        """Die gesamte eigene Prozessgruppe beenden, auch bei parallelem Lastende."""
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass

    def _reap(self,slot,proc):
        """Erst nach bestätigtem Prozessende den Platz wieder freigeben."""
        with uninterrupted():
            self._stop(proc)
            proc.wait()
            if getattr(self,slot) is proc:
                setattr(self,slot,None)

    @contextmanager
    def workload(self,slot,args,**options):
        """Nur unter dem aktuellen Wächter starten. Jeder Rückweg räumt die Last auf."""
        proc=None
        try:
            with uninterrupted():
                self.check()
                if self.recovery or self.done.is_set() or self.board.watch is not self or getattr(self,slot) is not None:
                    raise Stop("load blocked")
                if slot=="cpu_process":
                    self.cpu_warm.clear()
                # Ein während Popen eintreffender Alarm wird unmittelbar nach
                # Registrierung erneut geprüft. Der Sensorpfad wartet nie auf Popen.
                proc=subprocess.Popen(args,start_new_session=True,**options)
                setattr(self,slot,proc)
                self.check()
                if self.done.is_set() or self.board.watch is not self:
                    raise Stop("load stopped")
            yield proc
        finally:
            if proc is not None:
                self._reap(slot,proc)

    def trip(self, error):
        if not self.error:
            self.error = str(error) or "sensor"
            self.stats["error"] = self.error
        for proc in (self.process,self.cpu_process):
            self._stop(proc)

    def check(self):
        if self.last and time.monotonic()-self.last > STALE:
            self.trip("sensor timeout")
        if self.error:
            raise Stop(self.error)

    def poll(self):
        # Abschlussmessung und Hintergrundleser dürfen den Trend nicht parallel ändern.
        if not self._reading.acquire(timeout=STALE):
            raise Stop("sensor timeout")
        try:
            self._read()
        finally:
            self._reading.release()

    def _read(self):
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
        reader=self.gpu_reader
        if reader:
            freq,mv=reader()
            if mv is not None:
                self.stats["gpu_mv_max"]=max(mv,self.stats.get("gpu_mv_max",0))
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
        if self.recovery:
            # Keine synchrone Sensormessung vor einer dringenden Rückstellung blockieren.
            self.last=time.monotonic()
        else:
            self.poll()
        self.board.watch = self
        for reader in (True,False):
            thread = threading.Thread(target=self.loop,args=(reader,),daemon=True)
            thread.start()
            self.threads.append(thread)
        return self

    def __exit__(self, kind, value, trace):
        """Auch bei Abbruch registrierte Last vor dem Ende der Überwachung entfernen."""
        with uninterrupted():
            try:
                for slot in ("process","cpu_process"):
                    proc=getattr(self,slot)
                    if proc is not None:
                        self._reap(slot,proc)
                if kind is None and not self.recovery:
                    self.check()
                    self.poll()
                    self.check()
            finally:
                self.done.set()
                for thread in self.threads:
                    thread.join(timeout=STALE)
                self.board.watch=None
            if kind is None:
                self.check()
