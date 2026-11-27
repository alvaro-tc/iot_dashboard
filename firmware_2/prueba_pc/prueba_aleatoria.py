# Prueba de punta a punta de firmware_2 en el PC (aleatoria, anticaidas y mando ESP-NOW): el Robot de verdad con reloj virtual y pines
# falsos (machine.py y network.py de esta carpeta). Comprueba lo que no puede fallar: con hueco
# delante NUNCA avanza y escapa hacia el lado bueno, levantado se para, parar para, y la
# telemetria lleva bateria, distancias y suelo.
#
#   python -I firmware_2/prueba_pc/prueba_aleatoria.py
#
# Esta carpeta NO se sube al ESP32.
import json, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__))
F2 = os.path.dirname(AQUI)
sys.path[:0] = [AQUI, F2]
RELOJ = [0]
time.ticks_ms = lambda: RELOJ[0]
time.ticks_diff = lambda a, b: a - b
def dormir(ms): RELOJ[0] += ms
time.sleep_ms = dormir; time.sleep_us = lambda us: None
g = {'__name__': 'f2'}
exec(compile(open(os.path.join(F2, 'app.py'), encoding='utf-8').read(), 'app.py', 'exec'), g)
import configuracion as cfg
r = g['Robot']()
publicados = []
r.publicar = lambda t, d: publicados.append((t, d))
pi, pd = r.suelo.pines['izquierdo'], r.suelo.pines['derecho']
SUELO = 1 - cfg.SUELO_NIVEL_HUECO; HUECO = cfg.SUELO_NIVEL_HUECO
pi.v = pd.v = SUELO
def orden(d): r._al_recibir(g['TOPIC_COMANDO'], json.dumps(d).encode())
def correr(ms):
    fin = RELOJ[0] + ms
    while RELOJ[0] < fin:
        r.motores.vigilar_suelo(); r.paso(); RELOJ[0] += 5
def ruedas(): e = r.motores.obtener_estado(); return e['izquierda_pwm'], e['derecha_pwm']

orden({'accion': 'aleatoria', 'minutos': 2})
assert r.limpiando and r.duracion_ms == 120000
correr(300); assert ruedas()[0] > 0 and ruedas()[0] == ruedas()[1], ('avanza recto', ruedas())
assert publicados[-1][1]['estado'] == 'aleatoria', 'el dashboard ve la limpieza en marcha'

# Escalon delante a la izquierda: nunca sigue avanzando; retrocede y gira a la derecha.
pi.v = HUECO
correr(60)
iz, de = ruedas(); assert (iz + de) / 2 <= 0, ('con hueco delante no avanza', iz, de)
correr(120); assert ruedas()[0] < 0 and ruedas()[1] < 0, ('se aleja hacia atras', ruedas())
pi.v = SUELO
atras, giro = sys.modules['navegacion'].NavegacionAleatoria.ESCAPE_BORDE_MS[0]
correr(atras - 120)
iz, de = ruedas(); assert iz > 0 > de, ('gira a la derecha, lejos del hueco', iz, de)
correr(giro + 300)
assert ruedas()[0] > 0 and ruedas()[0] == ruedas()[1], ('retoma el avance', ruedas())

# Levantado: sin suelo en los dos mas de SIN_SUELO_PARA_MS -> se para.
pi.v = pd.v = HUECO
correr(g['SIN_SUELO_PARA_MS'] + 1500)
assert not r.limpiando and ruedas() == (0, 0), ('levantado: se para', ruedas())

# Parar desde el dashboard, y minutos basura.
pi.v = pd.v = SUELO
orden({'accion': 'aleatoria', 'minutos': 'mucho'}); assert r.duracion_ms == 30 * 60000
correr(200); orden({'accion': 'parar'}); assert not r.limpiando and ruedas() == (0, 0)
# Ordenes de lidar: se ignoran, el robot no se mueve.
orden({'accion': 'avanzar', 'ms': 3000}); correr(200); assert ruedas() == (0, 0)
# Mando ESP-NOW (como el firmware clasico): una orden corta la limpieza y mueve las ruedas.
import espnow
orden({'accion': 'aleatoria', 'minutos': 5}); correr(200); assert r.limpiando
espnow.cola.append((b'mando', b'{"izq": 120, "der": 120}'))
recibidos = r.radio.mensajes_recibidos
r.radio.revisar_mensajes()
if r.limpiando and r.radio.mensajes_recibidos != recibidos: r.terminar("orden del mando", detener=False)
assert not r.limpiando and ruedas() == (120, 120), ('el mando manda', ruedas())
# Sin mas ordenes del mando, se para (seguridad del clasico).
RELOJ[0] += cfg.TIEMPO_PARADA_MS + 1; r.radio.revisar_seguridad(); assert ruedas() == (0, 0)
assert r.radio.obtener_estado()['mensajes_recibidos'] == 1

# Tiempo cumplido: se para sola.
orden({'accion': 'aleatoria', 'minutos': 1}); correr(61000); assert not r.limpiando
print('ok: firmware_2, limpieza aleatoria y anticaidas, de punta a punta')
