# Optimización de recall y falsas alarmas

Se evaluaron nueve umbrales por cada una de 18 configuraciones: 162 resultados de validación completos, sin omitir ensayos desfavorables, en `validacion_todos_experimentos.json`. Umbrales .10, .15, .20, .25, .30, .35, .40, .45 y .50. Se selecciona máximo recall bajo el límite de FPR; empate por precisión y sencillez. FPR=FP/(FP+TN); la proporción de falsas alarmas entre alertas es FP/(TP+FP), diferente de FPR.

No existe un presupuesto institucional acordado. Se presentan escenarios exploratorios FPR máximo .10, .20, .30 y .50. `--max-fpr` y `--max-alerts` permiten un escenario acordado posteriormente; ninguno se aplica automáticamente al modelo operativo. El umbral sigue almacenado en cada selección y pipeline; V3 conserva .40.

Escenarios .10–.30 seleccionaron RF de 300 árboles, profundidad 4, hoja mínima 2, sin ponderación y umbral .50. En validación: TP=1, FN=1, FP=1, TN=16; recall .50, precisión .50, F1 .50. En retrospectiva 2025: TP=0, FN=1, FP=0, TN=18; recall=0, precisión=0 por convención sin alertas, F1=0.

Escenario .50: 200 árboles, profundidad sin límite, hoja 1, ponderación balanced, bootstrap False, umbral .45. Validación: TP=2, FN=0, FP=8, TN=9; recall=1, precisión=.20, F1=.3333. Retrospectiva: TP=0, FN=1, FP=2, TN=16; recall=0. El aumento de recall de validación no se sostuvo en el positivo reservado.

No se alcanzó una mejora defendible de recall con control de falsas alarmas. Se conserva V3 experimental, sin ocultar sus falsas alarmas. La meta de 80% no se obtiene modificando etiquetas, consultando 2025 para escoger otro umbral o cambiando a un algoritmo diferente.
