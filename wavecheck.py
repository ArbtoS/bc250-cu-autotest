"""Optionale HIP-Messung am gfx1013, immer im überwachten Benutzerprozess.

Jede GPU-Aufgabe meldet den Ausführungsort vor und nach der Rechnung. Die
SIMD-Nummer bleibt roh, da die CU-Zuordnung am BC-250 nicht belegt ist.
"""
from collections import Counter
import ctypes as c
import json

# 256 Threads je Gruppe, genug Gruppen für alle 80 möglichen SIMD-Einheiten.
THREADS=256
GROUPS=512
ROUNDS=32  # Rechenschritte je Eingabe, identisch in GPU- und CPU-Prüfung
COUNT=THREADS*GROUPS
MIN_SAMPLES=64  # Auch eine einzelne verirrte Lane gilt nicht als Abdeckung.
# GFX10.1 SQ_WAVE_HW_ID1: SE 19:18, SA 16, WGP 13:10, SIMD 9:8.
LOCATION=(3<<18)|(1<<16)|(15<<10)|(3<<8)
KERNEL=r"""
extern "C" __global__ void inspect_waves(unsigned *out, unsigned seed) {
    unsigned i=blockDim.x*blockIdx.x+threadIdx.x;
    unsigned first,last;
    asm volatile("s_getreg_b32 %0, hwreg(HW_REG_HW_ID1)" : "=s"(first) :: "memory");
    unsigned x=(i ^ seed) + (first & LOCATION);
    for (unsigned j=0;j<ROUNDS;j++) {
        x=(x^(x>>13))*1664525u+1013904223u+j;
    }
    out[3*i]=first;
    out[3*i+1]=x;
    asm volatile("s_getreg_b32 %0, hwreg(HW_REG_HW_ID1)" : "=s"(last) :: "memory");
    out[3*i+2]=last;
}
"""


def golden(i,seed,location):
    """Gleiche Ganzzahlrechnung wie im Shader, einschließlich 32-Bit-Überlauf."""
    x=((i^seed)+location)&0xffffffff
    for j in range(ROUNDS):
        x=((x^(x>>13))*1664525+1013904223+j)&0xffffffff
    return x


def analyse(words,seed):
    """Alle Ergebnisse prüfen. Wechselnde Kennungen keiner Einheit gutschreiben."""
    hits,errors=Counter(),Counter()
    changed=0
    for i in range(len(words)//3):
        first,value,last=words[3*i:3*i+3]
        pos=first&LOCATION
        key=f"{pos>>18}.{pos>>16&1}.{pos>>10&15}.{pos>>8&3}"
        if value!=golden(i,seed,pos):
            errors[key if pos==last&LOCATION else "?"]+=1
        if pos!=last&LOCATION:
            changed+=1
        else:
            hits[key]+=1
    return dict(hits=hits,errors=errors,changed=changed)


def coverage(data,mask):
    """Nur die erwarteten vier SIMD-Kennungen pro aktivem WGP akzeptieren."""
    expected={f"{k//2}.{k%2}.{w}.{s}" for k,m in enumerate(mask)
              for w in range(5) if m&(1<<w) for s in range(4)}
    hits=data["hits"]
    return (set(hits)==expected and all(type(n) is int and n>=MIN_SAMPLES for n in hits.values())
            and type(data["changed"]) is int and data["changed"]>=0
            and sum(hits.values())+data["changed"]==COUNT)


def library(name):
    """Bazzite-Systembibliothek oder reguläre ROCm-Installation verwenden."""
    for prefix in ("","/opt/rocm/lib/","/opt/rocm/lib64/"):
        try:
            return c.CDLL(prefix+name)
        except OSError:
            pass
    return None


def measure():
    """Nur ein vorhandenes gfx1013-Gerät am erwarteten PCI-Pfad belasten.

    Die Laufzeit kompiliert das Programm im Kindprozess. Bei fehlendem HIP
    gibt es keinen direkten Nachweis. Nach dem Start ist jeder Fehler fatal.
    """
    import secrets
    hip=library("libamdhip64.so")
    rtc=library("libhiprtc.so")
    if hip is None or rtc is None:
        return dict(unavailable="HIP/HIPRTC")
    def call(fn,*args):
        result=fn(*args)
        if result:
            raise RuntimeError(f"{fn.__name__} {result}")
    count=c.c_int()
    call(hip.hipGetDeviceCount,c.byref(count))
    if count.value!=1:
        raise RuntimeError("HIP device count")
    pci=c.create_string_buffer(64)
    call(hip.hipDeviceGetPCIBusId,pci,len(pci),0)
    if pci.value.lower()!=b"0000:01:00.0":
        raise RuntimeError("HIP PCI")
    call(hip.hipSetDevice,0)
    program=c.c_void_p()
    call(rtc.hiprtcCreateProgram,c.byref(program),KERNEL.encode(),b"probe.hip",0,None,None)
    flags=(c.c_char_p*3)(b"--gpu-architecture=gfx1013",f"-DROUNDS={ROUNDS}".encode(),
                         f"-DLOCATION={LOCATION}u".encode())
    call(rtc.hiprtcCompileProgram,program,len(flags),flags)
    size=c.c_size_t()
    call(rtc.hiprtcGetCodeSize,program,c.byref(size))
    code=c.create_string_buffer(size.value)
    call(rtc.hiprtcGetCode,program,code)
    call(rtc.hiprtcDestroyProgram,c.byref(program))
    module,fn,ptr=c.c_void_p(),c.c_void_p(),c.c_void_p()
    call(hip.hipModuleLoadData,c.byref(module),code)
    call(hip.hipModuleGetFunction,c.byref(fn),module,b"inspect_waves")
    words=(c.c_uint*(3*COUNT))()
    call(hip.hipMalloc,c.byref(ptr),c.c_size_t(c.sizeof(words)))
    seed=c.c_uint(secrets.randbits(32))
    args=(c.c_void_p*2)(c.addressof(ptr),c.addressof(seed))
    call(hip.hipModuleLaunchKernel,fn,GROUPS,1,1,THREADS,1,1,0,None,args,None)
    call(hip.hipDeviceSynchronize)
    call(hip.hipMemcpyDtoH,words,ptr,c.c_size_t(c.sizeof(words)))
    call(hip.hipFree,ptr)
    call(hip.hipModuleUnload,module)
    return analyse(words,seed.value)


if __name__=="__main__":
    print(json.dumps(measure()))
