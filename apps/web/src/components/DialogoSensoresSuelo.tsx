// Dónde van los dos TCRT5000 anticaídas de un robot. Se arrastran sobre el dibujo del chasis
// o se escriben en cm (arrastrar no puede ser la única forma: teclado y precisión). Lo que se
// guarda va al robot en la configuración retenida y de ahí sale hacia dónde escapa de un
// escalón, así que vale para cualquier aspiradora: basta con medir dónde los ha puesto.
import { useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowUp, Info, TriangleAlert } from 'lucide-react';
import { SENSORES_SUELO, SUELO_MAX_CM, type Configuracion, type PosicionesSuelo, type SensorSuelo } from '@iot/shared';
import { api, errorMessage } from '../lib/api.ts';
import { useToast } from '../lib/toast.tsx';
import type { Dispositivo } from '../lib/types.ts';
import { ErrorConReintento, Esqueleto, Interruptor, Modal } from './ui.tsx';

const NOMBRE: Record<SensorSuelo, string> = { izquierdo: 'Izquierdo', derecho: 'Derecho' };
const OTRO: Record<SensorSuelo, SensorSuelo> = { izquierdo: 'derecho', derecho: 'izquierdo' };

/** Chasis de referencia del dibujo: el del robot por defecto. Solo orienta, no se guarda. */
const RADIO_CHASIS = 17;
const RUEDA_Y = 12;
/** Medio lado del lienzo en cm: el chasis y un margen para sensores que sobresalgan. */
const MEDIO = 26;
const PASO = 0.5;

const redondear = (v: number) => Math.round(v / PASO) * PASO;
const acotar = (v: number) => Math.max(-SUELO_MAX_CM, Math.min(SUELO_MAX_CM, v));
const simetricos = (p: PosicionesSuelo) => p.izquierdo.x === p.derecho.x && p.izquierdo.y === -p.derecho.y;

/** La posición en palabras: el texto alternativo del dibujo y lo que se lee al moverlo con teclado. */
function describir({ x, y }: { x: number; y: number }): string {
  const fondo = x === 0 ? 'sobre el eje' : `${Math.abs(x)} cm ${x > 0 ? 'delante' : 'detrás'}`;
  const lado = y === 0 ? 'centrado' : `${Math.abs(y)} cm a la ${y < 0 ? 'izquierda' : 'derecha'}`;
  return `${fondo}, ${lado}`;
}

export function DialogoSensoresSuelo({ robot, onCerrar }: { robot: Dispositivo; onCerrar: () => void }) {
  const config = useQuery<Configuracion>({
    queryKey: ['configuracion', robot.id],
    queryFn: () => api(`/api/dispositivos/${robot.id}/configuracion`),
  });

  return (
    <Modal etiqueta="Sensores anticaídas" ancho="max-w-2xl" onCerrar={onCerrar}>
      <h2 className="tarjeta-titulo mb-1">Sensores anticaídas</h2>
      <p className="tarjeta-sub mb-5">
        Dónde van los dos TCRT5000 de <strong>{robot.nombre}</strong>. El robot los usa para no avanzar hacia un
        escalón y saber hacia qué lado escapar.
      </p>
      {config.isPending ? (
        <Esqueleto className="h-80" />
      ) : config.isError ? (
        <ErrorConReintento mensaje={errorMessage(config.error)} onReintentar={() => void config.refetch()} />
      ) : (
        <Editor robot={robot} inicial={config.data.sensoresSuelo} onCerrar={onCerrar} />
      )}
    </Modal>
  );
}

function Editor({ robot, inicial, onCerrar }: { robot: Dispositivo; inicial: PosicionesSuelo; onCerrar: () => void }) {
  const qc = useQueryClient();
  const toast = useToast();
  const [pos, setPos] = useState<PosicionesSuelo>(inicial);
  const [espejo, setEspejo] = useState(() => simetricos(inicial));
  const [arrastrando, setArrastrando] = useState<SensorSuelo | null>(null);
  const svg = useRef<SVGSVGElement>(null);

  // Con «simétricos», mover uno mueve el otro reflejado: el montaje habitual, y medir uno basta.
  const mover = (s: SensorSuelo, x: number, y: number) => {
    const p = { x: redondear(acotar(x)), y: redondear(acotar(y)) };
    setPos((prev) => (espejo ? { ...prev, [s]: p, [OTRO[s]]: { x: p.x, y: -p.y } } : { ...prev, [s]: p }));
  };

  const guardar = useMutation({
    mutationFn: () =>
      api<Configuracion>(`/api/dispositivos/${robot.id}/configuracion`, { method: 'PATCH', body: { sensoresSuelo: pos } }),
    onSuccess: (cfg) => {
      qc.setQueryData(['configuracion', robot.id], cfg);
      toast(robot.enLinea ? 'Guardado. El robot ya tiene las posiciones nuevas.' : 'Guardado. El robot las recibirá al conectarse.');
      onCerrar();
    },
    onError: (e) => toast(errorMessage(e), 'error'),
  });

  // Pantalla: el frente del robot (x) hacia arriba y su derecha (y) hacia la derecha.
  const aRobot = (e: PointerEvent) => {
    const m = svg.current!.getScreenCTM()!.inverse();
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(m);
    return { x: -p.y, y: p.x };
  };

  const teclas = (s: SensorSuelo) => (e: KeyboardEvent) => {
    const d = e.shiftKey ? 2 : PASO;
    const { x, y } = pos[s];
    const nuevo = {
      ArrowUp: [x + d, y],
      ArrowDown: [x - d, y],
      ArrowLeft: [x, y - d],
      ArrowRight: [x, y + d],
    }[e.key];
    if (!nuevo) return;
    e.preventDefault();
    mover(s, nuevo[0], nuevo[1]);
  };

  const sobreEje = SENSORES_SUELO.filter((s) => pos[s].x === 0);
  const detras = SENSORES_SUELO.filter((s) => pos[s].x < 0);

  return (
    <>
      <div className="grid gap-5 md:grid-cols-[minmax(0,1fr)_minmax(0,15rem)]">
        <figure className="rounded-3xl bg-tarjeta-tenue p-3">
          <svg
            ref={svg}
            viewBox={`${-MEDIO} ${-MEDIO} ${2 * MEDIO} ${2 * MEDIO}`}
            className="mx-auto block aspect-square w-full max-w-80 touch-none select-none"
            role="group"
            aria-label="Vista superior del robot con los sensores anticaídas"
            onPointerMove={(e) => {
              if (!arrastrando) return;
              const p = aRobot(e);
              mover(arrastrando, p.x, p.y);
            }}
            onPointerUp={() => setArrastrando(null)}
            onPointerCancel={() => setArrastrando(null)}
          >
            {/* Rejilla cada 5 cm: da escala sin hacer falta regla. */}
            {Array.from({ length: 11 }, (_, i) => (i - 5) * 5).map((v) => (
              <g key={v} className="stroke-borde" strokeWidth={v === 0 ? 0.25 : 0.12}>
                <line x1={v} y1={-MEDIO} x2={v} y2={MEDIO} />
                <line x1={-MEDIO} y1={v} x2={MEDIO} y2={v} />
              </g>
            ))}

            <circle r={RADIO_CHASIS} className="fill-tarjeta stroke-tinta-suave/40" strokeWidth={0.4} />
            {[-RUEDA_Y, RUEDA_Y].map((sx) => (
              <rect key={sx} x={sx - 1.5} y={-3.5} width={3} height={7} rx={1} className="fill-tinta/70" />
            ))}
            {/* El frente: lo primero que hay que reconocer para no colocarlos al revés. */}
            <path d={`M -3 ${-RADIO_CHASIS + 4.5} L 0 ${-RADIO_CHASIS + 1.5} L 3 ${-RADIO_CHASIS + 4.5}`} className="fill-none stroke-acento" strokeWidth={0.8} strokeLinecap="round" strokeLinejoin="round" />
            <text y={-RADIO_CHASIS - 2} textAnchor="middle" className="fill-tinta-suave text-[2.6px] font-semibold uppercase tracking-wider">
              Frente
            </text>
            <circle r={0.7} className="fill-tinta-suave" />

            {SENSORES_SUELO.map((s) => {
              const { x, y } = pos[s];
              const activo = arrastrando === s;
              return (
                <g
                  key={s}
                  transform={`translate(${y} ${-x})`}
                  tabIndex={0}
                  role="slider"
                  aria-label={`Sensor ${NOMBRE[s].toLowerCase()}. Flechas para moverlo, Mayús para pasos de 2 cm`}
                  aria-valuetext={describir(pos[s])}
                  aria-valuenow={x}
                  className="cursor-grab outline-none [&:focus-visible>.anillo]:opacity-100"
                  onKeyDown={teclas(s)}
                  onPointerDown={(e) => {
                    (e.target as Element).setPointerCapture?.(e.pointerId);
                    setArrastrando(s);
                  }}
                >
                  {/* Zona de toque de ~44 px aunque el punto se vea pequeño. */}
                  <circle r={4.2} className="fill-transparent" />
                  <circle r={3.6} className="anillo fill-none stroke-acento opacity-0 transition-opacity" strokeWidth={0.5} />
                  <circle
                    r={activo ? 2.6 : 2.2}
                    className={`stroke-tarjeta transition-[r] duration-150 ${x === 0 ? 'fill-evasion' : 'fill-acento'}`}
                    strokeWidth={0.5}
                  />
                  <text y={0.9} textAnchor="middle" className="pointer-events-none fill-white text-[2.4px] font-bold">
                    {s === 'izquierdo' ? 'I' : 'D'}
                  </text>
                </g>
              );
            })}
          </svg>
          <figcaption className="mt-2 flex items-center justify-center gap-1.5 text-[12px] text-tinta-suave">
            <ArrowUp className="size-3.5 text-acento" aria-hidden />
            Arrástralos o usa las flechas. Cada cuadro son 5 cm.
          </figcaption>
        </figure>

        <div className="flex flex-col gap-4">
          <label className="flex items-center justify-between gap-3 rounded-2xl border border-borde px-4 py-3">
            <span>
              <span className="block text-[14px] font-medium">Simétricos</span>
              <span className="block text-[12px] text-tinta-suave">Mueve los dos a la vez, reflejados.</span>
            </span>
            <Interruptor
              activo={espejo}
              etiqueta="Sensores simétricos"
              onCambiar={(v) => {
                setEspejo(v);
                if (v) setPos((p) => ({ ...p, derecho: { x: p.izquierdo.x, y: -p.izquierdo.y } }));
              }}
            />
          </label>

          {SENSORES_SUELO.map((s) => (
            <fieldset key={s} className="rounded-2xl border border-borde px-4 pt-2 pb-3">
              <legend className="px-1 text-[13px] font-semibold">{NOMBRE[s]}</legend>
              <div className="grid grid-cols-2 gap-2">
                {(['x', 'y'] as const).map((eje) => (
                  <div key={eje}>
                    <label className="etiqueta text-[12px]" htmlFor={`suelo-${s}-${eje}`}>
                      {eje === 'x' ? 'Delante (cm)' : 'Derecha (cm)'}
                    </label>
                    <input
                      id={`suelo-${s}-${eje}`}
                      type="number"
                      inputMode="decimal"
                      className="campo h-10 px-3 tabular-nums"
                      min={-SUELO_MAX_CM}
                      max={SUELO_MAX_CM}
                      step={PASO}
                      value={pos[s][eje]}
                      aria-invalid={eje === 'x' && pos[s].x === 0}
                      onChange={(e) => {
                        const v = Number(e.target.value);
                        if (Number.isFinite(v)) mover(s, eje === 'x' ? v : pos[s].x, eje === 'y' ? v : pos[s].y);
                      }}
                    />
                  </div>
                ))}
              </div>
              <p className="mt-1.5 text-[12px] text-tinta-suave">{describir(pos[s])}</p>
            </fieldset>
          ))}
        </div>
      </div>

      <div className="mt-5 space-y-2 text-[12px]" aria-live="polite">
        {sobreEje.length > 0 && (
          <p className="error-campo mt-0 flex items-start gap-2">
            <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
            Un sensor justo sobre el eje de las ruedas no dice si el hueco está delante o detrás. Muévelo hacia el frente.
          </p>
        )}
        {detras.length > 0 && (
          <p className="flex items-start gap-2 text-tinta-suave">
            <Info className="mt-0.5 size-4 shrink-0" aria-hidden />
            <span>
              {detras.map((s) => NOMBRE[s]).join(' y ')} va detrás del eje: frenará la marcha atrás, no el avance.
            </span>
          </p>
        )}
        <p className="flex items-start gap-2 text-tinta-suave">
          <Info className="mt-0.5 size-4 shrink-0" aria-hidden />
          <span>
            Ponlos a la altura de las ruedas o por fuera, y por delante de la rueda loca: por dentro, si el robot llega
            casi en paralelo al borde, la rueda cae antes de que el sensor lo vea. Mide desde el centro del eje.
          </span>
        </p>
      </div>

      <div className="mt-6 flex gap-2">
        <button type="button" className="btn flex-1" onClick={onCerrar}>
          Cancelar
        </button>
        <button
          type="button"
          className="btn btn-acento flex-1"
          disabled={guardar.isPending || sobreEje.length > 0}
          onClick={() => guardar.mutate()}
        >
          {guardar.isPending ? 'Guardando…' : 'Guardar posiciones'}
        </button>
      </div>
    </>
  );
}
