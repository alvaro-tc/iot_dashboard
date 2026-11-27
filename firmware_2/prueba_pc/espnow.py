# Falso para el PC: un mando que no manda nada hasta que la prueba mete algo en `cola`. NO subir al ESP32.
cola = []
class ESPNow:
    def active(s, v): pass
    def recv(s, t=None): return cola.pop(0) if cola else (None, None)
