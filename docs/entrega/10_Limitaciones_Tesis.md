# Limitaciones científicas y de entrega

Título conservado: «Implementación de un sistema predictivo basado en Machine Learning y Edge Computing para la detección temprana de la deserción escolar en la I.E.I. N.º 32857 de Huacalle – Huánuco».

Tamaño pequeño: solo dos positivos en validación y uno en retrospectiva 2025 tras separación por persona. El recall 100% de V3 significa 1/1, con ocho falsas alarmas de nueve alertas en el Excel ampliado. Las configuraciones escogidas válidamente no detectaron ese positivo; no se alcanzó mejora defendible de recall >=80%. No se ocultan candidatos, resultados desfavorables ni falsos negativos. Las etiquetas se conservaron sin sobremuestreo de prueba.

2025 ya se examinó: sin validación externa o holdout nuevo. No hay calibración demostrada, presupuesto de alertas acordado ni aprobación pedagógica normativa de los umbrales de reglas. Las notas numéricas usan correspondencia técnica provisional y no habilitan por sí solas RF validado en otra escala. No hay campos de traslado/fecha exacta de observación para verificar independientemente todos los eventos; deben contrastarse con SIAGIE y dirección.

La inferencia temprana validada experimentalmente se limita a B1; no se mezcló con el modelo anual antiguo. No hay notas/justificaciones/asistencia diaria inventadas. La falta de un predictor se conserva y se explica como insuficiencia cuando corresponde. Reglas y RF son apoyo de seguimiento, nunca decisiones automáticas de retiro, sanción o exclusión.

Para el 2 de diciembre: demostrables login, Excel, RF local real, alertas y motivos, reportes, auditoría y persistencia. La desconexión física ya fue verificada en este equipo y debe repetirse en el equipo de exposición. Pendientes: comprobación de todas las plantillas PDF oficiales, validación prospectiva, calibración y consenso de capacidad de seguimiento. Sigue pendiente corregir avisos de dependencias npm previamente documentados antes de distribuir producción y verificar un instalador nativo. Nada se publicó a GitHub ni se desplegó como parte de esta tarea.
