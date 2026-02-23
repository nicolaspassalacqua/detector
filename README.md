# Detector RTSP para Ferrohome (personas + autos)

Este proyecto detecta y cuenta personas y trafico vehicular desde una camara RTSP.
Genera eventos para analizar horarios pico y ayudarte a definir horario de apertura.

## Documentacion

- Instalacion: `docs/INSTALACION.md`
- Tecnica: `docs/TECNICO.md`
- Desarrollo: `docs/DESARROLLO.md`
- Usuario: `docs/USUARIO.md`

## 1) Requisitos

- Python 3.10+
- Una camara con URL RTSP
- Windows/Linux con acceso a la red de la camara

## 2) Instalacion

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 3) Configuracion

Edita `config.yaml`:

- `camera.rtsp_url`: URL RTSP real
- `counting.zone_polygon`: zona de conteo
- `runtime.show_window`: `true` para ver video, `false` para headless

### Zona (`zone_polygon`)

Se define como poligono de puntos `[x, y]`.

- Si usas valores `0.0 a 1.0`, son coordenadas normalizadas al tamano del frame.
- Si usas valores mayores a `1`, se interpretan como pixeles.

Ejemplo zona inferior (vereda/calle):

```yaml
zone_polygon:
  - [0.0, 0.45]
  - [1.0, 0.45]
  - [1.0, 1.0]
  - [0.0, 1.0]
```

## 4) Ejecutar detector

```bash
python src/run_detector.py
```

Salida:

- `data/events.csv`: eventos por entrada de objeto a la zona (`person`, `car`, `bus`, `truck`, `motorcycle`)
- `data/hourly_live.csv`: snapshots de conteo por hora durante la ejecucion

## 4.1) Ejecutar en segundo plano (Windows)

Iniciar en background:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_background.ps1
```

Detener:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/stop_background.ps1
```

Autoarranque al iniciar sesion:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_startup_task.ps1
```

Quitar autoarranque:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/uninstall_startup_task.ps1
```

Archivos de control:

- `data/daemon.pid`: PID del proceso en background
- `data/detector.log`: log del detector

## 5) Interfaz grafica moderna (Dashboard)

Lanza la interfaz web:

```bash
streamlit run src/dashboard.py
```

Desde la interfaz puedes:

- iniciar y detener el detector
- editar `config.yaml` (RTSP, umbrales, clases y zona)
- actualizar analisis de picos
- ver KPIs y graficos por hora y por dia
- descargar resumen horario y resumen diario

## 6) Analizar picos por script

```bash
python src/analyze_peaks.py
```

Genera:

- `reports/hourly_summary.csv`: tabla horaria consolidada
- `reports/daily_summary.csv`: consolidado dia a dia
- `reports/daily_hourly_summary.csv`: detalle por hora con columna de fecha
- `reports/daily/YYYY-MM-DD_hourly.csv`: archivo individual por cada dia
- `reports/insights.txt`: pico de personas, pico vehicular y sugerencia de horario de apertura

## 7) Notas tecnicas

- Modelo: YOLO preentrenado (`yolov8n.pt` por defecto)
- Tracking: ByteTrack para no contar varias veces el mismo objeto
- Conteo: se suma evento cuando un track entra a la zona (outside -> inside)

## 8) Sugerencia operativa

Deja correr el detector varios dias (idealmente 1-2 semanas) para tener patron real por dia de la semana.
Luego cruza los picos con ventas para decidir horario final.
