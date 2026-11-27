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
// Portada (según Formato_Informe_IoT_3RA_EVALUACION.docx)
// ---------------------------------------------------------------------------
#page(numbering: none)[
  #v(0.4cm)
  #align(center)[
    #image("assets/ucb_logo.png", width: 55%)
  ]
  #v(0.7cm)
  #align(center)[
    #text(size: 15pt, weight: "bold", fill: tinta, tracking: 1pt)[INFORME]
    #v(0.2cm)
    #text(size: 13pt, weight: "bold", fill: acento, tracking: 1pt)[TERCERA EVALUACIÓN]
  ]
  #v(0.8cm)
  #align(center)[
    #line(length: 55%, stroke: 0.6pt + rgb("#CBD5E1"))
    #v(0.25cm)
    #text(size: 10.5pt, fill: rgb("#475569"))[ASIGNATURA]
    #v(0.1cm)
    #text(size: 15pt, weight: "bold", fill: tinta)[INTERNET DE LAS COSAS]
    #v(0.25cm)
    #line(length: 55%, stroke: 0.6pt + rgb("#CBD5E1"))
  ]
  #v(0.6cm)
  #align(center)[
    #text(size: 11pt, weight: "bold", fill: tinta)[Grupo N°: #box(width: 2cm, stroke: (bottom: 0.6pt))[]]
  ]
  #v(0.6cm)
  #align(center)[
    #text(size: 10.5pt, fill: rgb("#475569"))[INTEGRANTES]
    #v(0.3cm)
    #text(size: 12.5pt, fill: tinta)[Álvaro Torrez]
    #v(0.15cm)
    #text(size: 12.5pt, fill: tinta)[Karen Vargas]
  ]
  #v(1cm)
  #align(center)[
    #grid(
      columns: (1fr, 1fr),
      row-gutter: 0.55cm,
      column-gutter: 1cm,
      [*DOCENTE*], [ING. PAMELA VALENZUELA],
      [*CARRERA*], [INGENIERÍA DE SISTEMAS],
      [*FECHA DE ENTREGA*], [27 de noviembre de 2026],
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

// Título del proyecto
#align(center)[
  #v(0.5cm)
  #text(size: 22pt, weight: "bold", fill: tinta)[Aspiradora automática «Roomba»]
  #v(0.15cm)
  #text(size: 13pt, fill: acento)[Robot aspirador IoT de bajo costo con ESP32, MQTT y dashboard en tiempo real]
  #v(0.3cm)
  #line(length: 70%, stroke: 1.5pt + acento)
  #v(0.5cm)
]

// ===========================================================================
= Introducción

== Descripción general del proyecto y su importancia

El proyecto consiste en una aspiradora automática construida con componentes asequibles, que
no implique mucha inversión inicial: un *robot aspirador doméstico de tipo Roomba* con un
*ESP32 programado en MicroPython* como cerebro físico. El robot detecta paredes y muebles con
tres sensores ultrasónicos, detecta escalones y bordes con dos sensores infrarrojos que miran
al suelo, decide por sí mismo cómo esquivarlos, y manda su telemetría en vivo a un servidor en
la nube, donde se guarda y se muestra en un dashboard web accesible desde cualquier
dispositivo.

Su importancia está en demostrar que un sistema IoT completo —nodo físico, red, base de datos,
back end, front end y dashboard— puede resolver un problema doméstico real con hardware de
bajo costo, y que la telemetría permite entender qué hace el robot sin estar mirándolo:
dónde encuentra obstáculos, cuánto le dura la batería y cuándo pierde la conexión. El circuito
incluye además el *motor de succión*, diseñado y listo para montar.

== Planteamiento del problema

Los robots aspiradores comerciales con buena detección de obstáculos (sensores infrarrojos,
LIDAR, cámaras) tienen un costo que los vuelve poco accesibles para construir o reparar de
forma casera. El reto que plantea este proyecto es lograr una aspiradora automática con
*detección de obstáculos y de caídas confiable usando componentes lo más asequibles posible*
—sensores ultrasónicos HC-SR04 en lugar de LIDAR comercial, sensores TCRT5000 en lugar de
sensores de acantilado propietarios, un ESP32 en lugar de controladores propietarios— sin que
esa reducción de costo signifique un robot que choque contra todo o se caiga por una escalera,
y que además pueda supervisarse de forma remota.

== Objetivos

=== Objetivo general

Prototipar una aspiradora automática IoT con componentes asequibles, supervisable en tiempo
real desde la web, sin comprometer la detección de obstáculos ni la seguridad frente a caídas.

=== Objetivos específicos

- Diseñar el circuito del nodo IoT (ESP32, sensores ultrasónicos, sensores de suelo, medición
  de batería, motores de tracción y motor de succión) en Fritzing y Wokwi.
- Diseñar la red IoT entre el robot, el broker MQTT, el servidor y el dashboard, con
  transporte cifrado y reconexión automática.
- Diseñar una base de datos relacional que almacene la telemetría y el historial de sesiones
  de limpieza, con reglas de integridad y seguridad.
- Desarrollar un front end con registro, inicio de sesión y control de acceso por roles.
- Implementar un back end con API REST para recibir y consultar la telemetría.
- Construir un dashboard con datos en tiempo real e históricos.
- Montar el prototipo físico y probarlo en un entorno real.
- Definir y publicar la política de privacidad del sitio web.

== Alcance

Se realiza un *prototipado real del robot*: el nodo ESP32 con sus sensores ultrasónicos, sus
sensores de suelo y sus dos motores, construido y funcionando de forma física, publicando su
telemetría por MQTT, junto con la base de datos PostgreSQL, el back end, el sistema de
autenticación, el dashboard en tiempo real con su historial, la política de privacidad y una
*beta de mapeo ultrasónico* de la habitación. El servicio está *desplegado en un VPS*
(#link("https://iot-dashboard.tumype.com/")[iot-dashboard.tumype.com]).

El *motor de succión* está dentro del alcance como *diseño eléctrico*: su rama de alimentación,
su transistor de conmutación y su pin de control están definidos, pero el motor aún no está
montado en el chasis. Quedan *fuera* del alcance: cepillos, sensor de polvo, odometría (el
robot no tiene encoders), giroscopio, bumper y estrategias de cobertura de limpieza. El modo
denominado «LIDAR» en el código no usa un láser: emplea los tres sensores ultrasónicos durante
el giro del robot, y la posición y el mapa son estimaciones.

// ===========================================================================
= Diseño del Circuito del Nodo IoT (Pregunta 1)

== Arquitectura general del sistema

El sistema sigue una arquitectura de *tres capas*: nodo IoT (percepción y actuación),
servidor (transporte, procesamiento y persistencia) y aplicación web (visualización y
control).

#let diagramaArquitectura = canvas(length: 0.7cm, {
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

  caja((0, 3.6), 4.2, 2, [*ESP32* \ MicroPython \ sensores · PWM], color: suave)
  caja(
    (0, 0.4), 4.2, 1.4,
    [*Mando ESP-NOW* \ órdenes manuales \ firmware clásico],
    color: rgb("#E7EBEF"), dashed: true,
  )
  line((2.1, 1.8), (2.1, 3.6), mark: (end: "stealth"), stroke: (paint: gris, thickness: 1pt, dash: "dashed"))

  caja((6.4, 3.6), 3.8, 2, [*Mosquitto* \ TLS : 8883 (VPS) \ ACL por robot], color: white)
  line((4.2, 5.3), (6.4, 5.3), mark: (end: "stealth"), stroke: 1pt + acento)
  content((5.3, 5.65), text(size: 6pt, fill: acento)[telemetría / estado])
  line((6.4, 3.9), (4.2, 3.9), mark: (end: "stealth"), stroke: 1pt + rgb("#475569"))
  content((5.3, 3.55), text(size: 6pt, fill: rgb("#475569"))[config retenida])

  caja((12.6, 3.6), 4.2, 2, [*API Express* \ puente MQTT \ Socket.IO · REST], color: suave)
  line((10.2, 5.3), (12.6, 5.3), mark: (end: "stealth"), stroke: 1pt + acento)
  content((11.4, 5.65), text(size: 6pt, fill: acento)[MQTT])

  caja((12.6, 0.4), 4.2, 1.6, [*PostgreSQL* \ persistencia por lotes], color: white)
  line((14.7, 3.6), (14.7, 2), mark: (end: "stealth"), stroke: 1pt + rgb("#475569"))

  caja((19.2, 3.6), 4, 2, [*Dashboard React* \ Socket.IO · Chart.js], color: suave)
  line((16.8, 5.3), (19.2, 5.3), mark: (end: "stealth"), stroke: 1pt + acento)
  content((18, 5.65), text(size: 6pt, fill: acento)[WebSocket])
  line((19.2, 3.9), (16.8, 3.9), mark: (end: "stealth"), stroke: 1pt + rgb("#475569"))
  content((18, 3.55), text(size: 6pt, fill: rgb("#475569"))[REST: historial / login])
})

#figura(
  titulo: [Arquitectura general del sistema: nodo IoT, transporte, back end y dashboard.],
  diagramaArquitectura,
)

Cada lectura del robot viaja por MQTT al broker, la API la valida, la emite por WebSocket al
dashboard al instante y solo después la encola para guardarse en PostgreSQL en lotes de un
segundo.

== Arquitectura lógica del nodo IoT

El firmware del nodo está dividido en módulos con una sola responsabilidad cada uno, que el
programa principal coordina en un bucle no bloqueante:

#figura(
  titulo: [Arquitectura lógica del nodo IoT (módulos del firmware y su relación con el hardware).],
  canvas(length: 0.62cm, {
    import draw: *
    let m(pos, w, et, color: white) = {
      rect(pos, (pos.at(0) + w, pos.at(1) + 1.5), fill: color, stroke: 1pt + tinta, radius: 2pt)
      content((pos.at(0) + w / 2, pos.at(1) + 0.75), text(size: 7pt, align(center, et)))
    }
    let flecha(a, b) = line(a, b, mark: (end: "stealth"), stroke: 0.9pt + rgb("#475569"))
    // Capa hardware
    content((-0.3, 0.75), text(size: 7pt, fill: rgb("#475569"))[*Hardware*], anchor: "east")
    m((0, 0), 4, [3× HC-SR04 \ batería (ADC)], color: rgb("#E7EBEF"))
    m((5, 0), 4, [2× TCRT5000], color: rgb("#E7EBEF"))
    m((10, 0), 4, [TB6612FNG \ motores], color: rgb("#E7EBEF"))
    m((15, 0), 4, [Wi-Fi / ESP-NOW], color: rgb("#E7EBEF"))
    // Capa drivers
    content((-0.3, 3.25), text(size: 7pt, fill: rgb("#475569"))[*Módulos*], anchor: "east")
    m((0, 2.5), 4, [`sensores.py`], color: suave)
    m((5, 2.5), 4, [`suelo.py`], color: suave)
    m((10, 2.5), 4, [`motores.py`], color: suave)
    m((15, 2.5), 4, [Red: Wi-Fi \ MQTT · ESP-NOW], color: suave)
    flecha((2, 1.5), (2, 2.5))
    flecha((7, 1.5), (7, 2.5))
    flecha((12, 2.5), (12, 1.5))
    flecha((17, 1.5), (17, 2.5))
    flecha((9, 3.25), (10, 3.25))
    content((9.5, 3.8), text(size: 6pt, fill: rojo)[filtra])
    // Capa control
    content((-0.3, 5.75), text(size: 7pt, fill: rgb("#475569"))[*Control*], anchor: "east")
    m((0, 5), 19, [`main.py` — bucle cooperativo: 1) seguridad y órdenes · 2) sensores · 3) telemetría MQTT \ `configuracion.py` — pines, credenciales y constantes calibradas], color: white)
    flecha((2, 4), (2, 5))
    flecha((7, 4), (7, 5))
    flecha((12, 5), (12, 4))
    flecha((17, 5), (17, 4))
  }),
)

La regla clave de la arquitectura es que *la seguridad física vive en el nodo*: `suelo.py`
filtra en `motores.py` cualquier orden de ruedas, venga del mando, de la navegación autónoma o
del dashboard, sin esperar a ningún servidor.

== Esquema electrónico y diagrama del circuito

#figure(
  block(
    stroke: 0.5pt + rgb("#E7E2DD"), inset: 10pt, radius: 4pt, width: 100%,
    image("img/wokwi.png", width: 85%),
  ),
  caption: [Diagrama del circuito elaborado en Wokwi: ESP32, 3× HC-SR04, 2× TCRT5000, TB6612FNG con dos motores, LM2596, batería 2× 18650 y ventilador de succión.],
)

#figure(
  block(
    stroke: 0.5pt + rgb("#E7E2DD"), inset: 10pt, radius: 4pt, width: 100%,
    image("img/fritzing.png", width: 85%),
  ),
  caption: [Diagrama de conexiones del robot elaborado en Fritzing, con los sensores de suelo y el motor de succión.],
)

=== Asignación de pines

Referencia completa de conexiones (`firmware/configuracion.py`), incluyendo los sensores de
suelo y el motor de succión:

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
    [Batería (ADC)], [GPIO 34], [Divisor resistivo, factor calibrado 4.4],
    [Motor de succión], [Puerta MOSFET ← GPIO 33], [*Reservado*: resistencia de puerta
      220 Ω y pull-down 10 kΩ; motor entre +BAT y drenador, diodo 1N5819 en antiparalelo],
  ),
  caption: [Asignación de pines del nodo IoT.],
)

=== Alimentación

La batería 2S de 18650 (6.6–8.4 V) alimenta dos ramas separadas:

- *Rama de lógica (5 V)*: el LM2596 reduce la batería a 5 V para el ESP32 (que genera sus
  3.3 V con su propio regulador), los HC-SR04, los TCRT5000 y la lógica del TB6612FNG.
- *Rama de potencia (VBAT)*: el VM del TB6612FNG y el motor de succión se alimentan
  directamente de la batería, para que los picos de corriente de los motores no pasen por el
  LM2596 ni reinicien el ESP32.

Todas las masas son comunes, condición necesaria para que las señales PWM y la puerta del
MOSFET tengan una referencia válida.

=== Etapa del motor de succión (lista para montar)

#figura(
  titulo: [Etapa de potencia del motor de succión (conmutación low-side con MOSFET).],
  canvas(length: 0.6cm, {
    import draw: *
    let g = 1pt + tinta
    line((0, 8), (12, 8), stroke: g)
    content((0, 8.5), text(size: 7pt)[*+VBAT (7.4 V)*], anchor: "west")
    rect((5, 5), (7, 7), stroke: g, fill: suave, radius: 2pt)
    content((6, 6), text(size: 7pt)[*M* \ succión])
    line((6, 8), (6, 7), stroke: g)
    line((6, 5), (6, 3.6), stroke: g)
    line((6, 7.5), (9, 7.5), (9, 6.6), stroke: g)
    line((9, 5.4), (9, 4.3), (6, 4.3), stroke: g)
    rect((8.4, 5.4), (9.6, 6.6), stroke: g)
    content((9, 6), text(size: 6pt)[D])
    content((9.8, 6), text(size: 6.5pt)[1N5819], anchor: "west")
    rect((5, 2), (7, 3.6), stroke: g, fill: white, radius: 2pt)
    content((6, 2.8), text(size: 6.5pt)[IRLZ44N])
    line((6, 2), (6, 0.5), stroke: g)
    line((4, 0.5), (8, 0.5), stroke: 1.5pt + tinta)
    content((8.2, 0.5), text(size: 7pt)[GND común], anchor: "west")
    line((5, 2.8), (2.6, 2.8), stroke: g)
    rect((1.4, 2.5), (2.6, 3.1), stroke: g)
    content((2, 3.5), text(size: 6pt)[220 Ω])
    line((1.4, 2.8), (0, 2.8), stroke: 1pt + acento)
    content((-0.2, 2.8), text(size: 7pt, fill: acento)[*GPIO 33*], anchor: "east")
    line((3.6, 2.8), (3.6, 2.2), stroke: g)
    rect((3.3, 1.2), (3.9, 2.2), stroke: g)
    content((3.1, 1.7), text(size: 6pt)[10 kΩ], anchor: "east")
    line((3.6, 1.2), (3.6, 0.5), stroke: g)
  }),
)

El motor de succión queda resuelto a nivel de circuito; su incorporación *solo requiere
montarlo y conectarlo* en los bornes previstos: motor DC tipo 370 de 7.4 V con turbina
centrífuga (0.8–1.5 A), conmutado por un MOSFET IRLZ44N de nivel lógico en configuración
low-side, con diodo Schottky 1N5819 contra el pico inductivo y pull-down de 10 kΩ para que
arranque apagado. El GPIO 33 está libre y reservado; encenderlo es una línea de MicroPython:

```python
# Motor de succión (pendiente de montaje): GPIO 33 → puerta del IRLZ44N
succion = PWM(Pin(33), freq=20000, duty=0)
succion.duty(1023)   # 100 % de succión; duty(0) la apaga
```

#nota[El motor de succión *no está montado ni activado en el firmware actual*: el circuito,
  el pin y la etapa de potencia están definidos para que su integración sea únicamente de
  montaje y conexión. La batería 2S soporta el consumo adicional (≈ 1.5 A) sin cambiar de
  fuente, aunque reducirá la autonomía de cada sesión.]

== Descripción técnica de componentes

=== Microcontrolador

*ESP32 DevKit* (doble núcleo Xtensa a 240 MHz, 520 KB de SRAM, Wi-Fi 802.11 b/g/n y
Bluetooth, ADC de 12 bits, PWM por hardware). Se eligió por integrar Wi-Fi —imprescindible
para publicar por MQTT— y por soportar MicroPython, lo que acelera el desarrollo y permite
probar módulos en el PC.

=== Sensores

#figure(
  table(
    columns: (auto, 1fr, 1.2fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Sensor], [Especificación técnica], [Función en el proyecto]),
    [*3× HC-SR04* \ (ultrasónico)],
    [5 V, 15 mA · 40 kHz · rango 2–400 cm · resolución ≈ 3 mm · cono ≈ 15° · salida por
     ancho de pulso (TRIG/ECHO)],
    [Distancia a paredes y muebles en tres frentes (−45°, 0°, +45°). Base de la evasión y
     del mapeo ultrasónico.],

    [*2× TCRT5000* \ (IR reflectivo con LM393)],
    [Emisor IR 950 nm + fototransistor · distancia útil 1–25 mm · salida digital DO con
     umbral ajustable · 3.3–5 V],
    [*Anticaídas*: miran al suelo delante de cada rueda; si el IR no rebota hay un escalón y
     se bloquea el movimiento hacia el hueco.],

    [*Divisor resistivo + ADC* \ (batería)],
    [ADC de 12 bits (GPIO 34) · divisor ≈ 100 kΩ / 30 kΩ (factor 4.4) · 16 muestras
     promediadas],
    [Voltaje de la batería 2S (6.6–8.4 V) convertido a porcentaje de autonomía.],
  ),
  caption: [Sensores del nodo IoT.],
)

*Principio de medida*: el HC-SR04 recibe un pulso de 10 µs en TRIG, emite 8 pulsos a 40 kHz y
mantiene ECHO en alto hasta recibir el rebote; la distancia es
$d approx t_"eco" \/ 58$ (cm, con $t$ en µs). El TCRT5000 entrega `0` con suelo debajo (el IR
rebota) y `1` sobre un hueco. Ambos se leen por GPIO digital, sin buses, porque no lo
necesitan: un sensor I²C equivalente (VL53L0X) costaría varias veces más.

=== Actuadores y potencia

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Componente], [Función]),
    [*TB6612FNG* (puente H dual)], [Dirección y velocidad de los dos motorreductores por PWM a
      20 kHz (1.2 A por canal)],
    [*2× motorreductores con ruedas*], [Tracción diferencial del robot],
    [*Motor de succión* (DC 7.4 V tipo 370 con turbina)], [Aspiración del polvo hacia el
      depósito. *Diseñado en el circuito, pendiente de montaje*],
    [*MOSFET IRLZ44N + diodo 1N5819*], [Conmutación del motor de succión desde el ESP32 y
      protección contra el pico inductivo],
    [*2× pilas 18650 + portapilas*], [Fuente de energía (2S, 6.6–8.4 V)],
    [*LM2596*], [Regulador reductor al riel de 5 V de la lógica],
  ),
  caption: [Actuadores y componentes de potencia.],
)

== Lógica de lectura, procesamiento local y control en el nodo (firmware)

El programa principal (`firmware/main.py`) es un bucle cooperativo que nunca se bloquea. En
cada vuelta, en orden de prioridad:

1. *Seguridad y órdenes*: lee los TCRT5000 y filtra la orden de ruedas vigente
  (`vigilar_suelo()`); atiende órdenes ESP-NOW (clásico) o MQTT (beta) y detiene los motores si
  no llega ninguna orden en 250 ms (`TIEMPO_PARADA_MS`).
2. *Sensores*: un HC-SR04 por iteración (ronda izquierdo → central → derecho cada ≥ 15 ms),
  para no bloquear con los hasta 12 ms de espera de un eco, y la batería en la misma cadencia.
3. *Telemetría*: cada 500 ms (2 Hz) publica un JSON por MQTT.

```python
if time.ticks_diff(ahora, ultima_lectura) >= 15:
    ultima_lectura = ahora
    sensores.actualizar_un_sensor()
    voltaje_bateria, porcentaje_bateria = sensores.leer_bateria()
```

*Procesamiento local de los sensores de suelo* (`suelo.py`): se exige un número mínimo de
lecturas seguidas sin reflejo para declarar hueco, de modo que una junta oscura entre baldosas
no frene el robot pero un escalón sí. Como cada sensor conoce su posición en el chasis, el
firmware sabe qué movimiento prohibir: un sensor delantero que ve hueco prohíbe avanzar; uno
trasero, retroceder.

```python
def actualizar(self):
    for nombre, pin in self.pines.items():
        if pin.value() == cfg.SUELO_NIVEL_HUECO:
            self.seguidas[nombre] += 1
        else:
            self.seguidas[nombre] = 0
        self.vacio[nombre] = self.seguidas[nombre] >= cfg.SUELO_LECTURAS
```

*Procesamiento local de la batería*: promedio de 16 muestras de la ADC (el PWM de los motores
añade decenas de mV de ruido) y factor del divisor calibrado contra el pin real (media de
1.912 V con 6 mV de deriva para la batería cargada a 8.4 V).

*Control autónomo (firmware beta)*: `firmware_beta/navegacion.py` decide localmente avanzar,
girar o retroceder según las tres distancias (esquiva bajo 15 cm), y `calibracion_pared.py`
calibra el giro, el ángulo real de cada sensor y la velocidad lineal frente a una pared plana.

// ===========================================================================
= Diseño de la Red IoT (Pregunta 2)

== Topología y arquitectura de la red IoT

La red sigue una *topología en estrella* alrededor de un broker MQTT: cada robot es un nodo
hoja que solo habla con el broker, y el back end es otro cliente del mismo broker. El robot se
conecta a la red Wi-Fi doméstica (modo estación) y desde el router sale a internet hacia el
VPS. En el firmware clásico existe además un enlace *punto a punto* ESP-NOW entre un mando y el
robot, que no depende del Wi-Fi.

== Diagrama de red y flujo de comunicación

#figura(
  titulo: [Diagrama de red: nodos, router doméstico, servicios en el VPS y clientes web.],
  canvas(length: 0.62cm, {
    import draw: *
    let caja(pos, w, h, et, color: white, dashed: false) = {
      let borde = if dashed { (paint: rgb("#94A3B8"), thickness: 1pt, dash: "dashed") } else { 1pt + tinta }
      rect(pos, (pos.at(0) + w, pos.at(1) + h), fill: color, stroke: borde, radius: 2pt)
      content((pos.at(0) + w / 2, pos.at(1) + h / 2), text(size: 7pt, align(center, et)))
    }
    let enlace(a, b, et, color: acento) = {
      line(a, b, mark: (end: "stealth", start: "stealth"), stroke: 1pt + color)
      content(((a.at(0) + b.at(0)) / 2, (a.at(1) + b.at(1)) / 2 + 0.4), text(size: 6pt, fill: color)[#et])
    }
    caja((0, 5), 3.4, 1.6, [*Robot 1* \ ESP32], color: suave)
    caja((0, 2.2), 3.4, 1.6, [*Robot N* \ ESP32], color: suave)
    caja((0, -0.6), 3.4, 1.4, [Mando ESP-NOW], color: rgb("#E7EBEF"), dashed: true)
    line((1.7, 0.8), (1.7, 2.2), stroke: (paint: rgb("#94A3B8"), dash: "dashed"))
    caja((5.2, 3.5), 3, 1.8, [*Router* \ Wi-Fi 2.4 GHz])
    line((3.4, 5.8), (5.2, 4.6), stroke: 1pt + acento)
    line((3.4, 3), (5.2, 4.2), stroke: 1pt + acento)
    content((4.3, 5.7), text(size: 6pt, fill: acento)[Wi-Fi])
    caja((9.8, 3.5), 2.6, 1.8, [*Internet*], color: rgb("#F1F5F9"))
    enlace((8.2, 4.4), (9.8, 4.4), [MQTT/TLS])
    // VPS
    rect((13.8, -0.8), (21.6, 7.2), stroke: (paint: tinta, thickness: 1pt, dash: "dotted"), radius: 3pt)
    content((17.7, 6.8), text(size: 7pt, weight: "bold")[VPS (nube)])
    caja((14.4, 4.6), 3, 1.6, [*Mosquitto* \ 8883 TLS], color: white)
    caja((18.2, 4.6), 3, 1.6, [*API Express* \ :4000], color: suave)
    caja((18.2, 1.9), 3, 1.6, [*PostgreSQL* \ localhost], color: white)
    caja((14.4, 1.9), 3, 1.6, [*Proxy HTTPS*], color: white)
    enlace((12.4, 4.8), (14.4, 5.4), [8883])
    enlace((17.4, 5.4), (18.2, 5.4), [1883 local], color: rgb("#475569"))
    line((19.7, 4.6), (19.7, 3.5), mark: (end: "stealth", start: "stealth"), stroke: 1pt + rgb("#475569"))
    line((17.4, 2.7), (18.2, 3.2), mark: (end: "stealth", start: "stealth"), stroke: 1pt + rgb("#475569"))
    line((12.4, 4), (14.4, 2.7), mark: (end: "stealth", start: "stealth"), stroke: 1pt + verde)
    content((12.6, 2.9), text(size: 6pt, fill: verde)[HTTPS / WSS])
    caja((9.6, 0), 3, 1.6, [*Navegador* \ dashboard], color: suave)
    line((11.1, 1.6), (11.1, 3.5), mark: (end: "stealth", start: "stealth"), stroke: 1pt + verde)
  }),
)

Flujo de comunicación:

1. *Robot → router → Mosquitto*: el ESP32 publica su telemetría por MQTT sobre TLS al puerto
  8883 del VPS, autenticado con su propio usuario y clave.
2. *Mosquitto → API*: la API está suscrita al broker por el puerto local 1883 (que no escucha
  hacia internet), valida cada mensaje y lo procesa en orden por robot.
3. *API → dashboard*: cada lectura válida se emite al instante por Socket.IO (WebSocket
  seguro, a través del proxy HTTPS) a la sala del robot.
4. *API → PostgreSQL*: la lectura se encola y se guarda en lotes cada segundo.
5. *Dashboard → API → robot*: los cambios de configuración y las órdenes del modo beta vuelven
  por el mismo camino, publicados por la API en el tópico del robot.

== Protocolos de comunicación y transporte

#{
  let plomo = rgb("#94A3B8")
  figure(
    table(
      columns: (auto, auto, 1fr),
      stroke: tablaStroke,
      inset: 8pt,
      fill: tablaFill,
      filaEncabezado([Protocolo], [Tramo], [Para qué]),
      [*Wi-Fi 802.11 b/g/n* \ (2.4 GHz)], [ESP32 ↔ router], [Enlace del robot hacia internet],
      [*MQTT 3.1.1* \ (TLS, 8883)], [ESP32 ↔ Mosquitto ↔ API],
        [Telemetría, estado de conexión y configuración. Conexión persistente y ligera],
      [*WebSocket* \ (Socket.IO)], [API ↔ dashboard],
        [Datos en vivo apenas llegan, autenticado desde el handshake],
      [*HTTPS/REST* \ (JSON)], [Dashboard ↔ API],
        [Lo que no es tiempo real: login, historial, CSV, administración],
      text(weight: "bold", fill: plomo)[ESP-NOW],
        text(fill: plomo)[Mando ↔ ESP32 (modo clásico)],
        text(fill: plomo)[Órdenes manuales de reacción rápida, sin Wi-Fi ni back end],
    ),
    caption: [Protocolos utilizados en cada tramo.],
  )
}

Se eligió MQTT en vez de solo HTTP para la telemetría por cuatro motivos: *latencia* (una
conexión persistente evita abrir una conexión TLS nueva en cada envío a 2 Hz), *configuración
sin sondeo* (el robot se suscribe a `config`), *detección de caída gratuita* (*Last Will*) y
*configuración retenida* (un robot que arranca recibe la configuración vigente sin pedirla).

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

== Configuración de red, conectividad y tolerancia a fallos

*Configuración del nodo*: `configuracion.py` define SSID y clave Wi-Fi, servidor
(`iot-dashboard.tumype.com`), puerto 8883 con TLS, `ROBOT_ID` (que es a la vez el usuario
MQTT y el prefijo de sus tópicos) y la clave entregada por el dashboard al dar de alta el robot.

*Conexión Wi-Fi con timeout* (`conexion_wifi.py`):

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

*Mecanismos de tolerancia a fallos*:

1. *Last Will*: mensaje retenido `en_linea: false` que Mosquitto publica si el robot se
  desconecta sin avisar (corte de energía, pérdida de señal).
2. *Reconexión MQTT cada 5 s sin bloquear*: `intentar_reconectar()` se llama en cada vuelta
  del bucle; sensores, motores y protección anticaídas siguen funcionando mientras tanto.
3. *Degradación explícita*: sin Wi-Fi el programa no se detiene; en el modo clásico el mando
  ESP-NOW sigue operativo porque no depende del router.
4. *Parada de seguridad*: si no llega ninguna orden en 250 ms, los motores se detienen.
5. *Lado servidor y navegador*: la API marca fuera de línea un robot que no publica en 4 s, y
  el cliente Socket.IO se reconecta solo y recibe de nuevo el estado inicial.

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

*Seguridad de la red*: TLS en el puerto público, credencial propia por robot y ACL por
prefijo (cada robot solo puede publicar y suscribirse bajo `roomba/{su_id}/`).

// ===========================================================================
= Diseño de la Base de Datos (Pregunta 3)

== Tipo de base de datos elegida y justificación técnica

Se usa *PostgreSQL* (relacional) instalado en el propio VPS y administrado por la API con el
cliente `pg`. Justificación:

- Los datos tienen relaciones claras y estables (usuario → robots → sesiones → lecturas), que
  un modelo relacional con llaves foráneas y borrado en cascada expresa directamente.
- Las reglas del dominio (rangos de PWM y distancia, una sola sesión activa por robot,
  configuración obligatoria por robot) se garantizan en el motor con `CHECK`, índices únicos
  parciales y *triggers*, no solo en el código.
- La agregación temporal (por minuto y por hora) se resuelve con vistas SQL.
- Estar en el mismo VPS que la API y el broker elimina la latencia de un servicio gestionado
  externo (como Supabase) en el camino crítico de escritura.

== Modelo entidad-relación y estructura de tablas

#figura(
  titulo: [Diagrama entidad-relación del esquema (`apps/api/db/schema.sql`).],
  image("assets/diagrama-er.png", width: 100%),
)

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Tabla], [Qué guarda]),
    [`usuarios`], [Cuentas: correo, hash bcrypt de la contraseña, nombre, rol
      (`admin` / `cliente`), si está activa y si puede usar el modo de mapeo],
    [`preferencias_usuario`], [1 a 1 con `usuarios`: tema e interfaz del panel (JSONB)],
    [`dispositivos`], [Un robot físico: `id` (= usuario MQTT), dueño, nombre, ubicación, token
      como hash bcrypt y cifrado, estado de conexión y versión de firmware],
    [`configuracion_dispositivo`], [1 a 1 con `dispositivos`: PWM de crucero, ángulos de los
      sensores, *posiciones de los sensores de suelo* (`sensores_suelo`), calibración de
      movimiento y habitación activa],
    [`salas`], [Habitación del modo de mapeo: polígono, dimensiones y puertas],
    [`mapas`], [1 a 1 con `salas`: rejilla de ocupación y cobertura],
    [`sesiones`], [Ciclo de limpieza: inicio, fin (`NULL` = activa), total de lecturas y
      batería al inicio/fin],
    [`lecturas`], [Telemetría: una fila por mensaje del ESP32],
  ),
  caption: [Tablas del esquema relacional.],
)

Relación de los campos con los objetivos del proyecto: las *distancias* alimentan el radar,
el mapa de calor y la distancia mínima por sesión; el *PWM con signo* permite deducir si el
robot avanzaba, retrocedía o giraba y su tiempo en marcha; la *batería* mide la autonomía por
sesión; `sesion_id` agrupa un ciclo de limpieza; y `sensores_suelo` le dice al robot dónde
están montados sus TCRT5000.

== Tipos de datos, llaves y restricciones de integridad

Detalle de la tabla principal, `lecturas`:

#figure(
  table(
    columns: (auto, auto, 1fr),
    stroke: tablaStroke,
    inset: 6pt,
    fill: tablaFill,
    filaEncabezado([Campo], [Tipo], [Llave / restricción]),
    [`id`], [`BIGSERIAL`], [Llave primaria],
    [`dispositivo_id`], [`TEXT`], [FK → `dispositivos.id`, `ON DELETE CASCADE`],
    [`sesion_id`], [`BIGINT`], [FK → `sesiones.id`, `ON DELETE CASCADE`],
    [`distancia_izquierda_cm` \ `distancia_central_cm` \ `distancia_derecha_cm`],
      [`NUMERIC`], [`CHECK BETWEEN 0 AND 400`; `NULL` = el eco no volvió],
    [`movimiento_izquierda` \ `movimiento_derecha`], [`SMALLINT`], [`CHECK BETWEEN -255 AND 255`],
    [`bateria_voltios`], [`NUMERIC`], [Voltaje medido por la ADC],
    [`bateria_porcentaje`], [`SMALLINT`], [`CHECK BETWEEN 0 AND 100`],
    [`creado_en`], [`TIMESTAMPTZ`], [Hora de la lectura (`DEFAULT now()`)],
  ),
  caption: [Campos de la tabla `lecturas`.],
)

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 6pt,
    fill: tablaFill,
    filaEncabezado([Regla], [Qué garantiza]),
    [`CHECK rol IN ('admin','cliente')`], [Solo esos roles son válidos.],
    [`uniq_sesion_activa_por_dispositivo` \ (único parcial, `WHERE finalizada_en IS NULL`)],
      [Un robot no puede tener dos sesiones abiertas a la vez.],
    [`uniq_sala_nombre_por_dispositivo`], [Dos habitaciones del mismo robot no pueden
      llamarse igual.],
    [`correo` único en `usuarios`], [No hay dos cuentas con el mismo correo.],
    [`ON DELETE CASCADE`], [Borrar una cuenta no deja filas huérfanas.],
    [`ON DELETE SET NULL` en `sala_activa_id`], [Borrar la sala activa no borra el robot.],
    [Trigger `trg_configuracion_por_defecto`], [Todo robot nuevo tiene su configuración.],
  ),
  caption: [Restricciones de integridad.],
)

*Optimización*: índices compuestos `idx_lecturas_dispositivo (dispositivo_id, creado_en DESC)`,
`idx_lecturas_sesion`, `idx_sesiones_dispositivo` e `idx_dispositivos_usuario`; inserción por
lotes con un único `INSERT ... SELECT * FROM unnest(...)` por segundo; y vistas
`v_lecturas_por_minuto`, `v_lecturas_por_hora` y `v_resumen_sesion` para no enviar miles de
filas crudas al navegador.

== Seguridad de la base de datos

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Técnica], [Cómo se aplica]),
    [*Políticas de acceso por rol y por propiedad*],
      [Ningún cliente accede a la base directamente: todo pasa por la API, que revalida el
       JWT contra `usuarios` en cada petición y aplica `exigirPropiedad()` —un `cliente` solo
       lee y modifica las filas de sus propios robots; un `admin`, todas—. La misma regla se
       aplica al unirse a una sala de Socket.IO.],
    [*Row Level Security (RLS)*],
      [No se activa RLS de PostgreSQL porque la base tiene un único usuario de servicio (la
       API) y ningún cliente se conecta a ella con su propia identidad, como sí ocurre en
       Supabase. La política equivalente a RLS —filtrar por `usuario_id` del dueño— se aplica
       en todas las consultas de la API.],
    [*Encriptación*],
      [Contraseñas con *bcrypt* (factor 10); token del robot como hash bcrypt y, además,
       cifrado con *AES-256-GCM* para poder mostrárselo a su dueño; el broker guarda su propio
       hash PBKDF2-SHA512. Transporte cifrado (TLS/HTTPS) hasta el VPS.],
    [*Gestión segura de credenciales*],
      [`DATABASE_URL`, `JWT_SECRET` y la clave del broker se leen de variables de entorno
       (`.env`, fuera del repositorio) y se validan con Zod al arrancar; sin `JWT_SECRET` de
       al menos 16 caracteres la API no inicia.],
    [*Prevención de inyecciones*],
      [Todas las consultas son parametrizadas (`$1`, `$2`, …) con el cliente `pg`; ninguna
       concatena texto del usuario. Además, todo cuerpo de petición pasa por un esquema Zod
       antes de llegar a SQL.],
    [*Aislamiento de red*],
      [PostgreSQL queda con su configuración por defecto (solo `localhost`) y su puerto no se
       abre en el VPS.],
  ),
  caption: [Técnicas de seguridad aplicadas a la base de datos.],
)

// ===========================================================================
= Diseño de Front End (Pregunta 4)

== Arquitectura y tecnologías utilizadas

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 6.5pt,
    fill: tablaFill,
    filaEncabezado([Tecnología], [Uso]),
    [*React 18 + TypeScript*], [Interfaz por componentes con tipado estático],
    [*Vite*], [Empaquetado y servidor de desarrollo],
    [*TailwindCSS 4*], [Estilos, modo oscuro y diseño responsivo],
    [*React Router 6*], [Navegación y rutas protegidas],
    [*TanStack Query*], [Caché y estado de los datos del servidor (REST)],
    [*Socket.IO client*], [Telemetría en vivo],
    [*Chart.js + react-chartjs-2*], [Gráficas (con plugins de zoom y anotaciones)],
    [*react-grid-layout*], [Tarjetas del panel reordenables y redimensionables],
    [*`@iot/shared`*], [Tipos, umbrales y geometría compartidos con el back end],
  ),
  caption: [Tecnologías del front end (`apps/web`).],
)

El código se organiza en `pages/` (una vista por ruta), `components/` (tarjetas y diálogos
reutilizables) y `lib/` (cliente HTTP, socket, autenticación, gráficas, tema y avisos).

== Estructura de vistas, navegación y experiencia de usuario

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 6.5pt,
    fill: tablaFill,
    filaEncabezado([Vista], [Para qué]),
    [`/login`, `/registro`], [Acceso; el registro enlaza la política de privacidad],
    [`/` (Panel)], [Dashboard en vivo del robot seleccionado],
    [`/historial`], [Telemetría por rango de fechas, con agregación y CSV],
    [`/sesiones`], [Ciclos de limpieza y su resumen],
    [`/robots`], [Alta de robots, credenciales y estado de conexión],
    [`/mapa`], [Beta de mapeo (solo con permiso)],
    [`/perfil`], [Datos de la cuenta, contraseña y eliminar cuenta],
    [`/privacidad`], [Política de privacidad pública],
    [`/admin`, `/admin/usuarios`, `/admin/robots`], [Administración (solo rol `admin`)],
  ),
  caption: [Vistas del front end.],
)

Experiencia de usuario: menú lateral fijo con el robot activo en la barra superior, umbrales
de color coherentes en todo el panel (rojo bajo 15 cm, ámbar bajo 30 cm), estados vacíos
explícitos («Sin datos en este rango», «fuera de línea»), confirmación antes de acciones
destructivas y avisos (*toasts*) para cada error o acción completada.

#figure(
  image("assets/cap-login.jpg", width: 78%),
  caption: [Pantalla de inicio de sesión en producción.],
)

== Integración con autenticación y control de acceso

- *Registro* (`POST /api/auth/signup`): nombre de 2–80 caracteres, correo normalizado y
  contraseña de al menos 8 caracteres con letra y número, validados con Zod en el formulario y
  en la API. Toda cuenta nueva es `cliente`.
- *Inicio de sesión* (`POST /api/auth/login`): devuelve un JWT HS256 de 12 horas. Con
  «Recordarme» se guarda en `localStorage`; si no, en `sessionStorage`. Se elimina al cerrar
  sesión.
- *Rutas protegidas* (`App.tsx`): `SoloInvitados` aparta a usuarios ya logueados de login y
  registro; `ExigirSesion` redirige al login sin token; `ExigirRol rol="admin"` protege la
  administración; `SoloLidar` oculta el mapa a quien no tiene el permiso.
- La API repite cada comprobación (`requireAuth`, `requireAdmin`, `exigirPropiedad`): el
  control del cliente mejora la experiencia, pero la seguridad real está en el servidor.

#figure(
  image("assets/cap-admin-usuarios.jpg", width: 78%),
  caption: [Administración de usuarios: rol, estado de la cuenta y permiso de mapeo.],
)

== Diseño responsivo y manejo de estados en el cliente

*Responsivo*: utilidades de Tailwind por punto de quiebre; el panel se comprobó en 375 px,
768 px y 1440 px de ancho.

*Manejo de estados*:

- *Estado del servidor*: TanStack Query cachea las respuestas REST por clave; cuando el back
  end emite un evento de cambio, se invalidan solo las claves afectadas y la vista se
  actualiza sin recargar.
- *Estado global*: proveedores de React para la sesión (`AuthProvider`), el socket, el tema,
  el robot seleccionado y la disposición de tarjetas del panel.
- *Estado en vivo*: las últimas lecturas llegan por Socket.IO y se mantienen en memoria con
  una ventana máxima.
- *Preferencias persistentes*: tema y disposición del panel se guardan en
  `preferencias_usuario`, así la misma cuenta ve lo mismo en cualquier dispositivo.

// ===========================================================================
= Back End (Pregunta 5)

== Arquitectura del servidor y servicios API REST

El back end (`apps/api`) es una aplicación *Node.js + Express + TypeScript* que corre en el
VPS gestionada con `pm2`, detrás de un proxy HTTPS. Se compone de cuatro servicios en el
mismo proceso:

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Servicio], [Responsabilidad]),
    [*API REST* (`routes/`)], [Autenticación, robots, datos, ingesta, mapeo y administración],
    [*Puente MQTT* (`mqtt/bridge.ts`)], [Cliente suscrito a Mosquitto: recibe telemetría y
      estado, publica configuración y órdenes; da de alta/baja credenciales en el broker],
    [*Tiempo real* (`ws.ts`)], [Servidor Socket.IO autenticado con salas por robot],
    [*Persistencia* (`persistencia.ts`)], [Buffer que vuelca lecturas a PostgreSQL cada segundo],
  ),
  caption: [Servicios del back end.],
)

La telemetría puede entrar por MQTT o por HTTP (`POST /api/ingesta`); ambos caminos validan
con el mismo esquema Zod (`telemetriaSchema`) y terminan en la misma función
`procesarTelemetria`, que *primero emite por WebSocket* y luego encola la escritura.

== Endpoints implementados

#figure(
  table(
    columns: (auto, auto, 1fr),
    stroke: tablaStroke,
    inset: 6pt,
    fill: tablaFill,
    filaEncabezado([Método], [Ruta], [Función]),
    [`POST`], [`/api/auth/signup` · `/api/auth/login`], [Registro e inicio de sesión (JWT)],
    [`GET`/`PATCH`/`DELETE`], [`/api/me`], [Ver, editar o eliminar la propia cuenta],
    [`POST`], [`/api/ingesta`], [*Recepción de telemetría* por HTTP (lotes de hasta 200)],
    [`GET`], [`/api/dispositivos/:id/lecturas`], [*Consulta* cruda o agregada por rango],
    [`GET`], [`/api/dispositivos/:id/lecturas/export.csv`], [Exportación CSV],
    [`GET`], [`/api/dispositivos/:id/sesiones`], [Historial de sesiones],
    [`GET`], [`/api/dispositivos/:id/resumen`], [Estadísticas del día y acumuladas],
    [`GET`/`PATCH`], [`/api/dispositivos/:id/configuracion`], [Configuración del robot],
    [`POST`/`PATCH`/`DELETE`], [`/api/dispositivos[/:id]`], [*Gestión*: alta, edición y baja de robots],
    [`GET`/`POST`/`PATCH`/`DELETE`], [`/api/admin/users/...`], [*Gestión* de usuarios (admin)],
    [`GET`], [`/api/salud`], [Estado de PostgreSQL, Mosquitto, buffer y clientes],
  ),
  caption: [Endpoints principales (`apps/api/src/routes/`).],
)

Ejemplo de *recepción* (POST):

```http
POST /api/ingesta
Authorization: Bearer <token-del-robot>
Content-Type: application/json

{ "dispositivoId": "roomba-sala",
  "lecturas": [{ "distancias_cm": { "izquierdo": 42.5, "central": 18.0, "derecho": null },
                 "bateria_v": 7.8,
                 "motores": { "izquierda_pwm": 180, "derecha_pwm": 180 } }] }
```

Ejemplo de *consulta* (GET):

```bash
curl -H "Authorization: Bearer <jwt-de-usuario>" \
  "https://iot-dashboard.tumype.com/api/dispositivos/roomba-sala/lecturas?agregacion=minuto&desde=2026-11-20T00:00:00Z"
```

El parámetro `agregacion` (`raw` / `minuto` / `hora`) decide si se lee la tabla cruda o una
vista agregada, con un máximo de 5000 filas por respuesta.

== Lógica de negocio, validación y seguridad en el servidor

*Lógica de negocio*: abre una sesión automáticamente con la primera lectura de un robot y la
cierra tras 2 minutos sin telemetría; marca el robot fuera de línea tras 4 s sin mensajes;
calcula el porcentaje de batería si el robot no lo envía; al dar de alta un robot genera su
`ROBOT_ID` y token y lo registra en el broker con su ACL; al eliminar una cuenta borra en
cascada sus datos, cierra sus sockets y revoca las credenciales de sus robots en Mosquitto.

*Validación*: cada cuerpo, parámetro y mensaje MQTT pasa por un esquema Zod con rangos físicos
(distancia 0–400 cm, PWM −255…255, batería 0–20 V) antes de tocar la base.

*Seguridad*:

- *Tokens*: JWT de usuario (HS256, 12 h) revalidado contra la base en cada petición; token
  propio por robot, comparado con bcrypt y con caché de 5 minutos para no gastar ≈ 100 ms de
  CPU por lote. Las identidades no se mezclan: un robot nunca inicia sesión como usuario.
- *CORS*: habilitado con el middleware `cors`. Como la autenticación va en la cabecera
  `Authorization` y no en cookies, otro origen no puede usar la sesión del usuario (no hay
  riesgo de CSRF).
- *Variables de entorno*: secretos en `.env` fuera del repositorio, validados con Zod al
  arrancar (`env.ts`).

== Manejo de errores y códigos de respuesta HTTP

Un manejador centralizado (`http.ts`) traduce cada error a su código:

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 6pt,
    fill: tablaFill,
    filaEncabezado([Código], [Cuándo]),
    [`200` / `201`], [Consulta correcta / recurso creado],
    [`400`], [Error de validación Zod, con un mensaje por campo],
    [`401`], [Sin token, token inválido o expirado, credenciales incorrectas],
    [`403`], [Cuenta desactivada al iniciar sesión o ruta solo para administradores],
    [`404`], [Recurso inexistente o que no pertenece al usuario],
    [`409`], [Correo duplicado o último administrador activo],
    [`500`], [Error no previsto: mensaje genérico y detalle solo en el log del servidor],
  ),
  caption: [Códigos de respuesta HTTP.],
)

```ts
export const errorHandler: ErrorRequestHandler = (err, _req, res, _next) => {
  if (err instanceof HttpError) {
    res.status(err.status).json({ error: err.message, fields: err.fields });
    return;
  }
  // ...
  res.status(500).json({ error: "Error interno del servidor." });
};
```

Un mensaje MQTT que no es JSON o no pasa el esquema se registra y se descarta, sin tumbar el
proceso: el robot que lo envió sigue publicando normalmente.

// ===========================================================================
= Dashboard (Pregunta 6)

== Diseño estructural del panel y distribución de métricas

El panel es una rejilla de tarjetas (`react-grid-layout`) que el usuario puede reordenar,
redimensionar, ocultar o mostrar; la disposición se guarda en su cuenta. Arriba va el
contexto (robot seleccionado, estado en línea y latencia); en la zona principal, la seguridad
inmediata (radar y distancias); debajo, el estado del equipo (batería, motores, tiempo de uso).

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Tarjeta], [Métrica]),
    [`RadarSensores` / `TarjetaDistancias`], [Distancia de cada sensor, ubicada según su ángulo
      real de montaje],
    [`TarjetaBateria`], [Gauge de batería (V y %)],
    [`TarjetaActividadMotor`], [PWM con signo de cada rueda en el tiempo],
    [`TarjetaContador`], [Tiempo de uso y en marcha de cada motor],
    [`TarjetaConectividad`], [En línea, latencia, mensajes por segundo y firmware],
    [`TarjetaSesiones` / `TarjetaEstado`], [Sesión activa y estado de movimiento],
    [`TarjetaMapa`], [Mapa de la habitación (modo beta)],
  ),
  caption: [Tarjetas del dashboard y sus métricas.],
)

== Visualización de datos históricos y en tiempo real

- *Tiempo real*: radar y gráfica de distancias en vivo, gauge de batería, actividad de cada
  motor con zoom y *pan*.
- *Histórico*: telemetría por rango y agregación, sesiones con batería al inicio/fin,
  distancia mínima por sesión, mapa de calor de obstáculos y batería por sesión.
- *Indicadores y alertas*: colores por umbral (rojo < 15 cm, ámbar < 30 cm), insignia
  «fuera de línea» en cuanto el robot deja de publicar o llega su *Last Will*, y avisos
  emergentes ante errores.

#figura(
  titulo: [Tarjetas y gráfica de distancias en vivo.],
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

== Actualización dinámica de lecturas

Al abrir un robot, el dashboard se conecta al namespace `/live` de Socket.IO enviando su JWT,
se une a la sala `robot:{id}` y recibe el estado inicial (conexión, configuración y hasta 50
lecturas en memoria) para no arrancar vacío. Después, cada evento `telemetria` actualiza las
gráficas sin recargar ni volver a pedir datos por REST. Las animaciones de Chart.js están
desactivadas porque una animación de 400 ms no termina antes del siguiente punto a 2 Hz, y el
reloj del navegador se sincroniza con el del servidor para que la latencia mostrada sea real.

== Interactividad y manejo de errores de carga

- *Filtros*: rango de fechas «desde/hasta» y agregación `raw` / `minuto` / `hora` en el
  historial, con exportación CSV del mismo rango.
- *Zoom y desplazamiento* en las series temporales.
- *Control remoto*: edición de la velocidad de crucero, los ángulos de los sensores y la
  posición de los TCRT5000 (`DialogoSensoresSuelo`), enviada por WebSocket y retransmitida al
  robot como mensaje MQTT retenido; en el modo beta, órdenes de movimiento y de mapeo.
- *Manejo de errores*: mientras carga se muestra un estado de espera; si una petición falla,
  `lib/api.ts` convierte la respuesta `4xx`/`5xx` en un aviso visible; si el socket se cae, se
  reconecta solo; si no hay datos, se muestra un estado vacío explícito en vez de una gráfica
  rota.

// ===========================================================================
= Maquetado del Proyecto (Pregunta 7)

== Diseño físico y estructural del prototipo

El robot se monta sobre un chasis circular de tracción diferencial —forma que le permite
girar sobre sí mismo sin quedar atrapado en esquinas—, con dos ruedas motrices a los lados y
apoyo libre delante y detrás.

#nota[*Insertar fotografías del prototipo*: vista superior, vista frontal con los HC-SR04 y
  vista inferior con los TCRT5000 y el hueco reservado para el motor de succión. Guardarlas en
  `docs/informe/assets/` y reemplazar esta nota por
  `#figure(image("assets/foto-....jpg"), caption: [...])`.]

== Distribución e integración de los componentes

#figura(
  titulo: [Vista superior del chasis (el frente del robot hacia arriba).],
  canvas(length: 0.42cm, {
    import draw: *
    let g = 0.8pt + tinta
    circle((0, 0), radius: 9, stroke: 1.2pt + tinta, fill: rgb("#F8FAFC"))
    rect((-9.6, -2), (-8.2, 2), fill: rgb("#334155"), stroke: none)
    rect((8.2, -2), (9.6, 2), fill: rgb("#334155"), stroke: none)
    content((-7.8, 0), text(size: 6pt)[rueda \ izq.], anchor: "west")
    content((7.8, 0), text(size: 6pt)[rueda \ der.], anchor: "east")
    for (ang, nom) in ((135deg, "US izq."), (90deg, "US central"), (45deg, "US der.")) {
      let p = (7.6 * calc.cos(ang), 7.6 * calc.sin(ang))
      circle(p, radius: 0.8, fill: suave, stroke: 1pt + acento)
      content((p.at(0), p.at(1) - 1.5), text(size: 5.5pt)[#nom])
    }
    for (px, nom) in ((-2.6, "IR suelo izq."), (2.6, "IR suelo der.")) {
      rect((px - 0.5, 5.2), (px + 0.5, 6.2), fill: rgb("#DBEAFE"), stroke: 1pt + rgb("#2563EB"))
      content((px, 4.9), text(size: 5.5pt)[#nom], anchor: "north")
    }
    rect((-3, 1.3), (3, 3.6), fill: white, stroke: g, radius: 2pt)
    content((0, 2.45), text(size: 6pt)[ESP32 + TB6612FNG])
    rect((-3, -2.5), (3, 1), fill: suave, stroke: (paint: acento, thickness: 1pt, dash: "dashed"), radius: 2pt)
    content((0, -0.75), text(size: 6pt)[Motor de succión \ + depósito (por montar)])
    rect((-4, -7), (4, -3.5), fill: white, stroke: g, radius: 2pt)
    content((0, -5.25), text(size: 6pt)[2× 18650 + LM2596])
  }),
)

- *Frente*: los tres HC-SR04 en abanico (−45°, 0°, +45°) para cubrir el frente y los
  laterales delanteros.
- *Bajo el frente*: los dos TCRT5000 a 14 cm del eje de las ruedas y ±9 cm del centro, a pocos
  milímetros del suelo, para detectar el borde *antes* de que llegue la rueda.
- *Centro*: ESP32 y driver de motores; detrás, el espacio del *motor de succión y el
  depósito*, entre las ruedas, para que la boca de aspiración quede en la zona que el robot
  recorre.
- *Atrás*: batería y regulador, que equilibran el peso de los sensores del frente.

Las posiciones de los sensores de suelo no están fijas en el código: se editan desde el
dashboard y se envían al robot, así el mismo firmware sirve para otro chasis.

== Evidencia de ensamblaje, montaje y pruebas

Pruebas realizadas sobre el prototipo en entorno real:

#figure(
  table(
    columns: (auto, 1fr, auto),
    stroke: tablaStroke,
    inset: 6.5pt,
    fill: tablaFill,
    filaEncabezado([Prueba], [Procedimiento], [Resultado]),
    [Sentido de motores], [`motores.py` mueve una rueda a la vez para detectar la montada en
      espejo], [Rueda derecha invertida por configuración],
    [Batería], [Voltímetro en bornes contra lectura de la ADC (6 muestras)], [Factor 4.4,
      deriva 6 mV],
    [Ultrasónicos], [Obstáculo a distancias conocidas en los tres frentes], [Lecturas
      coherentes; `null` sin eco],
    [Anticaídas], [Robot avanzando hacia el borde de un escalón; ajuste del potenciómetro
      sobre el suelo más oscuro], [Se bloquea el avance antes del borde],
    [Telemetría], [Robot publicando con el dashboard abierto], [Datos en vivo y guardados en
      `lecturas`],
    [Caída de red], [Cortar la energía / el Wi-Fi del robot], [Fuera de línea por *Last
      Will*; reconexión automática],
    [Calibración (beta)], [`calibracion_pared.py` frente a una pared plana], [Grados/s,
      ángulos y cm/s calculados],
  ),
  caption: [Pruebas de funcionamiento del prototipo.],
)

#nota[*Insertar fotografías del ensamblaje y de las pruebas* (montaje del circuito, robot
  frente al escalón, dashboard con el robot en línea).]

// ===========================================================================
= Definición de las Políticas de Privacidad WEB (Pregunta 8)

== Alcance y propósito

La política se aplica al sitio #link("https://iot-dashboard.tumype.com/")[iot-dashboard.tumype.com]
y a los robots vinculados a él. Su propósito es explicar con claridad qué datos se guardan,
para qué y cómo puede el usuario borrarlos. Se publica en la ruta pública
#link("https://iot-dashboard.tumype.com/privacidad")[`/privacidad`] y se enlaza desde el
formulario de registro. Está escrita para que sea verdad en el código: si cambia lo que se
guarda (`schema.sql`) o los terceros, se actualiza la página y su fecha.

== Tipos de datos recopilados y finalidad

#figure(
  table(
    columns: (auto, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Dato], [Qué se guarda]),
    [*Personales: cuenta*], [Nombre, correo, rol y fecha de alta. La contraseña solo como
      hash bcrypt.],
    [*Personales: preferencias*], [Organización del panel y tema.],
    [*Robots*], [Identificador, nombre, ubicación (texto libre), versión de firmware, estado
      de conexión. Su clave, como hash y cifrada.],
    [*Telemetría IoT*], [Distancias, potencia de cada rueda y batería, con su hora, agrupadas
      en sesiones. *No hay cámara ni micrófono*.],
    [*Mapas (modo beta)*], [Forma y medidas de las habitaciones y mapa de obstáculos. Describen
      la planta de la casa, así que se tratan como dato privado.],
  ),
  caption: [Datos que trata el servicio.],
)

*Finalidad*: solo hacer funcionar el servicio —iniciar sesión, mostrar los robots en vivo, el
historial y los mapas, y que el robot limpie sin salirse de la habitación—. No se venden ni
ceden, y no se usan para publicidad, perfiles ni para entrenar modelos de terceros. No se
guarda la dirección IP ni un registro de navegación.

== Almacenamiento, retención y medidas de protección

- *Almacenamiento*: PostgreSQL en el VPS del proyecto, sin réplicas en servicios externos.
- *Retención*: mientras exista la cuenta; el historial no se borra solo, sino cuando el
  usuario lo pide, elimina el robot o elimina la cuenta.
- *Protección*: transporte cifrado (TLS/HTTPS), contraseñas y claves con hash, token del
  robot cifrado con AES-256-GCM, cada robot limitado a sus propios tópicos MQTT y acceso a los
  datos restringido al dueño y al administrador.

== Derechos de los usuarios, cookies/sesiones y contacto

- *Acceso y rectificación*: ver y corregir sus datos; nombre y contraseña desde el perfil.
- *Eliminación*: borrar el historial de telemetría sin borrar la cuenta (a pedido), o
  «Eliminar cuenta» desde el perfil confirmando la contraseña, lo que borra al momento robots,
  sesiones, lecturas, habitaciones y mapas y revoca las claves de los robots.
- *Cookies y sesiones*: el sitio *no usa cookies*. El token de sesión (12 h) se guarda en
  `localStorage` con «Recordarme» o en `sessionStorage` sin él, y se elimina al cerrar sesión.
  Único tercero: la tipografía de Google Fonts, que ve la IP del navegador.
- *Contacto del responsable*: el administrador del servicio (equipo del proyecto) atiende
  cualquier solicitud sobre los datos. Los cambios de la política se publican con nueva fecha
  antes de entrar en vigor.

// ===========================================================================
= Conclusiones

== Resultados obtenidos respecto a los objetivos

#figure(
  table(
    columns: (1fr, auto),
    stroke: tablaStroke,
    inset: 6.5pt,
    fill: tablaFill,
    filaEncabezado([Objetivo específico], [Estado]),
    [Circuito del nodo con ultrasónicos, sensores de suelo, batería y motores], [Cumplido],
    [Motor de succión], [Diseñado; pendiente de montaje],
    [Red IoT con MQTT/TLS y reconexión automática], [Cumplido],
    [Base de datos relacional con integridad y seguridad], [Cumplido],
    [Front end con autenticación y roles], [Cumplido],
    [Back end con API REST de recepción y consulta], [Cumplido],
    [Dashboard en tiempo real e histórico], [Cumplido],
    [Prototipo montado y probado], [Cumplido],
    [Política de privacidad publicada], [Cumplido],
  ),
  caption: [Cumplimiento de los objetivos específicos.],
)

== Problemas técnicos encontrados y soluciones implementadas

#figure(
  table(
    columns: (1fr, 1fr),
    stroke: tablaStroke,
    inset: 7pt,
    fill: tablaFill,
    filaEncabezado([Problema], [Solución adoptada]),
    [Los ultrasónicos miran al frente: no ven un escalón y el robot podía caerse.],
    [Dos TCRT5000 mirando al suelo, cuyo filtro se aplica a *todas* las órdenes de ruedas.],
    [Un motor de succión en el riel de 5 V reiniciaría el ESP32 en cada arranque.],
    [Rama de potencia separada desde la batería, MOSFET de nivel lógico y diodo de rueda libre.],
    [La batería se publicaba como ≈ 1.7 V y el dashboard mostraba 0 %.],
    [Calibración del factor del divisor contra un voltímetro (4.4 en vez del 2.0 de plantilla).],
    [Guardar cada lectura en PostgreSQL añadía latencia al camino en vivo.],
    [Emitir por WebSocket primero y persistir en lotes cada segundo.],
    [Un mensaje MQTT mal formado podía tumbar la API.],
    [Todo el camino de entrada captura y registra el error sin relanzarlo.],
    [bcrypt en cada lote de ingesta era costoso para la CPU.],
    [Caché del hash del token por robot con expiración de 5 minutos.],
    [Sin encoders, el mapa dependía de una velocidad de giro supuesta.],
    [Calibración automática contra una pared plana.],
  ),
  caption: [Problemas técnicos y soluciones.],
)

== Aprendizaje logrado

La *latencia percibida* depende del orden en que se hacen las cosas (emitir antes de
persistir); la seguridad física debe vivir en el nodo y no en la red (el filtro anticaídas no
espera a ningún servidor); el hardware real necesita calibración (divisor de batería, umbral
de los TCRT5000, sentido de los motores); el sistema debe distinguir mediciones de
estimaciones; y la privacidad se diseña junto con la base de datos: la política solo puede
prometer lo que el esquema y el borrado en cascada cumplen.

// ===========================================================================
= Anexos

== Repositorio de código fuente

Repositorio completo (monorepo `pnpm`):
#link("https://github.com/alvaro-tc/iot_dashboard")[github.com/alvaro-tc/iot\_dashboard].

- *Firmware del nodo*: `firmware/` (clásico) y `firmware_beta/` (navegación y mapeo).
- *Back End*: `apps/api/` (rutas, puente MQTT, WebSocket, persistencia) y esquema
  `apps/api/db/schema.sql`.
- *Front End y dashboard*: `apps/web/`.
- *Código compartido*: `packages/shared/`.
- *Diseño electrónico*: `docs/diseno/wokwi/` y `docs/diseno/Robot_Autonomo_ESP32.fzz`.
- *Despliegue*: `infra/`.

== Capturas del sistema en funcionamiento, API, base de datos y maqueta

=== Sistema

#figure(
  image("../../_ppt_assets/cap-registro.png", width: 75%),
  caption: [Registro de una cuenta nueva.],
)
#figure(
  image("../../_ppt_assets/cap-robots.png", width: 75%),
  caption: [Gestión de robots: alta, token MQTT y estado de conexión.],
)
#figure(
  image("../../_ppt_assets/cap-mapa.png", width: 75%),
  caption: [Beta de mapeo ultrasónico de una habitación.],
)
#figure(
  image("assets/cap-panel-oscuro.jpg", width: 75%),
  caption: [Panel en modo oscuro.],
)
#figure(
  image("assets/cap-historial-live.jpg", width: 75%),
  caption: [Historial en producción.],
)
#figure(
  image("assets/cap-sesiones-live.jpg", width: 75%),
  caption: [Sesiones de limpieza en producción.],
)

=== Pruebas de API

```bash
# Estado del servidor
curl https://iot-dashboard.tumype.com/api/salud
# Inicio de sesión
curl -X POST https://iot-dashboard.tumype.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"<correo>","password":"<contraseña>"}'
```

=== Base de datos

Verificación de que la telemetría se almacena:

```sql
SELECT creado_en, distancia_izquierda_cm, distancia_central_cm, distancia_derecha_cm,
       movimiento_izquierda, movimiento_derecha, bateria_porcentaje
FROM lecturas
WHERE dispositivo_id = '<id-del-robot>'
ORDER BY creado_en DESC
LIMIT 10;
```

#nota[*Insertar capturas* de la respuesta de `/api/salud`, de esta consulta en `psql` y de la
  maqueta.]

// ===========================================================================
= Referencias

- PostgreSQL 16 — Documentación oficial. #link("https://www.postgresql.org/docs/")
- MQTT Version 3.1.1 — OASIS Standard. #link("https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/mqtt-v3.1.1.html")
- Eclipse Mosquitto — Documentación. #link("https://mosquitto.org/documentation/")
- Express.js — Guía de referencia. #link("https://expressjs.com/")
- Socket.IO — Documentación. #link("https://socket.io/docs/v4/")
- React — Documentación oficial. #link("https://react.dev/")
- TanStack Query — Documentación. #link("https://tanstack.com/query/latest")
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

// ===========================================================================
= Enlace Repositorio GitHub

#align(center)[
  #v(1cm)
  #text(size: 14pt, weight: "bold")[
    #link("https://github.com/alvaro-tc/iot_dashboard")[https://github.com/alvaro-tc/iot_dashboard]
  ]
  #v(0.5cm)
  Despliegue en producción:
  #link("https://iot-dashboard.tumype.com/")[https://iot-dashboard.tumype.com/]
]
