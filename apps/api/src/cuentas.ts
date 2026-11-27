// Bajas de cuenta: las comparten el panel de admin (DELETE /admin/users/:id) y el propio
// usuario desde su perfil (DELETE /me).
import { pool } from './db.ts';
import { HttpError } from './http.ts';
import { removeDevices } from './mqtt/broker-credentials.ts';
import { cerrarSesion } from './sesiones.ts';
import { disconnectUser, emitirCambio } from './ws.ts';

/** Lo que deja obsoleto tocar una cuenta. */
export const CLAVES_USUARIOS = ['admin-users', 'admin-resumen', 'admin-robots', 'dispositivos'];

/** Debe quedar al menos un admin activo aparte del usuario `exceptId`. */
export async function exigirOtroAdmin(exceptId: number) {
  const { rows } = await pool.query(
    `SELECT count(*)::int AS n FROM usuarios WHERE rol = 'admin' AND activo AND id <> $1`,
    [exceptId],
  );
  if (rows[0].n === 0) throw new HttpError(409, 'Debe quedar al menos un administrador activo.');
}

/** Borra la cuenta y, en cascada, sus robots, sesiones, lecturas, salas y mapas. */
export async function eliminarCuenta(id: number, rol: string) {
  if (rol === 'admin') await exigirOtroAdmin(id);

  const robots = await pool.query<{ id: string }>('SELECT id FROM dispositivos WHERE usuario_id = $1', [id]);
  for (const r of robots.rows) await cerrarSesion(r.id).catch(() => {});
  await pool.query('DELETE FROM usuarios WHERE id = $1', [id]);
  disconnectUser(id);
  if (robots.rowCount) {
    await removeDevices(robots.rows.map((r) => r.id)).catch((e) =>
      console.error('[cuentas] no se pudo quitar credenciales del broker:', e.message),
    );
  }
  emitirCambio(CLAVES_USUARIOS, id);
}
