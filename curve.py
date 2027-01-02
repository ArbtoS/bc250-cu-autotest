"""Spannungssuche für eine bestandene WGP-Maske. Der Entwurf bleibt vom Live-Profil getrennt."""
import hashlib
import re
import tomllib
from core import MAX_GPU, Stop, atomic

DAILY_OFFSET = 50  # MHz unter der höchsten bestandenen Stufe, sofern über dem Starttakt
STEP = 5  # mV je Suchschritt, unabhängig von der Alltagsreserve
DEPTH = 40  # mV maximale Absenkung gegenüber dem eigenen TT-Ausgangspunkt
RESERVE = 10  # mV Abstand zum letzten bestandenen Suchpunkt
PROBE = 15  # Sekunden Mindestlast je Suchpunkt
RECHECK = 60  # Sekunden Mindestlast am gewählten Punkt einschließlich Reserve
DYNAMIC = 900  # Sekunden wechselnde Last mit dem temporären TT-Entwurf
READBACK = 8  # mV maximal tolerierte Abweichung vom Sollwert
SIM_CONFIG = b"""[temperature]
throttling = 85
[[safe-points]]
frequency = 500
voltage = 700
[[safe-points]]
frequency = 1500
voltage = 800
[[safe-points]]
frequency = 1700
voltage = 850
[[safe-points]]
frequency = 1850
voltage = 900
[[safe-points]]
frequency = 2000
voltage = 950
"""


# TT-Standardstützpunkte (filippor, 5b3ee89), auf den unveränderten Kernelbereich
# 1000–2000 MHz begrenzt. 1500 MHz nutzt den nächsthöheren Punkt bei 1600 MHz.
STANDARD = ((1000,700),(1175,700),(1400,750),(1500,800),(1600,800),
            (1700,850),(1850,900),(2000,950))


def standard_curve(raw):
    """Nur die Stützpunkte ersetzen. Timing und Temperaturschutz des Benutzers erhalten."""
    text=raw.decode()
    original=tomllib.loads(text)
    points(raw)
    prefix=re.split(r"(?m)^\s*\[\[safe-points\]\]\s*$",text)[0]
    if prefix==text or any(set(p)!={"frequency","voltage"} for p in original.pop("safe-points")):
        raise Stop("TT schema")
    if tomllib.loads(prefix)!=original:
        raise Stop("TT layout")
    return (prefix.rstrip()+"\n"+"".join(
        f"\n[[safe-points]]\nfrequency = {f}\nvoltage = {v}\n" for f,v in STANDARD)).encode()


def reference_raw(hw):
    return getattr(hw,"standard",hw.raw)


def points(raw):
    """Erlaubt nur eine eindeutige TT-Kennlinie mit monotoner Spannung."""
    data = tomllib.loads(raw.decode())
    pairs = sorted((p["frequency"],p["voltage"]) for p in data["safe-points"])
    if (len(pairs)<2 or any(type(n)!=int or n<=0 for pair in pairs for n in pair)
            or any(a>=c or b>d for (a,b),(c,d) in zip(pairs,pairs[1:]))
            or "frequency-range" in data):
        raise Stop("TT safe-points")
    return pairs


def baseline(raw,mhz):
    pairs=points(raw)
    if not pairs[0][0]<=mhz<=pairs[-1][0]:
        raise Stop("MHz")
    return next(v for f,v in pairs if f>=mhz)


def render(raw, selected):
    """Erhalte andere TOML-Abschnitte und begrenze den Takt auf die geprüfte Maske."""
    text=raw.decode()
    original=tomllib.loads(text)
    pairs=points(raw)
    if any(set(p)!={"frequency","voltage"} for p in original.pop("safe-points")):
        raise Stop("TT schema")
    limit=max(selected)
    if limit>MAX_GPU:
        raise Stop("GPU MHz")
    frequencies=sorted({f for f,v in pairs if f<=limit}|set(selected))
    prefix=re.split(r"(?m)^[ \t]*\[\[safe-points\]\][ \t]*$",text)[0]
    if prefix==text:
        raise Stop("TT layout")
    lines=[prefix.rstrip()]
    for f in frequencies:
        v=selected.get(f,baseline(raw,f))
        if not max(700,baseline(raw,f)-DEPTH)<=v<=baseline(raw,f)<=1129:
            raise Stop("mV")
        lines.append(f"[[safe-points]]\nfrequency = {f}\nvoltage = {v}")
    result=("\n\n".join(lines)+"\n").encode()
    check=tomllib.loads(result.decode())
    check.pop("safe-points")
    if check!=original or points(result)[-1][0]!=limit:
        raise Stop("TT profile")
    return result


def probe(session, mhz, mv, phase, seconds, draft=None):
    """Vor jeder Umschaltung sichern. Unterbrochene Suchpunkte niemals automatisch wiederholen."""
    data, hw = session.data,session.hw
    key=f"{phase}/{mhz}/{mv}"
    history=data.setdefault("probes",{})
    if key in history:
        return history[key]["status"]=="PASS"
    best=data["best"]
    from runs import stamp,incident
    row=dict(key=key,started=stamp(),phase=phase,mhz=mhz,mv=mv,mask=best["mask"],extra=best["extra"],
             seconds=seconds,status="SUSPECT",measurements=[])
    if phase=="search" and hasattr(hw,"history") and hw.history.blocked(row):
        history[key]=dict(row,reason="history")
        session.save()
        return False
    session.begin(row)
    print(f"{phase} | {mhz} MHz | {mv} mV | {seconds} s",flush=True)
    try:
        hw.guard()
        hw.set(hw.base)
        hw.check(hw.base)
        if draft is None:
            hw.fixed_clock(mhz,mv)
        else:
            hw.dynamic(draft)
        hw.guard()
        hw.set(best["mask"])
        hw.check(best["mask"])
        result=hw.test(row,seconds)
        row["measurements"].append(result)
        hw.guard()
        hw.check(best["mask"])
        if not result["errors"]:
            row["status"]="PASS"
        else:
            row["reason"]="verification"
            if hasattr(hw,"history"):
                hw.history.record(row,"verification")
    except BaseException as exc:
        row["reason"]=str(exc) or type(exc).__name__
        incident(session,row,row["reason"])
        session.save()
        raise
    history[key]=row
    data["active"]=None
    session.save()
    return row["status"]=="PASS"


def tune(session):
    """Von tiefen zu hohen Frequenzen suchen. Keine Erhöhung gegenüber dem Startprofil."""
    hw,data=session.hw,session.data
    raw=reference_raw(hw)
    low=min(session.plan["clocks"])
    if hasattr(hw,"standard"):
        hw.watch.cooldown()
    peak=data.setdefault("peak_result",data["best"])
    top=peak["mhz"]
    if top>MAX_GPU:
        raise Stop("GPU MHz")
    # Den reduzierten Alltagstakt separat unter Last belegen, niemals nur interpolieren.
    if top-low>=DAILY_OFFSET and session.plan.get("total"):
        top-=DAILY_OFFSET
        session.begin(dict(phase="daily-clock",mhz=top,extra=[],mask=hw.base))
        hw.set(hw.base)
        hw.check(hw.base)
        hw.fixed_clock(top,baseline(raw,top))
        ref=session.trial("reference",top,[])
        if ref["status"]!="PASS":
            raise Stop("daily reference")
        daily=session.trial("soak",top,peak["extra"],ref["measurements"][0])
        if daily["status"]!="PASS":
            raise Stop("daily soak")
        data["best"]=daily
        session.save()
    # Bestehende Zwischenpunkte mitprüfen, damit die TT-Kurve monoton bleibt.
    stages=sorted({top} | {f for f in session.plan["clocks"] if f<=top} |
                  {f for f,v in points(raw) if low<=f<=top})
    depth=session.plan.get("bounds",{}).get("gpu_uv",DEPTH)
    previous=max(v for f,v in points(raw) if f<low)
    chosen={}
    for f in stages:
        start=baseline(raw,f)
        if not probe(session,f,start,"baseline",PROBE):
            raise Stop(f"baseline {f} MHz")
        last=start
        measured=data["probes"][f"baseline/{f}/{start}"]["measured_mv"]
        for v in range(start-STEP,max(700,previous,start-depth)-1,-STEP):
            if not probe(session,f,v,"search",PROBE):
                break
            # 5 mV Sollabstand können kleiner als die Sensorauflösung sein.
            # Eine nicht messbare Absenkung nicht als zusätzliche Reserve werten.
            point=data["probes"][f"search/{f}/{v}"]
            if point["measured_mv"]>=measured:
                point.update(status="SUSPECT",reason="VDDGFX plateau")
                session.save()
                break
            measured=point["measured_mv"]
            last=v
        data.setdefault("voltage_min",{})[str(f)]=last
        final=min(start,last+RESERVE)
        if not probe(session,f,final,"reserve",RECHECK):
            raise Stop(f"reserve {f} MHz")
        if final>last and data["probes"][f"reserve/{f}/{final}"]["measured_mv"]<=measured:
            raise Stop(f"VDDGFX reserve {f} MHz")
        chosen[f]=previous=final
    draft=render(raw,chosen)
    if not probe(session,top,chosen[top],"dynamic",session.plan.get("seconds",DYNAMIC),draft):
        raise Stop("TT dynamic")
    data["curve"]=dict(points=chosen,sha256=hashlib.sha256(draft).hexdigest(),
                       baseline=hashlib.sha256(hw.raw).hexdigest())
    atomic(session.path.with_suffix(".draft.toml"),draft)
    session.save()
