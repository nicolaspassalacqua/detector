from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import pandas as pd
import plotly.express as px
import psutil
import streamlit as st
import yaml


ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.yaml"
EVENTS_PATH = ROOT / "data" / "events.csv"
SUMMARY_PATH = ROOT / "reports" / "hourly_summary.csv"
DAILY_SUMMARY_PATH = ROOT / "reports" / "daily_summary.csv"
INSIGHTS_PATH = ROOT / "reports" / "insights.txt"
PID_PATH = ROOT / "data" / "detector.pid"
LOG_PATH = ROOT / "data" / "detector.log"


def load_config() -> Dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_config(cfg: Dict) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, sort_keys=False)


def detector_pid() -> int | None:
    if not PID_PATH.exists():
        return None
    text = PID_PATH.read_text(encoding="utf-8").strip()
    if not text.isdigit():
        return None
    return int(text)


def is_detector_running() -> bool:
    pid = detector_pid()
    if pid is None:
        return False
    return psutil.pid_exists(pid)


def start_detector() -> str:
    if is_detector_running():
        return "El detector ya esta en ejecucion."

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as log_file:
        cmd = [sys.executable, str(ROOT / "src" / "run_detector.py")]
        kwargs = {
            "cwd": str(ROOT),
            "stdout": log_file,
            "stderr": log_file,
            "stdin": subprocess.DEVNULL,
        }
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        process = subprocess.Popen(cmd, **kwargs)  # noqa: S603
        PID_PATH.write_text(str(process.pid), encoding="utf-8")
    return f"Detector iniciado con PID {process.pid}."


def stop_detector() -> str:
    pid = detector_pid()
    if pid is None:
        return "No hay PID registrado."
    if not psutil.pid_exists(pid):
        PID_PATH.unlink(missing_ok=True)
        return "El detector no estaba activo."

    proc = psutil.Process(pid)
    children = proc.children(recursive=True)
    for child in children:
        child.terminate()
    proc.terminate()
    _, alive = psutil.wait_procs([proc, *children], timeout=4)
    for p in alive:
        p.kill()
    PID_PATH.unlink(missing_ok=True)
    return f"Detector detenido (PID {pid})."


def run_analysis() -> str:
    cmd = [sys.executable, str(ROOT / "src" / "analyze_peaks.py")]
    result = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)  # noqa: S603
    if result.returncode != 0:
        return f"Error al analizar: {result.stderr.strip()}"
    return result.stdout.strip() or "Analisis completado."


def load_events() -> pd.DataFrame:
    if not EVENTS_PATH.exists():
        return pd.DataFrame()
    df = pd.read_csv(EVENTS_PATH)
    if df.empty:
        return df
    df["event_time"] = pd.to_datetime(df["event_time"], errors="coerce")
    return df.dropna(subset=["event_time", "class_name"])


def load_daily_summary() -> pd.DataFrame:
    if not DAILY_SUMMARY_PATH.exists():
        return pd.DataFrame()
    df = pd.read_csv(DAILY_SUMMARY_PATH)
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df.dropna(subset=["date"])


def hourly_from_events(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    grouped = (
        df.assign(hour=df["event_time"].dt.floor("h"))
        .groupby(["hour", "class_name"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
        .sort_values("hour")
    )
    for col in ["person", "car", "motorcycle", "bus", "truck"]:
        if col not in grouped.columns:
            grouped[col] = 0
    grouped["vehicles_total"] = grouped["car"] + grouped["motorcycle"] + grouped["bus"] + grouped["truck"]
    return grouped


def parse_zone_input(raw: str) -> List[List[float]]:
    pairs = []
    for line in raw.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        x_str, y_str = [part.strip() for part in line.split(",", 1)]
        pairs.append([float(x_str), float(y_str)])
    if len(pairs) < 3:
        raise ValueError("La zona necesita al menos 3 puntos.")
    return pairs


def render_style() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(135deg, #f8fafc 0%, #eef2ff 100%);
        }
        .title-card {
            padding: 18px 22px;
            border-radius: 16px;
            background: white;
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.07);
            margin-bottom: 10px;
        }
        .title-card h1 {
            margin: 0;
            font-size: 1.7rem;
        }
        .muted {
            color: #5b6475;
            margin-top: 6px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="Ferrohome Traffic Dashboard", page_icon=":bar_chart:", layout="wide")
    render_style()

    st.markdown(
        """
        <div class="title-card">
            <h1>Ferrohome Traffic Dashboard</h1>
            <div class="muted">Conteo RTSP de personas y vehiculos con analisis de horas pico</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cfg = load_config()
    running = is_detector_running()
    status_text = "Activo" if running else "Detenido"
    status_color = "green" if running else "red"
    st.markdown(f"Estado detector: :{status_color}[{status_text}]")

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        if st.button("Iniciar detector", use_container_width=True, type="primary"):
            st.success(start_detector())
    with col_b:
        if st.button("Detener detector", use_container_width=True):
            st.warning(stop_detector())
    with col_c:
        if st.button("Actualizar analisis", use_container_width=True):
            msg = run_analysis()
            if "No hay datos de eventos todavia." in msg:
                st.warning(msg)
            else:
                st.info(msg)

    with st.expander("Configuracion de camara y conteo", expanded=True):
        left, right = st.columns(2)
        with left:
            camera_id = st.text_input("Camera ID", value=cfg["camera"]["id"])
            rtsp_url = st.text_input("RTSP URL", value=cfg["camera"]["rtsp_url"], type="password")
            reconnect_seconds = st.number_input("Reconnect seconds", min_value=1, max_value=60, value=int(cfg["camera"].get("reconnect_seconds", 5)))
            show_window = st.toggle("Mostrar ventana OpenCV", value=bool(cfg["runtime"].get("show_window", True)))
            max_fps = st.slider("Max FPS", min_value=1, max_value=30, value=int(cfg["runtime"].get("max_fps", 12)))
        with right:
            model_weights = st.text_input("Model weights", value=cfg["model"]["weights"])
            conf_threshold = st.slider("Confidence threshold", min_value=0.1, max_value=0.9, value=float(cfg["model"].get("conf_threshold", 0.35)), step=0.05)
            iou_threshold = st.slider("IoU threshold", min_value=0.1, max_value=0.9, value=float(cfg["model"].get("iou_threshold", 0.45)), step=0.05)
            classes_txt = st.text_input("Classes (COCO IDs, separado por coma)", value=",".join(str(c) for c in cfg["counting"]["classes"]))
            zone_default = "\n".join(f"{p[0]},{p[1]}" for p in cfg["counting"]["zone_polygon"])
            zone_txt = st.text_area("Zona polygon (x,y por linea)", value=zone_default, height=140)

        if st.button("Guardar configuracion", use_container_width=True):
            try:
                parsed_classes = [int(x.strip()) for x in classes_txt.split(",") if x.strip()]
                parsed_zone = parse_zone_input(zone_txt)
                cfg["camera"]["id"] = camera_id
                cfg["camera"]["rtsp_url"] = rtsp_url
                cfg["camera"]["reconnect_seconds"] = int(reconnect_seconds)
                cfg["runtime"]["show_window"] = bool(show_window)
                cfg["runtime"]["max_fps"] = int(max_fps)
                cfg["model"]["weights"] = model_weights.strip()
                cfg["model"]["conf_threshold"] = float(conf_threshold)
                cfg["model"]["iou_threshold"] = float(iou_threshold)
                cfg["counting"]["classes"] = parsed_classes
                cfg["counting"]["zone_polygon"] = parsed_zone
                save_config(cfg)
                st.success("Configuracion guardada en config.yaml")
            except Exception as exc:  # noqa: BLE001
                st.error(f"No se pudo guardar configuracion: {exc}")

    events_df = load_events()
    daily_summary_df = load_daily_summary()
    hourly_df = hourly_from_events(events_df)

    k1, k2, k3, k4 = st.columns(4)
    total_people = int((events_df["class_name"] == "person").sum()) if not events_df.empty else 0
    total_vehicles = int(events_df["class_name"].isin(["car", "motorcycle", "bus", "truck"]).sum()) if not events_df.empty else 0
    total_events = int(len(events_df)) if not events_df.empty else 0
    last_event = "-"
    if not events_df.empty:
        last_event = events_df["event_time"].max().strftime("%Y-%m-%d %H:%M:%S")

    k1.metric("Eventos totales", total_events)
    k2.metric("Personas detectadas", total_people)
    k3.metric("Vehiculos detectados", total_vehicles)
    k4.metric("Ultimo evento", last_event)

    if hourly_df.empty:
        st.info("Aun no hay datos. Inicia el detector para comenzar a registrar eventos.")
    else:
        graph_left, graph_right = st.columns(2)
        with graph_left:
            fig_people = px.line(
                hourly_df,
                x="hour",
                y="person",
                title="Personas por hora",
                markers=True,
            )
            fig_people.update_layout(template="plotly_white")
            st.plotly_chart(fig_people, use_container_width=True)
        with graph_right:
            fig_vehicle = px.line(
                hourly_df,
                x="hour",
                y="vehicles_total",
                title="Vehiculos por hora",
                markers=True,
            )
            fig_vehicle.update_layout(template="plotly_white")
            st.plotly_chart(fig_vehicle, use_container_width=True)

        st.subheader("Detalle horario")
        table_cols = ["hour", "person", "car", "motorcycle", "bus", "truck", "vehicles_total"]
        show_df = hourly_df[table_cols].copy()
        show_df["hour"] = show_df["hour"].dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(show_df, use_container_width=True, hide_index=True)

    if not daily_summary_df.empty:
        st.subheader("Analisis dia a dia")
        daily_chart = daily_summary_df.copy()
        daily_chart["date_str"] = daily_chart["date"].dt.strftime("%Y-%m-%d")

        dleft, dright = st.columns(2)
        with dleft:
            fig_daily_people = px.bar(
                daily_chart,
                x="date_str",
                y="person",
                title="Personas por dia",
                color="person",
                color_continuous_scale="Tealgrn",
            )
            fig_daily_people.update_layout(template="plotly_white", xaxis_title="Dia", yaxis_title="Eventos")
            st.plotly_chart(fig_daily_people, use_container_width=True)
        with dright:
            fig_daily_vehicle = px.bar(
                daily_chart,
                x="date_str",
                y="vehicles_total",
                title="Vehiculos por dia",
                color="vehicles_total",
                color_continuous_scale="Sunset",
            )
            fig_daily_vehicle.update_layout(template="plotly_white", xaxis_title="Dia", yaxis_title="Eventos")
            st.plotly_chart(fig_daily_vehicle, use_container_width=True)

        daily_table_cols = [
            "date",
            "events_total",
            "person",
            "vehicles_total",
            "peak_people_hour",
            "peak_people_value",
            "peak_vehicle_hour",
            "peak_vehicle_value",
            "opening_hint",
        ]
        show_daily_df = daily_summary_df[daily_table_cols].copy()
        show_daily_df["date"] = show_daily_df["date"].dt.strftime("%Y-%m-%d")
        st.dataframe(show_daily_df, use_container_width=True, hide_index=True)

    if SUMMARY_PATH.exists():
        st.download_button(
            label="Descargar resumen horario",
            data=SUMMARY_PATH.read_bytes(),
            file_name=f"hourly_summary_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    if DAILY_SUMMARY_PATH.exists():
        st.download_button(
            label="Descargar resumen diario",
            data=DAILY_SUMMARY_PATH.read_bytes(),
            file_name=f"daily_summary_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    if INSIGHTS_PATH.exists():
        st.subheader("Insights")
        st.code(INSIGHTS_PATH.read_text(encoding="utf-8"))

    if LOG_PATH.exists():
        with st.expander("Log detector (ultimas lineas)"):
            lines = LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
            st.code("\n".join(lines[-40:]))


if __name__ == "__main__":
    main()
