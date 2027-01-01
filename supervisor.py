"""Übergeordneter Prüfablauf. CPU, GPU und Mischlast teilen Sperre und Temperaturschutz."""
from contextlib import contextmanager
import hashlib
import json
import os
import threading
import time
import processor as cpu
import baseline
from core import VERSION, Stop, Demo
from safety import Watch
from runs import save_json, stamp

CPU_ACTIONS = ("cpu-uv","cpu-oc","suite","cpu-live")
# Bei eigener CPU-Kurve die SMU-Bibliothek auch für den temporären Standardstart laden.
PROFILE = "processor.json"


def show(record):
    print("CPU",record.get("action"),record.get("started"),record.get("status"))
    for label,point in record.get("result",{}).items():
        print(f"{label}: {point['mhz']} MHz | scale {point['scale']} | VID max {point['vid']} mV")
    if record.get("uv_target_mv") and record.get("result"):
        target=record["uv_target_mv"]
        vid=record["result"]["minimum"]["vid"]
        print("CPU UV | VID max",vid,"≤" if vid<=target else ">",target,"mV")
    if record.get("thermal_backoff"):
        print("CPU °C backoff",[row["mhz"] for row in record["thermal_backoff"]])
    if record.get("fallback"):
        print("CPU backoff",record["fallback"])
    if record.get("mixed"):
        print("CPU + GPU",record["status"])
    if record.get("thermal"):
        print("°C",record["thermal"].get("phases",{}))
    if record.get("active"):
        print("CPU STOP",record["active"])
    if record.get("error"):
        print(record["error"])


def mixed(board,chip,session,path):
    """Prüft die aufeinander abgestimmten Entwürfe. Keinen der beiden installieren."""
    import linux
    draft=linux.validated_draft(board,session,path)
    best=session["best"]
    row=dict(phase="dynamic",mhz=best["mhz"],mv=dict(linux.points(draft))[best["mhz"]],
             mask=best["mask"],extra=best["extra"])
    board.dynamic(draft)
    board.set(best["mask"])
    board.check(best["mask"])
    board.checkpoint=lambda:None
    # Der GPU-Test kann wegen der Vulkan-Blöcke länger dauern als die Mindestzeit.
    # Bis beide Prüfungen enden, müssen Fehler der jeweils anderen Seite die Last stoppen.
    results=[]
    def stress():
        try:
            results.append(chip.load(chip.daily,cpu.LONG))
        except BaseException as exc:
            board.watch.trip("CPU "+str(exc))
    worker=threading.Thread(target=stress,daemon=True)
    worker.start()
    try:
        r=board.test(row,cpu.LONG)
        if r["errors"]:
            raise Stop("GPU mixed verification")
        worker.join(timeout=30)
        board.watch.check()
        if worker.is_alive() or not results:
            raise Stop("TIMEOUT mixed")
        board.check(best["mask"])
        return dict(cpu_vid=results[0],gpu=r)
    except BaseException as exc:
        board.watch.trip(exc)
        raise
    finally:
        worker.join(timeout=20)
        if worker.is_alive():
            raise Stop("TIMEOUT CPU worker")


def simulate(action,path,gpu_scan=None):
    """Gleicher Suchplan mit künstlicher VID und fehlgeschlagener oberster Stufe."""
    def test(f,s,phase,duration):
        if phase=="oc" and f==cpu.MAX_CLOCK:
            return None
        return dict(mhz=f,scale=s,vid=1180+s*5+(f-cpu.STOCK)//2)
    result=cpu.search(dict(scale=0),action=="cpu-oc",test)
    data=dict(uv_target_mv=cpu.UV_TARGET,action=action,started=stamp(),status="SIMULATION",result=result)
    if action=="suite":
        show(data)
        gpu_scan()
        gpu=json.loads(path.read_text())
        if not gpu["finished"] or not gpu["hardware"].get("simulation") or not gpu.get("curve"):
            raise Stop("simulation GPU")
        data["mixed"]=Demo().test(dict(gpu["best"],phase="dynamic"),cpu.LONG)
    save_json(path.with_suffix(".cpu.json"),data)
    show(data)


def prepare(board, action, root, de):
    """Vor dem ersten Schreibzugriff den Ausgangszustand explizit klären."""
    from linux import run
    if action in CPU_ACTIONS:
        if not os.access("/usr/bin/stress-ng",os.X_OK):
            raise Stop("stress-ng")
        run("/usr/bin/stress-ng","--version")
    base=cpu.origin()
    if base["profile"]!="stock":
        print(base["service"],base["config"],base["mhz"],"MHz | scale",base["scale"])
    print(f"{2*sum(x.bit_count() for x in board.original[:4])} CU -> 24 CU · GPU 1500 MHz / TT · CPU 3500 MHz / Scale 0")
    if base["profile"]=="stock":
        text=("Kein belegtes CPU-Profil. Nur bei unveränderter CPU STOCK eingeben. Bei eigenem UV abbrechen. "
              if de else "No verified CPU profile. Type STOCK only for a stock CPU. Cancel for custom undervolting. ")
        if input(text+"> ")!="STOCK":
            raise Stop("CPU source")
    else:
        print("CPU-Profil erkannt. Temporäre Rückstellung mit Sicherung." if de else
              "CPU profile detected. Temporary reset with backup.")
    factory=cpu.library(root) if action in CPU_ACTIONS or base["profile"]!="stock" else None
    return base,factory


@contextmanager
def standards(board, prepared, action=None):
    """Tests bei 24 CU und 3500 MHz beginnen. Bei unbekanntem CPU-Zustand keine Änderung."""
    base,factory=prepared
    interrupted=None
    watch=Watch(board)
    watch.phase("single")
    with watch:
        board.guard()
        watch.cooldown()
        import linux
        if cpu.origin()!=base:
            raise Stop("CPU profile changed")
        before=baseline.backup(board,base,linux.ROOT)
        if action:
            import sentinel
            sentinel.begin(action)
        try:
            with baseline.stock_mask(board):
                with standard_clocks(board,base,factory) as chip:
                    try:
                        yield chip
                    except KeyboardInterrupt as exc:
                        # Erst nach überprüfter Rückstellung die Sperre freigeben.
                        interrupted=exc
        finally:
            # Auch nach einem Fehler nur tatsächlich rücklesbare Werte bestätigen.
            if cpu.origin()!=base or baseline.capture(board,base)!=before:
                raise Stop("STOP / rollback mismatch / 9")
        print("CPU config / CPUFreq / TT / GPU readback OK",flush=True)
    if action:
        sentinel.finish()
    if interrupted:
        raise interrupted


@contextmanager
def standard_clocks(board,base,factory):
    """CPU-Kurvenwert aus dem erkannten Profil wieder anwenden. Kein SMU-Scale-Getter vorhanden."""
    smu=factory(use_flock=True) if factory else None
    chip=cpu.Processor(board,base,smu) if smu else None
    try:
        if smu and not smu.check_test_message():
            raise Stop("SMU")
        board.clock(cpu.GPU_START)
        if chip and base["profile"]!="stock":
            # Die bestehende UV-Kurve nur temporär auf Scale 0 setzen.
            chip.dirty=True
            chip.stock_boost()
            smu.q3_0x50_scale_f_vid_curve(0)
            smu.disable_extra_cpu_gpu_voltage(False)
        if chip:
            chip.sample()
            board.watch.cpu_reader=chip.sample
        yield chip
    finally:
        board.watch.cpu_reader=None
        try:
            if chip:
                chip.restore()
        finally:
            try:
                board.restore()
            finally:
                if smu:
                    smu.close()


def validated_live(board,path,base):
    """Vor jeder Umschaltung CPU-Nachweis und ggf. den gemeinsamen GPU-Bericht prüfen."""
    file=path.parent/PROFILE
    if not file.exists():
        raise Stop("CPU / 22 / 23 / 24")
    data=json.loads(file.read_text())
    signature=dict(base=base,hardware=board.info,version=VERSION,revision=cpu.REV)
    if data.get("status")!="PASS" or data.get("source")!=signature:
        raise Stop("CPU / profile mismatch")
    daily=data["result"]["daily"]
    if (daily["phase"]!="daily" or daily["seconds"]<cpu.LONG or daily not in data["steps"]
            or not cpu.FLOOR<=daily["mhz"]<=cpu.MAX_CLOCK
            or daily["scale"]>=0 or daily["vid"]>=cpu.VID_STOP):
        raise Stop("CPU daily proof")
    if data["action"]=="suite":
        if (daily["mhz"]>cpu.STOCK or data["mixed"]["gpu"]["errors"]
                or hashlib.sha256(path.read_bytes()).hexdigest()!=data["gpu_hash"]):
            raise Stop("GPU report changed")
        import linux
        linux.validated_draft(board,json.loads(path.read_text()),path)
    return data


def run_cpu(board, action, path, prepared, gpu_scan, chip):
    """Erst nach erfolgreicher Rückstellung ein Ergebnis für CPU-Livebetrieb freigeben."""
    base,factory=prepared
    file=path.parent/PROFILE
    live=action=="cpu-live"
    signature=dict(base=base,hardware=board.info,version=VERSION,revision=cpu.REV)
    if live:
        previous=validated_live(board,path,base)
        saved=previous["result"]
        saved_steps=previous["steps"]
    else:
        save_json(file,dict(status="PENDING"))
    data=dict(uv_target_mv=cpu.UV_TARGET,action=action,source=signature,started=stamp(),status="PENDING",steps=[])
    event=path.parent/"cpu-last.json"
    def save():
        save_json(event,data)
    def test(f,s,phase,seconds):
        row=dict(mhz=f,scale=s,phase=phase,seconds=seconds)
        data["active"]=row
        save()
        print("CPU",phase,f,"MHz / scale",s,flush=True)
        if phase=="reference":
            print("CPU UV →",cpu.UV_TARGET,"mV",flush=True)
        board.guard()
        if phase!="reference" or f<cpu.STOCK:
            chip.change(row)
        try:
            row["vid"]=chip.load(row,seconds)
        except cpu.Unstable as exc:
            # Nur ein klarer Lastfehler erlaubt den Rückschritt. Bei MCE, Timeout
            # oder Sensorausfall den kompletten Ablauf beenden.
            if (live or phase not in ("uv","oc","reserve","daily")
                    or data.get("fallback") or (phase=="daily" and f>cpu.STOCK)):
                raise
            if phase=="oc":
                chip.restore()
            else:
                # Direkt Richtung Standard, ohne ein womöglich stärkeres Nutzer-UV
                # zwischen Fehler und Reserveprüfung zu laden. Taktgrenze beibehalten.
                previous=data["steps"][-1]["scale"] if phase=="uv" else s
                chip.change(dict(mhz=f,scale=min(0,previous+cpu.MARGIN)))
            data["fallback"]=dict(row,reason=str(exc))
            save()
            return None
        if phase=="reference" and f==cpu.STOCK and not 1100<=row["vid"]<cpu.VID_STOP:
            raise Stop("CPU stock VID mismatch")
        data["steps"].append(row)
        data["active"]=None
        save()
        return row
    def lower(current):
        # Frühstopp ohne Hardwarefehler. Erst nach beidseitiger Abkühlung weiter.
        if data.get("fallback"):
            raise Stop("CPU thermal reserve after instability")
        data.setdefault("thermal_backoff",[]).append(data["active"])
        save()
        board.watch.cooldown()
        board.guard()
        for target in range(current-cpu.DOWN,cpu.FLOOR-1,-cpu.DOWN):
            if chip.cap.supported(target):
                return target
        raise Stop("CPUFreq / 3200 MHz")
    if cpu.origin()!=base:
        raise Stop("CPU source changed")
    save()
    watch=board.watch
    data["thermal"]=watch.stats
    try:
        board.clock(cpu.GPU_START)
        board.check_stock()
        if live:
            ref=test(saved["reference"]["mhz"],0,"reference",cpu.SHORT)
            if abs(ref["vid"]-saved["reference"]["vid"])>25:
                raise Stop("CPU VID mismatch")
            daily=saved["daily"]
            for step in saved_steps:
                if step["phase"] in ("uv","oc") and step["mhz"]<=daily["mhz"] and step["scale"]>=daily["scale"]:
                    if step["mhz"]>cpu.STOCK and step["scale"]!=daily["scale"]:
                        raise Stop("CPU steps")
                    checked=test(step["mhz"],step["scale"],"live-step",cpu.SHORT)
                    before_oc=(step["mhz"]==cpu.STOCK and daily["mhz"]>cpu.STOCK
                               and step["scale"]==daily["scale"])
                    if checked["vid"]>step["vid"]+25 or (before_oc and checked["vid"]>cpu.OC_START):
                        raise Stop("CPU VID")
            test(daily["mhz"],daily["scale"],"daily",cpu.SHORT)
            if previous.get("action")=="suite":
                import linux
                if hashlib.sha256(path.read_bytes()).hexdigest()!=previous["gpu_hash"]:
                    raise Stop("GPU report changed")
                record=json.loads(path.read_text())
                draft=linux.validated_draft(board,record,path)
                board.watch.cooldown()
                board.dynamic(draft)
                board.set(record["best"]["mask"])
                board.check(record["best"]["mask"])
            board.watch.phase("live")
            data["result"]=saved
            data["active"]=daily
            save()
            print("CPU live · Strg+C / Ctrl+C",flush=True)
            cursor=board.cursor()
            try:
                while True:
                    board.guard()
                    chip.cap.check()
                    chip.sample()
                    next_cursor=board.cursor()
                    board.journal(cursor,{})
                    cursor=next_cursor
                    time.sleep(cpu.INTERVAL)
            except KeyboardInterrupt:
                data["active"]=None
        else:
            data["result"]=cpu.search(dict(scale=0),action=="cpu-oc",test,lower)
            if action=="suite":
                print("CPU UV",data["result"]["daily"],flush=True)
                # Die geprüfte UV-Stufe beim ermittelten CPU-Takt während der GPU-Suche beibehalten.
                data["active"]=dict(phase="gpu")
                save()
                board.watch.cooldown()
                board.check_stock()
                gpu_scan()
                record=json.loads(path.read_text())
                board.check_stock()
                board.clock(cpu.GPU_START)
                data["active"]=dict(phase="mixed")
                save()
                chip.daily=data["result"]["daily"]
                board.watch.cooldown()
                board.watch.phase("mixed")
                data["mixed"]=mixed(board,chip,record,path)
                data["gpu_hash"]=hashlib.sha256(path.read_bytes()).hexdigest()
                data["active"]=None
        board.watch.cpu_reader=None
        chip.restore()
        board.restore()
        board.watch.check()
        data["status"]="PASS"
        if not live:
            save_json(file,data)
    except BaseException as exc:
        data.update(error=str(exc) or type(exc).__name__,status="STOP")
        save_json(file,dict(status="STOP"))
        raise
    finally:
        save()
        show(data)
