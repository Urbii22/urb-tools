# Relevo

Solo el estado actual y el siguiente paso. El historial está en [DIARIO.md](../DIARIO.md).

**Base de la práctica:** `v1.0` (`fdb1463c4fef1d0a63cc49c10f0e6e795b04c9dd`).

**En `main`:** la versión 1.5, unida desde `feat/sprint-2.0` el 02/01/2027. Lleva MÍMIR, ODÍN con y sin IA, ARIADNA, JANO, VULCANO, temas y estilos, `urb doctor lab`, el vínculo RED-BLUE, `urb demo` y la web. Sin etiqueta.

**Probada en Kali (02/01/2027):** el autor dice que la suite y `urb demo` pasan sin fallos, y la ha usado en un caso real completo (RickdiculouslyEasy). Los fallos encontrados están en `docs/PRUEBA-REAL.md`, en la rama `docs/caso-real`. El más importante: `ariadna rastro` marca como detectados pasos que VULCANO no vio.

**En `fix/prueba-real`, sin unir:** los arreglos de esa prueba y las mejoras acordadas. Detalle y estado de cada una al final de `DIARIO.md`.

**En `feat/tartaro`, sin unir ni publicar:** TÁRTARO, sobre `fix/prueba-real`. Faltan tres pruebas en vivo, [abajo](#tártaro-en-kali).

**De la 2.0 queda por programar AQUILES,** con su perfil de TÁRTARO.

`urb demo` comprueba las seis herramientas con datos inventados (`modules/demo.sh`, `lib/demo_data.py`, `lib/demo_captures.py`). Cada herramienta nueva debe añadir sus funciones `_demo_<nombre>_steps` y `_demo_<nombre>_hand` y su nombre en `DEMO_TOOLS`.

En la web, la portada enseña lo disponible y `site/viene.html`, AQUILES. Al terminarla, pasarla a la portada. Al subir `URB_VERSION`, cambiar la versión en `site/index.html` y `site/instalar.html`.

| Campo | MÍMIR y nombres | ODÍN sin IA | ARIADNA y `recon web` | JANO |
|---|---|---|---|---|
| Estado | Probado en WSL | Probado en WSL | Probado en WSL | Probado en WSL, también con dos capturas reales |
| Nuevo | `commands/tools.names`, `lib/names.sh`, `lib/mimir.py`, `modules/mimir.sh`, `godmode/zsh/mimir.zsh` | `lib/odin.py`, `modules/odin.sh`, `commands/odin.words` | `lib/ariadna.py`, `lib/recon_web.py`, `modules/ariadna.sh` | `lib/jano*.py`, `lib/blue_pcap.py`, `lib/blue_iocs.py`, `modules/jano.sh`, `config/jano.conf` |
| Heredado de la 1.0 | `lib/ui.sh`, paleta, notas y tareas | El manual y los ejemplos | Laboratorios, escaneos, servicios, hallazgos e informe | Workspaces, importación, casos y evidencias de BLUE |
| Datos | `mimir.db`, versión 1 | Ninguno | `<lab>/ariadna/campaign.json` y `<lab>/scans/web/`, versión 1 | `blue.sqlite3`, versión 2 |
| Pruebas | `tests/run.sh mimir` | `tests/run.sh odin` | `tests/run.sh ariadna` | `tests/run.sh jano` (con `tshark` para las capturas) |
| Límites | Lo `sensible` sale en la búsqueda solo estando dentro. Los comandos se apuntan igual: usar `mimir pausa` | Sin IA, el comando sale entre los tres primeros en 18 de 20, 17 de 20 y 10 de 18 según la tanda. Un comando nuevo necesita su línea en `commands/odin.index` | El alcance avisa en `urb red recon`, sin impedirlo. `urb scan` no lo mira | Con tráfico cifrado se ve con quién se habla, no qué |
| Falta de la especificación | Nada | Ver la tabla siguiente | AQUILES | Nada |

| Campo | VULCANO | Temas y marco | `urb doctor lab` |
|---|---|---|---|
| Estado | Probado en WSL | Probado en WSL | Probado en WSL |
| Nuevo | `lib/vulcano*.py`, `lib/blue_detect.py`, `lib/tui.py`, `modules/vulcano.sh`, `config/rules/` | `ui_head`, `ui_ornament`, editor en `modules/themes.sh` | `doctor_lab` en `modules/settings.sh` |
| Heredado de la 1.0 | La regla `windows_4625`, alertas y casos | Los siete temas, `lib/ui.sh` y las animaciones | `urb doctor` y los laboratorios |
| Datos | Reglas en TOML y `blue.sqlite3`, versión 3 | `theme`, `theme-<entorno>` y `themes/*.theme` en `~/.config/urb-tools` | Ninguno |
| Pruebas | `tests/run.sh vulcano` | `tests/run.sh theme` | `tests/run.sh doctor` |
| Límites | No todos los conversores de Sigma admiten las reglas de «muchas veces» | El resaltado al escribir se ha visto con el plugin real en WSL, no en QTerminal | Con un objetivo por nombre no mira la ruta, para no hacer una consulta DNS |
| Falta de la especificación | Nada | HUD, prompt, paneles y columnas, previstos para la 2.1 | AQUILES |

| Campo | ODÍN con IA | Vínculo y `sensible` | MÍMIR y ARIADNA con RED y BLUE |
|---|---|---|---|
| Estado | Probado en WSL. Real, solo con Claude Code y Codex | Probado en WSL | Probado en WSL |
| Nuevo | `lib/odin_*.py` y «IA» en Ajustes | `lib/blue_links.py` | `lib/cross.py`, `lib/ariadna_trace.py` |
| Datos | `~/.local/share/urb-tools/odin/`. Claves en el llavero | `.urb-links` en el espacio; `sensitive` en el laboratorio o el espacio | Ninguno: solo lee |
| Pruebas | `tests/run.sh odin_ia` | `tests/run.sh links` | `tests/run.sh cross` |
| Límites | El filtro de claves y la lista de comandos peligrosos pueden fallar. Lo aceptado corre con tu usuario | Lo ya copiado no se borra al retirar el permiso | El rastro coincide en hora y destino; no es una prueba |

| Campo | TÁRTARO |
|---|---|
| Estado | Programado y probado en Kali con Podman real, desde el repositorio |
| Nuevo | `lib/tartaro*.py`, `modules/tartaro.sh`, `config/tartaro/` |
| Datos | `~/.local/share/urb-tools/tartaro/T-*/sesion.json`, versión 1. La imagen, en el almacén de Podman de tu usuario |
| Pruebas | `tests/run.sh tartaro`. Sin Podman se omiten las reales |
| Límites | Solo TCP en Laboratorio. Comparte el kernel. Si se acaba el tiempo, se pierden los resultados. No funciona en terminales abiertas por la app de Claude (`no_new_privs`): hay que usar QTerminal |
| Falta de la especificación | El perfil AQUILES |

**Sin empezar:** AQUILES.

**Formatos compartidos:** cambia la base de BLUE (formato 3 desde la 1.5). Se migra sola al abrir el workspace, con una copia `.bak` al lado. Las columnas nuevas llevan valor por defecto.
**Asistencia de IA:** diseño y código escritos con Claude Code. Falta la revisión del autor.
**Revisión en Kali (31/12/2026):** hecha por Claude Code a petición del autor. Sin fallos que impidan usarla; lo que encontró está corregido.
**Segunda revisión en Kali (31/12/2026):** Claude Code revisó `feat/integracion` (`a1dd783`): se puede unir. Sus siete fallos están corregidos, sin volver a probar en Kali. El autor ha probado `feat/civilizaciones` (estilos mítico y sobrio), antes de esta unión, y le gusta.
**Pruebas (WSL sin `tshark`, 01/01/2027):** 367 de 367 tests en `d94fae3`, cinco ficheros a la vez, y los 24 de JANO tras el último arreglo, que añade uno (368 en total) · `shellcheck -S warning` sin avisos.
**Revisión de extremo a extremo (01/01/2027):** hecha por Claude Code; fallos corregidos en `fix/revision-e2e`, unida a `feat/sprint-2.0`. Detalle y prueba para Kali al final de `DIARIO.md`. Queda aparte la mezcla de inglés y español en RED y los menús.
**Siguiente paso:** las pruebas de [TÁRTARO en Kali](#tártaro-en-kali) y las de `fix/prueba-real`. Después, unir las dos y empezar AQUILES. Al unir, borrar `docs/PRUEBA-REAL.md` de `docs/caso-real`. Las ramas `docs/caso-real` y `feat/tartaro-podman` no están en GitHub: solo pueden estar en WSL. La segunda llevaba una prueba previa de Podman que no se ha podido contrastar.

## TÁRTARO en Kali

En una QTerminal normal, con la víctima encendida. Podman y la imagen ya están en esta Kali; en otra, antes: `sudo apt install podman` y `urb tartaro image`.

```bash
./install.sh
bash tests/run.sh tartaro && bash tests/run.sh scan
urb tartaro check
urb tartaro open README.md               # Enter; dentro: ls /home, touch /salida/x, exit
urb tartaro run --profile lab --allow <IP víctima>:80 -- curl -sI http://<IP víctima>   # contesta
urb tartaro run --profile lab --allow <IP víctima>:80 -- nmap -sT -Pn -p22,80 <IP víctima>   # 22 filtered
urb tartaro run --profile model -- modelo "di hola"   # con un motor en: odin ajustes
urb red                                  # dentro: tartaro; el HUD enseña el perfil
```

## Arreglos de la prueba real

En Kali, con la rama instalada, la víctima encendida y los ficheros de la otra vez (cambia los nombres si son otros):

```bash
sudo apt install gobuster dirb
bash tests/run.sh jano                   # con tshark: ninguna de capturas se debe omitir
urb red lab use rick && urb red services # el 22 sale como ssh?
urb red services show 13337              # lo que dijeron los scripts
urb red flags
urb red recon web                        # enseña la orden de gobuster; salen /passwords y /robots.txt
urb blue workspace new rick2 && urb blue workspace use rick2
urb blue ingest pcap ~/rick.pcap         # un espacio nuevo: en el antiguo no cambia nada
urb blue ingest web ~/web.log
urb jano                                 # SSH en el 22222, FTP anónimo y la orden en tracertool.cgi
urb blue link add rick && urb ariadna rastro   # el FTP y el nc al 60000 no salen como detectados
urb layout god red blue
urb red                                  # título, clic derecho, Ctrl+B c, y dentro: nc $target 60000
urb odin '¿hubo otros ataques a la web?' # en BLUE: un solo permiso y usa la nota del caso
```

## Guía de revisión en Kali

```bash
git status --short                       # si hay cambios tuyos, guárdalos antes de seguir
git fetch origin
git switch main && git pull
./install.sh
bash tests/run.sh
urb demo                                 # comprueba las seis y deja abrir cada una
# IA de ODÍN
sudo apt install libsecret-tools         # el llavero
urb odin ajustes                         # elige nivel Consulta y motor; la clave se pide sin mostrarla
urb odin probar                          # responde y dice cuánto tarda
urb red                                  # dentro: lanza algo que falle y después: odin explícame la salida anterior
urb odin 'estoy atascado, ¿por dónde sigo?'  # enseña qué enviaría y a quién, y pregunta
urb odin pon los bordes redondeados en RED  # antes y después; luego: urb odin deshaz
urb odin ajustes                         # nivel Acción; pídele un paso y mira que pregunta antes de lanzarlo
# RED y BLUE juntos (con un laboratorio y un espacio activos)
urb blue link add <laboratorio>
urb blue link show F-001
urb ariadna rastro                       # en pantalla, r
urb mimir <IP del objetivo>              # salen hallazgos y casos
urb red lab sensitive on                 # ODÍN no debe enviar nada de él; con off se quita
urb vulcano demo                         # la fragua: ← → cambia el número, ? ayuda
urb theme new mio red                    # editor con vista previa; g guarda y q sale
urb theme set mio --en red
urb red                                  # greca al entrar; dentro, escribe urb, nmap y una orden que no exista
urb doctor lab
urb theme set classic --en red           # lo deja como estaba
urb theme style sobrio && urb red        # sin adornos ni portada
urb theme style mitico
echo roto > ~/.config/urb-tools/theme-red && urb red   # avisa de que el tema falta
urb theme set classic --en red
```
