import json
import time
from datetime import datetime, timezone
from pathlib import Path
from guardrails import safe_data


class TrajectoryLogger:
    def __init__(self, mode: str, filepath="trajectory.json"):
        self.filepath = Path(filepath)
        previous = json.loads(self.filepath.read_text(encoding="utf-8")) if self.filepath.exists() else {}
        self.steps = previous.get("trajectory", [])
        self.previous_elapsed = previous.get("total_time_ms", 0)
        self.mode = mode
        self.start_time = time.monotonic()

    def log_step(self, test_id, step_num, node, input_data, output_data, tool_calls=None, agent_name="supervisor"):
        self.steps.append({
            "test_id": test_id,
            "agent_name": agent_name,
            "step": step_num,
            "node": node,
            "input": safe_data(input_data),
            "output": safe_data(output_data),
            "tool_calls": safe_data(tool_calls or []),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "elapsed_ms": round(self.previous_elapsed + (time.monotonic() - self.start_time) * 1000, 2),
        })
        self.save(self.filepath)

    def save(self, filepath=None):
        path = Path(filepath or self.filepath)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps({
            "mode": self.mode,
            "total_steps": len(self.steps),
            "total_time_ms": round(self.previous_elapsed + (time.monotonic() - self.start_time) * 1000, 2),
            "trajectory": self.steps,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(path)
