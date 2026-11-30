# Auditoría del repositorio

Fecha: 24 de noviembre de 2026. Rama `codex/random-forest-v3`, sobre la integración SIAGIE anterior. React/Vite en `src`, escritorio Tauri en `src-tauri`, Flask local en `backend-sidecar/app.py`, SQLite con autenticación Bearer y roles en `auth_guard.py`. El cliente usa exclusivamente `127.0.0.1:5000` para el flujo escolar.

La importación previa está en `siagie/parser.py`, `routes.py`, `store.py`; conserva bimestres y finales sin inventar asistencia. El entrenamiento anual verificable sigue en `ml_models/train_historical.py`; su inferencia operativa permanece bloqueada. El pickle heredado de datos ficticios no se carga.

V3 incluye un artefacto serializado B1, once predictores ordenados y un pipeline con imputación mediana y Random Forest. Su versión sklearn es 1.8.0; el backend usa 1.5.2. Se aisló V3 en otro intérprete local en vez de deserializarlo en un entorno incompatible. Se mantuvieron Flask, React, SQLite, los módulos anteriores y `/api/predict`.

Los nuevos registros seudonimizados se guardan en `siagie_v3_records`, migración 7. No se convierten sus identificadores en nombres de alumnos. Se reutilizan `siagie_imports`, auditoría y las secciones institucionales autorizadas. La revisión y confirmación son separadas y transaccionales.

No se identificaron APIs remotas necesarias para este flujo. La instalación inicial requiere dependencias; su ejecución posterior es local. La compilación Tauri nativa y una distribución instalable para equipos limpios requieren aceptación adicional. Los ocho avisos npm previamente documentados siguen pendientes de actualización; esta integración no certifica una distribución de producción.
