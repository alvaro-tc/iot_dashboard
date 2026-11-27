// Puente MQTT -> telemetría -> WebSocket -> Postgres.
//
//   ESP32 / simulador --publish--> Mosquitto (ACL por robot)
//        --roomba/{id}/telemetria--> este puente (usuario de servicio, suscrito a roomba/#)
//        --zod--> telemetria.procesar (emite por Socket.IO AL INSTANTE)
//        --> buffer de persistencia --lote cada 1 s--> Postgres
//
// Reglas:
//   - Nada que llegue por MQTT puede tumbar el proceso: todo error se loguea y se descarta.
//   - Los mensajes de un mismo robot se procesan en orden de llegada (una cola por robot):
//     en paralelo, una lectura posterior podría guardarse antes que la anterior.
//   - Reconexión con espera exponencial: 1 s, 2 s, 4 s… hasta 30 s; vuelve a 1 s al conectar.
import { PREFIJO, parseTopico } from '@iot/shared';
import mqtt from 'mqtt';
import { z } from 'zod';
import { env } from '../env.ts';
import { latido, marcarPresencia } from '../presencia.ts';
import { notarEstadoFirmware } from '../limpieza.ts';
import { recibirEstadoFirmware, recibirLote } from '../lidar/mapeo.ts';
import { procesarTelemetria, telemetriaSchema } from '../telemetria.ts';

const MIN_ESPERA = 1_000;
const MAX_ESPERA = 30_000;

const estadoSchema = z.object({ en_linea: z.boolean(), firmware: z.string().max(32).optional() });

/**
 * Lote de muestras del sonar giratorio (firmware beta). Las muestras llegan como tuplas
 * [dt, izquierdo, central, derecho] para que un lote de 20 quepa en medio kilobyte de JSON;
 * aquí se convierten al objeto que usa el resto del código.
 *
 * El límite de 200 muestras por lote es defensivo: un robot con el firmware mal no puede
 * mandar un array de un millón de elementos y comerse la memoria del backend.
 */
const muestraSchema = z
  .tuple([
    z.number().min(0).max(120_000),
    z.number().min(0).max(500).nullable(),
    z.number().min(0).max(500).nullable(),
    z.number().min(0).max(500).nullable(),
  ])
  .transform(([dt, izquierdo, central, derecho]) => ({ dt, izquierdo, central, derecho }));

const loteSchema = z.object({
  barrido: z.number().int().min(0),
  lote: z.number().int().min(0),
  modo: z.enum([
    'barrer',
    'limpiar',
    'girar',
    'avanzar',
    'calibrar_giro',
    'calibrar_avance',
    'pared_centrar',
    'pared_medir',
    'pared_giro',
    'pared_avance',
    'pared_retroceso',
  ]),
  muestras: z.array(muestraSchema).max(200),
  fin: z.boolean().default(false),
});

let client: mqtt.MqttClient | null = null;
export const getMqtt = () => client;
export const mqttConectado = () => client?.connected ?? false;

const colas = new Map<string, Promise<void>>();
function encolar(dispositivoId: string, trabajo: () => Promise<void>): void {
  const siguiente = (colas.get(dispositivoId) ?? Promise.resolve()).then(trabajo);
  colas.set(dispositivoId, siguiente);
  void siguiente.finally(() => colas.get(dispositivoId) === siguiente && colas.delete(dispositivoId));
}

export function publicar(topic: string, payload: unknown, opciones: mqtt.IClientPublishOptions = {}): void {
  if (!client?.connected) {
    console.warn(`[mqtt] sin conexión; no se pudo publicar en ${topic}`);
    return;
  }
  client.publish(topic, JSON.stringify(payload), opciones);
}

async function manejar(dispositivoId: string, sufijo: string, json: unknown): Promise<void> {
  switch (sufijo) {
    case 'telemetria': {
      const p = telemetriaSchema.safeParse(json);
      if (!p.success) throw new Error(`telemetría inválida: ${p.error.issues[0]?.message}`);
      await procesarTelemetria(dispositivoId, p.data);
      return;
    }
    case 'estado': {
      const p = estadoSchema.safeParse(json);
      if (!p.success) throw new Error('estado inválido');
      await marcarPresencia(dispositivoId, p.data.en_linea, p.data.firmware ?? null);
      return;
    }
    // Los dos siguientes solo los publica el firmware beta (ver firmware_beta/). El clásico
    // no los usa, así que los dos firmwares conviven en el mismo broker.
    case 'barrido': {
      const p = loteSchema.safeParse(json);
      if (!p.success) throw new Error(`barrido inválido: ${p.error.issues[0]?.message}`);
      await recibirLote(dispositivoId, p.data);
      return;
    }
    case 'lidar': {
      if (json && typeof json === 'object') {
        notarEstadoFirmware(dispositivoId, (json as Record<string, unknown>).estado);
        await recibirEstadoFirmware(dispositivoId, json as Record<string, unknown>);
      }
      return;
    }
    default:
      return; // `config` y `comando` los publica el backend; su eco se ignora
  }
}

export function startBridge(): mqtt.MqttClient {
  client = mqtt.connect(env.MQTT_URL, {
    username: env.MQTT_ADMIN_USER,
    password: env.MQTT_ADMIN_PASS,
    clientId: `iot-api-${process.pid}`,
    reconnectPeriod: MIN_ESPERA,
    connectTimeout: 10_000,
  });
  const c = client;

  c.on('connect', () => {
    c.options.reconnectPeriod = MIN_ESPERA;
    console.log(`[mqtt] conectado a ${env.MQTT_URL}`);
    c.subscribe(`${PREFIJO}/#`, { qos: 1 }, (err) => {
      if (err) console.error('[mqtt] no se pudo suscribir:', err.message);
    });
  });
  c.on('close', () => {
    // mqtt.js lee reconnectPeriod cada vez que programa el siguiente intento.
    const siguiente = Math.min((c.options.reconnectPeriod ?? MIN_ESPERA) * 2, MAX_ESPERA);
    console.warn(`[mqtt] desconectado; reintento en ${c.options.reconnectPeriod} ms`);
    c.options.reconnectPeriod = siguiente;
  });
  c.on('error', (e) => console.error('[mqtt]', e.message));

  c.on('message', (topic, buf, packet) => {
    const parsed = parseTopico(topic);
    if (!parsed) return;
    const { dispositivoId, sufijo } = parsed;
    if (sufijo === 'config' || sufijo === 'comando') return; // los publica el backend

    // Prueba de vida para el vigía de presencia. `estado` no cuenta (lo publica el broker por
    // él con el Last Will) ni nada retenido, que puede ser de hace horas.
    if (sufijo !== 'estado' && !packet.retain) latido(dispositivoId);

    let json: unknown;
    try {
      json = JSON.parse(buf.toString('utf8'));
    } catch {
      console.warn(`[mqtt] payload no es JSON en ${topic}`);
      return;
    }

    encolar(dispositivoId, () =>
      manejar(dispositivoId, sufijo, json).catch((e) =>
        console.warn(`[mqtt] ${topic}: ${(e as Error).message}`),
      ),
    );
  });

  return c;
}
