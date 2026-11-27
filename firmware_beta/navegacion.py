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
