"""Überwachung ausschließlich für bestätigte Profile. Kein Zugriff auf die Lüftersteuerung."""
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time

import linux as hw
from core import Stop, atomic
from runs import save_json, stamp
from safety import Watch

CURVE_UNIT = Path("/etc/systemd/system/bc250-autotest-curve.service")
LIVE = "bc250-autotest-live"
WATCH_DIR = hw.ROOT/"monitor"
PENDING = hw.ROOT/"test-pending.json"
FAULT = hw.ROOT/"blocked.json"
# Nur die zur Laufzeit benötigten Dateien, nie ein Pfad in einem Benutzerverzeichnis.
FILES = ("sentinel.py","linux.py","core.py","runs.py","curve.py","safety.py","history.py","bridge.sh")
CHECK = 2  # Sekunden zwischen Kernel- und Governorprüfungen


def begin(action):
    """Vor dem ersten Versuch dauerhaft sperren. SIGKILL oder Stromausfall lässt die Datei stehen."""
    if PENDING.exists() or FAULT.exists():
        raise Stop("STOP / 9 / 26")
    save_json(PENDING,dict(action=action,started=stamp()))


def finish():
    PENDING.unlink()


def block(reason):
    save_json(FAULT,dict(reason=str(reason),time=stamp()))


def snapshot(folder):
    """Nach dem Update der Arbeitskopie bleibt der Dienst auf der bestätigten Fassung."""
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    for name in FILES:
        atomic(folder/name,Path(__file__).with_name(name).read_bytes())


def command(kind,limits,target,digest):
    """Eigene Verzeichnisse verhindern einen Versionswechsel im laufenden Dienst."""
    folder=WATCH_DIR/kind
    snapshot(folder)
    return ["/usr/bin/python3","-B","-E","-s",str(folder/"sentinel.py"),kind,
            digest,*map(str,limits),*map(str,target)]


def start_live(board,target):
    """Sitzungsdienst übernimmt den Maskenwechsel und bleibt auch nach Menüende aktiv."""
    board.check_stock()
    cmd=command("live",board.plan["limits"],target,board.info["toml"])
    hw.run("systemd-run","--unit="+LIVE,"--collect","--property=Type=exec",*cmd)
    try:
        for _ in range(60):
            if hw.active(LIVE):
                try:
                    board.check(target)
                    if (hw.ROOT/"live-pending").exists():
                        return
                except Stop:
                    pass
            time.sleep(0.5)
        raise Stop("live / readback")
    except BaseException:
        hw.run("systemctl","stop",LIVE)
        raise


def curve_watch(board,draft):
    """Für die bestätigte TT-Datei auch nach Neustart Temperatur und Kernel prüfen."""
    if CURVE_UNIT.exists() or CURVE_UNIT.is_symlink():
        raise Stop("TT / 11")
    cmd=command("curve",board.plan["limits"],[],hashlib.sha256(draft).hexdigest())
    text=f"""# BC250-CU-AUTOTEST
[Unit]
After={hw.TT}.service
[Service]
Type=exec
ExecStart={' '.join(cmd)}
[Install]
WantedBy=multi-user.target
"""
    atomic(CURVE_UNIT,text.encode())
    hw.run("systemctl","daemon-reload")
    hw.run("systemctl","enable","--now",CURVE_UNIT.name)
    for _ in range(30):
        if hw.active(CURVE_UNIT.stem) and (hw.ROOT/"curve-pending").exists():
            return
        time.sleep(0.5)
    raise Stop("TT monitor")


def remove_curve_watch():
    if CURVE_UNIT.exists():
        if not hw.read(CURVE_UNIT).startswith("# BC250-CU-AUTOTEST"):
            raise Stop(str(CURVE_UNIT))
        hw.run("systemctl","disable","--now",CURVE_UNIT.name)
        CURVE_UNIT.unlink()
        hw.run("systemctl","daemon-reload")
    (hw.ROOT/"curve-pending").unlink(missing_ok=True)


def rollback_curve(digest):
    """Nur den unveränderten eigenen Entwurf zurücknehmen, nie manuell editiertes TT."""
    raw=hw.CONFIG.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise Stop("TT config changed")
    meta=json.loads((hw.ROOT/"previous.json").read_text())
    old=(hw.ROOT/("config-"+meta["before"]+".toml")).read_bytes()
    if meta["after"]!=digest or hashlib.sha256(old).hexdigest()!=meta["before"]:
        raise Stop("TT backup")
    hw.write_config(old)
    hw.run("systemctl","restart",hw.TT)
    if hw.CONFIG.read_bytes()!=old or not hw.active(hw.TT):
        raise Stop("TT rollback")


BOOT_WINDOW=60  # Sekunden kontrollierter Start ohne künstliche Last


def startup(board,watch,kind,target,cursor,running):
    """Während des Starts die bestätigte Maske, beide Sensoren und Kernelmeldungen prüfen."""
    file=hw.ROOT/(kind+"-check.json")
    record=dict(start=stamp(),status="PENDING",target=target,initial=board.temperatures())
    save_json(file,record)
    deadline=time.monotonic()+BOOT_WINDOW
    while time.monotonic()<deadline:
        if not running():
            return cursor
        watch.check()
        board.guard()
        if target:
            board.check(target)
        next_cursor=board.cursor()
        board.journal(cursor,{})
        cursor=next_cursor
        if FAULT.exists():
            raise Stop("profile blocked")
        time.sleep(CHECK)
    watch.check()
    record.update(status="PASS",end=stamp(),peak=watch.stats)
    save_json(file,record)
    return cursor


def monitor(kind,digest,limits,target):
    """Die Startsperre bleibt bis zum geordneten Dienstende erhalten."""
    mark=hw.ROOT/(kind+"-pending")
    running=True
    def stop(*_):
        nonlocal running
        running=False
    signal.signal(signal.SIGTERM,stop)
    board=None
    clean=False
    try:
        if mark.exists() or FAULT.exists() or (kind=="boot" and PENDING.exists()):
            raise Stop("unclean shutdown / 26")
        if hashlib.sha256(hw.CONFIG.read_bytes()).hexdigest()!=digest:
            raise Stop("TT digest")
        board=hw.Board(dict(limits=limits),False)
        board.cpu_path,board.gpu_path=hw.channels()
        board.gpu=board.gpu_path.parent
        watch=Watch(board)
        watch.phase("live")
        with watch:
            board.guard()
            cursor=board.cursor()
            atomic(mark,stamp().encode())
            if target:
                board.check_stock()
                board.set(target)
                board.check(target)
            if kind in ("boot","curve"):
                cursor=startup(board,watch,kind,target,cursor,lambda:running)
            while running:
                watch.check()
                time.sleep(CHECK)
                if running:
                    board.guard()
                    next_cursor=board.cursor()
                    board.journal(cursor,{})
                    cursor=next_cursor
                    if FAULT.exists():
                        raise Stop("profile blocked")
        clean=True
    except BaseException as exc:
        try:
            block(exc)
        finally:
            if kind=="curve":
                rollback_curve(digest)
        raise
    finally:
        if board and board.dirty:
            board.restore()
        if clean:
            mark.unlink(missing_ok=True)


if __name__=="__main__":
    os.umask(0o077)
    os.chdir(Path(__file__).resolve().parent)
    mode,sha,c,g,*values=sys.argv[1:]
    monitor(mode,sha,[int(c),int(g)],list(map(int,values)))
