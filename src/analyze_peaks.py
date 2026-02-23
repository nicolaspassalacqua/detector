from __future__ import annotations

import os
from datetime import datetime

import pandas as pd


EVENTS_CSV = "data/events.csv"
REPORT_CSV = "reports/hourly_summary.csv"
DAILY_SUMMARY_CSV = "reports/daily_summary.csv"
DAILY_HOURLY_CSV = "reports/daily_hourly_summary.csv"
INSIGHTS_TXT = "reports/insights.txt"
DAILY_DIR = "reports/daily"


def ensure_report_dir() -> None:
    os.makedirs("reports", exist_ok=True)
    os.makedirs(DAILY_DIR, exist_ok=True)


def load_events(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        return pd.DataFrame(columns=["event_time", "camera_id", "class_name", "track_id"])
    df = pd.read_csv(path)
    if df.empty:
        return pd.DataFrame(columns=["event_time", "camera_id", "class_name", "track_id"])
    df["event_time"] = pd.to_datetime(df["event_time"], errors="coerce")
    df = df.dropna(subset=["event_time", "class_name"])
    return df


def build_hourly(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=["hour", "person", "car", "motorcycle", "bus", "truck", "vehicles_total"]
        )
    df["hour"] = df["event_time"].dt.floor("h")
    hourly = (
        df.groupby(["hour", "class_name"])
        .size()
        .unstack(fill_value=0)
        .sort_index()
    )
    for col in ["person", "car", "motorcycle", "bus", "truck"]:
        if col not in hourly.columns:
            hourly[col] = 0
    hourly["vehicles_total"] = (
        hourly["car"] + hourly["motorcycle"] + hourly["bus"] + hourly["truck"]
    )
    return hourly.reset_index()


def build_daily(hourly: pd.DataFrame) -> pd.DataFrame:
    if hourly.empty:
        return pd.DataFrame(
            columns=[
                "date",
                "person",
                "car",
                "motorcycle",
                "bus",
                "truck",
                "vehicles_total",
                "events_total",
                "peak_people_hour",
                "peak_people_value",
                "peak_vehicle_hour",
                "peak_vehicle_value",
                "opening_hint",
            ]
        )

    daily_rows = []
    temp = hourly.copy()
    temp["date"] = temp["hour"].dt.date
    for day, group in temp.groupby("date"):
        peak_people_row = group.loc[group["person"].idxmax()]
        peak_vehicle_row = group.loc[group["vehicles_total"].idxmax()]

        people_peak = int(peak_people_row["person"])
        threshold = max(1, int(people_peak * 0.7))
        active = group[group["person"] >= threshold]["hour"]
        if active.empty:
            opening_hint = "Sin datos suficientes"
        else:
            opening_hint = f"{active.min().strftime('%H:%M')} - {active.max().strftime('%H:%M')}"

        daily_rows.append(
            {
                "date": pd.Timestamp(day),
                "person": int(group["person"].sum()),
                "car": int(group["car"].sum()),
                "motorcycle": int(group["motorcycle"].sum()),
                "bus": int(group["bus"].sum()),
                "truck": int(group["truck"].sum()),
                "vehicles_total": int(group["vehicles_total"].sum()),
                "events_total": int(group["person"].sum() + group["vehicles_total"].sum()),
                "peak_people_hour": peak_people_row["hour"].strftime("%H:%M"),
                "peak_people_value": people_peak,
                "peak_vehicle_hour": peak_vehicle_row["hour"].strftime("%H:%M"),
                "peak_vehicle_value": int(peak_vehicle_row["vehicles_total"]),
                "opening_hint": opening_hint,
            }
        )
    out = pd.DataFrame(daily_rows).sort_values("date")
    return out


def write_daily_exports(hourly: pd.DataFrame, daily: pd.DataFrame) -> None:
    daily.to_csv(DAILY_SUMMARY_CSV, index=False)
    daily_hourly = hourly.copy()
    if daily_hourly.empty:
        daily_hourly = pd.DataFrame(
            columns=["date", "hour", "person", "car", "motorcycle", "bus", "truck", "vehicles_total"]
        )
    else:
        daily_hourly["date"] = daily_hourly["hour"].dt.strftime("%Y-%m-%d")
    daily_hourly.to_csv(DAILY_HOURLY_CSV, index=False)

    if daily_hourly.empty:
        return

    for date_str, group in daily_hourly.groupby("date"):
        per_day_csv = os.path.join(DAILY_DIR, f"{date_str}_hourly.csv")
        group.to_csv(per_day_csv, index=False)


def hour_label(ts: pd.Timestamp) -> str:
    return ts.strftime("%H:00")


def write_insights(hourly: pd.DataFrame) -> None:
    if hourly.empty:
        lines = [
            f"Reporte generado: {datetime.now().isoformat(timespec='seconds')}",
            "",
            "No hay eventos suficientes para calcular picos.",
            "Inicia el detector y deja correr la camara para generar datos.",
        ]
        with open(INSIGHTS_TXT, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return

    peak_people_row = hourly.loc[hourly["person"].idxmax()]
    peak_vehicles_row = hourly.loc[hourly["vehicles_total"].idxmax()]

    people_peak = int(peak_people_row["person"])
    people_threshold = max(1, int(people_peak * 0.7))
    active_hours_people = hourly[hourly["person"] >= people_threshold]["hour"]

    if active_hours_people.empty:
        opening_hint = "Sin datos suficientes para sugerir horario de apertura."
    else:
        start_h = hour_label(active_hours_people.min())
        end_h = hour_label(active_hours_people.max())
        opening_hint = (
            "Horario sugerido para abrir (segun flujo peatonal >=70% del pico): "
            f"{start_h} - {end_h}"
        )

    lines = [
        f"Reporte generado: {datetime.now().isoformat(timespec='seconds')}",
        "",
        f"Pico de personas: {people_peak} en {hour_label(peak_people_row['hour'])}",
        f"Pico de vehiculos: {int(peak_vehicles_row['vehicles_total'])} en {hour_label(peak_vehicles_row['hour'])}",
        opening_hint,
    ]

    with open(INSIGHTS_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main() -> None:
    ensure_report_dir()
    events = load_events(EVENTS_CSV)
    hourly = build_hourly(events)
    daily = build_daily(hourly)
    hourly.to_csv(REPORT_CSV, index=False)
    write_daily_exports(hourly, daily)
    write_insights(hourly)

    if hourly.empty:
        print("No hay datos de eventos todavia.")
        print(f"Se genero un resumen vacio en: {REPORT_CSV}")
        print(f"Se genero resumen diario vacio en: {DAILY_SUMMARY_CSV}")
        print(f"Se generaron insights informativos en: {INSIGHTS_TXT}")
    else:
        print(f"Resumen horario generado en: {REPORT_CSV}")
        print(f"Resumen diario generado en: {DAILY_SUMMARY_CSV}")
        print(f"Resumen diario por hora generado en: {DAILY_HOURLY_CSV}")
        print(f"Insights generados en: {INSIGHTS_TXT}")


if __name__ == "__main__":
    main()
