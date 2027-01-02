# Diario del proyecto — URB-Tools

## 2026-11-11 · Fase 1 (MVP)

**Entorno de prueba:** WSL Ubuntu 26.04 (bash 5.3, nmap 7.98, fzf, figlet, shellcheck instalados con apt en WSL).
Todavía no se ha probado en Kali.

### Estado por feature

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| CLI `urb` (help, version, errores) | ✅ | ✅ | ✅ (HOME temporal en WSL) | ✅ WSL |
| Dashboard TUI | ✅ | — (manual) | ✅ | ✅ WSL vía pty (`script`): 110x34, 100x30, 80x24, 66x26 |
| RECON (nmap, progreso, tabla, guardado, Ctrl+C) | ✅ | ✅ | ✅ | ✅ WSL: localhost con un servicio real; cancelación en CLI y TUI |
| NETWORK (summary, ifaces, routes, conns, discover, check) | ✅ | ✅ | ✅ | ✅ WSL |
| MONITOR (en vivo y `--once`) | ✅ | ✅ | ✅ | ✅ WSL vía pty |
| LOGS (summary, auth, ssh, errors, search, --file) | ✅ | ✅ (fixture) | ✅ | ✅ WSL con journald (sin auth.log) |
| CTF (new/list/path, scans dentro del lab) | ✅ | ✅ | ✅ | ✅ WSL (también desde la TUI) |
| SETTINGS / config / doctor | ✅ | ✅ | ✅ | ✅ WSL |
| install.sh / uninstall.sh | ✅ | ✅ (HOME temporal) | — | ⏳ Kali real |

Resultado: `bash tests/run.sh` → 49/49 · `shellcheck -S warning` → 0 avisos.

### Pendiente de probar en Kali (VM)

```bash
git clone https://github.com/Urbii22/urb-tools.git && cd urb-tools && ./install.sh
urb doctor
urb                                   # en qterminal: revisar colores, tamaño, logo
urb scan <IP-de-lab> --profile quick
urb scan <IP-de-lab> --profile stealth --sudo
urb network discover 192.168.56.0/24 --sudo   # red host-only de la VM
urb logs                              # Kali: auth.log o journald; ¿usuario en grupo adm?
openvpn <htb.ovpn>  →  urb            # el panel debe mostrar "VPN ● ACTIVE tun0 10.10.x.x"
./uninstall.sh
```

Pendiente: zsh como shell por defecto (PATH a `~/.local/bin`), qterminal y fuentes Unicode.

## 2026-11-11 · Instalador: lanzador seguro y actualización con rollback

- `install.sh` solo sustituye `~/.local/bin/urb` si apunta a una instalación de URB-Tools (marcador `.urb-install`) o a un árbol de código de URB-Tools (`--link`). Un destino que solo acabe en `/bin/urb` ya no basta. La comprobación se hace antes de modificar nada.
- Actualización transaccional: copia y verifica en `urb-tools.new.<pid>` (ficheros, `bash -n`, `urb version`), mueve la anterior a `urb-tools.old.<pid>`, activa la nueva y verifica a través del lanzador. Si algo falla, restaura la app y el lanzador anteriores; la copia temporal solo se borra al terminar con éxito.
- Tests: 55/55 (10 del instalador, entre ellos el fallo simulado durante una actualización) · ShellCheck sin avisos.
- `uninstall.sh` usa la misma validación: ya no borra enlaces ajenos acabados en `/bin/urb` (58/58 tests).

## 2026-11-12 · Fase 2: URB God Mode (`urb god`)

**Arquitectura:** `godmode/god.sh` (proceso independiente; `bin/urb` solo le pasa la orden) → servidor tmux propio (`-L urb-god`, `godmode/tmux.conf`) → Zsh real con `ZDOTDIR=godmode/zsh`, que carga `~/.zshenv` y `~/.zshrc` del usuario sin modificarlos y añade el prompt URB. HUD = barra de estado de tmux (`hud/status.sh`, que reutiliza `lib/system.sh`). Paleta compartida en `themes/urb.theme`. Animaciones en `animations/fx.sh`.

**Semántica:** `exit` cierra la sesión · `Ctrl+B d` (o cerrar la ventana) desconecta y conserva los procesos · `urb god` reconecta · `urb god --kill` termina solo la sesión de God Mode.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| `urb god` (arranque, reconexión, salida) | ✅ | ✅ | ✅ (HOME temporal) | ✅ WSL en pty (`script`), no en QTerminal |
| Zsh real (directorio de partida, alias y `.zshrc` del usuario, historial, Ctrl+C) | ✅ | ✅ | ✅ | ✅ WSL |
| Aislamiento (otro servidor tmux intacto, `.zshrc` sin cambios, sin `~/.tmux.conf`) | ✅ | ✅ | — | ✅ WSL |
| HUD (CPU, RAM, IP, VPN, Git, hora) | ✅ | ✅ | ✅ | ✅ WSL (VPN activa sin probar) |
| Animaciones de entrada y salida | ✅ | ✅ | ✅ | ✅ WSL en pty |
| Instalador y desinstalador (copia, verificación, rollback, aviso de sesión abierta) | ✅ | ✅ | ✅ | ⏳ Kali |

**Pendiente de probar en Kali / QTerminal:**

```bash
cd ~/urb-tools && git pull && ./install.sh     # ofrecerá instalar tmux si falta
urb god --check
urb god                                        # animación, HUD arriba, prompt [GOD]
#   dentro: ls, Tab (autocompletado), flecha arriba (historial), htop/vim, sudo -v
#   redimensionar la ventana de QTerminal → el HUD se adapta
#   Ctrl+B d → "Detached…" → urb god → vuelve a la misma sesión
#   exit → "God Mode off" y la terminal queda como antes (título, cursor, scroll)
openvpn <htb.ovpn> → urb god                   # el HUD debe mostrar "● VPN tun0 10.10.x.x"
urb god --kill
```

A comprobar en QTerminal: que los glifos (◆ ▌ ╭ ╰ ❯ ✘ ⚙) se vean bien con la fuente de Kali, los colores de 256, y si QTerminal restaura el título de la ventana (`\e[22;0t` / `\e[23;0t`).

**2026-11-12 · Verificado en vivo en Kali (God Mode):** Diego confirma que `urb god` funciona en su Kali (QTerminal). Sin datos todavía sobre los puntos de detalle (VPN activa en el HUD, título de la ventana): si aparece algún problema, se anota aquí.
- Pendiente en Kali: `./install.sh` dos veces seguidas, `git pull && ./install.sh` como actualización, y `./install.sh --link`.

## 2026-11-12 · URB Red v0.1 (`urb red`)

**Arquitectura**
- **Motor visual de perfiles:** `godmode/god.sh --profile <nombre>` lee `godmode/profiles/*.profile` (datos validados: nombre, etiqueta, sesión, socket, tema y HUD). `god` reproduce exactamente el comportamiento anterior; `red` usa el socket `urb-red`, la sesión `red`, `themes/red.theme` y el HUD `red`.
- **Contexto de laboratorio:** `lib/lab.sh`. Metadatos en `<lab>/.urb-lab` (`name`, `created`, `target`); `state/active-lab` es solo la referencia al laboratorio seleccionado y se valida al usarla. Prioridad: el directorio actual (`.urb-lab` en él o en un padre) va antes que la selección global. Escrituras atómicas que conservan las demás claves. `ctf_find_lab_root` delega en `lab_find_root`.
- **Objetivos:** `lab_target_read`/`lab_target_set` (un objetivo principal, `target=`). Es el único punto de acceso, para poder admitir varios objetivos más adelante.
- **Ejecución:** `recon initial` envuelve `scan_main` (perfil `default`, `-o <lab>/scans`). `scan_main` expone `SCAN_LAST_BASE`/`SCAN_LAST_RC`, conserva el `.log` si nmap falla y no sobrescribe resultados del mismo segundo.
- **Diagnóstico:** `lib/diagnose.sh`, con reglas como datos (`confirmed`/`possible`/`unknown`). Solo lee el código de salida, el `.log` y el `.nmap`; no hace tráfico de red ni reintentos.
- **Zsh RED:** segmento laboratorio ▸ objetivo resuelto en Zsh nativo (sin procesos) y la función `urblab` (hace `cd` en la shell actual).

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| `urb red` (shell, HUD rojo, prompt, animación) | ✅ | ✅ | ✅ (HOME temporal) | ✅ WSL en pty; no en QTerminal |
| `lab new/use/list/path`, `status` | ✅ | ✅ | ✅ | ✅ WSL |
| `target set/show` (persistente, atómico, validado) | ✅ | ✅ | ✅ | ✅ WSL |
| `recon initial` (+ `--target` sin guardar) | ✅ | ✅ (nmap simulado) | ✅ | ⏳ nmap real contra un laboratorio |
| Diagnóstico de errores | ✅ | ✅ | ✅ | ✅ WSL (simulado) |
| Aislamiento GOD/RED | ✅ | ✅ (pty real) | — | ✅ WSL |
| `urblab` | ✅ | ✅ | ✅ | ✅ WSL en pty |

**Pendiente de probar en Kali / QTerminal**

```bash
cd ~/urb-tools && git pull && ./install.sh
urb red lab new htb-lame --target 10.10.10.3
urb red status
openvpn <htb.ovpn>        # en otra terminal
urb red                    # tema rojo, HUD: LAB htb-lame │ TGT 10.10.10.3 │ ● VPN tun0 …
#   dentro: cd /tmp → urblab → vuelves al laboratorio
#   urb red recon initial  → resultados en ~/urb-labs/htb-lame/scans/
#   urb god (en otra ventana) → sesión GOD independiente
urb red --kill
```

**Limitaciones v0.1:** un solo objetivo por laboratorio; `recon initial` usa solo el perfil `default`; el diagnóstico cubre solo nmap; al reconectar con `urb red` se entra en la sesión existente (con su directorio), y el HUD muestra el laboratorio del directorio del panel activo.

## 2026-11-12 · Sesiones: fallo de tmux, `urb sessions` e indicador SES

**Investigación del informe** («`no such session: =red`» y `[exited]` tras `Ctrl+B d` en RED)
- **Causa confirmada y corregida — mensaje `no such session: =red`:** `god.sh` configuraba cada sesión nueva con `set-environment`/`set-option -t "=red"`. En tmux 3.6 esos dos comandos **no** aceptan el prefijo `=` (buscan una sesión llamada «=red»), así que fallaban **siempre**, en GOD y en RED. Consecuencia: las ventanas y paneles nuevos (`Ctrl+B c`, divisiones) no heredaban la Zsh ni el entorno del perfil. Corrección: nombre sin `=` (en el socket privado solo hay sesiones nuestras) y comprobación del resultado, sin reintentos.
- **No reproducido — sesión perdida con `Ctrl+B d`:** en WSL, 5 de 5 desconexiones conservaron la sesión. `Ctrl+B Ctrl+D` también la conserva (tmux ignora esa combinación). `[exited]` solo lo imprime tmux cuando termina la última shell (`exit`, `Ctrl+D`, la shell muere) o cuando la sesión se cierra desde fuera. **La causa exacta del caso observado sigue sin encontrarse.**
- **Para encontrarla la próxima vez:** `god.sh` informa ahora de cómo terminó cada conexión: desconexión, «Session ended: its last shell exited… or it was closed» o «tmux server ended unexpectedly» (código 1). Si la sesión muere justo al crearse, también lo dice («its shell exited»).

**`urb sessions`** (`modules/sessions.sh`, apoyado en `godmode/session.sh`)
- `list`, `info`, `attach` (solo reconecta; usa `god.sh --attach-only`) y `kill` (pide confirmación siempre salvo `--yes`; `kill-session` solo en el socket de ese perfil).
- Estados `attached` / `detached` / `none` / `error`. Un socket huérfano (servidor terminado) cuenta como `none`. Consultar nunca crea sesiones ni servidores.
- El análisis de perfiles salió de `god.sh` a `godmode/session.sh` para compartirlo, sin cambiar el comportamiento de `urb god`/`urb red`.

**HUD:** `SES n` solo con anchura suficiente (GOD ≥ 140, RED ≥ 150). Caché de 10 s en `$XDG_RUNTIME_DIR/urb-god-$UID/sessions` y ninguna llamada a tmux si no existe el socket.

| Comprobado automáticamente (WSL, pty real) | Pendiente de probar a mano en Kali / QTerminal |
|---|---|
| Sin «no such session» al crear; las ventanas nuevas heredan el perfil | Que el aviso no vuelva a aparecer al abrir RED/GOD |
| Detach conserva la sesión; `exit`, `Ctrl+D` y el cierre externo la terminan con mensaje; la pérdida del servidor da error (código 1) | Repetir varias veces `Ctrl+B d` en RED y anotar si alguna vez aparece `[exited]` |
| `urb sessions` (estados, info, attach sin crear, kill con confirmación, aislamiento GOD/RED, estado error) | Ver `SES n` en el HUD con la ventana maximizada |
| Caché del indicador (sin llamadas a tmux dentro de los 10 s) | |

**Guía rápida en Kali**

```bash
cd ~/urb-tools && git pull && ./install.sh
urb sessions                      # god none · red none
urb god                           # crear GOD → Ctrl+B d (desconectar)
urb red                           # crear RED → Ctrl+B c (ventana nueva: prompt [RED]) → Ctrl+B d
urb sessions                      # god detached · red detached
urb sessions info red             # 2 ventanas, paneles con su directorio
urb sessions attach red           # reconectar → Ctrl+B d
urb sessions kill red             # pide confirmación → y
urb sessions                      # red none · god detached (GOD intacta)
urb sessions attach red           # error: no existe (no se crea)
urb god                           # reconectar GOD → exit → "God Mode off. Session ended…"
```

Si alguna vez una desconexión acaba en `[exited]`, anota el mensaje que imprime `urb` justo después y la salida de `urb sessions`.

**2026-11-12 · Verificado en vivo en Kali (sesiones):** Diego confirma que todo funciona: `urb sessions` (list/info/attach/kill), las ventanas nuevas con el perfil, desconexión y reconexión de GOD y RED, y el aislamiento entre ambos. La desaparición puntual de RED tras `Ctrl+B d` no se ha vuelto a observar; su causa sigue sin confirmarse.

## 2026-11-12 · Fase 3: Findings & Investigation Manager

**Decisiones**
- **Un fichero por hallazgo** (`<lab>/findings/F-NNN.finding`, líneas `clave=valor`). Si uno se daña, los demás se siguen leyendo; cada cambio reescribe un solo fichero; el ID coincide con el nombre del fichero. Sin SQLite ni dependencias nuevas.
- **Integridad del formato:** ningún valor admite caracteres de control, así que un texto no puede crear líneas ni claves. La clave termina en el primer `=` y la fecha de `note`/`log` tiene longitud fija, por eso `=` y `|` son seguros en los textos. Un fichero con líneas inválidas, un ID que no coincide, sin título o con un estado desconocido se muestra como `damaged` y **no se modifica**. Las claves desconocidas (reservadas para futuras importaciones: `host`, `port`, `service`, `url`, `source`…) se conservan al reescribir.
- **IDs:** `max(.seq, mayor ID existente) + 1`, calculado con el bloqueo tomado. El fichero nuevo se publica con `ln` (falla si el destino existe), así que nunca se sobrescribe un hallazgo. `.seq` es monótono mientras esté íntegro: borrar un hallazgo no libera su ID. **Límite de la recuperación:** si se pierde o se corrompe `.seq` (se avisa) se recalcula desde el mayor ID existente; si además se había borrado a mano el hallazgo con el ID más alto, ese número podría volver a usarse (nunca sobre un fichero existente).
- **Bloqueo:** el enlace simbólico `<lab>/.urb-lock`, cuyo destino es «pid host epoch», se crea de forma atómica junto con su contenido. Un bloqueo es abandonado si su proceso no existe en este host o tiene más de 120 s; antes de borrarlo se vuelve a comprobar que sigue siendo el mismo. Se libera también ante Ctrl+C o un error. Si está ocupado, se espera ~10 s y se falla con un mensaje claro. *Fallo encontrado en las pruebas:* la primera versión (`mkdir` + fichero `owner`) tenía un instante en el que el bloqueo existía sin dueño y otro proceso podía tomarlo por abandonado: con 12 altas simultáneas, 2 fallaban (el `ln` impidió que se pisara nada). La versión con enlace simbólico pasa 12/12.
- **Notas:** las generales van en el `notes/notes.md` de siempre (una sola fuente; se crea si un laboratorio antiguo no lo tiene; nunca se pierde el contenido existente). Las de cada hallazgo, en su fichero (`note=`), con el historial de estados aparte (`log=`).
- **Evidencias:** solo referencias internas. Se resuelven con `readlink -f`, la ruta real debe quedar dentro del laboratorio y se guarda relativa a él. Se rechazan los enlaces que salen del laboratorio, las rutas externas, los directorios y los metadatos de URB. `--external` no se implementa.
- **Estados:** `pending`, `investigating`, `suspected`, `confirmed`, `discarded` y `checked` (alias `potential`, `completed`). `confirmed` significa «verificado con evidencia», no «vulnerabilidad».

| Comprobado automáticamente (WSL) | Pendiente de probar a mano en Kali |
|---|---|
| Crear/listar/mostrar, IDs estables y monótonos, estados y alias, notas, evidencias (internas, duplicados, enlaces y rutas externas rechazados) | Uso real durante una investigación |
| Inyección de campos imposible; textos con `= \| $( )` intactos | Colores de estados en QTerminal |
| 12 altas y 10 notas simultáneas sin pérdidas; bloqueo abandonado y bloqueo ocupado | `urb red notes edit` con tu `$EDITOR` |
| Escrituras fallidas sin pérdida de datos; ficheros dañados sin modificar | Uso dentro de `urb red` tras desconectar y reconectar |
| Aislamiento entre laboratorios, prioridad del directorio, laboratorios antiguos de `urb ctf`, `--no-color` | |

**Prueba en Kali (sin otra máquina virtual: un laboratorio ficticio con un servicio local)**

```bash
cd ~/urb-tools && git pull && ./install.sh
urb red lab new demo --target 127.0.0.1
python3 -m http.server 8080 --bind 127.0.0.1 &      # servicio de prueba local
urb red recon initial                                # escaneo real a tu propia máquina
urb red findings add "HTTP 8080 (python http.server)" --desc "Listado de directorios"
urb red findings add "SSH config" --status suspected
urb red findings status F-001 investigating
urb red findings note F-001 "Directory listing visible en /"
urb red findings evidence F-001 scans/$(ls ~/urb-labs/demo/scans | grep '\.nmap$' | head -n1)
urb red findings evidence F-001 /etc/passwd          # debe rechazarse (fuera del laboratorio)
urb red findings status F-002 discarded
urb red notes add "Enumeración inicial terminada"
urb red findings                                     # lista + resumen
urb red findings show F-001
urb red status                                       # incluye el resumen de hallazgos
kill %1                                              # parar el servidor de prueba
# Cerrar la terminal (o reiniciar Kali), abrir otra y repetir: urb red findings → todo sigue ahí
```

**Limitaciones:** sin edición de título ni descripción (`findings add` los fija; se puede editar el fichero a mano), sin borrado desde la CLI, descripción de una sola línea, sin importación automática desde nmap ni informes (planificado), y las evidencias solo pueden estar dentro del laboratorio.

## 2026-11-12 · Scan Manager + inventario de servicios + mejoras de uso

**Problema de partida:** asociar el último escaneo a un hallazgo obligaba a escribir `"scans/$(ls … | grep '\.nmap$' | head -n1)"`. Ahora basta con `urb red findings evidence F-001 --scan latest`.

**Decisiones**
- **Índice `scans/.index`** (`S-NNN|base|epoch`), que solo crece y se escribe de forma atómica bajo el bloqueo del laboratorio (reutiliza el de findings). Los escaneos que ya existían se indexan la primera vez por orden temporal; los nuevos, al consultarlos o al terminar `recon initial`. Un ID no cambia mientras se conserve el índice, aunque se borren los ficheros (se ve como `missing`). **Límite de la recuperación:** con el índice corrupto se ignoran las líneas dañadas; con el índice borrado se reconstruye y los IDs pueden no coincidir con los antiguos. Las evidencias guardan la ruta, no el ID.
- **Hora fiable:** el nombre del fichero (`AAAAMMDD-HHMMSS`, que pone URB), después `start=` del XML y por último la fecha de modificación. `latest` es el escaneo **completo** más reciente.
- **Estados** calculados al consultar: `complete` (XML con `exit="success"` y `.nmap`), `incomplete` (sin `<finished>`), `failed` (`.log` conservado o `exit` de error), `partial` (faltan ficheros), `missing`.
- **Servicios:** `lib/nmap_services.py` (Python 3, solo biblioteca estándar, `xml.etree.iterparse`). La fuente de verdad son los XML; `scans/.services` es una caché derivada que se reconstruye solo cuando cambia su sello (índice + tamaño y fecha de cada XML), o con `services refresh`. Hay una fila por host + protocolo + puerto con la observación más reciente; que un puerto no aparezca en un escaneo posterior no lo marca como cerrado. El historial guarda la procedencia. Un XML truncado conserva los hosts completos (marcados con `*`) y un XML roto se ignora sin afectar a los demás.
- **Relación futura:** escaneo = `S-NNN`, servicio = `host:puerto/proto` (clave natural, sin tabla extra) y hallazgo = `F-NNN`. Los hallazgos ya conservan las claves `service=` y `scan=` si se añaden, sin duplicar la fuente de verdad.
- **Autocompletado Zsh** (solo GOD/RED, `compdef _urb_complete urb`): listas fijas más lectura de `findings/F-*.finding`, `scans/.index` y `scans/.services` con funciones nativas de Zsh. Sin procesos, sin XML y sin nmap.

**Fallos encontrados en las pruebas:**
1. Si el índice todavía no existía, la primera indexación fallaba.
2. `BASH_REMATCH` se sobrescribía al validar el nombre base (el mismo patrón de fallo que en findings).
3. `read` con `IFS=$'\t'` fundía los campos vacíos de la caché y desplazaba columnas: ahora se separa por `\x1f`.

| Comprobado automáticamente (WSL) | Pendiente de probar a mano en Kali |
|---|---|
| Indexación de escaneos antiguos, IDs estables, escaneos nuevos, `latest` y estados | Con los escaneos reales del laboratorio `demo` |
| Concurrencia del índice, índice corrupto o borrado | Autocompletado con Tab en QTerminal |
| `--scan latest/S-NNN`, duplicados, sin `.nmap`, sin escaneos | Tablas a la anchura habitual de QTerminal |
| Varios hosts, TCP/UDP, versiones desconocidas, última observación, ausencia ≠ cerrado | |
| XML truncado e inválido, caché (no se reconstruye sin cambios), `refresh` | |
| Sin tráfico de red (nmap, ping, curl y nc como trampas) y sin python3 (código 127) | |

**Prueba en Kali con el laboratorio `demo` existente**

```bash
cd ~/urb-tools && git pull && ./install.sh
urb red lab use demo
urb red scans                                   # tus escaneos de antes, ahora con S-001…
urb red scans show latest
urb red services                                # 127.0.0.1  8080/tcp  open  http …
urb red services show 8080
urb red findings evidence F-001 --scan latest   # sin rutas
urb red findings show F-001
urb red                                         # dentro: urb red findings evidence F-001 --scan <Tab>
```

**Limitaciones:** sin enlace operativo hallazgo ↔ servicio todavía (solo el diseño), sin comparar escaneos, `recon initial` sigue usando solo el perfil `default`, y el autocompletado de nombres de laboratorio asume `~/urb-labs`.

## 2026-11-12 · Command Engine v0.1 + manual completo

**Arquitectura**
- **`lib/engine.sh`** lee las especificaciones `commands/*.spec` (datos `clave=valor` validados, nunca ejecutados): `modifier=nombre|grupo|flags|desc`, `option=nombre|tipo|defecto|clave_config|desc`, `group=`, `note=` y `example=`.
- **Análisis:** los modificadores no dependen del orden, se normalizan al orden del `.spec` y se rechazan los desconocidos, los repetidos y dos del mismo grupo. Las opciones van siempre como `--opción valor` (se rechaza `--opción=valor`) y se validan por tipo (`target`, `port`, `ip`, `dir`, `flag`).
- **Precedencia de valores:** explícito > configuración del usuario > defecto del `.spec`.
- **Una sola definición:** de cada `.spec` salen la validación, la ayuda (`urb help red recon`, `urb help serve`) y el autocompletado (Zsh lee el `.spec` de forma nativa). Un comando nuevo = un `.spec` + un manejador.
- **`urb red recon <modificadores>`:**
  - Usa `RECON_BASE` + `RECON_MOD_<mod>` de la configuración, que el usuario puede ajustar.
  - `slow` sustituye el `-T` de la base; la comprobación final rechaza dos `-T` o dos selecciones de puertos aunque la configuración se edite a mano. `quick`, `full` y `udp` forman el grupo `ports`.
  - Llama a `scan_main` por una **interfaz interna**: arrays `SCAN_ENGINE_ARGS` y `SCAN_ENGINE_OPTS` que solo existen en el mismo proceso, porque las variables de entorno no pueden ser arrays. No hay ninguna opción pública de argumentos libres.
  - `scan_build_cmd` es la **única** función que construye el comando, tanto para la ejecución real como para `--dry-run`.
  - `urb scan` y `recon initial` no cambian.
- **`urb serve`:** `python3 -m http.server` con `127.0.0.1:8000` por defecto (configurable con `SERVE_PORT`/`SERVE_BIND`).
  - Detecta el puerto ocupado antes de arrancar, intentando reservarlo con Python, y rechaza los puertos privilegiados sin root.
  - Una dirección no local exige confirmación o `--yes`. Ctrl+C lo detiene con el código 0. No toca el firewall.
- **Ayuda:**
  - `red_help` se divide en secciones (`urb help red <sección>`) y el `--help` de cada subcomando muestra su sección.
  - `urb help` admite temas y subtemas; un tema desconocido devuelve el código 2.
  - `bin/urb-help` es un lanzador de una línea que ejecuta `urb help` (sin duplicar la ayuda). El instalador lo crea con las mismas reglas de propiedad y rollback, respeta un `urb-help` ajeno, y el desinstalador solo borra el suyo.
  - `urb manual` abre `docs/COMMANDS.md` con `less`, o muestra la ruta.
- **Documentación:** `docs/COMMANDS.md` (14 secciones, en español) y `docs/EXAMPLES.md` (8 flujos). Los tests comprueban que cada comando, subcomando, modificador, opción, clave de configuración y estado está documentado, y que los ejemplos solo usan comandos reales.

**Fallos encontrados en las pruebas:** la columna de perfil de `scans` cortaba las combinaciones (`quick-versions`). Además, dos pruebas de Ctrl+C estaban mal planteadas: un proceso lanzado con `&` tiene SIGINT ignorado, así que ahora se prueban en una pseudo-terminal real.

| Comprobado automáticamente (WSL) | Pendiente de probar a mano en Kali |
|---|---|
| `quick versions` = `versions quick` (comando idéntico) y otras permutaciones | `urb red recon quick versions` real contra el laboratorio `demo` |
| Modificadores repetidos, desconocidos e incompatibles; `--opción=valor`; valores inválidos | Autocompletado con Tab de los modificadores y de `serve`/`help` en QTerminal |
| Precedencia explícito > config > defecto; `slow` sin doble `-T`; configuración manipulada | `urb manual` con `less` |
| `--dry-run` sin nmap, sin sudo, sin ficheros, sin carpetas y sin bloqueo | `urb serve` y un navegador real; Ctrl+C |
| Interfaz interna no accesible desde el entorno ni la CLI | |
| `serve`: puerto por defecto y personalizado, ocupado, privilegiado, inválido, sin python3, no local con y sin `--yes`, Ctrl+C (pty) | |
| `urb help`, secciones, `urb-help` idéntico, `urb manual`; instalación y desinstalación de `urb-help` | |
| Cobertura de la documentación y ejemplos válidos | |

**Prueba en Kali**

```bash
cd ~/urb-tools && git pull && ./install.sh
urb-help                                   # ayuda general (también: urb help)
urb-help red recon                         # modificadores generados desde el .spec
urb red lab use demo
urb red recon quick versions --dry-run     # comando nmap exacto, sin ejecutar
urb red recon versions quick --dry-run     # mismo comando
urb red recon quick versions               # escaneo real → S-00N
urb red scans && urb red services
urb red recon quick full                   # error: incompatibles
cd ~/urb-labs/demo && urb serve            # http://127.0.0.1:8000/ → abrir en el navegador → Ctrl+C
urb serve --bind 0.0.0.0                   # pide confirmación
urb manual                                 # manual completo (q para salir)
urb manual examples
urb red                                    # dentro: urb red recon <Tab><Tab> · urb serve --<Tab> · urb help red <Tab>
```

**Limitaciones:** el motor gestiona `red recon` y `serve`; el resto de comandos conserva su propio análisis de argumentos (migrarlos es trabajo futuro). Los ejemplos de `.spec` están en inglés, como el resto de la ayuda de la CLI; el manual está en español. `urb manual` usa `less` (sin renderizar Markdown).

## 2026-11-12 · Dashboard 2.0: centro de control (GOD, RED, BLUE, Zsh normal)

**Entorno de prueba:** WSL Ubuntu 26.04 (bash 5.3, tmux 3.6, zsh), pseudo-terminal real con `script` y capturas de pantalla con `tmux capture-pane`. **No se ha probado en QTerminal ni en Kali**: nada de lo de abajo es una prueba visual en QTerminal.

**Qué cambia**
- **Menú en tres secciones**, todo a una tecla y sin submenús:
  - TERMINAL ENVIRONMENTS: `G` GOD · `R` RED · `B` BLUE (*COMING SOON*, atenuado y no seleccionable) · `Z` NORMAL SHELL.
  - CYBERSECURITY TOOLS: `1`–`5`, con los mismos números de siempre.
  - SYSTEM: `6` SETTINGS · `S` SESSIONS · `H` HELP · `Q`/`Esc` EXIT. El refresco manual pasa de `r` a `Ctrl+L`.
- **Elementos como datos** (`DASH_ITEMS`: sección, tecla, tipo, destino, estado `ready`/`soon`). Un perfil futuro (DEV, BLUE) es una línea más su `.profile`.
- **GOD y RED:** se lanzan como procesos hijos con los lanzadores de siempre (`urb_god`, `red_main`, `sessions_attach`, que hacen `exec god.sh` dentro de una subshell). No hay ninguna implementación paralela.
  - Al volver se distingue entre detach, salida y fallo, usando el código de `god.sh` y el estado real de la sesión **después**.
  - El menú muestra `● detached` / `● attached` en vivo.
- **NORMAL SHELL:** `zsh -i` real en el directorio actual, con la configuración del usuario.
  - Si `urb` se abrió dentro de GOD/RED, se restaura el `ZDOTDIR` del usuario y se quitan `URB_GOD`, `URB_PROFILE*` y las opciones globales (`-y`).
  - `exit` vuelve al dashboard. Si falta zsh o termina al arrancar, aparece un aviso y se sigue en el menú.
- **Diseño adaptable:** mínimo 50×12, arriba a la izquierda.
  - Primero se ocultan los paneles de información y después el menú se desplaza (`↑ more` / `↓ more`).
  - Desde 100 columnas, el menú va a la izquierda y los paneles se apilan a la derecha.
- **`START_MODE=dashboard|god|red`** (por defecto `dashboard`). Se valida en `urb config set`; `blue` y otros valores se rechazan con el código 2.
  - Si el valor guardado no es válido o el entorno no abre, se informa y se abre el dashboard.
  - `urb dashboard` abre siempre el menú.

**Estado de la terminal (`lib/ui.sh`)**
- Un único punto de entrada y salida, idempotente: `ui_screen_enter` / `ui_screen_leave`.
- El `stty` se guarda una vez (el de la shell que lanzó `urb`) y es el que se restaura siempre.
- `ui_mouse_reset` apaga solo los modos de informe de ratón (1000/1002/1003/1005/1006/1015), y solo tras un hijo con tmux. No toca 1007 ni otras preferencias.
- **Traps:** se añaden `QUIT` (antes, `Ctrl+\` mataba la TUI sin pasar por `EXIT` y dejaba la pantalla alternativa y el eco apagado) y `TSTP` (antes, `Ctrl+Z` detenía la TUI y devolvía la shell en la pantalla alternativa).
- Mientras corre un hijo, el dashboard instala manejadores no-op (no «ignorar», que heredaría el hijo). La señal llega al hijo con su acción normal y Bash ejecuta el manejador cuando el hijo termina.

**Rueda del ratón (investigación).** Hipótesis: si la shell se queda en la **pantalla alternativa**, QTerminal (como otros terminales con *alternate scroll*) convierte la rueda en flechas ↑/↓, y Zsh recorre el historial. Sin reproducir en QTerminal, así que **no está confirmado**. Lo que sí se reprodujo en pty:
- **`godmode/god.sh`: Ctrl+C durante la animación de salida** (tras `Ctrl+B d` o `exit`) dejaba la terminal en la pantalla alternativa y con el cursor oculto, **3 de 3 veces**. `god_fx_disengage` entraba en ella sin trap.
  - Corregido con `_god_fx_out` (trap que restaura y sale con 130); con el arreglo, 3 de 3 restauradas.
  - Test de regresión: `test_god_ctrl_c_during_exit_animation_restores_screen`.
- `Ctrl+\` y `Ctrl+Z` en el dashboard tenían el mismo efecto (corregido, ver arriba).
- El dashboard 2.0 abre la Zsh normal y GOD/RED **fuera** de la pantalla alternativa (comprobado en el flujo de bytes).

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Menú en secciones, todas las opciones, BLUE deshabilitado | ✅ | ✅ | — | ✅ WSL (pty + capture-pane 120x40, 80x24, 60x16, 50x12); ❌ QTerminal |
| Navegación (↑↓ salta BLUE, teclas, desplazamiento) | ✅ | ✅ | — | ✅ WSL pty |
| GOD desde el menú: detach → menú, reconexión a la misma sesión, procesos vivos, exit | ✅ | ✅ | — | ✅ WSL pty; ❌ QTerminal |
| RED desde el menú, aislamiento GOD/RED | ✅ | ✅ | — | ✅ WSL pty; ❌ QTerminal/Kali |
| NORMAL SHELL (directorio, alias, sin variables URB, Ctrl+C, exit → menú) | ✅ | ✅ | — | ✅ WSL pty; ❌ QTerminal |
| SESSIONS (reconectar) y sesión compartida con otra terminal (2 clientes, sin robarla) | ✅ | ✅ | — | ✅ WSL pty |
| tmux anidado, errores de arranque (falta tmux/zsh, zsh que sale) | ✅ | ✅ | — | ✅ WSL pty |
| Señales (Ctrl+C/\/Z en el menú; hijo muerto por SIGINT) y stty/cursor/pantalla restaurados | ✅ | ✅ | — | ✅ WSL pty |
| `START_MODE` (validación, god, red, inválido, recuperación) | ✅ | ✅ | — | ✅ WSL pty |
| Ctrl+C en la animación de salida de GOD/RED | ✅ | ✅ | — | ✅ WSL pty (reproducido y corregido) |
| Rueda del ratón en QTerminal tras GOD/RED | — | — | — | ❌ pendiente: solo hipótesis |

Resultado: `bash tests/run.sh` → 158/158 · `shellcheck -S warning` → 0 avisos. No se ha instalado con `./install.sh` en esta sesión.

**Prueba en Kali / QTerminal** (instalar primero: `cd ~/urb-tools && git pull && ./install.sh`). En cada paso, comprueba también la rueda del ratón **sobre la salida de la shell** (debe desplazar el texto, no recorrer el historial):

```bash
seq 1 300                      # 0) referencia: la rueda desplaza la salida ANTES de usar urb
urb                            # 1) dashboard: secciones, BLUE atenuado "COMING SOON"; ↑↓ salta BLUE
#    B → "coming soon"; redimensiona la ventana pequeña → el menú se desplaza (↓ more)
#    Z → "Normal zsh (opened from URB)"; prompt de siempre, sin HUD
seq 1 300                      # 2) rueda en la Zsh normal → desplaza la salida
exit                           #    → vuelve al dashboard
#    G → GOD; ejecuta: sleep 600 ; luego Ctrl+B d → menú con "God Mode detached" y GOD "● detached"
#    G → reconecta: sigue el sleep (Ctrl+C lo corta); exit → "God Mode session ended (exit)"
#    R → RED con el laboratorio/objetivo de la carpeta; Ctrl+B d → menú; S → Enter en URB Red → reconecta → Ctrl+B d
#    q → QTerminal
seq 1 300                      # 3) rueda tras salir de urb → debe desplazar la salida
urb red                        # 4) sin dashboard: Ctrl+B d e INMEDIATAMENTE Ctrl+C durante la animación de salida
seq 1 300                      #    rueda → debe desplazar (antes del arreglo la terminal quedaba en pantalla alternativa)
urb config set START_MODE god && urb   # 5) entra directo en GOD; Ctrl+B d → vuelve a QTerminal
urb config set START_MODE dashboard
urb sessions                   # 6) estado final; urb sessions kill red / god si quieres cerrarlas
```

Si la rueda falla en algún paso, anota **en cuál**, y prueba `printf '\e[?1049l'`: si eso lo arregla, la terminal se había quedado en la pantalla alternativa.

**Limitaciones:**
- Los entornos tmux necesitan que `urb` no corra dentro de otro tmux (por diseño).
- Con `START_MODE=god|red`, `urb` espera a que termine GOD/RED como proceso hijo (para poder recuperar el dashboard si falla).
- BLUE no tiene perfil ni módulos (a propósito).
- Sin `~/.zshrc`, una Zsh real abre su asistente de primer uso (`zsh-newuser-install`) también desde NORMAL SHELL. Es lo esperado; en Kali el `.zshrc` ya existe.

Instalación comprobada: `./install.sh --yes` en un HOME temporal de WSL; el `urb` instalado abre GOD, hace detach y vuelve al menú, abre la Zsh normal y vuelve, y sale con código 0. La sesión GOD sigue viva.

## 2026-11-12 · Rueda del ratón dentro de GOD/RED (causa confirmada y corregida)

**Causa (confirmada por Diego en QTerminal):**
- El problema no estaba en el dashboard, sino en el diseño de GOD/RED.
- tmux siempre dibuja en la pantalla alternativa, y con `GOD_MOUSE=0` (antes, el valor por defecto) no pide el ratón.
- En ese caso QTerminal convierte la rueda en ↑/↓, que Zsh usa para recorrer el historial.
- En la Zsh normal (sin tmux) la rueda funcionaba bien.
- Prueba hecha: con `urb config set GOD_MOUSE 1` + sesión nueva, la rueda desplaza la salida.

**Cambio:**
- **Ratón activado por defecto:** `GOD_MOUSE=1` por defecto.
- **Se aplica también al reconectar:** `god.sh` lo aplica al crear **y al reconectar** la sesión, así que cambiar la configuración no obliga a cerrarla.
- **Rueda en `godmode/tmux.conf`** (`WheelUpPane` / `WheelDownPane`):
  - si el programa del panel usa el ratón, o el panel ya está desplazándose, se le pasa el evento;
  - en programas a pantalla completa sin ratón (`less`, `vim`) se envían 3 flechas;
  - en la shell, entra en el modo de desplazamiento de tmux (`copy-mode -e`, que sale solo al volver abajo).
- **Selección de texto con QTerminal:** Shift + arrastrar.

**Tests (WSL, pty real):** se envían eventos de rueda SGR (`\e[<64;…M`) al pty.
- En la shell → modo de desplazamiento con posición > 0.
- En un programa en pantalla alternativa → recibe `ESC [ A` ×3 y tmux no se desplaza.
- `GOD_MOUSE=0` + reconexión → `mouse off`.
- Comprobado que el test falla con el ratón desactivado.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Rueda en GOD/RED (shell) | ✅ | ✅ | ✅ Kali | ✅ QTerminal (Diego, 2026-11-12, tras instalar 8f1ff6f) |
| Rueda en less/vim dentro de GOD/RED | ✅ | ✅ | — | ❌ QTerminal |
| Shift + arrastrar para seleccionar | — | — | — | ❌ QTerminal |
| GOD_MOUSE aplicado al reconectar | ✅ | ✅ | — | ✅ WSL pty |

**Prueba en QTerminal:**

```bash
cd ~/urb-tools && git pull && ./install.sh
grep GOD_MOUSE ~/.config/urb-tools/urb.conf   # si pone "0" (copiado por 'urb config init'): urb config set GOD_MOUSE 1
urb                      # → G (o R)
seq 1 300                # rueda arriba: sube por la salida; rueda abajo hasta el final (o q): vuelve al prompt
man ls                   # rueda: avanza/retrocede en man (q para salir)
# Shift + arrastrar sobre un texto → Ctrl+Shift+C → pegar con Ctrl+Shift+V
# Ctrl+B d → dashboard → q → seq 1 300 → la rueda desplaza en QTerminal normal
```

**Nota:** quien ya tenga `GOD_MOUSE="0"` en su `urb.conf` (lo copia `urb config init`) seguirá sin ratón hasta cambiarlo.

**Confirmación (2026-11-12):** con `8f1ff6f` instalado en Kali, Diego indica que la rueda «parece funcionar correctamente» en QTerminal. No ha detallado qué pasos probó: la rueda en `less`/`man` y la selección con Shift + arrastrar siguen sin confirmarse por separado.

# URB Red v0.2 — flujo de investigación

Los vínculos guardan claves de servicio sin copiar el inventario; la comparación
lee XML existentes y diferencia estados explícitos de ausencias. Los informes
Markdown se crean con nombres nuevos y mantienen el `report.md` manual.

# URB Blue v0.1

Workspace SOC offline con importaciones transaccionales SQLite, procedencia de
fuentes y una regla 4625. El perfil utiliza su propio socket y preserva RED/GOD.

## 2026-11-18 · Menú de sesiones (Ctrl+B s · `sessions` · `urb sessions menu`)

Árbol plegable por perfil (GOD dorado, RED rojo, BLUE azul) con todas las sesiones abiertas.
Enter entra, `n` abre una nueva, `x` cierra (con `y`), ←/→ pliegan y se refresca cada 2 s.
Dentro de una sesión URB se abre como popup de tmux:
- **Mismo perfil:** se cambia con `switch-client`.
- **Otro perfil:** `detach-client -E` y se entra en la otra sesión; la anterior sigue viva.

El `S` del dashboard usa el mismo menú.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Menú de sesiones (árbol, colores, cerrar) | ✅ | ✅ WSL tmux 3.6 (pty) | — | ⏳ Kali |
| Ctrl+B s / `sessions` (popup) | ✅ | ✅ WSL tmux 3.6 (pty) | ✅ Kali | ✅ Kali (`sessions` solo existe dentro de URB, por diseño) |
| Cambio mismo perfil y salto entre perfiles | ✅ | ✅ WSL tmux 3.6 (pty) | — | ⏳ Kali |
| `S` del dashboard con el menú nuevo | ✅ | ✅ WSL | — | ⏳ Kali |

**Para probar en Kali:**

```bash
cd ~/urb-tools && git pull && ./install.sh
urb red          # Ctrl+B d
urb red          # segunda RED; Ctrl+B d
urb god          # dentro: Ctrl+B s → árbol con GOD (1) y RED (2) en sus colores
                 # ↓ a una RED + Enter → entras en RED; Ctrl+B s → Enter en otra RED (cambio instantáneo)
                 # escribe 'sessions' → mismo menú; x + y sobre una RED → se cierra
                 # n sobre BLUE → abre BLUE en el directorio actual
urb              # S → mismo menú fuera de tmux
```

## 2026-11-18 · Copiar con el ratón y `urb layout`

**Copiar:** con el ratón activado, al arrastrar tmux guardaba la selección en su búfer y la borraba al soltar; QTerminal no soporta OSC 52, así que no llegaba nada al portapapeles. Ahora `god.sh` detecta `wl-copy` / `xclip` / `xsel` y lo pone como `copy-command` (también al reconectar). Al soltar se copia con `copy-pipe-no-clear` y la selección se queda marcada; un clic sale del modo copia. `install.sh` ofrece `xclip`.

**`urb layout`:** abre una pestaña de QTerminal con 4 paneles (claude / urb blue / urb god / urb red) por D-Bus (`newTab`, `splitHorizontal`, `splitVertical`, `sendText`; comprobado a mano en QTerminal 2.4.0 que `splitHorizontal` deja los paneles lado a lado). La disposición se edita en `~/.config/urb-tools/layout.conf`.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Copiar al portapapeles en GOD/RED/BLUE | ✅ | ✅ WSL tmux 3.6 (xclip falso) | — | ⏳ Kali |
| `urb layout` | ✅ | ✅ WSL (busctl falso) | — | ⏳ Kali (`splitVertical` sin probar) |

Resultado: `tests/run.sh` → 190/190 · `shellcheck -S warning` → 0 avisos.

**Para probar en Kali:**

```bash
cd ~/urb-tools && git pull && ./install.sh     # acepta instalar xclip si lo ofrece
tmux -L urb-god kill-server; tmux -L urb-red kill-server; tmux -L urb-blue kill-server   # cierra TODAS las sesiones URB para que tmux cargue la config nueva
urb god          # arrastra sobre un texto → queda marcado; Ctrl+Shift+V en otra terminal lo pega
urb layout       # nueva pestaña: claude arriba-izq, BLUE arriba-der, GOD abajo-izq, RED abajo-der
```

## 2026-11-18 · Manual de atajos (`urb manual atajos`)

`docs/ATAJOS.md`: atajos de teclado por capas (QTerminal, tmux con lo que añade URB, Zsh), con recetas y una chuleta. Los atajos de QTerminal que cambian entre versiones están marcados con † y hay que confirmarlos en Preferences → Shortcuts.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| `urb manual atajos` | ✅ | ✅ WSL | — | ⏳ Kali (revisar los † en QTerminal 2.4.0) |

**Para probar en Kali:** `cd ~/urb-tools && git pull && ./install.sh`, luego `urb manual atajos` y probar los atajos marcados con †.

## 2026-11-18 · Ronda de QA con 5 agentes (WSL)

Probados a fondo: menú de sesiones, portapapeles, `urb layout`, CLI/dashboard/docs e instalador. Arreglado:
- **Alta:** `Ctrl+B s` en una carpeta con `'` o `;` en el nombre fallaba y podía ejecutar comandos → el bind usa `#{q:…}`.
- **Media:** `urb layout`: errores `bad array subscript` y `getActiveWindow` sin usar; layout.conf ilegible abría paneles vacíos; carpetas con espacios (ahora entre comillas dobles); detección de QTerminal dentro de tmux; `~usuario`; `edit` sin editor.
- **Media-baja:** el menú de sesiones dejaba restos en pantalla al plegar o cerrar.
- **Baja:** desinstalador aceptaba opciones desconocidas; textos de ayuda y docs (`urb manual atajos`, tiempo de repetición de tmux, `Esc` en modo vi).
Sin fallos: portapapeles e instalador.
Pendientes (baja): caracteres CJK en rutas descuadran el borde del menú; el aviso de cerrar se corta a 40 columnas.

Resultado: `tests/run.sh` → 193/193 · `shellcheck -S warning` → 0.

## 2026-11-20 · `urb layout` de 2 a 9 paneles y `urb layout add`

`urb layout N` (2–9) abre una pestaña de QTerminal con N paneles: 2 = GOD + menú de URB; 3 = GOD, RED, BLUE; 4 = Claude, BLUE, GOD, RED (como antes); 5 = los cuatro + menú; 6–9 añaden shells. Cada tamaño tiene su `layout-N.conf` (el de 4 sigue en `layout.conf` con `tl/tr/bl/br`); `show`, `edit` y `reset` aceptan el número.
`urb layout add <god|red|blue|claude|codex>` añade un panel debajo del activo, en la misma carpeta. Autocompletado zsh, ayuda y docs (README, COMMANDS, ATAJOS) actualizados.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| `urb layout 2`…`9` + `show/edit/reset N` | ✅ | ✅ WSL (busctl falso) | — | ⏳ Kali |
| `urb layout add …` | ✅ | ✅ WSL (busctl falso) | — | ⏳ Kali |
| Autocompletado zsh de `layout` | ✅ | — | — | ⏳ Kali |

Resultado: `tests/run.sh` → 202/202 · `shellcheck -S warning` → 0 avisos.

**Para probar en Kali:**

```bash
cd ~/urb-tools && git pull && ./install.sh
urb layout 3          # pestaña con GOD, RED y BLUE
urb layout 5          # Claude, BLUE, GOD, RED + menú de URB
urb layout edit 3     # se abre layout-3.conf
urb layout add claude # dentro de una pestaña de QTerminal: panel nuevo debajo con claude
urb layout <Tab>      # en GOD/RED: completa 2..9 add show edit reset help
```

## 2026-11-21 · Web del proyecto en GitHub Pages (`site/`)

Web estática de presentación en `site/`: `index.html` (inicio), `entornos.html`, `modulos.html`, `flujos.html`, `seguridad.html` e `instalar.html`, más `assets/urb.css` (estilos compartidos), `assets/site.js` (animaciones e interacción) y `assets/favicon.svg`.

**Decisiones:**
- HTML, CSS y JS sin dependencias ni paso de build: se edita directamente lo que se publica.
- Despliegue con GitHub Actions (`.github/workflows/pages.yml`) solo cuando cambia `site/` en `main`. No se usa `docs/` como origen de Pages porque ahí está el manual en Markdown.
- Todo el contenido sale del README, `docs/COMMANDS.md` y este diario. Las salidas de terminal de las demos son ilustrativas (IPs de documentación, laboratorio HTB Lame). Las cifras «202 tests» y «0 avisos de ShellCheck» se actualizan a mano.
- Accesibilidad: se respeta `prefers-reduced-motion`, los botones son `<button>` reales, hay enlace «Saltar al contenido» y la navegación sigue visible en móvil.
- Fuentes desde Google Fonts (Inter, Space Grotesk, JetBrains Mono).

| Feature | Código | Probado en vivo |
|---|---|---|
| 6 páginas enlazadas, navegación y pie | ✅ | ✅ Chrome headless (escritorio y 390 px) |
| Terminal animada, fondo de red, pestañas GOD/RED/BLUE, copiar | ✅ | ✅ Chrome headless |
| Despliegue en Pages | ✅ | ⏳ tras activar Settings → Pages → Source = GitHub Actions |

**URL prevista:** https://urbii22.github.io/urb-tools/

## 2026-12-06 · Verificación en Kali de lo pendiente y README al día

Diego confirma en Kali que todo lo pendiente funciona. No ha detallado cada paso, así que esto es una confirmación general, no paso a paso:
- Dashboard con BLUE activo.
- BLUE v0.1 (workspace SOC offline).
- RED v0.2: `findings link`, `scans diff` y `report`.
- Scan Manager e inventario de servicios.
- Command Engine y `urb serve`.
- Menú de sesiones.
- Copiar con el ratón.
- `urb layout` de 2 a 9 paneles, `urb layout add` y el autocompletado.
- Rueda en `less`/`man`, Shift+arrastrar y los atajos con †.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Todo lo pendiente hasta 15a005a | ✅ | ✅ WSL | ✅ Kali | ✅ Kali (Diego, 2026-12-06, confirmación general) |

**Docs:** el README, EXAMPLES y un comentario de `lib/dashboard.sh` seguían diciendo que BLUE era *coming soon*, aunque desde 3fc0075 está activo. Se ha corregido y la hoja de ruta ya refleja lo hecho de la Fase 2 (servicios desde XML, `scans diff`, informe Markdown).

Pendientes de baja prioridad que siguen abiertos (QA del 18-nov): las rutas con caracteres CJK descuadran el borde del menú de sesiones y el aviso de cerrar se corta a 40 columnas.

## 2026-12-19 · Paleta, workspaces, tareas, copias y guía

Tres commits ese día (4be3967, 2954a34, a461e7f) y un cuarto bloque subido el 2026-12-29 para poder instalarlo en Kali con `git pull`.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Paleta de acciones (favoritos, recientes, filtro al teclear) | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| Workspaces con paneles de QTerminal, `ws check/last/reopen` | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| Notas, snippets, temas y `urb update` | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| `urb tasks` (lista global y captura rápida) | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| `urb backup` (ZIP personal, sin cifrar) | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| `urb guide` y ratón en los menús (`M`) | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| `urb monitor --history` | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| `urb about`; workspace visible en el HUD y el prompt | ✅ | sin comprobar cobertura | ⏳ Kali | ⏳ Kali |

Resultado (2026-12-29, WSL): 232/232 tests · `shellcheck -S warning` sin avisos.

**Pendiente de probar en Kali:**

```bash
cd ~/urb-tools && git pull && ./install.sh
urb about                                  # revisión instalada
urb guide
urb tasks add "Prueba" && urb tasks list
urb backup create && urb backup list
urb monitor --history                      # H alterna, Espacio pausa
urb                                        # P → cpu → Enter; M → clic y rueda
#   W → crear un workspace y abrirlo; comprobar su nombre en el HUD y el prompt
urb ws last && urb ws reopen
```

## 2026-12-29 · Versión 1.0 y esquema de versiones

Decisión de Diego: todo lo que hay hasta hoy es la **1.0** (tag `v1.0`), base previa a la práctica del máster. Cada cambio posterior será **1.X** y la **2.0** llegará al completar `docs/URB-TOOLS-2.0.md`.

- `URB_VERSION` pasa de `0.1.0` a `1.0`. Es el único sitio donde se cambia; los tests leen de ahí la versión esperada.
- Fuera las versiones sueltas por módulo (Dashboard 2.0, RED v0.2, LOGS v1…) en README, manual y comentarios. Las entradas antiguas de este diario conservan las suyas, como historial.
- No cambian los identificadores de formato de datos (`inventory-format-v2`, `URB personal files v1`, `version=1` de BLUE): marcan compatibilidad de ficheros, no la versión de la app.
- La web muestra ya 232 tests.
- Para cada 1.X: subir `URB_VERSION`, anotarlo aquí y crear el tag `v1.X`.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Versión 1.0 en `urb version`, `urb about`, ayuda y dashboard | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali: `urb version` → `URB-Tools 1.0` |

## 2026-12-30 · MÍMIR y nombres de herramienta (rama `feat/mimir`)

Primera pieza de la 2.0. No sube `URB_VERSION`: la 1.1 se cierra cuando esté probada en Kali.

- **Nombres:** `commands/tools.names` es la única lista. De ahí salen el lanzador, `urb help`, la paleta, el autocompletado y los alias de la Zsh de URB. Un comando existente siempre gana. Las demás herramientas se añadirán cuando funcionen.
- **Apunte sin procesos:** la Zsh de URB hace una sola escritura por comando en un fichero y `mimir` lo pasa a SQLite al abrirse. Medido en WSL: 0,8 ms por comando. Se descartó lanzar Python tras cada comando por el coste.
- **Claves:** el filtro actúa antes de escribir en disco. Prefiere no apuntar un comando inocente a guardar una contraseña.
- **Decisiones de diseño:** textos en español como en la especificación, sin importar el historial anterior, 20.000 comandos como tope y fuera de `urb backup`.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Nombres, cortos y alias (`urb mimir`, `urb mim`, `urb god recall`) | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL · ⏳ Kali |
| Apunte de comandos, pausa y filtro de claves | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL (pty) · ⏳ Kali |
| Búsqueda en comandos, notas y tareas | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL · ⏳ Kali |
| Pantalla (`Enter`, `i`, `f`, `x`, `/`) a 80×24 | ✅ | ✅ WSL tmux | ⏳ Kali | ✅ WSL tmux · ⏳ QTerminal |

Resultado (WSL): 248/248 tests, 16 de ellos nuevos · `shellcheck -S warning` sin avisos · instalación en un HOME temporal y uso dentro de un `urb god` real.

**Pendiente de probar en Kali:**

```bash
cd ~/urb-tools && git fetch && git switch feat/mimir && ./install.sh
urb god
ls /tmp                  # dentro de GOD: algo que funciona
ls /no-existe            # algo que falla
 echo privado            # con un espacio delante: no debe salir
mimir                    # Enter deja escrito; i va a la carpeta; f; x; q
mimir estado
```

## 2026-12-30 · ODÍN sin IA (rama `feat/odin`, encima de `feat/mimir`)

Buscador del manual: se pregunta con palabras propias y devuelve comandos de URB. Es la parte de ODÍN que debe funcionar siempre. **No incluye** proveedores de IA, conversación ni cambios de ajustes.

- Los comandos salen de `docs/COMMANDS.md`, `docs/EXAMPLES.md` y `docs/ATAJOS.md`, agrupados por orden. `commands/odin.words` tiene las palabras equivalentes.
- **Acierto medido:** con las 24 preguntas de `tests/fixtures/odin_preguntas.txt`, 22 a la primera y 24 entre las tres primeras. Se ajustó con ellas. Con 12 preguntas nuevas, sin ajustar después: 9 a la primera y 10 entre las tres primeras. Fallan «completar una tarea» y «dónde guardo una vulnerabilidad».
- El manual mejora de paso: tabla de acciones en `urb logs` y comentarios en el ejemplo de BLUE.
- MÍMIR y ODÍN comparten la entrega a la Zsh (`_urb_pick`, `tool_deliver`).

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| `odin <pregunta>`, IDs y enlace con MÍMIR | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL tmux · ⏳ Kali |

Resultado (WSL): 252 tests, 4 de ellos nuevos · `shellcheck -S warning` sin avisos.

**Pendiente de probar en Kali**, dentro de `urb god`:

```bash
odin comparar dos escaneos        # Enter deja el comando escrito
odin crear un laboratorio nuevo   # se corta en el hueco del nombre
odin                              # pregunta tras pregunta
```

## 2026-12-30 · ARIADNA y `recon web` (rama `feat/ariadna`, encima de `feat/odin`)

Mapa de la auditoría en RED: equipos y puertos de nmap, páginas web enlazadas, hallazgos y pasos a mano. **No incluye** AQUILES ni JANO: `Enter` abre el camino para trabajarlo a mano y apuntar el resultado.

- El mapa se deduce cada vez de los ficheros del laboratorio, así que volver a escanear no duplica. `<lab>/ariadna/campaign.json` guarda solo lo que añade la persona.
- Un puerto se atenúa solo si otro escaneo completo lo miró y no lo encontró. El nmap real descubrió un caso que las pruebas no cubrían: con `--open`, omite el equipo entero si ya no tiene nada abierto. Corregido y con prueba.
- `recon web` solo hace `GET` a páginas enlazadas del objetivo, con topes de páginas, velocidad y tiempo. Respeta el alcance.
- **Límite:** el alcance de ARIADNA afecta al mapa y a `recon web`, no a `urb red recon` ni a `urb scan`.
- `urb red report` avisa de los hallazgos sin evidencia y admite `--map`.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Mapa, pasos, alcance, caminos y exportar | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL tmux y nmap real · ⏳ Kali |
| `urb red recon web` | ✅ | ✅ WSL | ⏳ Kali | ✅ web de prueba local · ⏳ aplicación real |
| `report --map` y aviso de evidencias | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |

Resultado (WSL): 260 tests, 8 de ellos nuevos · `shellcheck -S warning` sin avisos · instalación en un HOME temporal.

## 2026-12-30 · Revisión de la integración (rama `feat/ariadna`)

Prueba conjunta de las tres piezas en WSL. Aguantan la actualización desde 1.0 y la vuelta atrás sin perder datos, `urb update apply`, un mapa dañado, la falta de ficheros o de Python y 20 escrituras a la vez. Fallaban tres enlaces, ya corregidos:

- `urb mimir`, `urb odin` y la paleta también dejan el comando escrito en la terminal de URB. Antes solo lo hacían `mimir` y `odin`.
- ODÍN encuentra las órdenes de MÍMIR. **Acierto medido** con 29 preguntas: 26 a la primera y las 29 entre las tres primeras.
- `urb red recon` avisa si el objetivo está fuera del alcance de ARIADNA o el permiso ha terminado, sin impedir el escaneo. `urb scan` sigue sin mirarlo.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Entrega desde `urb …` y la paleta | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL tmux · ⏳ Kali |
| ODÍN con las órdenes de MÍMIR | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL tmux · ⏳ Kali |
| Aviso de alcance en `recon` | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL con nmap real · ⏳ Kali |

Resultado (WSL): 262 tests, 2 de ellos nuevos · `shellcheck -S warning` sin avisos.

**Al integrar en `main`:** merge normal de `feat/ariadna`, que contiene las otras dos. Con «Squash and merge» rama a rama, la segunda da conflicto. **Al actualizar:** cerrar y abrir de nuevo GOD, RED y BLUE; una sesión abierta antes no tiene los nombres nuevos.

## 2026-12-30 · JANO, la línea temporal de un caso (rama `feat/jano`, encima de `feat/ariadna`)

`urb jano` convierte lo importado en BLUE en hechos con su hora, su motivo y los registros de los que salen. Reglas fijas, sin IA ni red.

- **Heredado:** workspaces, importación de Windows y Linux, casos y evidencias de BLUE. **Modificado:** la base pasa al formato 2, con copia previa. **Creado:** fuentes `pcap` y `web`, listas propias, motor de hechos, pantalla, historia del caso y ajuste de relojes.
- **Decisiones:** `tshark` es opcional y va sin root. No se guardan contenidos de formularios ni valores de parámetros. Los límites están en `config/jano.conf`. Una sugerencia aceptada sale en el informe como hipótesis.
- **Medido en WSL:** una captura inventada de 359 MB (44.471 registros) se importa en 16 s y los hechos se calculan en 3 s. La captura de tráfico normal, también inventada, no marca nada.
- **Fallos encontrados al probar:** 99 s de cálculo con esa captura, un nombre de servidor con «|» que rompía JANO y una línea web que bloqueaba la importación. Los tres corregidos y con prueba.
- **Fuera por ahora:** la tecla `v` (crear regla), porque VULCANO no existe todavía, y `odin explícame`, que necesita IA.
- **Capturas reales:** dos ejercicios de malware-traffic-analysis.net con solución publicada, analizados antes de leerla. No se guardan en el repositorio.

| Captura | Qué dice la solución | Qué saca JANO |
|---|---|---|
| [2024-09-04](https://malware-traffic-analysis.net/2024/09/04/index.html), Koi Stealer | DESKTOP-RNVO9AT llama a 79.124.78.197 desde las 17:35 | Lo mismo: cada 78 s, 44 veces, con 4 indicios. 5 hechos de 5.091 paquetes |
| [2026-02-28](https://malware-traffic-analysis.net/2026/02/28/index.html), NetSupport RAT | DESKTOP-TEYQ2NR llama a 45.131.214.85:443 desde las 19:55 | Lo mismo: cada 60 s, 264 veces, con 3 indicios. 6 hechos de 15.512 paquetes |

- **Lo que corrigieron:** la llamada de NetSupport salía sin sugerencia y una de Microsoft sí la llevaba, un suceso se contaba dos veces, el controlador de dominio salía con un nombre técnico de DNS, los restos de conexiones cerradas parecían intentos nuevos y las visitas normales de Windows llenaban la pantalla. La captura inventada `balizas` reproduce los cinco casos.
- **Límite:** los límites se ajustaron mirando estas dos capturas, así que no miden el acierto en otras. La telemetría de Microsoft sigue saliendo como periódica, sin sugerencia. JANO no saca el usuario de Windows ni la MAC, que las soluciones sí dan. En la primera captura, la web que la solución considera probablemente relacionada queda dentro de «navega por 29 sitios».

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Migración de BLUE al formato 2 | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali, con un workspace de la 1.0 |
| Hechos de logs, web y capturas | ✅ | ✅ WSL | ✅ WSL temporal · ⏳ Kali | ✅ WSL tmux y 2 capturas reales · ⏳ Kali |
| Listas propias (`urb blue iocs`) | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| Unión de fuentes y relojes | ✅ | ✅ WSL | ✅ WSL temporal · ⏳ Kali | ✅ WSL tmux · ⏳ Kali |
| Pantalla, historia y evidencias | ✅ | ✅ WSL | ✅ WSL temporal · ⏳ Kali | ✅ WSL tmux · ⏳ Kali |
| Abrir en Wireshark | ✅ | ✅ WSL, con un Wireshark simulado | ⏳ Kali | ⏳ Kali |

Resultado (WSL, con tshark 4.6.4): 285 tests, 23 de ellos nuevos · `shellcheck -S warning` sin avisos.

La revisión en Kali se hace ahora con `urb demo`: ver la última entrada.

## 2026-12-30 · Web preparada para la 2.0 (rama `feat/web-2.0`, encima de `feat/jano`)

La web conserva su diseño y añade las herramientas de la 2.0. **No está publicada:** Pages despliega lo que llegue a `main` en `site/`, así que se integra después de `feat/jano` y de la revisión en Kali.

- **Creado:** `herramientas.html`, `assets/og.png` (imagen al compartir el enlace) y los adornos de cada entorno: trenzado y runas en GOD, greca en RED y columnas en BLUE. Son dibujos de la web; la aplicación todavía no los tiene.
- **Modificado:** menú y pie de todas las páginas, terminal animada de la portada, tres flujos nuevos, «Tus datos» en Seguridad, `python3` y `tshark` en Instalar y los módulos de la 1.0 que faltaban (paleta, workspaces, notas y tareas, temas, copias y actualización).
- **Estado visible:** ODÍN, MÍMIR, ARIADNA y JANO salen como «Disponible». AQUILES, VULCANO y TÁRTARO, como «En desarrollo», sin comandos ni demo. Al terminar una pieza hay que buscar `stt-dev` en `site/`, cambiar la etiqueta y añadir su ejemplo.
- **Ejemplos:** en `herramientas.html` son salidas reales de WSL con datos inventados, ajustadas al ancho. La frase de PC-07 sale de la prueba de JANO con la captura `incidente`. En la portada, la escena de RED es ilustrativa.

| Feature | Código | Comprobado | Publicado |
|---|---|---|---|
| Página de herramientas, flujos, seguridad y resto de textos | ✅ | ✅ Chrome headless a 1280 px; herramientas y flujos, también a 390 px | ⏳ al integrar en `main` |
| Terminal de la portada con las cuatro herramientas | ✅ | ✅ Chrome headless, tres escenas a 1280 y 390 px | ⏳ |
| Enlaces, anclas y cierre de etiquetas | ✅ | ✅ 7 páginas, sin fallos | ⏳ |
| Imagen al compartir | ✅ | ⏳ solo se puede ver con la web publicada | ⏳ |

Resultado (WSL): 285 tests en verde. En esta pasada no había `tshark`, así que las pruebas de JANO con capturas se saltaron; el código de la aplicación no cambia en esta rama.

**Repaso del mismo día:**

- Herramientas dice «Cuatro herramientas listas. Tres en camino.» y ya no repite los nombres en una tabla final.
- La portada cuenta para qué sirven las herramientas nuevas, en vez de «escrita en Bash».
- Flujos usa cinco pestañas. Los enlaces directos, como `flujos.html#incidente`, abren la suya.
- En móvil los ejemplos tienen su propia versión estrecha. En Herramientas es la misma salida con otros cortes de línea y algún texto resumido; en la portada, las líneas están abreviadas.
- Comprobado en Chrome headless a 1280 y 390 px: ninguna línea cortada en las tres escenas, ningún ejemplo con desplazamiento lateral y el cambio de pestaña funciona.
- Pendiente de mirar en QTerminal: `○` (no funcionó) y `◌` (sin probar) de ARIADNA casi no se distinguen en la web.

**Para verla en local**, desde la raíz del repositorio y en `http://127.0.0.1:8090`:

```bash
python3 -m http.server 8090 --bind 127.0.0.1 --directory site
```

## 2026-12-30 · Propuesta de rediseño de la web (rama `feat/web-rediseno`, encima de `feat/web-2.0`)

Segunda versión de la web, para elegir entre las dos. Vive en `web-rediseno/`, aparte de `site/`, así que Pages no la publica aunque llegue a `main`.

- **Idea:** los dioses y héroes que dan nombre a las herramientas aparecen como grabados antiguos en mapa de bits, en negro sobre el color de cada entorno.
- **Creado:** cuatro páginas (`index`, `manual`, `seguridad` e `instalar`) que reúnen el contenido de las siete actuales, un buscador de muestra de ODÍN con 22 comandos, el hilo de ARIADNA que se dibuja al bajar y un filtro de comandos en el manual.
- **Imágenes:** ocho obras de dominio público o CC0, con autor y enlace en el pie. No son capturas de la aplicación.
- **Ejemplos:** salidas reales con datos inventados, ajustadas al ancho. El registro en bruto de JANO es ilustrativo.

| Feature | Código | Comprobado | Publicado |
|---|---|---|---|
| Cuatro páginas, enlaces y anclas | ✅ | ✅ Chrome headless a 320, 390, 768, 1280 y 1440 px, sin desbordes | No: es una propuesta |
| Buscador de ODÍN, pestañas y filtro | ✅ | ✅ Chrome headless, sin errores de JavaScript | No |
| Botones de copiar | ✅ | ⏳ probar con un clic | No |

Si se elige, sustituye a `site/`: faltan la imagen al compartir y redirecciones desde las páginas antiguas (`herramientas`, `flujos`, `comandos`…).

**Para verla en local**, en `http://127.0.0.1:8091`:

```bash
python3 -m http.server 8091 --bind 127.0.0.1 --directory web-rediseno
```

**Elegida por el autor el mismo día.** El rediseño pasa de `web-rediseno/` a `site/` y sustituye a la web anterior. Para verla en local, usar ahora `--directory site`.

- `entornos`, `herramientas`, `flujos` y `modulos` redirigen a las páginas nuevas y conservan el destino (`flujos.html#incidente` abre esa tarea). Comprobado en Chrome headless.
- Imagen para compartir nueva, `site/img/og.png`. Falta verla en un enlace real.

**Publicada el mismo día** en https://urbii22.github.io/urb-tools/ (`main`, `b9ad94c`), por decisión del autor solo con `site/` y el README.

- `main` no tiene ODÍN, MÍMIR, ARIADNA ni JANO, así que allí la web los marca como «Próximamente» y la muestra de ODÍN usa 18 comandos que sí existen en la 1.0.
- **Esta rama conserva la versión completa, con «Disponible».** Al integrarla en `main`, `site/` y el README quedan correctos sin tocar nada.
- README: imagen y enlaces a la web, BLUE y los módulos que faltaban en la tabla, y la sección de BLUE fuera de «Instalación», donde partía las instrucciones.
- Comprobado: los 22 archivos publicados son idénticos a los de `main`. Tests de `main` en WSL: 232 en verde; ShellCheck, 0 avisos.
- Pendiente: probar los botones de copiar con un clic y ver la imagen al compartir el enlace.

## 2026-12-30 · Web: demo real y más protagonismo para la 1.0

Rama `feat/web-portada`, publicada en `main` (`78db2f5`). Responde a una revisión externa: la portada daba más peso a lo pendiente que a lo que ya funciona.

| Pieza | Código | Comprobado | Publicado |
|---|---|---|---|
| Demo de Panel, GOD, RED y BLUE (`site/demo.js`, `site/demo/`) | ✅ | ✅ Chrome a 320, 390, 1280 y 1920 px; teclado, sin animaciones y sin JavaScript | ✅ GitHub Pages, probado en la web real a 390 y 1280 px |
| Portada reordenada, versión 1.0 y GitHub en la cabecera | ✅ | ✅ 213 enlaces, sin errores | ✅ GitHub Pages, probado en la web real a 390 y 1280 px |
| Página «Lo que viene» (`site/viene.html`): la portada baja de 16,6 a 7,4 pantallas a 1440 px | ✅ | ✅ 320, 390 y 1440 px; los enlaces antiguos a cada herramienta llevan a ella | ✅ GitHub Pages, probado en la web real a 390 y 1280 px |

Las grabaciones son sesiones reales de la 1.0 en WSL, con usuario, equipo, red y accesos inventados. Falta repetirlas en Kali.

Fallos de la 1.0 vistos al grabar, sin corregir:

- `urb monitor`: a 80 columnas la fila de RAM se sale del recuadro y pisa la siguiente. `modules/monitor.sh` no recorta esa línea.
- `urb scan`: con menos de 64 columnas, la línea de progreso ocupa dos filas y se repite en cada fotograma.

## 2026-12-30 · Corrección de la 1.0: `urb scan -p` con perfiles que ya eligen puertos

Rama `fix/scan-quick-puertos`, desde `main`. Fallo heredado de la 1.0, visto al preparar `urb demo`.

- **Problema:** `-p` se añadía a los puertos del perfil. Con `quick` (`-F`) y `full` (`-p-`) nmap se negaba a escanear. Con `udp` (`--top-ports 50`) no miraba todos los puertos pedidos.
- **Decisión:** los puertos de `-p` sustituyen a los del perfil, también en los perfiles propios. Sin `-p` no cambia nada.
- **Por qué no se vio antes:** una prueba lanzaba justo `quick -p 1-100`, pero solo miraba que hubiera un archivo, y nmap lo crea aunque falle. Ahora comprueba también el resultado.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| `urb scan -p` con `quick`, `full` y `udp` | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL con nmap real (`quick` y `full`) · ⏳ Kali: `urb scan 127.0.0.1 -P quick -p 22` |

## 2026-12-30 · `urb demo` y todo en una rama (rama `feat/demo`)

`feat/demo` reúne MÍMIR, ODÍN, ARIADNA, JANO, la web nueva y lo último de `main`. Instalando esta rama se prueba todo, y a `main` se llega con un solo merge, sin conflictos.

- **Creado:** `urb demo` y `urb <herramienta> demo`. Comprueban cada pieza con los comandos normales de URB y abren una terminal con datos inventados para probarla a mano. Petición del autor, añadida al alcance de la 2.0.
- **Decisión:** la demo tiene su propio inicio en una carpeta temporal, con las variables justas. No ve los datos del usuario ni su `~/.zshrc`. Las pruebas comparan el contenido del inicio antes y después.
- **Modificado:** las capturas inventadas pasan de `tests/fixtures/` a `lib/demo_captures.py`, porque ahora las usan las pruebas y la demo.
- **Web:** la portada enseña como disponibles ODÍN, MÍMIR, ARIADNA y JANO y conserva la demostración de la 1.0. `viene.html` se queda con AQUILES, VULCANO y TÁRTARO. Se publicará al llegar a `main`.
- **Corregido de paso:** `urb scan -p` con perfiles que ya eligen puertos, un fallo de la 1.0. Ver la entrada anterior.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| `urb demo` y sus cuatro demos | ✅ | ✅ WSL | ✅ WSL temporal · ⏳ Kali | ✅ WSL tmux 80×24 · ⏳ Kali |
| Web unida con `main` | ✅ | ✅ enlaces y anclas, y Chrome headless a 1280 y 500 px sin desbordes | — | ⏳ al llegar a `main` |

Resultado (WSL, con tshark 4.6.4): 294 tests, 9 de ellos nuevos · `shellcheck -S warning` sin avisos.

### Guía de revisión en Kali

```bash
git status --short                       # si hay cambios tuyos, guárdalos antes de seguir
git fetch origin
git switch feat/demo && git pull
sudo apt install tshark wireshark        # para las capturas de JANO
./install.sh
bash tests/run.sh
urb demo                                 # comprueba las cuatro; luego elige 1, 2, 3 y 4
```

En cada una, `Enter` lanza la primera orden y `guia` recuerda qué probar. Lo que la demo no puede mirar por ti:

- En QTerminal no se corta nada a 80×24, y `q` y `Ctrl+C` devuelven la terminal intacta.
- `Enter` en ODÍN y MÍMIR deja el comando escrito sin lanzarlo.
- En JANO, `w` sobre un hecho `[PCAP]` abre Wireshark en ese punto.
- `○` y `◌` se distinguen bien en ARIADNA.

Con tus datos, solo si tienes un workspace de BLUE de la 1.0. Se migra solo y deja una copia `.bak` al lado:

```bash
urb blue workspace use <nombre>
urb blue status
```

## 2026-12-31 · Revisión en Kali y correcciones (rama `feat/demo`)

Claude Code, a petición del autor, instaló `56545a2` en Kali y siguió la guía anterior. Las cuatro demos, `urb scan -p` con `quick` y `full`, Wireshark desde JANO y la entrada y salida de GOD, RED y BLUE funcionan. No había datos de la 1.0 con los que probar la migración de BLUE.

| Lo que salió | Causa | Corrección |
|---|---|---|
| 4 pruebas fallan, también en `main` | `script` usa la shell del usuario, zsh en Kali, y están escritas para Bash | `tests/run.sh` fija Bash |
| Textos y avisos cortados a 80 columnas | La terminal partía las palabras y los avisos solo tenían una línea | `ui_wrap` parte por palabras y los avisos largos usan dos líneas |
| El principio de la ayuda de ARIADNA no se veía | Tiene más líneas que la pantalla | Se abre con `less` si no cabe |
| ODÍN falla 4 de 15 preguntas y en otras 3 responde bien en tercer lugar | Solo conocía las palabras del manual | Palabras habituales de cada comando en `commands/odin.words` |

- **Pruebas de pantalla:** tecleaban a tiempo fijo y en un equipo cargado fallaban al azar, también en `main`. Ahora esperan a la pantalla.
- **Medida de ODÍN:** las 7 preguntas de Kali ya salen a la primera, pero se han usado para ajustarlo. Con 20 distintas, el comando correcto sale primero 11 veces (antes 5) y entre los tres primeros 16 (antes 9). Están en `tests/fixtures/odin_sin_ajustar.txt` y no deben usarse para elegir palabras.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| `urb demo`, MÍMIR, ODÍN, ARIADNA y JANO | ✅ | ✅ WSL y Kali | ✅ Kali (`56545a2`) | ✅ Kali en tmux · ⏳ QTerminal |
| `urb scan -p` con `quick` y `full` | ✅ | ✅ | ✅ Kali | ✅ Kali, también `udp` |
| Correcciones de esta entrada | ✅ | ✅ WSL y Kali | ⏳ confirmar con `urb about` | ✅ WSL tmux 80×24 · ⏳ Kali |

Resultado (WSL, sin tshark): 298 tests, 4 de ellos nuevos · `shellcheck -S warning` sin avisos. Las pruebas de JANO con capturas se saltan sin `tshark`; en Kali sí se ejecutan.

**Segunda pasada en Kali, lanzada por el autor:** 298 de 298 pruebas y `urb scan 127.0.0.1 -P udp -p 53 --sudo` sin error de nmap. Con esto el autor decide unir `feat/demo` a `main`.

Falta en Kali:

```bash
git switch main && git pull && ./install.sh
urb about                                # rama main
urb demo                                 # en ARIADNA pulsa ? y e; en JANO, s y w
```

En QTerminal: que `○` y `◌` se distingan en ARIADNA y que `w` en JANO muestre el paquete en Wireshark.

## 2026-12-31 · VULCANO, temas propios y `urb doctor lab` (rama `feat/integracion`)

Tres piezas, cada una en su rama desde `main`: `feat/vulcano`, `feat/aspecto` y `feat/doctor-lab`. `feat/integracion` las une para probarlas juntas.

- **VULCANO:** las reglas de BLUE pasan a ser ficheros TOML con versión. Se prueban contra casos malos y tráfico normal sin crear alertas, y se exportan en Sigma. La regla `windows_4625` detecta lo mismo que en la 1.0 en 12 conjuntos de datos al azar.
- **Base de BLUE, formato 3:** se migra sola al abrir el workspace y deja una copia `.bak`.
- **Temas propios:** colores, bordes, marcador, densidad y logo en `~/.config/urb-tools/themes/`, con editor y vista previa. Un valor no válido se cambia por el de la base y se avisa.
- **Marco de cada entorno:** greca en RED, columnas en BLUE y trenza en GOD. Solo adorno, y se puede quitar.
- **`urb doctor lab`:** mira laboratorio, objetivo, ruta, captura, disco y ODÍN sin enviar nada al objetivo.
- **Al unir:** el único conflicto estaba en la pantalla de JANO. Las pantallas de Python comparten ahora cabecera y marcador en `lib/tui.py`.
- **Prueba sensible a la carga:** `test_sessions_states_attached_detached_none` falla en un equipo saturado, igual en `main` que aquí. Sola y en la suite completa pasa.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| VULCANO | ✅ | ✅ WSL | ✅ WSL, instalación temporal · ⏳ Kali | ✅ WSL tmux 80×24 · ⏳ Kali |
| Temas propios y marco de cada entorno | ✅ | ✅ WSL | ✅ WSL, instalación temporal · ⏳ Kali | ✅ WSL tmux 80×24 · ⏳ Kali |
| Resaltado al escribir | ✅ | ✅ solo los colores, sin el plugin real | ⏳ | ⏳ Kali |
| `urb doctor lab` | ✅ | ✅ WSL | ✅ WSL, instalación temporal · ⏳ Kali | ✅ WSL · ⏳ Kali |
| Web con VULCANO en la portada | ✅ | — | No publicada | ✅ en local, 1280 y 375 px |

Resultado (WSL, sin tshark): 324 tests, 26 de ellos nuevos · `shellcheck -S warning` sin avisos · `urb demo --comprobar`: 26 bien, 0 mal y 4 sin probar por falta de `tshark` y Wireshark.

Los pasos para Kali están en [docs/RELEVO.md](docs/RELEVO.md#guía-de-revisión-en-kali).

## 2026-12-31 · Estilos mítico y sobrio (rama `feat/civilizaciones`)

Sale de `feat/integracion`. El autor pide que Grecia, Roma y los nórdicos tengan más protagonismo y que se puedan quitar.

- **Antes:** una línea de adorno en la cabecera, al entrar y al salir. Se quitaba escribiendo `ornament=none` en un tema propio.
- **Mítico, de serie:** escena de entrada y salida, portada con emblema, y marco, signo y colores de cada entorno en menús, HUD y prompt. Cada herramienta abre con su signo y su nombre antiguo.
- **Sobrio:** `urb theme style sobrio`, para todo o con `--en red|blue|god`. Quita adornos, emblemas y escenas.
- **Cómo está hecho:** `urb_world` en `lib/appearance.sh` decide adorno, signo, marcador y borde. El estilo sobrio pone el adorno a `none` y el resto lo sigue, sin comprobaciones repartidas por las pantallas.
- **Límites:** los nombres de las herramientas no cambian, porque también son comandos. En una ventana pequeña queda una línea de adorno. Solo se usan las runas ᚢ, ᚱ y ᛒ, y una prueba lo vigila.
- **Tiempos (WSL):** entrar tarda entre 0,8 y 0,9 s, y salir, 0,36 s. La portada añade menos de 0,1 s al arranque.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Estilos mítico y sobrio | ✅ | ✅ WSL | ✅ WSL, instalación temporal · ⏳ Kali | ✅ WSL tmux 80×24 · ⏳ Kali |
| Escenas, portada y emblemas | ✅ | ✅ WSL | ✅ WSL, instalación temporal · ⏳ Kali | ✅ WSL tmux 80×24 · ⏳ Kali |
| Signo de cada herramienta | ✅ | ✅ WSL | ✅ WSL, instalación temporal · ⏳ Kali | ✅ WSL tmux 80×24 · ⏳ Kali |
| Estilos en el manual de la web | ✅ | — | No publicada | ✅ en local, 1009 y 375 px |

Resultado (WSL, sin tshark): 333 tests, 9 de ellos nuevos · `shellcheck -S warning` sin avisos · `urb demo --comprobar`: 26 bien, 0 mal y 4 sin probar. En la pasada completa fallaron 6 pruebas de sesiones por la carga del equipo. Con 5 a la vez pasan todas, y `feat/integracion` falla igual con la misma carga (12 a la vez) en las tres que se compararon.

Falta en Kali:

```bash
git fetch origin
git switch feat/civilizaciones && git pull
./install.sh
urb theme style                          # mitico en los tres
urb red                                  # greca y casco; dentro, ariadna
urb blue                                 # templo; dentro, jano
urb god                                  # runas y cuervos; dentro, mimir
urb theme style sobrio && urb red        # sin adornos
urb theme style mitico
```

En QTerminal, mirar que se vean ᚢᚱᛒ, `⌂`, `◐◑`, `▟▙`, `◉`, `≋` y `▣`, y que los emblemas no tengan huecos entre líneas.

## 2027-01-01 · Correcciones de la segunda revisión en Kali y unión (rama `feat/civilizaciones`)

`feat/integracion` se une en `feat/civilizaciones`, que queda con todo lo pendiente de llevar a `main`. Conflictos en `.zshrc`, `modules/themes.sh` y el relevo: se conservan la portada y el estilo de una rama y el aviso de tema roto de la otra.

Correcciones de la revisión del 31/12, hechas en `feat/integracion`:

- **VULCANO:** exportar a Sigma una regla con varios eventos ya no pierde el resultado.
- **`urb doctor lab`:** sospecha de la VPN en todas las redes privadas.
- **RED:** dice por qué no se puede elegir un laboratorio, y distingue `urb` de una errata.
- **Temas:** avisa si el tema está roto o falta.
- **Pruebas:** no dejan cachés de Python ni un límite de `tshark` olvidado.

**Pruebas de sesiones:** `test_sessions_states_attached_detached_none` y `test_lifecycle_detach_exit_ctrl_d_external_and_server_loss` volvieron a fallar sin otras pruebas a la vez. No era un fallo de URB: tecleaban cuando la pantalla llevaba un momento quieta, aunque zsh siguiera arrancando. Con un `.zshrc` que tarda 5 s fallaban las dos; ahora esperan al prompt y pasan.

**Arranque en WSL:** zsh tarda unos 3 s con el `PATH` de Windows (55 carpetas), porque `.zshrc` busca cada nombre corto con `whence`. Sin medir en Kali.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Correcciones de la revisión | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| Unión de las dos ramas | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| Espera de las pruebas de sesiones | ✅ | ✅ WSL, arranque normal y lento | — | — |

Resultado (WSL, sin tshark): 336 de 336 tests, cinco ficheros a la vez · `shellcheck -S warning` sin avisos.

Los pasos para Kali están en [docs/RELEVO.md](docs/RELEVO.md#guía-de-revisión-en-kali).

## 2027-01-01 · IA de ODÍN, vínculo RED-BLUE y cierre de lo que no es AQUILES ni TÁRTARO (rama `feat/sprint-2.0`)

Ramas apiladas, cada una con su pieza. `feat/sprint-2.0` las lleva todas.

| Rama | Qué añade |
|---|---|
| `fix/demo-teclas`, `docs/odin-niveles` | La `q` de la demo y los niveles de ODÍN en la especificación |
| `feat/vinculos` | `urb blue link`, copia de evidencias y marca `sensible` |
| `feat/odin-ia` | Cinco motores, conversación, permisos, nivel Acción, cambios de ajustes y `odin deshaz` |
| `feat/mimir-ariadna-cruce` | MÍMIR busca en hallazgos y casos. `ariadna rastro` |
| `perf/arranque-zsh` | Abrir la terminal: de 2 s a 0,2 s en WSL |
| `fix/vulcano-mitre` | `T1070.001` ya no existe en MITRE: ahora `T1685.005` |
| `docs/odin-vinculos` | Manual, ejemplos, README y web |

- **Arranque:** `whence -w` recorría todo el `PATH` por cada nombre corto. Ahora lo mira una tabla que se calcula una vez. Cierra lo anotado el mismo día sobre los 3 s en WSL.
- **Sigma:** las seis reglas de fábrica exportadas se leen con pySigma 2.6 sin errores y se convierten a Splunk. El validador avisó de la técnica retirada. La regla pasa a la versión 2: quien tenga activa la 1 la conserva hasta que active la nueva.
- **Resaltado al escribir:** visto en WSL con el plugin `zsh-syntax-highlighting` real.
- **Rastro con `r`, no con `j`:** `j` ya baja en la lista.
- **20 preguntas a ODÍN, sin ajustar nada a ellas:** Claude Code 17, Codex 16 y el buscador 15.
- **El autor pide llegar a 20:** el modelo solo veía los nombres de los comandos. Con `commands/odin.index` (argumentos y para qué sirve cada uno) e instrucciones más claras, Claude Code con Sonnet acierta 58 de 58 en tres tandas, dos de ellas nuevas. Detalle en la especificación; se repite con `tests/medir_odin.py`.
- **Modelos por defecto, elegidos por el autor:** Sonnet o Haiku en Claude Code y `gpt-6-luna` en Codex. Antes Codex usaba el suyo (`gpt-6.3-astra`) y las mediciones agotaron el límite de 5 horas. `gpt-6-luna`, medido después: 56 de 58 y 1 punto del límite. La medición ahora pide confirmación.
- **Sesión real de 20 preguntas encadenadas (Sonnet):** usó un solo hilo hasta la 15 y se renovó sin olvidar lo importante. Falló en tres cosas, ya corregidas y comprobadas al repetirla: no veía qué cambió entre dos escaneos, no conocía los estados de un hallazgo y el resumen final perdía lo antiguo.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| ODÍN con Claude Code y Codex | ✅ | ✅ WSL | ⏳ Kali | ✅ Windows + WSL con datos inventados · ⏳ Kali |
| ODÍN con la API de Claude, DeepSeek y Ollama | ✅ | ✅ WSL, servidor de mentira | ⏳ Kali | ⏳ falta una clave o un modelo real |
| Claves en el llavero | ✅ | ✅ WSL, `secret-tool` de mentira | ⏳ Kali | ⏳ Kali |
| Nivel Acción y cambios de ajustes | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| Vínculo y marca sensible | ✅ | ✅ WSL | ✅ WSL temporal · ⏳ Kali | ✅ WSL · ⏳ Kali |
| MÍMIR en RED y BLUE, `ariadna rastro` | ✅ | ✅ WSL, 80×24 | ✅ WSL temporal · ⏳ Kali | ✅ WSL · ⏳ Kali |
| Arranque de zsh | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL · ⏳ Kali |
| Web | ✅ | — | No publicada | ✅ en local, 1024 y 375 px |

Resultado (WSL, sin tshark): 361 de 361 tests en `d255753`, cinco ficheros a la vez · `shellcheck -S warning` sin avisos.

Los pasos para Kali están en [docs/RELEVO.md](docs/RELEVO.md#guía-de-revisión-en-kali).

## 2027-01-01 · Correcciones de la revisión de extremo a extremo (rama `fix/revision-e2e`)

Claude Code revisó todo `feat/sprint-2.0` a petición del autor: instalación limpia, 147 comandos, pantallas a 80×24, datos hostiles y ODÍN con Sonnet. Estos son los fallos y su arreglo.

- **JANO no veía nada después del acceso.** De syslog solo se leían los accesos por SSH. Ahora `lib/jano_system.py` saca hechos de `sudo`, `su`, cuentas, grupos, contraseñas y `cron`, y de los eventos de Windows equivalentes. Se clasifica al leer, así que sirve con casos ya importados y no cambia la base.
- **Líneas sin clasificar.** Al filtrar, JANO dice cuáles contienen la palabra, y `urb blue events` enseña su texto. ODÍN tiene instrucción de no concluir «no hubo actividad» si quedan líneas o huecos.
- **Reglas de fábrica sin activar.** 16 fallos de SSH daban 0 alertas sin explicación. `detect run` avisa de las que habrían saltado y da el comando. Siguen sin activarse solas. Las que apaga la persona no se vuelven a ofrecer.
- **Nivel Acción.** Dejaba lanzar `nc -e`, `tar --checkpoint-action`, enlaces que salen de la carpeta, listas de destinos, envíos de ficheros o máquinas que no son el objetivo. Ahora solo los escribe. Ante la duda, escribe.
- **Interfaz.** Ctrl+C en un menú suelto devuelve el cursor, `urb monitor` cabe en 80 columnas, `q` sale de `urb guide` y `urb config set` avisa de un nombre que URB no usa.
- **Encontrado al arreglarlo:** el primer patrón de «descarga y ejecuta» tardaba 1,5 s con una orden llena de `|`. Corregido, con prueba.

Queda como pieza aparte la mezcla de inglés y español en RED, los menús y las copias.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| JANO: `sudo`, cuentas, grupos y `cron` | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL, y con ODÍN y Sonnet · ⏳ Kali |
| Aviso de reglas sin activar | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL · ⏳ Kali |
| Nivel Acción más estricto | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL con Sonnet (lanza `ls`, `rm` solo lo escribe) · ⏳ Kali |
| Cursor, monitor, guía y configuración | ✅ | ✅ WSL, 80×24 | ⏳ Kali | ⏳ Kali |

Resultado (WSL, sin tshark; 10 pruebas de JANO se omiten sin él): 367 de 367 tests en `d94fae3`, cinco ficheros a la vez, y los 24 de JANO tras el último arreglo, que añade uno (368 en total) · `shellcheck -S warning` sin avisos.

Para probarlo en Kali, con datos inventados:

```bash
cat >/tmp/prueba.log <<'L'
2026-12-31T02:15:20+00:00 web01 sshd[950]: Accepted password for admin from 203.0.113.50 port 4100 ssh2
2026-12-31T02:16:05+00:00 web01 sudo: admin : TTY=pts/0 ; PWD=/home/admin ; USER=root ; COMMAND=/usr/sbin/useradd -m soporte
L
urb blue workspace new prueba && urb blue workspace use prueba
urb blue ingest linux /tmp/prueba.log
urb jano --texto        # tiene que salir «admin ejecuta como root en web01»
urb monitor             # en una ventana de 80 columnas
urb odin ajustes        # Ctrl+C: el cursor vuelve
```

## 2027-01-02 · Versión 1.5 y primer caso real en Kali

`feat/sprint-2.0` pasa a `main` como versión 1.5. No cierra la práctica: faltan AQUILES, TÁRTARO y el cierre. AQUILES y TÁRTARO no van en esta versión.

El autor atacó en Kali una máquina vulnerable propia (RickdiculouslyEasy) con RED y después investigó su ataque con BLUE, con la captura y los registros reales.

- JANO importó 90.323 registros sin rechazar ninguno y dio 598 fallos de SSH, los mismos que `grep`. Sacó los escaneos, la búsqueda de páginas, las dos entradas, `sudo` y la cuenta nueva.
- VULCANO creó las cuatro alertas que tocaban y ODÍN con Sonnet contó el ataque con las horas correctas.

Fallos conocidos de la 1.5, pendientes de corregir:

- `ariadna rastro` marca como detectados pasos que VULCANO no vio. No hay que fiarse de esa cuenta.
- JANO no ve la inyección de comandos en una web, cuenta como servicio un puerto temporal del FTP y solo reconoce SSH en el puerto 22.
- ODÍN no recibe las notas del caso.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| RED, ARIADNA, MÍMIR, JANO, VULCANO y vínculo | ✅ | ✅ | ✅ Kali | ✅ Kali, caso real, con los fallos de arriba |
| ODÍN con IA, nivel Consulta | ✅ | ✅ | ✅ Kali | ✅ Kali con Claude Code |
| ODÍN en nivel Acción y otros motores | ✅ | ✅ | ✅ Kali | ⏳ Kali |

## 2027-01-02 · Arreglos de la prueba real (rama `fix/prueba-real`)

Salen de la lista que se abrió al atacar RickdiculouslyEasy. El reparto entre la 2.0 y la 2.1 lo decidió el autor.

- **Rastro.** Un paso solo cuenta como detectado si la alerta es de su mismo servicio. Apuntar varios pasos seguidos ya no deja a los últimos sin tiempo que mirar.
- **JANO.** Ve una orden o un fichero del sistema dentro de un parámetro web y guarda solo la señal. Reconoce SSH por su saludo, sube la entrada anónima por FTP, no cuenta los puertos del FTP pasivo y junta lo que pide un escáner. Una fuente importada antes no tiene estas señales: hace falta un espacio nuevo.
- **VULCANO.** Regla `linux-usuario-nuevo`, sin activar, como las demás.
- **RED.** Se ve lo que dicen los scripts de nmap y la duda de `ssh?`. `recon web` prueba una lista corriente con gobuster. `$target`, `urb red flags` y `Ctrl+B c` en la portada. La nota del informe ya no lleva una barra de más.
- **ODÍN.** Un permiso de envío por laboratorio y destino, lo que solo lee se lanza sin otra pregunta y las notas de los casos abiertos viajan con la lista. Sin «sí a todo».
- **Otros.** `urb layout god red blue`, título de la pestaña, un solo menú con el clic derecho, aviso de espera en JANO, VULCANO y al importar, y `doctor lab` dice que no mira si el objetivo responde.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Rastro por servicio | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| JANO: web | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| JANO: SSH fuera del 22 y FTP | ✅ | ✅ WSL, con paquetes simulados | ⏳ Kali | ⏳ Kali, con `tshark` real |
| Regla de cuentas nuevas | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali |
| Scripts de nmap y `ssh?` | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL con nmap · ⏳ Kali |
| `recon web` con gobuster | ✅ | ✅ WSL, con un gobuster de mentira | ⏳ Kali | ⏳ Kali, con el de verdad |
| `$target`, `urb red flags` y portada | ✅ | ✅ WSL | ⏳ Kali | ✅ WSL (`$target` y portada) · ⏳ Kali |
| ODÍN: permiso, lecturas y notas | ✅ | ✅ WSL, con un motor de mentira | ⏳ Kali | ⏳ Kali |
| Layout por nombres, título y clic derecho | ✅ | ✅ WSL | ⏳ Kali | ⏳ Kali, en QTerminal |
| Aviso de espera | ✅ | — | ⏳ Kali | ⏳ Kali |

Resultado (WSL, sin `tshark`; las pruebas de JANO con capturas reales se omiten sin él y cuentan como pasadas): 383 de 383 tests en `44216d3`, cinco ficheros a la vez · `shellcheck -S warning` sin avisos.

Los pasos para Kali están en [docs/RELEVO.md](docs/RELEVO.md#arreglos-de-la-prueba-real).

## 2027-01-02 · TÁRTARO (rama `feat/tartaro`)

Parte de `fix/prueba-real`, que ya contenía todas las demás ramas. Programado en la Kali de destino, con Podman 5.8.10 sin root.

- **Qué hace.** `urb tartaro` abre una sesión desechable con copias de solo lectura. Perfiles `closed`, `model`, `lab` e `internet`. `aquiles` queda para cuando exista AQUILES.
- **Filtro de red.** Se cargan reglas de `nft` en la red del contenedor desde fuera, con `podman unshare nsenter`. No toca el firewall de Kali ni necesita root.
- **Comprobación.** Antes de ejecutar, URB prueba desde dentro cada límite y abre un puerto en Kali para ver que no se llega. Quitando el filtro a propósito, la sesión se cancela.
- **Salida.** Los resultados se leen de un tar que nunca se extrae. Salen solo archivos normales, con hash y procedencia.
- **BLUE.** `ingest` y `cases evidence` rechazan enlaces simbólicos. Es un cambio de comportamiento: hay que pasar el archivo real.
- **Nombre.** Por lo que hace: `urb red|blue|god isolate`. Es la primera herramienta común a los tres entornos (`todos` en `tools.names`).
- **Pruebas de `recon web`.** Tres fallaban en Kali por tener `gobuster` instalado. Ahora simulan que falta.

| Feature | Código | Tests | Instalado | Probado en vivo |
|---|---|---|---|---|
| Perfil Cerrado, límites, resultados y limpieza | ✅ | ✅ Kali, con Podman | ⏳ Kali | ✅ Kali, desde el repositorio |
| Perfil Internet | ✅ | ✅ Kali, las reglas | ⏳ Kali | ✅ Kali: sale y no llega a Kali · ⏳ otros equipos de la red |
| Perfil Laboratorio | ✅ | ✅ Kali | ⏳ Kali | ⏳ Kali, con una máquina víctima |
| Perfil Modelo | ✅ | ✅ Kali, con un Ollama simulado | ⏳ Kali | ⏳ Kali, con un modelo real |
| Exportar a carpeta, laboratorio y caso | ✅ | ✅ Kali, carpeta | ⏳ Kali | ✅ Kali, desde el repositorio |
| Menú, HUD y terminal interactiva | ✅ | ✅ Kali | ⏳ Kali | ⏳ Kali, en QTerminal |

Resultado (Kali, desde la app de Claude): 396 de 399 tests. Los 3 que fallan lanzan `nmap` de verdad y la app bloquea sus permisos (`no_new_privs`); fallaban igual antes de este cambio. Falta repetirlos en una QTerminal.
