# Relevo

Solo el estado actual y el siguiente paso. El historial está en [DIARIO.md](../DIARIO.md).

**Base de la práctica:** `v1.0` (`fdb1463c4fef1d0a63cc49c10f0e6e795b04c9dd`).

Tres ramas, cada una encima de la anterior: `feat/mimir` → `feat/odin` → `feat/ariadna`. La última las contiene todas. `main` no ha cambiado y `URB_VERSION` sigue en 1.0.

| Campo | MÍMIR y nombres | ODÍN sin IA | ARIADNA y `recon web` |
|---|---|---|---|
| Estado | Probado en WSL | Probado en WSL | Probado en WSL |
| Nuevo | `commands/tools.names`, `lib/names.sh`, `lib/mimir.py`, `modules/mimir.sh`, `godmode/zsh/mimir.zsh` | `lib/odin.py`, `modules/odin.sh`, `commands/odin.words` | `lib/ariadna.py`, `lib/recon_web.py`, `modules/ariadna.sh` |
| Heredado de la 1.0 | `lib/ui.sh`, paleta, notas y tareas | El manual y los ejemplos | Laboratorios, escaneos, servicios, hallazgos e informe |
| Datos | `mimir.db`, versión 1 | Ninguno | `<lab>/ariadna/campaign.json` y `<lab>/scans/web/`, versión 1 |
| Pruebas | `tests/run.sh mimir` | `tests/run.sh odin` | `tests/run.sh ariadna` |
| Límites | No hay marca `sensible`: usar `mimir pausa` en un caso delicado | Falla si la pregunta no usa palabras del manual | El alcance avisa en `urb red recon`, sin impedirlo. `urb scan` no lo mira |
| Falta de la especificación | Buscar en RED y BLUE | IA, conversación y cambios de ajustes | AQUILES y JANO |

**Formatos compartidos:** ninguno de la 1.0 cambia.
**Asistencia de IA:** diseño y código escritos con Claude Code. Falta la revisión del autor.
**Integración:** revisada en WSL con las tres piezas juntas. Falta que MÍMIR busque en las notas y hallazgos de los laboratorios.
**Siguiente paso:** seguir la guía de revisión en Kali del diario. Si va bien, decidir la integración en `main` (merge normal, sin squash) y el cierre de la 1.1.
