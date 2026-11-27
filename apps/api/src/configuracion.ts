// Configuración de cada robot: lectura con caché y publicación retenida en MQTT.
//
// Son tres ajustes: la velocidad de crucero (PWM 0..255, misma escala que el firmware), el
// ángulo de montaje de cada HC-SR04 y dónde van los dos TCRT5000 anticaídas. La caché existe porque la configuración casi nunca
// cambia y se consulta en cada alta de robot y en cada navegador que se une a una sala.
import { CONFIG_POR_DEFECTO, PWM_MAX, SUELO_MAX_CM, topico, type Configuracion } from '@iot/shared';
import { z } from 'zod';
import { pool } from './db.ts';
import { publicar } from './mqtt/bridge.ts';

const angulo = z.number().min(-90).max(90);
const cm = z.number().min(-SUELO_MAX_CM).max(SUELO_MAX_CM);
const posicion = z.object({ x: cm, y: cm });

export const configSchema = z.object({
  velocidadBase: z.number().int().min(0).max(PWM_MAX).optional(),
  angulosSensores: z.object({ izquierdo: angulo, central: angulo, derecho: angulo }).optional(),
  // x == 0 no se acepta: en el eje, el sensor no dice si el hueco está delante o detrás.
  sensoresSuelo: z
    .object({ izquierdo: posicion, derecho: posicion })
    .refine((s) => s.izquierdo.x !== 0 && s.derecho.x !== 0, {
      message: 'Un sensor de suelo no puede ir justo sobre el eje (x = 0): no se sabría hacia dónde escapar.',
    })
    .optional(),
});
export type CambioConfig = z.infer<typeof configSchema>;

const cache = new Map<string, Configuracion>();

const COLUMNAS = `velocidad_base   AS "velocidadBase",
  angulos_sensores AS "angulosSensores",
  sensores_suelo   AS "sensoresSuelo"`;

export async function configuracionDe(dispositivoId: string): Promise<Configuracion> {
  const enCache = cache.get(dispositivoId);
  if (enCache) return enCache;
  const { rows } = await pool.query<Configuracion>(
    `SELECT ${COLUMNAS} FROM configuracion_dispositivo WHERE dispositivo_id = $1`,
    [dispositivoId],
  );
  // Un robot sin fila de configuración no debería existir (lo crea un trigger), pero si el
  // mensaje llega de un id desconocido es mejor usar los valores por defecto que reventar.
  const cfg = rows[0] ?? CONFIG_POR_DEFECTO;
  cache.set(dispositivoId, cfg);
  return cfg;
}

export const olvidarConfiguracion = (dispositivoId: string) => cache.delete(dispositivoId);

/** Publica la configuración vigente retenida: un robot que arranca la recibe al suscribirse. */
export function publicarConfiguracion(dispositivoId: string, cfg: Configuracion): void {
  publicar(topico(dispositivoId, 'config'), cfg, { qos: 1, retain: true });
}

/**
 * Republica la configuración retenida de todos los robots vivos. Se llama al arrancar: ver el
 * comentario de index.ts, un retenido viejo puede dejar a un robot midiendo null en los tres
 * sensores sin que nada avise.
 */
export async function republicarConfiguraciones(): Promise<void> {
  const { rows } = await pool.query<{ id: string }>('SELECT id FROM dispositivos WHERE NOT revocado');
  for (const { id } of rows) {
    try {
      publicarConfiguracion(id, await configuracionDe(id));
    } catch (e) {
      console.warn(`[config] no se pudo republicar la de ${id}: ${(e as Error).message}`);
    }
  }
  if (rows.length) console.log(`[config] ${rows.length} configuración(es) retenida(s) al día`);
}

/** Aplica un cambio parcial, lo guarda y lo publica. Los rangos los validan zod y los CHECK. */
export async function actualizarConfiguracion(dispositivoId: string, cambio: CambioConfig): Promise<Configuracion> {
  const { rows } = await pool.query<Configuracion>(
    `UPDATE configuracion_dispositivo SET
       velocidad_base = coalesce($2, velocidad_base),
       angulos_sensores = coalesce($3::jsonb, angulos_sensores),
       sensores_suelo = coalesce($4::jsonb, sensores_suelo),
       actualizado_en = now()
     WHERE dispositivo_id = $1
     RETURNING ${COLUMNAS}`,
    [
      dispositivoId,
      cambio.velocidadBase ?? null,
      cambio.angulosSensores ? JSON.stringify(cambio.angulosSensores) : null,
      cambio.sensoresSuelo ? JSON.stringify(cambio.sensoresSuelo) : null,
    ],
  );

  const cfg = rows[0];
  cache.set(dispositivoId, cfg);
  publicarConfiguracion(dispositivoId, cfg);
  return cfg;
}
