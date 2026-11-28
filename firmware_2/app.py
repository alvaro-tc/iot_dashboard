# app.py (firmware_2)  --  el firmware clasico + limpieza aleatoria con anticaidas (lo arranca main.py)
#
# Lo mismo que firmware/: mando ESP-NOW (control manual, se para si deja de llegar) y la misma
# telemetria (distancias, bateria, motores, contadores del mando), mas el estado del suelo. Y de
# firmware_beta, solo la limpieza aleatoria: sin lidar, sin barridos, sin calibraciones. Del
# dashboard (topico `comando`) obedece dos ordenes:
#   {"accion": "aleatoria", "minutos": N}  -> limpiar N minutos esquivando obstaculos y escalones
#   {"accion": "parar"}                     -> parar
# Una orden del mando durante la limpieza la corta: manda el que esta delante del robot.
# La evasion la decide el robot (navegacion.py) y el anticaidas va en dos capas:
#   - suelo.filtrar() dentro de ControlMotores: NINGUNA orden de ruedas puede avanzar hacia un
#     hueco, aunque la navegacion se equivoque (se vigila en cada vuelta del bucle).
#   - NavegacionAleatoria: con hueco delante retrocede y gira hacia el lado contrario.
# Publica la telemetria de siempre (con el estado del suelo) y su estado en `lidar`, que es lo
# que el dashboard usa para saber si la limpieza esta en marcha (apps/api/src/limpieza.ts).
#
# Para flashear:  mpremote connect COM5 fs cp firmware_2/*.py : + reset

import json
import time

import machine

import configuracion as cfg
from motores import ControlMotores
from sensores import LecturaSensores
from comunicacion_mqtt import ClienteMQTT
from suelo import SensoresSuelo
from navegacion import NavegacionAleatoria
from radio_espnow import ReceptorESPNow

# Diario en el flash: sin cable USB es la unica forma de saber despues que paso. Se lee con:
#   mpremote connect COM5 fs cat registro.txt
REGISTRO = "registro.txt"
LINEAS_REGISTRO = 60

VERSION_FIRMWARE = cfg.VERSION_FIRMWARE + "-f2"

TOPIC_COMANDO = "roomba/{0}/comando".format(cfg.ROBOT_ID).encode()
TOPIC_LIDAR = "roomba/{0}/lidar".format(cfg.ROBOT_ID).encode()

# Cada cuanto se decide la navegacion (la terna de ultrasonidos tarda ~110 ms de todas formas).
INTERVALO_MUESTRA_MS = 50
# Sin suelo bajo NINGUN sensor durante esto: lo han levantado o esta atrapado sobre un hueco.
SIN_SUELO_PARA_MS = 3000
# Quieto y sin servidor durante esto: reinicio para reconectar (ver main.py).
REINICIO_SIN_SERVIDOR_MS = 15000


def registrar(texto):
    print("[registro]", texto)
    try:
        try:
            with open(REGISTRO) as f:
                lineas = f.read().split(chr(10))[-(LINEAS_REGISTRO - 1):]
        except OSError:
            lineas = []
        lineas.append("t=%ds %s" % (time.ticks_ms() // 1000, texto))
        with open(REGISTRO, "w") as f:
            f.write(chr(10).join(lineas))
    except Exception:
        pass  # el diario nunca puede tumbar el robot


class Robot:

    def __init__(self, mqtt=None):
        self.motores = ControlMotores()
        self.motores.detener()
        self.suelo = SensoresSuelo()
        self.motores.suelo = self.suelo  # anticaidas en TODAS las ordenes de ruedas
        self.sensores = LecturaSensores()
        self.navegacion = NavegacionAleatoria()
        # Mando ESP-NOW, como el firmware clasico. Va despues del WiFi (main.py ya lo conecto).
        self.radio = ReceptorESPNow(self.motores)
        self.mqtt = mqtt or ClienteMQTT()
        self.mqtt.al_mensaje = self._al_recibir
        self.mqtt.al_config = lambda datos: self.suelo.aplicar_config(datos.get("sensoresSuelo"))

        self.limpiando = False
        self.inicio_ms = 0
        self.duracion_ms = 0
        self.ultima_muestra_ms = 0
        self.ultimo_sensor_ms = 0
        self.sin_suelo_desde = None
        self.voltaje = 0.0
        self.porcentaje = 0

    # ---------------- MQTT ----------------

    def conectar_mqtt(self):
        # main.py ya conecto y se suscribio (config y comandos) antes de cargar esto: aqui no se
        # hace nada que espere respuesta del broker, porque sin RAM para el TLS se colgaria.
        for datos in getattr(self.mqtt, "pendientes", ()):
            self.mqtt.al_config(datos)
        self.mqtt.pendientes = []
        self.publicar_estado()

    def _al_recibir(self, topico, mensaje):
        if topico != TOPIC_COMANDO:
            return
        try:
            orden = json.loads(mensaje.decode())
        except (ValueError, UnicodeError):
            print("[f2] comando ilegible")
            return
        accion = orden.get("accion")
        if accion == "aleatoria":
            registrar("orden aleatoria")
            self.empezar(orden.get("minutos", 30))
        elif accion == "parar":
            self.terminar()
        else:
            # Este firmware no hace lidar: cualquier otra orden se ignora (y el robot no se mueve).
            print("[f2] accion no soportada:", accion)

    def publicar(self, topico, datos):
        if not self.mqtt.conectado or self.mqtt.cliente is None:
            return
        try:
            self.mqtt.cliente.publish(topico, json.dumps(datos))
        except Exception as error:
            print("[f2] error publicando:", error)
            self.mqtt.desconectar()

    def publicar_estado(self, progreso=None):
        self.publicar(TOPIC_LIDAR, {
            "estado": "aleatoria" if self.limpiando else "inactivo",
            "progreso": progreso,
            "firmware": VERSION_FIRMWARE,
            "bateria_porcentaje": self.porcentaje,
        })

    # ---------------- Limpieza ----------------

    def empezar(self, minutos):
        try:
            minutos = max(1, min(120, int(minutos)))
        except (TypeError, ValueError):
            minutos = 30
        # Al pulsar el boton el robot esta en el suelo: se aprende el nivel normal de cada
        # TCRT5000. Si la senal baila, no se arranca: mejor no limpiar que limpiar sin anticaidas.
        self.motores.detener()
        if not self.suelo.calibrar():
            registrar("sensores de suelo inestables: no se limpia")
            self.publicar_estado()
            return
        self.navegacion.reiniciar()
        self.limpiando = True
        self.inicio_ms = time.ticks_ms()
        self.duracion_ms = minutos * 60000
        self.ultima_muestra_ms = self.inicio_ms
        self.sin_suelo_desde = None
        print("[f2] limpieza aleatoria", minutos, "min")
        self.publicar_estado(0.0)

    def terminar(self, motivo=None, detener=True):
        if not self.limpiando:
            return
        registrar("fin de la limpieza" + (": " + motivo if motivo else ""))
        if detener:
            self.motores.detener()
        self.limpiando = False
        self.publicar_estado()

    def _sin_suelo(self, ahora):
        if len(self.suelo.huecos()) < len(self.suelo.posiciones):
            self.sin_suelo_desde = None
            return False
        if self.sin_suelo_desde is None:
            self.sin_suelo_desde = ahora
        return time.ticks_diff(ahora, self.sin_suelo_desde) > SIN_SUELO_PARA_MS

    def muestrear(self):
        # Los tres ultrasonidos con silencio entre ellos (si no, cada uno oye el eco del anterior).
        # La terna bloquea hasta ~110 ms: entre sensor y sensor se vigila el suelo.
        for i in range(len(cfg.SENSORES)):
            if i:
                time.sleep_ms(cfg.PAUSA_ENTRE_SENSORES_MS)
                self.motores.vigilar_suelo()
            self.sensores.actualizar_un_sensor()
        return self.sensores.obtener_distancias()

    def paso(self):
        ahora = time.ticks_ms()
        if not self.limpiando:
            # Quieto: un sensor cada PAUSA_ENTRE_SENSORES_MS, para la telemetria. Sin esa pausa se
            # disparaban sin descanso y el sensor ignoraba el disparo (lecturas vacias).
            if time.ticks_diff(ahora, self.ultimo_sensor_ms) >= cfg.PAUSA_ENTRE_SENSORES_MS:
                self.ultimo_sensor_ms = ahora
                self.sensores.actualizar_un_sensor()
            return
        if time.ticks_diff(ahora, self.inicio_ms) >= self.duracion_ms:
            self.terminar("tiempo cumplido")
            return
        if time.ticks_diff(ahora, self.ultima_muestra_ms) < INTERVALO_MUESTRA_MS:
            return
        # Tiempo real desde la decision anterior: las maniobras van temporizadas.
        dt = time.ticks_diff(ahora, self.ultima_muestra_ms)
        self.ultima_muestra_ms = ahora
        distancias = self.muestrear()
        if self._sin_suelo(ahora):
            self.terminar("sin suelo en ningun sensor (levantado o atrapado)")
            return
        ruedas = self.navegacion.decidir(distancias, dt, self.suelo.huecos())
        if ruedas is None:
            self.terminar("no pudo salir del borde")
            return
        self.motores.establecer_velocidades(*ruedas)


def main(mqtt=None):
    print("[f2] limpieza aleatoria", VERSION_FIRMWARE)
    robot = Robot(mqtt)
    voltaje, porcentaje = robot.sensores.leer_bateria()
    registrar("arranque %s, causa %s, bateria %.2f V (%d%%)" % (
        VERSION_FIRMWARE, machine.reset_cause(), voltaje, porcentaje))

    if robot.mqtt.conectado:
        try:
            robot.conectar_mqtt()
            registrar("servidor conectado")
        except Exception as error:
            robot.mqtt.desconectar()
            registrar("servidor perdido al suscribir: %s" % error)
    else:
        # main.py no pudo conectar (el hotspot aun no estaba, p. ej.). NO se reintenta aqui: con
        # el firmware cargado el TLS se cuelga para siempre. El bucle reinicia a los 15 s.
        registrar("sin servidor al arrancar: reinicio en %d s" % (REINICIO_SIN_SERVIDOR_MS // 1000))

    ultima_telemetria = time.ticks_ms()
    ultimo_estado = time.ticks_ms()
    sin_servidor_desde = None

    while True:
        # Ordenes del mando ESP-NOW. Una orden nueva corta la limpieza (sin parar las ruedas: ya
        # llevan la orden del mando). Fuera de la limpieza, sin ordenes recientes se para, como
        # en el clasico.
        recibidos = robot.radio.mensajes_recibidos
        robot.radio.revisar_mensajes()
        if robot.limpiando and robot.radio.mensajes_recibidos != recibidos:
            robot.terminar("orden del mando", detener=False)
        if not robot.limpiando:
            robot.radio.revisar_seguridad()

        robot.mqtt.revisar()
        # Anticaidas en cada vuelta: una orden de avanzar sigue en marcha hasta la siguiente.
        robot.motores.vigilar_suelo()
        robot.paso()

        ahora = time.ticks_ms()

        if time.ticks_diff(ahora, ultima_telemetria) >= cfg.INTERVALO_MQTT_MS:
            ultima_telemetria = ahora
            robot.voltaje, robot.porcentaje = robot.sensores.leer_bateria()
            robot.publicar(cfg.TOPIC_TELEMETRIA, {
                "robot_id": cfg.ROBOT_ID,
                "distancias_cm": robot.sensores.obtener_distancias(),
                "bateria_v": robot.voltaje,
                "bateria_porcentaje": robot.porcentaje,
                "motores": robot.motores.obtener_estado(),
                "espnow": robot.radio.obtener_estado(),
                "suelo": robot.suelo.estado(),
            })

        # Latido: el dashboard da la limpieza por parada si deja de llegar 6 s.
        if time.ticks_diff(ahora, ultimo_estado) >= 2000:
            ultimo_estado = ahora
            progreso = None
            if robot.limpiando:
                progreso = time.ticks_diff(ahora, robot.inicio_ms) / robot.duracion_ms
            robot.publicar_estado(progreso)

        if robot.mqtt.conectado:
            sin_servidor_desde = None
        else:
            # Limpiando sigue sola (es autonoma). Quieto, se reinicia para reconectar: en caliente
            # no queda RAM del sistema para el TLS y connect() se colgaria (ver main.py).
            if sin_servidor_desde is None:
                sin_servidor_desde = ahora
            if not robot.limpiando and time.ticks_diff(ahora, sin_servidor_desde) > REINICIO_SIN_SERVIDOR_MS:
                registrar("sin servidor: reinicio para reconectar")
                robot.motores.detener()
                machine.reset()

        time.sleep_ms(1)
