# Pruebas y métricas

Verificación del 24 de noviembre de 2026: **133 pruebas aprobadas** en la suite completa (incluyen 27 casos V3). Un aviso de deprecación de ReportLab, sin fallos. `npm run build` correcto; `pip check` sin incompatibilidades en ambos entornos. La prueba de Edge pasó carga XLSX V3, evaluación real, persistencia y gráficos con tráfico externo bloqueado, además del flujo SIAGIE anterior, exportación PDF y ajuste móvil.

Se reprodujo el experimento con el Excel adjunto: 101 filas, 30 identificadores únicos; 34 registros B1 confirmados. Entrenamiento inicial 2023: 12 registros, 8 positivos. Validación 2024 exclusiva: 11, 5 positivos. Entrenamiento final 2023–2024 sin personas del test: 26, 14 positivos. Test 2025: 6, un positivo.

El umbral 0.40 se seleccionó con F2 de validación 2024, no con test. Se conservaron los parámetros del paquete. No hay personas de 2025 en el entrenamiento inicial 2023; la selección final excluye personas del test. Las columnas de desenlace y reincorporación no son características. Se conservaron cinco positivos B1 con reincorporación posterior documentada.

Resultados reproducidos del artefacto ORIGINAL con umbral .40: RF: TN=1, FP=4, FN=0, TP=1; recall=1.0, precisión=.20, F1=.333333. El híbrido con ALTO como clase positiva obtiene las mismas cifras en esta muestra. Las reglas solas con ALTO positivo: TN=3, FP=2, FN=1, TP=0, recall=0, precisión=0, F1=0. Esto no demuestra una mejora del híbrido sobre RF ni validez independiente más allá de estos seis registros. Las categorías MEDIO no se contaron como ALTO al calcular estas métricas.

A umbral .50 el RF original pierde el único positivo: TN=3, FP=2, FN=1, TP=0. No se modificó el umbral consultando estos resultados. Con un solo positivo, recall 100% significa únicamente 1/1 y no garantiza detección futura. Las etiquetas Confirmado son evidencia del archivo suministrado, no una auditoría independiente de las actas o del abandono.

Ejecutar desde la raíz:

```powershell
& .venv/Scripts/python.exe -m pytest -q --tb=short
npm.cmd run build
& .venv/Scripts/python.exe -m pip check
& .venv-v3/Scripts/python.exe -m pip check
& .venv-v3/Scripts/python.exe backend-sidecar/ml_models/reproduce_v3.py 'C:/Users/ADM/Downloads/dataset_desercion_bimestral_ampliado.xlsx' '../private-data/v3-reproduced'
& .venv-v3/Scripts/python.exe scripts/verify_v3.py 'C:/Users/ADM/Downloads/dataset_desercion_bimestral_ampliado.xlsx' '../private-data/v3' '../private-data/v3-reproduced'
```

El segundo comando de investigación requiere el ZIP extraído en el directorio privado indicado. `verificacion_integracion.json` contiene RF, reglas e híbrido separados; comparación exacta de métricas y de las puntuaciones guardadas (tolerancia al redondeo 1e-5), bloqueo de sockets y control de solapamiento de estudiantes. No contiene nombres ni identificadores individuales. Los CSV de investigación y las predicciones individuales siguen en el directorio privado.

Las pruebas V3 cubren el artefacto real, contrato sin etiquetas, duplicados, datos ausentes, secuencias incompletas, faltas inválidas, notas, escalas, reglas alto/medio/bajo, continuidad RF con regla fuerte, errores, exportación, idempotencia y autorización. Las pruebas públicas utilizan solo fixtures sintéticos; el test de artefacto se omite si no se ha instalado el ZIP privado. El test de integración privada requiere instalarlo.
