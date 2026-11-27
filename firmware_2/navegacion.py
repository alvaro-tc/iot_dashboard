# navegacion.py (firmware_2)  --  limpieza aleatoria: avanzar, esquivar y no caerse
#
# Es el loop() del sketch Arduino de referencia pasado a pasos temporizados, porque el bucle
# principal no puede bloquear (MQTT y anticaidas van en cada vuelta). Prioridades:
#   1. precipicio (TCRT5000)  -> retroceder y girar al lado contrario; 2 intentos y si no, parar
#   2. obstaculo delante      -> girar al lado mas libre (retroceder antes si esta encajonado)
#   3. obstaculo a un lado    -> curva hacia el otro lado
#   4. libre                  -> avanzar
# Copia de NavegacionAleatoria de firmware_beta/navegacion.py: si se cambia una, cambiar la otra.
# Se prueba en el PC:  python navegacion.py

import configuracion as cfg

# Un eco que no vuelve no es un obstaculo, es sitio libre.
LEJOS = 10000


def _real(pwm):
    # Las velocidades de abajo son PWM REAL del TB6612 (las del sketch Arduino de referencia, ya
    # probadas en este chasis). ControlMotores reescala 1..255 a PWM_MINIMO..255, asi que se
    # deshace esa cuenta para que lleguen tal cual al motor.
    return max(1, (pwm - cfg.PWM_MINIMO) * cfg.PWM_MAXIMO // (cfg.PWM_MAXIMO - cfg.PWM_MINIMO))


class NavegacionAleatoria:
    # Limpieza aleatoria: avanzar, esquivar obstaculos y no caerse. Es el loop() del sketch de
    # referencia pasado a pasos temporizados, porque aqui el bucle no puede bloquear (MQTT, suelo).
    # No tiene equivalente en simulacion.ts: no toca `Navegacion`, que es la de `limpiar`.

    AVANCE = _real(165)
    CURVA = _real(100)
    GIRO = _real(165)
    RETROCESO = _real(150)

    LIMITE_FRENTE = 28
    LIMITE_FRENTE_EMERGENCIA = 12  # sobre la lectura cruda: no espera a la mediana
    LIMITE_LATERAL = 17
    LATERAL_BLOQUEADO = 22

    GIRO_OBSTACULO_MS = 300
    RETROCESO_OBSTACULO_MS = 280
    CURVA_MS = 260
    # Escape de un borde: (retroceso, giro) del 1er y 2o intento. Si tras el 2o sigue el hueco,
    # se para (decidir devuelve None).
    ESCAPE_BORDE_MS = ((330, 310), (250, 230))

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.plan = []  # pasos [ms que quedan, pwm izq, pwm der]; pwm None = giro a decidir
        self.en_borde = False
        self.intentos = 0
        self.alternar = False
        self.historial = {"izquierdo": [LEJOS] * 3, "central": [LEJOS] * 3, "derecho": [LEJOS] * 3}

    def _mediana(self, distancias):
        # Mediana de las 3 ultimas por sensor: un eco perdido (None = "libre") o uno falso no
        # deciden solos. Es lo que le faltaba al robot para ver la pared con fiabilidad.
        for nombre, h in self.historial.items():
            d = distancias.get(nombre)
            h.pop(0)
            h.append(LEJOS if d is None else d)
        return {n: sorted(h)[1] for n, h in self.historial.items()}

    def _elegir_izquierda(self, izq, der):
        if izq > der + 6:
            return True
        if der > izq + 6:
            return False
        self.alternar = not self.alternar
        return self.alternar

    def _giro(self, izquierda):
        return (-self.GIRO, self.GIRO) if izquierda else (self.GIRO, -self.GIRO)

    def decidir(self, distancias, dt_ms, huecos=()):
        d = self._mediana(distancias)
        izq, centro, der = d["izquierdo"], d["central"], d["derecho"]
        frente_crudo = distancias.get("central")

        # 1. Precipicio (solo sensores delanteros; los traseros ya los cubre el filtro de motores).
        delante = [y for x, y in huecos if x > 0]
        if delante and not self.en_borde:
            if self.intentos >= len(self.ESCAPE_BORDE_MS):
                return None
            b_izq = any(y < 0 for y in delante)
            b_der = any(y > 0 for y in delante)
            if b_der and not b_izq:
                izquierda = True
            elif b_izq and not b_der:
                izquierda = False
            else:
                izquierda = self._elegir_izquierda(izq, der)
            atras, giro = self.ESCAPE_BORDE_MS[self.intentos]
            self.intentos += 1
            self.en_borde = True
            self.plan = [[atras, -self.RETROCESO, -self.RETROCESO], [giro] + list(self._giro(izquierda))]
        elif not delante and not self.plan:
            self.intentos = 0

        # 2. Sin maniobra en curso: obstaculos o camino libre.
        if not self.plan:
            if (frente_crudo is not None and frente_crudo <= self.LIMITE_FRENTE_EMERGENCIA) or centro < self.LIMITE_FRENTE:
                if izq < self.LATERAL_BLOQUEADO and der < self.LATERAL_BLOQUEADO:
                    self.plan.append([self.RETROCESO_OBSTACULO_MS, -self.RETROCESO, -self.RETROCESO])
                self.plan.append([self.GIRO_OBSTACULO_MS, None, None])
            elif izq < self.LIMITE_LATERAL and der < self.LIMITE_LATERAL:
                self.plan = [[self.RETROCESO_OBSTACULO_MS, -self.RETROCESO, -self.RETROCESO],
                             [self.GIRO_OBSTACULO_MS, None, None]]
            elif izq < self.LIMITE_LATERAL:
                self.plan = [[self.CURVA_MS, self.AVANCE, self.CURVA]]  # curva a la derecha
            elif der < self.LIMITE_LATERAL:
                self.plan = [[self.CURVA_MS, self.CURVA, self.AVANCE]]  # curva a la izquierda
            else:
                return (self.AVANCE, self.AVANCE)

        # 3. Un paso del plan. El sentido de un giro se decide al empezarlo, con las distancias
        #    de ese momento (tras retroceder, como hace el sketch al volver a medir).
        # ponytail: los pasos se cuentan por muestra (~110 ms); si hace falta mas precision,
        # bajar PAUSA_ENTRE_SENSORES_MS.
        paso = self.plan[0]
        if paso[1] is None:
            if izq < self.LATERAL_BLOQUEADO <= der:
                izquierda = False
            elif der < self.LATERAL_BLOQUEADO <= izq:
                izquierda = True
            else:
                izquierda = self._elegir_izquierda(izq, der)
            paso[1], paso[2] = self._giro(izquierda)
        paso[0] -= dt_ms
        if paso[0] <= 0:
            self.plan.pop(0)
            if not self.plan:
                self.en_borde = False  # escape hecho: si sigue el hueco, es otro intento
        return (paso[1], paso[2])


def demo_aleatoria():
    n = NavegacionAleatoria()
    A, R = n.AVANCE, n.RETROCESO
    libre = {"izquierdo": 100, "central": 100, "derecho": 100}
    assert n.decidir(libre, 100) == (A, A)

    # Pared delante (dos lecturas para pasar la mediana): gira, hacia el lado mas libre.
    pared = {"izquierdo": 80, "central": 20, "derecho": 30}
    n.decidir(pared, 100)
    iz, de = n.decidir(pared, 100)
    assert iz < 0 < de, ("gira a la izquierda", iz, de)

    # Un eco perdido suelto no cambia nada: la mediana lo absorbe.
    n.reiniciar()
    for _ in range(3):
        n.decidir(pared, 100)
    n.plan = []
    assert n.decidir({"izquierdo": 80, "central": None, "derecho": 30}, 100)[0] < 0

    # Pegado delante (cruda <= 12): reacciona ya, sin esperar a la mediana.
    n.reiniciar()
    assert n.decidir({"izquierdo": 100, "central": 8, "derecho": 100}, 100) != (A, A)

    # Encajonado: retrocede primero.
    n.reiniciar()
    caja = {"izquierdo": 15, "central": 15, "derecho": 15}
    n.decidir(caja, 100)
    assert n.decidir(caja, 100) == (-R, -R)

    # Pared a la izquierda: curva a la derecha (izq mas rapida).
    n.reiniciar()
    lado = {"izquierdo": 10, "central": 100, "derecho": 100}
    n.decidir(lado, 100)
    iz, de = n.decidir(lado, 100)
    assert iz > de > 0, (iz, de)

    # Borde a la izquierda: retrocede y gira a la derecha.
    n.reiniciar()
    assert n.decidir(libre, 100, [(10, -13)]) == (-R, -R)
    for _ in range(3):
        n.decidir(libre, 100)
    iz, de = n.decidir(libre, 100)
    assert iz > 0 > de, ("gira a la derecha", iz, de)

    # El borde no desaparece tras dos intentos: se para.
    n.reiniciar()
    resultado = (A, A)
    for _ in range(40):
        resultado = n.decidir(libre, 100, [(10, -13), (10, 13)])
        if resultado is None:
            break
    assert resultado is None, "tras dos escapes fallidos debe parar"
    print("ok: la limpieza aleatoria esquiva y no se cae")


if __name__ == "__main__":
    demo_aleatoria()
