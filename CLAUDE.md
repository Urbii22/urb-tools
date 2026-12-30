@AGENTS.md

# Claude Code · URB-Tools

Las reglas compartidas del proyecto están en el archivo importado. Mantén allí las decisiones que también deban conocer Codex y otros colaboradores.

## Cómo trabajar en esta sesión

- Abre la sección relevante de `docs/URB-TOOLS-2.0.md` y contrástala con el código y las pruebas antes de proponer cambios. Carga otros apartados cuando exista una dependencia concreta.
- Al retomar trabajo de otro agente, comprueba la rama, el diff y el último relevo. Si el texto y el repositorio discrepan, explica la diferencia y verifica el estado real antes de continuar.
- Para una tarea concreta, avanza hasta una comprobación reproducible. Si descubres una mejora independiente, déjala como propuesta para evitar que la práctica crezca durante la implementación.
- Si compactas el contexto, conserva el objetivo, los archivos modificados, las decisiones del autor, las pruebas realizadas y el siguiente paso. Al reanudar, comprueba si la rama ha cambiado.
- En una revisión cruzada, busca primero regresiones y supuestos sin comprobar. Distingue los fallos reproducidos de las hipótesis y explica cómo verificar cada una.

## Ejemplo de cierre

Adapta el formato al trabajo real. Estas líneas ilustran el nivel de detalle esperado.

- **Cambio.** La búsqueda del manual sigue disponible si falta el proveedor local.
- **Verificación.** La prueba simuló un proveedor ausente y comprobó que se mostraba la ayuda local.
- **Pendiente.** Falta validar la interacción en QTerminal dentro de Kali.
