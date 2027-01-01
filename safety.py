"""Überwachung über alle Phasen bis zum Ende der Rückstellung, unabhängig von UMR und TT."""
import os
import signal
import threading
import time
from core import Stop

INTERVAL = 0.25  # Sekunden zwischen zwei Temperaturprüfungen
STALE = 2.0  # Sekunden bis ein blockierter Sensor als Ausfall gilt


class Watch:
    """Ein Fehler bleibt bis zum Ende des Laufs verriegelt. Nur die Rückstellung darf weiterlaufen."""
    def __init__(self, board):
        self.board = board
        self.done = threading.Event()
        self.process = None
        self.error = None
        self.last = 0
        self.stats = dict(count=0, cpu=0, gpu=0)
        self.threads = []

    def trip(self, error):
        if not self.error:
            self.error = str(error) or "sensor"
            self.stats["error"] = self.error
        proc = self.process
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
