# Guia de Desarrollo

## Objetivo

Estandarizar como extender y mantener el proyecto.

## Estructura del Proyecto

- `src/run_detector.py`: ingestion RTSP + deteccion/tracking + conteo.
- `src/analyze_peaks.py`: consolidacion analitica.
- `src/dashboard.py`: app Streamlit para operacion.
- `src/daemon_runner.py`: supervisor para background.
- `scripts/*.ps1`: operacion Windows.
- `config.yaml`: parametros runtime.
- `data/`: eventos, logs y PID.
- `reports/`: salidas analiticas.

## Entorno de Desarrollo

1. Crear entorno virtual:

```bash
python -m venv .venv
```

2. Activar e instalar:

```bash
.venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecucion Local

Detector:

```bash
python src/run_detector.py
```

Dashboard:

```bash
streamlit run src/dashboard.py
```

Analisis:

```bash
python src/analyze_peaks.py
```

## Convenciones

- Mantener compatibilidad con Python 3.10+.
- Evitar dependencias innecesarias.
- Mantener textos y mensajes en espanol consistente.
- No hardcodear secretos.

## Flujo de Cambios Recomendado

1. Cambiar configuracion en `config.yaml` solo para pruebas locales.
2. Implementar cambio en `src/`.
3. Verificar sintaxis:

```bash
python -m compileall src
```

4. Probar:
- captura RTSP
- escritura de `data/events.csv`
- generacion de reportes en `reports/`
- comportamiento en dashboard

## Puntos de Extension

- Nuevas clases de conteo:
  - editar `counting.classes` en `config.yaml`
  - validar nombre de clase en analitica/dashboard
- Nuevas metricas:
  - agregar columnas en `analyze_peaks.py`
  - exponerlas en `dashboard.py`
- Multi-camara:
  - instanciar varios procesos con distintos `config.yaml`
  - o evolucionar a servicio multi-stream

## Calidad y Testing Manual

Checklist minima:

- RTSP conecta y reconecta ante corte.
- Conteo no se duplica excesivamente.
- Reportes diarios se actualizan tras ejecutar analisis.
- Dashboard inicia/detiene proceso correctamente.

## Operacion en Produccion (Windows)

Iniciar daemon:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_background.ps1
```

Detener daemon:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/stop_background.ps1
```

Autoarranque:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_startup_task.ps1
```
