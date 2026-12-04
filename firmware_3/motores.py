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
            (Pin(a, Pin.OUT), Pin(b, Pin.OUT), PWM(Pin(p), freq=cfg.FRECUENCIA_PWM, duty=0), inv, k)
            for a, b, p, inv, k in (
                (cfg.PIN_AIN1, cfg.PIN_AIN2, cfg.PIN_PWMA, cfg.INVERTIR_IZQUIERDA, cfg.AJUSTE_IZQUIERDA),
                (cfg.PIN_BIN1, cfg.PIN_BIN2, cfg.PIN_PWMB, cfg.INVERTIR_DERECHA, cfg.AJUSTE_DERECHA))]
        self.escala = 1.0  # robot.py la baja con la bateria llena (VOLTAJE_REFERENCIA)
        # Sin pull-up interno en 34-39 (ver configuracion.py).
        self.suelo = [Pin(p, Pin.IN, Pin.PULL_UP) if p < 34 else Pin(p, Pin.IN)
                      for _, p in cfg.SENSORES_SUELO]
        self.nivel_hueco = [cfg.SUELO_NIVEL_HUECO] * 2
        self.seguidas = [0, 0]
        self.hueco = [False, False]  # izquierdo, derecho
        self.pedido = (0, 0)
        self.izq = self.der = None
        self.t_freno = None
        self.ocupado = self.repetir = False
        self._aplicar()
        # IRQ en los dos flancos: en el ESP32 es programada (corre entre bytecodes y TAMBIEN
        # mientras un publish MQTT espera a la red), asi que el corte no depende del bucle.
        for k, p in enumerate(self.suelo):
            p.irq(handler=lambda _, k=k: self._corte(k), trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING)

    def _corte(self, k):
        # Relee el pin: GPIO36/39 dan flancos falsos de ~80 ns al usar el ADC (errata 3.11).
        if self.suelo[k].value() == self.nivel_hueco[k]:
            self.seguidas[k] = cfg.SUELO_LECTURAS
            self.hueco[k] = True
            if self.ocupado:  # la IRQ entro a mitad de _aplicar: que lo rehaga al acabar
                self.repetir = True
            else:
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

    def bateria(self, v):
        # Llena = motores mas rapidos con el mismo PWM: se escala a VOLTAJE_REFERENCIA.
        # < 5 V = lectura rota (divisor suelto): sin escala.
        k = min(1.0, cfg.VOLTAJE_REFERENCIA / v) if v > 5 else 1.0
        if abs(k - self.escala) > 0.02:  # sin reescribir el PWM por el ruido del ADC
            self.escala = k
            self.izq = self.der = None  # fuerza reescribir el PWM con la orden actual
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
        self.ocupado = True
        self.repetir = True
        while self.repetir:
            self.repetir = False
            self._escribir()
        self.ocupado = False

    def _escribir(self):
        i, d = self.pedido
        if (self.hueco[0] or self.hueco[1]) and i + d > 0:
            # Se quita el avance y queda el giro en el sitio (redondeo hacia no avanzar).
            a = (i + d + 1) // 2
            i, d = i - a, d - a
        # Invertir una rueda en seco (o arrancar justo tras frenar) es un pico de corriente que
        # puede tumbar el ESP32 (brownout = el "cuelgue" al escapar del borde): antes, freno.
        ahora = time.ticks_ms()
        if i * (self.izq or 0) < 0 or d * (self.der or 0) < 0 \
                or (self.izq and not i) or (self.der and not d):
            self.t_freno = ahora
        if self.t_freno is not None:
            if time.ticks_diff(ahora, self.t_freno) < cfg.FRENO_CAMBIO_MS:
                i = d = 0
            else:
                self.t_freno = None  # ticks_ms da la vuelta a los ~6 dias
        if (i, d) != (self.izq, self.der):
            self.izq, self.der = i, d
            for (a, b, pwm, inv, k), v in zip(self.ruedas, (i, d)):
                e = -v if inv else v
                # 0 = IN1=IN2=1: freno en corto del TB6612 (con 0/0 rodaba por inercia).
                a.value(0 if e < 0 else 1)
                b.value(0 if e > 0 else 1)
                pwm.duty_u16(_duty(v, k * self.escala))


def _duty(v, k):
    # 1..255 -> PWM_MINIMO..255, por el ajuste de rueda y bateria, nunca bajo el minimo (zumba).
    if not v:
        return 0
    return int(max(MIN, (MIN + abs(v) * (MAX - MIN) / MAX) * k) * 65535 / MAX)
