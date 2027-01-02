"""Bestätigtes Profil aus Menü 24 beim Booten über den überwachten Live-Pfad anwenden."""
import hashlib
import json
import os
from pathlib import Path
import re
import signal

import baseline
import linux as hw
import processor as cpu
import sentinel
import supervisor
from core import Stop, VERSION, SOAK, LIMITS, hidden, atomic
from runs import save_json, stamp
# SIGTERM nur an kontrollierten Stellen auswerten. Kein Abbruch mitten im Registerzugriff.
stopping=False


def request_stop(*_):
    global stopping
    stopping=True


def check_stop():
    if stopping or DISABLED.exists():
        raise KeyboardInterrupt

# Eigene Unit und feste Arbeitskopie. Der Original-Governor bleibt auf der Platte unverändert.
UNIT=Path("/etc/systemd/system/bc250-cu-autotest-suite.service")
FOLDER=hw.ROOT/"suite-service"
CONFIG=FOLDER/"approved.json"
STATUS=hw.ROOT/"suite-check.json"
DISABLED=hw.ROOT/"suite-disabled"
STATE=hw.ROOT/"state.json"
TAG="# BC250-CU-AUTOTEST-SUITE v1"
STOP_TIMEOUT=180  # Sekunden für Prozessende, CPU-, GPU- und TT-Rückstellung
FILES=(*sentinel.FILES,"suiteboot.py","baseline.py","cpucap.py","gaming.py","load.py",
       "processor.py","supervisor.py","wavecheck.py")
REPORTS=("state.json","state.draft.toml",supervisor.PROFILE)


def digest(path):
    if path.is_symlink() or not path.is_file():
        raise Stop(str(path))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def installed():
    return UNIT.exists() or UNIT.is_symlink()


def ready():
    """Auch einen abgebrochenen Einzelbetrieb oder fremde Startprofile nicht übergehen."""
    for p in (sentinel.PENDING,sentinel.FAULT,hw.MARK,hw.ROOT/"live-pending",
              hw.ROOT/"curve-pending",sentinel.CURVE_UNIT,sentinel.RECOVERY_UNIT,hw.UNIT):
        if p.exists() or p.is_symlink():
            raise Stop(str(p)+" / 9")
    if hw.active(sentinel.LIVE):
        raise Stop("16")


def verify(board,base):
    """Einen reinen CPU-/GPU-Test, Simulationen und abweichende Berichte ablehnen."""
    board.check_stock()
    proof=supervisor.validated_live(board,STATE,base)
    if proof.get("action")!="suite" or not proof.get("boot") or not proof.get("gaming"):
        raise Stop("24 / PASS")
    gpu=json.loads(STATE.read_text())
    plan,best=gpu["plan"],gpu["best"]
    daily=proof["result"]["daily"]
    summary=proof["gaming"]
    extra=best["extra"]
    if (not plan.get("suite") or not plan.get("total") or plan["mode"]!="full"
            or gpu["hardware"].get("simulation") or gpu.get("active") or gpu.get("abort")
            or best["seconds"]<SOAK["full"] or best["measurements"][0]["errors"]
            or gpu["results"].get(best["key"])!=best
            or len(set(extra))!=len(extra) or not set(extra)<=set(hidden(board.base))
            or best["cu"]!=24+2*len(extra) or daily["scale"]<cpu.MIN_SCALE
            or (summary["cpu"],summary["scale"],summary["cu"],summary["mhz"],summary["mv"])!=
               (daily["mhz"],daily["scale"],best["cu"],best["mhz"],gpu["curve"]["points"][str(best["mhz"])])
            or not 0<proof["mixed"]["cpu_vid"]<cpu.VID_STOP):
        raise Stop("24 / CPU + GPU")
    board.history.guard(dict(best,mv=summary["mv"]))
    # Ein zuvor gemessener SIMD-Nachweis darf beim Booten nicht still entfallen.
    if "hits" in best.get("waves",{}):
        board.wave_available=True
    return proof


def plan():
    """Die beim Test verwendeten Grenzen niemals durch höhere Standardwerte ersetzen."""
    limits=json.loads(STATE.read_text())["plan"]["limits"]
    if len(limits)!=2 or any(type(v) is not int or not 0<v<=m for v,m in zip(limits,LIMITS)):
        raise Stop("CPU / GPU limits")
    return dict(mode="reference",limits=limits,clocks=[cpu.GPU_START])


def unit_text(service):
    """Erst nach TT und dem erkannten CPU-Dienst starten. Kein automatischer Neuversuch."""
    if service and not re.fullmatch(r"[a-zA-Z0-9_.@-]+\.service",service):
        raise Stop("CPU service")
    return f"""{TAG}
[Unit]
Description=BC-250 monitored CPU and GPU profile
After={hw.TT}.service{(" "+service) if service else ""}
Wants={hw.TT}.service{(" "+service) if service else ""}
ConditionPathExists=!{DISABLED}
ConditionPathExists=!{sentinel.PENDING}
ConditionPathExists=!{sentinel.FAULT}
[Service]
Type=exec
WorkingDirectory={FOLDER}
ExecStart=/usr/bin/python3 -B -E -s {FOLDER}/suiteboot.py
Restart=no
KillMode=mixed
TimeoutStopSec={STOP_TIMEOUT}
UMask=0077
[Install]
WantedBy=multi-user.target
"""


def private_folder():
    """Die Dienstkopie darf ausschließlich root gehören und zugänglich sein."""
    info=FOLDER.stat()
    if FOLDER.is_symlink() or info.st_uid or info.st_mode & 0o077:
        raise Stop(str(FOLDER))


def install(confirm,de):
    """Nach erneuter Prüfung nur den nächsten Start einrichten. Keine Last bei der Installation."""
    if installed():
        raise Stop("28")
    ready()
    board=hw.Board(plan())
    base=cpu.origin()
    proof=verify(board,base)
    if base["profile"]=="stock":
        text=("Nur bei unveränderter CPU STOCK eingeben > " if de else
              "Type STOCK only if your CPU is unmodified > ")
        if input(text)!="STOCK":
            raise Stop("CPU source")
    unit=unit_text(base.get("service",""))
    supervisor.show(proof)
    print(("WARNUNG: Bei jedem Systemstart laufen CPU- und GPU-Lasttests ohne Rückfrage. "
           "Ein instabiles Profil kann den Rechner beim Hochfahren einfrieren. "
           "Prüfe die Kühlung. Mit 28 entfernst du den Autostart."
           if de else "WARNING: CPU and GPU load tests run at every boot without prompting. "
           "An unstable profile can freeze the computer during startup. "
           "Check cooling. Use 28 to remove automatic startup."))
    print(("Falls der Rechner beim Start hängt, ergänze im Bootmenü einmalig die Kernelzeile um"
           if de else "If startup hangs, add this to the kernel command line for one boot:"),
          "systemd.mask="+UNIT.name)
    confirm("suite-install")
    ready()
    if cpu.origin()!=base or verify(board,base)!=proof:
        raise Stop("24 / changed")
    baseline.backup(board,base,hw.ROOT)
    FOLDER.mkdir(mode=0o700,exist_ok=True)
    private_folder()
    for name in FILES:
        atomic(FOLDER/name,Path(__file__).with_name(name).read_bytes())
    config=dict(version=VERSION,user=board.user.pw_name,uid=board.user.pw_uid,base=base,
                reports={n:digest(hw.ROOT/n) for n in REPORTS},
                code={n:digest(FOLDER/n) for n in FILES})
    save_json(CONFIG,config)
    if verify(board,base)!=proof:
        raise Stop("24 / changed")
    # Erst nach erfolgreichem enable entsperren. Bei Stromausfall bleibt die Unit inaktiv.
    atomic(DISABLED,b"install\n")
    atomic(UNIT,unit.encode())
    try:
        hw.run("systemctl","daemon-reload")
        hw.run("systemctl","enable",UNIT.name)
        if hw.run("systemctl","is-enabled",UNIT.name)!="enabled":
            raise Stop("systemctl enable")
        save_json(STATUS,dict(start=stamp(),status="ENABLED"))
        DISABLED.unlink()
    except BaseException:
        disable()
        raise
    print("OK",UNIT.name)


def disable():
    """Vor dem Warten auf die Live-Sperre den Dienst geordnet anhalten."""
    if not installed():
        return
    if UNIT.is_symlink() or not UNIT.read_text().startswith(TAG+"\n"):
        raise Stop(str(UNIT))
    atomic(DISABLED,b"stop\n")
    hw.run("systemctl","disable","--now",UNIT.name,timeout=STOP_TIMEOUT+30)
    # Eine noch laufende Wiederherstellung darf nicht vom nächsten Test überholt werden.
    state=hw.run("systemctl","show",UNIT.name,"-p","ActiveState","--value")
    if state not in ("inactive","failed"):
        raise Stop(state)
    UNIT.unlink()
    hw.run("systemctl","daemon-reload")


def removed():
    """Deaktiviert ist keine Bestätigung der Rückstellung nach einem Absturz."""
    if installed() or hw.active(UNIT.stem):
        raise Stop("28")
    if any(p.exists() for p in (sentinel.PENDING,sentinel.FAULT,hw.OVERRIDE,hw.TEMP,hw.FIXED)):
        raise Stop("STOP / 9 / 19 / 26")
    save_json(STATUS,dict(start=stamp(),status="DISABLED"))
    print("OK",UNIT.name,"OFF")


def recovered():
    """Nach Menü 19 nur einen nachweislich beendeten TT-Stopp als erledigt anzeigen."""
    if STATUS.exists() and json.loads(STATUS.read_text())["status"]=="TT_STOP_PENDING":
        if baseline.active_tt()!=hw.CONFIG.read_bytes():
            raise Stop("TT / 19")
        removed()


def config_checked():
    """Nur die bestätigte Arbeitskopie mit den unveränderten Testergebnissen verwenden."""
    private_folder()
    if UNIT.is_symlink() or CONFIG.is_symlink():
        raise Stop("28")
    cfg=json.loads(CONFIG.read_text())
    if (cfg["version"]!=VERSION or not cfg["uid"]
            or UNIT.read_text()!=unit_text(cfg["base"].get("service",""))
            or cfg["code"]!={n:digest(FOLDER/n) for n in FILES}
            or cfg["reports"]!={n:digest(hw.ROOT/n) for n in REPORTS}):
        raise Stop("24 / changed")
    return cfg


def boot():
    """Mit exklusiver Projektsperre denselben Prüf- und Rückweg wie Menü 25 nehmen."""
    if stopping or DISABLED.exists():
        return
    ready()
    cfg=config_checked()
    os.environ["SUDO_USER"]=cfg["user"]
    board=hw.Board(plan())
    if board.user.pw_uid!=cfg["uid"] or not os.access("/usr/bin/stress-ng",os.X_OK):
        raise Stop("user / stress-ng")
    base=cpu.origin()
    if base!=cfg["base"]:
        raise Stop("CPU profile changed")
    verify(board,base)
    prepared=base,cpu.library(hw.ROOT)
    ready()
    config_checked()
    board.boot_service=True
    board.defer_approval=True
    if stopping or DISABLED.exists():
        return
    board.cancel_live=check_stop
    try:
        with supervisor.standards(board,prepared,"cpu-live") as chip:
            board.cancel_live=check_stop
            try:
                check_stop()
                supervisor.run_cpu(board,"cpu-live",STATE,prepared,None,chip)
            finally:
                board.cancel_live=None
    except KeyboardInterrupt:
        # standards entfernt die Sperre erst nach Rückleseprüfung und Sensorabschluss.
        if (not stopping and not DISABLED.exists()) or sentinel.PENDING.exists() or sentinel.FAULT.exists():
            raise
    finally:
        board.cancel_live=None


def run():
    """Beim Neustart nie den interaktiven Dialog oder einen vorigen Fehlstart überspringen."""
    import fcntl
    os.umask(0o077)
    for name in ("UMR","UMR_ASIC","UMR_INSTANCE","BASH_ENV","ENV"):
        os.environ.pop(name,None)
    with (hw.ROOT/"lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        signal.signal(signal.SIGTERM,request_stop)
        signal.signal(signal.SIGINT,request_stop)
        try:
            save_json(STATUS,dict(start=stamp(),status="CHECKING"))
            boot()
            save_json(STATUS,dict(start=stamp(),status="TT_STOP_PENDING" if hw.TEMP.exists() else "STOPPED"))
        except BaseException as exc:
            # Auch ein Abbruch vor dem ersten Lasttest darf keine Startschleife bilden.
            sentinel.block("suite / "+(str(exc) or type(exc).__name__))
            save_json(STATUS,dict(start=stamp(),status="BLOCKED"))
            raise


if __name__=="__main__":
    run()
