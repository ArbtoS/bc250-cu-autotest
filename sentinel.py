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
from safety import Watch, protected_change, uninterrupted

CURVE_UNIT = Path("/etc/systemd/system/bc250-autotest-curve.service")
RECOVERY_UNIT = CURVE_UNIT.with_name("bc250-autotest-recover.service")
LIVE = "bc250-autotest-live"
WATCH_DIR = hw.ROOT/"monitor"
PENDING = hw.ROOT/"test-pending.json"
FAULT = hw.ROOT/"blocked.json"
# Nur die zur Laufzeit benötigten Dateien, nie ein Pfad in einem Benutzerverzeichnis.
FILES = ("sentinel.py","bounds.py","linux.py","core.py","runs.py","curve.py","safety.py","history.py","bridge.sh")
CHECK = 2  # Sekunden zwischen Kernel- und Governorprüfungen


def owner(pid):
    """Bootkennung und Prozessstart verhindern eine Freigabe bei wiederverwendeter PID."""
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    start=Path(f"/proc/{int(pid)}/stat").read_text().rsplit(")",1)[1].split()[19]
    return [boot,start]


def begin(action):
    """Vor dem ersten Versuch dauerhaft sperren. SIGKILL oder Stromausfall lässt die Datei stehen."""
    if PENDING.exists() or FAULT.exists():
        raise Stop("STOP / 9 / 26")
    record=dict(action=action,started=stamp())
    if action=="accept-curve":
        record.update(pid=os.getpid(),owner=owner(os.getpid()))
    save_json(PENDING,record)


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


def prepare_curve(board,draft):
    """Erst die Wiederherstellung vor TT und den Wächter einrichten, dann die Datei ändern."""
    if any(p.exists() or p.is_symlink() for p in (CURVE_UNIT,RECOVERY_UNIT)):
        raise Stop("TT / 11")
    digest=hashlib.sha256(draft).hexdigest()
    cmd=command("curve",board.plan["limits"],[],digest)
    pre=cmd.copy()
    pre[5]="recover"
    for unit,order,kind,args in (
            (RECOVERY_UNIT,"Before","oneshot",pre),(CURVE_UNIT,"After","exec",cmd)):
        # RequiredBy erzeugt die Abhängigkeit auch für einen direkten TT-Start.
        install="RequiredBy="+hw.TT+".service" if unit==RECOVERY_UNIT else "WantedBy=multi-user.target"
        text=f"""# BC250-CU-AUTOTEST
[Unit]
{order}={hw.TT}.service
[Service]
Type={kind}
ExecStart={' '.join(args)}
[Install]
{install}
"""
        atomic(unit,text.encode())
    hw.run("systemctl","daemon-reload")
    for unit in (RECOVERY_UNIT,CURVE_UNIT):
        hw.run("systemctl","enable",unit.name)
        hw.run("systemctl","is-enabled",unit.name)
    requires=hw.run("systemctl","show",hw.TT+".service","-p","Requires","--value")
    if RECOVERY_UNIT.name not in requires.split():
        raise Stop("TT recovery dependency")
    # Auch die von systemd erstellten Verknüpfungen vor dem Profilwechsel sichern.
    os.sync()


def curve_watch():
    """Die lokale Überwachung erst nach bestätigter Übergabe beenden."""
    hw.run("systemctl","start",CURVE_UNIT.name)
    for _ in range(30):
        if hw.active(CURVE_UNIT.stem) and (hw.ROOT/"curve-pending").exists():
            return
        time.sleep(0.5)
    raise Stop("TT monitor")


def stop_curve_watch():
    """Nur den eigenen Kurvenwächter stoppen. Der TT-Vorstartschutz bleibt aktiv."""
    if CURVE_UNIT.is_symlink():
        raise Stop(str(CURVE_UNIT))
    if CURVE_UNIT.exists():
        if not hw.read(CURVE_UNIT).startswith("# BC250-CU-AUTOTEST"):
            raise Stop(str(CURVE_UNIT))
        hw.run("systemctl","stop",CURVE_UNIT.name)
        if hw.active(CURVE_UNIT.stem):
            raise Stop(str(CURVE_UNIT))


def remove_curve_watch():
    """Nur eigene Dienste entfernen. Der Vorstartschutz wird zuletzt entfernt."""
    for unit in (CURVE_UNIT,RECOVERY_UNIT):
        if unit.exists():
            if unit.is_symlink() or not hw.read(unit).startswith("# BC250-CU-AUTOTEST"):
                raise Stop(str(unit))
            hw.run("systemctl","disable","--now",unit.name)
            unit.unlink()
            hw.run("systemctl","daemon-reload")
    # Nur der Wächter selbst entfernt seinen Marker nach sauberem Ende.
    # Nach einem Absturz archiviert erst Menü 26 die verbliebene Sperre.


def recover_before_tt(digest):
    """Vor dem TT-Start nur einen eigenen, unterbrochenen Entwurf auf der Platte ersetzen."""
    if hashlib.sha256(hw.CONFIG.read_bytes()).hexdigest()!=digest:
        return
    locked=FAULT.exists() or (hw.ROOT/"curve-pending").exists()
    if PENDING.exists():
        pending=json.loads(PENDING.read_text())
        try:
            # Nur der laufende, bestätigte Installationsvorgang darf den
            # neuen Entwurf beim eigenen TT-Neustart erstmals laden.
            installing=(pending.get("action")=="accept-curve"
                        and pending["owner"]==owner(pending["pid"]))
        except (OSError,ValueError,KeyError,IndexError):
            installing=False
        locked=locked or not installing
    if locked:
        rollback_curve(digest,restart=False)
        block("TT / interrupted startup / 26")
    else:
        checked_backup(digest)


def checked_backup(digest):
    """Auch bei regulärem Dienststart auf eine intakte Rückfallkurve bestehen."""
    meta=json.loads((hw.ROOT/"previous.json").read_text())
    old=(hw.ROOT/("config-"+meta["before"]+".toml")).read_bytes()
    if meta["after"]!=digest or hashlib.sha256(old).hexdigest()!=meta["before"]:
        raise Stop("TT backup")
    return old


def rollback_curve(digest,restart=True):
    """Nur den unveränderten eigenen Entwurf zurücknehmen, nie manuell editiertes TT."""
    raw=hw.CONFIG.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise Stop("TT config changed")
    old=checked_backup(digest)
    hw.write_config(old)
    if restart:
        hw.run("systemctl","restart",hw.TT)
    if hw.CONFIG.read_bytes()!=old or (restart and not hw.active(hw.TT)):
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
    protected=False
    try:
        locked=mark.exists() or FAULT.exists() or (kind=="boot" and PENDING.exists())
        if locked and kind!="curve":
            raise Stop("unclean shutdown / 26")
        if hashlib.sha256(hw.CONFIG.read_bytes()).hexdigest()!=digest:
            raise Stop("TT digest")
        board=hw.Board(dict(limits=limits),False)
        board.cpu_path,board.gpu_path=hw.channels()
        board.gpu=board.gpu_path.parent
        def rollback():
            if kind=="curve":
                rollback_curve(digest)
        protected=True
        with protected_change(board,rollback,"live") as watch:
            try:
                if locked:
                    raise Stop("unclean shutdown / 26")
                raw=hw.CONFIG.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=digest:
                    raise Stop("TT digest")
                board.monitor_tt(raw)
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
            finally:
                # Die eigene Maske bei regulärem Dienstende und bei Alarm
                # zurücksetzen, solange beide Messkanäle noch überwacht werden.
                if board.dirty:
                    with uninterrupted():
                        board.restore()
        clean=True
    except BaseException as exc:
        try:
            block(exc)
        finally:
            # Auch wenn die Initialisierung vor der Sensorbindung scheitert,
            # darf die bestätigte eigene TT-Kurve nicht ungeprüft aktiv bleiben.
            # Ohne gültige Kanäle gibt es dabei keinen Temperaturnachweis.
            if kind=="curve" and not protected and hashlib.sha256(hw.CONFIG.read_bytes()).hexdigest()==digest:
                with uninterrupted():
                    rollback_curve(digest)
        raise
    finally:
        if clean:
            mark.unlink(missing_ok=True)


if __name__=="__main__":
    os.umask(0o077)
    os.chdir(Path(__file__).resolve().parent)
    mode,sha,c,g,*values=sys.argv[1:]
    if mode=="recover":
        recover_before_tt(sha)
    else:
        monitor(mode,sha,[int(c),int(g)],list(map(int,values)))
