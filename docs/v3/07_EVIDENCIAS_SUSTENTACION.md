# Evidencias para sustentación

Resultados observados: 133 pruebas aprobadas, compilación React correcta y comprobación de navegador V3 y SIAGIE anterior aprobada, sin errores de JavaScript. Capturas de la base desechable: `tmp/ui/siagie-desktop.png` y `siagie-mobile.png`. Las imágenes contienen únicamente fixtures de pruebas, nunca deben presentarse como alumnos reales ni como métricas experimentales.

Demostración con la base institucional: iniciar sesión, cargar un archivo real autorizado sin etiquetas, seleccionar su sección, mostrar la revisión de filas, confirmar, explicar puntuación V3/umbral/reglas, abrir evolución y exportar. No muestre públicamente nombres o identificadores individuales: use fixtures exclusivamente de pruebas para una exposición pública.

Evidencia reproducible privada: `../private-data/v3-reproduced/resumen.json`, `metricas.csv` y `verificacion_integracion.json`. La verificación informa métricas iguales a las del ZIP y puntuaciones coincidentes con el artefacto original. Su proceso principal y el worker bloquean sockets durante inferencia. Los originales del ZIP y ambos Excel adjuntos permanecen sin modificar.

Para probar el navegador con una base desechable: ejecutar `tests/serve_ui_fixture.py --test-fixtures` y Vite en puerto 5179; ejecutar `scripts/smoke_siagie.mjs` con `V3_FIXTURE` apuntando a un Excel sintético de pruebas. El script bloquea solicitudes del navegador fuera de localhost y comprueba tanto la nueva carga V3 como la carga SIAGIE anterior. Las capturas de fixtures van a `tmp/ui`, ignorado por Git. Nunca arranque el servidor de fixtures con una base escolar real.

Límites que deben exponerse: seis casos de test, un positivo, cuatro falsas alarmas, falta de calibración, validez experimental solo B1 y notas literales, umbrales de reglas propuestos y no normativos, y ausencia de validación prospectiva. Se necesita evaluación institucional de falsos positivos, nuevos años y seguimiento de resultados. Una reincorporación no vuelve falsa automáticamente una deserción previa verificada.

Archivos de implementación: `siagie/v3.py` (contrato, validación, reglas y cliente de proceso); `v3_worker.py` (inferencia aislada); `v3_routes.py` (importación, persistencia y reportes); migración 7 en `db_setup.py`; registro del blueprint en `app.py`; `V3Panel.jsx` integrado en `SiagiePanel.jsx`; `requirements-v3.lock.txt`; instalador y verificador en `scripts`; reproducción en `ml_models/reproduce_v3.py`; regresiones en `tests/test_v3.py`. El artefacto y datasets no forman parte del commit.
