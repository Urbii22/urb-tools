# Relevo

Solo el estado actual y el siguiente paso. El historial está en [DIARIO.md](../DIARIO.md).

**Base de la práctica:** `v1.0` (`fdb1463c4fef1d0a63cc49c10f0e6e795b04c9dd`).

**En `main`:** MÍMIR, ODÍN sin IA, ARIADNA, JANO, `urb demo` y la web nueva, unidos desde `feat/demo` el 31/12/2026. `URB_VERSION` sigue en 1.0.

**Sin unir a `main`:** `feat/integracion` junta `feat/vulcano`, `feat/aspecto` (temas propios y marco de cada entorno) y `feat/doctor-lab`. Se prueba esa rama; las otras tres separan los cambios.

**Encima de esa:** `feat/civilizaciones` añade los estilos mítico y sobrio (`urb theme style`). `urb_world` en `lib/appearance.sh` decide el adorno, el signo y el borde; las escenas están en `godmode/animations/fx.sh` y la portada en `godmode/zsh/.zshrc`. Pruebas: `tests/run.sh style`. Falta verla en Kali; los pasos están al final de `DIARIO.md`.

`urb demo` comprueba las cinco herramientas con datos inventados (`modules/demo.sh`, `lib/demo_data.py`, `lib/demo_captures.py`). Cada herramienta nueva debe añadir sus funciones `_demo_<nombre>_steps` y `_demo_<nombre>_hand` y su nombre en `DEMO_TOOLS`.

En la web, la portada enseña lo disponible y `site/viene.html`, AQUILES y TÁRTARO. Al terminar una de ellas, pasarla a la portada. Al subir `URB_VERSION`, cambiar la versión en `site/index.html` y `site/instalar.html`.

| Campo | MÍMIR y nombres | ODÍN sin IA | ARIADNA y `recon web` | JANO |
|---|---|---|---|---|
| Estado | Probado en WSL | Probado en WSL | Probado en WSL | Probado en WSL, también con dos capturas reales |
| Nuevo | `commands/tools.names`, `lib/names.sh`, `lib/mimir.py`, `modules/mimir.sh`, `godmode/zsh/mimir.zsh` | `lib/odin.py`, `modules/odin.sh`, `commands/odin.words` | `lib/ariadna.py`, `lib/recon_web.py`, `modules/ariadna.sh` | `lib/jano*.py`, `lib/blue_pcap.py`, `lib/blue_iocs.py`, `modules/jano.sh`, `config/jano.conf` |
| Heredado de la 1.0 | `lib/ui.sh`, paleta, notas y tareas | El manual y los ejemplos | Laboratorios, escaneos, servicios, hallazgos e informe | Workspaces, importación, casos y evidencias de BLUE |
| Datos | `mimir.db`, versión 1 | Ninguno | `<lab>/ariadna/campaign.json` y `<lab>/scans/web/`, versión 1 | `blue.sqlite3`, versión 2 |
| Pruebas | `tests/run.sh mimir` | `tests/run.sh odin` | `tests/run.sh ariadna` | `tests/run.sh jano` (con `tshark` para las capturas) |
| Límites | No hay marca `sensible`: usar `mimir pausa` en un caso delicado | Con 20 preguntas no usadas para ajustarlo, el comando sale primero en 11 y entre los tres primeros en 16 | El alcance avisa en `urb red recon`, sin impedirlo. `urb scan` no lo mira | Con tráfico cifrado se ve con quién se habla, no qué |
| Falta de la especificación | Buscar en RED y BLUE | IA, conversación y cambios de ajustes | AQUILES | IA |

| Campo | VULCANO | Temas y marco | `urb doctor lab` |
|---|---|---|---|
| Estado | Probado en WSL | Probado en WSL | Probado en WSL |
| Nuevo | `lib/vulcano*.py`, `lib/blue_detect.py`, `lib/tui.py`, `modules/vulcano.sh`, `config/rules/` | `ui_head`, `ui_ornament`, editor en `modules/themes.sh` | `doctor_lab` en `modules/settings.sh` |
| Heredado de la 1.0 | La regla `windows_4625`, alertas y casos | Los siete temas, `lib/ui.sh` y las animaciones | `urb doctor` y los laboratorios |
| Datos | Reglas en TOML y `blue.sqlite3`, versión 3 | `theme`, `theme-<entorno>` y `themes/*.theme` en `~/.config/urb-tools` | Ninguno |
| Pruebas | `tests/run.sh vulcano` | `tests/run.sh theme` | `tests/run.sh doctor` |
| Límites | La sintaxis Sigma no se ha validado con otra herramienta | El resaltado al escribir no se ha visto con el plugin real | Con un objetivo por nombre no mira la ruta, para no hacer una consulta DNS |
| Falta de la especificación | IA | HUD, prompt, paneles y columnas, previstos para la 2.1 | AQUILES |

**Sin empezar:** AQUILES (falta elegir y validar su motor), TÁRTARO (necesita Podman probado en Kali) y la IA de ODÍN, JANO y VULCANO.

**Formatos compartidos:** cambia la base de BLUE (formato 2 en `main`, 3 en `feat/integracion`). Se migra sola al abrir el workspace, con una copia `.bak` al lado. Las columnas nuevas llevan valor por defecto.
**Asistencia de IA:** diseño y código escritos con Claude Code. Falta la revisión del autor.
**Integración:** revisada en WSL con las cuatro piezas juntas. Falta que MÍMIR busque en las notas y hallazgos de los laboratorios.
**Revisión en Kali (31/12/2026):** hecha por Claude Code a petición del autor. Sin fallos que impidan usarla; lo que encontró está corregido.
**Segunda revisión en Kali (31/12/2026):** Claude Code revisó `feat/integracion` (`a1dd783`): se puede unir. Sus siete fallos están corregidos en esta rama, sin volver a probar en Kali. El autor ha probado `feat/civilizaciones` (estilos mítico y sobrio) y le gusta.
**Pruebas de las correcciones (WSL):** 325 de 327. Faltan por repetir solas `test_sessions_states_attached_detached_none` y `test_lifecycle_detach_exit_ctrl_d_external_and_server_loss`, que otras veces han fallado por la carga del equipo.
**Siguiente paso:** repetir esas dos pruebas (`bash tests/run.sh sessions`), unir `feat/integracion` en `feat/civilizaciones`, pasar allí la suite, anotar las correcciones en `DIARIO.md` y, si el autor lo pide, llevarlo a `main`.

## Guía de revisión en Kali

```bash
git status --short                       # si hay cambios tuyos, guárdalos antes de seguir
git fetch origin
git switch feat/integracion && git pull
./install.sh
bash tests/run.sh
urb demo                                 # comprueba las cinco y deja abrir cada una
urb vulcano demo                         # la fragua: ← → cambia el número, ? ayuda
urb theme new mio red                    # editor con vista previa; g guarda y q sale
urb theme set mio --en red
urb red                                  # greca al entrar; dentro, escribe urb, nmap y una orden que no exista
urb doctor lab
urb theme set classic --en red           # lo deja como estaba
```
