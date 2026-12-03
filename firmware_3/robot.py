# robot.py (firmware_3): bucle principal. Telemetria, ordenes del dashboard y limpieza
# aleatoria. main.py ya conecto (o no) el MQTT: aqui NUNCA se reconecta; quieto y sin
# servidor, se reinicia la placa.
import json, os, time, machine
import configuracion as cfg
from motores import Motores
from sensores import Sensores
from navegacion import Navegacion

REGISTRO = "registro.txt"  # sin USB, lo unico que queda: mpremote connect COM5 fs cat registro.txt
PREFIJO = "roomba/%s/" % cfg.ROBOT_ID
SIN_SUELO_MS = 3000  # los dos sensores sin suelo: levantado
REINICIO_SIN_SERVIDOR_MS = 15000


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
        self.limpiando = False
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
        self.pub("lidar", {"estado": "aleatoria" if self.limpiando else "inactivo",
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

    def empezar(self, minutos):
        try:
            minutos = max(1, min(120, int(minutos)))
        except (TypeError, ValueError):
            minutos = 30
        self.m.mover(0, 0)
        if not self.m.calibrar():
            registrar("sensores de suelo inestables: no limpio")
            return
        self.n.reiniciar()
        self.limpiando = True
        self.inicio = self.t_decision = time.ticks_ms()
        self.dur = minutos * 60000
        self.sin_suelo = None
        registrar("limpieza %d min" % minutos)
        self.latido()

    def terminar(self, motivo):
        self.m.mover(0, 0)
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

    def vuelta(self):
        if self.wdt:
            self.wdt.feed()
        if self.c:
            try:
                if self.red:
                    self.red.t = cfg.TIMEOUT_RED_LIMPIANDO_S if self.limpiando else cfg.TIMEOUT_RED_QUIETO_S
                self.c.check_msg()
            except Exception as e:
                registrar("mqtt caido: %s" % e)
                self.c = None
        self.m.vigilar()
        ahora = time.ticks_ms()
        if time.ticks_diff(ahora, self.t_sensor) >= cfg.PAUSA_ENTRE_SENSORES_MS:
            self.t_sensor = ahora
            self.s.medir_uno()
            self.m.vigilar()
            if self.limpiando and self.s.i == 0:  # terna completa
                self.navegar(ahora)
        if time.ticks_diff(ahora, self.t_tele) >= cfg.INTERVALO_MQTT_MS:
            self.t_tele = ahora
            v, p = self.s.bateria()
            self.pub("telemetria", {
                "robot_id": cfg.ROBOT_ID,
                "distancias_cm": dict(self.s.d),
                "bateria_v": v,
                "bateria_porcentaje": p,
                "motores": {"izquierda_pwm": self.m.izq, "derecha_pwm": self.m.der},
                "espnow": {"mensajes_recibidos": 0, "mensajes_invalidos": 0},  # sin mando
                "suelo": {"izquierdo": self.m.hueco[0], "derecho": self.m.hueco[1]},
            })
        if self.limpiando and time.ticks_diff(ahora, self.t_latido) >= 2000:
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
