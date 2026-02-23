from __future__ import annotations

import csv
import os
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Tuple

import cv2
import numpy as np
import yaml
from ultralytics import YOLO


COCO_NAMES = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}


@dataclass
class TrackState:
    class_name: str
    was_inside: bool
    last_seen_ts: float


def ensure_parent_dir(file_path: str) -> None:
    parent = os.path.dirname(file_path)
    if parent:
        os.makedirs(parent, exist_ok=True)


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def maybe_write_header(csv_path: str, header: List[str]) -> None:
    ensure_parent_dir(csv_path)
    if os.path.exists(csv_path):
        return
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)


def append_csv_row(csv_path: str, row: List[object]) -> None:
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(row)


def scale_polygon(
    zone_polygon: List[List[float]], frame_w: int, frame_h: int
) -> np.ndarray:
    scaled = []
    for x, y in zone_polygon:
        px = int(x * frame_w) if 0.0 <= x <= 1.0 else int(x)
        py = int(y * frame_h) if 0.0 <= y <= 1.0 else int(y)
        scaled.append((px, py))
    return np.array(scaled, dtype=np.int32)


def point_in_polygon(point: Tuple[int, int], polygon: np.ndarray) -> bool:
    return cv2.pointPolygonTest(polygon, point, False) >= 0


def draw_zone(frame: np.ndarray, polygon: np.ndarray) -> None:
    overlay = frame.copy()
    cv2.fillPoly(overlay, [polygon], color=(0, 150, 255))
    cv2.addWeighted(overlay, 0.15, frame, 0.85, 0, frame)
    cv2.polylines(frame, [polygon], isClosed=True, color=(0, 180, 255), thickness=2)


def create_capture(rtsp_url: str) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
    return cap


def run(config_path: str) -> None:
    cfg = load_config(config_path)

    camera_id = cfg["camera"]["id"]
    rtsp_url = cfg["camera"]["rtsp_url"]
    reconnect_seconds = int(cfg["camera"].get("reconnect_seconds", 5))

    model_cfg = cfg["model"]
    model = YOLO(model_cfg["weights"])

    classes = cfg["counting"]["classes"]
    id_stale_seconds = int(cfg["counting"].get("id_stale_seconds", 30))
    zone_polygon_raw = cfg["counting"]["zone_polygon"]

    events_csv = cfg["output"]["events_csv"]
    hourly_csv = cfg["output"]["hourly_csv"]
    save_hourly_every_seconds = int(cfg["output"].get("save_hourly_every_seconds", 60))

    show_window = bool(cfg["runtime"].get("show_window", True))
    max_fps = float(cfg["runtime"].get("max_fps", 12))
    min_frame_interval = 1.0 / max_fps if max_fps > 0 else 0.0

    maybe_write_header(
        events_csv,
        ["event_time", "camera_id", "class_name", "track_id"],
    )
    maybe_write_header(
        hourly_csv,
        ["hour", "camera_id", "person", "car", "motorcycle", "bus", "truck", "vehicles_total"],
    )

    cap = create_capture(rtsp_url)
    zone_polygon_px = None
    tracks: Dict[int, TrackState] = {}
    hour_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    last_hourly_flush = time.time()
    last_frame_time = 0.0

    print("Detector iniciado. Presiona 'q' para salir.")
    print(f"Camara: {camera_id}")

    while True:
        now = time.time()
        if min_frame_interval > 0 and now - last_frame_time < min_frame_interval:
            time.sleep(0.001)
            continue

        ok, frame = cap.read()
        if not ok or frame is None:
            print("No se pudo leer frame. Reintentando conexion RTSP...")
            cap.release()
            time.sleep(reconnect_seconds)
            cap = create_capture(rtsp_url)
            continue

        last_frame_time = time.time()

        h, w = frame.shape[:2]
        if zone_polygon_px is None:
            zone_polygon_px = scale_polygon(zone_polygon_raw, w, h)

        result = model.track(
            frame,
            persist=True,
            classes=classes,
            conf=float(model_cfg.get("conf_threshold", 0.35)),
            iou=float(model_cfg.get("iou_threshold", 0.45)),
            tracker=model_cfg.get("tracker", "bytetrack.yaml"),
            verbose=False,
        )[0]

        current_ts = time.time()
        now_dt = datetime.now()
        current_hour = now_dt.strftime("%Y-%m-%d %H:00:00")
        inside_now: Dict[str, int] = defaultdict(int)

        if result.boxes is not None and len(result.boxes) > 0:
            ids = result.boxes.id
            cls = result.boxes.cls
            xyxy = result.boxes.xyxy
            if ids is not None:
                for track_id_t, cls_t, box_t in zip(ids, cls, xyxy):
                    track_id = int(track_id_t.item())
                    class_id = int(cls_t.item())
                    class_name = COCO_NAMES.get(class_id, str(class_id))

                    x1, y1, x2, y2 = [int(v.item()) for v in box_t]
                    cx = int((x1 + x2) / 2)
                    cy = int((y1 + y2) / 2)
                    is_inside = point_in_polygon((cx, cy), zone_polygon_px)

                    prev = tracks.get(track_id)
                    was_inside = prev.was_inside if prev else False
                    tracks[track_id] = TrackState(
                        class_name=class_name,
                        was_inside=is_inside,
                        last_seen_ts=current_ts,
                    )

                    if is_inside:
                        inside_now[class_name] += 1

                    # Count one event when an object enters the zone.
                    if is_inside and not was_inside:
                        event_time = now_dt.isoformat(timespec="seconds")
                        append_csv_row(
                            events_csv,
                            [event_time, camera_id, class_name, track_id],
                        )
                        hour_counts[current_hour][class_name] += 1

                    color = (60, 220, 120) if is_inside else (180, 180, 180)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.circle(frame, (cx, cy), 3, color, -1)
                    cv2.putText(
                        frame,
                        f"{class_name} #{track_id}",
                        (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        color,
                        2,
                        cv2.LINE_AA,
                    )

        # Garbage collection for old track IDs.
        to_remove = [
            tid for tid, st in tracks.items() if current_ts - st.last_seen_ts > id_stale_seconds
        ]
        for tid in to_remove:
            tracks.pop(tid, None)

        if time.time() - last_hourly_flush >= save_hourly_every_seconds:
            for hour_key, class_counter in hour_counts.items():
                person = class_counter.get("person", 0)
                car = class_counter.get("car", 0)
                moto = class_counter.get("motorcycle", 0)
                bus = class_counter.get("bus", 0)
                truck = class_counter.get("truck", 0)
                vehicles_total = car + moto + bus + truck
                append_csv_row(
                    hourly_csv,
                    [
                        hour_key,
                        camera_id,
                        person,
                        car,
                        moto,
                        bus,
                        truck,
                        vehicles_total,
                    ],
                )
            hour_counts.clear()
            last_hourly_flush = time.time()

        draw_zone(frame, zone_polygon_px)
        status = (
            f"Inside zone | people: {inside_now.get('person', 0)} "
            f"| vehicles: {inside_now.get('car', 0) + inside_now.get('motorcycle', 0) + inside_now.get('bus', 0) + inside_now.get('truck', 0)}"
        )
        cv2.putText(
            frame,
            status,
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

        if show_window:
            cv2.imshow("Ferrohome Detector", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    run("config.yaml")
