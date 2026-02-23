# Documentacion Tecnica

## Arquitectura

El sistema se divide en 4 componentes:

1. `src/run_detector.py`
   - Captura RTSP con OpenCV.
   - Deteccion y tracking con YOLO + ByteTrack.
   - Conteo por entrada de objeto a zona (`outside -> inside`).
2. `src/analyze_peaks.py`
   - Consolida eventos.
   - Genera resumen horario y diario.
   - Genera insights de picos y horario sugerido.
3. `src/dashboard.py`
   - Interfaz Streamlit para operacion y visualizacion.
4. `src/daemon_runner.py`
   - Supervisor de proceso para ejecucion continua.
   - Reinicia detector si se cae.

## Flujo de Datos

1. RTSP frame -> inferencia YOLO.
2. YOLO + tracker asignan `track_id`.
3. Centro del bounding box se evalua contra `zone_polygon`.
4. Si el track entra a zona por primera vez, se guarda evento en `data/events.csv`.
5. `analyze_peaks.py` transforma eventos en reportes:
   - `reports/hourly_summary.csv`
   - `reports/daily_summary.csv`
   - `reports/daily_hourly_summary.csv`
   - `reports/daily/YYYY-MM-DD_hourly.csv`
   - `reports/insights.txt`

## Modelo y Clases

- Modelo por defecto: `yolov8n.pt`
- Tracker por defecto: `bytetrack.yaml`
- Clases activas por defecto (COCO):
  - `0`: person
  - `2`: car
  - `3`: motorcycle
  - `5`: bus
  - `7`: truck

## Regla de Conteo

Se cuenta 1 evento cuando un objeto trackeado pasa de estar fuera de la zona a dentro.

Ventaja:
- Evita contar continuamente al mismo objeto en varios frames.

Limite:
- Si el tracker pierde identidad y la recupera con otro ID, puede haber sobreconteo bajo oclusion fuerte.

## Configuracion Clave (`config.yaml`)

- `camera.rtsp_url`: origen de video.
- `camera.reconnect_seconds`: espera antes de reintentar conexion.
- `model.conf_threshold`: confianza minima.
- `model.iou_threshold`: umbral IoU NMS/tracking.
- `counting.zone_polygon`: area donde se contabiliza.
- `counting.id_stale_seconds`: tiempo de vida de track no visto.
- `runtime.max_fps`: limite de procesamiento.

## Rendimiento

Factores principales:

- Resolucion del stream RTSP.
- FPS de entrada y `runtime.max_fps`.
- Modelo (`yolov8n` rapido, `yolov8s/m/l` mas precisos y pesados).
- CPU vs GPU.

Recomendaciones:

- Empezar con `yolov8n.pt`.
- Ajustar `max_fps` entre `8` y `15` para CPU.
- Reducir resolucion de stream si hay latencia.

## Tolerancia a Fallos

- `run_detector.py` reintenta RTSP cuando falla lectura.
- `daemon_runner.py` reinicia el detector automaticamente ante salida inesperada.
- Scripts PowerShell permiten gestionar ciclo de vida en Windows.

## Seguridad Operativa

- No commitear credenciales RTSP reales en `config.yaml`.
- Usar usuario de solo lectura para la camara.
- Restringir acceso a equipo y dashboard.
