# Resultados reales del modelo de demostración

Fuente: `Registro_Estudiantes` del Excel sintético aportado el 28 de noviembre de 2026. Hay 120 estudiantes únicos, 24 por grado, 80 etiquetas 0 y 40 etiquetas 1. Los nombres proceden exclusivamente de `Identidades_DEMO`. No se alteraron las etiquetas ni se usó `Referencias_Tesis` para entrenar.

## Compatibilidad de V3

Las once variables tienen el contrato esperado y los 120 casos corresponden a B1, por lo que V3 puede inferirlos. En el conjunto sintético completo produjo TP=37, TN=28, FP=52 y FN=3; precisión 41,57 %, recall 92,5 % y F1 57,36 %. Fueron 89 clasificaciones RF positivas y 93 alertas finales altas al incorporar reglas.

Esto motivó preparar un modelo sintético independiente, sin cambiar V3. No se presenta la comparación como un ensayo entre modelos: esta comprobación de V3 usa 120 casos externos sintéticos; el modelo nuevo se evalúa en una reserva de 30 casos.

## Modelo separado y reproducible

`RF-DEMO-120-B1` usa RandomForestClassifier con 300 árboles, profundidad máxima 5, mínimo 3 observaciones por hoja, `class_weight=balanced_subsample`, `random_state=20261128`, `n_jobs=1` y umbral fijo 0,50. Los parámetros y el umbral se fijaron antes de evaluar; no hubo búsqueda orientada a reproducir cifras de la tesis.

Se separaron por identificador 90 estudiantes de entrenamiento y 30 de evaluación, con estratificación de la etiqueta y semilla 20261128. Ningún identificador aparece en ambas particiones. Las variables son grado, conteos de asistencia, tardanzas, competencias por categoría y repitencia anterior. Se excluyen desenlace, mes de deserción, reincorporación, estado de verificación, nombres, códigos y referencias agregadas.

Resultados únicamente en los **30 estudiantes reservados**:

- TP: **7**; TN: **19**; FP: **1**; FN: **3**.
- Recall: **70,00 %**.
- Precisión: **87,50 %**.
- F1: **77,78 %**.
- Matriz, filas reales 0/1 y columnas predichas 0/1: `[[19, 1], [3, 7]]`.

Las métricas de entrenamiento no se presentan como evaluación. El panel muestra inferencias sobre los 120 estudiantes, incluyendo los 90 usados para entrenar; el perfil indica si el caso pertenece a entrenamiento o evaluación. La separación y las métricas completas se conservan en `modelo_demostracion.json`.

## Distribución operativa del conjunto completo

Las predicciones RF auténticas sobre los 120 casos producen **37 ALERTA y 83 CONTINUIDAD**. Con las reglas pedagógicas existentes, la alerta final queda en **66 alto, 34 medio y 20 bajo**. Entre los 66 altos hay 37 con RF y reglas y 29 sólo de reglas. Estas cantidades no son una matriz de evaluación ni una estimación de precisión del sistema completo.

Las reglas siguen usando competencias C ≥ 25 % y asistencia problemática cuando faltas/días ≥ 20 % o hay al menos cinco consecutivas. Ambas condiciones generan alto; una, medio. No se cambiaron para obtener una distribución visual deseada. Las cifras ficticias 54/42/24 de la tesis permanecen como referencia independiente.

## Límites y referencias

Los desenlaces son etiquetas inventadas y sus fechas de deserción están vacías. La reserva permite demostrar evaluación supervisada de etiquetas sintéticas; **no verifica un pronóstico temporal, validez institucional, causalidad ni calibración**. Los resultados no corresponden a estudiantes reales ni validan la tesis oficialmente.

El escenario de la tesis —TP 34, TN 72, FP 8, FN 6, recall 85 %, precisión 80,95 % y F1 82,93 %— se muestra con ese nombre y no sustituye los resultados anteriores. Sus estadísticas no se leen desde el entrenador ni se convierten en predicciones.

La inferencia y el entrenamiento se ejecutan con scikit-learn 1.8.0 en el entorno local aislado, con sockets externos bloqueados. V3 institucional mantiene su artefacto original, umbral 0,40 y métricas originales.
