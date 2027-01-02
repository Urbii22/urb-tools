# URB-Tools

[![Dioses en tu terminal: Odín, el laberinto de Creta y Jano](site/img/og.png)](https://urbii22.github.io/urb-tools/)

**[Web](https://urbii22.github.io/urb-tools/)** · **[Instalar](https://urbii22.github.io/urb-tools/instalar.html)** · **[Manual](docs/COMMANDS.md)** · **[Flujos completos](docs/EXAMPLES.md)** · **[Atajos](docs/ATAJOS.md)**

Suite modular de ciberseguridad para **Kali Linux** escrita en **Bash**, con un
dashboard TUI propio (**URB Terminal**). No sustituye a Zsh, Bash ni a tu emulador
de terminal: es una aplicación independiente que se abre con `urb`.

Tiene tres entornos: **GOD** para tu terminal de cada día, **RED** para laboratorios y
auditorías autorizadas y **BLUE** para investigar incidentes sin sacar los datos de tu equipo.

> Úsala solo contra sistemas propios o con autorización explícita por escrito.

---

## Características

| Módulo | Estado | Qué hace |
|---|---|---|
| **Dashboard** (`urb`) | ✅ operativo | Centro de control: abre GOD, RED, BLUE y una Zsh normal sin salir del menú (y vuelves a él con `exit` o `Ctrl+B d`), las herramientas y SESSIONS/HELP. Datos reales (host, IP, VPN, CPU/RAM/disco), diseño adaptable con menú desplazable y `START_MODE` configurable. Ver [Dashboard](#dashboard). |
| **RECON** (`urb scan`) | ✅ operativo | Nmap con perfiles configurables, puertos abiertos en vivo, progreso **real** de nmap (`--stats-every`), tabla de puertos/servicios/versiones y resultados en `.nmap`, `.xml` y `.gnmap`. Ctrl+C cancela limpio. |
| **NETWORK** (`urb network`) | ✅ operativo | Resumen, interfaces (MAC/IPv4/IPv6), rutas, gateway, conexiones (`ss`), descubrimiento de hosts (`nmap -sn`, solo redes privadas salvo `--force`), ping y chequeo de conectividad. |
| **MONITOR** (`urb monitor`) | ✅ operativo | Monitor a pantalla completa: CPU total y por núcleo, RAM, swap, discos y procesos (ordenar por CPU/MEM). `--once` para una instantánea. |
| **LOGS** (`urb logs`) | ✅ operativo | Fallos de autenticación, eventos SSH, errores del sistema y búsqueda por fechas, usuario, IP o texto. Lee `auth.log`/`syslog` o journald. Resumen con top de IPs y usuarios. |
| **CTF** (`urb ctf`) | ✅ operativo | Crea laboratorios `scans/ exploits/ evidence/ notes/ report.md`. Si ejecutas `urb scan` dentro de un laboratorio, los resultados van a su `scans/`. |
| **URB Red** (`urb red`) | ✅ operativo | Perfil para laboratorios sobre God Mode: tema rojo; HUD y prompt con laboratorio, objetivo y VPN; objetivo persistente; `recon initial` con diagnóstico de errores; registro de hallazgos y notas. Ver [URB Red](#urb-red-urb-red) y [Hallazgos](#hallazgos-y-notas-urb-red-findings--urb-red-notes). |
| **God Mode** (`urb god`) | ✅ operativo | Zsh real dentro de un tmux aislado en la misma ventana, con HUD (CPU, RAM, IP, VPN, Git), prompt URB y animaciones de entrada y salida. Ver [God Mode](#god-mode-urb-god). |
| **URB BLUE** (`urb blue`) | ✅ operativo | Investigación de incidentes sin conexión: importa CSV de Windows y `auth.log`, detecta fuerza bruta y organiza alertas y casos con historial. Ver [URB BLUE](#urb-blue-urb-blue). |
| **Sesiones** (`urb sessions`) | ✅ operativo | Árbol con las sesiones de GOD, RED y BLUE. Ver [Sesiones](#sesiones-urb-sessions). |
| **Workspaces y paneles** (`urb ws`, `urb layout`) | ✅ operativo | Montan varios paneles en una pestaña de QTerminal, cada uno con su comando. Ver [Workspaces](#workspaces-urb-ws). |
| **Paleta** (`urb palette`) | ✅ operativo | Busca cualquier acción del dashboard mientras escribes, con favoritos y recientes. |
| **Notas y tareas** (`urb tasks`) | ✅ operativo | Notas, tareas y fragmentos, generales o de cada workspace. |
| **ODÍN** (`urb odin`) | ✅ operativo | Dices qué quieres hacer y te da el comando del manual. Con IA opcional, conversa y te explica lo que ves. |
| **MÍMIR** (`urb mimir`) | ✅ operativo | Recuerda los comandos que ya lanzaste, cuál funcionó y en qué carpeta. También encuentra hallazgos y casos. |
| **ARIADNA** (`urb ariadna`) | ✅ operativo | El mapa de la auditoría: qué has visto, qué has probado y qué queda. |
| **JANO** (`urb jano`) | ✅ operativo | Convierte registros y capturas en una línea temporal que se entiende. |
| **VULCANO** (`urb vulcano`) | ✅ operativo | Prueba una regla de detección con casos malos y tráfico normal antes de activarla. |
| **TÁRTARO** (`urb tartaro`) | ✅ operativo | Abre un archivo o un script dudoso en una sesión desechable, sin red y sin ver los tuyos. Necesita Podman. |
| **SETTINGS** (`urb config`) | ✅ operativo | Ver/editar configuración, activar/desactivar animaciones, motor de menús (propio o `fzf`), `urb doctor`. |

Nada de lo que aparece en pantalla es simulado: todos los datos salen de `/proc`, `ip`, `ss`, `df`, `ps`, nmap o los logs reales.

En desarrollo: **AQUILES** (prácticas en un laboratorio aislado). La [web](https://urbii22.github.io/urb-tools/) enseña cómo será.

---

## Requisitos

- Kali Linux (o cualquier Debian/Ubuntu) con **Bash ≥ 4.4**.
- Obligatorios (vienen en Kali): `iproute2` (`ip`, `ss`), `procps`, `coreutils`, `awk`, `ncurses-bin` (`tput`).
- Opcionales: `nmap` (RECON y descubrimiento), `fzf`, `figlet`, `curl`, `iputils-ping`, `less`. Para GOD, RED y BLUE: `tmux` (≥ 3.0) y `zsh`. BLUE y el inventario de servicios necesitan además `python3`. Para TÁRTARO: `podman`.

`urb doctor` te dice qué tienes y qué falta.

## Instalación

```bash
git clone https://github.com/Urbii22/urb-tools.git
cd urb-tools
./install.sh
```

El instalador:

1. Comprueba el sistema operativo, la versión de Bash y las dependencias.
2. Te enseña lo que falta y **solo** instala paquetes (`sudo apt-get install …`) si lo confirmas.
3. Copia la aplicación a `~/.local/lib/urb-tools` y crea el enlace `~/.local/bin/urb`.
4. Crea `~/.config/urb-tools/urb.conf` si no existe (nunca lo sobrescribe).
5. **No modifica** `.bashrc`, `.zshrc` ni ningún otro archivo personal.

Puedes ejecutarlo tantas veces como quieras: actualiza la copia instalada y conserva tu configuración.
Opciones: `--yes` (sin preguntas), `--no-deps` (no ofrece instalar paquetes) y `--link` (modo desarrollo: `urb` apunta al repositorio y los cambios se aplican al momento).

### Añadir `~/.local/bin` al PATH

Si el instalador avisa de que `~/.local/bin` no está en el `PATH`, añádelo tú. En Kali, la shell por defecto es zsh:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

Con bash:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
```

### Desinstalar

```bash
./uninstall.sh
```

Borra solo el lanzador y `~/.local/lib/urb-tools`. Tu configuración (`~/.config/urb-tools`), los escaneos (`~/.local/share/urb-tools`) y los laboratorios (`~/urb-labs`) se quedan.

---

## Uso

```bash
urb                       # Dashboard: centro de control (o GOD/RED según START_MODE)
urb dashboard             # Siempre el dashboard
urb help [comando]        # Ayuda general o de un comando (también: urb-help)
urb help red scans        # Ayuda de una sección
urb manual                # Manual completo (docs/COMMANDS.md); urb manual examples · urb manual atajos
urb version
urb doctor                # Dependencias y entorno
```

> **Manual de referencia:** [docs/COMMANDS.md](docs/COMMANDS.md) recoge todos los comandos, con sus parámetros, valores por defecto, efectos, ficheros y errores frecuentes. [docs/EXAMPLES.md](docs/EXAMPLES.md) tiene flujos completos y [docs/ATAJOS.md](docs/ATAJOS.md) los atajos de teclado (QTerminal, tmux, Zsh). Este README es solo una presentación.

### Command Engine: comandos cortos y combinables

```bash
urb red recon quick versions          # = urb red recon versions quick
urb red recon full versions scripts --dry-run   # muestra el comando nmap exacto, sin ejecutar nada
urb serve --port 8080                 # servidor HTTP local (127.0.0.1 por defecto)
```

Los modificadores se combinan en cualquier orden, usan el objetivo del laboratorio y se pueden sobrescribir con `--target`. Las incompatibilidades (`quick full`) se rechazan con un mensaje claro. Cada comando del motor se describe como datos en `commands/*.spec`, de donde salen su validación, su ayuda y su autocompletado. Detalle en la [§13 del manual](docs/COMMANDS.md#13-command-engine).

### Dashboard

`urb` abre el centro de control. Todo está a una tecla, sin submenús:

```
TERMINAL ENVIRONMENTS   [G] GOD MODE   [R] RED MODE   [B] BLUE MODE   [Z] NORMAL SHELL
CYBERSECURITY TOOLS     [1] RECON  [2] NETWORK  [3] MONITOR  [4] LOGS  [5] CTF
SYSTEM                  [6] SETTINGS  [S] SESSIONS  [W] WORKSPACES  [T] PRODUCTIVITY  [P] PALETTE  [H] HELP  [Q] EXIT
```

| Tecla | Acción |
|---|---|
| `↑ ↓` / `j k` | Moverse |
| `Enter` / `→` | Abrir |
| `G` `R` `B` `Z` | GOD, RED, BLUE, Zsh normal |
| `1`–`6` | Herramientas y SETTINGS (los números de siempre) |
| `W` | Abrir, crear y editar grupos de 1 a 9 paneles de QTerminal |
| `T` | Notas, tareas y snippets personales o de un workspace |
| `P` | Buscar acciones y workspaces, guardar favoritos y recuperar las últimas cinco acciones |
| `S` · `H` | Sesiones · ayuda |
| `Ctrl+L` | Refrescar datos |
| `q` / `Esc` | Salir |

**Prueba la paleta.** Pulsa `P` y escribe `cpu`. La lista se filtra al teclear. Selecciona **System snapshot** y elige **Run** para ver el estado del equipo o **Add favorite** para tenerlo arriba. Cada opción enseña su comando. También puedes entrar con `urb palette cpu`. [Guía rápida](docs/COMMANDS.md#urb-palette).

**¿Ves una versión antigua?** Ejecuta `urb about` y, desde el repositorio, `./bin/urb about`. Comprueba qué copia estás usando, la rama y la revisión local sin conectarte a GitHub.

**Ir y volver.** GOD y RED se abren con los mismos lanzadores que `urb god` y `urb red`. Cada apertura inicia una sesión independiente en el directorio actual, aunque el mismo modo ya esté abierto en otra terminal. NORMAL SHELL abre **tu Zsh de siempre** (`~/.zshrc`, alias, historial, autocompletado) sin tema ni HUD de URB.

| Desde | Haces | Resultado |
|---|---|---|
| GOD / RED | `Ctrl+B d` | Vuelves al menú y la sesión **sigue viva**. Pulsa `S` para retomarla |
| GOD / RED | `exit` | La sesión termina y vuelves al menú |
| Zsh normal | `exit` | Vuelves al menú |
| Menú | `q` | Vuelves a tu terminal (las sesiones desconectadas siguen vivas: `urb sessions`) |

Dentro de otro tmux, GOD/RED no se anidan y el menú explica por qué.

**Modo de inicio:** `urb config set START_MODE dashboard|god|red` (por defecto `dashboard`). Con `god`/`red`, `urb` entra directamente en ese entorno; `urb dashboard` sigue abriendo el menú.

Mínimo 50×12, alineado arriba a la izquierda. Con poco alto se ocultan primero los paneles de información y el menú se desplaza (`↑ more`/`↓ more`); desde 100 columnas, menú y paneles lado a lado. Detalle en la [§2 del manual](docs/COMMANDS.md#2-dashboard-y-ayuda-general).

### RECON

```bash
urb scan 10.10.10.5                       # perfil por defecto (-sV)
urb scan 10.10.10.5 --profile quick
urb scan 192.168.56.0/24 -p 22,80,443
urb scan 10.10.10.5 --profile stealth --sudo   # -sS necesita root: solo nmap se ejecuta con sudo
urb scan profiles                         # perfiles configurados
urb scan results                          # últimos resultados guardados
```

Los perfiles se definen en la configuración (`SCAN_PROFILE_<nombre>="opciones"`). Las opciones de ficheros (`-o*`, `-i*`) no están permitidas en los perfiles, porque URB gestiona la salida.

### NETWORK

```bash
urb network                    # resumen
urb network interfaces | routes | gateway
urb network connections [--listen|--established]
urb network discover 192.168.56.0/24 [--sudo]
urb network ping 10.10.10.5 -c 3
urb network check
```

### MONITOR

```bash
urb monitor                    # pantalla completa: q salir, s ordenar CPU/MEM
urb monitor --once             # instantánea en texto
urb monitor procs -n 15
```

### LOGS

```bash
urb logs                                   # resumen de autenticación
urb logs auth --since 2026-11-01 --ip 10.0.0.5
urb logs ssh --user root -n 50
urb logs errors --since today
urb logs search --grep "session opened"
urb logs summary --file ./evidence/auth.log   # analizar un log concreto
urb logs auth --sudo                       # si tu usuario no puede leer los logs
```

Para leer los logs del sistema sin `sudo`, tu usuario tiene que estar en el grupo `adm` (o en `systemd-journal`).

### CTF

```bash
urb ctf new htb-lame --target 10.10.10.3
cd "$(urb ctf path htb-lame)"
urb scan 10.10.10.3            # se guarda en htb-lame/scans/
urb ctf list
```

### Configuración

```bash
urb config show
urb config edit                # $EDITOR (nano/vi por defecto)
urb config set ANIMATIONS 0
```

El archivo de usuario es `~/.config/urb-tools/urb.conf` y sobrescribe `config/default.conf`. Solo se leen pares `CLAVE="valor"`: nunca se ejecuta su contenido.

Cada módulo también puede ejecutarse por separado: `bash modules/network.sh routes`.

---

## God Mode (`urb god`)

God Mode utiliza una paleta amarilla y dorada; RED y BLUE conservan sus colores propios.

God Mode convierte la ventana de terminal en la que estás (QTerminal u otra) en un espacio de trabajo avanzado. Sigue siendo **tu Zsh real**: comandos, autocompletado, historial, tuberías, programas interactivos y herramientas de Kali funcionan igual que siempre. Por debajo usa tmux, con un HUD compacto en la barra de estado y el prompt URB.

```bash
urb god                # abrir una sesión nueva
urb god --no-anim      # sin animaciones
urb god --status       # listar sesiones de God Mode
urb sessions attach god # retomar la única sesión de God Mode
urb god --check        # comprobar dependencias
urb god --help
```

Requisitos: `tmux` (≥ 3.0) y `zsh`. Si faltan, `urb god` te dice cómo instalarlos (`sudo apt install tmux zsh`) y el resto de URB-Tools funciona igual. Kali ya trae Zsh y tmux suele estar disponible; el instalador te ofrece instalar lo que falte.

**Qué verás:** una animación breve con el logo URB y comprobaciones reales (versiones, sesión, directorio), y después tu terminal con:
- un HUD de una línea con CPU, RAM, IP, VPN (`tun0`/`wg`…), rama de Git del directorio actual y hora. Se refresca cada 2 s y se compacta en ventanas estrechas;
- el prompt URB (`╭─[GOD]─[usuario@host]─[ruta]─[git:rama*]` / `╰─❯`), con el código de error y los trabajos en segundo plano a la derecha;
- todo lo demás es terminal, alineada arriba a la izquierda, empezando en el directorio desde el que ejecutaste `urb god`.

**Salir, desconectarse y terminar.** No es lo mismo:

| Acción | Qué pasa con tus programas | Cómo volver |
|---|---|---|
| `exit` en la shell | Se cierra la shell. Si era la última, la sesión termina y vuelves a tu terminal normal. | `urb god` abre una sesión nueva |
| `Ctrl+B d` (desconectar) | **Siguen ejecutándose** en segundo plano | `urb sessions attach god [sesión]` o `S` en el dashboard |
| Cerrar la ventana de QTerminal | Los programas siguen ejecutándose | `urb sessions attach god [sesión]` |
| `urb god --kill [sesión]` | Termina la sesión elegida. Pide confirmación si hay programas activos | — |

Dentro funcionan los atajos estándar de tmux: `Ctrl+B c` abre una ventana nueva y `Ctrl+B %` / `Ctrl+B "` dividen el panel, siempre en el directorio actual. `Ctrl+B s` (o el comando `sessions`) abre el [menú de sesiones](#menú-de-sesiones-ctrlb-s--sessions--urb-sessions-menu) para cambiar, abrir o cerrar sesiones de cualquier perfil.

**Aislamiento y seguridad:**
- Usa un **servidor tmux propio** (socket `urb-god`) con su propia configuración (`godmode/tmux.conf`). Cada sesión tiene su propio nombre, sus ventanas y sus paneles.
- Zsh arranca con un `ZDOTDIR` temporal (`godmode/zsh/`) que **carga tu `~/.zshenv` y tu `~/.zshrc` sin modificarlos** y después aplica el prompt URB. No se toca ni `.zshrc` ni `.bashrc`.
- Si ya estás dentro de tmux, `urb god` no se anida: te pide que te desconectes primero.
- También se abre desde el dashboard (`urb` → `G`): al desconectarte (`Ctrl+B d`) o salir (`exit`) vuelves al menú en lugar de a la terminal.
- Se ejecuta con tu usuario. No da privilegios de root ni ninguna capacidad extra: lo que hagas con `sudo` dentro de God Mode funciona igual que fuera.

**Configuración** (`urb config set CLAVE VALOR`): `ANIMATIONS=0|1`, `GOD_HUD_POSITION=top|bottom` y `GOD_MOUSE=0|1`.

**Ratón y rueda** (`GOD_MOUSE=1`, por defecto): dentro de GOD/RED la rueda **desplaza la salida** del panel (al volver abajo, o con `q`, regresas al prompt). En programas a pantalla completa (`less`, `man`, `vim`) la rueda les llega como flechas. Para copiar, **arrastra** con el ratón: al soltar, el texto va al portapapeles (`Ctrl+Shift+V` para pegar) y queda marcado; un clic, `q` o `Esc` vuelven al prompt. Necesita `xclip` (X11, lo ofrece `./install.sh`), `xsel` o `wl-copy` (Wayland). Con **Shift** + arrastrar seleccionas con QTerminal, como sin tmux. Con `GOD_MOUSE=0` tmux no usa el ratón: la selección es la de siempre, pero la rueda se convierte en ↑/↓ y recorre el historial de Zsh (tmux ocupa la pantalla alternativa). El ajuste se aplica al abrir o reconectar la sesión.

---

## URB Red (`urb red`)

El flujo de investigación conecta observaciones con hallazgos mediante
`findings link F-001 --service 8080`, compara XML existentes con
`scans diff S-001 S-003` y crea informes Markdown con `report preview` y
`report generate`. Los comandos cortos funcionan dentro de RED; fuera utiliza
`urb red`. Una ausencia en un escaneo no demuestra que el puerto esté cerrado
y un servicio vinculado no implica una vulnerabilidad. Los informes se crean
en `reports/` sin sobrescribir `report.md`. Consulta el [manual](docs/COMMANDS.md).

URB Red es el primer **perfil especializado** sobre la infraestructura de God Mode, pensado para laboratorios (HTB, THM, VulnHub, laboratorios propios). Es la misma Zsh real dentro de tmux, con estas diferencias:

- **Tema rojo** y etiqueta `URB RED`.
- **HUD:** laboratorio activo, objetivo, VPN e IP; en ventanas anchas, también CPU y RAM.
- **Prompt:** `╭─[RED]─[htb-lame ▸ 10.10.10.3]─[ruta]─[git]`.
- **Servidor tmux propio** (socket `urb-red`), con una sesión independiente por apertura.

Dentro de RED, Ctrl+C, `exit`, `Ctrl+B d`, `--kill` y la reconexión funcionan igual que en God Mode.

```bash
# Laboratorios (son los mismos que crea 'urb ctf')
urb red lab new htb-lame --target 10.10.10.3   # crea el laboratorio y lo selecciona
urb red lab use htb-lame                       # selecciona uno que ya existe
urb red lab list                               # lista (indica el seleccionado)
urb red status                                 # laboratorio, objetivo, escaneos, VPN y sesión

# Objetivo (se guarda en <lab>/.urb-lab y sobrevive al cierre de la terminal)
urb red target set 10.10.10.3
urb red target show

# Reconocimiento inicial: perfil nmap 'default' (-sV) contra el objetivo del laboratorio
urb red recon initial
urb red recon initial --target 10.10.10.30     # solo para esta ejecución; no cambia el guardado

# Shell
urb red                    # sesión nueva de URB Red (--no-anim, --kill [sesión] [--yes], --session)
```

**Qué laboratorio se usa.** Primero el del **directorio actual**: si estás dentro de un laboratorio (hay un `.urb-lab` en el directorio o en uno de sus padres), se usa ese. Si no, el **seleccionado** con `urb red lab use`. Antes de cualquier operación de red, `recon initial` muestra qué laboratorio y qué objetivo va a usar y de dónde salen.

**`urblab [nombre]`** es una función de la Zsh de RED que cambia el directorio de *esa misma* shell al laboratorio, sin abrir otra.

**`recon initial`** reutiliza el motor de `urb scan`: progreso real de nmap, tabla de puertos y servicios, y resultados en `<lab>/scans/` (`.nmap`, `.xml`, `.gnmap`). Si dos escaneos coinciden en el mismo segundo, no se sobrescriben. Si nmap falla, se conserva el `.log` y se muestra un **diagnóstico**:
- `confirmed`: nmap o el sistema lo han dicho explícitamente. Por ejemplo, que no se puede resolver el nombre (falta la entrada en `/etc/hosts`), que hacen falta permisos de root o que la red no es alcanzable.
- `possible`: una hipótesis, **no comprobada**. Por ejemplo, «Host seems down»: no demuestra que el host esté apagado; puede estar bloqueando las sondas de ping o la VPN puede estar caída.
- `unknown`: no se reconoce la causa, y se indica dónde está el log.

El diagnóstico no lanza pings, consultas ni reintentos: solo lee lo que ya produjo la ejecución.

**Seguridad:** los ficheros `.urb-lab`, `state/active-lab`, `*.profile` y `*.theme` son **datos**: se leen línea a línea, se validan y nunca se ejecutan. Las escrituras son atómicas (fichero temporal + `mv`) y conservan las demás claves. No se usa root por defecto, no queda ningún proceso residente y no se escanea nada en segundo plano al entrar en RED.

---

## URB BLUE (`urb blue`)

Investigación SOC offline.

`urb blue` abre una Zsh azul con sesión tmux independiente. BLUE organiza
fuentes, eventos, alertas y casos en workspaces propios, separados de los
laboratorios RED. Utiliza Python 3 y SQLite de la biblioteca estándar, sin
servicios externos. Consulta `urb help blue` y el manual para el formato CSV,
la procedencia y el tratamiento temporal.

---

## Hallazgos y notas (`urb red findings` / `urb red notes`)

Un registro de investigación por laboratorio: qué has comprobado, qué sospechas, qué has confirmado y qué has descartado, con notas fechadas y referencias a evidencias. Todo queda dentro del laboratorio, así que al cerrar Kali y volver otro día (o al desconectarte y reconectarte con tmux) sigue ahí. Funciona dentro y fuera de `urb red`: no necesita tmux ni el HUD.

```bash
urb red findings                                   # lista compacta + resumen
urb red findings add "HTTP puerto 80" --desc "Apache 2.4; login en /admin"
urb red findings add "FTP anonymous" --status suspected
urb red findings show F-001                        # detalle: notas, evidencias, historial
urb red findings status F-001 investigating
urb red findings note F-001 "He revisado el formulario de login"
urb red findings evidence F-001 scans/10.10.10.3_default_20261112-101500.nmap

urb red notes                                      # notas generales (notes/notes.md)
urb red notes add "He terminado la enumeración inicial"
urb red notes edit                                 # abre notes.md en $EDITOR
```

```
━━ URB RED / FINDINGS · htb-lame ━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ID       STATUS         TITLE
  F-001    investigating  HTTP puerto 80
  F-002    discarded      FTP anonymous
  F-003    pending        SSH configuration

  3 findings · 1 pending · 1 investigating · 1 discarded
```

**Estados.** Cada cambio queda en el historial del hallazgo.

| Estado | Significado |
|---|---|
| `pending` | Pendiente de revisar |
| `investigating` | En curso |
| `suspected` | **Hipótesis**: hay indicios, pero no está verificada (alias: `potential`) |
| `confirmed` | **Verificado con evidencia**. Confirmado ≠ vulnerabilidad: puede ser una observación cierta sin impacto. El impacto se describe en la descripción o en las notas |
| `discarded` | Hipótesis comprobada y **refutada** |
| `checked` | **Comprobación realizada sin hallazgo** (alias: `completed`) |

**Evidencias.** Son referencias, no copias. URB nunca lee, ejecuta, mueve ni modifica el fichero.
- Debe existir, ser un fichero normal y estar **dentro del laboratorio**.
- La ruta puede ser relativa al directorio actual o a la raíz del laboratorio.
- Se resuelven los enlaces simbólicos y se guarda la ruta real, relativa al laboratorio. Un enlace que apunte fuera se rechaza.
- Las rutas externas no se aceptan: copia antes el fichero a `evidence/`.
- Los duplicados se detectan aunque se escriban de otra forma.
- Si una evidencia se borra después, `show` la marca como `(missing)`.

**Almacenamiento** (sin bases de datos ni procesos residentes):

```
<lab>/findings/F-001.finding   # un fichero por hallazgo, líneas clave=valor (datos, nunca código)
<lab>/findings/.seq            # contador monótono de IDs
<lab>/notes/notes.md           # notas generales (el mismo fichero que crea 'urb ctf')
```

- Los textos no admiten caracteres de control (saltos de línea, tabuladores…), así que no pueden crear líneas ni claves falsas. `=` y `|` sí se permiten.
- Cada cambio se escribe de forma atómica, protegido por un bloqueo del laboratorio que detecta y libera los bloqueos abandonados.
- Un hallazgo nuevo nunca sobrescribe a otro.
- Un fichero dañado se muestra como `damaged` y no se modifica.
- Los campos que URB no conoce (por ejemplo `port=` o `service=`, para futuras importaciones) se conservan al reescribir.

---

## Escaneos y servicios (`urb red scans` / `urb red services`)

URB conoce los escaneos que ya has hecho en el laboratorio y te deja referirte a ellos con IDs cortos, sin escribir rutas:

```bash
urb red scans                                  # escaneos con ID estable, fecha, objetivo, perfil y estado
urb red scans show latest                      # detalle + puertos (también: show S-002)
urb red findings evidence F-001 --scan latest  # asocia el .nmap de ese escaneo (o --scan S-002)

urb red services                               # inventario de puertos abiertos (desde los XML de nmap)
urb red services --all                         # también cerrados / filtrados
urb red services show 8080                     # detalle, procedencia e historial (8080/udp, 10.10.10.3:8080…)
urb red services refresh                       # reconstruir el inventario
```

```
━━ URB RED / SERVICES · demo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HOST             PORT       STATE          SERVICE      VERSION                            SEEN
  127.0.0.1        8080/tcp   open           http         SimpleHTTPServer 0.6 (Python 3.13) S-001
```

**Escaneos**
- Una ejecución es el conjunto de ficheros con el mismo nombre base (`.nmap`, `.xml`, `.gnmap` y `.log` si falló). Nada se copia ni se mueve.
- Los IDs `S-NNN` viven en `scans/.index`, que solo crece. Los escaneos que ya tenías se indexan la primera vez por orden temporal; los nuevos reciben el siguiente número, y `recon initial` muestra el ID al terminar.
- Si borras los ficheros de un escaneo, su ID se conserva y aparece como `missing`.
- Estados:
  - `complete`: terminó bien.
  - `incomplete`: se interrumpió (el XML no tiene `<finished>`).
  - `failed`: nmap dio un error.
  - `partial`: faltan ficheros.
  - `missing`: ya no existen sus ficheros.
- **`latest`** es el escaneo **completo** más reciente. La hora sale del nombre del fichero, si no del `start=` del XML y, como último recurso, de la fecha del fichero; nunca del orden de `ls`.
- Si `.index` se corrompe, las líneas dañadas se ignoran con un aviso. Si se borra, se reconstruye desde los ficheros, pero los IDs **pueden no coincidir** con los originales. Las evidencias de los hallazgos guardan la ruta del fichero, no el ID, así que no se rompen.

**Servicios**
- La **única fuente de verdad son los XML de nmap**. Se analizan con Python 3 y su biblioteca estándar (`xml.etree`), sin expresiones regulares ni paquetes pip, y sin tráfico de red.
- La caché `scans/.services` se reconstruye **solo** al ejecutar `urb red services`, y solo si cambió algún XML o el índice. Nunca se recalcula desde el prompt, el HUD ni el autocompletado.
- Hay una fila por `host + puerto + protocolo` (TCP y UDP por separado), con la **observación más reciente**. Si un escaneo posterior lo vio cerrado, deja de listarse como abierto. Si un escaneo posterior simplemente no lo incluye, **no** se interpreta como cerrado.
- Se guardan el primer y el último escaneo que lo vieron y el historial (`S-001=open S-003=closed`).
- Un XML truncado aporta los hosts completos que se llegaron a leer, marcados con `*`. Un XML roto se ignora con un aviso, sin afectar a los demás. Lo que nmap no informa aparece como `unknown`.
- El inventario no es un registro de hallazgos: un puerto abierto nunca crea un hallazgo automáticamente. Para relacionarlos en el futuro, cada servicio se identifica por la clave `host:puerto/proto` (por ejemplo `127.0.0.1:8080/tcp`), que un hallazgo podrá guardar como `service=`.

**Autocompletado (dentro de GOD y RED):** `urb <Tab>`, `urb red <Tab>`, IDs `F-NNN`, `--scan latest|S-NNN` y los puertos de `services show`. Solo lee los índices ya existentes: no ejecuta nmap, no analiza XML y no lanza procesos.

---

## Sesiones (`urb sessions`)

Un gestor global de las sesiones de GOD, RED y BLUE. Funciona desde cualquier terminal.

```bash
urb sessions                          # listar los nombres y estados
urb sessions info red red-1234-01234   # ver paneles, directorios y clientes
urb sessions attach red red-1234-01234 # retomar esta sesión
urb sessions kill red red-1234-01234   # terminar esta sesión tras confirmar
```

| Estado | Significado |
|---|---|
| `attached` | La sesión existe y hay una terminal conectada |
| `detached` | La sesión existe en segundo plano: sus programas siguen ejecutándose |
| `none` | No hay sesión (incluye el caso de un socket huérfano de un servidor ya terminado) |
| `error` | No se ha podido consultar a tmux (no está instalado, permisos…); se muestra el mensaje |

- Consultar (`urb sessions`, `info`) **nunca crea sesiones ni arranca servidores**.
- Si el perfil tiene una sola sesión, puedes omitir el nombre en `info`, `attach` y `kill`. Las sesiones anteriores a este cambio conservan su nombre (`god`, `red` o `blue`).
- Desde el dashboard, pulsa `S` y elige la sesión que quieras retomar.

### Menú de sesiones (`Ctrl+B s` · `sessions` · `urb sessions menu`)

Un árbol plegable con todas las sesiones abiertas, agrupadas por perfil y con su color (GOD dorado, RED rojo, BLUE azul). La sesión en la que estás aparece como `current`.

```
▾ BLUE (0)  URB Blue · no sessions, n opens one
▾ GOD (1)  God Mode
   ● god-4121-08812       detached    1w    5m  ~/proyectos
▾ RED (2)  URB Red
   ● red-3990-17345       current     2w    0s  ~/labs/htb-lame
   ● red-4410-00321       detached    1w    1h  ~/labs/htb-jerry
```

| Tecla | Acción |
|---|---|
| `↑` `↓` | Moverse |
| `Enter` | Entrar en la sesión (o plegar/desplegar el perfil) |
| `←` `→` | Plegar / desplegar el perfil |
| `n` | Abrir una sesión nueva del perfil seleccionado |
| `x` | Cerrar la sesión seleccionada (pide `y`) |
| `r` / `q` | Refrescar (también cada 2 s) / salir |

- **Dentro de GOD/RED/BLUE:** `Ctrl+B s` o el comando `sessions` lo abren en una ventana flotante (tmux ≥ 3.2; con versiones anteriores se abre en la propia shell).
  - Entre sesiones del mismo perfil el cambio es instantáneo.
  - Si saltas a otro perfil, la sesión actual se desconecta (sigue viva) y entras en la otra en la misma terminal.
  - `n` abre la nueva en el directorio del panel actual.
- **Fuera:** `urb sessions menu` y la tecla `S` del dashboard abren el mismo menú.

**Cómo termina una conexión.** Al volver a tu terminal, `urb god` y `urb red` te dicen qué ha pasado:
- `Detached from …`: te has desconectado (`Ctrl+B d` o has cerrado la ventana). La sesión sigue viva.
- `… off. Session ended: its last shell exited …`: terminó la última shell de la sesión (`exit`, `Ctrl+D`) o alguien la cerró (`urb sessions kill`, `kill-session`). tmux no permite distinguir entre estos casos.
- `… tmux server ended unexpectedly`: el servidor tmux murió estando conectado. Es un error (código 1), no una salida normal.

### Productividad, temas y actualizaciones

Pulsa **T**, elige **General** o un workspace y entra en **Notes**, **Tasks** o **Snippets**. También puedes buscar el workspace en **P** y elegir **Productivity**.

En **6 → Themes** puedes previsualizar siete temas o crear el tuyo: colores, bordes, marcador, densidad y logo (`urb theme new mio`). Cada entorno se viste de su civilización (Grecia en RED, Roma en BLUE y los nórdicos en GOD); con `urb theme style sobrio` quitas los adornos. **6 → Update** consulta GitHub y muestra los cambios antes de pedir confirmación. [Guía de uso](docs/COMMANDS.md#productividad).

### Probar las herramientas nuevas (`urb demo`)

`urb demo` comprueba ODÍN, MÍMIR, ARIADNA, JANO, VULCANO y TÁRTARO con datos inventados y te deja abrir cada una para verla funcionar. Con `urb jano demo` pruebas solo una. Todo ocurre en una carpeta temporal: tus datos no se tocan. [Manual de la demo](docs/COMMANDS.md#demo--probar-las-herramientas-nuevas).

### ODÍN: qué comando necesito (`urb odin`)

`odin comparar dos escaneos` busca en el manual y te enseña el comando. Eliges uno y queda escrito para que lo completes. De fábrica va sin IA y sin red.

Si activas la IA en `odin ajustes`, conversa: explica la última salida, mira tus hallazgos o tu caso y te dice por dónde seguir. Funciona con la API de Claude, DeepSeek, Claude Code, Codex o un modelo local con Ollama. Antes de enviar algo te enseña qué y a quién, y lo marcado como sensible no sale a ningún servicio de fuera. [Manual de ODÍN](docs/COMMANDS.md#odín--qué-comando-necesito).

### ARIADNA: el mapa de la auditoría (`urb ariadna`)

Un árbol con los equipos y puertos de nmap, las páginas de `urb red recon web`, los hallazgos y los pasos que apuntas a mano. Enseña qué funcionó, qué no y qué queda por probar, dentro del alcance autorizado. No ataca nada. [Manual de ARIADNA](docs/COMMANDS.md#ariadna--el-mapa-de-la-auditoría).

### JANO: la línea temporal de un caso (`urb jano`)

Convierte los registros y capturas que importas en BLUE en hechos que se entienden: «PC-07 conecta con actualiza-app.example:443 cada 60 s, 41 veces». Lo llamativo dice siempre por qué, las sugerencias dan otra explicación normal y todo vuelve al paquete o la línea original. Marcas lo importante y exportas la historia del caso. Sin IA y sin red; las capturas necesitan `tshark`. [Manual de JANO](docs/COMMANDS.md#jano--la-línea-temporal-de-un-caso).

### VULCANO: reglas que se prueban antes de activarlas (`urb vulcano`)

Coges algo que has visto en JANO, haces una regla y ves si salta con el ataque y si molesta con el tráfico normal. Al cambiar el número se recalcula todo al momento. Probar no crea alertas, cada alerta guarda la versión de la regla que la creó y todo se exporta en Sigma. Sin IA y sin red. [Manual de VULCANO](docs/COMMANDS.md#vulcano--la-fragua-de-reglas).

### TÁRTARO: una sesión de usar y tirar (`urb tartaro`)

`tartaro open raro.py` abre una terminal aislada con una copia de ese archivo. No ve tu carpeta, no tiene red y al salir se borra todo menos los resultados que elijas. También puedes dejar que llegue solo a tu víctima, a un modelo o a internet. Antes de ejecutar nada comprueba que el aislamiento funciona; si no puede confirmarlo, no abre. No es sitio para malware real. [Manual de TÁRTARO](docs/COMMANDS.md#tártaro--una-sesión-de-usar-y-tirar).

### MÍMIR: la memoria de tu terminal (`urb mimir`)

`mimir ffmpeg` busca en los comandos que lanzaste dentro de GOD, RED o BLUE, en tus notas y en tus tareas. Enseña cuál funcionó, cuándo y en qué carpeta. `Enter` lo deja escrito sin lanzarlo e `i` te lleva a la carpeta. Todo se queda en tu equipo y `mimir pausa` deja de apuntar. [Manual de MÍMIR](docs/COMMANDS.md#mímir--la-memoria-de-tu-terminal).

### Workspaces (`urb ws`)

Pulsa **W → N**, ponle un nombre, elige una plantilla y acepta la carpeta actual con **Enter**. En la vista previa puedes cambiar cada panel. **Save & open** guarda el conjunto y lo abre en una pestaña nueva de QTerminal. Con **F** puedes marcarlo como favorito para abrirlo después con **W → Enter**.

También puedes probarlo con `urb ws new Dev development` y `urb ws open Dev`. En **P** busca `Dev` para abrirlo o editarlo. [Plantillas, atajos y comandos](docs/COMMANDS.md#urb-workspace).

### Disposición de trabajo (`urb layout`)

Cada comando abre una pestaña nueva de QTerminal y lanza un comando por panel.

| Comando | Paneles por defecto |
|---|---|
| `urb layout 2` | GOD y el menú principal de URB |
| `urb layout 3` | GOD, RED y BLUE |
| `urb layout` o `urb layout 4` | Claude, BLUE, GOD y RED |
| `urb layout 5` | Los cuatro anteriores y el menú principal de URB |
| `urb layout 6` hasta `urb layout 9` | Los cinco anteriores y shells adicionales |

El layout de 4 paneles queda así.

```
┌──────────────┬──────────────┐
│ claude       │ urb blue     │
├──────────────┼──────────────┤
│ urb god      │ urb red      │
└──────────────┴──────────────┘
```

`urb layout edit 3` personaliza el de 3 paneles. Usa `show` para ver la configuración y `reset` para restaurarla. El de 4 usa `~/.config/urb-tools/layout.conf` con posiciones `tl`, `tr`, `bl` y `br`. Los demás usan `layout-N.conf` con posiciones numeradas desde `1`. En cada línea se indica la posición, la carpeta (`.` para la actual) y el comando (`-` para dejar solo la shell). Requiere QTerminal y `busctl`.

Para elegir las ventanas en la propia orden, dilas por su nombre: `urb layout claude god red blue`. Van de izquierda a derecha y de arriba abajo, y no cambia ningún fichero. Valen `god`, `red`, `blue`, `claude`, `codex`, `urb` y `zsh`.

Para añadir un panel a la pestaña en la que ya estás, usa `urb layout add claude` o `urb layout add codex`. También admite `god`, `red` y `blue`. El panel aparece debajo del actual y arranca en la misma carpeta. Claude y Codex requieren que sus comandos estén disponibles en la shell de QTerminal.

**HUD:** con suficiente anchura (GOD desde 140 columnas, RED desde 150) aparece `SES n`, el número de sesiones URB activas. Se calcula como mucho una vez cada 10 s (caché compartida en `$XDG_RUNTIME_DIR`) y no consulta tmux si no existe el socket. Con menos anchura, se oculta.

---

## Arquitectura

```
urb-tools/
├── bin/urb               # CLI: opciones globales y despacho de comandos
├── bin/urb-help          # acceso directo a 'urb help' (sin ayuda propia)
├── commands/             # Command Engine: red-recon.spec, serve.spec (datos)
├── docs/                 # manual: COMMANDS.md (referencia), EXAMPLES.md (flujos), ATAJOS.md (teclado)
├── lib/
│   ├── engine.sh         # Command Engine: lee .spec, modificadores, precedencia, ayuda
│   ├── utils.sh          # colores, mensajes, validación de entradas, config segura
│   ├── ui.sh             # motor TUI: tema, cajas, barras, búfer de dibujo, teclado, menús
│   ├── system.sh         # lectura de datos reales (/proc, ip, df…)
│   ├── lab.sh            # contexto de laboratorio y objetivo (.urb-lab, active-lab)
│   ├── diagnose.sh       # diagnóstico de errores (confirmed / possible / unknown)
│   ├── findings.sh       # hallazgos: formato, bloqueo, IDs, evidencias, notas
│   ├── scans.sh          # índice de escaneos (S-NNN), estados, latest, caché de servicios
│   ├── nmap_services.py  # XML de nmap → inventario (Python 3, solo biblioteca estándar)
│   └── dashboard.sh      # URB Terminal (dashboard principal)
├── modules/              # scan, network, monitor, logs, ctf, settings, red, findings, inventory, serve, sessions
├── godmode/              # URB God Mode (independiente de los módulos)
│   ├── god.sh            # activación, sesión tmux aislada, salida, --status/--kill/--attach-only
│   ├── session.sh        # perfiles y consultas de sesión de solo lectura (compartido)
│   ├── tmux.conf         # configuración tmux propia (nunca usa ~/.tmux.conf)
│   ├── profiles/         # perfiles visuales: god, red y blue (datos)
│   ├── zsh/              # ZDOTDIR temporal: carga tu ~/.zshrc + prompt URB/RED + urblab
│   ├── hud/status.sh     # HUD de la barra de estado (datos reales)
│   ├── animations/fx.sh  # animaciones de entrada y salida
│   └── themes/           # urb.theme (base) y red.theme (datos: Bash, Zsh y tmux)
├── config/default.conf
├── site/                 # web del proyecto (GitHub Pages)
├── tests/                # runner en Bash puro + fixtures
├── install.sh / uninstall.sh
```

Decisiones técnicas:

- **Bash puro, sin dependencias obligatorias.** El menú y el dashboard usan un motor propio (`tput` y secuencias ANSI). `fzf` y `figlet` son mejoras opcionales.
- **Sin parpadeo:** cada frame se compone en un búfer y se escribe con un solo `printf` en la pantalla alternativa.
- **Terminal siempre restaurada:** un único punto de entrada y salida de la TUI (`ui_screen_enter`/`ui_screen_leave`, idempotentes) y traps de `EXIT`, `INT`, `QUIT`, `TERM` y `HUP` (cursor, eco, `stty` original y pantalla principal); `Ctrl+Z` no suspende la TUI.
- **Dashboard como lanzador:** GOD, RED, la Zsh normal y la ayuda se ejecutan como procesos hijos en la pantalla principal, reutilizando `urb god`/`urb red`/`urb sessions attach` (sin implementaciones paralelas). El dashboard usa manejadores no-op para `INT`/`QUIT`/`TSTP` mientras el hijo corre: la señal llega al hijo y el dashboard sobrevive.
- **Aislamiento:** cada módulo lanzado desde el dashboard corre en una subshell, así que un error o un Ctrl+C dentro de un módulo te devuelve al dashboard.
- **Sin `set -e`:** los errores esperables (herramienta ausente, permisos, entradas inválidas) se comprueban y se informan con códigos de salida (`2` = uso incorrecto, `127` = falta una herramienta, `130` = cancelado).
- **Seguridad:** sin `eval`, entradas validadas (IP/CIDR/hostname/puertos/nombres), nada que empiece por `-` llega a nmap como objetivo, `sudo` solo para el comando que lo necesita y tras avisar.

Para añadir un módulo, crea `modules/<nombre>.sh` con `<nombre>_main` (CLI) y `<nombre>_menu` (interactivo). Después cárgalo en `bin/urb` y añádelo a `DASH_ITEMS` en `lib/dashboard.sh` (sección `TOOLS`). Un entorno nuevo (p. ej. DEV) es una línea `env` en `DASH_ITEMS` (estado `soon` hasta que exista) más su `godmode/profiles/<nombre>.profile`.

## Tests

```bash
bash tests/run.sh            # todos
bash tests/run.sh logs       # solo los ficheros que contienen "logs"
shellcheck -x bin/urb lib/*.sh modules/*.sh godmode/*.sh godmode/hud/*.sh godmode/animations/*.sh install.sh uninstall.sh tests/*.sh
```

## Versiones y hoja de ruta

| Versión | Qué es |
|---|---|
| **1.0** | Todo lo que ya existía antes de la práctica del máster (tag `v1.0`) |
| **1.X** | Las entregas de la práctica |
| **1.5** | MÍMIR, ODÍN con y sin IA, ARIADNA, JANO, VULCANO, el vínculo RED-BLUE, los temas y `urb demo`. Probada con un caso real en Kali |
| **2.0** | La práctica terminada, con el alcance de [docs/URB-TOOLS-2.0.md](docs/URB-TOOLS-2.0.md) |

`urb version` muestra la versión y `urb about`, además, la revisión de Git. Lo previsto para la 2.0 y lo que se deja para la 2.1 está en ese documento.

Ideas anteriores, sin versión asignada: más patrones de logs (fail2ban), exportar a CSV e informes HTML/PDF.

## Licencia

MIT. Consulta [LICENSE](LICENSE).
