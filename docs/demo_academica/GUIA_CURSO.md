# Demostración académica · 1 y 2 de diciembre de 2026

Esta versión usa el Excel sintético aportado por el usuario. Sus 120 códigos, variables, nombres y etiquetas se conservan. No es una validación institucional ni la sustentación oficial de tesis.

## Presentación en cinco pasos

1. Abra `http://127.0.0.1:1420/` e inicie sesión con su cuenta local. Seleccione **Demostración**.
2. En **Importar datos**, seleccione `Dataset_Simulado_120.xlsx`, disponible también mediante «Excel del curso · 120 estudiantes». Pulse **Previsualizar**: deben aparecer 120 registros válidos y los nombres de `Identidades_DEMO`.
3. Pulse **Confirmar importación**. Se guarda y ejecuta Random Forest localmente. «Ver estudiantes» abre los resultados. Reimportar el mismo XLSX, CSV o ZIP no duplica estudiantes ni alertas.
4. En **Inicio** consulte los contadores y la distribución. En **Estudiantes** busque por nombre, abra un perfil y consulte su asistencia, competencias e historial. En **Alertas**, los casos altos aparecen primero. «Detalles del análisis» diferencia el modelo de las reglas.
5. Pulse **Atender** o abra **Seguimiento**. Registre tipo, responsable, fecha, observación y estado. Use «Ver / editar» para actualizar una acción; las versiones anteriores se conservan. No se inventan intervenciones ni se marcan como realizadas automáticamente.

Para explicar el algoritmo, abra **Herramientas → Detalles técnicos**. Allí están las métricas realmente calculadas, la descarga de evaluación y el escenario de la tesis, identificado como referencia ficticia independiente.

## Inicio local, sin internet

Desde la carpeta del proyecto, con el entorno local ya instalado y preparado:

```powershell
& ./scripts/start_course.ps1
```

Para reiniciar los dos servicios de este proyecto:

```powershell
& ./scripts/start_course.ps1 -Restart
```

El frontend compilado se sirve en 1420 y Flask en 5000, ambos sobre `127.0.0.1`. Excel, SQLite, inferencia, seguimiento y reportes no usan servicios externos. El script no descarga paquetes. Los entornos `.venv`, `.venv-v3`, Node y `node_modules` están preparados en este equipo. No se genera instalador EXE en esta entrega.

## Reproducir la preparación

Los originales integrados están en `backend-sidecar/resources/demo120/`. El modelo de demostración se guarda por separado en `backend-sidecar/private/demo120/model.joblib`; V3 institucional mantiene su archivo y manifiesto anteriores.

```powershell
& .venv-v3/Scripts/python.exe scripts/train_demo120.py --source backend-sidecar/resources/demo120/Dataset_Simulado_120.xlsx
$env:VITE_API_BASE='http://127.0.0.1:5000'
npm.cmd run build
& .venv/Scripts/python.exe scripts/prepare_academic_demo.py --database backend-sidecar/private/demo-entrega/demo.db --credentials backend-sidecar/private/demo-entrega/acceso-demo.txt --import
& ./scripts/start_course.ps1 -Restart
```

La preparación autentica la cuenta local existente, crea sólo el contexto 2026 de los cinco grados si falta y utiliza el importador público para incorporar los datos sintéticos. No cambia contraseñas ni roles. Conserva un respaldo privado previo a la migración en `backend-sidecar/private/backups/curso-2026-11-28/antes.db`.

## Separación y conservación

- «Institucional» conserva los registros anteriores y sus permisos. Un identificador no puede sobrescribirse cambiando de institucional a demostración o viceversa.
- El conjunto del curso usa una huella de las variables y códigos del Excel. La demostración preparada cuenta sus 120 estudiantes, sin sumar ejemplos anteriores.
- Los ejemplos anteriores siguen almacenados y son consultables por el servicio con `tipo_datos=demostracion&conjunto=anteriores`. No se borran para preparar el curso.
- Las identidades ficticias son metadatos de presentación. El worker recibe únicamente once variables numéricas; nunca nombres, identificadores, etiquetas ni resultados de la hoja de referencias.
- El adaptador académico anterior por áreas permanece en las opciones secundarias de Importar datos. No se declara compatibilidad universal con SIAGIE.

## Pruebas y caracteres

La suite Python conserva las pruebas anteriores y añade las del curso. `scripts/smoke_academic_demo.mjs` verifica el flujo con XLSX/CSV/ZIP, nombres con tildes, inferencia real, búsqueda, contadores, seguimiento editable, historial, permisos y móvil. `VERIFY_COURSE_RESTART=1` compara nombres, predicciones y acciones después de arrancar de nuevo ambos servicios. Los sockets externos del backend y las solicitudes externas del navegador se bloquean durante la prueba.

El Excel contiene correctamente las tildes: por ejemplo, Lucía y Sánchez son Unicode válidos. Se revisó la serialización UTF-8 y se probó «Orientación académica». Los textos nuevos se guardan y recuperan sin sustituciones. Si una nota anterior contiene mojibake recuperable, se corrige sólo su representación y se conserva el texto original accesible. Los caracteres ya perdidos no se inventan: la edición autorizada conserva la versión anterior. No se borran notas para esconder un fallo.
