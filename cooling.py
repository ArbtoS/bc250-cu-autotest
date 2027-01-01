"""Lüfterdienst optional erkennen und seine Sensoren ohne Änderungen am Dienst vergleichen."""
import os
from pathlib import Path
import re
import subprocess
import time
from core import Stop

# Nur ein lokaler Erkennungskandidat. Ein fehlender Dienst ist keine Voraussetzung.
CANDIDATE = "bc250-fancurve.service"
WINDOW = 6.0  # Sekunden für die Stichprobe offener sysfs-Dateien
INTERVAL = 0.02  # Sekunden zwischen Stichproben
MAX_SCRIPT = 256 * 1024  # Bytes, keine Binärdateien oder vollständigen Inhalte ausgeben
PROC = Path("/proc")


def service_info(unit):
    """Einen fehlenden Dienst von einem fehlgeschlagenen systemd-Aufruf unterscheiden."""
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.@-]*\.service",unit):
        raise Stop("systemd .service")
    result=subprocess.run(["systemctl","show",unit,"-p","LoadState","-p","ActiveState",
                           "-p","UnitFileState","-p","MainPID"],text=True,capture_output=True,timeout=5)
    info=dict(line.split("=",1) for line in result.stdout.splitlines() if "=" in line)
    if info.get("LoadState")=="not-found":
        return {}
    if result.returncode or not info.get("ActiveState"):
        raise Stop("systemctl show "+unit)
    return info


def optional_service():
    """Nur laufende Dienste überwachen. Ausgefallene oder erwartete Dienste sperren die Last."""
    info=service_info(CANDIDATE)
    if not info:
        return None
    if info["ActiveState"]=="active":
        return CANDIDATE
    if (info["ActiveState"]=="inactive" and
            info.get("UnitFileState") in {"disabled","masked","masked-runtime"}):
        return None
    raise Stop("systemctl status "+CANDIDATE)


def boot_dependencies(unit):
    """Eine zusätzlich geschützte Lüfterregelung muss bereits laufen. Keinen Fremddienst starten."""
    if not unit:
        return ""
    if unit!=CANDIDATE:
        raise Stop("fan unit")
    return f"After={unit}\nRequisite={unit}\n"


def observed(pid,seconds=WINDOW):
    """Offene Temperaturdateien des Dienstes und kurzlebiger Kindprozesse stichprobenartig erfassen."""
    found=set()
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        main=PROC/str(pid)
        try:
            children=(main/"task"/str(pid)/"children").read_text().split()
        except OSError:
            children=[]
        for proc in [main]+[PROC/n for n in children[:32] if n.isdecimal()]:
            try:
                for fd in (proc/"fd").iterdir():
                    try:
                        path=os.readlink(fd)
                    except OSError:
                        continue
                    if re.fullmatch(r"/sys/[^ ]*/hwmon[0-9]+/temp[0-9]+_input",path):
                        found.add(Path(path))
            except OSError:
                continue
        time.sleep(INTERVAL)
    return found


def hints(pid):
    """Nur bekannte Sensornamen aus dem gestarteten lokalen Textskript übernehmen."""
    try:
        args=(PROC/str(pid)/"cmdline").read_bytes().split(b"\0")
        for arg in args[:4]:
            path=Path(os.fsdecode(arg))
            if not path.is_absolute() or path.suffix not in (".py",".sh",""):
                continue
            path=path.resolve()
            if not any(path.is_relative_to(base) for base in ("/usr","/opt","/etc","/var/usrlocal")):
                continue
            if not path.is_file() or path.stat().st_size>MAX_SCRIPT:
                continue
            text=path.read_bytes()
            if b"\0" in text or not (path.suffix or text.startswith(b"#!")):
                continue
            return extract(text.decode(errors="replace"))
    except OSError:
        pass
    return []


def extract(text):
    """Erwähnungen sind kein Laufzeitnachweis. Keine Pfade oder Befehlszeilen ausgeben."""
    sensor_names=re.findall(r"\b(?:amdgpu|k10temp|Tctl|Tdie|edge|junction|temp\d+_(?:input|label))\b",text,re.I)
    return sorted(set(x.lower() for x in sensor_names))


def compare(cpu,gpu,unit,de):
    """Lesender Abgleich. Nur identische physische Dateipfade als Treffer melden."""
    info=service_info(unit)
    status=info.get("ActiveState","not-found")
    print(unit,status)
    pid=int(info.get("MainPID","0"))
    if status!="active" or not pid:
        print("Kein laufender Prozess zum Abgleich." if de else "No running process to compare.")
        return
    names=hints(pid)
    if names:
        print("Skripthinweise, unbestätigt" if de else "Script hints, unconfirmed",", ".join(names))
    found=observed(pid)
    current=service_info(unit)
    if current.get("MainPID")!=str(pid) or current.get("ActiveState")!="active":
        raise Stop("PID / "+unit)
    for name,path in (("CPU Tctl",cpu),("GPU edge",gpu)):
        if path.resolve() in found:
            print(name,"identischer offener Kanal" if de else "same open channel")
        else:
            print(name,"offen, kein Nachweis" if de else "unverified, not observed")
    for path in sorted(found-{cpu.resolve(),gpu.resolve()}):
        print("Weiterer Kanal" if de else "Additional channel",path)
