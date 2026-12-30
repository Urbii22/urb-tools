# Relevo

Solo el estado actual y el siguiente paso. El historial está en [DIARIO.md](../DIARIO.md).

**Base de la práctica:** `v1.0` (`fdb1463c4fef1d0a63cc49c10f0e6e795b04c9dd`).

| Campo | MÍMIR y nombres de herramienta |
|---|---|
| Estado | Implementado y probado en WSL. Falta verificarlo en Kali |
| Cambio | Rama `feat/mimir`. Nuevo: `commands/tools.names`, `lib/names.sh`, `lib/mimir.py`, `modules/mimir.sh`, `godmode/zsh/mimir.zsh`, `tests/test_mimir.sh`. Modificado: `bin/urb`, `modules/palette.sh`, `godmode/zsh/.zshrc`, `install.sh` y documentación |
| Heredado de la 1.0 | Motor de pantalla (`lib/ui.sh`), paleta, notas y tareas, que MÍMIR solo lee |
| Formatos compartidos | Ninguno cambia. Base nueva `mimir.db`, con versión 1 |
| Comprobación | `bash tests/run.sh mimir` y suite completa en WSL Ubuntu 26.04 con Zsh 5.9. Resultados en el diario |
| Pendiente | QTerminal en Kali. Buscar en RED y BLUE (deseable). La marca `sensible` aún no existe en URB, así que MÍMIR no puede ocultar esos comandos: usar `mimir pausa` en un caso delicado |
| Asistencia de IA | Diseño y código escritos con Claude Code. Falta la revisión del autor |
| Siguiente paso | Probar en Kali los comandos del diario. Si va bien, integrar en `main` y cerrar la 1.1 |
