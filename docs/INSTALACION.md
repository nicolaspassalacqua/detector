# Guia de Instalacion

## Objetivo

Instalar y dejar operativo el sistema de deteccion RTSP para conteo de personas y vehiculos.

## Requisitos Minimos

- Windows 10/11 o Linux
- Python 3.10 o superior
- Camara con URL RTSP accesible desde la red local
- CPU moderna (GPU opcional)
- 8 GB RAM recomendados

## Requisitos de Red

- El equipo donde corre el detector debe alcanzar la IP de la camara.
- Puertos RTSP tipicos: `554` o el configurado por tu NVR/camara.
- Si hay firewall, permitir salida hacia la camara.

## Instalacion Paso a Paso

1. Abrir terminal en la raiz del proyecto.
2. Crear entorno virtual:

```bash
python -m venv .venv
```

3. Activar entorno virtual:

Windows PowerShell:

```powershell
.venv\Scripts\activate
```

Linux/macOS:

```bash
source .venv/bin/activate
```

4. Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Configuracion Inicial

Editar `config.yaml`:

- `camera.rtsp_url`: URL RTSP real
- `camera.id`: nombre logico de la camara
- `counting.zone_polygon`: poligono de la zona a contar
- `runtime.show_window`: `true` para prueba visual, `false` para headless

Ejemplo RTSP:

```yaml
camera:
  rtsp_url: "rtsp://usuario:password@192.168.1.120:554/stream1"
```

## Prueba Rapida

Ejecutar detector:

```bash
python src/run_detector.py
```

Si el video abre y aparecen cajas de deteccion, la instalacion esta correcta.

## Modo Produccion en Segundo Plano (Windows)

Iniciar:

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

## Verificacion de Salud

- Log runtime: `data/detector.log`
- PID daemon: `data/daemon.pid`
- Eventos: `data/events.csv`
- Reportes: `reports/`

## Problemas Comunes

- `No se pudo leer frame`
  - Revisar URL RTSP y credenciales.
  - Verificar conectividad de red.
- `No module named ...`
  - Activar entorno virtual e instalar `requirements.txt`.
- Cero eventos
  - Revisar `zone_polygon` y que realmente haya flujo en esa zona.
