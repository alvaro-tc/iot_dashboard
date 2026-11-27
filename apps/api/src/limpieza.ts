// Limpieza aleatoria: el robot va solo, esquivando obstáculos y escalones, sin mapa ni sala.
// La decide entera el firmware (firmware_beta, acción `aleatoria`); el backend solo la arranca,
// la para y recuerda si está en marcha para pintar el botón.
//
// "En marcha" se sabe por el latido del firmware: publica su estado cada 2 s en `lidar`. Si deja
// de llegar (sin batería, sin red) a los 6 s se da por parada. Con red caída el robot SIGUE
// limpiando, que es lo que se quiere, pero el panel ya no puede saberlo: dirá que está parado.
import { emitirCambioRobot } from './ws.ts';

const VIGENCIA_MS = 6000;
const visto = new Map<string, number>();

export const estaLimpiando = (dispositivoId: string, ahora = Date.now()) =>
  ahora - (visto.get(dispositivoId) ?? -Infinity) < VIGENCIA_MS;

/** Lo llama el puente MQTT con cada estado que publica el firmware beta. */
export function notarEstadoFirmware(dispositivoId: string, estado: unknown, ahora = Date.now()): void {
  const antes = estaLimpiando(dispositivoId, ahora);
  if (estado === 'aleatoria') visto.set(dispositivoId, ahora);
  else visto.delete(dispositivoId);
  if (antes !== estaLimpiando(dispositivoId, ahora)) emitirCambioRobot(dispositivoId, ['dispositivos']);
}
