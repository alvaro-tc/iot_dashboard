# navegacion.py (firmware_3): limpieza aleatoria (loop() del sketch de referencia en pasos
# temporizados). Prioridad: hueco > obstaculo delante > obstaculo lateral > avanzar.
import configuracion as cfg

LEJOS = 10000  # sin eco = libre
NOMBRES = ("izquierdo", "central", "derecho")


def _real(pwm):
    # Velocidades del sketch = PWM real; Motores reescala 1..255 a PWM_MINIMO..255.
    return max(1, (pwm - cfg.PWM_MINIMO) * cfg.PWM_MAXIMO // (cfg.PWM_MAXIMO - cfg.PWM_MINIMO))


AVANCE = _real(165)
CURVA = _real(100)
GIRO = _real(165)
RETROCESO = _real(150)

FRENTE = 28
FRENTE_EMERGENCIA = 12  # lectura cruda, sin esperar a la mediana
LATERAL = 17
LATERAL_BLOQUEADO = 22

GIRO_MS = 300
RETROCESO_MS = 280
CURVA_MS = 260
ESCAPE_BORDE_MS = ((330, 310), (250, 230))  # (retroceso, giro) por intento; despues, parar


class Navegacion:

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.plan = []  # [ms que quedan, izq, der]; izq None = giro a decidir al empezarlo
        self.en_borde = False
        self.intentos = 0
        self.alternar = False
        self.hist = {n: [LEJOS] * 3 for n in NOMBRES}

    def _a_izquierda(self, izq, der):
        if izq > der + 6:
            return True
        if der > izq + 6:
            return False
        self.alternar = not self.alternar
        return self.alternar

    def decidir(self, dist, dt, hueco_izq, hueco_der):
        # Devuelve (izq, der) o None si no logra salir del borde.
        for n in NOMBRES:
            h = self.hist[n]
            h.pop(0)
            h.append(LEJOS if dist[n] is None else dist[n])
        izq, centro, der = [sorted(self.hist[n])[1] for n in NOMBRES]  # mediana de 3

        if (hueco_izq or hueco_der) and not self.en_borde:
            if self.intentos >= len(ESCAPE_BORDE_MS):
                return None
            a_izq = hueco_der if hueco_izq != hueco_der else self._a_izquierda(izq, der)
            atras, giro = ESCAPE_BORDE_MS[self.intentos]
            self.intentos += 1
            self.en_borde = True
            g = -GIRO if a_izq else GIRO
            self.plan = [[atras, -RETROCESO, -RETROCESO], [giro, g, -g]]
        elif not (hueco_izq or hueco_der) and not self.plan:
            self.intentos = 0

        if not self.plan:
            crudo = dist["central"]
            if (crudo is not None and crudo <= FRENTE_EMERGENCIA) or centro < FRENTE \
                    or (izq < LATERAL and der < LATERAL):
                if izq < LATERAL_BLOQUEADO and der < LATERAL_BLOQUEADO:
                    self.plan.append([RETROCESO_MS, -RETROCESO, -RETROCESO])
                self.plan.append([GIRO_MS, None, None])
            elif izq < LATERAL:
                self.plan = [[CURVA_MS, AVANCE, CURVA]]  # curva a la derecha
            elif der < LATERAL:
                self.plan = [[CURVA_MS, CURVA, AVANCE]]  # curva a la izquierda
            else:
                return AVANCE, AVANCE

        paso = self.plan[0]
        if paso[1] is None:  # el lado se elige al empezar el giro (tras retroceder)
            if izq < LATERAL_BLOQUEADO <= der:
                a_izq = False
            elif der < LATERAL_BLOQUEADO <= izq:
                a_izq = True
            else:
                a_izq = self._a_izquierda(izq, der)
            paso[1] = -GIRO if a_izq else GIRO
            paso[2] = -paso[1]
        paso[0] -= dt
        if paso[0] <= 0:
            self.plan.pop(0)
            if not self.plan:
                self.en_borde = False  # si sigue el hueco, es otro intento
        return paso[1], paso[2]
