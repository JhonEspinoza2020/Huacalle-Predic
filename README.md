# PredictEdu / Edge-PRIDE

Entrega del 2 de diciembre: [auditoría y evidencias](docs/entrega/01_Auditoria_Repositorio.md), [resultados auténticos de optimización](docs/entrega/06_Resultados_Modelo.md) y [manual de demostración local](docs/entrega/09_Manual_Demostracion.md). Se conserva V3 experimental; los candidatos no se promovieron al perder el positivo de la evaluación retrospectiva.

La integración experimental [Random Forest V3](docs/v3/06_MANUAL_USUARIO.md) incluye importación Excel bimestral, inferencia local aislada, alertas híbridas y [métricas reproducidas](docs/v3/05_PRUEBAS_Y_METRICAS.md). Para instalar el artefacto privado y ejecutar sin internet consulte [la arquitectura y los comandos](docs/v3/03_ARQUITECTURA_EDGE_COMPUTING.md).

Sistema de predicción de **riesgo de deserción escolar** para la I.E.I. N° 32857 — Huacalle.

**Stack:** Tauri 2 + React + Vite (interfaz) · Flask + scikit-learn (motor local) · SQLite (preparado)

---

## Documentación principal

| Documento | Descripción |
|-----------|-------------|
| **[MAPEO.md](./MAPEO.md)** | **Mapeo completo de todos los procesos** del software (arquitectura, APIs, ML, SIAGIE, BD, diagramas) |
| **[docs/ROADMAP-FASES.md](./docs/ROADMAP-FASES.md)** | **Plan por fases 6–14** — uso de las 23 tablas y extensiones |
| **[documentacion/iso/](./documentacion/iso/)** | **Cumplimiento ISO 9001, 25010, 29119 y 27001** — SGC, calidad software, pruebas y seguridad |
| [documentacion/](./documentacion/) | Marco del proyecto y estado del arte |
| [tests/caja-negra/ejemplos-curl.md](./tests/caja-negra/ejemplos-curl.md) | Pruebas del API con curl/PowerShell |

---

## Requisitos

- [Node.js](https://nodejs.org/) (LTS)
- [Python](https://www.python.org/) 3.10+
- [Rust](https://rustup.rs/) (`rustup`)
- [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) — carga de trabajo **Desarrollo para el escritorio con C++**
- WebView2 (suele venir en Windows 11)

---

## Inicio rápido

### Opción A — Script automático

```powershell
cd c:\Users\Luz\Desktop\PredictHuacalle-main
.\start_dev.bat
```

### Opción B — Dos terminales (recomendado)

**Terminal 1 — Motor Python (puerto 5000):**

```powershell
.\venv\Scripts\Activate.ps1
python .\backend-sidecar\app.py
```

**Terminal 2 — App de escritorio:**

```powershell
npm install
npm run tauri dev
```

### Modelo de IA y configuración institucional

El entrenamiento requiere datos históricos y vinculaciones individuales reales mediante argumentos explícitos. Siga [docs/SIAGIE.md](docs/SIAGIE.md) para provisionar cuentas, importar notas y reproducir el experimento. El modelo heredado con datos ficticios no se carga y Random Forest sigue deshabilitado para uso operativo.

### Base de datos (opcional, creación del archivo)

```powershell
python .\backend-sidecar\app.py
```

---

## Verificar que todo funciona

| Comprobación | URL / acción |
|--------------|--------------|
| Motor Flask | [http://127.0.0.1:5000/api/status](http://127.0.0.1:5000/api/status) → `"status": "ok"`; ML puede estar deshabilitado |
| Interfaz | Ventana **edge-pride** / PredictEdu (Tauri) |
| Raíz `/` en navegador | 404 — **normal** (solo hay rutas `/api/*`) |

---

## Análisis con SonarQube

El proyecto ya incluye `sonar-project.properties`.

1. Genera reportes de pruebas/cobertura Python (opcional pero recomendado):

```powershell
pip install pytest pytest-cov
python -m pytest tests --junitxml=pytest-report.xml --cov=backend-sidecar --cov-report=xml:coverage.xml
```

2. Ejecuta Sonar Scanner desde la raíz:

```powershell
sonar-scanner `
  -Dsonar.host.url=http://localhost:9000 `
  -Dsonar.token=TU_TOKEN
```

> Si no usas cobertura por ahora, Sonar igual corre; solo no mostrará métricas de coverage.

---

## Estructura breve

```
src/                 → React (UI)
src-tauri/           → Tauri (ventana de escritorio)
backend-sidecar/     → Flask + ML + SQLite
MAPEO.md             → Mapeo de procesos (léelo primero para entender el sistema)
```

---

## Exportar MAPEO a PDF (opcional)

Con [Pandoc](https://pandoc.org/) instalado:

```powershell
pandoc MAPEO.md -o MAPEO.pdf --from markdown
```

O abre `MAPEO.md` en GitHub / Cursor / VS Code con vista previa Markdown (los diagramas Mermaid se renderizan en GitHub y en muchos visores).

---

## IDE recomendado

- [VS Code](https://code.visualstudio.com/) o Cursor
- Extensiones: [Tauri](https://marketplace.visualstudio.com/items?itemName=tauri-apps.tauri-vscode), [rust-analyzer](https://marketplace.visualstudio.com/items?itemName=rust-lang.rust-analyzer)

---

## Licencia y créditos

Proyecto académico — PredictHuacalle / Huacalle-Predic.
# Detección SIAGIE integrada

La pestaña **Detección SIAGIE** permite revisar e importar notas reales, conservar bimestres y cierre anual, evaluar indicadores pedagógicos y exportar reportes. Random Forest permanece bloqueado para uso operativo por insuficiencia de etiquetas individuales validadas. Consulte [instalación, uso, API, experimento real y limitaciones](docs/SIAGIE.md). Una instalación nueva requiere provisionar cuentas institucionales; no se crean alumnos ni credenciales de demostración al arrancar.
