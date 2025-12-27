"""
metrics.py

Зачем нужен файл:
- измерение времени
- измерение памяти:
  - tracemalloc peak (память Python-аллокатора)
  - RSS peak (пиковая память процесса в ОС) через psutil
- оценка качества ошибок (простые метрики)
"""

from __future__ import annotations

import os
import time
import tracemalloc
import threading
from typing import Any, Callable, Dict, Tuple

import psutil


def measure_time_tracemalloc_rss_peak(
    run_fn: Callable[[], None],
    rss_interval_s: float = 0.001,
) -> Tuple[float, int, int, int]:
    """
    Запускает run_fn один раз и одновременно снимает:
    - time (сек)
    - tracemalloc_peak (байты)
    - rss_before (байты)
    - rss_peak (байты)
    """
    proc = psutil.Process(os.getpid())

    rss_before = proc.memory_info().rss
    rss_peak = rss_before

    stop = threading.Event()

    def sampler():
        nonlocal rss_peak
        while not stop.is_set():
            rss = proc.memory_info().rss
            if rss > rss_peak:
                rss_peak = rss
            time.sleep(rss_interval_s)

    t = threading.Thread(target=sampler, daemon=True)

    tracemalloc.start()
    start = time.perf_counter()
    t.start()
    try:
        run_fn()
        duration = time.perf_counter() - start
        _, tm_peak = tracemalloc.get_traced_memory()
    finally:
        stop.set()
        t.join(timeout=1)
        tracemalloc.stop()

    return duration, tm_peak, rss_before, rss_peak


def error_quality(err_text: str, err_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Простейшие метрики качества ошибок:
    - message_len: длина текста ошибки
    - has_path: есть ли путь до ошибки (path/loc)
    """
    msg = err_text or ""
    message_len = len(msg)

    has_path = False

    # jsonschema / семантические проверки 
    if isinstance(err_info.get("path"), list) and len(err_info["path"]) > 0:
        has_path = True

    # pydantic
    if "errors" in err_info and isinstance(err_info["errors"], list):
        for e in err_info["errors"]:
            loc = e.get("loc")
            if loc and isinstance(loc, (list, tuple)) and len(loc) > 0:
                has_path = True
                break

    # fallback
    if not has_path and ("[" in msg and "]" in msg):
        has_path = True

    return {"message_len": message_len, "has_path": int(has_path)}
