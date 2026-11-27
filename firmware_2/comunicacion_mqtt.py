
# comunicacion_mqtt.py

import json
import time
from machine import Pin
import configuracion as cfg

# Entre intentos de reconexion. Cada intento BLOQUEA el bucle (TLS, DNS) hasta varios segundos.
REINTENTO_MS = 5000

# Lo maximo que puede bloquear cada paso de la conexion (TCP, TLS, CONNACK).
TIMEOUT_CONEXION_S = 10


class _SocketConTimeout:
    # Hace de modulo `socket` para umqtt.simple: lo mismo, pero cada socket nace con timeout.
    import socket as _s
    getaddrinfo = _s.getaddrinfo

    @staticmethod
    def socket(*args):
        s = _SocketConTimeout._s.socket(*args)
        s.settimeout(TIMEOUT_CONEXION_S)
        return s


class ClienteMQTT:

    def __init__(self):
        self.cliente = None
        self.conectado = False
        self.ultimo_intento_ms = 0
        # Quien atiende lo que llega: al_config(dict) para la configuracion retenida y
        # al_mensaje(topico, bytes) para el resto de suscripciones (los comandos del beta).
        self.al_config = None
        self.al_mensaje = None
        # LED de conexion: aqui y no en main porque es lo unico que sabe cuando cambia.
        self.led = Pin(cfg.PIN_LED, Pin.OUT, value=0)

    def conectar(self):
        # Import aqui dentro: umqtt.simple NO viene en el firmware MicroPython base
        # (instalar con mip.install("umqtt.simple")). Si falta, el ImportError lo
        # recoge quien llama a conectar() y el robot sigue funcionando sin telemetria.
        import umqtt.simple
        from umqtt.simple import MQTTClient

        # umqtt abre su socket SIN timeout: si el hotspot se cuelga a medio TLS, connect() no
        # vuelve nunca y el robot se queda "desconectado" para siempre sin reintentar. Se le da
        # un socket con timeout; check_msg() lo vuelve a poner bloqueante despues, como antes.
        umqtt.simple.socket = _SocketConTimeout

        cliente = MQTTClient(
            client_id=cfg.MQTT_CLIENTE_ID,
            server=cfg.MQTT_SERVIDOR,
            port=cfg.MQTT_PUERTO,
            user=cfg.MQTT_USUARIO or None,
            password=cfg.MQTT_CLAVE or None,
            # 10 s: el broker da al robot por caido a los ~15 s (1.5x) y publica el Last Will.
            # No hace falta ping(): la telemetria sale cada 500 ms y ya cuenta como actividad.
            keepalive=10,
            ssl=cfg.MQTT_TLS
        )

        # Last Will: si el robot se queda sin bateria o pierde la red de golpe, el broker
        # publica esto por el. Asi el dashboard sabe que esta fuera de linea sin sondear
        # nada, y el backend cierra la sesion abierta.
        cliente.set_last_will(
            cfg.TOPIC_ESTADO,
            json.dumps({"en_linea": False}),
            retain=True,
            qos=1
        )

        cliente.connect()

        self.cliente = cliente
        self.conectado = True
        self.led.value(1)

        # La configuracion es retenida: al suscribirse llega la vigente aunque el backend la
        # publicara hace dias. El callback de umqtt.simple es uno por cliente, de ahi _recibir.
        cliente.set_callback(self._recibir)
        cliente.subscribe(cfg.TOPIC_CONFIG, qos=1)

        # Estado retenido: el formato es el que valida el backend ({en_linea, firmware}).
        self.cliente.publish(
            cfg.TOPIC_ESTADO,
            json.dumps({
                "en_linea": True,
                "firmware": cfg.VERSION_FIRMWARE
            }),
            retain=True,
            qos=1
        )

    def _recibir(self, topico, mensaje):
        if topico == cfg.TOPIC_CONFIG:
            try:
                datos = json.loads(mensaje.decode())
            except (ValueError, UnicodeError):
                print("[mqtt] configuracion ilegible")
                return
            if self.al_config is not None:
                self.al_config(datos)
        elif self.al_mensaje is not None:
            self.al_mensaje(topico, mensaje)

    def revisar(self):
        # No bloqueante: entrega lo que haya llegado a los callbacks.
        if not self.conectado or self.cliente is None:
            return
        try:
            self.cliente.check_msg()
        except Exception as error:
            print("MQTT caido:", error)
            self.desconectar()

    def publicar_telemetria(self, datos):
        if not self.conectado or self.cliente is None:
            return

        try:
            mensaje = json.dumps(datos)

            self.cliente.publish(
                cfg.TOPIC_TELEMETRIA,
                mensaje
            )

        except Exception as error:
            print("Error MQTT:", error)
            self.desconectar()

    def desconectar(self):
        try:
            if self.cliente is not None:
                # Desconexion ordenada: el Last Will no se dispara, asi que hay que
                # publicar el estado a mano antes de cortar.
                self.cliente.publish(
                    cfg.TOPIC_ESTADO,
                    json.dumps({"en_linea": False}),
                    retain=True,
                    qos=1
                )
                self.cliente.disconnect()
        except Exception:
            pass

        self.cliente = None
        self.conectado = False
        self.led.value(0)

    def va_a_reintentar(self):
        # Para parar las ruedas ANTES de un intento: mientras connect() bloquea no se vigila
        # el suelo ni llegan ordenes, y la ultima orden de avanzar seguiria en marcha.
        return not self.conectado and time.ticks_diff(time.ticks_ms(), self.ultimo_intento_ms) >= REINTENTO_MS

    def intentar_reconectar(self):
        ahora = time.ticks_ms()

        if self.conectado:
            return

        if time.ticks_diff(
            ahora, self.ultimo_intento_ms
        ) < REINTENTO_MS:
            return

        self.ultimo_intento_ms = ahora

        try:
            self.conectar()
            print("MQTT conectado")
        except Exception as error:
            self.desconectar()
            print("MQTT no disponible:", error)