"""Lokale, geprüfte Wiederherstellungsdaten vor einem BC-250-Test."""
from contextlib import contextmanager
from datetime import datetime
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import cpucap
import linux
from core import Stop, atomic
from runs import save_json


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def policies():
    """Die Grenzen in kHz und die Governor-Namen sichern, ohne die Governor zu ändern."""
    return {folder.name:{name:(folder/name).read_text().strip()
                         for name in ("scaling_min_freq","scaling_max_freq","scaling_governor")}
            for folder in sorted(cpucap.ROOT.glob("policy[0-9]*"))}


def active_tt():
    """Auch eine abweichend eingebundene TOML im Namensraum des Dienstes erkennen."""
    pid=int(linux.run("systemctl","show",linux.TT,"-p","MainPID","--value"))
    if pid<=1:
        raise Stop("TT inactive")
    return (Path("/proc")/str(pid)/"root"/linux.CONFIG.relative_to("/")).read_bytes()


def capture(board, base):
    """Erneut auslesen und gegen den ersten Lesestand prüfen. Keine dynamischen Messwerte raten."""
    factory, registers=board.snapshot()
    if factory!=board.base or registers!=board.original:
        raise Stop("GPU state changed")
    if any((active & stock)!=stock for active,stock in zip(registers[:4],factory)):
        raise Stop("GPU mask / incompatible")
    tt=linux.CONFIG.read_bytes()
    # Nur die noch bis zum TT-Stopp gebundene Laufzeitdatei darf beim
    # geordneten Herunterfahren abweichen. Die Hostdatei immer prüfen.
    closing=(getattr(board,"tt_shutdown",False) is True and linux.tt_stopping()
             and not linux.OVERRIDE.exists() and linux.TEMP.is_file()
             and active_tt()==linux.TEMP.read_bytes())
    if tt!=board.raw or digest(tt)!=board.info["toml"] or (not closing and active_tt()!=tt):
        raise Stop("TT config changed")
    state=dict(cpu=base,cpufreq=policies(),factory=factory,registers=registers,
               kernel=board.info["kernel"],bios=board.info["bios"])
    files={"config.toml":tt,"before.json":json.dumps(state,indent=2,sort_keys=True).encode()}
    if base["profile"]!="stock":
        raw=Path(base["config"]).read_bytes()
        if digest(raw)!=base["profile"]:
            raise Stop("CPU config changed")
        files["cpu.conf"]=raw
    return files


def backup(board,base,root):
    """Identische Stände wiederverwenden. Vor dem ersten Taktwechsel jedes Byte zurücklesen."""
    files=capture(board,base)
    manifest=json.dumps({n:digest(raw) for n,raw in files.items()},sort_keys=True).encode()
    key=digest(manifest)
    parent=root/"Sicherungen"
    parent.mkdir(mode=0o700,exist_ok=True)
    matches=sorted(parent.glob("*-"+key))
    if matches:
        folder=matches[0]
    else:
        now=datetime.now(ZoneInfo("Europe/Berlin")).strftime("%Y%m%d-%H%M%S")
        folder=parent/(now+"-"+key)
        folder.mkdir(mode=0o700)
        for name,raw in files.items():
            atomic(folder/name,raw)
        atomic(folder/"sha256.json",manifest)
    expected=dict(files,**{"sha256.json":manifest})
    if (folder.is_symlink() or set(p.name for p in folder.iterdir())!=set(expected)
            or any((folder/n).is_symlink() or (folder/n).read_bytes()!=raw for n,raw in expected.items())):
        raise Stop("Backup SHA256 / "+str(folder))
    save_json(root/"last-backup.json",dict(folder=folder.name,sha256=key))
    print("Backup SHA256 OK",folder,flush=True)
    return files


@contextmanager
def stock_mask(board):
    """Die innere GPU-Suche darf nur bis zur Werksmaske zurückstellen, erst außen zum Eingang."""
    initial=board.original.copy()
    if initial[:4]==board.base:
        board.check_stock()
        yield
        return
    try:
        board.set(board.base)
        factory,stock=board.snapshot()
        if factory!=board.base or stock[:4]!=factory:
            raise Stop("GPU baseline")
        board.original=stock
        board.check_stock()
        yield
    finally:
        board.original=initial
        board.dirty=True
        board.restore()
