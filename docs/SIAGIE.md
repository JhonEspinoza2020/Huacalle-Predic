# Detección temprana de deserción escolar — SIAGIE

Implementación en la aplicación React/Tauri y el sidecar Flask existentes. La nueva pestaña **Detección SIAGIE** está disponible para administración, dirección y docentes. No instala alumnos de demostración. Los archivos escolares y los artefactos de investigación permanecen locales y privados.

## Instalación y ejecución

Entorno comprobado: Python 3.12.7, numpy 1.26.4, pandas 2.2.3, scikit-learn 1.5.2, joblib 1.4.2, Node 24.14.0. Se actualizaron las versiones anteriores pandas 2.1.1 / sklearn 1.3.1 para Python 3.12. No se deserializa el piloto creado con sklearn 1.8.0.

Desde la raíz del repositorio, en PowerShell:

```powershell
py -3.12 -m venv .venv
& .venv/Scripts/python.exe -m pip install -r backend-sidecar/requirements.lock.txt
npm.cmd ci
```

Si ya existe una base institucional, respáldela junto con el directorio privado antes de iniciar la nueva versión. La migración 6 agrega cuatro tablas sin eliminar las anteriores. `PREDICTEDU_DB_PATH` permite seleccionar una base local absoluta; la ruta predeterminada sigue siendo `backend-sidecar/database/colegio.db`.

Una instalación vacía requiere cuentas y secciones reales. Ya no se crean docentes o contraseñas de demostración al arrancar. El siguiente comando solicita la contraseña sin mostrarla ni incluirla en el historial de comandos; sustituya los valores por los de la institución:

```powershell
& .venv/Scripts/python.exe backend-sidecar/provision_siagie.py --usuario USUARIO_INSTITUCIONAL --nombre 'NOMBRE INSTITUCIONAL' --anio 2026 --grado 1 --seccion A --rol director
```

Repita para los años/grados/secciones que correspondan. Para un tutor use `--rol docente --nivel secundaria` y su cuenta real. Una cuenta existente conserva su contraseña y su rol. Una sección existente conserva su tutor; su reasignación requiere administración institucional de la base. No mezcle primaria/secundaria o turnos con idéntico año/grado/sección en una importación: el sistema rechaza esa ambigüedad.

```powershell
$env:PREDICTEDU_AUTH='1'
$env:SIAGIE_INSTITUTION='32857'
& .venv/Scripts/python.exe backend-sidecar/app.py
```

En otra terminal: `npm.cmd run dev`. Inicie sesión con la cuenta institucional y abra **Detección SIAGIE**. El botón anterior de subir SIAGIE también abre esta pestaña. El frontend continúa usando `http://127.0.0.1:5000` y `downloadBlob`, compatible con el mecanismo de descarga Tauri existente.

`SIAGIE_INSTITUTION` identifica la única institución de esta base; configure el código modular real si la columna del archivo usa ese identificador. No se acepta una institución elegida libremente por el navegador. Para varias instituciones se necesitan instalaciones y bases separadas; el esquema actual de usuarios no contiene membresías multiinstitución.

`SIAGIE_PRIVATE_DIR` selecciona el directorio de originales; por defecto `backend-sidecar/private/siagie`. Restrinja este directorio y la base mediante permisos del sistema a la cuenta institucional. La clave de sesiones se genera aleatoriamente y se conserva en `backend-sidecar/private/session.key`, salvo que se configure `PREDICTEDU_SECRET_KEY`. No use `PREDICTEDU_AUTH=0` en operación: existe únicamente para pruebas.

## Procedimiento de importación

1. Seleccione un archivo real de hasta 10 MB. Puede elegir contexto manual de año, grado, sección y periodo si no está en las columnas. Cuando el archivo declara un contexto diferente, se rechaza la discrepancia.
2. Pulse **Revisar archivo**. Todavía no se guardan estudiantes ni calificaciones. Se muestra cada registro, notas, identificadores, errores, faltantes y periodos reconocidos.
3. Contraste con el documento original. Puede corregir código, DNI, nombre y las dos áreas principales desde la vista previa, justificando el cambio. Para otras áreas o contexto erróneo, corrija el archivo estructurado y vuelva a revisarlo. Nunca asocie por semejanza de nombre.
4. Pulse **Confirmar, guardar y evaluar**. Todos los registros deben superar la validación; no hay guardado parcial silencioso. El servidor vuelve a comprobar permisos, matrícula e identidad en una transacción.
5. Consulte la lista por prioridad, filtre y abra el detalle individual. Se muestran periodos disponibles, escalas por separado, indicadores, intervenciones existentes y versiones. Las intervenciones se registran mediante el módulo ya existente.
6. Exporte Excel o PDF con los mismos filtros y permisos. Los reportes contienen información personal: compártalos únicamente por canales institucionales autorizados.

CSV: UTF-8 recomendado; también se admite CP1252. Separador coma, punto y coma o tabulador. Encabezados reconocidos: `codigo` / `codigo_estudiante` / `codigo_siagie`, `dni`, `nombre` / `apellidos_y_nombres`, `anio`, `grado`, `seccion`, `periodo` / `bimestre`, `matematica`, `comunicacion`, `situacion`, `asistencia`. DNI y códigos deben almacenarse como texto para conservar ceros iniciales. Debe existir una columna de identificación y al menos un área principal. No se completan notas ausentes.

Otras áreas reconocidas: `ciencia_tecnologia`, `ciencias_sociales`, `personal_social`, `arte_cultura`, `educacion_fisica`, `ingles`, `educacion_religiosa`, `desarrollo_personal`, `educacion_trabajo`. Columnas desconocidas permanecen en el original privado; no se reinterpretan automáticamente como calificaciones.

Periodos: 1, 2, 3, 4, FINAL; también I–IV, nombres de bimestres y evaluación final/anual. Notas: AD/A/B/C o números de 0 a 20, preservando la escala en cada celda. Una nota numérica 3 no se convierte en A. Los códigos PRO, PG, PER, RR, PE, T y R se conservan literalmente como situación original. Su significado particular debe verificarse con la leyenda del acta; no se usan como notas ni se interpretan como etiqueta automática de abandono. Un traslado T no se usa como positivo del entrenamiento.

Excel: una sola hoja visible/hoja XLS, hasta 5000 filas; los XLSX con macros, fórmulas o expansión superior a 50 MB se rechazan. Los XLS usan xlrd y valores registrados en el libro. PDF: hasta 100 páginas, texto extraíble, una tabla con cuadrícula y encabezado identificable repetido en cada página, columnas consistentes e identificador por fila. No hay OCR ni inferencia por posición a través de páginas sin encabezado. Un acta escaneada, una tabla de competencias con encabezados múltiples o una estructura ambigua requiere revisión y exportación a Excel/CSV. **El paquete no contiene los PDF oficiales originales para certificar sus variantes de diseño**. La lectura PDF se comprobó con fixtures tabulares multipágina, no con todas las plantillas SIAGIE.

## Historial y trazabilidad

La clave académica es institución + estudiante institucional + año + periodo. Importar B2 no reemplaza B1; FINAL es un periodo diferente. Se usa el código y/o DNI existente; si ambos apuntan a personas diferentes o el nombre contradice la identificación se bloquea. Los docentes solo importan su sección asignada. Un estudiante existente sin matrícula autorizada en ese año requiere conciliación por dirección.

Confirmar dos veces la misma revisión no duplica nada. Un nuevo archivo con los mismos valores devuelve `sin_cambios`; una modificación requiere justificación y genera una revisión que conserva el valor anterior. Los originales se guardan con UUID, extensión y SHA-256; los nombres de archivo no se registran porque pueden contener datos personales.

Tablas nuevas: `siagie_imports` (origen y revisión), `siagie_records` (estado vigente), `siagie_revisions` (versiones), `siagie_audit` (actor, acción, referencia y fecha). Se conservan los estudiantes y matrículas existentes. Las notas nuevas no se copian a la tabla heredada `evaluaciones`, que exige asistencia y participación aun cuando no estén documentadas; el nuevo módulo consulta su propio historial completo.

## Indicadores pedagógicos

Las reglas en `risk_engine.evaluar_seguimiento` no son un diagnóstico ni una probabilidad de abandono. Sus umbrales son criterios de seguimiento propuestos y requieren aprobación pedagógica institucional. `app.config['SIAGIE_RULES']` permite modificar los valores definidos en `FOLLOWUP_RULES`.

- Dificultad observada: C literal o nota numérica menor de 11. Se evalúan por separado, sin promediar escalas.
- Persistencia: dificultad en el área en el periodo actual y el último anterior disponible del mismo año.
- Descenso: al menos un nivel literal o tres puntos numéricos frente al periodo anterior; se compara únicamente la misma escala.
- Asistencia menor de 80%, solamente cuando el archivo contiene un porcentaje real.
- Atención prioritaria: dos áreas con dificultad o al menos tres indicadores acumulados. Seguimiento: algún indicador. Sin alertas detectadas: notas principales completas y ningún indicador. Incompleto: falta un área principal y no hay otro indicador.

Un registro incompleto puede además requerir atención; por eso el resumen incluye una cuenta independiente de registros incompletos. Los gráficos separan cada año y escala, y no representan valores ausentes como cero. Sin filtro de periodo se toma el último disponible de cada estudiante/año antes de filtrar atención. Nunca se compara B1 con el cierre anual futuro.

## API y compatibilidad

Los endpoints nuevos conservan la autenticación por Bearer del proyecto:

- `GET /api/siagie/opciones`: secciones autorizadas y estado ML.
- `POST /api/siagie/preview`: multipart `file`, contexto opcional; devuelve revisión sin guardar notas.
- `POST /api/siagie/<id>/confirm`: JSON `correcciones` por índice de fila y `justificacion`; revisión de propietario y permisos actuales.
- `GET /api/siagie/resultados`: filtros `anio`, `grado`, `seccion`, `periodo`, `nivel_atencion`, `estado_evaluacion`.
- `GET /api/siagie/estudiantes/<id>`: historial, recomendaciones, versiones e intervenciones autorizadas.
- `GET /api/siagie/reportes/xlsx` y `/pdf`: exportación autenticada y auditada con los mismos filtros.

Los roles lectura y desconocidos no acceden al módulo. Respuestas personales con `Cache-Control: no-store, private`. No hay endpoint público para descargar originales. Las fórmulas procedentes de nombres en exportaciones Excel se neutralizan. Ningún dato escolar se transmite a servicios externos.

`/api/predict` conserva la ruta y los campos principales. Sin modelo válido devuelve indicadores pedagógicos con `probabilidad_ml`, `probabilidad_alto` y `confidence` nulos; conserva la evaluación manual y las alertas sin insertar una falsa predicción estadística. La interfaz muestra la naturaleza pedagógica. La carga masiva heredada `/api/upload_siagie` permanece para compatibilidad con modelos compatibles; sin modelo indica usar el flujo nuevo. Los botones de carga de ambas interfaces ya conducen al flujo revisable nuevo. Los reportes e indicadores heredados siguen usando sus tablas previas y no atribuyen probabilidades ML a las notas nuevas.

## Entrenamiento histórico real

Los tres ZIP requeridos están presentes y extraídos en `../private-data/`, fuera del repositorio Huacalle-Predic. Se revisaron como evidencia, sin ejecutar automáticamente sus scripts de integración. Los datos no se instalan como alumnos operativos.

```powershell
& .venv/Scripts/python.exe backend-sidecar/ml_models/train_model.py `
 --datos '../private-data/Huacalle_Predic_Integracion_DATOS_REALES/datos_privados/08_historial_etiquetado_SEUDONIMIZADO.csv' `
 --vinculos '../private-data/Huacalle_Predic_Dataset_Etapa2_2020_Actualizado/06_vinculacion_2020_ACTUALIZADA.csv' `
 --salida '../private-data/experimento_verificable' --test-year 2023
```

El pipeline filtra positivos con origen `DIRECTOR_CONFIRMADO_Y_FILA_ACTA_IDENTIFICADA` y verifica estudiante/año/grado/fila contra el archivo de vinculaciones. Negativos requieren continuidad final documentada. Excluye agregados pendientes de revisión, casos sin etiqueta, traslados y 5.º como grado terminal. No usa nombres, DNI, identificadores, año, fuentes ni etiquetas como variables. Entrena exclusivamente con años anteriores al corte y evalúa el año de corte. El mismo estudiante puede tener un registro anterior en entrenamiento: se informa el solapamiento; nunca se usa una observación futura para evaluar una anterior. Es una evaluación longitudinal, no una evaluación de generalización a estudiantes completamente nuevos.

Las variables son conteos de notas literales, cantidad/promedio numérico, grado y situación final, disponibles al cierre anual. No sirven para inferencia B1–B4. La imputación se aprende dentro de cada pipeline solo con entrenamiento. Se comparan RF y `DummyClassifier(strategy='prior')`, semilla 42; el modelo guardado corresponde al corte evaluado, sin reentrenamiento oculto con la prueba. Los metadatos incluyen hashes de entradas/modelo, versiones, variables, conteos, métricas y limitaciones.

Resultados ejecutados con el paquete adjunto:

- 308 registros de entrada; 138 elegibles de 1.º–4.º: 4 positivos explícitos y 134 negativos documentados. 170 excluidos.
- Entrenamiento hasta 2022: 92 registros, 4 positivos y 88 negativos.
- Prueba 2023: 46 negativos, ningún positivo individual verificable bajo la política estricta.
- RF y referencia: matriz [[46,0],[0,0]], orden de clases [0,1]. Precisión 0 según convención `zero_division=0`; recall, F1 y PR-AUC no estimables, representados como null. No se interpreta este resultado como eficacia para detectar abandono.
- 22 estudiantes tienen observaciones anteriores en entrenamiento y observación en prueba.

El piloto adjunto reportaba 145 registros y 11 positivos de 1.º–4.º, pero siete positivos provenían de correspondencias de cohorte **a revisar**. Su prueba 2023 reportaba 4 falsos negativos, recall 0 y PR-AUC 0.0816. Se conserva esta limitación histórica; el experimento estricto no reetiqueta las correspondencias pendientes para reproducir esas cifras.

Los 30 abandonos están confirmados institucionalmente en forma agregada. Hay ocho vinculaciones individuales explícitas de 2020 en todos los grados, de las cuales cuatro son de 1.º–4.º. No se asigna identidad a los otros confirmados. El resultado privado está en `../private-data/experimento_verificable/experimental.json`; el artefacto experimental no se carga en la aplicación ni se publica.

Para habilitar predicción operativa faltan: vincular individualmente las confirmaciones pendientes con evidencia y resolver discrepancias; documentar resultados posteriores de continuidad/abandono sin confundir matrícula con cierre; disponer de bimestres históricos etiquetados para un horizonte temprano; construir una prueba temporal con ambas clases y tamaño suficiente; definir y aprobar umbrales/costos de errores, calibración y validación independiente/prospectiva. No basta cambiar una bandera ni entrenar más árboles. La nueva API mantiene ML deshabilitado hasta que se integre una versión aprobada para el horizonte y sus características. `siagie/inference.py` ya bloquea artefactos sin aprobación, hash, versión sklearn y esquema compatibles antes de deserializar; solo admite artefactos locales confiables.

## Verificación

```powershell
& .venv/Scripts/python.exe -m pytest -q --tb=short
& .venv/Scripts/python.exe -m pip check
npm.cmd run build
```

Todas las pruebas, incluidas las heredadas, usan bases temporales. Los datos ficticios existen solo como fixtures. `tests/test_siagie_workflow.py` comprueba revisión/confirmación, notas y escalas, periodos, faltantes, duplicados, identidad, historial, reglas, permisos, exportación, PDF multipágina y bloqueo ML. Las pruebas heredadas de carga del pickle y cantidad de tablas se actualizaron al nuevo contrato seguro.

Prueba de navegador opcional: arranque `tests/serve_ui_fixture.py --test-fixtures`, Vite con `--host 127.0.0.1 --port 5179 --strictPort`, e instale Playwright en un entorno de pruebas. Ejecute `node scripts/smoke_siagie.mjs`. `PLAYWRIGHT_MODULE` y `PLAYWRIGHT_CHANNEL` permiten utilizar Playwright y Edge ya instalados. Usa exclusivamente una base desechable con fixtures, importa B1/B2, abre los gráficos y exporta PDF; sus capturas quedan en `tmp/ui/` ignorado. No lo ejecute contra una base institucional.

No se ha ejecutado una compilación nativa Tauri ni se han validado todos los formatos de actas oficiales: se requieren los originales para esas pruebas de aceptación. Los límites y rechazos de PDF son deliberados para preservar asociaciones correctas.

Resultados de verificación del 23 de noviembre de 2026: **106 pruebas aprobadas** en la suite completa, compilación React correcta y `pip check` sin incompatibilidades. Hay un aviso de deprecación de ReportLab en Python 3.12. La prueba de navegador con Edge pasó importación B1/B2, detalle, dos gráficos, descarga PDF y comprobación de ausencia de desbordamiento horizontal a 390 px, sin errores de JavaScript. Se revisaron visualmente las capturas y un reporte de dos páginas con nombres extensos y encabezados repetidos. Los fixtures no se conservan en la base de operación. `npm ci` notificó ocho avisos de vulnerabilidades de dependencias del proyecto (dos bajos, uno moderado, cinco altos); su actualización integral queda pendiente antes de distribuir una versión de producción.

## Archivos y responsabilidades

- `backend-sidecar/siagie/parser.py`: lectura conservadora, normalización y validación de escalas/contexto.
- `backend-sidecar/siagie/store.py`: identidad, permisos por sección, transacciones, idempotencia, historial y auditoría.
- `backend-sidecar/siagie/routes.py`: revisión, confirmación, resultados, detalle y reportes autenticados.
- `backend-sidecar/siagie/reports.py`: Excel y PDF privados, fórmulas neutralizadas y tablas multipágina.
- `backend-sidecar/siagie/inference.py`: comprobaciones de aprobación, compatibilidad y hash antes de cargar modelos.
- `backend-sidecar/ml_models/train_historical.py` y `train_model.py`: experimento real reproducible, con evidencia individual y referencia.
- `backend-sidecar/risk_engine.py`: indicadores de seguimiento independientes de las probabilidades ML.
- `backend-sidecar/database/db_setup.py`: migración 6 y ruta configurable; `app.py`: registro del módulo y compatibilidad manual sin ML.
- `backend-sidecar/auth_tokens.py`: secreto de sesión local aleatorio; `provision_siagie.py`: cuentas/secciones sin datos de demostración.
- `src/SiagiePanel.jsx`, `src/siagie.css`, `src/AdminApp.jsx`, `src/DocenteApp.jsx`: flujo conectado, validación revisable, filtros, detalle y evolución.
- `vite.config.js`: excluye base, originales, secretos y fixtures del servidor de archivos de desarrollo y de su observador de cambios.
- `tests/test_siagie_workflow.py`, pruebas heredadas actualizadas y `tests/conftest.py`: regresiones y aislamiento de cada base de prueba.
- `tests/serve_ui_fixture.py`, `scripts/smoke_siagie.mjs`: verificación de navegador desechable; `.gitignore` y eliminación de bytecode previamente versionado: protección de artefactos locales.
- `backend-sidecar/requirements.txt`, `requirements.lock.txt`, `README.md` y esta guía: dependencias, instalación, contrato y límites.
