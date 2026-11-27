# Prompts para Gemini — diapositivas nuevas (Tercera Evaluación)

Canva de referencia: "Segunda Evaluacion IoT" (25 diapositivas).
Cada prompt genera **una imagen 16:9** que se pega en Canva sobre una diapositiva en blanco
del mismo diseño (como las diapositivas 3, 4, 6, 7, 9–13 y 15 actuales).

## 0. Bloque de estilo (pegar al inicio de CADA prompt)

```
Genera una diapositiva horizontal 16:9 (1920x1080) con este estilo exacto:
- Fondo de hoja de cuaderno blanca con renglones horizontales gris azulado muy claros y una
  línea vertical de margen roja-anaranjada (#E8735A) a unos 8 % del borde izquierdo.
- Título arriba a la izquierda, después del margen, en letra manuscrita gruesa negra tipo
  marcador (estilo "Sniglet/Gochi Hand"), grande.
- Ilustraciones dibujadas a mano estilo boceto técnico: contornos negros con trazo de tinta
  irregular, coloreado con rotulador/acuarela suave (naranja, verde menta, azul, amarillo,
  rojo), sombreado con rayas.
- Etiquetas en letra manuscrita negra limpia, unidas a cada elemento con flechas curvas
  dibujadas a mano.
- Textos cortos y legibles, en español, SIN faltas de ortografía. Escribe exactamente los
  textos indicados entre comillas, ningún texto adicional.
- Mucho espacio en blanco; nada de logotipos ni marcas de agua.
```

> Consejo: si Gemini deforma algún texto, pídele "regenera solo con los textos exactos" o
> deja el texto fuera de la imagen y escríbelo encima en Canva con la fuente del título.

---

## 1. Contenido (reemplaza la diapositiva 2)

```
[ESTILO]
Diapositiva de índice. Título centrado: "Contenido".
Arriba a la izquierda una mano dibujada sosteniendo una pieza de rompecabezas verde menta;
arriba a la derecha una lupa azul. Debajo, dos columnas numeradas (números en manuscrita
gruesa, textos en manuscrita fina):
"01. Circuito del nodo IoT"   "06. Script MicroPython"
"02. Red IoT"                 "07. Dashboard"
"03. Base de datos"           "08. Maquetado"
"04. Front End"               "09. Política de privacidad"
"05. Back End"
```

## 2. Nodo IoT actualizado (reemplaza la diapositiva 3)

```
[ESTILO]
Título: "1. Diseño del Nodo IoT: Roomba".
Dibujo en perspectiva isométrica de un robot aspirador redondo blanco, con la tapa abierta,
mostrando los componentes (mismo dibujo boceto coloreado):
- ESP32 negro en el centro, driver de motores rojo pequeño al lado.
- 2 motorreductores amarillos con ruedas a los lados.
- 3 sensores ultrasónicos azules (dos "ojos" plateados) en el frente.
- 2 pequeños sensores infrarrojos negros con LEDs azul y negro, montados DEBAJO del frente
  mirando al suelo, con rayos rojos punteados que rebotan en el piso.
- Un motor cilíndrico con turbina en el centro-atrás sobre un depósito transparente,
  dibujado con contorno PUNTEADO naranja.
- 2 baterías 18650 verdes atrás.
Etiquetas con flechas: "Microcontrolador ESP32", "Driver TB6612FNG", "2 motorreductores",
"3 × HC-SR04 ultrasónicos", "2 × TCRT5000 (sensores de suelo)",
"Motor de succión (listo para montar)", "2 baterías 18650".
```

## 3. Selección de sensores

```
[ESTILO]
Título: "Selección de sensores".
Tres tarjetas dibujadas a mano lado a lado, cada una con el dibujo del sensor arriba y
3 líneas de texto debajo:
Tarjeta 1 (borde azul), dibujo de un HC-SR04 azul:
  "HC-SR04 × 3" / "Ultrasónico 40 kHz" / "2 – 400 cm" / "→ Evitar obstáculos"
Tarjeta 2 (borde rojo), dibujo de un módulo TCRT5000 con potenciómetro azul y rayos IR
  rebotando en el suelo:
  "TCRT5000 × 2" / "Infrarrojo 950 nm" / "Salida digital" / "→ No caer por escaleras"
Tarjeta 3 (borde verde), dibujo de dos pilas 18650 y dos resistencias:
  "Batería + ADC" / "Divisor de tensión" / "6.6 – 8.4 V" / "→ Autonomía restante"
Abajo, una cinta amarilla de resaltador con el texto:
"Bajo costo · compatibles con ESP32 · fáciles de conseguir".
```

## 4. Diagrama del circuito actualizado (reemplaza/acompaña la diapositiva 4)

```
[ESTILO]
Título: "Diagrama del circuito".
Esquema dibujado a mano con cables de colores (rojo, negro, azul, verde, amarillo), mismo
estilo que un diagrama de conexiones de cuaderno:
- Centro: placa ESP32 negra con la etiqueta "Nodo IoT".
- Arriba a la derecha: 3 sensores HC-SR04 azules en fila, etiqueta "3 × HC-SR04".
- Abajo a la derecha: 2 módulos TCRT5000 negros pequeños, etiqueta
  "2 × TCRT5000 → GPIO 35 y 39".
- Izquierda: driver rojo "Driver TB6612FNG" conectado a 2 motorreductores amarillos
  "2 × Motorreductores".
- Abajo a la izquierda: un motor gris con hélice, conectado a un transistor negro de 3 patas
  y un diodo, todo dentro de un recuadro naranja PUNTEADO, etiqueta
  "Motor de succión · MOSFET IRLZ44N · GPIO 33".
- Abajo a la derecha: 2 baterías 18650 verdes, un regulador azul "LM2596 → 5 V" y dos
  resistencias "Divisor de tensión → ADC".
```

## 5. Motor de succión: solo falta montarlo

```
[ESTILO]
Título: "Motor de succión: listo para montar".
Izquierda: esquema eléctrico dibujado a mano, simple y claro: una línea superior roja
"+ Batería 7.4 V", de ella baja un círculo con la letra "M" (motor), con un diodo dibujado
en paralelo ("Diodo 1N5819"); debajo del motor un transistor MOSFET ("IRLZ44N") cuya pata
inferior va a una línea negra "GND". De la puerta del MOSFET sale un cable naranja hacia la
izquierda con una resistencia "220 Ω" y el texto "GPIO 33".
Derecha: lista con casillas de verificación dibujadas a mano:
"✔ Pin GPIO 33 reservado"
"✔ Alimentación directa de batería"
"✔ Protección con diodo"
"☐ Montar el motor y conectarlo"
Abajo un recuadro amarillo tipo post-it con el texto:
"succion.duty(1023)  → 100 % de succión".
```

## 6. Funcionamiento del nodo IoT

```
[ESTILO]
Título: "¿Cómo funciona el nodo?".
Un ciclo circular dibujado a mano con 4 flechas que forman un círculo alrededor de un ESP32
en el centro. Cada paso es un globo de color con un icono dibujado:
1 (rojo, icono escalón con robot): "1. Seguridad: ¿hay suelo?"
2 (azul, icono mando): "2. Órdenes: ESP-NOW / MQTT"
3 (verde, icono ondas ultrasónicas): "3. Sensores: 1 HC-SR04 cada 15 ms"
4 (naranja, icono antena wifi): "4. Telemetría: cada 500 ms (2 Hz)"
En la esquina inferior derecha un recuadro con un JSON escrito a mano en letra de máquina:
'{ "distancias_cm": {...}, "bateria_v": 7.8, "motores": {...} }'
```

## 7. Explicación de los sensores

```
[ESTILO]
Título: "¿Cómo miden los sensores?".
Dos mitades divididas por una línea manuscrita vertical.
Izquierda: un HC-SR04 dibujado emitiendo ondas en arco hacia una pared de ladrillos y las
ondas regresando. Texto debajo:
"TRIG 10 µs → 8 pulsos a 40 kHz"
"distancia = tiempo del eco ÷ 58"
"Sin eco = null (nada en rango)"
Derecha: vista lateral de un robot al borde de un escalón; un TCRT5000 debajo emite un rayo
rojo que rebota en el suelo (con un check verde) y otro rayo que cae al vacío en el escalón
(con una X roja). Texto debajo:
"Con suelo: el IR rebota → 0"
"Sobre un hueco: no vuelve → 1"
"El robot bloquea el avance"
Abajo centrado, resaltado amarillo: "Pines digitales: sin buses, lectura en microsegundos".
```

## 8. Diseño de la Red IoT

```
[ESTILO]
Título: "2. Red IoT".
Topología en estrella dibujada a mano: en el centro un servidor/nube morada con el texto
"Mosquitto (broker MQTT)" y un candado "TLS 8883". Alrededor, conectados con líneas:
- izquierda: 2 robots aspiradores redondos con antena "Robot 1", "Robot 2" y la etiqueta
  "Wi-Fi → MQTT";
- derecha: caja verde "API Express" conectada a un cilindro azul "PostgreSQL";
- más a la derecha: laptop con gráficas "Dashboard" con la etiqueta "WebSocket / HTTPS".
- un mando de videojuego punteado conectado solo a "Robot 1" con la etiqueta "ESP-NOW".
Abajo, tres tópicos en letra de máquina sobre una cinta:
"roomba/{id}/telemetria   roomba/{id}/estado   roomba/{id}/config"
Y un candado pequeño con el texto: "Cada robot solo habla en sus propios tópicos (ACL)".
```

## 9. Base de datos: optimización y seguridad

```
[ESTILO]
Título: "Base de datos: rápida y segura".
Izquierda, bajo el subtítulo manuscrito "Optimización":
- dibujo de muchas cartas cayendo en una sola caja: "Inserción en lotes cada 1 s"
- dibujo de un fichero con pestañas: "Índices por robot y fecha"
- dibujo de un embudo: "Vistas por minuto / hora"
Derecha, bajo el subtítulo manuscrito "Seguridad":
- candado: "Contraseñas con bcrypt"
- llave con escudo: "Token del robot cifrado AES-256"
- escudo con check: "Consultas parametrizadas (sin SQL injection)"
- persona con llave: "Cada usuario ve solo sus robots"
Abajo un cilindro de base de datos azul con el texto "PostgreSQL en el VPS".
```

## 10. Front End

```
[ESTILO]
Título: "3. Front End".
Centro: una laptop dibujada a mano mostrando un panel con menú lateral, tarjetas de colores,
un medidor de batería y un radar semicircular naranja.
Alrededor, notas tipo post-it de colores con flechas a la laptop:
amarillo: "React + Vite + Tailwind"
verde: "Login · Panel · Historial · Sesiones · Robots · Perfil"
azul: "Modo oscuro y responsive (móvil, tablet, PC)"
rosa: "JWT 12 h · rutas protegidas · rol admin/cliente"
naranja: "Datos en vivo por Socket.IO, historial por REST"
```

## 11. Back End: lectura de sensores de suelo

```
[ESTILO]
Título: "suelo.py".
Recuadro grande de editor de código con fondo oscuro (como captura de VS Code) que ocupa el
centro-derecha, con este código exacto en letra monoespaciada con colores de sintaxis:
def actualizar(self):
    for nombre, pin in self.pines.items():
        if pin.value() == cfg.SUELO_NIVEL_HUECO:
            self.seguidas[nombre] += 1
        else:
            self.seguidas[nombre] = 0
        self.vacio[nombre] = self.seguidas[nombre] >= cfg.SUELO_LECTURAS
Título "suelo.py" en manuscrita gruesa negra arriba a la izquierda.
A la izquierda del código, un pequeño dibujo de un robot frenando al borde de un escalón,
con la nota manuscrita: "2 lecturas seguidas = hueco real".
```

## 12. Back End: adaptación al proyecto

```
[ESTILO]
Título: "Sensores → conducta del robot".
Tabla dibujada a mano de 2 columnas con flechas entre columnas:
"HC-SR04"            → "Esquiva obstáculos a menos de 15 cm"
"TCRT5000"           → "Filtra TODAS las órdenes: nunca cae"
"Batería"            → "Autonomía en el dashboard"
"PWM de ruedas"      → "Estado y tiempo de marcha"
"Motor de succión"   → "Se enciende al iniciar la limpieza" (esta fila con borde punteado
                         naranja y una etiqueta "próximamente")
Pequeño robot dibujado en la esquina inferior derecha.
```

## 13. Dashboard: métricas

```
[ESTILO]
Título: "Dashboard en tiempo real".
Collage de 4 tarjetas de gráficas dibujadas a mano, cada una con su título manuscrito:
- radar semicircular con 3 sectores (−45°, 0°, +45°) en rojo/ámbar/verde: "Distancias en vivo"
- medidor tipo velocímetro verde: "Batería"
- gráfica de líneas con valores positivos y negativos: "Actividad de motores"
- mapa de calor naranja: "Obstáculos por sesión"
Abajo, cinta amarilla: "Socket.IO · 2 lecturas por segundo · sin recargar la página".
```

## 14. Maquetado del proyecto

```
[ESTILO]
Título: "Maquetado del robot".
Vista superior (desde arriba) de un chasis circular blanco dibujado a mano, con el frente
hacia arriba:
- en el borde frontal, 3 sensores ultrasónicos azules en abanico, con etiquetas
  "−45°", "0°", "+45°";
- justo detrás del frente, 2 cuadraditos azules "TCRT5000" (con la nota "miran al suelo");
- en el centro "ESP32 + driver";
- detrás del centro un recuadro naranja PUNTEADO "Motor de succión + depósito";
- atrás "Baterías 18650 + LM2596";
- dos ruedas negras rectangulares a los lados.
A la derecha, una foto-polaroid dibujada vacía con la nota "foto del prototipo aquí".
```

## 15. Política de privacidad

```
[ESTILO]
Título: "Política de privacidad".
Centro: un escudo grande azul con un candado y una casa pequeña dentro.
Cuatro globos alrededor del escudo, cada uno con un icono dibujado:
- carpeta: "Qué guardamos: cuenta, robots, telemetría y mapas"
- ojo tachado: "Sin cámara, sin micrófono, sin cookies"
- servidor: "Datos solo en nuestro VPS, nunca se venden"
- papelera: "Puedes borrar tu cuenta y todos tus datos"
Abajo, en letra de máquina: "iot-dashboard.tumype.com/privacidad".
```

---

## Ajuste en una diapositiva existente

- **Diapositiva 15 («¿Por qué MQTT en lugar de REST?»)** dice «vital a 5 Hz»; el firmware
  publica a **2 Hz** (cada 500 ms). Cambiar el texto en Canva directamente.
