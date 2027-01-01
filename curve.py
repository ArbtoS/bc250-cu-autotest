"""Spannungssuche für eine bestandene WGP-Maske. Der Entwurf bleibt vom Live-Profil getrennt."""
import hashlib
import re
import tomllib
from core import Stop, atomic

STEP = 10  # mV je Absenkung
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
    frequencies=sorted({f for f,v in pairs if f<=limit}|set(selected))
    prefix=re.split(r"(?m)^[ \t]*\[\[safe-points\]\][ \t]*$",text)[0]
    if prefix==text:
        raise Stop("TT layout")
    lines=[prefix.rstrip()]
    for f in frequencies:
        v=selected.get(f,baseline(raw,f))
        if not baseline(raw,f)-DEPTH<=v<=baseline(raw,f):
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
    raw=hw.raw
    top=data["best"]["mhz"]
    low=min(session.plan["clocks"])
    # Bestehende Zwischenpunkte mitprüfen, damit die TT-Kurve monoton bleibt.
    stages=sorted({f for f in session.plan["clocks"] if f<=top} |
                  {f for f,v in points(raw) if low<=f<=top})
    previous=max(v for f,v in points(raw) if f<low)
    chosen={}
    for f in stages:
        start=baseline(raw,f)
        if not probe(session,f,start,"baseline",PROBE):
            raise Stop(f"baseline {f} MHz")
        last=start
        for v in range(start-STEP,max(previous,start-DEPTH)-1,-STEP):
            if not probe(session,f,v,"search",PROBE):
                break
            last=v
        final=min(start,last+RESERVE)
        if not probe(session,f,final,"reserve",RECHECK):
            raise Stop(f"reserve {f} MHz")
        chosen[f]=previous=final
    draft=render(raw,chosen)
    if not probe(session,top,chosen[top],"dynamic",session.plan.get("seconds",DYNAMIC),draft):
        raise Stop("TT dynamic")
    data["curve"]=dict(points=chosen,sha256=hashlib.sha256(draft).hexdigest(),
                       baseline=hashlib.sha256(raw).hexdigest())
    atomic(session.path.with_suffix(".draft.toml"),draft)
    session.save()
