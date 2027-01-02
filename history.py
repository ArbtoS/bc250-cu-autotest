"""Lokale Fehlerversuche und vergleichbare Langzeitmessungen je Board aufbewahren."""
import hashlib
import json
from core import Stop, VERSION
from runs import save_json, stamp


def key(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


class History:
    """Gesperrte Grenzen über Programmupdates hinweg behalten. Simulation bleibt getrennt."""
    def __init__(self,root,info):
        self.board={k:info.get(k) for k in ("base","pci","bios")}
        self.path=root/("history-"+key(self.board)+".json")
        self.data=json.loads(self.path.read_text()) if self.path.exists() else dict(bad=[],runs={})
        self.software=key([VERSION,info])

    def record(self,row,reason):
        """Fehlerhafte Stufe speichern. Keine Sperre für bloße Pausen oder Benutzereingaben."""
        if not row or not row.get("mhz"):
            return
        if "scale" in row:
            if row["scale"]>=0:
                return
            item=dict(mhz=row["mhz"],scale=row["scale"])
        elif row.get("mask"):
            # Ein gescheiterter Werkstest bleibt Pflicht. Er darf nach der
            # Ursachenbehebung nicht sämtliche weiteren Versuche aussperren.
            if row["mhz"]==1500 and row["mask"]==self.board["base"] and row.get("phase") not in ("search","reserve","dynamic","mixed"):
                return
            item=dict(mhz=row["mhz"],mask=row["mask"])
            if row.get("phase") in ("search","reserve","dynamic","mixed") and row.get("mv"):
                item["mv"]=row["mv"]
        else:
            return
        if not any(r["point"]==item for r in self.data["bad"]):
            self.data["bad"].append(dict(point=item,time=stamp(),reason=reason))
            save_json(self.path,self.data)

    def blocked(self,row):
        """Auch stärkere Absenkungen und Obermengen derselben fehlerhaften CU-Maske auslassen."""
        for issue in self.data["bad"]:
            bad=issue["point"]
            if row.get("mhz",0)<bad["mhz"]:
                continue
            if "scale" in bad:
                if row.get("scale",1)<=bad["scale"]:
                    return True
            elif (row.get("mask") and all((a&b)==b for a,b in zip(row["mask"],bad["mask"]))
                  and ("mv" not in bad or row.get("mv",9999)<=bad["mv"])):
                return True
        return False

    def guard(self,row):
        if self.blocked(row):
            raise Stop("CPU / GPU history "+str(row.get("mhz")))

    def interrupted(self,root):
        """Beim Quittieren nur die im laufenden Versuch noch offene Stufe übernehmen."""
        pending=root/"test-pending.json"
        if not pending.exists():
            return
        marker=json.loads(pending.read_text())
        paths=["state.json"]
        if marker["action"] in ("suite","cpu-uv","cpu-oc","cpu-live"):
            paths.insert(0,"cpu-last.json")
        for name in paths:
            path=root/name
            if not path.exists() or path.stat().st_mtime_ns<pending.stat().st_mtime_ns:
                continue
            data=json.loads(path.read_text())
            info=data.get("hardware") or data.get("source",{}).get("hardware",{})
            row=data.get("active")
            if (not row or data.get("status")=="STOP" or row.get("restoring") or row.get("phase") in ("restore","clock","entry","daily-clock")
                    or any(info.get(k)!=v for k,v in self.board.items())):
                continue
            if row.get("mhz"):
                self.record(row,"interrupted")
                break

    def compare(self,record,gpu):
        """Vergleich mit dem letzten gleichen Mischlasttest. Keine Alterungsdiagnose ableiten."""
        from gaming import AGING
        item=record["gaming"]
        if "gap" not in item:
            return
        signature=key([self.software,gpu["best"]["mask"],gpu["curve"]["sha256"],
                       item["cpu"],item["scale"],gpu["plan"]["limits"]])
        old=self.data["runs"].get(signature)
        now=dict(peak=item["peak"],fps=item["fps"],time=stamp(),faults=len(self.data["bad"]))
        if old:
            delta={k:round(now["peak"][k]-old["peak"][k],1) for k in ("cpu","gpu")}
            item["trend"]=dict(delta_C=delta,delta_pct=round(100*(now["fps"]/old["fps"]-1),1),
                               new_faults=now["faults"]-old["faults"],warm=max(delta.values())>=AGING)
        self.data["runs"][signature]=now
        save_json(self.path,self.data)
