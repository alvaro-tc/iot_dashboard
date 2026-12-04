# Pruebas de firmware_3 en el robot (ESP32 clasico)

Objetivo: comprobar en el robot de verdad los arreglos de 1.3.0-f3 contra las caidas y el cuelgue
al evitar un borde (socket bloqueado de umqtt, brownout al invertir, WDT de 30 s, rueda libre).
Orden: de lo mas seguro a lo mas arriesgado. No pases de fase con un FALLO pendiente.
Nunca una escalera de verdad como primera prueba de bordes.

## 0. Requisitos y despliegue

Antes de tocar el robot, la prueba de PC:

```sh
python -I firmware_3/prueba_pc/prueba.py     # tiene que acabar en "TODO OK (N comprobaciones)"
```

- [ ] Version de MicroPython (apuntala en el registro de resultados; 1.22 o mas nueva):
      `mpremote connect COM5 exec "import sys; print(sys.implementation)"`
- [ ] umqtt.simple instalado: `mpremote connect COM5 fs ls lib` muestra `umqtt`.
      Si no: `mpremote connect COM5 mip install umqtt.simple`
- [ ] Desplegar (NUNCA copiar `prueba_pc/`, sus falsos de machine/network/umqtt taparian los reales):

```sh
mpremote connect COM5 fs cp firmware_3/*.py : + reset
```

OJO con el WDT: en cuanto mpremote corta el programa, el WDT ya no se alimenta y la placa se
reinicia sola (30 s al arrancar, 5 s ya conectada). Si un `fs cp` se corta a medias, arrancar
SIN main.py (sin WDT) y copiar con calma:

```sh
mpremote connect COM5 exec "import os; os.rename('main.py', 'main_off.py')" + reset
mpremote connect COM5 fs cp firmware_3/*.py : + fs rm :main_off.py + reset
```

Ese mismo truco (solo el primer comando) es el modo banco de la fase 1: placa sin bucle ni WDT.

- [ ] Registro de la placa (`registro.txt`, se borra al arrancar si pasa de 8000 bytes: guardalo
      tras cada fase):

```sh
mpremote connect COM5 fs cat registro.txt
mpremote connect COM5 fs cp :registro.txt registro_fase2.txt   # copia en el PC
mpremote connect COM5 fs rm :registro.txt                       # empezar limpio
```

  Cada linea empieza por los segundos desde el arranque. Lo que hay que buscar:
  `arranque 1.3.0-f3 causa N servidor True/False`, `mqtt caido: ...`, `wdt sigue en 30 s`,
  `limpieza N min`, `fin: <motivo>`, `sin servidor: reinicio`, `sensores de suelo inestables`.
  Un `fs cat` tambien corta el programa: la placa se reinicia a los ~5 s y deja un `causa 3`
  que NO cuenta como fallo.

- [ ] Que significa `causa N` (`machine.reset_cause()` en el ESP32):

| N | Constante | Significa |
|---|---|---|
| 1 | PWRON_RESET | encendido... O BROWNOUT (MicroPython no los distingue). Un 1 sin haber tocado el interruptor = brownout |
| 2 | HARD_RESET | boton EN |
| 3 | WDT_RESET | el watchdog: algo se colgo > WDT_MARCHA_MS (o mpremote corto el programa) |
| 4 | DEEPSLEEP_RESET | no se usa |
| 5 | SOFT_RESET | `machine.reset()` (el "sin servidor: reinicio") o un panic |

  Con USB conectado y `mpremote connect COM5 repl` abierto, un brownout ademas imprime
  `Brownout detector was triggered`.

- [ ] RAM libre con el TLS abierto. Con el robot conectado (dashboard en linea):
      `mpremote connect COM5 repl`, Ctrl-C y teclear rapido (hay 5 s) `gc.collect(); gc.mem_free()`.
      PASA: > 30000. Apuntalo; si baja de 25000 el TLS se puede colgar al conectar.

## 1. Banco (ruedas en el aire)

Robot sobre libros/cajas con las ruedas al aire. Para que el TCRT5000 vea "suelo", una tira del
suelo real (carton, baldosa, trozo de alfombra) debajo de los sensores, a la altura de siempre.
Quitar la tira = borde. Manos lejos de las ruedas.

### 1a. REPL sin WDT (main.py renombrado, ver fase 0)

```python
import time, configuracion as cfg
from machine import Pin
from motores import Motores
m = Motores()
m.calibrar()            # con la tira puesta: True e imprime "altos [x, y] /31"
def ir(i, d, ms):       # como el bucle de robot.py: vigilar() en cada vuelta
    m.mover(i, d); t = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t) < ms:
        m.vigilar(); time.sleep_ms(5)
```

- [ ] Freno en corto: `ir(255, 255, 1500); m.mover(0, 0)`. PASA: la rueda para en seco (< 1/4
      de vuelta). Con `m.mover(0, 0)` la rueda girada a mano cuesta; con
      `Pin(cfg.PIN_STBY, Pin.OUT).value(0)` gira libre (eso era la rueda libre de antes).
      Volver a poner STBY a 1 (`Pin(cfg.PIN_STBY, Pin.OUT).value(1)`).
- [ ] Freno de 80 ms antes de invertir: `ir(255, 255, 800); ir(-255, -255, 800)`. PASA: se ve
      (video lento del movil) una parada breve antes de cambiar de sentido.
- [ ] Brownout A/B: `for _ in range(20): ir(255, 255, 600); ir(-255, -255, 600)`.
      PASA: 20 cambios sin reinicio (el REPL no se cae). Luego `cfg.FRENO_CAMBIO_MS = 0` y
      repetir: si ahora reinicia, el brownout era la causa y el freno lo arregla. Si reinicia
      incluso con 80, ver tabla de la fase 5. Volver a `cfg.FRENO_CAMBIO_MS = 80`.
      Repetir el bucle con el robot EN EL SUELO (mas corriente que al aire).
- [ ] IRQ del suelo sin bucle: `m.mover(150, 150); time.sleep(10)` (nadie llama a vigilar).
      Quitar la tira de debajo del sensor IZQUIERDO (GPIO36). PASA: las ruedas paran al
      instante. Repetir con el DERECHO (GPIO35). Sin IRQ seguirian girando los 10 s.
- [ ] Flancos falsos del GPIO36 por el ADC (errata 3.11), tira puesta:
```python
from sensores import Sensores
s = Sensores(); m.mover(150, 150)
for _ in range(500): s.bateria()
print(m.hueco, m.izq, m.der)
```
      PASA: las ruedas no paran en ningun momento y sale `[False, False] 150 150`.
- [ ] Calibracion en cada suelo (baldosa, madera, alfombra clara, ALFOMBRA OSCURA): robot apoyado
      en el suelo de verdad, `m.calibrar()`. PASA: `True` y cada valor de `altos` cerca de 0 o de
      31 (>= 26 o <= 5). Luego levantar el morro 3-4 cm y `print([p.value() for p in m.suelo])`:
      tiene que salir lo contrario que en el suelo. Si la alfombra oscura sale como hueco, girar
      el potenciometro del TCRT hasta que la alfombra sea suelo y 3-4 cm de aire sea hueco.
      Si no hay punto que cumpla las dos, esa alfombra queda fuera (apuntalo).
- [ ] Latencia: video lento de `m.mover(150, 150)` y quitar la tira. PASA: < 50 ms (pocos
      fotogramas a 240 fps) desde que se aparta la tira hasta que la rueda para.

Al acabar, volver a poner main.py:
`mpremote connect COM5 fs cp firmware_3/main.py : + fs rm :main_off.py + reset`

### 1b. Firmware completo en el banco (con dashboard)

- [ ] Arranque: registro con `arranque 1.3.0-f3 causa ... servidor True` y SIN `wdt sigue en 30 s`
      (si sale, esta MicroPython no deja cambiar el WDT: actualizar MicroPython).
- [ ] WDT de 5 s de verdad: `mpremote connect COM5 repl`, Ctrl-C y cronometrar. PASA: se reinicia
      a los ~5 s (no a los 30) y el registro dice `causa 3`.
- [ ] Quieto al arrancar: ruedas paradas hasta la orden. LED (GPIO33): 2 destellos cada ~2 s.
- [ ] LED: levantar el robot quieto -> 4 destellos; apoyarlo -> 2. Limpiando -> fijo. Con el
      cable DO de un TCRT suelto al arrancar o al empezar -> 3 destellos y no limpia.
- [ ] LADO de los sensores de suelo (el escape depende de esto): robot quieto, quitar la tira
      SOLO del izquierdo -> el widget de suelo marca IZQUIERDO. Si marca el derecho, intercambiar
      35 y 36 en SENSORES_SUELO (configuracion.py) y repetir.
- [ ] Recta (en el suelo, 2 m de pasillo despejado, sin nada a < 25 cm de los lados): limpieza
      de 1 min y medir cuanto se aparta de la linea a los 2 m. PASA: < 10 cm. Si se va a la
      derecha, AJUSTE_IZQUIERDA = 0.95 (luego 0.92, 0.90...); a la izquierda, AJUSTE_DERECHA.
      Repetir con la bateria baja: si cambia mucho, es la bateria y no el ajuste.
- [ ] "Limpieza aleatoria" (2 min) desde el dashboard con la tira puesta: avanzan las dos.
- [ ] Mano a 20 cm del central: gira. Mano a 10 cm del izquierdo: curva a la derecha.
- [ ] Quitar la tira de un lado: retrocede, gira hacia el otro lado, retoma MAS LENTO
      (AVANCE_CAUTELA) y a los ~8 s sin bordes vuelve a la velocidad normal.
- [ ] Quitar la tira de un lado y NO devolverla: 3 escapes y para con `fin: no sale del borde`.
- [ ] Quitar la tira de los dos lados: para (`fin: levantado` o `fin: no sale del borde`).
- [ ] "Parar" desde el dashboard: para al momento. Limpieza de 1 min: `fin: tiempo cumplido`.
- [ ] Telemetria en el dashboard: el widget de suelo marca el lado sin tira.

## 2. Red mala (en el banco)

El cuelgue era un publish esperando a la red con las ruedas avanzando. Limpieza de 2 min desde el
dashboard, tira puesta, y entonces:

- [ ] Apagar el hotspot del movil (o meter el movil en el microondas APAGADO, o alejar el
      robot). PASA: las ruedas siguen como si nada, mano delante y tira quitada siguen
      funcionando, y en el registro aparece `mqtt caido: ...` sin `arranque` en medio.
- [ ] WiFi flojo (movil a 2 habitaciones): igual; un `causa 3` suelto aqui es el WDT haciendo su
      trabajo (mejor que colgado), pero apuntalo.
- [ ] Al acabar los 2 min: `fin: tiempo cumplido`, ~15 s quieto, `sin servidor: reinicio`,
      arranque con `causa 5 servidor False`, y asi cada ~25 s hasta que vuelve el WiFi.
- [ ] Encender el hotspot: en < 1 min el robot sale en linea en el dashboard (`servidor True`).
- [ ] En todo el registro de la fase: ningun `causa 1` ni `causa 3` que no hayas provocado tu.

## 3. Bordes controlados

Mesa con un cojin o caja de carton justo debajo del borde, alguien con la mano lista para
cogerlo, nada debajo que se rompa. Antes, medir D = distancia del sensor TCRT al eje de las
ruedas (el margen que hay). Marcas de cinta en la mesa cada 1 cm desde el borde.

- [ ] Borde recto, de frente, desde 50 cm, AVANCE (primer borde, sin memoria). Apuntar cuanto
      asoma el sensor sobre el borde al parar. PASA: asoma < D - 2 cm (ruedas bien apoyadas).
- [ ] Segundo borde antes de 8 s: ya va a AVANCE_CAUTELA. PASA: asoma menos que la primera vez.
- [ ] Borde en diagonal (45 grados) y casi paralelo (solo lo ve un sensor). PASA: igual.
- [ ] Esquina de la mesa apuntando ENTRE los dos sensores (el punto ciego). PASA: ninguna rueda
      cae; si cae, mover los sensores mas abiertos/adelante antes de seguir.
- [ ] Giros crecientes: 3 bordes seguidos (< 8 s entre ellos). Apuntar los grados de cada
      escape. Esperado ~70, ~120, ~180 (ajustar ESCAPE_BORDE_MS si no).
- [ ] Esquina de mesa (dos bordes): sale sin caer o para con `fin: no sale del borde`; nunca cae.
- [ ] Levantarlo limpiando (dedos fuera de las ruedas): para en <= 3 s.
- [ ] Registro: ningun `arranque` durante la fase (ni `causa 1` al invertir en el borde).

## 4. Prueba larga

Habitacion con obstaculos normales y, si hay, un escalon bajo o una alfombra oscura.
Limpieza de 30 min desde el dashboard; tu mirando, sin tocarlo.

- [ ] Contar: caidas, cuelgues (quieto con el dashboard congelado y sin reinicio), lineas
      `arranque` (y su causa), `mqtt caido`. PASA: 0 caidas, 0 cuelgues, 0 `causa 1`/`causa 3`.
- [ ] RAM despues (fase 0): sin bajar mas de ~5000 respecto a la de antes.
- [ ] Bateria baja: cuando el dashboard marque ~7.0 V, repetir el bucle de brownout de la fase 1
      en el suelo y dos bordes de la fase 3. Con la bateria baja el LM2596 se queda sin margen y
      el pico al invertir tumba antes al ESP32. PASA: sin `causa 1`.
- [ ] Solo despues de 3 sesiones limpias de fase 3 y 4: escalera, empezando con cojines en los
      primeros escalones y alguien abajo.

## 5. Calibracion

| Sintoma | Donde | Que cambiar |
|---|---|---|
| `causa 1` al invertir o escapar del borde | configuracion.py | subir FRENO_CAMBIO_MS (80 -> 150); si sigue, condensador 470-1000 uF en VM del TB6612 |
| `wdt sigue en 30 s` | - | actualizar MicroPython |
| `causa 3` con el WiFi bien | configuracion.py | subir WDT_MARCHA_MS (siempre > 4 x TIMEOUT_RED_QUIETO_S) |
| `mqtt caido` con el WiFi bien | configuracion.py | subir TIMEOUT_RED_LIMPIANDO_S (0.5 -> 1) |
| Se cuelga con el WiFi mal | configuracion.py | bajar TIMEOUT_RED_LIMPIANDO_S / WDT_MARCHA_MS |
| Para en juntas o rayas oscuras | configuracion.py | subir SUELO_LECTURAS (2 -> 3, max 5); potenciometro TCRT |
| Asoma demasiado al borde | configuracion.py / navegacion.py | bajar SUELO_LECTURAS a 1; bajar AVANCE_CAUTELA / AVANCE (`_real(...)`) |
| La alfombra oscura es "hueco" | TCRT5000 | potenciometro (fase 1a); si no hay punto, sin esa alfombra |
| `sensores de suelo inestables` | cableado | cable DO (GPIO 34-39 sin pull-up: 10k a 3.3 V), potenciometro |
| Va demasiado rapido | navegacion.py / configuracion.py | bajar AVANCE (`_real(140)` -> 125); o bajar VOLTAJE_REFERENCIA |
| Se desvia en recta | configuracion.py | AJUSTE_IZQUIERDA / AJUSTE_DERECHA (bajar el de la rueda rapida) |
| Escapa del borde HACIA el hueco | configuracion.py | intercambiar 35 y 36 en SENSORES_SUELO |
| Gira poco / mucho al escapar | navegacion.py | ESCAPE_BORDE_MS (segundo numero de cada par = ms de giro) |
| Vuelve al mismo borde enseguida | navegacion.py | subir MEMORIA_BORDE_MS (8000 -> 15000) |
| Va lento casi siempre | navegacion.py | bajar MEMORIA_BORDE_MS |
| `no sale del borde` en esquinas que si tienen salida | navegacion.py | subir MAX_INTENTOS (3 -> 4) |

Tras cada cambio: `python -I firmware_3/prueba_pc/prueba.py` (TODO OK) y volver a la fase donde fallo.

### Registro de resultados

MicroPython: ______  RAM libre conectado: ______  D (sensor-eje): ____ cm

| Fecha | Fase / prueba | Suelo | Bateria V | Resultado (PASA/FALLO) | Asoma (cm) | Lineas raras del registro | Cambio hecho |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
| | | | | | | | |
