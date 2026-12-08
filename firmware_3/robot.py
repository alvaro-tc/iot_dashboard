# robot.py (firmware_3): bucle principal. Telemetria, ordenes del dashboard y limpieza
# aleatoria. main.py ya conecto (o no) el MQTT: aqui NUNCA se reconecta; quieto y sin
# servidor, se reinicia la placa.
import json, os, time, machine, network
from machine import Pin
import configuracion as cfg
from motores import Motores
from sensores import Sensores
from navegacion import Navegacion

REGISTRO = "registro.txt"  # sin USB, lo unico que queda: mpremote connect COM5 fs cat registro.txt
PREFIJO = "roomba/%s/" % cfg.ROBOT_ID
SIN_SUELO_MS = 3000  # los dos sensores sin suelo: levantado
REINICIO_SIN_SERVIDOR_MS = 15000
WIFI = network.WLAN(network.STA_IF)
# Maniobras del mapeo (apps/api/src/lidar/mapeo.ts), como firmware_beta: el backend ordena,
# el robot mueve las ruedas un tiempo y devuelve las ternas medidas en roomba/{id}/barrido.
GIROS = ("barrer", "calibrar_giro", "girar")  # sobre el eje
RECTAS = ("avanzar", "calibrar_avance")
MANIOBRA_MAXIMA_MS = 40000
MUESTRAS_POR_LOTE = 20
PARED_CALIBRACION_CM = 30  # calibrar_avance: 2 ternas seguidas con la pared a esto -> fin
PARED_AVANCE_CM = 10  # avanzar: igual, mas corto (el backend ya mide el hueco; caja de 70 cm)
PARED_LADO_CM = 6 if cfg.CAJA_DEMO else 12  # avanzar: un lado pegado -> fin


def registrar(texto):
    print("[f3]", texto)
    try:
        with open(REGISTRO, "a") as f:
            f.write("%d %s\n" % (time.ticks_ms() // 1000, texto))
    except Exception:
        pass


class _Red:
    # Va en lugar de cliente.sock. umqtt llama setblocking(True) = esperar PARA SIEMPRE (y lo
    # hace dentro de check_msg, antes de leer el resto, del PUBACK y del callback); aqui True
    # es "con limite t". Si vence, OSError y robot.py suelta el servidor.
    t = cfg.TIMEOUT_RED_QUIETO_S

    def __init__(self, tls, crudo):
        self.tls, self.crudo = tls, crudo

    def setblocking(self, b):
        self.crudo.settimeout(self.t if b else 0)

    def read(self, n):
        return self.tls.read(n)

    def write(self, *a):
        return self.tls.write(*a)

    def close(self):
        return self.tls.close()


class Robot:

    def __init__(self, cliente, wdt=None):
        self.c = cliente
        self.red = None
        crudo = getattr(cliente, "crudo", None)  # socket TCP bajo el TLS (main.py)
        if crudo:
            self.red = cliente.sock = _Red(cliente.sock, crudo)
            self.red.setblocking(True)  # el publish QoS 1 de main.py lo dejo sin limite
        self.wdt = wdt
        self.m = Motores()
        self.s = Sensores()
        self.n = Navegacion()
        self.led = Pin(cfg.PIN_LED, Pin.OUT, value=0)
        # Como la referencia: calibra al arrancar (465 ms, el WDT es de 5 s), asi el anticaidas,
        # el LED y la telemetria del suelo valen ya quieto. Se repite al empezar cada limpieza.
        self.error_ir = not self.m.calibrar()
        if self.error_ir:
            registrar("sensores de suelo inestables al arrancar")
        self.limpiando = False
        self.man = None  # maniobra del mapeo en curso
        self.barrido = self.lote = self.cerca = 0
        self.muestras = []
        self.inicio = self.dur = self.t_decision = self.t_sensor = self.t_tele = self.t_latido = 0
        self.sin_suelo = self.sin_servidor = None
        if cliente:
            cliente.set_callback(self.al_mensaje)

    def pub(self, topico, datos):
        if self.wdt:  # una vuelta puede llevar varios publish con su timeout cada uno
            self.wdt.feed()
        if self.c:
            try:
                self.c.publish((PREFIJO + topico).encode(), json.dumps(datos))
            except Exception as e:
                registrar("mqtt caido: %s" % e)
                self.c = None

    def latido(self):
        # El dashboard pinta el boton con esto; sin latido 6 s da la limpieza por parada.
        self.pub("lidar", {"estado": self.man or ("aleatoria" if self.limpiando else "inactivo"),
                           "firmware": cfg.VERSION_FIRMWARE})

    def al_mensaje(self, topico, msg):
        try:
            o = json.loads(msg)
            a = o.get("accion")
        except Exception:
            return
        if a == "aleatoria":
            self.empezar(o.get("minutos", 30))
        elif a == "parar":
            self.terminar("orden parar")
        elif a in GIROS or a in RECTAS or a == "limpiar":
            self.maniobra(a, o)

    def maniobra(self, a, o):
        try:
            # Giros a media potencia como firmware_beta (el backend manda pwmGiro 140 -> 127).
            pwm = max(0, min(cfg.PWM_MAXIMO // (2 if a in GIROS else 1), int(o.get("pwm", 150))))
            por_defecto = 4000 if a in RECTAS else 600 if a == "girar" else 8000 if a in GIROS else MANIOBRA_MAXIMA_MS
            ms = max(200, min(MANIOBRA_MAXIMA_MS, int(o.get("ms", por_defecto))))
            sentido = 1 if o.get("sentido", 1) >= 0 else -1
        except (TypeError, ValueError):
            return
        self.limpiando = False  # una orden del mapa manda sobre la limpieza aleatoria
        self.man = a
        self.inicio = self.t_decision = time.ticks_ms()
        self.dur = ms
        # Barrido nuevo: el backend usa (barrido, lote) para separar maniobras.
        self.barrido += 1
        self.lote = self.cerca = 0
        self.muestras = []
        self.sin_suelo = None
        if a == "limpiar":
            self.n.reiniciar()
            self.m.mover(0, 0)  # navegar() decide en la primera terna
        elif a in RECTAS:
            self.m.mover(pwm, pwm)
        else:
            self.m.mover(pwm * sentido, -pwm * sentido)
        self.latido()

    def enviar_lote(self, fin=False):
        if self.muestras or fin:
            self.pub("barrido", {"barrido": self.barrido, "lote": self.lote, "modo": self.man,
                                 "muestras": self.muestras, "fin": fin})
            self.lote += 1
            self.muestras = []

    def paso_maniobra(self, ahora):
        # Una terna completa. dt = el de su sensor del medio (la terna dura 3 pausas).
        d = self.s.d
        self.muestras.append([max(0, time.ticks_diff(ahora, self.inicio) - cfg.PAUSA_ENTRE_SENSORES_MS),
                              d["izquierdo"], d["central"], d["derecho"]])
        if len(self.muestras) >= MUESTRAS_POR_LOTE:
            self.enviar_lote()
        if self.man == "limpiar":
            return self.navegar(ahora)
        if self.man in RECTAS:
            c = d["central"]
            tope = PARED_AVANCE_CM if self.man == "avanzar" else PARED_CALIBRACION_CM
            self.cerca = self.cerca + 1 if c is not None and c <= tope else 0
            lados = [v for v in (d["izquierdo"], d["derecho"]) if v is not None]
            if self.cerca >= 2 or (self.man == "avanzar" and lados and min(lados) <= PARED_LADO_CM):
                self.terminar("pared")

    def empezar(self, minutos):
        try:
            minutos = max(1, min(120, int(minutos)))
        except (TypeError, ValueError):
            minutos = 30
        self.m.mover(0, 0)
        self.error_ir = not self.m.calibrar()
        if self.error_ir:
            registrar("sensores de suelo inestables: no limpio")
            return
        self.n.reiniciar()
        self.man = None
        self.limpiando = True
        self.inicio = self.t_decision = time.ticks_ms()
        self.dur = minutos * 60000
        self.sin_suelo = None
        registrar("limpieza %d min" % minutos)
        self.latido()

    def terminar(self, motivo):
        self.m.mover(0, 0)
        if self.man:
            self.enviar_lote(fin=True)  # el backend cierra el barrido con esto
            self.man = None
            self.latido()
        if self.limpiando:
            self.limpiando = False
            registrar("fin: " + motivo)
            self.latido()

    def navegar(self, ahora):
        if time.ticks_diff(ahora, self.inicio) >= self.dur:
            return self.terminar("tiempo cumplido")
        dt = time.ticks_diff(ahora, self.t_decision)
        self.t_decision = ahora
        hi, hd = self.m.hueco
        if hi and hd:
            if self.sin_suelo is None:
                self.sin_suelo = ahora
            if time.ticks_diff(ahora, self.sin_suelo) > SIN_SUELO_MS:
                return self.terminar("levantado")
        else:
            self.sin_suelo = None
        r = self.n.decidir(self.s.d, dt, hi, hd)
        if r is None:
            return self.terminar("no sale del borde")
        self.m.mover(r[0], r[1])

    def actualizar_led(self, ahora):
        # Fijo = en linea transmitiendo. Parpadeo = sin servidor: reconecta reiniciando (vuelta).
        self.led.value(1 if self.c else (ahora // 250) % 2)

    def vuelta(self):
        if self.wdt:
            self.wdt.feed()
        if self.c and not WIFI.isconnected():
            registrar("wifi perdido")
            self.c = None
        if self.c:
            try:
                if self.red:
                    self.red.t = cfg.TIMEOUT_RED_LIMPIANDO_S if self.limpiando or self.man else cfg.TIMEOUT_RED_QUIETO_S
                self.c.check_msg()
            except Exception as e:
                registrar("mqtt caido: %s" % e)
                self.c = None
        self.m.vigilar()
        ahora = time.ticks_ms()
        if self.man:
            # La maniobra la dirige el backend: sin el, no sigue. Recta con hueco delante: el
            # filtro de motores ya no la deja avanzar, se cierra (como firmware_beta). Los giros
            # sobre el eje siguen: girar en el sitio no acerca al borde.
            if not self.c:
                self.terminar("sin servidor")
            elif time.ticks_diff(ahora, self.inicio) >= self.dur:
                self.terminar("tiempo cumplido")
            elif self.man in RECTAS and (self.m.hueco[0] or self.m.hueco[1]):
                self.terminar("hueco")
        if time.ticks_diff(ahora, self.t_sensor) >= cfg.PAUSA_ENTRE_SENSORES_MS:
            self.t_sensor = ahora
            self.s.medir_uno()
            self.m.vigilar()
            if self.s.i == 0:  # terna completa
                if self.limpiando:
                    self.navegar(ahora)
                elif self.man:
                    self.paso_maniobra(ahora)
        if time.ticks_diff(ahora, self.t_tele) >= cfg.INTERVALO_MQTT_MS:
            self.t_tele = ahora
            v, p = self.s.bateria()
            self.m.bateria(v)
            self.pub("telemetria", {
                "robot_id": cfg.ROBOT_ID,
                "distancias_cm": dict(self.s.d),
                "bateria_v": v,
                "bateria_porcentaje": p,
                "motores": {"izquierda_pwm": self.m.izq, "derecha_pwm": self.m.der},
                "espnow": {"mensajes_recibidos": 0, "mensajes_invalidos": 0},  # sin mando
                "suelo": {"izquierdo": self.m.hueco[0], "derecho": self.m.hueco[1]},
            })
        self.actualizar_led(ahora)
        if (self.limpiando or self.man) and time.ticks_diff(ahora, self.t_latido) >= 2000:
            self.t_latido = ahora
            self.latido()
        if self.c or self.limpiando:  # limpiando sigue sola aunque no haya servidor
            self.sin_servidor = None
        elif self.sin_servidor is None:
            self.sin_servidor = ahora
        elif time.ticks_diff(ahora, self.sin_servidor) > REINICIO_SIN_SERVIDOR_MS:
            registrar("sin servidor: reinicio")
            self.m.mover(0, 0)
            machine.reset()


def main(cliente, wdt=None):
    try:
        if os.stat(REGISTRO)[6] > 8000:
            os.remove(REGISTRO)
    except OSError:
        pass
    if wdt:
        try:  # ya conectado: un cuelgue con ruedas en marcha dura 5 s, no 30
            wdt = machine.WDT(timeout=cfg.WDT_MARCHA_MS)
        except Exception as e:
            registrar("wdt sigue en 30 s: %s" % e)
    r = Robot(cliente, wdt)
    registrar("arranque %s causa %s servidor %s" % (cfg.VERSION_FIRMWARE, machine.reset_cause(), bool(cliente)))
    r.latido()
    while True:
        r.vuelta()
        time.sleep_ms(1)
