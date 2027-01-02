"""Dauerhafte Suchgrenzen für Menü, Simulation und Startdienst."""
import json
from pathlib import Path
from core import LIMITS, MAX_GPU, Stop, atomic

# Lesbar für die Simulation. Nur das Hauptprogramm unter der Systemschreibsperre schreibt.
FILE = Path("/etc/bc250-cu-autotest-limits.json")
# Schlüssel, Standard, zulässige Werte, Einheit und Bezeichnung für beide Sprachen.
# Scale braucht zwei Schritte Reserve und danach noch eine echte Absenkung.
FIELDS = (
    ("cpu_temp",LIMITS[0],range(16,LIMITS[0]+1),"°C","CPU-Temperatur","CPU temperature"),
    ("gpu_temp",LIMITS[1],range(16,LIMITS[1]+1),"°C","GPU-Temperatur","GPU temperature"),
    ("cpu_mhz",3600,(3200,3300,3400,3500,3525,3550,3575,3600),"MHz",
     "CPU-Takt (über 3500 nur mit 23)","CPU clock (above 3500 only in 23)"),
    ("gpu_mhz",MAX_GPU,range(1500,MAX_GPU+1,50),"MHz","GPU-Takt","GPU clock"),
    ("cu",40,range(24,41,2),"CU","Aktive CUs","Active CUs"),
    ("cpu_scale",-50,range(-50,-2),"Scale","CPU-Absenkung","CPU undervolting"),
    ("gpu_uv",40,range(0,41,5),"mV","GPU-Absenkung","GPU voltage reduction"),
)
DEFAULTS = {key:value for key,value,*_ in FIELDS}


def validate(values):
    """Unvollständige oder handgeänderte Dateien dürfen keine Grenze lockern."""
    if not isinstance(values,dict) or values.keys()!=DEFAULTS.keys():
        raise Stop("limits.json / 30")
    for key,_,choices,*_ in FIELDS:
        if type(values[key]) is not int or values[key] not in choices:
            raise Stop(f"{key} / 29 / 30")
    return values


def read():
    if FILE.is_symlink():
        raise Stop(str(FILE))
    try:
        return validate(json.loads(FILE.read_text(encoding="utf8")))
    except FileNotFoundError:
        return DEFAULTS.copy()
    except ValueError as exc:
        raise Stop("limits.json / 30") from exc


def configure(reset,tr):
    """Alle Eingaben zusammen bestätigen. Bei Abbruch bleibt die bisherige Datei erhalten."""
    values=DEFAULTS.copy() if reset else read()
    if not reset:
        print(tr("Enter behält den aktuellen Wert. Der Standard steht in Klammern.",
                 "Enter keeps the current value. Defaults are in parentheses."))
    for key,default,choices,unit,de,en in FIELDS:
        label=tr(de,en)
        if reset:
            print(label,default,unit)
            continue
        options=(f"{choices[0]} … {choices[-1]} / Δ {choices.step}" if isinstance(choices,range)
                 else ", ".join(map(str,choices)))
        while True:
            answer=input(f"{label} [{options}] {unit} ({default}) · {values[key]} > ").strip()
            if not answer:
                break
            try:
                value=int(answer.replace("−","-"))
                if value in choices:
                    values[key]=value
                    break
            except ValueError:
                pass
            print(tr("Bitte einen Wert aus der angezeigten Reihe eingeben.",
                     "Choose a value from the displayed range."))
    print(tr("Bei geänderten Grenzen musst du das Profil neu testen.",
             "If limits change, test the profile again."))
    if input(tr("Grenzen speichern? JA > ","Save limits? YES > "))!=tr("JA","YES"):
        raise Stop(tr("Abgebrochen","Cancelled"))
    if FILE.is_symlink() or FILE.with_suffix(".json.new").is_symlink():
        raise Stop(str(FILE))
    atomic(FILE,json.dumps(validate(values),indent=2).encode())
    FILE.chmod(0o644)
    if read()!=values:
        raise Stop(str(FILE))
    print("OK",FILE)
