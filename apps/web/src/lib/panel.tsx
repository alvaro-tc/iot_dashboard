// Qué tarjetas ve cada cliente en su panel, dónde están y de qué tamaño. Se guarda en la
// cuenta, como el tema: lo que se mueve, se añade o se ajusta aquí aparece igual al entrar con
// la misma cuenta en otro dispositivo (lo sincroniza `usePrefRemota`, en una sola clave con
// todo el panel). El localStorage sigue debajo, como respaldo local y para pintar sin esperar
// al servidor. El cambio se aplica al instante (el panel lee este contexto).
//
// La disposición es una grilla de react-grid-layout: `visibles` dice qué se dibuja y `cajas`
// dónde. Se guardan en claves separadas para que ocultar una tarjeta no pierda su sitio.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import type { Layout } from 'react-grid-layout';
import {
  Activity,
  ArrowDownToLine,
  BarChart3,
  BatteryCharging,
  CalendarClock,
  Cog,
  Bot,
  Hash,
  Map,
  Radar,
  Ruler,
  Wifi,
} from 'lucide-react';
import { SENSORES, type Sensor } from '@iot/shared';
import { METRICAS, esAlcance, metrica, type Alcance, type IdMetrica } from './metricas.ts';
import { usePrefRemota } from './socket.tsx';

/** 24 columnas: permite mitades, tercios y la partición 58/42 de la referencia sin decimales. */
export const COLUMNAS = 24;
/**
 * El tablero reparte el alto libre en al menos estas filas, pasen lo que pasen las tarjetas de
 * fábrica. El alto de fila sale de repartirlo entre ellas, así que mientras la disposición quepa
 * en FILAS no depende de ella: si dependiera, mover una tarjeta una fila más abajo reescalaría el
 * tablero entero debajo del cursor mientras se arrastra, y la tarjeta se escaparía del ratón. Si
 * sobran widgets para FILAS, el tablero crece con ellos y el área hace scroll.
 */
export const FILAS = 10;
/** Alto de fila cuando no se reparte (una columna), y suelo por debajo del cual no se lee nada. */
export const ALTO_FILA = 40;
export const ALTO_FILA_MIN = 36;
export const MARGEN = 16;
/**
 * Suelo del hueco entre tarjetas. Con COLUMNAS=24 hay 23 huecos: a 16px son 368px, más de la
 * mitad del tablero de un Fold desplegado (~583px una vez descontada la sidebar y el padding),
 * y la columna se queda en ~9px. El hueco se escala con el ancho (`margenGrilla`) hasta este
 * suelo, por debajo del cual las tarjetas se tocan y no se distinguen unas de otras.
 */
export const MARGEN_MIN = 8;
/** Hueco entre tarjetas para un tablero de este ancho. Continuo: al plegar/desplegar un Fold no
 *  da un salto, y en escritorio satura en MARGEN. */
export const margenGrilla = (ancho: number) =>
  Math.max(MARGEN_MIN, Math.min(MARGEN, Math.round(ancho / 64)));
/**
 * Por debajo de este ancho de VENTANA la grilla colapsa a una columna y no se puede reordenar.
 * Es el mismo 640 del breakpoint `plegado` (index.css): donde aparece la sidebar en iconos
 * aparece también la grilla, que es lo que ve un Fold 6 desplegado (~714-830px CSS, cuadrado).
 *
 * Se mide sobre la ventana y no sobre la fila a propósito: la fila es la ventana menos el chrome
 * (sidebar 76px + padding 48px), así que comparándola con 640 la grilla no arrancaba hasta ~764px
 * de ventana y un Fold desplegado caía en la columna única pensada para ~375px. Y no se puede
 * bajar el umbral sin más, porque la relación no es monótona: justo por debajo de 640 desaparece
 * la sidebar y la fila vuelve a ser ancha. La ventana tampoco cambia al abrir el cajón de
 * widgets, que es lo que hacía falta para no entrar en bucle.
 */
export const ANCHO_GRILLA = 640;
/**
 * Ancho del cajón de widgets del modo edición. El cajón va AL LADO del tablero, nunca encima:
 * tapar las tarjetas mientras se colocan es peor que estrecharlas. Lo que se encoge es el ancho
 * de columna, no la disposición: las cajas siguen en las mismas celdas y al salir vuelven.
 */
export const ANCHO_LATERAL = 340;
/** Por debajo de esto (fila entera) el cajón se encoge para dejarle sitio a la grilla: a lo
 *  ancho de un Fold desplegado, ANCHO_LATERAL fijo no dejaría casi nada para el tablero. */
export const ANCHO_LATERAL_MIN = 220;
/**
 * Tamaño al que se dibuja la miniatura antes de escalarla, y el ancho de su caja en el cajón.
 * `caja` sale de repartir el ancho del cajón en DOS columnas: en una sola, siete widgets no
 * caben de un vistazo y hay que bajar scrolleando para ver qué hay.
 */
export const MINIATURA = { ancho: 560, alto: 240, caja: 144 } as const;

/**
 * `caja` es la posición por defecto; `min` el tamaño por debajo del cual la tarjeta no se lee.
 * Todo cabe en FILAS filas: con el alto típico de una portátil salen filas de ~42 px, así que
 * un `min.h` de 3 son ~160 px y uno de 4 son ~215 px, que es lo que piden estas tarjetas.
 */
export const TARJETAS_PANEL = [
  { id: 'radar', texto: 'Radar de sensores', Icono: Radar, caja: { x: 0, y: 0, w: 10, h: 6 }, min: { w: 5, h: 3 } },
  { id: 'distancias', texto: 'Distancias', Icono: Activity, caja: { x: 10, y: 0, w: 14, h: 6 }, min: { w: 5, h: 3 } },
  { id: 'estado', texto: 'Estado del robot', Icono: Bot, caja: { x: 0, y: 6, w: 6, h: 4 }, min: { w: 4, h: 3 } },
  { id: 'bateria', texto: 'Batería', Icono: BatteryCharging, caja: { x: 6, y: 6, w: 6, h: 4 }, min: { w: 5, h: 3 } },
  { id: 'conectividad', texto: 'Conectividad', Icono: Wifi, caja: { x: 12, y: 6, w: 6, h: 4 }, min: { w: 4, h: 3 } },
  { id: 'sesiones', texto: 'Sesiones', Icono: CalendarClock, caja: { x: 18, y: 6, w: 6, h: 4 }, min: { w: 6, h: 3 } },
  // Los de abajo no salen de fábrica (POR_DEFECTO_VISIBLES): con todos a la vez, más los
  // contadores que se añadan, no cabe nada en FILAS filas. Se añaden desde el cajón.
  { id: 'motor-izq', texto: 'Actividad motor izquierdo', Icono: Cog, caja: { x: 0, y: 6, w: 6, h: 4 }, min: { w: 5, h: 3 } },
  { id: 'motor-der', texto: 'Actividad motor derecho', Icono: Cog, caja: { x: 6, y: 6, w: 6, h: 4 }, min: { w: 5, h: 3 } },
  { id: 'dist-izq', texto: 'Distancia izquierda', Icono: Ruler, caja: { x: 0, y: 6, w: 6, h: 4 }, min: { w: 5, h: 3 } },
  { id: 'dist-centro', texto: 'Distancia central', Icono: Ruler, caja: { x: 6, y: 6, w: 6, h: 4 }, min: { w: 5, h: 3 } },
  { id: 'dist-der', texto: 'Distancia derecha', Icono: Ruler, caja: { x: 12, y: 6, w: 6, h: 4 }, min: { w: 5, h: 3 } },
  {
    id: 'barras-distancia',
    texto: 'Barras de distancia',
    Icono: BarChart3,
    caja: { x: 18, y: 6, w: 6, h: 4 },
    min: { w: 4, h: 3 },
  },
  { id: 'suelo', texto: 'Sensores de suelo', Icono: ArrowDownToLine, caja: { x: 0, y: 10, w: 6, h: 4 }, min: { w: 4, h: 3 } },
  // Modo lidar. Solo aparece en el catálogo de quien tiene el permiso (ver Panel.tsx): a los
  // demás no se les ofrece ni se les dibuja, así que no se enteran de que existe.
  { id: 'mapa', texto: 'Mapa de la habitación', Icono: Map, caja: { x: 0, y: 0, w: 10, h: 6 }, min: { w: 5, h: 3 } },
] as const;

/**
 * Widgets que solo existen con el permiso del modo lidar. Se filtran del catálogo y no se
 * dibujan sin él; si a alguien le quitan el permiso teniendo el widget puesto, su caja se
 * queda guardada (por si se lo devuelven) pero no se pinta nada.
 */
export const TARJETAS_SOLO_LIDAR: readonly string[] = ['mapa'];

/**
 * El contador no es un widget mas del catalogo: es una plantilla. Cada vez que se anade desde
 * el cajon nace un ejemplar nuevo con su propia metrica, su sitio y su tamano, asi que se
 * pueden tener los que se quieran contando cosas distintas. Los ejemplares viven en la lista
 * de visibles como cualquier otra tarjeta.
 */
export const PLANTILLA_CONTADOR = {
  texto: 'Contador',
  Icono: Hash,
  caja: { x: 0, y: 6, w: 5, h: 3 },
  min: { w: 3, h: 2 },
} as const;

const PREFIJO_CONTADOR = 'contador-';
export const esContador = (id: IdTarjeta) => id.startsWith(PREFIJO_CONTADOR);

/** Lo que define a una tarjeta del tablero, sea del catalogo o un contador instanciado. */
export const infoTarjeta = (id: IdTarjeta) =>
  esContador(id) ? PLANTILLA_CONTADOR : (TARJETAS_PANEL.find((t) => t.id === id) ?? PLANTILLA_CONTADOR);

/** Presets del diálogo de edición de un widget: columnas y filas, acotados por su mínimo. */
export const ANCHOS = [
  { valor: 8, texto: 'Tercio' },
  { valor: 12, texto: 'Mitad' },
  { valor: 24, texto: 'Completo' },
] as const;
export const ALTOS = [
  { valor: 3, texto: 'Bajo' },
  { valor: 4, texto: 'Medio' },
  { valor: 6, texto: 'Alto' },
] as const;

/**
 * Paletas del radar: con qué criterio se colorean los tres sensores. Se elige al editar el
 * widget porque depende de para qué se mire: `estado` responde "¿hay peligro?" (rojo/ámbar/
 * verde en los tres sectores por igual), `sensor` responde "¿cuál de los tres lo ve?" (un tono
 * por sensor) y `contraste` es `estado` subido de intensidad, para pantallas malas o proyector.
 */
export const TEMAS_RADAR = [
  { valor: 'estado', texto: 'Estado' },
  { valor: 'sensor', texto: 'Sensor' },
  { valor: 'contraste', texto: 'Contraste' },
] as const;
export type TemaRadar = (typeof TEMAS_RADAR)[number]['valor'];

/**
 * Modo del widget de barras de distancia: `sensores` son las 3 barras en vivo, una por sensor
 * ultrasónico (fijo a 3: son los sensores que hay). `historial` es una sola, con sus últimas
 * N lecturas en el tiempo.
 */
export const MODOS_BARRAS = [
  { valor: 'sensores', texto: 'En vivo' },
  { valor: 'historial', texto: 'Historial' },
] as const;
export type ModoBarras = (typeof MODOS_BARRAS)[number]['valor'];
/** Cuántas barras a la vez en el modo historial. */
export const BARRAS_N = [
  { valor: 5, texto: '5' },
  { valor: 10, texto: '10' },
  { valor: 20, texto: '20' },
] as const;
export interface ConfigBarras {
  modo: ModoBarras;
  sensor: Sensor;
  n: number;
}
export const BARRAS_POR_DEFECTO: ConfigBarras = { modo: 'sensores', sensor: 'central', n: 10 };

/**
 * Un id del catálogo, o el de un contador instanciado, que no se puede escribir como literal.
 * `infoTarjeta` resuelve cualquiera de los dos.
 */
export type IdTarjeta = (typeof TARJETAS_PANEL)[number]['id'] | (string & {});
interface Caja {
  x: number;
  y: number;
  w: number;
  h: number;
}

// v3: desaparecen los widgets de mapa y de evasión (la base ya no guarda pose ni eventos),
// así que la disposición guardada apuntaba a tarjetas que no existen. Las dos claves suben de
// versión a la vez: se empieza de cero en vez de arrastrar una grilla con huecos.
const CLAVE = 'panel-tarjetas-v3';
const CLAVE_CAJAS = 'panel-disposicion-v4';
const CLAVE_RADAR = 'panel-radar-tema';
const CLAVE_METRICAS = 'panel-contadores';
const CLAVE_ALCANCES = 'panel-motor-alcance';
const CLAVE_BARRAS = 'panel-barras-distancia';
const TODAS = TARJETAS_PANEL.map((t) => t.id) as IdTarjeta[];
/** Ids que se pueden restaurar de localStorage: los del catálogo y los contadores. */
const conocido = (id: unknown): id is IdTarjeta =>
  typeof id === 'string' && (TODAS.includes(id) || esContador(id));
/**
 * Lo que ve quien entra por primera vez: las seis tarjetas del catálogo base. Los motores,
 * las distancias por sensor y los contadores existen en el cajón, pero juntos no caben en el
 * tablero, así que cada cual añade los que quiera. Quien ya tenía preferencias guardadas no
 * nota nada: `leerVisibles` descarta los ids que no estén en su lista.
 */
export const POR_DEFECTO_VISIBLES = TODAS.slice(0, 6);
const POR_DEFECTO = (id: IdTarjeta): Caja => infoTarjeta(id).caja;

/**
 * Los `leer*` validan un valor ya parseado, venga de localStorage o del servidor: la misma
 * criba vale para los dos, y así una preferencia vieja o manipulada no rompe el tablero.
 */
function objeto(crudo: unknown): Record<string, unknown> {
  return crudo && typeof crudo === 'object' && !Array.isArray(crudo) ? (crudo as Record<string, unknown>) : {};
}

/** Lee y parsea una clave de localStorage. Un valor ausente o corrupto no existe. */
function deLS(clave: string): unknown {
  try {
    const v = localStorage.getItem(clave);
    return v === null ? undefined : (JSON.parse(v) as unknown);
  } catch {
    return undefined;
  }
}

/** Ignora ids desconocidos: si una tarjeta desaparece del código, la preferencia no rompe. */
function leerVisibles(crudo: unknown): IdTarjeta[] {
  if (!Array.isArray(crudo)) return POR_DEFECTO_VISIBLES;
  // Orden del catálogo para las fijas y detrás los contadores, como se crearon.
  return [...TODAS.filter((id) => crudo.includes(id)), ...crudo.filter(esContador)] as IdTarjeta[];
}

/** Igual con las cajas, y además descarta las mal formadas: una preferencia vieja no rompe. */
function leerCajas(crudo: unknown): Partial<Record<IdTarjeta, Caja>> {
  const cajas: Partial<Record<IdTarjeta, Caja>> = {};
  for (const [id, valor] of Object.entries(objeto(crudo))) {
    const c = valor as Partial<Caja> | undefined;
    if (!c || !conocido(id)) continue;
    const nums = [c.x, c.y, c.w, c.h];
    if (nums.every((n) => typeof n === 'number' && Number.isFinite(n) && n >= 0)) cajas[id] = c as Caja;
  }
  return cajas;
}

/** Igual que el resto: un valor desconocido (versión vieja, usuario curioso) cae al de fábrica. */
function leerTemaRadar(crudo: unknown): TemaRadar {
  return TEMAS_RADAR.some((t) => t.valor === crudo) ? (crudo as TemaRadar) : 'estado';
}

/** Igual: una métrica que ya no exista en el catálogo cae en la primera (lo hace `metrica`). */
function leerMetricas(crudo: unknown): Record<string, IdMetrica> {
  return Object.fromEntries(
    Object.entries(objeto(crudo))
      .filter(([id]) => esContador(id))
      .map(([id, m]) => [id, metrica(m as IdMetrica).valor]),
  );
}

/** Ventana de los widgets de actividad del motor, por id. Lo que no esté aquí va "en vivo". */
function leerAlcances(crudo: unknown): Record<string, Alcance> {
  return Object.fromEntries(Object.entries(objeto(crudo)).filter(([, a]) => esAlcance(a))) as Record<string, Alcance>;
}

/** Igual: una config mal formada (versión vieja, localStorage tocado a mano) cae a la de fábrica. */
function leerBarras(crudo: unknown): Record<string, ConfigBarras> {
  const validas: Record<string, ConfigBarras> = {};
  for (const [id, valor] of Object.entries(objeto(crudo))) {
    const c = valor as Partial<ConfigBarras> | undefined;
    if (c && SENSORES.includes(c.sensor as Sensor) && typeof c.n === 'number' && c.n > 0) {
      const modo = MODOS_BARRAS.some((m) => m.valor === c.modo) ? (c.modo as ModoBarras) : 'sensores';
      validas[id] = { modo, sensor: c.sensor as Sensor, n: c.n };
    }
  }
  return validas;
}

interface ValorPanel {
  visibles: IdTarjeta[];
  ve: (id: IdTarjeta) => boolean;
  alternar: (id: IdTarjeta) => void;
  /** Vuelve al juego de tarjetas de fábrica, sin tocar la disposición. */
  restablecer: () => void;
  /** Grilla de las tarjetas visibles, lista para react-grid-layout. */
  layout: Layout;
  guardarLayout: (l: Layout) => void;
  restablecerDisposicion: () => void;
  /** Cambia el tamaño de una tarjeta desde el diálogo de edición, respetando su mínimo. */
  fijarTamano: (id: IdTarjeta, w: number, h: number) => void;
  /** Hay posiciones guardadas distintas de las de fábrica. */
  disposicionTocada: boolean;
  /** Paleta del radar. La lee el propio radar, también el de /mapa: es una sola preferencia. */
  temaRadar: TemaRadar;
  fijarTemaRadar: (t: TemaRadar) => void;
  /** Qué cuenta cada contador del tablero, por su id. */
  metricas: Record<string, IdMetrica>;
  fijarMetrica: (id: IdTarjeta, m: IdMetrica) => void;
  /** Pone un contador nuevo en el tablero y devuelve su id, para abrir su diálogo. */
  anadirContador: () => IdTarjeta;
  /** Ventana de cada widget de motor: en vivo, hoy o total. */
  alcances: Record<string, Alcance>;
  fijarAlcance: (id: IdTarjeta, a: Alcance) => void;
  /** Sensor y cantidad de barras de cada widget de barras de distancia, por id. */
  barras: Record<string, ConfigBarras>;
  fijarBarras: (id: IdTarjeta, c: ConfigBarras) => void;
}

const Contexto = createContext<ValorPanel>({
  visibles: TODAS,
  ve: () => true,
  alternar: () => {},
  restablecer: () => {},
  layout: [],
  guardarLayout: () => {},
  restablecerDisposicion: () => {},
  fijarTamano: () => {},
  disposicionTocada: false,
  temaRadar: 'estado',
  fijarTemaRadar: () => {},
  metricas: {},
  fijarMetrica: () => {},
  anadirContador: () => '',
  alcances: {},
  fijarAlcance: () => {},
  barras: {},
  fijarBarras: () => {},
});
export const usePanelTarjetas = () => useContext(Contexto);

export function ProveedorPanelTarjetas({ children }: { children: ReactNode }) {
  const [visibles, setVisibles] = useState<IdTarjeta[]>(() => leerVisibles(deLS(CLAVE)));
  const [cajas, setCajas] = useState<Partial<Record<IdTarjeta, Caja>>>(() => leerCajas(deLS(CLAVE_CAJAS)));
  // El tema del radar se guarda como cadena pelada, no como JSON: se lee tal cual.
  const [temaRadar, setTemaRadar] = useState<TemaRadar>(() => leerTemaRadar(localStorage.getItem(CLAVE_RADAR)));
  const [metricas, setMetricas] = useState<Record<string, IdMetrica>>(() => leerMetricas(deLS(CLAVE_METRICAS)));
  const [alcances, setAlcances] = useState<Record<string, Alcance>>(() => leerAlcances(deLS(CLAVE_ALCANCES)));
  const [barras, setBarras] = useState<Record<string, ConfigBarras>>(() => leerBarras(deLS(CLAVE_BARRAS)));

  useEffect(() => {
    try {
      localStorage.setItem(CLAVE, JSON.stringify(visibles));
      localStorage.setItem(CLAVE_CAJAS, JSON.stringify(cajas));
      localStorage.setItem(CLAVE_RADAR, temaRadar);
      localStorage.setItem(CLAVE_METRICAS, JSON.stringify(metricas));
      localStorage.setItem(CLAVE_ALCANCES, JSON.stringify(alcances));
      localStorage.setItem(CLAVE_BARRAS, JSON.stringify(barras));
    } catch {
      /* navegación privada: la preferencia solo dura la sesión */
    }
  }, [visibles, cajas, temaRadar, metricas, alcances, barras]);

  /**
   * Todo el panel en una sola preferencia de cuenta: mover una tarjeta y cambiar la métrica de
   * un contador son el mismo tipo de cambio y viajan juntos, en vez de seis claves que podrían
   * llegar desparejadas y dejar un contador sin su caja.
   */
  const serializado = useMemo(
    () => JSON.stringify({ visibles, cajas, temaRadar, metricas, alcances, barras }),
    [visibles, cajas, temaRadar, metricas, alcances, barras],
  );
  usePrefRemota('panel', serializado, (crudo) => {
    let p: unknown;
    try {
      p = JSON.parse(crudo);
    } catch {
      return; // preferencia ilegible: se queda la de este navegador
    }
    const { visibles: v, cajas: c, temaRadar: tr, metricas: m, alcances: a, barras: b } = objeto(p);
    setVisibles(leerVisibles(v));
    setCajas(leerCajas(c));
    setTemaRadar(leerTemaRadar(tr));
    setMetricas(leerMetricas(m));
    setAlcances(leerAlcances(a));
    setBarras(leerBarras(b));
  });

  const alternar = useCallback((id: IdTarjeta) => {
    setVisibles((xs) =>
      xs.includes(id)
        ? xs.filter((x) => x !== id)
        : [...TODAS.filter((t) => t === id || xs.includes(t)), ...xs.filter(esContador)],
    );
    // Quitar un contador se lleva su métrica: no deja basura en localStorage al cabo de meses.
    if (esContador(id)) setMetricas(({ [id]: _, ...resto }) => resto);
  }, []);

  /**
   * Contador nuevo. Estrena la primera métrica que no esté ya en el tablero: añadir tres
   * seguidos da tres números distintos, no el mismo tres veces.
   */
  const anadirContador = useCallback(() => {
    const id = `${PREFIJO_CONTADOR}${Date.now().toString(36)}`;
    setVisibles((xs) => [...xs, id]);
    setMetricas((prev) => {
      const usadas = Object.values(prev);
      return { ...prev, [id]: (METRICAS.find((m) => !usadas.includes(m.valor)) ?? METRICAS[0]).valor };
    });
    return id;
  }, []);
  const restablecer = useCallback(() => {
    setVisibles(POR_DEFECTO_VISIBLES);
    setMetricas({}); // los contadores se van con ellos: no dejan su métrica huérfana detrás
  }, []);
  const fijarMetrica = useCallback((id: IdTarjeta, m: IdMetrica) => setMetricas((prev) => ({ ...prev, [id]: m })), []);
  const fijarAlcance = useCallback((id: IdTarjeta, a: Alcance) => setAlcances((prev) => ({ ...prev, [id]: a })), []);
  const fijarBarras = useCallback((id: IdTarjeta, c: ConfigBarras) => setBarras((prev) => ({ ...prev, [id]: c })), []);
  const restablecerDisposicion = useCallback(() => setCajas({}), []);

  const fijarTamano = useCallback((id: IdTarjeta, w: number, h: number) => {
    const { min } = infoTarjeta(id); // también para los contadores, que no están en el catálogo
    setCajas((prev) => {
      const c = prev[id] ?? POR_DEFECTO(id);
      const ancho = Math.min(COLUMNAS, Math.max(min.w, w));
      const alto = Math.max(min.h, h);
      return {
        ...prev,
        [id]: { x: Math.min(c.x, COLUMNAS - ancho), y: c.y, w: ancho, h: alto },
      };
    });
  }, []);

  const layout = useMemo<Layout>(
    () =>
      visibles.map((id) => {
        const info = infoTarjeta(id);
        return { i: id, ...(cajas[id] ?? info.caja), minW: info.min.w, minH: info.min.h };
      }),
    [visibles, cajas],
  );

  // react-grid-layout avisa también al montar y al compactar; devolver el mismo objeto
  // cuando nada cambió corta el ciclo render → onLayoutChange → render.
  const guardarLayout = useCallback((l: Layout) => {
    setCajas((prev) => {
      let cambio = false;
      const sig = { ...prev };
      for (const { i, x, y, w, h } of l) {
        const p = prev[i as IdTarjeta] ?? POR_DEFECTO(i as IdTarjeta);
        if (p && p.x === x && p.y === y && p.w === w && p.h === h) continue;
        sig[i as IdTarjeta] = { x, y, w, h };
        cambio = true;
      }
      return cambio ? sig : prev;
    });
  }, []);

  return (
    <Contexto.Provider
      value={{
        visibles,
        ve: (id) => visibles.includes(id),
        alternar,
        restablecer,
        layout,
        guardarLayout,
        restablecerDisposicion,
        fijarTamano,
        disposicionTocada: Object.keys(cajas).length > 0,
        temaRadar,
        fijarTemaRadar: setTemaRadar,
        metricas,
        fijarMetrica,
        anadirContador,
        alcances,
        fijarAlcance,
        barras,
        fijarBarras,
      }}
    >
      {children}
    </Contexto.Provider>
  );
}
