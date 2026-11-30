# Huacalle-Predic — Documentación completa

**Versión documentada:** aplicación funcional de demostración académica, 28 de noviembre de 2026.  
**Código de referencia:** rama `codex/demo-academica-120`, revisión `6d5e1d5`.  
**Institución de referencia:** I.E.I. N.° 32857, Huacalle.  
**Entrega prevista:** demostración del curso, 1 y 2 de diciembre de 2026.

Este documento reúne el manual de usuario, la operación local, el contrato de importación, la arquitectura, los modelos, las métricas, la persistencia, la API, las pruebas y las limitaciones. Describe el código y las evidencias disponibles en esta revisión. No modifica modelos, umbrales, etiquetas ni registros. Las cifras son fotografías de conjuntos y evaluaciones identificados; pueden cambiar los contadores operativos cuando se incorporen nuevos datos.

Las denominaciones históricas PredictEdu, PredictHuacalle y Edge-PRIDE aparecen en carpetas, variables y metadatos. Se refieren al mismo proyecto y a etapas anteriores de su implementación. Los documentos antiguos conservan valor como antecedentes, pero sus pantallas y resultados no deben atribuirse automáticamente a esta versión.

## Contenido

1. [Propósito y alcance](#1-propósito-y-alcance)
2. [Inicio rápido y acceso](#2-inicio-rápido-y-acceso)
3. [Manual de usuario](#3-manual-de-usuario)
4. [Datos e identidades](#4-datos-e-identidades)
5. [Contrato del importador V3](#5-contrato-del-importador-v3)
6. [Modelos y motor de alertas](#6-modelos-y-motor-de-alertas)
7. [Evaluación y auditoría de resultados](#7-evaluación-y-auditoría-de-resultados)
8. [Arquitectura y organización del código](#8-arquitectura-y-organización-del-código)
9. [Instalación y configuración](#9-instalación-y-configuración)
10. [Persistencia, historial y respaldo](#10-persistencia-historial-y-respaldo)
11. [Autenticación, permisos y privacidad](#11-autenticación-permisos-y-privacidad)
12. [Uso de la API](#12-uso-de-la-api)
13. [Pruebas y evidencia disponible](#13-pruebas-y-evidencia-disponible)
14. [Diagnóstico de problemas](#14-diagnóstico-de-problemas)
15. [Guion de demostración académica](#15-guion-de-demostración-académica)
16. [Mantenimiento y límites de la entrega](#16-mantenimiento-y-límites-de-la-entrega)
17. [Fuentes y glosario](#17-fuentes-y-glosario)
18. [Anexo A: catálogo de rutas](#anexo-a-catálogo-de-rutas)
19. [Anexo B: esquema SQLite](#anexo-b-esquema-sqlite)

## 1. Propósito y alcance

Huacalle-Predic permite revisar datos escolares, identificar situaciones que requieren atención y registrar el seguimiento de los estudiantes. Integra importación de archivos compatibles con el registro bimestral, inferencia local con Random Forest y reglas pedagógicas explicables.

El resultado es una **alerta para revisión y acompañamiento**, no una constatación de deserción ni una decisión automática sobre el estudiante. El personal autorizado interpreta el resultado junto con sus evidencias y registra las acciones realizadas.

La versión actual permite:

- Importar, validar y previsualizar XLSX, CSV o ZIP compatibles antes de confirmar su incorporación.
- Detectar el contexto escolar cuando el archivo y las secciones autorizadas permiten identificarlo sin ambigüedad.
- Ejecutar Random Forest localmente y mostrar separadamente su clasificación, puntuación y las reglas pedagógicas.
- Consultar estudiantes, asistencia, competencias, historial, alertas y seguimiento.
- Registrar y editar acciones conservando sus versiones anteriores.
- Descargar plantillas y reportes desde las pantallas correspondientes.
- Mantener separados los conjuntos institucionales y los de demostración.
- Trabajar sin servicios externos durante el flujo principal, con las dependencias y los modelos ya instalados.

El conjunto de 120 estudiantes es **sintético**. Su evaluación sirve para una demostración académica de clasificación supervisada; no constituye validación institucional, temporal, causal ni clínica. Esta entrega tampoco equivale a la sustentación oficial de una tesis.

## 2. Inicio rápido y acceso

### 2.1 Equipo ya preparado

Abra PowerShell en la carpeta raíz `Huacalle-Predic` y ejecute:

```powershell
& ./scripts/start_course.ps1
```

Después abra [Huacalle-Predic local](http://127.0.0.1:1420/). La API se ejecuta en `http://127.0.0.1:5000`.

Para reiniciar los servicios de esta entrega:

```powershell
& ./scripts/start_course.ps1 -Restart
```

El script utiliza la base privada `backend-sidecar/private/demo-entrega/demo.db`, activa la autenticación y arranca los procesos con ventanas ocultas. Comprueba la existencia de `dist/index.html`. Con `-Restart`, verifica la línea de ejecución del proceso antes de detener un servicio en los puertos esperados. Sin esa opción, omite los puertos que ya estén ocupados; si muestran otra aplicación, revise el conflicto antes de continuar.

### 2.2 Cuenta local

La cuenta preparada para la demostración se identifica como `demo_huacalle`. La contraseña se administra localmente y **no se publica en este documento**. El archivo privado `backend-sidecar/private/demo-entrega/acceso-demo.txt` contiene los datos de acceso de esta instalación; no debe incorporarse al repositorio ni enviarse junto con documentación pública.

El inicio normal no crea usuarios ni carga estudiantes de prueba. Si una instalación nueva no contiene una cuenta, utilice el procedimiento explícito de provisionamiento de la sección 9.

### 2.3 Selección del conjunto

Use **Demostración** para el curso y **Institucional** para consultar los registros anteriores autorizados. El frontend recuerda la selección de la sesión; la API V3 usa `institucional` cuando no recibe `tipo_datos`.

No cambie de conjunto para intentar sobrescribir un identificador existente. El importador rechaza el cruce entre registros institucionales y ficticios para un mismo identificador y año.

## 3. Manual de usuario

### 3.1 Navegación actual y funciones reorganizadas

El menú principal contiene cinco entradas: **Inicio**, **Importar datos**, **Estudiantes**, **Alertas** y **Seguimiento**. En pantallas amplias se presenta en una fila; en tamaños pequeños se adapta. Los controles nativos permiten navegación mediante Tab, Shift+Tab y activación con teclado. La navegación principal expone su elemento actual mediante `aria-current`.

La reorganización mantiene las funciones anteriores:

- **Resumen e Indicadores:** la síntesis actual está en Inicio. Los indicadores históricos conservan su pantalla en Herramientas → Indicadores anteriores.
- **Detección SIAGIE:** pasa a Importar datos. El adaptador anterior por áreas queda como opción secundaria.
- **Seguimiento manual, Intervenciones, Reforzamiento y Convivencia:** se reúnen en Seguimiento. Los programas y registros anteriores están en su panel desplegable de historial.
- **Registro institucional:** queda en Configuración o Administración, según el perfil.
- **Evaluación manual:** queda en Herramientas e identifica el método utilizado. No debe presentarse como Random Forest V3.
- **Reportes:** se descargan desde las pantallas que producen o consultan los datos.

### 3.2 Inicio

Muestra primero el total de estudiantes únicos y su distribución por riesgo alto, medio y bajo, las alertas recientes priorizadas y el acceso a la importación. No contiene el formulario de evaluación manual.

El conteo de estudiantes únicos conserva el último resultado disponible de cada identificador dentro del ámbito consultado. Los registros estudiante-año se contabilizan por separado. Cuando las unidades difieren, la interfaz muestra la aclaración correspondiente. Un código presente en dos años representa un estudiante único y dos registros estudiante-año.

Los resultados están sujetos al conjunto seleccionado, los permisos y los filtros. Una sección que no está asignada al docente no debe aparecer como si no tuviera estudiantes: queda fuera de su ámbito de consulta.

### 3.3 Importar datos

1. Descargue **Plantilla Excel** o **Excel del curso · 120 estudiantes**, o prepare un archivo con el contrato de la sección 5.
2. Seleccione el XLSX, CSV o ZIP y pulse **Previsualizar**.
3. Revise año, grado, sección, bimestre, cantidad de registros y errores por fila. La tabla permite ampliar la vista inicial para revisar todas las filas.
4. Si existe ambigüedad, complete sección/nivel/turno en el archivo o utilice la sección de destino de las opciones de importación.
5. Corrija los errores en el archivo original y vuelva a previsualizar. La confirmación se deshabilita mientras haya errores de validación.
6. Pulse **Confirmar importación**. Se revalidan permisos y datos, se ejecuta el modelo aplicable y se guardan los resultados de forma transaccional.
7. Use **Ver estudiantes** para revisar las alertas y registrar seguimiento.

No se exige escoger previamente un grado cuando el contexto del archivo se resuelve de forma única entre las secciones autorizadas. La selección avanzada no permite saltarse permisos ni contradicciones de año o grado.

Reconfirmar un lote ya confirmado no lo duplica. Reimportar las mismas variables tampoco crea nuevas versiones innecesarias de los resultados. Si cambia un registro existente, se exige una justificación y se conserva el historial anterior.

### 3.4 Estudiantes y perfil

Permite buscar por nombre o código y filtrar por grado y riesgo. La lista muestra contexto escolar, nivel final, asistencia y conteos de competencias.

Al abrir un perfil se consultan los periodos disponibles, gráficos cuando existen datos, motivos y seguimiento. **Detalles del análisis** permite ver versión del modelo, puntuación, umbral, clasificación RF, reglas y origen de la alerta. Para el conjunto del curso también indica si el estudiante pertenece a entrenamiento o a evaluación.

Los nombres institucionales se muestran únicamente cuando existe una vinculación exacta mediante código institucional y matrícula autorizada. No se vinculan por similitud de nombre ni por una coincidencia informal de DNI. Si no existe esa relación, se conserva el identificador seudonimizado. Los nombres ficticios del curso provienen de la hoja de identidades del Excel original.

### 3.5 Alertas

Centraliza el riesgo, motivo principal, origen, fecha y estado de atención. Los casos altos aparecen primero. La vista prioritaria muestra altos y medios; el nivel bajo sigue disponible mediante filtros o desde Estudiantes.

El origen diferencia **Random Forest**, **reglas pedagógicas**, **ambos** o **sin alerta**. Una alerta alta no significa necesariamente que Random Forest haya clasificado el caso como positivo.

Pulse **Atender** para abrir el caso y registrar una acción. Visualizar una alerta no crea una intervención ni la marca automáticamente como realizada.

### 3.6 Seguimiento

Las acciones actuales se organizan en cuatro tipos:

- `intervencion`: intervención o acompañamiento educativo.
- `contacto`: contacto con la familia o responsable.
- `reforzamiento`: acción de apoyo académico.
- `convivencia`: acción relacionada con convivencia escolar.

Cada acción contiene estudiante/periodo, tipo, responsable, fecha, observación y estado. La observación admite de 3 a 2000 caracteres; el responsable, de 1 a 150. La fecha se valida en formato ISO `AAAA-MM-DD`.

Los estados son `registrado`, `pendiente`, `en_curso`, `realizado` y `cancelado`. `sin_atender` es el estado derivado de un registro que todavía no tiene acciones; no es un estado editable de una acción.

Use **Ver / editar** para actualizar. Se envía la versión leída; si otra edición la cambió, la API responde 409 y debe recargar antes de guardar. La versión anterior conserva nota, responsable, fecha, estado y autor de la modificación. No se borran historiales para corregir una observación.

El panel de programas e historial anterior conserva intervenciones, cursos, inscripciones, sesiones, materiales, derivaciones e incidencias de los módulos heredados. La simplificación del menú no fusionó destructivamente sus tablas.

### 3.7 Funciones secundarias y reportes

Configuración/Administración permite consultar la información institucional habilitada para el perfil. Herramientas reúne la evaluación manual, los detalles técnicos y los indicadores anteriores.

El reporte V3 es CSV UTF-8 con BOM, seudonimizado e incluye versión, puntuación, umbral, reglas, origen y limitaciones. Puede contener varios periodos del mismo estudiante: su número de filas no equivale necesariamente al contador del Inicio. El adaptador anterior tiene sus propios reportes, incluido PDF; no confunda esos formatos con la exportación V3.

Las limitaciones del modelo se agrupan en los detalles técnicos y se mantienen en los reportes de evaluación/exportación. Los datos exportados siguen requiriendo el mismo cuidado que los consultados en pantalla.

## 4. Datos e identidades

### 4.1 Conjunto sintético del curso

Los originales integrados son:

- `backend-sidecar/resources/demo120/Dataset_Simulado_120.xlsx`.
- `backend-sidecar/resources/demo120/Dataset_Simulado_120.csv`.
- `backend-sidecar/resources/demo120/dataset.json`, metadatos y correspondencia de identidades del conjunto conocido.

El XLSX contiene `Registro_Estudiantes`, `Identidades_DEMO`, `Referencias_Tesis` y `LEEME`. La hoja de registros aporta 120 códigos únicos `DEMO_001` a `DEMO_120`, año 2026, primer bimestre, 24 estudiantes por cada grado de secundaria del 1 al 5. Hay 80 etiquetas 0 y 40 etiquetas 1. La sección A se obtiene de las identidades del conjunto.

`Identidades_DEMO` contiene `id_estudiante`, `nombres_apellidos_ficticios`, `grado`, `seccion`, `anio` y `modo_demostracion`. Los nombres se tomaron de esa hoja; no se inventaron durante la integración. Por ejemplo, las tildes de «Lucía Renata Quispe Sánchez» forman parte del original Unicode.

Cuando se aporta esa hoja, se exige un identificador no vacío y sin duplicados, nombre de 1 a 200 caracteres, marca ficticia SI/SÍ/TRUE/1 y correspondencia de año/grado con cada registro. Una identidad ficticia no puede vincularse a una fila institucional. Si se aporta un conjunto de identidades, debe cubrir los estudiantes del archivo; no se completa con nombres inventados.

El CSV no contiene los nombres. Para el conjunto conocido se recuperan desde sus metadatos complementarios, después de comprobar la huella de códigos y variables. Esto no implica que cualquier CSV arbitrario pueda reconstruir nombres ausentes ni que cualquier hoja de identidades sea una fuente institucional autorizada.

### 4.2 Etiquetas y variables excluidas

Las columnas `desercion_posterior`, `mes_desercion`, `reincorporacion_posterior`, `estado_verificacion` y las referencias agregadas no se pasan al worker de inferencia. Los nombres y códigos tampoco son predictores.

Las etiquetas del Excel se conservan como fuente de evaluación del entrenador sintético. Los meses de deserción están vacíos, incluso en positivos; por ello el conjunto no acredita un desenlace observado después del corte bimestral.

`Referencias_Tesis` contiene un escenario explicativo. El entrenador no lo lee para entrenar ni utiliza sus cifras como predicciones.

### 4.3 Separación de conjuntos y unidades

Cada fila importada representa un estudiante, año y bimestre. La persistencia incorpora además institución y sección autorizada. El resultado resumido conserva el último bimestre por identificador y año.

La demostración del curso se identifica por huella de conjunto. Sus 120 estudiantes se muestran sin sumar los seis ejemplos ficticios de la etapa anterior. Estos siguen almacenados y pueden consultarse con `tipo_datos=demostracion&conjunto=anteriores`.

Las importaciones mixtas institucionales/ficticias se rechazan. También se rechaza un ZIP que mezcla conjuntos destinados a modelos distintos. `modo_demostracion=SI` por sí solo no convierte un archivo arbitrario en el conjunto conocido del curso.

## 5. Contrato del importador V3

### 5.1 Contenedores y límites

- **XLSX:** libro sin contraseña, máximo 10 MiB de entrada y 50 MiB de contenido expandido. Selecciona `Registro_Estudiantes` si existe; de lo contrario, la hoja activa.
- **CSV:** UTF-8, admite BOM y detecta delimitador coma, punto y coma o tabulación. Rechaza codificación inválida, encabezados duplicados y filas con número de columnas incorrecto.
- **ZIP:** entre 1 y 20 libros XLSX, sin otros tipos de archivo; se omiten entradas de directorio y metadatos `__MACOSX/`. Entrada máxima 10 MiB; cada libro máximo 10 MiB; límites de 50 MiB tanto para los miembros como para la suma del contenido interno expandido de los libros.
- **Filas:** máximo 5000 por importación ZIP y límite de 5000 posiciones de datos por libro/CSV. Las filas vacías se omiten, pero siguen ocupando posiciones; no se debe utilizar una hoja con miles de filas formateadas como datos residuales.

El ZIP se procesa en memoria, sin extraer rutas al sistema de archivos. Se rechazan archivos cifrados. Las fórmulas no se ejecutan para calcular los predictores.

### 5.2 Encabezados y columnas

La fila 1 debe contener encabezados exactos; se eliminan espacios externos, pero no se traducen ni se ignoran diferencias de mayúsculas. `competencias_AD` es distinto de `competencias_ad`.

Encabezados obligatorios del contrato bimestral ordinario:

```text
id_estudiante,anio,grado,bimestre,faltas_bimestre,
faltas_consecutivas_max,dias_clase_registrados,tardanzas_acumuladas,
competencias_AD,competencias_A,competencias_B,competencias_C,
repitio_anio_anterior
```

`faltas_acumuladas` es una columna admitida y un predictor del modelo, aunque su encabezado no es obligatorio: puede derivarse sólo cuando existe una secuencia completa y consistente desde B1 hasta el periodo correspondiente.

Metadatos opcionales: `modo_demostracion`, `seccion`, `nivel_educativo`, `turno` y `escala`. El lector XLSX admite además `notas_vigesimales`, una ruta provisional que reemplaza los cuatro conteos de competencias y deshabilita RF V3 al tratarse de una escala nueva no validada. El lector CSV mantiene el contrato de conteos; no ofrece esa sustitución.

En esa ruta provisional las notas se separan con punto y coma. Los intervalos predeterminados son 0–10 → C, 11–14 → B, 15–17 → A y 18–20 → AD, con notas enteras de 0 a 20. Se conservan nota original, escala y versión de normalización. Son rangos de implementación provisionales, no una declaración de equivalencia oficial para todas las evaluaciones. La configuración interna `SIAGIE_V3_RANGES` puede aportar intervalos; `SIAGIE_V3_RULES` puede aportar reglas para evaluación/pruebas. Esta entrega no modifica esos parámetros ni los ofrece como controles docentes para ajustar resultados.

Las columnas de desenlace pueden estar en el original académico, pero quedan fuera de la lista permitida para el registro de inferencia. Una columna con datos y sin encabezado causa rechazo estructural del XLSX.

### 5.3 Tipos y validaciones por fila

- `id_estudiante`: requerido, convertido a texto, máximo 100 caracteres. No es un predictor.
- `anio`: entero entre 2000 y 2100.
- `grado`: entero entre 1 y 5 para V3.
- `bimestre`: entero entre 1 y 4. La inferencia V3 original está limitada a B1.
- `repitio_anio_anterior`: entero 0 o 1, requerido.
- Faltas, días, tardanzas y competencias: enteros finitos no negativos. Se admiten celdas numéricas y textos interpretables como enteros; no se admiten fracciones, infinitos ni fórmulas como sustituto del valor.
- `dias_clase_registrados=0` produce error. Un denominador faltante no se convierte en cero.
- Las faltas del bimestre no pueden superar los días registrados; las consecutivas no pueden superar las faltas del bimestre.
- Las acumuladas no pueden ser inferiores a las del bimestre ni contradecir la suma de una secuencia completa disponible.
- No se admite duplicar identificador/año/bimestre dentro de la importación.
- `modo_demostracion`: admite SI/SÍ/1/TRUE y NO/0/FALSE, sin distinción de mayúsculas; vacío representa institucional.

Un encabezado obligatorio puede existir con una celda vacía. Los campos estructurales obligatorios generan errores; la falta de predictores de asistencia o competencias puede producir **INFORMACIÓN INSUFICIENTE**, sin inventar valores ni ejecutar RF. «Sin errores de fila» no equivale siempre a «datos suficientes para inferencia».

Las competencias son **conteos por categoría AD/A/B/C**, no nombres de áreas ni códigos ordinales. No coloque una nota literal como «A» dentro de un campo que exige una cantidad.

### 5.4 Resolución del contexto y permisos

Se buscan secciones autorizadas con el año y grado del registro. Cuando el archivo aporta sección, nivel educativo o turno, se utilizan para restringir las candidatas. Si queda exactamente una, se asigna automáticamente.

Si no existe candidata, hay varias o la sección no está autorizada, la previsualización muestra un error. El servidor comprueba de nuevo la autorización al confirmar. Un identificador ya asociado a otra sección en el mismo contexto requiere conciliación; no se traslada silenciosamente.

### 5.5 Error de «Excel corrupto»: causa y corrección

El rechazo investigado no demostraba corrupción del Excel. En lectura `read_only`, un XLSX válido puede omitir el metadato opcional de dimensiones y producir `max_row=None`. La comparación anterior con el límite de filas provocaba una excepción de tipos, que terminaba etiquetada genéricamente como «Excel corrupto o no interpretable».

El lector actual ejecuta `reset_dimensions()`, recorre las filas reales y controla los límites durante la iteración. Así no depende de dimensiones opcionales o inexactas. Los errores de contrato se informan por separado con hoja, fila y columnas faltantes cuando corresponde.

Los códigos actuales permiten distinguir:

- `XLSX_INVALID_CONTAINER`: el contenedor no es un XLSX legible o tiene extensión incorrecta/cifrado/daño.
- `XLSX_DAMAGED_XML`: contenido XML dañado o incompleto.
- `XLSX_READER_ERROR`: fallo del lector; el mensaje evita afirmar corrupción sin evidencia.
- `XLSX_READER_UNAVAILABLE`: dependencia del lector no instalada; respuesta 503.
- `XLSX_MISSING_COLUMNS`, `XLSX_DUPLICATE_HEADERS`, `XLSX_UNNAMED_COLUMN` y `XLSX_SCHEMA_MISMATCH`: libro legible con estructura incompatible.
- `XLSX_NO_RECORDS`: encabezados válidos sin filas de datos.
- `XLSX_SIZE_LIMIT`, `XLSX_EXPANSION_LIMIT` y `XLSX_ROW_LIMIT`: límites de recursos.

La mayoría de estos errores responde 400. Los errores CSV/ZIP también proporcionan mensajes específicos, aunque no todos usan un campo `codigo` equivalente.

### 5.6 Plantillas y compatibilidad anterior

Se mantienen `backend-sidecar/resources/v3/Plantilla_Importacion_V3.xlsx` y `Demostracion_Ficticia_V3.xlsx`, además del Excel del curso. Las descargas están protegidas por autenticación y permisos.

El adaptador anterior por áreas tiene un contrato distinto: admite CSV y formatos tabulares Excel/PDF reconocidos, normaliza notas y conserva su trazabilidad. El PDF requiere tablas extraíbles; no implementa OCR ni garantiza todos los formatos oficiales de SIAGIE. Sus resultados pedagógicos no deben identificarse como inferencias de V3.

## 6. Modelos y motor de alertas

### 6.1 Once predictores, en orden

```text
grado
faltas_bimestre
faltas_acumuladas
faltas_consecutivas_max
dias_clase_registrados
tardanzas_acumuladas
competencias_AD
competencias_A
competencias_B
competencias_C
repitio_anio_anterior
```

Los workers reciben únicamente la matriz numérica con estas columnas. Los identificadores se usan fuera del modelo para particiones, historial y presentación.

### 6.2 Random Forest V3 institucional

- Versión visible: `V3-B1`.
- Artefacto: `backend-sidecar/private/v3/model.joblib`; manifiesto adyacente `model.json`.
- Umbral: **0,40**, conservado.
- Corte experimental: **primer bimestre**.
- SHA-256 conservado: `a9894e383a32dde05d1443a2cd33d889beca2b6b0eb535dbf29a30262fdec16a`.
- Ejecución: subproceso Python del entorno `.venv-v3`, con verificación de huella y contrato.

La versión académica actual no reentrena ni sustituye este modelo. Si se importa B2–B4, una escala no validada o información insuficiente, se informa por qué RF no está disponible; las reglas pueden seguir produciendo el resultado que corresponda. Un fallo de disponibilidad del modelo original también queda visible en `rf.motivo`; no se simula una puntuación.

La evaluación original mencionada en el reporte utiliza sólo seis registros de 2025, un positivo y cuatro falsos positivos. Ese tamaño no acredita validez operativa general. Las métricas históricas más extensas de otros experimentos pertenecen a sus propios datos y protocolos.

### 6.3 Modelo sintético independiente

La demostración conocida de 120 casos utiliza `RF-DEMO-120-B1`, ubicado en `backend-sidecar/private/demo120/model.joblib`. No reemplaza el artefacto institucional.

Parámetros: `RandomForestClassifier`, 300 árboles, profundidad máxima 5, mínimo 3 observaciones por hoja, `class_weight='balanced_subsample'`, `random_state=20261128`, `n_jobs=1`. Umbral fijo **0,50**, establecido antes de la evaluación.

El entrenador lee exclusivamente `Registro_Estudiantes` del Excel suministrado. Divide por identificador en 90 casos de entrenamiento y 30 reservados, con estratificación de etiquetas. No comparte identificadores entre particiones, no incorpora columnas futuras y no ajusta el modelo para reproducir el escenario de tesis.

SHA-256 del artefacto documentado: `f0200e1e18decf93d71f7cabd552f41abd918f4763430548df40305435b4bf87`.

El manifiesto conserva parámetros, versión, huella del original y listas de entrenamiento/evaluación. Las puntuaciones se validan como números finitos entre 0 y 1. No se declaran probabilidades calibradas.

### 6.4 Reglas pedagógicas compartidas

La versión `seguimiento-bimestral-v1` utiliza:

```text
rendimiento_bajo = competencias_C / total_competencias >= 0.25
inasistencia_prolongada = faltas_bimestre / dias_clase_registrados >= 0.20
                         o faltas_consecutivas_max >= 5

ambas condiciones: ALTO
una condición: MEDIO
ninguna condición: BAJO
datos necesarios ausentes: INFORMACIÓN INSUFICIENTE
```

La clasificación RF positiva promueve el nivel final a ALTO. Una alerta pedagógica no cambia el valor de `rf.clasificacion` ni se registra como si hubiera sido predicha por el modelo.

Los orígenes son mutuamente excluyentes:

- `modelo`: RF positivo y reglas BAJO.
- `reglas`: RF no positivo/no disponible y reglas MEDIO o ALTO.
- `ambos`: RF positivo y reglas MEDIO o ALTO.
- `ninguno`: sin alerta de los anteriores.

En particular, `ambos` no exige que las reglas sean ALTO; basta con que sean MEDIO. Para contar alertas altas por origen primero se filtra `nivel_final=ALTO`.

### 6.5 Evaluación manual y motores heredados

La evaluación manual usa un flujo distinto de cuatro variables de asistencia/notas/participación. La API devuelve `metodo='indicadores_pedagogicos'` cuando el modelo heredado está deshabilitado. Si una instalación carga ese artefacto legado, informa `ml_legacy`; tampoco se convierte en V3. El adaptador por áreas tiene su propio motor pedagógico.

No compare ni agregue sus puntuaciones como si provinieran del mismo modelo, corte o escala.

## 7. Evaluación y auditoría de resultados

### 7.1 Evaluación reservada del modelo del curso

Sobre **30 estudiantes sintéticos reservados**, el resultado registrado es:

- Verdaderos positivos (TP): **7**.
- Verdaderos negativos (TN): **19**.
- Falsos positivos (FP): **1**.
- Falsos negativos (FN): **3**.
- Recall: **70,00 %**; precisión: **87,50 %**; F1: **77,78 %**.
- Matriz con filas reales 0/1 y columnas predichas 0/1: `[[19, 1], [3, 7]]`.

Las fórmulas son `recall=TP/(TP+FN)`, `precision=TP/(TP+FP)` y `F1=2*precision*recall/(precision+recall)`. Un falso negativo tiene etiqueta positiva y clasificación negativa; un falso positivo, etiqueta negativa y clasificación positiva.

El panel muestra predicciones de los 120 casos, incluidos los 90 utilizados para entrenar. Las métricas anteriores corresponden exclusivamente a la reserva de 30. No se utilizan métricas de entrenamiento como evidencia de generalización.

### 7.2 Distribución operativa de los 120

La inferencia produce **37 clasificaciones RF ALERTA** y **83 CONTINUIDAD**. Al combinar reglas, el resultado final es **66 altos, 34 medios y 20 bajos**. De los 66 altos, **37 proceden de ambos**, **29 sólo de reglas** y **0 sólo de RF**.

Estas cantidades describen el estado del conjunto completo. No son una matriz de confusión ni una estimación de precisión del sistema híbrido.

### 7.3 Auditoría institucional anterior: 64 registros y 38 altos

La auditoría del 27 de noviembre identificó **64 registros estudiante-año y 60 identificadores únicos**, distribuidos en 22 registros de 2023, 23 de 2024 y 19 de 2025. Los niveles finales fueron **38 altos, 1 medio y 25 bajos**.

Los 38 altos se explican por **20 sólo de Random Forest**, **8 sólo de reglas** y **10 de ambos**. Por tanto, hay 30 positivos RF y 38 alertas finales altas. La auditoría no encontró discrepancias con los criterios vigentes ni modificó umbrales para reducir visualmente el número de alertas.

Esta cifra histórica de 38 altos corresponde a registros estudiante-año. No debe rotularse como 38 estudiantes únicos sin deduplicar el resultado correspondiente.

### 7.4 Compatibilidad del V3 original con el Excel nuevo

Aplicado al conjunto sintético completo de 120 casos, el V3 original produjo TP=37, TN=28, FP=52 y FN=3: recall 92,50 %, precisión 41,57 % y F1 57,36 %. Generó 89 positivos RF y 93 altos finales al incorporar reglas.

Este resultado motivó disponer de un modelo sintético separado. No es una comparación controlada con la evaluación de 30 casos del modelo nuevo: cambian el protocolo y el tamaño del conjunto evaluado.

### 7.5 Escenario de tesis

El escenario ficticio de referencia contiene TP=34, TN=72, FP=8, FN=6, recall 85 %, precisión 80,95 %, F1 82,93 % y distribución bajo/medio/alto 54/42/24. Se muestra identificado como escenario de tesis y no sustituye los resultados calculados del programa.

### 7.6 Integridad de fuentes

- SHA-256 del Excel original integrado: `7cf70ba7393d310c027b3fdeee0cdfaa071768a41a804c244df0b347415ce082`.
- SHA-256 del CSV: `25d85f57253752384a3612978bf6da24cb058d3d0ba8002afbee3b4d055d584c`.
- Huella canónica de identificadores y variables del conjunto: `3741eba83122103e570765cb87a4bd14290c0e30abd0f9b733d56d2783b22191`.

La evidencia de entrega registra igualdad de variables y etiquetas entre CSV y XLSX, conservación binaria del XLSX, preservación de registros anteriores y conservación del artefacto institucional.

## 8. Arquitectura y organización del código

### 8.1 Flujo de ejecución

```mermaid
flowchart TD
    U[Docente o administrador] --> UI[React: cinco módulos]
    UI -->|HTTP local y token| API[Flask: autenticación y permisos]
    API --> IMP[Lector y validador XLSX / CSV / ZIP]
    IMP --> PRE[Previsualización privada]
    PRE --> CON[Confirmación transaccional]
    CON --> RF[Worker RF en entorno aislado]
    CON --> REG[Reglas pedagógicas]
    RF --> RES[Resultado con origen y versión]
    REG --> RES
    RES --> DB[(SQLite local)]
    DB --> UI
    UI --> SEG[Seguimiento e historial]
    SEG --> API
```

El frontend compilado y la API son procesos locales separados. El subproceso de inferencia evita mezclar entornos de scikit-learn incompatibles. Los workers bloquean sockets; no consultan APIs externas para predecir.

La interfaz Tauri 2 y su estructura Rust permanecen en el repositorio. La entrega actual verificada funciona mediante navegador y servidor local de archivos compilados; no se generó ni se verificó un instalador EXE de esta revisión.

### 8.2 Componentes principales

- `src/App.jsx`: sesión y selección de aplicación por perfil.
- `src/WorkspaceNav.jsx`: navegación principal y acceso al seguimiento histórico.
- `src/DocenteApp.jsx`, `src/AdminApp.jsx`: espacio de trabajo y funciones según perfil.
- `src/V3Panel.jsx`: Inicio, importación V3, estudiantes, alertas y detalles técnicos.
- `src/FollowupPanel.jsx`: conjunto seleccionado, formulario y edición de acciones.
- `src/SiagiePanel.jsx`: integración de importación y adaptador anterior.
- `src/apiClient.js`: URL de API, token y peticiones autenticadas.
- `src/academic.css`, `src/workspace.css`, `src/siagie.css`: presentación y adaptación.
- `backend-sidecar/app.py`: arranque Flask, autenticación global y API heredada.
- `backend-sidecar/auth_guard.py`, `auth_tokens.py`, `security_headers.py`: sesión, permisos y cabeceras.
- `backend-sidecar/siagie/v3.py`: lector XLSX, validación, reglas e inferencia del V3 original.
- `backend-sidecar/siagie/v3_import.py`: CSV/ZIP, resolución de secciones y controles de conjuntos.
- `backend-sidecar/siagie/v3_routes.py`: previsualización, confirmación, resultados, seguimiento y exportación V3.
- `backend-sidecar/siagie/demo120.py`, `demo120_worker.py`, `demo_metadata.py`: modelo y cohorte sintéticos conocidos.
- `backend-sidecar/siagie/v3_worker.py`: inferencia aislada del modelo original.
- `backend-sidecar/siagie/followup_store.py`: validación, migración y presentación de notas.
- `backend-sidecar/siagie/parser.py`, `store.py`, `routes.py`, `reports.py`: adaptador anterior por áreas.
- `backend-sidecar/database/`: migraciones, repositorios, matrícula, convivencia, reforzamiento e indicadores.
- `scripts/`: preparación, entrenamiento sintético, arranque, auditorías y pruebas de navegador.
- `tests/`: pruebas unitarias, de API, persistencia, permisos, importación y regresión.
- `docs/`: antecedentes, contratos, resultados y evidencias.
- `src-tauri/`: configuración y soporte de ejecución de escritorio.

## 9. Instalación y configuración

### 9.1 Dependencias y entornos

La instalación local usa Windows, Python 3.12 y Node.js. Las versiones exactas de paquetes se reproducen desde los archivos de bloqueo. El frontend utiliza React 19, Vite 7, Tailwind 4 y las dependencias de Tauri 2.

Se mantienen dos entornos Python:

- `.venv`: Flask, SQLite mediante Python, pandas, openpyxl, reportes y pruebas; `requirements.lock.txt` fija scikit-learn 1.5.2 para dependencias históricas.
- `.venv-v3`: inferencia V3 y entrenamiento/inferencia del modelo sintético, con scikit-learn 1.8.0; se instala desde `requirements-v3.lock.txt`.

No cargue el artefacto de scikit-learn 1.8.0 en el entorno principal 1.5.2. Los archivos joblib son ejecutables serializados: deben proceder de una fuente local confiable; no se cargan modelos suministrados por usuarios desde el importador escolar.

Para desarrollo nativo con Tauri se necesita además el entorno Rust y las herramientas de compilación y WebView de Windows correspondientes. No son necesarias para abrir la entrega web local ya preparada.

### 9.2 Instalación desde un checkout nuevo

Ejecute desde la raíz del proyecto, con Python y Node disponibles:

```powershell
py -3.12 -m venv .venv
& .venv/Scripts/python.exe -m pip install -r backend-sidecar/requirements.lock.txt
py -3.12 -m venv .venv-v3
& .venv-v3/Scripts/python.exe -m pip install -r backend-sidecar/requirements-v3.lock.txt
npm.cmd ci
```

La instalación inicial necesita acceso a los paquetes o un repositorio local de dependencias. La capacidad offline documentada corresponde a la operación con el entorno ya instalado.

El repositorio no distribuye automáticamente bases privadas, contraseñas ni modelos privados. Para restaurar una instalación completa se requieren los artefactos autorizados o reproducir la preparación del modelo sintético.

### 9.3 Provisionamiento explícito de una cuenta

Seleccione primero la base a utilizar:

```powershell
$env:PREDICTEDU_DB_PATH=Join-Path (Get-Location) 'backend-sidecar/private/demo-entrega/demo.db'
$env:PREDICTEDU_AUTH='1'
& .venv/Scripts/python.exe backend-sidecar/provision_siagie.py --usuario mi_usuario --nombre 'Responsable local' --anio 2026 --grado 1 --seccion A --rol director
```

El comando solicita y confirma una contraseña de al menos 12 caracteres. Crea/verifica cuenta y sección, sin añadir estudiantes. Si el usuario ya existe, no modifica implícitamente su contraseña ni rol. El acceso de una cuenta ya existente y el provisionamiento nuevo aplican validaciones diferentes; no suponga que volver a ejecutar este comando restablece la contraseña.

El script admite roles `director` y `docente`. No es una herramienta general de creación de administradores.

### 9.4 Preparación del modelo y del curso

Para entrenar el modelo sintético independiente y compilar el frontend:

```powershell
& .venv-v3/Scripts/python.exe scripts/train_demo120.py --source backend-sidecar/resources/demo120/Dataset_Simulado_120.xlsx
$env:VITE_API_BASE='http://127.0.0.1:5000'
npm.cmd run build
```

Con una cuenta director/admin ya existente y su archivo de acceso privado preparado:

```powershell
& .venv/Scripts/python.exe scripts/prepare_academic_demo.py --database backend-sidecar/private/demo-entrega/demo.db --credentials backend-sidecar/private/demo-entrega/acceso-demo.txt --import
& ./scripts/start_course.ps1 -Restart
```

El archivo de acceso es texto UTF-8 privado con líneas `Usuario: ...` y `Contraseña: ...`. La preparación utiliza esa cuenta, crea únicamente el contexto faltante de los cinco grados de 2026 e importa mediante el flujo autenticado. Conserva los registros anteriores y realiza un respaldo previo cuando corresponde. No crea nombres ni etiquetas alternativos y no activa automáticamente otro año escolar existente.

### 9.5 Instalación del V3 institucional autorizado

El script siguiente instala el artefacto existente de un paquete local autorizado; no entrena:

```powershell
& .venv/Scripts/python.exe scripts/install_v3.py 'C:/ruta/al/paquete_v3_autorizado.zip'
```

El ZIP debe contener `modelo_random_forest_v3_B1.joblib` y `resumen.json`, con los predictores y el umbral 0,40 esperados. El script escribe en `backend-sidecar/private/v3/`: úselo sólo para una instalación nueva o una reinstalación deliberada, con respaldo del artefacto actual. No es necesario ejecutarlo para iniciar la aplicación ya preparada.

### 9.6 Arranque manual y desarrollo

Alternativa al script, en dos terminales distintas:

```powershell
# Terminal de API
$env:PREDICTEDU_DB_PATH=Join-Path (Get-Location) 'backend-sidecar/private/demo-entrega/demo.db'
$env:PREDICTEDU_AUTH='1'
& .venv/Scripts/python.exe backend-sidecar/app.py
```

```powershell
# Terminal de interfaz compilada
node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 1420 --strictPort
```

Para editar el frontend puede utilizar `npm.cmd run dev`; Vite tiene configurado el puerto 1420 con `strictPort`. `npm.cmd run tauri dev` y `npm.cmd run tauri build` son entradas de desarrollo/empaquetado nativo, no evidencia de que exista un instalador validado para esta entrega.

### 9.7 Variables de entorno

- `PREDICTEDU_DB_PATH`: ruta de la base SQLite. Sin ella se utiliza `backend-sidecar/database/colegio.db`.
- `PREDICTEDU_AUTH`: autenticación activa por defecto. El valor `0` está destinado a pruebas aisladas; el arranque del curso establece `1`.
- `PREDICTEDU_SECRET_KEY`: secreto de firma alternativo; si no existe, se utiliza el archivo privado persistente `backend-sidecar/private/session.key`.
- `SIAGIE_INSTITUTION`: código institucional de la instalación; valor predeterminado `32857`, nunca tomado del cliente.
- `SIAGIE_PRIVATE_DIR`: ubicación privada de archivos originales importados; por defecto `backend-sidecar/private/siagie`.
- `SIAGIE_V3_PYTHON`: ejecutable Python del worker; por defecto `.venv-v3/Scripts/python.exe`.
- `SIAGIE_V3_MODEL`: ruta del modelo V3 institucional y su manifiesto adyacente.
- `HUACALLE_DEMO_MODEL`: ruta alternativa del modelo sintético y su manifiesto.
- `VITE_API_BASE`: URL de API incorporada al compilar el frontend; cambiarla requiere recompilar.
- `TAURI_DEV_HOST`: configuración de host/HMR de Vite para desarrollo Tauri.
- `TEST_PORT`, `TEST_FIXTURE_DIR`: puerto y carpeta de la fixture de pruebas; se utiliza una base separada bajo `tmp`.
- `PLAYWRIGHT_MODULE`: ruta del módulo disponible para los scripts de prueba de interfaz. `PLAYWRIGHT_CHANNEL` se utiliza en el flujo por áreas; el flujo académico selecciona `msedge` explícitamente en su código.
- `VERIFY_COURSE_RESTART`, `VERIFY_RESTART`: habilitan verificaciones de reinicio en los flujos de prueba correspondientes.

No coloque valores secretos en variables `VITE_*`: se incorporan al JavaScript entregado al navegador.

### 9.8 Registros de ejecución

El arranque del curso escribe `tmp/course-backend.log`, `tmp/course-backend-error.log`, `tmp/course-ui.log` y `tmp/course-ui-error.log`. Revise los errores de ambos procesos si la interfaz carga pero no puede iniciar sesión o consultar resultados. Los archivos `tmp` no constituyen el respaldo de datos.

## 10. Persistencia, historial y respaldo

### 10.1 Base local y migraciones

La base de la entrega usa **versión de esquema 9**. La aplicación inicia con `init_database(seed=False)`: crea/migra la estructura, sin sembrar estudiantes ficticios de forma implícita. Los generadores de fixtures deben utilizar una base independiente.

Las conexiones del repositorio habilitan `PRAGMA foreign_keys=ON`, confirman al finalizar correctamente y revierten ante excepciones. Los flujos de confirmación/edición V3 usan transacciones `BEGIN IMMEDIATE` para controlar escrituras concurrentes.

El anexo B contiene las tablas, campos, claves, restricciones e índices reales de la base preparada, extraídos sin exportar filas ni información personal.

### 10.2 Tablas del flujo SIAGIE

- `siagie_imports`: propietario, institución, huella de original, extensión, contexto, filas de revisión, estado y fechas del lote.
- `siagie_records` y `siagie_revisions`: resultados y revisiones del adaptador anterior por áreas.
- `siagie_audit`: trazabilidad de acciones, actor, referencia y fecha.
- `siagie_v3_records`: institución, seudónimo, año, bimestre, sección, resultado JSON, historial e importación de origen. La identidad compuesta institución/seudónimo/año/bimestre evita duplicados.
- `siagie_v3_followups`: acción, responsable, fecha, estado, nota, versión e historial vinculados al registro V3.

Los registros académicos heredados permanecen en tablas de estudiantes, matrículas, evaluaciones, alertas, intervenciones, reforzamiento y convivencia. No se eliminaron para simplificar la navegación.

### 10.3 Correcciones y conservación

Cambiar un registro importado requiere justificación y añade su versión al historial. Cambiar una acción conserva la versión previa y usa control de concurrencia. Las reimportaciones idénticas mantienen el resultado sin duplicar su historial de análisis.

Para notas antiguas con codificación recuperable, se corrige la representación en pantalla y se conserva el texto original accesible como `nota_original`. Los caracteres ya perdidos no se inventan. Los textos nuevos se serializan y recuperan como Unicode.

La interfaz ya no ejecuta una eliminación automática de estudiantes inválidos al montarse. Existen endpoints heredados de limpieza, sujetos a sus controles de autorización; no forman parte del arranque ni del procedimiento de demostración.

### 10.4 Copias de seguridad

Respaldos privados de referencia de la preparación: `backend-sidecar/private/backups/curso-2026-11-28/antes.db` y sus comprobaciones de preservación. No reemplazan una política de copias periódicas de la institución.

Para una copia SQLite coherente utilice la API de respaldo, no una copia aislada del archivo principal mientras haya escrituras. Ejemplo Python ejecutado con el entorno local, desde la raíz:

```python
from datetime import datetime
from pathlib import Path
import sqlite3

source = Path('backend-sidecar/private/demo-entrega/demo.db').resolve()
destination = source.parent / ('respaldo-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.db')
if not source.is_file() or destination.exists():
    raise RuntimeError('Revise las rutas antes de respaldar')
with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as origin:
    with sqlite3.connect(destination) as target:
        origin.backup(target)
print(destination)
```

Conserve además modelos y manifiestos privados, originales importados y, cuando sea necesario mantener las sesiones, la clave local. Restrinja el acceso a las copias. Para restaurar, detenga la aplicación, preserve la base actual, restaure una copia verificada y compruebe esquema, permisos, registros e historial antes de reanudar. No restaure una fixture sobre una base institucional.

## 11. Autenticación, permisos y privacidad

### 11.1 Sesión

El login devuelve un token firmado con `itsdangerous.URLSafeTimedSerializer`, con vigencia de **12 horas**. No es un JWT estándar. El cliente envía `Authorization: Bearer <token>`; el backend también acepta `X-Auth-Token`.

Las contraseñas se verifican mediante sus hashes. El secreto local persiste entre reinicios; reemplazarlo invalida las sesiones firmadas con el anterior. En cada solicitud se consulta el usuario activo en la base. El frontend guarda el token y datos de sesión en `localStorage`; cerrar sesión los elimina del navegador, sin equivaler a una revocación central de todo token ya emitido.

Las rutas públicas son `GET /api/status`, `POST /api/auth/login` y `POST /api/auth/recuperar`. Las restantes rutas `/api/` requieren autenticación; los controles adicionales dependen del endpoint y del recurso.

### 11.2 Roles y alcance

- **Administrador:** acceso administrativo y excepción explícita de `require_roles` para las operaciones permitidas por ese decorador.
- **Director:** operaciones SIAGIE y consulta institucional de las secciones disponibles.
- **Docente:** operaciones sobre las secciones de las que es tutor, verificadas en el servidor.

La visibilidad de nombres no depende sólo de ocultarlos en la interfaz: el backend limita la relación con identidades y secciones. La instalación usa una institución configurada por servidor; no implementa selección libre de instituciones desde el cliente.

El catálogo del anexo A identifica decoradores explícitos de rol. En endpoints heredados sin decorador adicional, existen comprobaciones internas de matrícula, tutoría o administración según la operación; no debe deducirse su autorización sólo por el nombre de la ruta.

### 11.3 Privacidad y controles presentes

- Seudónimos y once variables numéricas para Machine Learning.
- Separación de conjuntos reales y ficticios.
- Originales en directorio privado y nombres internos UUID, con huella SHA-256.
- Cabeceras `nosniff`, `DENY`, política de referencia y restricción de cámara/micrófono/geolocalización.
- Respuestas SIAGIE con `Cache-Control: no-store, private`.
- Exportación CSV V3 que neutraliza prefijos de fórmulas en campos de texto.
- Restricciones de lectura de Vite sobre backend, archivos privados, secretos y temporales.
- Historial de importaciones y modificaciones autorizadas.

Estos controles no acreditan una certificación ISO ni una auditoría integral de seguridad. SQLite no aporta cifrado de archivos en reposo en esta implementación. La API tiene CORS habilitado y la configuración Tauri conserva `csp: null`; una publicación en red requiere revisar su configuración, transporte, protección del equipo y acceso a los archivos privados. El despliegue verificado es local.

### 11.4 RENIEC y recuperación de contraseña

**No existe integración con una API de RENIEC.** La búsqueda por DNI consulta la base SQLite local y valida el formato; no comprueba identidad ante un registro oficial. No existen claves o tokens RENIEC necesarios para operar esta versión.

La ruta pública de recuperación devuelve un acuse con estado pendiente y un mensaje de futuro envío SMS. No implementa envío de SMS, entrega real de códigos ni restablecimiento automático. La recuperación efectiva requiere administración local autorizada. El botón no debe presentarse como un servicio de mensajería ya conectado.

## 12. Uso de la API

### 12.1 Convenciones

Base local: `http://127.0.0.1:5000`. Los ejemplos usan marcadores y no contienen claves reales. Las solicitudes JSON emplean `Content-Type: application/json`; la carga de archivos usa `multipart/form-data` con campo `file`.

```http
POST /api/auth/login
Content-Type: application/json

{"username":"<usuario_local>","password":"<contraseña_local>"}
```

La respuesta satisfactoria contiene `token` y `user`, con rol y secciones. Use el token recibido en peticiones posteriores.

### 12.2 Importación y consulta V3

```http
POST /api/siagie/v3/preview
Authorization: Bearer <token>
Content-Type: multipart/form-data

file=<archivo XLSX, CSV o ZIP>
seccion_id=<opcional>
filtrar_seccion=<opcional: 1>
```

La respuesta incluye `id` del lote, `registros`, `total`, `errores`, `omitidos` y metadatos de hoja/archivo. Los registros contienen errores por fila, nombre ficticio cuando corresponde y sección detectada. `filtrar_seccion=1` con una sección explícita filtra por año/grado de esa sección y devuelve la cantidad omitida; no reemplaza la validación restante.

```http
POST /api/siagie/v3/<id_lote>/confirm
Authorization: Bearer <token>
Content-Type: application/json

{"justificacion":"Corrección autorizada del registro existente"}
```

Para una primera importación puede enviarse `{}`. El lote debe pertenecer al usuario y a la institución de la sesión. Se devuelve `confirmado` o `ya_confirmado`. Los errores de fila al confirmar devuelven 422. La falta de justificación para cambios produce un error de validación.

```http
GET /api/siagie/v3/resultados?tipo_datos=demostracion
Authorization: Bearer <token>
```

Filtros admitidos: `tipo_datos=institucional|demostracion`, `anio`, `grado`, `bimestre`, `nivel_final` y `conjunto=anteriores` para los ejemplos previos. No mezcle los ámbitos al agregar resultados.

La respuesta diferencia `registros` actuales por estudiante-año, `historial` de periodos, `conteos`, `resumen` por estudiante-año y `resumen_estudiantes` deduplicado por identificador. Los perfiles se construyen con esa información; no hay una ruta de perfil V3 individual equivalente a la del adaptador anterior.

### 12.3 Seguimiento

```http
POST /api/siagie/v3/seguimiento
Authorization: Bearer <token>
Content-Type: application/json

{
  "id_estudiante":"DEMO_001",
  "anio":2026,
  "bimestre":1,
  "tipo":"intervencion",
  "nota":"Coordinar una revisión de asistencia con la familia.",
  "responsable":"Docente responsable",
  "fecha":"2026-11-28",
  "estado":"pendiente"
}
```

Devuelve 201 con el identificador. Para listar: `GET /api/siagie/v3/seguimiento?tipo_datos=demostracion`. Para editar: `PATCH /api/siagie/v3/seguimiento/<id>` con los campos de la acción y `version` leído de la respuesta. Con versión obsoleta devuelve 409; con recurso fuera de alcance devuelve 404.

### 12.4 Evaluación, disponibilidad y exportación

- `GET /api/siagie/v3/estado-modelo`: comprueba el V3 mediante una inferencia de prueba sin persistir estudiantes.
- La variante `?tipo_datos=demostracion` comprueba el manifiesto y artefacto del modelo sintético; la inferencia efectiva se verifica al confirmar/probar el flujo.
- `GET /api/siagie/v3/evaluacion-demo`: métricas reservadas, limitaciones, umbral y escenario de tesis identificado separadamente.
- `GET /api/siagie/v3/plantilla/curso`, `/oficial` y `/demostracion`: archivos compatibles conocidos.
- `GET /api/siagie/v3/reporte?tipo_datos=demostracion`: CSV seudonimizado con resultados, reglas y limitaciones; admite los filtros de `visible` y filtro de riesgo.

### 12.5 Respuestas y compatibilidad heredada

Se utilizan 400 para validación general, 401 para sesión ausente/inválida, 403 para rol no autorizado, 404 para recursos no disponibles, 409 para conflicto de versión, 422 para registros inválidos al confirmar y 503 para recursos/dependencias no instalados en operaciones concretas. La carga excesiva también puede ser detenida por el límite global HTTP de Flask.

Las rutas heredadas conservan sus contratos. Algunas consultas históricas tienen efectos secundarios, por ejemplo reparación de matrícula o registro de auditoría; no considere todas las rutas GET como operaciones puramente de lectura para construir integraciones nuevas. `POST /api/upload_siagie` es un importador legado y devuelve error cuando su modelo no está operativo: no sustituye a `/api/siagie/v3/preview`.

El anexo A ofrece el inventario completo de rutas declaradas en las tres unidades que registran la API. Para payloads heredados consulte las funciones allí indicadas y las pruebas de `tests/caja-negra/`.

## 13. Pruebas y evidencia disponible

### 13.1 Última verificación registrada

`docs/demo_academica/VERIFICACION.json`, de 28 de noviembre de 2026, registra:

- **161 pruebas Python aprobadas, 0 fallidas**; log `tmp/academic-final-tests.log`.
- Compilación del frontend aprobada.
- Importación real XLSX, CSV y ZIP, previsualización y 120 nombres conservados.
- Inferencia auténtica `RF-DEMO-120-B1`, métricas sobre 30 reservados y separación institucional.
- Seguimiento creado, editado e historial original conservado.
- Pruebas con administrador/docente, móvil, sin errores de consola ni desbordamiento horizontal.
- Reinicio de frontend/backend con nombres, puntuaciones, acciones e historial conservados.
- Regresión V3 anterior de seis ejemplos, con inferencia real, tres niveles, idempotencia, historial, gráficos y seguimiento.
- Adaptador por áreas: B1/B2, historial, gráficos, PDF y móvil.
- Preservación del V3 institucional, del Excel original y de los datos anteriores.

Esta es evidencia de la entrega existente, no una afirmación de que se haya repetido toda la suite al redactar este documento.

### 13.2 Repetir pruebas Python y compilación

Desde la raíz y con los entornos preparados:

```powershell
& .venv/Scripts/python.exe -m pytest -q --tb=short
$env:VITE_API_BASE='http://127.0.0.1:5000'
npm.cmd run build
```

Las pruebas están organizadas en unitarias, caja blanca, caja negra, importación, V3 y demostración académica. Conserve las pruebas anteriores al añadir casos. Utilice los mecanismos de fixture; no apunte las pruebas de escritura a una base institucional.

### 13.3 Flujo de navegador sobre una fixture

El servidor de pruebas acepta una carpeta separada y bloqueo de red externa:

```powershell
$env:TEST_PORT='5001'
$env:TEST_FIXTURE_DIR=Join-Path (Get-Location) 'tmp/course-120-fixture'
$env:PREDICTEDU_TEST_ADMIN_PASSWORD=[guid]::NewGuid().ToString('N')
$env:PREDICTEDU_TEST_TEACHER_PASSWORD=[guid]::NewGuid().ToString('N')
& .venv/Scripts/python.exe tests/serve_ui_fixture.py --test-fixtures --offline
```

En otra terminal compile y sirva el frontend de prueba:

```powershell
$env:VITE_API_BASE='http://127.0.0.1:5001'
node node_modules/vite/bin/vite.js build --outDir tmp/course-ui-build
node node_modules/vite/bin/vite.js preview --outDir tmp/course-ui-build --host 127.0.0.1 --port 5179 --strictPort
```

Con un módulo Playwright y navegador disponibles en el entorno de pruebas:

```powershell
$env:PLAYWRIGHT_MODULE='<ruta local del módulo Playwright>'
$env:PLAYWRIGHT_CHANNEL='msedge'
node scripts/smoke_academic_demo.mjs
```

Playwright no figura como dependencia npm del proyecto: debe estar disponible por separado en el entorno de ejecución de estos scripts. Revise sus argumentos/variables antes de usar otros puertos. `scripts/smoke_unified_v3.mjs` verifica los seis ejemplos anteriores y `scripts/smoke_siagie.mjs` el adaptador por áreas; use fixtures frescas para evitar que el conjunto activo de 120 cambie la selección esperada por esas pruebas.

Las contraseñas de las cuentas semilla de las fixtures se generan por ejecución mediante `PREDICTEDU_TEST_ADMIN_PASSWORD` y `PREDICTEDU_TEST_TEACHER_PASSWORD`. No se almacenan credenciales en el código ni se deben reutilizar contraseñas institucionales en estas variables.

### 13.4 Alcance de la prueba offline

Los sockets externos del backend y las solicitudes externas del navegador se bloquearon durante el flujo verificado. Los workers también impiden el uso de sockets. Se comprobó el reinicio de ambos servicios y la persistencia.

La evidencia actual **no incluye una nueva desconexión física de los adaptadores de red**. Los informes de esa prueba pertenecientes a entregas anteriores no se trasladan a esta revisión. Sin dependencias instaladas, archivos de modelo y base disponibles no se garantiza el arranque inicial offline.

## 14. Diagnóstico de problemas

### La página no abre

Verifique los logs, `dist/index.html`, Node, el entorno Python y los puertos 1420/5000. Use el script de arranque desde la raíz. Si otro programa ocupa un puerto, identifíquelo antes de detenerlo.

### La interfaz abre pero no inicia sesión

Compruebe que la API responda y que frontend y backend utilicen la misma instalación. `VITE_API_BASE` se fija al compilar. Revise `PREDICTEDU_DB_PATH`: una cuenta de la base privada no aparece automáticamente en la base predeterminada. Con token vencido, vuelva a iniciar sesión.

### Usuario o contraseña inválidos

Consulte el acceso local autorizado y el estado de la cuenta. La recuperación SMS no está implementada. No publique hashes, claves ni el archivo de acceso para diagnosticar el problema.

### XLSX válido rechazado

Revise el código específico del error, la hoja seleccionada, encabezados de fila 1, columnas faltantes y tipos de datos. Use una plantilla descargada de la aplicación. Un libro con tablas por áreas no tiene automáticamente el contrato de conteos bimestrales V3.

### Sección inexistente, ambigua o no autorizada

Verifique año/grado y las secciones del usuario. Añada sección/nivel/turno al archivo si existen varias candidatas o seleccione un destino autorizado. No cambie el año de datos reales para eludir el error.

### Información insuficiente o RF no disponible

Revise faltantes, denominador de asistencia, total de competencias, corte B1, escala y `rf.motivo`. Compruebe ejecutable `.venv-v3`, modelo y manifiesto. La aplicación no sustituye un fallo por una probabilidad simulada. En el modelo del curso la falta de sus requisitos impide ejecutar la evaluación del lote.

### Aparecen 66 altos en la demostración

Es la distribución final documentada: 37 altos de ambos orígenes y 29 sólo de reglas. No es una falla del contador ni significa 66 positivos RF. Consulte Detalles del análisis antes de interpretar los totales.

### Se muestran 64 registros y menos estudiantes

Existen códigos repetidos en diferentes años. Compare registros estudiante-año con identificadores únicos, dentro del mismo ámbito. La auditoría histórica identifica 64 y 60, respectivamente.

### No se ven los seis ejemplos anteriores

El conjunto activo del curso se filtra por huella y muestra 120. Los ejemplos anteriores permanecen accesibles mediante el parámetro `conjunto=anteriores` y su opción de importación. No los reimporte como institucionales.

### No aparecen nombres

En datos institucionales debe existir el vínculo exacto código/matrícula autorizado. En el curso debe reconocerse el conjunto y sus metadatos de identidades. Un CSV genérico sin nombres no permite inferirlos.

### Conflicto al editar seguimiento

Una respuesta 409 indica que la versión ya cambió. Recargue, compare con la acción vigente y guarde la corrección sobre la versión actual. Las versiones anteriores permanecen en el historial.

### Tildes o caracteres extraños

Use CSV UTF-8 y conserve los archivos originales. La presentación puede reparar mojibake reversible sin sustituir el texto almacenado. Para caracteres irrecuperables, haga una corrección autorizada y conserve el historial; no regenere identidades ni borre notas.

## 15. Guion de demostración académica

1. **Contexto:** explique que se trata de 120 estudiantes ficticios para demostrar un flujo local de alerta y acompañamiento.
2. **Inicio:** muestre el ámbito Demostración y los contadores. Aclare que el resultado final combina modelo y reglas.
3. **Importación:** descargue el Excel del curso, previsualice los 120 registros y confirme. Si ya estaban, muestre la idempotencia sin introducir cambios arbitrarios.
4. **Perfil:** busque un nombre con tildes y revise asistencia, competencias e historial. Despliegue el análisis y explique puntuación, umbral, reglas y partición del estudiante.
5. **Alerta:** abra un caso alto y distinga su origen.
6. **Seguimiento:** registre una observación de demostración, responsable, fecha y estado. Edítela y muestre su versión anterior. No afirme que la acción educativa ocurrió si sólo se está mostrando el software.
7. **Evaluación:** enseñe los 30 reservados y TP=7, TN=19, FP=1, FN=3. Separe el escenario ficticio de tesis de las métricas calculadas.
8. **Offline y cierre:** explique el procesamiento local y los alcances de las pruebas; descargue el reporte sin ocultar las limitaciones.

Antes de presentar, compruebe alimentación del equipo, acceso local, modelos, puertos, archivos originales y copia de seguridad. No cambie umbrales, etiquetas ni datos institucionales para mejorar una cifra durante la demostración.

## 16. Mantenimiento y límites de la entrega

### 16.1 Procedimiento recomendado de cambios

Trabaje sobre una copia o rama de desarrollo, respalde la base privada y mantenga separados datos, modelos y credenciales. Para cambios funcionales, ejecute las pruebas pertinentes y las regresiones de importación, permisos y persistencia. Registre versión del modelo, parámetros, fuentes y protocolo de evaluación antes de cambiar cualquier artefacto.

Una actualización de dependencias debe respetar la separación de entornos y verificar compatibilidad de serialización. Un hash igual demuestra conservación de bytes del artefacto, no validez predictiva. Mantenga los informes históricos identificados por fecha y protocolo.

Este documento se incorpora como archivo local. La documentación no autoriza publicar el proyecto o los datos; los cambios no deben subirse a GitHub sin autorización del propietario.

### 16.2 Funciones no acreditadas como implementadas

- Integración RENIEC, SMS real y recuperación automática de contraseña.
- Compatibilidad universal con todos los reportes oficiales SIAGIE u OCR de documentos escaneados.
- Validez temporal de las etiquetas sintéticas, calibración de puntuaciones y generalización institucional.
- Modelo V3 validado para bimestres distintos de B1 o escalas nuevas.
- Instalador EXE actualizado y validado de esta entrega.
- Cifrado SQLite en reposo, certificación ISO o auditoría de seguridad integral.
- Administración multiinstitución desde el cliente y una infraestructura de sincronización remota.

Las funciones que requieran estas capacidades son trabajo futuro; no se anuncian como operativas por existir una pantalla, dependencia o documento histórico.

## 17. Fuentes y glosario

### 17.1 Fuentes del repositorio

- [Guía del curso](demo_academica/GUIA_CURSO.md), [resultados del modelo](demo_academica/RESULTADOS_MODELO.md), [manifiesto de evaluación](demo_academica/modelo_demostracion.json) y [verificación de entrega](demo_academica/VERIFICACION.json).
- [Contrato y reparación del importador](IMPORTADOR_V3.md).
- [Navegación y auditoría anterior](NAVEGACION_Y_AUDITORIA.md) y [conteos auditados](auditoria_riesgo_2026-11-27.json).
- Código actual: [lector y V3](../backend-sidecar/siagie/v3.py), [contenedores y contexto](../backend-sidecar/siagie/v3_import.py), [rutas V3](../backend-sidecar/siagie/v3_routes.py), [modelo sintético](../backend-sidecar/siagie/demo120.py), [entrenador](../scripts/train_demo120.py) y [seguimiento](../backend-sidecar/siagie/followup_store.py).
- [Autenticación](../backend-sidecar/auth_guard.py), [tokens](../backend-sidecar/auth_tokens.py), [aplicación Flask](../backend-sidecar/app.py), [repositorio SQLite](../backend-sidecar/database/repository.py) y [arranque del curso](../scripts/start_course.ps1).
- Antecedentes: `docs/v3/`, `docs/entrega/` y planes de `tests/`. Sus resultados conservan su alcance original.

### 17.2 Glosario

- **Registro bimestral:** observación de un identificador en un año y bimestre.
- **Registro estudiante-año:** último bimestre disponible de un identificador en un año, dentro del filtro consultado.
- **Estudiante único:** identificador deduplicado entre los años consultados; no una resolución universal de identidades entre códigos distintos.
- **Seudónimo:** código utilizado para vincular registros sin suministrar nombres al modelo.
- **ALERTA / CONTINUIDAD:** clasificación binaria de Random Forest según su umbral.
- **ALTO / MEDIO / BAJO:** nivel final o pedagógico, según el campo; no son equivalentes directos a la clasificación binaria.
- **Puntuación RF:** salida numérica del clasificador; no implica calibración demostrada.
- **Umbral:** valor a partir del cual la puntuación se clasifica como positiva.
- **Partición reservada:** estudiantes excluidos del entrenamiento y usados para evaluar.
- **Idempotencia:** repetir la misma incorporación no duplica resultados.
- **Huella SHA-256:** resumen criptográfico usado para comprobar integridad de bytes o identidad canónica del conjunto, según la fuente.
- **Offline:** operación del flujo local sin servicios externos, una vez preparados archivos y dependencias.

## Anexo A: catálogo de rutas

Inventario extraído de los decoradores del código de referencia. Todas las rutas no públicas requieren sesión por el control global. «Rol explícito» describe el decorador adicional; no reemplaza los controles internos sobre cada recurso. El administrador está admitido por la excepción de `require_roles`.

### API general e histórica

Fuente: [backend-sidecar/app.py](../backend-sidecar/app.py).

- `POST /api/auth/login` — función `api_auth_login`; pública.
- `POST /api/auth/recuperar` — función `api_auth_recuperar`; pública.
- `GET /api/auth/me` — función `api_auth_me`; sesión; controles de recurso en la función.
- `GET /api/secciones` — función `api_secciones`; sesión; controles de recurso en la función.
- `GET /api/admin/resumen-bd` — función `api_admin_resumen_bd`; rol explícito: admin.
- `GET /api/admin/cargas-siagie` — función `api_admin_cargas_siagie`; rol explícito: admin.
- `GET /api/admin/usuarios` — función `api_admin_usuarios`; rol explícito: admin.
- `GET /api/admin/docentes` — función `api_admin_docentes`; rol explícito: admin.
- `GET /api/admin/secciones` — función `api_admin_secciones`; rol explícito: admin.
- `DELETE /api/admin/estudiantes/demo` — función `api_admin_eliminar_demo`; rol explícito: admin.
- `GET /api/admin/anio-escolar` — función `api_admin_anio_escolar_get`; rol explícito: admin.
- `POST /api/admin/anio-escolar` — función `api_admin_anio_escolar_post`; rol explícito: admin.
- `GET /api/status` — función `api_status`; pública.
- `GET /api/resumen` — función `api_resumen`; sesión; controles de recurso en la función.
- `POST /api/estudiantes` — función `api_registrar_estudiante`; sesión; controles de recurso en la función.
- `GET /api/estudiantes/buscar` — función `api_buscar_estudiante`; sesión; controles de recurso en la función.
- `GET /api/estudiantes` — función `api_estudiantes`; sesión; controles de recurso en la función.
- `GET /api/estudiantes/<int:estudiante_id>/apoderado` — función `api_obtener_apoderado`; sesión; controles de recurso en la función.
- `POST /api/estudiantes/<int:estudiante_id>/apoderado` — función `api_guardar_apoderado`; sesión; controles de recurso en la función.
- `DELETE /api/estudiantes/invalidos` — función `api_eliminar_estudiantes_invalidos`; sesión; controles de recurso en la función.
- `GET /api/reportes/exportar` — función `api_exportar_reporte`; sesión; controles de recurso en la función.
- `GET /api/indicadores` — función `api_indicadores_list`; sesión; controles de recurso en la función.
- `POST /api/indicadores/calcular` — función `api_indicadores_calcular`; sesión; controles de recurso en la función.
- `POST /api/asistencias-diarias` — función `api_asistencias_diarias_create`; sesión; controles de recurso en la función.
- `GET /api/evaluaciones/<int:evaluacion_id>/competencias` — función `api_evaluacion_competencias`; sesión; controles de recurso en la función.
- `GET /api/intervenciones` — función `api_intervenciones_list`; sesión; controles de recurso en la función.
- `POST /api/intervenciones` — función `api_intervenciones_create`; sesión; controles de recurso en la función.
- `PATCH /api/intervenciones/<int:intervencion_id>` — función `api_intervenciones_update`; sesión; controles de recurso en la función.
- `GET /api/alertas/<int:alerta_id>/historial` — función `api_alerta_historial`; sesión; controles de recurso en la función.
- `POST /api/alertas/<int:alerta_id>/seguimiento` — función `api_alerta_seguimiento`; sesión; controles de recurso en la función.
- `PATCH /api/alertas/<int:alerta_id>` — función `api_alerta_actualizar`; sesión; controles de recurso en la función.
- `GET /api/cursos-reforzamiento` — función `api_cursos_reforzamiento_list`; sesión; controles de recurso en la función.
- `GET /api/cursos-reforzamiento/<int:curso_id>` — función `api_curso_reforzamiento_detalle`; sesión; controles de recurso en la función.
- `POST /api/cursos-reforzamiento/<int:curso_id>/inscripciones` — función `api_curso_inscripciones`; sesión; controles de recurso en la función.
- `POST /api/cursos-reforzamiento/<int:curso_id>/sesiones` — función `api_curso_sesiones`; sesión; controles de recurso en la función.
- `GET /api/cursos-reforzamiento/<int:curso_id>/materiales` — función `api_curso_materiales_list`; sesión; controles de recurso en la función.
- `POST /api/cursos-reforzamiento/<int:curso_id>/materiales` — función `api_curso_materiales_create`; sesión; controles de recurso en la función.
- `GET /api/materiales-reforzamiento/<int:material_id>/descargar` — función `api_material_reforzamiento_descargar`; sesión; controles de recurso en la función.
- `PATCH /api/inscripciones/<int:inscripcion_id>` — función `api_inscripcion_actualizar`; sesión; controles de recurso en la función.
- `GET /api/derivaciones` — función `api_derivaciones_list`; sesión; controles de recurso en la función.
- `POST /api/derivaciones` — función `api_derivaciones_create`; sesión; controles de recurso en la función.
- `PATCH /api/derivaciones/<int:derivacion_id>` — función `api_derivaciones_update`; sesión; controles de recurso en la función.
- `GET /api/incidencias` — función `api_incidencias_list`; sesión; controles de recurso en la función.
- `POST /api/incidencias` — función `api_incidencias_create`; sesión; controles de recurso en la función.
- `GET /api/estudiantes/<int:estudiante_id>/incidencias` — función `api_estudiante_incidencias`; sesión; controles de recurso en la función.
- `POST /api/predict` — función `api_predict`; rol explícito: director, docente.
- `POST /api/upload_siagie` — función `api_upload_siagie`; sesión; controles de recurso en la función.

### Adaptador SIAGIE por áreas

Fuente: [backend-sidecar/siagie/routes.py](../backend-sidecar/siagie/routes.py).

- `GET /api/siagie/opciones` — función `options`; rol explícito: director, docente.
- `POST /api/siagie/preview` — función `upload`; rol explícito: director, docente.
- `POST /api/siagie/<identifier>/confirm` — función `confirm`; rol explícito: director, docente.
- `GET /api/siagie/resultados` — función `results`; rol explícito: director, docente.
- `GET /api/siagie/estudiantes/<int:student_id>` — función `detail`; rol explícito: director, docente.
- `GET /api/siagie/reportes/<fmt>` — función `report`; rol explícito: director, docente.

### Importación, detección y seguimiento V3

Fuente: [backend-sidecar/siagie/v3_routes.py](../backend-sidecar/siagie/v3_routes.py).

- `POST /api/siagie/v3/preview` — función `preview`; rol explícito: director, docente.
- `POST /api/siagie/v3/<identifier>/confirm` — función `confirm`; rol explícito: director, docente.
- `GET /api/siagie/v3/resultados` — función `results`; rol explícito: director, docente.
- `GET /api/siagie/v3/seguimiento` — función `followups`; rol explícito: director, docente.
- `POST /api/siagie/v3/seguimiento` — función `followups`; rol explícito: director, docente.
- `PATCH /api/siagie/v3/seguimiento/<int:identifier>` — función `update_followup`; rol explícito: director, docente.
- `GET /api/siagie/v3/evaluacion-demo` — función `demo_evaluation`; rol explícito: director, docente.
- `GET /api/siagie/v3/estado-modelo` — función `model_status`; rol explícito: director, docente.
- `GET /api/siagie/v3/plantilla/<kind>` — función `template`; rol explícito: director, docente.
- `GET /api/siagie/v3/reporte` — función `report`; rol explícito: director, docente.

## Anexo B: esquema SQLite

Esquema de la base privada preparada, inspeccionado el 28 de noviembre de 2026: **30 tablas de aplicación**, sin incluir las tablas internas de SQLite. Se transcriben exclusivamente definiciones de estructura; no se incluyen filas, contraseñas, hashes de usuarios ni notas de estudiantes. Las claves primarias, foráneas, valores predeterminados y restricciones aparecen en las sentencias SQL.

La versión de esquema declarada por el código es 9. Las estructuras de importación y seguimiento también se completan mediante migraciones de sus módulos. Este anexo es una referencia de la instalación inspeccionada; para crear o migrar una base utilice el inicializador del programa, no copie estas sentencias sobre una base con datos.

### Tabla `alertas_riesgo`

```sql
CREATE TABLE alertas_riesgo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL,
            prediccion_id INTEGER,
            nivel_riesgo TEXT NOT NULL CHECK (nivel_riesgo IN ('alto', 'medio', 'bajo')),
            motivo TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'nueva'
                CHECK (estado IN ('nueva', 'en_revision', 'atendida', 'cerrada')),
            prioridad TEXT NOT NULL DEFAULT 'media'
                CHECK (prioridad IN ('baja', 'media', 'alta', 'critica')),
            fecha_alerta TEXT NOT NULL DEFAULT (datetime('now')),
            fecha_cierre TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (prediccion_id) REFERENCES predicciones_riesgo(id) ON DELETE SET NULL
        );
```

### Tabla `apoderados`

```sql
CREATE TABLE apoderados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombres TEXT NOT NULL,
            apellido_paterno TEXT NOT NULL DEFAULT '',
            apellido_materno TEXT NOT NULL DEFAULT '',
            dni TEXT,
            telefono TEXT,
            telefono_alterno TEXT,
            email TEXT,
            parentesco TEXT NOT NULL DEFAULT 'apoderado'
                CHECK (parentesco IN ('padre', 'madre', 'apoderado', 'tutor', 'otro')),
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
```

### Tabla `asistencias_diarias`

```sql
CREATE TABLE asistencias_diarias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL,
            matricula_id INTEGER,
            fecha TEXT NOT NULL,
            estado_asistencia TEXT NOT NULL DEFAULT 'presente'
                CHECK (estado_asistencia IN ('presente', 'falta', 'tardanza', 'justificada')),
            observacion TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (matricula_id) REFERENCES matriculas(id) ON DELETE SET NULL,
            UNIQUE (estudiante_id, fecha)
        );
```

### Tabla `cargas_siagie`

```sql
CREATE TABLE cargas_siagie (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_archivo TEXT NOT NULL,
            ruta_archivo TEXT,
            anio_escolar_id INTEGER,
            total_filas INTEGER NOT NULL DEFAULT 0,
            filas_procesadas INTEGER NOT NULL DEFAULT 0,
            filas_error INTEGER NOT NULL DEFAULT 0,
            subido_por_id INTEGER,
            estado TEXT NOT NULL DEFAULT 'completado'
                CHECK (estado IN ('procesando', 'completado', 'error')),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (anio_escolar_id) REFERENCES configuracion_anio_escolar(id) ON DELETE SET NULL,
            FOREIGN KEY (subido_por_id) REFERENCES usuarios_sistema(id) ON DELETE SET NULL
        );
```

### Tabla `competencias_notas`

```sql
CREATE TABLE competencias_notas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            evaluacion_id INTEGER NOT NULL,
            area TEXT NOT NULL CHECK (
                area IN (
                    'personal_social',
                    'ciencia_tecnologia',
                    'arte_cultura',
                    'educacion_fisica',
                    'ingles',
                    'religion',
                    'matematica',
                    'comunicacion'
                )
            ),
            nota_literal TEXT NOT NULL CHECK (nota_literal IN ('AD', 'A', 'B', 'C')),
            FOREIGN KEY (evaluacion_id) REFERENCES evaluaciones(id) ON DELETE CASCADE,
            UNIQUE (evaluacion_id, area)
        );
```

### Tabla `configuracion_anio_escolar`

```sql
CREATE TABLE configuracion_anio_escolar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            anio INTEGER NOT NULL UNIQUE,
            fecha_inicio TEXT,
            fecha_fin TEXT,
            activo INTEGER NOT NULL DEFAULT 0 CHECK (activo IN (0, 1)),
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
```

### Tabla `cursos_reforzamiento`

```sql
CREATE TABLE cursos_reforzamiento (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            anio_escolar_id INTEGER NOT NULL,
            nombre TEXT NOT NULL,
            area TEXT NOT NULL CHECK (
                area IN ('matematica', 'comunicacion', 'ciencias', 'personal_social', 'integral')
            ),
            nivel_educativo TEXT NOT NULL
                CHECK (nivel_educativo IN ('primaria', 'secundaria', 'mixto')),
            grado_min INTEGER CHECK (grado_min BETWEEN 1 AND 6),
            grado_max INTEGER CHECK (grado_max BETWEEN 1 AND 6),
            docente_id INTEGER,
            cupo_max INTEGER NOT NULL DEFAULT 30,
            fecha_inicio TEXT,
            fecha_fin TEXT,
            estado TEXT NOT NULL DEFAULT 'planificado'
                CHECK (estado IN ('planificado', 'activo', 'finalizado', 'cancelado')),
            descripcion TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (anio_escolar_id) REFERENCES configuracion_anio_escolar(id) ON DELETE CASCADE,
            FOREIGN KEY (docente_id) REFERENCES docentes(id) ON DELETE SET NULL
        );
```

### Tabla `derivaciones_externas`

```sql
CREATE TABLE derivaciones_externas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL,
            intervencion_id INTEGER,
            entidad_destino TEXT NOT NULL,
            motivo TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'pendiente'
                CHECK (estado IN ('pendiente', 'aceptada', 'en_proceso', 'cerrada', 'rechazada')),
            fecha_derivacion TEXT NOT NULL DEFAULT (date('now')),
            fecha_respuesta TEXT,
            observaciones TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (intervencion_id) REFERENCES intervenciones(id) ON DELETE SET NULL
        );
```

### Tabla `docentes`

```sql
CREATE TABLE docentes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombres TEXT NOT NULL,
            apellido_paterno TEXT NOT NULL DEFAULT '',
            apellido_materno TEXT NOT NULL DEFAULT '',
            dni TEXT UNIQUE,
            especialidad TEXT,
            cargo TEXT NOT NULL DEFAULT 'docente'
                CHECK (cargo IN ('docente', 'tutor', 'director', 'psicologo', 'admin')),
            telefono TEXT,
            email TEXT,
            activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
```

### Tabla `estudiante_apoderado`

```sql
CREATE TABLE estudiante_apoderado (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL,
            apoderado_id INTEGER NOT NULL,
            es_principal INTEGER NOT NULL DEFAULT 0 CHECK (es_principal IN (0, 1)),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (apoderado_id) REFERENCES apoderados(id) ON DELETE CASCADE,
            UNIQUE (estudiante_id, apoderado_id)
        );
```

### Tabla `estudiantes`

```sql
CREATE TABLE estudiantes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombres TEXT NOT NULL,
            apellido_paterno TEXT NOT NULL DEFAULT '',
            apellido_materno TEXT NOT NULL DEFAULT '',
            dni TEXT UNIQUE,
            codigo_estudiante TEXT UNIQUE,
            fecha_nacimiento TEXT,
            genero TEXT CHECK (genero IN ('M', 'F', 'otro')),
            estado TEXT NOT NULL DEFAULT 'activo'
                CHECK (estado IN ('activo', 'inactivo', 'egresado', 'trasladado')),
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
```

### Tabla `evaluaciones`

```sql
CREATE TABLE evaluaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL,
            matricula_id INTEGER,
            anio_escolar_id INTEGER NOT NULL,
            bimestre INTEGER NOT NULL CHECK (bimestre BETWEEN 1 AND 4),
            asistencias REAL NOT NULL CHECK (asistencias BETWEEN 0 AND 100),
            nota_matematica TEXT NOT NULL
                CHECK (nota_matematica IN ('AD', 'A', 'B', 'C')),
            nota_lenguaje TEXT NOT NULL
                CHECK (nota_lenguaje IN ('AD', 'A', 'B', 'C')),
            participacion REAL NOT NULL DEFAULT 0,
            fecha_registro TEXT NOT NULL DEFAULT (datetime('now')),
            origen TEXT NOT NULL DEFAULT 'manual'
                CHECK (origen IN ('manual', 'siagie', 'importacion', 'migracion_legacy')),
            carga_siagie_id INTEGER,
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (matricula_id) REFERENCES matriculas(id) ON DELETE SET NULL,
            FOREIGN KEY (anio_escolar_id) REFERENCES configuracion_anio_escolar(id) ON DELETE CASCADE,
            FOREIGN KEY (carga_siagie_id) REFERENCES cargas_siagie(id) ON DELETE SET NULL,
            UNIQUE (estudiante_id, anio_escolar_id, bimestre)
        );
```

### Tabla `incidencias_convivencia`

```sql
CREATE TABLE incidencias_convivencia (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL,
            docente_reporta_id INTEGER,
            tipo_incidencia TEXT NOT NULL
                CHECK (tipo_incidencia IN (
                    'bullying',
                    'violencia',
                    'falta_disciplina',
                    'inasistencia_reiterada',
                    'afectacion_emocional',
                    'otro'
                )),
            severidad TEXT NOT NULL DEFAULT 'media'
                CHECK (severidad IN ('baja', 'media', 'alta', 'critica')),
            descripcion TEXT NOT NULL,
            acciones_tomadas TEXT,
            fecha_incidencia TEXT NOT NULL DEFAULT (date('now')),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (docente_reporta_id) REFERENCES docentes(id) ON DELETE SET NULL
        );
```

### Tabla `indicadores_mensuales`

```sql
CREATE TABLE indicadores_mensuales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            anio_escolar_id INTEGER NOT NULL,
            seccion_id INTEGER,
            anio INTEGER NOT NULL,
            mes INTEGER NOT NULL CHECK (mes BETWEEN 1 AND 12),
            total_estudiantes INTEGER NOT NULL DEFAULT 0,
            promedio_asistencia REAL,
            porcentaje_riesgo_alto REAL,
            porcentaje_riesgo_medio REAL,
            porcentaje_riesgo_bajo REAL,
            total_intervenciones INTEGER NOT NULL DEFAULT 0,
            total_derivaciones INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (anio_escolar_id) REFERENCES configuracion_anio_escolar(id) ON DELETE CASCADE,
            FOREIGN KEY (seccion_id) REFERENCES secciones(id) ON DELETE SET NULL,
            UNIQUE (anio_escolar_id, seccion_id, anio, mes)
        );
```

### Tabla `inscripciones_reforzamiento`

```sql
CREATE TABLE inscripciones_reforzamiento (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            curso_id INTEGER NOT NULL,
            estudiante_id INTEGER NOT NULL,
            prediccion_id INTEGER,
            motivo TEXT NOT NULL DEFAULT 'otro'
                CHECK (motivo IN (
                    'riesgo_alto',
                    'riesgo_medio',
                    'bajo_rendimiento',
                    'baja_asistencia',
                    'otro'
                )),
            fecha_inscripcion TEXT NOT NULL DEFAULT (date('now')),
            asistencias_taller INTEGER NOT NULL DEFAULT 0,
            resultado TEXT CHECK (resultado IN ('mejoro', 'sin_cambio', 'deserto', 'en_proceso')),
            observaciones TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (curso_id) REFERENCES cursos_reforzamiento(id) ON DELETE CASCADE,
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (prediccion_id) REFERENCES predicciones_riesgo(id) ON DELETE SET NULL,
            UNIQUE (curso_id, estudiante_id)
        );
```

### Tabla `intervenciones`

```sql
CREATE TABLE intervenciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL,
            prediccion_id INTEGER,
            docente_id INTEGER,
            tipo TEXT NOT NULL DEFAULT 'otro'
                CHECK (tipo IN (
                    'contacto_familia',
                    'tutoria',
                    'reforzamiento',
                    'derivacion_ugel',
                    'entrevista_psicologica',
                    'otro'
                )),
            titulo TEXT NOT NULL,
            descripcion TEXT,
            estado TEXT NOT NULL DEFAULT 'pendiente'
                CHECK (estado IN ('pendiente', 'en_curso', 'cerrada', 'cancelada')),
            fecha_programada TEXT,
            fecha_cierre TEXT,
            resultado TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (prediccion_id) REFERENCES predicciones_riesgo(id) ON DELETE SET NULL,
            FOREIGN KEY (docente_id) REFERENCES docentes(id) ON DELETE SET NULL
        );
```

### Tabla `materiales_reforzamiento`

```sql
CREATE TABLE materiales_reforzamiento (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            curso_id INTEGER NOT NULL,
            docente_id INTEGER,
            tipo TEXT NOT NULL CHECK (tipo IN ('archivo', 'enlace')),
            titulo TEXT NOT NULL,
            url TEXT,
            ruta_archivo TEXT,
            nombre_archivo TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (curso_id) REFERENCES cursos_reforzamiento(id) ON DELETE CASCADE,
            FOREIGN KEY (docente_id) REFERENCES docentes(id) ON DELETE SET NULL
        );
```

### Tabla `matriculas`

```sql
CREATE TABLE matriculas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL,
            seccion_id INTEGER NOT NULL,
            anio_escolar_id INTEGER NOT NULL,
            fecha_matricula TEXT,
            estado TEXT NOT NULL DEFAULT 'matriculado'
                CHECK (estado IN ('matriculado', 'retirado', 'trasladado')),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (seccion_id) REFERENCES secciones(id) ON DELETE RESTRICT,
            FOREIGN KEY (anio_escolar_id) REFERENCES configuracion_anio_escolar(id) ON DELETE CASCADE,
            UNIQUE (estudiante_id, anio_escolar_id)
        );
```

### Tabla `predicciones_riesgo`

```sql
CREATE TABLE predicciones_riesgo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL,
            evaluacion_id INTEGER,
            probabilidad_alto REAL NOT NULL CHECK (probabilidad_alto BETWEEN 0 AND 1),
            nivel_riesgo TEXT NOT NULL CHECK (nivel_riesgo IN ('alto', 'medio', 'bajo')),
            etiqueta TEXT NOT NULL,
            confianza REAL,
            modelo TEXT NOT NULL DEFAULT 'Random Forest',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (evaluacion_id) REFERENCES evaluaciones(id) ON DELETE SET NULL
        );
```

### Tabla `schema_version`

```sql
CREATE TABLE schema_version (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version INTEGER NOT NULL,
            applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
```

### Tabla `secciones`

```sql
CREATE TABLE secciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            anio_escolar_id INTEGER NOT NULL,
            nivel_educativo TEXT NOT NULL
                CHECK (nivel_educativo IN ('primaria', 'secundaria')),
            grado INTEGER NOT NULL CHECK (grado BETWEEN 1 AND 6),
            seccion TEXT NOT NULL DEFAULT 'A',
            turno TEXT NOT NULL DEFAULT 'manana'
                CHECK (turno IN ('manana', 'tarde')),
            tutor_id INTEGER,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (anio_escolar_id) REFERENCES configuracion_anio_escolar(id) ON DELETE CASCADE,
            FOREIGN KEY (tutor_id) REFERENCES docentes(id) ON DELETE SET NULL,
            UNIQUE (anio_escolar_id, nivel_educativo, grado, seccion, turno)
        );
```

### Tabla `seguimiento_alertas`

```sql
CREATE TABLE seguimiento_alertas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alerta_id INTEGER NOT NULL,
            docente_id INTEGER,
            accion TEXT NOT NULL,
            detalle TEXT,
            resultado TEXT,
            fecha_accion TEXT NOT NULL DEFAULT (datetime('now')),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (alerta_id) REFERENCES alertas_riesgo(id) ON DELETE CASCADE,
            FOREIGN KEY (docente_id) REFERENCES docentes(id) ON DELETE SET NULL
        );
```

### Tabla `sesiones_reforzamiento`

```sql
CREATE TABLE sesiones_reforzamiento (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            curso_id INTEGER NOT NULL,
            fecha_sesion TEXT NOT NULL,
            tema TEXT NOT NULL,
            modalidad TEXT NOT NULL DEFAULT 'presencial'
                CHECK (modalidad IN ('presencial', 'virtual', 'mixta')),
            asistencia_registrada INTEGER NOT NULL DEFAULT 0,
            observaciones TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (curso_id) REFERENCES cursos_reforzamiento(id) ON DELETE CASCADE
        );
```

### Tabla `siagie_audit`

```sql
CREATE TABLE siagie_audit (
 id INTEGER PRIMARY KEY, actor_id INTEGER NOT NULL, action TEXT NOT NULL,
 reference TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now')));
```

### Tabla `siagie_imports`

```sql
CREATE TABLE siagie_imports (
 id TEXT PRIMARY KEY, owner_id INTEGER NOT NULL, institution TEXT NOT NULL,
 sha256 TEXT NOT NULL, extension TEXT NOT NULL, defaults_json TEXT NOT NULL,
 rows_json TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'preview',
 created_at TEXT NOT NULL DEFAULT (datetime('now')), confirmed_at TEXT);
```

### Tabla `siagie_records`

```sql
CREATE TABLE siagie_records (
 id INTEGER PRIMARY KEY, institution TEXT NOT NULL,
 student_id INTEGER NOT NULL REFERENCES estudiantes(id),
 year INTEGER NOT NULL, period TEXT NOT NULL, section_id INTEGER NOT NULL REFERENCES secciones(id),
 payload TEXT NOT NULL, import_id TEXT NOT NULL REFERENCES siagie_imports(id),
 version INTEGER NOT NULL DEFAULT 1,
 UNIQUE(institution,student_id,year,period));
```

### Tabla `siagie_revisions`

```sql
CREATE TABLE siagie_revisions (
 id INTEGER PRIMARY KEY, record_id INTEGER NOT NULL REFERENCES siagie_records(id),
 version INTEGER NOT NULL, payload TEXT NOT NULL, import_id TEXT NOT NULL,
 actor_id INTEGER NOT NULL, reason TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT (datetime('now')), UNIQUE(record_id,version));
```

### Tabla `siagie_v3_followups`

```sql
CREATE TABLE siagie_v3_followups(
 id INTEGER PRIMARY KEY, record_id INTEGER NOT NULL REFERENCES siagie_v3_records(id),
 actor_id INTEGER NOT NULL, kind TEXT NOT NULL, note TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT (datetime('now')), responsible TEXT NOT NULL DEFAULT '', action_date TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'registrado', history TEXT NOT NULL DEFAULT '[]', version INTEGER NOT NULL DEFAULT 1);
```

### Tabla `siagie_v3_records`

```sql
CREATE TABLE siagie_v3_records(
 id INTEGER PRIMARY KEY, institution TEXT NOT NULL, pseudonym TEXT NOT NULL,
 year INTEGER NOT NULL, period INTEGER NOT NULL, section_id INTEGER NOT NULL REFERENCES secciones(id),
 payload TEXT NOT NULL, history TEXT NOT NULL, import_id TEXT NOT NULL,
 UNIQUE(institution,pseudonym,year,period));
```

### Tabla `usuarios_sistema`

```sql
CREATE TABLE usuarios_sistema (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            docente_id INTEGER,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            rol TEXT NOT NULL DEFAULT 'docente'
                CHECK (rol IN ('admin', 'director', 'docente', 'lectura')),
            activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
            ultimo_acceso TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (docente_id) REFERENCES docentes(id) ON DELETE SET NULL
        );
```

### Índices explícitos

Los índices implícitos asociados a `PRIMARY KEY` y `UNIQUE` se describen en sus tablas. Los siguientes tienen sentencias de creación propias:

```sql
CREATE INDEX idx_alertas_estudiante_estado
            ON alertas_riesgo (estudiante_id, estado, prioridad);
CREATE INDEX idx_asistencias_estudiante_fecha
            ON asistencias_diarias (estudiante_id, fecha);
CREATE INDEX idx_derivaciones_estudiante_estado
            ON derivaciones_externas (estudiante_id, estado);
CREATE INDEX idx_evaluaciones_estudiante_bimestre
            ON evaluaciones (estudiante_id, anio_escolar_id, bimestre);
CREATE INDEX idx_incidencias_estudiante_fecha
            ON incidencias_convivencia (estudiante_id, fecha_incidencia DESC);
CREATE INDEX idx_indicadores_periodo
            ON indicadores_mensuales (anio, mes, seccion_id);
CREATE INDEX idx_inscripciones_curso
            ON inscripciones_reforzamiento (curso_id);
CREATE INDEX idx_intervenciones_estudiante_estado
            ON intervenciones (estudiante_id, estado);
CREATE INDEX idx_materiales_reforzamiento_curso
            ON materiales_reforzamiento (curso_id, created_at DESC);
CREATE INDEX idx_matriculas_estudiante
            ON matriculas (estudiante_id);
CREATE INDEX idx_predicciones_estudiante_fecha
            ON predicciones_riesgo (estudiante_id, created_at DESC);
CREATE INDEX idx_secciones_anio_nivel
            ON secciones (anio_escolar_id, nivel_educativo);
CREATE INDEX idx_seguimiento_alerta_fecha
            ON seguimiento_alertas (alerta_id, fecha_accion DESC);
CREATE INDEX idx_sesiones_curso_fecha
            ON sesiones_reforzamiento (curso_id, fecha_sesion DESC);
```

La base inspeccionada no declara vistas ni disparadores.

### Relaciones de consulta más relevantes

- Las matrículas unen estudiantes, secciones y años escolares; la tutoría delimita el alcance docente.
- Las evaluaciones, predicciones y alertas históricas enlazan con los estudiantes y su contexto.
- Los apoderados se relacionan mediante `estudiante_apoderado`.
- Reforzamiento conserva cursos, inscripciones, sesiones y materiales con sus claves.
- Las revisiones y la auditoría SIAGIE conservan trazabilidad de importaciones y cambios.
- Un seguimiento V3 referencia su registro V3; la versión y su historial permiten editar sin perder el contenido anterior.

**Fin de la documentación consolidada.**
