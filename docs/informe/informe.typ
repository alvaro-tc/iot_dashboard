#import "@preview/cetz:0.3.2": canvas, draw
#import "@preview/cetz-plot:0.1.1": chart, plot

// ---------------------------------------------------------------------------
// Configuración general del documento
// ---------------------------------------------------------------------------
#set document(title: "Sistema IoT — Robot aspirador Roomba", author: "Álvaro")
#set page(
  paper: "a4",
  margin: (x: 2.2cm, y: 2.4cm),
  numbering: "1",
  number-align: center,
)
#set text(font: "New Computer Modern", size: 10.5pt, lang: "es")
#set par(justify: true, leading: 0.65em)
#set heading(numbering: "1.1")

#let acento = rgb("#EA580C")
#let tinta = rgb("#16202E")
#let suave = rgb("#FFF1E7")
#let verde = rgb("#047857")
#let ambar = rgb("#B45309")
#let rojo = rgb("#DC2626")

#show heading.where(level: 1): it => {
  pagebreak(weak: true)
  v(0.4em)
  text(size: 20pt, weight: "bold", fill: tinta)[#it]
  v(0.3em)
  line(length: 100%, stroke: 1.5pt + acento)
  v(0.6em)
}
#show heading.where(level: 2): it => {
  v(0.6em)
  text(size: 14pt, weight: "bold", fill: tinta)[#it]
  v(0.2em)
}
#show heading.where(level: 3): it => {
  v(0.4em)
  text(size: 11.5pt, weight: "bold", fill: acento.darken(10%))[#it]
  v(0.1em)
}

#let nota(cuerpo) = block(
  fill: suave, inset: 10pt, radius: 4pt, width: 100%,
  text(size: 9.5pt, fill: tinta, cuerpo),
)

#let figura(cuerpo, titulo: "", num: "") = figure(
  block(stroke: 0.5pt + rgb("#E7E2DD"), inset: 12pt, radius: 4pt, cuerpo),
  caption: titulo,
)

// Estilo de tabla compartido por todo el informe: encabezado oscuro, sin sombreado
// en las filas de datos, solo una línea fina entre filas.
#let filaEncabezado(..celdas) = table.header(
  ..celdas.pos().map(c => text(fill: white, weight: "bold", c))
)
#let tablaFill(x, y) = if y == 0 { tinta } else { white }
#let tablaStroke(x, y) = (
  bottom: if y == 0 { 1.5pt + acento } else { 0.5pt + rgb("#E2E8F0") },
)

// ---------------------------------------------------------------------------
// Portada
// ---------------------------------------------------------------------------
#page(numbering: none)[
  #v(0.6cm)
  #align(center)[
    #image("assets/ucb_logo.png", width: 58%)
  ]
  #v(0.9cm)
  #align(center)[
    #text(size: 15pt, weight: "bold", fill: tinta, tracking: 1pt)[INFORME]
    #v(0.2cm)
    #text(size: 13pt, weight: "bold", fill: acento, tracking: 1pt)[TERCERA EVALUACIÓN]
  ]
  #v(1cm)
  #align(center)[
    #line(length: 55%, stroke: 0.6pt + rgb("#CBD5E1"))
    #v(0.25cm)
    #text(size: 10.5pt, fill: rgb("#475569"))[ASIGNATURA]
    #v(0.1cm)
    #text(size: 15pt, weight: "bold", fill: tinta)[Internet de las Cosas]
    #v(0.25cm)
    #line(length: 55%, stroke: 0.6pt + rgb("#CBD5E1"))
  ]
  #v(0.9cm)
  #align(center)[
    #text(size: 10.5pt, fill: rgb("#475569"))[INTEGRANTES]
    #v(0.3cm)
    #text(size: 12.5pt, fill: tinta)[Álvaro Torrez]
    #v(0.15cm)
    #text(size: 12.5pt, fill: tinta)[Karen Vargas]
  ]
  #v(1.3cm)
  #align(center)[
    #grid(
      columns: (1fr, 1fr),
      row-gutter: 0.55cm,
      column-gutter: 1cm,
      [*Docente*], [Ing. Pamela Valenzuela],
      [*Carrera*], [Ingeniería de Sistemas],
      [*Fecha de entrega*], [27 de noviembre de 2026],
    )
  ]
  #v(1cm)
  #align(center)[
    #text(size: 11pt, weight: "bold", fill: tinta)[LA PAZ -- BOLIVIA]
    #v(0.1cm)
    #text(size: 11pt, fill: tinta)[2026]
  ]
]

#outline(title: "Índice", indent: auto)
#pagebreak()

// ===========================================================================
= Introducción

== Descripción general del proyecto

El proyecto se trata de realizar una aspiradora automática con componentes asequibles, que no
implique mucha inversión inicial. La solución terminó siendo un *robot aspirador doméstico de
tipo Roomba*, con un *ESP32 programado en MicroPython* como cerebro físico. El esfuerzo está
puesto en resolver bien lo esencial —*moverse, evitar obstáculos y no caerse*—: el robot
detecta paredes y muebles con tres sensores ultrasónicos, detecta escalones y bordes con dos
sensores infrarrojos que miran al suelo, decide por sí mismo cómo esquivarlos, y manda su
telemetría en vivo a un dashboard web para que se pueda ver, desde el navegador, qué está
haciendo en cada momento.

En esta tercera evaluación el circuito incorpora además el *motor de succión*: queda diseñado
y dimensionado dentro del circuito (rama de potencia, transistor de conmutación y pin de
control reservados), de modo que su integración física se reduce a montar el motor y
conectarlo en los bornes previstos.

== Planteamiento del problema

Los robots aspiradores comerciales con buena detección de obstáculos (sensores infrarrojos,
LIDAR, cámaras) tienen un costo que los vuelve poco accesibles para construir o reparar de
forma casera. El reto que plantea este proyecto es justamente el contrario: lograr una
aspiradora automática con *detección de obstáculos y de caídas confiable usando componentes lo
más asequibles posible* —sensores ultrasónicos HC-SR04 en lugar de LIDAR comercial, sensores
TCRT5000 en lugar de sensores de acantilado propietarios, un ESP32 en lugar de controladores
propietarios— sin que esa reducción de costo signifique un robot que choque contra todo o se
caiga por una escalera.

Con esa base de bajo costo funcionando, el problema se proyecta hacia una segunda etapa: la
posibilidad de incorporar un *mapeo casero* del entorno, construido con los mismos
componentes económicos, más preciso que el que dan tres sensores ultrasónicos fijos, sin
saltar directamente a un LIDAR comercial costoso.

== Objetivos

=== Objetivo general

Prototipar una aspiradora automática con componentes asequibles, sin comprometer la
detección de obstáculos ni la seguridad frente a caídas.

=== Objetivos específicos

- Seleccionar y justificar los sensores del nodo IoT (ultrasónicos, infrarrojos de suelo y
  medición de batería) y diseñar su circuito en Fritzing y Wokwi.
- Dejar diseñado el circuito de potencia del motor de succión, listo para su montaje.
- Diseñar la red IoT (topología, protocolos y seguridad del transporte) entre el robot, el
  servidor y el dashboard.
- Diseñar el esquema de base de datos (tablas, relaciones, índices y reglas de integridad)
  que respalde la telemetría del robot y el historial de sus sesiones de limpieza.
- Desarrollar el script MicroPython que lee los sensores y envía los datos al servidor.
- Implementar un front end con autenticación de usuarios, gestión de robots y un dashboard
  en tiempo real con gráficas interactivas.
- Generar registros de las sesiones en las que el robot recorrió la habitación, para poder
  consultarlas después.
- Definir y publicar la política de privacidad del servicio web.

== Alcance

En esta etapa se realiza un *prototipado real del robot*, no solo una simulación: el nodo
ESP32 con sus sensores ultrasónicos, sus sensores de suelo y sus dos motores, construido y
funcionando de forma física, publicando su telemetría por MQTT, junto con la base de datos
PostgreSQL, el sistema de autenticación propio, el dashboard en tiempo real con su historial,
la política de privacidad y una *beta de mapeo ultrasónico* de la habitación. El servicio
está *desplegado en un VPS*, accesible desde cualquier dispositivo con conexión a internet.

El *motor de succión* está dentro del alcance como *diseño eléctrico*: su rama de alimentación,
su transistor de conmutación y su pin de control están definidos en el circuito, pero el motor
aún no está montado en el chasis. Queda *fuera* del alcance de esta etapa —y así se deja
documentado en el propio código, sin simular hardware que no existe—: los cepillos, el sensor
de polvo, la estimación de posición por odometría (el robot no tiene encoders), giroscopio y
bumper, y cualquier estrategia de cobertura de limpieza.

=== Precisiones sobre la implementación actual

La evasión autónoma y el mapeo corresponden a una versión beta separada: el firmware clásico
recibe órdenes manuales por ESP-NOW, mientras que la beta recibe órdenes por MQTT e incorpora
navegación autónoma. Ambos firmwares comparten la protección anticaídas (`suelo.py`). El modo
denominado «LIDAR» en el código no utiliza un sensor láser; emplea los tres sensores
ultrasónicos del robot durante el giro del chasis. Sin encoders, la posición y el mapa son
estimaciones y no mediciones directas.

// ===========================================================================
= Diseño del circuito del nodo IoT

== Selección de sensores

Cada sensor responde a una necesidad concreta del robot aspirador y se eligió priorizando el
bajo costo, la disponibilidad en el mercado local y la compatibilidad eléctrica con el ESP32.

#figure(
  table(
    columns: (auto, 1fr, 1.2fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Sensor], [Especificación técnica], [Relevancia para el proyecto]),
    [*3× HC-SR04* \ (ultrasónico)],
    [Alimentación 5 V, 15 mA · onda de 40 kHz · rango 2–400 cm · resolución ≈ 3 mm · ángulo
     de detección ≈ 15° · salida por ancho de pulso (TRIG/ECHO)],
    [Mide la distancia a paredes y muebles en tres frentes (izquierdo −45°, central 0°,
     derecho +45°). Es la base de la evasión de obstáculos y del mapeo ultrasónico.],

    [*2× TCRT5000* \ (infrarrojo reflectivo, módulo con LM393)],
    [Emisor IR de 950 nm + fototransistor · distancia útil 1–25 mm · salida digital DO con
     umbral ajustable por potenciómetro · alimentación 3.3–5 V],
    [*Sensores anticaídas*: miran al suelo delante de cada rueda. Si el infrarrojo deja de
     rebotar hay un escalón o un borde, y el robot bloquea el movimiento que lo llevaría al
     hueco.],

    [*Divisor resistivo + ADC* \ (batería)],
    [ADC de 12 bits del ESP32 (GPIO 34) · divisor ≈ 100 kΩ / 30 kΩ (factor calibrado 4.4) ·
     promedio de 16 muestras],
    [Mide el voltaje de las dos celdas 18650 (6.6–8.4 V) y lo convierte a porcentaje, para
     saber cuánta autonomía queda en cada sesión de limpieza.],
  ),
  caption: [Sensores seleccionados, especificación y justificación.],
)

Junto a los sensores, el nodo tiene los siguientes actuadores y elementos de potencia:

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Componente], [Función]),
    [*ESP32* (DevKit, 240 MHz, Wi-Fi 2.4 GHz)], [Microcontrolador principal: corre
      MicroPython y coordina sensores, motores y comunicación],
    [*TB6612FNG* (puente H dual)], [Controla dirección y velocidad de los dos motorreductores
      por PWM a 20 kHz, con sentido independiente por rueda (1.2 A por canal)],
    [*2× motorreductores con ruedas*], [Tracción diferencial del robot],
    [*Motor de succión* (DC 7.4 V tipo 370 con turbina)], [Genera la depresión que aspira el
      polvo hacia el depósito. *Diseñado en el circuito, pendiente de montaje*],
    [*MOSFET IRLZ44N + diodo 1N5819*], [Conmutación de nivel lógico del motor de succión
      desde un pin del ESP32; el diodo absorbe el pico inductivo al apagar el motor],
    [*2× pilas 18650 + portapilas*], [Fuente de energía del robot (6.6–8.4 V, 2S)],
    [*LM2596*], [Regulador reductor que lleva la batería al riel de 5 V del ESP32, del driver
      y de los sensores],
  ),
  caption: [Actuadores y componentes de potencia del nodo IoT.],
)

== Diagrama del circuito

#figure(
  block(
    stroke: 0.5pt + rgb("#E7E2DD"), inset: 10pt, radius: 4pt, width: 100%,
    image("assets/diagrama-wokwi.png", width: 100%),
  ),
  caption: [Diagrama del circuito elaborado en Wokwi.],
)

#figure(
  block(
    stroke: 0.5pt + rgb("#E7E2DD"), inset: 10pt, radius: 4pt, width: 100%,
    image("assets/diagrama-fritzing.png", width: 100%),
  ),
  caption: [Diagrama de conexiones del robot elaborado en Fritzing.],
)

La siguiente tabla es la referencia completa de conexiones del nodo, tomada de
`firmware/configuracion.py`, incluyendo los sensores de suelo y el motor de succión
incorporados en esta evaluación:

#figure(
  table(
    columns: (auto, auto, 1fr),
    stroke: tablaStroke,
    inset: 6.5pt,
    fill: tablaFill,
    filaEncabezado([Elemento], [Pines ESP32], [Observaciones]),
    [HC-SR04 izquierdo], [TRIG 19 · ECHO 21], [ECHO a 5 V pasa por divisor a 3.3 V],
    [HC-SR04 central], [TRIG 5 · ECHO 18], [Ídem],
    [HC-SR04 derecho], [TRIG 22 · ECHO 23], [Ídem],
    [TCRT5000 izquierdo], [DO → GPIO 35], [Pin solo-entrada; el módulo trae su pull-up],
    [TCRT5000 derecho], [DO → GPIO 39], [Ídem],
    [TB6612FNG rueda izq.], [PWMA 25 · AIN1 26 · AIN2 27], [PWM 20 kHz],
    [TB6612FNG rueda der.], [PWMB 13 · BIN1 14 · BIN2 32], [Rueda montada en espejo
      (`INVERTIR_DERECHA = True`)],
    [TB6612FNG standby], [STBY 4], [Activo en alto],
    [Batería (ADC)], [GPIO 34], [Divisor resistivo, factor 4.4],
    [Motor de succión], [Puerta MOSFET ← GPIO 33], [*Reservado*: resistencia de puerta
      220 Ω y pull-down 10 kΩ; motor entre +BAT y drenador, diodo 1N5819 en antiparalelo],
  ),
  caption: [Tabla de conexiones del nodo IoT.],
)

=== Alimentación

La batería 2S (6.6–8.4 V) alimenta dos ramas separadas:

- *Rama de lógica (5 V)*: el LM2596 reduce la batería a 5 V para el ESP32 (que genera sus
  3.3 V con su propio regulador), los HC-SR04, los TCRT5000 y la lógica del TB6612FNG.
- *Rama de potencia (VBAT)*: el VM del TB6612FNG y el motor de succión se alimentan
  directamente de la batería. Así los picos de corriente de los motores no pasan por el
  LM2596 ni provocan reinicios del ESP32 por caída del riel de 5 V.

Todas las masas (batería, LM2596, driver, ESP32 y MOSFET) son comunes, condición necesaria
para que las señales PWM y la puerta del MOSFET tengan una referencia válida.

=== Motor de succión: listo para montar

#figura(
  titulo: [Etapa de potencia del motor de succión (conmutación low-side con MOSFET).],
  canvas(length: 0.6cm, {
    import draw: *
    let g = 1pt + tinta
    // +BAT arriba
    line((0, 8), (12, 8), stroke: g)
    content((0, 8.5), text(size: 7pt)[*+VBAT (7.4 V)*], anchor: "west")
    // Motor
    rect((5, 5), (7, 7), stroke: g, fill: suave, radius: 2pt)
    content((6, 6), text(size: 7pt)[*M* \ succión])
    line((6, 8), (6, 7), stroke: g)
    line((6, 5), (6, 3.6), stroke: g)
    // Diodo en antiparalelo
    line((6, 7.5), (9, 7.5), (9, 6.6), stroke: g)
    line((9, 5.4), (9, 4.3), (6, 4.3), stroke: g)
    rect((8.4, 5.4), (9.6, 6.6), stroke: g)
    content((9, 6), text(size: 6pt)[D])
    content((9.8, 6), text(size: 6.5pt)[1N5819], anchor: "west")
    // MOSFET
    rect((5, 2), (7, 3.6), stroke: g, fill: white, radius: 2pt)
    content((6, 2.8), text(size: 6.5pt)[IRLZ44N])
    line((6, 2), (6, 0.5), stroke: g)
    line((4, 0.5), (8, 0.5), stroke: 1.5pt + tinta)
    content((8.2, 0.5), text(size: 7pt)[GND común], anchor: "west")
    // Puerta
    line((5, 2.8), (2.6, 2.8), stroke: g)
    rect((1.4, 2.5), (2.6, 3.1), stroke: g)
    content((2, 3.5), text(size: 6pt)[220 Ω])
    line((1.4, 2.8), (0, 2.8), stroke: 1pt + acento)
    content((-0.2, 2.8), text(size: 7pt, fill: acento)[*GPIO 33*], anchor: "east")
    // Pull-down
    line((3.6, 2.8), (3.6, 2.2), stroke: g)
    rect((3.3, 1.2), (3.9, 2.2), stroke: g)
    content((3.1, 1.7), text(size: 6pt)[10 kΩ], anchor: "east")
    line((3.6, 1.2), (3.6, 0.5), stroke: g)
  }),
)

El motor de succión queda resuelto a nivel de circuito; su incorporación *solo requiere
montarlo y conectarlo* en los bornes previstos:

1. *Motor*: DC tipo 370 de 7.4 V con turbina centrífuga (consumo típico 0.8–1.5 A), montado
  sobre el depósito de polvo, entre las dos ruedas.
2. *Conmutación*: MOSFET IRLZ44N de nivel lógico (conduce plenamente con 3.3 V en la puerta),
  en configuración *low-side*: el motor va entre +VBAT y el drenador, la fuente a masa.
3. *Protección*: diodo Schottky 1N5819 en antiparalelo con el motor para absorber la tensión
  inductiva al apagarlo; pull-down de 10 kΩ para que el motor arranque apagado mientras el
  ESP32 inicia.
4. *Control*: el GPIO 33 está libre y reservado. Encenderlo con potencia regulable es una
  línea de MicroPython sobre el mismo PWM que ya usan las ruedas:

```python
# Motor de succión (pendiente de montaje): GPIO 33 → puerta del IRLZ44N
succion = PWM(Pin(33), freq=20000, duty=0)
succion.duty(1023)   # 100 % de succión; duty(0) la apaga
```

#nota[El motor de succión *no está montado ni activado en el firmware actual*: el circuito,
  el pin y la etapa de potencia están definidos para que su integración sea únicamente de
  montaje y conexión. La batería 2S de 18650 soporta el consumo adicional (≈ 1.5 A) sin
  cambiar de fuente, aunque reducirá la autonomía de cada sesión.]

== Funcionamiento del nodo IoT

El nodo funciona como un bucle cooperativo que nunca se bloquea. En cada vuelta, en orden de
prioridad:

1. *Seguridad*: lee los TCRT5000 y filtra la orden de ruedas vigente (`vigilar_suelo()`); si
  un sensor delantero ve hueco, se elimina el avance y el robot no puede caer.
2. *Órdenes*: ESP-NOW (firmware clásico) o MQTT (firmware beta) y parada de seguridad si no
  llega ninguna orden en 250 ms.
3. *Sensores*: un HC-SR04 por iteración (cada ≥ 15 ms) y la batería.
4. *Telemetría*: cada 500 ms (2 Hz) publica un JSON por MQTT con TLS.

Evidencia de adquisición y transmisión correcta:

- La batería se calibró contra el pin real el 12/10/2026: seis lecturas con media de
  1.912 V y solo 6 mV de deriva para la batería cargada a 8.4 V, de donde sale el factor 4.4
  del divisor.
- Cada mensaje que llega al servidor pasa la validación Zod (`telemetriaSchema`), se emite
  por WebSocket en menos de 300 ms y se guarda en la tabla `lecturas`; un mensaje mal
  formado se descarta sin tumbar el servicio.
- El *Last Will* de MQTT marca el robot fuera de línea en el dashboard cuando se le corta la
  energía, sin esperar timeouts.
- Los TCRT5000 exigen dos lecturas seguidas sin reflejo para declarar hueco: una junta oscura
  entre baldosas no frena el robot, pero un escalón sí.

Ejemplo de mensaje real publicado por el nodo en `roomba/{ROBOT_ID}/telemetria`:

```json
{ "robot_id": "roomba-obdpo50s",
  "distancias_cm": { "izquierdo": 42.5, "central": 18.0, "derecho": null },
  "bateria_v": 7.82, "bateria_porcentaje": 68,
  "motores": { "izquierda_pwm": 180, "derecha_pwm": 180 },
  "espnow": { "activo": true } }
```

== Explicación de los sensores

=== HC-SR04 (ultrasónico)

El ESP32 pone el pin TRIG en alto 10 µs; el módulo emite una ráfaga de 8 pulsos a 40 kHz y
mantiene ECHO en alto mientras espera el rebote. La distancia sale del tiempo de vuelo:
$d = t_"eco" dot 343 "m/s" \/ 2 approx t_"eco" \/ 58$ (en cm, con $t$ en µs). El firmware
limita la espera a 12 ms (`TIEMPO_MAXIMO_ECO_US`): si el eco no vuelve se publica `null`
("no hay obstáculo dentro del rango"), que es distinto de "no hay dato".

=== TCRT5000 (anticaídas)

El LED infrarrojo ilumina el suelo y el fototransistor recibe lo que rebota. El comparador
LM393 del módulo convierte esa señal en una salida digital: `0` con suelo debajo, `1` sobre
un hueco. El umbral se ajusta con el potenciómetro del módulo sobre el suelo más oscuro de la
casa. Como cada sensor conoce su posición en el chasis (`x` hacia el frente, `y` hacia la
derecha), el firmware sabe qué movimiento prohibir: un sensor delantero que ve hueco prohíbe
avanzar; uno trasero, retroceder.

=== Medición de batería

La ADC del ESP32 solo admite hasta ≈ 3.3 V, así que un divisor resistivo reduce los 8.4 V de
la batería. Se promedian 16 muestras por lectura porque el PWM de los motores introduce ruido
de decenas de mV.

=== Justificación del protocolo de cada sensor

#figure(
  table(
    columns: (auto, auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Sensor], [Interfaz], [Por qué esta y no otra]),
    [HC-SR04], [GPIO digital por ancho de pulso],
      [No necesita bus: dos pines por sensor y `machine.time_pulse_us`. Un sensor I²C
       (VL53L0X) costaría varias veces más y compartiría dirección entre los tres.],
    [TCRT5000], [GPIO digital (DO)],
      [El umbral lo resuelve el LM393 del módulo; leer un pin cuesta microsegundos y se puede
       hacer en *cada* vuelta del bucle, lo que importa para frenar antes del borde.],
    [Batería], [Analógica (ADC)],
      [Es una magnitud continua; no requiere un chip medidor dedicado (INA219) para la
       precisión de porcentaje que necesita el dashboard.],
    [Nodo → servidor], [MQTT sobre TLS],
      [Conexión persistente y ligera para publicar a 2 Hz, configuración retenida y
       detección de caída por *Last Will* (ver capítulo de red).],
  ),
  caption: [Interfaz de cada sensor y justificación.],
)

== Documentación técnica

- *Diagrama esquemático*: Wokwi (`docs/diseno/wokwi/`) y Fritzing
  (`docs/diseno/Robot_Autonomo_ESP32.fzz`), complementados por la tabla de conexiones y la
  etapa del motor de succión de este capítulo.
- *Descripción de componentes*: tablas de sensores y actuadores de la sección «Selección de
  sensores».
- *Funcionamiento del circuito*: la batería 2S alimenta por un lado al LM2596 (riel de 5 V
  de la lógica) y por otro a los motores. El ESP32 lee los tres HC-SR04 por pulsos, los dos
  TCRT5000 por entradas digitales y la batería por la ADC; con esa información genera las
  señales PWM y de dirección del TB6612FNG, que mueve las ruedas, y —cuando se monte— la
  señal PWM de la puerta del MOSFET, que enciende el motor de succión.

// ===========================================================================
= Diseño de la Red IoT

== Topología

La red sigue una *topología en estrella* alrededor de un broker MQTT: cada robot es un nodo
hoja que solo habla con el broker, y el backend es otro cliente del mismo broker. El robot se
conecta a la red Wi-Fi doméstica (modo estación) y desde ahí sale a internet hacia el VPS. En
el firmware clásico existe además un enlace *punto a punto* ESP-NOW entre el mando y el robot,
que no depende del Wi-Fi.

== Arquitectura de red

El sistema sigue una arquitectura de *tres capas*: nodo IoT (percepción), backend
(transporte y procesamiento) y dashboard (aplicación). Cada lectura del robot se retransmite
por WebSocket al instante y solo después se encola para guardarse en PostgreSQL en lotes de un
segundo.

#figura(
  titulo: [Arquitectura general del sistema: nodo IoT, transporte, backend y dashboard.],
  canvas(length: 0.7cm, {
    import draw: *

    let gris = rgb("#94A3B8")
    let caja(pos, w, h, etiqueta, color: white, dashed: false) = {
      let borde = if dashed { (paint: gris, thickness: 1pt, dash: "dashed") } else { 1pt + tinta }
      rect((pos.at(0), pos.at(1)), (pos.at(0) + w, pos.at(1) + h), fill: color, stroke: borde, radius: 2pt)
      content(
        (pos.at(0) + w / 2, pos.at(1) + h / 2),
        box(width: (w - 0.4) * 1cm, text(size: 7.3pt, align(center, etiqueta))),
      )
    }

    // Nodo físico
    caja((0, 3.6), 4.2, 2, [*ESP32* \ MicroPython \ 3×US · 2×IR · ADC · PWM], color: suave)
    caja(
      (0, 0.4), 4.2, 1.4,
      [*Mando ESP-NOW* \ órdenes manuales \ firmware clásico],
      color: rgb("#E7EBEF"), dashed: true,
    )
    line((2.1, 1.8), (2.1, 3.6), mark: (end: "stealth"), stroke: (paint: gris, thickness: 1pt, dash: "dashed"))

    // Broker
    caja((6.4, 3.6), 3.8, 2, [*Mosquitto* \ TLS : 8883 (VPS) \ ACL por robot], color: white)
    line((4.2, 5.3), (6.4, 5.3), mark: (end: "stealth"), stroke: 1pt + acento)
    content((5.3, 5.65), text(size: 6pt, fill: acento)[telemetría / estado])
    line((6.4, 3.9), (4.2, 3.9), mark: (end: "stealth"), stroke: 1pt + rgb("#475569"))
    content((5.3, 3.55), text(size: 6pt, fill: rgb("#475569"))[config retenida])

    // API
    caja((12.6, 3.6), 4.2, 2, [*API Express* \ puente MQTT \ Socket.IO · REST], color: suave)
    line((10.2, 5.3), (12.6, 5.3), mark: (end: "stealth"), stroke: 1pt + acento)
    content((11.4, 5.65), text(size: 6pt, fill: acento)[MQTT])

    // Postgres
    caja((12.6, 0.4), 4.2, 1.6, [*PostgreSQL* \ persistencia por lotes], color: white)
    line((14.7, 3.6), (14.7, 2), mark: (end: "stealth"), stroke: 1pt + rgb("#475569"))

    // Dashboard
    caja((19.2, 3.6), 4, 2, [*Dashboard React* \ Socket.IO · Chart.js], color: suave)
    line((16.8, 5.3), (19.2, 5.3), mark: (end: "stealth"), stroke: 1pt + acento)
    content((18, 5.65), text(size: 6pt, fill: acento)[WebSocket])
    line((19.2, 3.9), (16.8, 3.9), mark: (end: "stealth"), stroke: 1pt + rgb("#475569"))
    content((18, 3.55), text(size: 6pt, fill: rgb("#475569"))[REST: historial / login])
  }),
)

El flujo tiene cuatro tramos:

1. *ESP32 → Mosquitto*: telemetría por MQTT (puerto 8883, TLS), con conexión persistente
  y *Last Will* para anunciar desconexión.
2. *Mosquitto → API*: la API está suscrita a Mosquitto y recibe ahí cada mensaje que publica
  el robot; lo valida y lo procesa en orden, para que no se mezclen las lecturas de dos robots.
3. *API → Dashboard*: cada lectura válida se emite de inmediato por Socket.IO a la sala del
  robot (`robot:{id}`) y *solo después* entra en el buffer que se vacía a PostgreSQL una
  vez por segundo.
4. *API → PostgreSQL*: persistencia por lotes, para no hacer un `INSERT` por mensaje cuando
  el robot publica varias veces por segundo.

== Protocolos de comunicación

#{
  let plomo = rgb("#94A3B8")
  figure(
    table(
      columns: (auto, auto, 1fr),
      stroke: tablaStroke,
      inset: 8pt,
      fill: tablaFill,
      filaEncabezado([Protocolo], [Tramo], [Para qué]),
      [*Wi-Fi 802.11 b/g/n* \ (2.4 GHz)], [ESP32 ↔ router],
        [Capa de enlace del robot hacia internet],
      [*MQTT 3.1.1* \ (TLS, 8883)], [ESP32 ↔ Mosquitto ↔ API],
        [Lleva la telemetría, el estado de conexión y la configuración. Si el robot se cae, el
        broker avisa solo, sin esperar a que nadie pregunte],
      [*WebSocket* \ (Socket.IO)], [API ↔ Dashboard],
        [Envía los datos en vivo al dashboard apenas llegan, autenticado desde que se abre
        la conexión],
      [*HTTPS/REST* \ (JSON)], [Dashboard ↔ API],
        [Lo que no es tiempo real: iniciar sesión, ver el historial y descargar el CSV],
      text(weight: "bold", fill: plomo)[ESP-NOW],
        text(fill: plomo)[Mando ↔ ESP32 (modo clásico)],
        text(fill: plomo)[Órdenes manuales de reacción rápida, sin pasar por el Wi-Fi ni por el
        backend. La versión beta recibe sus órdenes de movimiento por MQTT.],
    ),
    caption: [Protocolos de transporte usados en cada tramo del sistema.],
  )
}

La razón de usar MQTT en vez de solo REST para la telemetría se apoya en cuatro motivos:
*latencia* (una conexión persistente evita abrir una conexión nueva en cada envío a 2 Hz),
*configuración sin sondeo* (el robot se suscribe a `config` y recibe el cambio sin tener que
preguntar), *detección de caída gratuita* (el *Last Will* publica `en_linea: false` sin
esperar un timeout) y *configuración retenida* (un robot que arranca, o un dashboard que se
abre, ven el estado vigente sin pedirlo).

== Tópicos MQTT

#figure(
  table(
    columns: (auto, auto, auto, 1fr),
    stroke: tablaStroke,
    inset: 6.5pt,
    fill: tablaFill,
    filaEncabezado([Tópico], [Publica], [QoS / retenido], [Contenido]),
    [`roomba/{id}/telemetria`], [Robot], [0 / no], [Distancias, batería, PWM de ruedas (2 Hz)],
    [`roomba/{id}/estado`], [Robot / broker], [1 / sí], [`en_linea`, versión de firmware;
      *Last Will* con `en_linea: false`],
    [`roomba/{id}/config`], [API], [1 / sí], [PWM de crucero, ángulos de sensores,
      posiciones de los TCRT5000 (`sensoresSuelo`)],
    [`roomba/{id}/...` (beta)], [API / robot], [1 / no], [Órdenes de movimiento y lotes de
      barrido del mapeo],
  ),
  caption: [Tópicos MQTT por robot.],
)

== Seguridad de la red

- *TLS* en el puerto 8883: el 1883 sin cifrar solo escucha en `localhost` para el backend.
- *Credencial propia por robot*: el usuario MQTT es el `ROBOT_ID` y la clave es un token
  aleatorio de 32 caracteres generado desde el dashboard.
- *ACL por prefijo*: cada robot solo puede publicar y suscribirse bajo `roomba/{su_id}/`;
  no puede leer ni escribir los tópicos de otro robot.
- El dashboard accede solo por HTTPS y WebSocket seguro, detrás del proxy inverso del VPS.

// ===========================================================================
= Diseño de la Base de Datos

*Objetivo*: almacenar los datos enviados por los nodos IoT y facilitar su consulta para el
dashboard en vivo, el historial y los reportes por sesión.

== Tipo de base de datos y justificación

El sistema usa *PostgreSQL* nativo en el VPS, administrado directamente por la API con el
cliente `pg`. Se eligió PostgreSQL —y no una solución gestionada tipo Supabase— porque el
proyecto corre en un VPS pequeño ya ocupado por Mosquitto, Node.js y el proxy inverso, y
porque las reglas de integridad del dominio (rangos de PWM y distancia, una sola sesión activa
por robot, configuración obligatoria por robot) se expresan de forma natural con
restricciones `CHECK`, índices únicos parciales y *triggers* del propio motor relacional,
sin depender de una capa externa.

== Estructura de la tabla

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Tabla], [Qué guarda]),
    [`usuarios`], [Cuentas que entran al dashboard: correo, hash bcrypt de la contraseña,
      nombre, rol (`admin` / `cliente`), si está activa y si puede usar el modo beta de mapeo
      (campo `lidar_habilitado`)],
    [`preferencias_usuario`], [1 a 1 con `usuarios`: tema e interfaz del panel como JSONB],
    [`dispositivos`], [Un robot físico. Su `id` de texto es a la vez el usuario MQTT, con el
      token protegido mediante hash bcrypt y cifrado recuperable, estado de conexión y
      versión de firmware],
    [`configuracion_dispositivo`], [1 a 1 con `dispositivos`: PWM de crucero, ángulos y
      geometría de los sensores, *posiciones de los sensores de suelo* (`sensores_suelo`),
      calibración de movimiento y habitación activa],
    [`salas`], [Una habitación del modo beta de mapeo: polígono de paredes, tamaño de
      referencia, dimensiones calculadas y puertas],
    [`mapas`], [1 a 1 con `salas`: rejilla de ocupación, obstáculos extraídos y cobertura],
    [`sesiones`], [Un ciclo de funcionamiento del robot: inicio, fin (`NULL` = activa),
      total de lecturas y batería al inicio/fin],
    [`lecturas`], [Telemetría: una fila por mensaje publicado por el ESP32 — distancia de
      cada sensor, PWM con signo de cada rueda, voltaje y porcentaje de batería],
  ),
  caption: [Tablas del esquema relacional.],
)

#figura(
  titulo: [Diagrama entidad-relación del esquema (`apps/api/db/schema.sql`).],
  image("assets/diagrama-er.png", width: 100%),
)

Detalle de la tabla principal de telemetría, `lecturas`:

#figure(
  table(
    columns: (auto, auto, 1fr),
    stroke: tablaStroke,
    inset: 6pt,
    fill: tablaFill,
    filaEncabezado([Campo], [Tipo], [Restricción / relación]),
    [`id`], [`BIGSERIAL`], [Clave primaria],
    [`dispositivo_id`], [`TEXT`], [FK → `dispositivos.id`, `ON DELETE CASCADE`],
    [`sesion_id`], [`BIGINT`], [FK → `sesiones.id`, `ON DELETE CASCADE`],
    [`distancia_izquierda_cm` \ `distancia_central_cm` \ `distancia_derecha_cm`],
      [`NUMERIC`], [`BETWEEN 0 AND 400`; `NULL` = el eco no volvió],
    [`movimiento_izquierda` \ `movimiento_derecha`], [`SMALLINT`], [`BETWEEN -255 AND 255`
      (PWM con signo)],
    [`bateria_voltios`], [`NUMERIC`], [Voltaje medido por la ADC],
    [`bateria_porcentaje`], [`SMALLINT`], [`BETWEEN 0 AND 100`],
    [`creado_en`], [`TIMESTAMPTZ`], [Hora de la lectura (por defecto `now()`)],
  ),
  caption: [Campos de la tabla `lecturas`.],
)

== Explicación de campos

Cada campo existe porque responde a una pregunta del proyecto:

- *Distancias por sensor* → ¿a qué distancia estaban los obstáculos? Alimentan el radar en
  vivo, el mapa de calor y la gráfica de distancia mínima por sesión.
- *PWM con signo por rueda* → ¿qué estaba haciendo el robot? De ahí se deduce avanzar,
  retroceder o girar (función `movimiento()` de `@iot/shared`) y el tiempo en marcha de cada
  motor.
- *Batería (V y %)* → ¿cuánta autonomía consume una sesión? Permite la gráfica de batería
  por sesión.
- *`sesion_id`* → agrupa la telemetría de un mismo ciclo de limpieza para consultar el
  resumen de una sesión sin agregar a mano miles de filas.
- *`sensores_suelo`* (en `configuracion_dispositivo`) → dónde están montados los TCRT5000;
  se envía al robot para que sepa qué movimiento prohibir ante un hueco.
- *`token_hash` / `token_cifrado`* (en `dispositivos`) → autenticar al robot sin guardar su
  clave en claro, pero pudiendo mostrársela a su dueño.

Fila de ejemplo de `lecturas`:

```
{id: 48213, dispositivo_id: "roomba-sala", sesion_id: 152, distancia_central_cm: 18.0,
 movimiento_izquierda: 180, movimiento_derecha: 180, bateria_porcentaje: 94}
```

== Optimización

=== Inserción

- *Inserción por lotes*: la API acumula las lecturas en un buffer y las vacía una vez por
  segundo con un único `INSERT ... SELECT * FROM unnest(...)` con arreglos tipados, en vez
  de un `INSERT` por mensaje (`apps/api/src/persistencia.ts`).
- *Emitir antes de persistir*: el WebSocket no espera a la base de datos, así que una
  escritura lenta no retrasa el dashboard.

=== Consulta

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 6pt,
    fill: tablaFill,
    filaEncabezado([Índice], [Consulta que acelera]),
    [`idx_lecturas_dispositivo` \ (`dispositivo_id, creado_en DESC`)],
      [Últimas lecturas de un robot y rangos de fecha del historial],
    [`idx_lecturas_sesion` (`sesion_id, creado_en`)], [Telemetría de una sesión concreta],
    [`idx_sesiones_dispositivo` \ (`dispositivo_id, iniciada_en DESC`)],
      [Lista de sesiones de un robot, la más reciente primero],
    [`idx_dispositivos_usuario` (`usuario_id`)], [Robots de una cuenta],
    [`idx_salas_dispositivo` (`dispositivo_id, creado_en`)], [Habitaciones de un robot],
  ),
  caption: [Índices de consulta.],
)

Además, tres *vistas* (`v_lecturas_por_minuto`, `v_lecturas_por_hora`, `v_resumen_sesion`)
agregan la telemetría en el propio motor, y la API limita cada respuesta a 5000 filas: el
historial de un mes no envía millones de filas crudas al navegador.

== Justificación

El diseño responde a las necesidades específicas del proyecto IoT:

- *Alta frecuencia de escritura* (2 mensajes/s por robot) → lotes e índices compuestos por
  robot y fecha.
- *Varios robots y varios usuarios* → relación usuarios → dispositivos → sesiones →
  lecturas, con borrado en cascada y autorización por propiedad.
- *Datos físicos con rangos conocidos* → restricciones `CHECK` que rechazan valores
  imposibles directamente en la base.
- *Configuración que el robot consume* → `configuracion_dispositivo` 1 a 1, creada por
  *trigger*, y publicada como mensaje MQTT retenido.
- *Mapas pesados* → `mapas` separada de `salas` para no leer la rejilla al listar
  habitaciones.

=== Reglas de integridad

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 6pt,
    fill: tablaFill,
    filaEncabezado([Regla], [Qué garantiza]),
    [`rol IN ('admin','cliente')`], [Solo esos roles son válidos; la base rechaza cualquier
      otro.],
    [`uniq_sesion_activa_por_dispositivo` \ (parcial, `WHERE finalizada_en IS NULL`)],
    [Un mismo robot no puede tener dos sesiones abiertas a la vez.],
    [`uniq_sala_nombre_por_dispositivo`], [Dos habitaciones del mismo robot no pueden llamarse
      igual, sin distinguir mayúsculas.],
    [`ON DELETE CASCADE`], [Borrar una cuenta no deja filas huérfanas en ninguna tabla.],
    [Trigger `trg_configuracion_por_defecto`], [Todo robot nuevo tiene su configuración.],
  ),
  caption: [Reglas de integridad resueltas en el motor.],
)

== Almacenamiento de datos

La verificación de que los datos de los sensores se almacenan correctamente en PostgreSQL se
hace consultando directamente la base tras una sesión del robot:

```sql
SELECT creado_en, distancia_izquierda_cm, distancia_central_cm, distancia_derecha_cm,
       movimiento_izquierda, movimiento_derecha, bateria_porcentaje
FROM lecturas
WHERE dispositivo_id = 'roomba-obdpo50s'
ORDER BY creado_en DESC
LIMIT 10;
```

y comparando con lo que muestra el dashboard: el historial (`GET /api/dispositivos/:id/lecturas`)
y la exportación CSV leen de esa misma tabla, y la ruta `GET /api/salud` reporta el estado de
PostgreSQL y el tamaño del buffer pendiente de escribir.

== Seguridad

1. *Autenticación*: todo endpoint de datos exige un JWT válido (`requireAuth`), que se
  revalida contra la tabla `usuarios` en cada petición, para que una cuenta desactivada
  pierda el acceso de inmediato.
2. *Autorización por propiedad*: `exigirPropiedad(dispositivoId, usuario)` comprueba que el
  robot pedido pertenece al usuario, salvo que sea `admin`. La misma comprobación se aplica
  al unirse a una sala de Socket.IO.
3. *Consultas parametrizadas*: todas las consultas usan parámetros (`$1`, `$2`, …) del
  cliente `pg`, nunca concatenación de texto, lo que impide la inyección SQL.
4. *Credenciales*: contraseñas con *bcrypt* (factor 10); token del robot como hash bcrypt y
  cifrado AES-256-GCM; el broker mantiene su propio hash PBKDF2-SHA512.
5. *Red*: PostgreSQL se instala con su configuración por defecto (solo `localhost`) y su
  puerto no se abre en el VPS; ningún cliente externo se conecta a la base directamente,
  todo pasa por la API.

// ===========================================================================
= Diseño de Front End

== Diseño de la interfaz

El frontend (`apps/web`) es una aplicación *React + Vite + TailwindCSS*. La navegación se
organiza con un menú lateral y rutas claras:

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 6.5pt,
    fill: tablaFill,
    filaEncabezado([Página], [Para qué]),
    [`Login` / `Registro`], [Acceso a la cuenta; el registro enlaza la política de privacidad],
    [`Panel`], [Dashboard en vivo del robot seleccionado, con tarjetas reordenables],
    [`Historial`], [Telemetría por rango de fechas, con agregación y exportación CSV],
    [`Sesiones`], [Ciclos de limpieza del robot y su resumen],
    [`Robots`], [Alta de robots, credenciales MQTT y estado de conexión],
    [`Lidar`], [Beta de mapeo: habitaciones, puertas y rejilla de ocupación],
    [`Perfil`], [Datos de la cuenta, cambio de contraseña y *eliminar cuenta*],
    [`Privacidad`], [Política de privacidad pública],
    [`admin/*`], [Usuarios y robots de todas las cuentas (solo rol `admin`)],
  ),
  caption: [Páginas del front end.],
)

La experiencia de usuario se cuida con modo claro/oscuro, vistas responsivas (comprobadas en
375 px, 768 px y 1440 px), umbrales de color consistentes en todo el panel (rojo bajo 15 cm,
ámbar bajo 30 cm) y mensajes de estado explícitos cuando no hay datos («Sin datos en este
rango», robot «fuera de línea»).

#figure(
  image("assets/cap-login.jpg", width: 80%),
  caption: [Pantalla de inicio de sesión en producción (`iot-dashboard.tumype.com`).],
)

== Estructura y organización del código

El código está en un *monorepo pnpm* con tres paquetes, para que backend y frontend no
dupliquen reglas:

- `apps/web/src/pages/`: una página por ruta.
- `apps/web/src/components/`: tarjetas reutilizables por magnitud (`TarjetaBateria`,
  `TarjetaDistancias`, `RadarSensores`, `TarjetaActividadMotor`, `TarjetaConectividad`, …).
- `apps/web/src/lib/`: cliente HTTP (`api.ts`), socket, registro único de Chart.js
  (`chart.ts`) y avisos (`toast.tsx`).
- `packages/shared/`: tipos, constantes y funciones comunes con el backend (umbrales de
  distancia, rango de batería, geometría del robot, posiciones de los sensores de suelo).

Los archivos llevan un comentario de cabecera que explica su responsabilidad y por qué
existe, y los comentarios internos documentan las decisiones no evidentes.

== Funcionalidad del código

- *Inserción*: alta de robots (`DialogoNuevoRobot` genera el `ROBOT_ID` y el token y entrega
  un `config.py` listo para el firmware), edición de la configuración del robot (velocidad,
  ángulos de sensores, posición de los TCRT5000), creación de habitaciones y registro de
  usuarios.
- *Consulta*: telemetría en vivo, historial con filtros `desde`/`hasta` y agregación
  (`raw` / `minuto` / `hora`), sesiones, resumen del día y exportación CSV del rango
  filtrado.
- *Borrado*: eliminar un robot, una habitación o su mapa, o la cuenta completa desde el
  perfil; el administrador puede además vaciar el historial de un usuario sin borrar la
  cuenta.

== Integración con el sistema

El front end nunca accede a la base de datos directamente: consume el *Back End* por dos
canales.

- *REST* (`lib/api.ts`): login, historial, sesiones, configuración y administración, con el
  JWT en la cabecera `Authorization: Bearer`.
- *Socket.IO* (namespace `/live`): al abrir un robot envía el JWT en el *handshake*, se une a
  la sala `robot:{id}` y recibe el estado inicial (hasta 50 últimas lecturas) y luego cada
  evento `telemetria` en vivo. Los cambios de configuración se envían por el mismo socket
  (`actualizar_config`) y el backend los retransmite al robot como mensaje MQTT retenido.

== Uso de seguridad básica

- *Contraseñas robustas*: el registro exige al menos 8 caracteres con letra y número,
  validados con Zod tanto en el formulario como en la API.
- *Sesión con JWT* (HS256, 12 h) revalidado en cada petición; si se marca «Recordarme» va en
  `localStorage`, si no en `sessionStorage`, y se borra al cerrar sesión.
- *Rutas protegidas*: las páginas privadas redirigen al login sin token, y las de
  administración exigen rol `admin` en el cliente *y* en la API (`requireAdmin`).
- *Sin acceso directo a la base*: el navegador solo habla con la API, que aplica la
  autorización por propiedad; estar logueado no implica ver los robots de otra cuenta.
- *Credenciales del robot* cifradas (AES-256-GCM) y solo visibles para su dueño.
- *Eliminar la cuenta* exige volver a introducir la contraseña.

#figure(
  image("assets/cap-admin-usuarios.jpg", width: 80%),
  caption: [Administración de usuarios (`/admin/usuarios`), con rol, estado de la cuenta y
    permiso de mapeo por usuario.],
)

// ===========================================================================
= Back End / Desarrollo del Script en MicroPython

== Lectura de sensores

El firmware (`firmware/main.py`) actualiza *un sensor ultrasónico por iteración* (ronda
rotativa entre izquierdo, central y derecho cada ≥ 15 ms) para no bloquear el resto del
programa con los hasta 12 ms que puede tardar un HC-SR04, y lee la batería en la misma
cadencia:

```python
if time.ticks_diff(ahora, ultima_lectura) >= 15:
    ultima_lectura = ahora
    sensores.actualizar_un_sensor()
    voltaje_bateria, porcentaje_bateria = sensores.leer_bateria()
```

Los TCRT5000 se leen en *cada vuelta* del bucle (`suelo.py`), con un filtro de lecturas
seguidas para descartar falsos huecos:

```python
def actualizar(self):
    for nombre, pin in self.pines.items():
        if pin.value() == cfg.SUELO_NIVEL_HUECO:
            self.seguidas[nombre] += 1
        else:
            self.seguidas[nombre] = 0
        self.vacio[nombre] = self.seguidas[nombre] >= cfg.SUELO_LECTURAS
```

La batería se lee promediando 16 muestras de la ADC y aplicando el factor calibrado del
divisor (4.4), de modo que el porcentaje publicado coincide con el que recalcula el backend
con los mismos límites (6.6–8.4 V).

== Envío de datos

=== Configuración de red

`firmware/conexion_wifi.py` conecta el ESP32 en modo estación con un *timeout* explícito de
10 segundos; si falla lanza `OSError`, que el programa principal captura sin detenerse:

```python
def conectar_wifi():
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    if not wifi.isconnected():
        wifi.connect(cfg.WIFI_SSID, cfg.WIFI_CLAVE)
        inicio = time.ticks_ms()
        while not wifi.isconnected():
            if time.ticks_diff(time.ticks_ms(), inicio) > 10000:
                raise OSError("Tiempo agotado al conectar Wi-Fi")
            time.sleep_ms(100)
    return wifi
```

=== Publicación MQTT

Cada `INTERVALO_MQTT_MS` (500 ms, 2 Hz) el firmware publica un único JSON en
`roomba/{ROBOT_ID}/telemetria`:

```python
datos = {
    "robot_id": cfg.ROBOT_ID,
    "distancias_cm": sensores.obtener_distancias(),
    "bateria_v": voltaje_bateria,
    "bateria_porcentaje": porcentaje_bateria,
    "motores": motores.obtener_estado(),
    "espnow": radio.obtener_estado(),
}
mqtt.publicar_telemetria(datos)
```

Además, el robot se suscribe a `roomba/{ROBOT_ID}/config` (retenido, QoS 1) y la revisa sin
bloquear con `check_msg()`; así recibe al arrancar la posición de sus sensores de suelo y el
resto de su configuración.

=== Estabilidad de la comunicación

1. *Last Will*: mensaje retenido `en_linea: false` que Mosquitto publica si el robot se
  desconecta sin avisar.
2. *Reconexión cada 5 s sin bloquear*: `intentar_reconectar()` se llama en cada vuelta; los
  sensores y motores siguen funcionando mientras tanto.
3. *Degradación explícita*: sin Wi-Fi o sin MQTT el robot sigue moviéndose y protegiéndose de
  caídas; la telemetría se reanuda al reconectar.

```python
def intentar_reconectar(self):
    if self.conectado:
        return
    if time.ticks_diff(time.ticks_ms(), self.ultimo_intento_ms) < 5000:
        return
    self.ultimo_intento_ms = time.ticks_ms()
    try:
        self.conectar()
    except Exception as error:
        self.desconectar()
        print("MQTT no disponible:", error)
```

=== Recepción en el Back End

El backend (Node.js + Express) corre un *puente MQTT* (`apps/api/src/mqtt/bridge.ts`)
suscrito al broker. Cada mensaje se valida con Zod (`telemetriaSchema`), se emite por
WebSocket y se encola para PostgreSQL. Existe también una ruta HTTP alternativa:

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 6.5pt,
    fill: tablaFill,
    filaEncabezado([Método y ruta], [Función]),
    [`POST /api/auth/signup` · `/auth/login`], [Registro e inicio de sesión; devuelven un JWT],
    [`DELETE /api/me`], [El propio usuario elimina su cuenta y todos sus datos],
    [`POST /api/ingesta`], [Inserción de lotes de lecturas vía HTTP, con el token del robot],
    [`GET /api/dispositivos/:id/lecturas`], [Lectura cruda o agregada por rango de fechas],
    [`GET /api/dispositivos/:id/lecturas/export.csv`], [Exportación a CSV del mismo rango],
    [`GET /api/dispositivos/:id/sesiones`], [Historial de sesiones de limpieza],
    [`GET` / `PATCH /api/dispositivos/:id/configuracion`], [Configuración del robot],
    [`GET /api/salud`], [Estado de PostgreSQL, Mosquitto, buffer y clientes conectados],
  ),
  caption: [Rutas principales de la API REST (`apps/api/src/routes/`).],
)

Los errores se centralizan en un único manejador (`http.ts`): validación → `400`, sin
credenciales → `401`, sin permiso → `403`, inexistente → `404`, duplicado → `409`, y
cualquier otro → `500` genérico sin filtrar detalles internos. Un payload MQTT mal formado se
registra y se descarta sin tumbar el proceso.

== Adaptación al proyecto

Cada sensor del script se traduce en una conducta concreta del aspirador:

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Sensor], [Conducta del robot]),
    [HC-SR04 ×3], [Evasión: bajo 15 cm el robot esquiva (firmware beta, `navegacion.py`);
      los barridos durante el giro alimentan el mapeo de la habitación],
    [TCRT5000 ×2], [Anticaídas: `ControlMotores` filtra *todas* las órdenes (mando ESP-NOW,
      navegación autónoma y maniobras de mapeo), así que ningún camino del código puede
      llevar el robot por un escalón],
    [Batería], [Autonomía restante en el dashboard y batería al inicio/fin de cada sesión],
    [PWM de ruedas], [Estado de marcha y tiempo de uso de cada motor],
    [Motor de succión], [Pin GPIO 33 reservado: se activará al iniciar la sesión de limpieza
      y se apagará al terminarla o con batería baja],
  ),
  caption: [Relación entre sensores y contexto del proyecto.],
)

Además, `motores.py` aplica un *tiempo de parada de seguridad* (`TIEMPO_PARADA_MS = 250`): si
no llega ninguna orden nueva en ese plazo, el robot detiene los motores.

=== Firmware beta: evasión y mapeo ultrasónico

El modo beta (`firmware_beta/main.py`) recibe órdenes desde el dashboard por MQTT y decide
localmente cómo avanzar, girar o retroceder según las distancias de los tres HC-SR04
(`navegacion.py`). Para mapear, el robot gira sobre su chasis y publica lotes de muestras; el
backend encaja los barridos con la geometría de la sala y actualiza una rejilla de ocupación.
Para mejorar esa estimación se añadió `calibracion_pared.py`: frente a una pared plana el
robot se centra, da una vuelta completa, avanza y retrocede, y el backend calcula con esas
muestras los grados por segundo del giro, el ángulo real de cada sensor y la velocidad lineal.

== Documentación

- Cada módulo empieza con un bloque de comentarios que explica qué hace, cómo se conecta y
  cómo probarlo (`suelo.py` y `calibracion_pared.py` se pueden ejecutar en el PC con
  `python3`, sin el ESP32, porque no dependen de `machine` en su lógica).
- `configuracion.py` documenta cada constante: pines, por qué se eligieron (35 y 39 son
  solo-entrada), cómo calibrar el divisor de batería y qué valor cambiar si un módulo TCRT5000
  trae la lógica invertida.
- Responsabilidades separadas por archivo: `sensores.py`, `suelo.py`, `motores.py`,
  `comunicacion_mqtt.py`, `conexion_wifi.py`, `radio_espnow.py`, `main.py`.

// ===========================================================================
= Dashboard en Tiempo Real

#nota[La rúbrica plantea un dashboard en Python. En este proyecto el dashboard se implementó
  como *aplicación web (React + Chart.js)* sobre el mismo back end, porque debía ser accesible
  desde cualquier dispositivo con un navegador, sin instalar nada, y compartir la autenticación
  y la autorización por propiedad con el resto del sistema. Python se usa en el lado del nodo
  (MicroPython). Los criterios de funcionalidad, visualización, relevancia y modularidad se
  cubren a continuación.]

== Funcionalidad

El dashboard es *en tiempo real*: al abrir un robot se conecta al namespace `/live` de
Socket.IO, recibe el estado inicial (hasta 50 lecturas en memoria) y luego cada evento
`telemetria` actualiza las gráficas sin recargar la página. Las animaciones de Chart.js están
deshabilitadas (`Chart.defaults.animation = false`) porque una animación de 400 ms no llega a
terminar antes del siguiente punto a 2 Hz. El reloj del navegador se sincroniza con el del
servidor para que la latencia mostrada mida el retraso real del mensaje.

== Visualización

- *Radar de sensores* con los tres frentes posicionados según los ángulos reales de montaje
  y coloreados por umbral (rojo < 15 cm, ámbar < 30 cm).
- *Gráfica de distancias en vivo* de los tres sensores.
- *Gauge de batería* y gráfica de batería por sesión.
- *Actividad de cada motor*, con el signo indicando el sentido de marcha, zoom y *pan*
  (`chartjs-plugin-zoom`).
- *Mapa de calor* de obstáculos y *distancia mínima* por sesión en el historial.

#figura(
  titulo: [Tarjetas y gráfica de distancias en vivo (robot fuera de línea en la captura).],
  image("assets/cap-panel-distancias-vivo.png", width: 100%),
)

#figura(
  titulo: [Gauge de batería del robot activo.],
  image("assets/cap-panel-bateria-gauge.png", width: 100%),
)

#figura(
  titulo: [Actividad del motor izquierdo con el signo indicando el sentido de marcha.],
  image("assets/cap-panel-actividad-motor.png", width: 100%),
)

== Relevancia de las métricas

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Métrica], [Para qué sirve en el análisis]),
    [Distancia por sensor], [Ver qué zonas de la casa están más obstruidas y si la evasión
      reacciona a tiempo],
    [Distancia mínima por sesión], [Detectar sesiones en las que el robot estuvo cerca de
      chocar],
    [Batería por sesión], [Estimar la autonomía real y cuándo recargar (y el impacto que
      tendrá el motor de succión)],
    [Tiempo en marcha por motor], [Desgaste de cada rueda y diferencias entre motores],
    [Mensajes por segundo y latencia], [Calidad del enlace Wi-Fi/MQTT del robot],
    [Estado en línea], [Saber al instante si el robot se apagó o perdió la conexión],
  ),
  caption: [Métricas del dashboard y su utilidad.],
)

== Código modular y comentado

Cada visualización es un componente propio (`TarjetaBateria`, `RadarSensores`,
`TarjetaActividadMotor`, …) que recibe las lecturas y no sabe de dónde vienen; el panel solo
las coloca. Chart.js se registra una sola vez en `lib/chart.ts`, los umbrales y la geometría
vienen de `@iot/shared` (los mismos que usa el backend) y la conexión en vivo vive en un único
módulo de socket. Agregar una métrica nueva es agregar una tarjeta, sin tocar el resto.

// ===========================================================================
= Maquetado del proyecto

== Disposición física del prototipo

El robot se monta sobre un chasis circular con tracción diferencial. La disposición de los
componentes responde a su función:

#figura(
  titulo: [Vista superior del chasis (el frente del robot hacia arriba).],
  canvas(length: 0.42cm, {
    import draw: *
    let g = 0.8pt + tinta
    circle((0, 0), radius: 9, stroke: 1.2pt + tinta, fill: rgb("#F8FAFC"))
    // Ruedas
    rect((-9.6, -2), (-8.2, 2), fill: rgb("#334155"), stroke: none)
    rect((8.2, -2), (9.6, 2), fill: rgb("#334155"), stroke: none)
    content((-7.8, 0), text(size: 6pt)[rueda \ izq.], anchor: "west")
    content((7.8, 0), text(size: 6pt)[rueda \ der.], anchor: "east")
    // HC-SR04
    for (ang, nom) in ((135deg, "US izq."), (90deg, "US central"), (45deg, "US der.")) {
      let p = (7.6 * calc.cos(ang), 7.6 * calc.sin(ang))
      circle(p, radius: 0.8, fill: suave, stroke: 1pt + acento)
      content((p.at(0), p.at(1) - 1.5), text(size: 5.5pt)[#nom])
    }
    // TCRT5000 (x adelante = y canvas; y derecha = x canvas), escala 0.5
    for (px, nom) in ((-2.6, "IR suelo izq."), (2.6, "IR suelo der.")) {
      rect((px - 0.5, 5.2), (px + 0.5, 6.2), fill: rgb("#DBEAFE"), stroke: 1pt + rgb("#2563EB"))
      content((px, 4.9), text(size: 5.5pt)[#nom], anchor: "north")
    }
    // ESP32 + driver
    rect((-3, 1.3), (3, 3.6), fill: white, stroke: g, radius: 2pt)
    content((0, 2.45), text(size: 6pt)[ESP32 + TB6612FNG])
    // Motor de succión
    rect((-3, -2.5), (3, 1), fill: suave, stroke: (paint: acento, thickness: 1pt, dash: "dashed"), radius: 2pt)
    content((0, -0.75), text(size: 6pt)[Motor de succión \ + depósito (por montar)])
    // Batería + LM2596
    rect((-4, -7), (4, -3.5), fill: white, stroke: g, radius: 2pt)
    content((0, -5.25), text(size: 6pt)[2× 18650 + LM2596])
  }),
)

- *Frente*: los tres HC-SR04 en abanico (−45°, 0°, +45°) para cubrir el frente y los
  laterales delanteros.
- *Bajo el frente*: los dos TCRT5000 a 14 cm del eje de las ruedas y ±9 cm del centro, a
  pocos milímetros del suelo, para detectar el borde *antes* de que llegue la rueda.
- *Centro*: ESP32 y driver de motores; detrás, el espacio del *motor de succión y el
  depósito*, entre las ruedas para que la boca de aspiración quede en la zona que el robot
  recorre.
- *Atrás*: batería y regulador, que equilibran el peso de los sensores del frente.

Las posiciones de los sensores de suelo no están fijas en el código: se editan desde el
dashboard y se envían al robot, así el mismo firmware sirve para otro chasis.

== Fotografías del prototipo

#nota[*Insertar aquí las fotografías del prototipo físico*: vista superior, vista frontal
  con los HC-SR04, vista inferior con los TCRT5000 y el hueco reservado para el motor de
  succión. Guardarlas en `docs/informe/assets/` y reemplazar esta nota por
  `#figure(image("assets/foto-....jpg"), caption: [...])`.]

// ===========================================================================
= Políticas de privacidad WEB

La política se publica en el propio servicio, en la ruta pública
#link("https://iot-dashboard.tumype.com/privacidad")[`/privacidad`], y se enlaza desde el
formulario de registro. Está escrita para que lo que dice sea verdad en el código: si cambia
lo que se guarda (`schema.sql`) o los terceros, se actualiza la página y su fecha.

== Tratamiento de datos

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Dato], [Qué se guarda]),
    [Cuenta], [Nombre, correo, rol y fecha de alta. La contraseña solo como hash bcrypt.],
    [Preferencias], [Organización del panel y tema.],
    [Robots], [Identificador, nombre, ubicación (texto libre), versión de firmware, estado
      de conexión. Su clave, como hash y cifrada.],
    [Telemetría], [Distancias, potencia de cada rueda y batería, con su hora, agrupadas en
      sesiones. *No hay cámara ni micrófono*.],
    [Mapas (modo beta)], [Forma y medidas de las habitaciones y mapa de obstáculos. Describen
      la planta de la casa, así que se tratan como dato privado.],
  ),
  caption: [Datos que trata el servicio.],
)

No se guarda la dirección IP ni un registro de navegación. Los datos se usan *solo para que el
servicio funcione*: iniciar sesión, mostrar los robots en vivo, el historial y los mapas. No se
venden ni ceden, y no se usan para publicidad, perfiles ni para entrenar modelos de terceros.

== Permisos y acceso

- El usuario ve solo sus robots y sus datos; el administrador puede verlos para dar soporte.
- Cada robot solo puede publicar en sus propios tópicos MQTT.
- El servicio *no usa cookies*. En el navegador se guarda el token de sesión (12 h) en
  `localStorage` si se marca «Recordarme» o en `sessionStorage` si no, y las preferencias de
  visualización.
- Único tercero: la tipografía se descarga de Google Fonts, que ve la IP del navegador.

== Almacenamiento

Los datos se guardan en PostgreSQL en el VPS del proyecto, sin réplicas en servicios
externos. Se conservan mientras exista la cuenta; el historial no se borra solo.

== Derechos del usuario

- *Acceso y rectificación*: ver y corregir sus datos; nombre y contraseña desde el perfil.
- *Supresión parcial*: borrar el historial de telemetría sin borrar la cuenta.
- *Supresión total*: «Eliminar cuenta» en el perfil, confirmada con la contraseña. Se
  eliminan al momento robots, sesiones, lecturas, habitaciones y mapas (borrado en cascada),
  se cierran las conexiones abiertas y se revocan las claves de los robots en el broker.
- *Cambios*: cualquier cambio en lo que se guarda se publica en la página, con nueva fecha,
  antes de entrar en vigor.

// ===========================================================================
= Conclusiones

== Resultados obtenidos

El sistema cubre de punta a punta los criterios de la evaluación: un nodo IoT con sensores
seleccionados y justificados (tres ultrasónicos, dos infrarrojos anticaídas y medición de
batería), un circuito documentado en Wokwi y Fritzing con la etapa del motor de succión lista
para montar, una red IoT en estrella sobre MQTT con TLS y ACL por robot, una base de datos
PostgreSQL optimizada para escritura por lotes y consulta por robot y fecha, un front end con
autenticación y seguridad básica, un script MicroPython que lee los sensores y envía los datos
con reconexión automática, un dashboard en tiempo real y una política de privacidad coherente
con lo que realmente se almacena.

== Problemas y soluciones

#figure(
  table(
    columns: (1fr, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Problema], [Solución adoptada]),
    [Los ultrasónicos miran al frente: no ven un escalón y el robot podía caerse.],
    [Dos TCRT5000 mirando al suelo, cuyo filtro se aplica a *todas* las órdenes de ruedas,
      sin importar de dónde vengan.],

    [Un motor de succión en el mismo riel de 5 V reiniciaría el ESP32 en cada arranque.],
    [Rama de potencia separada desde la batería, conmutada con un MOSFET de nivel lógico y
      protegida con diodo de rueda libre.],

    [Guardar cada lectura inmediatamente en PostgreSQL añadía latencia al camino en vivo.],
    [Emitir por WebSocket primero y persistir en lotes cada segundo.],

    [Un mensaje MQTT mal formado podía tumbar el proceso de la API.],
    [Todo el camino de entrada captura y registra el error sin relanzarlo.],

    [Comparar bcrypt en cada lote de `POST /api/ingesta` era costoso para la CPU.],
    [Caché en memoria del hash del token por robot, con expiración de 5 minutos.],

    [El robot no tiene encoders: el mapa dependía de una velocidad de giro supuesta.],
    [Calibración automática contra una pared plana para medir giro, ángulos de sensor y
      velocidad lineal reales.],
  ),
  caption: [Problemas de diseño encontrados durante el desarrollo y cómo se resolvieron.],
)

== Aprendizaje logrado

El proyecto deja varias lecciones aplicables más allá de este robot: la *latencia percibida*
depende del orden en que se hacen las cosas (emitir antes de persistir); la seguridad física
debe vivir en el nodo y no en la red (el filtro anticaídas no espera a ningún servidor); el
sistema debe distinguir mediciones de estimaciones; y la privacidad se diseña junto con la
base de datos, no después: la política solo puede prometer lo que el esquema y el borrado en
cascada cumplen.

// ===========================================================================
= Anexos

== Código fuente

Repositorio completo (monorepo `pnpm`):
#link("https://github.com/alvaro-tc/iot_dashboard")[github.com/alvaro-tc/iot\_dashboard].

Despliegue en producción, en vivo:
#link("https://iot-dashboard.tumype.com/")[iot-dashboard.tumype.com] — cuentas de
demostración en `docs/cuentas-de-prueba.md`.

- Esquema de base de datos: `apps/api/db/schema.sql`, datos de demostración:
  `apps/api/db/seed.sql`.
- API REST y puente MQTT: `apps/api/src/routes/*.ts`, `apps/api/src/mqtt/bridge.ts`,
  `apps/api/src/ws.ts`, `apps/api/src/telemetria.ts`, `apps/api/src/cuentas.ts`.
- Firmware MicroPython: `firmware/main.py`, `sensores.py`, `suelo.py`, `motores.py`,
  `comunicacion_mqtt.py`, `conexion_wifi.py`, `radio_espnow.py`, `configuracion.py`.
- Firmware beta: `firmware_beta/main.py`, `navegacion.py`, `calibracion_pared.py`; lógica de
  mapeo en `apps/api/src/lidar/` y `packages/shared/src/lidar.ts`.
- Dashboard: `apps/web/src/pages/`, `apps/web/src/components/`, `apps/web/src/lib/`.
- Política de privacidad: `apps/web/src/pages/Privacidad.tsx`.
- Infraestructura de despliegue (VPS): `infra/`.

== Diseño electrónico

El proyecto editable de Wokwi se encuentra en `docs/diseno/wokwi/` y el archivo de Fritzing en
`docs/diseno/Robot_Autonomo_ESP32.fzz`. El firmware ejecutable del robot se mantiene en los
directorios `firmware/` y `firmware_beta/`.

== Capturas de pantalla

#figure(
  image("../../_ppt_assets/cap-registro.png", width: 80%),
  caption: [Pantalla de registro de una cuenta nueva.],
)
#figure(
  image("../../_ppt_assets/cap-robots.png", width: 80%),
  caption: [Gestión de robots del usuario: alta, token MQTT y estado de conexión.],
)
#figure(
  image("../../_ppt_assets/cap-mapa.png", width: 80%),
  caption: [Beta de mapeo ultrasónico de una habitación.],
)
#figure(
  image("assets/cap-panel-oscuro.jpg", width: 80%),
  caption: [Panel en modo oscuro.],
)
#figure(
  image("assets/cap-historial-live.jpg", width: 80%),
  caption: [Historial en producción.],
)
#figure(
  image("assets/cap-sesiones-live.jpg", width: 80%),
  caption: [Sesiones de limpieza en producción.],
)

// ===========================================================================
= Referencias

- Repositorio del proyecto. #link("https://github.com/alvaro-tc/iot_dashboard")
- Despliegue en producción. #link("https://iot-dashboard.tumype.com/")
- PostgreSQL 16 — Documentación oficial. #link("https://www.postgresql.org/docs/")
- MQTT Version 3.1.1 — OASIS Standard. #link("https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/mqtt-v3.1.1.html")
- Eclipse Mosquitto — Documentación. #link("https://mosquitto.org/documentation/")
- Express.js — Guía de referencia. #link("https://expressjs.com/")
- Socket.IO — Documentación. #link("https://socket.io/docs/v4/")
- React — Documentación oficial. #link("https://react.dev/")
- Chart.js — Documentación. #link("https://www.chartjs.org/docs/latest/")
- MicroPython — Documentación para ESP32. #link("https://docs.micropython.org/en/latest/esp32/quickref.html")
- Espressif — ESP-NOW Protocol Guide. #link("https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-reference/network/esp_now.html")
- JSON Web Tokens (RFC 7519). #link("https://datatracker.ietf.org/doc/html/rfc7519")
- bcrypt — *A Future-Adaptable Password Scheme*, Provos & Mazières (USENIX 1999).
- Zod — Validación de esquemas TypeScript. #link("https://zod.dev/")
- HC-SR04 Ultrasonic Ranging Module — hoja de datos del fabricante.
- TCRT5000 Reflective Optical Sensor — hoja de datos, Vishay Semiconductors.
- TB6612FNG — hoja de datos, Toshiba (driver de puente H dual).
- IRLZ44N Logic-Level HEXFET Power MOSFET — hoja de datos, Infineon.
