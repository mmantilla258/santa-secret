# Secret Santa 2026

Aplicación web para organizar un intercambio de regalos ("amigo secreto") entre **8 familiares**.
El usuario (Miguel) está aprendiendo: explica los cambios en español, en pasos cortos, y pide
confirmación antes de decisiones que no se puedan deshacer.

## Stack y restricciones

- **Frontend:** HTML + CSS + JavaScript vanilla. Todo vive en un solo `index.html` mientras sea manejable.
  Si crece demasiado, se puede separar en `styles.css` y `app.js`, pero **sin frameworks, sin npm y sin paso de build**.
- **Hosting:** GitHub Pages (sitio estático, repositorio público). No hay servidor propio.
- **Correo:** EmailJS (SDK v4 por CDN: `@emailjs/browser@4`), plan gratuito. Todo lo secreto (PIN, sorteo) va por correo.
- **WhatsApp:** solo un botón "Compartir por WhatsApp" con un enlace `wa.me` que comparte la URL de la página.
  Sin API de Meta ni tokens (decidido 2026-11-02: no hay opción automática gratis sin servidor).
- **Base de datos:** Firebase (Firestore), proyecto `santa-secret-2026-45ed4`, plan Spark. SDK modular por CDN
  fijado en `12.19.0` (`https://www.gstatic.com/firebasejs/12.19.0/firebase-*.js`) con `<script type="module">`.
  - Datos: `deseos/{nombre}` = `{ opciones: [{ texto, link, precio }], combos: [{ opciones: [índices] }], actualizado }`
    (máx. 10 opciones y 20 combos; los documentos viejos `{ deseo }` se leen como "Opción 1")
    · `correos/{nombre}` = `{ correo, creado }` (solo se crea una vez)
    · `config/sorteo` = `{ realizado, fecha }`.
  - Las reglas viven en `firestore.rules` (copia en el repo); Miguel las pega a mano en la consola de Firebase.
    Si se cambian, recordarle que las vuelva a publicar.
- Idioma: comentarios del código en **español**. La página tiene selector de idioma (banderas arriba a la izquierda):
  **español, inglés y neerlandés**. Todo texto visible va en el diccionario `TEXTOS` (claves `es`/`en`/`nl`) y se usa
  con `data-i18n="clave"` en el HTML o `t("clave")` / `mostrarEstado("clave", …)` en el script: al agregar un texto,
  traducirlo a los tres. Los correos (plantillas de EmailJS) siguen solo en español.
- Debe verse bien en celular (la mayoría de familiares entrará desde el teléfono).

## Seguridad (obligatorio)

- **Nunca** poner secretos en el código: el repositorio es público. Solo pueden ir en el frontend
  valores diseñados para ser públicos: la Public Key de EmailJS y el objeto `firebaseConfig`.
- Una versión antigua tenía un token de Meta/WhatsApp en texto plano. Ya se abandonó WhatsApp;
  si aparece algún token de Meta en el código o el historial, avisar a Miguel para que lo revoque.
- Hoy el PIN se genera y valida **en el navegador** (`pinActual`), así que cualquiera puede verlo
  con F12. Es aceptable solo como primera barrera. La protección real de los datos debe venir de
  las **reglas de seguridad de Firestore**, nunca de ocultar cosas en el JavaScript.
- Los correos de los familiares ya **no** están en el código: cada uno registra el suyo la primera vez que entra
  (se guarda en `correos/{nombre}` solo después de validar el PIN). Solo el del organizador está fijo en `CORREOS_FIJOS`.
  Con la Opción B, cualquiera que conozca el nombre exacto podría leer ese correo.

## Flujo actual (autenticación por PIN, ya implementado)

1. El usuario elige su nombre en `#participanteSelect` (opciones generadas desde `PARTICIPANTES`).
   Si aún no tiene correo guardado, aparece `#zonaRegistro` para escribirlo (solo la primera vez).
2. "Enviarme el código" genera un PIN de 4 dígitos y lo envía por EmailJS a su correo.
3. Reglas de tiempo (no cambiarlas sin preguntar):
   - El PIN vale **5 minutos** desde el último envío.
   - Botón "Reenviar código" con **cooldown de 60 s**.
   - A los **8 minutos** del primer envío se genera un PIN completamente nuevo.
   - El PIN queda ligado al usuario: el selector se bloquea; "No soy yo / cambiar nombre" reinicia todo.
   - Un PIN validado no se puede reutilizar.
4. Con el PIN correcto se muestra `#zonaRegalo` (deseo) y, para el organizador, `#panelOrganizador`.
5. **Sesión recordada:** al validar el PIN se guarda en `localStorage` (`sesionSecretSanta`) por **7 días**
   (`SESION_DIAS`), para no gastar un correo de EmailJS en cada visita. "Cerrar sesión" (`#btnSalir`) la borra.

## Vista previa al compartir

Etiquetas `og:*` en el `<head>` con `vista-previa.jpg` (1200×630, foto completa centrada con fondo desenfocado,
debe pesar < 300 KB para WhatsApp). Si se cambia la foto, regenerar esa imagen y también `family-800.webp` y
`family-1200.webp` (versiones livianas que usa la página; `family.jpeg` queda de respaldo). WhatsApp guarda la vista
previa la primera vez que ve el enlace: conviene tenerla lista antes de compartirlo.

## EmailJS

Constantes al inicio del `<script>`: `EMAILJS_PUBLIC_KEY`, `EMAILJS_SERVICE_ID`, `EMAILJS_TEMPLATE_ID`
y (por agregar) `EMAILJS_TEMPLATE_SORTEO`. El plan gratuito tiene pocas plantillas: no crear más de estas dos.

| Plantilla | Variables (deben coincidir exactamente con `{{...}}` en EmailJS) |
|---|---|
| PIN (`EMAILJS_TEMPLATE_ID`) | `to_email`, `to_name`, `pin`, `minutos` |
| Sorteo (`EMAILJS_TEMPLATE_SORTEO`) | `to_email`, `to_name`, `amigo`, `deseo`, `presupuesto`, `fecha_entrega` |

`deseo` llega como HTML (opciones con precio/link y combos, armado por `deseoParaCorreo` con el texto escapado):
en la plantilla debe ir con **tres llaves** `{{{deseo}}}` para que se vean los saltos de línea y los links.

**Desde el 27-nov-2026 la plantilla del sorteo (`template_6p3w9ov`) se reutiliza para el aviso diario del chat**,
con variables `to_email`, `to_name`, `enlace`. Si algún día se repitiera el sorteo, habría que restaurar su texto.

## Aviso diario del chat (GitHub Actions)

- `.github/workflows/avisos-chat.yml` corre `scripts/avisos_chat.py` todos los días cerca de las **10:00 a. m. de Colombia**
  (cron `37 14 * * *` = 9:37 a. m.; se evita la hora en punto porque GitHub la retrasa mucho o la salta) hasta el 21 de diciembre. Se puede lanzar a mano
  (Actions → Run workflow) en modo **prueba** (un solo correo al organizador) o **real**.
- Avisa por correo a quien tenga mensajes sin leer (según `estado/{lado}.leidoHasta`) más nuevos que su último aviso
  (`avisos/{nombre}.ultimo`, colección sin reglas para la página). Funciona en los dos sentidos sin revelar al Santa.
- Usa tres **Secrets** del repositorio: `FIREBASE_SERVICE_ACCOUNT` (JSON de la cuenta de servicio: acceso total,
  nunca al repositorio), `EMAILJS_PRIVATE_KEY` y `PAREJAS_CHAT` (copia de `privado/parejas-chat.json`).
  Requiere en EmailJS "Allow EmailJS API for non-browser applications" activado (pero NO "Use Private Key").
- **Los registros de Actions son públicos:** el script nunca imprime nombres, correos ni parejas.

Siempre manejar el error de `emailjs.send` y mostrarlo en pantalla; nunca mostrar "enviado ✅" si falló.

## Hoja de ruta (en este orden)

1. ✅ Autenticación por PIN con EmailJS.
2. ✅ **Decisión tomada (2026-11-02): Opción B** — se mantiene el PIN de EmailJS para el acceso.
   Miguel prioriza lo más fácil y gratis sobre la seguridad máxima. Consecuencia aceptada: Firestore no
   sabe quién es quién, así que alguien con conocimientos técnicos podría leer asignaciones ajenas.
   (Descartada la Opción A —Firebase Authentication— entre otras cosas porque el plan Spark solo
   permite 5 correos de enlace al día.)
   - EmailJS gratuito **no permite restringir dominios**: la lista de dominios queda vacía y solo se
     mantiene desactivada la opción "Allow EmailJS API for non-browser applications".
3. ✅ Conectar Firebase (proyecto, `firebaseConfig`, Firestore en modo producción con reglas propias).
4. ✅ Cada usuario guarda su **deseo de regalo** como **opciones** (texto + mini pestañas 🔗 Link y 💲 Precio, botón
   "＋ Agregar otra opción") y, opcionalmente, **combos**: marca ☑ varias opciones, ve la suma contra el presupuesto
   (aviso si se pasa, pero deja guardar) y la guarda como "Combo N". Editable mientras el plazo esté abierto.
   El correo del sorteo lleva todas las opciones y, si hay, los combos.
   - **Fecha del sorteo: domingo 8 de noviembre de 2026, 8:00 a. m. hora de Colombia** (`FECHA_SORTEO` en
     `index.html`, `timestamp.value(1794142800000)` en `firestore.rules`, y textos del HTML: cambiar los tres juntos).
     Desde esa hora ya no se pueden editar deseos. La página muestra una cuenta regresiva.
   - No hay servidor: el sorteo no se ejecuta solo; Miguel lo lanza desde la página a esa hora.
   - Presupuesto **$250.000 COP** y entrega el **24 de diciembre** (`PRESUPUESTO` y `FECHA_ENTREGA` en `index.html`).
   - **Participantes** (`PARTICIPANTES`): Alejandro, Luddy Laguado, Ismael Moncada, Miguel Angel, Blanca,
     Estefania, Bart, Angelica. El nombre es el ID en Firestore: cambiarlo deja huérfanos sus datos.
   - El participante 1 (correo `mmantilla258@gmail.com`, el organizador) aparece como **Alejandro** (`ORGANIZADOR`).
5. ✅ **Sorteo** (implementado; panel del organizador visible solo para `ORGANIZADOR`):
   - Antes de `FECHA_SORTEO` es **modo prueba**: repetible, no escribe en Firebase, no exige los 8 correos y envía
     **solo a alias del Gmail del organizador** (`correoDePrueba`), con `to_name` "PRUEBA - …". Nunca a la familia.
   - Desde esa hora es real: escribe `config/sorteo = { realizado: true, fecha }` **antes de enviar** (las reglas solo
     lo permiten desde la fecha). Si Firebase falla al leer o al marcar, se detiene sin enviar ningún correo.
   - El panel muestra cuántos correos y deseos faltan (`cargarEstadoPanel`). Con correos fallidos, el botón del sorteo
     se bloquea hasta "Reintentar", y cerrar la página pide confirmación.
   - Con `config/sorteo.realizado`, la página dice "Revisa tu correo". Tras la fecha, el deseo queda de solo lectura.
   - Las asignaciones **no se guardan** en Firestore: solo viajan en los correos (8 envíos por sorteo).
   - `PAREJAS_EXCLUIDAS` (ambos sentidos): Alejandro no puede dar ni recibir de Luddy Laguado, Ismael Moncada,
     Miguel Angel ni Blanca.
   - El sorteo no se hace si alguien aún no registró su correo (muestra quiénes faltan).
   Requisitos originales:
   - Permutación aleatoria donde nadie se saca a sí mismo (derangement). Usar Fisher-Yates con
     `crypto.getRandomValues` y reintentar hasta cumplir las restricciones.
   - Soportar una lista opcional de parejas excluidas (por ejemplo, esposos que no se regalan entre sí).
   - Preferir un ciclo único (A→B→C→…→A) para que nadie quede en un par cerrado, si las exclusiones lo permiten.
   - Solo el organizador puede ejecutarlo, una sola vez (o con confirmación explícita para repetir).
   - **El organizador no debe ver los resultados en pantalla:** el sorteo guarda las asignaciones y
     envía a cada participante su correo con la plantilla de sorteo, sin mostrar nada en la UI ni en `console.log`.
6. ✅ **Chat secreto** (después del sorteo, hasta el **20 de diciembre de 2026, 11:59 p. m.**; luego solo lectura):
   - Botón flotante 💬 abajo a la derecha → panel con dos pestañas: "🎁 Mi amigo secreto" (yo soy anónimo y veo sus
     deseos) y "🎅 Mi Santa" (no sé quién es). Mensajes en vivo (`onSnapshot`), globo de no leídos (`localStorage`).
   - **Acceso real con Firebase**: inicio de sesión **anónimo** (Authentication → Anónimo) + **código de chat** personal.
     `miembros/{uid}` = `{ nombre, codigo, creado }` solo se crea si el código corresponde al nombre.
   - **Doble paso:** el chat usa siempre el nombre de la **sesión de la página** (PIN por correo); no tiene selector
     propio. Sin sesión en la página, el chat queda bloqueado; si la sesión de chat del celular es de otra persona,
     se cierra (`sincronizarChat`) y se pide el código de quien entró. El código de otro nombre lo rechaza Firebase.
   - Mensajes en `chats/{receptor}/mensajes` = `{ de: "santa" | "amigo", texto, fecha }`: el chat va a nombre de quien
     RECIBE y nunca guarda el nombre del Santa. Las reglas solo dejan leer/escribir al que regala y al que recibe.
   - La página descubre "a quién le regalo" probando qué chat ajeno deja leer Firebase (`descubrirAmigo`).
   - **Chulitos:** `chats/{receptor}/estado/{santa|amigo}` = `{ leidoHasta }`. En mis mensajes: 🕓 enviándose,
     ✓✓ gris llegó, ✓✓ azul la otra persona abrió esa conversación después. Cada lado solo marca el suyo.
   - **Avisos con la página abierta:** "(2) Secret Santa 2026" en la pestaña y notificación del navegador si la
     persona la activa (🔔). Con la página cerrada no hay avisos desde la página.
   - **Los códigos y las parejas reales viven solo en `privado/`** (ignorado por Git): `privado/firestore.rules` es la
     versión que se publica en Firebase y `privado/codigos-chat.txt` la lista para repartir por WhatsApp.
     El `firestore.rules` del repositorio los tiene tapados (`CODIGO_PRIVADO` / `PRIVADO`). Nunca subir `privado/`.
7. Ya no aplica la vista "a quién le regalo" aparte: el chat la cubre.

## Cómo trabajar en este proyecto

- Antes de cambios grandes (Firebase, sorteo, reglas), presentar un plan breve y esperar aprobación.
- Cambios pequeños e incrementales; después de cada uno, decir exactamente cómo probarlo en el navegador.
- Para probar en local: abrir `index.html` con un servidor simple (por ejemplo `python -m http.server` o la
  extensión Live Server de VS Code), no con doble clic, porque los módulos ES de Firebase no cargan con `file://`.
- Miguel no tiene Node.js: para probar en local usar `python -m http.server 8000` y abrir `http://localhost:8000`.
- No hacer `git push` sin que Miguel lo pida; GitHub Pages publica automáticamente lo que se sube.
- Mantener los textos de la interfaz cálidos y navideños (🎅🎁), pero sin exagerar.
