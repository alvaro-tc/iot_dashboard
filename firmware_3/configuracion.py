# configuracion.py (firmware_3)

# ---------- Wi-Fi y MQTT ----------
WIFI_SSID = "redmi2"
WIFI_CLAVE = "31197311"

MQTT_SERVIDOR = "iot-dashboard.tumype.com"
MQTT_PUERTO = 8883
# El 8883 del VPS es TLS (infra/mosquitto/roomba.conf); el 1883 solo escucha en localhost.
MQTT_TLS = True

# Id del robot = fila dispositivos.id = usuario MQTT = prefijo roomba/{ROBOT_ID}/...
ROBOT_ID = "roomba-8h605el4"
MQTT_CLAVE = "vG_uv8qzb0A8M4EVJWqZj_snUfqvenxG"

# Version que el robot anuncia al conectar (max 32 caracteres).
VERSION_FIRMWARE = "1.3.4-f3"

# ---------- TB6612FNG ----------
# Rueda izquierda: PWMA, AIN1, AIN2
PIN_PWMA = 25
PIN_AIN1 = 26
PIN_AIN2 = 27

# Rueda derecha: PWMB, BIN1, BIN2
PIN_PWMB = 13
PIN_BIN1 = 14
PIN_BIN2 = 32

PIN_STBY = 4

# Motores en espejo: True en la rueda que gira al reves. Solo cambia el cableado, no la
# telemetria (las dos en positivo = avanzando).
INVERTIR_IZQUIERDA = False
INVERTIR_DERECHA = True

# Recta: si el robot se desvia a la DERECHA, la izquierda corre mas: baja AJUSTE_IZQUIERDA
# (0.95, 0.90...). Si se desvia a la IZQUIERDA, baja AJUSTE_DERECHA. Nunca por encima de 1.0.
# Se mide con la prueba de recta de PRUEBAS_ESP32.md (fase 1b).
AJUSTE_IZQUIERDA = 1.0
AJUSTE_DERECHA = 1.0

# ---------- HC-SR04 ----------
# (nombre, TRIG, ECHO)
# Izquierdo/derecho = lado del ROBOT mirando hacia donde avanza. Estaban cruzados (2026-12-07):
# el mapa salia en espejo y un objeto aparecia en 3 sitios. Comprobar tapando un sensor.
SENSORES = (
    ("izquierdo", 22, 23),
    ("central", 5, 18),
    ("derecho", 19, 21),
)

# ---------- TCRT5000 (anticaidas, los dos delante) ----------
# (nombre, pin DO). OJO: 34-39 no tienen pull-up interno: si se suelta el cable de DO el pin
# flota. Revisa ese cable antes de cada prueba (o 10k de DO a 3.3 V).
# Como el firmware de referencia (IR_IZQUIERDO = 35, IR_DERECHO = 36). Cruzados, el escape del
# borde gira HACIA el hueco: si al tapar/destapar el izquierdo el widget marca el derecho,
# intercambia estos dos numeros.
SENSORES_SUELO = (
    ("izquierdo", 35),
    ("derecho", 36),
)

# ---------- LED de estado ----------
# Fijo = en linea y transmitiendo; parpadeo (4 Hz) = sin WiFi/servidor, reconectando.
PIN_LED = 33

# Nivel de DO sin suelo hasta la calibracion (al empezar la limpieza se aprende el real).
SUELO_NIVEL_HUECO = 1

# Lecturas seguidas sin reflejo para dar por bueno el hueco (nunca mas de 5).
SUELO_LECTURAS = 2

# ---------- Bateria ----------
PIN_BATERIA_ADC = 34

# voltaje_bateria / voltaje_pin. Calibrado el 2026-10-12 (divisor ~100k/30k) y confirmado el
# 2026-12-07: 1.73 V en el pin = ~7.6 V. Si la web marca ~1 V, el pin ha perdido la pila
# (contacto flojo en D34), no es el factor. Para rehacerlo con un voltimetro:
#   mpremote connect COM5 exec "from sensores import Sensores; Sensores().calibrar_divisor(<V voltimetro>)"
FACTOR_DIVISOR = 4.4

# BATERIA SIMULADA: con un numero, el robot NO lee la pila y publica este porcentaje, que
# baja 1% cada BATERIA_SIMULADA_MIN minutos desde el arranque (cada reinicio vuelve a empezar).
# None = lectura real del pin D34.
BATERIA_SIMULADA_PCT = 30
BATERIA_SIMULADA_MIN = 3

# Muestras de la ADC promediadas por lectura (ruido del ADC + PWM).
MUESTRAS_BATERIA = 16

# 2 celdas Li-ion. Igual que BATERIA_MIN_V/MAX_V de packages/shared/src/robot.ts.
VOLTAJE_MIN_BATERIA = 6.6
VOLTAJE_MAX_BATERIA = 8.4

# Misma velocidad con bateria llena o gastada: por encima de esta tension el PWM se reduce en
# proporcion (8.4 V -> x0.88). Bajarla = mas lento siempre.
VOLTAJE_REFERENCIA = 7.4

# ---------- Control ----------
PWM_MAXIMO = 255
# Por debajo el motor zumba y no arranca: cualquier velocidad != 0 se reescala a [MINIMO, MAXIMO].
PWM_MINIMO = 90
FRECUENCIA_PWM = 20000

# Telemetria MQTT cada medio segundo.
INTERVALO_MQTT_MS = 500

# Eco maximo de un HC-SR04: 18 ms (~3 m), como el sketch de referencia.
TIEMPO_MAXIMO_ECO_US = 18000

# Entre disparos de HC-SR04: sin eco ECHO queda alto ~38 ms y un disparo antes se ignora (null).
PAUSA_ENTRE_SENSORES_MS = 62

# Demo en una caja de 70x70 cm: el robot (34 cm) tiene ~18 cm a cada pared, y con las
# distancias de casa (28 cm delante) no avanzaria nunca. True = distancias cortas y mas lento
# (navegacion.py y robot.py). En casa, False.
CAJA_DEMO = True

# ---------- Seguridad (el cuelgue al evitar caidas) ----------
# umqtt.check_msg() deja el socket BLOQUEANTE PARA SIEMPRE (setblocking(True)): con WiFi malo un
# publish se quedaba esperando con las ruedas avanzando. robot._Red lo cambia por este limite; si
# vence, se suelta el servidor y se sigue limpiando sin el (y sin "parar" remoto hasta acabar).
# Un publish son ~4 escrituras. Mas corto = menos tiempo a ciegas; mas largo = menos cortes.
TIMEOUT_RED_LIMPIANDO_S = 0.5
TIMEOUT_RED_QUIETO_S = 1

# Watchdog con el robot ya en marcha (el de main.py es de 30 s por WiFi + TLS). > 4 x quieto.
WDT_MARCHA_MS = 5000

# Freno antes de invertir una rueda (pico de corriente -> brownout). Subir si aun reinicia.
FRENO_CAMBIO_MS = 80
