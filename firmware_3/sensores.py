# sensores.py (firmware_3): 3 HC-SR04 (uno por llamada) y bateria.
import time
from machine import Pin, ADC, time_pulse_us
import configuracion as cfg


class Sensores:

    def __init__(self):
        self.us = [(n, Pin(t, Pin.OUT, value=0), Pin(e, Pin.IN)) for n, t, e in cfg.SENSORES]
        self.d = {n: None for n, _, _ in cfg.SENSORES}  # cm o None (sin eco = libre)
        self.i = 0
        self.adc = ADC(Pin(cfg.PIN_BATERIA_ADC))
        self.adc.atten(ADC.ATTN_11DB)

    def medir_uno(self):
        # Quien llama deja >= PAUSA_ENTRE_SENSORES_MS entre disparos.
        n, t, e = self.us[self.i]
        self.i = (self.i + 1) % len(self.us)
        t.value(1)
        time.sleep_us(10)
        t.value(0)
        try:
            x = time_pulse_us(e, 1, cfg.TIEMPO_MAXIMO_ECO_US)
        except OSError:
            x = -1
        self.d[n] = round(x / 58.0, 1) if x >= 0 else None

    def bateria(self):
        # read_uv() usa la calibracion del eFuse.
        v = 0
        for _ in range(cfg.MUESTRAS_BATERIA):
            v += self.adc.read_uv()
        v = v / cfg.MUESTRAS_BATERIA / 1e6 * cfg.FACTOR_DIVISOR
        p = (v - cfg.VOLTAJE_MIN_BATERIA) / (cfg.VOLTAJE_MAX_BATERIA - cfg.VOLTAJE_MIN_BATERIA)
        return round(v, 2), int(max(0, min(100, p * 100)))
