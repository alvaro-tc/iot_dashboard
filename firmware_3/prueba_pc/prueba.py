# Prueba de punta a punta de firmware_3 en el PC, con reloj virtual y falsos de machine,
# network y umqtt (esta carpeta). NO se sube al ESP32.
#   python -I firmware_3/prueba_pc/prueba.py
import json, os, sys, tempfile, time
AQUI = os.path.dirname(os.path.abspath(__file__))
F3 = os.path.dirname(AQUI)
sys.path[:0] = [AQUI, F3]

RELOJ = [0]
FIN = [None]
class Fin(Exception): pass
def dormir(ms):
    RELOJ[0] += ms
    if FIN[0] is not None and RELOJ[0] > FIN[0]: raise Fin()
time.ticks_ms = lambda: RELOJ[0]
time.ticks_diff = lambda a, b: a - b
time.sleep_ms = dormir
time.sleep_us = lambda us: None

import machine, network
from umqtt import simple
import configuracion as cfg
if os.environ.get('CAJA') in ('0', '1'): cfg.CAJA_DEMO = os.environ['CAJA'] == '1'  # CAJA=0/1: probar los dos modos
import robot, navegacion as nav
robot.REGISTRO = os.path.join(tempfile.mkdtemp(), 'registro.txt')

SUELO, HUECO = 1 - cfg.SUELO_NIVEL_HUECO, cfg.SUELO_NIVEL_HUECO
PI, PD = [p for _, p in cfg.SENSORES_SUELO]
ECHO = {n: e for n, _, e in cfg.SENSORES}

def suelo(i, d): machine.PINES[PI].v, machine.PINES[PD].v = i, d
def distancias(izq=100, cen=100, der=100):
    machine.ECO.update({ECHO['izquierdo']: izq, ECHO['central']: cen, ECHO['derecho']: der})

c = simple.MQTTClient()
network.WLAN.ok = True  # main.py ya conecto
r = robot.Robot(c)
def orden(d): r.al_mensaje(b'comando', json.dumps(d).encode())
def correr(ms):
    fin = RELOJ[0] + ms
    while RELOJ[0] < fin:
        r.vuelta(); RELOJ[0] += 5
def ruedas(): return r.m.izq, r.m.der
def publicados(sufijo): return [json.loads(m) for t, m, _ in c.publicados if t.endswith(sufijo.encode())]
A = nav.AVANCE
AC = nav.AVANCE_CAUTELA
ok = []
def bien(texto): ok.append(texto); print('ok:', texto)

suelo(SUELO, SUELO); distancias()
correr(200); assert ruedas() == (0, 0); bien('quieto al arrancar')

orden({'accion': 'aleatoria', 'minutos': 2})
assert r.limpiando and r.dur == 120000
correr(400); assert ruedas() == (A, A), ruedas(); bien('camino libre: avanza recto')
assert publicados('lidar')[-1]['estado'] == 'aleatoria'
correr(2100); assert publicados('lidar')[-1] == {'estado': 'aleatoria', 'firmware': cfg.VERSION_FIRMWARE}
bien('latido lidar = aleatoria mientras limpia')

# Hueco delante a la izquierda: nunca avanza, retrocede, gira a la derecha y retoma.
suelo(HUECO, SUELO)
vistos = []
for _ in range(80):  # 400 ms con hueco
    r.vuelta(); RELOJ[0] += 5; vistos.append(ruedas())
assert all(i + d <= 0 for i, d in vistos[1:]), 'con hueco delante avanzo'
assert any(i < 0 and d < 0 for i, d in vistos), 'no retrocedio'
suelo(SUELO, SUELO)
giro = []
for _ in range(200):
    r.vuelta(); RELOJ[0] += 5; giro.append(ruedas())
assert any(i > 0 > d for i, d in giro), 'no giro a la derecha'
assert not any(i < 0 < d for i, d in giro), 'giro hacia el hueco'
correr(600); assert ruedas() == (AC, AC), ruedas()
bien('hueco delante-izq: nunca avanza, retrocede, gira a la derecha y retoma (despacio)')

# Filtro de motores (capa a): una orden de avanzar con hueco no avanza aunque venga de fuera.
suelo(SUELO, HUECO); r.m.vigilar(); r.m.vigilar()
r.m.mover(200, 100); assert r.m.izq + r.m.der <= 0, (r.m.izq, r.m.der)
r.m.mover(-150, -150); RELOJ[0] += cfg.FRENO_CAMBIO_MS; r.m.vigilar()
assert (r.m.izq, r.m.der) == (-150, -150)
suelo(SUELO, SUELO); r.m.vigilar(); r.m.vigilar(); r.m.mover(0, 0)
bien('filtro de motores: con hueco ninguna orden avanza, retroceder si')

# Obstaculo delante: gira (en el sitio, una rueda adelante y otra atras).
orden({'accion': 'aleatoria', 'minutos': 5})
correr(400); distancias(80, nav.FRENTE - 8, 30)
g = []
for _ in range(200):
    r.vuelta(); RELOJ[0] += 5; g.append(ruedas())
assert any(i < 0 < d for i, d in g), 'no giro a la izquierda (lado libre)'
distancias(); correr(1500); assert ruedas() == (A, A)
bien('obstaculo delante: gira hacia el lado mas libre')

if cfg.CAJA_DEMO:
    # Centrado en la caja de 70x70: pared a ~18 cm delante y ~25 a 45 grados. Tiene que avanzar.
    distancias(25, 18, 25); correr(1500); i, d = ruedas(); assert i == d > 0, (i, d)
    distancias(); correr(1000)
    bien('caja 70x70: centrado avanza')

# Encajonado: retrocede antes de girar.
BLOQ = nav.LATERAL - 2
distancias(BLOQ, BLOQ, BLOQ); g = []
for _ in range(200):
    r.vuelta(); RELOJ[0] += 5; g.append(ruedas())
assert (-nav.RETROCESO, -nav.RETROCESO) in g; distancias(); correr(1500)
bien('encajonado: retrocede')

# Pared a la izquierda: curva a la derecha.
distancias(nav.LATERAL - 3, 100, 100); correr(600); i, d = ruedas(); assert i > d > 0, (i, d)
distancias(); correr(1000)
bien('pared lateral izquierda: curva a la derecha')

# Levantado: los dos sin suelo -> se para (no sale del borde a los ~1.2 s o, como mucho, 3 s).
suelo(HUECO, HUECO); correr(robot.SIN_SUELO_MS + 500)
assert not r.limpiando and ruedas() == (0, 0), ruedas()
assert publicados('lidar')[-1]['estado'] == 'inactivo'
bien('levantado: se para y avisa inactivo')

# Sin escapar del borde nunca (hueco que se mantiene): para tras MAX_INTENTOS.
suelo(SUELO, SUELO); orden({'accion': 'aleatoria', 'minutos': 5}); correr(400)
suelo(HUECO, SUELO); correr(4000)
assert not r.limpiando and ruedas() == (0, 0) and r.n.intentos == nav.MAX_INTENTOS
bien('%d escapes fallidos: se para' % nav.MAX_INTENTOS)

# Calibracion: modulo al reves (suelo = 1) tambien funciona; senal inestable no arranca.
suelo(1, 1); orden({'accion': 'aleatoria'}); assert r.limpiando and r.m.nivel_hueco == [0, 0]
correr(400); assert ruedas() == (A, A)
suelo(0, 1); correr(100); assert ruedas()[0] + ruedas()[1] <= 0
orden({'accion': 'parar'}); suelo(SUELO, SUELO)
class Baila:
    n = 0
    def value(s): Baila.n += 1; return Baila.n % 2
real = r.m.suelo[0]; r.m.suelo[0] = Baila()
orden({'accion': 'aleatoria'}); assert not r.limpiando
r.m.suelo[0] = real
bien('calibracion: da igual activo a 0 o a 1; senal inestable -> no arranca')

# Parar, minutos basura, ordenes desconocidas o ilegibles.
orden({'accion': 'aleatoria', 'minutos': 'mucho'}); assert r.dur == 30 * 60000
correr(300); orden({'accion': 'parar'}); assert not r.limpiando and ruedas() == (0, 0)
bien('"parar" para; minutos basura -> 30')
for m in ({'accion': 'calibrar_pared'}, {'accion': 'lidar'}, {'accion': 'avanzar', 'ms': 'x'}, {'minutos': 5}, [1, 2], 7):
    r.al_mensaje(b'comando', json.dumps(m).encode())
r.al_mensaje(b'comando', b'\xff{no json')
correr(500); assert not r.limpiando and ruedas() == (0, 0)
for m in (999, 0, -5, None, 2.7):
    orden({'accion': 'aleatoria', 'minutos': m}); assert 1 <= r.dur // 60000 <= 120; orden({'accion': 'parar'})
bien('ordenes desconocidas/ilegibles: no se mueve; minutos fuera de rango se recortan')

# Tiempo cumplido.
orden({'accion': 'aleatoria', 'minutos': 1}); correr(61000); assert not r.limpiando and ruedas() == (0, 0)
bien('tiempo cumplido: se para sola')

# Telemetria: claves exactas y tipos que acepta el zod de apps/api/src/telemetria.ts.
distancias(12.3, None, 250)
correr(1000)
t = publicados('telemetria')[-1]
assert set(t) == {'robot_id', 'distancias_cm', 'bateria_v', 'bateria_porcentaje', 'motores', 'espnow', 'suelo'}, set(t)
assert t['robot_id'] == cfg.ROBOT_ID
assert set(t['distancias_cm']) == {'izquierdo', 'central', 'derecho'}
for v in t['distancias_cm'].values(): assert v is None or (type(v) in (int, float) and 0 <= v <= 400), v
assert t['distancias_cm']['central'] is None and t['distancias_cm']['izquierdo'] == 12.3
assert type(t['bateria_v']) is float and 0 <= t['bateria_v'] <= 20
assert type(t['bateria_porcentaje']) is int and 0 <= t['bateria_porcentaje'] <= 100
assert set(t['motores']) == {'izquierda_pwm', 'derecha_pwm'}
for v in t['motores'].values(): assert type(v) is int and -255 <= v <= 255
assert set(t['espnow']) == {'mensajes_recibidos', 'mensajes_invalidos'}
assert t['suelo'] == {'izquierdo': False, 'derecho': False}
suelo(HUECO, SUELO); correr(600); assert publicados('telemetria')[-1]['suelo'] == {'izquierdo': True, 'derecho': False}
suelo(SUELO, SUELO); distancias()
for t in publicados('telemetria'):
    for v in t['motores'].values(): assert type(v) is int and -255 <= v <= 255
print('   telemetria:', json.dumps(publicados('telemetria')[-1]))
bien('telemetria con las claves y tipos del backend')

# Los HC-SR04 nunca se disparan con menos de 62 ms entre si.
disparos = []
orig = r.s.medir_uno
r.s.medir_uno = lambda: (disparos.append(RELOJ[0]), orig())
orden({'accion': 'aleatoria'}); correr(2000); orden({'accion': 'parar'}); correr(1000)
r.s.medir_uno = orig
assert min(b - a for a, b in zip(disparos, disparos[1:])) >= cfg.PAUSA_ENTRE_SENSORES_MS
bien('ultrasonidos: >= 62 ms entre disparos, limpiando y quieto')

# Memoria de bordes: despacio tras un borde, cada escape gira mas, sin pista se aleja del
# ultimo borde, y pasada la memoria vuelve a la velocidad normal.
orden({'accion': 'aleatoria', 'minutos': 5}); distancias(); suelo(SUELO, SUELO); correr(400)
assert ruedas() == (A, A)
def escape(i, d):
    suelo(i, d); correr(250); suelo(SUELO, SUELO); g = []
    for _ in range(300):
        r.vuelta(); RELOJ[0] += 5; g.append(ruedas())
    return g
giro_der = lambda g: sum(1 for i, d in g if i > 0 > d)
g1 = escape(HUECO, SUELO); assert ruedas() == (AC, AC), ruedas()
g2 = escape(HUECO, SUELO); assert giro_der(g2) > giro_der(g1), (giro_der(g1), giro_der(g2))
g3 = escape(HUECO, HUECO)  # de frente y distancias iguales: lejos del ultimo borde (izq)
assert giro_der(g3) and not any(i < 0 < d for i, d in g3)
correr(nav.MEMORIA_BORDE_MS + 500); assert r.limpiando and ruedas() == (A, A), ruedas()
orden({'accion': 'parar'})
bien('memoria de bordes: cautela, escapes crecientes, se aleja del ultimo borde, olvida')

# IRQ del suelo: corta el avance sin esperar al bucle; un flanco falso (errata GPIO36) no.
orden({'accion': 'aleatoria'}); correr(400); assert ruedas() == (A, A)
irq = machine.PINES[PI].irq_handler
irq(machine.PINES[PI]); assert ruedas() == (A, A)
suelo(HUECO, SUELO); irq(machine.PINES[PI]); assert sum(ruedas()) <= 0, ruedas()
suelo(SUELO, SUELO); orden({'accion': 'parar'}); correr(20)
bien('IRQ del suelo: corta al instante; flanco falso ignorado')

# Freno: 0 = IN1=IN2=1 (short brake); invertir pasa antes por FRENO_CAMBIO_MS frenado.
for a, b, _, _, _ in r.m.ruedas: assert a.v == 1 and b.v == 1
r.m.mover(150, 150); r.m.mover(-150, -150); assert ruedas() == (0, 0)
RELOJ[0] += cfg.FRENO_CAMBIO_MS; r.m.vigilar(); assert ruedas() == (-150, -150)
r.m.mover(0, 0)
bien('freno en corto y pausa antes de invertir (brownout)')

# Pines del suelo como el firmware de referencia (IR_IZQUIERDO = 35, IR_DERECHO = 36).
assert dict(cfg.SENSORES_SUELO) == {'izquierdo': 35, 'derecho': 36}
assert PI == 35 and PD == 36
bien('pines de suelo = referencia (izq 35, der 36)')

# Maniobras del mapeo (reconocer habitacion, calibraciones): ordenes de apps/api/src/lidar/mapeo.ts.
suelo(SUELO, SUELO); distancias(); orden({'accion': 'parar'}); correr(200)
n0 = len(c.publicados)
orden({'accion': 'barrer', 'pwm': 140, 'ms': 2000, 'sentido': 1})
assert r.man == 'barrer' and ruedas() == (127, -127), ruedas()
assert publicados('lidar')[-1]['estado'] == 'barrer'
correr(2100)
assert r.man is None and ruedas() == (0, 0)
lotes = [json.loads(m) for t, m, _ in c.publicados[n0:] if t.endswith(b'barrido')]
assert lotes[-1]['fin'] and all(l['modo'] == 'barrer' for l in lotes)
assert [l['lote'] for l in lotes] == list(range(len(lotes)))
ms = [x for l in lotes for x in l['muestras']]
assert len(ms) >= 8 and all(len(x) == 4 and 0 <= x[0] <= 2000 for x in ms), ms
assert publicados('lidar')[-1]['estado'] == 'inactivo'
orden({'accion': 'girar', 'pwm': 100, 'sentido': -1, 'ms': 600}); assert ruedas() == (-100, 100)
correr(700); assert r.man is None
orden({'accion': 'avanzar', 'pwm': 180, 'ms': 5000}); assert ruedas() == (180, 180)
distancias(100, 20, 100); correr(1000)
assert r.man == 'avanzar', 'pared a 20 cm: en la caja de 70 cm sigue avanzando'
distancias(100, 8, 100); correr(1000)
assert r.man is None and ruedas() == (0, 0) and publicados('barrido')[-1]['fin'], 'pared delante: fin'
distancias(); orden({'accion': 'calibrar_giro', 'ms': 5000}); correr(100); suelo(HUECO, SUELO); correr(300)
assert r.man == 'calibrar_giro' and ruedas() == (127, -127), 'hueco: el giro en el sitio sigue'
orden({'accion': 'parar'}); correr(200)
orden({'accion': 'avanzar', 'ms': 5000}); correr(100)
assert r.man is None and ruedas() == (0, 0), 'hueco: la recta se cierra'
suelo(SUELO, SUELO); correr(200)
orden({'accion': 'limpiar', 'pwm': 180, 'ms': 2000}); correr(400)
assert r.man == 'limpiar' and ruedas() == (A, A), ruedas()
correr(2000); assert r.man is None and ruedas() == (0, 0)
orden({'accion': 'barrer', 'ms': 5000}); r.c = None; correr(20); r.c = c
assert r.man is None and ruedas() == (0, 0), 'sin servidor: la maniobra para'
orden({'accion': 'aleatoria'}); correr(20); orden({'accion': 'avanzar', 'ms': 1000})
assert not r.limpiando and r.man == 'avanzar'; orden({'accion': 'parar'}); correr(200)
bien('maniobras del mapeo: barrer/girar/avanzar/limpiar/calibrar, lotes en barrido, paran solas')

# LED (GPIO33): muestreado a lo largo de un ciclo de 1800 ms, cuenta los destellos.
LED_PIN = machine.PINES[cfg.PIN_LED]
def destellos():
    while RELOJ[0] % 500 != 495:  # justo antes de un periodo del parpadeo (250+250 ms)
        r.vuelta(); RELOJ[0] += 5
    vals = []
    for _ in range(361):
        r.vuelta(); vals.append(LED_PIN.v); RELOJ[0] += 5
    if all(vals[1:]): return 'fijo'
    return sum(1 for a, b in zip(vals, vals[1:]) if a == 0 and b == 1)
suelo(SUELO, SUELO); distancias(); orden({'accion': 'parar'})
assert r.c and destellos() == 'fijo', 'en linea quieto: fijo'
orden({'accion': 'aleatoria', 'minutos': 5}); correr(200)
assert destellos() == 'fijo', 'en linea limpiando: fijo'
orden({'accion': 'parar'})
c = r.c; network.WLAN.ok = False
d = destellos(); assert r.c is None and d == 4, 'sin wifi: parpadeo 250 ms (%r)' % d
r.c = c; network.WLAN.ok = True; r.sin_servidor = None
assert destellos() == 'fijo'
bien('LED: fijo en linea, parpadeo sin wifi')

# Sin bloqueos: limpiando, NINGUNA vuelta duerme (solo calibrar al empezar). Con el reloj
# virtual cualquier sleep_ms se veria aqui.
dormidas = []
time.sleep_ms = lambda ms: dormidas.append(ms) or dormir(ms)
orden({'accion': 'aleatoria'}); dormidas.clear()
for paso in (lambda: distancias(), lambda: distancias(80, nav.FRENTE - 8, 30), lambda: distancias(nav.LATERAL - 3, 100, 100),
             lambda: suelo(HUECO, SUELO), lambda: suelo(SUELO, SUELO), lambda: distancias(BLOQ, BLOQ, BLOQ)):
    paso(); correr(800)
assert dormidas == [], dormidas
time.sleep_ms = dormir; orden({'accion': 'parar'}); suelo(SUELO, SUELO); distancias()
bien('sin bloqueos: limpiando no hay ningun sleep en el bucle')

# Velocidad: AVANCE (PWM real) por debajo de la de antes (165) y nunca bajo el minimo.
import motores
real_pwm = lambda v: cfg.PWM_MINIMO + v * (cfg.PWM_MAXIMO - cfg.PWM_MINIMO) / cfg.PWM_MAXIMO
assert real_pwm(nav.AVANCE) < 145 and real_pwm(nav.AVANCE_CAUTELA) < real_pwm(nav.AVANCE)
assert motores._duty(1, 0.5) == int(cfg.PWM_MINIMO * 65535 / cfg.PWM_MAXIMO), 'bajo el minimo zumba'
assert motores._duty(0, 1) == 0
bien('velocidad: avance ~140 PWM, cautela menos, nunca bajo PWM_MINIMO')

# Bateria: llena -> PWM mas bajo (misma velocidad); gastada o ADC roto -> sin escala.
def duty_avance(v):
    r.m.bateria(v); r.m.mover(nav.AVANCE, nav.AVANCE)
    RELOJ[0] += cfg.FRENO_CAMBIO_MS; r.m.vigilar()  # pasa el freno de la parada anterior
    return r.m.ruedas[0][2].duty, r.m.ruedas[1][2].duty
d84, d74, d66, d0 = duty_avance(8.4), duty_avance(7.4), duty_avance(6.6), duty_avance(0.3)
assert d84[0] < d74[0] == d66[0] == d0[0], (d84, d74, d66, d0)
assert abs(d84[0] / d74[0] - 7.4 / 8.4) < 0.01
d = duty_avance(7.4)[0]
r.m.bateria(8.4); assert r.m.ruedas[0][2].duty < d, 'la escala no se aplico a la orden en marcha'
bien('bateria: con 8.4 V el PWM baja a x0.88, con <= 7.4 V o ADC roto no')

# Bateria simulada: BATERIA_SIMULADA_PCT al arrancar, -1% cada BATERIA_SIMULADA_MIN, nunca < 0.
antes, RELOJ[0] = RELOJ[0], 0
cfg.BATERIA_SIMULADA_PCT, cfg.BATERIA_SIMULADA_MIN = 30, 3
assert r.s.bateria() == (7.14, 30)
RELOJ[0] = 3 * 60000 - 1; assert r.s.bateria()[1] == 30
RELOJ[0] = 3 * 60000; assert r.s.bateria()[1] == 29
RELOJ[0] = 30 * 3 * 60000; assert r.s.bateria() == (6.6, 0)
RELOJ[0] = 99 * 3 * 60000; assert r.s.bateria()[1] == 0
cfg.BATERIA_SIMULADA_PCT = None; assert r.s.bateria()[0] > 7  # real: el ADC falso del PC
RELOJ[0] = antes
bien('bateria simulada: 30% y -1% cada 3 min hasta 0; None = lectura real')

# Recta: con AJUSTE 1.0 las dos ruedas iguales; con AJUSTE_IZQUIERDA 0.9 la izquierda 10% menos.
r.m.bateria(7.4); r.m.mover(nav.AVANCE, nav.AVANCE)
assert r.m.ruedas[0][2].duty == r.m.ruedas[1][2].duty
a, b, p, inv, _ = r.m.ruedas[0]; r.m.ruedas[0] = (a, b, p, inv, 0.9); r.m.mover(0, 0)
RELOJ[0] += cfg.FRENO_CAMBIO_MS; r.m.mover(nav.AVANCE, nav.AVANCE)
assert abs(r.m.ruedas[0][2].duty / r.m.ruedas[1][2].duty - 0.9) < 0.01
r.m.ruedas[0] = (a, b, p, inv, 1.0); r.m.mover(0, 0); correr(100)
bien('recta: AJUSTE_IZQUIERDA/DERECHA corrigen la desviacion')

# Socket: el setblocking(True) de umqtt (= sin limite) pasa a ser "con limite", corto limpiando.
class Crudo:
    t = []
    def settimeout(s, x): Crudo.t.append(x)
class Tls:
    def write(s, *a): return len(a[0])
r.red = robot._Red(Tls(), Crudo())
correr(20); r.red.setblocking(True); assert Crudo.t[-1] == cfg.TIMEOUT_RED_QUIETO_S
orden({'accion': 'aleatoria'}); correr(20); r.red.setblocking(True)
assert Crudo.t[-1] == cfg.TIMEOUT_RED_LIMPIANDO_S
r.red.setblocking(False); assert Crudo.t[-1] == 0 and r.red.write(b'abc') == 3
orden({'accion': 'parar'}); r.red = None
bien('socket: setblocking(True) de umqtt nunca es "esperar para siempre"')

# Servidor perdido: limpiando sigue sola; quieto se reinicia a los 15 s.
orden({'accion': 'aleatoria'}); r.c = None; correr(20000); assert r.limpiando
r.terminar('prueba')
try:
    correr(robot.REINICIO_SIN_SERVIDOR_MS + 200); raise AssertionError('no reinicio')
except machine.Reinicio:
    pass
bien('sin servidor: limpiando sigue; quieto -> machine.reset() a los 15 s')

# main.py de verdad: orden de arranque, LWT, estado retenido, suscripcion, WDT y bucle.
def arrancar(ms):
    simple.ULTIMO[:] = []; machine.FEEDS[0] = 0; network.WLAN.ok = False  # reinicio = radio apagada
    FIN[0] = RELOJ[0] + ms
    try:
        exec(compile(open(os.path.join(F3, 'main.py'), encoding='utf-8').read(), 'main.py', 'exec'), {'__name__': '__main__'})
    finally:
        FIN[0] = None

machine.ECO.clear(); suelo(SUELO, SUELO)
simple.ENTRADA[:] = [json.dumps({'accion': 'aleatoria', 'minutos': 3}).encode()]
try:
    arrancar(3000); raise AssertionError('main.py termino')
except Fin:
    pass
m = simple.ULTIMO[0]
pre = ('roomba/%s/' % cfg.ROBOT_ID).encode()
assert m.lw == (pre + b'estado', json.dumps({'en_linea': False}), True)
assert m.subs == [pre + b'comando'] and m.kw['ssl'] is True and m.kw['keepalive'] == 10
assert m.publicados[0] == (pre + b'estado', json.dumps({'en_linea': True, 'firmware': cfg.VERSION_FIRMWARE}), True)
lat = [json.loads(x) for t, x, _ in m.publicados if t == pre + b'lidar']
assert lat[0]['estado'] == 'inactivo' and lat[-1]['estado'] == 'aleatoria', lat
assert any(t == pre + b'telemetria' for t, _, _ in m.publicados)
assert machine.FEEDS[0] > 100
assert machine.TIMEOUTS_WDT[-2:] == [30000, cfg.WDT_MARCHA_MS], machine.TIMEOUTS_WDT
assert 'umqtt.simple' in sys.modules and sys.modules['umqtt.simple'].socket.__name__ == '_Socket'
bien('main.py: WiFi -> TLS (LWT, suscripcion, estado retenido) -> robot, WDT alimentado, orden por MQTT')

simple.FALLA[0] = True
try:
    arrancar(30000); raise AssertionError('no reinicio')
except machine.Reinicio:
    pass
bien('main.py sin broker: arranca quieto y se reinicia a los ~15 s')
simple.FALLA[0] = False
network.CONECTA[0] = False
try:
    arrancar(40000); raise AssertionError('no reinicio')
except machine.Reinicio:
    pass
bien('main.py sin WiFi: tambien se reinicia (y el WDT no salta antes)')

print('TODO OK (%d comprobaciones)' % len(ok))
