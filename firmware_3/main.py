# main.py (firmware_3): WiFi y TLS PRIMERO, con la RAM del sistema aun libre; luego el resto.
# Compilar el firmware le quita RAM a ESP-IDF y sin ella el TLS se cuelga sin excepcion.
import gc, json, time, machine, network
import configuracion as cfg

# Cualquier cuelgue (TLS, publish) reinicia la placa. Arranque: WiFi <=10 s + TLS ~3 s.
wdt = machine.WDT(timeout=30000)
cliente = None
led = machine.Pin(cfg.PIN_LED, machine.Pin.OUT, value=0)  # parpadea mientras conecta
try:
    w = network.WLAN(network.STA_IF)
    w.active(True)
    if not w.isconnected():
        w.disconnect()  # evita "Wifi Internal State Error"
        w.connect(cfg.WIFI_SSID, cfg.WIFI_CLAVE)
        t = time.ticks_ms()
        while not w.isconnected():
            if time.ticks_diff(time.ticks_ms(), t) > 10000:
                raise OSError("wifi")
            led.value((time.ticks_ms() // 250) % 2)
            time.sleep_ms(50)
    gc.collect()
    import socket as _so
    import umqtt.simple

    class _Socket:  # umqtt abre el socket sin timeout: este le pone 10 s y lo guarda
        getaddrinfo = _so.getaddrinfo
        ultimo = None

        @staticmethod
        def socket(*a):
            s = _so.socket(*a)
            s.settimeout(10)
            _Socket.ultimo = s
            return s

    umqtt.simple.socket = _Socket
    estado = ("roomba/%s/estado" % cfg.ROBOT_ID).encode()
    c = umqtt.simple.MQTTClient(cfg.ROBOT_ID, cfg.MQTT_SERVIDOR, cfg.MQTT_PUERTO,
                                cfg.ROBOT_ID, cfg.MQTT_CLAVE, keepalive=10, ssl=cfg.MQTT_TLS)
    c.set_last_will(estado, json.dumps({"en_linea": False}), retain=True, qos=1)
    c.connect()
    c.set_callback(lambda t, m: None)  # robot.py pone el bueno
    c.subscribe(("roomba/%s/comando" % cfg.ROBOT_ID).encode(), qos=1)
    c.publish(estado, json.dumps({"en_linea": True, "firmware": cfg.VERSION_FIRMWARE}), retain=True, qos=1)
    c.crudo = _Socket.ultimo  # robot.py le repone el timeout tras cada check_msg
    cliente = c
    print("[f3] servidor conectado")
except Exception as e:
    print("[f3] sin servidor:", e)

wdt.feed()
gc.collect()
import robot
robot.main(cliente, wdt)
