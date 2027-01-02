"""Auswahl für den Gesamtlauf. Nur gemessene Grafikleistung und bestandene Masken vergleichen."""
import math
from core import Stop, SOAK, SECONDS
from safety import MARGINS

FRAME_SECONDS=4  # Sekunden im Rastertest nach dem Aufwärmen
TIE=0.02  # Bis 2 % Vorsprung den kühleren Kandidaten bevorzugen
MAX_TIE=0.05  # Bei Messstreuung höchstens 5 % Leistung für Reserve aufgeben
TIGHT=8  # Kelvin zur harten Grenze, bei weniger Reserve größere Toleranz
AGING=5  # Kelvin Differenz bei identischer Mischlast, nur ein Hinweis
DE=False


def tr(de,en):
    return de if DE else en


def headroom(peak,limits):
    """Der Sensor mit weniger Abstand begrenzt das gesamte Board."""
    if not peak:
        return None
    return round(min(limit-peak[k] for k,limit in zip(("cpu","gpu"),limits)),2)


def rank(rows,limits,cpu_gap=None):
    """Bei annähernd gleicher Bildrate nach Reserve und danach nach Aufwand entscheiden."""
    def measure(row):
        m=row["measurements"][0]
        if (row["status"]!="PASS" or m["errors"] or not math.isfinite(m["fps"])
                or m["fps"]<=0 or not math.isfinite(m["noise"]) or m["noise"]<0):
            raise Stop("GPU raster")
        return m
    fastest=max(rows,key=lambda r:measure(r)["fps"])
    top=measure(fastest)
    gap=headroom(top.get("peak"),limits)
    tight=(cpu_gap is not None and cpu_gap<=MARGINS["single"]+3
           or gap is not None and gap<=TIGHT+MARGINS["single"]-MARGINS["mixed"])
    def score(row):
        m=measure(row)
        tolerance=MAX_TIE if tight else min(MAX_TIE,max(TIE,3*(m["noise"]+top["noise"])/top["fps"]))
        spare=headroom(m.get("peak"),limits)
        return (top["fps"]-m["fps"]>top["fps"]*tolerance,
                -(spare if spare is not None else 0),row["mhz"],row["cu"],-m["fps"])
    return min(rows,key=score)


def select(session,maximum,reference):
    """Kleinere schnelle Masken erst nach Dauerlast und Einzelbeitrag zulassen."""
    from core import credible
    data=session.data
    f=maximum["mhz"]
    options=[maximum]
    for r in session.rows.values():
        if (r["mhz"]==f and r["status"]=="PASS" and r["phase"] in ("reference","single","group","control")
                and set(r["extra"])<set(maximum["extra"])):
            options.append(r)
    limits=session.plan["limits"]
    gap=session.plan.get("cpu_gap")
    pick=rank(options,limits,gap)
    if pick is not maximum:
        extra=pick["extra"]
        run=session.trial("soak",f,extra,reference)
        if run["status"]!="PASS":
            raise Stop("GPU alternative soak")
        for unit in extra if len(extra)>1 else []:
            small=session.trial("control",f,[n for n in extra if n!=unit],reference)
            if small["status"] not in ("PASS","CHECK") or not credible(small["measurements"][0],run["measurements"][0],1):
                raise Stop("GPU alternative control")
        options=[maximum,run]
    else:
        options=[maximum]
    keys=data.setdefault("shortlist",[])
    keys.extend(r["key"] for r in options if r["key"] not in keys)
    data["best"]=rank([session.rows[k] for k in keys],limits,gap)
    session.save()


def estimate(plan,clocks):
    """Grobe Restzeit ohne variable Abkühlpausen, Zusatzmasken oder Wiederholungen."""
    stages=len(clocks)
    minimum=stages*(SOAK["full"]+SECONDS["full"]+FRAME_SECONDS*2)
    if plan.get("tune"):
        from curve import PROBE,RECHECK,DYNAMIC,STEP,DEPTH
        minimum+=stages*(PROBE*(1+DEPTH//STEP)+RECHECK)+plan.get("seconds",DYNAMIC)
        if plan.get("total"):
            minimum+=SOAK["full"]
    if plan.get("suite"):
        from processor import LONG
        minimum+=LONG
    return minimum


def eta(seconds):
    minutes=math.ceil(seconds/60)
    print(tr("Restzeit ca.","Estimated remaining"),f"{minutes//60} h {minutes%60:02} min",flush=True)


def summary(record):
    """Ergebnis einschließlich der synthetischen Referenz kompakt in der Menüsprache."""
    item=record.get("gaming")
    if not item:
        return
    print(tr("Gaming-Empfehlung","Gaming recommendation") if record["status"] in ("PASS","SIMULATION")
          else tr("Messung ohne Freigabe","Measurement only"))
    print(tr("Eingang","Initial"),item["entry_cu"],"CU | CPU",item["entry_cpu"],"MHz | Scale",item["entry_scale"],
          "| TT",item.get("entry_gpu","—"),"MHz")
    print("CPU",item["cpu"],"MHz | Scale",item["scale"],"| VID",item["vid"],"mV | GPU",
          item["cu"],"CU",item["mhz"],"MHz",item["mv"],"mV")
    print(tr("Synthetischer Grafiktest","Synthetic graphics test"),
          f'24 CU / 1500 MHz → {item["cu"]} CU / {item["mhz"]} MHz | ',
          f'{item["reference"]:.1f} → {item["fps"]:.1f} FPS ({item["gain"]:+.1f} %)')
    if "delta" in item:
        print(tr("Spitzen bei gleicher GPU-Testdauer","Peaks at equal GPU test duration"),
              f'CPU {item["delta"]["cpu"]:+.1f} °C | GPU {item["delta"]["gpu"]:+.1f} °C')
    if "gap" in item:
        print(tr("Mischlast · Abstand zur Abschaltgrenze","Mixed load · margin to cut-off"),
              item["gap"],"K | CPU",item["peak"]["cpu"],"°C | GPU",item["peak"]["gpu"],"°C")
    if record.get("comparison"):
        print(tr("Mischlastvergleich","Mixed load comparison"),
              " / ".join(f'{r["mhz"]} MHz {r["fps"]:.1f} FPS' for r in record["comparison"]))
    if item.get("trend"):
        trend=item["trend"]
        print(tr("Zum letzten Vergleich","Since last comparable run"),
              f'CPU {trend["delta_C"]["cpu"]:+.1f} °C | GPU {trend["delta_C"]["gpu"]:+.1f} °C | '
              f'FPS {trend["delta_pct"]:+.1f} % |',tr("neue Sperren","new blocks"),trend["new_faults"])
        if trend["warm"]:
            print(tr("Temperaturanstieg prüfen, auch Raumtemperatur und Kühlung.",
                     "Check temperature rise, including ambient temperature and cooling."))
    print(tr("Reserve ab Suchpunkt","Margin from search point"),f'CPU +{item["margin"]} Scale | GPU +{item["gpu_margin"]} mV')


def describe(session,record,entry):
    """Für das Leistungsdelta nur zwei gleich lange Messungen mit fester GPU-Stufe verwenden."""
    ref=session["results"]["1500/reference/"]["measurements"][0]
    best=session["best"]
    m=best["measurements"][0]
    result=record["result"]
    daily=result["daily"]
    f=best["mhz"]
    voltage=int(session["curve"]["points"][str(f)])
    item=dict(cu=best["cu"],mhz=f,mv=voltage,cpu=daily["mhz"],scale=daily["scale"],
              vid=daily["vid"],margin=daily["scale"]-result["minimum"]["scale"],
              gpu_margin=voltage-session["voltage_min"][str(f)],
              reference=ref["fps"],fps=m["fps"],gain=100*(m["fps"]/ref["fps"]-1),**entry)
    peak=record["mixed"].get("gpu",{}).get("peak")
    if peak:
        item.update(peak={k:peak[k] for k in ("cpu","gpu")},gap=headroom(peak,session["plan"]["limits"]))
    baseline=session["results"].get("1500/soak/")
    if baseline and baseline["status"]=="PASS" and baseline["seconds"]==best["seconds"]:
        base=baseline["measurements"][0]
        item.update(reference=base["fps"],gain=100*(m["fps"]/base["fps"]-1))
        if base.get("peak") and m.get("peak"):
            item["delta"]={k:round(m["peak"][k]-base["peak"][k],1) for k in ("cpu","gpu")}
    record["gaming"]=item
