# Cambios para la demostración académica

- Navegación: Inicio, Importar datos, Estudiantes, Alertas y Seguimiento. Configuración, indicadores anteriores, evaluación manual y detalles técnicos siguen en menús secundarios.
- Inicio: cuatro tarjetas, distribución y cinco alertas prioritarias. Cuenta estudiantes únicos y conserva el número de registros académicos como información secundaria cuando difiere.
- Tablas: nombres ficticios, búsqueda por nombre, filtros de grado/riesgo, colores consistentes y tarjetas adaptables en móvil. La puntuación, versión y reglas están en Detalles del análisis.
- Importación: XLSX de cuatro hojas, CSV del mismo conjunto y ZIP de XLSX. Identidades validadas por código/año/grado; referencias y etiquetas futuras excluidas de inferencia. Previsualización antes de confirmar y análisis local automático.
- Modelo sintético separado, partición 90/30 por estudiante y reporte de evaluación real. No se modifica Random Forest V3 ni se usan resultados agregados para ajustar salidas.
- Seguimiento: responsable, fecha, estado y observación; actualización con control de versión e historial inmutable. Sin intervenciones automáticas ficticias. Serialización UTF-8 y recuperación de representación mojibake sin borrar originales.
- Persistencia: migración aditiva 9; conservación del conjunto institucional y de ejemplos anteriores. La demostración del curso selecciona exclusivamente sus 120 estudiantes.
- Ejecución: script de inicio local y pruebas de arranque frío, reinicio y flujo con red externa bloqueada. Sin despliegue, publicación o instalador EXE.
