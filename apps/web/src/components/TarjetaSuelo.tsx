// "Sensores de suelo": los dos TCRT5000 anticaídas, en vivo. Van cableados por la salida
// digital DO, así que el robot solo sabe "hay suelo" o "hueco", no a cuántos cm está el piso:
// se dibuja eso, sin inventar una distancia. Si el firmware no manda `suelo` (el clásico),
// se dice en vez de mostrar un "suelo" que nadie ha medido.
import { useUltimaLectura } from '../lib/socket.tsx';
import { Tarjeta } from './ui.tsx';

const SENSORES_SUELO = [
  { id: 'izquierdo', nombre: 'Izquierdo' },
  { id: 'derecho', nombre: 'Derecho' },
] as const;

function Sensor({ nombre, hueco }: { nombre: string; hueco: boolean | undefined }) {
  const texto = hueco === undefined ? 'Sin datos' : hueco ? 'Hueco' : 'Suelo';
  const color = hueco === undefined ? 'bg-borde' : hueco ? 'bg-evasion' : 'bg-libre';
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-2" role="status" aria-label={`${nombre}: ${texto}`}>
      <span className="text-[13px] text-tinta-suave">{nombre}</span>
      {/* Barra que "toca" el piso: llena con suelo, cortada sobre un hueco. */}
      <div className="flex h-12 w-full max-w-24 flex-col justify-end">
        <div className={`w-full rounded transition-[height] duration-150 ${color}`} style={{ height: hueco ? '25%' : '100%' }} />
      </div>
      <span className="text-sm font-semibold">{texto}</span>
    </div>
  );
}

export function TarjetaSuelo() {
  const lectura = useUltimaLectura(4);
  const suelo = lectura?.suelo;
  const algunHueco = suelo ? Object.values(suelo).some(Boolean) : false;
  return (
    <Tarjeta
      titulo="Sensores de suelo"
      subtitulo={!suelo ? 'El firmware no envía el anticaídas' : algunHueco ? 'Borde detectado' : 'Apoyado en el suelo'}
    >
      <div className="flex h-full min-h-0 items-stretch gap-3">
        {SENSORES_SUELO.map((s) => (
          <Sensor key={s.id} nombre={s.nombre} hueco={suelo?.[s.id]} />
        ))}
      </div>
    </Tarjeta>
  );
}
