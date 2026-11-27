# main.py (firmware_beta)  --  arranque: conectar al servidor ANTES de cargar el firmware
#
# Por que: MicroPython compila los .py en el propio robot, y su memoria crece quitandole RAM al
# sistema (ESP-IDF) sin devolverla. El TLS del MQTT usa justo esa RAM del sistema. Medido en el
# robot: 84 KB libres antes de cargar app.py y 25 KB despues, y con 25 KB el handshake TLS se
# cuelga sin dar error (el robot salia "desconectado" para siempre). Conectando aqui primero, el
# TLS reserva lo suyo con la RAM aun libre. Si mas tarde se cae, app.py reinicia el robot en vez
# de reconectar en caliente.
# ponytail: con mpy-cross (.mpy precompilados) no haria falta este orden; subir .mpy si se instala.

import gc
from conexion_wifi import conectar_wifi
from comunicacion_mqtt import ClienteMQTT

mqtt = ClienteMQTT()
try:
    conectar_wifi()
    gc.collect()
    mqtt.conectar()
    print("[arranque] servidor conectado")
except Exception as error:
    print("[arranque] sin servidor:", error)
    mqtt.desconectar()

import app
app.main(mqtt)
