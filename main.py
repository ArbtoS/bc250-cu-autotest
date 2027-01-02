"""Terminalmenü, getrennte Ergebnisräume und ausdrücklich bestätigte Live-Aktionen."""
import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
import bounds
import runs
import supervisor
from core import MAX_GPU, CLOCKS, LIMITS, NAMES, VERSION, Demo, Session, Stop, atomic, hidden, mask

DE = os.getenv("LANG","").startswith("de")
DEMO = Path(".simulation.json")
ACTIONS = {
    "check": ("System prüfen", "Check system"),
    "sensors": ("Temperaturkanäle anzeigen", "Show temperature channels"),
    "reference": ("24-CU-Referenz bei 1500 MHz", "24-CU reference at 1500 MHz"),
    "quick": ("Schnelltest", "Quick scan"),
    "full": ("Automatischer Volltest", "Automatic full scan"),
    "undervolt": ("Nur Undervolting mit geprüfter Maske", "Undervolt verified mask only"),
    "long": ("Langzeittest", "Endurance test"),
    "all": ("GPU-Gesamtlauf mit Undervolting", "GPU scan with undervolting"),
    "last": ("Letzten Abbruch anzeigen", "Show last interruption"),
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
    "demo": ("Simulation ohne Hardware", "Simulate without hardware"),
    "cpu-uv": ("CPU-Undervolting testen", "Test CPU undervolting"),
    "cpu-oc": ("CPU-Takt mit Undervolting testen", "Test CPU overclock with undervolting"),
    "suite": ("Gesamtlauf mit CPU-UV, CU, GPU-Takt und Mischlast", "Complete run with CPU UV, CU, GPU clocks and mixed load"),
    "cpu-live": ("Geprüftes Profil bis Strg+C verwenden", "Use verified profile until Ctrl+C"),
    "unlock": ("Absturzsperre prüfen und quittieren", "Review and acknowledge crash lock"),
    "suite-install": ("Gesamtprofil beim Systemstart anwenden", "Apply combined profile at boot"),
    "suite-remove": ("Gesamtprofil stoppen und Autostart entfernen", "Stop combined profile and remove startup service"),
    "limits": ("Testprofil wählen oder Obergrenzen einstellen", "Choose a test profile or set limits"),
    "limits-reset": ("Obergrenzen auf Standard zurücksetzen", "Restore default limits"),
    "reset-all": ("Tuning zurücknehmen und Autostart entfernen", "Undo tuning and remove startup services")}


def tr(de,en):
    return de if DE else en


def confirm(action):
    print(tr(*ACTIONS[action]))
    if action in ("apply","persist","accept-curve"):
        print(tr("Eigene systemd-Überwachung mit automatischer Rückstellung bei Fehlern.",
                 "Dedicated systemd monitor with automatic rollback on failure."))
    print(tr("Risiko eines Systemstillstands. Arbeit sichern und Spiele schließen.",
             "Hard lock possible. Save work and close games."))
    if input(tr("Mit JA bestätigen > ","Type YES > "))!=tr("JA","YES"):
        raise Stop(tr("Abgebrochen","Cancelled"))


def details(event):
    """Gespeicherte Messwerte getrennt von Sollwerten anzeigen."""
    if not event:
        return tr("Kein Abbruch gespeichert.","No interruption recorded.")
    s=event.get("last_sample",{})
    lines=[tr("Letzter Abbruch oder offener Versuch","Last interruption or pending trial"),
           f"{event.get('phase')} | {event.get('status','SUSPECT')} | {event.get('reason','interrupted')}",
           "WGP "+str(event.get("extra",[]))+" | SPI "+str(event.get("mask","?")),
           tr("Ziel","Target")+f" {event.get('mhz','?')} MHz / {event.get('mv','?')} mV",
           tr("Messung","Sample")+f" {event.get('sample_time','?')} UTC",
           f"CPU Tctl {s.get('cpu','?')} °C | GPU Edge {s.get('gpu','?')} °C",
           f"{s.get('mhz','?')} MHz | {s.get('mv') or '?'} mV"]
    if event.get("before_switch"):
        lines.append(tr("Messung vor der Umschaltung.","Sample before switching."))
    return "\n".join(lines)


def report(data):
    """Pro Takt eine Matrix. Nur abgeschlossene Läufe zeigen ein Endergebnis."""
    base = data["hardware"]["base"]
    rows = data["results"]
    lines = [data["version"], tr("Werk", "Stock")+" = D | -- = UNTESTED | SE.SH / WGP",
             "SPI "+str(data.get("original",base)[:4])]
    if data["hardware"].get("simulation"):
        lines.insert(0,"*** SIMULATION ***")
    if any(row["status"]=="CHECK" for row in rows.values()):
        lines.append(tr("CHECK = fehlerfrei, Leistungsgewinn einzeln unklar. Nur der Gruppentest entscheidet.",
                        "CHECK = no errors, gain unclear in isolation. Requires a group test."))
    mode=data["plan"]["mode"]
    if mode in ("reference","long","undervolt"):
        lines.append(mode)
        for row in rows.values():
            lines.append(f"{row['cu']} CU | {row['seconds']} s | {row['status']}")
            if row["measurements"]:
                lines.append("Peak °C / MHz / mV / W "+str(row["measurements"][0].get("peak","—")))
    for mhz in ([] if mode in ("reference","long","undervolt") else data["plan"]["clocks"]):
        lines.append(f"{mhz} MHz     "+"".join(f"{i:>10}" for i in range(5)))
        for r in range(4):
            cells = []
            for n in NAMES[r*5:r*5+5]:
                status = rows.get(f"{mhz}/single/{n}",{}).get("status","--")
                cells.append(status if n in hidden(base) else "D")
            lines.append(f"SE{r//2}.SH{r%2}     "+"".join(f"{x:>10}" for x in cells))
    for k,row in rows.items():
        if "waves" in row:
            waves=row["waves"]
            if waves.get("unavailable"):
                if not any("SIMD N/A" in line for line in lines):
                    lines.append("SIMD N/A — "+waves["unavailable"])
            else:
                lines.append(f"{k} HW_ID1 SIMD {len(waves['hits'])}/{row['cu']*2} "
                             f"Δ {waves['changed']} ERR {waves['errors']}")
        if row["status"]!="PASS":
            lines.append(f"{k} {row['status']} {row.get('reason','')}")
    if data.get("active") or data.get("last_incident"):
        lines.append(details(data.get("active") or data["last_incident"]))
    if data.get("rollback_pending"):
        lines.append(tr("Rückkehr ungeprüft. Neu starten.","Rollback unverified. Reboot."))
    if data.get("abort"):
        lines.append(str(data["abort"]))
    best = data.get("best")
    if best and data["finished"]:
        if data.get("backoff"):
            lines.append("MHz backoff "+str(data["backoff"]))
        if data.get("peak_result"):
            peak=data["peak_result"]
            lines.append(tr("Maximum","Peak")+f" {peak['cu']} CU | {peak['mhz']} MHz")
            lines.append(tr("Niedrigste bestandene mV je MHz","Lowest passing mV by MHz")
                         +" "+str(data.get("voltage_min",{})))
        lines.append(tr("Geprüftes Profil","Verified profile")+f" ({data['plan']['mode']}) "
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
    combined=args.action in ("tune","all","undervolt")
    if args.clocks and args.action in ("reference","long","undervolt"):
        raise Stop("--clocks / quick | single | full | all")
    if args.best and args.action!="long":
        raise Stop("long --best")
    if args.minutes is not None and args.action not in ("long","all","tune","undervolt"):
        raise Stop("--minutes / long | all | undervolt")
    minutes=runs.DEFAULT_MINUTES if args.minutes is None else args.minutes
    minimum=runs.DEFAULT_MINUTES if combined else 1
    if not minimum<=minutes<=runs.MAX_MINUTES:
        raise Stop(f"--minutes {minimum}..{runs.MAX_MINUTES}")
    values=bounds.read()
    top=values["gpu_mhz"]
    stages=[f for f in CLOCKS if f<top]+[top]
    clocks = args.clocks or (stages if args.action in ("full","all","tune") else CLOCKS[:1])
    if max(clocks)>top or (args.action=="single" and values["cu"]==24):
        raise Stop("MHz / CU / 29")
    if (not clocks or clocks!=sorted(set(clocks)) or clocks[0]!=1500
            or clocks[-1]>MAX_GPU or not 1<=args.cpu<=90 or not 1<=args.gpu<=85):
        raise Stop("MHz 1500 … 2000 / CPU 1–90 / GPU 1–85")
    single = None
    if args.action=="single":
        single = args.wgp or input("SE.SH.WGP > ")
        if single not in NAMES:
            raise Stop("SE.SH.WGP")
    total=args.action in ("all","tune")
    return dict(mode="full" if total else args.action,clocks=clocks,bounds=values,
                limits=[min(args.cpu,values["cpu_temp"]),min(args.gpu,values["gpu_temp"])],
                single=single,tune=combined,total=total,use_best=args.best or args.action=="undervolt",
                seconds=runs.REFERENCE_SECONDS if args.action=="reference" else minutes*60)


def scan(path, hw, plan):
    if hw.info.get('simulation'):
        hw.info=dict(hw.info,bounds=bounds.read())
    if plan and plan.get("use_best") and not plan.get("source"):
        runs.attach(plan,path,hw)
    if plan and path.exists():
        previous=json.loads(path.read_text())
        if previous.get("active"):
            runs.save_json(path.with_suffix(".incident.json"),previous["active"])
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
        runs.remember(session)
    finally:
        output = report(session.data)
        if not session.plan.get("suite") or not session.data["finished"]:
            print(output)
        if not isinstance(hw,Demo):
            atomic(path.with_suffix(".txt"),output.encode())


def menu_command(args, action):
    """Erstellt je Auswahl einen neuen Aufruf, damit Dauer und Ziel nicht übernommen werden."""
    cmd = [sys.executable, "-B", "-E", "-s", str(Path(__file__).resolve()), action, *sys.argv[1:]]
    if action == "long" and not args.best:
        target = input(tr("1  24 CU   2  Geprüfte Maske [1] > ",
                          "1  24 CU   2  Verified mask [1] > ")) or "1"
        if target not in ("1", "2"):
            raise Stop("1 / 2")
        if target == "2":
            cmd.append("--best")
    if action in ("long", "all", "undervolt") and args.minutes is None:
        prompt = tr("Dauer der Abschlusslast in Minuten", "Final load in minutes")
        minutes = input(f"{prompt} [{runs.DEFAULT_MINUTES}] > ") or str(runs.DEFAULT_MINUTES)
        if not minutes.isdecimal():
            raise Stop(tr("Ganze Minuten eingeben.", "Enter whole minutes."))
        cmd.extend(["--minutes", minutes])
    return cmd


def run_selection(cmd):
    """Wartet auch bei Strg+C auf die Rückstellung durch den Vordergrundprozess."""
    # Das Terminal sendet SIGINT an beide Prozesse. Nur die Aktion soll abbrechen.
    # Ein eigener Handler wird beim exec zurückgesetzt, SIG_IGN würde vererbt.
    previous = signal.signal(signal.SIGINT, lambda *_: None)
    try:
        with subprocess.Popen(cmd) as child:
            try:
                return child.wait()
            except KeyboardInterrupt:
                # SIGTERM oder SIGHUP nur an das Menü auch an die Aktion weitergeben.
                child.terminate()
                raise
    finally:
        signal.signal(signal.SIGINT, previous)


def menu(args):
    """Bleibt bis 0 oder Eingabeende aktiv. Nur die gewählte Aktion darf sudo anfordern."""
    actions = dict(enumerate(ACTIONS, 1))
    while True:
        print("\nBC-250 CU Autotest", VERSION)
        for i, action in actions.items():
            print(f"{i:2}  {tr(*ACTIONS[action])}")
        try:
            choice = input(tr("0  Beenden > ", "0  Exit > ")).strip()
            if choice == "0":
                return
            if choice not in {str(i) for i in actions}:
                print(tr("Ungültige Auswahl.", "Invalid selection."))
                continue
            # sudo ersetzt den Aktionsprozess. Das Menü behält seine eigenen Rechte.
            status = run_selection(menu_command(args, actions[int(choice)]))
            if status:
                print(tr("Aktion abgebrochen oder fehlgeschlagen.",
                         "Action cancelled or failed."), status, file=sys.stderr)
        except EOFError:
            return
        except (Stop, OSError) as error:
            print("STOP", error, file=sys.stderr)


def undo_tt(hw,sentinel,board,original):
    """Erst unter lokalem Schutz den alten Wächter ablösen, dann die Kurve zurückstellen."""
    own_lock=not sentinel.PENDING.exists() and not sentinel.FAULT.exists()
    if own_lock:
        sentinel.begin("undo-curve")
    try:
        hw.replace_curve(board,original,undo=True,prepare=sentinel.stop_curve_watch)
        import baseline
        if baseline.active_tt()!=original or hw.CONFIG.read_bytes()!=original:
            raise Stop("TT / 19")
        sentinel.remove_curve_watch()
    except BaseException:
        sentinel.block("TT undo failed")
        raise
    if own_lock:
        sentinel.finish()


def reset_all(hw,sentinel,suiteboot):
    """Nach dem Stopp des Gesamtdienstes unter exklusiver Sperre zurückstellen."""
    for unit in (hw.UNIT,sentinel.CURVE_UNIT,sentinel.RECOVERY_UNIT):
        if unit.is_symlink() or (unit.exists() and not hw.read(unit).startswith("# BC250-CU-AUTOTEST")):
            raise Stop(str(unit))
    if hw.active(sentinel.LIVE):
        hw.run("systemctl","stop",sentinel.LIVE)
    if hw.UNIT.exists():
        hw.uninstall()
    if hw.active(hw.UNIT.stem) or hw.active(sentinel.LIVE) or hw.active(suiteboot.UNIT.stem):
        raise Stop("systemd / 28 / 18 / 16")
    if any(p.exists() for p in (hw.OVERRIDE,hw.TEMP,hw.FIXED)):
        hw.reset_clock()
    board=hw.Board(dict(limits=LIMITS),False)
    if board.boot or hw.active(hw.SERVICE):
        raise Stop("WGP / "+hw.SERVICE)
    hw.apply(board,board.base)
    if sentinel.CURVE_UNIT.exists() or sentinel.RECOVERY_UNIT.exists():
        board=hw.Board(dict(clocks=[],limits=LIMITS))
        # Der Wächter kann die ursprüngliche Kurve bereits wiederhergestellt haben.
        record=json.loads((hw.ROOT/"previous.json").read_text())
        if board.info["toml"]!=record["before"]:
            undo_tt(hw,sentinel,board,hw.previous_curve(board))
        else:
            import baseline
            if baseline.active_tt()!=board.raw or hw.CONFIG.read_bytes()!=board.raw:
                raise Stop("TT / 19")
            sentinel.remove_curve_watch()
    board.check(board.base)
    if hw.MARK.exists() or (hw.ROOT/"live-pending").exists() or (hw.ROOT/"curve-pending").exists():
        raise Stop("9 / 26")
    suiteboot.removed()
    print(tr("24 CU bestätigt. Die Obergrenzen bleiben gespeichert.",
             "24 CU confirmed. Saved limits are unchanged."))


def after_suite(board,path,prepared):
    """Erst nach erfolgreicher Rückstellung zwischen Sitzung und geprüftem Autostart wählen."""
    import suiteboot
    print(tr("25  Jetzt bis Strg+C verwenden    27  Beim Hochfahren starten    Enter  Zurück",
             "25  Use now until Ctrl+C    27  Apply at boot    Enter  Back"))
    answer=input(tr("Auswahl > ","Choose > ")).strip()
    if answer=="27":
        # Identische Prüfung, Warnung und Bestätigung wie beim direkten Aufruf.
        suiteboot.install(confirm,DE)
    elif answer in ("25",tr("JA","YES")):
        supervisor.validated_live(board,path,prepared[0])
        with supervisor.standards(board,prepared,"cpu-live") as chip:
            supervisor.run_cpu(board,"cpu-live",path,prepared,None,chip)
    elif answer not in ("","0"):
        raise Stop(tr("Ungültige Auswahl.","Invalid selection."))


def main():
    global DE
    parser=argparse.ArgumentParser()
    parser.add_argument("action",nargs="?",choices=[*ACTIONS,"tune"])
    parser.add_argument("--minutes",type=int)
    parser.add_argument("--best",action="store_true")
    parser.add_argument("wgp",nargs="?")
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--lang",choices=["de","en"])
    parser.add_argument("--clocks",type=lambda s:list(map(int,s.split(","))))
    parser.add_argument("--cpu",type=int,default=LIMITS[0])
    parser.add_argument("--gpu",type=int,default=LIMITS[1])
    args=parser.parse_args()
    if args.lang:
        DE=args.lang=="de"
    import gaming
    gaming.DE=DE
    if args.wgp and args.action!="single":
        raise Stop("single SE.SH.WGP")
    if args.action=="tune":
        args.action="all"
    if not args.action and not args.dry_run:
        return menu(args)
    cpu_action=args.action in supervisor.CPU_ACTIONS
    if not 1<=args.cpu<=90 or not 1<=args.gpu<=85:
        raise Stop("CPU 1–90 / GPU 1–85")
    if cpu_action and (args.minutes is not None or args.best or args.clocks):
        raise Stop("CPU / fixed plan")
    if args.action=="resume" and (args.minutes is not None or args.best or args.clocks):
        raise Stop(tr("Fortsetzung verwendet den gespeicherten Testplan.","Resume uses the saved test plan."))
    if args.dry_run and args.action in ("sensors","check","unlock","suite-install","suite-remove","limits","limits-reset","reset-all"):
        raise Stop("--dry-run quick | full | tune")
    if args.dry_run or args.action=="demo":
        print("*** SIMULATION ***")
        if cpu_action:
            if args.action=="cpu-live":
                raise Stop("cpu-live / hardware")
            def simulate_gpu():
                args.action="all"
                plan=plan_for(args)
                plan["suite"]=True
                scan(DEMO,Demo(),plan)
            supervisor.simulate(args.action,DEMO,simulate_gpu)
            return
        if args.action=="last":
            print(details(runs.latest(DEMO,json.loads(DEMO.read_text()) if DEMO.exists() else {})))
            return
        if args.action=="report":
            print(report(json.loads(DEMO.read_text())))
            return
        if args.action in ("accept-curve","undo-curve","apply","persist","remove","editor","stock","recover"):
            raise Stop("--dry-run reference | quick | full | all | undervolt | long | single | resume | report")
        if args.action not in ("single","full","resume","all","reference","undervolt","long"):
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
        if args.minutes is not None:
            cmd.extend(["--minutes",str(args.minutes)])
        if args.best:
            cmd.append("--best")
        os.execvp("sudo",cmd)
    import fcntl
    import linux as hw
    for key in ("UMR","UMR_ASIC","UMR_INSTANCE","BASH_ENV","ENV"):
        os.environ.pop(key,None)
    os.umask(0o077)
    hw.ROOT.mkdir(mode=0o700,exist_ok=True)
    import suiteboot
    if args.action in ("suite-remove","reset-all"):
        if args.action=="reset-all":
            print(tr("24 CU wiederherstellen und eigene Startprofile und TT-Änderungen entfernen. Grenzen und Sperren bleiben erhalten.",
                     "Restore 24 CU and remove our startup profiles and TT changes. Limits and locks are kept."))
        confirm(args.action)
        suiteboot.disable()
    # Während der Dienst die Schreibsperre hält, bleiben atomare Berichte lesbar.
    if args.action not in ("last","report"):
        lock=(hw.ROOT/"lock").open("a")
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            if suiteboot.installed():
                raise Stop(tr("Gesamtprofil aktiv. Beende es zuerst mit 28.",
                              "The combined profile is active. Stop it with 28 first."))
            raise
        if args.action=="suite-remove":
            suiteboot.removed()
            return
        if suiteboot.installed():
            raise Stop(tr("Entferne zuerst mit 28 den Autostart des Gesamtprofils.",
                          "Remove the combined startup profile with 28 first."))
        if args.action=="suite-install":
            suiteboot.install(confirm,DE)
            return
    path=hw.ROOT/"state.json"
    import sentinel
    action=args.action
    if action=="reset-all":
        reset_all(hw,sentinel,suiteboot)
        return
    if action in ("limits","limits-reset"):
        if (hw.UNIT.exists() or hw.UNIT.is_symlink() or hw.active(sentinel.LIVE)
                or sentinel.CURVE_UNIT.exists() or sentinel.RECOVERY_UNIT.exists()):
            raise Stop(tr("Beende zuerst das aktive Profil mit 31.","Stop the active profile with 31 first."))
        bounds.configure(action=="limits-reset",tr)
        return
    if action in ("last","report","unlock"):
        for name in ("boot","curve","suite"):
            proof=hw.ROOT/(name+"-check.json")
            if proof.exists():
                item=json.loads(proof.read_text())
                print(tr("Letzte Startprüfung","Last startup check"),name,item["start"],item["status"])
        if (hw.ROOT/"last-backup.json").exists():
            print("Backup",hw.ROOT/"Sicherungen"/json.loads((hw.ROOT/"last-backup.json").read_text())["folder"])
        for marker in (sentinel.PENDING,sentinel.FAULT,hw.MARK,hw.ROOT/"live-pending",hw.ROOT/"curve-pending"):
            if marker.exists():
                print(marker.name,marker.read_text())
    if action=="unlock":
        if hw.UNIT.exists() or hw.active(sentinel.LIVE) or hw.active(sentinel.CURVE_UNIT.stem):
            raise Stop("18 / 16 / 11")
        if not any(p.exists() for p in (sentinel.PENDING,sentinel.FAULT,hw.MARK,hw.ROOT/"live-pending",hw.ROOT/"curve-pending")):
            return
        print(tr("Nur nach Prüfung der Ursache. Vorherige Freigaben werden archiviert.",
                 "Investigate first. Prior approvals will be archived."))
        confirm(action)
        board=hw.Board(dict(clocks=[],limits=LIMITS))
        board.check_stock()
        if sentinel.CURVE_UNIT.exists() or sentinel.RECOVERY_UNIT.exists():
            rec=json.loads((hw.ROOT/"previous.json").read_text())
            if rec["before"]!=board.info["toml"]:
                raise Stop("TT / 11")
            sentinel.remove_curve_watch()
        from history import History
        History(hw.ROOT,board.info).interrupted(hw.ROOT)
        archive=hw.ROOT/("blocked-"+str(time.time_ns()))
        archive.mkdir(mode=0o700)
        for item in (path.with_suffix(".verified.json"),hw.ROOT/"processor.json",path,
                     path.with_suffix(".draft.toml"),hw.MARK,hw.ROOT/"live-pending",hw.ROOT/"curve-pending",
                     sentinel.PENDING,sentinel.FAULT):
            if item.exists():
                item.rename(archive/item.name)
        return
    if action in ("last","report") and (hw.ROOT/"cpu-last.json").exists():
        supervisor.show(json.loads((hw.ROOT/"cpu-last.json").read_text()),details=True)
        if not path.exists():
            return
    if action=="last":
        print(details(runs.latest(path,json.loads(path.read_text()) if path.exists() else {})))
        return
    if action=="report":
        print(report(json.loads(path.read_text())))
        return
    if action=="recover":
        if hw.OVERRIDE.exists() or hw.TEMP.exists() or hw.FIXED.exists():
            confirm(action)
            hw.reset_clock()
        suiteboot.recovered()
        return
    if action=="remove":
        confirm(action)
        hw.uninstall()
        return
    if action not in ("stock","undo-curve","report","last","check"):
        if (sentinel.FAULT.exists() or sentinel.PENDING.exists() or hw.MARK.exists()
                or (hw.ROOT/"live-pending").exists()
                or ((hw.ROOT/"curve-pending").exists() and not hw.active(sentinel.CURVE_UNIT.stem))):
            raise Stop("9 / 26")
        if sentinel.CURVE_UNIT.exists() and action not in ("apply","persist"):
            raise Stop("TT / 11")
    if action=="editor":
        board=hw.Board(None,False)
        atomic(hw.ROOT/"editor.json",json.dumps(board.original).encode())
        subprocess.run(["bash",board.manager,"table"],check=True)
        return
    if action=="stock":
        confirm(action)
        if hw.active(sentinel.LIVE):
            hw.run("systemctl","stop",sentinel.LIVE)
        if hw.active(hw.UNIT.stem):
            raise Stop("18")
        # Der Dienst kann die Werkseinstellung beim Beenden bereits gesetzt haben.
        board=hw.Board(dict(limits=LIMITS),False)
        hw.apply(board,board.base)
        return
    if cpu_action:
        args.action="all" if action=="suite" else "reference"
        plan=plan_for(args)
        print(bounds.describe(plan["bounds"],tr))
        plan["suite"]=action=="suite"
        board=hw.Board(plan)
        print(tr("CPU-Experiment. Dauerhafter Hardwaredefekt möglich. Autostart nur nach Bestätigung mit 27.",
                 "Experimental CPU changes can permanently damage hardware. Startup requires confirmation in 27."))
        prepared=supervisor.prepare(board,action,hw.ROOT,DE)
        confirm(action)
        if action=="cpu-live":
            supervisor.validated_live(board,path,prepared[0])
        board.defer_approval=True
        if action=="suite":
            board.entry_cu=2*sum(x.bit_count() for x in board.original[:4])
        with supervisor.standards(board,prepared,action) as chip:
            supervisor.run_cpu(board,action,path,prepared,lambda:scan(path,board,plan),chip)
        if action=="suite" and sys.stdin.isatty():
            after_suite(board,path,prepared)
        return
    saved = None
    if action in ("apply","persist","resume","accept-curve"):
        saved=json.loads(path.read_text())
        plan=saved["plan"]
        if plan.get("suite"):
            raise Stop(tr("Kombiprofil nur überwacht über 25. Einzelprofile separat testen.",
                          "Combined profile requires 25. Test standalone profiles separately."))
    elif action=="undo-curve":
        plan=dict(clocks=[],limits=LIMITS)
    else:
        plan=plan_for(args)
    board=hw.Board(plan)
    if not saved:
        runs.attach(plan,path,board)
    if action=="resume":
        if saved["finished"] or saved["version"]!=VERSION or saved["hardware"]!=board.info:
            raise Stop("resume / version / hardware / finished")
        if saved.get("active") or saved.get("last_incident"):
            print(details(saved.get("active") or saved["last_incident"]))
        if saved.get("active",None) and saved["active"]["phase"] in runs.MANDATORY:
            print(tr("Unterbrochene Pflichtprüfung wird nach Bestätigung vollständig wiederholt.",
                     "The interrupted mandatory test will restart in full after confirmation."))
    print(board.info,"SPI",board.original[:4],board.sample())
    print(tr("Zusätzliche WGPs", "Additional WGPs"),hidden(board.base))

    if action=="check":
        print(tr("Kombitest-Voraussetzungen","Combined test prerequisites"),hw.tune_status(board))
        import processor
        print("stress-ng",os.access("/usr/bin/stress-ng",os.X_OK))
        import baseline
        base=processor.origin()
        if base["profile"]=="stock":
            print(tr("Kein belegtes CPU-Profil. Werkszustand unbekannt. Bei eigenem UV nicht testen.",
                     "No verified CPU profile. Stock state unknown. Do not test with custom UV."))
        else:
            print(tr("CPU-Profil erkannt","CPU profile detected"),base["service"],
                  base["mhz"],"MHz | scale",base["scale"],base["config"])
            baseline.backup(board,base,hw.ROOT)
        print("CPUFreq MHz",[f for f in range(processor.STOCK-processor.DOWN,processor.FLOOR-1,-processor.DOWN)
                             if processor.Cap().supported(f)])
        print("OK | "+tr("Lesetest. Schreibzugriff ungeprüft.","Read test. Writes unverified."))
        return
    if action=="undo-curve":
        if hw.active(sentinel.LIVE):
            raise Stop("16")
        original=hw.previous_curve(board)
        print(hw.points(original))
        confirm(action)
        undo_tt(hw,sentinel,board,original)
        return
    if action in ("apply","persist","accept-curve"):
        print(report(saved))
        best=saved["best"]
        if best:
            board.history.guard(dict(best,mv=(saved.get("curve") or {}).get("points",{}).get(str(best["mhz"]),9999)))
        if action=="accept-curve":
            board.check_stock()
            if any(p.exists() or p.is_symlink() for p in (sentinel.CURVE_UNIT,sentinel.RECOVERY_UNIT)):
                raise Stop("11")
            draft=hw.validated_draft(board,saved,path)
            print(hw.points(draft))
            print(tr("Ersetzt die TT-Kurve einschließlich Höchsttakt. WGP-Maske bleibt unverändert.",
                     "Replaces TT curve including maximum frequency. WGP mask unchanged."))
            confirm(action)
            sentinel.begin(action)
            try:
                hw.replace_curve(board,draft,remember=True,
                                 prepare=lambda:sentinel.prepare_curve(board,draft),
                                 handover=sentinel.curve_watch)
            except BaseException:
                # Bei ungeklärtem Zustand beide Schutzdienste eingerichtet lassen.
                if hw.CONFIG.read_bytes()==board.raw and hw.active(hw.TT):
                    sentinel.remove_curve_watch()
                raise
            sentinel.finish()
            return
        expected=saved["hardware"].copy()
        if plan.get("tune"):
            expected["toml"]=saved.get("curve",{}).get("sha256")
        if (saved["version"]!=VERSION or not saved["finished"] or plan["mode"] not in ("full","undervolt")
            or expected!=board.info or not best or best["status"]!="PASS"
            or best["phase"]!="soak" or best["mask"]!=mask(board.base,best["extra"])
            or best["mhz"]!=hw.maximum(board.raw)):
            raise Stop(tr("Volltest beim TT-Höchsttakt erforderlich.","Full test at TT maximum required."))
        if not plan.get("tune") and hw.points(board.raw)!=hw.points(board.standard):
            raise Stop(tr("Abweichende TT-Kurve. GPU-Gesamtlauf 8 und 10 erforderlich.",
                          "Different TT curve. Use GPU scan 8 and 10."))
        if plan.get("tune") and not hw.active(sentinel.CURVE_UNIT.stem):
            raise Stop("TT monitor")
        confirm(action)
        if action=="persist":
            hw.install(board,best["mask"])
        else:
            sentinel.start_live(board,best["mask"])
        return
    print({k:v for k,v in plan.items() if k not in ("source","clocks") or
           (k=="clocks" and plan["mode"] not in ("reference","long"))})
    if plan.get("source"):
        print("SPI",plan["source"]["mask"],plan["source"]["mhz"],"MHz")
    if plan.get("tune") and max(plan["clocks"])>hw.maximum(board.standard):
        raise Stop("TT MHz / --clocks")
    if plan.get("tune"):
        print(tr("TT wird zeitweise gestoppt. Feste GPU-Werte, Absenkung gemäß Menü 29. Kein automatisches Speichern in /etc.",
                 "TT stops temporarily. Fixed GPU settings, voltage reduction per menu 29. No automatic write to /etc."))
    prepared=supervisor.prepare(board,action,hw.ROOT,DE)
    confirm(action)
    with supervisor.standards(board,prepared,action):
        scan(path,board,None if saved else plan)


if __name__=="__main__":
    from safety import interrupt
    signal.signal(signal.SIGINT,interrupt)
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
