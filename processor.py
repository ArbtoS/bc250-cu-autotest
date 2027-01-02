"""Optionale CPU-Prüfung mit der unveränderten SMU-Bibliothek von bc250-collective."""
import configparser
import hashlib
import importlib.util
import os
import re
from pathlib import Path
from safety import uninterrupted
import sys
import time
import urllib.request

from core import Stop, atomic
from cpucap import Cap, FLOOR, DOWN


class Warm(Stop):
    """Früher Laststopp vor dem thermischen Einzeltestlimit."""


class Unstable(Stop):
    """Erkennbarer Lastfehler ohne Kernel- oder Sensorfehler."""


# BC-250, nicht für andere Zen-Plattformen. Scale ist ein Kurvenkoeffizient, kein mV-Wert.
GPU_START = 1500  # MHz, gemeinsame Eingangsstufe
STOCK = 3500  # MHz, nur nach expliziter Bestätigung des Ausgangszustands
MAX_CLOCK = 3600  # MHz, absichtlich kleine erste OC-Reihe
STEP = 25  # MHz je Versuch
SCALE_STEP = 2
FINE_FROM = 1000  # mV, ab hier nur noch einzelne Scale-Schritte
MARGIN = 2  # Scale-Einheiten Richtung Standard für die Alltagsreserve
UV_TARGET = 950  # mV, Ziel der höchsten gemeldeten Last-VID je Suchstufe
STALL_STEPS = 3  # Ohne neue niedrigere VID nicht blind bis zum Scale-Limit weitersuchen.
MIN_SCALE = -50  # Untergrenze der verwendeten Upstream-Version
VID_STOP = 1250  # mV gemessene VID, keine elektrische Begrenzung
OC_START = 1125  # mV maximal vor der ersten Takterhöhung
CLOCK_TOL = 50  # MHz erlaubte Abweichung unter Last
SHORT = 30  # Sekunden pro Suchpunkt
LONG = 900  # Sekunden für die getrennte Alltagsprüfung
INTERVAL = 0.25  # Sekunden zwischen Messungen
CONF = Path("/etc/bc250-smu-oc.conf")
SERVICE = "bc250-smu-oc.service"
REV = "17294cb495cf80bbd27254c711af4742c979d951"
URL = "https://raw.githubusercontent.com/bc250-collective/bc250_smu_oc/"+REV+"/bc250_smu/"
HASHES = {
    "__init__.py": "6a206386c4c4f1387c978ab6ed5104579406a9b51d926b17a56359baa5420c6d",
    "api.py": "e88ef22f8006e32b734462be2e5e77729cdbaf6952e0dd347205d183a72a61dd",
    "transport.py": "fb9de3cf182e38e230c95bcf3c6b75a6271f4dfd675119235a629df532649b26",
    "mailbox.py": "09679d00a2a74424e03261d0ef2b2aa3106db99e557f1b1ee8fb34e727c0e320",
    "codec.py": "bb747622598b92ff43f10583ef93803bda4d6ae59b2480e74fc2abf6751db116",
    "api_q0.py": "066950069900efe18bab7fdc41165be006fc8b57136ba90bcdd034a777e6e12d",
    "api_q1.py": "31d7dc6053adb9ab29d49c649e0b678983865bff76ff7c62657b97aa3d7f5857",
    "api_q2.py": "a5da57c58230e4be02204efb8791ff49082fe7d4b78890d838c47439c0ee8f8d",
    "api_q3.py": "30464310e6c4f6146322dd0136255e7f6069c2c397509296e92519e0f0cd8c90",
    "api_q4.py": "1bc76c9eb4efa8064b7c97b91ea849a5a827969040a79cbb80b6ced627c4440a"
}


def library(root):
    """Nur die geprüften Module in einen eigenen, root-exklusiven Namensraum laden."""
    folder = root/("smu-"+REV)
    folder.mkdir(mode=0o700,exist_ok=True)
    if folder.is_symlink() or folder.stat().st_uid or folder.stat().st_mode & 0o077:
        raise Stop("SMU cache")
    for name,digest in HASHES.items():
        path=folder/name
        if not path.exists():
            with urllib.request.urlopen(URL+name,timeout=15) as stream:
                raw=stream.read(500000)
            if hashlib.sha256(raw).hexdigest()!=digest:
                raise Stop("SMU SHA256 "+name)
            atomic(path,raw)
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise Stop("SMU cache "+name)
    if set(p.name for p in folder.iterdir())!=set(HASHES):
        raise Stop("SMU cache contents")
    spec=importlib.util.spec_from_file_location("_bc250_pinned",folder/"__init__.py")
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod.Bc250Smu


def service_profile(unit, config, prop):
    """Nur einen abgeschlossenen, nachvollziehbaren Aufruf des Upstream-Werkzeugs übernehmen."""
    if (not config.is_file() or config.is_symlink() or config.stat().st_uid
            or config.stat().st_mode & 0o022 or config.stat().st_size>65536
            or prop("LoadState")!="loaded" or prop("Result")!="success"
            or prop("ExecMainStatus")!="0" or prop("ExecMainCode")!="1"
            or prop("SubState") not in ("dead","exited")
            or prop("NeedDaemonReload")!="no"):
        raise Stop("CPU profile / "+unit)
    # Nach Standby im Zweifel eine zu neue Konfiguration zurückweisen.
    start=int(prop("ExecMainStartTimestampMonotonic"))
    started=time.time()-float(Path("/proc/uptime").read_text().split()[0])+start/1e6
    if start<=0 or config.stat().st_mtime>started:
        raise Stop("CPU config newer than service")
    raw=config.read_bytes()
    cfg=configparser.ConfigParser(interpolation=None)
    cfg.read_string(raw.decode())
    f=cfg.getint("overclock","frequency")
    scale=cfg.getint("overclock","scale")
    if f!=STOCK or not MIN_SCALE<=scale<=0:
        raise Stop("CPU source MHz / scale")
    return dict(mhz=f,scale=scale,profile=hashlib.sha256(raw).hexdigest(),
                service=unit,config=str(config))


def applied_path(command):
    """Nur direkte Aufrufe mit genau einer Profil-Datei erkennen. Keine Shell ausführen."""
    matches=re.findall(r"argv\[\]=([^;]+)",command)
    if len(matches)!=1:
        raise Stop("CPU ExecStart")
    args=matches[0].split()
    if args and re.fullmatch(r"python3(?:\.\d+)?",Path(args[0]).name):
        args=args[1:]
    if not args or Path(args[0]).name not in ("bc250-apply","bc250_apply.py"):
        raise Stop("CPU apply tool")
    if len(args)!=3 or args[1] not in ("--apply","-a"):
        raise Stop("CPU apply arguments")
    config=Path(args[2])
    if not config.is_absolute() or ".." in config.parts or config.suffix!=".conf":
        raise Stop("CPU config path")
    return config


def origin():
    """Auch anders benannte, geladene BC250-Dienste prüfen. Fehlender Nachweis ist kein Stock-Beleg."""
    from linux import run
    units=run("systemctl","list-units","--type=service","--no-legend","--plain","--all","--no-pager")
    names={SERVICE}
    for line in units.splitlines():
        if line.strip():
            name=line.split()[0]
            if (re.search(r"bc[-_]?250|cpu[-_]?(oc|uv|undervolt|overclock)|smu[-_]oc",name,re.I)
                    and not re.search("fan|cool|cu-autotest|live-manager",name,re.I)):
                names.add(name)
    found=[]
    for unit in sorted(names):
        def prop(key):
            return run("systemctl","show",unit,"-p",key,"--value")
        if prop("LoadState")=="not-found":
            continue
        command=prop("ExecStart")
        if unit!=SERVICE and not re.search(r"bc250[-_]apply|bc250[-_]detect|smu[-_]oc",command):
            if re.search(r"cpu|overclock|undervolt|smu|[-_](oc|uv)\.",unit,re.I):
                raise Stop("CPU controller / "+unit)
            continue
        config=applied_path(command)
        found.append(service_profile(unit,config,prop))
    if len(found)>1:
        raise Stop("CPU / multiple profiles")
    if found:
        return found[0]
    if CONF.exists() or CONF.is_symlink():
        raise Stop("CPU config without verified service")
    # Erst nach der separaten STOCK-Erklärung wird diese Annahme für einen Test verwendet.
    return dict(mhz=STOCK,scale=0,profile="stock")


class Processor:
    """SMU-Zugriffe und verifizierende CPU-Last bleiben vom Suchplan getrennt."""
    def __init__(self,board,base,smu):
        self.board,self.base,self.smu=board,base,smu
        self.dirty=False
        self.cores=None
        self.cap=Cap()

    def change(self, point):
        """Boost erst nach der Absenkung anheben. Beim Rückweg zuerst den Boost begrenzen."""
        f,s=point["mhz"],point["scale"]
        bounds=getattr(self.board,"plan",{}).get("bounds",{})
        if (not FLOOR<=f<=min(MAX_CLOCK,bounds.get("cpu_mhz",MAX_CLOCK)) or (f-STOCK)%STEP
                or not max(MIN_SCALE,bounds.get("cpu_scale",MIN_SCALE))<=s<=0
                or (f>STOCK and s>-12)):
            raise Stop("CPU range")
        self.board.guard()
        if f<STOCK:
            self.cap.set(f,curve_active=self.dirty)
        elif self.cap.last:
            raise Stop("CPUFreq cap still active")
        self.dirty=True
        self.stock_boost()
        self.board.watch.check()
        self.smu.disable_extra_cpu_gpu_voltage(True)
        self.smu.q3_0x50_scale_f_vid_curve(s)
        self.board.watch.check()
        if f>STOCK:
            self.smu.q3_0x8f_set_max_cpu_boost_clk(f)

    def stock_boost(self):
        """Vor Rücknahme einer Spannungsabsenkung überhöhten Boost ausschließen."""
        self.smu.q3_0x8f_set_max_cpu_boost_clk(STOCK)
        if any(self.smu.q3_0x43_get_core_freq(i)>STOCK+CLOCK_TOL for i in range(8)):
            raise Stop("CPU rollback MHz")

    def restore(self):
        """Nur selbst geänderte Felder zurücksetzen. Bei unklarem Boost keine VID erhöhen."""
        with uninterrupted():
            if not self.dirty:
                self.cap.restore()
                return
            # Eine für den niedrigen Takt gewählte Kurve darf bei Schreibfehler
            # niemals durch Aufheben der CPUFreq-Grenze höher takten.
            self.stock_boost()
            self.smu.q3_0x50_scale_f_vid_curve(self.base["scale"])
            self.smu.disable_extra_cpu_gpu_voltage(self.base["profile"]!="stock")
            try:
                self.sample()
                self.dirty=False
            finally:
                # Ein reiner Lesefehler nach den bestätigten Schreibaufrufen
                # darf die Wiederherstellung der Linux-Policies nicht verhindern.
                self.cap.restore()

    def sample(self):
        vid=self.smu.q3_0x36_get_current_cpu_voltage()
        if not 500<=vid<VID_STOP:
            raise Stop(f"CPU VID {vid} mV")
        return vid

    def check_live_clock(self,target):
        """Im Leerlauf darf der Takt sinken. Auch ein einzelner zu hoher Kern beendet das Profil."""
        ceiling=self.board.plan.get("bounds",{}).get("cpu_mhz",MAX_CLOCK)
        upper=min(ceiling,target+CLOCK_TOL)
        for i in self.cores if self.cores is not None else range(8):
            freq=self.smu.q3_0x43_get_core_freq(i)
            if freq>upper:
                raise Stop(f"CPU {i} / {freq} MHz > {upper} MHz")

    def load(self,point,seconds):
        """stress-ng als Desktop-Benutzer. Auch Mischlast überwacht beide Temperaturkanäle."""
        b=self.board
        watch=b.watch
        if not watch:
            raise Stop("CPU watch")
        watch.check()
        cursor=b.cursor()
        u=b.user
        cmd=["/usr/bin/stress-ng","--cpu","0","--cpu-method","all","--verify","--timeout",str(seconds)+"s"]
        with watch.workload("cpu_process",cmd,user=u.pw_uid,group=u.pw_gid,extra_groups=[],
                            cwd=u.pw_dir,env={"PATH":"/usr/bin:/bin","LANG":"C"}) as proc:
            started=last=time.monotonic()
            values=[]
            while proc.poll() is None:
                b.watch.check()
                now=time.monotonic()
                if now-started>seconds+15:
                    raise Stop("TIMEOUT stress-ng")
                vid=self.sample()
                if now-last>=2:
                    self.cap.check()
                    b.guard()
                    b.journal(cursor,point)
                    last=now
                    clocks=[self.smu.q3_0x43_get_core_freq(i) for i in range(8)]
                    if self.cores is None:
                        self.cores=[i for i,f in enumerate(clocks) if f>3000]
                        if len(self.cores) not in (6,8) or len(self.cores)!=os.cpu_count()//2:
                            raise Stop("CPU topology / SMT")
                    # Die Messtoleranz darf eine engere Nutzervorgabe nicht erweitern.
                    ceiling=b.plan.get("bounds",{}).get("cpu_mhz",MAX_CLOCK)
                    upper=min(ceiling,point["mhz"]+CLOCK_TOL)
                    if any(not max(FLOOR,point["mhz"]-CLOCK_TOL)<=clocks[i]<=upper for i in self.cores):
                        raise Stop("CPU MHz / throttling")
                    print("CPU MHz",clocks,"VID mV",vid,"°C",b.temperatures(),flush=True)
                if now-started>=2:
                    values.append(vid)
                time.sleep(INTERVAL)
            b.watch.check()
            b.journal(cursor,point)
            if b.watch.cpu_warm.is_set() and proc.returncode==-9:
                raise Warm("CPU thermal reserve")
            if proc.returncode==2:
                raise Unstable("stress-ng verification")
            if not values or time.monotonic()-started<seconds-1 or proc.returncode:
                raise Stop(f"stress-ng {proc.returncode}")
            return max(values)


def search(base, oc, test, lower=None, bounds=None):
    """Nur bei knapper Temperaturreserve niedriger ansetzen. Harte Fehler bleiben verriegelt."""
    bounds=bounds or {}
    ceiling=bounds.get("cpu_mhz",MAX_CLOCK)
    target=min(STOCK,ceiling)
    while True:
        try:
            return search_at(target,base,oc and target==STOCK,test,ceiling,bounds.get("cpu_scale",MIN_SCALE))
        except Warm:
            if not lower or target<=FLOOR:
                raise
            previous=target
            target=lower(target)
            if not FLOOR<=target<previous or target%DOWN:
                raise Stop("CPU floor")


def search_at(target,base,oc,test,ceiling=MAX_CLOCK,minimum=MIN_SCALE):
    """Nach jedem Punkt neu messen. OC nur nach belegter Absenkung, mit separater Reserve."""
    scale=base["scale"]
    initial=test(target,scale,"reference",SHORT)
    if initial["vid"]<=UV_TARGET:
        # Keine weitere Absenkung und keine Freigabe ohne nachgewiesenen UV-Schritt.
        raise Stop("CPU reference already at UV target")
    last=initial
    best_vid=initial["vid"]
    stagnant=0
    fine=best_vid<=FINE_FROM
    failed=False
    while last["scale"]>minimum:
        s=max(minimum,last["scale"]-(1 if fine else SCALE_STEP))
        current=test(target,s,"uv",SHORT)
        if current is None:
            failed=True
            break
        last=current
        # Auch bei schwankender VID nicht wieder zu größeren Schritten wechseln.
        fine=fine or current["vid"]<=FINE_FROM
        if current["vid"]<=UV_TARGET:
            break
        # Eine einzelne identische VID kann durch die Messauflösung entstehen.
        if current["vid"]<best_vid:
            best_vid=current["vid"]
            stagnant=0
        else:
            stagnant+=1
            if stagnant>=STALL_STEPS:
                raise Stop("CPU UV / VID stalled")
    def check_margin(candidate):
        """Am gleichen Takt mit weniger UV nachmessen, nie über Scale 0 hinaus."""
        if candidate>=scale:
            raise Stop("CPU UV / reserve")
        point=test(target,candidate,"reserve",SHORT)
        if point is not None and point["vid"]>=initial["vid"]:
            raise Stop("CPU UV readback")
        return point

    reserve=last["scale"]+MARGIN
    uv=check_margin(reserve)
    if uv is None and not failed:
        # Auch ein erst bei der Wiederholung auffälliger Wert braucht mehr Reserve.
        failed=True
        reserve+=MARGIN
        uv=check_margin(reserve)
    if uv is None or (failed and uv["vid"]<=last["vid"]):
        raise Stop("CPU UV / backoff VID")
    peak=uv
    if oc and not failed and last["vid"]<=UV_TARGET and reserve<=-12 and uv["vid"]<=OC_START:
        for clock in range(STOCK+STEP,ceiling+1,STEP):
            if peak["vid"]+50>=VID_STOP:
                break
            result=test(clock,reserve,"oc",SHORT)
            if result is None:
                break
            peak=result
    daily=test(max(target,peak["mhz"]-STEP),reserve,"daily",LONG)
    if daily is None and not failed and peak["mhz"]==target:
        # Der Langtest kann Fehler aufdecken, die beim kurzen Durchlauf ausblieben.
        reserve+=MARGIN
        peak=check_margin(reserve)
        if peak is None or peak["vid"]<=uv["vid"]:
            raise Stop("CPU daily / backoff VID")
        daily=test(target,reserve,"daily",LONG)
    if daily is None or (daily["mhz"]<=STOCK and daily["vid"]>=initial["vid"]):
        raise Stop("CPU daily UV readback")
    return dict(reference=initial,minimum=last,peak=peak,daily=daily)
