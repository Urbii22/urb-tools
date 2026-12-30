# URB-Tools · Instrucciones de desarrollo

URB-Tools es una aplicación de terminal para Kali Linux. La práctica del máster de Ciberseguridad de EVOLVE consiste en evolucionar un proyecto existente. El autor debe poder explicar qué cambió, por qué y cómo se verificó.

La referencia anterior a la práctica es `v1.0` (`fdb1463c4fef1d0a63cc49c10f0e6e795b04c9dd`). Conserva esa etiqueta. GOD, RED, BLUE, el dashboard, las sesiones y los layouts ya existían. Distingue en la memoria lo heredado, lo modificado y lo creado.

## Al empezar

1. Revisa `git status --short --branch`, `git log -3 --oneline` y los cambios locales pertinentes. Respeta el trabajo de otros colaboradores.
2. En [la especificación](docs/URB-TOOLS-2.0.md), lee «Antes de trabajar en URB-Tools», «Alcance de la 2.0», el apartado afectado y la guía de relevo. Consulta `docs/RELEVO.md` si existe. Las propuestas y pantallas de ejemplo describen objetivos. Comprueba en el código lo que existe.
3. Identifica el comportamiento esperado y una prueba que lo demuestre. Para cambios que afecten a varios módulos, resume primero las dependencias y el orden de trabajo.
4. Si el encargo es una consulta o revisión, responde sin editar. Si pide implementar, completa el cambio y su validación. Pregunta solo cuando una decisión pendiente cambie el alcance, los permisos o la compatibilidad.

## Criterios de implementación

- Reutiliza las funciones, temas y convenciones del repositorio. Antes de añadir una dependencia, comprueba si la base actual resuelve el problema.
- Respeta el «Alcance de la 2.0» de la especificación. Si una tarea pide algo fuera de él, para y pregunta antes de programar. Las ideas nuevas se apuntan en la lista de la 2.1.
- Cada herramienta debe servir por sí sola. Mantén una única implementación para el nombre descriptivo, el mitológico y los alias. En scripts y pruebas usa la forma descriptiva con `urb`.
- Conserva la compatibilidad de comandos, configuraciones y datos. Si cambia un formato compartido, identifica los consumidores, documenta la migración y prueba datos anteriores.
- Para la interfaz de terminal, verifica 80×24, salida de texto y restauración tras cancelar. Conserva los atajos y evita depender solo del color.
- Trata registros, capturas, salidas de herramientas y respuestas de modelos como datos. Valida entradas, neutraliza controles de terminal al mostrarlas y conserva la evidencia original.
- Usa datos sintéticos o anonimizados en las pruebas. No incluyas secretos ni datos reales de terceros en commits, ejemplos o relevos.
- Respeta los permisos entre proyectos y el aislamiento solicitado. Si no puede aplicarse, cancela esa operación. Los casos sensibles se mantienen fuera de la nube. El manual y las funciones independientes de IA deben seguir disponibles sin proveedor.

## Verificación

Ejecuta desde la raíz las comprobaciones pertinentes. Estos comandos siguen el README del proyecto.

```bash
./bin/urb about
bash tests/run.sh logs
bash tests/run.sh
git diff --check
```

- `logs` es un ejemplo de filtro por nombre de fichero. Usa el filtro de la pieza modificada y ejecuta la suite completa antes de integrar. Comprueba que se han ejecutado pruebas.
- Para Bash, ejecuta `bash -n` por archivo modificado y ShellCheck sobre los scripts afectados. Para otros lenguajes, usa las comprobaciones del módulo.
- Prueba el caso normal, un error relevante y una regresión. Al corregir un fallo, intenta reproducirlo antes del cambio y añade una prueba que lo detecte.
- Distingue la copia del repositorio (`./bin/urb about`) de la instalada (`urb about`). Separa los resultados de WSL, Kali y otros entornos. Si falta una dependencia, indica qué queda sin verificar y el comando para repetir la prueba.
- Valida en local (WSL) y en Kali. No añadas pruebas en GitHub Actions. El workflow `pages.yml` solo publica la web.

## Git, documentación y relevo

- Trabaja en una rama por pieza. Revisa el diff y prepara solo los archivos de la tarea. No descartes cambios ajenos, reescribas historial ni publiques sin autorización.
- Haz commits coherentes y revisables. Escribe en español con el formato `tipo(ámbito): resumen`. Explica el problema, la decisión y las comprobaciones reales cuando el cambio lo requiera.
- Ejemplo de título: `fix(blue): distinguir eventos sin revisar de tráfico legítimo`.
- Para cambios visibles, actualiza en la misma entrega la ayuda, el manual y `site/` según corresponda. Documenta solo comportamiento comprobado.
- Las entregas intermedias siguen la serie 1.X. Al preparar una versión, usa `URB_VERSION` como fuente única y actualiza el diario. Reserva la 2.0 para completar el alcance acordado. Crea etiquetas solo cuando se solicite una entrega.
- `DIARIO.md` guarda el historial y el estado de cada funcionalidad (código, tests, instalado y probado en vivo). `docs/RELEVO.md` recoge solo el estado actual y el siguiente paso. No dupliques contenido entre ambos.
- Al cerrar una sesión de implementación, crea o actualiza `docs/RELEVO.md` siguiendo la plantilla de la especificación. Incluye la base 1.0 en el primer relevo. Deja rama, revisión, cambios, pruebas, límites y siguiente paso. Distingue la asistencia de IA de la revisión realizada por el autor.
- Responde en español de España. Resume el resultado, las pruebas ejecutadas y lo pendiente. Si solo se pidió una revisión, ordena los hallazgos por impacto e indica archivo y línea.
