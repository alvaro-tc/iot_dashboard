# motores.py (firmware_3): ruedas + anticaidas. TODA orden de ruedas pasa por aqui, asi que
# ninguna puede avanzar con un TCRT5000 (los dos van delante) viendo hueco.
import time
from machine import Pin, PWM
import configuracion as cfg

MAX = cfg.PWM_MAXIMO
MIN = cfg.PWM_MINIMO


def _limitar(v):
    return max(-MAX, min(MAX, int(v)))


class Motores:

    def __init__(self):
        Pin(cfg.PIN_STBY, Pin.OUT).value(1)
        self.ruedas = [
            (Pin(a, Pin.OUT), Pin(b, Pin.OUT), PWM(Pin(p), freq=cfg.FRECUENCIA_PWM, duty=0), inv)
            for a, b, p, inv in ((cfg.PIN_AIN1, cfg.PIN_AIN2, cfg.PIN_PWMA, cfg.INVERTIR_IZQUIERDA),
                                 (cfg.PIN_BIN1, cfg.PIN_BIN2, cfg.PIN_PWMB, cfg.INVERTIR_DERECHA))]
        # Sin pull-up interno en 34-39 (ver configuracion.py).
        self.suelo = [Pin(p, Pin.IN, Pin.PULL_UP) if p < 34 else Pin(p, Pin.IN)
                      for _, p in cfg.SENSORES_SUELO]
        self.nivel_hueco = [cfg.SUELO_NIVEL_HUECO] * 2
        self.seguidas = [0, 0]
        self.hueco = [False, False]  # izquierdo, derecho
        self.pedido = (0, 0)
        self.izq = self.der = None
        self._aplicar()

    def mover(self, izq, der):
        self.pedido = (_limitar(izq), _limitar(der))
        self._aplicar()

    def vigilar(self):
        # En cada vuelta del bucle: una orden de avanzar sigue en marcha hasta la siguiente.
        for k, p in enumerate(self.suelo):
            self.seguidas[k] = self.seguidas[k] + 1 if p.value() == self.nivel_hueco[k] else 0
            self.hueco[k] = self.seguidas[k] >= cfg.SUELO_LECTURAS
        self._aplicar()

    def calibrar(self):
        # Con el robot en el suelo: el nivel normal de cada sensor; hueco es el contrario.
        # False si la senal baila (mejor no limpiar que limpiar sin anticaidas).
        altos = [0, 0]
        for _ in range(31):
            for k, p in enumerate(self.suelo):
                altos[k] += p.value()
            time.sleep_ms(15)
        self.nivel_hueco = [0 if n >= 16 else 1 for n in altos]
        self.seguidas = [0, 0]
        self.hueco = [False, False]
        print("[suelo] altos", altos, "/31")
        return all(max(n, 31 - n) >= 26 for n in altos)

    def _aplicar(self):
        i, d = self.pedido
        if (self.hueco[0] or self.hueco[1]) and i + d > 0:
            # Se quita el avance y queda el giro en el sitio (redondeo hacia no avanzar).
            a = (i + d + 1) // 2
            i, d = i - a, d - a
        if (i, d) != (self.izq, self.der):
            self.izq, self.der = i, d
            for (a, b, pwm, inv), v in zip(self.ruedas, (i, d)):
                e = -v if inv else v
                a.value(1 if e > 0 else 0)
                b.value(1 if e < 0 else 0)
                pwm.duty_u16(int((MIN + abs(v) * (MAX - MIN) / MAX) * 65535 / MAX) if v else 0)
