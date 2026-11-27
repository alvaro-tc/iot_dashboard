# Falso para el PC: solo lo justo para importar el firmware. NO subir al ESP32.
class Pin:
    OUT=1; IN=0; PULL_UP=2
    def __init__(s,*a,**k): s.v=0
    def value(s,v=None):
        if v is None: return s.v
        s.v=v
class PWM:
    def __init__(s,*a,**k): pass
    def duty_u16(s,v): pass
class ADC:
    ATTN_11DB=0; WIDTH_12BIT=0
    def __init__(s,*a): pass
    def atten(s,a): pass
    def width(s,a): pass
    def read_uv(s): return 1_800_000
def time_pulse_us(*a): return 100*58  # 100 cm: camino libre

def reset_cause(): return 1
