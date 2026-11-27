import { Link } from 'react-router-dom';

// Lo que dice esta página tiene que ser verdad en el código: si cambia lo que se guarda
// (apps/api/db/schema.sql), lo que se guarda en el navegador o los terceros, se cambia aquí.
const ACTUALIZADA = '27 de noviembre de 2026';

export function Privacidad() {
  return (
    <main className="mx-auto max-w-2xl px-6 py-10 text-[15px] leading-relaxed [&_h2]:mt-8 [&_h2]:mb-2 [&_h2]:text-[18px] [&_h2]:font-semibold [&_li]:mt-1 [&_ul]:list-disc [&_ul]:pl-5">
      <Link to="/" className="text-[14px] font-medium text-acento">
        ← Volver
      </Link>
      <h1 className="mt-4 text-[26px] font-bold">Política de privacidad</h1>
      <p className="mt-1 text-[14px] text-tinta-suave">Última actualización: {ACTUALIZADA}</p>

      <p className="mt-6">
        Este panel sirve para ver en tiempo real qué miden y qué hacen tus robots. Aquí se explica qué datos
        guardamos, para qué y cómo puedes borrarlos. No vendemos ni cedemos tus datos a nadie, y no usamos
        publicidad, analítica ni rastreadores.
      </p>

      <h2>Qué datos guardamos</h2>
      <ul>
        <li>
          <strong>Tu cuenta:</strong> nombre, correo, rol y fecha de alta. La contraseña no se guarda: solo su
          hash bcrypt, que no se puede revertir.
        </li>
        <li>
          <strong>Tus preferencias:</strong> cómo tienes organizado el panel (tarjetas, tema).
        </li>
        <li>
          <strong>Tus robots:</strong> identificador, nombre, ubicación (el texto que escribas), versión de
          firmware, su configuración (velocidad y posición de sus sensores), si está en línea y cuándo se conectó por última vez. Su clave de conexión se guarda como hash
          y cifrada con AES-256-GCM, para poder volver a enseñártela.
        </li>
        <li>
          <strong>Telemetría:</strong> la distancia que mide cada sensor, la potencia de cada rueda y la batería,
          con la hora de cada lectura, agrupadas en sesiones. No hay cámara ni micrófono: el robot solo mide
          distancias.
        </li>
        <li>
          <strong>Mapas (si tienes el modo lidar activado):</strong> la forma y medidas de las habitaciones que
          dibujes, sus puertas y el mapa de obstáculos que va levantando el robot. Esto describe la planta de tu
          casa, así que lo tratamos como dato privado: solo lo ves tú y el administrador.
        </li>
      </ul>
      <p className="mt-2">
        No guardamos tu dirección IP ni un registro de tu navegación.
      </p>

      <h2>Para qué los usamos</h2>
      <p>
        Solo para que el servicio funcione: iniciar sesión, mostrarte tus robots en vivo, el historial y los mapas,
        y que el robot pueda limpiar sin salirse de la habitación. No los usamos para perfiles, publicidad ni
        entrenar modelos de terceros.
      </p>

      <h2>Qué se guarda en tu navegador</h2>
      <p>No usamos cookies. Sí usamos el almacenamiento local del navegador para:</p>
      <ul>
        <li>
          El token de sesión (caduca a las 12 horas). Si marcas «Recordarme», va en <code>localStorage</code>; si
          no, en <code>sessionStorage</code> y se borra al cerrar la pestaña. Al cerrar sesión se elimina.
        </li>
        <li>El robot que tienes seleccionado y tus preferencias de visualización.</li>
      </ul>

      <h2>Terceros</h2>
      <p>
        La tipografía se descarga de Google Fonts, así que tu navegador se conecta a los servidores de Google, que
        ven tu IP. Ningún otro servicio externo recibe datos tuyos ni de tus robots.
      </p>

      <h2>Quién puede verlos</h2>
      <p>
        Tú ves tus robots y sus datos. El administrador del servicio puede verlos para dar soporte y gestionar las
        cuentas. Nadie más.
      </p>

      <h2>Seguridad</h2>
      <ul>
        <li>Los robots se conectan por MQTT con TLS, cada uno con su propia clave.</li>
        <li>Cada robot solo puede publicar en sus propios canales; no puede leer ni escribir los de otro.</li>
        <li>Las contraseñas y las claves de los robots se guardan con hash.</li>
      </ul>

      <h2>Cuánto tiempo los guardamos</h2>
      <p>
        Mientras tengas la cuenta. El historial de telemetría no se borra solo: se borra cuando lo pides, o al
        eliminar el robot o la cuenta.
      </p>

      <h2>Tus derechos</h2>
      <p>Puedes pedir en cualquier momento:</p>
      <ul>
        <li>Ver o corregir tus datos (el nombre y la contraseña los puedes cambiar tú en tu perfil).</li>
        <li>Borrar tu historial de telemetría sin borrar la cuenta.</li>
        <li>
          Borrar la cuenta. Lo puedes hacer tú desde tu perfil («Eliminar cuenta»), con tu contraseña. Se eliminan
          al momento tus robots, sesiones, lecturas, habitaciones y mapas, y se revocan las claves de tus robots.
        </li>
      </ul>
      <p className="mt-2">Para lo demás, escribe al administrador del servicio.</p>

      <h2>Cambios</h2>
      <p>
        Si cambiamos lo que se guarda o cómo se usa, actualizaremos esta página y su fecha antes de que el cambio
        entre en vigor.
      </p>
    </main>
  );
}
