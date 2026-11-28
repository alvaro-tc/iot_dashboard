# Falso de `network` para el PC. NO subir al ESP32.
STA_IF = 0
CONECTA = [True]
class WLAN:
    def __init__(s, i): s.ok = False
    def active(s, v=None): return True
    def disconnect(s): pass
    def connect(s, ssid, clave): s.ok = CONECTA[0]
    def isconnected(s): return s.ok
