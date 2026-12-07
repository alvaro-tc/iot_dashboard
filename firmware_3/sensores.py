# sensores.py (firmware_3): 3 HC-SR04 (uno por llamada) y bateria.
import time
from machine import Pin, ADC, time_pulse_us
import configuracion as cfg


class Sensores:

    def __init__(self):
        self.us = [(n, Pin(t, Pin.OUT, value=0), Pin(e, Pin.IN)) for n, t, e in cfg.SENSORES]
        self.d = {n: None for n, _, _ in cfg.SENSORES}  # cm o None (sin eco = libre)
        self.i = 0
        # Como firmware/sensores.py: 11 dB (escala ~3.1 V) y 12 bits.
        self.adc = ADC(Pin(cfg.PIN_BATERIA_ADC))
        try:
            self.adc.atten(ADC.ATTN_11DB)
        except AttributeError:
            pass
        try:
            self.adc.width(ADC.WIDTH_12BIT)
        except AttributeError:
            pass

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

    def voltaje_pin(self):
        # read_uv() usa la calibracion del eFuse; sin ella, la cuenta a mano de firmware/.
        # Promedio: la ADC tiene decenas de mV de ruido y el PWM de los motores lo empeora.
        uv = getattr(self.adc, "read_uv", None)
        total = 0
        for _ in range(cfg.MUESTRAS_BATERIA):
            total += uv() if uv else int(self.adc.read() * 3.3 / 4095 * 1000000)
        return total / cfg.MUESTRAS_BATERIA / 1000000.0

    def bateria(self):
        if cfg.BATERIA_SIMULADA_PCT is not None:
            # SIMULADA (ver configuracion.py): baja 1% cada BATERIA_SIMULADA_MIN desde el arranque.
            p = max(0, cfg.BATERIA_SIMULADA_PCT - time.ticks_ms() // (cfg.BATERIA_SIMULADA_MIN * 60000))
            v = cfg.VOLTAJE_MIN_BATERIA + p * (cfg.VOLTAJE_MAX_BATERIA - cfg.VOLTAJE_MIN_BATERIA) / 100
            return round(v, 2), p
        v = self.voltaje_pin() * cfg.FACTOR_DIVISOR
        p = (v - cfg.VOLTAJE_MIN_BATERIA) / (cfg.VOLTAJE_MAX_BATERIA - cfg.VOLTAJE_MIN_BATERIA)
        return round(v, 2), int(max(0, min(100, p * 100)))

    def calibrar_divisor(self, voltaje_real):
        # El factor depende de las resistencias reales: se mide. Voltimetro en los bornes:
        #   mpremote connect COM5 exec "from sensores import Sensores; Sensores().calibrar_divisor(8.35)"
        pin = self.voltaje_pin()
        print("pin:", round(pin, 4), "V  ->  FACTOR_DIVISOR =", round(voltaje_real / pin, 3))
