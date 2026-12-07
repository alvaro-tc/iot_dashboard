# Roomba IoT: robot aspirador con dashboard en tiempo real

Robot aspirador doméstico de bajo costo (ESP32 con MicroPython) que esquiva obstáculos y
escalones por sí solo y envía su telemetría por MQTT a un dashboard web en tiempo real.

En producción: <https://iot-dashboard.tumype.com/>

## Problema y solución

Los robots aspiradores comerciales con buena detección de obstáculos (LIDAR, cámaras, sensores
de caída propietarios) son caros y difíciles de construir o reparar en casa. Este proyecto
consigue una aspiradora automática **con detección de obstáculos y de caídas confiable usando
componentes asequibles**, y que además se puede supervisar a distancia:

- Tres **HC-SR04** ultrasónicos en lugar de LIDAR, para paredes y muebles.
- Dos **TCRT5000** infrarrojos mirando al suelo en lugar de sensores de acantilado propietarios.
- Un **ESP32** en lugar de un controlador propietario.
- Un sistema IoT completo (broker MQTT, API, base de datos y dashboard) para ver qué hace el
  robot sin estar mirándolo: dónde encuentra obstáculos, cuánto le dura la batería y cuándo
  pierde la conexión.

## Características

- **Limpieza autónoma aleatoria** con prioridad hueco > obstáculo delante > obstáculo lateral >
  avanzar. La decisión se toma en el ESP32: si se cae la red, el robot sigue limpiando.
- **Anticaídas en el nodo**: los TCRT5000 bloquean cualquier movimiento hacia un borde, sin
  esperar a ningún servidor.
- **Telemetría a 2 Hz** por MQTT sobre TLS (puerto 8883): distancias, batería, PWM de cada rueda
  y estado del suelo.
- **Detección de desconexión** con *Last Will* de MQTT y reconexión automática.
- **Dashboard en vivo**: radar de sensores, distancias, gauge de batería, actividad de motores,
  conectividad y sesiones, en tarjetas reordenables.
- **Historial** por rango de fechas con agregación (`raw` / `minuto` / `hora`) y exportación CSV.
- **Cuentas y roles** (`admin` / `cliente`) con JWT; cada cliente solo ve sus robots.
- **Beta de mapeo ultrasónico** de habitaciones (modo «lidar» con los mismos tres HC-SR04),
  activable por cuenta desde la administración.
- **Simulador** que publica igual que el robot real, para trabajar sin hardware.

## Arquitectura

```mermaid
flowchart LR
    R["Robot ESP32<br/>MicroPython"] -- "MQTT/TLS :8883<br/>telemetría, estado" --> M["Mosquitto<br/>ACL por robot"]
    M -- "MQTT :1883 local" --> A["API Express<br/>puente MQTT"]
    A -- "órdenes / config" --> M
    A -- "lotes cada 1 s" --> D[("PostgreSQL")]
    A -- "WebSocket (Socket.IO)" --> W["Dashboard React"]
    W -- "REST: login, historial, CSV" --> A
```

1. El robot publica su telemetría por MQTT sobre TLS al broker del VPS, con su propio usuario y
   clave.
2. La API, suscrita al broker por el puerto local 1883, valida cada mensaje con Zod.
3. Cada lectura válida se emite **primero** por WebSocket a la sala del robot en el dashboard.
4. Después se encola y se guarda en PostgreSQL en lotes de un segundo.
5. Las órdenes del dashboard vuelven al robot por el mismo camino.

Regla clave: **la seguridad física vive en el nodo**. El anticaídas filtra todas las órdenes de
ruedas en el propio ESP32.

## Hardware

| Componente | Función |
|---|---|
| ESP32 DevKit | Microcontrolador con Wi-Fi, programado en MicroPython |
| 3x HC-SR04 | Distancia a paredes y muebles en tres frentes (-45°, 0°, +45°) |
| 2x TCRT5000 (con LM393) | Anticaídas: detectan el hueco delante de cada rueda |
| TB6612FNG | Puente H dual para los dos motorreductores (PWM a 20 kHz) |
| 2x motorreductores con ruedas | Tracción diferencial |
| 2x 18650 (2S, 6.6-8.4 V) | Batería |
| LM2596 | Regulador a 5 V para la lógica |
| Divisor resistivo + ADC | Medición de la batería |
| Motor de succión + MOSFET IRLZ44N + diodo 1N5819 | Diseñado en el circuito, **pendiente de montaje** |

### Pines (firmware_3)

Tomados de [`firmware_3/configuracion.py`](firmware_3/configuracion.py):

| Elemento | Pines ESP32 | Notas |
|---|---|---|
| HC-SR04 izquierdo | TRIG 19, ECHO 21 | ECHO a 5 V pasa por divisor a 3.3 V |
| HC-SR04 central | TRIG 5, ECHO 18 | |
| HC-SR04 derecho | TRIG 22, ECHO 23 | |
| TCRT5000 izquierdo | DO 35 | Pin solo entrada, sin pull-up interno |
| TCRT5000 derecho | DO 36 | Pin solo entrada, sin pull-up interno |
| TB6612FNG rueda izquierda | PWMA 25, AIN1 26, AIN2 27 | |
| TB6612FNG rueda derecha | PWMB 13, BIN1 14, BIN2 32 | Montada en espejo (`INVERTIR_DERECHA = True`) |
| TB6612FNG standby | STBY 4 | |
| Batería (ADC) | 34 | Factor del divisor calibrado: 4.4 |
| LED de estado | 33 | Fijo: en línea transmitiendo. Parpadeo: sin Wi-Fi o reconectando |

La alimentación tiene dos ramas: la lógica (ESP32, sensores) va por el LM2596 a 5 V y los
motores van directos de la batería, para que sus picos de corriente no reinicien el ESP32.
Todas las masas son comunes. Los diagramas de Wokwi y Fritzing están en
[`docs/diseno/`](docs/diseno/) y en el informe.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `apps/api/` | Back end: Express + Socket.IO + puente MQTT + persistencia por lotes. Esquema en `apps/api/db/schema.sql` |
| `apps/web/` | Dashboard: React + Vite + Tailwind + Chart.js |
| `packages/shared/` | Contratos MQTT, geometría del robot, motor de simulación y mapeo (`@iot/shared`) |
| `simulador/` | Robot simulado que publica por MQTT igual que el ESP32 |
| `firmware_3/` | **Firmware actual del robot**: limpieza aleatoria, anticaídas, telemetría MQTT/TLS y órdenes de mapeo |
| `firmware_2/` | Versión anterior: firmware clásico con mando ESP-NOW más limpieza aleatoria |
| `firmware_beta/` | Versión anterior del modo lidar: sonar giratorio, mapeo y calibración contra pared |
| `firmware/` | Primer firmware (modo clásico con mando ESP-NOW) |
| `infra/` | Despliegue en el VPS: Mosquitto (TLS), Caddy, pm2 e `instalar.sh` |
| `mosquitto/` | Configuración de Mosquitto para desarrollo local |
| `docs/` | Informe, diseño de la base de datos, circuito (Wokwi/Fritzing) y cuentas de prueba |

## Tecnologías

| Capa | Tecnologías |
|---|---|
| Nodo IoT | ESP32, MicroPython, `umqtt.simple` |
| Transporte | MQTT 3.1.1 sobre TLS (Eclipse Mosquitto), WebSocket (Socket.IO), HTTPS/REST |
| Back end | Node.js, Express, TypeScript, Zod, `pg`, bcrypt, JWT |
| Base de datos | PostgreSQL |
| Front end | React 18, TypeScript, Vite, TailwindCSS 4, React Router 6, TanStack Query, Chart.js, react-grid-layout |
| Monorepo | pnpm workspaces |
| Despliegue | VPS con Caddy (proxy HTTPS) y pm2 |

## Puesta en marcha (local)

### Requisitos

- Node.js y pnpm
- PostgreSQL y Mosquitto (instalados de forma nativa, o con el `docker-compose.yml` de la raíz)
- Python 3 y `mpremote` para el firmware

### Instalación y variables de entorno

```bash
pnpm install
cp .env.example .env
```

Ambas apps leen el `.env` de la raíz. Variables principales (ver [`.env.example`](.env.example)):

| Variable | Para qué |
|---|---|
| `DATABASE_URL` | Conexión a PostgreSQL |
| `MQTT_URL` | Broker al que se conecta la API |
| `MQTT_ADMIN_USER` / `MQTT_ADMIN_PASS` | Usuario de servicio de la API en Mosquitto |
| `MQTT_PUBLIC_HOST` / `MQTT_PUBLIC_PORT` | Host y puerto que se entregan al robot al darlo de alta (8883 en el VPS) |
| `MOSQUITTO_PASSWD_PATH` / `MOSQUITTO_ACL_PATH` / `MOSQUITTO_RELOAD_CMD` | Archivos de credenciales del broker y cómo recargarlo |
| `JWT_SECRET` | Firma de los JWT (mínimo 16 caracteres; sin él la API no arranca) |
| `PORT` | Puerto de la API (4000) |
| `SESION_INACTIVA_MS` / `PRESENCIA_SIN_SENAL_MS` | Cierre de sesión y marca de fuera de línea |
| `VITE_API_URL` / `VITE_SOCKET_URL` | URL de la API para el dashboard |

### Base de datos y broker

```bash
psql -U postgres -c "CREATE USER iot WITH PASSWORD '<tu-clave>';"
psql -U postgres -c "CREATE DATABASE iot OWNER iot;"

# En otra terminal, desde la raíz del repo
mosquitto -c mosquitto/mosquitto.conf

# Crea las tablas y carga datos de demo
pnpm db:reset
```

Los usuarios de demo que crea `db:reset` están en
[`docs/cuentas-de-prueba.md`](docs/cuentas-de-prueba.md).

### Arrancar API y dashboard

```bash
pnpm dev      # API en http://localhost:4000, dashboard en http://localhost:5173
```

### Simulador

```bash
pnpm simular                  # un robot simulado
pnpm simular -- --robots 3    # los tres robots del seed a la vez
```

### Subir el firmware al robot

El firmware actual es `firmware_3/`. Requiere MicroPython en el ESP32 y `umqtt.simple`.

1. Da de alta el robot en el dashboard (**/robots**): te entrega su `ROBOT_ID` y su clave MQTT.
2. Rellena `firmware_3/configuracion.py`:

   ```python
   WIFI_SSID = "<tu-red>"
   WIFI_CLAVE = "<tu-clave-wifi>"
   MQTT_SERVIDOR = "iot-dashboard.tumype.com"
   MQTT_PUERTO = 8883
   MQTT_TLS = True
   ROBOT_ID = "<id-del-robot>"
   MQTT_CLAVE = "<clave-mqtt-del-robot>"
   ```

3. Sube los archivos (el ejemplo usa el puerto `COM5`):

   ```bash
   mpremote connect COM5 mip install umqtt.simple      # solo la primera vez
   mpremote connect COM5 fs cp firmware_3/*.py : + reset
   ```

   No copies `firmware_3/prueba_pc/`: sus simulaciones de `machine`, `network` y `umqtt`
   taparían los módulos reales.

Otras opciones de `configuracion.py`: calibración del divisor de batería (`FACTOR_DIVISOR`),
corrección de la recta (`AJUSTE_IZQUIERDA` / `AJUSTE_DERECHA`) y `BATERIA_SIMULADA_PCT`, que
publica un porcentaje de batería simulado en vez de leer el pin (`None` = lectura real).

El procedimiento de pruebas en el robot, fase por fase, está en
[`firmware_3/PRUEBAS_ESP32.md`](firmware_3/PRUEBAS_ESP32.md).

## Pruebas

```bash
pnpm lint                               # tipos de API, web, shared y simulador + autocomprobaciones
pnpm build                              # compila API y dashboard
pnpm --filter @iot/shared check         # umbrales, batería, movimiento, simulación y mapeo
python -I firmware_3/prueba_pc/prueba.py  # firmware_3 en el PC; debe terminar en "TODO OK"
```

## Temas MQTT

Todos los temas de un robot cuelgan de `roomba/{ROBOT_ID}/`. Mosquitto aplica una ACL por
prefijo: cada robot solo publica y se suscribe bajo el suyo.

| Tema | Publica | QoS / retenido | Contenido |
|---|---|---|---|
| `roomba/{id}/telemetria` | Robot | 0 / no | Distancias, batería, PWM de ruedas y suelo (cada 500 ms) |
| `roomba/{id}/estado` | Robot / broker | 1 / sí | `en_linea` y versión de firmware; *Last Will* con `en_linea: false` |
| `roomba/{id}/comando` | API | 1 / no | Órdenes del dashboard al robot |
| `roomba/{id}/lidar` | Robot | - | Latido con la maniobra en curso y el firmware |
| `roomba/{id}/barrido` | Robot | - | Lotes de medidas de las maniobras de mapeo |
| `roomba/{id}/config` | API | 1 / sí | Configuración del robot (PWM de crucero, ángulos, posición de los TCRT5000) |

Órdenes que acepta `firmware_3` en `comando` (campo `accion`):

| `accion` | Efecto |
|---|---|
| `aleatoria` | Limpieza aleatoria durante `minutos` (30 por defecto) |
| `parar` | Detiene el robot |
| `barrer`, `girar`, `calibrar_giro` | Giro sobre el eje (`pwm`, `ms`, `sentido`) |
| `avanzar`, `calibrar_avance` | Avance en recta (`pwm`, `ms`) |
| `limpiar` | Limpieza autónoma dentro del mapeo |

### Formato de la telemetría

```json
{
  "robot_id": "<id-del-robot>",
  "distancias_cm": { "izquierdo": 42.5, "central": 18.0, "derecho": null },
  "bateria_v": 7.6,
  "bateria_porcentaje": 55,
  "motores": { "izquierda_pwm": 180, "derecha_pwm": 180 },
  "espnow": { "mensajes_recibidos": 0, "mensajes_invalidos": 0 },
  "suelo": { "izquierdo": false, "derecho": false }
}
```

- Distancia `null`: el eco no volvió (nada dentro del alcance).
- PWM con signo de -255 a 255 (negativo = retrocede). Avanzar, retroceder o girar se deduce de
  las dos ruedas.
- `suelo`: `true` si ese sensor ve un hueco.

La API también acepta lecturas por HTTP en `POST /api/ingesta` con el token del robot, y las
consulta en `GET /api/dispositivos/:id/lecturas`.

## Informe

El informe completo del proyecto (circuito, red, base de datos, front end, back end, dashboard,
maqueta y política de privacidad) está en [`docs/informe/`](docs/informe/):
[`informe.pdf`](docs/informe/informe.pdf) (fuente Typst: `informe.typ`).

## Autores

- Álvaro Torrez
- Karen Vargas

Proyecto de la asignatura Internet de las Cosas, Ingeniería de Sistemas (La Paz, Bolivia, 2026).
