# Falso de `machine` para el PC. NO subir al ESP32.
import time as _t
PINES = {}   # numero -> Pin, para que la prueba ponga niveles (suelo)
ECO = {}     # pin ECHO -> cm (None = sin eco)
FEEDS = [0]
class Reinicio(Exception): pass
class Pin:
    OUT = 1; IN = 0; PULL_UP = 2; IRQ_FALLING = 1; IRQ_RISING = 2
    def __init__(s, n, *a, **k): s.n = n; s.v = k.get('value', 0); s.irq_handler = None; PINES[n] = s
    def irq(s, handler=None, trigger=0): s.irq_handler = handler
    def value(s, v=None):
        if v is None: return s.v
        s.v = v
class PWM:
    def __init__(s, *a, **k): s.duty = 0
    def duty_u16(s, v): s.duty = v
class ADC:
    ATTN_11DB = 3
    def __init__(s, *a): pass
    def atten(s, a): pass
    def read_uv(s): return 1_800_000
def time_pulse_us(pin, nivel, timeout):
    cm = ECO.get(pin.n, 100)
    return -1 if cm is None else int(cm * 58)
TIMEOUTS_WDT = []
class WDT:  # salta (AssertionError) si pasa mas de `timeout` sin feed()
    def __init__(s, timeout): s.timeout = timeout; s.ultimo = _t.ticks_ms(); TIMEOUTS_WDT.append(timeout)
    def feed(s):
        assert _t.ticks_ms() - s.ultimo <= s.timeout, 'el WDT habria reiniciado la placa'
        s.ultimo = _t.ticks_ms(); FEEDS[0] += 1
def reset(): raise Reinicio()
def reset_cause(): return 1
