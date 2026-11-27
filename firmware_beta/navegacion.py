# navegacion.py  --  evasion de obstaculos para la limpieza del modo lidar
#
# El firmware clasico NO decide nada: obedece al mando ESP-NOW. Aqui el robot va solo, asi que
# la maquina de estados de evasion tiene que vivir en el robot y no en el servidor: una orden
# que llega tarde por la red no puede ser lo que evite el golpe.
#
# Es la MISMA maquina que `decidir()` en packages/shared/src/simulacion.ts. Si se cambia una
# hay que cambiar la otra: es la duplicacion deliberada del proyecto (MicroPython no importa
# TypeScript), y es la que permite probar el comportamiento en el PC antes de subirlo.
#
#   camino libre          -> avanzar (mas despacio bajo precaucion)
#   central bloqueado     -> girar hacia el lado con mas espacio
#   un lado bloqueado     -> girar al contrario
#   los tres bloqueados   -> retroceder y despues girar
#
# Por encima de todo eso va el ANTICAIDAS (los TCRT5000, ver suelo.py): con un hueco en el suelo
# se ejecuta un escape entero (alejarse del borde y girar hacia el otro lado) antes de volver a
# mirar los ultrasonidos, que no ven escalones: con el camino libre volverian a avanzar al hueco.
# Esta capa NO tiene equivalente en simulacion.ts: el robot simulado no tiene suelo del que
# caerse, asi que la maquina de evasion de arriba sigue siendo la misma en los dos lados.

import configuracion as cfg

# Los mismos umbrales que packages/shared/src/robot.ts (DIST_EVASION_CM, DIST_PRECAUCION_CM).
DIST_EVASION_CM = 15
DIST_PRECAUCION_CM = 30

# Lo que dura un retroceso cuando no hay salida por delante.
RETROCESO_MS = 900

# Si lleva mas de esto girando sin despejar, esta en una esquina: toca retroceder.
GIRO_ATASCADO_MS = 3500

# Muy lejos: un eco que no vuelve no es un obstaculo, es sitio libre.
LEJOS = 10000

# Escape de un hueco: cuanto se aleja del borde y cuanto gira despues. ~0.7 s a velocidad de
# limpieza son ~12 cm, bastante para que la rueda loca no quede en el filo. GIRO_SUELO_MS son
# ~90 grados a 90 grados/s; con hueco en los dos sensores se gira el doble (media vuelta).
# Calibrar en el robot: si al girar un sensor vuelve a ver el hueco, subir ALEJARSE_SUELO_MS.
ALEJARSE_SUELO_MS = 700
GIRO_SUELO_MS = 1000


class Navegacion:

    def __init__(self):
        self.reiniciar(cfg.PWM_MAXIMO * 7 // 10)

    def reiniciar(self, velocidad_base):
        self.base = max(60, min(cfg.PWM_MAXIMO, int(velocidad_base)))
        self.maniobra_ms = 0
        self.girando = None
        self.ms_girando = 0
        # Pasos pendientes del escape de un hueco: [ms que quedan, pwm izq, pwm der].
        self.escape = []

    def _plan_escape(self, huecos):
        # Alejarse en el sentido contrario al sensor (x > 0 esta delante: hacia atras) y girar
        # hacia el lado contrario (el signo de y; y < 0 es la izquierda). Si los dos estan en
        # el mismo lado del eje o se anulan, media vuelta.
        delante = [y for x, y in huecos if x > 0]
        lados = delante or [y for _, y in huecos]
        sentido = -1 if delante else 1
        lado = sum(lados)
        giro = self.base * 8 // 10
        giro_ms = GIRO_SUELO_MS if lado else 2 * GIRO_SUELO_MS
        rueda = giro if lado <= 0 else -giro  # hueco a la izquierda: girar a la derecha
        return [
            [ALEJARSE_SUELO_MS, sentido * self.base, sentido * self.base],
            [giro_ms, rueda, -rueda],
        ]

    def decidir(self, distancias, dt_ms, huecos=()):
        # Anticaidas primero. El plan se hace una vez y se completa: al empezar a alejarse el
        # sensor todavia ve el hueco, y replanificar ahi lo dejaria temblando en el borde.
        if huecos and not self.escape:
            self.escape = self._plan_escape(huecos)
            self.maniobra_ms = 0
            self.girando = None
            self.ms_girando = 0
        if self.escape:
            paso = self.escape[0]
            paso[0] -= dt_ms
            if paso[0] <= 0:
                self.escape.pop(0)
            return (paso[1], paso[2])

        # El retroceso se completa entero: interrumpirlo deja al robot pegado al obstaculo.
        if self.maniobra_ms > 0:
            self.maniobra_ms -= dt_ms
            return (-self.base, -self.base)

        izq = distancias.get("izquierdo")
        centro = distancias.get("central")
        der = distancias.get("derecho")
        izq = LEJOS if izq is None else izq
        centro = LEJOS if centro is None else centro
        der = LEJOS if der is None else der

        giro = self.base * 8 // 10

        # Camino libre: se cancela el giro en curso y se avanza.
        if izq > DIST_EVASION_CM and centro > DIST_EVASION_CM and der > DIST_EVASION_CM:
            self.girando = None
            self.ms_girando = 0
            cerca = min(izq, centro, der) <= DIST_PRECAUCION_CM
            velocidad = self.base // 2 if cerca else self.base
            return (velocidad, velocidad)

        # Los tres bloqueados: no hay por donde salir hacia adelante.
        if izq <= DIST_EVASION_CM and centro <= DIST_EVASION_CM and der <= DIST_EVASION_CM:
            self.maniobra_ms = RETROCESO_MS
            self.girando = None
            self.ms_girando = 0
            return (-self.base, -self.base)

        # Girando demasiado tiempo sin despejar: esquina. Retroceder y volver a empezar.
        if self.girando is not None:
            self.ms_girando += dt_ms
            if self.ms_girando > GIRO_ATASCADO_MS:
                self.maniobra_ms = RETROCESO_MS
                self.girando = None
                self.ms_girando = 0
                return (-self.base, -self.base)
        else:
            # El sentido se fija al empezar el giro y NO se reevalua en cada muestra: si no, el
            # robot oscila entre los dos lados delante de una pata de mesa y no sale nunca.
            if centro <= DIST_EVASION_CM:
                self.girando = "izquierda" if izq > der else "derecha"
            elif izq <= DIST_EVASION_CM:
                self.girando = "derecha"
            else:
                self.girando = "izquierda"
            self.ms_girando = 0

        if self.girando == "izquierda":
            return (-giro, giro)
        return (giro, -giro)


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


def demo():
    # Sin hardware: solo la maquina de estados. Vale en el PC con python3.
    nav = Navegacion()
    nav.reiniciar(180)

    # Libre: avanza a tope y las dos ruedas igual (va recto).
    izq, der = nav.decidir({"izquierdo": 90, "central": 120, "derecho": 80}, 50)
    assert izq == der == 180, (izq, der)

    # Precaucion: mismo sentido pero mas despacio.
    izq, der = nav.decidir({"izquierdo": 90, "central": 25, "derecho": 80}, 50)
    assert izq == der == 90, (izq, der)

    # Central bloqueado con mas sitio a la izquierda: gira a la izquierda (ruedas opuestas).
    izq, der = nav.decidir({"izquierdo": 90, "central": 10, "derecho": 20}, 50)
    assert izq < 0 < der, (izq, der)

    # Y mantiene el sentido mientras siga bloqueado, aunque las lecturas bailen.
    izq2, der2 = nav.decidir({"izquierdo": 18, "central": 9, "derecho": 95}, 50)
    assert (izq2 < 0) == (izq < 0), "el sentido del giro no debe cambiar a media maniobra"

    # Los tres pegados: retrocede, y el retroceso se completa.
    nav.reiniciar(180)
    izq, der = nav.decidir({"izquierdo": 8, "central": 7, "derecho": 9}, 50)
    assert izq == der == -180, (izq, der)
    izq, der = nav.decidir({"izquierdo": 200, "central": 200, "derecho": 200}, 50)
    assert izq == der == -180, "el retroceso no se interrumpe aunque se despeje"

    # Sin eco no es obstaculo: es sitio libre.
    nav.reiniciar(180)
    izq, der = nav.decidir({"izquierdo": None, "central": None, "derecho": None}, 50)
    assert izq == der == 180, (izq, der)

    # Hueco delante a la izquierda: se aleja hacia atras y gira a la DERECHA, aunque los
    # ultrasonidos digan que el camino esta libre (no ven escalones).
    libre = {"izquierdo": 200, "central": 200, "derecho": 200}
    nav.reiniciar(180)
    izq, der = nav.decidir(libre, 50, [(14, -9)])
    assert izq == der == -180, (izq, der)
    # El escape se completa aunque el hueco desaparezca de los sensores.
    for _ in range(ALEJARSE_SUELO_MS // 50 - 1):
        assert nav.decidir(libre, 50) == (-180, -180)
    izq, der = nav.decidir(libre, 50)
    assert izq > 0 > der, ("debe girar a la derecha", izq, der)
    for _ in range(GIRO_SUELO_MS // 50):
        nav.decidir(libre, 50)
    assert nav.decidir(libre, 50) == (180, 180), "terminado el escape, vuelve a avanzar"

    # Hueco a la derecha: gira a la izquierda.
    nav.reiniciar(180)
    nav.decidir(libre, ALEJARSE_SUELO_MS, [(14, 9)])
    izq, der = nav.decidir(libre, 50)
    assert izq < 0 < der, (izq, der)

    # Hueco en los dos: media vuelta (el giro dura el doble).
    nav.reiniciar(180)
    nav.decidir(libre, ALEJARSE_SUELO_MS, [(14, -9), (14, 9)])
    assert nav.escape[0][0] == 2 * GIRO_SUELO_MS

    # Sensor montado detras: se aleja hacia DELANTE.
    nav.reiniciar(180)
    assert nav.decidir(libre, 50, [(-12, 8)]) == (180, 180)

    print("ok: la maquina de evasion se comporta")


if __name__ == "__main__":
    demo()
    demo_aleatoria()
