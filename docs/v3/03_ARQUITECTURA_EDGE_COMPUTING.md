# Arquitectura Edge Computing

React/Tauri → Flask en loopback → validación Excel y SQLite → proceso Python V3 local → resultado híbrido → dashboard y reportes. No se utilizan APIs de IA, almacenamiento remoto ni conexión permanente. El worker bloquea conexiones de socket; recibe solo once números por observación y devuelve puntuaciones.

Preparación con conectividad, desde la raíz:

```powershell
py -3.12 -m venv .venv
& .venv/Scripts/python.exe -m pip install -r backend-sidecar/requirements.lock.txt
py -3.12 -m venv .venv-v3
& .venv-v3/Scripts/python.exe -m pip install -r backend-sidecar/requirements-v3.lock.txt
npm.cmd ci
npm.cmd run build
& .venv/Scripts/python.exe scripts/install_v3.py 'C:/Users/ADM/Downloads/Huacalle_Predic_V3_Excel_Entrenado_Reproducible.zip'
```

Prepare ruedas con `pip download -r ... -d wheelhouse` para cada entorno si necesita instalar sin red en otro equipo compatible; instale allí con `--no-index --find-links wheelhouse`. Transporte también el frontend compilado y los entornos/dependencias preparados para ese equipo; no copie un venv entre rutas y máquinas suponiendo que es portable.

Ejecución sin internet:

```powershell
$env:PREDICTEDU_AUTH='1'
& .venv/Scripts/python.exe backend-sidecar/app.py
# En otra terminal, con node_modules previamente instalado:
npm.cmd run preview -- --host 127.0.0.1
```

Abra la dirección local que muestre Vite. Para escritorio se conserva `npm.cmd run tauri dev` en el entorno preparado; no se certificó un instalador nativo. `SIAGIE_V3_PYTHON` y `SIAGIE_V3_MODEL` permiten rutas absolutas alternativas al intérprete y artefacto locales. Se reutilizan las cuentas reales y las secciones de la institución: provisionamiento descrito en `../SIAGIE.md`.

Proteja base, archivos originales, modelos y clave de sesión con permisos del sistema y copias privadas. No habilite autenticación desactivada en operación. El servidor Vite deniega originales y directorios privados. No se registran nombres o DNI en los nuevos logs. Se preservan UUID, hashes y referencias de auditoría. Un equipo compartido también requiere control de acceso del sistema operativo.
