# Relevo

Solo el estado actual y el siguiente paso. El historial está en [DIARIO.md](../DIARIO.md).

**Base de la práctica:** `v1.0` (`fdb1463c4fef1d0a63cc49c10f0e6e795b04c9dd`).

Cuatro ramas, cada una encima de la anterior: `feat/mimir` → `feat/odin` → `feat/ariadna` → `feat/jano`. La última las contiene todas. En `main` solo han cambiado `site/` y el README, y `URB_VERSION` sigue en 1.0.

Encima está `feat/web-2.0`, que solo cambia la web (`site/`) y queda sustituida por la siguiente. Al terminar AQUILES, VULCANO o TÁRTARO, cambiar su etiqueta `state dev` en `site/`.

`feat/web-rediseno`, encima de la anterior, sustituye `site/` por el rediseño que ha elegido el autor. La web está publicada desde `main` con las cuatro herramientas como «Próximamente»; esta rama guarda la versión con «Disponible». Integrar esta rama, y no `feat/jano`, para que la web quede al día.

`feat/web-portada` sale de `main` y es una propuesta sin publicar: demo grabada de la 1.0, primero lo que ya funciona y las siete herramientas en su propia página, `site/viene.html`. Si el autor la aprueba, va a `main` y después se trae a esta rama, donde ODÍN, MÍMIR, ARIADNA y JANO vuelven a la portada, cada una en su entorno. Al subir `URB_VERSION`, cambiar la versión en `site/index.html` y `site/instalar.html`.

| Campo | MÍMIR y nombres | ODÍN sin IA | ARIADNA y `recon web` | JANO |
|---|---|---|---|---|
| Estado | Probado en WSL | Probado en WSL | Probado en WSL | Probado en WSL, también con dos capturas reales |
| Nuevo | `commands/tools.names`, `lib/names.sh`, `lib/mimir.py`, `modules/mimir.sh`, `godmode/zsh/mimir.zsh` | `lib/odin.py`, `modules/odin.sh`, `commands/odin.words` | `lib/ariadna.py`, `lib/recon_web.py`, `modules/ariadna.sh` | `lib/jano*.py`, `lib/blue_pcap.py`, `lib/blue_iocs.py`, `modules/jano.sh`, `config/jano.conf` |
| Heredado de la 1.0 | `lib/ui.sh`, paleta, notas y tareas | El manual y los ejemplos | Laboratorios, escaneos, servicios, hallazgos e informe | Workspaces, importación, casos y evidencias de BLUE |
| Datos | `mimir.db`, versión 1 | Ninguno | `<lab>/ariadna/campaign.json` y `<lab>/scans/web/`, versión 1 | `blue.sqlite3`, versión 2 |
| Pruebas | `tests/run.sh mimir` | `tests/run.sh odin` | `tests/run.sh ariadna` | `tests/run.sh jano` (con `tshark` para las capturas) |
| Límites | No hay marca `sensible`: usar `mimir pausa` en un caso delicado | Falla si la pregunta no usa palabras del manual | El alcance avisa en `urb red recon`, sin impedirlo. `urb scan` no lo mira | Con tráfico cifrado se ve con quién se habla, no qué |
| Falta de la especificación | Buscar en RED y BLUE | IA, conversación y cambios de ajustes | AQUILES | Tecla `v` (necesita VULCANO) e IA |

**Formatos compartidos:** cambia la base de BLUE (formato 2). Se migra sola al abrir el workspace, con una copia `.bak` al lado. Las columnas nuevas llevan valor por defecto.
**Asistencia de IA:** diseño y código escritos con Claude Code. Falta la revisión del autor.
**Integración:** revisada en WSL con las cuatro piezas juntas. Falta que MÍMIR busque en las notas y hallazgos de los laboratorios.
**Siguiente paso:** seguir la guía de revisión en Kali del diario. Si va bien, decidir la integración en `main` (merge normal, sin squash) y el cierre de la 1.1.
