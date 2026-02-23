from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PID_FILE = DATA_DIR / "daemon.pid"
LOG_FILE = DATA_DIR / "detector.log"

STOP_REQUESTED = False
CHILD: subprocess.Popen | None = None


def mark_pid() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")


def clear_pid() -> None:
    PID_FILE.unlink(missing_ok=True)


def is_pid_running(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def already_running() -> bool:
    if not PID_FILE.exists():
        return False
    raw = PID_FILE.read_text(encoding="utf-8").strip()
    if not raw.isdigit():
        return False
    return is_pid_running(int(raw))


def request_stop(_sig: int, _frame: object) -> None:
    global STOP_REQUESTED
    STOP_REQUESTED = True
    if CHILD and CHILD.poll() is None:
        CHILD.terminate()


def main() -> None:
    global CHILD

    if already_running():
        print("Daemon ya en ejecucion.")
        return

    signal.signal(signal.SIGINT, request_stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, request_stop)

    mark_pid()
    print(f"Daemon iniciado PID={os.getpid()}")
    try:
        while not STOP_REQUESTED:
            with LOG_FILE.open("a", encoding="utf-8") as log:
                log.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] Iniciando detector\n")
                log.flush()
                CHILD = subprocess.Popen(  # noqa: S603
                    [sys.executable, str(ROOT / "src" / "run_detector.py")],
                    cwd=str(ROOT),
                    stdout=log,
                    stderr=log,
                    stdin=subprocess.DEVNULL,
                )
                rc = CHILD.wait()

            if STOP_REQUESTED:
                break

            # Restart if detector exits unexpectedly.
            time.sleep(5)
            with LOG_FILE.open("a", encoding="utf-8") as log:
                log.write(
                    f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Detector finalizo rc={rc}, reiniciando en 5s\n"
                )
    finally:
        if CHILD and CHILD.poll() is None:
            CHILD.terminate()
            try:
                CHILD.wait(timeout=5)
            except subprocess.TimeoutExpired:
                CHILD.kill()
        clear_pid()
        print("Daemon detenido.")


if __name__ == "__main__":
    main()
