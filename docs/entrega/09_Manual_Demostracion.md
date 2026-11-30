# Manual de instalación y demostración para el jurado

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
