"""Publica solo evidencia agregada y fixtures de pruebas, nunca registros escolares."""
import argparse
import json
from pathlib import Path


def dump(value):return json.dumps(value,indent=2,ensure_ascii=False)


def build(folder,destination):
    folder=Path(folder);destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    report=json.loads((folder/'audit_search.json').read_text(encoding='utf-8'))
    if report['source_sha256']!='32571e1726e61c54497f3440dbb179397347a581c0f709c0a40baf55e9132fd8':
        raise ValueError('El texto de esta entrega corresponde al dataset auditado 27/11; revise la documentación antes de usar otra fuente.')
    bench=json.loads((folder/'benchmark.json').read_text(encoding='utf-8'))
    physical=folder/'functional-physical.json'
    functional=json.loads((physical if physical.exists() else folder/'functional.json').read_text(encoding='utf-8'))
    if (folder/'physical_offline.json').exists():
        (destination/'physical_offline.json').write_text((folder/'physical_offline.json').read_text(encoding='utf-8-sig'),encoding='utf-8')
    public={k:report[k] for k in ['rows','students','student_years','positive_student_years','positive_rows','by_year',
             'missing','verification','duplicates','conflicting_student_years','invalid_rows','source_sha256','features','derived_features',
             'partitions','versions','seed','base_v3_on_v2','base_v3_hybrid_on_v2','rules_only_on_v2','operational_decision','elapsed_seconds']}
    public['scenarios']={name:{k:value for k,value in result.items() if k!='false_negatives'} for name,result in report['scenarios'].items()}
    (destination/'metricas_agregadas.json').write_text(dump(public),encoding='utf-8')
    (destination/'validacion_todos_experimentos.json').write_text(dump(report['validation_experiments']),encoding='utf-8')
    (destination/'rendimiento.json').write_text(dump(bench),encoding='utf-8')
    (destination/'pruebas_funcionales.json').write_text(dump(functional),encoding='utf-8')
    docs={
    '01_Auditoria_Repositorio.md':'''# Auditoría de la versión de entrega

Rama `codex/entrega-diciembre-2026`, 27 de noviembre de 2026. Se mantienen React/Vite, Flask, SQLite y Tauri; no se creó otra aplicación. `src/V3Panel.jsx` consume `/api/siagie/v3`, cuyos registros son seudonimizados. El importador tradicional continúa separado en `siagie/parser.py` y sus reportes Excel/PDF se conservan. El modelo operativo original está en `backend-sidecar/private/v3/model.joblib`; utiliza sklearn 1.8.0 en `.venv-v3`, separado del backend 1.5.2. El dataset, modelos candidatos y originales no se versionan.

Implementado y comprobado: autenticación, importación Excel con preview y confirmación, validación, inferencia V3 real, reglas alto/medio/bajo, motivos, alcance por sección, reporte CSV, persistencia entre procesos y recuperación de archivos corruptos. Evidencia PF-01..12 (12 aprobadas, incluyendo desconexión física) en `pruebas_funcionales.json` y prueba de navegador con bloqueo de solicitudes externas. La existencia del código no se usa como prueba de aprobación.

Parcialmente implementado: RF temprano solo B1, compatibilidad de escala vigesimal solo para reglas, funcionamiento offline verificado con sockets y solicitudes externas bloqueados. No verificable todavía: validación prospectiva independiente, evidencia documental individual de cada etiqueta Confirmado y todos los diseños PDF SIAGIE oficiales. No implementado en esta entrega: instalador nativo autónomo; la versión web local compilada evita introducir un empaquetado complejo.

Correcciones: se retiraron del login credenciales de demostración que no correspondían a la base real. Se añadieron fecha y origen de alerta, versiones de reglas/normalización y alias explícitos de score/predicción/reglas/final, preservando el contrato anterior. La fecha se conserva al reimportar iguales valores. Los candidatos no se promocionaron automáticamente al perder el positivo retrospectivo.
''',
    '02_Auditoria_Dataset.md':'''# Auditoría del dataset V2

Fuente: `dataset_desercion_bimestral_ampliado-v2.xlsx`, ZIP autorizado del 27/11/2026. Hash y conteos en `metricas_agregadas.json`. Los originales no se modificaron. 218 filas estudiante-bimestre, 60 personas seudonimizadas, 64 estudiante-año; 10 positivos estudiante-año y 20 filas bimestrales positivas. Estas cantidades no equivalen entre sí ni prueban por sí solas 10 eventos independientes documentados.

Años: 2023=78 filas, 2024=84, 2025=56. No hay duplicados exactos por ID/año/bimestre, inconsistencias de acumulados detectadas por el validador ni conflictos de etiqueta/mes entre periodos del mismo estudiante-año. Las once características predictoras no tienen vacíos. `mes_desercion` está ausente en 198 filas; no se convierte ese vacío en mes cero o continuidad. Hay dos valores ausentes de reincorporación posterior, que no se utilizan como predictores. Los 218 estados dicen Confirmado: se conserva el valor, sin atribuirle verificación documental independiente.

No hay nombres, DNI, estado de matrícula ni constancias de traslado en el esquema. La repitencia previa es predictor, nunca etiqueta de abandono. No se puede verificar distinción entre traslado, abandono intraanual y no matrícula posterior sin evidencia institucional adicional. Los positivos B1 admitidos deben tener un mes conocido posterior al corte conservador de mayo. Los otros bimestres quedan fuera de este experimento para no mezclar horizontes ni observaciones posteriores al evento; se conservan en el archivo original.

Los faltantes, exclusiones por fila y análisis individual de falsos negativos permanecen en `../private-data/entrega-resultados/audit_search.json`. No se exponen identificadores de casos en la documentación pública. Para seguimiento del evento real y de reincorporaciones se requiere mantener evidencia institucional privada: reincorporación no cambia retrospectivamente una etiqueta positiva.
''',
    '03_Entrenamiento_Random_Forest.md':'''# Entrenamiento reproducible de Random Forest

Ejecutar con `.venv-v3/Scripts/python.exe backend-sidecar/ml_models/optimize_delivery.py --data ../private-data/entrega-2026-11-27/dataset_desercion_bimestral_ampliado-v2.xlsx --out ../private-data/entrega-resultados --base-model backend-sidecar/private/v3/model.joblib`. Se necesitan dependencias de `backend-sidecar/requirements-v3.lock.txt`; no se instala ni entrena al iniciar la aplicación.

Se comparó el artefacto V3 existente y 18 configuraciones reajustadas: tres controles de ponderación (None, balanced, balanced_subsample) y 15 configuraciones de ParameterSampler, semilla 2026, un solo hilo por bosque. Se exploran 100/200/300/500 árboles; profundidad 3/5/8/12/None, splits 2/5/10, hojas 1/2/3/5, sqrt/log2, tres ponderaciones y bootstrap True/False. La búsqueda no es exhaustiva. No se aplicó SMOTE ni se duplicó ningún positivo de evaluación.

Once características originales, en orden: grado, faltas_bimestre, faltas_acumuladas, faltas_consecutivas_max, dias_clase_registrados, tardanzas_acumuladas, competencias_AD/A/B/C, repitio_anio_anterior. `siagie/features.py` añade proporciones C, B+C, faltas/días y cantidad de ausentes exclusivamente del corte B1. No transforma categorías literales en una escala numérica exacta. Denominador cero o faltantes produce NaN; el imputador mediano con indicadores se ajusta solo en entrenamiento dentro del pipeline. No hay tendencias artificiales B1 ni días, notas o justificaciones inventadas.

Los pipelines completos se guardan en el directorio privado, con hashes, parámetros y versiones. No son modelos operativos aprobados. Se conserva V3 porque los candidatos elegidos sin consultar 2025 no mejoraron su detección retrospectiva. Rollback: no hay sustitución que revertir; el manifiesto SHA-256 del artefacto operativo permanece igual. No instale un candidato cambiando su nombre: el worker exige el contrato V3 original.
''',
    '04_Validacion_Temporal.md':'''# Validación temporal y control de fuga

Unidad de análisis del experimento: estudiante-año en B1; fecha de corte conservadora no posterior a mayo, pendiente de confirmar calendarios exactos institucionales. Horizonte: abandono confirmado posterior al corte dentro del año, según etiqueta y mes suministrados. No se mezcla con el objetivo anual antiguo de no continuidad al siguiente año. Negativo significa únicamente etiqueta confirmada 0 del archivo; no se deduce de una celda vacía.

Se reserva primero 2025: 19 personas, un positivo. Entrenamiento 2023 sin personas del conjunto reservado: 22, cinco positivos. Validación 2024 excluye tanto personas de entrenamiento como reservadas: 19, dos positivos. Las tres particiones son disjuntas por persona. La generalización examinada es a nuevas personas de una cohorte posterior, no a periodos posteriores de alumnos conocidos. Antes de evaluar escenarios se congela la selección usando solo 2024; se reentrena con 43 observaciones 2023–2024 sin personas de 2025, siete positivas.

Los resultados 2025 YA se habían examinado: esta evaluación es retrospectiva y exploratoria. No es validación externa, ni una prueba final ciega. No hay conjunto final independiente nuevo. Mes de abandono, reincorporación, estado futuro y objetivo no entran en las características. El lector de inferencia elimina estas columnas antes de enviarlas a RF. No se usa partición aleatoria de filas bimestrales.

El cambio de lector del experimento V3 anterior ya estaba documentado. Este experimento V2 usa el Excel nuevo sin sustituir etiquetas ni reconstruir identidades. La comparación con el artefacto V3 existente es descriptiva: tampoco lo convierte en una validación independiente. Para una afirmación prospectiva se requiere una cohorte aún no examinada, calendario de corte y resultados individuales verificados.
''',
    '05_Optimizacion_Recall.md':'''# Optimización de recall y falsas alarmas

Se evaluaron nueve umbrales por cada una de 18 configuraciones: 162 resultados de validación completos, sin omitir ensayos desfavorables, en `validacion_todos_experimentos.json`. Umbrales .10, .15, .20, .25, .30, .35, .40, .45 y .50. Se selecciona máximo recall bajo el límite de FPR; empate por precisión y sencillez. FPR=FP/(FP+TN); la proporción de falsas alarmas entre alertas es FP/(TP+FP), diferente de FPR.

No existe un presupuesto institucional acordado. Se presentan escenarios exploratorios FPR máximo .10, .20, .30 y .50. `--max-fpr` y `--max-alerts` permiten un escenario acordado posteriormente; ninguno se aplica automáticamente al modelo operativo. El umbral sigue almacenado en cada selección y pipeline; V3 conserva .40.

Escenarios .10–.30 seleccionaron RF de 300 árboles, profundidad 4, hoja mínima 2, sin ponderación y umbral .50. En validación: TP=1, FN=1, FP=1, TN=16; recall .50, precisión .50, F1 .50. En retrospectiva 2025: TP=0, FN=1, FP=0, TN=18; recall=0, precisión=0 por convención sin alertas, F1=0.

Escenario .50: 200 árboles, profundidad sin límite, hoja 1, ponderación balanced, bootstrap False, umbral .45. Validación: TP=2, FN=0, FP=8, TN=9; recall=1, precisión=.20, F1=.3333. Retrospectiva: TP=0, FN=1, FP=2, TN=16; recall=0. El aumento de recall de validación no se sostuvo en el positivo reservado.

No se alcanzó una mejora defendible de recall con control de falsas alarmas. Se conserva V3 experimental, sin ocultar sus falsas alarmas. La meta de 80% no se obtiene modificando etiquetas, consultando 2025 para escoger otro umbral o cambiando a un algoritmo diferente.
''',
    '06_Resultados_Modelo.md':'''# Resultados reales y análisis de errores

En el Excel V2 ampliado, el artefacto V3 a .40 obtiene en 2025: TP=1, FN=0, FP=8, TN=10; matriz [[10,8],[0,1]], 19 personas, un abandono positivo. Recall=1; precisión=.111111; F1=.20; accuracy=.578947; balanced accuracy=.777778; especificidad=.555556; ROC-AUC=.777778; Average Precision=.20. Nueve alertas, ocho falsas: FDR=.888889 y FPR=.444444. Estas cifras difieren de la muestra anterior de seis personas: no se deben intercambiar.

En un test con un solo positivo, recall solo puede ser 0 o 1. No es evidencia suficiente de sensibilidad futura. Los escenarios elegidos en 2024 perdieron ese positivo en 2025. Matrices y métricas completas RF e híbrido, por escenario y partición, están en `metricas_agregadas.json`. Los resultados de entrenamiento no se presentan como prueba independiente.

Cada candidato tiene su análisis de falso negativo privado: ID seudonimizado, año/grado, corte, características disponibles, faltantes, puntuación, umbral, clasificación esperada y resultado confirmado. No se publican esos registros. La explicación es descriptiva de un patrón no aprendido en una muestra pequeña; no se atribuyen causas a notas o asistencia ni a importancias del bosque.

El híbrido V3 operativo obtiene TP=1, FN=0, FP=10, TN=8; recall=1, precisión=.090909, F1=.166667, once alertas. Añade dos falsas alarmas respecto al RF solo en esta muestra; no mejora su detección. Las reglas solas con ALTO positivo dan TP=0, FN=1, FP=4, TN=14. No se oculta este empeoramiento de precisión. Se evalúa el híbrido con ALTO como clase positiva por separado, manteniendo RF y reglas sin sumar probabilidades. Las reglas conservan ALTO con rendimiento bajo e inasistencia prolongada incluso si RF indica continuidad. MEDIO no se contabiliza automáticamente como abandono predicho. No se usa una métrica de reglas como si fuese de RF.
''',
    '07_Edge_Computing_Offline.md':'''# Edge Computing, desconexión y rendimiento

Arquitectura: frontend local → Flask loopback → Excel/SQLite locales → worker Python 1.8.0 y modelo local → alerta híbrida y reportes locales. No utiliza APIs de IA ni servicios cloud obligatorios. Dependencias deben instalarse antes de desconectar; interfaz web no significa dependencia de la nube.

Pruebas ejecutadas: el proceso de prueba y el worker bloquearon sockets externos; el navegador bloqueó solicitudes no localhost. Además se ejecutó `scripts/test_physical_offline.ps1` con permisos elevados autorizados: deshabilitó el único adaptador físico activo, comprobó que no quedaban adaptadores físicos Up y ejecutó PF-01..12 con RF, SQLite, importación y reportes reales. Las doce pruebas aprobaron. La red se restauró en finally al terminar. `physical_offline.json` y `pruebas_funcionales.json` son evidencias de esa ejecución, sin datos individuales.

El primer intento dentro de la sesión sin token administrador registró WINDOWS_ADMIN_REQUIRED y no cambió adaptadores; después se completó con ejecución elevada. No se presenta el bloqueo inicial como aprobación. Para reproducir la prueba física, abrir PowerShell como administrador y ejecutar `scripts/test_physical_offline.ps1`; utiliza una SQLite temporal y restaura adaptadores al terminar. No requiere desactivar autenticación ni modificar la base institucional. La prueba de interfaz con navegador se realizó aparte; no se afirma que se manipuló el navegador durante la desconexión física.
Benchmark real: cinco repeticiones, 64 registros B1 extraídos del Excel autorizado. Modelo ya cargado: inferencia promedio un alumno 35.52 ms, lote 37.02 ms. Lectura y validación de las 218 filas: 96.90 ms. Carga de modelo: 74.59 ms. Proceso aislado completo de lote: 2671.21 ms; incluye arranque frío del intérprete. Serialización CSV en memoria: .152 ms; no equivale a exportación HTTP o escritura de disco. Memoria aproximada del benchmark: 118.01 MiB, pico 118.30 MiB, sin sumar el worker. Hardware Windows 11 AMD64, Intel Family 6 Model 151, 20 procesadores lógicos. No se extrapolan estos tiempos a otro hardware.

`rendimiento.json` incluye medias, medianas y máximos, equipo y alcance. PF-08 mide aparte la exportación HTTP en el cliente Flask; no la confunda con la serialización CSV. El aislamiento de versiones añade latencia, pero se mantiene para reducir riesgos de estabilidad antes del 2 de diciembre. No se introdujo un servidor nuevo para ahorrar milisegundos.
''',
    '08_Pruebas_Funcionales.md':'''# Evidencia funcional PF-01 a PF-12

`pruebas_funcionales.json` es evidencia estructurada de ejecución real: objetivo, datos, procedimiento, esperado, observado y estado por prueba. No son respuestas predeterminadas. Se usan únicamente fixtures sintéticos en una SQLite temporal y el artefacto V3 real, nunca se instalan alumnos ficticios en operación. El proceso de pruebas bloquea conexiones externas.

PF-01 autenticación válida; PF-02 lectura XLSX; PF-03 duplicados, faltantes y faltas imposibles; PF-04 conteos académicos; PF-05 RF real; PF-06 BAJO/MEDIO/ALTO vía observaciones importadas B2 (reglas, sin fingir RF B2); PF-07 motivos/origen; PF-08 CSV autenticado; PF-09 flujo con sockets bloqueados; PF-10 arranque Flask en otro proceso con el mismo archivo SQLite; PF-11 solicitud sin token rechazada; PF-12 archivo corrupto controlado y servicio disponible después. Las doce pruebas funcionales se aprobaron también con el adaptador físico activo deshabilitado por el script autorizado. El primer intento sin permisos quedó bloqueado y se conserva por separado; no se confunde con la ejecución física posterior aprobada. El alcance de PF-09 y el paso físico no ejecutado se distinguen en el documento 07.

Ejecutar: `.venv/Scripts/python.exe scripts/verify_delivery.py ../private-data/entrega-resultados/functional.json`. Suite de regresión completa: `.venv/Scripts/python.exe -m pytest -q --tb=short`. Suite observada: 139 pruebas aprobadas, un aviso de deprecación de ReportLab, sin fallos ni omisiones. Navegador V3 y SIAGIE tradicional aprobados con red externa bloqueada. Compilación: `npm.cmd run build`. Compatibilidad: `pip check` por separado en `.venv` y `.venv-v3`. No hay necesidad de reentrenar para estas pruebas.

Los artefactos y entornos privados deben estar instalados para ejecutar la integración real; un test omitido por falta de modelo no se cuenta como aprobación. El navegador usa `tests/serve_ui_fixture.py --test-fixtures`, Vite puerto 5179 y `scripts/smoke_siagie.mjs`; las capturas de prueba se guardan en `tmp/ui`, no son alumnos reales ni resultados experimentales.
''',
    '09_Manual_Demostracion.md':'''# Manual de instalación y demostración para el jurado

Instalación inicial con red desde la raíz del repositorio:

```powershell
py -3.12 -m venv .venv
& .venv/Scripts/python.exe -m pip install -r backend-sidecar/requirements.lock.txt
py -3.12 -m venv .venv-v3
& .venv-v3/Scripts/python.exe -m pip install -r backend-sidecar/requirements-v3.lock.txt
npm.cmd ci
npm.cmd run build
& .venv/Scripts/python.exe scripts/install_v3.py 'C:/Users/ADM/Downloads/Huacalle_Predic_V3_Excel_Entrenado_Reproducible.zip'
```

Para otra máquina sin internet, preparar previamente wheelhouse con `pip download` de ambos archivos lock, paquetes npm/frontend compilado, Node y Python compatibles. Instalar ruedas con `--no-index --find-links`. No suponer que copiar una carpeta venv entre equipos equivale a un instalador.

Arranque preparado y sin red: `powershell -ExecutionPolicy Bypass -File scripts/start_offline.ps1 -Open`. Alternativa: `.venv/Scripts/python.exe backend-sidecar/app.py` y, en otra terminal, `npm.cmd run preview -- --host 127.0.0.1 --port 1420 --strictPort`. Abrir http://127.0.0.1:1420/. El script de arranque usa procesos ocultos, no modifica contraseñas ni inicia entrenamiento. Use su cuenta institucional existente; las credenciales no están publicadas en la interfaz ni en esta guía.

La demo privada de esta entrega ya está preparada en `backend-sidecar/private/demo-entrega`; sus credenciales se guardan exclusivamente en `acceso-demo.txt`, ignorado por Git. La base contiene observaciones B1 del archivo autorizado. No vuelva a crearla sobre la misma carpeta. Para preparar otra demo separada con registros reales seudonimizados autorizados: ejecutar `.venv/Scripts/python.exe scripts/prepare_private_demo.py --data ../private-data/entrega-2026-11-27/dataset_desercion_bimestral_ampliado-v2.xlsx --folder backend-sidecar/private/demo-entrega`. Solicita contraseña de al menos 12 caracteres, crea la cuenta `demo_huacalle`, secciones reales derivadas del archivo y Excel B1 separados por año/grado sin columnas futuras. Nunca sobrescribe una demo existente. Configure `PREDICTEDU_DB_PATH` a la ruta ABSOLUTA de `demo.db` antes de iniciar Flask. No mezcle esta base con la institucional. Los registros de demostración son privados, no fixtures inventados; no publique esos Excel.

Guion: iniciar sesión → Detección SIAGIE → seleccionar sección autorizada → cargar Excel privado correspondiente al año/grado → previsualizar filas → confirmar → mostrar puntuación RF, umbral .40 y reglas separadas → abrir identificador y gráficos → consultar motivos, origen y fecha → exportar reporte → explicar métricas retrospectivas y falsas alarmas → desconectar Wi-Fi/cable manualmente → repetir con otro archivo local → reiniciar backend y comprobar persistencia.

Errores comunes: conexión rechazada: comprobar puertos 5000/1420 y procesos; faltan secciones: provisionar o preparar demo separada; modelo incompatible: instalar artefacto original y usar `.venv-v3` sklearn 1.8.0, no el intérprete Flask 1.5.2; año/grado distinto: seleccionar la sección correcta; datos incompletos: completar solo con evidencia; otro bimestre o escala nueva: RF no disponible, reglas continúan. No bajar el umbral mirando el test para forzar un resultado.

Versión lista para demostrar en este equipo preparado: flujo web local. No se promete instalador Tauri autónomo; no se añadió empaquetado complejo antes de la fecha límite.
''',
    '10_Limitaciones_Tesis.md':'''# Limitaciones científicas y de entrega

Título conservado: «Implementación de un sistema predictivo basado en Machine Learning y Edge Computing para la detección temprana de la deserción escolar en la I.E.I. N.º 32857 de Huacalle – Huánuco».

Tamaño pequeño: solo dos positivos en validación y uno en retrospectiva 2025 tras separación por persona. El recall 100% de V3 significa 1/1, con ocho falsas alarmas de nueve alertas en el Excel ampliado. Las configuraciones escogidas válidamente no detectaron ese positivo; no se alcanzó mejora defendible de recall >=80%. No se ocultan candidatos, resultados desfavorables ni falsos negativos. Las etiquetas se conservaron sin sobremuestreo de prueba.

2025 ya se examinó: sin validación externa o holdout nuevo. No hay calibración demostrada, presupuesto de alertas acordado ni aprobación pedagógica normativa de los umbrales de reglas. Las notas numéricas usan correspondencia técnica provisional y no habilitan por sí solas RF validado en otra escala. No hay campos de traslado/fecha exacta de observación para verificar independientemente todos los eventos; deben contrastarse con SIAGIE y dirección.

La inferencia temprana validada experimentalmente se limita a B1; no se mezcló con el modelo anual antiguo. No hay notas/justificaciones/asistencia diaria inventadas. La falta de un predictor se conserva y se explica como insuficiencia cuando corresponde. Reglas y RF son apoyo de seguimiento, nunca decisiones automáticas de retiro, sanción o exclusión.

Para el 2 de diciembre: demostrables login, Excel, RF local real, alertas y motivos, reportes, auditoría y persistencia. La desconexión física ya fue verificada en este equipo y debe repetirse en el equipo de exposición. Pendientes: comprobación de todas las plantillas PDF oficiales, validación prospectiva, calibración y consenso de capacidad de seguimiento. Sigue pendiente corregir avisos de dependencias npm previamente documentados antes de distribuir producción y verificar un instalador nativo. Nada se publicó a GitHub ni se desplegó como parte de esta tarea.
'''}
    for name,text in docs.items():(destination/name).write_text(text,encoding='utf-8')
    print('Documentos generados:',len(docs),'sin identificadores escolares.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--results',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('docs/entrega'))
    a=p.parse_args();build(a.results,a.out)
