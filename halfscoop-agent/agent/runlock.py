import contextlib
import json
import os
import time

from .config import ROOT

LOCK = ROOT / "data" / ".agent.lock"


@contextlib.contextmanager
def run_lock(max_age=4 * 3600):
    """Prevents two runs of the same agent from overlapping."""
    LOCK.parent.mkdir(exist_ok=True)
    if LOCK.exists():
        age = time.time() - LOCK.stat().st_mtime
        if age < max_age:
            raise RuntimeError(f"Another run is active (lock {LOCK}, {int(age)}s old)")
        LOCK.unlink()
    fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, json.dumps({"pid": os.getpid(), "t": time.time()}).encode())
    os.close(fd)
    try:
        yield
    finally:
        LOCK.unlink(missing_ok=True)
