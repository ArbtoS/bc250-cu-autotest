"""Wiederverwendbare Prüfergebnisse, unabhängige Lasttests und Abbruchprotokoll."""
from datetime import datetime, timezone
import json
from core import VERSION, Stop, atomic, hidden, mask, SOAK

REFERENCE_SECONDS = 60
DEFAULT_MINUTES = 15
MAX_MINUTES = 1440
MANDATORY = ("baseline","reserve","dynamic")


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_json(path, data):
    atomic(path,json.dumps(data,ensure_ascii=False,indent=2).encode())


def verified(path, hw):
    """Nur abgeschlossene Volltests derselben Hardware und passenden TOML zulassen."""
    file=path.with_suffix(".verified.json")
    if not file.exists():
        raise Stop("WGP / ./start.sh full")
    record=json.loads(file.read_text("utf8"))
    best=record["best"]
    expected=record["hardware"].copy()
    if record.get("accepted_hash")==hw.info.get("toml") and record.get("accepted_hash"):
        expected["toml"]=record["accepted_hash"]
    extra=best["extra"]
    if (record["version"]!=VERSION or expected!=hw.info or best["phase"]!="soak"
            or best["status"]!="PASS" or best["seconds"]<SOAK["full"]
            or not best["measurements"] or any(m["errors"] for m in best["measurements"])
            or len(set(extra))!=len(extra) or not set(extra)<=set(hidden(hw.base))
            or best["mask"]!=mask(hw.base,extra) or best["cu"]!=24+2*len(extra)
            or best["mhz"] not in record["clocks"]):
        raise Stop("WGP / hardware / TT / ./start.sh full")
    return record


def remember(session):
    """Kurze oder abgebrochene Läufe dürfen einen bestandenen Volltest nicht ersetzen."""
    data=session.data
    if data["finished"] and not data["plan"].get("suite") and data["plan"]["mode"] in ("full","undervolt") and data.get("best"):
        save_json(session.path.with_suffix(".verified.json"),dict(
            version=VERSION, hardware=data["hardware"],best=data["best"],
            clocks=sorted(set(data["plan"]["clocks"])|{data["best"]["mhz"]}),accepted_hash=data.get("curve",{}).get("sha256")))


def attach(plan,path,hw):
    """Vor dem Archivieren des aktuellen Laufs die Quelle für einen Einzeltest prüfen."""
    if not plan or not plan.get("use_best"):
        return
    record=verified(path,hw)
    best=record["best"]
    if plan["mode"]=="undervolt" and record["hardware"]!=hw.info:
        raise Stop("TT / ./start.sh full")
    plan["source"]=best
    plan["clocks"]=[f for f in record["clocks"] if f<=best["mhz"]]


def incident(session,row,reason):
    """Abbruch getrennt vom aktiven Lauf sichern. Fehlende Messwerte bleiben unbekannt."""
    event=dict(row)
    event["reason"]=str(reason)
    event["recorded"]=event.get("sample_time") or event.get("started") or stamp()
    session.data["last_incident"]=event
    save_json(session.path.with_suffix(".incident.json"),event)


def latest(path,data):
    if data.get("active"):
        return data["active"]
    file=path.with_suffix(".incident.json")
    return json.loads(file.read_text("utf8")) if file.exists() else data.get("last_incident")


def warmup(session):
    """Eingangslast ohne alte Freigaben. Vor der Wiederverwendung einer Maske schrittweise aufbauen."""
    board=session.hw
    plan=session.plan
    board.check_stock()
    # Referenz und Stock-Dauerlast sind selbst der erste Prüfpunkt.
    if plan["mode"]=="reference" or (plan["mode"]=="long" and not plan.get("source")):
        board.clock(1500)
        return
    from curve import baseline
    from core import SECONDS
    source=plan.get("source")
    if not source and session.data.get("scan_complete"):
        source=session.data["best"]
    steps=[(1500,[])]
    if source:
        extra=source["extra"]
        steps.extend((1500,extra[:i+1]) for i in range(len(extra)))
        steps.extend((f,extra) for f in plan["clocks"] if 1500<f<=source["mhz"])
    session.data["entry_tests"]=[]
    for f,extra in steps:
        target=mask(board.base,extra)
        seconds=SECONDS["full"] if extra or f!=1500 else REFERENCE_SECONDS
        row=dict(phase="entry",extra=list(extra),mask=target,mhz=f,seconds=seconds,
                 mv=baseline(board.standard,f),started=stamp(),status="SUSPECT")
        session.begin(row)
        try:
            if f!=1500 or not extra:
                board.clock(f)
            if extra:
                board.set(target)
            else:
                board.check_stock()
            board.check(target)
            result=board.test(row,seconds)
            board.guard()
            if result["errors"]:
                raise Stop("entry verification")
            row.update(status="PASS",measurement=result)
        except BaseException as exc:
            incident(session,row,exc)
            raise
        session.data["entry_tests"].append(row)
        session.data["active"]=None
        session.save()
    if source:
        board.set(board.base)
        board.check(board.base)
        board.clock(1500)


def isolated(session,precheck=False):
    """Einzelne 24-CU-Prüfung ohne Umschaltung oder Dauerlast mit geprüfter Maske."""
    plan,hw,data=session.plan,session.hw,session.data
    mode="reference" if precheck else plan["mode"]
    if mode=="undervolt":
        from curve import tune
        data["best"]=plan["source"]
        tune(session)
        return
    source=plan.get("source")
    from curve import points
    mhz=source["mhz"] if source else 1500
    target=source["mask"] if source else hw.base
    if not source and hw.original[:4]!=hw.base:
        raise Stop("24 CU / ./start.sh stock")
    key=f"{mode}/{mhz}"
    if precheck and session.rows.get(key,{}).get("status")=="PASS":
        return
    row=dict(key=key,phase=mode,mask=target,extra=source["extra"] if source else [],
             mhz=mhz,cu=source["cu"] if source else 24,started=stamp(),
             seconds=REFERENCE_SECONDS if precheck else plan["seconds"],measurements=[],status="SUSPECT",unchanged=False)
    session.begin(row)
    print(f"{mode} | {row['cu']} CU | {row['seconds']} s",flush=True)
    try:
        hw.guard()
        if source:
            hw.clock(mhz)
            hw.set(target)
            hw.check(target)
        else:
            hw.check_stock()
        result=hw.test(row,row["seconds"])
        row["measurements"].append(result)
        hw.guard()
        if source:
            hw.check(target)
        else:
            hw.check_stock()
        if result["errors"]:
            raise Stop("verification")
        row["status"]="PASS"
    except BaseException as exc:
        row["reason"]=str(exc) or type(exc).__name__
        incident(session,row,row["reason"])
        raise
    finally:
        session.rows[key]=row
        data["active"]=None
        session.save()
