// pnpm --filter @iot/web check
// Comprueba el cálculo de los widgets de uso: si esto falla, los contadores y las gráficas de
// motor mienten (y mentir con un número grande en pantalla es peor que no mostrarlo).
import assert from 'node:assert/strict';
import {
  INTERVALO_TELEMETRIA_MS,
  METRICAS,
  metrica,
  segundosDeLecturas,
  segundosMarcha,
  usoAcumulado,
  velocidadAgregada,
  velocidadEnVivo,
  ultimaDistancia,
  estadoPiso,
  ultimoEco,
  US_POR_CM,
} from './metricas.ts';

type Lectura = Parameters<typeof usoAcumulado>[0][number];

/** Lectura mínima: solo lo que mira el cálculo. */
const l = (creadoEn: number, movimientoIzquierda: number, movimientoDerecha: number) =>
  ({ creadoEn, movimientoIzquierda, movimientoDerecha }) as Lectura;

// Dos tramos de 1 s con el motor en marcha: 2 s acumulados y la serie es monótona.
{
  const serie = usoAcumulado([l(0, 180, 180), l(1000, 180, 180), l(2000, 180, 180)], 'izquierdo');
  assert.deepEqual(
    serie.map((p) => p.y),
    [0, 1, 2],
  );
}
// Parado no suma, y lo que cuenta es el tramo que empieza, no el que acaba: el motor estaba
// en marcha de 0 a 1 s (suma 1) y parado de 1 a 2 s (no suma).
{
  const serie = usoAcumulado([l(0, 180, 0), l(1000, 0, 0), l(2000, 0, 0)], 'izquierdo');
  assert.deepEqual(
    serie.map((p) => p.y),
    [0, 1, 1],
  );
}
// Cada motor va por su cuenta: girando, la rueda derecha va al revés y eso también es uso.
{
  assert.equal(usoAcumulado([l(0, 0, -180), l(1000, 0, -180)], 'derecho').at(-1)!.y, 1);
  assert.equal(usoAcumulado([l(0, 0, -180), l(1000, 0, -180)], 'izquierdo').at(-1)!.y, 0);
}
// PWM por debajo del umbral es ruido, no marcha.
assert.equal(usoAcumulado([l(0, 5, 5), l(1000, 5, 5)], 'izquierdo').at(-1)!.y, 0);
// Un corte de conexión de 10 min no son 10 min de motor: el hueco se acota a 2 s.
assert.equal(usoAcumulado([l(0, 180, 180), l(600_000, 180, 180)], 'izquierdo').at(-1)!.y, 2);
// Sin lecturas no hay serie (y la gráfica dibuja vacío, no un cero falso).
assert.deepEqual(usoAcumulado([], 'izquierdo'), []);

// 100 lecturas en marcha a 500 ms = 50 s.
assert.equal(segundosDeLecturas(100), (100 * INTERVALO_TELEMETRIA_MS) / 1000);
// Robot nuevo: el servidor no manda el campo y el contador muestra 0, no NaN.
assert.equal(segundosDeLecturas(undefined), 0);

// Toda métrica escribe algo sin datos de sesión, y una id desconocida cae en la primera.
{
  const ctx = {
    resumen: {
      segundosHoy: 0,
      lecturasEnMarchaHoy: 0,
      lecturasDetenidoHoy: 0,
      cercaIzquierda: 0,
      cercaCentral: 0,
      cercaDerecha: 0,
      bateriaPorcentaje: null,
      bateriaVoltios: null,
      mensajesPorSegundo: 0,
      segundosTotal: 0,
      lecturasEnMarchaTotal: 0,
      lecturasMarchaIzquierdaTotal: 0,
      lecturasMarchaDerechaTotal: 0,
      sesion: null,
    },
    lecturas: [],
    ahora: 0,
  } as Parameters<(typeof METRICAS)[number]['calc']>[0];
  for (const m of METRICAS) assert.ok(m.calc(ctx).length > 0, m.valor);
  assert.equal(metrica('loquesea' as never).valor, METRICAS[0].valor);
}

// Distancia por sensor: vale la lectura más reciente, cada sensor por su cuenta, y sin lecturas
// (o sin objeto en rango) es null -> el contador escribe '—' en vez de un 0 que parecería real.
{
  const d = (creadoEn: number, i: number | null, c: number | null, der: number | null) =>
    ({ creadoEn, distanciaIzquierdaCm: i, distanciaCentralCm: c, distanciaDerechaCm: der }) as never;
  const lecturas = [d(0, 10, 20, 30), d(500, 11, 22, null)];
  assert.equal(ultimaDistancia(lecturas, 'izquierdo'), 11);
  assert.equal(ultimaDistancia(lecturas, 'central'), 22);
  assert.equal(ultimaDistancia(lecturas, 'derecho'), null);
  assert.equal(ultimaDistancia([], 'central'), null);
  assert.equal(metrica('dist-central').calc({ lecturas, ahora: 0 } as never), '22.0 cm');
  // En crudo es el pulso de eco: deshace el /58.0 del firmware, y sin lectura sigue siendo null.
  assert.equal(ultimoEco(lecturas, 'central'), 22 * US_POR_CM);
  assert.equal(ultimoEco(lecturas, 'derecho'), null);
  assert.equal(metrica('eco-central').calc({ lecturas, ahora: 0 } as never), '1276 µs');
}

// Actividad del motor: la velocidad conserva el signo (adelante/atrás), que es lo que el
// widget dibuja a un lado y a otro del cero.
assert.deepEqual(velocidadEnVivo([l(0, 180, -120), l(500, 0, 0)], 'izquierdo'), [
  { x: 0, y: 180 },
  { x: 500, y: 0 },
]);
assert.deepEqual(velocidadEnVivo([l(0, 180, -120)], 'derecho'), [{ x: 0, y: -120 }]);

// Agregados de Postgres: los `avg` llegan como cadena y un tramo sin dato queda como hueco.
{
  const filas = [
    { instante: '2026-10-10T08:00:00.000Z', promMovIzquierda: '150' as never, promMovDerecha: '-90' as never, lecturasMarchaIzquierda: 100, lecturasMarchaDerecha: 40 },
    { instante: '2026-10-10T09:00:00.000Z', promMovIzquierda: null, promMovDerecha: null, lecturasMarchaIzquierda: 20, lecturasMarchaDerecha: 0 },
  ];
  assert.deepEqual(velocidadAgregada(filas, 'izquierdo'), [
    { x: Date.parse('2026-10-10T08:00:00.000Z'), y: 150 },
    { x: Date.parse('2026-10-10T09:00:00.000Z'), y: null },
  ]);
  assert.equal(velocidadAgregada(filas, 'derecho')[0].y, -90);
  // 120 lecturas de la rueda izquierda a 500 ms = 60 s; la derecha va por su cuenta.
  assert.equal(segundosMarcha(filas, 'izquierdo'), 60);
  assert.equal(segundosMarcha(filas, 'derecho'), 20);
  assert.equal(segundosMarcha([], 'izquierdo'), 0);
}

console.log('metricas.check.ts ok');

// Piso: 'Hueco' si ese sensor no ve suelo, 'Piso' si lo ve, '—' si el firmware no lo manda.
{
  const l = (suelo?: Record<string, boolean>) => ({ creadoEn: 0, suelo }) as never;
  assert.equal(estadoPiso([l({ izquierdo: true, derecho: false })], 'izquierdo'), 'Hueco');
  assert.equal(estadoPiso([l({ izquierdo: true, derecho: false })], 'derecho'), 'Piso');
  assert.equal(estadoPiso([l()], 'izquierdo'), '—');
  assert.equal(estadoPiso([], 'derecho'), '—');
}
