
# motores.py

from machine import Pin, PWM
import configuracion as cfg


class ControlMotores:

    def __init__(self):
        self.ain1 = Pin(cfg.PIN_AIN1, Pin.OUT)
        self.ain2 = Pin(cfg.PIN_AIN2, Pin.OUT)
        self.bin1 = Pin(cfg.PIN_BIN1, Pin.OUT)
        self.bin2 = Pin(cfg.PIN_BIN2, Pin.OUT)

        self.stby = Pin(cfg.PIN_STBY, Pin.OUT)

        self.pwm_izquierdo = PWM(
            Pin(cfg.PIN_PWMA),
            freq=cfg.FRECUENCIA_PWM,
            duty=0
        )

        self.pwm_derecho = PWM(
            Pin(cfg.PIN_PWMB),
            freq=cfg.FRECUENCIA_PWM,
            duty=0
        )

        self.velocidad_izquierda = 0
        self.velocidad_derecha = 0

        # Anticaidas (suelo.SensoresSuelo), lo engancha main.py. Va aqui porque por aqui pasan
        # TODAS las ordenes de ruedas: nadie puede saltarselo. `pedido` es la ultima orden sin
        # filtrar, para devolverla tal cual en cuanto vuelve el suelo.
        self.suelo = None
        self.pedido = (0, 0)
        self.bloqueado = False

        self.stby.value(1)
        self.detener()

    def limitar_pwm(self, valor):
        valor = int(valor)
        return max(-cfg.PWM_MAXIMO,
                   min(cfg.PWM_MAXIMO, valor))

    def aplicar_motor(self, velocidad, pin1, pin2, pwm, invertir):
        velocidad = self.limitar_pwm(velocidad)

        # `invertir` corrige cableado, no logica: los dos motores van montados en espejo
        # en el chasis, asi que el mismo sentido electrico hace girar una rueda al revés.
        # Solo toca los pines del TB6612; el valor que se DEVUELVE sigue siendo el logico
        # (las dos ruedas en positivo = avanzando), porque de ese signo viven la telemetria
        # y movimiento() en packages/shared/src/robot.ts. Si se invirtiera el devuelto, el
        # dashboard diria "girando" mientras el robot avanza recto.
        sentido = -velocidad if invertir else velocidad

        if sentido > 0:
            pin1.value(1)
            pin2.value(0)

        elif sentido < 0:
            pin1.value(0)
            pin2.value(1)

        else:
            pin1.value(0)
            pin2.value(0)

        # Zona muerta: se reescala 1..MAXIMO a MINIMO..MAXIMO para que una velocidad baja
        # siga moviendo la rueda. El valor devuelto (telemetria) sigue siendo el logico.
        if velocidad:
            efectivo = cfg.PWM_MINIMO + abs(velocidad) * (cfg.PWM_MAXIMO - cfg.PWM_MINIMO) / cfg.PWM_MAXIMO
        else:
            efectivo = 0

        ciclo = int(
            efectivo * 65535 / cfg.PWM_MAXIMO
        )

        # API PWM de MicroPython para ESP32 actual.
        pwm.duty_u16(ciclo)

        return velocidad

    def establecer_velocidades(self, izquierda, derecha):
        self.pedido = (self.limitar_pwm(izquierda), self.limitar_pwm(derecha))
        self._establecer(*self._filtrado())

    def vigilar_suelo(self):
        # Llamar en cada vuelta del bucle: una orden de avanzar sigue en marcha hasta la
        # siguiente, y el borde de la escalera puede llegar entre las dos. Solo toca el
        # puente H si el filtro cambia algo (aparece o se va un hueco).
        if self.suelo is None:
            return
        self.suelo.actualizar()
        izquierda, derecha = self._filtrado()
        if (izquierda, derecha) != (self.velocidad_izquierda, self.velocidad_derecha):
            if self.bloqueado:
                print("[suelo] hueco: orden", self.pedido, "->", (izquierda, derecha))
            self._establecer(izquierda, derecha)

    def _filtrado(self):
        izquierda, derecha = self.pedido
        if self.suelo is not None:
            izquierda, derecha = self.suelo.filtrar(izquierda, derecha)
        self.bloqueado = (izquierda, derecha) != self.pedido
        return izquierda, derecha

    def _establecer(self, izquierda, derecha):
        self.velocidad_izquierda = self.aplicar_motor(
            izquierda,
            self.ain1,
            self.ain2,
            self.pwm_izquierdo,
            cfg.INVERTIR_IZQUIERDA
        )

        self.velocidad_derecha = self.aplicar_motor(
            derecha,
            self.bin1,
            self.bin2,
            self.pwm_derecho,
            cfg.INVERTIR_DERECHA
        )

    def detener(self):
        self.establecer_velocidades(0, 0)

    def obtener_estado(self):
        return {
            "izquierda_pwm": self.velocidad_izquierda,
            "derecha_pwm": self.velocidad_derecha
        }


def demo():
    import time

    motores = ControlMotores()

    # Una rueda a la vez, para ver cual va al revés sin que la otra despiste.
    for nombre, izq, der in (("IZQUIERDA", 150, 0), ("DERECHA", 0, 150)):
        print("rueda", nombre, "-> deberia girar hacia ADELANTE")
        motores.establecer_velocidades(izq, der)
        time.sleep(2)
        motores.detener()
        time.sleep(1)

    # El estado publicado tiene que seguir el signo logico, invertido o no el cableado:
    # es de lo que el dashboard deduce si avanza o gira.
    motores.establecer_velocidades(200, 200)
    estado = motores.obtener_estado()
    motores.detener()

    assert estado == {"izquierda_pwm": 200, "derecha_pwm": 200}, estado

    # Y los limites se recortan, no se desbordan.
    motores.establecer_velocidades(999, -999)
    estado = motores.obtener_estado()
    motores.detener()

    assert estado == {"izquierda_pwm": cfg.PWM_MAXIMO, "derecha_pwm": -cfg.PWM_MAXIMO}, estado

    print("ok: si alguna rueda giro hacia atras, pon su INVERTIR_* en configuracion.py")


if __name__ == "__main__":
    demo()
