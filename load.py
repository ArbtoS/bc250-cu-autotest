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


def benchmark(seconds):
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
    print(json.dumps(benchmark(int(sys.argv[1]))))
