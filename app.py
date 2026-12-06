import statistics
import time
from collections import deque
from threading import Lock, Thread

from flask import render_template
import psutil
from flask import Flask, Response

app = Flask(__name__)

history = deque(maxlen=1440)  # 24 часа × 60 замеров
history_lock = Lock()


def collect_history():
    while True:
        started = time.monotonic()

        try:
            sample = {
                "time": time.monotonic(),
                "cpu": psutil.cpu_percent(interval=1),
                "memory": psutil.virtual_memory().percent,
                "disk": psutil.disk_usage("/").free / 1_000_000_000,
            }
        except (OSError, psutil.Error):
            app.logger.exception("Could not collect metrics")
        else:
            with history_lock:
                history.append(sample)

        elapsed = time.monotonic() - started
        time.sleep(max(0, 60 - elapsed))


@app.get("/metrics")
def metrics():
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    text = (
        "# HELP machine_cpu_usage_percent CPU utilization over the last second, in percent.\n"
        "# TYPE machine_cpu_usage_percent gauge\n"
        f"machine_cpu_usage_percent {cpu_percent}\n"
        "# HELP machine_memory_usage_percent Percentage of system memory in use.\n"
        "# TYPE machine_memory_usage_percent gauge\n"
        f"machine_memory_usage_percent {memory.percent}\n"
        "# HELP machine_disk_free_bytes Free space on the root filesystem, in bytes.\n"
        "# TYPE machine_disk_free_bytes gauge\n"
        f"machine_disk_free_bytes {disk.free}\n"
    )
    return Response(text, content_type="text/plain; version=0.0.4; charset=utf-8")

@app.get("/health")
def health():
    try:
        psutil.cpu_times()
        psutil.virtual_memory()
        psutil.disk_usage("/")
    except (OSError, psutil.Error):
        return "Metrics unavailable\n", 503

    return "OK\n", 200

@app.get("/statistics")
def show_statistics():
    with history_lock:
        samples = list(history)

    now = time.monotonic()
    periods = [
        ("10 минут", 10 * 60),
        ("1 час", 60 * 60),
        ("6 часов", 6 * 60 * 60),
        ("24 часа", 24 * 60 * 60),
    ]
    metrics = [
        ("cpu", "Загрузка CPU, %"),
        ("memory", "Занятая память, %"),
        ("disk", "Свободно на диске, ГБ"),
    ]

    rows = []
    for period_name, seconds in periods:
        recent = [s for s in samples if now - seconds < s["time"] <= now]

        for key, metric_name in metrics:
            values = [s[key] for s in recent]
            if values:
                rows.append((
                    period_name,
                    metric_name,
                    len(values),
                    round(statistics.mean(values), 2),
                    round(min(values), 2),
                    round(max(values), 2),
                    round(statistics.pstdev(values), 2),
                ))

    return render_template("statistics.html", rows=rows)

if __name__ == "__main__":
    Thread(target=collect_history, daemon=True).start()
    app.run(host="0.0.0.0", port=8000)