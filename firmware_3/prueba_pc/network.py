# Falso de `network` para el PC. NO subir al ESP32.
STA_IF = 0
CONECTA = [True]
class WLAN:  # una sola radio: todas las instancias comparten estado, como en el ESP32
    ok = False
    def __init__(s, i): pass
    def active(s, v=None): return True
    def disconnect(s): pass
    def connect(s, ssid, clave): WLAN.ok = CONECTA[0]
    def isconnected(s): return s.ok
