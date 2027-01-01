"""Terminalmenü, getrennte Ergebnisräume und ausdrücklich bestätigte Live-Aktionen."""
import argparse
import json
import os
import signal
import sys
import time
from pathlib import Path
from core import CLOCKS, LIMITS, NAMES, VERSION, Demo, Session, Stop, atomic, hidden, mask

DE = os.getenv("LANG","").startswith("de")
DEMO = Path(".simulation.json")
ACTIONS = {
    "check": ("System prüfen", "Check system"),
    "fan-check": ("Lüftersensoren abgleichen", "Compare fan sensors"),
    "sensors": ("Temperaturkanäle anzeigen", "Show temperature channels"),
    "quick": ("Schnelltest", "Quick scan"),
    "full": ("Automatischer Volltest", "Automatic full scan"),
    "tune": ("Kombitest mit Spannungsentwurf", "Combined scan and voltage draft"),
    "accept-curve": ("Geprüften TT-Entwurf übernehmen", "Install tested TT draft"),
    "undo-curve": ("Vorherige TT-Kurve wiederherstellen", "Restore previous TT curve"),
    "resume": ("Test fortsetzen", "Resume scan"),
    "single": ("Ein WGP erneut testen", "Retest one WGP"),
    "report": ("Ergebnisse anzeigen", "Show results"),
    "apply": ("Bestes Ergebnis live anwenden", "Apply best result live"),
    "stock": ("24 CU wiederherstellen", "Restore 24 CU"),
    "persist": ("Bestes Ergebnis für den Start speichern", "Persist best result"),
    "remove": ("Eigene Startautomatik entfernen", "Remove autotest boot service"),
    "recover": ("Temporäres TT-Profil entfernen", "Recover TT profile"),
    "editor": ("Originalen WGP-Editor öffnen", "Open upstream WGP editor"),
    "demo": ("Simulation ohne Hardware", "Simulate without hardware")}


def tr(de,en):
    return de if DE else en


def confirm(action):
    print(tr(*ACTIONS[action]))
    print(tr("Risiko eines Systemstillstands. Arbeit sichern und Spiele schließen.",
             "Hard lock possible. Save work and close games."))
    if input(tr("Mit JA bestätigen > ","Type YES > "))!=tr("JA","YES"):
        raise Stop(tr("Abgebrochen","Cancelled"))


def report(data):
    """Pro Takt eine Matrix. Nur abgeschlossene Läufe zeigen ein Endergebnis."""
    base = data["hardware"]["base"]
    rows = data["results"]
    lines = [data["version"], tr("Werk", "Stock")+" = D | -- = UNTESTED | SE.SH / WGP",
             "SPI "+str(data.get("original",base)[:4])]
    if data["hardware"].get("simulation"):
        lines.insert(0,"*** SIMULATION ***")
    for mhz in data["plan"]["clocks"]:
        lines.append(f"{mhz} MHz     "+"".join(f"{i:>10}" for i in range(5)))
        for r in range(4):
            cells = []
            for n in NAMES[r*5:r*5+5]:
                status = rows.get(f"{mhz}/single/{n}",{}).get("status","--")
                cells.append(status if n in hidden(base) else "D")
            lines.append(f"SE{r//2}.SH{r%2}     "+"".join(f"{x:>10}" for x in cells))
    for k,row in rows.items():
        if row["status"]!="PASS":
            lines.append(f"{k} {row['status']} {row.get('reason','')}")
    if data.get("active"):
        lines.append("SUSPECT "+str(data["active"].get("key","restore")))
    if data.get("rollback_pending"):
        lines.append(tr("Rückkehr ungeprüft. Neu starten.","Rollback unverified. Reboot."))
    if data.get("abort"):
        lines.append(str(data["abort"]))
    best = data.get("best")
    if best and data["finished"]:
        lines.append(tr("Bester Testwert","Best observed")+f" ({data['plan']['mode']}) "
                     +f"{best['cu']} CU | {best['mhz']} MHz | "+",".join(map(hex,best["mask"])))
        lines.append("Peak °C / MHz / mV / W "+str(best["measurements"][0].get("peak","—")))
    if data.get("thermal"):
        lines.append(tr("Temperaturspitzen °C und Messungen ","Temperature peaks °C and readings ")+str(data["thermal"]))
    for key,probe in data.get("probes",{}).items():
        if probe["status"]!="PASS":
            lines.append(f"{key} {probe['status']} {probe.get('reason','')}")
    if data.get("curve") and data["finished"]:
        lines.append(tr("TT-Entwurf · MHz -> mV","TT draft · MHz -> mV"))
        for f,v in data["curve"]["points"].items():
            lines.append(f"  {f} -> {v}")
        lines.append(tr("TT-Höchsttakt","TT maximum")+f" {best['mhz']} MHz")
    lines.append(tr("WGP-Last indirekt über Durchsatz. Kein Defektnachweis.",
                    "WGP activity inferred from throughput. No proof of defects."))
    return "\n".join(lines)


def plan_for(args):
    clocks = args.clocks or (CLOCKS if args.action in ("full","tune") else CLOCKS[:1])
    if (not clocks or clocks!=sorted(set(clocks)) or not 500<=clocks[0]<=1500
            or clocks[-1]>2000 or not 1<=args.cpu<=90 or not 1<=args.gpu<=85):
        raise Stop("MHz 500–1500 … 2000 / CPU 1–90 / GPU 1–85")
    single = None
    if args.action=="single":
        single = args.wgp or input("SE.SH.WGP > ")
        if single not in NAMES:
            raise Stop("SE.SH.WGP")
    combined=args.action=="tune"
    return dict(mode="full" if combined else args.action,clocks=clocks,limits=[args.cpu,args.gpu],
                single=single,tune=combined)


def scan(path, hw, plan):
    if plan and path.exists():
        previous=json.loads(path.read_text())
        if not previous["finished"] and not isinstance(hw,Demo):
            if input(tr("Lauf archivieren? ARCHIVE oder ./start.sh resume > ","Archive run? ARCHIVE or ./start.sh resume > "))!="ARCHIVE":
                raise Stop("./start.sh resume")
        if not isinstance(hw,Demo):
            archive=path.with_name(f"run-{time.time_ns()}.json")
            path.rename(archive)
            draft=path.with_suffix(".draft.toml")
            if draft.exists():
                draft.rename(archive.with_suffix(".draft.toml"))
    session = Session(path,hw,plan)
    try:
        session.execute()
    finally:
        output = report(session.data)
        print(output)
        if not isinstance(hw,Demo):
            atomic(path.with_suffix(".txt"),output.encode())


def main():
    global DE
    parser=argparse.ArgumentParser()
    parser.add_argument("action",nargs="?",choices=ACTIONS)
    parser.add_argument("wgp",nargs="?")
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--lang",choices=["de","en"])
    parser.add_argument("--clocks",type=lambda s:list(map(int,s.split(","))))
    parser.add_argument("--cpu",type=int,default=LIMITS[0])
    parser.add_argument("--gpu",type=int,default=LIMITS[1])
    args=parser.parse_args()
    if args.lang:
        DE=args.lang=="de"
    if not args.action and not args.dry_run:
        print("BC-250 CU Autotest",VERSION)
        for i,pair in enumerate(ACTIONS.values(),1):
            print(f"{i:2}  {tr(*pair)}")
        choice = input("0  Exit > ")
        if choice not in map(str,range(1,len(ACTIONS)+1)):
            return
        args.action = list(ACTIONS)[int(choice)-1]
    if args.dry_run and args.action in ("fan-check","sensors"):
        raise Stop("--dry-run quick | full | tune")
    if args.dry_run or args.action=="demo":
        if args.action=="report":
            print(report(json.loads(DEMO.read_text())))
            return
        if args.action in ("accept-curve","undo-curve","apply","persist","remove","editor","stock","recover"):
            raise Stop("--dry-run quick | full | tune | single | resume | report")
        if args.action not in ("single","full","resume","tune"):
            args.action="quick"
        scan(DEMO,Demo(),None if args.action=="resume" else plan_for(args))
        return
    if sys.platform!="linux":
        raise Stop("Linux / Bazzite")
    if args.action=="sensors":
        import linux as hw
        hw.show_channels(*hw.channels(),plan_for(args)["limits"])
        return
    if os.geteuid():
        cmd=["sudo","--","python3","-B","-E","-s","main.py",args.action,"--lang",tr("de","en"),
             "--cpu",str(args.cpu),"--gpu",str(args.gpu)]
        if args.wgp:
            cmd.insert(8,args.wgp)
        if args.clocks:
            cmd.extend(["--clocks",",".join(map(str,args.clocks))])
        os.execvp("sudo",cmd)
    if args.action=="fan-check":
        import cooling
        import linux as hw
        cpu,gpu=hw.channels()
        hw.show_channels(cpu,gpu,plan_for(args)["limits"])
        cooling.compare(cpu,gpu,args.wgp or cooling.CANDIDATE,DE)
        return
    import fcntl
    import linux as hw
    for key in ("UMR","UMR_ASIC","UMR_INSTANCE","BASH_ENV","ENV"):
        os.environ.pop(key,None)
    os.umask(0o077)
    hw.ROOT.mkdir(mode=0o700,exist_ok=True)
    lock=(hw.ROOT/"lock").open("a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    path=hw.ROOT/"state.json"
    action=args.action
    if action=="report":
        print(report(json.loads(path.read_text())))
        return
    if action=="recover":
        if hw.OVERRIDE.exists() or hw.TEMP.exists() or hw.FIXED.exists():
            confirm(action)
            hw.reset_clock()
        return
    if action=="remove":
        confirm(action)
        hw.uninstall()
        return
    if action=="editor":
        board=hw.Board(None,False)
        atomic(hw.ROOT/"editor.json",json.dumps(board.original).encode())
        import subprocess
        subprocess.run(["bash",board.manager,"table"],check=True)
        return
    if action=="stock":
        board=hw.Board(None,False)
        confirm(action)
        hw.apply(board,board.base)
        return
    saved = None
    if action in ("apply","persist","resume","accept-curve"):
        saved=json.loads(path.read_text())
        plan=saved["plan"]
    else:
        plan=plan_for(args)
    if action=="undo-curve":
        plan=dict(clocks=[],limits=LIMITS)
    board=hw.Board(plan)
    print(board.info,"SPI",board.original[:4],board.sample())
    if board.fan_unit:
        print(tr("Überwachter Lüfterdienst","Monitored fan service"),board.fan_unit)
    else:
        print(tr("Kein Lüfterdienst überwacht. Kühlung vor Last selbst prüfen. Temperaturgrenzen bleiben aktiv.",
                 "No fan service monitored. Verify cooling before load. Temperature limits remain active."))
    print(tr("Zusätzliche WGPs", "Additional WGPs"),hidden(board.base))

    if action=="check":
        print(tr("Kombitest-Voraussetzungen","Combined test prerequisites"),hw.tune_status(board))
        print("OK | "+tr("Lesetest. Schreibzugriff ungeprüft.","Read test. Writes unverified."))
        return
    if action=="undo-curve":
        original=hw.previous_curve(board)
        print(hw.points(original))
        confirm(action)
        hw.replace_curve(board,original)
        return
    if action in ("apply","persist","accept-curve"):
        print(report(saved))
        best=saved["best"]
        if action=="accept-curve":
            draft=hw.validated_draft(board,saved,path)
            print(hw.points(draft))
            print(tr("Ersetzt die TT-Kurve einschließlich Höchsttakt. WGP-Maske bleibt unverändert.",
                     "Replaces TT curve including maximum frequency. WGP mask unchanged."))
            confirm(action)
            hw.replace_curve(board,draft,remember=True)
            return
        expected=saved["hardware"].copy()
        if plan.get("tune"):
            expected["toml"]=saved.get("curve",{}).get("sha256")
        if (saved["version"]!=VERSION or not saved["finished"] or plan["mode"]!="full"
            or expected!=board.info or not best or best["status"]!="PASS"
            or best["phase"]!="soak" or best["mask"]!=mask(board.base,best["extra"])
            or best["mhz"]!=hw.maximum(board.raw)):
            raise Stop(tr("Volltest beim TT-Höchsttakt erforderlich.","Full test at TT maximum required."))
        confirm(action)
        if action=="persist":
            hw.install(board,best["mask"])
        else:
            hw.apply(board,best["mask"])
        return
    print(plan)
    if plan.get("tune") and max(plan["clocks"])>hw.maximum(board.raw):
        raise Stop("TT MHz / --clocks")
    if plan.get("tune"):
        print(tr("TT wird zeitweise gestoppt. Feste GPU-Werte, danach Absenkung bis 40 mV. Kein automatisches Speichern in /etc.",
                 "TT stops temporarily. Fixed GPU settings, then up to 40 mV reduction. No automatic write to /etc."))
    confirm(action)
    scan(path,board,None if saved else plan)


if __name__=="__main__":
    def interrupt(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,interrupt)
    if hasattr(signal,"SIGHUP"):
        signal.signal(signal.SIGHUP,interrupt)
    try:
        main()
    except (Exception,KeyboardInterrupt) as error:
        print("STOP",type(error).__name__,error,file=sys.stderr)
        if isinstance(error,(ValueError,FileNotFoundError,StopIteration,KeyError)):
            print(tr("Gerätepfad, Sensor, Statusdatei oder TT-Profil prüfen. Siehe README.de.md.",
                     "Check device path, sensors, state file and TT profile. See README.md."),file=sys.stderr)
        sys.exit(1)
