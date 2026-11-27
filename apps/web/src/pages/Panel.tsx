// Panel principal. Las tarjetas viven en una grilla de react-grid-layout: cada cliente las
// mueve y redimensiona a su gusto y la disposición se guarda en su navegador (lib/panel.tsx).
//
// El panel es un tablero de al menos FILAS filas que se reparten el alto libre hasta el borde de
// la ventana: el alto de fila NO depende de la disposición en curso (solo del total ya guardado),
// así que bajar una tarjeta una fila no reescala el tablero mientras se arrastra y la tarjeta no
// se escapa del cursor. Con más widgets de los que caben en FILAS, o en una ventana muy baja, el
// alto de fila toca su suelo y el tablero crece por debajo de la ventana: el área hace scroll en
// vez de recortar o apretar las tarjetas en tiras ilegibles.
//
// El arrastre y los tiradores solo se activan en "modo edición": las tarjetas tienen dentro
// mapas con pan y gráficas con zoom, y si el arrastre estuviera siempre activo pelearían por
// el mismo gesto. En modo edición un velo encima de cada tarjeta se queda con el ratón.
//
// El cajón de widgets del modo edición se abre AL LADO del tablero y le cede ANCHO_LATERAL:
// encima taparía justo las tarjetas que vas a colocar. Encoger el tablero solo cambia el ancho
// de columna; las cajas siguen en las mismas celdas y recuperan su tamaño al salir.
//
// El umbral de "¿cabe una grilla?" se mide sobre la FILA entera, que no cambia al abrir el cajón,
// y el breakpoint se le pasa a la grilla a mano. Midiéndolo sobre el ancho ya encogido, abrir el
// cajón bajaría del umbral, eso cerraría la edición, el tablero volvería a crecer... y a empezar.
//
// El cajón muestra cada widget en miniatura (el widget de verdad, dibujado a tamaño real y
// escalado) en dos columnas, para verlos todos sin scroll. Cada widget del tablero saca entonces
// sus controles de esquina: lápiz para su tamaño y cruz para quitarlo.
import { useCallback, useLayoutEffect, useState, type ReactNode } from 'react';
import { Check, LayoutGrid, Pencil, Plus, RotateCcw, X } from 'lucide-react';
import { ResponsiveGridLayout } from 'react-grid-layout';
import {
  ALTO_FILA,
  ALTO_FILA_MIN,
  ALTOS,
  ANCHO_GRILLA,
  ANCHO_LATERAL,
  ANCHO_LATERAL_MIN,
  ANCHOS,
  BARRAS_N,
  BARRAS_POR_DEFECTO,
  COLUMNAS,
  MODOS_BARRAS,
  esContador,
  FILAS,
  infoTarjeta,
  MARGEN,
  margenGrilla,
  MINIATURA,
  PLANTILLA_CONTADOR,
  POR_DEFECTO_VISIBLES,
  TARJETAS_PANEL,
  TARJETAS_SOLO_LIDAR,
  TEMAS_RADAR,
  usePanelTarjetas,
  type IdTarjeta,
} from '../lib/panel.tsx';
import { useLidar } from '../lib/lidar.tsx';
import { useRobots } from '../lib/robots.tsx';
import { ALCANCES, METRICAS, metrica, type IdMetrica } from '../lib/metricas.ts';
import { useSocket } from '../lib/socket.tsx';
import { SENSORES } from '@iot/shared';
import { NOMBRE_SENSOR } from '../lib/formato.ts';
import { DialogoNuevoRobot } from '../components/DialogoNuevoRobot.tsx';
import { TarjetaBarrasDistancia } from '../components/TarjetaBarrasDistancia.tsx';
import { TarjetaBateria } from '../components/TarjetaBateria.tsx';
import { TarjetaConectividad } from '../components/TarjetaConectividad.tsx';
import { TarjetaContador, useResumen } from '../components/TarjetaContador.tsx';
import { TarjetaDistancias } from '../components/TarjetaDistancias.tsx';
import { TarjetaEstado } from '../components/TarjetaEstado.tsx';
import { TarjetaActividadMotor } from '../components/TarjetaActividadMotor.tsx';
import { TarjetaMapa } from '../components/TarjetaMapa.tsx';
import { TarjetaRadar } from '../components/TarjetaRadar.tsx';
import { TarjetaSesiones } from '../components/TarjetaSesiones.tsx';
import { TarjetaSuelo } from '../components/TarjetaSuelo.tsx';
import { ErrorConReintento, Esqueleto, Modal, Segmentado, Vacio } from '../components/ui.tsx';

/** Id de la miniatura del contador: no está en el tablero, así que sale con la métrica de fábrica. */
const PREVIO_CONTADOR = 'contador-previo';

/**
 * Alto libre desde el elemento hasta el borde inferior de la ventana; 0 si no se ajusta.
 *
 * Ref de callback por lo mismo que `useCajaMedida`: mientras cargan los robots el panel
 * devuelve el esqueleto y este elemento no existe, así que un `useRef` salía del efecto con
 * `current` a `null` y, como el objeto ref no cambia, no se volvía a medir nunca: el tablero
 * se quedaba con el alto de fila de reserva y dejaba un hueco muerto debajo.
 */
function useAltoLibre(activo: boolean) {
  const [el, setEl] = useState<HTMLElement | null>(null);
  const ref = useCallback((nodo: HTMLElement | null) => setEl(nodo), []);
  const [alto, setAlto] = useState(0);
  useLayoutEffect(() => {
    if (!el || !activo) {
      setAlto(0);
      return;
    }
    const medir = () => {
      // El <main> lleva su propio padding inferior: si no se descuenta, sobra justo ese alto
      // por debajo de la ventana y vuelve a aparecer la barra de scroll.
      const main = el.closest('main');
      const hueco = main ? parseFloat(getComputedStyle(main).paddingBottom) || 0 : 0;
      setAlto(Math.max(360, Math.floor(window.innerHeight - el.getBoundingClientRect().top - hueco)));
    };
    medir();
    window.addEventListener('resize', medir);
    return () => window.removeEventListener('resize', medir);
  }, [el, activo]);
  return { ref, alto };
}

/**
 * Caja de un elemento, que la fija el flex y no su contenido. Se mide ya en el primer paso de
 * layout: si se esperase al ResizeObserver, el primer pintado usaría el alto de fila de reserva
 * y la grilla aparecería del doble de alto antes de encogerse de golpe.
 *
 * Usa un ref de callback (no `useRef`) porque mientras cargan los robots este elemento ni se
 * pinta: si se midiera con `useLayoutEffect(..., [ref])` el efecto correría una sola vez con
 * `ref.current` a `null` (el objeto `ref` nunca cambia) y se quedaría en 0 para siempre. Con el
 * callback, React lo vuelve a llamar en cuanto el elemento aparece de verdad en el DOM.
 */
function useCajaMedida<T extends HTMLElement>() {
  const [el, setEl] = useState<T | null>(null);
  const [caja, setCaja] = useState({ ancho: 0, alto: 0 });
  const ref = useCallback((nodo: T | null) => setEl(nodo), []);
  useLayoutEffect(() => {
    if (!el) return;
    const medir = () => {
      const r = el.getBoundingClientRect();
      setCaja({ ancho: r.width, alto: r.height });
    };
    medir();
    const ro = new ResizeObserver(([e]) =>
      setCaja({ ancho: e.contentRect.width, alto: e.contentRect.height }),
    );
    ro.observe(el);
    // Al plegar/desplegar un Fold, algunos Chrome de Android no disparan el ResizeObserver con
    // el nuevo ancho (el gesto no siempre cuenta como resize del elemento): el resize de la
    // ventana sí llega, y de ahí se vuelve a medir el elemento a mano.
    window.addEventListener('resize', medir);
    return () => {
      ro.disconnect();
      window.removeEventListener('resize', medir);
    };
  }, [el]);
  return { ref, caja };
}

/** Ancho de la ventana. Al plegar/desplegar un Fold llega como `resize`, igual que un giro. */
function useAnchoVentana() {
  const [ancho, setAncho] = useState(() => window.innerWidth);
  useLayoutEffect(() => {
    const medir = () => setAncho(window.innerWidth);
    medir();
    window.addEventListener('resize', medir);
    return () => window.removeEventListener('resize', medir);
  }, []);
  return ancho;
}

/** El widget de verdad, dibujado a tamaño real y escalado: preview fiel sin código aparte. */
function Miniatura({ children }: { children: ReactNode }) {
  const escala = MINIATURA.caja / MINIATURA.ancho;
  return (
    <div className="miniatura" style={{ height: Math.round(MINIATURA.alto * escala) }}>
      <div
        className="origin-top-left"
        style={{ width: MINIATURA.ancho, height: MINIATURA.alto, transform: `scale(${escala})` }}
      >
        {children}
      </div>
    </div>
  );
}

/**
 * Lista de widgets del modo edición: todos, con su miniatura, marcados los que ya están en el
 * panel. Es el mismo contenido en el lateral (escritorio) y en el modal (pantalla estrecha,
 * donde la grilla es de una columna, no hay nada que colocar y la miniatura no cabe).
 */
function CajonWidgets({ vista, onEditar }: { vista?: (id: IdTarjeta) => ReactNode; onEditar?: (id: IdTarjeta) => void }) {
  const { ve, alternar, restablecer, restablecerDisposicion, disposicionTocada, visibles, anadirContador } =
    usePanelTarjetas();
  // Sin el permiso del modo lidar, sus widgets no salen en el catálogo: esconder la función
  // incluye no dejar rastro de ella aquí.
  const { habilitado: conLidar } = useLidar();
  const catalogo = TARJETAS_PANEL.filter((t) => conLidar || !TARJETAS_SOLO_LIDAR.includes(t.id));
  const contadores = visibles.filter(esContador).length;
  const deFabrica =
    visibles.length === POR_DEFECTO_VISIBLES.length && POR_DEFECTO_VISIBLES.every((id) => visibles.includes(id));
  return (
    <>
      <p className="tarjeta-sub mb-3">
        Toca un widget para añadirlo o quitarlo. En el panel, arrástralos para colocarlos y tira del borde para
        cambiar su tamaño. Se guarda en este navegador.
      </p>
      {/* Dos columnas con miniatura: entran el doble de widgets por pantalla de cajón. */}
      <ul className={vista ? 'grid grid-cols-2 gap-2' : 'space-y-1'}>
        {catalogo.map(({ id, texto, Icono }) => (
          <li key={id}>
            <button
              type="button"
              aria-pressed={ve(id)}
              aria-label={`${ve(id) ? 'Quitar' : 'Añadir'} ${texto}`}
              className={
                vista
                  ? `w-full cursor-pointer rounded-2xl border p-1.5 text-left transition-colors duration-150 ${
                      ve(id) ? 'border-acento/50 bg-acento/5' : 'border-borde hover:border-acento/40'
                    }`
                  : 'chip w-full justify-start'
              }
              onClick={() => alternar(id)}
            >
              <span className={vista ? 'mb-1.5 flex items-center gap-1.5' : 'flex min-w-0 flex-1 items-center gap-2'}>
                <span className={`chip-icono shrink-0 ${vista ? 'size-5' : ''}`}>
                  <Icono className={vista ? 'size-3' : 'size-3.5'} />
                </span>
                <span className="min-w-0 flex-1 truncate text-left text-[12px] font-medium">{texto}</span>
                {ve(id) ? <X className="size-3.5 shrink-0 opacity-60" /> : <Plus className="size-3.5 shrink-0" />}
              </span>
              {vista && <Miniatura>{vista(id)}</Miniatura>}
            </button>
          </li>
        ))}
        {/* El contador no se alterna: se añade uno nuevo cada vez, con su propia métrica. El
            diálogo del nuevo se abre solo, que es donde se elige qué cuenta. */}
        <li>
          <button
            type="button"
            aria-label="Añadir un contador"
            className={
              vista
                ? 'w-full cursor-pointer rounded-2xl border border-borde p-1.5 text-left transition-colors duration-150 hover:border-acento/40'
                : 'chip w-full justify-start'
            }
            onClick={() => onEditar?.(anadirContador())}
          >
            <span className={vista ? 'mb-1.5 flex items-center gap-1.5' : 'flex min-w-0 flex-1 items-center gap-2'}>
              <span className={`chip-icono shrink-0 ${vista ? 'size-5' : ''}`}>
                <PLANTILLA_CONTADOR.Icono className={vista ? 'size-3' : 'size-3.5'} />
              </span>
              <span className="min-w-0 flex-1 truncate text-left text-[12px] font-medium">
                {PLANTILLA_CONTADOR.texto}
                {contadores > 0 && <span className="text-tinta-suave"> ({contadores})</span>}
              </span>
              <Plus className="size-3.5 shrink-0" />
            </span>
            {vista && <Miniatura>{vista(PREVIO_CONTADOR)}</Miniatura>}
          </button>
        </li>
      </ul>
      <p className="mt-2 text-[12px] text-tinta-suave">
        Del contador puedes poner varios: cada uno cuenta una cosa distinta, y se elige al editarlo.
      </p>
      {!visibles.length && <p className="mt-3 text-[13px] text-precaucion">Sin widgets el panel queda vacío.</p>}
      <div className="mt-5 flex gap-2">
        <button type="button" className="btn btn-sm flex-1" onClick={restablecer} disabled={deFabrica}>
          De fábrica
        </button>
        <button
          type="button"
          className="btn btn-sm flex-1"
          onClick={restablecerDisposicion}
          disabled={!disposicionTocada}
        >
          <RotateCcw className="size-4" />
          Original
        </button>
      </div>
    </>
  );
}

/** Tamaño de un widget por presets. Lo fino se sigue haciendo arrastrando los tiradores. */
function DialogoWidget({ id, onCerrar }: { id: IdTarjeta; onCerrar: () => void }) {
  const {
    layout,
    fijarTamano,
    temaRadar,
    fijarTemaRadar,
    metricas,
    fijarMetrica,
    alcances,
    fijarAlcance,
    barras,
    fijarBarras,
  } = usePanelTarjetas();
  const { min } = infoTarjeta(id);
  // El contador se llama por lo que cuenta: es su título en el tablero.
  const texto = esContador(id) ? metrica(metricas[id]).texto : infoTarjeta(id).texto;
  const caja = layout.find((l) => l.i === id);
  const w = caja?.w ?? min.w;
  const h = caja?.h ?? min.h;
  /** Preset activo: el más cercano, para que el segmentado no quede siempre en blanco. */
  const cerca = (opts: readonly { valor: number }[], v: number) =>
    opts.reduce((a, b) => (Math.abs(b.valor - v) < Math.abs(a.valor - v) ? b : a)).valor;
  return (
    <Modal etiqueta={`Editar ${texto}`} ancho="max-w-xs" onCerrar={onCerrar}>
      <h2 className="tarjeta-titulo mb-1">{texto}</h2>
      <p className="tarjeta-sub mb-5">
        Tamaño en la grilla. Mínimo {min.w} de ancho y {min.h} de alto para que siga legible.
      </p>
      <div className="space-y-4">
        <div>
          <span className="etiqueta">Ancho</span>
          <Segmentado
            etiqueta="Ancho del widget"
            valor={String(cerca(ANCHOS, w))}
            onCambiar={(v) => fijarTamano(id, Number(v), h)}
            opciones={ANCHOS.map((o) => ({ valor: String(o.valor), texto: o.texto }))}
          />
        </div>
        <div>
          <span className="etiqueta">Alto</span>
          <Segmentado
            etiqueta="Alto del widget"
            valor={String(cerca(ALTOS, h))}
            onCambiar={(v) => fijarTamano(id, w, Number(v))}
            opciones={ALTOS.map((o) => ({ valor: String(o.valor), texto: o.texto }))}
          />
        </div>
        {/* Opción propia del contador: qué cuenta. Son ocho métricas, así que un desplegable y
            no un segmentado: ocho pastillas no caben en el modal. */}
        {esContador(id) && (
          <div>
            <label className="etiqueta" htmlFor="contador-metrica">
              Qué cuenta
            </label>
            <select
              id="contador-metrica"
              className="campo cursor-pointer"
              value={metricas[id]}
              onChange={(e) => fijarMetrica(id, e.target.value as IdMetrica)}
            >
              {METRICAS.map((m) => (
                <option key={m.valor} value={m.valor}>
                  {m.alcance}: {m.texto}
                </option>
              ))}
            </select>
            <p className="mt-1.5 text-[12px] text-tinta-suave">
              Puedes añadir varios contadores y poner una métrica distinta en cada uno.
            </p>
          </div>
        )}

        {/* Opción propia de los widgets de motor: qué ventana de tiempo dibujan. Es lo que
            distingue "lo que está haciendo ahora" de "cuánto ha trabajado hoy o en total". */}
        {(id === 'motor-izq' || id === 'motor-der') && (
          <div>
            <span className="etiqueta">Tiempo de uso</span>
            <Segmentado
              etiqueta="Ventana del widget de motor"
              valor={alcances[id] ?? 'vivo'}
              onCambiar={(v) => fijarAlcance(id, v)}
              opciones={ALCANCES.map((o) => ({ valor: o.valor, texto: o.texto }))}
            />
            <p className="mt-1.5 text-[12px] text-tinta-suave">
              {(alcances[id] ?? 'vivo') === 'vivo'
                ? 'Velocidad instantánea de la rueda, con los últimos minutos de telemetría.'
                : (alcances[id] ?? 'vivo') === 'hoy'
                  ? 'Velocidad media por minuto de hoy, y el tiempo en marcha del día.'
                  : 'Velocidad media por hora de todo el historial, y el tiempo en marcha total.'}
            </p>
          </div>
        )}

        {/* Opción propia del radar: con qué criterio se colorean los tres sensores. */}
        {id === 'radar' && (
          <div>
            <span className="etiqueta">Colores</span>
            <Segmentado
              etiqueta="Paleta del radar"
              valor={temaRadar}
              onCambiar={fijarTemaRadar}
              opciones={TEMAS_RADAR.map((o) => ({ valor: o.valor, texto: o.texto }))}
            />
            <p className="mt-1.5 text-[12px] text-tinta-suave">
              {temaRadar === 'estado'
                ? 'Rojo, ámbar y verde según la distancia al obstáculo.'
                : temaRadar === 'sensor'
                  ? 'Un tono por sensor: se ve de un golpe cuál de los tres detecta.'
                  : 'Más saturación y bordes marcados, para proyector o poca luz.'}
            </p>
          </div>
        )}

        {/* Opción propia del widget de barras: en vivo (3 sensores, fijo) o historial de uno
            solo a elegir. Es lo que lo hace reutilizable para cualquiera de los tres. */}
        {id === 'barras-distancia' && (() => {
          const cfg = barras[id] ?? BARRAS_POR_DEFECTO;
          return (
            <>
              <div>
                <span className="etiqueta">Modo</span>
                <Segmentado
                  etiqueta="Modo del widget de barras"
                  valor={cfg.modo}
                  onCambiar={(v) => fijarBarras(id, { ...cfg, modo: v })}
                  opciones={MODOS_BARRAS.map((o) => ({ valor: o.valor, texto: o.texto }))}
                />
                <p className="mt-1.5 text-[12px] text-tinta-suave">
                  {cfg.modo === 'sensores'
                    ? 'Una barra por sensor, siempre con la lectura más reciente.'
                    : 'Las últimas lecturas de un solo sensor, para ver cómo varió.'}
                </p>
              </div>
              {cfg.modo === 'historial' && (
                <>
                  <div>
                    <span className="etiqueta">Sensor</span>
                    <Segmentado
                      etiqueta="Sensor del widget de barras"
                      valor={cfg.sensor}
                      onCambiar={(v) => fijarBarras(id, { ...cfg, sensor: v })}
                      opciones={SENSORES.map((s) => ({ valor: s, texto: NOMBRE_SENSOR[s] }))}
                    />
                  </div>
                  <div>
                    <span className="etiqueta">Barras a la vez</span>
                    <Segmentado
                      etiqueta="Cantidad de barras"
                      valor={String(cfg.n)}
                      onCambiar={(v) => fijarBarras(id, { ...cfg, n: Number(v) })}
                      opciones={BARRAS_N.map((o) => ({ valor: String(o.valor), texto: o.texto }))}
                    />
                  </div>
                </>
              )}
            </>
          );
        })()}
      </div>
      <button type="button" className="btn btn-acento mt-6 w-full" onClick={onCerrar}>
        Listo
      </button>
    </Modal>
  );
}

export function Panel() {
  const { robots, robot, cargando, error, recargar } = useRobots();
  const { habilitado: conLidar } = useLidar();
  const { layout, guardarLayout, alternar, alcances } = usePanelTarjetas();
  const [nuevoRobot, setNuevoRobot] = useState(false);
  const [editando, setEditando] = useState(false);
  const [catalogo, setCatalogo] = useState(false);
  const [widget, setWidget] = useState<IdTarjeta | null>(null);

  useResumen(); // calienta la caché que comparten los contadores

  // En una sola columna no hay nada que reordenar ni forma de que todo quepa sin scroll: los
  // tiradores solo estorbarían. Se decide con el ancho de la VENTANA (el mismo umbral que la
  // sidebar en iconos), no con el de la grilla: con el de la grilla ya encogida, abrir el cajón
  // bajaría del umbral y el panel entraría en bucle (cierra edición → la grilla crece → vuelve a
  // caber → abre edición → ...). Ver ANCHO_GRILLA.
  const { ref: filaRef, caja: fila } = useCajaMedida<HTMLDivElement>();
  const puedeColocar = useAnchoVentana() >= ANCHO_GRILLA;
  // En un Fold desplegado la fila entera apenas pasa de ANCHO_GRILLA: el cajón fijo (340px) no
  // dejaría casi nada para el tablero. Se encoge con la fila, nunca por debajo de lo legible.
  const anchoLateral = Math.min(ANCHO_LATERAL, Math.max(ANCHO_LATERAL_MIN, fila.ancho * 0.4));
  // Del ancho de la FILA, no del tablero: abrir el cajón no debe recolocar toda la grilla.
  const margen = margenGrilla(fila.ancho);
  const edicionActiva = editando && puedeColocar;
  /**
   * El cajón solo va al lado si al tablero le queda sitio para seguir siendo una grilla. En un
   * Fold desplegado la fila mide ~583px: con el cajón al lado el tablero se queda en ~350 y las
   * tarjetas salen en tiras de una letra por línea. Ahí el catálogo va en un modal (se elige y
   * se cierra) y el tablero conserva la fila entera para colocar.
   */
  const cajonAlLado = fila.ancho - anchoLateral - MARGEN >= ANCHO_GRILLA;
  /** Entrar en edición abre el catálogo solo si no cabe al lado: si cabe, ya está a la vista. */
  const alternarEdicion = () => {
    const activando = !editando;
    setEditando(activando);
    setCatalogo(activando && !cajonAlLado);
  };
  /** El "Listo" del modal vuelve a colocar widgets; en una columna no hay nada que colocar. */
  const cerrarCatalogo = () => {
    setCatalogo(false);
    if (!puedeColocar) setEditando(false);
  };
  /** Ajustar a la ventana solo donde la grilla es de verdad una grilla. */
  const ajustar = puedeColocar && layout.length > 0;
  const { ref: marcoRef, alto: altoMarco } = useAltoLibre(ajustar);
  const { ref: areaRef, caja: { alto: altoArea } } = useCajaMedida<HTMLDivElement>();
  // Ancho que se le pasa a la grilla, medido aquí y no con el `useContainerWidth` de la
  // librería: ese usa un `useRef` y mide en un efecto que sale si el nodo aún no existe, y
  // mientras cargan los robots este panel devuelve el esqueleto, así que nunca llegaba a medir
  // y se quedaba en su ancho de reserva (1280 px) para siempre. En un escritorio pasaba
  // desapercibido; en un Fold desplegado dibujaba un tablero de 1280 px dentro de 583.
  const { ref: tableroRef, caja: { ancho: anchoTablero } } = useCajaMedida<HTMLDivElement>();
  // Filas a repartir: FILAS como mínimo, o más si la disposición ya las ocupa (más widgets de
  // los que caben en FILAS). Solo mira las cajas guardadas, no el arrastre en curso, así que
  // arrastrar no reescala el tablero a medio gesto. El suelo evita filas ilegibles; si ni así
  // cabe, el tablero crece por debajo de la ventana y el área hace scroll en vez de recortar.
  const filas = Math.max(FILAS, ...layout.map(({ y, h }) => y + h), 0);
  const altoFila =
    ajustar && altoArea ? Math.max(ALTO_FILA_MIN, (altoArea - (filas - 1) * margen) / filas) : ALTO_FILA;

  if (cargando) {
    return (
      <div className="grid gap-4 xl:grid-cols-[58fr_42fr]">
        <Esqueleto className="h-[520px]" />
        <div className="grid gap-4">
          <Esqueleto className="h-[180px]" />
          <div className="grid gap-4 sm:grid-cols-2">
            <Esqueleto className="h-[300px]" />
            <Esqueleto className="h-[300px]" />
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="tarjeta">
        <ErrorConReintento mensaje={error.message} onReintentar={recargar} />
      </div>
    );
  }

  if (!robots.length) {
    return (
      <div className="tarjeta">
        <Vacio
          titulo="Conecta tu primer robot"
          descripcion="Dale de alta y te daremos sus credenciales MQTT y el config.py listo para el ESP32. Sin hardware a mano, el simulador vale igual."
          accion={
            <button type="button" className="btn btn-acento" onClick={() => setNuevoRobot(true)}>
              <Plus className="size-4" />
              Agregar robot
            </button>
          }
        />
        {nuevoRobot && <DialogoNuevoRobot onCerrar={() => setNuevoRobot(false)} />}
      </div>
    );
  }


  /** Una tarjeta por id. El alto del radar es flexible: lo manda la celda de la grilla. */
  const tarjeta = (id: IdTarjeta) => {
    switch (id) {
      case 'radar':
        return <TarjetaRadar />;
      case 'sesiones':
        return <TarjetaSesiones />;
      case 'estado':
        return <TarjetaEstado />;
      case 'conectividad':
        return <TarjetaConectividad />;
      case 'distancias':
        return <TarjetaDistancias />;
      case 'bateria':
        return <TarjetaBateria />;
      case 'motor-izq':
        return <TarjetaActividadMotor motor="izquierdo" alcance={alcances[id] ?? 'vivo'} />;
      case 'motor-der':
        return <TarjetaActividadMotor motor="derecho" alcance={alcances[id] ?? 'vivo'} />;
      case 'dist-izq':
        return <TarjetaDistancias solo="izquierdo" />;
      case 'dist-centro':
        return <TarjetaDistancias solo="central" />;
      case 'dist-der':
        return <TarjetaDistancias solo="derecho" />;
      case 'barras-distancia':
        return <TarjetaBarrasDistancia id={id} />;
      case 'suelo':
        return <TarjetaSuelo />;
      case 'mapa':
        // Si le quitaron el permiso teniendo el widget puesto, su caja sigue guardada pero no
        // se dibuja nada: no se puede deducir que exista algo ahí.
        return conLidar ? <TarjetaMapa /> : null;
      default:
        // Contadores: tantos como se añadan, cada uno con su métrica.
        return esContador(id) ? <TarjetaContador id={id} /> : null;
    }
  };

  return (
    <div
      ref={marcoRef}
      className={`flex flex-col gap-3 ${ajustar ? 'overflow-hidden' : ''}`}
      style={ajustar && altoMarco ? { height: altoMarco } : undefined}
    >
      <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">
        {edicionActiva && (
          <p className="mr-auto text-[13px] text-tinta-suave">
            Modo edición: arrastra los widgets, tira del borde para cambiarlos de tamaño y usa los botones de
            cada esquina para editarlo o quitarlo.
          </p>
        )}
        {/* Sin cajón al lado el catálogo está en un modal, así que hace falta cómo volver a
            abrirlo sin salir de la edición. */}
        {edicionActiva && !cajonAlLado && (
          <button type="button" className="btn btn-sm" onClick={() => setCatalogo(true)}>
            <Plus className="size-4" />
            Widgets
          </button>
        )}
        <button
          type="button"
          className={`btn btn-sm ${editando ? 'btn-acento' : ''}`}
          aria-pressed={editando}
          onClick={alternarEdicion}
        >
          {editando ? <Check className="size-4" /> : <LayoutGrid className="size-4" />}
          {editando ? 'Listo' : 'Editar panel'}
        </button>
      </div>

      <div ref={filaRef} className="flex min-h-0 flex-1 items-stretch gap-4">
        <div ref={areaRef} className="min-h-0 min-w-0 flex-1 overflow-x-hidden overflow-y-auto">
          <div ref={tableroRef} className="h-full">
            {anchoTablero > 0 && layout.length > 0 && (
              <ResponsiveGridLayout
                width={anchoTablero}
                className={edicionActiva ? 'panel-editando' : undefined}
                layouts={{ grande: layout }}
                // A mano, no por el ancho ya encogido: con el cajón abierto la grilla puede bajar
                // de ANCHO_GRILLA y colapsaría a una columna en plena edición.
                breakpoint={puedeColocar ? 'grande' : 'chico'}
                breakpoints={{ grande: ANCHO_GRILLA, chico: 0 }}
                cols={{ grande: COLUMNAS, chico: 1 }}
                rowHeight={altoFila}
                maxRows={ajustar ? filas : undefined}
                margin={[margen, margen]}
                containerPadding={[0, 0]}
                dragConfig={{ enabled: edicionActiva }}
                resizeConfig={{ enabled: edicionActiva, handles: ['se', 'e', 's'] }}
                onLayoutChange={(_actual, todos) => guardarLayout(todos.grande ?? [])}
              >
                {layout.map(({ i }) => {
                  const id = i as IdTarjeta;
                  const texto = esContador(id) ? PLANTILLA_CONTADOR.texto : infoTarjeta(id).texto;
                  return (
                    <div key={i} className="widget-panel">
                      {tarjeta(id)}
                      {edicionActiva && (
                        <>
                          <div className="velo-editar" aria-hidden />
                          <div className="acciones-widget">
                            <button
                              type="button"
                              className="boton-widget"
                              aria-label={`Editar ${texto}`}
                              title={`Editar ${texto}`}
                              onClick={() => setWidget(id)}
                            >
                              <Pencil className="size-3.5" />
                            </button>
                            <button
                              type="button"
                              className="boton-widget boton-widget-quitar"
                              aria-label={`Quitar ${texto}`}
                              title={`Quitar ${texto}`}
                              onClick={() => alternar(id)}
                            >
                              <X className="size-4" />
                            </button>
                          </div>
                        </>
                      )}
                    </div>
                  );
                })}
              </ResponsiveGridLayout>
            )}
          </div>
        </div>

        {edicionActiva && cajonAlLado && (
          <aside aria-label="Widgets" className="cajon-widgets" style={{ width: anchoLateral }}>
            <h2 className="tarjeta-titulo mb-1 shrink-0">Widgets</h2>
            <div className="-mr-1 min-h-0 flex-1 overflow-y-auto pr-1">
              <CajonWidgets vista={tarjeta} onEditar={setWidget} />
            </div>
          </aside>
        )}
      </div>

      {!layout.length && (
        <div className="tarjeta">
          <Vacio
            titulo="Panel vacío"
            descripcion="Has quitado todos los widgets."
            accion={
              <button type="button" className="btn btn-acento" onClick={alternarEdicion}>
                <LayoutGrid className="size-4" />
                Editar panel
              </button>
            }
          />
        </div>
      )}

      {nuevoRobot && <DialogoNuevoRobot onCerrar={() => setNuevoRobot(false)} />}
      {widget && <DialogoWidget id={widget} onCerrar={() => setWidget(null)} />}
      {/* Catálogo en modal: en una columna (móvil) no hay dónde colocar pero sí qué mostrar y
          qué ocultar; en un Fold desplegado sí hay dónde, solo que no al lado del tablero. */}
      {catalogo && (
        <Modal etiqueta="Widgets" ancho="max-w-sm" onCerrar={cerrarCatalogo}>
          <h2 className="tarjeta-titulo mb-1">Widgets</h2>
          <CajonWidgets onEditar={setWidget} />
          <button type="button" className="btn btn-acento mt-3 w-full" onClick={cerrarCatalogo}>
            {puedeColocar ? 'Colocar en el panel' : 'Listo'}
          </button>
        </Modal>
      )}
    </div>
  );
}
