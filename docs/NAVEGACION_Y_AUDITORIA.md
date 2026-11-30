# Navegación de cinco módulos y auditoría de riesgo

Implementación del 27 de noviembre de 2026 para la entrega del 2 de diciembre. Rama `codex/navegacion-cinco-modulos`. La versión anterior queda conservada en `codex/correccion-importador-xlsx-v3`, commit `1aa52ce`. No se publica en GitHub.

## Dónde está cada función

- **Resumen** integra el dashboard V3 y los indicadores mensuales. Presenta registros estudiante-año, identificadores únicos, niveles de riesgo, distribución por grado y bimestre, origen de las alertas altas y alertas recientes priorizadas por riesgo. Los indicadores mensuales anteriores siguen en un desplegable del mismo Resumen, con su fuente institucional diferenciada. No hay formulario manual de notas/asistencia en el dashboard.
- **Importar SIAGIE** contiene importación, detección de contexto, validación, previsualización, confirmación, RF y reglas. La importación anterior por áreas sigue en un desplegable secundario, conservando su historial, gráficos y reportes.
- **Estudiantes** permite abrir el perfil, consultar competencias, asistencia e historial bimestral, comparar RF con reglas y registrar acciones. Se muestran nombres únicamente si existe un vínculo exacto entre código institucional y matrícula de la misma sección/año autorizados. Un código académico sin vínculo institucional sigue seudonimizado; no se intenta asociar por nombre o DNI.
- **Alertas** muestra resultados altos y medios, con motivos, origen y fecha, acceso al perfil y acción de seguimiento. Los bajos siguen accesibles en Estudiantes y filtros. La clasificación RF, la alerta pedagógica y el nivel final permanecen diferenciados.
- **Seguimiento** reúne acciones SIAGIE, intervenciones anteriores, reforzamiento, convivencia y contactos anteriores como tipos de seguimiento dentro del mismo módulo. Se conservan los servicios, programas, inscripciones, materiales, incidencias, derivaciones e historiales existentes. Las notas nuevas sobre alertas se guardan en una bitácora V3 asociada al registro concreto; una nota de reforzamiento no sustituye la inscripción al taller, que se gestiona en el tipo Reforzamiento.

**Administración** conserva docentes, secciones, usuarios, configuración escolar, registro institucional, historial de cargas y gestión institucional para administradores. Los docentes mantienen Registro institucional en **Configuración**, con sus permisos anteriores. **Herramientas → Evaluación manual** conserva el formulario pedagógico independiente, sin presentarlo como inferencia V3. Reportes sigue disponible desde las pantallas correspondientes.

El menú principal tiene exactamente cinco botones, en una fila cuando hay espacio, y se adapta al ancho disponible. Los controles nativos permiten Tab/Enter/Espacio; los menús secundarios también cierran con Escape. Un único desplegable de detalles técnicos contiene las limitaciones experimentales por pantalla. El CSV de evaluación incluye una columna explícita de limitaciones, sin nombres personales.

Se retiró una limpieza automática heredada que solicitaba borrar estudiantes al montar la interfaz docente. Abrir un módulo no modifica datos académicos ni elimina registros; las acciones sobre datos requieren usar sus controles explícitos. Se mantienen la fecha de último acceso y la auditoría de consultas. La comprobación de navegador rechaza cualquier petición DELETE durante la navegación.

## Importación automática y ZIP

El XLSX mantiene el contrato documentado en `IMPORTADOR_V3.md`. No se exige seleccionar grado antes de cargar. Año, grado y bimestre se leen de los datos; la sección se resuelve sólo entre las autorizadas para el usuario. Los encabezados opcionales `seccion`, `nivel_educativo` y `turno` ayudan a desambiguar y se usan únicamente como contexto institucional; no entran en la matriz del bosque.

Si hay una única sección compatible, se reconoce automáticamente. Si hay varias o ninguna, la previsualización explica el problema por fila y bloquea la confirmación. Se puede completar el contexto del archivo o usar «Resolver sección o importar sólo una sección». No se elige una sección por suposición ni se crean matrículas de forma implícita.

Un ZIP compatible contiene de 1 a 20 XLSX V3, también en carpetas internas. No se extraen al sistema de archivos ni se ejecuta contenido. Se validan todos los libros y los duplicados entre ellos, con límites de 10 MB de entrada, 50 MB expandidos y 5000 registros en conjunto. Otros paquetes ZIP reciben un mensaje de incompatibilidad. La confirmación vuelve a comprobar permisos y conserva la transacción e idempotencia por institución/identificador/año/bimestre.

## Separación de datos ficticios

Las consultas y reportes V3 usan por defecto `tipo_datos=institucional`. La opción alternativa es `demostracion`; no existe una consulta combinada. El selector «Datos mostrados» mantiene ambos grupos separados en todas las vistas V3 y en su bitácora. Un archivo con filas de ambos grupos se rechaza y debe dividirse. Al previsualizar un ejemplo ficticio, la interfaz cambia explícitamente a Modo demostración.

En la base local había seis filas ficticias marcadas, además de los 64 registros sin marca de demostración. Se preservan las 70 filas y sus historiales. El dashboard institucional deja de sumar las seis ficticias; no se eliminan ni reclasifican registros reales o etiquetas de desenlace.

## Auditoría de las 38 alertas altas

La lectura de la base actual, sin modificarla, da **64 registros estudiante-año y 60 identificadores únicos**, correspondientes a 2023 (22), 2024 (23) y 2025 (19). Todos corresponden a B1. El identificador repetido en años diferentes cuenta en cada año. Un identificador único tampoco prueba identidad civil entre códigos distintos.

La distribución final institucional es **38 ALTO, 1 MEDIO y 25 BAJO**. Las 38 altas se desglosan en grupos mutuamente excluyentes:

- **20 sólo Random Forest**: RF clasifica ALERTA y las reglas quedan en BAJO.
- **8 sólo reglas**: las reglas generan ALTO y RF clasifica CONTINUIDAD.
- **10 ambos**: RF clasifica ALERTA y las reglas generan MEDIO o ALTO. En este grupo hay nueve reglas ALTO y una MEDIO.

Por tanto, RF tiene **30 clasificaciones positivas**; no son 38 positivos del bosque. Las reglas por sí mismas dan ALTO en 17 registros, nueve de los cuales ya pertenecen al grupo con RF positivo. Los seis casos ficticios, separados, dan dos altos, dos medios y dos bajos; no son nuevas métricas de evaluación.

Los criterios vigentes permanecen intactos: RF ≥ 0,40 da ALTO final; reglas con competencias C / observadas ≥ 25% y, simultáneamente, inasistencias ≥ 20% de días o al menos cinco faltas consecutivas dan ALTO; una sola condición da MEDIO. «Ambos» indica RF positivo y alguna alerta pedagógica, no necesariamente dos clasificaciones ALTO. La recomprobación detectó **cero discrepancias** entre los criterios y los resultados guardados. No se recalibró, reentrenó ni cambió el artefacto, sus métricas o las etiquetas reales.

El resultado agregado, sin identificadores ni nombres, está en `auditoria_riesgo_2026-11-27.json`. Se reproduce con:

```powershell
& .venv/Scripts/python.exe scripts/audit_risk_distribution.py --database backend-sidecar/private/demo-entrega/demo.db --output docs/auditoria_riesgo_2026-11-27.json
```

## Persistencia y verificación

El esquema 8 agrega `siagie_v3_followups` a las 29 tablas previas. La tabla no altera las predicciones ni sus historiales. Las acciones requieren sesión, registro visible y sección autorizada; un usuario sin acceso no puede leer ni registrar una intervención sobre ese código. Las asociaciones con identidades institucionales se calculan para el usuario autorizado y no se insertan como predictores o nombres en reportes académicos.

Antes de actualizar el programa local se conserva una copia privada de la base en `backend-sidecar/private/backups/navegacion-cinco-modulos-2026-11-27/`. Se comparan las huellas de todas las tablas anteriores, excluyendo únicamente el registro de versión del esquema. Las pruebas usan otra base, bajo `tmp/`; no insertan acciones en la base institucional.

Pruebas automatizadas: suite de Python, compilación Vite y `scripts/smoke_unified_v3.mjs` con base desechable. El navegador comprueba cinco módulos, teclado, una fila en escritorio, móvil sin desbordamiento, XLSX/ZIP sin elegir grado, previsualización, RF real, reimportación idéntica, alertas, perfil, intervención persistente y acceso docente. El flujo anterior por áreas conserva su prueba de B1/B2, gráficos y PDF. Se bloquea la red externa durante los flujos; la inferencia usa el artefacto local. No se presenta esta comprobación como una nueva desconexión física de adaptadores.

El servidor de pruebas puede conservar su archivo SQLite con `TEST_FIXTURE_DIR` para verificar un reinicio real; `VERIFY_RESTART=1` compara exactamente fechas, puntuaciones, historial y acciones. Las evidencias y capturas ficticias quedan en `tmp/ui-v3/`, excluido de Git.
