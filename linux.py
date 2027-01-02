"""BC-250 unter Bazzite. Der Originalmanager bleibt die einzige Register-Schnittstelle."""
import hashlib
import json
import os
import platform
import sys
if sys.platform=="linux":
    import pwd
import re
import shutil
import statistics
import subprocess as sp
import tempfile
import time
import tomllib
import urllib.request
from functools import reduce
from operator import or_
from pathlib import Path
from core import atomic, Stop, VERSION, mask, MAX_GPU
from curve import standard_curve, reference_raw, DEPTH, READBACK, baseline, points, render
from safety import Watch, protected_change
from runs import stamp

ROOT = Path("/var/lib/bc250-cu-autotest")
GPU = Path("/sys/bus/pci/devices/0000:01:00.0")
TT = "cyan-skillfish-governor-tt"
CONFIG = Path("/etc") / TT / "config.toml"
OVERRIDE = Path("/run/systemd/system") / (TT+".service.d") / "91-cu-autotest.conf"
FIXED = Path("/run/bc250-cu-autotest.fixed")
TEMP = Path("/run/bc250-cu-autotest.toml")
SERVICE = "bc250-cu-live-manager"
BOOT = Path("/etc") / (SERVICE+".conf")
MANAGER = "bc250-cu-live-manager.sh"
UP = "WinnieLV/bc250-cu-live-manager/a929085d791f126ce76a60eb609610820fb08066/"
VERIFY = "mikael2df-ux/bc250-cu-bisect/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/scripts/"
SOURCES = {
    MANAGER: (UP, "304d0b51838ec4ffc80c56894c4867a04523bf1ba27e51f662cbfc79616e442d"),
    "bc250-compute-verify.sh": (VERIFY, "cd225fa63942dc01c416a31e1027506d442537c6fe251b8e68d38feaf126e0a2"),
    "bc250-graphics-verify.sh": (VERIFY, "f35db8a6bc32f83f9cf6df84a5fbc30380daa43bed9d70bd925f9eef2581e7d1")}
TIMEOUT = 180  # Obergrenze je Vulkan-Aufruf in Sekunden
TOLERANCE = 0.03  # maximal 3 % Taktabweichung während der ALU-Last
POLL = 0.25  # Sekunden zwischen Lastmessungen
DISPLAY = 5  # Sekunden zwischen den Temperaturanzeigen im Terminal
CONFLICTS = ["cyan-skillfish-governor-smu", "cyan-skillfish-governor", "oberon-governor"]


def source(name):
    """Nur festgelegte Revisionen mit geprüftem SHA-256 verwenden."""
    repo, expected = SOURCES[name]
    path = ROOT/name
    if not path.exists():
        with urllib.request.urlopen("https://raw.githubusercontent.com/"+repo+name, timeout=30) as f:
            data = f.read(500000)
        if hashlib.sha256(data).hexdigest() != expected:
            raise Stop("SHA256 "+name)
        atomic(path, data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise Stop("SHA256 "+name)
    return path


def run(*args, timeout=30):
    proc = sp.run(args, text=True, capture_output=True, timeout=timeout)
    if proc.returncode:
        raise Stop(" ".join(map(str,args))+" "+(proc.stderr or proc.stdout)[-500:])
    return proc.stdout.strip()


def active(name):
    return run("systemctl", "show", "-p", "ActiveState", "--value", name+".service") == "active"


def tune_status(board):
    """Lesbare Voraussetzungen getrennt vom tatsächlichen Schreib- und Lasttest melden."""
    label=board.gpu/"in0_label"
    sensor=board.gpu/"in0_input"
    return dict(TT_enabled=sp.run(["systemctl","is-enabled","--quiet",TT+".service"]).returncode==0,
                VDDGFX=label.exists() and read(label).lower()=="vddgfx" and sensor.exists()
                and int(read(sensor))>0, TT_max_MHz=maximum(board.raw))


def checked_voltage(mhz,mv,table,transient=False):
    """Jeden Messpunkt prüfen. TT verwendet den nächsthöheren Spannungsstützpunkt."""
    if not table or not mhz or mhz<0 or mhz>MAX_GPU:
        raise Stop(f"GPU MHz {mhz}")
    if not mv or mv<0:
        raise Stop("VDDGFX missing")
    nominal=next((v for f,v in table if mhz<=f),table[-1][1])
    # Beim Abtakten unter TT darf die Spannung niedriger sein. Für den
    # festen Modus und den Lastpunkt gilt zusätzlich die untere Grenze.
    if mv>nominal+READBACK or (not transient and mhz>=table[-1][0]*(1-TOLERANCE) and mv<nominal-READBACK):
        raise Stop(f"VDDGFX {mv} mV / {nominal} mV @ {mhz} MHz")
    return mv


def profile(raw, mhz):
    """TT nutzt die Spannung des nächsthöheren Stützpunkts. Alle kleineren Punkte erhalten."""
    data = tomllib.loads(raw)
    points = sorted(data["safe-points"], key=lambda p:p["frequency"])
    if not points[0]["frequency"] < mhz <= min(MAX_GPU,points[-1]["frequency"]):
        raise Stop("TT MHz")
    parts = re.split(r"(?m)^\s*\[\[safe-points\]\]\s*$", raw)
    if len(parts) != len(points)+1:
        raise Stop("TT TOML")
    output = parts[0]
    for point in points:
        f, v = point["frequency"], point["voltage"]
        if type(f) != int or type(v) != int or set(point) != {"frequency","voltage"}:
            raise Stop("TT safe-points")
        output += f"\n[[safe-points]]\nfrequency = {min(f,mhz)}\nvoltage = {v}\n"
        if f >= mhz:
            break
    parsed = tomllib.loads(output)
    for item in (data, parsed):
        item.pop("safe-points")
    if data != parsed or "frequency-range" in data:
        raise Stop("TT schema")
    return output.encode()


def tt_stopping():
    """Nur beim Herunterfahren mit bereits eingeplantem TT-Stopp keinen Neustart anfordern."""
    if run("systemctl","show","-p","SystemState","--value")!="stopping":
        return False
    jobs=run("systemctl","list-jobs","--no-legend","--no-pager")
    return any(line.split()[1:3]==[TT+".service","stop"] for line in jobs.splitlines())


def reset_clock():
    """Nur das eigene flüchtige Drop-in entfernen. Originaldatei bleibt unverändert."""
    OVERRIDE.unlink(missing_ok=True)
    run("systemctl", "daemon-reload")
    run("systemctl", "restart", TT)
    TEMP.unlink(missing_ok=True)
    if not active(TT):
        raise Stop(TT)
    FIXED.unlink(missing_ok=True)


def read(path):
    return path.read_text().strip()


def sensor_channel(device,kind,label):
    """Einen eindeutig beschrifteten Kanal auf genau diesem hwmon-Gerät auswählen."""
    if read(device/"name")!=kind:
        raise Stop("hwmon "+kind)
    matches=[p for p in device.glob("temp*_label")
             if re.fullmatch(r"temp[0-9]+_label",p.name) and read(p).casefold()==label.casefold()]
    if len(matches)!=1:
        raise Stop(f"hwmon {kind}/{label} ({len(matches)})")
    path=matches[0].with_name(matches[0].name.replace("_label","_input"))
    if not path.is_file():
        raise Stop(f"hwmon {kind}/{label} input")
    return path


def temperature(path,kind,label):
    """Bei Neuzuordnung, Fehlerflag oder ungültigem Messwert sicher abbrechen."""
    prefix=path.name.removesuffix("_input")
    if (read(path.parent/"name")!=kind or
            read(path.with_name(prefix+"_label")).casefold()!=label.casefold()):
        raise Stop(f"sensor {kind}/{label}")
    for suffix in ("_fault","_crit_alarm"):
        flag=path.with_name(prefix+suffix)
        if flag.exists() and read(flag)!="0":
            raise Stop(f"sensor {kind}/{label} {flag.name}")
    result=int(read(path))/1000
    if result<=0:
        raise Stop(f"sensor {kind}/{label} {result}")
    return result


def channels():
    """GPU über die BC-250-PCI-Funktion und CPU über den eindeutigen k10temp-Treiber binden."""
    if (read(GPU/"vendor"),read(GPU/"device"))!=("0x1002","0x13fe"):
        raise Stop("BC-250 1002:13fe")
    cpus=[p.parent for p in Path("/sys/class/hwmon").glob("*/name") if read(p)=="k10temp"]
    gpus=list((GPU/"hwmon").glob("hwmon*"))
    if len(cpus)!=1 or len(gpus)!=1:
        raise Stop(f"hwmon k10temp={len(cpus)} amdgpu={len(gpus)}")
    return sensor_channel(cpus[0],"k10temp","Tctl"),sensor_channel(gpus[0],"amdgpu","edge")


def show_channels(cpu,gpu,limits):
    """Die tatsächlich gelesenen Pfade und getrennten Grenzen im Terminal zeigen."""
    for path,driver,label,limit in [(cpu,"k10temp","Tctl",limits[0]),(gpu,"amdgpu","edge",limits[1])]:
        from safety import MARGINS
        print(f"{driver}/{label}  {temperature(path,driver,label):.1f} °C  "
              f"single {limit-MARGINS['single']} | mixed {limit-MARGINS['mixed']} | STOP {limit} °C  {path.resolve()}")


def parse_registers(text):
    lines = [line for line in text.splitlines() if line.strip()]
    base = [int(x,16) for x in lines[0].split(",")]
    raw = [int(x,16) for x in lines[1:]]
    if (len(base)!=4 or any(not 0<x<=31 for x in base) or sum(x.bit_count() for x in base)!=12
            or len(raw)!=9 or any(not 0<=x<=0xffffffff for x in raw)
            or any(x>31 for x in raw[:4])):
        raise Stop("24 CU / SPI / CC / RLC")
    return base, raw


def verify(text):
    """Nur vollständige Zusammenfassungen beider Vulkan-Prüfer akzeptieren."""
    if "TIMEOUT" in text:
        raise Stop("TIMEOUT Vulkan")
    summary = re.findall(r"^summary (?:elements|pixels)=\d+ .*? errors=(\d+) int_errors=\d+ fp_errors=\d+$", text, re.M)
    if len(summary)!=1 or "device=" not in text:
        raise Stop("Vulkan "+text[-400:])
    return int(summary[0])


class Board:
    voltage_table=None  # Nur während kontrollierter GPU-Profile gesetzt.

    def __init__(self, plan, testing=True):
        self.plan = plan
        self.changed = False
        self.fixed = None
        self.watch = None
        self.dirty = False
        missing = [x for x in ["umr","lspci","journalctl","systemctl","bash","rpm"] +
                   (["gcc","glslangValidator"] if testing else []) if not shutil.which(x)]
        if testing and not Path("/usr/include/vulkan/vulkan.h").exists():
            missing.append("vulkan-headers")
        if missing:
            raise Stop("rpm-ostree / README: "+", ".join(missing))
        if (read(GPU/"vendor"), read(GPU/"device"), (GPU/"driver").resolve().name) != ("0x1002","0x13fe","amdgpu"):
            raise Stop("BC-250 1002:13fe")
        if len(list(Path("/dev/dri").glob("renderD*")))!=1 or not list((GPU/"drm").glob("renderD*")):
            raise Stop("DRM render node")
        card, = [p for p in (GPU/"drm").glob("card*") if re.fullmatch("card[0-9]+",p.name)]
        self.instance = card.name[4:]
        os.environ["UMR_INSTANCE"] = self.instance
        self.manager = source(MANAGER)
        self.base, self.original = self.snapshot()
        self.boot = [str(p) for p in (BOOT,Path("/etc/systemd/system/"+SERVICE+".service"),
                     Path("/etc/udev/rules.d/99-bc250-cu-live-manager.rules")) if p.exists() or p.is_symlink()]
        self.info = dict(base=self.base, pci="1002:13fe", kernel=platform.release(),
                         bios=read(Path("/sys/class/dmi/id/bios_version")),
                         system=platform.freedesktop_os_release()["PRETTY_NAME"], python=platform.python_version(),
                         manager=UP, probes=VERIFY)
        if not testing:
            return
        if plan.get("mode"):
            import bounds
            values=bounds.read()
            if ("bounds" in plan and plan["bounds"]!=values
                    or max(plan["clocks"])>values["gpu_mhz"]
                    or plan["limits"][0]>values["cpu_temp"] or plan["limits"][1]>values["gpu_temp"]):
                raise Stop("29 / profile mismatch")
            self.info["bounds"]=values
            plan["bounds"]=values
        if self.boot or active(SERVICE) or UNIT.exists() or UNIT.is_symlink():
            raise Stop("Boot persistence / systemctl status "+SERVICE+" bc250-cu-autotest "+str(self.boot))
        if OVERRIDE.exists() or TEMP.exists() or FIXED.exists():
            raise Stop("TT / ./start.sh recover")
        secure, = Path("/sys/firmware/efi/efivars").glob("SecureBoot-*")
        if secure.read_bytes()[4:] != b"\x01" or read(GPU/"iommu_group/type") != "identity":
            raise Stop("Secure Boot / IOMMU identity")
        self.raw = CONFIG.read_bytes()
        self.standard = standard_curve(self.raw)
        if not (GPU/"pp_od_clk_voltage").exists():
            raise Stop("TT pp_od_clk_voltage")
        for mhz in plan["clocks"]:
            if plan.get("mode") in ("reference","long"):
                continue
            profile(self.standard.decode(), mhz)
        if str(CONFIG) not in run("systemctl","show",TT,"-p","ExecStart","--value"):
            raise Stop("TT ExecStart")
        self.cpu_path,self.gpu_path=channels()
        self.gpu=self.gpu_path.parent
        self.info["sensors"]={"k10temp/Tctl":self.cpu_path.name,"amdgpu/edge":self.gpu_path.name}
        show_channels(self.cpu_path,self.gpu_path,plan["limits"])
        if plan.get("tune"):
            status=tune_status(self)
            if not all(status.values()):
                raise Stop(str(status))
            points(self.raw)
        if "SUDO_USER" not in os.environ:
            raise Stop("./start.sh (non-root)")
        self.user = pwd.getpwnam(os.environ["SUDO_USER"])
        if not self.user.pw_uid:
            raise Stop("sudo")
        self.info.update(secure_boot=True, iommu="identity", toml=hashlib.sha256(self.raw).hexdigest(),
                         packages=run("rpm","-q","mesa-vulkan-drivers","libdrm","vulkan-loader"),
                         umr=hashlib.sha256(Path(shutil.which("umr")).read_bytes()).hexdigest(),
                         governor=run("systemctl","show",TT,"-p","FragmentPath","--value"))
        from history import History
        self.history=History(ROOT,self.info)
        self.guard()
        run("gcc","-x","c","/dev/null","-shared","-lvulkan","-o","/dev/null")
        for name in SOURCES:
            source(name)
        self.cursor()
        backup = ROOT/("config-"+self.info["toml"]+".toml")
        if not backup.exists():
            atomic(backup,self.raw)
        if backup.read_bytes()!=self.raw:
            raise Stop("TOML backup")

    def bridge(self, action, values=()):
        return run("bash","bridge.sh",self.manager,action,*map(hex,values))

    def snapshot(self):
        return parse_registers(self.bridge("read"))

    def check_stock(self):
        """Nur auslesen. Auch vor der Last darf keine zusätzliche Einheit geroutet sein."""
        self.before=self.cursor()
        base,raw=self.snapshot()
        if base!=self.base or raw[:4]!=self.base:
            raise Stop("24 CU / SPI")

    def set(self, target):
        if 2*sum(v.bit_count() for v in target[:4])>self.plan.get("bounds",{}).get("cu",40):
            raise Stop("CU / 29")
        if self.watch:
            self.watch.check()
        self.before = self.cursor()
        if self.watch:
            self.watch.check()
        self.dirty = True
        self.bridge("set",target)

    def check(self, target):
        base, raw = self.snapshot()
        if base!=self.base or raw[:4]!=target or raw[-1]&31 != reduce(or_,target):
            raise Stop("SPI / RLC readback")

    def clock(self, mhz):
        """systemd bindet die Testdatei ausschließlich im Mount-Namespace von TT ein."""
        self.dynamic(profile(reference_raw(self).decode(),mhz))

    def rail(self):
        """Die GPU-Schiene nur am verifizierten VDDGFX-Kanal dieses Boards lesen."""
        table=self.voltage_table
        freq=int(read(self.gpu/"freq1_input"))/1e6
        sensor=self.gpu/"in0_input"
        mv=int(read(sensor)) if sensor.is_file() else None
        if table and table is self.voltage_table:
            label=self.gpu/"in0_label"
            if not label.is_file() or read(label).casefold()!="vddgfx":
                raise Stop("VDDGFX label")
            fault=self.gpu/"in0_fault"
            if fault.exists() and read(fault)!="0":
                raise Stop("VDDGFX fault")
            # Während des Profilwechsels kann noch der Eingangstakt anliegen.
            # Danach gilt auch für Messwerte die gespeicherte Taktgrenze.
            if not table[1] and freq>self.plan.get("bounds",{}).get("gpu_mhz",MAX_GPU):
                raise Stop(f"GPU MHz {freq} / 29")
            checked_voltage(freq,mv,*table)
        return freq,mv

    def monitor_tt(self,raw):
        """Den Wächter auch an die bestätigte Kurve im Sitzungs- und Startdienst binden."""
        self.arm_voltage(points(raw))

    def arm_voltage(self,table,transient=False):
        """Unveränderliche Tabelle an Lastpfad und unabhängigen Wächter übergeben."""
        if not table or table[-1][0]>MAX_GPU:
            raise Stop("GPU MHz")
        self.voltage_table=(tuple(table),transient)
        if self.watch:
            self.watch.gpu_reader=self.rail

    def transition(self,table):
        """Beim Umschalten höchstens den höheren der beiden Sollwerte zulassen."""
        if table[-1][0]>MAX_GPU:
            raise Stop("GPU MHz")
        # Beim ersten Wechsel und nach Rückstellung gilt noch das gesicherte Profil.
        old=self.voltage_table[0] if self.voltage_table else points(self.raw)
        self.arm_voltage([(MAX_GPU,max(old[-1][1],table[-1][1]))],transient=True)
        self.rail()

    def fixed_clock(self,mhz,mv):
        """TT gezielt anhalten. Nur die vom TT-Treiber verwendete GPU-Schnittstelle schreiben."""
        self.guard()
        reference=baseline(reference_raw(self),mhz)
        limits=self.plan.get("bounds",{})
        if (not self.watch or not self.plan.get("tune") or mhz>limits.get("gpu_mhz",MAX_GPU)
                or not max(700,reference-limits.get("gpu_uv",DEPTH))<=mv<=reference<=1129):
            raise Stop("fixed clock")
        self.transition([(mhz,mv)])
        self.changed=True
        atomic(FIXED,f"{mhz} {mv}\n".encode())
        if self.fixed is None:
            if CONFIG.read_bytes()!=self.raw:
                raise Stop("TT configuration changed")
            run("systemctl","stop",TT)
        self.fixed=(mhz,mv)
        self.guard()
        # Das TT-Protokoll setzt erst den Wert und bestätigt dann mit c.
        with (GPU/"pp_od_clk_voltage").open("wb",buffering=0) as control:
            for cmd in (f"vc 0 {mhz} {mv}".encode(),b"c"):
                self.guard()
                if control.write(cmd)!=len(cmd):
                    raise Stop("pp_od_clk_voltage")
        self.arm_voltage([(mhz,mv)])
        time.sleep(0.5)
        self.guard()

    def dynamic(self,raw):
        """TT mit temporärem Profil starten, Originaldatei auf dem Host erhalten."""
        if self.watch:
            self.watch.check()
        if CONFIG.read_bytes()!=self.raw:
            raise Stop("TT configuration changed")
        table=points(raw)
        if max(f for f,v in table)>self.plan.get("bounds",{}).get("gpu_mhz",MAX_GPU):
            raise Stop("GPU MHz / 29")
        self.transition(table)
        self.changed=True
        atomic(TEMP,raw)
        OVERRIDE.parent.mkdir(exist_ok=True,parents=True)
        atomic(OVERRIDE,f"[Service]\nBindReadOnlyPaths={TEMP}:{CONFIG}\n".encode())
        run("systemctl","daemon-reload")
        run("systemctl","restart",TT)
        self.arm_voltage(table)
        self.fixed=None
        time.sleep(1)
        pid = run("systemctl","show",TT,"-p","MainPID","--value")
        if Path("/proc/"+pid+"/root"+str(CONFIG)).read_bytes()!=TEMP.read_bytes():
            raise Stop("TT bind")
        self.guard()

    def restore(self):
        try:
            if not self.dirty:
                return
            self.bridge("restore", self.original)
            if self.snapshot()[1]!=self.original:
                raise Stop("rollback readback")
            self.dirty=False
        finally:
            if self.changed:
                # Die eigene Referenz gilt nicht für die gesicherte Nutzerkurve.
                self.voltage_table=None
                if self.watch:
                    self.watch.gpu_reader=None
                if getattr(self,"boot_service",False) is True and tt_stopping():
                    # TT ist nach uns zum Stoppen eingeplant. Ein restart würde
                    # mit shutdown.target kollidieren. Sein Bind-Mount endet mit TT.
                    OVERRIDE.unlink(missing_ok=True)
                    # /run wird beim Neustart geleert. Bei einem abgebrochenen
                    # Shutdown bleibt TEMP für Menü 19 und als Testsperre bestehen.
                    self.tt_shutdown=True
                else:
                    reset_clock()
                if CONFIG.read_bytes()!=self.raw:
                    raise Stop("TOML")
                self.fixed=None
                self.changed=False

    def temperatures(self):
        """Separater Lesepfad, damit ein Governorwechsel die Temperaturprüfung nicht unterbricht."""
        return dict(cpu=temperature(self.cpu_path,"k10temp","Tctl"),
                    gpu=temperature(self.gpu_path,"amdgpu","edge"))

    def check_limits(self,sample):
        cpu,gpu=sample["cpu"],sample["gpu"]
        if min(cpu,gpu)<=0:
            raise Stop("sensor")
        if cpu>=self.plan["limits"][0] or gpu>=self.plan["limits"][1]:
            raise Stop(f"THERMAL CPU={cpu} GPU={gpu}")

    def sample(self):
        """Fehlende optionale Sensoren bleiben null. Temperatur und Takt sind Pflicht."""
        def value(name, scale):
            p = self.gpu/name
            return int(read(p))/scale if p.exists() else None
        temps=self.temperatures()
        self.check_limits(temps)
        freq,mv=self.rail()
        if not freq:
            raise Stop("sensor MHz")
        return dict(**temps,mhz=freq,mv=mv,watts=value("power1_average",1e6))

    def guard(self):
        if getattr(self,"cpu_cap",None):
            self.cpu_cap.check()
        if self.watch:
            self.watch.check()
        expected="inactive" if self.fixed else "active"
        state=run("systemctl","show","-p","ActiveState","--value",TT+".service")
        if state!=expected or any(active(x) for x in CONFLICTS):
            raise Stop("governor")
        self.sample()
        if getattr(self,"cancel_live",None):
            self.cancel_live()

    def cursor(self):
        text = run("journalctl","-k","-b","-n","1","--show-cursor","--no-pager")
        if "-- cursor: " not in text:
            raise Stop("journalctl")
        return text.split("-- cursor: ")[-1]

    def journal(self, cursor, row):
        text = run("journalctl","-k","-b","--after-cursor="+cursor,"--no-pager","-o","cat")
        bad = [x for x in text.splitlines() if re.search(
            r"(amdgpu|drm|ring |GPU|AMD-Vi).*(reset|timed? ?out|fault|hang|error|failed|ras:|lockup)",x,re.I)]
        bad.extend(x for x in text.splitlines() if re.search(
            r"Hardware Error|Machine Check Exception|MCE:.*(error|bank)|EDAC.*(CE |UE )",x,re.I))
        if bad:
            row["kernel"] = bad
            raise Stop("CRASH" if any("reset" in x.lower() for x in bad) else "SUSPECT kernel")

    def child(self, args, seconds, row, cursor, samples):
        """Last als normaler Benutzer. Gesamte Prozessgruppe bei Grenzverletzung beenden."""
        self.guard()
        user = self.user
        env = dict(PATH="/usr/bin:/bin",HOME=user.pw_dir,EGL_PLATFORM="surfaceless",LANG="C")
        with tempfile.TemporaryFile() as output:
            with self.watch.workload("process",args,stdout=output,stderr=sp.STDOUT,
                                     user=user.pw_uid,group=user.pw_gid,
                                     extra_groups=os.getgrouplist(user.pw_name,user.pw_gid),
                                     env=env,cwd=user.pw_dir) as process:
                start = last = time.monotonic()
                displayed=start-DISPLAY
                while process.poll() is None:
                    self.watch.check()
                    now = time.monotonic()
                    if now-start>seconds:
                        raise Stop("TIMEOUT "+str(args[0]))
                    sample = self.sample()
                    samples.append(sample)
                    row.update(last_sample=sample,sample_time=stamp(),before_switch=False)
                    if now-displayed>=DISPLAY:
                        self.checkpoint()
                        print(f"CPU Tctl {sample['cpu']:.1f} °C | GPU Edge {sample['gpu']:.1f} °C | "
                              f"{sample['mhz']:.0f} MHz | {sample['mv']} mV",flush=True)
                        displayed=now
                    if sample["mhz"]>row["mhz"]*(1+TOLERANCE):
                        raise Stop("MHz > target")
                    if now-last>=2:
                        self.guard()
                        self.journal(cursor,row)
                        last=now
                    time.sleep(POLL)
            self.watch.check()
            self.journal(cursor,row)
            output.seek(0)
            text=output.read().decode(errors="replace").strip()
            if process.returncode not in (0,2) and "TIMEOUT" not in text:
                raise Stop("process "+str(process.returncode)+" "+text[-400:])
            return text

    def wave_check(self,row,cursor,samples):
        """Fehlende HIP-Bibliotheken offen kennzeichnen, nie eine Messung vortäuschen."""
        import wavecheck
        if getattr(self,"wave_available",None) is False:
            row["waves"]={"unavailable":"HIP/HIPRTC"}
            return 0
        source_text=Path(__file__).with_name("wavecheck.py").read_text("utf8")
        output=self.child(["python3","-I","-c",source_text],TIMEOUT,row,cursor,samples)
        data=json.loads(output.splitlines()[-1])
        row["waves"]=data
        if data.get("unavailable")=="HIP/HIPRTC" and getattr(self,"wave_available",None) is None:
            self.wave_available=False
            print("HIP/HIPRTC — SIMD N/A",flush=True)
            return 0
        if data.get("unavailable"):
            raise Stop("HIP coverage lost")
        self.wave_available=True
        if data["errors"]:
            return sum(data["errors"].values())
        if not wavecheck.coverage(data,row["mask"]):
            raise Stop("SIMD coverage / HW_ID1")
        print("HW_ID1 SIMD",len(data["hits"]),flush=True)
        return 0

    def test(self,row,duration):
        """ALU-Last, CPU-Golden-Vergleich und Grafikpipeline mit laufender Überwachung."""
        cursor = self.before
        self.journal(cursor,row)
        samples, rates, deviations = [], [], []
        errors = 0
        frames=[]
        if row["phase"] in ("reference","single","group","soak","control","dynamic"):
            errors=self.wave_check(row,cursor,samples)
            if errors:
                return dict(errors=errors,rate=0,mad=0)
        # Die HIP-Kompilierung und der CPU-Vergleich zählen nicht zur Lastdauer.
        start=time.monotonic()
        while True:
            if row["phase"]=="dynamic":
                # Echte Lastwechsel bei laufendem Governor erzwingen und nachweisen.
                for _ in range(12):
                    self.watch.check()
                    time.sleep(POLL)
                idle=self.sample()["mhz"]
                row.setdefault("idle_mhz",[]).append(idle)
            first = len(samples)
            block = min(duration,30)
            output = self.child(["python3","-I","-c",Path(__file__).with_name("load.py").read_text("utf8"),str(block)],
                                block+20,row,cursor,samples)
            result=json.loads(output.splitlines()[-1])
            clocks=[s["mhz"] for s in samples[first+4:]]
            if not clocks or (not row.get("unchanged") and statistics.median(clocks)<row["mhz"]*(1-TOLERANCE)):
                raise Stop("TT MHz / hwmon")
            if self.fixed or row["phase"]=="dynamic":
                observed=[s["mv"] for s in samples[first+4:] if abs(s["mhz"]-row["mhz"])<=row["mhz"]*TOLERANCE]
                expected=self.fixed[1] if self.fixed else row["mv"]
                # Der Median darf eine einzelne Spitze im Lastblock nicht verdecken.
                for sample in samples[first:]:
                    checked_voltage(sample["mhz"],sample["mv"],((row["mhz"],expected),))
                if (not observed or not all(observed)
                        or any(abs(v-expected)>READBACK for v in observed)):
                    raise Stop("VDDGFX readback")
                row["measured_mv"]=statistics.median(observed)
                row["measured_mhz"]=statistics.median(clocks)
                if not self.fixed and idle>=row["mhz"]*(1-TOLERANCE):
                    raise Stop("TT idle")
            rates.append(result["rate"])
            deviations.append(result["mad"])
            errors+=result["errors"]
            # Bei langer Mischlast früh, nach einem Drittel und nach zwei Dritteln
            # messen. Am Ende des letzten Vulkan-Blocks wäre die CPU schon im Leerlauf.
            if (not errors and self.plan.get("suite") and row["phase"] in
                    ("reference","single","group","control","soak","dynamic")
                    and len(frames)<(3 if duration>=900 else 1)
                    and time.monotonic()-start>=duration*len(frames)/3):
                from gaming import FRAME_SECONDS
                raster=self.child(["python3","-I","-c",Path(__file__).with_name("load.py").read_text("utf8"),str(FRAME_SECONDS),"raster"],
                                  FRAME_SECONDS+20,row,cursor,samples)
                frame=json.loads(raster.splitlines()[-1])
                errors+=frame["errors"]
                if not errors:
                    frames.append(frame)
            for name in list(SOURCES)[1:]:
                if errors:
                    break
                # Der Cache bleibt root-exklusiv. Nur geprüfte Skriptbytes an Bash übergeben.
                args=["bash","-c",source(name).read_text(),"verify"]
                if "compute" in name:
                    args+=["--elements","4194304","--passes","3"]
                text=self.child(args,TIMEOUT,row,cursor,samples)
                row.setdefault("vulkan",[]).append([x for x in text.splitlines() if x.startswith(("device=","summary "))])
                errors+=verify(text)
            if errors or time.monotonic()-start>=duration:
                break
        graphics={}
        if frames:
            fps=statistics.median(r["fps"] for r in frames)
            graphics=dict(fps=fps,noise=max(statistics.median(abs(r["fps"]-fps) for r in frames),
                          statistics.median(r["noise"] for r in frames)),frame_runs=len(frames))
        peaks={k:max((s[k] for s in samples if s[k] is not None),default=None) for k in samples[0]}
        return dict(rate=statistics.median(rates),mad=max(deviations),errors=errors,
                    peak=peaks,renderer=result["renderer"],blocks=len(rates),**graphics)


# Separater Boot-Dienst. Ein Startabbruch hinterlässt die dauerhafte Sperrdatei.
UNIT = Path("/etc/systemd/system/bc250-cu-autotest.service")
MARK = ROOT/"boot-pending"
COPY = ROOT/"bridge.sh"


def maximum(raw):
    return max(p["frequency"] for p in tomllib.loads(raw.decode())["safe-points"])


def apply(board,target):
    """Menü 16 darf nie eine frühere, erweiterte Maske reaktivieren."""
    if target!=board.base:
        raise Stop("24 CU only")
    if board.original[:4]==target:
        board.check(target)
        print("OK SPI",target)
        return
    board.cpu_path,board.gpu_path=channels()
    atomic(ROOT/"live.json",json.dumps(dict(before=board.original,target=target)).encode())
    from sentinel import block
    try:
        # Rücknahme auch bei Übertemperatur versuchen, jedoch keine Freigabe
        # nach ungültiger Messung oder nicht bestätigter Werksmaske.
        with Watch(board,recovery=True) as watch:
            board.set(target)
            board.check(target)
            watch.poll()
            watch.check()
    except BaseException as exc:
        block(exc)
        raise
    print("OK SPI",target)


def install(board,target):
    """Nur die bestätigte Maske speichern. Keine Testfortsetzung beim Systemstart."""
    if UNIT.exists() or UNIT.is_symlink() or MARK.exists():
        raise Stop(str(UNIT))
    board.guard()
    from sentinel import command
    cmd=command("boot",board.plan["limits"],target,board.info["toml"])
    # Die Sperre muss vor dem ersten Schreibzugriff den Datenträger erreicht haben.
    content=f"""# BC250-CU-AUTOTEST
[Unit]
Description=BC250 verified routing
After={TT}.service
Wants={TT}.service
ConditionPathExists=!{MARK}
ConditionKernelVersion={platform.release()}
[Service]
Type=exec
TimeoutStartSec=90
ExecStartPre=/usr/bin/grep -qx 0x13fe {GPU}/device
ExecStartPre=/usr/bin/bash -c 'echo "{board.info["toml"]}  {CONFIG}" | sha256sum -c -'
ExecStart={' '.join(cmd)}
[Install]
WantedBy=multi-user.target
"""
    atomic(UNIT,content.encode())
    try:
        run("systemctl","daemon-reload")
        run("systemctl","enable",UNIT.name)
        run("systemctl","is-enabled",UNIT.name)
    except BaseException:
        uninstall()
        raise
    print("OK",UNIT)


def uninstall():
    """Fremde Startdienste und den Originalmanager unangetastet lassen."""
    if UNIT.exists():
        if not read(UNIT).startswith("# BC250-CU-AUTOTEST"):
            raise Stop(str(UNIT))
        run("systemctl","disable","--now",UNIT.name)
        UNIT.unlink()
        run("systemctl","daemon-reload")
    # Ein verwaister Startmarker bleibt bis zur Quittierung unter 26 erhalten.
    COPY.unlink(missing_ok=True)
    print("OK",UNIT)


def validated_draft(board,data,path):
    """Nur den reproduzierbaren, vollständig geprüften Entwurf dieses Systems freigeben."""
    best=data.get("best")
    curve=data.get("curve")
    if (not data["finished"] or data["version"]!=VERSION or data["hardware"]!=board.info
            or data.get("rollback_pending") or not data["plan"].get("tune") or not curve
            or not best or best["phase"]!="soak" or best["status"]!="PASS"
            or best["mask"]!=mask(board.base,best["extra"]) or curve["baseline"]!=board.info["toml"]):
        raise Stop("TT draft / hardware")
    chosen={int(f):v for f,v in curve["points"].items()}
    top=max(chosen)
    limits=board.info.get("bounds",{})
    if (best.get("cu",24)>limits.get("cu",40) or top>limits.get("gpu_mhz",MAX_GPU)
            or any(baseline(reference_raw(board),f)-v>limits.get("gpu_uv",DEPTH) for f,v in chosen.items())):
        raise Stop("TT / 29")
    if top>MAX_GPU or top!=best["mhz"]:
        raise Stop("MHz")
    keys=[f"reserve/{f}/{v}" for f,v in chosen.items()]+[f"dynamic/{top}/{chosen[top]}"]
    for key in keys:
        row=data["probes"][key]
        phase,f,v=key.split("/")
        measured=row.get("measured_mv")
        # Vor der Übernahme auch den Messnachweis für genau diesen Sollwert prüfen.
        if (row["status"]!="PASS" or row["mask"]!=best["mask"] or row["measurements"][0]["errors"]
                or (row.get("phase"),row.get("mhz"),row.get("mv"))!=(phase,int(f),int(v))
                or type(measured) not in (int,float) or not abs(measured-int(v))<=READBACK):
            raise Stop(key)
    draft=render(reference_raw(board),chosen)
    if path.with_suffix(".draft.toml").read_bytes()!=draft or hashlib.sha256(draft).hexdigest()!=curve["sha256"]:
        raise Stop("TT draft SHA256")
    return draft


def previous_curve(board):
    """Keine nachträglich manuell geänderte Konfiguration überschreiben."""
    record=json.loads((ROOT/"previous.json").read_text())
    old=(ROOT/("config-"+record["before"]+".toml")).read_bytes()
    if record["after"]!=board.info["toml"] or hashlib.sha256(old).hexdigest()!=record["before"]:
        raise Stop("TT SHA256")
    return old


def write_config(raw):
    """Eigentümer, Rechte und erweiterte Attribute einschließlich SELinux-Kontext erhalten."""
    if CONFIG.is_symlink() or not CONFIG.is_file():
        raise Stop("TT config path")
    meta=CONFIG.stat()
    with tempfile.NamedTemporaryFile(dir=CONFIG.parent,delete=False) as file:
        tmp=Path(file.name)
        try:
            file.write(raw)
            file.flush()
            os.fchown(file.fileno(),meta.st_uid,meta.st_gid)
            shutil.copystat(CONFIG,tmp)
            os.fsync(file.fileno())
            file.close()
            os.replace(tmp,CONFIG)
            fd=os.open(CONFIG.parent,os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            tmp.unlink(missing_ok=True)


def replace_curve(board,draft,remember=False,handover=None,prepare=None,undo=False):
    """Nur nach Bestätigung aufrufen. Bei Fehler Original wiederherstellen und TT neu starten."""
    before=board.info["toml"]
    backup=ROOT/("config-"+before+".toml")
    if backup.read_bytes()!=board.raw or CONFIG.read_bytes()!=board.raw:
        raise Stop("TT backup")
    if draft==board.raw:
        raise Stop("TT unchanged")
    record=dict(before=before,after=hashlib.sha256(draft).hexdigest())
    changed=False
    def rollback():
        if not changed:
            return
        if CONFIG.read_bytes() not in (board.raw,draft):
            raise Stop("TT config changed")
        # Beim Rückweg niemals den gerade verworfenen UV-Entwurf neu aktivieren.
        target=draft if undo else board.raw
        board.voltage_table=None
        write_config(target)
        run("systemctl","restart",TT)
        if CONFIG.read_bytes()!=target or not active(TT):
            raise Stop("TT rollback")
    with protected_change(board,rollback) as watch:
        board.guard()
        if remember:
            atomic(ROOT/"previous.json",json.dumps(record).encode())
        if undo and prepare:
            # Ab dem Stopp des alten Wächters muss auch ein Abbruch vor dem
            # Schreiben die gesicherte Originalkurve wiederherstellen.
            board.transition(points(draft))
            changed=True
        if prepare:
            prepare()
        watch.check()
        if CONFIG.read_bytes()!=board.raw:
            raise Stop("TT config changed")
        if handover:
            board.transition(points(draft))
            watch.check()
        changed=True
        write_config(draft)
        run("systemctl","restart",TT)
        if handover or (undo and prepare):
            board.monitor_tt(draft)
        time.sleep(2)
        board.guard()
        pid=run("systemctl","show",TT,"-p","MainPID","--value")
        if CONFIG.read_bytes()!=draft or Path("/proc/"+pid+"/root"+str(CONFIG)).read_bytes()!=draft:
            raise Stop("TT config")
        if handover:
            board.guard()
            watch.check()
            handover()
    print("OK",CONFIG,record["after"])
