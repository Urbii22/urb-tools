# URB-Tools 2.0: requisitos y funcionalidades

**Documento de trabajo compartido · 30/12/2026**  
Reúne las decisiones del autor y las propuestas revisadas con Claude y ChatGPT. Describe el producto deseado. El apartado «Lo que ya existe» detalla la base declarada del proyecto. Las pantallas, cifras y órdenes nuevas son ejemplos de diseño hasta que se prueben en Kali.

## Antes de trabajar en URB-Tools

**URB-Tools 1.0 es la versión existente al inicio de la práctica del máster de Ciberseguridad de EVOLVE.** El autor ya había desarrollado los entornos GOD, RED y BLUE, el panel principal, las sesiones, los layouts y los comandos recogidos en «Lo que ya existe». La práctica consiste en evolucionar esa base hacia la 2.0. La memoria y la demostración deben distinguir qué se reutilizó, qué se modificó y qué se creó durante la práctica.

Estas son pautas de trabajo del proyecto para el autor y cualquier asistente que intervenga. Los requisitos académicos y las autorizaciones pendientes se confirman con el profesor.

### Al empezar cada sesión

1. Lee este bloque, el alcance de la 2.0, las instrucciones del repositorio, el apartado de la herramienta y el último relevo en `docs/RELEVO.md`, si existe. Revisa la rama, los cambios locales y los commits recientes antes de editar. Respeta el trabajo de otros colaboradores.
2. **Al iniciar la práctica**, identifica la revisión de Git que corresponde a la 1.0 y registra su hash en el relevo. Si existe una etiqueta de versión, comprueba a qué revisión apunta. Si la referencia es dudosa, déjala pendiente de confirmar. En sesiones posteriores conserva esa referencia aunque avance la rama principal.
3. Acota la tarea en una frase y define cómo comprobarás el resultado. Comprueba qué resuelve ya la 1.0 antes de añadir código. Mantén las convenciones del proyecto y la compatibilidad con los comandos, configuraciones y datos existentes. Documenta cualquier incompatibilidad prevista y cómo migrar.

### Cómo dejar un historial útil

Trabaja en una rama por pieza y separa los cambios por propósito. Cada commit debe poder revisarse por sí mismo. Incluye las pruebas y la documentación directamente relacionadas. Evita mezclar una funcionalidad con cambios de formato o refactorizaciones ajenas.

Respeta la convención del repositorio. Si aún no existe, usa `tipo(ámbito): resumen` en español, con tipos como `feat`, `fix`, `test`, `docs` o `refactor`. Explica en el cuerpo qué problema había, qué decisión tomaste y cómo la comprobaste. Indica los límites o las pruebas pendientes cuando los haya. Ajusta el detalle al tamaño del cambio.

**Ejemplo de mensaje para una corrección hipotética**

```text
fix(blue): distinguir eventos sin revisar de tráfico legítimo

VULCANO contaba como falsas alarmas las alertas sobre eventos
sin clasificar. El cálculo ahora usa solo tráfico legítimo confirmado.

Pruebas: caso mixto con las tres etiquetas y caso sin muestra legítima.
Pendiente: comprobar la presentación del resultado en Kali.
```

### Antes de integrar o ceder el trabajo

- Revisa el diff y los archivos preparados para el commit. Excluye secretos, datos personales, capturas sensibles y ficheros temporales.
- Prueba el caso normal, un fallo relevante y el comportamiento previo que pueda verse afectado. Registra el comando, el entorno y el resultado real. Distingue entre código escrito, pruebas superadas y verificación en Kali.
- Actualiza la ayuda, el manual y la web cuando cambie el uso visible. Para la memoria, relaciona cada aportación con la revisión de Git, la evidencia y la diferencia respecto a la 1.0. Identifica la asistencia de IA y la revisión realizada por el autor.
- Completa la «Guía de relevo» del final. Si algo queda a medias, deja constancia del último estado comprobado y del siguiente paso. No presentes una propuesta ni una salida de ejemplo como funcionalidad entregada.

## Qué queremos construir

URB-Tools es una terminal de trabajo para quien quiere dedicar menos tiempo a recordar sintaxis, ordenar resultados y recuperar el contexto de una investigación. Parte de una base que ya tiene tres entornos, sesiones, dashboard y layouts. La 2.0 debe aprovechar esa base y conservar los comandos que ya usa la gente.

La prueba del máster sirve para enseñar el producto. Su utilidad se mide el día después, cuando alguien abre la terminal con sus propios datos y resuelve una tarea sin preparar una simulación.

| Si alguien llega con… | Debería poder… | Lo que se lleva |
|---|---|---|
| Una tarea que hizo hace semanas | Buscar cómo la hizo con MÍMIR o consultar el manual con ODÍN | La orden editable, la carpeta y el contexto |
| Una auditoría autorizada a medias | Retomar en ARIADNA lo documentado, incluidos los pasos manuales | Un mapa con fuentes, anotaciones y asuntos pendientes |
| Un PCAP y registros de un incidente | Ordenarlos en JANO, volver a la evidencia y contrastar una regla en VULCANO | Una cronología justificable y una regla evaluada |

**Criterio de diseño.** Encapsular una tarea tiene sentido cuando ahorra trabajo y deja visible qué ha ocurrido. Cada función debe indicar qué datos utilizó, qué resultado obtuvo y qué quedó sin comprobar. El usuario elige entre nombre descriptivo, nombre mitológico y abreviatura. Las tres formas llaman a la misma función y comparten permisos, ayuda y pruebas.

## Alcance de la 2.0

- **Entra en la 2.0:** AQUILES, ARIADNA, JANO, VULCANO, ODÍN, MÍMIR, TÁRTARO (aislamiento compartido), el aspecto con la identidad de cada civilización, los ajustes de IA y el vínculo RED-BLUE.
- **Añadido por el autor el 30 de diciembre de 2026:** `urb demo`, que comprueba cada herramienta con datos inventados y deja probarla. Cada herramienta nueva trae la suya.
- **Todo lo demás va a la 2.1**, incluidos los extras de RED y cualquier idea nueva. Se apunta en su lista y no se programa.
- **Se puede cambiar la 2.0 solo para** corregir un fallo, quitar algo o resolver algo que impida usarla de verdad.
- **Agentes:** si una tarea pide algo fuera de este alcance, parad y preguntad.

**Uso real primero.** Cada herramienta tiene que servir sola y con datos que no ha generado URB: un PCAP o unos logs que te dan, una máquina de HTB o TryHackMe, una auditoría con permiso. El ciclo AQUILES → JANO → VULCANO es la demostración, no el objetivo, y nada puede depender de él.

**Datos de terceros:** solo con permiso y en un equipo autorizado para ello. Un caso o laboratorio marcado como `sensible` nunca sale a la nube, tampoco con ODÍN.

**Nombres:** RED usa mitología griega, BLUE romana y GOD nórdica.

**Regla común.** Las funciones de terminal, el manual, el historial y el análisis de datos deben seguir disponibles sin IA. Las capacidades que necesitan un modelo o un motor externo indican ese requisito antes de usarse. Si falta, URB muestra qué queda disponible. Ninguna integración obliga a contratar una API.

**Cómo leer las prioridades.** Lo imprescindible define la entrega de cada herramienta. Lo deseable se incorpora si hay margen y supera las pruebas. Las decisiones pendientes no autorizan a un agente a ampliar el alcance. Las fechas son orientativas y el trabajo puede continuar después del máster.

## Resumen

| Entorno | Núcleo (2.0) | Extras (2.1) |
|---|---|---|
| RED | **AQUILES** (ejercicios activos de laboratorio), **ARIADNA** (lleva la campaña) | ARGOS, TEMIS, PANDORA, ODISEO |
| BLUE | **JANO** (forense de red y logs), **VULCANO** (forja la regla) | COLISEO |
| GOD | **ODÍN** (asistente: explica y cambia), **MÍMIR** (la memoria de tu terminal) | BIFROST |
| Compartido | **TÁRTARO** (sesiones aisladas en contenedor, con perfiles de red) | MicroVM para TÁRTARO |

## Nombres y formas de llamarlas

Cada herramienta tiene su nombre mitológico y se puede llamar de tres maneras. Todas abren lo mismo.

| Herramienta | En pantalla | Por lo que hace | Por su nombre | Corto |
|---|---|---|---|---|
| AQUILES | AQUILES · Ataque | `urb red attack` | `urb aquiles` | `urb aqu` |
| ARIADNA | ARIADNA · Campaña | `urb red campaign` | `urb ariadna` | `urb ari` |
| JANO | JANO · Forense | `urb blue timeline` | `urb jano` | `urb jan` |
| VULCANO | VULCANO · Reglas | `urb blue rules` | `urb vulcano` | `urb vul` |
| ODÍN | ODÍN · Asistente | `urb god ask` | `urb odin` | `urb odi` |
| MÍMIR | MÍMIR · Memoria | `urb god recall` | `urb mimir` | `urb mim` |

- **Corto:** valen las tres primeras letras o más, mientras no haya duda. Si encajan varias, URB las enseña y no abre ninguna.
- **Con entorno también:** `urb red aquiles` funciona igual que `urb aquiles`.
- **Lo que ya existe manda:** un nombre nuevo nunca tapa un comando actual, como `mon` o `ws`.
- **Sin tildes ni mayúsculas obligatorias:** `odín`, `ODIN` y `odin` son lo mismo.
- **En pantalla, siempre el nombre y lo que hace.** Nunca el nombre solo.

**Dentro de URB sobra el `urb`.** Se amplía lo que ya hace `godmode/zsh/.zshrc` con `findings`, `recon` o `events`:

| Dónde estás | Qué puedes escribir sin `urb` |
|---|---|
| En cualquiera de los tres entornos | Los nombres y sus cortos: `aquiles`, `aqu`, `jano`, `odin`… |
| Solo en su entorno | Las formas por lo que hacen: `attack` en RED, `timeline` en BLUE, `ask` en GOD |
| Fuera de URB, en scripts y en tests | Nada: siempre `urb …` |

- Los argumentos son los mismos: `ariadna F-003` equivale a `urb ariadna F-003`.
- **Si el nombre ya existe en tu Kali,** no se pisa: URB avisa y queda la forma con `urb`, como ahora.
- **`odin` se registra con `noglob`,** porque en zsh una pregunta acabada en `?` da error si no.

Más reglas:

- **Un solo archivo con todos los nombres.** De ahí salen la ayuda, el autocompletado con Tab, la paleta y el manual.
- **Tests y scripts** usan siempre la forma por lo que hace.

## Cómo encajan sin duplicar funciones

| Herramienta | De qué se ocupa | Qué deja en manos de otra |
|---|---|---|
| ODÍN | Explicar el manual y los ajustes vigentes, resolver consultas y proponer cambios revisables | MÍMIR conserva el historial |
| MÍMIR | Recuperar comandos, notas y tareas propias | ODÍN explica cómo utilizar una función |
| ARIADNA | Mantener el mapa y la procedencia de la información de una auditoría | AQUILES conserva las sesiones del laboratorio |
| AQUILES | Gestionar ejercicios activos en un laboratorio privado autorizado | JANO reconstruye la evidencia y VULCANO evalúa la detección |
| JANO | Relacionar hechos, fuentes y tiempos | VULCANO mantiene las reglas y sus versiones |
| VULCANO | Probar reglas y mostrar su rendimiento | JANO conserva el contexto de cada evento |
| TÁRTARO | Aplicar el aislamiento y el perfil de red elegidos, y controlar las entradas y salidas | Cada herramienta interpreta sus propios datos |

### Qué significa permitir la comunicación

1. **Independiente por defecto.** Un caso de BLUE puede empezar con archivos externos. No necesita un laboratorio de RED ni una conversación con ODÍN.
2. **Vínculo explícito.** El usuario selecciona el origen, el destino, los datos y el permiso. Consultar una referencia, copiar una evidencia y modificar el original son permisos distintos. La herramienta propietaria valida los cambios.
3. **Procedencia visible.** Una referencia incluye entorno, laboratorio o espacio de trabajo e identificador. Si dos proyectos tienen un `F-003`, URB pide elegir. Una coincidencia de nombre nunca concede acceso.
4. **Revocación.** Desvincular corta consultas futuras y excluye el contexto anterior de nuevas consultas a ODÍN. URB identifica las copias ya exportadas. La revocación no las borra ni recupera información ya compartida.
5. **Aislamiento.** Un vínculo no permite atravesar TÁRTARO. Solo pasan los archivos autorizados. El historial personal y las credenciales quedan fuera de los vínculos. La marca `sensible` acompaña a cada copia.

**Ejemplo de uso.** Un analista abre un PCAP en BLUE, selecciona un evento en JANO y prueba una regla en VULCANO. Más tarde vincula una evidencia de RED en modo lectura. Al retirar ese permiso, BLUE conserva su PCAP y su regla. La referencia externa aparece como inaccesible y no se sustituye por otra de igual nombre.

## Interfaz: todo en la terminal

Nada de web. Cada herramienta tiene su TUI con el tema de su entorno, y además un modo texto para usarla en scripts.

| Tipo de pantalla | Herramientas | Con qué |
|---|---|---|
| Menús, listas cortas y confirmaciones | AQUILES, ARIADNA, ODÍN, MÍMIR | El motor actual en Bash (`lib/ui.sh`) |
| Miles de filas, filtros y paneles | JANO, VULCANO | Python 3 con `curses`, de la biblioteca estándar |

Reglas comunes:
- Mismos colores (`godmode/themes/*.theme`) y mismas teclas: `↑↓` mover, `Enter` abrir, `/` filtrar, `?` ayuda, `q` salir.
- Que se use a partir de 80×24. Con menos ancho se ocultan paneles, no se rompe.
- La terminal siempre queda restaurada al salir, también con Ctrl+C.
- **Limpiar caracteres de control** de logs y PCAP antes de pintarlos: un atacante puede meter secuencias que alteren tu terminal.

## Personalización visual

**Regla:** el aspecto se puede cambiar casi entero. Las funciones son las que son: ningún ajuste visual cambia lo que hace una herramienta.

| Qué | Opciones |
|---|---|
| Colores | Tema propio, uno común o uno distinto para RED, BLUE y GOD |
| Bordes | Finos, dobles, redondeados, gruesos, ASCII o sin bordes |
| Logo y cabecera | Tu propio arte ASCII, degradado, tamaño u oculto |
| Prompt | Qué trozos salen, en qué orden y con qué separadores |
| HUD | Qué datos muestra, en qué orden, arriba o abajo |
| Paneles | Cuáles se ven, su posición y su tamaño |
| Tablas | Columnas visibles, orden y ancho |
| Símbolos | Marcador de selección, viñetas, barras y gráficos |
| Densidad | Compacta, normal o amplia |
| Animaciones | Cuáles, velocidad o ninguna |

Todo en un solo fichero por tema, separado de los de URB para que una actualización no lo pise:

```
~/.config/urb-tools/themes/mio.theme

base=red              # parte de un tema y cambia solo lo que quieras
primary=203
border=rounded        # thin | double | rounded | heavy | ascii | none
density=compact
marker=▸
hud=lab,target,vpn,time
prompt=env,lab,path,git
```

**Cómo se cambia:** `urb theme edit` abre un editor en la terminal con vista previa en directo; al salir, guarda o descarta. También se lo puedes pedir a ODÍN, o editar el fichero a mano, copiarlo y compartirlo.

**Para que funcione en todas las herramientas:**
- Ninguna pantalla lleva colores ni bordes fijos en el código: los pide al tema.
- El motor en Bash y las pantallas en Python leen el mismo fichero.
- Los estados (error, aviso, correcto) llevan símbolo además de color, para que se entiendan con cualquier tema.
- Si un valor está mal o el tema no cabe en la ventana, se usa el de fábrica y se avisa.

**En la 2.0:** colores, bordes, logo, símbolos y densidad, con vista previa. **En la 2.1:** HUD, prompt, paneles y columnas a medida.

## Resaltado: distinguir comandos de texto

Se basa en `zsh-syntax-highlighting`, que Kali suele traer. URB solo le pone los colores del tema, desde `godmode/zsh/.zshrc`. Si no está instalado, todo sigue igual, sin colores.

**Al escribir**

| Qué | Cómo se ve |
|---|---|
| Herramientas y comandos de URB | Color del entorno, en negrita |
| Comandos normales (`nmap`, `ls`) | Color secundario |
| Comando que no existe | Rojo, antes de pulsar Intro |
| Opciones (`-sV`) | Atenuado |
| Referencias (`F-003`, `S-002`, `C-001`) | Color propio, el mismo en todas las pantallas |
| Texto entre comillas y la pregunta a ODÍN | Color de texto normal |

**En lo que URB escribe** (ayuda, manual, avisos y respuestas de ODÍN): los comandos van siempre con el mismo estilo, en su propia línea y con `❯` delante, para reconocerlos y copiarlos.

- El color nunca es la única pista: también hay negrita, `❯` o línea aparte.
- La salida de otros programas no se toca.
- Se cambia en el tema, como el resto del aspecto.

## Identidad de cada civilización

Cada entorno lleva detalles de la suya, solo en el marco: nunca en tablas, hallazgos ni registros.

**Ampliado por el autor el 31 de diciembre de 2026:** la identidad gana protagonismo y pasa a ser opcional. Hay dos estilos, **mítico** (de serie) y **sobrio** (sin adornos, emblemas ni escenas), para todo URB o por entorno: `urb theme style mitico|sobrio [--en red|blue|god]`. El mítico añade una escena de entrada, una portada con emblema (casco corintio, templo o los dos cuervos de Odín) y el signo de cada herramienta. Los nombres de las herramientas no cambian, porque también son los comandos.

| Entorno | Adorno | Nombre en su alfabeto | Animación de entrada |
|---|---|---|---|
| RED, Grecia | Greca `╔╗╚╝╔╗╚╝` | `ΑΧΙΛΛΕΥΣ` | La greca avanza desde los lados, se cierra y aparece el logo |
| BLUE, Roma | Columnas `╥╥╥╥` | `IANVS` | Suben las columnas, se apoya el frontón y sale el logo dentro |
| GOD, nórdicos | Trenzado `╱╲╱╲` | `ᚢᚱᛒ` (URB en runas) | Las runas aparecen y se transforman en URB |

- **Cabecera:** una sola línea de adorno. También un marcador de selección propio por entorno.
- **Animación:** en `godmode/animations/fx.sh`. Menos de un segundo, se salta con cualquier tecla y mantiene las comprobaciones reales de debajo.
- **Salida:** la misma al revés y más corta.
- **Se puede apagar:** `urb theme style sobrio`, o `ornament=greek | roman | norse | none` en el tema.
- **Runas:** comprobar que se ven en QTerminal; si no, solo trenzado. Usar únicamente ᚢ, ᚱ y ᛒ, y evitar las que usan grupos extremistas, como ᛟ o ᛋ repetida.
- **Datos siempre normales:** `S-004`, nunca `S-IV`.

## Ajustes de IA: un proveedor por servicio

En **Settings → IA** (o `odin ajustes`) se elige si ODÍN usa IA, con qué motor y hasta dónde llega. Es la única herramienta que la usa: ARIADNA, JANO y VULCANO van con reglas fijas, y AQUILES y TÁRTARO tienen sus propios ajustes.

```
┌ ODÍN · IA ────────────────────────────────────────────────────┐
│▸Nivel            Consulta · lee y contesta                    │
│ Motor            API de Claude                      ● listo   │
│ Modelo           claude-haiku-5-5                             │
│ Clave            en el llavero del sistema                    │
│ Probar           una pregunta corta, con su tiempo            │
│ Permisos         2 autorizados                                │
└───────────────────────────────────────────────────────────────┘
```

#### Niveles (acordados el 1 de enero de 2027)

| Nivel | Qué hace | Quién ejecuta |
|---|---|---|
| **Apagada** (de fábrica) | Buscador del manual | Nadie |
| **Consulta** (al activar la IA) | Lee el manual, el laboratorio o caso activo, la salida del último comando y los IDs que nombres. Contesta y propone comandos | Tú: deja el comando escrito |
| **Acción** | Además propone pasos. Ves cada comando, lo aceptas o no, URB lo ejecuta en tu carpeta y ODÍN sigue con el resultado. También cambia ajustes con vista previa | URB, uno por confirmación |
| **Autónomo** | Sin confirmar cada paso | Más adelante y solo dentro de TÁRTARO |

El modelo no ejecuta nada en ningún nivel: devuelve texto y URB decide qué hace con él.

#### Motores

| Motor | Requisito | Dónde van los datos |
|---|---|---|
| `claude-api` | Clave de la API de Claude. Se paga por uso | Anthropic |
| `deepseek` | Clave de la API de DeepSeek. Se paga por uso | DeepSeek |
| `claude` | Claude Code instalado y con tu sesión iniciada | Anthropic |
| `codex` | Codex CLI instalado y con tu sesión iniciada | OpenAI |
| `local` | Ollama, en Kali o en el PC anfitrión | No salen de tus equipos |

**Separación de proveedores.** Los ajustes de ODÍN son para el asistente de URB. No se transfieren credenciales, conversaciones ni autorizaciones a ARTEX. La compatibilidad de cada integración externa se verifica por separado.

- **Sin saltos ocultos:** si el proveedor local falla, URB avisa y ofrece alternativas. Nunca pasa solo de local a la nube.
- **Siempre visible:** cada respuesta indica el motor y el modelo que la ha dado, el tiempo y los tokens.
- **Sin claves en `urb.conf`:** Claude Code y Codex usan la sesión de su propio CLI. Las de las API van en el llavero del sistema (`secret-tool`) o en `ANTHROPIC_API_KEY` y `DEEPSEEK_API_KEY`.
- **Probar:** `p` lanza una pregunta corta y dice si responde y cuánto tarda.

```
AI_LEVEL="apagada"      # apagada | consulta | accion
AI_ENGINE=""            # claude-api | deepseek | claude | codex | local
AI_MODEL_CLAUDE_API="claude-haiku-5-5"
AI_MODEL_DEEPSEEK="deepseek-flash"
AI_MODEL_CLAUDE="sonnet"   # o haiku, que gasta menos
AI_MODEL_CODEX="gpt-6-luna"
AI_LOCAL_URL="http://127.0.0.1:11434"
AI_LOCAL_MODEL=""
```

### La primera vez

`odin ajustes` enseña los motores y cuáles están listos en ese equipo. Se elige una vez. Sin nada instalado ni configurado, `odin` funciona como buscador.

### Con `codex` o `claude`

- URB llama al programa oficial sin abrir su interfaz (`codex exec`, `claude -p`), recoge la respuesta y lo cierra. La siguiente pregunta reanuda el mismo hilo.
- **Sin manos:** Codex en solo lectura y Claude sin herramientas, siempre desde una carpeta vacía. La respuesta llega con un formato fijo que URB comprueba. Hay que medir si `--output-schema` rompe la caché de Codex; si lo hace, el formato se pide en el texto.
- **Modelo pequeño por defecto,** para gastar poco límite del plan.
- **Cada usuario instala el programa y entra con su cuenta.** URB no pide, lee ni guarda credenciales, ni instala nada sin preguntar.
- **Antes de distribuir una integración**, verificar compatibilidad y condiciones vigentes del proveedor. Los ejemplos de CLI se deben probar con las versiones instaladas.

### Con una API en ODÍN

El usuario elige proveedor y modelo, revisa el destino y autoriza el envío. La clave se obtiene de un gestor de secretos o del entorno y nunca aparece en temas, historial, registros ni ficheros compartidos. Indicar que puede haber coste por uso. Si falla la autenticación o se agota la cuota, explicar el fallo y conservar la búsqueda local en el manual.

### Con un modelo local

El modelo puede ejecutarse dentro de Kali o en el PC anfitrión con GPU. En el segundo caso, ODÍN indica que los datos cruzan el límite de la máquina virtual y comprueba que ese destino está autorizado para el caso.

```
KALI (virtual)                         PC ANFITRIÓN
odin → URB busca y recorta datos  ──►  Ollama + GPU
     ◄── respuesta, comprobada    ───
```

- **ODÍN no es un proceso residente.** Arranca al preguntar y termina al responder. Ni ODÍN ni el modelo se quedan ocupando memoria en Kali.
- **URB recorta antes de preguntar:** solo las secciones del manual que encajan, el resumen del laboratorio y las últimas preguntas. Nunca un PCAP, un log completo ni todos los hallazgos.
- **Una pregunta a la vez,** con tiempo máximo y `Ctrl+C` para cancelar.
- **El modelo se descarga solo** tras unos minutos sin uso, para devolver la memoria de la gráfica. Los minutos se eligen en ajustes.
- **Si el anfitrión no responde,** ODÍN funciona como buscador del manual y lo dice.
- **Red:** Ollama no pide contraseña. Solo debe poder entrar la IP de Kali, por la red entre Kali y el anfitrión, y nunca las máquinas del laboratorio.
- **Quien no tenga gráfica** puede usar un modelo muy pequeño dentro de Kali, `claude` o `codex`, o solo el buscador.

## Lo que ya existe

| Zona | Comandos | Para qué |
|---|---|---|
| RED | `lab`, `target`, `recon`, `scans`, `services` | Laboratorio, objetivo, escaneos e inventario de servicios |
| RED | `findings`, `notes`, `report` | Hallazgos con evidencias, notas e informe |
| BLUE | `ingest`, `events`, `detect`, `alerts`, `cases` | Importar logs, detectar fallos de acceso y gestionar casos |
| GOD | `god`, `sessions`, `ws`, `layout`, `palette` | Terminal con HUD, sesiones, paneles, notas y tareas |
| Base | `scan`, `network`, `monitor`, `logs`, `ctf`, `serve` | Nmap, red, recursos, logs, carpetas de laboratorio y servidor local |

---

# Núcleo

## TÁRTARO · Aislamiento compartido · `urb tartaro`

TÁRTARO abre una sesión desechable para probar un script, revisar archivos o trabajar con una copia de los datos de un caso. RED, BLUE y GOD pueden solicitarla. Cada herramienta conserva su función y TÁRTARO solo controla el entorno, los permisos, la red y la salida de datos. Funciona sin IA.

**Estado: programado y probado en Kali el 02/01/2027, salvo el perfil AQUILES, que llegará con esa herramienta.** El uso está en el [manual](COMMANDS.md#tártaro--una-sesión-de-usar-y-tirar). Lo que se ha comprobado y lo que falta, al final del apartado.

### Qué cambia respecto a la primera propuesta

| Antes | Ahora | Motivo |
|---|---|---|
| Contenedor Docker | Contenedor con Podman sin root | No necesita un servicio permanente con permisos de administrador. Un fallo compromete menos. |
| MicroVM en la 2.0 | MicroVM en la 2.1 | La Kali de desarrollo ya es una máquina virtual y hoy no parece ofrecer la virtualización anidada que necesita KVM. |
| Sin red, o red de laboratorio | Cinco perfiles de red | Permite probar modelos y practicar en el laboratorio sin abrir toda la red. |

### Para qué sirve en cada entorno

| Entorno | Tarea | Perfil habitual | Adónde puede ir el resultado |
|---|---|---|---|
| BLUE | Abrir una evidencia dudosa sin exponer el resto del equipo | Cerrado | A un caso, con `cases evidence` o `ingest` |
| RED | Ejecutar un script o una PoC descargada sin que vea tus archivos | Cerrado o Laboratorio | A `evidence/` del laboratorio elegido |
| RED | Un ejercicio de AQUILES con un modelo | AQUILES | A la sesión de AQUILES |
| GOD | Una terminal desechable para probar algo | Cerrado o Internet | A la carpeta que elija el usuario |

**Para qué no sirve.** Un contenedor comparte el kernel con Kali, así que reduce el riesgo pero no lo elimina. No es un lugar para ejecutar malware real. Para eso hace falta una máquina virtual aparte, con instantánea y sin red ni carpetas compartidas. URB lo avisa antes de abrir la sesión.

### Perfiles de red

El aislamiento de archivos, permisos y recursos es igual en todos los perfiles. Solo cambia con qué puede conectar la sesión.

| Perfil | Con qué puede conectar | Qué queda bloqueado | Uso |
|---|---|---|---|
| **Cerrado** (por defecto) | Nada | Toda la red | Archivos y scripts dudosos |
| **Modelo** | Solo el intermediario de URB, que habla con el modelo elegido | Toda la red | Probar prompts, respuestas y scripts que consultan un modelo |
| **Laboratorio** | Las IP y los puertos autorizados | Internet, DNS, Kali, el anfitrión y el resto de la red local | Lanzar herramientas contra tu máquina víctima |
| **AQUILES** | El intermediario del modelo y los destinos autorizados del laboratorio | Lo mismo que en Laboratorio | Que el modelo proponga y se actúe en el laboratorio |
| **Internet** | Internet | Kali, el anfitrión y las redes privadas | Descargar dependencias, sin datos de casos |

- **Perfiles fijos.** El usuario elige uno y, en Laboratorio y AQUILES, escribe los destinos. No hay editor de reglas libres en la 2.0.
- **Lo que no está permitido se bloquea,** tanto en IPv4 como en IPv6. Los destinos se indican por IP, no por nombre.
- **El perfil no cambia con la sesión abierta.** Para ampliar permisos se cierra y se abre otra. Así una sesión que ha visto datos no gana una salida nueva.
- **Internet pide confirmación en cada sesión** y no admite archivos de casos ni de laboratorios. Lo descargado se exporta, se revisa y entra como archivo en otra sesión con un perfil más cerrado.
- **Elegir un perfil no autoriza un ataque.** El alcance y las confirmaciones los fija la herramienta que abre la sesión.

#### El filtro va fuera del contenedor

Si las reglas estuvieran dentro, el programa aislado o el propio modelo podrían intentar cambiarlas. Por eso se aplican desde fuera y el contenedor no recibe permisos para administrar la red (`NET_ADMIN`).

- **Cerrado y Modelo** usan `--network none`: no hay red que filtrar.
- **Laboratorio, AQUILES e Internet** necesitan una red propia de la sesión con reglas aplicadas antes de ejecutar la tarea. No se tocan las reglas del firewall de Kali. Con Podman sin root, `podman unshare nsenter` entra en la red del contenedor y carga ahí unas reglas de `nft`. El contenedor solo ejecuta `sleep` hasta que están puestas.
- **Una red `--internal` no basta como única barrera.** Hay que comprobar también qué servicios de Kali y del anfitrión siguen accesibles.

### El intermediario del modelo

En los perfiles Modelo y AQUILES, el contenedor no conecta con el proveedor. Entrega la pregunta a un proceso de URB que está fuera, y este devuelve solo la respuesta. La propuesta es un socket propio de la sesión, para no abrir la red.

```
CONTENEDOR                 KALI                        MODELO
programa ──► socket ──►  intermediario de URB  ──►  Ollama o proveedor
         ◄── texto  ───  permisos y límites    ◄──  elegido
```

- **Las claves no entran.** El contenedor no ve credenciales ni la sesión de `claude` o `codex`.
- **Solo preguntar y responder.** Ollama no pide contraseña y su API también permite gestionar modelos. El intermediario no expone esas funciones.
- **Un modelo por sesión.** Se elige al abrir. Si falla, se avisa. Nunca se cambia de local a la nube.
- **Con topes** de número de peticiones, tamaño y tiempo, para evitar bucles y gastos inesperados.
- **La nube es una salida de datos.** Todo lo que vea el contenedor puede acabar en una pregunta. URB lo avisa y pide permiso. Con datos marcados como `sensible` solo se admite el modelo local.
- **La respuesta es un dato, no una orden.** El intermediario no ejecuta nada.
- **Se registran** la hora, el proveedor, el modelo, el tamaño y el resultado de cada petición, sin guardar su contenido.

### AQUILES dentro de TÁRTARO

- **TÁRTARO limita dónde puede actuar. AQUILES decide qué se hace.** Las confirmaciones de cada modalidad y los límites de la 2.0 se mantienen.
- **Comprobación previa.** Antes de empezar, la sesión debe llegar al objetivo autorizado y no llegar a un destino de control. Si una de las dos pruebas falla, no empieza.
- **Parada.** Al agotar el tiempo o pulsar parar se detiene el contenedor completo, con todos sus procesos.
- **Sin dependencia obligada.** TÁRTARO funciona sin AQUILES, y las sesiones guardadas de AQUILES se consultan sin TÁRTARO.
- **Límites que hay que probar.** Algunos escaneos de `nmap` necesitan `NET_RAW`, que no se concede por defecto. Se empieza por escaneos de conexión (`-sT`). Una reverse shell necesita un puerto de entrada, que se autorizaría uno a uno. También hay que comprobar con qué IP aparece la sesión en la captura y en los logs.

### Qué puede entrar y salir

- **Entrada.** Solo copias de los archivos seleccionados, en modo de solo lectura. Sin acceso al directorio personal, las credenciales, las bases de datos de URB ni el socket de Podman o Docker. Se rechazan los enlaces simbólicos y los archivos especiales.
- **Ejecución.** Usuario sin privilegios, sin capacidades del sistema y sin poder ganarlas (`no-new-privileges`). El sistema del contenedor es de solo lectura y solo se escribe en espacios temporales con tamaño máximo.
- **Salida.** La carpeta de resultados también tiene tamaño máximo. Al terminar, el usuario ve la lista y elige qué exporta y a qué caso. Solo salen archivos normales, sin permiso de ejecución y sin sobrescribir nada. Los enlaces se rechazan.
- **Procedencia.** Cada exportación guarda su hash SHA-256, la sesión, el perfil y el destino. El módulo receptor valida los archivos antes de importarlos. La marca `sensible` se conserva.
- **Requisito en BLUE.** `ingest` y `cases evidence` deben rechazar los enlaces simbólicos antes de conectarlos con TÁRTARO.
- **Cierre.** Al salir, cancelar o agotar el tiempo, se detiene la sesión y se elimina su espacio temporal. Si la limpieza falla, URB lo avisa y señala los recursos pendientes. El registro conserva el identificador, el perfil, las horas, el estado y las exportaciones autorizadas, sin guardar el contenido de los archivos.

### Límites por defecto

Valores iniciales para probar. Se ajustan en la configuración y se muestran antes de abrir.

| Recurso | Propuesta |
|---|---|
| Memoria | 512 MB, sin intercambio adicional |
| CPU | 1 núcleo |
| Procesos | 128 |
| Tiempo | 15 minutos |
| Espacio temporal | 256 MB |
| Resultados | 100 MB |

Los espacios temporales en memoria pueden contar para el límite de RAM. Hay que comprobar que las cifras funcionan juntas.

### Cómo se usa

```
┌ TÁRTARO · Aislamiento ────────────────────────────────────────┐
│ Perfil       Laboratorio                                      │
│ Entrada      escaner.py (copia, solo lectura)                 │
│ Red          10.10.10.5 · puertos 80 y 443                    │
│ Límites      512 MB · 1 CPU · 15 min · salida 100 MB          │
├───────────────────────────────────────────────────────────────┤
│ ✓ no ve tus archivos            ✓ límites aplicados           │
│ ✓ llega a 10.10.10.5            ✓ no llega a otros destinos   │
├───────────────────────────────────────────────────────────────┤
│ Enter abrir · e editar · q cancelar                           │
└───────────────────────────────────────────────────────────────┘
```

Las marcas salen de comprobaciones hechas en ese momento, en un contenedor con la misma configuración. No se muestran por el hecho de haberla solicitado.

| Orden propuesta | Qué hace |
|---|---|
| `urb tartaro check` | Dice qué perfiles se pueden usar y cómo arreglar lo que falta |
| `urb tartaro open [--profile P] [ARCHIVO…]` | Abre una terminal aislada |
| `urb tartaro run [--profile P] [--in ARCHIVO] -- ORDEN` | Ejecuta una orden y termina |
| `urb tartaro list` | Enseña las sesiones y su estado |
| `urb tartaro export SESIÓN` | Revisa y exporta los resultados antes de cerrarla |
| `urb tartaro clean` | Borra solo los restos creados por TÁRTARO |

- **Perfiles en la orden:** `closed`, `model`, `lab`, `aquiles` e `internet`. En `lab` y `aquiles` se añade `--allow IP:PUERTO` por cada destino.
- **Desde cada entorno:** RED, BLUE y GOD abren el mismo código con el perfil y el destino ya propuestos. El HUD muestra el perfil mientras la sesión está abierta.
- **Nombre corto:** `tar` ya es un programa del sistema y no se pisa. Dentro de URB se usa `tartaro`.

### Si falta aislamiento

Si no puede aplicar el perfil o alguno de sus límites, TÁRTARO explica qué falta y cancela el inicio. Nunca pasa a un perfil más abierto, quita un límite ni ejecuta la tarea directamente en Kali. El resto de URB sigue disponible.

- **Requisitos:** Podman sin root, cgroup v2 para los límites de recursos y una imagen base ya descargada.
- **Imagen:** versión fijada por su hash. Se descarga o se construye solo cuando el usuario lo pide, nunca al abrir una sesión.
- **Instalación:** Podman es opcional. `check` y `urb doctor` indican si falta, sin instalarlo.

### Notas para implementarlo

- Un único módulo compartido, `lib/tartaro*.py` con `modules/tartaro.sh`, como las demás herramientas. Se eligió Python para leer el tar de resultados sin extraerlo. RED, BLUE y GOD no repiten la lógica.
- Base del contenedor: `--rm`, `--read-only`, `--read-only-tmpfs=false`, `--cap-drop=all`, `--security-opt no-new-privileges`, `--pull=never`, usuario sin privilegios y límites de memoria, CPU, procesos y tiempo. Los espacios temporales se declaran aparte con su tamaño.
- `--read-only-tmpfs` se desactiva porque Podman añade por defecto espacios temporales propios, fuera de los límites que fija URB.
- Nunca se usan `--privileged`, `--network host` ni el directorio personal como volumen.
- Cada recurso lleva una etiqueta de URB y el identificador de su sesión, para que `clean` no toque contenedores ajenos.
- Los nombres de archivo y la salida del contenedor se neutralizan antes de mostrarlos en la terminal.

### Orden de trabajo

1. Rechazo de enlaces simbólicos en la importación de BLUE.
2. `check` y perfil Cerrado, con límites, cierre y limpieza.
3. Exportación revisada, menús y HUD en RED, BLUE y GOD.
4. Intermediario y perfil Modelo.
5. Perfil Laboratorio y, cuando exista AQUILES, el suyo.
6. Perfil Internet.

Cada paso se entrega y se prueba por separado. Un perfil que no supere sus pruebas no aparece como disponible.

### Qué se ha comprobado

Pruebas del 30/12/2026 en WSL con `bubblewrap` y `systemd-run`. **Comprueban los mecanismos del kernel. No prueban Podman ni la Kali de destino.**

| Comprobación | Resultado |
|---|---|
| Entrada de solo lectura y original intacto | Correcto |
| El directorio personal no es visible | Correcto |
| Sin red ni capacidades del sistema | Correcto |
| Límites de memoria, espacio temporal y tiempo | Correcto |
| Sesión nueva vacía y sin procesos tras interrumpir | Correcto |
| Carpeta de salida | Fallo de diseño detectado: no tenía tamaño máximo y admitía enlaces. De ahí los requisitos de salida. |

Pruebas del 02/01/2027 en la Kali de destino (VirtualBox), con Podman 5.8.10 sin root y datos inventados.

| Comprobación | Resultado |
|---|---|
| Original intacto, carpeta personal invisible, sin red ni privilegios | Correcto |
| Memoria, procesos, tiempo, `/tmp` y `/salida` | Correcto. Un archivo hueco de 5 TB se rechaza sin leerlo |
| Enlaces, tuberías y nombres con controles en la salida | Rechazados o neutralizados |
| Exportar sin pisar, con hash y procedencia | Correcto |
| Filtro: no llega a Kali, a otros destinos ni al DNS | Correcto. Si se quita a propósito, la sesión se cancela |
| Filtro: llega al destino autorizado | Correcto en la prueba del mecanismo, con un servidor público. **Falta con una máquina víctima** |
| Perfil Internet: sale y no llega a Kali | Correcto. **Falta comprobarlo contra otros equipos de la red local** |
| Intermediario del modelo | Correcto con un Ollama simulado. **Falta con un modelo real** |
| Cerrar la terminal o matar a URB | Correcto: se limpia o se avisa del resto, sin tocar contenedores ajenos |

Detalles que salieron al probar:

- El perfil seccomp de Podman deja crear espacios de usuario dentro. TÁRTARO usa uno más estricto.
- Podman copia en la sesión los dominios de búsqueda de Kali. Se quitan.
- Los archivos de la sesión pertenecen a un usuario que no es el tuyo, ni dentro ni fuera.

### Cómo comprobar que funciona

1. Abrir una sesión Cerrada con una copia de un registro de ejemplo. Comprobar que no puede modificar el original, leer un archivo ajeno a la sesión ni conectar con nada.
2. Generar dos informes, exportar uno a BLUE y cerrar. Verificar que solo se conserva el autorizado, que su hash coincide y que otra sesión empieza vacía.
3. Superar a propósito los límites de memoria, procesos, tiempo, espacio temporal y resultados. Verificar que se aplican y que Kali sigue respondiendo.
4. Dejar en la salida un enlace a un archivo privado. Verificar que se rechaza y que su contenido no se copia.
5. En Modelo, obtener una respuesta y comprobar que la red, las claves y la gestión de modelos no están accesibles. Con datos `sensible`, comprobar que se rechaza un proveedor en la nube.
6. En Laboratorio, llegar al puerto autorizado y no llegar a otro puerto, otra máquina, Kali, el anfitrión, DNS ni internet, en IPv4 e IPv6. Intentar cambiar las reglas desde dentro y verificar que no se puede.
7. En Internet, comprobar que no se llega a Kali, al anfitrión ni a las redes privadas, y que se rechazan archivos de casos.
8. Quitar un requisito, como la imagen o un límite de recursos. Verificar que aparece el motivo y que la tarea no se ejecuta en otro perfil ni en Kali.
9. Interrumpir una prueba y cerrar la terminal de golpe. Comprobar que URB libera los recursos o informa de cualquier resto pendiente, sin tocar contenedores ajenos.

Referencias técnicas: [opciones de `podman run`](https://docs.podman.io/en/latest/markdown/podman-run.1.html), [redes de Podman](https://docs.podman.io/en/latest/markdown/podman-network-create.1.html), [Podman sin root](https://github.com/containers/podman/blob/main/docs/tutorials/rootless_tutorial.md) y [API de Ollama](https://docs.ollama.com/api).

## RED

### AQUILES · `urb red aquiles`
**Intención del autor.** AQUILES es la parte activa de RED. El usuario quiere practicar en un laboratorio privado, comparar experiencias con distintas estrategias y modelos, y decidir cuándo quiere ayuda. Un importador de resultados por sí solo no cumpliría ese objetivo.

**Decisión de producto.** Se reutiliza ARTEX como motor externo en vez de construir otro desde cero. URB aporta una experiencia coherente con la terminal, límites visibles, control de la sesión y trazabilidad. El autor indica (1 de enero de 2027) que ARTEX está montado y comprobado en su equipo. Falta anotar aquí la versión, cómo se lanza y qué confirmaciones exige.

#### Una sola modalidad: autónoma

El usuario delega un ejercicio de laboratorio previamente delimitado y compara el resultado con otras sesiones. Conoce el alcance y las condiciones de parada, autoriza la sesión, ve su estado y puede detenerla. Cualquier cambio de alcance exige parar y volver a revisar la autorización.

**La modalidad guiada desaparece (1 de enero de 2027).** Trabajar por tu cuenta y pedir ayuda cuando te atascas es lo que hace ODÍN desde cualquier entorno: `odin estoy atascado, ¿por dónde sigo?`.

**Límites de la 2.0.** Solo laboratorios privados, aislados y expresamente autorizados. Se excluyen webs externas, terceros, producción y denegación de servicio. Una auditoría autorizada que permita documentar evidencias en ARIADNA no habilita AQUILES. Si no puede verificarse el aislamiento, la sesión activa queda bloqueada.

**Pendiente de validar.** Qué exige el motor y qué confirmaciones deben mantenerse. Si falta el motor, se indica el motivo y siguen disponibles las sesiones anteriores. No se presenta la consulta del historial como una ejecución completada.

#### Qué debe poder revisar el usuario al terminar


- **Sesiones y cobertura:** cada sesión queda registrada con sus acciones, su hora y su técnica MITRE. Después se cruza con lo que detecta VULCANO, y se pueden comparar dos sesiones.

  | | Sesión 1 | Sesión 2 |
  |---|---|---|
  | Acciones registradas | 24 | 24 |
  | Dejaron rastro en tráfico o logs | 21 | 23 |
  | Detectadas | 16 (67 %) | 22 (92 %) |
  | Falsos positivos con tráfico normal | 1 | 2 |

  Los falsos positivos van siempre al lado: ajustar una regla al ataque que repites sube la cobertura, pero no demuestra que la regla sea buena. Cifras de ejemplo.
- **Graba el tráfico:** al empezar una sesión arranca la captura y al acabar la para. Solo el tráfico con el objetivo, con tope de tamaño, y por la interfaz que lleva hasta él. Usa `dumpcap` sin ser root; si no hay permiso, lo dice y sigue sin PCAP.
- **Qué deja cada sesión:** una carpeta con `sesion.jsonl` (hora UTC, objetivo, técnica MITRE y resultado de cada acción), el PCAP y los logs del servidor si se pueden recoger.
- **Sesión normal:** el mismo registro navegando sin atacar. Sirve para medir los falsos positivos de VULCANO.
- **Comparación justa.** Identificar el escenario, los datos de referencia y el estado de la captura. Distinguir actividad registrada, observable y detectada. Si falta una fuente, indicar «sin datos» en las métricas afectadas. Una sesión interrumpida debe conservar ese estado.
- **Parada.** Límite de tiempo visible y parada manual disponible durante toda la sesión. Si se pierde el aislamiento, se detiene la sesión y se registra el motivo.

### ARIADNA · `urb red ariadna`
Es el mapa de la auditoría. Permite retomar el trabajo y distinguir observaciones, anotaciones y asuntos pendientes incluso sin AQUILES. Las funciones de laboratorio solo aparecen cuando están disponibles y autorizadas.

```
ARIADNA · dvwa · sesión 2                    3 caminos abiertos

 ● escaneo web          /login, /upload, /admin
 │
 ├─● /login             ✔ entra como admin         F-001
 │  └─◌ /admin          SIN PROBAR, ahora tienes acceso
 │
 ├─○ /upload            ✗ bloqueado sin sesión
 │  └─◌ repetir         SIN PROBAR como admin
 │
 └─◌ puerto 3306        SIN PROBAR

 Enter atacar · r repetir · x descartar · n añadir paso · j ver con JANO
```

| Marca | Qué es | `Enter` |
|---|---|---|
| `●` | Funcionó | Ver la prueba |
| `○` | No funcionó | Ver qué pasó |
| `◌` | Camino abierto | Lanzar AQUILES desde ahí, con su confirmación |

- **El mapa se construye solo** a medida que se descubre. Cada herramienta añade su capa:

  | Qué haces | Qué aparece en el mapa | Estado hoy |
  |---|---|---|
  | `recon` (nmap) | Equipo → puertos → servicio y versión | URB ya guarda esos datos |
  | `recon web` | Bajo cada puerto web: tecnología, páginas, formularios y nombres del sitio | Nuevo y mínimo; AQUILES también lo necesita |
  | AQUILES | Accesos conseguidos, usuarios y hallazgos | Con AQUILES |
  | `n` | Lo que descubras a mano | Con ARIADNA |

  ```
  después de nmap              después de recon web

  ● 192.168.56.20              ● 192.168.56.20
  ├─◌ 22  ssh                  ├─◌ 22  ssh
  ├─◌ 80  http                 ├─● 80  http · Apache · PHP
  └─◌ 3306 mysql               │  ├─◌ /login   formulario   nuevo
                               │  └─◌ /upload  formulario   nuevo
                               └─◌ 3306 mysql
  ```

  - Cada nodo dice de dónde sale: `S-002`, web, AQUILES o a mano.
  - **Sin duplicados:** si vuelves a escanear, el nodo se actualiza. Si un puerto ya no aparece, se atenúa, no se borra.
  - Lo recién descubierto se marca como `nuevo` hasta que lo miras. Con ARIADNA abierta en un panel, se refresca al terminar cada escaneo.
  - Las ramas con muchos elementos se pliegan: `/  42 páginas ▸`.
  - `recon web` solo mira el objetivo del laboratorio activo, con tope de páginas y de velocidad. Además de los enlaces, prueba una lista corriente con gobuster (decisión del autor tras la prueba real, 02/01/2027). Buscar subdominios queda para ARGOS, en la 2.1.
- **Caminos abiertos:** salen de cruzar lo que encontró `recon` con lo que ya se ha atacado. Sin IA.
- **Reabrir caminos:** al conseguir algo, como una sesión de administrador, vuelve a proponer lo que falló sin ella. Con unas pocas reglas fijas y siempre diciendo por qué lo propone.
- **Orden:** primero lo que se acaba de abrir. No calcula probabilidades de éxito.
- **Descartar:** `x` quita un camino y guarda el motivo.
- **Pasos a mano:** lo que hagas fuera de AQUILES se añade con `n`. No se adivina ni se lee tu historial.
- **De qué paso sale cada uno:** AQUILES apunta desde dónde se lanzó cada acción. Si no se sabe, va por orden de hora y sin rama.
- **Buscar uno:** `ariadna F-003` va directa al paso que dio ese hallazgo.
- **Con JANO:** `r` (o `ariadna rastro`) marca qué pasos dejaron rastro y cuáles detectó VULCANO, con los espacios de BLUE vinculados al laboratorio. No es `j` porque esa tecla ya baja en la lista. Es un extra, no la pantalla principal.
- **Al terminar,** el mismo mapa es la reconstrucción del ataque: se exporta en Markdown y `urb red report` puede incluirlo.
- **Imprescindible:** el mapa con nmap, la capa web, los caminos abiertos y el alcance. **Deseable:** reabrir caminos.
- **En el mundo real:** sirve para cualquier objetivo con permiso. Al crearlo se apunta el alcance: IP y dominios permitidos, quién autoriza y hasta cuándo. Lo que se descubra fuera del alcance sale en gris y no se puede tocar desde aquí.
- **`Enter` según el sitio:** en un laboratorio lanza AQUILES. En una auditoría abre el camino para que lo trabajes tú a mano y apuntes el resultado.
- **Límite:** un paso por confirmación y nunca encadena ataques por su cuenta.

**Además, en `urb red report`:** antes de sacar el informe avisa de los hallazgos sin ninguna evidencia adjunta. Sin IA ni herramienta propia.

## BLUE

### JANO · `urb blue jano`
**Forense de red y de logs.** Te dan un PCAP y unos registros, sin saber qué pasó, y los convierte en una línea temporal de hechos que se entienden. La unidad es la acción, nunca el paquete.

```
JANO · C-004 · PC-07          412.000 paquetes + 8.300 líneas → 23 hechos
 ▁▁▂▁▁▃▁▃▁▃▁▃▁▇▁   09:10 ─────────────────────────────── 11:50

 09:13:20    maria inicia sesión en PC-07                       LOG
 09:14:02  ! PC-07 pregunta por actualiza-app.xyz, primera vez  DNS
 09:14:03  ! PC-07 conecta con 45.x.x.x:443, en tu lista        PCAP
 09:15:03  ! PC-07 repite esa conexión cada 60 s, 145 veces     PCAP
             ↳ podría ser: un programa que llama a su servidor
▸11:42:10  ! PC-07 envía 380 MB a 45.x.x.x                      PCAP
             ↳ podría ser: salida de datos            3 indicios
             ↳ o también: copia de seguridad o subida a la nube

 Cubre: PCAP 09:10–11:50 · logs de PC-07 · sin logs del cortafuegos

 Enter ver paquetes · w abrir en Wireshark · a aceptar · x descartar
 m marcar · e evidencia · v crear regla · / filtrar · t mostrar todo
```

**Afirma los hechos y sugiere lo que significan**

| | Hecho | Sugerencia |
|---|---|---|
| Ejemplo | «PC-07 envía 380 MB a 45.x.x.x» | «Podría ser una salida de datos» |
| De dónde sale | De los paquetes o las líneas | De combinar varios hechos con reglas fijas |
| Cómo se escribe | Tal cual, con hora y prueba | Siempre `podría ser`, con sus indicios y al menos otra explicación normal |
| En el informe | Sale | Solo si la aceptas, y como hipótesis |

- `Enter` sobre una sugerencia enseña **por qué**: «la IP está en tu lista · antes hubo 145 conexiones iguales · 40 veces más datos de lo habitual en ese equipo».
- Se cuentan indicios, no porcentajes: un `87 %` parecería una medida que no existe.
- `a` la acepta y `x` la descarta con su motivo. Las dos cosas quedan en el historial del caso.

| Sugerencia | Indicios que combina |
|---|---|
| Un programa que llama a su servidor | Conexiones a intervalos regulares, destino nuevo, dominio nuevo o en tu lista |
| Salida de datos | Envío muy por encima de lo normal, a un destino externo nuevo o en tu lista |
| Acceso con contraseña adivinada | Muchos fallos y después un acceso correcto desde el mismo sitio |
| Movimiento entre equipos | Un equipo entra en otros con los que antes no hablaba |
| Reconocimiento | Escaneo de puertos o búsqueda masiva de páginas |

**De paquetes a hechos, en tres pasos**

```
8 paquetes (SYN, SYN-ACK, ACK, datos, FIN…)
        ↓ tshark los agrupa
1 conexión: PC-07 → 45.x.x.x:443, de 09:15:03 a 09:15:04
        ↓ JANO la junta con las parecidas y con los logs
1 hecho: «PC-07 repite esa conexión cada 60 s, 145 veces»
```

| Hecho | De qué sale |
|---|---|
| Equipo o destino que aparece por primera vez | Primer paquete de una IP en la captura |
| Inicio y fin de conexión | Conexiones agrupadas por origen, destino y puerto |
| Consulta de un dominio | DNS, y el nombre que se ve al abrir una conexión cifrada |
| Destino en tu lista | IP o dominio que coincide con un archivo tuyo |
| Conexión periódica | Mismo destino a intervalos casi iguales |
| Envío de datos grande | Tamaño muy por encima del resto de ese equipo |
| Escaneo de puertos | Un origen, muchos puertos en poco tiempo |
| Búsqueda masiva de páginas | Muchas peticiones web, casi todas con error |
| Inicio de sesión, correcto o fallido | Logs de Windows y Linux |
| Acceso tras varios fallos | Los fallos y el acceso, del mismo origen |

**Casi todo va cifrado en la vida real.** Por eso los hechos principales salen de con quién se habla, cuándo, cuánto y cada cuánto, no del contenido.

**Tu lista de IP y dominios:** un archivo de texto o CSV, `urb blue iocs add lista.csv`. El hecho dice de qué lista sale y de qué fecha es. No se consulta ningún servicio de internet.

**Reglas**
- **Cada hecho es una frase** con hora, quién, qué y a quién. Las escribe el código con plantillas, sin IA.
- **Distingue lo visto de lo deducido:** «entra en /login» si lo dice el log; «parece que entra» si solo se deduce de la respuesta.
- **Lo llamativo (`!`) siempre dice por qué.** Una IP se marca por lo que hace o por estar en tu lista, nunca porque sí.
- **El ruido se esconde, no se borra:** confirmaciones, reenvíos y conexiones repetidas. Con `t` se ven.
- **Lo que no sabe explicar lo dice:** `214 paquetes sin clasificar`. Nunca los descarta en silencio.
- **Todo vuelve al original:** `Enter` abre los paquetes o líneas de los que sale el hecho.
- **Une las fuentes:** la misma petición en el PCAP y en el log web es un solo hecho. Compara IP, método, ruta y hora con 2 segundos de margen.
- **Corrige los relojes:** si el servidor va adelantado o atrasado, propone el ajuste comparando lo que está en ambas fuentes. Se confirma, y la hora original no se toca.

**El motor es un script, no un modelo.**

```
tshark        lee el PCAP y entiende los protocolos
agrupar()     paquetes → conexiones y peticiones, línea a línea
una función   por cada tipo de hecho: mira, decide y devuelve hora, frase,
por hecho     motivo y paquetes de los que sale
```

- **Por qué no un modelo:** miles de paquetes no le caben, puede inventarse un hecho o saltarse uno, y no da siempre lo mismo. Una evidencia tiene que poder repetirse.
- **Añadir un hecho** es añadir una función y su test, sin tocar el resto.
- **Los límites** (cuántos puertos son un escaneo, cuántos intentos son muchos) van en un archivo, no escondidos en el código.
- **La IA, solo después y si quieres:** `odin explícame C-001` recibe los hechos ya hechos, nunca los paquetes.
- **Acceso conseguido:** se compara código, tamaño y a dónde redirige la respuesta. Solo con el código falla, porque hay webs que responden 302 tanto si aciertas como si no.

**Como herramienta forense**
- **El original no se toca:** BLUE ya copia el archivo, guarda su SHA-256 y lo deja en solo lectura.
- **Se puede repetir:** mismo archivo y misma versión de JANO, mismos hechos. La versión queda anotada.
- **Horas:** se guarda la original y la UTC. Si se corrige un reloj, queda registrado.
- **Que no salga no significa que no pasara.** Siempre se ve qué cubren los datos y qué huecos hay.
- **Complementa a Wireshark:** dice en qué momentos mirar, y `w` lo abre en ese punto.
- **No es** forense de disco ni de memoria. Para eso están Autopsy y Volatility.

**Qué haces tú**
- `m` marca los hechos importantes. Lo marcado es la **historia del caso** y se exporta en Markdown.
- `v` crea una regla de VULCANO a partir del hecho elegido.
- `e` guarda el hecho y sus paquetes o líneas originales como evidencia del caso.

**Cambios necesarios en BLUE**
- Hoy solo importa logs de acceso de Windows y Linux. Se añaden dos fuentes: `web` (registro de Apache o Nginx) y `pcap`.
- Campos nuevos en los eventos: IP y puerto de destino, método, ruta, código, tamaño, hora de fin y número de paquete.
- Las dos cosas exigen migrar la base: copia previa, número de versión y test con un workspace antiguo.

**Seguridad y recursos**
- `tshark` sin root, sin resolver nombres (`-n`) y con tiempo máximo. Es opcional: sin él, JANO funciona solo con logs.
- Los PCAP se leen poco a poco. A partir de un tamaño avisa y ofrece quedarse con un tramo o una IP.
- El contenido de los formularios no se guarda en la base, porque lleva contraseñas. Se consulta en el PCAP al abrir el detalle.

**Límites:** con tráfico cifrado se ve con quién se habla, no qué. «Primera vez» y «lo habitual» se refieren solo a lo que hay en la captura.

**Imprescindible:** fuente `pcap`, unión con los logs de Windows y Linux, los hechos de conexión, dominio, escaneo, envío grande, conexión periódica y tu lista, la TUI y las sugerencias. **Deseable:** fuente `web` y ajuste de relojes.

**Cómo se prueba:** un PCAP pequeño en `tests/fixtures/` con su lista de hechos esperada; si un cambio altera la lista, el test falla. Además, **al menos dos PCAP públicos de incidentes reales, hechos por otros y con solución publicada**, para comprobar que no solo entiende capturas propias. Y uno de tráfico normal, para contar cuánto marca sin motivo.

En la 2.1: vista de conexiones (quién habla con quién y cuánto), consultar IP en servicios de internet y BLUE en directo.

### VULCANO · `urb blue vulcano`
La fragua de reglas. Coges algo que has visto en JANO, haces una regla y la pruebas contra casos malos y contra tráfico normal antes de fiarte de ella.

```
VULCANO · web-404-masivos                                 borrador

 Busca     tipo = web   y   código = 404
 Agrupa    por IP
 Salta     ≥ 20 veces en 60 s            ◄ ► cambiar

 PRUEBAS                               ¿QUÉ PASA CON OTRO NÚMERO?
 malo    C-1  ✔ salta a los 4 s          ≥ 5    2/2 malos     3 falsas
 malo    C-4  ✔ salta a los 6 s        ▸ ≥ 20   2/2 malos     1 falsa
 normal  C-1  ✔ no salta                 ≥ 50   2/2 malos     0 falsas
 normal  C-7  ✗ salta 1 vez              ≥ 200  1/2 malos     0 falsas

 p probar · Enter ver qué la hizo saltar · g guardar · s Sigma · q salir
```

**Cómo se trabaja**
1. **Nace de JANO:** `v` trae los campos ya rellenos. También se puede empezar de cero.
2. **Se prueba sin guardar nada.** Hoy `detect run` crea alertas al ejecutarse; las pruebas no pueden ensuciar el caso.
3. **Se ajusta viendo el efecto:** al cambiar el número, se recalculan los aciertos y las falsas alarmas.
4. **Se activa:** entonces sí crea alertas `A-NNN`, que se enlazan a un caso como hasta ahora.
5. **Se lleva fuera:** `s` la exporta en **Sigma**, el formato estándar, para convertirla al SIEM que uses. Una regla que solo vive en URB sirve de poco.

**Qué cuenta como falso positivo.** JANO distingue hechos del incidente, actividad legítima confirmada y datos sin clasificar. VULCANO cuenta como falsas alarmas las alertas sobre actividad legítima confirmada. Lo que nadie ha revisado sigue sin clasificar. Una sesión de AQUILES aporta referencias temporales, no etiquetas para todo el tráfico. Sin muestra legítima, se muestra «no evaluado». Para comparar dos reglas se usa la misma muestra etiquetada.

**Reglas**
- Un archivo TOML por regla, con nombre, versión y técnica MITRE. Nada de código dentro.
- **Dos tipos en la 2.0:** *una vez basta* (algo que nunca debería verse) y *muchas veces en poco tiempo*.
- La regla actual de Windows pasa a este formato y debe dar las mismas alertas que ahora, con el mismo test.
- Las de fábrica van en el repo; las tuyas, en `~/.config/urb-tools/rules/`.
- Si cambias una regla, sube de versión. Las alertas antiguas conservan la suya.
- **Estado visible:** `borrador`, `probada` o `activa`. Solo es `probada` si ha pasado al menos por un caso malo y por tráfico normal.

**Cambios necesarios en BLUE:** las alertas guardan solo una IP. Tienen que guardar también qué regla y versión la creó y por qué campo se agrupó.

**Honestidad con los números:** enseña `2 de 2`, no `100 %`. Con tan pocas pruebas, un porcentaje engaña. Y que funcione con tus datos no garantiza que funcione en otra red.

**Imprescindible:** el formato y el motor, probar sin guardar, la TUI con aciertos y falsas alarmas, y exportar a Sigma. **Deseable:** la tabla de otros números.

**Sobre Sigma:** las reglas de *una vez basta* se convierten bien. Las seis primeras de fábrica, exportadas, pasan pySigma 2.6 sin errores y se convierten a Splunk. Las de *muchas veces* usan una parte de Sigma que no todos los conversores admiten; URB lo avisa al exportar.

En la 2.1: reglas de secuencia (varios fallos y después un acceso correcto).

## GOD

### ODÍN · `odin <pregunta>`
Antes ATLAS. El asistente que conoce URB entero: le dices qué quieres hacer y te dice qué herramienta usar y con qué comando. Es de GOD, pero se puede llamar desde GOD, RED y BLUE.

```
$ odin quiero ver qué ha cambiado desde el último escaneo

  Compara dos escaneos del laboratorio:
    1. urb red scans                    ver los IDs
    2. urb red scans diff S-001 S-003   ver las diferencias

  [Enter] dejar el comando escrito   [q] salir
```

- **Parte de:** `docs/COMMANDS.md`, `docs/EXAMPLES.md` y la ayuda de cada comando.
- **Cómo responde:** URB busca las secciones del manual que encajan, el modelo elige y explica, y el código comprueba que el comando existe.
- **Sin cambio automático de motor.** El buscador del manual está siempre disponible. Los demás se eligen en [Ajustes de IA](#ajustes-de-ia-un-proveedor-por-servicio).
- **Es una conversación.** `odin` la abre y `odin <pregunta>` la abre con la pregunta hecha. Sirve igual desde GOD, RED y BLUE: explicar la salida del último comando, mirar los hallazgos, decir por dónde seguir.
- **Pide lo que le falta.** Si para contestar necesita los hallazgos o la última salida, lo dice; URB los recoge con sus propios comandos, comprueba los permisos y repite la pregunta. Como mucho dos veces por pregunta.
- **Entiende referencias:** puedes nombrar un ID desde cualquier entorno. Solo se consulta si el vínculo y los permisos lo permiten.

  | ID | Qué es | Ejemplo |
  |---|---|---|
  | `F-003` | Hallazgo de RED | `odin qué evidencias respaldan F-003` |
  | `S-002` | Escaneo de RED | `odin resume los datos registrados en S-002` |
  | `E-120`, `A-004`, `C-001` | Evento, alerta o caso de BLUE | `odin resume C-001` |
  | Mezcla | RED y BLUE | `odin qué eventos de C-001 corresponden a F-003` |

  URB detecta el ID, ejecuta su propio comando `show` y pasa al modelo solo ese texto. La respuesta dice de qué ID sale cada dato.
- **Vínculo necesario:** los IDs son locales a cada laboratorio o workspace, así que un workspace de BLUE debe guardar a qué laboratorio de RED corresponde. Sin vínculo, ODÍN pregunta en vez de adivinar.
- **Memoria:** una conversación por laboratorio o caso, sin que el usuario haga nada. Sin ninguno activo, una por sesión de URB. El hilo del modelo se renueva a las 15 preguntas o tras una hora: pasan las 6 últimas casi enteras y hasta 20 anteriores en una línea cada una.
- **Gasto de una sesión real** (01/01/2027, Sonnet en Claude Code, 20 preguntas encadenadas con datos inventados): 380.000 tokens, 92 % de caché, 0,26 $ a precio de API y entre 1 y 2 puntos del límite de 5 horas del plan Pro. Por pregunta cuesta casi lo mismo que una suelta: la caché abarata, pero la charla crece.

  ```
  odin <pregunta>
     │
     ├─ ¿IA apagada o caso bloqueado? ── sí ─► buscador del manual
     │
     ├─ ¿hay hilo válido de este laboratorio? ─ sí ─► lo reanuda
     │                                          no ─► recupera solo el contexto autorizado
     │
     └─ añade el estado (solo si ha cambiado) + la pregunta ─► responde ─► URB lo guarda
  ```

  **Reglas**
  1. **Un hilo por laboratorio,** nunca uno por pregunta: `codex exec resume <id>` o `claude -p --resume <id>`. Sin `--ephemeral`.
  2. **El hilo deja de valer** si se cambia de motor o de modelo, ya no existe, supera 15 preguntas o lleva más de una hora parado.
  3. **Solo se añade al final.** Tocar lo ya enviado hace perder la caché.
  4. **El estado sale siempre de URB,** no de lo hablado. Va entero al abrir el hilo y después solo si ha cambiado, avisando de que sustituye al anterior.
  5. **URB guarda su copia** de la charla y de los últimos IDs nombrados. Al reabrir o cambiar de motor, se revisan de nuevo los permisos antes de recuperar hasta seis preguntas. No se reutiliza un hilo con datos cuyo acceso se haya revocado.
  6. **Pasar de local a la nube** vuelve a pedir permiso, porque también viaja la charla.

  **Dónde se guarda:** un archivo por laboratorio en `~/.local/share/urb-tools/odin/`, solo legible por tu usuario. Nunca en la carpeta del laboratorio, para que no se cuele al compartirla. Codex y Claude guardan además su propio hilo en su carpeta.

  **Cómo se mide:** `cached_input_tokens`, tiempo de respuesta y tokens por pregunta. Los límites de 6, 15 y una hora se ajustan con eso.

  | Orden | Qué hace | ¿Usa IA? |
  |---|---|---|
  | `odin` | Abre la conversación, con lo anterior a la vista | No |
  | `odin <pregunta>` | Pregunta y sigue el hilo | Si hace falta |
  | `odin nuevo` | Empieza de cero | No |
  | `odin sigue` | En qué estabas y tu siguiente paso | No |
  | `odin olvida` | Borra la conversación, también el hilo de Codex o Claude. Si no puede, dice qué archivo queda | No |

  Siempre se ve qué está siguiendo: `↳ juice-shop · F-003 · 3 preguntas`. Resumir hilos largos con IA queda para la 2.1.

- **También cambia cosas:** le pides el cambio con tus palabras, te enseña el antes y el después, y lo aplica si aceptas.

  ```
  $ odin pon los bordes redondeados y un rojo más oscuro en RED

    border    thin → rounded
    primary   196  → 160          [vista previa]

    [Enter] aplicar   [e] ajustar   [q] descartar
  ```

  | Qué | Cómo |
  |---|---|
  | Leer: manual, hallazgos, escaneos, eventos, casos | Directo, con permiso de envío |
  | Aspecto y ajustes | Vista previa y confirmación. `odin deshaz` lo revierte |
  | Comandos, también los de URB que cambian tus datos | Nivel Acción: ves el comando exacto y confirmas cada uno |
  | `sudo`, borrar, redirigir a un fichero, intérpretes, otro objetivo o fuera de la carpeta | Solo escrito; lo lanzas tú |

  La lista de lo que solo se escribe es una ayuda, no un aislamiento: lo que aceptas se ejecuta con tu usuario. El aislamiento es cosa de TÁRTARO.

- **Ajustes:** el modelo elige una clave de una lista cerrada, el código comprueba el valor y URB lo aplica.
- **Deshacer:** `odin deshaz` revierte el último cambio. Cada cambio queda anotado con fecha.
- **Límite:** no toca el código de URB, archivos ajenos a URB ni los límites de seguridad de RED. Un cambio por confirmación, sin cadenas automáticas.
- **Con MÍMIR:** para «¿cómo hice esto la otra vez?», ODÍN lo busca en MÍMIR.
- **Privacidad.** El usuario ve el destino y los fragmentos antes de permitir un envío. La autorización se limita al caso, proveedor y datos elegidos, y se puede retirar. Para casos sensibles se bloquean los proveedores externos, incluidos los CLI y las API en la nube. Si el destino local no está autorizado, solo se consulta el manual.

- **Contenido hostil:** los logs y las respuestas de un objetivo pueden llevar órdenes para la IA. Se pasan como datos, nunca como instrucciones, y ningún texto leído de ahí puede iniciar un cambio.
- **No decide si algo está demostrado:** explica y relaciona. Eso lo valoras tú con la evidencia.
- **Prueba:** 20 preguntas reales con su comando correcto, para comparar motores y saber cuántas acierta cada uno.

  Resultado del 1 de enero de 2027: el comando correcto está entre los tres propuestos. Se repite con `python3 tests/medir_odin.py <motor> <modelo>`.

  | Motor | 20 primeras, antes | 20 primeras | 20 nuevas | 18 escritas por Codex |
  |---|---|---|---|---|
  | Claude Code, Sonnet | — | 20 | 20 | 18 |
  | Claude Code, Haiku | 17 | 39 de 40 en dos pasadas | 20 | 16 |
  | Codex, `gpt-6.3-astra` | 16 | 20 | 20 | 18 |
  | Codex, `gpt-6-luna` (el de ahora) | — | 19 | 20 | 17 |
  | Buscador, sin IA | 15 | 18 | 17 | 10 |

  Sonnet y Haiku en Claude Code, repetido con las 58 preguntas y las instrucciones definitivas. El coste es el que calcula Claude Code a precio de API; con un plan no se paga, pero sirve para comparar.

  | Modelo | Aciertos | El primero de la lista | Tiempo medio | Coste por pregunta | Límite de 5 horas, plan Pro |
  |---|---|---|---|---|---|
  | Sonnet | 58 de 58 | 55 | 4,6 s | 0,014 $ | 4 puntos como mucho |
  | Haiku | 56 de 58 | 47 | 6,5 s | 0,0014 $ | 1 punto como mucho |

  Con las mismas 58, `gpt-6-luna` en Codex: 56 aciertos, 55 el primero, 4,9 s y 1 punto del límite de 5 horas de un plan Plus.

  Qué fallaba: el modelo solo recibía los nombres de los comandos. Ahora recibe `commands/odin.index`, con los argumentos y para qué sirve cada uno, y una prueba avisa si falta alguno. Además, la medición de «antes» contaba como fallo que el modelo pidiera mirar el manual.

  Con cuidado al leerlo: los fallos de las 20 primeras ya se conocían al hacer el cambio, así que pesan más las otras dos tandas. `gpt-6.3-astra` se midió antes del último retoque de las instrucciones y agotó el límite de 5 horas de un plan Plus. Por eso Codex usa ahora `gpt-6-luna`. La API de Claude, DeepSeek y Ollama solo se han probado con un servidor de mentira.

### MÍMIR · `urb god mimir`
La memoria de tu terminal. Responde a «¿cómo era aquel comando?», «¿en qué carpeta estaba con esto?» y «¿dónde apunté aquello?». Es de uso general, no solo de ciberseguridad. A ODÍN le preguntas lo que no sabes; a MÍMIR, lo que ya hiciste.

```
$ mimir ffmpeg

  comando   ffmpeg -i clase.mkv -vn audio.mp3    ~/master    hace 3 semanas  ✔
  comando   ffmpeg -i clase.mkv audio.mp3        ~/master    hace 3 semanas  ✗
  nota      «con -vn quita el vídeo»                         12/12
  tarea     convertir las sesiones a audio       hecha       10/12

  Enter dejar escrito · i ir a la carpeta · f favorito · x borrar · q salir
```

- **Qué recuerda:** los comandos lanzados dentro de URB, con carpeta, fecha, duración y si funcionaron; y las notas y tareas de GOD. No guarda la salida de los comandos.
- **Frente a Ctrl+R:** además del texto, enseña cuál funcionó, dónde se lanzó y lo que apuntaste.
- **Orden:** primero favoritos y lo que funcionó; después, lo más reciente. Lo repetido sale una vez, con su número de usos.
- **`Enter` deja el comando escrito,** nunca lo lanza.
- **También busca en RED y BLUE:** una IP o un dominio encuentra hallazgos y casos. Es un añadido, no su función principal. Una IP se busca exacta. Lo marcado como `sensible` solo sale estando dentro de su caso.
- **Secretos:** no apunta lo que empieza por un espacio ni lo que parece llevar una clave, un token o una contraseña. El filtro puede fallar, así que `x` borra una entrada y `mimir pausa` deja de apuntar.
- **Cómo funciona:** apunta desde la zsh de URB al terminar cada comando, en una base SQLite de tu usuario y solo legible por él. No toca tu historial normal. Sin IA, sin proceso residente y sin salir del equipo.
- **No puede frenar la terminal:** si la base falla o tarda, se salta el apunte.
- **Imprescindible:** apuntar y buscar comandos, notas y tareas, y la pantalla con `Enter` e `i`. **Deseable:** buscar en RED y BLUE.

### Comprobaciones: `urb doctor lab`
Sin herramienta propia. Dice si está todo listo antes de empezar: objetivo, permiso de captura, `tshark`, disco y motor de ODÍN. Cada fallo trae el comando que lo arregla. AQUILES lo mira solo antes de cada sesión.

---

# Extras de RED (2.1)

### ARGOS · `urb red argos`
Reconocimiento guiado: qué comprobar en cada servicio y en qué orden. Alimentaría a AQUILES con mejores propuestas.

### TEMIS · `urb red temis F-NNN`
Comprueba si tus pruebas demuestran lo que afirmas en un hallazgo. La IA separa las afirmaciones y busca su prueba; el código verifica que esa línea existe en el archivo.
- **Ejemplo:** dices «afecta a todos los usuarios», pero solo hay prueba con admin.
- **IA:** la misma conexión que ODÍN, sin memoria: cada revisión empieza de cero.
- **Límite:** solo evidencias de texto, no capturas.

### PANDORA · `urb red pandora`
Levanta laboratorios vulnerables en Docker, siempre en red aislada, y los borra al terminar.

### ODISEO · `urb red odiseo`
Ya dentro de una máquina del laboratorio, ordena y explica permisos y configuraciones débiles. No explota nada. linPEAS ya enumera muy bien; lo propio sería interpretar su salida.

### Posible adaptación de ARTEX · sin versión asignada

Evaluar ARTEX como motor externo forma parte de la decisión sobre AQUILES 2.0. Mantener una versión propia es otra decisión y queda fuera de esta entrega. Antes de asumir ese trabajo hay que verificar la licencia aplicable, la compatibilidad, las condiciones de distribución y el coste de mantenimiento.

# Lista para la 2.1

Además de los extras de RED:

- **BIFROST (GOD):** RED y BLUE en la misma pantalla y sincronizados: te mueves por un paso del ataque y ves qué dejó en la defensa. Para demostraciones y equipos que ensayan juntos.
- **Vigilancia:** avisos si cae la VPN, el objetivo o la captura, también al móvil con ntfy, Telegram o Discord.
- **TÁRTARO con microVM:** un kernel independiente para pruebas que un contenedor no cubre. Hace falta KVM dentro de Kali y, si Kali es una máquina virtual, virtualización anidada. Queda por elegir el motor, con [Firecracker](https://github.com/firecracker-microvm/firecracker) como ejemplo. Si no está disponible, se explica y no se sustituye por un contenedor.
- **MÍMIR:** consultar una IP o un hash en servicios de internet, siempre pidiendo permiso.
- **AQUILES Replay:** repasar una sesión paso a paso sin volver a ejecutar nada.
- **Informe (nombre por decidir, propuesta CLÍO):** a partir de `urb red report generate --map`, una plantilla maquetada y en español que cuente el ataque en orden. Los datos los ponen los scripts; la IA, opcional, redacta un borrador y cita de dónde sale cada frase.
- **ODÍN en un panel fijo:** `odin -p` a la derecha, que mire el panel de trabajo y deje ahí escrito el comando elegido.
- **Resumen al salir de ARIADNA:** hasta diez líneas con lo que funcionó, los hallazgos y los caminos sin probar.
- **Shell sin cifrar en una captura:** buscar una señal fiable que no guarde el contenido.
- **JANO:** vista de conexiones.
- **VULCANO:** reglas de secuencia.
- **ODÍN:** resumir hilos largos para no perder lo antiguo.
- **Saltar entre comandos:** ir con un atajo de un comando al anterior en el historial de tmux, sin buscar entre la salida.
- **BLUE en directo:** recibir eventos según ocurren. Hace falta para medir el tiempo de detección.
- **COLISEO (BLUE):** duelo contra AQUILES y banco de pruebas de URB.
  - **Duelo:** AQUILES lanza un ataque del laboratorio sin decir cuál, tú lo reconstruyes con JANO y VULCANO y el código compara tu cronología con su registro.
  - **Banco de pruebas:** cada duelo se guarda con su PCAP, sus logs y la solución. Al cambiar JANO o VULCANO, se repiten todos sin laboratorio y se ve si algo ha dejado de detectarse.
  - Sin IA, el ataque se sortea. Con IA, añade historia, pistas falsas y ayuda de ODÍN. La IA nunca ataca ni puntúa.
  - Necesita que AQUILES tenga unas ocho o diez acciones distintas.


---

# Guía de relevo entre el autor, Claude y ChatGPT

**La referencia es este documento.** Las conversaciones aportan contexto. Una sugerencia adquiere carácter de requisito cuando el autor la acepta y se actualiza el apartado correspondiente. Si dos textos discrepan, registrar la duda y seguir con las tareas independientes.

## Decisiones que siguen abiertas

| Cuestión | Qué permitiría cerrarla |
|---|---|
| Alcance académico | Confirmación del profesor sobre la base existente y la parte de laboratorio. Separar lo previo de lo nuevo en la memoria. |
| AQUILES y ARTEX | El autor lo da por montado y comprobado. Registrar versión, condiciones de uso y límites. Identificar qué se ha probado y qué sigue siendo una intención. |
| TÁRTARO | Verificar en la Kali de destino Podman sin root, los límites y cada perfil de red, y que el aislamiento no se degrada al fallar. Elegidos: filtro con `nft` desde fuera, Debian estable fijada por hash e `isolate`. Queda probar el perfil Laboratorio con una víctima y Modelo con un modelo real. Decidir si AQUILES exige su perfil o solo lo ofrece. |
| ODÍN | Probar el manual sin IA y cada proveedor por separado. Documentar fallos, costes y permisos de datos. |

## Criterios para dar por terminada una entrega

- **Autonomía.** Demostrar una tarea útil por entorno sin pasar por COLISEO ni necesitar los otros dos. Verificar que la ausencia de ARTEX no bloquea el resto.
- **Integración.** Mostrar un vínculo permitido, uno rechazado y uno revocado. Comprobar que la fuente original permanece intacta.
- **Transparencia.** Distinguir datos reales, ejemplos y resultados incompletos. Ningún fallo de captura equivale a «cero incidentes».
- **Entrega.** Probar cada cambio en Kali y actualizar ayuda, manual y web con lo que funciona. Antes de abrir trabajo de la 2.1, revisar errores pendientes y repetir las pruebas.

## Qué dejar al terminar cada sesión

Una rama por pieza. Antes de integrar, anotar en `docs/RELEVO.md` el módulo y la rama, el cambio realizado, las pruebas ejecutadas con su resultado, lo que falta por verificar y la siguiente decisión. Indicar si se ha cambiado un formato compartido. Quien retome el trabajo debe poder continuar sin reconstruir el chat.

**Plantilla breve para el relevo**

| Campo | Qué anotar |
|---|---|
| Estado | Propuesto, en curso, implementado o verificado en Kali |
| Cambio | Módulo, rama, revisión y archivos afectados |
| Comprobación | Prueba reproducible, entorno y resultado observado |
| Pendiente | Fallo, incertidumbre o decisión reservada al autor |
| Siguiente paso | Una tarea concreta dentro del alcance acordado |
