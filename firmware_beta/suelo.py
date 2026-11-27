# suelo.py  --  los dos TCRT5000 anticaidas
#
# Cada TCRT5000 mira al suelo: con suelo debajo el infrarrojo rebota, y sobre un escalon no
# vuelve nada. El modulo (con su LM393) da una salida digital DO que cambia de nivel en ese
# punto; el potenciometro azul del modulo fija el umbral. Ajustarlo con el robot sobre el suelo
# MAS oscuro de la casa: una alfombra negra refleja poco y puede parecer un hueco.
#
# Este modulo no mueve nada. Hace dos cosas:
#   - filtrar(): quita de una orden de ruedas el movimiento que lleva al hueco. Lo aplica
#     ControlMotores a TODAS las ordenes (mando ESP-NOW, maniobras del lidar, navegacion), asi
#     que ningun camino puede tirar el robot por la escalera.
#   - huecos(): las posiciones de los sensores que ven hueco, para que la navegacion autonoma
#     de firmware_beta planee como escapar.
#
# Las posiciones vienen del dashboard (configuracion retenida, `sensoresSuelo`) y valen para
# cualquier chasis: un sensor con x > 0 esta delante (prohibe avanzar), uno con x < 0 esta
# detras (prohibe retroceder). Hasta que llega la configuracion se usan las de configuracion.py.
#
# Es el mismo archivo en firmware/ y firmware_beta/. Se prueba en el PC:  python3 suelo.py

import configuracion as cfg


class SensoresSuelo:

    def __init__(self, pines=None):
        # `pines` solo para la prueba en el PC: {nombre: objeto con value()}.
        if pines is None:
            from machine import Pin
            # PULL_UP donde existe (pines < 34): sin modulo, el pin lee 1 = hueco. Los 34-39
            # no lo tienen y dependen del pull-up del propio modulo (ver SENSORES_SUELO).
            pines = {
                nombre: Pin(pin, Pin.IN, Pin.PULL_UP) if pin < 34 else Pin(pin, Pin.IN)
                for nombre, pin in cfg.SENSORES_SUELO
            }
        self.pines = pines
        self.posiciones = {nombre: tuple(p) for nombre, p in cfg.POSICION_SUELO.items()}
        self.seguidas = {nombre: 0 for nombre in pines}
        self.vacio = {nombre: False for nombre in pines}
        # Nivel de DO que significa "hueco", por sensor. Lo aprende calibrar(); hasta entonces
        # el de configuracion.py.
        self.nivel_hueco = {nombre: cfg.SUELO_NIVEL_HUECO for nombre in pines}

    def calibrar(self, muestras=31, minimo=26, pausa=None):
        # Como el sketch de referencia: con el robot SOBRE EL SUELO, cada sensor aprende su
        # nivel normal, y hueco es el contrario. Asi da igual si el modulo es activo a 0 o a 1
        # (con el nivel fijo al reves, el robot no veia nunca un escalon). Devuelve False si
        # alguna senal baila: mejor no limpiar que limpiar sin anticaidas.
        if pausa is None:
            import time
            pausa = lambda: time.sleep_ms(15)
        altos = {nombre: 0 for nombre in self.pines}
        for _ in range(muestras):
            for nombre, pin in self.pines.items():
                altos[nombre] += pin.value()
            pausa()
        ok = True
        for nombre, n in altos.items():
            normal = 1 if n * 2 >= muestras else 0
            self.nivel_hueco[nombre] = 1 - normal
            estable = max(n, muestras - n)
            print("[suelo]", nombre, "suelo =", normal, "estable", estable, "/", muestras)
            ok = ok and estable >= minimo
        self.seguidas = {nombre: 0 for nombre in self.pines}
        self.vacio = {nombre: False for nombre in self.pines}
        return ok

    def estado(self):
        # Para la telemetria: True = ese sensor ve hueco.
        return dict(self.vacio)

    def actualizar(self):
        # Hueco = SUELO_LECTURAS lecturas seguidas sin reflejo: una mota de polvo o una junta
        # oscura entre baldosas no puede frenar el robot. Leer un pin cuesta microsegundos, asi
        # que se lee en cada vuelta del bucle.
        for nombre, pin in self.pines.items():
            if pin.value() == self.nivel_hueco[nombre]:
                self.seguidas[nombre] += 1
            else:
                self.seguidas[nombre] = 0
            self.vacio[nombre] = self.seguidas[nombre] >= cfg.SUELO_LECTURAS

    def aplicar_config(self, posiciones):
        # Lo que manda el backend: {"izquierdo": {"x": 14, "y": -9}, ...}. Una entrada
        # malformada se ignora y se queda la anterior: mejor una posicion vieja que ninguna.
        for nombre, p in (posiciones or {}).items():
            if nombre not in self.posiciones:
                continue
            try:
                x, y = float(p["x"]), float(p["y"])
            except (KeyError, TypeError, ValueError):
                print("[suelo] posicion ilegible para", nombre)
                continue
            if x != 0:
                self.posiciones[nombre] = (x, y)

    def huecos(self):
        return [self.posiciones[n] for n, vacio in self.vacio.items() if vacio]

    def filtrar(self, izquierda, derecha):
        # Una orden de ruedas es avance (la media) mas giro (la mitad de la diferencia). Si el
        # avance va hacia un hueco se quita y se deja el giro: el robot puede seguir girando
        # sobre su eje para apartarse, que es justo lo que hace falta para salir.
        avance = (izquierda + derecha) / 2
        for x, _ in self.huecos():
            if (x > 0 and avance > 0) or (x < 0 and avance < 0):
                return int(izquierda - avance), int(derecha - avance)
        return int(izquierda), int(derecha)


def demo():
    class PinFalso:
        def __init__(self):
            self.nivel = 1 - cfg.SUELO_NIVEL_HUECO

        def value(self):
            return self.nivel

    pi, pd = PinFalso(), PinFalso()
    s = SensoresSuelo({"izquierdo": pi, "derecho": pd})

    # Con suelo: la orden pasa tal cual.
    s.actualizar()
    assert s.filtrar(150, 150) == (150, 150)

    # Una lectura suelta de hueco no frena (rebote, junta oscura).
    pi.nivel = cfg.SUELO_NIVEL_HUECO
    s.actualizar()
    assert s.filtrar(150, 150) == (150, 150), "una sola lectura no es un hueco"

    # Seguida, si: no se avanza, se puede retroceder y se puede girar en el sitio.
    for _ in range(cfg.SUELO_LECTURAS):
        s.actualizar()
    assert s.filtrar(150, 150) == (0, 0)
    assert s.filtrar(-150, -150) == (-150, -150)
    assert s.filtrar(-120, 120) == (-120, 120)
    # Avanzar girando: se queda solo el giro.
    assert s.filtrar(200, 100) == (50, -50)
    assert s.huecos() == [cfg.POSICION_SUELO["izquierdo"]]

    # Sensor montado DETRAS (otro chasis): entonces lo prohibido es retroceder.
    s.aplicar_config({"izquierdo": {"x": -12, "y": -8}, "derecho": {"x": 14, "y": 9}})
    assert s.filtrar(150, 150) == (150, 150)
    assert s.filtrar(-150, -150) == (0, 0)

    # Basura del backend: se ignora y se queda la posicion anterior.
    s.aplicar_config({"izquierdo": {"x": "?"}, "derecho": None, "otro": {"x": 1, "y": 1}})
    assert s.posiciones["izquierdo"] == (-12.0, -8.0)
    # x = 0 tampoco: en el eje no se sabe hacia donde escapar.
    s.aplicar_config({"izquierdo": {"x": 0, "y": 5}})
    assert s.posiciones["izquierdo"] == (-12.0, -8.0)

    # Vuelve el suelo: se libera.
    pi.nivel = 1 - cfg.SUELO_NIVEL_HUECO
    s.actualizar()
    assert s.filtrar(-150, -150) == (-150, -150)

    # Calibrar con un modulo al reves (0 = hueco): aprende el nivel y detecta el hueco igual.
    pi.nivel = pd.nivel = 1
    assert s.calibrar(pausa=lambda: None)
    assert s.nivel_hueco == {"izquierdo": 0, "derecho": 0}
    pi.nivel = 0
    for _ in range(cfg.SUELO_LECTURAS):
        s.actualizar()
    assert s.estado() == {"izquierdo": True, "derecho": False}
    print("ok: los sensores de suelo filtran lo que deben")


if __name__ == "__main__":
    demo()
