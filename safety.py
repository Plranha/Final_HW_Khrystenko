import json
import time
from collections import deque

MAX_STEPS = 10
TIMEOUT_SECONDS = 120


class LoopDetector:
    def __init__(self, max_repeats: int = 3):
        if max_repeats < 2:
            raise ValueError("Мінімум два повтори")
        self.recent_calls = deque(maxlen=max_repeats)
        self.max_repeats = max_repeats

    def check(self, tool_name: str, args: dict) -> bool:
        key = (tool_name, json.dumps(args, sort_keys=True, ensure_ascii=False))
        self.recent_calls.append(key)
        return (len(self.recent_calls) == self.max_repeats
                and len(set(self.recent_calls)) == 1)


class TimeoutExceeded(Exception):
    pass


def check_timeout(start_time: float, timeout: float) -> None:
    if time.monotonic() - start_time >= timeout:
        raise TimeoutExceeded(f"Перевищено тайм-аут {timeout} сек.")
