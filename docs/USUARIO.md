# Manual de Usuario

## Que hace la aplicacion

La app cuenta personas y vehiculos desde una camara RTSP y te muestra horarios pico para apoyar decisiones de apertura del local.

## Abrir la Interfaz

En terminal, desde la carpeta del proyecto:

```bash
streamlit run src/dashboard.py
```

Se abrira el dashboard en navegador.

## Configurar la Camara

En la seccion `Configuracion de camara y conteo`:

1. Cargar `RTSP URL`.
2. Ajustar umbrales (`Confidence`, `IoU`) si hace falta.
3. Definir zona de conteo (`Zona polygon`) con formato `x,y` por linea.
4. Guardar configuracion.

## Iniciar Conteo

1. Presionar `Iniciar detector`.
2. Esperar 1-2 minutos.
3. Verificar que aumenten KPIs:
   - `Eventos totales`
   - `Personas detectadas`
   - `Vehiculos detectados`

## Ver Analitica

- Grafico de personas por hora.
- Grafico de vehiculos por hora.
- Tabla horaria detallada.
- Seccion `Analisis dia a dia` para comparar dias.

Para recalcular:

1. Presionar `Actualizar analisis`.

## Archivos que genera

- `data/events.csv`: eventos detectados.
- `reports/hourly_summary.csv`: resumen por hora.
- `reports/daily_summary.csv`: resumen por dia.
- `reports/insights.txt`: sugerencia de horarios de apertura.

## Operar en Segundo Plano (Windows)

Iniciar:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_background.ps1
```

Detener:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/stop_background.ps1
```

## Buenas Practicas

- Dejar correr varios dias para tener patron confiable.
- Ajustar zona para excluir areas irrelevantes.
- Revisar `data/detector.log` si no ves eventos.
- Ejecutar analisis diariamente para mantener reportes al dia.

## Solucion Rapida de Problemas

- No detecta nada:
  - Revisar RTSP y zona.
- Dashboard no abre:
  - Verificar que `streamlit` este instalado.
- Analisis sin datos:
  - Aun no hay eventos guardados en `data/events.csv`.
