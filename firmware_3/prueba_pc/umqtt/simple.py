# Falso de umqtt.simple para el PC: guarda lo que se hace. NO subir al ESP32.
FALLA = [False]
ULTIMO = []
ENTRADA = []  # mensajes de `comando` que llegaran por check_msg
class MQTTClient:
    def __init__(s, *a, **k):
        s.args = a; s.kw = k; s.cb = None; s.publicados = []; s.subs = []; s.lw = None
        ULTIMO[:] = [s]
    def set_last_will(s, t, m, retain=False, qos=0): s.lw = (t, m, retain)
    def connect(s):
        if FALLA[0]: raise OSError("sin broker")
    def set_callback(s, f): s.cb = f
    def subscribe(s, t, qos=0):
        assert s.cb is not None, "umqtt exige callback antes de subscribe"
        s.subs.append(t)
    def publish(s, t, m, retain=False, qos=0): s.publicados.append((t, m, retain))
    def check_msg(s):
        if ENTRADA: s.cb(b"roomba/x/comando", ENTRADA.pop(0))
