"""Headless-OpenGL-Last mit CPU-Gegenprobe und Zeitmessung auf RadeonSI."""
import ctypes as c
import json
import statistics
import time

# 2^20 Elemente, 512 Rechenschritte pro Aufruf, eine Sekunde Aufwärmzeit.
SIZE, STEPS, WARMUP = 1 << 20, 512, 1
SHADER = b"""#version 430
layout(local_size_x=256) in;
layout(std430,binding=0) buffer Out { uint data[]; };
uniform uint seed;
uniform uint steps;
void main(){
    uint i=gl_GlobalInvocationID.x;
    uvec4 x=uvec4(i,i+1u,i+2u,i+3u)^seed;
    for(uint k=0u;k<steps;k++){
        x=x*1664525u+1013904223u;
        x^=x>>13u;
    }
    data[i]=x.x^x.y^x.z^x.w;
}
"""


def golden(i, seed):
    """Erwarteten 32-Bit-Wert unabhängig vom Shader berechnen."""
    result = 0
    for x in range(i, i + 4):
        x ^= seed
        for _ in range(STEPS):
            x = (1664525*x + 1013904223) & 0xffffffff
            x ^= x >> 13
        result ^= x
    return result


# Identische, bildschirmunabhängige Rasterlast. Ganzzahlige Farben erlauben
# eine bitgenaue Stichprobe ohne Unterschiede durch Gamma oder Dithering.
WIDTH, HEIGHT, ROUNDS = 1920, 1080, 64
VERTEX = b"""#version 430
void main(){
    vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(p*2.0-1.0,0.0,1.0);
}
"""
FRAGMENT = b"""#version 430
layout(location=0) out uvec4 color;
uniform uint seed;
void main(){
    uvec4 x=uvec4(uint(gl_FragCoord.x),uint(gl_FragCoord.y),seed,1u);
    for(int k=0;k<%d;k++){
        x=(x*1664525u+1013904223u)^(x.yzwx>>7u);
    }
    color=x&255u;
}
""" % ROUNDS


def pixel(x,y,seed):
    """Referenzfarbe für einen Bildpunkt unabhängig vom Grafiktreiber berechnen."""
    v=[x,y,seed,1]
    for _ in range(ROUNDS):
        v=[((a*1664525+1013904223)^(b>>7))&0xffffffff for a,b in zip(v,v[1:]+v[:1])]
    return bytes(a&255 for a in v)


def raster(gl,seconds):
    """Vollbilddreiecke in ein RGBA8UI-Ziel zeichnen. Nur fertige Bilder zählen."""
    handle=c.c_uint()
    gl.glGenFramebuffers(1,c.byref(handle))
    gl.glBindFramebuffer(0x8D40,handle)
    gl.glGenRenderbuffers(1,c.byref(handle))
    gl.glBindRenderbuffer(0x8D41,handle)
    gl.glRenderbufferStorage(0x8D41,0x8D7C,WIDTH,HEIGHT)
    gl.glFramebufferRenderbuffer(0x8D40,0x8CE0,0x8D41,handle)
    if gl.glCheckFramebufferStatus(0x8D40)!=0x8CD5:
        raise RuntimeError("FBO")
    gl.glGenVertexArrays(1,c.byref(handle))
    gl.glBindVertexArray(handle)
    gl.glViewport(0,0,WIDTH,HEIGHT)
    program=gl.glCreateProgram()
    for kind,src in ((0x8B31,VERTEX),(0x8B30,FRAGMENT)):
        shader=gl.glCreateShader(kind)
        gl.glShaderSource(shader,1,c.byref(c.c_char_p(src)),None)
        gl.glCompileShader(shader)
        gl.glAttachShader(program,shader)
    gl.glLinkProgram(program)
    linked=c.c_int()
    gl.glGetProgramiv(program,0x8B82,c.byref(linked))
    if not linked.value:
        raise RuntimeError("GLSL raster")
    gl.glUseProgram(program)
    loc=gl.glGetUniformLocation(program,b"seed")
    samples=[]
    seed=0
    start=time.monotonic()
    while time.monotonic()-start<WARMUP+seconds:
        seed+=1
        gl.glUniform1ui(loc,seed)
        t=time.monotonic()
        gl.glDrawArrays(4,0,3)
        gl.glFinish()
        dt=time.monotonic()-t
        if t-start>=WARMUP:
            samples.append(1/dt)
        if seed%16==1:
            x,y=seed*719%WIDTH,seed*317%HEIGHT
            value=(c.c_ubyte*4)()
            gl.glReadPixels(x,y,1,1,0x8D99,0x1401,value)
            if bytes(value)!=pixel(x,y,seed):
                return dict(errors=1)
        if gl.glGetError():
            raise RuntimeError("OpenGL raster")
    if len(samples)<10:
        raise RuntimeError("insufficient frames")
    fps=statistics.median(samples)
    return dict(errors=0,fps=fps,noise=statistics.median(abs(v-fps) for v in samples))


def benchmark(seconds,graphics=False):
    """EGL ohne Fenster initialisieren und abgeschlossene Dispatches pro Sekunde messen."""
    egl, gl = c.CDLL("libEGL.so.1"), c.CDLL("libGL.so.1")
    ptr, uint = c.c_void_p, c.c_uint
    egl.eglGetDisplay.restype = egl.eglCreateContext.restype = ptr
    display = ptr(egl.eglGetDisplay(None))
    if not egl.eglInitialize(display, None, None) or not egl.eglBindAPI(0x30A2):
        raise RuntimeError("EGL OpenGL")
    # Mesa unterstützt EGL_KHR_no_config_context und surfaceless contexts.
    ctx = ptr(egl.eglCreateContext(display, None, None, None))
    if not ctx or not egl.eglMakeCurrent(display, None, None, ctx):
        raise RuntimeError("EGL context")
    gl.glGetString.restype = c.c_char_p
    renderer = gl.glGetString(0x1F01).decode()
    if "radeonsi" not in renderer.lower():
        raise RuntimeError(renderer)
    if graphics:
        return raster(gl,seconds)
    shader = gl.glCreateShader(0x91B9)
    gl.glShaderSource(shader, 1, c.byref(c.c_char_p(SHADER)), None)
    gl.glCompileShader(shader)
    program = gl.glCreateProgram()
    gl.glAttachShader(program, shader)
    gl.glLinkProgram(program)
    linked = c.c_int()
    gl.glGetProgramiv(program, 0x8B82, c.byref(linked))
    if not linked.value:
        raise RuntimeError("GLSL link")
    gl.glUseProgram(program)
    buffer = uint()
    target = 0x90D2  # GL_SHADER_STORAGE_BUFFER
    gl.glGenBuffers(1, c.byref(buffer))
    gl.glBindBufferBase(target, 0, buffer)
    gl.glBufferData(target, c.c_ssize_t(SIZE*4), None, 0x88E1)
    gl.glUniform1ui(gl.glGetUniformLocation(program, b"steps"), STEPS)
    loc = gl.glGetUniformLocation(program, b"seed")
    samples, errors, seed = [], 0, 0
    start = time.monotonic()
    while time.monotonic()-start < seconds + WARMUP:
        seed += 1
        gl.glUniform1ui(loc, seed)
        t = time.monotonic()
        gl.glDispatchCompute(SIZE//256, 1, 1)
        gl.glMemoryBarrier(0x2200)
        gl.glFinish()
        dt = time.monotonic()-t
        if t-start >= WARMUP:
            samples.append(1/dt)
        if seed % 16 == 1:
            i = seed*7919 % SIZE
            value = uint()
            gl.glGetBufferSubData(target, c.c_ssize_t(i*4), c.c_ssize_t(4), c.byref(value))
            errors += value.value != golden(i, seed)
        if gl.glGetError():
            raise RuntimeError("OpenGL error")
    if len(samples) < 10:
        raise RuntimeError("insufficient samples")
    rate = statistics.median(samples)
    return dict(renderer=renderer, rate=rate, samples=len(samples), errors=errors,
                mad=statistics.median(abs(x-rate) for x in samples))


if __name__ == "__main__":
    import sys
    print(json.dumps(benchmark(int(sys.argv[1]),sys.argv[2:]==["raster"])))
