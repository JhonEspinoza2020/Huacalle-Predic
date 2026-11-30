# Importación XLSX V3 y vistas compartidas

Corrección del 27 de noviembre de 2026. Rama: `codex/correccion-importador-xlsx-v3`. La versión estable anterior permanece en `codex/entrega-diciembre-2026`, commit `ad4f6b2`. Esta corrección no publica cambios.

Actualización de navegación: consulte `NAVEGACION_Y_AUDITORIA.md`. El módulo principal se llama Importar SIAGIE; reconoce sección y admite ZIP de XLSX V3. Las consultas separan registros institucionales de demostración.

## Causa exacta del rechazo

Los libros de demostración suministrados son contenedores XLSX y XML válidos. Sus hojas no incluyen el elemento opcional `dimension`. Con `openpyxl.load_workbook(..., read_only=True)`, `max_row` y `max_column` son `None`. El importador anterior ejecutaba `sheet.max_row > 5001`, provocando `TypeError: '>' not supported between instances of 'NoneType' and 'int'`. Un `except Exception` convertía el fallo del lector en «Excel corrupto o no interpretable».

El lector ahora ignora las dimensiones declaradas con `reset_dimensions()`, recorre las filas reales y aplica el límite durante la lectura. También lee correctamente una dimensión declarada incorrectamente como `A1`. Las filas completamente vacías se omiten y los números de fila originales se conservan.

Comparación con los archivos originales, sin modificarlos:

- `Huacalle_Predic_Demo_Formato_V3_B1_2023_1ro.xlsx`: hoja activa `Datos`, 12 registros válidos. Sus encabezados y tipos son compatibles. La columna de desenlace futuro se descarta antes de previsualización, inferencia y persistencia.
- `Huacalle_Predic_Excel_Demostracion_Sintetico.xlsx`: contiene `SIAGIE_Demo`, `Registro_Estudiantes` y `LEEME`. Se selecciona `Registro_Estudiantes`, con 25 registros válidos. Las otras hojas no se concatenan.
- El dataset ampliado V2 contiene fórmulas, incluidas filas sin identificador con fórmulas de acumulados. Esas celdas requieren exportar valores y retirar filas sin registros en una copia de trabajo; no son prueba de corrupción. El importador no ejecuta fórmulas ni sustituye datos ausentes por cero. El dataset original permanece intacto.

## Contrato efectivo

La ruta es `POST /api/siagie/v3/preview`, multipart: `file` con extensión `.xlsx` y `seccion_id` autorizado. La interfaz añade `filtrar_seccion=1` para seleccionar el año/grado institucionales y muestra las filas omitidas. Confirmar es una operación posterior y explícita.

Se usa la hoja cuyo nombre exacto sea `Registro_Estudiantes`. Si no existe, se usa la hoja activa. La fila 1 contiene los encabezados, sensibles a mayúsculas, con espacios exteriores eliminados. El orden de columnas es libre; no se admiten encabezados repetidos ni datos en columnas sin nombre. Se aceptan como máximo 10 MB de archivo, 50 MB expandidos y 5000 posiciones de filas de datos por hoja.

Encabezados obligatorios para el formato habitual de conteos:

```text
id_estudiante
anio
grado
bimestre
faltas_bimestre
faltas_consecutivas_max
dias_clase_registrados
tardanzas_acumuladas
competencias_AD
competencias_A
competencias_B
competencias_C
repitio_anio_anterior
```

`faltas_acumuladas` es opcional como encabezado. Sólo se deriva cuando hay una secuencia completa B1…Bn con faltas y días registrados; si está presente, debe coincidir con esa secuencia. La plantilla lo incluye para facilitar revisión. `modo_demostracion` es metadato opcional (`SI`/`NO`; vacío equivale a NO). No entra en las variables del bosque.

Identificador requerido de máximo 100 caracteres. Año entero 2000–2100, grado 1–5, bimestre 1–4 y repitencia 0/1. Los conteos son enteros no negativos, también se admiten representaciones numéricas de texto que satisfagan esa condición. Los días registrados deben ser mayores de cero; las faltas no pueden superar los días y el máximo consecutivo no puede superar las faltas del bimestre. Los duplicados se detectan por identificador/año/bimestre. El año y grado deben coincidir con la sección autorizada. Un identificador existente en otra sección requiere conciliación.

`competencias_AD/A/B/C` representan cantidades de competencias por categoría, no nombres de asignaturas ni una codificación ordinal de notas. Celdas desconocidas quedan vacías y generan información insuficiente; cero se conserva como dato. Año, grado, bimestre y repitencia ausentes son errores bloqueantes. Las fórmulas en columnas numéricas producen un error por fila/columna y requieren importar valores calculados.

Existe además el formato heredado `notas_vigesimales`, con notas separadas por `;`, que puede sustituir los cuatro encabezados de conteos. La normalización conserva las notas originales y su escala provisional; esa escala no habilita RF V3. No es el formato de la nueva plantilla. `escala` también es opcional. Otras columnas se descartan; las etiquetas futuras nunca se exponen ni usan como predictores.

Se exige información completa de las once variables del modelo y observaciones de competencias para habilitar su inferencia. V3 conserva su corte experimental B1, umbral 0,40, artefacto, métricas y reglas existentes. Una alerta pedagógica puede ser alta aunque RF clasifique continuidad: ambas salidas y el origen se muestran separadamente.

## Errores y persistencia

Los errores del archivo incluyen código, mensaje y, cuando corresponde, hoja, fila y columna. Se distinguen estructura incompatible (`XLSX_MISSING_COLUMNS`, encabezados duplicados o columnas sin nombre), libro sin registros (`XLSX_NO_RECORDS`), límites, contenedor ilegible (`XLSX_INVALID_CONTAINER`), XML dañado (`XLSX_DAMAGED_XML`), dependencia ausente y error de interpretación sin conclusión de corrupción (`XLSX_READER_ERROR`). Los errores de datos se muestran por fila en la previsualización.

`Detección SIAGIE`, `Resumen`, `Estudiantes` y `Alertas` consultan `GET /api/siagie/v3/resultados` y la misma tabla persistida `siagie_v3_records`. El resumen cuenta el último registro por estudiante/año, muestra distribución e incluye alertas recientes. Estudiantes conserva el historial por bimestre; Alertas presenta los últimos resultados altos/medios, su origen, motivos y fecha. Los filtros permiten revisar periodos anteriores. La confirmación emite una actualización de las vistas y cada vista recarga al abrirse.

La clave única institución/identificador/año/bimestre impide duplicados. Repetir datos y evaluación idénticos no añade entradas al historial ni cambia la fecha. Una actualización distinta requiere justificación. Los originales y auditoría siguen protegidos por autenticación, roles, institución y sección.

El formulario manual permanece en «Evaluación manual», identificado como evaluación pedagógica independiente. «Registro institucional» y «Seguimiento manual» conservan las funciones anteriores. La importación por áreas queda en un apartado secundario desplegable, sin RF. Sus resultados no alimentan los conteos de V3.

## Probar con el Excel ficticio

1. Inicie sesión. En **Detección SIAGIE**, pulse **Descargar Excel ficticio**. **Descargar plantilla Excel** entrega el libro vacío para otros registros.
2. El archivo reconoce el **año 2023, grado 1 de secundaria y B1**. Debe existir una sección autorizada para ese contexto. Si hay varias, complete `seccion` en el archivo o abra «Resolver sección o importar sólo una sección». Si no existe, un administrador debe configurarla y asignarla al docente. No hace falta elegir grado antes de cargar.
3. Seleccione el archivo ficticio y pulse **Previsualizar V3**. Debe mostrar hoja `Registro_Estudiantes`, **6 válidas, 0 rechazadas y 0 duplicadas**.
4. Pulse **Guardar y evaluar V3**. Con el artefacto original instalado, la prueba produce **2 ALTO, 2 MEDIO y 2 BAJO** finales. Se muestran la puntuación real RF, sus clasificaciones separadas, las reglas, motivos y origen. Estos seis casos son didácticos y no constituyen nuevas métricas de evaluación.
5. Abra **Resumen**, **Estudiantes** y **Alertas**: total 6; cuatro alertas altas/medias y seis historiales estudiantiles. Abra un identificador para revisar asistencia y competencias. No vuelva a introducir notas manualmente.
6. Reimporte el mismo archivo: seguirán siendo seis registros y cuatro alertas. Reinicie la aplicación y compruebe los mismos datos guardados.

Los ejemplos usan sólo códigos `DEMO-V3-*`, cifras ficticias y `modo_demostracion=SI`. El aviso «Modo demostración» permanece visible en las cuatro vistas. La plantilla tiene validaciones nativas en sus primeras 500 filas de entrada; el backend vuelve a validar todo el archivo, incluidos identificadores, duplicados y relaciones de asistencia.

## Verificación reproducible

- Backend: `.venv/Scripts/python.exe -m pytest -q --tb=short`.
- Compilación: `npm run build`.
- Prueba de navegador: `scripts/smoke_unified_v3.mjs`, exclusivamente con `tests/serve_ui_fixture.py --test-fixtures`, API 5001 e interfaz Vite 5179 usando `VITE_API_BASE=http://127.0.0.1:5001`.
- `TEST_FIXTURE_DIR` permite conservar una base desechable dentro de `tmp/` para comprobar un reinicio real. `VERIFY_RESTART=1` comprueba igualdad exacta de resultados, fechas, puntuaciones e historial frente a la evidencia anterior.
- Las solicitudes externas se bloquean durante el flujo de navegador. La prueba del modelo bloquea sockets externos; no se necesita red para inferencia local. Esto no representa una nueva prueba de desconexión física del equipo.

Las evidencias locales y capturas quedan en `tmp/ui-v3/`, excluido de Git; la base de prueba es independiente de las bases institucional y privada existentes. Los XLSX públicos ficticios se incluyen en `backend-sidecar/resources/v3/` para su descarga autenticada.
