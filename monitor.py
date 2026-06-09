import json
import os
try:
    import psutil
except Exception:
    psutil = None
import subprocess
from datetime import datetime

STATUS_FILE = "status.json"

DEFAULT_STATUS = {
    "service_status": "stopped",

    "started_at": None,
    "last_used": None,

    "runtime_seconds": 0,
    "idle_seconds": 0,

    "cpu_usage_percent": 0,
    "cpu_used_cores": 0,
    "cpu_total_cores": os.cpu_count(),

    "gpu_name": "No GPU",
    "gpu_usage_percent": 0,
    "gpu_memory_used_mb": 0,
    "gpu_memory_total_mb": 0,

    "process_id": os.getpid(),

    "last_transcription_ms": 0,
    "total_transcriptions": 0,

    "auto_stop_enabled": True,

    "check_interval_minutes": 5,
    "idle_threshold_minutes": 25,

    "business_start_hour": 9,
    "business_end_hour": 22
}


def save_status(status):
    with open(STATUS_FILE, "w") as f:
        json.dump(status, f, indent=4)


def load_status():

    if not os.path.exists(STATUS_FILE):
        save_status(DEFAULT_STATUS)
        return DEFAULT_STATUS.copy()

    with open(STATUS_FILE, "r") as f:
        return json.load(f)


def start_service():

    status = load_status()

    status["service_status"] = "running"
    status["started_at"] = datetime.now().isoformat()

    save_status(status)

    print("SERVICE STARTED")


def stop_service():

    status = load_status()

    status["service_status"] = "stopped"

    save_status(status)

    print("SERVICE STOPPED")


def mark_processing():

    status = load_status()

    status["service_status"] = "processing"

    save_status(status)


def record_transcription(runtime_ms):

    status = load_status()

    status["service_status"] = "idle"

    status["last_used"] = datetime.now().isoformat()

    status["last_transcription_ms"] = runtime_ms

    status["total_transcriptions"] += 1

    save_status(status)


def update_runtime():

    status = load_status()

    if status["started_at"]:

        started = datetime.fromisoformat(
            status["started_at"]
        )

        runtime = (
            datetime.now() - started
        ).total_seconds()

        status["runtime_seconds"] = int(runtime)

        save_status(status)


def update_idle_time():

    status = load_status()

    if status["last_used"]:

        last_used = datetime.fromisoformat(
            status["last_used"]
        )

        idle = (
            datetime.now() - last_used
        ).total_seconds()

        status["idle_seconds"] = int(idle)

        save_status(status)


def update_cpu_usage():

    status = load_status()

    try:
        cpu_percent = psutil.cpu_percent(interval=1) if psutil else 0
    except Exception:
        cpu_percent = 0

    total_cores = os.cpu_count()

    used_cores = (cpu_percent / 100) * total_cores if total_cores else 0

    status["cpu_usage_percent"] = round(cpu_percent, 2)
    status["cpu_total_cores"] = total_cores
    status["cpu_used_cores"] = round(used_cores, 2)

    save_status(status)


def update_gpu_usage():
    status = load_status()

    try:
        status["cpu_usage_percent"] = psutil.cpu_percent(interval=1) if psutil else 0
    except Exception:
        status["cpu_usage_percent"] = 0

    try:

        result = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits"
            ]
        )

        output = result.decode().strip()

        gpu_name, gpu_util, mem_used, mem_total = (
            output.split(", ")
        )

        status["gpu_name"] = gpu_name

        status["gpu_usage_percent"] = float(
            gpu_util
        )

        status["gpu_memory_used_mb"] = float(
            mem_used
        )

        status["gpu_memory_total_mb"] = float(
            mem_total
        )

    except:

        status["gpu_name"] = "No GPU"

        status["gpu_usage_percent"] = 0

        status["gpu_memory_used_mb"] = 0

        status["gpu_memory_total_mb"] = 0

    save_status(status)


def get_status():

    update_runtime()

    update_idle_time()

    update_cpu_usage()

    update_gpu_usage()

    return load_status()


def auto_stop_check():
    """
    Returns True and stops the service if:
      - Current time is outside business hours, OR
      - The service has been idle longer than idle_threshold_minutes
        (only checked after at least one transcription has been done)
    Returns False otherwise.
    """
    status = load_status()

    if not status.get("auto_stop_enabled", True):
        return False

    now = datetime.now()
    current_hour = now.hour

    # Outside business hours
    if (
        current_hour < status.get("business_start_hour", 0)
        or current_hour >= status.get("business_end_hour", 24)
    ):
        status["service_status"] = "stopped"
        save_status(status)
        print("AUTO STOP : Outside business hours")
        return True

    # Idle too long — only check if service has been used at least once
    if status.get("last_used"):
        last_used = datetime.fromisoformat(status["last_used"])
        idle_minutes = (now - last_used).total_seconds() / 60

        if idle_minutes >= status.get("idle_threshold_minutes", 25):
            status["service_status"] = "stopped"
            save_status(status)
            print(f"AUTO STOP : Idle for {idle_minutes:.2f} minutes")
            return True

    return False


def print_status():

    status = get_status()

    print("\n===== MONITOR STATUS =====")

    print(f"Status       : {status['service_status']}")

    print(f"Runtime      : {status['runtime_seconds']} sec")

    print(f"Idle Time    : {status['idle_seconds']} sec")

    print(
        f"CPU Usage    : "
        f"{status['cpu_usage_percent']}%"
    )

    print(
        f"CPU Used     : "
        f"{status['cpu_used_cores']} / "
        f"{status['cpu_total_cores']} cores"
    )

    print(
        f"GPU Name     : "
        f"{status['gpu_name']}"
    )

    print(
        f"GPU Usage    : "
        f"{status['gpu_usage_percent']}%"
    )

    print(
        f"GPU Memory   : "
        f"{status['gpu_memory_used_mb']} / "
        f"{status['gpu_memory_total_mb']} MB"
    )

    print(
        f"PID          : "
        f"{status['process_id']}"
    )

    print(
        f"Last Run     : "
        f"{status['last_transcription_ms']} ms"
    )

    print(
        f"Total Runs   : "
        f"{status['total_transcriptions']}"
    )

    print(
        f"Started At   : "
        f"{status['started_at']}"
    )

    print(
        f"Last Used    : "
        f"{status['last_used']}"
    )