"""Planung und dauerhafte Protokollierung. Identischer Ablauf für Hardware und Simulation."""
import itertools
import math
import json
import os
import time
from pathlib import Path

VERSION = "Beta 0.61"
MAX_GPU = 2000  # MHz, Obergrenze für Test und Freigabe auf allen Boards
CLOCKS = [1500, 1600, 1700, 1850, MAX_GPU]
FAIL_LIMIT = 3  # aufeinanderfolgende Rechenfehler, dann keine weitere Kombination starten
LIMITS = [90, 85]  # CPU und GPU Edge in °C
# Mindestdauer der ALU-Last in Sekunden. Im Abschlusstest laufen beide Pipelines wiederholt.
SECONDS = {"quick": 4, "full": 12, "single": 12}
SOAK = {"quick": 30, "full": 900}
GAIN = 0.02  # Mindestens 2 % mehr Durchsatz pro WGP gegenüber der Referenz.
NAMES = [f"{i//10}.{i//5%2}.{i%5}" for i in range(20)]


def atomic(path, data):
    """Datei und Verzeichniseintrag auch gegen plötzlichen Stromausfall absichern."""
    tmp = path.with_suffix(path.suffix+".new")
    with tmp.open("wb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    # Unter Windows können Synchronisierung oder Scanner die Zieldatei kurz sperren.
    # Immer atomar ersetzen, bei dauerhafter Sperre vor der nächsten Änderung abbrechen.
    for delay in (0.02,0.05,0.1,0.2,0.4,None):
        try:
            os.replace(tmp,path)
            break
        except PermissionError:
            if os.name!="nt" or delay is None:
                raise
            time.sleep(delay)
    if os.name == "posix":
        fd = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def mask(base, extra):
    result = base.copy()
    for name in extra:
        i = NAMES.index(name)
        result[i//5] |= 1 << (i%5)
    return result


def hidden(base):
    return [n for i, n in enumerate(NAMES) if not base[i//5] & (1 << (i%5))]


def credible(ref, sample, count):
    """Indirekter Lastnachweis. Ein Gewinn innerhalb der Streuung genügt nicht."""
    for item in (ref,sample):
        if (not math.isfinite(item["rate"]) or item["rate"]<=0 or
                not math.isfinite(item["mad"]) or item["mad"]<0):
            raise Stop("GPU throughput / invalid sample")
    return sample["rate"] - ref["rate"] > max(
        GAIN*count*ref["rate"], 3*(ref["mad"]+sample["mad"]))


class Stop(RuntimeError):
    """Ein sicherheitsrelevanter Befund beendet den gesamten Durchgang."""


class Session:
    def __init__(self, path, hw, plan=None):
        self.path, self.hw = Path(path), hw
        if plan:
            self.data = dict(version=VERSION, plan=plan, hardware=hw.info, results={},
                             active=None, best=None, finished=False)
            self.save()
        else:
            self.data = json.loads(self.path.read_text("utf8"))
        self.plan = self.data["plan"]
        self.rows = self.data["results"]
        self.hw.checkpoint = self.save
        self.failures = 0

    def save(self):
        atomic(self.path, json.dumps(self.data, indent=2, ensure_ascii=False).encode())

    def begin(self,row):
        """Vor der Umschaltung Messung und Ziel getrennt für die Absturzdiagnose sichern."""
        from runs import stamp
        if hasattr(self.hw,"history"):
            self.hw.history.guard(row)
        if hasattr(self.hw,"sample"):
            row["last_sample"]=self.hw.sample()
            row["sample_time"]=stamp()
            row["before_switch"]=True
        self.data["active"]=row
        self.save()

    def recover(self):
        """Unvollständige Versuche sperren. Ein abgebrochener Referenztest muss neu laufen."""
        active = self.data["active"]
        if active:
            from runs import incident, MANDATORY
            active.update(status="SUSPECT", interrupted=True)
            active.setdefault("reason","interrupted")
            incident(self,active,active["reason"])
            self.data.setdefault("interruptions", []).append(active)
            # Pflichtprüfungen beginnen erst nach manuell bestätigtem resume neu.
            if active["phase"] in MANDATORY:
                self.data.setdefault("probes",{}).pop(active["key"],None)
            elif active["phase"]=="search":
                self.data.setdefault("probes",{})[active["key"]]=active
            elif active.get("key") and active["extra"] and active["phase"] not in ("restore","long"):
                self.rows[active["key"]] = active
            self.data["active"] = None
            self.save()

    def trial(self, phase, mhz, extra, ref=None):
        """Ergebnis erst nach Rückkehr zur Referenz als abgeschlossen speichern."""
        bounds=self.plan.get("bounds",{})
        if 24+2*len(extra)>bounds.get("cu",40) or mhz>bounds.get("gpu_mhz",MAX_GPU):
            raise Stop("CU / MHz / 29")
        key = f"{mhz}/{phase}/" + ",".join(extra)
        if key in self.rows and (extra or self.rows[key]["status"]=="PASS"):
            return self.rows[key]
        base = self.hw.base
        target = mask(base, extra)
        mode = self.plan["mode"]
        duration = SOAK[mode] if phase == "soak" else SECONDS[mode]
        from runs import stamp,incident
        row = dict(key=key, started=stamp(), phase=phase, mhz=mhz, extra=list(extra), mask=target,
                   cu=24+2*len(extra), status="UNTESTED", seconds=duration, measurements=[])
        remaining = max(0, self.minimum-len(self.rows)-1)
        soak_left = sum(not any(r["mhz"]==m and r["phase"]=="soak" for r in self.rows.values())
                        for m in self.plan["clocks"] if m>=mhz and mode!="single")
        eta = (remaining+1)*SECONDS[mode] + soak_left*(SOAK.get(mode,0)-SECONDS[mode])
        print(f"[{len(self.rows)+1}] {key} | {row['cu']} CU | ~{eta} s + Vulkan", flush=True)
        if self.plan.get("tune"):
            from curve import baseline,reference_raw
            row["mv"]=baseline(reference_raw(self.hw),mhz)
        if hasattr(self.hw,"history") and self.hw.history.blocked(row):
            row.update(status="SKIP",reason="history")
            self.rows[key]=row
            self.save()
            return row
        self.begin(row)
        start = time.monotonic()
        switched = False
        try:
            self.hw.guard()
            switched = True
            self.hw.set(target)
            self.hw.check(target)
            # Nach einem Rechenfehler die Maske sofort zurücknehmen, nie unter Last wiederholen.
            result = self.hw.test(row, duration)
            row["measurements"].append(result)
            if result["errors"]:
                row.update(status="FAIL", reason="verification")
                if hasattr(self.hw,"history"):
                    self.hw.history.record(row,"verification")
                self.failures+=1
                if self.failures>=FAIL_LIMIT:
                    raise Stop("repeated verification errors")
            elif extra and not credible(ref, result, len(extra)):
                # Beim Einzelvergleich kann die schwächere Engine den Gewinn verdecken.
                # Die Kontrolle ist nur ein Vergleichswert, nie ein Freigabenachweis.
                status="CHECK" if phase in ("single","control") else "SUSPECT"
                row.update(status=status, reason="throughput")
            else:
                row["status"] = "PASS"
                self.failures=0
            self.hw.check(target)
            self.hw.guard()
        except BaseException as exc:
            status = str(exc).split(" ")[0]
            row.update(status=status if status in ("TIMEOUT", "THERMAL", "CRASH") else "SUSPECT",
                       reason=str(exc) or type(exc).__name__)
            if hasattr(self.hw,"history") and status in ("TIMEOUT","CRASH","SUSPECT"):
                self.hw.history.record(row,status)
            incident(self,row,row["reason"])
            raise
        finally:
            row["elapsed"] = round(time.monotonic()-start, 3)
            row["restoring"] = True
            try:
                self.save()
            finally:
                if switched and extra:
                    self.hw.set(base)
                    self.hw.check(base)
            row.pop("restoring")
            self.rows[key] = row
            self.data["active"] = None
            self.save()
        return row

    def execute(self):
        """Temperaturen auch bei Pausen, Registerwechseln, Dienstwechseln und Rückstellung prüfen."""
        if not hasattr(self.hw,"temperatures"):
            return self.run_plan()
        from safety import Watch
        if self.data["finished"]:
            raise Stop("finished")
        from contextlib import nullcontext
        existing=getattr(self.hw,"watch",None)
        watch=existing or Watch(self.hw)
        if "thermal" in self.data:
            self.data.setdefault("thermal_history",[]).append(self.data["thermal"])
        self.data["thermal"]=watch.stats
        try:
            with (nullcontext(watch) if existing else watch):
                self.run_plan()
        except BaseException as exc:
            self.data["finished"]=False
            self.data["abort"]=str(exc) or type(exc).__name__
            self.save()
            raise
        self.data["finished"]=True
        self.save()

    def run_plan(self):
        """Je Takt absteigend nach Größe suchen. Nur eine bestandene Dauerlast zählt."""
        if self.data["hardware"] != self.hw.info or self.data["version"] != VERSION:
            raise Stop("Hardware / software / configuration mismatch")
        if self.data["finished"]:
            raise Stop("finished")
        self.recover()
        self.data.pop("abort", None)
        # Beim Fortsetzen der Spannungssuche keine abgeschlossenen WGP-Stufen neu anfahren.
        completed_scan=self.data.get("scan_complete") and self.plan.get("tune")
        if not completed_scan:
            self.data["best"] = None
        self.data.pop("curve",None)
        candidates = hidden(self.hw.base) if self.plan.get("bounds",{}).get("cu",40)>24 else []
        single = self.plan.get("single")
        if single:
            if single not in candidates:
                raise Stop("WGP")
            candidates = [single]
        clocks = self.plan["clocks"]
        self.minimum = len(clocks)*(1+len(candidates)+(0 if single else 2+len(candidates)))
        self.data.setdefault("original", self.hw.original)
        self.data["entry"] = self.hw.original
        self.save()
        try:
            # Auch bei Wiederaufnahme oder importierter Maske immer frisch bei 24 CU beginnen.
            if hasattr(self.hw,"standard"):
                from runs import warmup
                warmup(self)
            if self.plan["mode"] in ("reference","long","undervolt"):
                from runs import isolated
                isolated(self)
            elif completed_scan:
                from curve import tune
                tune(self)
            else:
                self.scan_clocks(clocks,candidates,single)
        except BaseException as exc:
            self.data["abort"] = str(exc) or type(exc).__name__
            self.save()
            raise
        finally:
            self.data["rollback_pending"] = True
            try:
                self.save()
            finally:
                self.hw.restore()
            self.data["rollback_pending"] = False
            self.save()
        if not hasattr(self.hw,"temperatures"):
            self.data["finished"] = True
            self.save()

    def build_group(self,mhz,tested,reference):
        """Zuerst passend zur schwächeren Engine ergänzen, bei Gleichstand paarweise.

        Nur gültige Messungen ohne Rechenfehler dürfen antreten. Bei fehlendem
        Einzelgewinn nie die komplette Auswahl auf Verdacht gleichzeitig aktivieren.
        """
        accepted=[]
        rejected=[]
        remaining=list(tested)
        while remaining:
            current=mask(self.hw.base,accepted)
            def imbalance(names):
                bits=mask(current,names)
                return abs(sum(v.bit_count() for v in bits[:2])-sum(v.bit_count() for v in bits[2:]))
            # Bei gleicher Balance möglichst kleine Schritte. Im zweiten Versuch
            # auch andere Partner testen, damit ein schlechtes Paar nicht alle sperrt.
            options=[(n,) for n in remaining if
                     self.rows[f"{mhz}/single/{n}"]["status"]=="PASS" or accepted]
            waiting={n for n in remaining if self.rows[f"{mhz}/single/{n}"]["status"]=="CHECK"}
            options.extend((a,b) for a,b in itertools.product(
                [n for n in remaining if n[0]=="0"],[n for n in remaining if n[0]=="1"])
                if a in waiting or b in waiting)
            # Nach einem Fehler zuerst eine disjunkte Ergänzung wählen. Ein
            # fehlerhaftes Paar nicht dreimal nur mit anderem Partner belasten.
            def priority(add):
                overlap=sum(len(set(add)&bad) for bad in rejected)
                return (overlap,imbalance(add),len(add))
            for add in sorted(options,key=priority):
                attempt=sorted(accepted+list(add))
                if 24+2*len(attempt)>self.plan.get("bounds",{}).get("cu",40):
                    continue
                if any(bad.issubset(attempt) for bad in rejected):
                    continue
                if len(attempt)==1:
                    status=self.rows[f"{mhz}/single/{attempt[0]}"]["status"]
                else:
                    status=self.trial("group",mhz,attempt,reference)["status"]
                if status=="PASS":
                    accepted=attempt
                    remaining=[n for n in remaining if n not in add]
                    break
                if status in ("FAIL","SKIP"):
                    rejected.append(set(attempt))
            else:
                break
        return accepted,rejected

    def scan_clocks(self,clocks,candidates,single):
        """WGP-Stufen einmal prüfen und vor Beginn der Spannungssuche abschließen."""
        if self.plan.get("total") and not hasattr(self.hw,"standard"):
            from runs import isolated
            isolated(self,precheck=True)
        for index,mhz in enumerate(clocks):
            if self.plan.get("suite"):
                import gaming
                gaming.eta(gaming.estimate(self.plan,clocks[index:]))
            self.hw.guard()
            if hasattr(self.hw,"standard") and mhz!=clocks[0]:
                self.hw.watch.cooldown()
            if not self.plan.get("tune"):
                self.begin(dict(phase="clock",extra=[],mhz=mhz))
                self.hw.clock(mhz)
            # Auch nach Wiederaufnahme vor der ersten Last den Werkszustand setzen.
            self.begin(dict(phase="restore", extra=[], mhz=mhz,mask=self.hw.base))
            self.hw.set(self.hw.base)
            self.hw.check(self.hw.base)
            self.data["active"] = None
            self.save()
            if self.plan.get("tune"):
                from curve import baseline,reference_raw
                mv=baseline(reference_raw(self.hw),mhz)
                self.begin(dict(phase="clock",extra=[],mhz=mhz,mv=mv,mask=self.hw.base))
                self.hw.fixed_clock(mhz,mv)
                self.data["active"]=None
                self.save()
            ref = self.trial("reference", mhz, [])
            if ref["status"] != "PASS":
                # Oberhalb der bestandenen Stufe keine weiteren Versuche zulassen.
                best = self.data["best"]
                if not best or best["mhz"] >= mhz:
                    raise Stop("24 CU reference")
                self.data["backoff"] = dict(failed=mhz, restored=best["mhz"])
                if self.plan.get("tune"):
                    self.hw.fixed_clock(best["mhz"],baseline(reference_raw(self.hw),best["mhz"]))
                else:
                    self.hw.clock(best["mhz"])
                self.save()
                break
            reference = ref["measurements"][0]
            if self.plan.get("suite") and mhz==1500:
                if self.trial("soak",mhz,[],reference)["status"]!="PASS":
                    raise Stop("24 CU baseline soak")
            # Nach hartem Abbruch kein automatischer Neuversuch mit höherem Takt.
            blocked = {n for r in self.rows.values()
                       if r.get("interrupted") or r["status"] in ("CRASH","TIMEOUT")
                       or (r["phase"]=="single" and r["status"] not in ("PASS","CHECK"))
                       for n in r["extra"]}
            # Ein unauffälliger Einzeltest ohne Durchsatzgewinn darf in einer
            # ausgeglichenen Gruppe antreten. Er allein gibt keine Maske frei.
            tested = [n for n in candidates if n not in blocked and
                      self.trial("single",mhz,[n],reference)["status"] in ("PASS","CHECK")]
            if single:
                continue
            good,rejected=self.build_group(mhz,tested,reference)
            for count in range(len(good), -1, -1):
                for subset in itertools.combinations(good, count):
                    # Eine bereits fehlerhafte Kombination nicht noch einmal belasten.
                    if len(subset)==1 and self.rows[f"{mhz}/single/{subset[0]}"]["status"]!="PASS":
                        continue
                    if any(bad.issubset(subset) for bad in rejected):
                        continue
                    if self.trial("group", mhz, subset, reference)["status"] != "PASS":
                        rejected.append(set(subset))
                        continue
                    final = self.trial("soak", mhz, subset, reference)
                    if final["status"] != "PASS":
                        rejected.append(set(subset))
                        continue
                    # Der Gruppenwert allein könnte ein inaktives WGP verdecken.
                    # Jedes Mitglied muss auch gegenüber der Gruppe ohne dieses WGP beitragen.
                    if len(subset)>1:
                        full = final["measurements"][0]
                        for name in subset:
                            reduced = tuple(n for n in subset if n!=name)
                            control = self.trial("control",mhz,reduced,reference)
                            if (control["status"] not in ("PASS","CHECK") or not credible(
                                    control["measurements"][0],full,1)):
                                final.update(status="SUSPECT",reason="control "+name)
                                self.save()
                                break
                        if final["status"]!="PASS":
                            continue
                    # Höhere Stufen dürfen nur bereits gemeinsam bestandene WGPs verwenden.
                    candidates=list(subset)
                    best = self.data["best"]
                    if self.plan.get("suite"):
                        from gaming import select
                        select(self,final,reference)
                    elif not best or (final["cu"], mhz) > (best["cu"], best["mhz"]):
                        self.data["best"] = final
                    break
                else:
                    continue
                break
            else:
                raise Stop("soak")
        if self.plan.get("tune"):
            from curve import tune
            self.data["scan_complete"]=True
            self.save()
            tune(self)


class Demo:
    """Simulierte Register mit absichtlich unverträglicher Zweierkombination."""
    base = [7]*4
    info = {"simulation": True, "base": base}
    original = base
    @property
    def raw(self):
        from curve import SIM_CONFIG
        return SIM_CONFIG

    def fixed_clock(self,mhz,mv):
        self.mhz,self.mv=mhz,mv

    def dynamic(self,draft):
        self.draft=draft

    def guard(self):
        pass

    def set(self, target):
        self.current = target

    def check(self, target):
        if self.current != target:
            raise Stop("readback")

    def check_stock(self):
        if self.original[:4]!=self.base:
            raise Stop("24 CU")

    def clock(self, mhz):
        self.mhz = mhz

    def restore(self):
        self.set(self.original)

    def test(self, row, duration):
        if row["phase"] in ("baseline","search","reserve","dynamic") and "mv" in row:
            row["measured_mv"]=row["mv"]
        if row["phase"]=="search":
            from curve import baseline,reference_raw
            return dict(errors=int(row["mv"]<=baseline(self.raw,row["mhz"])-30))
        extra = row["extra"]
        return dict(rate=120+10*len(extra), mad=0,noise=0,
                    fps=(120+10*len(extra))*row.get("mhz",1500)/1500, errors=int({"0.0.3","0.0.4"} <= set(extra)))
