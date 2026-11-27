# Prueba de punta a punta de firmware_beta en el PC: el ModoLidar de verdad con reloj virtual
# y pines falsos (machine.py y network.py de esta carpeta). Lo que comprueba es lo que no puede
# fallar: con un hueco delante NUNCA avanza, escapa hacia el lado bueno, levantado se para, y
# una maniobra del dashboard contra un escalon se cierra sola.
#
#   python -I firmware_beta/prueba_pc/prueba_aleatoria.py
#
# Esta carpeta NO se sube al ESP32.
import os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__))
BETA = os.path.dirname(AQUI)
sys.path[:0] = [AQUI, BETA]
RELOJ=[0]
time.ticks_ms=lambda: RELOJ[0]
time.ticks_diff=lambda a,b: a-b
def dormir(ms): RELOJ[0]+=ms
time.sleep_ms=dormir; time.sleep_us=lambda us: None
src=open(os.path.join(BETA, 'main.py'),encoding='utf-8').read().rsplit('\nmain()',1)[0]
g={'__name__':'beta'}; exec(compile(src,'main.py','exec'),g)
import configuracion as cfg
m=g['ModoLidar']()
publicados=[]
m.publicar=lambda t,d: publicados.append((t,d))
pi,pd=m.suelo.pines['izquierdo'],m.suelo.pines['derecho']
SUELO=1-cfg.SUELO_NIVEL_HUECO; HUECO=cfg.SUELO_NIVEL_HUECO
pi.v=pd.v=SUELO
def correr(ms):
    fin=RELOJ[0]+ms
    while RELOJ[0]<fin:
        m.motores.vigilar_suelo(); m.paso(); RELOJ[0]+=5
def ruedas(): e=m.motores.obtener_estado(); return e['izquierda_pwm'],e['derecha_pwm']

m.ejecutar({'accion':'aleatoria','minutos':2})
assert m.accion=='aleatoria' and m.duracion_ms==120000
correr(300); assert ruedas()[0]>0 and ruedas()[0]==ruedas()[1], ('avanza recto', ruedas())

# Escalon delante a la izquierda: nunca debe seguir avanzando.
pi.v=HUECO
correr(60)
iz,de=ruedas(); assert (iz+de)/2<=0, ('con hueco delante no avanza', iz, de)
correr(120); assert ruedas()[0]<0 and ruedas()[1]<0, ('se aleja hacia atras', ruedas())
pi.v=SUELO  # al retroceder el sensor vuelve al suelo
NA=sys.modules['navegacion'].NavegacionAleatoria
atras,giro=NA.ESCAPE_BORDE_MS[0]
correr(atras-120)
iz,de=ruedas(); assert iz>0>de, ('gira a la derecha, lejos del hueco', iz, de)
correr(giro+300)
assert ruedas()[0]>0 and ruedas()[0]==ruedas()[1], ('retoma el avance', ruedas())
assert m.accion=='aleatoria', 'la limpieza sigue'

# La telemetria lleva el estado del suelo para el widget del dashboard.
m.publicar=lambda t,d: publicados.append((t,d))
assert m.suelo.estado()=={'izquierdo':False,'derecho':False}, m.suelo.estado()

# Sin red: sigue limpiando (y no manda lotes de mapa en ningun momento).
assert not any(t==g['TOPIC_BARRIDO'] for t,_ in publicados), 'aleatoria no publica barridos'

# Levantado: los dos sin suelo mas de SIN_SUELO_PARA_MS -> se para.
pi.v=pd.v=HUECO
correr(g['SIN_SUELO_PARA_MS']+1500)
assert m.accion is None and ruedas()==(0,0), ('levantado: se para', m.accion, ruedas())

# Parar desde el dashboard.
pi.v=pd.v=SUELO
m.ejecutar({'accion':'aleatoria'}); correr(200); assert m.accion=='aleatoria' and m.duracion_ms==30*60000
m.ejecutar({'accion':'parar'}); assert m.accion is None and ruedas()==(0,0)

# Minutos basura: no revienta, usa 30.
m.ejecutar({'accion':'aleatoria','minutos':'mucho'}); assert m.duracion_ms==30*60000
# Tiempo agotado: se para sola.
m.duracion_ms=1000; correr(1100); assert m.accion is None

# Una maniobra del dashboard (avanzar) contra un escalon se cierra sola.
m.ejecutar({'accion':'avanzar','ms':5000,'pwm':150})
correr(100); pd.v=HUECO; correr(200)
assert m.accion is None and ruedas()==(0,0), ('avanzar hacia hueco: fin', m.accion, ruedas())
print('ok: limpieza aleatoria y anticaidas, de punta a punta')
