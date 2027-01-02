# URB-Tools — Manual de comandos

## Productividad

Pulsa **?** en el dashboard o ejecuta `urb guide` para abrir la guía rápida. `urb help guide` imprime sus atajos.

### urb tasks

En **T → All tasks** puedes revisar todos los pendientes. **New** permite elegir el destino. Selecciona una tarea para leerla, editarla, completarla o reabrirla. En la terminal, `urb tasks add "Revisar informe"` usa el workspace activo o General. Usa `urb tasks --general` o `urb tasks --workspace Dev` para elegir el ámbito. `urb tasks list --all` incluye las completadas. Usa el identificador con `urb tasks done ID` o `urb tasks reopen ID`. Para abrir el panel usa `urb tasks menu`.

Abre **T** o `urb productivity`. Elige **General** para tus cosas personales o un workspace guardado. Para entrar directamente usa `urb productivity Dev` o busca `Dev` en la paleta y selecciona **Productivity**.

- **Notes**. **Notebook** abre el mismo Markdown que el panel Notes del workspace. **New** crea una nota aparte. En nano guarda con **Ctrl+O**, **Enter** y sal con **Ctrl+X**.
- **Tasks**. **New** añade una tarea. Selecciona una pendiente para marcar **Complete** o una terminada para elegir **Reopen**. Las pendientes aparecen primero.
- **Snippets**. **New** guarda un fragmento de texto en nano. Usa **Open & edit** para revisarlo y **Copy text** para copiarlo con wl-copy, xclip o xsel. URB nunca ejecuta el fragmento.

Las notas y los snippets admiten nombres de 1 a 40 letras inglesas, números, guiones y guiones bajos. Empieza por una letra o un número. Los datos se guardan en texto plano en `~/.local/share/urb-tools/productivity/` y el cuaderno de cada workspace en `workspaces/notes/` bajo la misma raíz de URB. Se respeta `XDG_DATA_HOME`. Borrar la definición de un workspace conserva los datos, que vuelven a estar disponibles si recreas el mismo nombre.

## Temas

En **6 → Themes** elige una paleta y revisa la vista previa antes de pulsar **Apply**. **Back** conserva el tema anterior. El dashboard cambia al volver de SETTINGS. Para ver todos los cambios de colores en el prompt, HUD y animaciones abre sesiones nuevas. La interfaz necesita 256 colores para mostrar la paleta personalizada.

`urb theme list` muestra el tema actual. Usa `urb theme set matrix`, o elige `blood`, `cyberpunk`, `arctic`, `retro` o `minimal`. `urb theme set classic` recupera los colores propios de cada perfil. La preferencia se guarda en `~/.config/urb-tools/theme` (respeta `XDG_CONFIG_HOME`).

Con `--en` eliges un tema solo para un entorno, y `classic` lo quita:

```bash
urb theme set arctic --en blue
urb theme set classic --en blue
```

### Tu propio tema

```bash
urb theme new mio red
urb theme edit mio
urb theme set mio
```

`urb theme new` crea el tema a partir de otro (cualquiera de los de URB, o `red`, `blue` y `god`) y abre el editor. `↑ ↓` elige qué cambiar, `← →` lo cambia y lo ves al momento, `Enter` deja escribir el valor, `x` vuelve al de la base, `g` guarda y `q` sale. Si hay cambios sin guardar, pregunta antes de perderlos.

El tema es un fichero de texto en `~/.config/urb-tools/themes/mio.theme`. Puedes editarlo a mano, copiarlo o compartirlo, y una actualización no lo toca:

| Clave | Valores |
|---|---|
| `base` | El tema del que parte. Lo que no pongas sale de ahí |
| `primary`, `electric`, `deep`, `accent`, `label` | Un color de 0 a 255: principal, secundario, bordes, acento y etiquetas |
| `gradient` | Hasta seis colores para el logo, separados por espacios |
| `border` | `thin`, `rounded`, `double`, `heavy`, `ascii` o `none` |
| `marker` | El símbolo de la opción elegida: `▶ ▸ ❯ ➤ → ● ◆ » > *` |
| `density` | `compact`, `normal` o `wide` (una fila libre entre opciones, si caben) |
| `ornament` | `greek`, `roman`, `norse` o `none`. Sin él, el de cada entorno. El estilo sobrio lo quita siempre |
| `logo` | `block`, `none` u `own`: tu arte ASCII en `mio.logo`, hasta 10 líneas de 60 columnas |

El fichero se lee como datos y nunca se ejecuta. Un valor no válido se cambia por el de la base, y `urb theme list` dice cuál es. Los colores de bien, aviso y error no se tocan, y siempre llevan su símbolo.

### Estilo mítico o sobrio

De serie, cada entorno se viste de su civilización: RED es Grecia, BLUE es Roma y GOD, los nórdicos. Si prefieres una terminal más neutra, elige el estilo sobrio:

```bash
urb theme style                      # el que hay en cada entorno
urb theme style sobrio               # en todos
urb theme style mitico --en god      # solo en GOD
urb theme style comun --en god       # GOD vuelve a usar el de todos
```

También está en **6 → Themes → Estilo**. Se ve al abrir una terminal nueva.

| | Mítico | Sobrio |
|---|---|---|
| Entrada y salida | Se cierra una greca, se levanta un templo o las runas se convierten en URB | El logo y una línea |
| Portada | Casco corintio, templo o los dos cuervos de Odín, con las órdenes para empezar | Una línea con las órdenes |
| Menús, HUD y prompt | Marco, signo y colores de su mundo | Líneas finas y `◆` |
| Herramientas | Signo y nombre antiguo: `◐◑ JANO · IANVS` | Solo el nombre |

Ninguna orden cambia, y los datos, tablas y hallazgos se ven igual en los dos. Las animaciones duran menos de un segundo y cualquier tecla las salta. La portada y las escenas necesitan sitio: en un panel pequeño queda una línea de adorno.

El estilo se guarda aparte del tema, en `~/.config/urb-tools/style`, así que puedes combinarlo con cualquiera. Con un tema elegido, los colores son los del tema.

Si tienes `zsh-syntax-highlighting` (Kali suele traerlo), lo que escribes en GOD, RED y BLUE toma los colores del tema: los comandos de URB en el color del entorno, los que no existen en rojo y las referencias como `F-003` en amarillo. Sin él todo funciona igual.

## Copias personales

En **6 → Personal backups**, selecciona **Create backup**. Para recuperar datos, elige una copia de la lista. Verás cuántos archivos faltan antes de confirmar. Si ya completaste una tarea, restaurar una copia anterior conserva su estado actual.

```bash
urb backup create
urb backup list
urb backup create "$HOME/mi-urb.zip"
urb backup show "$HOME/mi-urb.zip"
urb backup restore "$HOME/mi-urb.zip"
```

La copia ZIP contiene workspaces, notas, tareas, snippets, tema y preferencias de PALETTE. Se guarda por defecto en `~/.local/share/urb-tools/backups` (respeta `XDG_DATA_HOME`). Las rutas de los paneles siguen siendo las originales. Si cambias de equipo puedes corregirlas con **W → E**.

Guarda una copia en otro dispositivo seguro. El ZIP es privado por defecto y **no está cifrado**. Importa solo tus propios archivos de confianza. Se validan los archivos antes de restaurar y solo se añaden los que faltan. No incluye `urb.conf`, comandos de layout, laboratorios, escaneos ni casos de BLUE. Límite de 10 000 archivos y 64 MiB sin comprimir. Requiere Python 3.

## Actualizaciones

Para comprobar qué ejecuta realmente tu terminal, usa `urb about` o **6 → About URB**. Funciona sin conexión. Compara la ruta y la revisión con `./bin/urb about` desde el clon. **installed** indica una copia, **checkout** usa el código del repositorio y **portable** identifica una carpeta sin datos de Git. Una rama y su revisión aparecen directamente en el encabezado del dashboard cuando hay espacio.

**6 → Update** consulta `main` de Urbii22/urb-tools y muestra los identificadores y hasta doce commits recientes. Para consultar sin aplicar usa `urb update check`. Para confirmar y actualizar usa `urb update apply`. Hace falta Git y conexión a GitHub.

URB exige un clon en `main` sin cambios pendientes y una actualización por avance directo. Antes de avanzar guarda la revisión anterior en una rama local `urb-backup/...`. Puedes verla con `git branch --list 'urb-backup/*'`. La copia cubre el código. Los datos personales se mantienen aparte.

En modo `--link` o desde `./bin/urb` se actualiza el clon. Una instalación normal comprueba también los archivos instalados y vuelve a ejecutar el instalador sin instalar dependencias. Si tu instalación es anterior a esta función, actualiza el clon y ejecuta una vez `./install.sh` para registrar la revisión. Después de actualizar, cierra y vuelve a abrir URB.

## urb workspace

**W** en el dashboard y `urb ws` abren el mismo selector. Elige un nombre con las flechas y pulsa **Enter**. Cada apertura crea una pestaña de QTerminal con paneles nuevos. Para retomar una sesión tmux que ya está en marcha usa **S**. Los casos de `urb blue workspace` se gestionan por separado.

### Tu primer workspace

1. Pulsa **W → N**. Escribe un nombre de hasta 40 caracteres, por ejemplo `Mi-proyecto`. Empieza por una letra inglesa o un número. También puedes usar `-` y `_`.
2. Elige una plantilla y la carpeta de partida. **Enter** acepta la carpeta actual. Las rutas admiten espacios y `~/`.
3. En la vista previa elige un panel para cambiar su modo o carpeta. **Keep mode** conserva el modo. Puedes añadir paneles o retirar el último. **Esc** en la vista previa descarta el borrador.
4. Elige **Save only** para guardarlo o **Save & open** para abrirlo también. Si QTerminal no está disponible, la definición queda guardada.

| Plantilla | Paneles en orden |
|---|---|
| General | GOD, shell |
| Development | GOD, shell, monitor |
| Laboratory | RED, shell, notas, monitor |
| SOC | BLUE, resumen de logs, resumen de red, monitor |
| System | Monitor, resumen de red, resumen de logs |
| Custom | De 1 a 9 shells que puedes personalizar |

En **W**, **F** marca o desmarca un favorito, **E** edita, **C** duplica, **D** pide confirmación para eliminar y **Q** vuelve. Los favoritos aparecen primero, ordenados por nombre. En **P** busca el nombre para abrir, editar o cambiar el mismo favorito.

```bash
urb ws new Dev development "$HOME"    # guardar sin abrir
urb ws new Personal 3                # tres shells en la carpeta actual
urb ws list
urb ws show Dev
urb ws check Dev                     # W → I comprueba sin abrir pestañas
urb ws last                          # último que se abrió correctamente
urb ws reopen                        # W → R vuelve a abrirlo en otra pestaña
urb ws favorite Dev
urb ws open Dev
urb ws duplicate Dev Copia
urb ws edit Copia
urb ws delete Copia
```

Los archivos se guardan en `~/.local/share/urb-tools/workspaces/` (respeta `XDG_DATA_HOME`). Guardar requiere `flock` de util-linux. Abrir requiere QTerminal con D-Bus y `busctl`. Se comprueban todas las carpetas antes de abrir. Si falta alguna, corrígela con **E**. Las notas usan `nano` y se guardan en `notes/NOMBRE.md`. Duplicar copia la distribución y las carpetas. Eliminar conserva las notas y las carpetas.

Se conservan los modos y las rutas tras reiniciar. No se capturan procesos, comandos del historial ni las pestañas actuales. Las configuraciones de `urb layout` quedan intactas.

## urb palette

Pulsa **P** en el dashboard o ejecuta `urb palette`. Para ir directamente a una lista filtrada prueba `urb palette cpu`, `urb palette rutas` o `urb palette atajos`.

1. Escribe directamente para filtrar mientras tecleas. Prueba **P → cpu → Enter**. Con **Retroceso** corriges y con **Ctrl+U** vacías la búsqueda. Si buscas un nombre que empieza por un número o por `q`, pulsa `/` antes de escribir en el menú integrado. También puedes elegir **Search**.
2. Selecciona una acción con las flechas y **Enter**. **Run** ejecuta el comando mostrado. **Add favorite** lo fija arriba y **Remove favorite** lo desmarca.
3. Los favoritos llevan `*`. Las cinco últimas acciones distintas que terminaron correctamente desde la paleta llevan `+`. Si coinciden, verás solo `*`.
4. **Esc** vuelve atrás, quita el filtro o cierra la paleta. En el menú integrado, **q** sale cuando no estás escribiendo. Con fzf puedes escribir directamente para filtrar los títulos.

La paleta guarda solo los identificadores de las acciones en `~/.local/share/urb-tools/palette/` (respeta `XDG_DATA_HOME`). No registra lo que escribes en la shell ni los resultados. Con la salida redirigida o sin terminal, solo imprime la lista filtrada.

## Demo — probar las herramientas nuevas

`urb demo` comprueba MÍMIR, ODÍN, ARIADNA, JANO, VULCANO y TÁRTARO con datos inventados y después te deja probarlas a mano. Usa los comandos normales de URB, así que si algo falla en la demo, falla de verdad.

| Orden | Qué hace |
|---|---|
| `urb demo` | Comprueba todas, da el resumen y te deja elegir cuál abrir |
| `urb jano demo` | Solo una herramienta. También `urb mimir demo`, `urb odin demo`, `urb ariadna demo`, `urb vulcano demo` y `urb tartaro demo` |
| `urb demo --comprobar` | Solo las comprobaciones, sin abrir nada. Sale con código 1 si algo falla |

**Qué significa cada línea.** `✔` va bien. `✘` falla, y debajo sale el comando y su respuesta. `-` no se ha podido comprobar y dice qué falta: `tshark` para las capturas, `wireshark` para abrirlas o Podman y su imagen para TÁRTARO.

**A mano.** Se abre una terminal de URB con los datos cargados y la primera orden escrita: pulsa `Enter`. `guia` repite qué probar y `exit` vuelve.

**Tus datos.** La demo trabaja en una carpeta temporal con su propio inicio y la borra al salir. No lee ni cambia tus casos, laboratorios, notas o historial; solo copia tu tema de colores. Para ARIADNA abre una web de prueba que solo escucha en `127.0.0.1` y la escanea con tu `nmap`, si lo tienes.

Para buscar la palabra en MÍMIR usa `mimir -- demo`.

## ODÍN — qué comando necesito

Escribes con tus palabras qué quieres hacer y ODÍN te enseña el comando de URB que lo hace, sacado de este manual. De fábrica funciona **sin IA**: busca y ordena, no redacta, no usa la red y no lanza nada. Si quieres que converse y explique, activa la IA en `odin ajustes`. Necesita `python3`.

`urb odin`, `urb god ask` y `urb odi` abren lo mismo. Dentro de URB basta con `odin` u `odi`, y en GOD también `ask`. No hacen falta comillas, ni siquiera con `?`.

| Orden | Qué hace |
|---|---|
| `odin comparar dos escaneos` | Hasta cinco respuestas, de más a menos probable |
| `odin qué pruebas tiene F-003` | Un identificador (`F-`, `S-`, `E-`, `A-` o `C-`) enseña el comando para verlo. ODÍN no lo abre por su cuenta |
| `odin cómo lancé ffmpeg la otra vez` | Te lleva a buscarlo en MÍMIR |
| `odin` | Pregunta tras pregunta. Enter vacío sale |
| `odin --texto …` | Solo texto, para scripts. `-n 1` da una respuesta. Sale con código 1 si no encuentra nada |

**Elegir.** Del `1` al `5` deja escrita esa respuesta, `Enter` la primera, `m` abre el manual y `q` sale. Los huecos como `<nombre>` no se escriben: el comando se corta ahí para que lo completes.

**Límite.** Si tu pregunta usa palabras que no están en el manual ni en `commands/odin.words`, puede fallar: mira las cinco respuestas o prueba con otras palabras.

### ODÍN con IA

Con la IA activada, `odin` es una conversación: le cuentas qué pasa y contesta con lo que hay en tu terminal, tu laboratorio o tu caso. Sirve igual en GOD, RED y BLUE.

| Orden | Qué hace |
|---|---|
| `odin ajustes` | Activar la IA: nivel, motor, modelo y clave. También en Settings → IA |
| `odin explícame la salida anterior` | Lee lo último que ha salido en la terminal. Necesita estar dentro de URB |
| `odin estoy atascado, ¿por dónde sigo?` | Mira los hallazgos y los escaneos del laboratorio, o tu caso de BLUE |
| `comando \| odin - qué significa esto` | Le pasas la salida de otro programa |
| `odin nuevo` · `odin sigue` · `odin olvida` | Empieza otra conversación, recuerda en qué estabas o la borra. Hay una por laboratorio o espacio, aunque preguntes desde otra terminal |
| `odin pon los bordes redondeados en RED` | Enseña el antes y el después de un ajuste y lo cambia si aceptas |
| `odin deshaz` | Revierte el último cambio de ajustes |
| `odin permisos` | Qué has dejado enviar y a quién. `odin permisos retira 2` lo quita |
| `odin clave claude-api` | Guarda la clave en el llavero del sistema. También `deepseek`; con `borra` la quita |
| `odin probar` | Una pregunta corta: dice si el motor responde y cuánto tarda |
| `odin --manual …` | Solo el manual, aunque la IA esté activada |

**Niveles.** `Apagada` es el buscador. `Consulta` lee y contesta, y tú lanzas los comandos. `Acción` propone un paso, te enseña el comando exacto y lo lanza si dices que sí; después sigue con el resultado. Lo que solo mira (`urb red status`, `ls`, `cat` de un fichero de tu carpeta…) se lanza al elegirlo, sin otra pregunta. Se queda escrito, para que lo lances tú, lo que lleva `sudo`, borra, escribe encima de un fichero, abre un intérprete u otro programa, sale de tu carpeta (también a través de un enlace), envía un fichero tuyo o habla con una máquina que no es claramente tu objetivo. Esa lista ayuda, pero no aísla: lo que aceptas se ejecuta con tu usuario.

| Motor | Qué necesita | Dónde van tus datos |
|---|---|---|
| `claude-api` | Clave de la API. Se paga por uso | Anthropic |
| `deepseek` | Clave de la API. Se paga por uso | DeepSeek |
| `claude` | Claude Code con tu sesión iniciada | Anthropic |
| `codex` | Codex con tu sesión iniciada | OpenAI |
| `local` | Ollama, en este equipo o en otro tuyo | No salen de tus equipos |

**Tus datos.** La primera vez enseña el destino y los fragmentos, y pregunta. El permiso se pide una vez por laboratorio y destino, y vale para todo lo que enseña la lista. Con «solo esta vez» vale para lo que tienes delante. Lo marcado como [sensible](#datos-sensibles) no sale nunca a un servicio de fuera. Las claves que reconoce se tapan antes de enviar, pero ese filtro puede fallar. Las conversaciones se guardan en `~/.local/share/urb-tools/odin/`, solo legibles por tu usuario.

**Claves.** Nunca se guardan en `urb.conf`. Van en el llavero (`sudo apt install libsecret-tools`) o en `ANTHROPIC_API_KEY` y `DEEPSEEK_API_KEY`.

**Cada respuesta** dice el motor, el tiempo y los tokens, y URB comprueba que los comandos existen en el manual. Puede equivocarse: contrasta con la evidencia. Si el motor falla, ODÍN lo dice y busca en el manual; nunca cambia de motor por su cuenta.

## ARIADNA — el mapa de la auditoría

Reúne en un árbol lo que has descubierto, lo que has probado y lo que queda. No ataca nada: anota y ordena. Usa el laboratorio activo, funciona sin IA y necesita `python3`.

`urb ariadna`, `urb red campaign` y `urb ari` abren lo mismo. Dentro de URB basta con `ariadna` o `ari`, y en RED también `campaign`.

| Marca | Significado |
|---|---|
| `●` | Funcionó, o solo hay contenido que ver |
| `○` | No funcionó |
| `◌` | Camino abierto: sin probar |

**De dónde sale.** Los equipos y puertos vienen de nmap, las páginas de `urb red recon web`, los hallazgos de `urb red findings` y el resto lo añades tú. Cada línea dice su origen: `S-002`, `W-001`, `hallazgo` o `a mano`. Volver a escanear actualiza, no duplica. Un puerto se atenúa solo si otro escaneo completo lo miró y no lo encontró.

| Orden | Qué hace |
|---|---|
| `ariadna` | Abre el mapa. La primera vez pregunta el alcance |
| `ariadna F-003` | Va al paso que dio ese hallazgo. También vale `80`, `80/login` o `P-002` |
| `ariadna --texto` | El mapa en texto. `--todo` incluye lo descartado |
| `ariadna caminos` | Caminos abiertos que quedan por probar, lo último primero |
| `ariadna rastro` | Qué pasos dejaron rastro en los registros de BLUE y cuáles detectó VULCANO |
| `ariadna paso "subir una shell" --en 80/upload --resultado falla` | Añade un paso a mano. Admite `--nota`, `--hallazgo F-003` y `--acceso "admin"` |
| `ariadna resultado 22 falla "pide clave"` | Apunta el resultado de algo que ya está en el mapa |
| `ariadna descarta 22 "motivo"` | Quita un camino y guarda por qué. `ariadna recupera 22` lo devuelve |
| `ariadna alcance` | Qué está permitido, quién autoriza y hasta cuándo. Se cambia con `--permitir`, `--autoriza` y `--hasta AAAA-MM-DD` |
| `ariadna exporta` | Guarda el mapa en Markdown en `reports/`. `--output` elige el fichero, sin sobrescribir |

**En pantalla.** `↑↓` mover, `←→` plegar, `Enter` ver y apuntar el resultado, `n` paso, `x` descartar o recuperar, `c` solo caminos, `t` todo, `r` rastro en BLUE, `v` marcar como visto, `a` alcance, `e` exportar, `q` salir. Se refresca al terminar un escaneo.

**Caminos que vuelven.** Si apuntas un acceso nuevo, lo que falló antes en ese equipo y las páginas que pedían permiso se proponen otra vez, con el motivo. Es una regla fija, no una predicción.

**Rastro en BLUE.** Cruza la hora y el destino de cada paso con los espacios de BLUE que pueden leer este laboratorio (`urb blue link add <laboratorio>`). `dejó rastro` significa que hay registros que encajan, `detectado` que además saltó una alerta y `sin rastro en lo importado` que había datos de esa hora y nada encaja. Si no hay datos de esa hora, lo dice. Cada registro solo cuenta para los pasos de su servicio: el de la web, para los puertos web; los accesos por SSH, para los de SSH. Si nada de lo importado puede enseñar ese servicio, dice `sin registros de ese servicio`. Si el paso no cuelga de un puerto ni dice de qué va, nunca sale como `detectado`. Es una coincidencia, no una prueba: cuenta desde media hora antes de apuntar el paso, o desde el paso anterior en el mismo servicio.

**Fuera del alcance** se ve en gris y no se puede tocar desde aquí. El alcance de ARIADNA limita el mapa y `recon web`. `urb red recon` **avisa** si el objetivo está fuera o el permiso ha terminado, pero escanea igualmente. `urb scan` no lo mira.

**Dónde.** `<lab>/ariadna/campaign.json` guarda solo lo que añades tú. Si se daña, URB avisa y no lo toca.

## MÍMIR — la memoria de tu terminal

Responde a «¿cómo era aquel comando?», «¿en qué carpeta estaba?» y «¿dónde apunté aquello?». Busca en los comandos que lanzaste dentro de GOD, RED o BLUE, en tus notas y en tus tareas. Si escribes algo, también en los hallazgos de RED y los casos de BLUE. No usa IA, no sale del equipo y necesita `python3`.

**Formas de llamarlo.** `urb mimir`, `urb god recall` y `urb mim` abren lo mismo, con o sin tilde y en mayúsculas o minúsculas. Dentro de URB basta con `mimir` o `mim`, y en GOD también `recall`. Si ya tienes un comando con ese nombre, URB avisa y queda la forma con `urb`.

| Orden | Qué hace |
|---|---|
| `urb mimir [texto]` | Busca en tus comandos, notas, tareas, hallazgos y casos. Sin texto enseña lo más reciente. Tienen que aparecer todas las palabras, sin importar tildes ni mayúsculas. Una IP se busca exacta: `10.0.0.1` no encuentra `10.0.0.10` |
| `urb mimir --texto [texto]` | Lista en texto, para scripts. `-n N` cambia el límite de 50. Sale con código 1 si no hay resultados |
| `urb mimir -- pausa` | Busca una palabra que también es una orden |
| `urb mimir favorito <M-12>` | Marca o desmarca un comando guardado como favorito |
| `urb mimir borra <M-12>` · `urb mimir borra --todo` | Borra de la memoria un comando guardado, o todos previa confirmación |
| `urb mimir pausa` | Deja de apuntar los comandos que lanzas |
| `urb mimir reanuda` | Vuelve a apuntar los comandos que lanzas |
| `urb mimir estado` | Si la memoria está apuntando, cuántos comandos hay y dónde se guardan |

**En pantalla.** `↑↓` mover, `Enter` dejar el comando escrito, `i` ir a su carpeta, `f` favorito, `x` borrar, `/` buscar, `?` ayuda y `q` salir. `Enter` nunca lanza nada: el comando queda en la línea para que lo revises. En una nota, una tarea, un hallazgo o un caso, `Enter` lo muestra. También funciona con `urb mimir` y desde `urb palette` si los abres en la terminal de GOD, RED o BLUE. Fuera de ella, por ejemplo desde el dashboard, el comando se enseña y se copia al portapapeles si es posible.

**Orden.** Primero los favoritos, después lo que funcionó y por último el resto, siempre de más a menos reciente. Un comando repetido sale una vez, con sus usos y la carpeta donde funcionó por última vez. `✔` significa que alguna vez terminó con código 0, `✘` que siempre ha fallado y `-` que se interrumpió.

**Qué no se apunta.** Lo que empieza por un espacio, lo que parece llevar una clave o un token, las propias búsquedas y la salida de los comandos. El filtro de claves puede fallar en los dos sentidos: si se cuela algo, bórralo con `x`. MÍMIR tampoco importa tu historial anterior ni modifica el de Zsh.

**Lo sensible.** Un laboratorio o espacio marcado como sensible solo sale en la búsqueda si estás dentro: en su carpeta o con él activo en su entorno.

**Dónde está.** En `~/.local/share/urb-tools/mimir/`, solo legible por tu usuario. Se conservan los 20.000 comandos más recientes y todos los favoritos. `urb backup` no incluye esta base, porque puede contener datos delicados.

## JANO — la línea temporal de un caso

Convierte lo que has importado en BLUE en una **línea temporal de hechos**. Cada hecho es una frase con su hora, el motivo si llama la atención (`!`) y los registros de los que sale. Lo escribe el código con reglas fijas: los mismos datos dan siempre los mismos hechos. No usa IA ni la red y necesita `python3`.

**Formas de llamarlo.** `urb jano`, `urb blue timeline` y `urb jan` abren lo mismo. Dentro de URB basta con `jano` o `jan`, y en BLUE también `timeline`. Usa el workspace activo de BLUE.

| Orden | Qué hace |
|---|---|
| `urb jano` | La pantalla: la línea temporal, con teclas para todo lo de abajo (`?` las enseña) |
| `urb jano --texto` | La línea temporal de un caso en texto. `--todo` incluye el ruido y `--filtro` busca palabras |
| `urb jano reloj` | Los relojes y el ajuste propuesto. `SRC-002 aplica` lo acepta, `SRC-002 +120` pone otro y `SRC-002 0` lo quita |
| `urb jano nombra <IP> [nombre]` | Nombre con el que sale un equipo. Los que se ven en DHCP se ponen solos |
| `urb jano historial` | Los relojes y nombres cambiados a mano, con su fecha |
| `urb jano <H-012>` | Por qué llama la atención un hecho y de qué registros sale. Con `--todo`, también las líneas o paquetes originales |

**Teclas de la pantalla.** `Enter` enseña los originales, `w` abre Wireshark, `m` marca, `n` confirma que es actividad normal, `v` crea una regla de VULCANO, `a` acepta, `x` descarta con motivo, `e` guarda evidencia, `s` exporta, `/` filtra, `t` muestra el ruido, `r` corrige un reloj, `c` dice qué cubren los datos y `q` sale. Si no hay ningún caso abierto, lo crea al marcar.

**Historia del caso.** Estas órdenes usan el último caso abierto de BLUE o el que digas con `--caso C-001`.

| Orden | Qué hace |
|---|---|
| `urb jano marca <H-012>` | Añade el hecho a la historia del caso; otra vez, lo quita |
| `urb jano normal <H-012>` | Es actividad normal confirmada; otra vez, lo quita. VULCANO mide con esto las falsas alarmas |
| `urb jano regla <H-012> [nombre]` | Crea una regla de VULCANO con lo que tienen en común sus registros |
| `urb jano acepta <H-012>` | Acepta la sugerencia. En el informe sale como hipótesis |
| `urb jano descarta <H-012> "motivo"` | Descarta la sugerencia. El hecho sigue ahí y el motivo queda en el historial del caso |
| `urb jano evidencia <H-012>` | Guarda en el caso el hecho y sus líneas o paquetes originales, con su SHA-256 |
| `urb jano wireshark <H-012>` | Abre la captura en ese punto y filtra sus paquetes |
| `urb jano exporta [--output historia.md]` | Lo marcado, las hipótesis aceptadas, las evidencias y qué cubren los datos. Nunca pisa un archivo |

La evidencia lleva las líneas y paquetes tal cual, incluido lo que hubiera en un formulario. Trátala como datos sensibles.

**Capturas de red.** `urb blue ingest pcap captura.pcap` lee la captura con `tshark` (`sudo apt install tshark`), sin root y sin resolver nombres. Es opcional: sin él, JANO sigue con los registros. Los paquetes se agrupan en conexiones, consultas DNS y peticiones web. Nunca se guardan el contenido de los formularios ni los valores de los parámetros. Con `--ip`, `--from` y `--to` te quedas con una parte; a partir de 200 MB avisa y pregunta (`--whole` la lee entera).

| Hecho de red | Cuándo llama la atención |
|---|---|
| Escaneo | Un origen prueba muchos puertos o muchos equipos en poco tiempo y casi ninguno contesta |
| Conexión periódica | Mismo destino a intervalos casi iguales |
| Envío grande | Mucho más de lo que ese equipo envía a los demás sitios |
| Entra en otros equipos | SSH, SMB, RDP o WinRM con equipos con los que antes no hablaba |
| Búsqueda de páginas | Muchas páginas distintas y casi todas con error |
| Formulario repetido | Muchos envíos iguales. Si uno recibe una respuesta distinta, «parece que entra» |
| Dominio | Si está en tu lista o si después pasa algo llamativo con él |

«Primera vez» y «lo habitual» se refieren solo a lo que hay en la captura. Con tráfico cifrado se ve con quién se habla, no qué se dice.

**Registro web.** `urb blue ingest web access.log [--host web.example]` lee los registros de Apache y Nginx (`common` y `combined`). Si la misma petición está en la captura y en el registro (IP, método, ruta y 2 segundos de margen), sale una sola vez y marcada `WEB+PCAP`.

**Lo que se hace en el equipo.** De syslog salen las órdenes con `sudo`, los cambios de usuario con `su`, las cuentas creadas o borradas, los cambios de contraseña, la entrada en grupos y las tareas de `cron`. De Windows, cuentas y grupos, servicios y tareas nuevas y el borrado del registro de seguridad. Lo habitual sale resumido; lo que conviene mirar lleva `!` y su motivo. Las demás líneas se cuentan como «sin clasificar» y, si filtras por una palabra que sale en ellas, JANO te dice en cuáles.

**La web y la captura.** Si una petición lleva una orden o la ruta de un fichero del sistema dentro de un parámetro, el hecho sale con `!` y su motivo; se guarda solo esa señal, nunca el valor. Lo que un escáner pide a muchas páginas va en un único hecho. El SSH se reconoce por su saludo, aunque no esté en el puerto 22, y la entrada anónima por FTP sube al resumen. Las fuentes importadas con una versión anterior no tienen estas señales: impórtalas en un espacio nuevo.

**Relojes.** Si el servidor iba adelantado o atrasado, JANO compara las peticiones que están en las dos fuentes y propone el ajuste. No lo aplica solo: se acepta con `urb jano reloj SRC-002 aplica`. La hora original no se toca y el cambio queda en `urb jano historial`.

**Hechos y sugerencias.** Un hecho sale tal cual de los datos: «12 accesos fallidos a srv desde 203.0.113.9». Una sugerencia combina varios indicios y siempre se escribe como `podría ser`, con al menos otra explicación normal. Se cuentan indicios, no porcentajes.

**Tu lista de IP y dominios.** `urb blue iocs add lista.csv` importa un archivo de texto o CSV con una IP, red, dominio o URL por línea; el resto de columnas queda como nota. También entiende direcciones escritas como `hxxp://malo[.]example`. JANO marca lo que coincide y dice de qué lista sale y de qué fecha es. `urb blue iocs list` las enseña y `urb blue iocs remove L-001` quita una. No se consulta ningún servicio de internet.

**Qué cubre.** Al final se ve el tramo de cada fuente, los huecos y lo que no se ha podido leer, situar en el tiempo o clasificar. Que algo no salga no significa que no pasara.

**Límites.** Cuántos fallos son muchos o cuánto dura una ventana está en `config/jano.conf`. Se cambia copiando la clave a `~/.config/urb-tools/jano.conf`. Los hechos se recalculan solos y conservan su número.

## VULCANO — la fragua de reglas

Crea una regla de detección y la prueba contra casos malos y contra tráfico normal **antes** de fiarte de ella. Probar no crea alertas ni toca el caso. No usa IA ni la red y necesita Python 3.11 o posterior.

**Formas de llamarlo.** `urb vulcano`, `urb blue rules` y `urb vul` abren lo mismo. Dentro de URB basta con `vulcano` o `vul`, y en BLUE también `rules`. Usa el workspace activo de BLUE.

| Orden | Qué hace |
|---|---|
| `urb vulcano` | La pantalla: la lista de reglas. `Enter` abre una y `n` crea otra |
| `urb vulcano --texto` | Todas las reglas y su estado |
| `urb vulcano <regla>` | Aciertos, falsas alarmas y qué pasaría con otro número |
| `urb vulcano nueva <regla> <campo=valor> [--veces 20 --segundos 60]` | Crea un borrador; admite varios campos. Sin `--veces`, una vez basta para que salte |
| `urb vulcano cambia <regla> <campo=valor>` | Cambia lo que digas y sube la versión. `codigo=` quita ese campo |
| `urb vulcano prueba <regla>` | Guarda el resultado de probar esta versión |
| `urb vulcano activa <regla>` | Desde ahora crea alertas con `urb blue detect run`. `--sin-probar` activa un borrador |
| `urb vulcano desactiva <regla>` | Deja de crear alertas. Las que hizo siguen ahí |
| `urb vulcano normal <SRC-002>` | Esa fuente entera es tráfico normal; otra vez, lo quita |
| `urb vulcano sigma <regla> [--output regla.yml]` | La exporta en Sigma para convertirla al SIEM que uses |

**Teclas de una regla.** `↑ ↓` eligen, `◄ ►` cambian el número y se ve el efecto al momento, `Enter` escribe un número o enseña qué hizo saltar una muestra, `b` cambia lo que busca, `o` por qué agrupa, `i` el título y la técnica MITRE, `f` marca una fuente como normal, `g` guarda, `p` guarda la prueba, `a` activa y `s` exporta.

**Con qué se prueba.** Con lo que ya has revisado tú. Los hechos marcados en un caso de JANO (`m`) son la muestra mala. Lo confirmado como normal (`n`, o una fuente entera) es la buena. Lo que nadie ha revisado se cuenta aparte y no se llama falsa alarma. Sin muestra normal se lee «no evaluado», nunca un cero.

| Estado | Qué significa |
|---|---|
| `borrador` | Todavía no ha detectado un caso malo, o no se ha visto con tráfico normal |
| `probada` | Ha detectado al menos un caso malo y ha pasado por tráfico normal |
| `activa` | Crea alertas en este workspace |

**Versiones.** Cada cambio sube la versión y vuelve a ser borrador. La que estaba activa sigue funcionando hasta que actives la nueva, y cada alerta conserva la regla y la versión que la creó.

**El archivo.** Una regla es un TOML con datos, sin código. Las de fábrica están en `config/rules/` y las tuyas en `~/.config/urb-tools/rules/`; una tuya con el mismo nombre sustituye a la de fábrica. Si la editas a mano, sube `version`.

```toml
nombre = "web-404-masivos"
titulo = "Muchas páginas que no existen pedidas desde la misma IP"
version = 1
mitre = "T1595.003"
tipo = "muchas"          # o "una": una vez basta
agrupa = "ip"            # ip, equipo, usuario, destino o dominio
veces = 20
segundos = 60

[busca]
fuente = "web"           # windows, linux, web o pcap
codigo = 404
```

Campos de `[busca]`: `fuente`, `evento`, `equipo`, `usuario`, `ip`, `resultado` (`success` o `failure`), `destino`, `puerto`, `dominio`, `metodo`, `ruta`, `codigo`, `bytes_salida`, `bytes_entrada`, `agente` y `mensaje`. Se tienen que cumplir todos. Una lista vale por cualquiera de sus valores, `*` es cualquier texto y los números admiten `">= 500"`. No distingue mayúsculas.

**Sigma.** Las reglas de una vez salen como una regla normal. Las de muchas veces añaden una correlación, que no todos los conversores admiten: se avisa al exportar. En los registros de Linux, que son texto, se buscan palabras.

Que una regla funcione con tus datos no garantiza que funcione en otra red. Por eso se enseña «2 de 2» y no un porcentaje.

## TÁRTARO — una sesión de usar y tirar

Abre una sesión aislada para probar un script o abrir un archivo dudoso **sin que vea los tuyos**. Lo que entra es una copia de solo lectura, la red está cerrada salvo que elijas otra cosa y al terminar se borra todo menos lo que decidas sacar. Funciona sin IA. Necesita Podman, que se usa con tu usuario, sin root.

**No sirve para malware real.** Comparte el kernel con Kali: reduce el riesgo, no lo elimina. Para eso hace falta una máquina virtual aparte, sin red ni carpetas compartidas.

**Formas de llamarlo.** `urb tartaro`, `urb red isolate`, `urb blue isolate` y `urb god isolate` abren lo mismo. Dentro de URB basta con `tartaro` o `isolate`. No hay forma corta, porque `tar` es un programa del sistema.

**La primera vez.** `urb tartaro check` dice qué falta y cómo se arregla.

```bash
sudo apt install podman
urb tartaro image
urb tartaro check
```

| Orden | Qué hace |
|---|---|
| `urb tartaro` | Menú: elige la red y los archivos |
| `urb tartaro check` | Qué perfiles se pueden usar y cómo arreglar lo que falta |
| `urb tartaro image` | Descarga Debian y construye la imagen, con `python3`, `nmap`, `curl` y poco más. Nunca se hace sola |
| `urb tartaro open [archivo]` | Terminal aislada. Admite varios archivos |
| `urb tartaro run [--in archivo] -- <orden>` | Ejecuta una orden y termina con su código; 124 si se acaba el tiempo |
| `urb tartaro list` | Sesiones abiertas y anteriores |
| `urb tartaro export <T-3fa9c1> [--to destino]` | Desde otra terminal, saca resultados de una sesión abierta |
| `urb tartaro clean` | Borra restos de sesiones interrumpidas. No toca las abiertas ni los contenedores ajenos |

**Dentro.** Tus archivos están en `/entrada`, de solo lectura. Lo que quieras conservar, en `/salida`. `/tmp` sirve para trabajar y se borra.

| `--profile` | Con qué puede conectar |
|---|---|
| `closed` (de fábrica) | Nada |
| `model` | Solo el intermediario de URB. Dentro se pregunta con `modelo "¿qué hace este script?"` |
| `lab` | Solo los destinos de `--allow IP:PUERTO`, por TCP. Sin DNS, internet, Kali ni el resto de la red |
| `internet` | Internet, sin Kali ni redes privadas. Pregunta siempre y no admite archivos de laboratorios ni de BLUE |

`--allow` se repite y acepta `10.10.10.5:80,443`, `10.10.10.5:1-1000` y `[fd00::5]:80`. No acepta nombres, este equipo ni tu puerta de enlace. Dentro, `nmap` solo puede hacer escaneos de conexión: `nmap -sT -Pn`. El perfil no cambia con la sesión abierta. Elegir `lab` no autoriza un ataque: el alcance lo pones tú.

**Las comprobaciones.** Antes de ejecutar nada, URB prueba desde dentro que no se ven tus archivos, que no hay privilegios y que los límites y la red son los pedidos. Para saber que no llega a Kali abre un puerto aquí unos segundos e intenta entrar. Si algo no se confirma, la sesión se cancela. `!` avisa de algo que no afecta al aislamiento, como una víctima apagada.

**El modelo.** Usa el motor de `odin ajustes` u otro con `--engine local`. Las claves se quedan fuera, solo se puede preguntar y hay un máximo de preguntas por sesión. Un modelo de fuera de tu equipo pide permiso cada vez. Se apunta cuándo se preguntó y el tamaño, nunca el contenido.

**Los resultados.** Al terminar ves la lista y eliges. `--to` fija el destino: una carpeta, `lab` (`evidence/` del laboratorio activo), `lab:<nombre>` o un caso como `C-001`. Salen solo archivos normales, sin permiso de ejecución y sin pisar nada; los enlaces se rechazan. Junto a ellos queda `tartaro-T-….json` con su SHA-256, la sesión y el perfil; en un caso, esos datos van en una nota. En un script, `--to` exporta todo.

**Datos sensibles.** Un archivo de un laboratorio o espacio marcado como sensible hace sensible la sesión; `--sensitive` lo hace a mano. Entonces no hay internet ni modelos de fuera, y los resultados solo van a un laboratorio o espacio marcado igual.

**Límites.** 512 MB, 1 CPU, 128 procesos, 15 minutos, 256 MB en `/tmp` y 100 MB en `/salida`. Se cambian con `urb config set TARTARO_MINUTES 30`, y también `TARTARO_MEMORY_MB`, `TARTARO_CPUS`, `TARTARO_PROCS`, `TARTARO_TMP_MB`, `TARTARO_OUT_MB` y `TARTARO_MODEL_REQUESTS`. Si se acaba el tiempo, se pierden los resultados.

**Si cierras la terminal de golpe,** la sesión se para y se borra. Si matan a URB, el contenedor se cierra solo al cumplirse el plazo, más cinco minutos; `urb tartaro clean` lo quita antes.

**Lo que se guarda.** `~/.local/share/urb-tools/tartaro/` conserva de las últimas 200 sesiones el perfil, las horas, el estado y qué se exportó. Ni los archivos ni su contenido.

## URB BLUE — análisis SOC offline

`urb blue` abre el perfil BLUE con su propio socket tmux; `urb blue --help`
enumera los comandos. `urb sessions` y `urb config set START_MODE blue` también
admiten este perfil. Dentro de BLUE se pueden usar `workspace`, `ingest`,
`sources`, `iocs`, `events`, `detect`, `alerts`, `cases` y `status` sin prefijo, salvo
conflictos con comandos personales, que se conservan y se anuncian.

Cada workspace se crea en `~/urb-blue` (configurable con `BLUE_DIR`) con una
base SQLite y copias privadas de fuentes y evidencias. `workspace new <nombre>`,
`use <nombre>`, `list` y `status` gestionan el contexto. Los IDs de eventos,
alertas y casos son locales al workspace y no se reutilizan.

Fuera de BLUE utiliza `urb blue workspace`, `urb blue ingest`, `urb blue sources`,
`urb blue events`, `urb blue detect`, `urb blue alerts`, `urb blue cases` y
`urb blue status`.

`ingest windows <archivo> [--tz +01:00]` acepta CSV UTF-8 con cabeceras
`Timestamp,EventID,Host,User,IP,Message`; Timestamp y EventID son obligatorias.
Exporta primero los EVTX a CSV: no se leen ficheros EVTX binarios. Para Linux,
`ingest linux <auth.log> [--tz +01:00] [--year 2026]` admite syslog clásico y
timestamps ISO. Sin año o zona explícita, un timestamp syslog clásico queda sin
normalizar. Las fechas ISO sin zona también requieren `--tz`; los originales se
conservan. La detección exige precisión de segundos; se omiten fechas con más
de seis decimales para evitar truncar precisión. La copia de origen se identifica
mediante SHA-256, y cada evento registra fuente y número de registro. Reimportar
bytes idénticos no crea eventos. Una importación con ajustes temporales distintos
requiere otro workspace. Las importaciones se confirman en una transacción: si
se interrumpen no aparecen como completadas. Las copias van a `sources/` y las
evidencias a `evidence/`; los directorios son privados y las copias de solo lectura.

`events` acepta `--id`, `--user`, `--ip`, `--since` y `--limit`; `--since`
requiere zona, por ejemplo `2026-11-12T10:00+01:00`. `events show E-001`
presenta detalle y procedencia. `sources` muestra las fuentes y los rechazos.

`ingest web <access.log> [--host web.example]` lee registros de Apache y Nginx e
`ingest pcap <captura> [--ip IP] [--from HORA] [--to HORA] [--whole]` lee capturas
de red con `tshark`. Los dos se analizan con [JANO](#jano--la-línea-temporal-de-un-caso)
(`urb jano`), igual que los de Windows y Linux. `iocs add|list|remove` gestiona tus
listas de IP y dominios.

Al abrir un workspace creado con una versión anterior se actualiza su base. Antes se guarda una
copia completa al lado, `blue.sqlite3.v1-<fecha>.bak` (o `v2`); puedes borrarla cuando
compruebes que todo sigue en su sitio.

`detect run` aplica las reglas activas y `detect rules` las enseña. De fábrica solo
está activa `windows_4625`; las demás se prueban y se activan con
[VULCANO](#vulcano--la-fragua-de-reglas) (`urb vulcano`). Si una regla sin activar habría saltado con
tus datos, `detect run` lo dice y da el comando para activarla; no crea la alerta. Las que desactivas tú no se vuelven a ofrecer.
`detect run [--threshold 5] [--window 600]` agrupa fallos Windows 4625 por IP
en ventanas móviles de diez minutos por defecto. Los intervalos de coincidencia
que comparten eventos se fusionan: una ejecución posterior amplía la alerta
existente y una unión conserva el ID menor y marca los demás como fusionados.
Sus IDs y vínculos permanecen consultables. Solo participan eventos con IP y
hora inequívoca. Cada combinación de umbral y ventana se trata como una
configuración distinta: cambiarla puede generar otras alertas. Las alertas
representan coincidencias, no ataques confirmados.

`alerts`, `alerts show A-001` y `alerts status A-001 investigating` permiten
el triaje. `cases new "título"`, `cases list`, `cases show C-001`, `cases link
C-001 --alert A-001`, `cases note C-001 "texto"`, `cases evidence C-001 <ruta>`,
`cases status C-001 <estado>` y `cases close C-001` conservan historial. Estados:
`pending`, `investigating`, `false_positive`, `confirmed` y, para casos, `closed`.

Referencia completa de todos los comandos de URB-Tools: sintaxis, parámetros, valores por defecto, ejemplos, efectos, ficheros y errores frecuentes.

- Ayuda rápida en la terminal: `urb help`, `urb help <tema>`, `urb help red <sección>` o su acceso directo `urb-help`.
- Abrir este manual: `urb manual`. Los flujos completos están en `urb manual examples` ([EXAMPLES.md](EXAMPLES.md)).
- Convenciones: `<valor>` es obligatorio, `[valor]` es opcional y `a|b` significa una cosa u otra.

> Usa URB-Tools solo contra sistemas propios o con autorización explícita por escrito.

### Vincular un laboratorio de RED

BLUE no lee ningún laboratorio de RED hasta que tú lo permites, y el permiso es de cada espacio de BLUE.

| Comando | Qué hace |
|---|---|
| `urb blue link` | Los laboratorios que puede leer este espacio, los retirados y las copias hechas |
| `urb blue link add <laboratorio>` | Permite leer sus hallazgos. Con `--copy`, también copiar sus evidencias |
| `urb blue link show F-001` | Lee un hallazgo del laboratorio vinculado. Dice siempre de dónde sale |
| `urb blue link copy F-001 --case C-001` | Copia al caso las evidencias de ese hallazgo, con su SHA-256 |
| `urb blue link remove <laboratorio>` | Retira el permiso. Lo ya copiado se queda y te dice qué es |

Si dos laboratorios vinculados tienen un `F-001`, pide que elijas con `--lab <laboratorio>`. Un laboratorio se reconoce por su ruta y su fecha de creación: si lo borras y creas otro con el mismo nombre, el nuevo no hereda el permiso. El laboratorio no se modifica.

### Datos sensibles

`urb red lab sensitive on` marca el laboratorio activo y `urb blue workspace sensitive on` el espacio activo. ODÍN no manda nada de ellos a un servicio de fuera, y MÍMIR solo los encuentra estando dentro. Si copias una evidencia de un laboratorio sensible, el espacio de BLUE queda marcado también. Con `off` se quita y sin nada dice cómo está.

## Índice

1. [Instalación y configuración](#1-instalación-y-configuración)
2. [Dashboard y ayuda general](#2-dashboard-y-ayuda-general)
3. [God Mode](#3-god-mode)
4. [URB Red](#4-urb-red)
5. [Laboratorios y objetivos](#5-laboratorios-y-objetivos)
6. [Reconocimiento](#6-reconocimiento)
7. [Scan Manager](#7-scan-manager)
8. [Inventario de servicios](#8-inventario-de-servicios)
9. [Findings, notas y evidencias](#9-findings-notas-y-evidencias)
10. [Sesiones tmux](#10-sesiones-tmux)
11. [Network, Monitor y Logs](#11-network-monitor-y-logs)
12. [CTF](#12-ctf)
13. [Command Engine](#13-command-engine)
14. [Diagnóstico y errores frecuentes](#14-diagnóstico-y-errores-frecuentes)

**Opciones globales** (van antes del comando, por ejemplo `urb --no-color red findings`):

| Opción | Efecto |
|---|---|
| `--no-color` | Sin colores (también con la variable `NO_COLOR`) |
| `--color` | Fuerza los colores aunque la salida no sea una terminal |
| `--ascii` | Usa caracteres ASCII en lugar de Unicode en los recuadros |
| `--no-anim` | Desactiva las animaciones (dashboard, God Mode, URB Red) |
| `-y`, `--yes` | Responde «sí» a las confirmaciones (uso no interactivo) |

**Códigos de salida** comunes: `0` = correcto; `1` = error de ejecución (fichero inexistente, sin laboratorio…); `2` = uso incorrecto (opción o valor inválido); `127` = falta una herramienta (nmap, python3, tmux…); `130` = cancelado con Ctrl+C.

---

## 1. Instalación y configuración

### `./install.sh`
Instala URB-Tools para tu usuario, sin root.

- **Sintaxis:** `./install.sh [--yes] [--no-deps] [--link]`
- **Parámetros:**
  - `--yes`: no pregunta nada (también acepta instalar paquetes).
  - `--no-deps`: no ofrece instalar paquetes del sistema.
  - `--link`: modo desarrollo. `urb` apunta al repositorio y los cambios se aplican al momento.
- **Requisitos:** Bash ≥ 4.4. Obligatorios: `iproute2`, `procps`, `coreutils`, `awk`, `sed`, `findutils` y `ncurses-bin`. Opcionales: `nmap`, `python3`, `tmux`, `zsh`, `fzf`, `figlet`, `curl`, `iputils-ping`, `less` y, para las capturas de JANO, `tshark` y `wireshark`.
- **Efectos:**
  - Copia la aplicación a `~/.local/lib/urb-tools`.
  - Crea los enlaces `~/.local/bin/urb` y `~/.local/bin/urb-help`.
  - Crea `~/.config/urb-tools/urb.conf` si no existe.
  - **No** modifica `.bashrc`, `.zshrc` ni ninguna otra configuración personal. Si `~/.local/bin` no está en el `PATH`, te dice cómo añadirlo.
- **Seguridad:**
  - La versión nueva se prepara y se verifica antes de sustituir la instalada. Si algo falla, se restaura la anterior.
  - Nunca sustituye un `urb` o un `urb-help` que no sean de URB-Tools: con `urb-help` ajeno, simplemente no lo instala.
- **Se puede repetir** cuando quieras: así es como se actualiza (`git pull && ./install.sh`).
- **Ejemplos:** `./install.sh` · `./install.sh --yes --no-deps` · `./install.sh --link`

### `./uninstall.sh`
- **Sintaxis:** `./uninstall.sh [--yes]`
- **Efectos:** borra los lanzadores `urb` y `urb-help` (solo si son de URB-Tools) y `~/.local/lib/urb-tools`.
- **Conserva:** `~/.config/urb-tools`, `~/.local/share/urb-tools` (escaneos y estado) y tus laboratorios (`~/urb-labs`).
- **Sesiones:** si hay una sesión de God Mode o URB Red abierta, avisa, pero **no** la cierra.

### `urb config`
Configuración del usuario: `~/.config/urb-tools/urb.conf`, que se superpone a `config/default.conf`. Solo se leen pares `CLAVE="valor"`; nada se ejecuta.

| Comando | Qué hace |
|---|---|
| `urb config` / `urb config show` | Rutas y configuración efectiva |
| `urb config path` | Rutas que usa URB-Tools |
| `urb config init` | Crea tu fichero a partir de los valores por defecto (nunca sobrescribe) |
| `urb config edit` | Lo abre en `$VISUAL`/`$EDITOR` (si no, `nano` o `vi`) |
| `urb config set CLAVE VALOR` | Cambia un valor en tu fichero (escritura atómica). Si URB no usa ese nombre, lo guarda y avisa |

Claves principales (valores por defecto entre paréntesis):

| Clave | Uso |
|---|---|
| `ANIMATIONS` (`1`) | Animaciones del dashboard, God Mode y URB Red |
| `REFRESH_INTERVAL` (`2`) | Segundos entre refrescos del dashboard (también `Ctrl+L`) |
| `LOGO_STYLE` (`block`), `LOGO_FONT` (`slant`) | Logo incluido o de `figlet` |
| `MENU_ENGINE` (`builtin`) | Menús propios o `fzf` |
| `MENU_MOUSE` (`0`) | Pulsa M en el dashboard para activar o desactivar el clic y la rueda en los menús propios. Inicio, Fin, Re Pág y Av Pág permiten recorrer listas largas. |
| `START_MODE` (`dashboard`) | Qué abre `urb` sin comando: `dashboard`, `god` o `red` (§2) |
| `SCAN_DIR` (`~/.local/share/urb-tools/scans`) | Resultados de `urb scan` fuera de un laboratorio |
| `LABS_DIR` (`~/urb-labs`) | Carpeta de los laboratorios |
| `SCAN_DEFAULT_PROFILE` (`default`), `SCAN_PROFILE_<nombre>` | Perfiles de `urb scan` |
| `SCAN_STATS_EVERY` (`2s`) | Cada cuánto informa nmap de su progreso |
| `RECON_BASE` (`-T4 --open`), `RECON_MOD_<mod>` | Opciones de nmap del Command Engine (§13) |
| `SERVE_PORT` (`8000`), `SERVE_BIND` (`127.0.0.1`) | Valores por defecto de `urb serve` |
| `CHECK_PING_HOST`, `CHECK_DNS_NAME`, `CHECK_HTTP_URL` | Destinos de `urb network check` |
| `DISCOVER_PRIVATE_ONLY` (`1`) | Descubrimiento solo en redes privadas |
| `MONITOR_INTERVAL` (`2`), `MONITOR_PROCS` (`12`) | Monitor |
| `LOGS_LIMIT` (`200`) | Líneas máximas de `urb logs` |
| `AI_LEVEL` (`apagada`), `AI_ENGINE` | IA de ODÍN: `apagada`, `consulta` o `accion`, y el motor. Mejor desde `odin ajustes` |
| `AI_MODEL_CLAUDE_API`, `AI_MODEL_DEEPSEEK`, `AI_MODEL_CLAUDE`, `AI_MODEL_CODEX` | Modelo de cada motor: `claude-haiku-5-5`, `deepseek-flash`, `sonnet` y `gpt-6-luna`. Claude Code también ofrece `haiku`, que gasta menos. Cuidado con los modelos grandes de Codex: agotan el límite del plan |
| `AI_LOCAL_URL` (`http://127.0.0.1:11434`), `AI_LOCAL_MODEL`, `AI_LOCAL_KEEP` (`5m`) | Ollama: dirección, modelo y cuánto sigue cargado sin usarlo |
| `AI_TIMEOUT` (`90`) | Segundos que ODÍN espera una respuesta |
| `GOD_HUD_POSITION` (`top`), `GOD_MOUSE` (`1`) | HUD y ratón de God Mode / URB Red. Con `1` la rueda desplaza la salida y arrastrar copia al portapapeles (xclip/xsel/wl-copy; Shift + arrastrar: selección de QTerminal); con `0` la rueda envía ↑/↓ y recorre el historial de Zsh. Se aplica al abrir o reconectar |

**Precedencia:** valor explícito en el comando > tu configuración > valor por defecto.

### `urb doctor`
Comprueba Bash, sistema, terminal, UTF-8, dependencias (obligatorias y opcionales, con el paquete a instalar) y si `~/.local/bin` está en el `PATH`. Devuelve `1` si falta alguna obligatoria.

### `urb doctor lab`
Dice si está todo listo antes de empezar un laboratorio: laboratorio, objetivo, por dónde se llega a él, nmap, Python, `tshark`, permiso para capturar tráfico, espacio en disco, permiso de escritura y ODÍN. Cada problema trae debajo el comando que lo arregla.
- **Solo mira:** no envía nada al objetivo ni cambia nada en tu equipo. Por eso no sabe si el objetivo responde, y lo recuerda al final.
- **Marcas:** `✔` listo, `!` limita alguna función y `✘` hay que arreglarlo antes de empezar.
- **Código de salida:** `0` si puedes empezar y `1` si falta algo imprescindible.

---

## 2. Dashboard y ayuda general

### `urb`
Abre URB Terminal, el **centro de control**: un dashboard con datos reales (host, SO, IP, gateway, VPN, interfaces, CPU, RAM y disco) desde el que se abren directamente, sin submenús, los entornos de terminal, las herramientas y las opciones del sistema. Qué abre `urb` sin comando lo decide `START_MODE` (por defecto, el dashboard).

| Sección | Tecla | Opción | Qué hace |
|---|---|---|---|
| TERMINAL ENVIRONMENTS | `G` | GOD MODE | Abre una sesión nueva en el directorio actual, igual que `urb god` |
| | `R` | RED MODE | Abre una sesión nueva con el HUD de RED |
| | `B` | BLUE MODE | Abre una sesión nueva con el HUD de BLUE |
| | `Z` | NORMAL SHELL | Tu Zsh de siempre (`zsh -i`, tu `~/.zshrc`, alias, historial), sin tema ni HUD de URB |
| CYBERSECURITY TOOLS | `1`–`5` | RECON, NETWORK, MONITOR, LOGS, CTF | Los módulos de siempre, con los mismos números |
| SYSTEM | `6` | SETTINGS | Configuración |
| | `S` | SESSIONS | Lista las sesiones y permite elegir cuál retomar |
| | `W` | WORKSPACES | Guarda y abre grupos de paneles |
| | `T` | PRODUCTIVITY | Notas, tareas y snippets personales o de un workspace |
| | `P` | PALETTE | Busca acciones y workspaces |
| | `H` | HELP | `urb help` (con `less`) |
| | `Q` / `Esc` | EXIT | Cerrar el dashboard y volver a la terminal |

- **Otras teclas:** `↑↓`/`j k` mover · `Enter`/`→` abrir · `Ctrl+L` refrescar datos. Las letras valen en mayúscula o minúscula.
- **Volver al dashboard:** al salir de lo que abriste vuelves al menú, no se cierra la terminal.

  | Desde | Acción | Resultado |
  |---|---|---|
  | GOD / RED | `Ctrl+B d` (detach) | Vuelves al menú y los programas siguen en marcha. Pulsa `S` para retomar la sesión. |
  | GOD / RED | `exit` / `Ctrl+D` en la última shell | La sesión termina; vuelves al menú. La próxima vez se crea una nueva. |
  | GOD / RED | error al arrancar (falta tmux, servidor caído…) | Se muestra el error, *Press any key to return to the URB dashboard* y vuelves al menú. |
  | NORMAL SHELL | `exit` | Vuelves al menú. |

- **Dentro de tmux:** si `urb` se ejecuta dentro de otra sesión tmux, GOD/RED no se abren (no se anidan) y el menú explica por qué; la Zsh normal y las herramientas siguen disponibles.
- **Terminal:** antes de abrir GOD, RED, la Zsh o la ayuda, el dashboard sale por completo de su pantalla (pantalla principal, cursor visible, `stty` original). Al volver, tras GOD/RED desactiva los modos de informe de ratón que tmux pudiera haber dejado, restaura el `stty` y descarta teclas pendientes. `Ctrl+C`, `Ctrl+\` y `Ctrl+Z` en un programa abierto llegan a ese programa; el dashboard sigue vivo. En el propio menú, `Ctrl+C` sale (código `130`) restaurando la terminal y `Ctrl+Z` se ignora.
- **Tamaño:** mínimo 50×12. Alineado arriba a la izquierda; con poco alto se ocultan primero los paneles de información y el menú se desplaza (indicadores `↑ more` / `↓ more`) en lugar de recortar opciones. Desde 100 columnas, menú y paneles lado a lado.
- **Requisitos:** una terminal interactiva. Sin terminal, termina con el código `1` y sugiere comandos no interactivos. GOD/RED necesitan `tmux` ≥ 3.0 y `zsh`; la Zsh normal, `zsh`.
- **Alias:** `urb dashboard` (abre siempre el menú, sea cual sea `START_MODE`), `urb tui`.

### Modo de inicio (`START_MODE`)

```bash
urb config set START_MODE dashboard   # por defecto: el menú principal
urb config set START_MODE god         # 'urb' entra directamente en GOD (como 'urb god')
urb config set START_MODE red         # 'urb' entra directamente en RED (como 'urb red')
```

- Con `god`/`red`, un detach o un `exit` te devuelven a tu terminal (igual que `urb god`/`urb red`); `urb dashboard` sigue abriendo el menú.
- Si el entorno no puede abrirse (falta tmux, estás dentro de otro tmux…), se informa y se abre el dashboard con el motivo en la línea de estado.
- `urb config set` solo acepta `dashboard`, `god` o `red` (código `2` en otro caso; `blue` aún no está disponible). Si el fichero contiene otro valor (editado a mano), `urb` lo indica y abre el dashboard. El valor es un dato: nunca se ejecuta.

### `urb help` · `urb-help`
- **Sintaxis:** `urb help [tema [sección]]`. Es equivalente a `urb-help [tema [sección]]`: `urb-help` es solo un acceso directo que ejecuta `urb help` (misma ayuda, sin duplicados).
- **Temas:** `scan`, `network`, `monitor`, `logs`, `ctf`, `config` (también `doctor`), `god`, `red`, `sessions`, `serve` y `manual`.
- **Secciones de `red`:** `shell`, `lab`, `target`, `recon`, `scans`, `services`, `findings`, `notes` y `context`.
- **Ejemplos:** `urb help red scans` · `urb-help red recon` · `urb-help serve`
- **Error:** con un tema inexistente devuelve el código `2` y la lista de temas.

### `urb manual`
- **Sintaxis:** `urb manual [commands|examples|atajos|path]` (`keys` y `shortcuts` son alias de `atajos`)
- **Efecto:** abre este manual, `EXAMPLES.md` o `ATAJOS.md` (atajos de teclado de QTerminal, tmux y Zsh) con `less`. Si no hay terminal o falta `less`, muestra la ruta del fichero. `path` imprime las tres rutas.
- **Alias:** `urb man`.

### `urb version`
Muestra `URB-Tools <versión>`.

---

## 3. God Mode

### `urb god`
Convierte la ventana de terminal en un espacio de trabajo avanzado: una **Zsh real** (carga tu `~/.zshrc` sin modificarlo) dentro de un tmux propio, con HUD (CPU, RAM, IP, VPN, Git) y prompt URB.

| Comando | Efecto |
|---|---|
| `urb god` | Abre una sesión nueva de God Mode en el directorio actual |
| `urb god --no-anim` | Sin animaciones |
| `urb god --status` | Lista las sesiones de God Mode |
| `urb god --kill [sesión] [--yes]` | Termina una sesión (pregunta si hay programas en marcha) |
| `urb god --check` | Comprueba `tmux` (≥ 3.0) y `zsh` |
| `urb god --help` | Ayuda |

- **Requisitos:** `tmux` ≥ 3.0 y `zsh`. Sin ellos, el código de salida es `127` y el resto de URB-Tools funciona igual.
- **Dentro de God Mode:**
  - `exit` cierra la shell. Si era la última, la sesión termina.
  - `Ctrl+B d` **desconecta** y deja los programas en marcha. Retoma la sesión con `urb sessions attach god [sesión]` o con `S` en el dashboard. Cerrar la ventana también desconecta.
  - `Ctrl+B c` abre una ventana nueva, y `Ctrl+B %` / `Ctrl+B "` dividen el panel.
- **Al salir**, URB dice cómo terminó la conexión: «Detached», «Session ended…» (exit, Ctrl+D o cierre) o «tmux server ended unexpectedly» (código `1`).
- **Aislamiento:** servidor tmux propio (socket `urb-god`), que nunca lee tu `~/.tmux.conf`. Si ya estás dentro de otro tmux, se niega a anidarse (código `1`).
- **Ficheros:**
  - Lee `godmode/` y la caché de CPU del HUD (`$XDG_RUNTIME_DIR/urb-god-$UID/`).
  - No escribe en tu configuración.
  - El historial de comandos va a tu `HISTFILE` habitual.
- **Configuración:** `GOD_HUD_POSITION`, `GOD_MOUSE` y `ANIMATIONS`.
- **Ratón** (`GOD_MOUSE=1`, por defecto): la rueda desplaza la salida del panel (vuelves al prompt al bajar del todo o con `q`); en programas a pantalla completa (`less`, `vim`) les llega como flechas. Para copiar: **arrastra**; al soltar va al portapapeles y queda marcado (clic, `q` o `Esc` vuelven al prompt). Necesita `xclip`, `xsel` o `wl-copy`. **Shift + arrastrar** usa la selección de QTerminal.
- **Relacionados:** `urb red` y `urb sessions`.

---

## 4. URB Red

### `urb red`

Dentro de la shell del perfil RED se pueden usar estos comandos contextuales,
con los mismos argumentos, opciones, salida y códigos que la CLI completa:

| Comando corto | Equivalente |
|---|---|
| `scan ...` | `urb red recon ...` |
| `recon ...` | `urb red recon ...` |
| `services ...` | `urb red services ...` |
| `scans ...` | `urb red scans ...` |
| `findings ...` | `urb red findings ...` |
| `flags ...` | `urb red flags ...` |
| `notes ...` | `urb red notes ...` |
| `target ...` | `urb red target ...` |
| `lab ...` | `urb red lab ...` |
| `status ...` | `urb red status ...` |
| `report ...` | `urb red report ...` |

Por ejemplo, `scan quick versions --dry-run`, `findings show F-001` y
`lab use demo`. Los atajos admiten el mismo autocompletado que `urb red`.
Si un nombre ya es un comando, alias, función o reservado de Zsh, RED lo
conserva y avisa: utiliza la sintaxis completa indicada en el aviso. Fuera de
RED no se instalan estos atajos. `urblab` sigue cambiando el directorio de la shell.

### Flujo de investigación RED

`urb red findings link F-001 --service 8080` vincula el hallazgo con una
observación del inventario. Si el puerto es ambiguo, especifica
`host:puerto/protocolo`. `urb red findings show F-001` muestra las claves y
`urb red findings unlink F-001 --service host:puerto/protocolo` elimina el
vínculo incluso si la observación ya no está disponible. La relación conserva
solo la clave, no copia datos del servicio ni implica una vulnerabilidad.

`urb red scans diff S-001 S-003` compara los XML existentes sin escanear: muestra
hosts, cambios explícitos de estado, servicio y versión, y puertos no observados.
Una ausencia no equivale a cerrado; perfiles distintos o resultados parciales
limitan la comparación.

`urb red report preview` muestra Markdown basado en los datos del laboratorio.
`--map` añade el mapa de ARIADNA. Antes de sacarlo, avisa de los hallazgos sin
ninguna evidencia.
`urb red report generate [--output <ruta>] [--map]` crea un informe nuevo: por defecto
en `reports/` con nombre temporal único. Nunca sobrescribe un destino existente
ni el `report.md` editable. Los informes y la comparación requieren Python 3
con su biblioteca estándar y no hacen conexiones de red.
Perfil para laboratorios sobre la misma infraestructura de God Mode:

- Tema rojo y etiqueta `URB RED`.
- HUD con laboratorio, objetivo, VPN e IP (y CPU, RAM y sesiones activas en ventanas anchas).
- Prompt `╭─[RED]─[lab ▸ objetivo]─[ruta]`.
- Sesión tmux **propia** (socket `urb-red`): no interfiere con God Mode.

| Comando | Efecto |
|---|---|
| `urb red` | Abre una sesión nueva de URB Red |
| `urb red --no-anim` | Sin animaciones |
| `urb red --kill [sesión] [--yes]` | Termina la sesión de URB Red elegida |
| `urb red --session` | Estado de la sesión |
| `urb red --check` | Dependencias |
| `urb red status` | Laboratorio (y de dónde sale), ruta, objetivo, escaneos (último completo), resumen de hallazgos, VPN y sesión |

- **`urblab [nombre]`:** función de la Zsh de RED que cambia el directorio **de esa misma shell** al laboratorio (el del directorio actual, el seleccionado o el indicado). Fuera de RED no existe.
- **`$target`:** en la Zsh de RED vale el objetivo del laboratorio, para las herramientas que URB no lanza: `nc $target 60000`, `ssh -p 22222 usuario@$target`. Cambia al cambiar de laboratorio u objetivo. Si no hay objetivo, avisa y la orden no se lanza. Si le das otro valor, se respeta hasta que cambies de laboratorio u objetivo.
- **Contexto:** el laboratorio sale del **directorio actual** (un `.urb-lab` en él o en un padre) y, si no hay, del **seleccionado** con `urb red lab use`.
- **Requisitos:** los de God Mode para la shell; `nmap` para `recon` y `python3` para `services`.
- **Relacionados:** las secciones 5 a 9.

---

## 5. Laboratorios y objetivos

Un laboratorio es una carpeta con `scans/`, `exploits/`, `evidence/`, `notes/notes.md`, `report.md` y el marcador `.urb-lab` (`name=`, `created=`, `target=`). `urb ctf` y `urb red` comparten laboratorios.

### `urb red lab new <nombre> [--target <ip|host>] [--dir <base>]`
- **Efectos:** crea el laboratorio en `LABS_DIR` (`~/urb-labs` por defecto) o en `--dir`, y **lo selecciona** (`~/.local/share/urb-tools/state/active-lab`).
- **Si ya existe**, completa lo que falte sin sobrescribir nada. Si ya tenía un objetivo distinto, lo **conserva** y avisa.
- **Nombre:** letras, números, `.`, `_` y `-`, con un máximo de 64 caracteres (sin `..`). Un nombre o un objetivo no válidos devuelven el código `2`.
- **Ejemplo:** `urb red lab new htb-lame --target 10.10.10.3`

### `urb red lab use <nombre>` · `urb red lab list` · `urb red lab path [<nombre>]`
- `use`: selecciona un laboratorio existente. Si no existe, devuelve `1`.
- `list`: lista los laboratorios con su objetivo y número de escaneos, e indica cuál está seleccionado. Avisa si la selección ya no es válida.
- `path`: imprime la ruta del laboratorio actual o del indicado (es lo que usa `urblab`).

### `urb red target set <ip|host>` · `urb red target show`
- **Efecto de `set`:** guarda el objetivo principal en el `.urb-lab` del laboratorio actual, con escritura atómica y conservando las demás claves.
- **Valores admitidos:** IPv4, IPv6, CIDR, rango (`10.0.0.1-20`) o nombre de host. Nada que empiece por `-`.
- **`show`:** sin objetivo, devuelve `1`.
- **Ejemplo:** `urb red target set 10.10.10.3`

---

## 6. Reconocimiento

### `urb scan <objetivo> [opciones]`
Escaneo nmap con perfiles, progreso **real** (el que informa nmap) y resultados guardados.

| Opción | Valor por defecto | Efecto |
|---|---|---|
| `-P`, `--profile <nombre>` | `default` (`SCAN_DEFAULT_PROFILE`) | Perfil `SCAN_PROFILE_<nombre>` |
| `-p`, `--ports <spec>` | — | `22` · `22,80` · `1-1024`. Sustituye a los puertos que elija el perfil |
| `-o`, `--output <dir>` | la carpeta `scans/` del laboratorio actual o `SCAN_DIR` | Carpeta de resultados |
| `--no-save` | — | No conserva ficheros |
| `--sudo` | — | Ejecuta nmap con sudo sin preguntar |

- **Subcomandos:** `urb scan profiles` (perfiles configurados) y `urb scan results` (resultados guardados).
- **Perfiles por defecto:**
  - `quick` (`-T4 -F --open`)
  - `default` (`-sV -T4 --open`)
  - `full` (`-sV -sC -p- -T4 --open`)
  - `stealth` (`-sS -T3 --open`)
  - `udp` (`-sU --top-ports 50 -T4 --open`)
  - `os` (`-O -sV -T4 --open`)

  `stealth` es un escaneo SYN (`-sS`): **no** hace el escaneo indetectable.
- **Root:** los perfiles con `-sS`, `-sU` u `-O` lo necesitan. URB pregunta si usar sudo (o usa `--sudo`), y solo nmap se ejecuta como root.
- **Ficheros:** `<objetivo>_<perfil>_<AAAAMMDD-HHMMSS>.{nmap,xml,gnmap}`. Dos escaneos en el mismo segundo no se sobrescriben (sufijo `-2`). El `.log` solo se conserva si nmap falla.
- **Errores:** sin objetivo, con un objetivo, perfil o puertos inválidos → `2`; falta nmap → `127`; Ctrl+C → `130` (los resultados parciales quedan guardados).
- **Ejemplos:** `urb scan 10.10.10.5 --profile quick` · `urb scan 192.168.56.0/24 -p 22,80,443`

### `urb red recon initial [--target <ip|host>]`
- **Efecto:** ejecuta el perfil `default` (`-sV`) contra el objetivo del laboratorio y guarda los resultados en su carpeta `scans/`.
- **Antes de escanear** muestra el laboratorio, el objetivo y su procedencia. **Después**, el diagnóstico y el ID `S-NNN` del escaneo.
- **`--target`** se usa solo en esa ejecución: no cambia el objetivo guardado.
- **Errores:** sin laboratorio o sin objetivo → `1`; objetivo inválido → `2`.

### `urb red recon web [--port N] [--links] [--wordlist FICHERO] [--threads N] [--pages N] [--rate N] [--dry-run]`
Busca las páginas de los servicios web del objetivo: sigue los enlaces desde la portada y prueba nombres corrientes con gobuster. Apunta páginas, formularios y tecnología para el mapa de [ARIADNA](#ariadna--el-mapa-de-la-auditoría).

- **También lo que no está enlazado.** Si están `gobuster` y `common.txt` (`sudo apt install gobuster dirb`), prueba además los nombres de esa lista, unas 4600 peticiones por servicio, y enseña la orden exacta. Sin ellos, sigue solo los enlaces y lo dice. `--links` no prueba nombres.
- **Lista y velocidad.** `--wordlist FICHERO` y `--threads N` (10 de fábrica, hasta 50) valen para esa vez. `WEB_WORDLIST` y `WEB_THREADS`, en `urb config`, para siempre.
- **Solo mira.** Hace peticiones `GET` al objetivo del laboratorio, en el mismo equipo y puerto. No envía formularios y no inicia sesión. Lo que parece cerrar la sesión o borrar algo se apunta sin abrirlo.
- **Topes.** 50 páginas por servicio (`--pages`, hasta 200), 5 peticiones por segundo (`--rate`, hasta 20) y 2 minutos al seguir enlaces; 15 minutos con gobuster.
- **Qué servicios.** Los que nmap vio como web. `--port N` elige uno, aunque nmap no lo haya visto. `--dry-run` enseña qué haría sin enviar nada.
- **Alcance.** Se niega si el permiso terminó o si la IP queda fuera. Para una dirección pública hay que apuntar antes quién lo autoriza.
- **Dónde.** `<lab>/scans/web/W-001.json`. Guarda los nombres de los parámetros, nunca sus valores.
- **Límites.** No ejecuta JavaScript y acepta certificados sin validar, como los de un laboratorio.
- **Errores:** sin web, fuera del alcance o sin respuesta → `1`; opción inválida → `2`; Ctrl+C → `130`, y conserva lo visto.

### `urb red recon <modificador>... [--target <ip|host>] [--sudo] [--dry-run]`
Reconocimiento con el **Command Engine**: los modificadores se combinan en cualquier orden. Detalle completo en la [§13](#13-command-engine).

### Diagnóstico de escaneos
Cuando nmap falla o no encuentra el host, `recon` añade un bloque **DIAGNOSIS** basado solo en lo que nmap ya ha escrito (sin pings ni reintentos):

- `confirmed`: nmap lo ha informado explícitamente. Casos reconocidos: nombre no resoluble (falta la entrada en `/etc/hosts`), se necesita root, red inalcanzable.
- `possible`: es una hipótesis. Por ejemplo, «Host seems down» **no** demuestra que el host esté apagado: puede bloquear el ping o la VPN puede estar caída (prueba `nmap -Pn <objetivo>`).
- `unknown`: causa no reconocida; indica la ruta del `.log`.

---

## 7. Scan Manager

### `urb red scans [list]`
- **Muestra:** los escaneos del laboratorio con su ID estable (`S-001`…), fecha, objetivo, perfil (o combinación de modificadores), estado y ficheros.
- **Estados:**
  - `complete`: terminó correctamente.
  - `incomplete`: se interrumpió (el XML no tiene `<finished>`).
  - `failed`: nmap dio un error.
  - `partial`: faltan ficheros.
  - `missing`: ya no existen sus ficheros, pero el ID se conserva.
- **Ficheros:** el índice es `<lab>/scans/.index` (`S-NNN|base|epoch`) y solo crece. Los escaneos que ya existían se indexan la primera vez por orden temporal.
- **Hora:** la del nombre del fichero; si no la hay, la de `start=` del XML; como último recurso, la fecha de modificación.
- **Recuperación:** las líneas dañadas del índice se ignoran con un aviso. Si se borra el índice, se reconstruye desde los ficheros, **pero los IDs pueden no coincidir con los anteriores**. Las evidencias guardan rutas, no IDs, así que no se rompen.
- **Nunca ejecuta nmap.**

### `urb red scans show [latest|S-NNN]`
Muestra la fecha, el objetivo, el perfil, el estado, los ficheros con su tamaño y la tabla de puertos del escaneo.

- `latest` es el escaneo **completo** más reciente: los interrumpidos o fallidos no cuentan.
- Errores: referencia inválida → `2`; ID inexistente o ningún escaneo completo → `1`.

---

## 8. Inventario de servicios

### `urb red services [list] [--all]` · `urb red services show <ref>` · `urb red services refresh`
- **Qué es:** el inventario de lo que nmap observó, construido a partir de los **XML** de nmap (la única fuente de verdad).
- **Analizador:** Python 3 con solo la biblioteca estándar. Solo lee ficheros: **no genera tráfico de red**.
- **Qué muestra:**
  - Por defecto, solo los puertos `open`; `--all` incluye todos los estados.
  - Una fila por `host + puerto + protocolo` (TCP y UDP por separado), con la **observación más reciente**.
  - Si un escaneo posterior vio el puerto cerrado, deja de aparecer como abierto. Si un escaneo posterior no lo incluyó, **no** se da por cerrado.
  - Los datos que nmap no informó aparecen como `unknown`. Una `*` indica que vienen de un escaneo parcial o incompleto.
- **`show <ref>`:** `8080`, `8080/udp`, `10.10.10.3:8080` o `10.10.10.3:8080/tcp`. Muestra el estado actual (y de qué escaneo sale), la versión, cuándo se vio por primera vez y el historial (`S-001=open S-003=closed`). Debajo, entero, lo que dijeron los scripts de nmap en ese puerto; al terminar `urb red recon ... scripts` sale en una línea por puerto, y también está en ARIADNA. Es texto de la máquina atacada: se enseña sin controles de terminal.
- **`ssh?`:** la interrogación es la duda de nmap. Solo supone el servicio por el número de puerto.
- **Caché `<lab>/scans/.services`:**
  - Se reconstruye **solo** al ejecutar `urb red services` y solo si cambió algún XML o el índice. `refresh` la fuerza.
  - Si el analizador falla, se conserva el inventario anterior.
- **XML defectuosos:** un XML truncado aporta los hosts completos que se llegaron a leer; uno inválido se ignora con un aviso. Ninguno afecta a los demás.
- **No es un hallazgo:** un puerto abierto es inventario, nunca crea un finding automáticamente.
- **Errores:** falta `python3` → `127`; referencia inválida → `2`; servicio inexistente → `1`.

---

## 9. Findings, notas y evidencias

Ficheros: `<lab>/findings/F-NNN.finding`, uno por hallazgo, en formato `clave=valor` que se lee como datos; `findings/.seq` (contador) y `notes/notes.md` (notas generales).

### `urb red findings [list]`
Lista compacta con el ID, el estado y el título, más un resumen (`3 findings · 1 pending · …`). Los ficheros dañados aparecen como `damaged`.

### `urb red findings add "<título>" [--desc "<texto>"] [--status <estado>]`
- **Efecto:** crea `F-NNN` con un ID estable y monótono: los números borrados no se reutilizan mientras `.seq` esté íntegro.
- **Concurrencia:** está protegido; un hallazgo nuevo nunca sobrescribe otro.
- **Textos:** el título admite hasta 120 caracteres y la descripción hasta 1000. No se admiten saltos de línea, tabuladores ni otros caracteres de control (código `2`).

### `urb red findings show F-NNN`
Muestra el estado, las fechas, el laboratorio, la descripción, las notas con hora, las evidencias (marcando las ausentes) y el historial de cambios de estado.

### `urb red findings status F-NNN <estado>`

| Estado | Significado |
|---|---|
| `pending` | Pendiente de revisar |
| `investigating` | En curso |
| `suspected` | Hipótesis: hay indicios, sin verificar (alias `potential`) |
| `confirmed` | Verificado con evidencia. **No implica necesariamente una vulnerabilidad** |
| `discarded` | Hipótesis comprobada y refutada |
| `checked` | Comprobación realizada sin hallazgo (alias `completed`) |

Cada cambio queda en el historial. Un estado inválido devuelve `2`, y repetir el estado actual no cambia nada.

### `urb red findings note F-NNN "<texto>"`
Añade una nota con marca temporal al hallazgo (hasta 1000 caracteres, de una línea).

### `urb red findings evidence F-NNN <fichero>` · `… --scan <latest|S-NNN>`
- **Qué guarda:** una **referencia** al fichero, nunca una copia. URB no lo lee, ejecuta, mueve ni modifica.
- **Reglas de ruta:**
  - El fichero debe existir, ser un fichero normal y estar **dentro del laboratorio**.
  - Una ruta relativa se busca primero desde el directorio actual y después desde la raíz del laboratorio.
  - Se resuelven los enlaces simbólicos: los que salen del laboratorio y las rutas externas se rechazan (código `2`). Si necesitas un fichero de fuera, cópialo antes a `evidence/`.
- **`--scan`:** asocia el `.nmap` del escaneo indicado; `latest` es el último escaneo completo.
- **Duplicados:** se detectan aunque se escriban de otra forma; se informa y no se añaden.
- **Ejemplos:** `urb red findings evidence F-001 --scan latest` · `urb red findings evidence F-001 evidence/http.txt`

### `urb red flags [NOMBRE…]`
- Busca flags de CTF en los ficheros del laboratorio (escaneos, notas, evidencias, capturas) y dice en qué fichero y línea está cada una.
- De fábrica, `FLAG{}`, `THM{}` y `HTB{}`, sin distinguir mayúsculas y también escritas `FLAG:{…}`. `urb red flags CTF` busca `CTF{}`.
- Solo lee. No sigue enlaces y no mira ficheros ocultos ni de más de 200 MB.

### `urb red notes` · `urb red notes add "<texto>"` · `urb red notes edit`
- Notas generales del laboratorio en `notes/notes.md`, el mismo fichero que crea `urb ctf`.
- `add` añade `- AAAA-MM-DD HH:MM:SS  texto` sin perder lo que ya había (escritura atómica).
- `edit` abre el fichero en tu editor.

### Integridad y concurrencia
- **Escrituras:** todas son atómicas y protegidas por un bloqueo del laboratorio (`<lab>/.urb-lock`). Los bloqueos abandonados se detectan y se liberan, y si el bloqueo está ocupado, URB espera unos 10 s antes de fallar con un mensaje claro.
- **Ficheros dañados:** se muestran, pero no se modifican.
- **Claves desconocidas:** se conservan (por ejemplo `port=` o `service=`, reservadas para futuras integraciones).

---

## 10. Sesiones tmux

### `urb sessions [list]`
- Muestra una fila por sesión de `god`, `red` o `blue`, con nombre, estado, ventanas, paneles, clientes y socket.
- **Estados:**
  - `attached`: con una terminal conectada.
  - `detached`: en segundo plano; los programas siguen.
  - `none`: no hay sesión.
  - `error`: tmux no ha respondido (se muestra el mensaje).
- **Consultar nunca crea sesiones.**

### `urb sessions info <perfil> [sesión]` · `urb sessions attach <perfil> [sesión] [--no-anim]` · `urb sessions kill <perfil> [sesión] [--yes]`

- Usa el nombre de la columna `SESSION`. Si el perfil tiene una única sesión, puedes omitir el nombre. Si hay varias, el comando devuelve `2` hasta que indiques una.
- `info`: muestra la hora de creación, los paneles (comando y directorio) y los clientes conectados.
- `attach`: **solo reconecta**. Si no hay sesión, devuelve `1` y no crea ninguna.
- `kill`: pide confirmación **siempre** (salvo `--yes`) y cierra la sesión elegida.

### `urb sessions menu` · `Ctrl+B s` · `sessions`
- Árbol plegable por perfil, con el color de cada uno (GOD dorado, RED rojo, BLUE azul). Se refresca cada 2 s.
- **Teclas:**
  - `↑↓` mover.
  - `Enter` entrar, o plegar el perfil.
  - `←→` plegar o desplegar.
  - `n` sesión nueva del perfil.
  - `x` cerrar, con confirmación `y`.
  - `r` refrescar, `q` salir.
- **Dentro de una sesión URB** (`Ctrl+B s` o el comando `sessions`): se abre como ventana flotante (tmux ≥ 3.2).
  - Mismo perfil: `switch-client`.
  - Otro perfil: desconecta la actual (sigue viva) y entra en la elegida en la misma terminal.
- **Fuera de tmux:** `urb sessions menu` y la tecla `S` del dashboard. `Enter` reconecta y `n` abre el perfil.
- Si ya tienes una función o alias `sessions`, se respeta y se avisa al abrir la shell. Usa `Ctrl+B s` o `urb sessions menu`.

### `urb layout [N]` · `urb layout {show|edit|reset} [N]`

Abre una pestaña nueva de QTerminal con entre 2 y 9 paneles. En cada uno hace `cd` a su carpeta y ejecuta su comando. Sin número se usa la disposición de 4 paneles.

- `2` abre GOD y `urb dashboard` para elegir un modo. `3` abre GOD, RED y BLUE.
- `4` abre Claude arriba a la izquierda, BLUE arriba a la derecha, GOD abajo a la izquierda y RED abajo a la derecha. `5` añade `urb dashboard` a esos cuatro. Del `6` al `9` se añaden shells normales.
- Cada tamaño tiene su propio fichero en `~/.config/urb-tools/`. Para 4 paneles, `layout.conf` conserva las posiciones `tl`, `tr`, `bl` y `br`. Para los demás, `layout-N.conf` usa las posiciones `1` a `N`, en el orden en que se crean los paneles.
- Escribe una línea por panel con `<posición> <carpeta> <comando>`. `.` usa la carpeta actual, `~` se expande y las carpetas con espacios van entre comillas dobles. Usa `-` para dejar solo la shell.
- `urb layout show 5` imprime la configuración de 5 paneles, `urb layout edit 5` la abre con `$VISUAL` o `$EDITOR` y `urb layout reset 5` la restaura. Sin número, los tres operan sobre `layout.conf`.
- Requisitos: QTerminal y `busctl`. Se puede lanzar desde dentro de GOD/RED/BLUE; la pestaña se abre en esa ventana.
- Errores: sin QTerminal en D-Bus → `only works in QTerminal` (código 1); si un panel no se pudo preparar, se avisa cuál.
- `urb sessions popup` es el lanzador interno que usan `Ctrl+B s` y `sessions`.

### `urb layout <ventana> <ventana>…`

Abre una pestaña con las ventanas que digas, entre 2 y 9, sin tocar ningún fichero. Se colocan de izquierda a derecha y de arriba abajo, en la carpeta en la que estás.

- Valen `god`, `red`, `blue`, `claude`, `codex`, `urb` (el dashboard) y `zsh` (solo la shell). Se pueden repetir: `urb layout claude god red blue`, `urb layout red red blue`.
- Con un número delante, se repite la última hasta llegar a él: `urb layout 3 god red` abre GOD, RED y RED.
- Un nombre que no existe, o más nombres que paneles, avisa y no abre nada. Con una sola ventana te recuerda `urb layout add`.

### `urb layout add <god|red|blue|claude|codex>`

Añade un panel debajo del activo en la misma pestaña de QTerminal. Arranca `urb god`, `urb red`, `urb blue`, `claude` o `codex` en la carpeta desde la que lo lanzas. Puedes usarlo desde una shell normal de QTerminal o desde una sesión de URB abierta allí. Claude y Codex necesitan sus respectivas CLI disponibles en la shell nueva.

---

## 11. Network, Monitor y Logs

### `urb network [acción]`

| Acción | Efecto |
|---|---|
| `summary` (por defecto) | Nombre de host, IP, gateway, VPN, DNS e interfaces |
| `interfaces` | Estado, MAC, IPv4 e IPv6 |
| `routes` · `gateway` | Tabla de rutas · gateway y si responde |
| `connections [--listen\|--established]` | Sockets TCP/UDP (`ss`) |
| `discover [<CIDR>] [--sudo] [--force]` | `nmap -sn`. Solo redes privadas y prefijos de `/16` o más, salvo `--force`. Sin CIDR, usa tu red local. `--sudo` permite el descubrimiento ARP |
| `ping <host> [-c N]` | Conectividad (de 1 a 100 paquetes) |
| `check` | Gateway, Internet, DNS y HTTPS (destinos configurables) |

### `urb monitor`
- `urb monitor`: monitor a pantalla completa (`q` para salir, `s` para ordenar por CPU o memoria). Admite `--interval N` y `--procs N`.
- `urb monitor --once`: una instantánea en texto.
- `urb monitor --history`: gráficas de CPU y RAM. **H** alterna entre gráficas y procesos. **Espacio** pausa o reanuda el muestreo. La media y el pico corresponden al tramo visible, con las muestras más recientes a la derecha. Se guardan hasta 120 muestras en memoria hasta salir. No crea ficheros ni deja procesos en segundo plano.
- `urb monitor procs [-n N]`: procesos que más CPU consumen.

El `%CPU` de los procesos es la media durante toda su vida (`ps`), no el consumo instantáneo.

### `urb logs [acción] [filtros]`
| Acción | Efecto |
|---|---|
| `summary` (por defecto) | Resumen de accesos y errores |
| `auth` | Autenticación: accesos correctos, intentos fallidos y uso de sudo |
| `ssh` | Accesos e intentos fallidos por SSH |
| `errors` | Errores del sistema |
| `search` | Busca con los filtros en todos los registros |

- **Filtros:**
  - `--since` y `--until`: `AAAA-MM-DD`, `"AAAA-MM-DD HH:MM"`, `today` o `yesterday`.
  - `--user`, `--ip` y `--grep` (texto literal, sin distinguir mayúsculas).
  - `-n N`: las últimas N coincidencias.
  - `--file RUTA`: analiza un log concreto.
  - `--sudo`: lee los logs con sudo, solo para leerlos.
- **Fuentes:** `/var/log/auth.log` y `syslog`, o journald.
- **Permisos:** para leer los logs del sistema sin sudo hay que estar en el grupo `adm` o `systemd-journal`.

---

## 12. CTF

### `urb ctf new <nombre> [--dir BASE] [--target IP]` · `urb ctf list [--dir BASE]` · `urb ctf path <nombre>`
- Crea la estructura de laboratorio (la misma de la §5), pero **no** la selecciona: para eso está `urb red lab use`.
- `path` permite entrar en el laboratorio: `cd "$(urb ctf path box)"`.
- Si dentro de un laboratorio ejecutas `urb scan`, los resultados van a su carpeta `scans/`.

---

## 13. Command Engine

Capa de productividad. Los comandos se describen como **datos** en `commands/*.spec`, de los que salen el análisis de argumentos, la validación, la ayuda (`urb help red recon`, `urb help serve`) y el autocompletado.

**Reglas comunes:**
- Los **modificadores** (palabras sin `--`) van en cualquier orden y se normalizan al orden de la especificación: `quick versions` = `versions quick`, que generan **exactamente** el mismo comando.
- Un modificador desconocido, repetido o incompatible con otro devuelve el código `2` con un mensaje claro.
- Las **opciones con valor** se escriben siempre como `--opción valor`: `--opción=valor` se rechaza con una pista.
- **Precedencia:** valor explícito > tu configuración > valor por defecto.

### `urb red recon <modificador>... [--target <ip|host>] [--sudo] [--dry-run]`

| Modificador | Grupo | Opciones de nmap (configurables) | Notas |
|---|---|---|---|
| `quick` | ports | `RECON_MOD_quick="--top-ports 100"` | Primer vistazo rápido |
| `full` | ports | `RECON_MOD_full="-p-"` | Los 65535 puertos TCP (lento) |
| `udp` | ports | `RECON_MOD_udp="-sU --top-ports 50"` | Escanea UDP **en lugar de** TCP; necesita root |
| `versions` | — | `RECON_MOD_versions="-sV"` | Servicios y versiones |
| `scripts` | — | `RECON_MOD_scripts="-sC"` | Scripts NSE por defecto |
| `os` | — | `RECON_MOD_os="-O"` | Detección de sistema operativo; necesita root |
| `slow` | — | `RECON_MOD_slow="-T2"` | Menos carga sobre el objetivo. **No** es más sigiloso ni indetectable |

- **Base:** `RECON_BASE="-T4 --open"`. Cada modificador añade sus opciones.
- **`slow`** (o cualquier modificador con `-T`) **sustituye** el `-T` de la base: nunca hay dos `-T`.
- **Grupo `ports`:** `quick`, `full` y `udp` eligen qué puertos se escanean, así que solo se puede usar uno (`quick full` → error `2`).
- **Comprobación final:** aunque edites la configuración, si el resultado tuviera dos `-T` o dos selecciones de puertos, se rechaza.
- **Seguridad de la configuración:** las opciones se validan con las mismas reglas que los perfiles (nada de `-o*` ni `-i*`). URB construye el comando como un array, sin `eval`, y no hay ninguna opción pública para pasar texto libre a nmap.
- **Opciones:**
  - `--target <ip|host>`: solo para esa ejecución; por defecto se usa el objetivo del laboratorio.
  - `--sudo`: no pregunta al usar `os` o `udp`.
  - `--dry-run`: muestra el comando **exacto** (construido por la misma función que la ejecución real), el objetivo y la ruta de salida. **No** ejecuta nada, no crea ficheros y no genera tráfico.
- **Resultados:** en `<lab>/scans/<objetivo>_<modificadores>_<fecha>.*` (por ejemplo `10.10.10.3_quick-versions_…`). Reciben un ID `S-NNN` y aparecen en `scans` y `services`.
- **Sin modificadores**, muestra la ayuda. `recon initial` sigue funcionando igual.
- **Ejemplos:**
  ```bash
  urb red recon quick versions
  urb red recon versions quick --dry-run      # mismo comando que el anterior
  urb red recon full versions scripts
  urb red recon slow versions --target 10.10.10.30
  urb red recon udp --sudo
  ```

### `urb serve [--port <puerto>] [--bind <ip>] [--dir <directorio>] [--yes]`
Servidor HTTP con el `http.server` de la biblioteca estándar de Python.

| Opción | Por defecto | Configuración | Notas |
|---|---|---|---|
| `--port` | `8000` | `SERVE_PORT` | 1–65535. Los puertos por debajo de 1024 necesitan root: URB lo rechaza y sugiere otro (código `2`) |
| `--bind` | `127.0.0.1` | `SERVE_BIND` | IPv4, IPv6 o `localhost`. Una dirección **no local** expone los ficheros a la red y pide confirmación |
| `--dir` | `.` | — | Directorio que se comparte |
| `--yes` | — | — | Autoriza de forma explícita una dirección no local, sin preguntar |

- **Efectos:** muestra el directorio, la URL y el comando, y registra en pantalla cada petición. Ctrl+C lo detiene con «Server stopped» (código `0`).
- **Lo que no hace:** tocar el firewall, usar root o instalar nada.
- **Errores:**
  - Puerto ocupado: lo comprueba antes de arrancar y sugiere otro puerto (código `1`).
  - Dirección que no existe en la máquina (`1`) o directorio inexistente (`1`).
  - Falta `python3` (`127`) o algún valor no es válido (`2`).
  - Respondes «no» a la confirmación (`1`).
- **Ejemplos:** `urb serve` · `urb serve --port 8080` · `urb serve --dir ~/urb-labs/demo/exploits --port 9000`

### Autocompletado (Zsh, dentro de God Mode y URB Red)
- **Qué completa:** `urb <Tab>`, `urb red <Tab>`, los modificadores de `recon` (leídos del `.spec`), los IDs `F-NNN`, `--scan latest|S-NNN`, los puertos de `services show`, las opciones de `serve`, los temas de `help` y las secciones de `help red`.
- **Coste:** solo lee ficheros de índice con Zsh nativo. Nunca ejecuta nmap, no analiza XML y no lanza procesos.

---

## 14. Diagnóstico y errores frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `urb: command not found` | `~/.local/bin` no está en el `PATH` | Añádelo a `~/.zshrc` (o a `~/.bashrc`) como indica el instalador, o usa `~/.local/bin/urb` |
| `No lab: you are not inside a lab and none is selected` | Falta el contexto de laboratorio | `urb red lab new <nombre> --target <ip>` o `urb red lab use <nombre>` |
| `selected lab is no longer valid` | Se borró o movió el laboratorio seleccionado | `urb red lab list` y luego `urb red lab use <otro>` |
| `Lab … has no target` | El laboratorio no tiene objetivo | `urb red target set <ip>` o `--target <ip>` |
| `Invalid target` / `Invalid value for --port` | Valor con un formato no admitido | Revisa la sintaxis con `urb help …` |
| `'quick' and 'full' cannot be combined` | Dos modificadores del grupo `ports` | Elige solo uno de `quick`, `full` y `udp` |
| `These options need root` | `os` o `udp`, o perfiles con `-sS`/`-O` | Responde «sí» a sudo o añade `--sudo` |
| `nmap is not installed` / `python3 is required` | Falta la herramienta | `sudo apt install nmap` / `python3` |
| DIAGNOSIS `possible: Host seems down` | El host no respondió al descubrimiento | No está confirmado: revisa la VPN y prueba `nmap -Pn <objetivo>` |
| `no complete scan in this lab` | Solo hay escaneos interrumpidos o fallidos | Repite el escaneo |
| `… is outside the lab` (evidencia) | La ruta o el enlace sale del laboratorio | Copia el fichero a `<lab>/evidence/` |
| `the lab is locked by another URB command` | Otro comando URB está escribiendo | Espera y vuelve a intentarlo (los bloqueos abandonados se liberan solos) |
| `F-NNN is damaged` | Fichero editado a mano con un formato inválido | Corrígelo a mano: URB no lo modifica |
| `Port … is already in use` (`urb serve`) | Otro programa usa el puerto | `urb serve --port <otro>` |
| God Mode: `You are inside another tmux session` | God Mode y URB Red no se anidan | Desconéctate (`Ctrl+B d`) y vuelve a ejecutarlo |
| `[exited]` al salir de God Mode o URB Red | Terminó la última shell (exit/Ctrl+D) o se cerró la sesión | Para conservar los programas, desconéctate con `Ctrl+B d` |
| `tmux server ended unexpectedly` | El servidor tmux murió estando conectado | Es un error real: `urb sessions` y vuelve a abrir el perfil |
| Dashboard: `… cannot start inside another tmux session` | Abriste `urb` dentro de otro tmux | Desconéctate de ese tmux (`Ctrl+B d`) y abre `urb` de nuevo; la Zsh normal y las herramientas funcionan igualmente |
| `Invalid START_MODE …` al abrir `urb` | Valor no admitido en tu configuración | `urb config set START_MODE dashboard` (se abre el dashboard mientras tanto) |
| La rueda del ratón recorre el historial en lugar de desplazar la salida | Dentro de GOD/RED: el ratón de tmux está desactivado (`GOD_MOUSE=0`). tmux ocupa la pantalla alternativa, donde QTerminal convierte la rueda en ↑/↓ (confirmado en QTerminal). Fuera de tmux: la terminal se quedó en la pantalla alternativa | `urb config set GOD_MOUSE 1` y vuelve a abrir o reconectar la sesión. Fuera de tmux: `tput rmcup` (o `printf '\e[?1049l'`), o `reset` |
| Selecciono dentro de GOD/RED pero no llega nada al portapapeles | Falta `xclip`/`xsel`/`wl-copy`: tmux solo lo guarda en su búfer | `sudo apt install xclip` y vuelve a entrar en la sesión (o Shift + arrastrar) |
| No puedo leer los logs | Tu usuario no está en `adm`/`systemd-journal` | `--sudo` o `sudo usermod -aG adm $USER` (y vuelve a iniciar sesión) |

Diagnóstico general: `urb doctor`, `urb god --check`, `urb sessions` y `urb red status`.
