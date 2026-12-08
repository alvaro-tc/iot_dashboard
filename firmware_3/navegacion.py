# navegacion.py (firmware_3): limpieza aleatoria (loop() del sketch de referencia en pasos
# temporizados). Prioridad: hueco > obstaculo delante > obstaculo lateral > avanzar.
import configuracion as cfg

LEJOS = 10000  # sin eco = libre
NOMBRES = ("izquierdo", "central", "derecho")


def _real(pwm):
    # Velocidades del sketch = PWM real; Motores reescala 1..255 a PWM_MINIMO..255.
    return max(1, (pwm - cfg.PWM_MINIMO) * cfg.PWM_MAXIMO // (cfg.PWM_MAXIMO - cfg.PWM_MINIMO))


# Velocidades a VOLTAJE_REFERENCIA (con la bateria llena motores.py las baja solo).
# Si aun va rapido: baja AVANCE primero (no menos de ~120: en alfombra se queda parado).
AVANCE = _real(140)
AVANCE_CAUTELA = _real(115)  # cerca de un borde: frena en menos distancia
CURVA = _real(95)
GIRO = _real(155)
RETROCESO = _real(140)

FRENTE = 28
FRENTE_EMERGENCIA = 12  # lectura cruda, sin esperar a la mediana
LATERAL = 17
LATERAL_BLOQUEADO = 22

GIRO_MS = 300
RETROCESO_MS = 280
CURVA_MS = 260

if cfg.CAJA_DEMO:
    # Caja de 70x70: centrado, el sensor del frente ve la pared a ~18 cm y los de 45 grados a
    # ~25. Umbrales por debajo de eso para que avance, y todo mas lento y corto para que frene
    # antes de tocar (el HC-SR04 no ve por debajo de ~3 cm). Retroceso corto: detras no hay
    # sensores y la pared esta a ~18 cm.
    # ponytail: umbrales a ojo para 70x70 con un robot de 34 cm; afinar en la caja real.
    AVANCE = _real(120)
    AVANCE_CAUTELA = _real(110)
    GIRO = _real(140)
    RETROCESO = _real(120)
    FRENTE = 10
    FRENTE_EMERGENCIA = 6
    LATERAL = 7
    LATERAL_BLOQUEADO = 10
    GIRO_MS = 220
    RETROCESO_MS = 150
    CURVA_MS = 180
# (retroceso, giro) del escape segun cuantos bordes recuerda: cada uno gira mas (~70, ~120,
# ~180 grados a GIRO; medir en el robot). Retroceso corto: detras no hay sensores.
ESCAPE_BORDE_MS = ((300, 280), (320, 450), (340, 650))
MAX_INTENTOS = 3  # escapes seguidos sin volver a ver suelo: parar
# Memoria del cuarto: los bordes de los ultimos MEMORIA_BORDE_MS. Mientras hay alguno se va a
# AVANCE_CAUTELA y, sin otra pista, se gira hacia el lado contrario al ultimo borde.
# ponytail: memoria por tiempo, no por posicion (sin encoders); mapa de bordes si se ponen.
MEMORIA_BORDE_MS = 8000


class Navegacion:

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.plan = []  # [ms que quedan, izq, der]; izq None = giro a decidir al empezarlo
        self.en_borde = False
        self.intentos = 0
        self.alternar = False
        self.reloj = 0  # ms sumando dt
        self.bordes = []  # reloj de cada borde reciente
        self.borde_izq = None  # True = el ultimo borde de un solo lado estaba a la izquierda
        self.hist = {n: [LEJOS] * 3 for n in NOMBRES}

    def _a_izquierda(self, izq, der):
        if izq > der + 6:
            return True
        if der > izq + 6:
            return False
        if self.bordes and self.borde_izq is not None:
            return not self.borde_izq
        self.alternar = not self.alternar
        return self.alternar

    def decidir(self, dist, dt, hueco_izq, hueco_der):
        # Devuelve (izq, der) o None si no logra salir del borde.
        for n in NOMBRES:
            h = self.hist[n]
            h.pop(0)
            h.append(LEJOS if dist[n] is None else dist[n])
        izq, centro, der = [sorted(self.hist[n])[1] for n in NOMBRES]  # mediana de 3
        self.reloj += dt
        while self.bordes and self.reloj - self.bordes[0] > MEMORIA_BORDE_MS:
            self.bordes.pop(0)

        if (hueco_izq or hueco_der) and not self.en_borde:
            if self.intentos >= MAX_INTENTOS:
                return None
            if hueco_izq != hueco_der:
                self.borde_izq = hueco_izq
            a_izq = hueco_der if hueco_izq != hueco_der else self._a_izquierda(izq, der)
            atras, giro = ESCAPE_BORDE_MS[min(len(self.bordes), len(ESCAPE_BORDE_MS) - 1)]
            self.bordes.append(self.reloj)
            self.intentos += 1
            self.en_borde = True
            g = -GIRO if a_izq else GIRO
            self.plan = [[atras, -RETROCESO, -RETROCESO], [giro, g, -g]]
        elif not (hueco_izq or hueco_der) and not self.plan:
            self.intentos = 0

        if not self.plan:
            avance = AVANCE_CAUTELA if self.bordes else AVANCE
            crudo = dist["central"]
            if (crudo is not None and crudo <= FRENTE_EMERGENCIA) or centro < FRENTE \
                    or (izq < LATERAL and der < LATERAL):
                if izq < LATERAL_BLOQUEADO and der < LATERAL_BLOQUEADO:
                    self.plan.append([RETROCESO_MS, -RETROCESO, -RETROCESO])
                self.plan.append([GIRO_MS, None, None])
            elif izq < LATERAL:
                self.plan = [[CURVA_MS, avance, CURVA]]  # curva a la derecha
            elif der < LATERAL:
                self.plan = [[CURVA_MS, CURVA, avance]]  # curva a la izquierda
            else:
                return avance, avance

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
