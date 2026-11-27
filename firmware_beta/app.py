# app.py (firmware_beta)  --  modo lidar (lo arranca main.py, ver alli por que): sonar giratorio y limpieza autonoma
#
# Firmware completo e independiente: se flashea esta carpeta entera y arranca siempre en modo
# lidar, sin reinicios por software. Para volver al clasico se flashea la carpeta firmware/.
#
# QUE HACE DISTINTO AL FIRMWARE CLASICO
#   - No hay mando ESP-NOW. Las ordenes llegan por MQTT, del dashboard (topico `comando`).
#   - El robot se mueve SOLO: gira sobre su eje para barrer la habitacion, o limpia esquivando
#     obstaculos con su propia maquina de estados (navegacion.py).
#   - Ademas de la telemetria de siempre, sube LOTES DE MUESTRAS del sonar (topico `barrido`):
#     milisegundos desde el inicio de la maniobra y las tres distancias.
#
# POR QUE EL FIRMWARE NO CALCULA NADA
# El ESP32 manda tiempo, no angulo: no hay encoders, asi que el angulo se deduce de los
# grados/segundo medidos en la calibracion, y eso lo hace el backend. Igual con el encaje del
# barrido contra la sala y la rejilla de ocupacion. Asi la cinematica y el mapeo viven en un
# solo sitio (packages/shared/src/lidar.ts), se pueden corregir sin reflashear el robot y se
# prueban en el PC. El firmware solo obedece y mide.
#
# motores, sensores, suelo, wifi, mqtt y configuracion son copias de los de firmware/: si cambias
# pines, divisor de bateria o credenciales en uno, cambialo tambien en el otro.

import gc
import json
import time

import machine

import configuracion as cfg
from motores import ControlMotores
from sensores import LecturaSensores
from conexion_wifi import conectar_wifi
from comunicacion_mqtt import ClienteMQTT
from suelo import SensoresSuelo
from navegacion import Navegacion, NavegacionAleatoria

# Diario en el flash del robot. Sin cable USB no hay consola, y es la unica forma de saber
# despues que paso con pilas: cuantas veces arranco (un reinicio en bucle es falta de
# corriente), con que bateria, si conecto y por que paro. Se lee con:
#   mpremote connect COM5 fs cat registro.txt
# Solo eventos (no cada vuelta) y las ultimas lineas: el flash se gasta con las escrituras.
REGISTRO = "registro.txt"
LINEAS_REGISTRO = 60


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

VERSION_FIRMWARE = cfg.VERSION_FIRMWARE + "-beta"

TOPIC_COMANDO = "roomba/{0}/comando".format(cfg.ROBOT_ID).encode()
TOPIC_BARRIDO = "roomba/{0}/barrido".format(cfg.ROBOT_ID).encode()
TOPIC_LIDAR = "roomba/{0}/lidar".format(cfg.ROBOT_ID).encode()

# Cada cuanto se toma una muestra de los tres sensores durante una maniobra. A 60 grados/s,
# 50 ms son 3 grados por muestra: bastante mas fino que el haz del HC-SR04 (unos 22 grados),
# asi que no se pierde nada por muestrear mas despacio y el bucle respira.
INTERVALO_MUESTRA_MS = 50

# Muestras por mensaje MQTT. 20 muestras son ~1 s de barrido y unos 500 bytes de JSON: el
# dashboard ve avanzar el mapa una vez por segundo y el broker no se inunda.
MUESTRAS_POR_LOTE = 20

# Duracion maxima de una maniobra, por si el backend manda una barbaridad o se cae a medias.
MANIOBRA_MAXIMA_MS = 40000

# Si el robot esta limpiando y se pierde el servidor, se para: durante la limpieza es el
# backend el que vigila que no se escape por una puerta (el robot no conoce el mapa).
SIN_SERVIDOR_PARA_MS = 10000

# Limpieza aleatoria: acciones en las que el robot navega solo (Navegacion + anticaidas).
NAVEGANDO = ("limpiar", "aleatoria")
# Sin suelo bajo NINGUN sensor durante esto: lo han levantado o esta atrapado sobre un hueco.
# Se para en vez de seguir girando las ruedas en el aire. Un escape normal tarda ~0.7 s.
SIN_SUELO_PARA_MS = 3000
# Por debajo de esta bateria la limpieza aleatoria se para sola (los motores tiran la tension
# y con ella las lecturas; mejor parar con margen que a medio pasillo). None = desactivado:
# ahora la bateria no esta cableada al ADC y el pin lee basura (siempre 0%), lo que pararia
# toda limpieza nada mas empezar. Volver a 10 cuando el divisor este conectado y calibrado.
BATERIA_MINIMA_PCT = None

# Distancia a la que se aborta un avance (calibracion o reconocimiento) para no empotrarse.
# 30 y no 25: se piden dos lecturas seguidas (~80 ms cada una) y el robot no frena en seco.
PARED_CALIBRACION_CM = 30
# En el avance del reconocimiento, un sensor lateral tan pegado tambien para: va a rozar.
PARED_LADO_CM = 12


class ModoLidar:

    def __init__(self, mqtt=None):
        self.motores = ControlMotores()
        self.motores.detener()
        # Anticaidas enganchado a los motores: filtra todas las maniobras (ver suelo.py).
        self.suelo = SensoresSuelo()
        self.motores.suelo = self.suelo
        self.sensores = LecturaSensores()
        self.navegacion = Navegacion()
        self.aleatoria = NavegacionAleatoria()
        self.mqtt = mqtt or ClienteMQTT()
        self.mqtt.al_mensaje = self._al_recibir
        self.mqtt.al_config = lambda datos: self.suelo.aplicar_config(datos.get("sensoresSuelo"))

        # Maniobra en curso: None = quieto, esperando ordenes.
        self.accion = None
        self.inicio_ms = 0
        self.duracion_ms = 0
        self.barrido = 0
        self.lote = 0
        self.muestras = []
        self.ultima_muestra_ms = 0
        self.cerca_pared = 0
        self.sin_suelo_desde = None
        self.modo_lote = None
        self.calibracion = None
        self.ultimo_comando_ms = time.ticks_ms()
        self.voltaje = 0.0
        self.porcentaje = 0

    # ---------------- MQTT ----------------

    def conectar_mqtt(self):
        # conectar() ya deja el callback puesto y la configuracion suscrita; los comandos le
        # llegan a _al_recibir por al_mensaje.
        # El handshake TLS necesita ~78 KB libres de la RAM de MicroPython; con menos se cuelga
        # sin dar error (medido en el robot, v1.29). Recoger antes junta los huecos libres.
        if self.mqtt.conectado:
            # Ya conectado por main.py antes de cargar esto: la config retenida llego entonces
            # sin nadie que la atendiera, asi que se pide otra vez ahora que hay callback.
            self.mqtt.cliente.subscribe(cfg.TOPIC_CONFIG, qos=1)
        else:
            gc.collect()
            self.mqtt.conectar()
        self.mqtt.cliente.subscribe(TOPIC_COMANDO, qos=1)
        self.publicar_estado()

    def _al_recibir(self, topico, mensaje):
        if topico != TOPIC_COMANDO:
            return
        try:
            orden = json.loads(mensaje.decode())
        except (ValueError, UnicodeError):
            print("[beta] comando ilegible")
            return
        self.ultimo_comando_ms = time.ticks_ms()
        if orden.get("accion") != "parar" or self.accion is not None:
            registrar("orden %s" % orden.get("accion"))
        self.ejecutar(orden)

    def publicar(self, topico, datos):
        if not self.mqtt.conectado or self.mqtt.cliente is None:
            return
        try:
            self.mqtt.cliente.publish(topico, json.dumps(datos))
        except Exception as error:
            print("[beta] error publicando:", error)
            self.mqtt.desconectar()

    def publicar_estado(self, progreso=None):
        self.publicar(TOPIC_LIDAR, {
            "estado": self.accion or "inactivo",
            "progreso": progreso,
            "firmware": VERSION_FIRMWARE,
            "bateria_porcentaje": self.porcentaje,
        })

    # ---------------- Ordenes ----------------

    def ejecutar(self, orden):
        accion = orden.get("accion")

        if accion == "parar":
            self.terminar_maniobra()
            return

        if accion in ("barrer", "calibrar_giro"):
            # Giro sobre el eje: una rueda adelante y la otra atras.
            pwm = self._pwm(orden, cfg.PWM_MAXIMO // 2)
            sentido = 1 if orden.get("sentido", 1) >= 0 else -1
            self.empezar_maniobra(accion, orden.get("ms", 8000))
            self.motores.establecer_velocidades(pwm * sentido, -pwm * sentido)
            return

        if accion in ("avanzar", "calibrar_avance"):
            pwm = self._pwm(orden, cfg.PWM_MAXIMO)
            self.empezar_maniobra(accion, orden.get("ms", 4000))
            self.motores.establecer_velocidades(pwm, pwm)
            return

        if accion == "girar":
            # Nudge del backend: girar un rato para esquivar una puerta o reorientarse.
            pwm = self._pwm(orden, cfg.PWM_MAXIMO // 2)
            sentido = 1 if orden.get("sentido", 1) >= 0 else -1
            self.empezar_maniobra("girar", orden.get("ms", 600))
            self.motores.establecer_velocidades(pwm * sentido, -pwm * sentido)
            return

        if accion == "calibrar_pared":
            # Import aqui: son ~3 KB de RAM que hacen falta para el TLS (ver conectar_mqtt).
            from calibracion_pared import CalibracionPared
            # Cada fase es un barrido propio (con su `modo`), para que el backend las separe.
            self.calibracion = CalibracionPared(
                max(0, min(cfg.PWM_MAXIMO, int(orden.get("pwm_giro", 100)))),
                max(0, min(cfg.PWM_MAXIMO, int(orden.get("pwm_avance", 120)))),
            )
            self.empezar_maniobra("calibrar_pared", MANIOBRA_MAXIMA_MS, "pared_centrar")
            return

        if accion == "limpiar":
            self.empezar_maniobra("limpiar", orden.get("ms", MANIOBRA_MAXIMA_MS))
            self.navegacion.reiniciar(self._pwm(orden, cfg.PWM_MAXIMO))
            return

        if accion == "aleatoria":
            # Limpieza sin mapa: esquivar obstaculos y escalones hasta que se acabe el tiempo,
            # la bateria o llegue "parar". No depende del servidor: sigue aunque se caiga la red.
            try:
                minutos = max(1, min(120, int(orden.get("minutos", 30))))
            except (TypeError, ValueError):
                minutos = 30
            # Al pulsar el boton el robot esta en el suelo: es cuando se aprende el nivel normal
            # de cada TCRT5000 (ver suelo.calibrar). Si baila, no se arranca sin anticaidas.
            self.motores.detener()
            if not self.suelo.calibrar():
                registrar("sensores de suelo inestables: no se limpia")
                self.publicar_estado()
                return
            self.empezar_maniobra("aleatoria", MANIOBRA_MAXIMA_MS)
            self.duracion_ms = minutos * 60000
            self.sin_suelo_desde = None
            self.aleatoria.reiniciar()
            return

        print("[beta] accion desconocida:", accion)

    def _pwm(self, orden, maximo):
        pwm = int(orden.get("pwm", 150))
        return max(0, min(maximo, pwm))

    def empezar_maniobra(self, accion, ms, modo_lote=None):
        self.accion = accion
        self.modo_lote = modo_lote
        self.inicio_ms = time.ticks_ms()
        self.duracion_ms = max(200, min(MANIOBRA_MAXIMA_MS, int(ms)))
        # Barrido nuevo: el backend usa (barrido, lote) para ordenar y detectar lotes perdidos.
        self.barrido += 1
        self.lote = 0
        self.muestras = []
        self.ultima_muestra_ms = self.inicio_ms
        self.cerca_pared = 0
        print("[beta]", accion, self.duracion_ms, "ms, barrido", self.barrido)
        self.publicar_estado(0.0)

    def terminar_maniobra(self):
        if self.accion is None:
            return
        registrar("fin de %s" % self.accion)
        self.motores.detener()
        self.enviar_lote(fin=True)
        print("[beta] fin de", self.accion)
        self.accion = None
        self.publicar_estado()

    # ---------------- Muestreo ----------------

    def muestrear(self, ahora):
        # Los tres sensores de una pasada, con silencio entre ellos: disparados seguidos, cada
        # uno oia el eco del anterior (ver PAUSA_ENTRE_SENSORES_MS). La terna tarda ~40-110 ms,
        # asi que el `dt` que se manda es el de su MITAD: el desfase de cada sensor queda en
        # la mitad que si se tomara el principio, y a <=60 grados/s cae dentro del haz.
        for i in range(len(cfg.SENSORES)):
            if i:
                time.sleep_ms(cfg.PAUSA_ENTRE_SENSORES_MS)
                # La terna bloquea hasta ~110 ms: el suelo no puede esperar tanto.
                self.motores.vigilar_suelo()
            self.sensores.actualizar_un_sensor()
        fin = time.ticks_ms()
        dt = time.ticks_diff(ahora, self.inicio_ms) + time.ticks_diff(fin, ahora) // 2
        d = self.sensores.obtener_distancias()
        self.muestras.append([dt, d.get("izquierdo"), d.get("central"), d.get("derecho")])
        if len(self.muestras) >= MUESTRAS_POR_LOTE:
            self.enviar_lote()
        return d

    def _sin_suelo(self, ahora):
        if len(self.suelo.huecos()) < len(self.suelo.posiciones):
            self.sin_suelo_desde = None
            return False
        if self.sin_suelo_desde is None:
            self.sin_suelo_desde = ahora
        return time.ticks_diff(ahora, self.sin_suelo_desde) > SIN_SUELO_PARA_MS

    def enviar_lote(self, fin=False):
        # La limpieza aleatoria no hace mapa: sus muestras no le sirven al backend.
        if self.accion == "aleatoria":
            self.muestras = []
            return
        if not self.muestras and not fin:
            return
        self.publicar(TOPIC_BARRIDO, {
            "barrido": self.barrido,
            "lote": self.lote,
            "modo": self.modo_lote or self.accion or "barrido",
            "muestras": self.muestras,
            "fin": fin,
        })
        self.lote += 1
        self.muestras = []

    # ---------------- Bucle ----------------

    def paso(self):
        ahora = time.ticks_ms()

        if self.accion is None:
            # Quieto: un sensor por vuelta, como el firmware clasico, para la telemetria.
            self.sensores.actualizar_un_sensor()
            return

        transcurrido = time.ticks_diff(ahora, self.inicio_ms)
        if transcurrido >= self.duracion_ms:
            self.terminar_maniobra()
            return

        # Una maniobra del dashboard (avanzar, calibrar...) que el anticaidas esta frenando no
        # va a terminar bien: se cierra ya, y el backend ve el fin en vez de esperar al tope.
        # La limpieza no: esa sabe escapar sola (Navegacion).
        if self.accion not in NAVEGANDO and self.motores.bloqueado:
            print("[suelo] hueco: fin de", self.accion)
            self.terminar_maniobra()
            return

        if time.ticks_diff(ahora, self.ultima_muestra_ms) < INTERVALO_MUESTRA_MS:
            return
        # Tiempo real desde la muestra anterior: la terna tarda ~110 ms, no INTERVALO_MUESTRA_MS,
        # y las maniobras temporizadas de la limpieza aleatoria duraban el doble.
        dt = time.ticks_diff(ahora, self.ultima_muestra_ms)
        self.ultima_muestra_ms = ahora
        distancias = self.muestrear(ahora)

        if self.accion == "aleatoria":
            if self._sin_suelo(ahora):
                registrar("sin suelo en ningun sensor: levantado o atrapado")
                self.terminar_maniobra()
                return
            ruedas = self.aleatoria.decidir(distancias, dt, self.suelo.huecos())
            if ruedas is None:
                registrar("no se pudo salir del borde: parado")
                self.terminar_maniobra()
                return
            self.motores.establecer_velocidades(*ruedas)

        elif self.accion == "limpiar":
            if self._sin_suelo(ahora):
                registrar("sin suelo en ningun sensor: levantado o atrapado")
                self.terminar_maniobra()
                return
            # La evasion la decide el robot: una orden que llegue tarde por la red no puede ser
            # lo que lo salve de chocar.
            izq, der = self.navegacion.decidir(distancias, INTERVALO_MUESTRA_MS, self.suelo.huecos())
            self.motores.establecer_velocidades(izq, der)

        elif self.accion == "calibrar_pared":
            izq, der, pulso, siguiente = self.calibracion.paso(distancias, transcurrido)
            self.motores.establecer_velocidades(izq, der)
            if pulso:
                # Pulso corto de centrado: bloquea unas decenas de ms, y la siguiente lectura
                # ya se toma con el robot quieto.
                time.sleep_ms(pulso)
                self.motores.detener()
            if siguiente == "fin":
                self.terminar_maniobra()
            elif siguiente:
                # Cierra la fase y abre otra; las ruedas siguen como las ha dejado `paso`.
                self.enviar_lote(fin=True)
                self.empezar_maniobra("calibrar_pared", MANIOBRA_MAXIMA_MS, "pared_" + siguiente)

        elif self.accion in ("calibrar_avance", "avanzar"):
            # Se aborta antes de la pared: en la calibracion la pendiente ya se ha medido en el
            # tramo recorrido, y en el avance del reconocimiento el backend solo calcula por
            # tiempo (sin encoders), asi que si la odometria va larga el robot se empotraba.
            # Dos lecturas seguidas y no una: un eco suelto no puede cortar la calibracion.
            central = distancias.get("central")
            if central is not None and central <= PARED_CALIBRACION_CM:
                self.cerca_pared += 1
            else:
                self.cerca_pared = 0
            lados = [v for v in (distancias.get("izquierdo"), distancias.get("derecho")) if v is not None]
            lado_pegado = self.accion == "avanzar" and lados and min(lados) <= PARED_LADO_CM
            if self.cerca_pared >= 2 or lado_pegado:
                print("[beta] pared a", central, "cm: fin de", self.accion)
                self.terminar_maniobra()


# Sin servidor y quieto durante esto: se reinicia para reconectar (ver main.py).
REINICIO_SIN_SERVIDOR_MS = 15000


def main(mqtt=None):
    print("[beta] modo lidar", VERSION_FIRMWARE)
    modo = ModoLidar(mqtt)
    # La bateria ANTES de encender el WiFi: si el siguiente arranque llega a los pocos segundos
    # sin "wifi ok" por medio, el pico del WiFi tumbo la tension (brownout).
    voltaje, porcentaje = modo.sensores.leer_bateria()
    registrar("arranque %s, causa %s, bateria %.2f V (%d%%)" % (
        VERSION_FIRMWARE, machine.reset_cause(), voltaje, porcentaje))

    if modo.mqtt.conectado:
        try:
            modo.conectar_mqtt()
            registrar("servidor conectado")
        except Exception as error:
            modo.mqtt.desconectar()
            registrar("servidor perdido al suscribir: %s" % error)
    else:
        # main.py no pudo conectar (el hotspot aun no estaba, p. ej.). NO se reintenta aqui: con
        # el firmware cargado el TLS se cuelga para siempre. El bucle reinicia a los 15 s.
        registrar("sin servidor al arrancar: reinicio en %d s" % (REINICIO_SIN_SERVIDOR_MS // 1000))

    ultima_telemetria = time.ticks_ms()
    sin_servidor_desde = None
    ultimo_estado = time.ticks_ms()

    while True:
        # 1. Ordenes del dashboard (y la configuracion retenida, si cambia).
        modo.mqtt.revisar()

        # 2. Anticaidas, en cada vuelta: una orden de avanzar sigue hasta la siguiente.
        modo.motores.vigilar_suelo()

        # 3. Seguridad: durante la limpieza, el backend es quien sabe donde esta la puerta.
        #    Sin servidor, el robot se para en vez de seguir paseando a ciegas.
        if modo.accion == "limpiar":
            if time.ticks_diff(time.ticks_ms(), modo.ultimo_comando_ms) > SIN_SERVIDOR_PARA_MS:
                print("[beta] sin servidor: parando la limpieza")
                modo.terminar_maniobra()

        # 4. Maniobra y muestreo.
        modo.paso()

        ahora = time.ticks_ms()

        # 5. Bateria y telemetria de siempre: el resto del dashboard sigue funcionando igual.
        if time.ticks_diff(ahora, ultima_telemetria) >= cfg.INTERVALO_MQTT_MS:
            ultima_telemetria = ahora
            modo.voltaje, modo.porcentaje = modo.sensores.leer_bateria()
            if (BATERIA_MINIMA_PCT is not None and modo.accion == "aleatoria" and modo.voltaje > 1
                    and modo.porcentaje <= BATERIA_MINIMA_PCT):
                registrar("bateria baja (%.2f V, %d%%): fin de la limpieza" % (modo.voltaje, modo.porcentaje))
                modo.terminar_maniobra()
            modo.publicar(cfg.TOPIC_TELEMETRIA, {
                "robot_id": cfg.ROBOT_ID,
                "distancias_cm": modo.sensores.obtener_distancias(),
                "bateria_v": modo.voltaje,
                "bateria_porcentaje": modo.porcentaje,
                "motores": modo.motores.obtener_estado(),
                "suelo": modo.suelo.estado(),
            })

        # 6. Latido del estado de mapeo, para que el panel sepa que sigue vivo.
        if time.ticks_diff(ahora, ultimo_estado) >= 2000:
            ultimo_estado = ahora
            progreso = None
            if modo.accion is not None and modo.duracion_ms:
                progreso = time.ticks_diff(ahora, modo.inicio_ms) / modo.duracion_ms
            modo.publicar_estado(progreso)

        if modo.mqtt.conectado:
            sin_servidor_desde = None
        else:
            # Sin red, las maniobras del dashboard se cortan: sin supervision, no. La limpieza
            # aleatoria sigue: es autonoma y el anticaidas va en el robot.
            if modo.accion is not None and modo.accion != "aleatoria":
                modo.terminar_maniobra()
            # No se reconecta aqui: con el firmware cargado no queda RAM del sistema para el TLS
            # y connect() se cuelga (ver main.py). Quieto y sin servidor un rato -> reinicio, y
            # main.py conecta antes de cargar nada. Durante la limpieza aleatoria no: sigue sola.
            if sin_servidor_desde is None:
                sin_servidor_desde = ahora
            if modo.accion is None and time.ticks_diff(ahora, sin_servidor_desde) > REINICIO_SIN_SERVIDOR_MS:
                registrar("sin servidor: reinicio para reconectar")
                modo.motores.detener()
                machine.reset()

        time.sleep_ms(1)
