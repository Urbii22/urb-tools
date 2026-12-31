# Relevo

Solo el estado actual y el siguiente paso. El historial está en [DIARIO.md](../DIARIO.md).

**Base de la práctica:** `v1.0` (`fdb1463c4fef1d0a63cc49c10f0e6e795b04c9dd`).

**Una sola rama que probar e integrar: `feat/demo`.** Contiene `feat/mimir` → `feat/odin` → `feat/ariadna` → `feat/jano`, el rediseño de la web y lo último de `main` (`78db2f5`). Las demás ramas quedan como historial. `URB_VERSION` sigue en 1.0.

`urb demo` comprueba las cuatro herramientas con datos inventados (`modules/demo.sh`, `lib/demo_data.py`, `lib/demo_captures.py`). Cada herramienta nueva debe añadir sus funciones `_demo_<nombre>_steps` y `_demo_<nombre>_hand` y su nombre en `DEMO_TOOLS`.

En la web, la portada enseña lo disponible y `site/viene.html`, AQUILES, VULCANO y TÁRTARO. Al terminar una de ellas, pasarla a la portada. Al subir `URB_VERSION`, cambiar la versión en `site/index.html` y `site/instalar.html`.

| Campo | MÍMIR y nombres | ODÍN sin IA | ARIADNA y `recon web` | JANO |
|---|---|---|---|---|
| Estado | Probado en WSL | Probado en WSL | Probado en WSL | Probado en WSL, también con dos capturas reales |
| Nuevo | `commands/tools.names`, `lib/names.sh`, `lib/mimir.py`, `modules/mimir.sh`, `godmode/zsh/mimir.zsh` | `lib/odin.py`, `modules/odin.sh`, `commands/odin.words` | `lib/ariadna.py`, `lib/recon_web.py`, `modules/ariadna.sh` | `lib/jano*.py`, `lib/blue_pcap.py`, `lib/blue_iocs.py`, `modules/jano.sh`, `config/jano.conf` |
| Heredado de la 1.0 | `lib/ui.sh`, paleta, notas y tareas | El manual y los ejemplos | Laboratorios, escaneos, servicios, hallazgos e informe | Workspaces, importación, casos y evidencias de BLUE |
| Datos | `mimir.db`, versión 1 | Ninguno | `<lab>/ariadna/campaign.json` y `<lab>/scans/web/`, versión 1 | `blue.sqlite3`, versión 2 |
| Pruebas | `tests/run.sh mimir` | `tests/run.sh odin` | `tests/run.sh ariadna` | `tests/run.sh jano` (con `tshark` para las capturas) |
| Límites | No hay marca `sensible`: usar `mimir pausa` en un caso delicado | Con 20 preguntas no usadas para ajustarlo, el comando sale primero en 11 y entre los tres primeros en 16 | El alcance avisa en `urb red recon`, sin impedirlo. `urb scan` no lo mira | Con tráfico cifrado se ve con quién se habla, no qué |
| Falta de la especificación | Buscar en RED y BLUE | IA, conversación y cambios de ajustes | AQUILES | Tecla `v` (necesita VULCANO) e IA |

**Formatos compartidos:** cambia la base de BLUE (formato 2). Se migra sola al abrir el workspace, con una copia `.bak` al lado. Las columnas nuevas llevan valor por defecto.
**Asistencia de IA:** diseño y código escritos con Claude Code. Falta la revisión del autor.
**Integración:** revisada en WSL con las cuatro piezas juntas. Falta que MÍMIR busque en las notas y hallazgos de los laboratorios.
**Revisión en Kali (31/12/2026):** hecha por Claude Code a petición del autor. Sin fallos que impidan usarla; lo que encontró está corregido.
**Siguiente paso:** repetir la suite en Kali con las correcciones y mirar en QTerminal lo que indica el final del diario. Si va bien, merge normal de `feat/demo` en `main`, sin squash, y cierre de la 1.1.
