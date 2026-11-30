# Motor híbrido de alertas

Componentes separados: `rf` (puntuación, versión V3-B1, clasificación y umbral 0.40), `reglas` (nivel y motivos), `nivel_final`. Una clasificación RF de continuidad nunca cancela una señal fuerte escolar. RF en alerta eleva el nivel final a ALTO; de lo contrario se conserva el nivel de reglas. Faltantes esenciales producen INFORMACIÓN INSUFICIENTE. La falta de artefacto produce indisponibilidad explícita de RF y conserva las reglas calculables.

Reglas iniciales propuestas para demostración, NO umbrales normativos: bajo rendimiento si al menos 25% de competencias registradas están en C; inasistencia prolongada si falta al menos 20% de días del bimestre o tiene una secuencia registrada de al menos cinco faltas. Su propósito es mostrar criterios entendibles; requieren validación y aprobación institucional antes de uso decisorio. Se configuran con `app.config['SIAGIE_V3_RULES']`, claves `proporcion_C`, `porcentaje_faltas`, `consecutivas`.

Bajo rendimiento e inasistencia prolongada → ALTO. Solo una de las señales → MEDIO. Ninguna → BAJO. Se usa el máximo consecutivo realmente registrado; no se inventan fechas diarias para reconstruirlo. Días registrados corresponden al bimestre, no a un denominador anual supuesto. Faltas no pueden superar esos días; el máximo consecutivo no puede superar faltas del bimestre.

Solo se calculan faltas acumuladas faltantes si la secuencia B1…Bn del mismo estudiante/año está completa dentro del archivo. Se compara la suma con cualquier acumulado declarado y se rechazan discrepancias. Una secuencia incompleta no autoriza rellenar el acumulado ni suponer días de periodos anteriores.

La escala vigesimal provisional configurable usa 0–10 C, 11–14 B, 15–17 A, 18–20 AD. `normalize_grade` acepta rangos alternativos; `SIAGIE_V3_RANGES` los aplica en importación. No es equivalencia normativa para 2027. La columna opcional `notas_vigesimales` contiene notas originales separadas por punto y coma; se preservan valor original, escala y categoría. Solo alimentan reglas: RF queda deshabilitado para esa observación. Conteos literales sin notas originales permanecen como conteos, sin inventar calificaciones de áreas.

La reincorporación posterior no elimina retrospectivamente un abandono confirmado; tampoco es predictor. Las columnas de desenlaces no aparecen en el dashboard docente como hechos futuros.
